"""Vat de avondmeting samen uit de ruwe JSONL-logs. Leest alleen, schrijft naar stdout.

Gebruik: python3 -I analyse_avond.py ./logs/avond
# [redacted]
"""
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
import sys

logdir = Path(sys.argv[1])


def rows(name):
    path = logdir / name
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')]


def stat(values):
    values = [v for v in values if v is not None]
    if not values:
        return 'geen data'
    return f'mediaan {median(values):.2f} · laagste {min(values):.2f} · hoogste {max(values):.2f} · n={len(values)}'


print('## NPU (alleen niet-opwarmruns)')
for name in ('npu-base.jsonl', 'npu-mtp.jsonl', 'npu-stacked.jsonl', 'npu-referentie.jsonl', 'npu-overlap.jsonl'):
    groups = defaultdict(list)
    for r in rows(name):
        if not r.get('warmup'):
            groups[(r['mode'], r['workload'], r['tokens_in'])].append(r)
    for (mode, workload, size), rs in sorted(groups.items()):
        hashes = {r['output_sha256'] for r in rs}
        drafted = sum(r.get('mtp_drafted', 0) + r.get('ngram_drafted', 0) for r in rs)
        accepted = sum(r.get('mtp_accepted', 0) + r.get('ngram_accepted', 0) for r in rs)
        print(f'{name} · {mode} · {workload} · {size} tokens in')
        print(f'  prefill tok/s: {stat([r["prefill_tps"] for r in rs])}')
        print(f'  decode  tok/s: {stat([r["decode_tps"] for r in rs])}')
        print(f'  nieuwe tokens: {[r["tokens_out"] for r in rs]} · verschillende uitvoer-hashes: {len(hashes)}'
              f' · voorgesteld/aanvaard: {drafted}/{accepted}')

print('\n## GPU (eigen llama-server, decode tok/s per aanvraag)')
for name in ('gpu-solo-voor.jsonl', 'gpu-solo-na.jsonl'):
    print(f'{name}: {stat([r.get("decode_tps") for r in rows(name)])}')

npu = rows('npu-overlap.jsonl')
gpu = rows('gpu-overlap.jsonl')
if npu and gpu:
    lo, hi = min(r['start_unix'] for r in npu), max(r['end_unix'] for r in npu)
    inside = [r for r in gpu if r['start_unix'] >= lo and r['end_unix'] <= hi]
    print(f'\n## Overlap: NPU actief van {lo:.0f} tot {hi:.0f} ({hi - lo:.0f} s)')
    print(f'GPU-aanvragen volledig binnen dat venster: {stat([r.get("decode_tps") for r in inside])}')
    if not inside:
        print('LET OP: lege overlap, geen vergelijkend cijfer gebruiken.')
else:
    print('\n## Overlap: (nog) geen gegevens')
