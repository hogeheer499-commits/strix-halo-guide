#!/usr/bin/env bash
# Chat-meting op de NPU, zelfde schone omgeving als meet-npu.sh (stand geen).
set -u
P=.
H=$P/avondplan/home
for m in base mtp stacked; do
  echo "$(date -Is) start chat $m" >> $P/logs/avond/verloop.txt
  ( cd $P && /usr/bin/timeout --signal=TERM --kill-after=15s 1500 /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$H" TMPDIR="$H" \
    OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 PLE_GATHER_MAX_THREADS=8 TOKENIZERS_PARALLELISM=false \
    HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= \
    /usr/bin/setpriv --no-new-privs $P/venv/bin/python -IB $P/bench_chat.py $m ) \
    > $P/logs/avond/chat-$m.jsonl 2> $P/logs/avond/chat-$m.stderr
  rc=$?
  echo "$(date -Is) einde chat $m: exit $rc, $(grep -c '^{' $P/logs/avond/chat-$m.jsonl) regels, kernel: $(journalctl -k --since '-30 min' | grep -ciE 'amdxdna.*(error|fail|timeout)')" >> $P/logs/avond/verloop.txt
  [ $rc -eq 0 ] || exit $rc
done
