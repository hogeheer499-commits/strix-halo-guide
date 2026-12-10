"""Four-turn Qwen4 chat benchmark using direct generation with full prefill per turn."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

# Isolated Python omits the entry script's directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_chat import (
    add_generation_args, benchmark_session, counter_delta, nonnegative_int,
    validate_generation_args,
)

TURNS = [
    'I just bought a mini PC with 128 GB of unified memory. What can I do with it for local AI? Keep it short.',
    'Which of those would you start with, and why?',
    'Give me a step-by-step plan for the first evening, as a numbered list.',
    'What are the three most common mistakes people make with that plan?',
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["mtp", "stacked"])
    parser.add_argument("--rounds", type=nonnegative_int, default=3)
    parser.add_argument(
        "--prefix-cache-mb", type=nonnegative_int, default=3072,
        help="snapshot budget in MiB; direct generate_stream resets the slot and does not use it",
    )
    add_generation_args(parser)
    args = parser.parse_args()
    validate_generation_args(parser, args)

    with benchmark_session(args, max_seq=8192, prefix_cache_mb=args.prefix_cache_mb) as (model, drafter):
        for index in range(args.rounds + 1):
            messages = []
            for turn, prompt in enumerate(TURNS, start=1):
                messages.append({"role": "user", "content": prompt})
                _, ids = model.protocol.render_prompt(messages, enable_thinking=False)
                before = model.get_stats()
                started = time.time()
                events = list(model.generate_stream(
                    ids, max_tokens=args.max_tokens, temperature=0.0, seed=42,
                    use_spec=True, mtp_k=args.mtp_k, mtp_min_margin=args.margin,
                ))
                after = model.get_stats()
                row = counter_delta(before, after, args.mode)
                if not events:
                    raise RuntimeError(f"No tokens generated for round {index}, turn {turn}.")
                emitted = [event["token_id"] for event in events]
                decode = events[-1]["decode_s"] - events[0]["decode_s"]
                reply = model.protocol.decode(emitted)
                messages.append({"role": "assistant", "content": reply})
                row.update(
                    mode=args.mode, drafter=drafter, mtp_k=args.mtp_k, margin=args.margin, max_tokens=args.max_tokens,
                    prefix_cache_mb=args.prefix_cache_mb, round=index, warmup=(index == 0),
                    turn=turn, tokens_in=len(ids), tokens_out=len(emitted),
                    prefill_s=events[0]["prefill_s"], decode_s=decode,
                    decode_tps=(len(emitted) - 1) / decode if decode > 0 else None,
                    wall_s=time.time() - started, start_unix=started, end_unix=time.time(),
                    output_sha256=hashlib.sha256(json.dumps(emitted).encode()).hexdigest(),
                    output_text=reply,
                )
                print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
