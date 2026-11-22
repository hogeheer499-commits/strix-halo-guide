#!/usr/bin/env bash
# Re-run of the 8-versus-9 parallel-sequence sentinel on 2026-11-12.
# Same command shape as data/raw/2026-07-16/llamacpp-b10034-vulkan-sentinel/run-b10034-sentinel.sh
# in the guide. Two official Ubuntu Vulkan release binaries, interleaved:
#   old = b10034 (the July sentinel binary, as a same-day control)
#   new = b12321 (current official release, after upstream PR 29182)
set -euo pipefail

OUT_DIR=${OUT_DIR:-$(cd "$(dirname "$0")" && pwd)}
BIN_OLD=${BIN_OLD:-~/benchmark-tools/llama-b10034/llama-b10034/llama-batched-bench}
BIN_NEW=${BIN_NEW:-~/benchmark-tools/llama-b12321/llama-b12321/llama-batched-bench}
QWEN30=${QWEN30:-~/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf}
REPEATS=${REPEATS:-3}

hwmon=$(find /sys/class/drm/card*/device/hwmon -mindepth 1 -maxdepth 1 2>/dev/null | while read -r path; do
    [[ -e "$path/temp1_input" && -e "$path/power1_average" ]] && printf '%s\n' "$path"
done | head -n 1)
busy=/sys/class/drm/card1/device/gpu_busy_percent

if [[ -z "$hwmon" ]]; then
    echo "could not locate AMD hwmon telemetry" >&2
    exit 2
fi

run_one() {
    local label=$1
    local bin=$2
    # b12321 no longer accepts --no-mmap; the same setting is now --load-mode none.
    local nommap=$3
    local telemetry="$OUT_DIR/${label}.telemetry.csv"
    local stdout="$OUT_DIR/${label}.jsonl"
    local stderr="$OUT_DIR/${label}.stderr.txt"

    for _ in $(seq 1 240); do
        temp=$(cat "$hwmon/temp1_input")
        (( temp < 50000 )) && break
        sleep 2
    done
    echo "$(date -Is) start $label at ${temp} mC" >> "$OUT_DIR/progress.log"

    printf 'unix_s,temp_edge_mC,ppt_uW,sclk_Hz,gpu_busy_pct\n' > "$telemetry"

    LD_LIBRARY_PATH="$(dirname "$bin")" \
        "$bin" \
        -m "$QWEN30" \
        -c 65536 -ngl 999 -fa on \
        -ctk q4_0 -ctv q4_0 $nommap \
        -npp 512 -ntg 128 -npl 8,9 \
        --output-format jsonl \
        > "$stdout" 2> "$stderr" &
    bench_pid=$!

    while kill -0 "$bench_pid" 2>/dev/null; do
        temp=$(cat "$hwmon/temp1_input")
        power=$(cat "$hwmon/power1_average")
        sclk=$(cat "$hwmon/freq1_input")
        util=$(cat "$busy" 2>/dev/null || printf 'n/a')
        printf '%s,%s,%s,%s,%s\n' "$(date +%s)" "$temp" "$power" "$sclk" "$util" >> "$telemetry"
        if (( temp >= 95000 )); then
            printf 'thermal abort at %s mC\n' "$temp" >> "$stderr"
            kill -TERM "$bench_pid" 2>/dev/null || true
            wait "$bench_pid" || true
            return 95
        fi
        sleep 1
    done

    local rc=0
    wait "$bench_pid" || rc=$?
    echo "$(date -Is) done  $label rc=$rc" >> "$OUT_DIR/progress.log"
    return "$rc"
}

# Extra repeats of the current build only: its 8-parallel result varied in r1-r3.
for repeat in 4 5 6 7 8; do
    run_one "qwen30-b12321-r${repeat}" "$BIN_NEW" "--load-mode none" || true
done
echo "$(date -Is) ALL DONE" >> "$OUT_DIR/progress.log"
