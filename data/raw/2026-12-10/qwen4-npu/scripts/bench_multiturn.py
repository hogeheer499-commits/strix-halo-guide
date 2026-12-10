"""Multi-turn chat zoals de maker zijn 71,4 tok/s noemt: vier beurten, eerdere antwoorden in de context, prefixcache 3 GiB."""
import argparse, json, sys, time
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'runtime' / 'src'))
from qwen4_runner import NgramIndex, Qwen4NpuModel  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('mode', choices=['mtp', 'stacked'])
ap.add_argument('--rounds', type=int, default=3)
ap.add_argument('--max-tokens', type=int, default=256)
args = ap.parse_args()

TURNS = [
    'I just bought a mini PC with 128 GB of unified memory. What can I do with it for local AI? Keep it short.',
    'Which of those would you start with, and why?',
    'Give me a step-by-step plan for the first evening, as a numbered list.',
    'What are the three most common mistakes people make with that plan?',
]

model = Qwen4NpuModel(root / 'model', repo_root=root / 'runtime', max_seq=8192,
                      ple_cache_bytes=2 * 1024**3, prefix_cache_bytes=3 * 1024**3, lm_mode=2, enable_mtp=True)
try:
    no_lookup = patch.object(NgramIndex, 'draft', return_value=[]) if args.mode == 'mtp' else nullcontext()
    with no_lookup:
        for r in range(args.rounds + 1):
            msgs = []
            for t, text in enumerate(TURNS):
                msgs.append({'role': 'user', 'content': text})
                _, ids = model.protocol.render_prompt(msgs, enable_thinking=False)
                before = model.get_stats()
                started = time.time()
                ev = list(model.generate_stream(ids, max_tokens=args.max_tokens, temperature=0.0, seed=42,
                                                use_spec=True, mtp_k=3))
                after = model.get_stats()
                out = [e['token_id'] for e in ev]
                dec = ev[-1]['decode_s'] - ev[0]['decode_s']
                reply = model.protocol.decode(out)
                msgs.append({'role': 'assistant', 'content': reply})
                row = {k: after[k] - before[k] for k in ('mtp_drafted', 'mtp_accepted', 'ngram_drafted', 'ngram_accepted')}
                row.update(mode=args.mode, round=r, warmup=(r == 0), turn=t + 1, tokens_in=len(ids), tokens_out=len(out),
                           prefill_s=ev[0]['prefill_s'], decode_s=dec,
                           decode_tps=(len(out) - 1) / dec if dec > 0 else None, wall_s=time.time() - started,
                           reply_head=reply[:200])
                print(json.dumps(row), flush=True)
finally:
    model.close()
