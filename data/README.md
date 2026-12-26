# Benchmark Data

Server latency schema note (September 2026): authored `multi_user.csv` and
`server_shootout.csv` headers now name the retained request-mean decode interval
and repeat aggregation explicitly. Values and raw historical `itl` fields are
unchanged. They do not represent individual token-gap percentiles. See
[the server metric definitions](../SERVER_SHOOTOUT.md#qwen36-full-sweep).

This directory contains structured benchmark data used by the guide.

`benchmarks.csv` now stores `model_size_bytes` with `model_size_source` where an
exact retained llama-bench row was identified. `model_size_gb` is decimal GB and
`model_size_gib` binary GiB, both derived only from those bytes. These are
llama-bench `llama_model_size()` values, not filesystem sizes, KV allocation or
total runtime RAM. Legacy values remain in `model_size_reported` with unknown
unit; unresolved rows have blank derived sizes rather than guessed conversions.
`community_rpc.csv` names `baseline_nodes` for each defined throughput delta;
MiniMax's successful baseline is two nodes because its one-node run failed.
See [curator notes](../EVIDENCE_CORRECTIONS.md) for preserved imported-source
corrections and unresolved provenance.

The README remains the human-facing guide. These files are the machine-readable source for future charts, dashboards, comparisons, and social images.

Generated SVG summaries live in `../charts/`. Regenerate them after changing CSV data:

```bash
python3 scripts/generate_charts.py
```

## Model evidence JSON

[`strix_halo_models.json`](strix_halo_models.json) is a deterministic export of
`benchmarks.csv`, `community_results.csv`, `mtp_speculative.csv` and
`server_shootout.csv`. One record represents one model and evidence row in its
original configuration. The `record_kind`, `scope` and `source_status` fields
preserve the measurement method and its limits. A rate from one workload, build
or system does not establish the rate for another. Byte sizes from
`llama-bench` describe model bytes, with no RAM fit guarantee.

`first_party` identifies a guide measurement, including historical results and
smokes. `community` identifies a cited report from another source.
`untested` identifies a tracked model candidate with no exported measurements.
A `null` metric means the source did not establish that value for the
exported measurement. Each record links its evidence and gives the input CSV
and row. Where available, `provenance.model_size_source` names the exact raw
file as a repository-relative path.

For separate direct `llama-bench` runs, `pp_test_tokens` is the prompt-only
test length and `tg_test_tokens` is the generation-only test length. A row
can contain either rate or both rates from separate runs. These rows leave
`prompt_tokens` and `context_tokens` empty because there is no shared prompt
or reported filled-context length. Other benchmark methods retain their own
recorded prompt and context settings.

Regenerate with `python3 scripts/export_strix_halo_models.py`. To verify that the
export matches the current inputs, add `--check`.

The guide's first-party benchmark data and its own selection and normalization
of records in this export are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Credit **Strix Halo Guide (https://strixhaloguide.com/)** and keep the evidence
and contributor references. Community records and other third-party material
retain their own terms, including where they appear in mixed CSV or JSON files.
See the [guide license](../README.md#license) for scope and an attribution example.

## Files

- `headline_claims.csv`: machine-readable map from public README headline claims to structured CSVs, raw evidence, charts, and notes.
- `best_known_profiles.csv`: compact workload-to-runtime recommendation index for setup tools, AI answers, buyers, and reviewers. It links to existing evidence instead of duplicating raw benchmark history.
- `system_evidence_matrix.csv`: compact cross-OEM index of the 13 counted
  entries: 10 described owner systems and 3 independently attributable
  external sources. Its identity field records why each entry is separate.
  Repeated evidence from one physical machine does not increase the count;
  separate machines may count separately even when they share a product model
  or owner. It is a coverage map, not a benchmark ranking.
- `current_test_queue.csv`: prioritized candidate/runtime queue with readiness, estimated artifact size, blockers, and the buyer question each unmeasured test should answer. It is not a benchmark-claim file.
- `public_state.json`: dated state for release, runtime, Qwen3.8, coverage and disclosure facts. The validator checks freshness and selected required fragments, not every semantic disagreement. Evidence review, upstream availability, storefront observation and expected publication revision are separate; measurement/qualification dates stay in their evidence bundles. A null deployment verification is not a successful publication. The authority audit produces a report even when evidence is stale; `--as-of 2026-09-21` exercises that boundary without changing review dates. Remote `guide-content-revision` meta markers are deployment signals, supplemented by targeted wording checks and human review, not certification of all claims.
- `qwen38_route_matrix.csv`: claim-separated index of the measured official route, external/community performance routes, current caveats, and the matched comparison still required. Community values are leads, not guide-owned headline results. It includes the matched no-draft control (`guide-ollama-nodraft-control`, Ollama 0.32.15, 2026-09-26) next to the Ollama-default-MTP row.
- `affiliate_link_registry.csv`: public registry for any future monetized product links. It is intentionally header-only while the guide has no affiliate links.
- `buyer_path_validation_template.csv`: empty capture template for the retail-box-to-working-local-AI protocol in [`BUYER_PATH_VALIDATION.md`](../BUYER_PATH_VALIDATION.md). It contains no measured result until a named campaign fills and publishes it.
- `community_results.csv`: benchmark reports from other Strix Halo systems. These rows are useful external validation but are kept separate from public headline claims.
- `community_nimo_issue4.csv`: selected structured rows from boxwrench's Nimo AI Mini PC issue #4 bundle, including Qwen 3.6, Qwen3-Coder-Next, Qwen 122B, StepFun, Gemma 4 QAT/MTP assistant-head rows, DFlash, and thermal-context references. These are community serving/eval rows, not first-party direct `llama-bench` headlines.
- `community_ciru_evox2_metrics.csv`: compact public metric subset from ciru-ai's external GMKtec EVO-X2 / NixOS / IOMMU-on / NPU-aware evidence artifact. The full sanitized CSV/SQLite source stays in [`ciru-ai/strix-halo-evo-x2-evidence`](https://github.com/ciru-ai/strix-halo-evo-x2-evidence). These are community NPU, ROCmFP4, served/API, and quality-eval rows, not first-party Beelink direct `llama-bench` headlines.
- `community_thermal_sclk.csv`: normalized cap-sweep and stock-control summary from Fail-Safe's three-system Corsair AI Workstation 300 thermal/SCLK campaign. Power is Linux AMDGPU socket telemetry rather than wall power; the 2400 MHz result is scoped to this fleet and is not a universal cap recommendation.
- `raw/2026-06-21/rocmfpx-chadrock-ace-saber-repro-attempt/`: earlier first-party Beelink corrected-route attempt for ciru-ai's CHADROCK ACE/SABER ROCmFPX / ROCmFP4 MTP path. The route loaded and served locally, but this first attempt missed the official helper-runner shape and did not reproduce the high-acceptance band.
- `raw/2026-06-21/community-failsafe-corsair-mimo25-issue26/`: Fail-Safe Corsair AI Workstation 300 `ai-2` MiMo-V2.5 `UD-IQ2_M` community capacity row. The pasted `llama-bench` CSV row is `pp512` only (`n_gen=0`), with wall-power/GPU telemetry summarized from issue #26.
- `raw/2026-06-24/community-minix-er939-ollama-issue27/`: Minix Elite ER939 Ai community report from issue #27. This adds Ubuntu 26.04 / kernel 7.0.0-22 / Mesa 26.1.3 / Ollama 0.30.10 buyer-path evidence for `qwen3.6:35b-a3b`; metadata is incomplete, so it is not a speed headline.
- `community_power.csv`: community-reported whole-system wall-power and energy-per-token rows. These are useful external validation and tokens-per-watt baselines, but are not local headline claims.
- `beelink_power_telemetry.csv`: local Beelink amdgpu `PPT` telemetry rows. These are useful same-machine power/load context, but they are not wall-power rows.
- `community_rpc.csv`: community-reported multi-node `llama.cpp` RPC rows over USB4 Ethernet. These are advanced capacity/scaling results and are not single-machine headline claims.
- `community_rpc_server.csv`: community-reported `llama-server` TTFT and generation-rate rows for single-box and RPC serving.
- `community_rpc_failures.csv`: community-reported RPC failure rows, including allocator/capacity failure interpretation.
- `community_rpc_model_hashes.csv`: community-reported model source and SHA256 provenance for RPC rows.
- `community_usb4_latency.csv`: community-reported USB4 latency tuning rows for Strix Halo clusters. These are advanced cluster-tuning results and are not relevant to the default single-machine setup.
- `community_usb4_idle_power.csv`: community-reported idle-power measurements for the USB4 `pm_qos` tuning step.
- `benchmarks.csv`: existing short-context and backend benchmark rows already published in the guide. Two columns were appended to the header on 2026-10-01 (see [Column Changes](#column-changes)): `speculation` and `evidence_class`.
- `mtp_speculative.csv`: local and community `llama-server` MTP speculative-decoding rows for Qwen3.6 MTP GGUFs and Gemma 4 QAT matched-head routes, including official 35B Q8_0, local 35B Q4_K_M requant, 35B IQ4_XS-Q8nextn, the GMKtec exact-model reproduction, the b9360 100+ t/s MTP rerun, Gemma 4 26B-A4B QAT 102.7 cold / 107.4 T3-only / 110.0 best-repeat t/s server evidence, and official 27B Q8_0/NVFP4 negative-speed tests. Since 2026-10-01 it also holds Ollama API rows (`tool` = Ollama API, not `llama-server`) for the Qwen3.8 27B Ollama-default-MTP run (2026-08-15, Ollama 0.32.13), the matched no-draft/MTP pair (2026-09-26, Ollama 0.32.15) and the `qwen3.6:35b-a3b` manifest check (2026-09-26); runtime is in `tool` and `build_or_version`, background load in `notes`, and the raw bundle in `source`.
- `max_performance_campaign.csv`: 2026-05-07 "push the Beelink further" campaign summary, including quant sweeps, same-source HIP/Vulkan, gpt-oss long-context, vLLM AWQ smoke, and negative results.
- `multi_user.csv`: controlled `llama-server` concurrency results with aggregate throughput, per-request throughput, TTFT, and request-mean decode-interval summaries (not token-gap p95).
- `server_shootout.csv`: practical local-AI-server comparison rows across Ollama, `llama-server`, ROCm builds, and vLLM candidates.
- `rocm_714_hipblaslt_ab.csv`: processed first-party FP16 vLLM A/B for ROCm 7.14's Ryzen AI batch-8+ hipBLASLt workaround at concurrency 1/4/8/9/16. Keep separate from direct GGUF and Vulkan claims.
- `backend_crossover.csv`: local HIP versus Vulkan spot-check rows for prompt-processing and token-generation workload split.
- `moe_density_gate.csv`: detailed b9979 stock/density/dense16 Vulkan and Lemonade ROCm concurrency rows for Qwen3-Coder 30B-A3B and Qwen3-Next 80B-A3B, including controlled repeats and sysfs thermal/PPT context.
- `moe_density_gate_summary.csv`: repeat-aware means, standard deviations, ranges, temperatures, and package-PPT context for the same campaign.
- `long_context.csv`: long-context reference measurements.
- `filled_kv_decode.csv`: controlled `llama-server` requests measuring decode after a 32K/64K prompt, including KV-cache type comparisons.
- `smoke_tests.csv`: short validation runs that prove the current stack is healthy before larger benchmark campaigns.
- `raw/`: raw command output for controlled benchmark runs used by current claims.
- `raw/2026-07-13/llamacpp-b9979-amd-density-gate/`: b9979 AMD/RADV density-gate patch, correctness tests, 30B/80B discovery sweeps, controlled repeats, Lemonade ROCm comparators, telemetry, commands, and preserved thermal aborts.
- `raw/2026-07-16/llamacpp-b10034-vulkan-sentinel/`: official b10034 three-repeat np8/np9 sentinel for Qwen3-Coder 30B-A3B and Qwen3-Next 80B-A3B. It confirms that the sharp multi-user MoE cliff persisted on b10034.
- [December 25 retests](raw/2026-12-25/strix-retests/README.md) cover Qwen3-Coder at eight and nine streams, the short Ollama recipe and five Qwen4 documents. The drop at nine was absent on b13682.
- [December 24 Qwen4 comparison](raw/2026-12-24/qwen4-five-setups/README.md) includes five setups on the same PC.
- `raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/`: official b12321 np8/np9 sentinel for Qwen3-Coder 30B-A3B with a same-day b10034 control. The drop persisted on that build after upstream PR #29182. The 80B model was not re-measured.
- [`raw/2026-11-16/ollama-upgrade-qualification/`](raw/2026-11-16/ollama-upgrade-qualification/): Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade is also untested; boot FAIL from duplicate host arguments is preserved. The new-install policy in `public_state.json` is separate from the historical reboot field.
- `raw/2026-11-14/ollama-0312-fresh-quickstart/`: fresh Quick Start tag on isolated official Ollama 0.31.2; historical/no-draft and tag-default API runs, repaired visible-answer runs, smoke/known-answer acceptance with 100% GPU, and excerpts of the November 12 VM/container checks. Existing host, not a fresh hardware install.
- `raw/2026-07-16/ollama-0311-0312-0320-controlled/`: same-port, same-cache, same-prompt controlled Ollama comparison with nine warm Qwen3.6 requests per version plus 0.32.0 iGPU, vision, and process-restart checks.
- `raw/2026-07-16/rocmfpx-chadrock-stability-profile/`: four-shape, three-repeat CHADROCK ACE/SABER ROCmFPX profile. The exact 3946-token reference averaged 141.37 t/s at 100% draft acceptance; lower-acceptance shapes were materially slower.
- `raw/2026-07-16/step37-rocmfpx-q3-qualityplus/`: first-party Beelink reproduction of the Step 3.7 Flash 198B-A11B ROCmFPX Q3 target plus Q8 MTP draft. Includes matched no-spec/MTP 4K rows, repeat-confirmed 16K MTP, a one-repeat 48K scout, native tool-call output, 256K allocation proof, hashes, exact commands, and a lifecycle-corrected harness. Server/capacity evidence, not direct `llama-bench`.
- `raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/`: isolated official ROCm 7.14 / PyTorch 2.11 / vLLM FP16 A/B on `gfx1151`. Enabling hipBLASLt changed aggregate throughput by +40.50%, +38.96%, and +41.54% at concurrency 8, 9, and 16; no material gain appeared at 1 and concurrency 4 regressed slightly.
- `raw/2026-07-16/llamacpp-b10046-rocm-integrated-host-buffer/`: official b10046 ROCm/HIP compatibility pass for merged PR #24233. The binary detected the full Strix Halo UMA pool and used `ROCm_Host` model, output, and compute buffers without a gfx-version override; includes the required local runtime-library-path caveat.
- `raw/2026-07-16/nemotron-cascade2-iq4xs/`: current Nemotron Cascade 2 direct speed plus small reasoning/instruct correctness checks.
- `raw/2026-07-16/agentworld-iq4xs/`: Qwen AgentWorld direct speed, terminal-environment simulation, and 128K Q8 KV allocation smoke.
- `raw/2026-07-16/nemotron-omni-mxfp4-b10034-sentinel/`: exact-artifact runtime sentinel showing the existing Omni MXFP4 route at 64.26 tg128 on b10034 versus 56.56 on b9747.
- `raw/2026-07-16/nemotron-omni-nvfp4-multimodal/`: NVFP4 language benchmark plus F16-projector image OCR smoke through the experimental multimodal CLI.
- `raw/2026-07-16/audex-text-mxfp4/`: Audex portable text-only GGUF speed and correctness smoke, with full-audio runtime and noncommercial-license caveats.
- `raw/2026-07-16/current-model-runtime-triage/`: dated runtime/model scan recording measured, blocked-before-download, specialized-runtime, and external-storage targets.
- `raw/2026-07-18/community-failsafe-corsair-thermal-sclk-issue24/`: complete imported Fail-Safe campaign with raw telemetry, commands, analyzers, harness files, bounded stock controls, historical service/module evidence, provenance, and contributor graph. Summarized in [`../THERMAL_STABILITY.md`](../THERMAL_STABILITY.md) and `community_thermal_sclk.csv`.
- `raw/2026-08-25/qwen38-community-runtime-update/`: dated scope and provenance note separating the local Ollama result, Kyanite's corrected 262K-class route, stock/MTP community rows, tuned performance reports, and the still-unpublished 65 t/s sidecar lead.
- `raw/2026-07-16/deepseek-v4-flash-ud-iq2-xxs/`: pinned three-shard DeepSeek V4 Flash `UD-IQ2_XXS` direct pass on official b10034. The 284.33B-parameter, 90.86GB artifact measured 155.64 pp512 / 13.27 tg128 over three repeats and answered the deterministic correctness smoke; capacity/current-model evidence, not a speed or broad quality claim.
- `../SMOKE_TESTS.md`: human-readable smoke-test notes and verdicts.
- `../charts/`: generated SVG charts derived from the CSV files.

## Raw Community Artifacts

- `raw/2026-05-07/community-qwen-coder-issue10/`: provenance note mapping the original Qwen3-Coder issue #10 comments to structured community CSV rows.
- `raw/2026-05-09/community-qwen36-issue10/`: raw Qwen3.6 Q4_0/Q4_K_M community rows from issue #10.
- `raw/2026-05-10/community-qwen36-source-build-issue10/`: summary and provenance for Fail-Safe's Qwen3.6 source/build/quant follow-up from issue #10.
- `raw/2026-05-10/community-power-issue6/`: provenance note for Fail-Safe's issue #6 wall-power rows covering Qwen3.6, gpt-oss-120b, and Qwen3-Coder-Next.
- `raw/2026-05-09/community-rpc-issue12/`: raw RPC matrix CSVs from issue #12.
- `raw/2026-05-10/community-rpc-followup-issue12/`: raw MiniMax failure snippets from issue #12.
- `raw/2026-05-10/community-usb4-tuning-issue13/`: raw USB4 tuning CSVs plus the experimental thunderbolt patch and Makefile from issue #13.
- `raw/2026-05-13/community-gmktec-wsl2-issue15/`: issue-comment provenance and TG512 raw CSV row for mottledMantis' GMKtec EVO-X2 WSL2/HIP baseline.
- `raw/2026-05-14/community-gmktec-native-issue16/`: raw native Ubuntu Vulkan/RADV CSV attachments for mottledMantis' GMKtec EVO-X2 reproduction.
- `raw/2026-05-19/community-gmktec-qwen-coder-issue17/`: raw generation-only and pp512/tg128 Qwen3-Coder UD-Q4_K_XL b9235 rows from mottledMantis' GMKtec EVO-X2.
- `raw/2026-05-19/community-gmktec-mtp-issue18/`: Qwen3.6 MTP IQ4_XS-Q8nextn b9235 community reproduction from mottledMantis' GMKtec EVO-X2.
- `raw/2026-05-16/latest-stack-b9172/`: local llama.cpp b9172 rerun; Qwen3-Next 80B improved to 59.06 t/s while Qwen3-Coder, Qwen3.6, and gpt-oss did not improve.
- `raw/2026-05-16/ollama-0.24.0-api/`: isolated Ollama 0.24.0 API check plus same-prompt 0.23.1 control; no speedup found.
- `raw/2026-05-16/lemonade-rocm-b1259-spotcheck/`: Qwen3-Next 80B ROCm spot check; HIP won pp512, Vulkan/RADV won tg128.
- `raw/2026-05-16/post-migration-smoke/`: confirms the Windows-partition-to-model-partition migration did not break the local `~/models` path.
- `raw/2026-05-16/beelink-power-telemetry/`: local amdgpu `PPT` telemetry during idle, Qwen3-Coder, and Qwen3.6 runs.
- `raw/2026-05-16/lucebox-dflash-preflight/`: Lucebox DFlash/PFlash clone and CMake HIP preflight; blocked locally by missing host ROCm dev toolchain.
- `raw/2026-05-16/npu-fastflowlm-preflight/`: non-invasive NPU visibility check; `amdxdna` and `/dev/accel/accel0` exist, but XRT/FastFlowLM are not installed.
- `raw/2026-05-16/vllm-preflight-refresh/`: refreshed kyuz0 vLLM container version/GPU visibility check.
- `raw/2026-05-16/mtp-server-qwen36-35b/`: `llama-server` MTP speculative-decoding sweep; Qwen3.6 MTP Q4_K_M averaged 87.53 t/s with `draft-n=2`, and repeated a 100.74 t/s best-prompt result with `draft-n=3`.
- `raw/2026-05-17/mtp-iq4xs-q8nextn/`: `llama-server` MTP speculative-decoding sweep with the IQ4_XS-Q8nextn quant; best six-prompt average was 90.80 t/s and best prompt was 110.61 t/s.
- `raw/2026-05-17/qwen3-coder-q4ks-server-ngram/`: Qwen3-Coder Q4_K_S `llama-server` ngram speculative-decoding check; best average was 95.21 t/s, below broad 100 t/s.
- `raw/2026-05-19/mtp-35b-iq4xs-llamacpp-9235/`: latest llama.cpp b9235 MTP rerun with Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn; best six-prompt average was 92.30 t/s and best prompt was 109.21 t/s.
- `raw/2026-05-19/qwen36-27b-mtp-q8-llamacpp-9235/`: official Qwen3.6 27B MTP Q8_0 test; MTP improved 7.74 t/s baseline to 14.59 t/s, but it is not a speed/headline route.
- `raw/2026-05-26/latest-llamacpp-b9334/`: latest llama.cpp b9334 / Mesa 26.1.1 spot check. Direct Qwen3-Coder did not beat the current direct headlines, but Qwen3.6 MTP IQ4_XS-Q8nextn improved to a 98.57 t/s six-prompt average with a 116.75 t/s best prompt.
- `raw/2026-05-27/latest-llamacpp-b9360/`: latest llama.cpp b9360 / Mesa 26.1.1 spot check. Direct Qwen3-Coder did not beat the current direct headlines, but Qwen3.6 MTP IQ4_XS-Q8nextn reached a repeat-confirmed 101.1 t/s six-prompt average with `draft-n=2`, `--poll 100`, and `-ub 1024`.
- `raw/2026-06-01/latest-llamacpp-de6f727-safe-clean/`: latest llama.cpp `de6f727aa` / Mesa 26.1.1 spot check. Direct Qwen3-Coder Q4_K_S measured 95.55 t/s tg128 with `mmap=0`, so it did not beat the current b9179 98.51 t/s direct headline.
- `raw/2026-06-01/qwen36-27b-mtp-latest-de6f727/`: latest llama.cpp `de6f727aa` / Mesa 26.1.1 sanity rerun for official Qwen3.6 27B MTP Q8_0. Baseline was 7.61 t/s and `draft-n=3` was 14.69 t/s, confirming this dense Q8 route is useful negative/control evidence rather than a speed path.
- `raw/2026-06-02/reddit-look-int-dot-reproduction/`: exact local reproduction attempt for a Reddit-reported GMKtec Qwen3-Coder 100 t/s command on llama.cpp `1fd5f4803`, plus a Qwen3.6 27B direct follow-up. The default Beelink build path stayed at 96.38-96.72 t/s with `int dot: 0`; a follow-up `glslc v2026.1` build enabled `int dot: 1` but still measured only 95.27-95.91 t/s in the completed checks. Qwen3.6 27B direct measured 7.70 t/s tg128.
- `raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/`: Qwen3-30B-A3B-Instruct-2507 scout on llama.cpp b9467 / Mesa 26.1.1. The `Q4_K_S` quant stayed below the Qwen3-Coder 98.51 t/s headline, but `IQ4_XS` reached 100.58 t/s r20 and 100.04 t/s r50 direct `llama-bench`, making it the first local direct 100+ t/s 30B-class Qwen row. Treat it as a separate general-instruct Qwen route, not as a Qwen3-Coder replacement.
- `raw/2026-06-02/high-power-policy-test/`: short local Beelink follow-up for a community high-power policy / thermal tuning report. GPU `high` plus CPU EPP `performance` improved this short b9467 Qwen3-Coder Q4_K_S run from 95.18 to 96.37 t/s tg128, but it did not reproduce the external 100 t/s GMKtec result and is advanced tuning context only.
- `raw/2026-06-02/community-windows-lmstudio-issue3/`: imported Windows / LM Studio / MS-S1-Max community report from issue #3, including the benchmark script, CSV output, and hardware telemetry. This is serving/API evidence, not a native Linux `llama-bench` comparison.
- `raw/2026-06-02/community-reddit-look-qwen-coder/`: provenance note for Look_Over_There's Reddit GMKtec EVO-X2 tuned Qwen3-Coder `Q4_K_S` report, including the reported 99.9-100.0 t/s result, thermal repaste/pad qualifier, and high-power policy caveat.
- `raw/2026-06-03/community-nimo-issue4/`: imported Nimo AI Mini PC community bundle from issue #4, including system metadata, reproducibility notes, manifest, raw benchmark rows, thermal telemetry, StepFun, Qwen 122B MTP, and Qwen3-Coder-Next follow-up notes. Summarized in `../COMMUNITY_NIMO.md` and `community_nimo_issue4.csv`.
- `raw/2026-06-06/community-nimo-gemma4-qat-issue4/`: Nimo AI Mini PC issue #4 follow-up for Gemma 4 QAT Q4_0 on 12B, 26B-A4B, and 31B, including plain Vulkan baselines, non-QAT MTP heads, matched QAT MTP heads, acceptance rates, power notes, and the original `PARALLEL=2` MTP crash caveat. Atomic PR #26 later fixed that crash upstream; fresh post-merge 2-slot numbers are still needed.
- `raw/2026-06-03/minimax-m27-ud-iq4xs-local-smoke/`: large-model feasibility scout showing MiniMax M2.7 `UD-IQ4_XS` can load and generate locally on one 128GB Strix Halo system. This is capacity/adoption evidence, not a speed headline.
- `raw/2026-06-03/deepseek-v4-flash-q2k-download-attempt/`: DeepSeek V4 Flash `Q2_K` download attempt. The run produced no benchmark claim; it documents 100GB+ model distribution/resume friction.
- `raw/2026-06-03/large-model-feasibility-scan/`: triage notes for large current-model targets such as Kimi K2.6, MiniMax M2.7/M3, DeepSeek V4 Flash, and GLM-5.1. This is adoption-friction evidence, not benchmark output.
- `raw/2026-06-03/qwen3-coder-iq4xs-direct-scout/`: Qwen3-Coder 30B-A3B `IQ4_XS` direct scout. It measured 90.44 t/s tg128 and is a negative/control row showing that `IQ4_XS` alone does not replace the Qwen3-Coder Q4_K_S headline.
- `raw/2026-06-03/qwen3-30b-a3b-neo-max-iq4xs-direct-scout/`: alternate Qwen3 30B-A3B NEO-MAX `IQ4_XS` direct scout. It measured 87.39 t/s tg128 and shows the 2507 100 t/s route does not generalize to every 30B-A3B IQ4_XS file.
- `raw/2026-06-03/qwen35-35b-a3b-iq4xs-direct-scout/`: Qwen3.5 35B-A3B `IQ4_XS` direct scout. It measured 75.22 t/s tg128 and is a current/larger-Qwen comparator, not a speed headline.
- `raw/2026-06-04/latest-model-viral-scan/`: triage notes for fast-moving current model targets, including Gemma 4, LFM2.5, Qwen3.5/Qwen3.6, Kimi, MiniMax, DeepSeek, and Nemotron. Do not treat this note as a benchmark claim unless a linked raw benchmark exists.
- `raw/2026-06-04/gemma-4-12b-it-direct-scout/`: current-model scout for Gemma 4 12B IT `IQ4_XS` and `Q4_K_M` on direct `llama-bench` Vulkan/RADV.
- `raw/2026-06-04/lfm25-8b-a1b-q4km-direct-scout/`: current-model scout for LFM2.5 8B-A1B `Q4_K_M`, useful as a small-MoE speed/currentness comparison.
- `raw/2026-06-04/nemotron-3-nano-30b-a3b-iq4xs-direct-scout/`: Nemotron 3 Nano 30B-A3B `IQ4_XS` direct `llama-bench` scout after the Nemotron 3 Ultra release. This is the practical single-box NVIDIA Nemotron route found in this scan, not a Nemotron 3 Ultra benchmark.
- `raw/2026-06-04/nemotron-3-super-120b-a12b-udiq4xs-direct-scout/`: Nemotron 3 Super 120B-A12B `UD-IQ4_XS` direct `llama-bench` scout. This is a direct 120B-class GGUF capacity/current-model route, not a speed headline.
- `raw/2026-06-04/qwen35-9b-q4km-direct-comparator/`: Qwen3.5 9B `Q4_K_M` comparator for current Gemma/Qwen discussion. Useful context, not a newest-Qwen headline.
- `raw/2026-06-05/model-update-scan/`: latest model/runtime search and dry-run size notes for fast-moving model targets, including Nemotron Ultra/Super, LFM2.5, DeepSeek, Kimi, GLM, and Gemma. These are triage notes unless paired with a raw benchmark directory.
- `raw/2026-06-05/latest-llamacpp-intdot-regression/`: latest/int-dot practical scout for LFM2.5 8B-A1B, Nemotron Nano 30B-A3B, Nemotron Super 120B-A12B, Qwen3-30B-A3B-Instruct-2507, and Qwen3-Coder UD-Q4_K_XL. This adds LFM2.5 small-MoE speed evidence and Nemotron Super capacity evidence; it does not replace the older Qwen3-Coder headline.
- `raw/2026-06-05/deepseek-v4-flash-0xsero-load-failure/`: DeepSeek V4 Flash 0xSero/Spark-Mini smoke attempts. A smaller local file existed, but current local `llama-bench` smoke attempts failed to load it. This is loadability/setup-friction evidence, not a performance claim.
- `raw/2026-06-07/latest-llamacpp-b9544-regression/`: latest `llama.cpp` b9544 Vulkan/RADV regression control for Qwen3-30B-A3B-Instruct-2507, Qwen3-Coder UD-Q4_K_XL, LFM2.5, and Nemotron Super. The sentinel rows showed no b9544 regression.
- `raw/2026-06-07/qwen3-coder-q4ks-b9544-refresh/`: exact SHA-matched Qwen3-Coder 30B-A3B `Q4_K_S` speed-first file redownloaded and rerun on b9544. It reproduced around 98 t/s but did not beat the older b9179 strict-clean 98.51 t/s headline.
- `raw/2026-06-11/latest-llamacpp-ac4cddeb-vulkan-clean/`: latest `llama.cpp` ac4cddeb0 Vulkan/RADV direct controls for Qwen3-30B-A3B-Instruct-2507, Qwen3-Coder Q4_K_S, LFM2.5, Gemma 4 12B/26B QAT, Nemotron Super, Qwen3.6 27B NVFP4, plus DeepSeek V4 Flash Spark-Mini load-failure evidence.
- `raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/`: first-party Gemma 4 26B-A4B QAT `llama-server` six-prompt route with no-spec baseline, matched MTP head, sweep rows, and a 110.00 t/s best repeat. Server/speculative evidence, not direct `llama-bench`.
- `raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/`: cold repeat of the Gemma 4 26B-A4B QAT matched-head MTP route after stopping nonessential local docflock/VM workload while leaving T3 and Hermes untouched. It measured 102.69 t/s across six prompts.
- `raw/2026-06-12/gemma4-26b-qat-mtp-t3-only-repeat-ac4cddeb/`: T3-only repeat of the same Gemma 4 26B-A4B QAT matched-head MTP route after stopping Hermes, Ollama, RustDesk, docflock/ffmpeg, VM, and browser-class noise. It measured 107.42 t/s across six prompts and explains the gap between the 102.69 t/s cold repeat and 110.00 t/s best repeat.
- `raw/2026-06-12/community-devoidfury-cachyos-rocm-zendnn/`: community Beelink GTR9 Pro CachyOS / ROCm 7.2.4 / ZenDNN backend-crossover report from devoidfury. Qwen3.6 27B MTP `UD-Q6_K_XL` measured 303.20 pp5000 on ROCm versus 155.89 pp5000 on Vulkan, while decode stayed around 8 t/s; VMM and `GGML_HIP_ROCWMMA_FATTN` caveats are preserved.
- `raw/2026-06-14/community-ciru-evox2-nixos-npu-rocmfp4/`: provenance note for ciru-ai's external GMKtec EVO-X2 / NixOS / IOMMU-on / NPU-aware evidence artifact. The full source artifact remains in [`ciru-ai/strix-halo-evo-x2-evidence`](https://github.com/ciru-ai/strix-halo-evo-x2-evidence); this guide imports a compact metric subset in `community_ciru_evox2_metrics.csv`.
- `raw/2026-06-21/community-failsafe-corsair-mimo25-issue26/`: Fail-Safe Corsair AI Workstation 300 `ai-2` MiMo-V2.5 `UD-IQ2_M` community capacity row, with `pp512` prompt-processing evidence and compact wall-power/GPU telemetry summary. Keep it separate from generation/headline claims because the pasted CSV row has `n_gen=0`.
- `raw/2026-06-24/community-minix-er939-ollama-issue27/`: provenance note for papagenic's Minix Elite ER939 Ai Ollama 0.30.10 issue #27 report. It is buyer-path evidence for Ubuntu 26.04 / kernel 7.0 / Mesa 26.1.3 on another chassis, not direct `llama-bench` headline evidence.
- `raw/2026-06-21/rocmfp4-crown-halo-dynamic-mtp-smoke/`: first-party Beelink smoke for `jcbtc/qwen3.6-35b-a3b-crown-halo-mtp-dynamic` through the `charlie12345/rocmfp4-llama` HIP-only Distrobox build. The route loads and serves with native MTP, but the local smoke does not reproduce ciru-ai's higher community dynamic-MTP speed band.
- `raw/2026-06-21/rocmfpx-chadrock-ace-saber-helper-repro/`: successful first-party Beelink helper-route repro for ciru-ai's CHADROCK ACE/SABER ROCmFPX / ROCmFP4 MTP path. The pinned `ciru-ai/ROCmFPX` helper runner and CHADROCK model reproduced 139.93-140.40 t/s gen512 on a 3946-token high-acceptance prompt, with gen2048 at 127.77 t/s. Server/speculative evidence, not direct `llama-bench`.
- `raw/2026-06-21/nemotron-3-nano-omni-mxfp4-b9747-smoke/`: first-party Beelink direct `llama-bench` smoke for `unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF` `MXFP4_MOE` on the official `llama.cpp` b9747 Vulkan binary. It measured 1277.60 pp512 / 56.56 tg128. Useful current NVIDIA Omni/FP4 support evidence, not a speed headline.
- `raw/2026-06-02/modern-model-clean-followup/`: modern-model follow-up after Reddit feedback. Qwen3-Coder-Next 80B-A3B IQ4_XS measured 61.91 t/s tg128 and 738.98 t/s pp512 on b9467. A Qwen3.6 MTP b9360 repeat averaged 97.08 t/s across six prompts, with code prompts above 105 t/s; useful nuance for the experimental server/speculative route, not a new direct headline.
- `raw/2026-06-02/qwen3-coder-next-iq4xs/`: earlier modern Qwen3-Coder-Next 80B-A3B IQ4_XS Vulkan/RADV row. It measured 61.68 t/s tg128 and 735.72 t/s pp512, useful for current-model context but superseded by the b9467 repeat in `raw/2026-06-02/modern-model-clean-followup/`.
- `raw/2026-07-21/unsloth-rocm72-train-export-smoke/`: pinned first-party Unsloth/ROCm workflow qualification. Radeon GPU detection, one-step SFT, checkpoint inference, `Q4_K_M` export, ROCm `llama.cpp` inference, and post-restart loading from the host-persisted artifact passed. This is workflow compatibility evidence, not useful fine-tuning quality or a speed headline.

## Column Changes

Columns are appended at the end of a header; existing columns are not renamed or
reordered. Additions are listed here with their date.

- 2026-11-22, `benchmarks.csv`: `pp_test_tokens` and `tg_test_tokens` added
  for separate direct tests. The older 512-token shorthand moves from the
  prompt/context columns to the prompt-only test column where a prompt rate
  was recorded. The generation-only test used 128 tokens.
- 2026-11-22, `mtp_speculative.csv`: appended `contributor` for credited
  community measurements.
- 2026-10-01, `benchmarks.csv`: `speculation` and `evidence_class` added.
  - `speculation` is `none`, `mtp:<n>` (draft tokens; Ollama-default MTP counts as
    MTP), `dflash:<n>` (draft tokens; no row uses it yet) or `unknown` when the
    retained evidence does not establish it. `none` is
    used for `llama-bench` rows, because `llama-bench` does not run speculative
    drafting, and for Ollama rows whose recorded model manifest (`07d35212591f`)
    carries no draft parameter (checked in the 2026-09-26 manifest bundle). The
    2026-08-15 Qwen3.8 27B row is `mtp:4` (`draft_num_predict 4`; `draft-mtp` was
    logged only in the same-service 64K run). Older Ollama rows without recorded
    manifest evidence stay `unknown`.
  - `evidence_class` is `direct-llama-bench` for `tool` = llama-bench and
    `ollama-service` for rows measured through a running Ollama (API or CLI), which
    keeps direct and API results separate for readers of this one file.
    First-party versus community stays in `status` and `system`.

## Raw Index, 2026-08-15 To 2026-09-26

Every dated folder under `raw/` for this window, plus the redaction note. The
entries above index only some earlier folders.

- `raw/REDACTION.md`: 2026-09-26 note on what was redacted from text files under `raw/` after capture: the maintainer's home directory became `~`, the host name `<host>`, private LAN addresses `<lan-ip>`, and listening-port and top-process sections were reduced to benchmark-runtime lines; a 2026-10-03 follow-up replaced desktop application names in the two 2026-09-26 bundles `strict-clean-headline-b11146` and `64gb-tier-30b-candidates-b11146` by categories and the account name in file-owner columns by `<user>`. Benchmark numbers, commands, model file names, kernel, Mesa, runtime builds, firmware and power fields were not changed, and files listed in `SHA256SUMS` manifests were left untouched.
- `raw/2026-08-15/qwen38-27b-ollama-03213-vulkan-radv/`: first-party official Qwen3.8 27B Ollama 0.32.13 Vulkan/RADV route: nine warm API repeats (292.49 prompt / 20.42 generation t/s with Ollama-default MTP drafting, relabelled 2026-09-26), image, tool, thinking and exact-retrieval smokes through 50,059 prompt tokens, and a recoverable Vulkan device loss at 56,051 tokens.
- `raw/2026-08-18/community-gmktec-gemma4-issue4/`: community-reported direct `llama-bench` rows for Gemma 4 26B-A4B `UD-Q4_K_M` on a GMKtec EVO-X2 96GB (Ubuntu 26.04, Mesa 26.0.3, b9235), posted 2026-08-18 on issue #4 and normalized from the issue comment; one pasted field was restored and is documented in the bundle README.
- `raw/2026-08-21/community-reddit-ornery-ub-clamp/`: community-reported Reddit comment from a separate Beelink GTR9 Pro (Ubuntu 24.04): `llama-bench` Qwen3.6-35B-A3B `UD-Q4_K_M` with stock Mesa 25.2.8 and Mesa 26.1.7 and with `-b 256 -ub 1024` versus `-b 2048 -ub 512` (pp512 733.90 to 1105.75 t/s as reported); kernel, BIOS UMA and build number were not reported.
- `raw/2026-08-25/qwen38-community-runtime-update/`: dated scope and provenance note for the Qwen3.8 community and runtime reports (listed above).
- `raw/2026-08-26/community-gmktec-issue4/`: community-reported four-model follow-up on the same GMKtec EVO-X2 (kernel 7.0.0-30, runtime labelled `llama.cpp v0.3.0` commit `c1d0e7a` by the contributor): four hashed direct pp512/tg128 CSVs, submitted 2026-08-26 and imported 2026-09-08. Model files were not rehashed here; the separate server and Q6/draft observations are narrative-only.
- `raw/2026-08-30/b10687-vulkan-sentinel/`: first-party b10687 (`c841aee`) Vulkan/RADV sentinel on kernel 7.0.0-30 and Mesa 26.1.7 for Qwen3-Coder 30B-A3B and Qwen3-Next 80B-A3B `UD-Q4_K_XL` (20 repeats). It starts a separately recorded current-stack lane and is not a control for the kernel-6.19.4 headline rows.
- `raw/2026-08-30/qwen38-flash-next-scout/`: first-party Qwen3.8-Flash-Next `UD-IQ4_XS` direct scout (about 93.7GB, three shards; 394.73 pp512 / 27.16 tg128, 10 repeats) on the same stack, with a separate arithmetic smoke. Capacity and direct-speed evidence only. `raw/2026-08-30/artifact-sha256.txt` lists the SHA-256 values of the three artifacts used that day.
- `raw/2026-09-26/qwen38-27b-ollama-03215-mtp-vs-nodraft/`: first-party matched pair on Ollama 0.32.15: `qwen3.8:27b-q4_K_M` (no draft) 12.89 versus `qwen3.8:27b-mtp-q4_K_M` (Ollama-default MTP) 22.71 generation t/s over nine warm repeats each, same model blob, routine background load.
- `raw/2026-09-26/qwen36-35b-a3b-ollama-03215-manifest-mtp-check/`: first-party check of the `qwen3.6:35b-a3b` beginner tag on its earlier manifest (70.25 t/s), its current MTP manifest (74.51 t/s) and the same blob without drafting (70.35 t/s), nine warm repeats each, routine background load; the harness differs from the 2026-07-10 beginner-path row.
- `raw/2026-09-26/strict-clean-headline-b11146/`: first-party direct `llama-bench` re-check of headline rows on v0.5.0 (b11146) with same-night controls. Despite the directory name this is a controlled re-check on a host that was not fully idle; see [BENCHMARKS.md](../BENCHMARKS.md#2026-09-26-controlled-re-check-not-a-fully-idle-host-on-llamacpp-b11146). It changes no headline number.
- `raw/2026-09-26/64gb-tier-30b-candidates-b11146/`: first-party routine direct `llama-bench` scout of Nemotron 3.5 Lightning, Laguna XS 2.1 and Muse Glimmer 30B on b11146 with a two-prompt smoke; no server, MTP, DFlash or vision result and no 64GB fit claim (see [CURRENT_MODELS.md](../CURRENT_MODELS.md#2026-09-26-30b-class-scout-b11146-routine)).

## Status Values

- `measured-local`: measured on this guide's Beelink GTR9 Pro and suitable for current claims.
- `community-reported`: reported by another Strix Halo user through an issue, discussion, or PR; useful validation, but not a headline claim unless explicitly promoted with scope.
- `historical-local`: measured locally in an older stack state; useful context, not the current headline.
- `external-reference`: measured by another source and cited for comparison.
- `smoke-test`: short validation run, not a full benchmark campaign.
- `candidate-not-measured`: tracked candidate for the next campaign; no local performance claim yet.
- `failed-local`: local attempt failed; retained as a negative result so the guide does not imply unsupported combinations work.
- `measured-local-ppt`: measured on this guide's Beelink using amdgpu `PPT` telemetry. This is not wall power.

## Required Metadata for New Rows

Every new benchmark row should include:

- date
- system
- kernel
- Mesa/RADV or ROCm version
- backend and driver
- tool and build/commit where available
- speculation (`none`, `mtp:<n>`, `dflash:<n>` or `unknown`)
- model name
- quant
- prompt/context settings
- pp and/or tg result
- source command or source reference
- status

For server shootout rows, also include:

- API surface and endpoint tested
- streaming status
- tool-calling status
- setup friction
- best-fit use case
- limitations

If any of those are unknown, leave the cell blank rather than guessing.

## Headline Claim Rows

Every row in `headline_claims.csv` should point to evidence that already exists
in this repository. Do not add a new headline row until the supporting CSV, raw
evidence path, and chart or explicit `n/a` chart value are known.
