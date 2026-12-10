"""Profile one-token Qwen4 decode (published copy; see the README for what was removed)."""
import ctypes as C
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime"
MODEL = ROOT / "model"
sys.path.insert(0, str(RUNTIME / "src"))
from qwen4_runner import Qwen4NpuModel

# Verbatim workload definitions from bench_chat2.py, including the code-edit input.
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

PROFILE = ("ple", "hc", "gdn_linear", "gdn_ssm", "qsa_linear", "qsa_attention",
           "moe_shared", "moe_routed", "lm_head")
STATS = ("total_decode_tokens", "total_prefill_tokens", "npu_dispatches", "ple_time_s",
         "ple_calls", "ple_lookups", "ple_hits", "ple_misses", "ple_evictions",
         "ple_ssd_runs", "ple_ssd_mb_read", "mtp_drafted", "ngram_drafted")


@dataclass(frozen=True)
class Setting:
    name: str
    resident: int = 1
    gdn: int = 4
    qsa: int = 3
    w13: int = 1
    w2: int = 0
    screen: int = 1
    tier0: int = 1


BASE = Setting("default")
VARIANTS = (
    Setting("tier0_off", tier0=0),
    Setting("screen_off", screen=0),
    Setting("old_dense_split", gdn=6, qsa=4),
    Setting("old_split_full_head", gdn=6, qsa=4, screen=0),
    Setting("gdn6_only", gdn=6),
    Setting("qsa4_only", qsa=4),
    Setting("routed_w13_none", w13=0),
    Setting("routed_w13_full", w13=2),
    Setting("routed_w2_one", w2=1),
    Setting("resident_off", resident=0),
)


def bind(model):
    # These C exports have no high-level Python setter in c7a6d9b.
    signatures = {
        "q4_engine_set_res_dec": [C.c_int] * 6,
        "q4_engine_set_res_moe": [C.c_int] * 2,
        "q4_engine_set_lm_screen": [C.c_int] * 3 + [C.c_float, C.c_int],
        "q4_engine_set_lm_screen_tier0": [C.c_int, C.c_float],
        "q4_engine_get_lm_screen_stats": [C.POINTER(C.c_uint64)],
        "q4_engine_get_lm_screen_tier0_stats": [C.POINTER(C.c_uint64)],
        "q4_engine_get_prof": [C.POINTER(C.c_double)],
        "q4_engine_reset_prof": [],
    }
    for name, args in signatures.items():
        fn = getattr(model.lib, name)
        fn.argtypes = [C.c_void_p, *args]
        fn.restype = None


def configure(model, case):
    model.lib.q4_engine_set_res_dec(model.eng, case.resident, case.gdn, case.qsa, 1, 128, 1)
    model.lib.q4_engine_set_res_moe(model.eng, case.w13, case.w2)
    model.lib.q4_engine_set_lm_screen(model.eng, case.screen, -1, -1, -1.0, -1)
    model.lib.q4_engine_set_lm_screen_tier0(model.eng, case.tier0, -1.0)


def counters(model):
    data = model.get_stats()
    out = {k: data[k] for k in STATS}
    ple = (C.c_uint64 * 18)()
    ple_s = C.c_double()
    model.lib.q4_engine_get_stats(model.eng, ple, None, C.byref(ple_s))
    out.update(ple_time_raw_s=ple_s.value, ple_file_bytes=ple[10], ple_io_calls=ple[13],
               ple_io_runs=ple[14], ple_io_cold_runs=ple[15], ple_io_pool_dispatches=ple[16])
    screen = (C.c_uint64 * 3)()
    tier = (C.c_uint64 * 2)()
    model.lib.q4_engine_get_lm_screen_stats(model.eng, screen)
    model.lib.q4_engine_get_lm_screen_tier0_stats(model.eng, tier)
    out.update(screen_calls=screen[0], screen_fallbacks=screen[1], screen_blocks=screen[2],
               tier0_hits=tier[0], tier0_misses=tier[1])
    return out


def emit(log, kind, **data):
    print(json.dumps({"kind": kind, **data}, allow_nan=False, ensure_ascii=False), file=log, flush=True)


def token_hash(ids):
    return hashlib.sha256(json.dumps(ids).encode()).hexdigest()


def phases_per_step(model, steps):
    profile = (C.c_double * 9)()
    model.lib.q4_engine_get_prof(model.eng, profile)
    return {name: 1000 * seconds / steps for name, seconds in zip(PROFILE, profile)}


