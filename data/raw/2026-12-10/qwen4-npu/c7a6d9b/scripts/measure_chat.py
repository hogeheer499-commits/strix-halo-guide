"""Chat, code generation, and code editing on the Qwen4 NPU runtime."""

import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
COUNTER_PREFIXES = (
    "mtp_", "ngram_", "sam_", "dualsam_", "dual_sam_", "spec_", "prefix_",
)
SUFFIX_PREFIXES = ("ngram_", "sam_", "dualsam_", "dual_sam_")
EXTRA_COUNTERS = ("npu_dispatches", "hot_slot_hits", "total_prefill_tokens", "total_decode_tokens")

CODE = '''import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Reading:
    timestamp: str
    level: str
    component: str
    value: float


def load_readings(path: Path) -> list[Reading]:
    readings = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) != 5:
            continue
        date, time, level, component, raw = parts
        value = float(raw.rstrip('%'))
        readings.append(Reading(f"{date} {time}", level, component, value))
    return readings


def summarize(readings: list[Reading]) -> dict:
    by_component = {}
    for reading in readings:
        by_component.setdefault(reading.component, []).append(reading.value)
    return {name: {"count": len(values), "max": max(values), "mean": sum(values) / len(values)}
            for name, values in by_component.items()}


def write_report(readings: list[Reading], out: Path) -> None:
    out.write_text(json.dumps(summarize(readings), indent=2))
'''

WORKLOADS = {
    'chat': [{'role': 'user', 'content': 'Explain to a beginner how a mini PC with unified memory can run a large language model locally. Use three short paragraphs.'}],
    'code': [{'role': 'user', 'content': 'Write a Python function that parses a log file with lines like "2026-12-09 17:01:43 WARN disk 91%" and returns a list of dicts with timestamp, level, component and value. Include a short docstring.'}],
    'code_edit': [{'role': 'user', 'content': 'Rename the class Reading to LogReading everywhere in this file and add a min field to the summary. Return the complete updated file only.\n\n```python\n' + CODE + '```'}],
}


