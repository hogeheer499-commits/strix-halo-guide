#!/usr/bin/env bash
# LABEL {new|old} ENTRY MODE [NAME=value ...] [-- benchmark options]
# Published copy of the wrapper we ran on December 10, 2026. The environment, the time limit, the
# no-new-privileges start and the arguments are unchanged. Removed for publication: the lock file for
# our shared NPU, the memory guard, the preflight log and the integrity check against our build log.
# Our absolute folder paths became paths relative to this script's folder, and the memory guard's
# output capture became a plain redirect. See ../README.md.
set -euo pipefail
umask 077
work=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$work")
logs=$root/logs
label=$1
release=$2
benchmark=$3
mode=$4
shift 4
[[ "$label" =~ ^[[:alnum:]][[:alnum:]_-]*$ && "$mode" =~ ^(base|mtp|stacked)$ ]]
case "$benchmark" in
    measure_chat.py|measure_multiturn.py|measure_prefix.py) ;;
    *) exit 2 ;;
esac
runtime=$root/runtime
if [[ "$release" == old ]]; then
    runtime=$root/runtime-0e96acd
else
    [[ "$release" == new ]]
fi
overrides=()
while (( $# > 0 )) && [[ "$1" != -- ]]; do
    [[ "$1" =~ ^(HTR_[A-Z0-9_]+|PLE_GATHER_V2_MODE|DRAFTER)=[a-zA-Z0-9_.-]+$ ]]
    case "$1" in
        HTR_TGT_LM_SCREEN_CACHE=*|HTR_SPEC_COST_JSON=*|HTR_MTP_DRAFT_LM_K3=*) exit 2 ;;
    esac
    overrides+=("$1")
    shift
done
if (( $# > 0 )); then shift; fi
mkdir -p "$logs" "$work/home" "$work/tmp"
stem=$logs/run-$label
[[ ! -e "$stem.jsonl" ]]
cd "$root"
/usr/bin/timeout --signal=TERM --kill-after=15s 1500 \
    /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 \
    OMP_NUM_THREADS=16 OMP_PROC_BIND=close OMP_PLACES=cores GOMP_SPINCOUNT=300000 OPENBLAS_NUM_THREADS=1 \
    PLE_GATHER_NOWAIT_MAX=256 PLE_GATHER_SPIN_ITERS=0 PLE_GATHER_MAX_THREADS=16 HTR_PLE_ROW_CACHE_BYTES=2147483648 \
    HTR_PLE_UMA=0 HTR_PLE_UMA_WARM=0 HTR_PLE_FP8G=0 HTR_SAM_RING=0 HTR_NPU_PF_MOE_HEAD_MIN_CC=0 \
    TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES= \
    "${overrides[@]}" HOME="$work/home" TMPDIR="$work/tmp" \
    /usr/bin/setpriv --no-new-privs "$root/venv/bin/python" -IB -u "$work/$benchmark" "$mode" --runtime "$runtime" "$@" \
    > "$stem.jsonl" 2> "$stem.stderr"
