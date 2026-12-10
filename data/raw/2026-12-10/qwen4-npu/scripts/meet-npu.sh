#!/usr/bin/env bash
# Qwen4 NPU-avondmeting op de Beelink · klaargezet wo 09-12-2026.
# NOG NOOIT GEDRAAID. Alleen na de herstart met IOMMU aan, in het afgesproken tijdvak.
# [redacted]
#
# Gebruik (één stap tegelijk, in deze volgorde):
#   bash ./meet-npu.sh vooraf     # alleen lezen
#   bash ./meet-npu.sh meetlus    # in een TWEEDE terminal, blijft lopen
#   bash ./meet-npu.sh sandbox    # zandbak-controle, NPU niet geopend
#   bash ./meet-npu.sh activeer   # EERSTE keer NPU openen/sluiten, geen rekenwerk
#   bash ./meet-npu.sh rook       # 12 tokens op de NPU
#   bash ./meet-npu.sh npu-solo   # base, mtp, stacked
#   bash ./meet-npu.sh gpu-vrij   # 20 s kijken of er ander GPU-werk draait
#   bash ./meet-npu.sh samen      # NPU naast eigen GPU-model
#   bash ./meet-npu.sh einde      # logs en opruimcontrole
# Elke stap stopt bij de eerste fout. Draai een mislukte stap NIET blind opnieuw.
set -uo pipefail
umask 077

P=.
L=$P/logs/avond
LLAMA=./llama-b13023
GGUF=qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf
PORT=18742                       # eigen llama-server  # [redacted]
MIN_AVAIL_GPU_KB=$((45 * 1024 * 1024))   # vóór start eigen GPU-model  # [redacted]
MIN_AVAIL_NPU_KB=$((40 * 1024 * 1024))   # vóór NPU-start naast GPU-model (voorstel)
STOP_AVAIL_KB=$((24 * 1024 * 1024))      # stopgrens tijdens meting
STOP_SWAP_DROP_KB=$((256 * 1024))        # stopgrens daling SwapFree

mkdir -p "$L"
nu() { date --iso-8601=seconds; }
log() { printf '%s %s\n' "$(nu)" "$*" | tee -a "$L/verloop.txt"; }
stopmet() { log "STOP: $*"; exit 1; }
meminfo() { awk -v k="$1:" '$1 == k {print $2}' /proc/meminfo; }

amd_card() {  # sysfs-map van de kaart met driver amdgpu (kaartnummer kan na herstart wisselen)
  local c
  for c in /sys/class/drm/card[0-9]; do
    [[ $(readlink -f "$c/device/driver") == */amdgpu ]] && { printf '%s\n' "$c/device"; return 0; }
  done
  return 1
}
gpu_busy() { cat "$(amd_card)/gpu_busy_percent"; }
shared_pid() { :; }  # [redacted]
ticks() { awk '{print $14 + $15}' "/proc/$1/stat" 2>/dev/null; }

kernel_fouten() {  # nieuwe driverfouten sinds $1
  journalctl -k --since "$1" --no-pager 2>/dev/null |
    grep -iE 'amdxdna.*(error|timeout|tdr|fail|hang|reset)|amdgpu.*(timeout|reset|hang|page fault)|out of memory|oom-kill' || true
}
bewaker_ingreep() {  # meldingen van de geheugenbewaker sinds $1
  :  # [redacted]
}

