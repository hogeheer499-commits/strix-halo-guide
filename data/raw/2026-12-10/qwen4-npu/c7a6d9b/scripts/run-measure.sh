#!/usr/bin/env bash
# LABEL {new|old} ENTRY MODE [NAME=value ...] [-- benchmark options]
# Published copy of the wrapper we ran on December 10, 2026; see ../README.md for every change.
# The order is the same as in our runs: one NPU job at a time (lock file), integrity checks, the read-only
# preflight (at least 45 GiB available, NPU device free), then the benchmark under guard.py, which stops it
# on low memory, rising memory pressure, swap growth, NPU, driver or storage errors, or 90 s without output.
# The environment, time limit, no-new-privileges start and arguments are unchanged.
# Expected folder: runtime/ (c7a6d9b), runtime-0e96acd/ (only for "old"), model/, venv/, scripts/ and a copy
# of build-sha256.txt, all next to each other. Results go to logs/.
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
commit=c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c
if [[ "$release" == old ]]; then
    runtime=$root/runtime-0e96acd
    commit=0e96acddb25afdad437f696809a7ee1e507c330c
else
    [[ "$release" == new ]]
fi
iree=$root/venv/bin/libiree.so
iree_sha=99b699686b7a67dd44e50c1c90b7f0eb4e38cba3d494fec4f5dbcd02a1a72b3c
model=$root/model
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
exec 9>> "$logs/npu.lock"
flock -n 9
[[ ! -e "$logs/stop.txt" ]]
stem=$logs/run-$label
[[ ! -e "$stem.jsonl" && ! -e "$stem.preflight.log" ]]
{
    cd "$runtime"
    printf 'Runtime %s\n' "$commit"
    [[ "$(git rev-parse HEAD)" == "$commit" ]]
    for source in src/qwen4_runner.py src/qwen4_server.py src/qwen4_so4_engine.c src/qwen4_ple_ssd.c; do
        git show "$commit:$source" | cmp - "$source"
    done
    [[ -s "$model/manifest_qwen4.json" && -s "$model/ple_ssd_manifest.json" ]]
    printf '%s  %s\n' "$iree_sha" "$iree" | sha256sum --strict -c
    if [[ "$release" == new ]]; then
        kernels=$(grep -E '^[[:xdigit:]]{64}  kernels/.*[.]xdna$' "$root/build-sha256.txt")
    else
        kernels=$(git ls-tree -r "$commit" -- kernels | awk '$4 ~ /[.]xdna$/ {print $3 "  " $4}' |
            while read -r object path; do printf '%s  %s\n' "$(git cat-file blob "$object" | sha256sum | cut -d' ' -f1)" "$path"; done)
    fi
    [[ "$(wc -l <<< "$kernels")" -eq "$(find kernels -name '*.xdna' -type f | wc -l)" ]]
    sha256sum --strict -c <<< "$kernels"
    needed=$(readelf -d libxdna_hal.so | sed -n 's/.*(NEEDED).*\[\(.*libiree[.]so\)\]$/\1/p')
    [[ -n "$needed" && "$(readlink -f "$needed")" == "$(readlink -f "$iree")" ]]
    readelf -d libqwen4_so4.so | grep -F '(RUNPATH)' | grep -F '[$ORIGIN]'
    sha256sum libxdna_hal.so libqwen4_so4.so libqwen4_ple_ssd.so
    sha256sum "$work/$benchmark" "$work/guard.py" "$work/preflight.sh" "$work/run-measure.sh"
    readelf -d libxdna_hal.so libqwen4_so4.so libqwen4_ple_ssd.so "$iree"
} > "$stem.integrity.log" 2>&1
bash "$work/preflight.sh" "$stem.preflight.log"
printf '%s start %s %s %s\n' "$(date -Is)" "$label" "$release" "$mode" >> "$logs/run-log.txt"
rc=0
cd "$root"
/usr/bin/python3 -IB "$work/guard.py" "$stem" \
    /usr/bin/timeout --signal=TERM --kill-after=15s 1500 \
    /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 \
    OMP_NUM_THREADS=16 OMP_PROC_BIND=close OMP_PLACES=cores GOMP_SPINCOUNT=300000 OPENBLAS_NUM_THREADS=1 \
    PLE_GATHER_NOWAIT_MAX=256 PLE_GATHER_SPIN_ITERS=0 PLE_GATHER_MAX_THREADS=16 HTR_PLE_ROW_CACHE_BYTES=2147483648 \
    HTR_PLE_UMA=0 HTR_PLE_UMA_WARM=0 HTR_PLE_FP8G=0 HTR_SAM_RING=0 HTR_NPU_PF_MOE_HEAD_MIN_CC=0 \
    TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES= \
    "${overrides[@]}" HOME="$work/home" TMPDIR="$work/tmp" \
    /usr/bin/setpriv --no-new-privs "$root/venv/bin/python" -IB -u "$work/$benchmark" "$mode" --runtime "$runtime" "$@" \
    2> "$stem.guard.log" || rc=$?
printf '%s end %s exit %s\n' "$(date -Is)" "$label" "$rc" >> "$logs/run-log.txt"
if (( rc != 0 )); then
    printf '%s %s exit %s\n' "$(date -Is)" "$label" "$rc" > "$logs/stop.txt"
fi
exit "$rc"
