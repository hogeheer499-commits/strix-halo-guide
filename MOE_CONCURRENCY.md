# AMD MoE Concurrency: Density-Gate Evidence

Status: controlled b9979 optimization evidence on 2026-07-13 plus official regression sentinels on b10034 (2026-07-16) and b12321 (2026-11-12, 30B model only); the Vulkan changes remain experimental and opt-in.

This page answers a practical server question:

> Why can aggregate decode throughput fall when a ninth concurrent MoE sequence is added on Strix Halo, and which backend or dispatch policy should a buyer use?

The short answer is that this is a fixable Vulkan dispatch problem, not a Strix Halo memory-capacity limit. Official `llama.cpp` b9979 uses fixed eight-column thresholds, and the drop was still present on official b12321 in November 2026. An AMD/RADV density gate removes most of the 8-to-9 cliff on both tested MoE shapes without changing concurrency 1-8. A separate dense threshold of 16 helps most at concurrency 9-12, but regresses the 30B and 80B rows at concurrency 16 versus the density gate alone, so it is not a universal default.

Do not compare these aggregate server numbers with direct single-stream `llama-bench` headlines. At concurrency 9, nine sequences contribute to the reported aggregate decode rate.

## Latest Official Runtime Sentinel

Official `llama.cpp` b12321 was retested on 2026-11-12 with the same Qwen3-Coder 30B-A3B artifact, Q4_0 KV, pp512/tg128 per sequence, and concurrency 8/9 shape. b12321 includes upstream [PR #29182](https://github.com/ggml-org/llama.cpp/pull/29182) ("vulkan: MOE aware mul_mat_id tile selection"), merged on 2026-09-29. The official b10034 build from July ran in the same session as a control.

| Build | Repeats | np8 | np9 | Change |
| --- | ---: | ---: | ---: | ---: |
| b10034, same-day control | 3 | 238.31 t/s | 143.97 t/s | **-39.59%** |
| b12321, current official | 8 | 256.30 t/s | 162.06 t/s | **-36.77%** |

The current official Vulkan release therefore does not remove the 8-to-9 cliff on this model. Both rates are higher than on the control (np8 +7.6%, np9 +12.6%), but the drop is about as deep. The b12321 np8 repeats ranged from 229.46 to 264.28 t/s, with the first run lowest; np9 stayed within 159.25-162.60 t/s. The Qwen3-Next 80B-A3B artifact was no longer on the test system and was not re-measured, and the density-gate patch was not rebuilt against b12321.

Raw evidence: [`data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/`](data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/).

### Earlier Sentinel: b10034

Official `llama.cpp` b10034 was retested on 2026-07-16 with the same two exact model artifacts, Q4_0 KV, pp512/tg128 per sequence, and concurrency 8/9 shape. Each model received three cooled repeats.

| Model | b10034 np8 | b10034 np9 | Change |
| --- | ---: | ---: | ---: |
| Qwen3-Coder 30B-A3B | 232.69 t/s | 145.79 t/s | **-37.34%** |
| Qwen3-Next 80B-A3B | 144.61 t/s | 98.78 t/s | **-31.69%** |

b10035 adds only a CUDA extraction change, so it did not require a separate Vulkan sentinel. The b9979 campaign below remains the source for the opt-in density-gate A/B, correctness, and backend comparison; both sentinels are deliberately narrow stock-runtime regression checks.

Raw evidence: [`data/raw/2026-07-16/llamacpp-b10034-vulkan-sentinel/`](data/raw/2026-07-16/llamacpp-b10034-vulkan-sentinel/).

## Run The 8-Versus-9 Test Yourself

You need a Strix Halo system on Vulkan/RADV, an [official `llama.cpp` release](https://github.com/ggml-org/llama.cpp/releases) for Ubuntu with Vulkan, and a MoE model as a GGUF file. Run this from the unpacked release directory. It loads the model once, measures eight and then nine parallel sequences, and prints one line:

```bash
./llama-batched-bench \
  -m /path/to/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf \
  -c 65536 -ngl 999 -fa on \
  -ctk q4_0 -ctv q4_0 --load-mode none \
  -npp 512 -ntg 128 -npl 8,9 \
  --output-format jsonl 2>/dev/null | python3 -c '
import json, sys
tps = {}
for line in sys.stdin:
    if line.startswith("{"):
        row = json.loads(line)
        tps[row["pl"]] = row["speed_tg"]
print(f"8 parallel: {tps[8]:.1f} t/s | 9 parallel: {tps[9]:.1f} t/s | change: {(tps[9] / tps[8] - 1) * 100:+.1f}%")'
```

Applied to the [saved b12321 repeat 7](data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/qwen30-b12321-r7.jsonl), the formatter prints `8 parallel: 264.3 t/s | 9 parallel: 162.5 t/s | change: -38.5%`.

- b12321 rejects the older `--no-mmap` flag. On an older build that rejects `--load-mode none`, use `--no-mmap` instead; b10034 needs it.
- The numbers are aggregate decode rates over all sequences, not single-stream speed.
- Let the system cool before each run and repeat it at least three times. The first run after a model load can read low at eight sequences.
- A result that does **not** show the drop is as useful as one that does. Post both numbers with your system, BIOS version, `llama.cpp` build, model file and Mesa version in [Discussions](https://github.com/hogeheer499-commits/strix-halo-guide/discussions).

## What Was Tested

Hardware and workload:

- Beelink GTR9 Pro, Ryzen AI MAX+ 395 / Radeon 8060S, 128 GB unified memory
- Ubuntu 24.04, Mesa/RADV, `accelerator-performance`, explicit high GPU DPM during each measured run
- official `llama.cpp` b9979 source commit `4114ba18b208c2e9c1689a8316d410e649309dbc`
- `llama-batched-bench`, pp512/tg128 per sequence, Q4_0 KV, 65,536-token context
- each controlled run cooled below 50 C before measurement
- five repeats for 30B at concurrency 8/9/12/16; three repeats for 80B and Lemonade ROCm

Models:

| Model | Quant | Expert shape | Why it is here |
| --- | --- | --- | --- |
| Qwen3-Coder 30B-A3B | `UD-Q4_K_XL` | 128 experts, top-8 | Practical current coding route and a second expert shape. |
| Qwen3-Next 80B-A3B | `UD-Q4_K_XL` | 512 experts, top-10 | Matches the many-expert/top-10 topology at the center of upstream issue #25356, although it is not the exact artifact named there. |

Dispatch modes:

| Route | Meaning |
| --- | --- |
| Vulkan stock | Unmodified b9979 runtime behavior; fixed eight-token MMV thresholds. |
| Vulkan density | Opt-in `n_tokens * n_experts_used <= 2 * n_expert`, capped at 64 tokens. |
| Vulkan density + dense16 | Same expert density gate plus a separate ordinary dense MMV threshold of 16. |
| Lemonade ROCm | Existing optimized Lemonade `llamacpp-rocm` b1259 comparator; not a same-commit backend build. |

The patch is disabled by default. It is activated only with `GGML_VK_DENSITY_GATE=1`; dense16 additionally requires `GGML_VK_MMV_MAX_COLS=16`. This prevents the known NVIDIA-Vulkan regression from becoming a default behavior.

## Controlled Repeat Results

Aggregate decode tokens/s, mean with standard deviation in parentheses:

### Qwen3-Coder 30B-A3B

| Concurrency | Vulkan stock | Vulkan density | Density + dense16 | Lemonade ROCm |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 228.18 (0.04) | 228.36 (0.21) | 228.11 (0.08) | 191.78 (0.38) |
| 9 | 147.19 (0.09) | 210.07 (0.08) | **234.12 (0.58)** | 200.89 (0.49) |
| 12 | 177.02 (0.08) | 236.70 (0.05) | **246.13 (0.76)** | 240.79 (1.10) |
| 16 | 212.66 (0.06) | 266.07 (0.17) | 227.20 (0.11) | **287.64 (0.84)** |

At concurrency 9, density improves stock by **42.7%** and density+dense16 by **59.1%**. The stock 8-to-9 drop is 35.5%; density reduces it to 8.0%, while density+dense16 removes it on this model. At concurrency 16, however, density alone is substantially better than dense16.

### Qwen3-Next 80B-A3B

| Concurrency | Vulkan stock | Vulkan density | Density + dense16 | Lemonade ROCm |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 144.88 (0.24) | 145.02 (0.57) | 144.76 (0.35) | 112.19 (0.37) |
| 9 | 100.15 (0.13) | 125.48 (0.11) | **142.72 (0.30)** | 116.90 (0.36) |
| 12 | 113.26 (0.06) | 138.46 (0.24) | **144.97 (0.38)** | 130.50 (0.36) |
| 16 | 126.61 (0.12) | **150.82 (0.21)** | 131.08 (0.10) | 143.32 (0.39) |

At concurrency 9, density improves stock by **25.3%** and density+dense16 by **42.5%**. The stock 8-to-9 drop is 30.9%; density+dense16 reduces it to 1.4%. This independently confirms the issue on a 512-expert/top-10 model.

Charts:

- [`charts/moe_density_gate_30b.svg`](charts/moe_density_gate_30b.svg)
- [`charts/moe_density_gate_80b.svg`](charts/moe_density_gate_80b.svg)

## Practical Decision Table

| Workload | Start with | Reason |
| --- | --- | --- |
| One interactive user or up to eight parallel sequences | Stock Vulkan/RADV | The gate does not materially improve concurrency 1-8. Keep the simplest supported path. |
| Fixed concurrency around 9-12 and willing to run an experimental build | Density+dense16 | Best measured 9-12 aggregate throughput on both tested models. Do not generalize it to concurrency 16. |
| Variable concurrency around 9-16 | Density gate alone | Safer experimental compromise; large gains over stock without the dense16 regression at 16. |
| 30B service at 16 or more parallel sequences | Compare density Vulkan with Lemonade ROCm | ROCm wins this 30B matrix from concurrency 16 and remains strongest through most high-concurrency rows. |
| 80B service through concurrency 64 | Density Vulkan | This particular 80B model remained faster on tuned Vulkan than the older Lemonade b1259 comparator. |
| Beginner local chat | Ollama/Vulkan buyer path | This experiment is advanced server tuning, not a replacement for the setup script or beginner path. |

This is exactly why the guide should not say "ROCm always wins batching" or "Vulkan is always faster." The crossover depends on model topology and target concurrency.

## Correctness And Thermal Controls

- stock, density, and density+dense16 each passed **790/790** Vulkan `MUL_MAT_ID` backend tests
- stock and density+dense16 each passed **956/956** ordinary Vulkan `MUL_MAT` backend tests
- fixed-prompt, temperature-zero model output was text-identical across all three Vulkan modes
- controlled 30B repeats peaked at 86 C stock, 86 C density, 87 C density+dense16, and 79 C ROCm
- controlled 80B repeats peaked at 82 C stock, 80 C density, 81 C density+dense16, and 85 C ROCm

The telemetry field named PPT is `amdgpu` sysfs APU/GPU package telemetry. It is not wall power, so this page does not make wall-energy or efficiency claims.

## Vendor And Engineering Value

The important product conclusion is not merely that one benchmark became faster:

> A multi-user throughput bottleneck on Strix Halo can be reproduced, scoped to Vulkan dispatch behavior, corrected without harming low concurrency in the measured AMD routes, and translated into workload-specific buyer guidance.

That gives OEMs and AMD a concrete engineering question instead of a vague performance complaint. Useful next validation would be:

- a second Strix Halo system with firmware, fan profile, and chassis metadata
- AMD/RADV engineering review of a vendor-conditioned or runtime-tuned dispatch policy
- grouped/segmented `mul_mat_id` shader work that fills cooperative-matrix tiles instead of selecting between two incomplete paths
- same-commit Vulkan/HIP comparison to replace the older Lemonade comparator

Upstream issue: [`ggml-org/llama.cpp#25356`](https://github.com/ggml-org/llama.cpp/issues/25356), closed as stale on 2026-10-15, without a fix.

## Evidence

- machine-readable detail: [`data/moe_density_gate.csv`](data/moe_density_gate.csv)
- repeat-aware summary: [`data/moe_density_gate_summary.csv`](data/moe_density_gate_summary.csv)
- raw logs, telemetry, patch, commands, correctness output, and host snapshot: [`data/raw/2026-07-13/llamacpp-b9979-amd-density-gate/`](data/raw/2026-07-13/llamacpp-b9979-amd-density-gate/)
- November 2026 stock-runtime sentinel with same-day control: [`data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/`](data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/)

Related practical pages:

- beginner setup: [`README.md#quick-start-6-steps`](README.md#quick-start-6-steps)
- workload recommendations: [`BEST_KNOWN_PROFILES.md`](BEST_KNOWN_PROFILES.md)
- current runtime and model status: [`CURRENT_MODELS.md`](CURRENT_MODELS.md)
