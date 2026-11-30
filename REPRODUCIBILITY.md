# Reproducibility

This file is the checklist for copying, rerunning, or challenging benchmark claims from the guide. The README is the human-facing entry point; structured CSVs and raw logs are the source of truth.

**Checklist reviewed:** November 29, 2026. Per-run raw directories always override this summary.

## Scope

The [November 29 active review](ACTIVE_EVIDENCE_REVIEW_2026-11-29.md) is a
source/scope review, not a new date for historical hardware measurements.
New functional results are in [the runtime qualification](RUNTIME_QUALIFICATION_2026-09-19.md):
current service 0.32.15, isolated 0.34.2 and pinned llama.cpp v0.4.1.

Current headline numbers were measured on one primary Strix Halo machine unless a row says otherwise. Treat them as local measurements, not universal hardware guarantees.

The public claim index is [`data/headline_claims.csv`](data/headline_claims.csv). Each row maps a README headline claim to structured data, raw evidence, chart path, and notes.

For the August 30 integration, see the [sentinel/scout scope and raw evidence](BENCHMARKS.md#2026-08-30-vulkan-sentinel-and-flash-next-scout). These rows do not replace historical strict-clean claims.

**New-install pin, November 16:** Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested.
[Raw evidence and duplicate-argument boot failure](data/raw/2026-11-16/ollama-upgrade-qualification/).
The older runtime, speed and reboot records below retain their measured versions.

## Primary Machine

| Component | Selected measured states; use the linked raw directory for an exact run |
|-----------|----------------|
| System | Beelink GTR9 Pro |
| CPU | AMD Ryzen AI MAX+ 395, 16 cores / 32 threads |
| GPU | Radeon 8060S, `gfx1151`, RADV STRIX_HALO |
| Memory | 128GB LPDDR5X-8000 unified memory; about 124GiB OS-visible |
| OS | Ubuntu 24.04 |
| Kernel | `6.19.4-061904-generic` for historical headlines; `7.0.0-28-generic` for the August 15 Qwen3.8 API route; `7.0.0-30-generic` for the August 30 direct sentinel/scout |
| Mesa/RADV | Mesa 26.0.6 for the main May 7 headline rows; Mesa 26.1.1 for the May 26/27 MTP spot checks; Mesa 26.1.2 for the June 7 b9544 controls; Mesa 26.1.4 for the July 16 b10034 and current-model runs; Mesa 26.1.7 for the August 30 b10687 sentinel/scout; kisak-mesa PPA where recorded |
| llama.cpp | b9179 `b81c2cdd7` for the Qwen3-Coder speed-first peak; b9049 `2496f9c14` for the balanced UD headline rerun; b9360 `6b4e4bd58` for the Qwen3.6 MTP 100+ server route; b9467 `1fd5f4803` for the first direct Qwen3-30B-A3B-Instruct-2507 100+ row; b9979 for the AMD/RADV density-gate campaign; official b10034 `505b1ed15` for the July 16 Vulkan sentinel and current-model checks; b10107 for the July 25 vision/ASR/embedding smokes; b10330 for the August 9 Qwen3-Next MTP backend A/B and TTS smoke. b10687 `c841aee` has a short Vulkan/RADV sentinel and Flash-Next scout on August 30; this does not qualify HIP, server behavior or long context |
| Ollama | 0.31.2 for the fully qualified installed-service buyer path; isolated 0.31.1/0.31.2/0.32.0 binaries for the controlled July 16 comparison; isolated 0.32.3 for the exact-output, iGPU-vision, and process-restart qualification; 0.32.13 for the August 15 Qwen3.8 27B route. 0.32.15 passed the September 19 existing-service restart route; 0.34.2 passed isolated available-model controls but is not promoted |
| BIOS version / date | Not recorded for the published runs, including the four 2026-09-26 bundles (not recorded, not estimated); capture it from `/sys/class/dmi/id/bios_version` and `bios_date` for new runs (see Before Running) |
| BIOS UMA | 512MB for the measured local setup |
| IOMMU | Disabled for the primary measured desktop benchmark profile; enabled/default remains the normal buyer recommendation for NPU, mobile suspend, RDMA, VFIO, passthrough, and clustering |
| AMDVLK | Removed; RADV should be the selected Vulkan ICD |
| Power profile | Main historical headline runs used `tuned accelerator-performance`; the July 16 b10034 sentinel recorded the desktop power profile as `performance`, `tuned` inactive, and amdgpu DPM forced to `high`. The August 30 direct rows use desktop `performance` with DPM `auto` and recorded CPU-only background load. Never infer one policy from another run. The kernel platform profile (`/sys/firmware/acpi/platform_profile`) is not recorded in any published run; record it for new runs next to the desktop power profile. |
| GPU clock | 2900 MHz was selected during earlier readiness checks; use each raw host snapshot and telemetry file for current clock behavior |
| Firmware | `linux-firmware` 20240318.git3b128b60-0ubuntu2.27 was recorded for the earlier baseline; later runs must use their own package or host snapshot. Since 2026-09-03 Ubuntu 24.04 ships the AMD GPU blobs in `linux-firmware-amd-graphics` (the `linux-firmware` package became a metapackage); record that package version in every new host snapshot |

Per-run CSVs and raw directories are the source of truth for exact host metadata. Some later current-model rows intentionally record kernel or Mesa as `not recorded`; do not inherit an older system snapshot unless the raw evidence for that run says so.

## Before Running

Record the host state before every publishable run:

```bash
date -Is
uname -a
tuned-adm active
systemctl is-active tuned
systemctl is-active power-profiles-daemon || true
free -h
vulkaninfo --summary | sed -n '/Devices:/,$p' | sed -n '1,40p'
cat /sys/class/drm/card*/device/pp_dpm_sclk
dpkg -l | grep -E 'amdvlk|mesa-vulkan-drivers|linux-firmware|rocm|hip' || true
dpkg-query -W 'linux-firmware*' || true   # Ubuntu 24.04: includes linux-firmware-amd-graphics
cat /sys/class/dmi/id/bios_version /sys/class/dmi/id/bios_date
cat /sys/firmware/acpi/platform_profile
sudo dmidecode -t memory | grep -i "configured memory speed"
cat /sys/module/amdgpu/parameters/gttsize /sys/module/ttm/parameters/pages_limit
```

The `dmidecode` output also contains module serial numbers; keep only the configured-speed line. Redact host names, user names in paths and addresses from anything you publish (see [`CONTRIBUTING.md`](CONTRIBUTING.md#before-you-post-what-to-redact)).

Then run the local hygiene check:

```bash
scripts/check_benchmark_cleanliness.sh
```

The checker inventories the current host (BIOS version and date, platform
profile, power policy, load average, GPU busy counter); it does not certify GPU
inactivity or strict-clean conditions. It does not record process names, listening
ports, or container names. Set `BENCHMARK_POWER_POLICY=tuned`
only for a tuned reproduction. Optional `BENCHMARK_HEALTH_URLS` must return JSON
`{"ok":true}`; no private service is required by default. The historical
`scripts/run_with_t3_guard.py` filename is retained, but its URLs are now opt-in
and its swap threshold defaults to zero for systems without swap. Cleanup targets
only the command's new process group plus explicitly supplied cleanup commands;
review those commands before invoking the wrapper.

The hygiene script is read-only. Record the background load, remote desktop state, VMs, local AI servers, power profile, GPU clock, and selected Vulkan ICD in your own run notes.

On Ubuntu, `tuned` conflicts with `power-profiles-daemon`. If `power-profiles-daemon` starts, it can stop `tuned` and change the active power policy. For headline reproductions, match the exact policy recorded by that run; the main historical headline path used `tuned accelerator-performance`. If a campaign intentionally uses another fixed policy, as the July 16 b10034 sentinel did, record it explicitly and keep its comparisons within that campaign. Avoid changing power policy during a run.

## Benchmark Commands

Direct Vulkan/RADV `llama-bench` shape used for the short-context headline rows:

```bash
AMD_VULKAN_ICD=RADV \
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json \
~/llama-cpp-upstream-2026-05-07/build-vulkan/bin/llama-bench \
  -m ~/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf \
  -fa 1 -ngl 999 -mmp 0 -p 0 -n 128 -r 20 -o csv
```

OpenAI-compatible server feature probe:

```bash
python3 scripts/check_openai_server_features.py \
  --url http://127.0.0.1:8080 \
  --model MODEL_NAME \
  --output data/raw/YYYY-MM-DD/server/features.json
```

OpenAI-compatible streaming throughput harness:

```bash
python3 scripts/benchmark_openai_server.py \
  --url http://127.0.0.1:8080 \
  --model MODEL_NAME \
  --np 8 \
  --tokens 128 \
  --reps 3 \
  --detail data/raw/YYYY-MM-DD/server/detail-np8.csv \
  --summary data/raw/YYYY-MM-DD/server/summary-np8.csv
```

Generate charts from structured CSVs:

The streaming harness requires server-reported integer usage and a complete
response. Fixed-length mode is the default; `--completion-mode natural` is a
different workload. Request-mean decode intervals are not token-gap percentiles;
see [the metric definitions and historical limitations](SERVER_SHOOTOUT.md#required-metrics).
Feature success validates bounded response content/tool emission, not a completed
client workflow. Record cache policy, warmup and output checks with every campaign.

Density regeneration must use an explicit scratch directory:
`python3 scripts/parse_density_gate_campaign.py --output-dir /tmp/density-review`.
It regenerates July 13 and preserves independent curated campaign rows from the
shared summary, including July 16. Compare complete row identities and values
before replacing any canonical CSV.

```bash
python3 scripts/generate_charts.py
```

## Raw Data Map

| Claim family | Structured data | Raw logs | Charts / notes |
|--------------|-----------------|----------|----------------|
| Public headline claim index | [`data/headline_claims.csv`](data/headline_claims.csv) | Row-specific raw paths | Row-specific chart paths or `n/a` |
| Short-context Vulkan/RADV and Ollama headline rows | [`data/benchmarks.csv`](data/benchmarks.csv), [`data/max_performance_campaign.csv`](data/max_performance_campaign.csv) | [`data/raw/2026-05-07/latest-stack-rerun/clean-b9049-rerun/`](data/raw/2026-05-07/latest-stack-rerun/clean-b9049-rerun/), [`data/raw/2026-05-07/max-performance-campaign/`](data/raw/2026-05-07/max-performance-campaign/), [`data/raw/2026-05-03/`](data/raw/2026-05-03/), [`data/raw/2026-05-26/latest-llamacpp-b9334/`](data/raw/2026-05-26/latest-llamacpp-b9334/), [`data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/), [`data/raw/2026-06-05/latest-llamacpp-intdot-regression/`](data/raw/2026-06-05/latest-llamacpp-intdot-regression/), [`data/raw/2026-06-07/latest-llamacpp-b9544-regression/`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/), [`data/raw/2026-06-11/latest-llamacpp-ac4cddeb-vulkan-clean/`](data/raw/2026-06-11/latest-llamacpp-ac4cddeb-vulkan-clean/) | [`BENCHMARKS.md`](BENCHMARKS.md), [`CURRENT_MODELS.md`](CURRENT_MODELS.md), [`MAX_PERFORMANCE_RESULTS_2026-05-07.md`](MAX_PERFORMANCE_RESULTS_2026-05-07.md), [`charts/backend_spot_check.svg`](charts/backend_spot_check.svg) |
| MTP speculative server rows | [`data/mtp_speculative.csv`](data/mtp_speculative.csv) | [`data/raw/2026-05-16/mtp-server-qwen36-35b/`](data/raw/2026-05-16/mtp-server-qwen36-35b/), [`data/raw/2026-05-17/mtp-iq4xs-q8nextn/`](data/raw/2026-05-17/mtp-iq4xs-q8nextn/), [`data/raw/2026-05-19/`](data/raw/2026-05-19/), [`data/raw/2026-05-26/latest-llamacpp-b9334/`](data/raw/2026-05-26/latest-llamacpp-b9334/), [`data/raw/2026-05-27/latest-llamacpp-b9360/`](data/raw/2026-05-27/latest-llamacpp-b9360/), [`data/raw/2026-06-01/qwen36-27b-mtp-latest-de6f727/`](data/raw/2026-06-01/qwen36-27b-mtp-latest-de6f727/), [`data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/`](data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/), [`data/raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/`](data/raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/), [`data/raw/2026-06-12/gemma4-26b-qat-mtp-t3-only-repeat-ac4cddeb/`](data/raw/2026-06-12/gemma4-26b-qat-mtp-t3-only-repeat-ac4cddeb/) | [`MTP_SPECULATIVE_DECODING.md`](MTP_SPECULATIVE_DECODING.md) |
| Qwen3.6 quant sweep and speed-first row | [`data/max_performance_campaign.csv`](data/max_performance_campaign.csv) | [`data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen36-top-confirm-r20/`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen36-top-confirm-r20/) | [`MAX_PERFORMANCE_RESULTS_2026-05-07.md`](MAX_PERFORMANCE_RESULTS_2026-05-07.md) |
| gpt-oss-120b local load and long-context speed check | [`data/benchmarks.csv`](data/benchmarks.csv), [`data/max_performance_campaign.csv`](data/max_performance_campaign.csv) | [`data/raw/2026-05-07/gpt-oss-120b-local-attempt/`](data/raw/2026-05-07/gpt-oss-120b-local-attempt/), [`data/raw/2026-05-07/max-performance-campaign/benchmarks/gpt-oss-120b-long-context-vulkan/`](data/raw/2026-05-07/max-performance-campaign/benchmarks/gpt-oss-120b-long-context-vulkan/) | [`BENCHMARKS.md`](BENCHMARKS.md), [`MAX_PERFORMANCE_RESULTS_2026-05-07.md`](MAX_PERFORMANCE_RESULTS_2026-05-07.md) |
| HIP/Vulkan workload split spot check | [`data/backend_crossover.csv`](data/backend_crossover.csv), [`data/max_performance_campaign.csv`](data/max_performance_campaign.csv) | [`data/raw/2026-05-07/hip-vs-vulkan-crossover/`](data/raw/2026-05-07/hip-vs-vulkan-crossover/), [`data/raw/2026-05-07/max-performance-campaign/benchmarks/same-build-hip-vulkan-b9049/`](data/raw/2026-05-07/max-performance-campaign/benchmarks/same-build-hip-vulkan-b9049/) | [`BACKEND_CROSSOVER.md`](BACKEND_CROSSOVER.md), [`charts/backend_crossover_prefill.svg`](charts/backend_crossover_prefill.svg), [`charts/backend_crossover_generation.svg`](charts/backend_crossover_generation.svg) |
| Server shootout and concurrency sweeps | [`data/server_shootout.csv`](data/server_shootout.csv) | [`data/raw/2026-05-05/server-shootout/full-sweep-qwen36-workstation-baseline/`](data/raw/2026-05-05/server-shootout/full-sweep-qwen36-workstation-baseline/) | [`SERVER_SHOOTOUT.md`](SERVER_SHOOTOUT.md) |
| `llama-server` multi-user behavior | [`data/multi_user.csv`](data/multi_user.csv) | [`data/raw/2026-05-03/multi-user/`](data/raw/2026-05-03/multi-user/), [`data/raw/2026-05-03/multi-user-coder/`](data/raw/2026-05-03/multi-user-coder/) | [`charts/multi_user_aggregate.svg`](charts/multi_user_aggregate.svg) |
| Long-context prompt scaling | [`data/long_context.csv`](data/long_context.csv) | [`data/raw/2026-05-03/long-context/`](data/raw/2026-05-03/long-context/) | [`charts/long_context_prompt.svg`](charts/long_context_prompt.svg) |
| Filled-KV decode and KV-cache tradeoffs | [`data/filled_kv_decode.csv`](data/filled_kv_decode.csv) | [`data/raw/2026-05-03/filled-kv-decode/`](data/raw/2026-05-03/filled-kv-decode/), [`data/raw/2026-05-03/filled-kv-decode-128k/`](data/raw/2026-05-03/filled-kv-decode-128k/), [`data/raw/2026-05-03/filled-kv-decode-real-corpus/`](data/raw/2026-05-03/filled-kv-decode-real-corpus/) | [`charts/filled_kv_decode.svg`](charts/filled_kv_decode.svg), [`charts/kv_cache_tradeoff.svg`](charts/kv_cache_tradeoff.svg), [`charts/real_vs_synthetic.svg`](charts/real_vs_synthetic.svg) |
| Smoke-test evidence | [`data/smoke_tests.csv`](data/smoke_tests.csv) | Run-specific notes linked from the CSV | [`SMOKE_TESTS.md`](SMOKE_TESTS.md) |

## Claim Hygiene

Do not copy these claims without matching setup. Performance depends on exact hardware SKU, RAM configuration, BIOS UMA, IOMMU, firmware, kernel, Mesa/RADV, ROCm, Vulkan ICD selection, power profile, GPU clocks, thermal state, backend commit/build flags/container image, model file, quant type, model hash/path, context length, prompt length, generated token count, batch size, parallel slots, request concurrency, API endpoint, environment variables, and background system load.

If your setup differs, rerun the benchmark scripts and cite the date, command, CSV, raw log, chart, model file, and backend version with any copied claim.