q4_box=(
  /usr/bin/bwrap --unshare-user --unshare-pid --unshare-net --die-with-parent --new-session
  --cap-drop ALL --clearenv --setenv PATH /usr/bin:/bin --setenv LC_ALL C.UTF-8
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64
  --proc /proc --dev /dev --perms 1777 --tmpfs /tmp
)
# NPU-run in de zandbak: alleen de proefmap (alleen-lezen), /sys alleen-lezen, alleen /dev/accel/accel0, geen netwerk.
# ZANDBAK: "bwrap" (standaard) of "geen" (gewone gebruiker zonder zandbak).
# Let op: bwrap met eigen gebruikersruimte werkte op deze Beelink niet vanuit een gewone terminal  # [redacted]
ZANDBAK=${Q4_ZANDBAK:-bwrap}
[[ $ZANDBAK == bwrap || $ZANDBAK == geen ]] || { echo "Q4_ZANDBAK moet bwrap of geen zijn" >&2; exit 2; }
HOMEDIR=$P/avondplan/home
mkdir -p "$HOMEDIR"
q4_npu() {  # $1 = timeout in s, rest = argumenten voor bench.py
  local t=$1; shift
  if [[ $ZANDBAK == bwrap ]]; then
    exec /usr/bin/timeout --signal=TERM --kill-after=15s "${t}s" \
      "${q4_box[@]}" --ro-bind /sys /sys --ro-bind "$P" "$P" \
      --dir /dev/accel --dev-bind /dev/accel/accel0 /dev/accel/accel0 \
      --chdir "$P" --setenv OMP_NUM_THREADS 8 --setenv OPENBLAS_NUM_THREADS 1 \
      --setenv PLE_GATHER_MAX_THREADS 8 --setenv TOKENIZERS_PARALLELISM false \
      "$P/venv/bin/python" -IB "$P/bench.py" "$@"
  fi
  cd "$P" || exit 1
  exec /usr/bin/timeout --signal=TERM --kill-after=15s "${t}s" \
    /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$HOMEDIR" TMPDIR="$HOMEDIR" \
    OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 PLE_GATHER_MAX_THREADS=8 TOKENIZERS_PARALLELISM=false \
    HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= \
    /usr/bin/setpriv --no-new-privs "$P/venv/bin/python" -IB "$P/bench.py" "$@"
}

bewaak() {  # bewaakt eigen PID $1 tot hij klaar is; stopt hem bij een grens. $2 = starttijd fase.
  local pid=$1 since=$2 swap0 avail swap
  swap0=$(meminfo SwapFree)
  while kill -0 "$pid" 2>/dev/null; do
    avail=$(meminfo MemAvailable); swap=$(meminfo SwapFree)
    if (( avail < STOP_AVAIL_KB )); then log "grens: MemAvailable ${avail} kB"; kill -TERM "$pid"; fi
    if (( swap0 - swap > STOP_SWAP_DROP_KB )); then log "grens: SwapFree daalde $((swap0 - swap)) kB"; kill -TERM "$pid"; fi
    if [[ -n $(kernel_fouten "$since") ]]; then log "grens: nieuwe driverfout in kernellog"; kill -TERM "$pid"; fi
    if [[ -n $(bewaker_ingreep "$since") ]]; then log "grens: geheugenbewaker greep in"; kill -TERM "$pid"; fi
    sleep 2
  done
  wait "$pid"
}

npu_run() {  # $1 = naam logbestand, $2 = timeout, rest = bench.py-argumenten
  local naam=$1 t=$2 since rc; shift 2
  since=$(nu)
  log "start NPU $naam: bench.py $*"
  ( q4_npu "$t" "$@" ) > "$L/$naam.jsonl" 2> "$L/$naam.stderr" &
  bewaak $! "$since"; rc=$?
  kernel_fouten "$since" > "$L/$naam.kernel.txt"
  log "einde NPU $naam: exit $rc, $(grep -c '^{' "$L/$naam.jsonl") JSON-regels, $(wc -l < "$L/$naam.kernel.txt") foutregels kernel"
  [[ $rc -eq 0 && ! -s "$L/$naam.kernel.txt" ]] || stopmet "NPU-stap $naam faalde (zie $L/$naam.stderr en $L/$naam.kernel.txt)"
}

eigen_gpu_jobs() { pgrep -u "$(id -u)" -a -f "$LLAMA/llama-(bench|cli|server)" || true; }  # [redacted]

