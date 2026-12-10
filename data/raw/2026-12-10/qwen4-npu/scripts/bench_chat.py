"""Chat-meting: zelfde model-instellingen als bench.py, maar met echte vragen via het chatsjabloon.

Reden: de doorlooptekst-prompts van bench.py lieten het model in een herhaallus vallen,
waardoor MTP en stacked onrealistisch veel gokken goed hadden.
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
args = ap.parse_args()

PROMPTS = {
    'uitleg': 'Explain to a beginner how a mini PC with unified memory can run a large language model locally. Use three short paragraphs.',
    'code': 'Write a Python function that parses a log file with lines like "2026-12-09 17:01:43 WARN disk 91%" and returns a list of dicts with timestamp, level, component and value. Include a short docstring.',
    'samenvatting': 'Summarize the trade-offs between running an AI model on an NPU versus on an integrated GPU in a laptop, as a bulleted list of six points.',
}

model = Qwen4NpuModel(root / 'model', repo_root=root / 'runtime', max_seq=4096,
                      ple_cache_bytes=1024**3, prefix_cache_bytes=0, lm_mode=2,
                      enable_mtp=args.mode != 'base')
counters = ('npu_dispatches', 'mtp_drafted', 'mtp_accepted', 'ngram_drafted', 'ngram_accepted')


def sample(kind, index, warmup):
    _, ids = model.protocol.render_prompt([{'role': 'user', 'content': PROMPTS[kind]}], enable_thinking=False)
    before = model.get_stats()
    started = time.time()
    events = list(model.generate_stream(ids, max_tokens=args.max_tokens, temperature=0.0,
                                        seed=42, use_spec=args.mode != 'base', mtp_k=3))
    after = model.get_stats()
    emitted = [e['token_id'] for e in events]
    pf = events[0]['prefill_s']
    dec = events[-1]['decode_s'] - events[0]['decode_s']
    row = {k: after[k] - before[k] for k in counters}
    text = model.protocol.decode(emitted)
    row.update(mode=args.mode, workload=kind, sample=index, warmup=warmup, start_unix=started, end_unix=time.time(),
               load_s=model.load_time_s, tokens_in=len(ids), tokens_out=len(emitted), prefill_s=pf,
               decode_s=dec, decode_tps=(len(emitted) - 1) / dec if dec > 0 else None,
               output_sha256=hashlib.sha256(json.dumps(emitted).encode()).hexdigest(), output_text=text)
    print(json.dumps(row), flush=True)


try:
    no_lookup = patch.object(NgramIndex, 'draft', return_value=[]) if args.mode == 'mtp' else nullcontext()
    with no_lookup:
        for kind in PROMPTS:
            sample(kind, 0, True)
        for i in range(1, args.samples + 1):
            for kind in (PROMPTS if i % 2 else reversed(list(PROMPTS))):
                sample(kind, i, False)
finally:
    model.close()
