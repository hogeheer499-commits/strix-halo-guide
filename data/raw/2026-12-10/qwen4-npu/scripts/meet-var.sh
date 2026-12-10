#!/usr/bin/env bash
# Variant van ronde 3: $1 = label, $2 = stand, rest = extra/afwijkende omgevingsvariabelen (NAAM=waarde).
set -u
P=.
H=$P/avondplan/home
label=$1; m=$2; shift 2
echo "$(date -Is) start variant $label $m ($*; energiestand $(powerprofilesctl get))" >> $P/logs/avond/verloop.txt
( cd $P && /usr/bin/timeout --signal=TERM --kill-after=15s 1500 /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$H" TMPDIR="$H" \
  OMP_NUM_THREADS=16 OMP_PROC_BIND=close OMP_PLACES=cores GOMP_SPINCOUNT=300000 OPENBLAS_NUM_THREADS=1 \
  PLE_GATHER_NOWAIT_MAX=256 PLE_GATHER_SPIN_ITERS=0 PLE_GATHER_MAX_THREADS=16 HTR_PLE_ROW_CACHE_BYTES=2147483648 \
  TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES= \
  "$@" /usr/bin/setpriv --no-new-privs $P/venv/bin/python -IB $P/${BENCH:-bench_chat2.py} $m ${EXTRA:-} ) \
  > $P/logs/avond/r3-$label-$m.jsonl 2> $P/logs/avond/r3-$label-$m.stderr
rc=$?
echo "$(date -Is) einde variant $label $m: exit $rc, $(grep -c '^{' $P/logs/avond/r3-$label-$m.jsonl) regels" >> $P/logs/avond/verloop.txt
exit $rc
