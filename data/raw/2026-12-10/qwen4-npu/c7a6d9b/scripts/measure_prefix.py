"""Measure four sequential text requests via the pinned Qwen4 scheduler, without HTTP."""

import argparse
import ast
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_chat import ROOT, add_generation_args, counter_delta, nonnegative_int, validate_generation_args
from measure_multiturn import TURNS


def load_scheduler(path):
    """Reuse the reviewed server's two scheduler classes, without its HTTP/vision modules."""
    wanted = {"_GenRequest", "Qwen4Scheduler"}
    tree = ast.parse(path.read_text(), filename=str(path))
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name in wanted]
    if {node.name for node in classes} != wanted:
        raise RuntimeError("Pinned scheduler definitions are missing")
    module = types.ModuleType("qwen4_measure_scheduler")
    sys.modules[module.__name__] = module
    exec(
        "from __future__ import annotations\n"
        "import asyncio, os, threading, time, traceback\n"
        "from collections import deque\n"
        "from dataclasses import dataclass, field\n"
        "from typing import Any\n"
        "import numpy as np\n"
        "from qwen4_runner import Q4_MAX_SLOTS, BoundedSAM, DualSAMDrafter, NgramIndex, "
        "Qwen4NpuModel, draft_ngram_tokens, make_suffix_drafter, sample_token\n",
        module.__dict__,
    )
    future = next(node for node in tree.body
                  if isinstance(node, ast.ImportFrom) and node.module == "__future__")
    scheduler_tree = ast.Module(body=[future, *classes], type_ignores=[])
    exec(compile(scheduler_tree, str(path), "exec"), module.__dict__)
    return module


async def run_chat(module, args, results):
    class MeasuredScheduler(module.Qwen4Scheduler):
        def _emit(self, req, kind, payload):
            if kind in {"delta", "done"}:
                results[kind].append(time.perf_counter())
            super()._emit(req, kind, payload)

    drafter = "none" if args.mode == "mtp" else os.environ.get("DRAFTER", "dualsam")
    os.environ["HTR_DRAFTER"] = "ngram" if drafter == "none" else drafter
    # The server always constructs a drafter object. Preserve its normal call path
    # and empty the old drafter's proposals in this process only.
    drafter_method = module.NgramIndex.draft
    if args.mode == "mtp":
        module.NgramIndex.draft = lambda *unused_args, **unused_kwargs: []
    prefix_cache_bytes = args.prefix_cache_mb * 1024**2
    scheduler = MeasuredScheduler(
        str(ROOT / "model"), str(args.runtime), max_seq=8192, max_batch=1,
        prefix_cache_bytes=prefix_cache_bytes, ple_cache_bytes=args.ple_cache_mb * 1024**2,
        lm_mode=args.lm_mode, mtp_k=args.mtp_k, mtp_min_margin=args.margin,
    )
    try:
        model = scheduler.wait_ready()
        if not model.mtp_enabled or scheduler._sam_ring is not None:
            raise RuntimeError("MTP sidecar required and shared SAM ring must be off")
        loop = asyncio.get_running_loop()
        mtp_step = model.mtp_spec_step_greedy

        def count_presets(*step_args, **step_options):
            results["preset_tokens"] += len(step_options.get("preset_draft") or ())
            return mtp_step(*step_args, **step_options)

        model.mtp_spec_step_greedy = count_presets
        for index in range(args.rounds + 1):
            messages = []
            for turn, prompt in enumerate(TURNS, start=1):
                messages.append({"role": "user", "content": prompt})
                _, ids = model.protocol.render_prompt(messages, enable_thinking=False)
                before = model.get_stats()
                results.clear()
                results.update(delta=[], done=[], preset_tokens=0)
                started = time.time()
                started_monotonic = time.perf_counter()
                req = scheduler.submit(
                    f"{index}-{turn}", ids, args.max_tokens, temperature=0.0, top_p=0.95,
                    top_k=20, repetition_penalty=1.0, stop_seqs=[], seed=42, loop=loop,
                )
                while True:
                    kind, payload = await req.queue.get()
                    if kind == "error":
                        raise RuntimeError(payload)
                    if kind == "done":
                        break
                # DONE is emitted before the post-turn snapshot. Wait for that work
                # before reading the counters and submitting the next turn.
                with scheduler._engine_lock:
                    after = model.get_stats()
                row = counter_delta(before, after, args.mode)
                if args.mode == "mtp" and results["preset_tokens"]:
                    raise RuntimeError("MTP-only unexpectedly used a suffix preset")
                if not req.gen_ids or not results["delta"]:
                    raise RuntimeError(f"No tokens generated for round {index}, turn {turn}")
                first = results["delta"][0]
                decode = results["delta"][-1] - first
                reply = payload["text"]
                messages.append({"role": "assistant", "content": reply})
                row.update(
                    mode=args.mode, drafter=drafter, mtp_k=args.mtp_k, margin=args.margin, max_tokens=args.max_tokens,
                    prefix_cache_mb=args.prefix_cache_mb, prefix_cache_entries=after["prefix_cache_entries"],
                    prefix_cache_used_mb=after["prefix_cache_mb"],
                    preset_suffix_proposed=results["preset_tokens"], round=index, warmup=index == 0,
                    turn=turn, tokens_in=len(ids), tokens_out=req.emitted,
                    prefill_s=payload["prefill_ms"] / 1000, decode_s=decode,
                    decode_tps=(req.emitted - 1) / decode if decode > 0 else None,
                    ttft_s=first - started_monotonic,
                    decode_done_s=results["done"][0] - first, finish_reason=payload["finish_reason"],
                    wall_s=time.time() - started, start_unix=started, end_unix=time.time(),
                    output_sha256=hashlib.sha256(json.dumps(req.gen_ids).encode()).hexdigest(),
                    output_text=reply,
                )
                print(json.dumps(row), flush=True)
    finally:
        scheduler.stop()
        module.NgramIndex.draft = drafter_method


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["mtp", "stacked"])
    parser.add_argument("--rounds", type=nonnegative_int, default=7)
    parser.add_argument("--prefix-cache-mb", type=nonnegative_int, default=3072)
    add_generation_args(parser)
    args = parser.parse_args()
    validate_generation_args(parser, args)
    sys.path.insert(0, str(args.runtime / "src"))
    module = load_scheduler(args.runtime / "src" / "qwen4_server.py")
    asyncio.run(run_chat(module, args, {}))


if __name__ == "__main__":
    main()
