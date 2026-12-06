# Qwen4 knob map and hardware PASS — December 6, 2026

**Shared workstation, exploratory · December 6, 2026.** One 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S, Ubuntu 24.04.5, Mesa RADV 26.3.1). All files in this folder are redacted for public release: local paths are reduced to filenames, and private hostnames, accounts, UIDs and unrelated process details are omitted. See [`QWEN4_STRIX_HALO.md`](../../../../QWEN4_STRIX_HALO.md#which-settings-are-worth-changing).

## Files

- [`selftest-llamacpp-pass.json`](selftest-llamacpp-pass.json) — full 2K hardware `PASS` on `llama.cpp b12992` (`balanced`, 41/41 GPU layers, one cold and three warm runs).
- [`selftest-ollama-pass.json`](selftest-ollama-pass.json) — native Ollama `0.40.21` Vulkan `PASS` (`balanced`, pinned manifest `2590105c1e3f`, verified Radeon 8060S Vulkan0 runner 42/42 layers, cold + 3 repeat samples, and 3/3 warm tool round-trips).
- [`matched-benchmarks-b13023.jsonl`](matched-benchmarks-b13023.jsonl) — matched `llama-bench` `b13023` comparison across ggml-org `Q4_K_M`, Unsloth `UD-Q4_K_XL`, Ollama weights, Qwen3.6 control, and closing ggml-org check (`balanced` verified per row).
- [`mtp-task-runs-layer1.json`](mtp-task-runs-layer1.json) — paired MTP off/on task timings (`balanced`) and verified accepted draft token counts.
- [`knob-map-layer23.json`](knob-map-layer23.json) — 36-job tuning sweep (`b12992` vs `b13023`, PLE table placement, batch/ubatch sizes, KV cache `f16` vs `q8_0` at 32K/64K, MTP depth 0–3 on ggml/Unsloth and 0/1/2/4 on Ollama, thinking with 6,144-token cap, `Q8_0`, and ROCm vs Vulkan).
- [`combo-checks.json`](combo-checks.json) — verified combined settings (`Q4_K_M` + `-b 2048 -ub 2048` + `MTP 2` for speed and 32K context; `Q8_0` + thinking + `MTP 2` on the Python repair task; `Q8_0` + `-b 2048 -ub 2048` + `MTP 2` speed), each with `balanced` sampled before, during and after the job.
- [`option-b-checks.json`](option-b-checks.json) — four additional `balanced`-verified checks: Recipe 1 `ollama create` Modelfile verification (`draft_num_predict 2` without per-request override), end-to-end multi-file coding-agent loops on `Q8_0 + thinking + MTP 2` (including empty `new_text=""`) and `Q4_K_M + -b 2048 -ub 2048 + MTP 2`, and a 128K (`131,072`-token) fresh document + cached follow-up probe.