def nonnegative_int(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return number


def add_generation_args(parser):
    parser.add_argument("--runtime", type=Path, default=ROOT / "runtime")
    parser.add_argument("--lm-mode", type=int, choices=[0, 1, 2], default=2)
    parser.add_argument("--ple-cache-mb", type=nonnegative_int, default=2048)
    parser.add_argument("--max-tokens", type=nonnegative_int, default=256)
    parser.add_argument("--mtp-k", type=nonnegative_int, default=3)
    parser.add_argument("--margin", type=float, default=1.2)


def validate_generation_args(parser, args):
    if args.max_tokens == 0:
        parser.error("--max-tokens must be positive")
    if args.mode == "mtp" and args.mtp_k == 0:
        parser.error("--mtp-k must be positive in mtp mode")


@contextmanager
def benchmark_session(args, max_seq, prefix_cache_mb):
    mode = args.mode
    drafter = "none"
    if mode == "stacked":
        drafter = (os.environ.get("DRAFTER") or os.environ.get("HTR_DRAFTER") or ("dualsam" if args.runtime == ROOT / "runtime" else "ngram")).strip().lower()
        if drafter not in ("ngram", "dualsam"):
            raise ValueError(f"Unknown drafter {drafter!r}. Expected ngram or dualsam.")
        os.environ["HTR_DRAFTER"] = drafter

    sys.path.insert(0, str(args.runtime / "src"))
    import qwen4_runner as runner

    # generate_stream accepts None here and still performs native MTP.
    # Skip building either lookup drafter in MTP-only runs.
    no_suffix = (
        (patch.object(runner, "make_suffix_drafter", return_value=None)
         if hasattr(runner, "make_suffix_drafter")
         else patch.object(runner.NgramIndex, "draft", return_value=[]))
        if mode == "mtp"
        else nullcontext()
    )
    with no_suffix:
        model = runner.Qwen4NpuModel(
            ROOT / "model", repo_root=args.runtime, max_seq=max_seq,
            ple_cache_bytes=args.ple_cache_mb * 1024**2, prefix_cache_bytes=prefix_cache_mb * 1024**2,
            lm_mode=args.lm_mode, enable_mtp=mode != "base",
        )
        try:
            if mode != "base" and not model.mtp_enabled:
                raise RuntimeError("The benchmark requires the native MTP sidecar.")
            yield model, drafter
        finally:
            model.close()


def counter_delta(before, after, mode):
    row = {
        key: value - before[key]
        for key, value in after.items()
        if type(value) is int
        and (key in EXTRA_COUNTERS or key.startswith(COUNTER_PREFIXES))
        and key != "prefix_cache_entries"
    }
    for key in ("ple_time_s", "ple_ssd_mb_read", "ple_lookups", "ple_misses", "ple_ssd_runs"):
        if key in before and key in after:
            row[key] = round(after[key] - before[key], 4)
    if mode == "mtp":
        suffix_deltas = {key: value for key, value in row.items() if key.startswith(SUFFIX_PREFIXES)}
        if not {"ngram_attempts", "ngram_drafted", "ngram_accepted"} <= suffix_deltas.keys():
            raise RuntimeError("Could not verify the suffix drafter counters.")
        if any(suffix_deltas.values()):
            raise RuntimeError(f"MTP-only benchmark produced suffix drafter activity: {suffix_deltas}")
    return row


def sample(model, drafter, args, workloads, kind, index, warmup):
    _, ids = model.protocol.render_prompt(workloads[kind], enable_thinking=False)
    before = model.get_stats()
    started = time.time()
    stream = model.generate_stream(
        ids, max_tokens=args.max_tokens, temperature=0.0, seed=42,
        use_spec=args.mode != "base", mtp_k=args.mtp_k, mtp_min_margin=args.margin,
    )
    first = next(stream, None)
    if first is None:
        raise RuntimeError(f"No tokens generated for {kind}, sample {index}.")
    # Read once at the prefill/decode boundary, then exclude the read from decode time.
    at_first = time.perf_counter()
    after_prefill = model.get_stats()
    stats_overhead = time.perf_counter() - at_first
    events = [first, *stream]
    after = model.get_stats()
    row = counter_delta(before, after, args.mode)
    row.update({f"{key}_decode": round(after[key] - after_prefill[key], 4)
                for key in ("ple_time_s", "ple_ssd_mb_read", "ple_ssd_runs") if key in after})
    emitted = [event["token_id"] for event in events]
    prefill = events[0]["prefill_s"]
    decode = max(0.0, events[-1]["decode_s"] - events[0]["decode_s"] - stats_overhead)
    row.update(
        mtp_k=args.mtp_k, margin=args.margin, max_tokens=args.max_tokens, mode=args.mode, drafter=drafter,
        workload=kind, sample=index, warmup=warmup, start_unix=started, end_unix=time.time(),
        lm_mode=args.lm_mode, ple_cache_mb=args.ple_cache_mb, load_s=model.load_time_s, tokens_in=len(ids), tokens_out=len(emitted),
        prefill_s=prefill, prefill_tps=len(ids) / prefill if prefill else None,
        decode_s=decode, decode_tps=(len(emitted) - 1) / decode if decode > 0 else None,
        output_sha256=hashlib.sha256(json.dumps(emitted).encode()).hexdigest(),
        output_text=model.protocol.decode(emitted),
    )
    print(json.dumps(row), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["base", "mtp", "stacked"])
    parser.add_argument("--samples", type=nonnegative_int, default=3)
    add_generation_args(parser)
    parser.add_argument("--workload", choices=(*WORKLOADS, "capital", "xdna", "long", "long4096"), action="append")
    parser.add_argument("--no-warmup", action="store_true")
    args = parser.parse_args()
    validate_generation_args(parser, args)
    workloads = WORKLOADS | {
        "capital": [{"role": "user", "content": "What is the capital of the Netherlands? Answer in one word."}],
        "xdna": [{"role": "user", "content": "Explain what an AMD XDNA2 NPU is in two crisp sentences."}],
        "long": [{"role": "user", "content": "\n".join(
            f"Log entry {idx}: storage and memory tests passed." for idx in range(130)
        ) + "\nSummarize these synthetic log entries in one sentence."}],
        "long4096": [{"role": "user", "content": "\n".join(
            f"Log entry {idx}: storage and memory tests passed." for idx in range(430)
        ) + "\nSummarize these synthetic log entries in one sentence."}],
    }
    kinds = args.workload or list(WORKLOADS)
    with benchmark_session(args, max_seq=8192 if {"long", "long4096"}.intersection(kinds) else 4096, prefix_cache_mb=0) as (model, drafter):
        if not args.no_warmup:
            for kind in kinds:
                sample(model, drafter, args, workloads, kind, 0, True)
        for index in range(1, args.samples + 1):
            order = kinds if index % 2 else reversed(kinds)
            for kind in order:
                sample(model, drafter, args, workloads, kind, index, False)


if __name__ == "__main__":
    main()
