#!/usr/bin/env bash
# Read-only host checks before a benchmark. Never opens the accelerator.
# Published copy of the preflight script we ran on December 10, 2026 (see ../README.md). Removed for
# publication: the host name and the status of other services on our shared machine. Messages are
# translated from Dutch; the limits are unchanged.
# Usage: bash preflight.sh LOGFILE
set -euo pipefail
umask 077

work=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$work")
log=${1:-"$root/logs/preflight.log"}
device=/dev/accel/accel0
min_kib=$((45 * 1024 * 1024))

exec >> "$log" 2>&1
export LC_ALL=C.UTF-8
printf '\n%s Preflight\n' "$(date -Is)"
echo 'Free disk space in bytes:'
df -B1 --output=target,avail "$root" "$root/model" || exit 1
if command -v powerprofilesctl >/dev/null; then
    printf 'Power profile: '
    timeout 5s powerprofilesctl get || echo 'not readable'
fi
echo 'Kernel log, last 30 lines:'
timeout 5s journalctl -k -n 30 --no-pager || echo 'Kernel log not reachable or not readable.'

while :; do
    available=$(awk '/^MemAvailable:/ {print $2; exit}' /proc/meminfo)
    if [[ ! "$available" =~ ^[0-9]+$ ]]; then
        echo 'MemAvailable missing or invalid.'
        exit 1
    fi
    printf '%s MemAvailable %s KiB, minimum %s KiB\n' "$(date -Is)" "$available" "$min_kib"
    if (( available >= min_kib )); then
        break
    fi
    remaining=$((1800 - SECONDS))
    if (( remaining <= 0 )); then
        echo 'Not enough memory became available within the waiting time.'
        exit 1
    fi
    sleep "$(( remaining < 15 ? remaining : 15 ))"
done

if [[ ! -c "$device" ]]; then
    printf 'Device missing: %s\n' "$device"
    exit 1
fi
if command -v lsof >/dev/null; then
    if output=$(timeout 8s lsof -nP -a -u "$EUID" -Fp -- "$device" 2>&1); then
        printf 'Your own NPU user(s) according to lsof:\n%s\n' "$output"
        exit 1
    elif [[ -n "$output" ]]; then
        printf 'lsof message:\n%s\n' "$output"
    fi
fi
# Check visible descriptors as well. Bash -ef uses file metadata.
for process in /proc/[0-9]*; do
    [[ -O "$process" ]] || continue
    for fd in "$process"/fd/[0-9]*; do
        if [[ "$fd" -ef "$device" ]]; then
            printf 'Your own NPU user according to /proc: %s\n' "$fd"
            exit 1
        fi
    done
done
printf '%s No open NPU descriptor of your own found.\n' "$(date -Is)"
