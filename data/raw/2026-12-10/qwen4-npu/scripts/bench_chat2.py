"""Ronde 3: werklasten zoals de maker ze noemt (chat met MTP, code-edit met stacked n-gram+MTP), plus base.

Zelfde model-instellingen als de maker-server: ple_cache 2 GiB, lm_mode 2.
"""
import argparse, hashlib, json, sys, time
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'runtime' / 'src'))
from qwen4_runner import NgramIndex, Qwen4NpuModel  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('mode', choices=['base', 'mtp', 'stacked'])
ap.add_argument('--samples', type=int, default=3)
ap.add_argument('--max-tokens', type=int, default=256)
ap.add_argument('--mtp-k', type=int, default=3)
ap.add_argument('--margin', type=float, default=1.2)
args = ap.parse_args()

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

model = Qwen4NpuModel(root / 'model', repo_root=root / 'runtime', max_seq=4096,
                      ple_cache_bytes=2 * 1024**3, prefix_cache_bytes=0, lm_mode=2,
                      enable_mtp=args.mode != 'base')
counters = ('npu_dispatches', 'mtp_drafted', 'mtp_accepted', 'ngram_drafted', 'ngram_accepted')


def sample(kind, index, warmup):
    _, ids = model.protocol.render_prompt(WORKLOADS[kind], enable_thinking=False)
    before = model.get_stats()
    started = time.time()
    events = list(model.generate_stream(ids, max_tokens=args.max_tokens, temperature=0.0,
                                        seed=42, use_spec=args.mode != 'base', mtp_k=args.mtp_k, mtp_min_margin=args.margin))
    after = model.get_stats()
    emitted = [e['token_id'] for e in events]
    pf = events[0]['prefill_s']
    dec = events[-1]['decode_s'] - events[0]['decode_s']
    row = {k: after[k] - before[k] for k in counters}
    row.update(mtp_k=args.mtp_k, margin=args.margin, mode=args.mode, workload=kind, sample=index, warmup=warmup, start_unix=started, end_unix=time.time(),
               load_s=model.load_time_s, tokens_in=len(ids), tokens_out=len(emitted), prefill_s=pf,
               prefill_tps=len(ids) / pf if pf else None, decode_s=dec,
               decode_tps=(len(emitted) - 1) / dec if dec > 0 else None,
               output_sha256=hashlib.sha256(json.dumps(emitted).encode()).hexdigest(),
               output_text=model.protocol.decode(emitted))
    print(json.dumps(row), flush=True)


try:
    no_lookup = patch.object(NgramIndex, 'draft', return_value=[]) if args.mode == 'mtp' else nullcontext()
    with no_lookup:
        for kind in WORKLOADS:
            sample(kind, 0, True)
        for i in range(1, args.samples + 1):
            for kind in (WORKLOADS if i % 2 else reversed(list(WORKLOADS))):
                sample(kind, i, False)
finally:
    model.close()