gpu_rustig() {  # 20 s alleen kijken: GPU-belasting  # [redacted]
  local pid t0 t1 max=0 b i out
  out=$(eigen_gpu_jobs); [[ -z $out ]] || { log "eigen GPU-job draait nog: $out"; return 1; }
  pid=$(shared_pid); t0=${pid:+$(ticks "$pid")}
  for i in $(seq 20); do b=$(gpu_busy); (( b > max )) && max=$b; sleep 1; done
  t1=${pid:+$(ticks "$pid")}
  log "gpu-check: gpu_busy max ${max}% in 20 s; MemAvailable $(meminfo MemAvailable) kB"  # [redacted]
  (( max <= 10 )) || { log "GPU is bezig (max ${max}%): niet starten"; return 1; }
  :  # [redacted]
  return 0
}

case "${1:-}" in
vooraf)
  {
    echo "== $(nu) $(hostname)"
    echo "-- cmdline"; cat /proc/cmdline
    echo "-- amd_iommu=off in cmdline (verwacht 0):"; grep -c 'amd_iommu=off' /proc/cmdline
    echo "-- IOMMU-groepen (verwacht > 0):"; find /sys/kernel/iommu_groups -mindepth 1 -maxdepth 1 | wc -l
    echo "-- IOMMU-soort per groep:"; cat /sys/kernel/iommu_groups/*/type 2>/dev/null | sort | uniq -c
    echo "-- NPU-apparaat:"; stat -c '%A %U:%G %n' /dev/accel/accel0
    echo "-- firmware:"; cat /sys/class/accel/accel0/device/fw_version
    echo "-- modules:"; lsmod | grep -E '^(amdxdna|amdgpu) '
    echo "-- kernellog amdxdna deze boot:"; journalctl -k -b --no-pager | grep -i amdxdna
    echo "-- SVA-fouten deze boot (verwacht 0):"; journalctl -k -b --no-pager | grep -c 'SVA bind device failed'
    echo "-- GPU-geheugen:"; c=$(amd_card); echo "kaart $c"
    echo "ttm.pages_limit=$(cat /sys/module/ttm/parameters/pages_limit) (verwacht 31457280)"
    echo "amdgpu.cwsr_enable=$(cat /sys/module/amdgpu/parameters/cwsr_enable) (verwacht 0)"
    echo "mem_info_gtt_total=$(cat "$c/mem_info_gtt_total") (verwacht 134153773056)"
    echo "mem_info_vram_total=$(cat "$c/mem_info_vram_total") (verwacht 536870912)"
    echo "gpu_busy_percent=$(cat "$c/gpu_busy_percent")"
    echo "-- geheugen:"; grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
    :  # [redacted]
    echo "-- energiestand:"; powerprofilesctl get
    echo "-- poort 8102 en $PORT (verwacht leeg):"; ss -H -ltn "( sport = :8102 or sport = :$PORT )"
    echo "-- eigen NPU-gebruikers (verwacht leeg):"; fuser /dev/accel/accel0 2>&1 || true
    echo "-- eigen GPU-jobs (verwacht leeg):"; eigen_gpu_jobs
    :  # [redacted]
  } 2>&1 | tee "$L/vooraf-$(date +%H%M%S).txt"
  ;;
meetlus)
  c=$(amd_card) || stopmet "geen amdgpu-kaart gevonden"
  hw=$(find "$c/hwmon" -mindepth 1 -maxdepth 1 | head -1)
  log "meetlus start (1 Hz, max 3 uur) naar $L/host-samples.txt; stop met Ctrl+C"
  /usr/bin/timeout 10800s bash -c '
    c=$1; hw=$2
    while true; do
      printf "%s " "$(date +%s.%N)"
      awk "/^MemAvailable:|^SwapFree:/ {printf \"%s%s \", \$1, \$2}" /proc/meminfo
      for m in gpu_busy_percent mem_info_gtt_used mem_info_vram_used; do read -r v < "$c/$m"; printf "%s=%s " "$m" "$v"; done
      read -r w < "$hw/power1_input" 2>/dev/null && printf "ppt_uW=%s " "$w"
      printf "memory=%s io=%s\n" "$(head -1 /proc/pressure/memory)" "$(head -1 /proc/pressure/io)"
      sleep 1
    done' meetlus "$c" "$hw" >> "$L/host-samples.txt"
  ;;
sandbox)
  log "zandbak-controle, stand $ZANDBAK (NPU wordt NIET geopend: alleen stat/access)"
  if [[ $ZANDBAK == geen ]]; then
    test -r /dev/accel/accel0 && test -w /dev/accel/accel0 || stopmet "geen lees/schrijfrecht op /dev/accel/accel0"
    ( cd "$P" && /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 HOME="$HOMEDIR" TMPDIR="$HOMEDIR" \
        /usr/bin/setpriv --no-new-privs "$P/venv/bin/python" -IB "$P/bench.py" stacked --droog ) \
      > "$L/sandbox-droog.jsonl" 2>&1 || stopmet "droge bench faalde (zie $L/sandbox-droog.jsonl)"
    log "stand geen OK: $(grep -c '^{' "$L/sandbox-droog.jsonl") droge prompts gebouwd"
    exit 0
  fi
  "${q4_box[@]}" --chdir / /usr/bin/true || stopmet "bwrap start niet"
  "${q4_box[@]}" --chdir / --dir /dev/accel --dev-bind /dev/accel/accel0 /dev/accel/accel0 \
    /usr/bin/bash -c 'test -r /dev/accel/accel0 && test -w /dev/accel/accel0 && test ! -e /dev/dri' ||
    stopmet "NPU-apparaat niet bruikbaar in de zandbak"
  "${q4_box[@]}" --ro-bind /sys /sys --ro-bind "$P" "$P" --chdir "$P" \
    "$P/venv/bin/python" -IB "$P/bench.py" stacked --droog > "$L/sandbox-droog.jsonl" 2>&1 ||
    stopmet "droge bench in de zandbak faalde (zie $L/sandbox-droog.jsonl)"
  log "zandbak OK: $(grep -c '^{' "$L/sandbox-droog.jsonl") droge prompts gebouwd"
  ;;
activeer)
  [[ $(grep -c 'amd_iommu=off' /proc/cmdline) -eq 0 ]] || stopmet "IOMMU staat nog uit"
  since=$(nu)
  log "EERSTE NPU-contact: amdf-info --device=xdna --activate (openen en sluiten, geen rekenwerk)"
  /usr/bin/timeout --kill-after=10s 120s "$P/venv/bin/amdf-info" --device=xdna --activate > "$L/amdf-info.txt" 2>&1
  rc=$?
  sleep 2
  kernel_fouten "$since" > "$L/amdf-info.kernel.txt"
  journalctl -k --since "$since" --no-pager | grep -i amdxdna >> "$L/amdf-info.kernel.txt" || true
  log "amdf-info exit $rc; kernelregels: $(wc -l < "$L/amdf-info.kernel.txt")"
  if grep -qi 'update the NPU driver and matching firmware' "$L/amdf-info.txt"; then
    stopmet "firmware te oud"
  fi
  [[ $rc -eq 0 ]] || stopmet "amdf-info faalde (zie $L/amdf-info.txt)"
  ;;
rook)
  npu_run npu-rookproef 600 base --samples 1 --max-tokens 12 --lengths 512 --workloads prose
  grep '^{' "$L/npu-rookproef.jsonl" | tail -1
  log "LEES output_preview hierboven: is het zinnige Engelse tekst? Zo niet: stoppen."
  ;;
npu-solo)
  for mode in base mtp stacked; do
    npu_run "npu-$mode" 1500 "$mode" --samples 3 --lengths 512 900
  done
  ;;
gpu-vrij)
  gpu_rustig && log "GPU vrij volgens 20 s-check" || stopmet "GPU niet vrij"
  ;;
samen)
  gpu_rustig || stopmet "GPU of eigen job actief: later opnieuw kijken"
  (( $(meminfo MemAvailable) >= MIN_AVAIL_GPU_KB )) || stopmet "minder dan 45 GiB beschikbaar"
  [[ -z $(ss -H -ltn "sport = :$PORT") ]] || stopmet "poort $PORT is bezet"
  since=$(nu)
  log "start eigen llama-server op 127.0.0.1:$PORT (Q4_K_M, Vulkan, b13023)"
  "$LLAMA/llama-server" -m "$GGUF" --offline --host 127.0.0.1 --port "$PORT" --device Vulkan0 \
    --gpu-layers all --fit off --ctx-size 4096 --parallel 1 --flash-attn on --cache-ram 0 \
    --no-mmproj --no-webui --jinja --reasoning off > "$L/llama-server.log" 2>&1 &
  server=$!
  echo "$server" > "$L/llama-server.pid"
  lus=""
  trap '[[ -n $lus ]] && kill -TERM "$lus" 2>/dev/null; kill -TERM "$server" 2>/dev/null; wait "$server" 2>/dev/null; log "eigen llama-server $server gestopt"' EXIT
  for i in $(seq 180); do
    curl -fsS "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && break
    kill -0 "$server" 2>/dev/null || stopmet "llama-server stopte (zie $L/llama-server.log)"
    sleep 1
  done
  curl -fsS "http://127.0.0.1:$PORT/health" > /dev/null || stopmet "llama-server niet gezond na 180 s"
  log "GPU-model geladen; MemAvailable $(meminfo MemAvailable) kB"
  (( $(meminfo MemAvailable) >= MIN_AVAIL_NPU_KB )) || stopmet "minder dan 40 GiB beschikbaar na laden GPU-model"

  log "GPU alleen (voor)"; python3 -I "$P/gpu_lus.py" --port "$PORT" --label gpu-solo-voor --aantal 15 > "$L/gpu-solo-voor.jsonl" || stopmet "GPU-lus faalde"
  npu_run npu-referentie 900 stacked --samples 3 --lengths 512 --workloads repeat

  log "overlap: GPU-lus start, daarna NPU"
  python3 -I "$P/gpu_lus.py" --port "$PORT" --label gpu-overlap --duur 1500 > "$L/gpu-overlap.jsonl" &
  lus=$!
  sleep 10
  b=$(gpu_busy); log "gpu_busy tijdens GPU-lus: ${b}%"
  (( b >= 20 )) || { kill -TERM "$lus"; stopmet "GPU niet zichtbaar bezig: overlap ongeldig"; }
  (( $(meminfo MemAvailable) >= MIN_AVAIL_NPU_KB )) || { kill -TERM "$lus"; stopmet "te weinig geheugen voor NPU-start"; }
  npu_run npu-overlap 900 stacked --samples 3 --lengths 512 --workloads repeat
  kill -TERM "$lus" 2>/dev/null; wait "$lus" 2>/dev/null
  log "GPU alleen (na)"; python3 -I "$P/gpu_lus.py" --port "$PORT" --label gpu-solo-na --aantal 15 > "$L/gpu-solo-na.jsonl" || stopmet "GPU-lus na faalde"
  kernel_fouten "$since" > "$L/samen.kernel.txt"
  log "samen klaar; kernelfoutregels: $(wc -l < "$L/samen.kernel.txt")"
  ;;
einde)
  {
    echo "== $(nu) einde"
    echo "-- poorten 8102/$PORT (verwacht leeg):"; ss -H -ltn "( sport = :8102 or sport = :$PORT )"
    echo "-- eigen NPU-gebruikers (verwacht leeg):"; fuser /dev/accel/accel0 2>&1 || true
    echo "-- eigen GPU-jobs (verwacht leeg):"; eigen_gpu_jobs
    :  # [redacted]
    echo "-- geheugen:"; grep -E '^(MemAvailable|SwapFree):' /proc/meminfo
    echo "-- energiestand: $(powerprofilesctl get)"
  } 2>&1 | tee "$L/einde.txt"
  journalctl -k -b --no-pager | grep -iE 'amdxdna|amdgpu.*(timeout|reset|hang|fault)|oom-kill' > "$L/kernel-einde.txt" || true
  :  # [redacted]
  python3 -I "$P/analyse_avond.py" "$L" | tee "$L/samenvatting.txt"
  ;;
*)
  sed -n '2,20p' "$0"; exit 2 ;;
esac
