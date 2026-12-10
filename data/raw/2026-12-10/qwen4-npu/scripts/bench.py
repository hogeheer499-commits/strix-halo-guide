"""Qwen4 NPU-meetprogramma (HTR-xdna-server, tekst-runner zonder HTTP).

# [redacted]
Uitgangspunten:
- standaard invoerlengtes 512 en 900 (open PR #5 van de runtime: geen prompts boven ~1.000 tokens);
- harde grens: lengtes boven 1000 worden geweigerd;
- --droog bouwt alleen de prompts met de tokenizer en laadt GEEN model en GEEN NPU.

# [redacted]
"""
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'runtime' / 'src'))
from qwen4_runner import NgramIndex, Qwen4ChatProtocol, Qwen4NpuModel  # noqa: E402

MAX_PROMPT = 1000  # open PR #5 van de runtime: geheugenfout boven ~1.1k tokens, eerste ronde eronder blijven

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['base', 'mtp', 'stacked'])
parser.add_argument('--samples', type=int, default=3)
parser.add_argument('--max-tokens', type=int, default=128)
parser.add_argument('--lengths', nargs='+', type=int, default=[512, 900])
parser.add_argument('--workloads', nargs='+', choices=['prose', 'repeat'], default=['prose', 'repeat'])
parser.add_argument('--droog', action='store_true',
                    help='alleen prompts bouwen en tellen; geen model, geen NPU')
args = parser.parse_args()
if max(args.lengths) > MAX_PROMPT:
    parser.error(f'invoerlengte boven {MAX_PROMPT} tokens is in deze ronde niet toegestaan (open PR #5)')

prose = ('A small field station near the Dutch coast recorded wind direction, rain and tidal levels. '
         'The new operator checked measurements, repaired the rain gauge and wrote a daily report. ')
code = ('def status_alpha():\n    return {"status": "ready", "source": "sensor", "phase": "check"}\n'
        'def status_beta():\n    return {"status": "ready", "source": "sensor", "phase": "check"}\n')
workloads = {'prose': (prose, '\nContinue the story with a long, detailed journal entry.\nJournal:\n'),
             'repeat': (code, '\n# Continue the same Python pattern with several more functions.\ndef status_')}
counters = ('npu_dispatches', 'total_prefill_tokens', 'ple_hits', 'ple_misses', 'ple_ssd_mb_read',
            'mtp_attempts', 'mtp_drafted', 'mtp_accepted', 'ngram_attempts', 'ngram_drafted', 'ngram_accepted')
MAX_SEQ = 4096


def build_ids(protocol, kind, size):
    filler, ending = workloads[kind]
    tail = protocol.encode(ending)
    body = protocol.encode(filler * 512)
    assert len(body) >= size > len(tail) and size + args.max_tokens + 1 <= MAX_SEQ
    ids = body[:size - len(tail)] + tail
    assert len(ids) == size
    return ids


if args.droog:
    protocol = Qwen4ChatProtocol(root / 'model')
    for kind in args.workloads:
        for size in args.lengths:
            ids = build_ids(protocol, kind, size)
            print(json.dumps({'droog': True, 'mode': args.mode, 'workload': kind, 'tokens_in': len(ids),
                              'ids_sha256': hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
                              'tail_preview': protocol.decode(ids[-24:])[-80:]}), flush=True)
    sys.exit(0)

model = Qwen4NpuModel(root / 'model', repo_root=root / 'runtime', max_seq=MAX_SEQ,
                      ple_cache_bytes=1024**3, prefix_cache_bytes=0, lm_mode=2,
                      enable_mtp=args.mode != 'base')


def sample(kind, size, index, warmup):
    ids = build_ids(model.protocol, kind, size)
    before = model.get_stats()
    started = time.time()
    events = list(model.generate_stream(ids, max_tokens=args.max_tokens, temperature=0.0,
                                        seed=42, use_spec=args.mode != 'base', mtp_k=3))
    after = model.get_stats()
    if not events:
        raise RuntimeError(f'No generated tokens for {kind}, {size}, {args.mode}')
    emitted = [event['token_id'] for event in events]
    pf = events[0]['prefill_s']
    dec = events[-1]['decode_s'] - events[0]['decode_s']
    row = {key: after[key] - before[key] for key in counters}
    assert row['npu_dispatches'] > 0, 'No NPU dispatches reported'
    row.update(mode=args.mode, workload=kind, sample=index, warmup=warmup, start_unix=started,
               end_unix=time.time(), load_s=model.load_time_s, tokens_in=len(ids), tokens_out=len(emitted),
               prefill_s=pf, prefill_tps=len(ids) / pf, decode_s=dec,
               decode_tps=(len(emitted) - 1) / dec if dec > 0 else None,
               output_sha256=hashlib.sha256(json.dumps(emitted).encode()).hexdigest(),
               output_preview=model.protocol.decode(emitted)[:160])
    print(json.dumps(row), flush=True)


try:
    assert model.mtp_loaded == (args.mode != 'base')
    no_lookup = patch.object(NgramIndex, 'draft', return_value=[]) if args.mode == 'mtp' else nullcontext()
    with no_lookup:
        pairs = [(kind, size) for kind in args.workloads for size in args.lengths]
        for kind, size in pairs:
            sample(kind, size, 0, True)
        for index in range(1, args.samples + 1):
            order = pairs if index % 2 else list(reversed(pairs))
            for kind, size in order:
                sample(kind, size, index, False)
finally:
    model.close()