def natural(model, log, case, prompt, ids, sample):
    configure(model, case)
    before = model.get_stats()
    start = time.time()
    stream = model.generate_stream(ids, max_tokens=256, temperature=0.0, seed=42,
                                   use_spec=False, mtp_k=0, slot_id=0)
    first = next(stream, None)
    if first is None:
        raise RuntimeError(f"No first output token for {prompt}")
    pause_start = time.perf_counter()
    boundary = counters(model)
    model.lib.q4_engine_reset_prof(model.eng)
    decode_start_unix = time.time()
    resume = time.perf_counter()
    events = list(stream)
    profiled_s = time.perf_counter() - resume
    end = time.time()
    after = counters(model)
    if not events:
        raise RuntimeError(f"No measurable continuation for {prompt}")
    tokens = [first["token_id"], *(event["token_id"] for event in events)]
    raw_s = events[-1]["decode_s"] - first["decode_s"]
    pause_s = resume - pause_start
    elapsed = raw_s - pause_s
    d = {k: after[k] - v for k, v in boundary.items()}
    steps = d["total_decode_tokens"]
    terminal = steps - len(events)
    if terminal not in (0, 1) or d["total_prefill_tokens"] or d["ngram_drafted"] or d["mtp_drafted"]:
        raise RuntimeError(f"Unexpected natural decode counters for {prompt}: {d}")
    phase = phases_per_step(model, steps)
    emit(log, "generation", setting=case.name, sample=sample, warmup=sample == 0, prompt=prompt,
         start_unix=start, end_unix=end, tokens_in=len(ids), tokens_out=len(tokens),
         prefill_s=first["prefill_s"], decode_s=elapsed, decode_tps=len(events) / elapsed,
         raw_stream_decode_s=raw_s, snapshot_pause_s=pause_s, decode_start_unix=decode_start_unix,
         profile_steps=steps, profiled_terminal_steps=terminal, profiled_wall_ms_per_step=1000 * profiled_s / steps,
         phase_ms_per_step=phase, unassigned_ms_per_step=1000 * profiled_s / steps - sum(phase.values()),
         delta=d, ple_wait_convert_ms_per_step=1000 * d["ple_time_raw_s"] / steps,
         dispatches_including_prefill=after["npu_dispatches"] - before["npu_dispatches"],
         output_sha256=token_hash(tokens), output_text=model.protocol.decode(tokens))
    return tokens


def replay(model, log, case, label, prompt, ids, ref, round_no):
    # Prefill always uses identical settings. Each variant receives identical next-token inputs,
    # even if its predicted token would make its natural continuation diverge.
    configure(model, BASE)
    model.reset(0)
    first, _ = model.forward(ids, slot_id=0, return_logits=False)
    configure(model, case)
    before = counters(model)
    model.lib.q4_engine_reset_prof(model.eng)
    predictions = []
    step_ms = []
    start = time.time()
    t0 = time.perf_counter_ns()
    mark = t0
    for tok in ref[:-1]:
        predicted, _ = model.forward([tok], slot_id=0, return_logits=False, reuse_buf=True)
        predictions.append(predicted)
        now = time.perf_counter_ns()
        step_ms.append((now - mark) / 1e6)
        mark = now
    elapsed_ms = (mark - t0) / 1e6
    end = time.time()
    after = counters(model)
    d = {k: after[k] - v for k, v in before.items()}
    steps = len(predictions)
    phase = phases_per_step(model, steps)
    wall = elapsed_ms / steps
    problems = []
    if d["total_decode_tokens"] != steps or d["total_prefill_tokens"] or d["mtp_drafted"] or d["ngram_drafted"]:
        problems.append("decode window or speculation counters")
    if d["npu_dispatches"] != steps * case.resident:
        problems.append("resident dispatch count")
    if d["screen_calls"] != steps * case.screen:
        problems.append("target screen calls")
    if d["tier0_hits"] + d["tier0_misses"] != steps * case.screen * case.tier0:
        problems.append("tier0 attempts")
    emit(log, "replay", round=round_no, setting=label, config=asdict(case), prompt=prompt,
         start_unix=start, end_unix=end, tokens_in=len(ids), steps=steps,
         reference_sha256=token_hash(ref), prefill_argmax=first, reference_first=ref[0],
         ms_per_step=wall, steps_per_s=1000 / wall, step_p50_ms=median(step_ms),
         step_p95_ms=sorted(step_ms)[(95 * steps + 99) // 100 - 1],
         phase_ms_per_step=phase, unassigned_ms_per_step=wall - sum(phase.values()),
         delta=d, ple_wait_convert_ms_per_step=1000 * d["ple_time_raw_s"] / steps,
         dispatches_per_step=d["npu_dispatches"] / steps,
         greedy_predictions=predictions, unequal_to_reference=sum(a != b for a, b in zip(predictions, ref[1:])),
         counter_problems=problems)
    if problems:
        raise RuntimeError(f"{label} / {prompt}: {', '.join(problems)}")
    return wall, predictions


def run(log):
    model = Qwen4NpuModel(MODEL, repo_root=RUNTIME, max_seq=4096, ple_cache_bytes=2 * 1024**3,
                          prefix_cache_bytes=0, lm_mode=2, enable_mtp=False)
    try:
        bind(model)
        if model.mtp_loaded or model.dense_bpw != 5.0:
            raise RuntimeError("The test requires base mode and the SO4-K5 backbone")
        prompts = {k: model.protocol.render_prompt(v, enable_thinking=False)[1] for k, v in WORKLOADS.items()}
        env_keys = ("OMP_NUM_THREADS", "OMP_PROC_BIND", "OMP_PLACES", "GOMP_SPINCOUNT",
                    "OPENBLAS_NUM_THREADS", "PLE_GATHER_NOWAIT_MAX", "PLE_GATHER_SPIN_ITERS",
                    "PLE_GATHER_MAX_THREADS", "HTR_PLE_ROW_CACHE_BYTES", "HTR_PLE_UMA",
                    "HTR_TGT_LM_SCREEN", "HTR_TGT_LM_TIER0", "TOKENIZERS_PARALLELISM",
                    "HF_HUB_OFFLINE", "ROCR_VISIBLE_DEVICES", "HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES")
        emit(log, "setup", engine_commit="c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c",
             load_s=model.load_time_s,
             engine_so_sha256=hashlib.sha256((RUNTIME / "libqwen4_so4.so").read_bytes()).hexdigest(),
             env={k: os.getenv(k) for k in env_keys}, tokens_in={k: len(v) for k, v in prompts.items()})
        references = {}
        for sample in range(4):
            order = list(prompts) if sample != 2 else list(reversed(prompts))
            for k in order:
                tokens = natural(model, log, BASE, k, prompts[k], sample)
                if sample == 0:
                    references[k] = tokens[:97]
                    emit(log, "reference", prompt=k, token_ids=references[k], sha256=token_hash(references[k]))

        gains = {case.name: [] for case in VARIANTS}
        for round_no in (1, 2):
            order = VARIANTS if round_no == 1 else tuple(reversed(VARIANTS))
            names = list(prompts) if round_no == 1 else list(reversed(prompts))
            measured = {}
            sequence = [(BASE, "default_open")] + [(case, case.name) for case in order] + [(BASE, "default_close")]
            for case, label in sequence:
                measured[label] = {}
                for k in names:
                    measured[label][k] = replay(model, log, case, label, k, prompts[k], references[k], round_no)
            for k in names:
                full_predictions = measured["screen_off"][k][1]
                mismatch_counts = {
                    label: sum(a != b for a, b in zip(records[k][1], full_predictions))
                    for label, records in measured.items()
                }
                emit(log, "paired_tokens", round=round_no, prompt=k, steps=len(full_predictions),
                     mismatches_to_screen_off=mismatch_counts)
            for case in VARIANTS:
                for k in names:
                    a, b = measured["default_open"][k][0], measured["default_close"][k][0]
                    # Require each candidate to beat the faster control by more than their spread.
                    gains[case.name].append(min(a, b) - measured[case.name][k][0] - abs(a - b))
        eligible = [case for case in VARIANTS if case.resident and min(gains[case.name]) > 0]
        winner = max(eligible, key=lambda case: median(gains[case.name]), default=None)
        emit(log, "selection", guarded_ms_gains=gains, selected=winner.name if winner else None)
        if winner:
            for sample in range(4):
                natural_order = list(reversed(prompts)) if sample == 2 else list(prompts)
                for k in natural_order:
                    natural(model, log, winner, k, prompts[k], sample)
    finally:
        model.close()
    emit(log, "complete", selected=winner.name if winner else None)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8") as log:
        run(log)
