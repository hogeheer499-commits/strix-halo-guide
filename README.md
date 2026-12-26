# Strix Halo Guide: AMD Ryzen AI MAX+ 395 Local LLM Setup & Benchmarks

**Measured on real hardware, raw logs included.** Maintained by a software engineer whose work has been [accepted into llama.cpp, Lemonade and 11 other open-source projects](UPSTREAM_CONTRIBUTIONS.md).

[![llama.cpp: pull request merged](https://img.shields.io/badge/llama.cpp-8250df?style=flat-square)](UPSTREAM_CONTRIBUTIONS.md#strix-halo-and-local-runtime-work-most-relevant-to-this-guide)
[![Lemonade, the AMD-sponsored local AI server: pull request merged](https://img.shields.io/badge/Lemonade-8250df?style=flat-square)](https://github.com/lemonade-sdk/lemonade/pull/3004)
[![llmfit: Strix Halo detection fix merged](https://img.shields.io/badge/llmfit-8250df?style=flat-square)](https://github.com/AlexsJones/llmfit/pull/842)
[![whichllm: Strix Halo detection fix merged](https://img.shields.io/badge/whichllm-8250df?style=flat-square)](https://github.com/Andyyyy64/whichllm/pull/154)
[![Qwen Code: 5 pull requests merged](https://img.shields.io/badge/Qwen_Code-8250df?style=flat-square)](https://github.com/QwenLM/qwen-code/pull/7258)

## Run Qwen4 on your Strix Halo

**New, December 10:** [Qwen4 on the NPU](QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10) · [deeper MTP drafts for code](QWEN4_STRIX_HALO.md#mtp-draft-depth) · [Compare your Qwen4 results](https://github.com/hogeheer499-commits/strix-halo-guide/discussions/36) · [Ciru MASTERCLASS measured on our Beelink (December 11)](QWEN4_STRIX_HALO.md#ciru-masterclass)

**128 GB + Ubuntu 24.04?** Run this in a terminal to launch the setup helper. [Check the prerequisites](#qwen4-launcher-prerequisites).

```bash
git clone --depth 1 https://github.com/hogeheer499-commits/strix-halo-guide &&
  cd strix-halo-guide &&
python3 scripts/qwen4_wizard.py --folder ~/qwen4-setup
```

**Rather do it together?** [Live Setup](https://strixhaloguide.com/services/?from=readme#live-setup) is one remote session on your own PC: you start the connection, we do the setup, and you see every command before it runs. It ends with your goal working, or with the exact blocker and the next steps in writing. Up to 90 minutes, at a fixed price, for 128 GB with Ubuntu 24.04.

Open the address printed in the terminal. The helper checks your PC and guides you through downloading and starting Qwen4.

**Already use Ollama?** [Try the 3-line recipe](QWEN4_STRIX_HALO.md#recommended-strix-halo-recipes). The **92.2 tok/s** below came from two short code replies on December 6. [Our container retest](QWEN4_FIVE_SETUPS.md#why-ollama-gave-us-791-and-922) did not reproduce that average.

**Working with long documents?** [We tried five Qwen4 setups on one 128 GB PC](QWEN4_FIVE_SETUPS.md). On a fresh 32K document, Crucible and Gufo started answering in 9 to 10 seconds. Two llama.cpp builds and Ollama took 30 to 33. The setups used different model files, and the order changed on a follow-up.

**Want to keep the GPU free?** [Qwen4 also runs on the NPU](QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10): 73.7 tok/s in a four-turn chat with MTP and 160.0 tok/s on a Python code edit on our Beelink, with the Radeon idle. We used IOMMU, updated the NPU firmware, built the runtime at commit `c7a6d9b` and kept the maker's 16-thread settings for speed (December 10).

**Other RAM size or Windows?** [Pick your PC, get your command](https://strixhaloguide.com/qwen4-strix-halo/?from=readme#config-builder).

**All tested settings and charts:** [Qwen4 on Strix Halo](https://strixhaloguide.com/qwen4-strix-halo/?from=readme) · [technical guide](QWEN4_STRIX_HALO.md)

<sub>Measured on one 128 GB Beelink GTR9 Pro, December 6, 2026. [Evidence](data/raw/2026-12-06/qwen4-knoppenkaart/)</sub>

| Model (128GB Beelink, Vulkan/RADV) | Direct `llama-bench` | Tuned server / Ollama (`MTP 2`) | Measured with |
|---|---|---|---|
| **Qwen4-35B-A3B** (`ggml-org Q4_K_M`) | **49.8 t/s** | **74.0 t/s** (`llama.cpp` code) · **92.2 t/s** (Ollama's own Q4 alias) | llama.cpp b13023 / Ollama 0.40.21 · [Dec 6 evidence](data/raw/2026-12-06/qwen4-knoppenkaart/) · 2026-12-06 |
| **Qwen4-35B-A3B** (`ggml-org Q8_0`, coding) | **44.1 t/s** | **64.1 t/s** (`llama.cpp` code) · **4/4** coding agent | llama.cpp b13023 · [Dec 6 evidence](data/raw/2026-12-06/qwen4-knoppenkaart/) · 2026-12-06 |
| **Qwen3.6-35B-A3B** (`Q4_K_M`, Quick Start) | **80.4 t/s** | — | llama.cpp b13023 · [Dec 6 evidence](data/raw/2026-12-06/qwen4-knoppenkaart/matched-benchmarks-b13023.jsonl) · 2026-12-06 |

**How to read this table:** the first number is raw speed with no speed-up features (direct `llama-bench`). The second is what we got in real use after tuning, on our code prompt. They are different tests, so compare down a column, not across a row. Ollama also ships its own Q4_K_M file, which starts faster (64.2 t/s direct), so 92.2 is not a jump from 49.8. Qwen3.6 is still the faster raw generator and stays the Quick Start model.

<sub>Exact settings: direct = `tg128`, MTP off, `balanced`; tuned = `MTP 2`, temp 0. Older 120B (`gpt-oss-120b`, 55.6 t/s) and 284B (`DeepSeek V4 Flash`, 13.3 t/s) capacity proofs stay in [Headline Evidence](#headline-evidence).</sub>

> [!TIP]
> **New (Dec 6, 2026) — [Qwen4-35B-A3B on Strix Halo: what to change and what to leave alone →](QWEN4_STRIX_HALO.md)**
>
> We ran 55 tests on one 128 GB Beelink. Three results worth your time:
>
> - **Ollama 0.40.21 on December 6.** A three-line settings file reached **92.2 t/s** on code (vs 70.8 default), **80.9** on short answers (vs 56.1) and **64.8** on prose (vs 50.0). [How the newer version behaved](QWEN4_FIVE_SETUPS.md#why-ollama-gave-us-791-and-922).
> - On one 128K document the first lookup found the code after 151.9 seconds. The follow-up missed the second code. Skip the memory-saving `q8_0` cache option: in 1 of 3 runs at 64K it replied with nothing but `////`.
> - **It can fix code on its own.** With the larger `Q8_0` file and thinking on, Qwen4 read the files, made the edits and ran the tests: **4/4** passing in **22.6 s**. It also solved our Python repair **3/3** (**45.45 s** median).
>
> <sub>Exact settings: `draft_num_predict 2` instead of `4` · `-b 2048 -ub 2048` with `f16` KV cache · `Q8_0` + thinking + `MTP 2`. Separate community results from Ciru.ai (Strix Halo) and Box Wrench (2× Radeon AI PRO R9700) are credited in the guide.</sub>

**Buying?** [Compare Strix Halo systems](docs/best-strix-halo-mini-pc.md) · **Own one?** [Quick Start](#quick-start-6-steps) · **For your team?** [Team Setup](https://strixhaloguide.com/services/?from=readme#team): we set up one PC in your office as a private chat for up to five people

This guide gives you one setup script and measurements from one 128GB Beelink GTR9 Pro. Community results are kept separate: [evidence from 13 systems and sources](SYSTEM_EVIDENCE_MATRIX.md).

<a id="by-a-contributor-to-llamacpp-lemonade-openais-net-sdk-and-nvidia-aicr"></a>

[![AMD Ryzen AI MAX+ 395](https://img.shields.io/badge/AMD-Ryzen_AI_MAX+_395-ED1C24?style=flat-square&logo=amd&logoColor=white)](#strix-halo-specs)
[![Primary test system: 128GB unified memory](https://img.shields.io/badge/128GB-unified_memory-blue?style=flat-square)](#strix-halo-specs)
[![Results from 13 Strix Halo systems or independent sources](https://img.shields.io/badge/13_systems%2Fsources-success?style=flat-square)](COMMUNITY_RESULTS.md)
[![GitHub stars](https://img.shields.io/github/stars/hogeheer499-commits/strix-halo-guide?style=flat-square)](https://github.com/hogeheer499-commits/strix-halo-guide)
[![Guide code under MIT](https://img.shields.io/badge/guide_code-MIT-yellow?style=flat-square)](#license)
[![Guide text and data under CC BY 4.0](https://img.shields.io/badge/guide_text_and_data-CC_BY_4.0-blue?style=flat-square)](#license)

## Quick Start (6 Steps)

Run a local LLM on the GPU of a 128GB AMD Strix Halo / Ryzen AI MAX+ 395 (Radeon 8060S) with Ubuntu 24.04, Ollama and Vulkan/RADV.

1. **BIOS:** set the UMA frame buffer to 512MB if offered, otherwise the lowest value your vendor allows (often 2GB). Leave IOMMU enabled/default.
2. **Ubuntu:** install Ubuntu 24.04 LTS Desktop directly on the hardware, on its current supported Ubuntu HWE kernel. If `uname -r` shows 6.8 (the GA track, the Server default), install `linux-generic-hwe-24.04` and reboot before step 3; `apt upgrade` alone does not move a GA installation to HWE. [Kernel details](#step-31-kernel-version).
3. **Install:** run the [setup script](#setup-script) below. It adds the 128GB boot parameters `amdgpu.gttsize=131072 ttm.pages_limit=31457280 amdgpu.cwsr_enable=0`, upgrades Mesa/RADV and configures Ollama for Vulkan with `OLLAMA_VULKAN=1`, `OLLAMA_IGPU_ENABLE=1` and `HIP_VISIBLE_DEVICES=-1`.
4. **Reboot** when the script prints `REBOOT REQUIRED`.
5. **Check:** run the boot check and the known-answer check. Continue when each check prints `PASS` on its own line.
6. **Chat:** run `OLLAMA_HOST=http://127.0.0.1:11434 ollama run qwen3.6:35b-a3b`, then confirm that `OLLAMA_HOST=http://127.0.0.1:11434 ollama ps` shows `100% GPU`.

**Choosing a model:** [What to run today](docs/models.md#what-can-i-run-with-my-ram) lists one starting model and command per RAM size. For Qwen4-35B-A3B on a 128GB Radeon 8060S system, see the [Beelink measurements, Qwen3.6 comparison and setup](QWEN4_STRIX_HALO.md).

### Qwen4 launcher prerequisites

On Ubuntu 24.04, you need Git, Python 3.10 or later, Mesa RADV and `vulkaninfo` (from `vulkan-tools`). Use a filesystem that supports hard links, such as ext4 or Btrfs.

If `vulkaninfo` is missing, install `vulkan-tools`:

```bash
sudo apt install -y vulkan-tools
```

Open a terminal in the folder where you want to keep the guide and follow [Run Qwen4 on your Strix Halo](#run-qwen4-on-your-strix-halo). If you already have this version, open a terminal in its directory and run just the `python3` line. On your first run, use a new folder in your home directory that only you can write to. [View the launcher script](scripts/qwen4_wizard.py).

Another memory size (64/96/192GB)? The 128GB values do not carry over: use the [manual route](#phase-1-bios-configuration) and its [memory section](#step-32-configure-grub-boot-parameters). On Windows: the [Windows route](WINDOWS_START.md).

![Rendered terminal transcript from the November 14 existing-host test: STRIX_CHECK=391 and ollama ps showing 100% GPU on test port 11445.](docs/assets/quickstart-gpu-terminal.png)

Rendered from the transcript of a real run on the existing host (November 14, separate test port). Not a fresh hardware install. [Transcript and limits](data/raw/2026-11-14/ollama-0312-fresh-quickstart/README.md#answer-and-smoke-acceptance).

## Setup Script

> [!IMPORTANT]
> - **128GB-class systems on Ubuntu 24.04 only.** The script stops on any other OS, and when Linux sees less than 120GiB or more than about 136GiB of RAM.
> - **Read [`setup.sh`](setup.sh) first.** It edits GRUB, adds the kisak Mesa PPA and runs `apt upgrade -y`. A machine without Ollama gets **0.40.16**, checked in isolation on an existing host on 2026-11-16; a fresh install and a full reboot are not yet tested. [Test scope](LOCAL_CHAT_START.md#version-and-security-status) and [security limits](SECURITY.md#security-status-of-pinned-components).
> - **No automatic rollback.** It is not a transactional installer: if it stops halfway, the changes made so far stay in place. Back up first and check [what you need](LOCAL_CHAT_START.md#before-you-install).
> - **Tested in stages on Ollama 0.31.2; these checks do not qualify the new 0.40.16 pin.** A fresh Ubuntu VM (no GPU), a clean GPU container and the existing host passed their checks on November 12 and 14. Full hardware qualification is still open: it needs a fresh install on the machine itself, via USB. [Evidence and limits](LOCAL_CHAT_START.md#version-and-security-status).

**Step 3: install.** Run this as your normal user, not as root. It stops at the first command that fails:

```bash
sudo apt update &&
sudo apt install -y git curl python3 zstd software-properties-common &&
cd "$HOME" &&
git clone https://github.com/hogeheer499-commits/strix-halo-guide &&
cd "$HOME/strix-halo-guide" &&
bash setup.sh
```

**Steps 4 to 6: reboot, check, chat.** Reboot if the script printed `REBOOT REQUIRED`, then run:

```bash
cd "$HOME/strix-halo-guide" &&
python3 scripts/check_local_ai.py boot &&
python3 scripts/check_local_ai.py answer &&
OLLAMA_HOST=http://127.0.0.1:11434 ollama run qwen3.6:35b-a3b
```

**Good:** each check prints `PASS` on its own line and the model answers your question. Type `/bye` to leave the chat, then check the GPU:

```bash
OLLAMA_HOST=http://127.0.0.1:11434 ollama ps
```

It should show `100% GPU`. An empty list means the model has already unloaded: run the chat once more and check again right away. `CPU` or a CPU/GPU mix means this check has not passed: see [CPU fallback](#troubleshooting).

**Keep Ollama local.** It has no password. The script binds it to `127.0.0.1` and the answer check confirms that.

**Working?** Choose a [model for your RAM and task](docs/models.md#what-can-i-run-with-my-ram) or add [browser chat](LOCAL_CHAT_START.md#2-optional-browser-ui-linux-docker-engine).

**Stuck?** Stop at the first error and use [If a step fails](LOCAL_CHAT_START.md#if-a-step-fails). [Get local AI running, step by step](LOCAL_CHAT_START.md) shows what every step should print. Still stuck after that? In a paid [Live Setup](https://strixhaloguide.com/services/?from=fixes#live-setup) session we start at the step that failed and debug it with you, on your own PC.

New measurements are published as releases. To be notified, choose **Watch → Custom → Releases** at the top of this page.

Existing installations, version pinning, the `curl | bash` route and how to undo the changes: [Setup Script Details](#setup-script-details).

<a id="what-this-gives-you"></a>
<a id="use-this-guide-if"></a>

## Start Here

| I want to… | Start here |
|---|---|
| Get local AI running | [Install, get an answer and check the GPU](LOCAL_CHAT_START.md) |
| Choose a model or make it faster | [Choose by RAM and task](docs/models.md#what-can-i-run-with-my-ram), then [Best Known Profiles](BEST_KNOWN_PROFILES.md) |
| Fix something that is not working | [Troubleshooting](#troubleshooting) |
| Decide what to buy | [Choose a system for your task](docs/best-strix-halo-mini-pc.md) and [Buyer Use Cases](BUYER_USE_CASES.md) |

Also: [website](https://strixhaloguide.com/?from=readme) · [Qwen3.8](QWEN38_STRIX_HALO.md) · [reproduce a result](REPRODUCIBILITY.md).

## Community-Tested Rules Of Thumb

These are the practical decisions extracted from the primary Beelink runs plus community reports from Corsair, GMKtec, MS-S1-Max, Nimo, a second Beelink owner stack, and a ciru-ai GMKtec EVO-X2 NixOS/NPU artifact. Use them to avoid retesting dead ends first; follow the evidence links if your setup differs.

| Situation | Do this first | Why | Evidence |
|-----------|---------------|-----|----------|
| One Strix Halo AI PC | Use Vulkan/RADV for GGUF chat, coding, and generation-heavy inference. | It is the fastest measured practical path for the main Qwen MoE rows. | [`headline claims`](data/headline_claims.csv), [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md) |
| Native Linux on another Strix Halo vendor | Expect the same performance class if backend, model, quant, and command match. | GMKtec EVO-X2 96GB on Ubuntu 26.04, Mesa RADV 26.0.3, and llama.cpp b9156 reproduced the guide's Qwen3.6 UD-Q4_K_M row within -0.8% pp512 and -1.7% tg128. | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [#16](https://github.com/hogeheer499-commits/strix-halo-guide/issues/16) |
| Comparing Qwen3-Coder rows | Preserve the exact model hash, build and command flags before calling one system faster. | The August 26 GMKtec follow-up supplies hashes and direct rows of 99.08 tg128 for `Q4_K_S` and 96.75 for `UD-Q4_K_XL`. It strengthens portability evidence; runtime, model and batch differences still prevent an OEM ranking. | [Community follow-up](COMMUNITY_RESULTS.md#gmktec-evo-x2-four-model-follow-up--august-26), [raw bundle](data/raw/2026-08-26/community-gmktec-issue4/README.md) |
| Handling "older model" criticism | Add current-model rows, but keep speed and capability separate. | Qwen3-Coder-Next IQ4_XS runs locally at 61.91 t/s on the Beelink with b9467. That is a useful modern coding-model result, but it does not replace the older Qwen3-Coder 30B Q4_K_S speed-first headline. | [`raw Qwen3-Coder-Next run`](data/raw/2026-06-02/modern-model-clean-followup/), [`data/benchmarks.csv`](data/benchmarks.csv) |
| Tuning `llama.cpp` batch flags | Check that `-ub` is not larger than `-b` before any other tuning. | `-ub` above `-b` is silently clamped to `min(n_batch, n_ubatch)` with no warning. A community GTR9 Pro report measured +28.9% pp512 from correcting `-b 256 -ub 1024` to `-b 2048 -ub 512`, and a further +16.9% pp512 / +3.1% tg128 from upgrading stock Mesa 25.2.8 to kisak 26.1.7 (no reboot needed; RADV is userspace). | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw note`](data/raw/2026-08-21/community-reddit-ornery-ub-clamp/) |
| Seeing a direct 100 t/s 30B-class Qwen result | Check the exact model, quant, build, and claim category before comparing. | There are now two separate first-party direct 100-class Qwen rows: Qwen3-Coder 30B-A3B `Q4_K_S` at 100.99 t/s on official b9851, and Qwen3-30B-A3B-Instruct-2507 `IQ4_XS` at 100.04 t/s on b9467 with a b9544 control at 103.18 t/s. The Qwen3-Coder row is speed-first, not the balanced default; the 2507 row is a separate general-instruct model. | [`b9851 Qwen3-Coder raw`](data/raw/2026-06-30/latest-llamacpp-b9851-vulkan-sentinel/), [`2507 raw scout`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/), [`headline claims`](data/headline_claims.csv) |
| Seeing Qwen3-Coder around 100 t/s on another Strix Halo box | Treat it as a tuned-system clue, not a default claim. Capture thermals, power policy, Vulkan device line, `glslc --version`, driver/toolchain details, and exact command. | A Reddit GMKtec EVO-X2 report saw most `Q4_K_S -p 0 -n 128` runs around 99.90 t/s and a best 100.0 t/s after repasting, reseating memory pads, and using GPU `high` plus CPU EPP `performance`. Local Beelink b9467 follow-ups stayed around 95.27-96.72 t/s, so thermals/power/toolchain still need to be separated before calling this generally reproducible. | [`COMMUNITY_RESULTS.md#reddit-gmktec-evo-x2-tuned-100-ts-report`](COMMUNITY_RESULTS.md#reddit-gmktec-evo-x2-tuned-100-ts-report), [`PERFORMANCE_NOTES.md#vulkan-integer-dot-and-100-ts-reproduction-status`](PERFORMANCE_NOTES.md#vulkan-integer-dot-and-100-ts-reproduction-status), [`raw reproduction`](data/raw/2026-06-02/reddit-look-int-dot-reproduction/) |
| Starting on Windows | LM Studio Vulkan is now a documented Windows path, but keep it separate from Linux `llama-bench`. | The first Windows MS-S1-Max report measured a 89.49 tok/s script average through LM Studio with `n_parallel=4` and 262K context; the long 512-token prompt rows were around 69-70 tok/s. This is useful Windows buyer evidence, not a same-machine Windows-vs-Linux comparison. | [`COMMUNITY_RESULTS.md#windows-lm-studio-ms-s1-max-report`](COMMUNITY_RESULTS.md#windows-lm-studio-ms-s1-max-report), [`raw Windows report`](data/raw/2026-06-02/community-windows-lmstudio-issue3/) |
| Evaluating a compact non-Beelink chassis | Look for setup metadata, thermal context, and large-model feasibility, not only headline t/s. | The Nimo AI Mini PC issue #4 bundle adds Ubuntu 25.04 / Mesa 25.2.8 / ROCm rows, Qwen 122B-class serving, StepFun 198B-class serving, Qwen3-Coder-Next server rows, DFlash negative/control evidence, Gemma 4 QAT/MTP assistant-head follow-up data, and supplemental fan/power/temperature telemetry. | [`COMMUNITY_NIMO.md`](COMMUNITY_NIMO.md), [`data/community_nimo_issue4.csv`](data/community_nimo_issue4.csv), [`raw Nimo bundle`](data/raw/2026-06-03/community-nimo-issue4/), [`Gemma QAT follow-up`](data/raw/2026-06-06/community-nimo-gemma4-qat-issue4/) |
| Choosing an IOMMU policy | Keep IOMMU enabled/default for normal systems, NPU work, and mobile suspend. Use `amd_iommu=off` only for the optional always-on desktop benchmark profile. | The Beelink headline profile preserves the measured performance route, while the safer general default avoids silently losing the NPU or deep laptop/tablet sleep. ciru-ai's GMKtec EVO-X2 NixOS artifact also shows an IOMMU-on stack where the NPU can run sidecar work with low measured main-workload impact. | [setup policy](#step-12-choose-the-iommu-policy), [`COMMUNITY_RESULTS.md#gmktec-evo-x2-nixos--npu--rocmfp4-evidence-package`](COMMUNITY_RESULTS.md#gmktec-evo-x2-nixos--npu--rocmfp4-evidence-package) |
| Testing MTP/speculative decoding | Treat MTP as an advanced server route, not a direct benchmark replacement. | The Qwen3.6 MTP IQ4_XS-Q8nextn route has a local b9360 rerun at 101.16 t/s and a GMKtec b9235 reproduction at 93.29 t/s. The Gemma 4 26B-A4B QAT route adds a current Google-model matched-head example at 102.69-110.00 t/s. The exact CHADROCK ACE/SABER reference profile averaged 141.37 t/s over three repeats at 100% acceptance, while lower-acceptance shapes were much slower. | [`MTP_SPECULATIVE_DECODING.md`](MTP_SPECULATIVE_DECODING.md), [`ROCMFP4_CHADROCK.md`](ROCMFP4_CHADROCK.md), [`data/mtp_speculative.csv`](data/mtp_speculative.csv), [#18](https://github.com/hogeheer499-commits/strix-halo-guide/issues/18) |
| The model fits on one Strix Halo box | Do not use `llama.cpp` RPC for raw single-stream speed. | 2-node RPC lost about 14-22% tg128 on fits-on-one models; 3-node was slower again. | [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md), [`data/community_rpc.csv`](data/community_rpc.csv) |
| A huge GGUF does not fit on one box | Try ROCm RPC first, starting with the smallest node count that fits. | In the tested MiniMax-M2.7 140.8GB case, one box failed, 2-node ROCm worked, and 3-node ROCm was slower. This is a capacity rule from that case, not a universal speedup rule. | [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md) |
| Testing huge MoE capacity on one box | Separate "loads and processes prompts" from "fast generation". | A Corsair AI Workstation 300 `ai-2` community row loaded MiMo-V2.5 `UD-IQ2_M`, a 310B-total / 15B-active GGUF route, and measured 30.65 pp512 with wall-power/GPU telemetry. The pasted CSV row has `n_gen=0`, so it is capacity/telemetry evidence, not a tg128 speed claim. | [`COMMUNITY_RESULTS.md#corsair-ai-workstation-300-mimo-v25-capacity-row`](COMMUNITY_RESULTS.md#corsair-ai-workstation-300-mimo-v25-capacity-row), [#26](https://github.com/hogeheer499-commits/strix-halo-guide/issues/26) |
| Building a USB4 Strix Halo cluster | Start with MTU 9000 and `pm_qos_resume_latency_us=100`. | MTU 9000 beat 1500 and 65520; `pm_qos` added about +2% tg128 with only about 1.5 W idle cost per toggled box in the community report. | [`USB4_CLUSTER_TUNING.md`](USB4_CLUSTER_TUNING.md) |
| Choosing Qwen3.6 quantization | Use Q4_K_M/UD-Q4_K_M for balanced defaults; use Q4_0 only when speed matters more than quality. | Q4_0 was faster locally and in the Corsair report, but this guide has not made a model-quality claim for it. | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`data/community_results.csv`](data/community_results.csv) |
| Serving an interactive local API | Prefer single-box `llama-server` when the model fits. | Community `llama-server` TTFT was about 201 ms on 1 node versus about 301 ms on 2-node RPC, with higher RPC variance. | [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md), [`data/community_rpc_server.csv`](data/community_rpc_server.csv) |
| Comparing your t/s to this guide | Treat about 2% tg128 spread as normal between well-matched Strix Halo systems. | Three matched Corsair boxes showed 0.11% pp512 spread and 2.05% tg128 spread; the GMKtec native Qwen3.6 row landed within 2% of the Beelink row. | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md) |
| Estimating electricity and heat | Use wall-power rows as workload-specific context, not universal TDP. | Community wall-power data measured about 150 W / 1.6 J/token for Qwen3-Coder, 148 W / 2.0 J/token for Qwen3.6, 174 W / 3.1 J/token for gpt-oss-120b, and 137 W / 3.4 J/token for Qwen3-Coder-Next. | [`COMMUNITY_RESULTS.md#whole-system-power`](COMMUNITY_RESULTS.md#whole-system-power), [`data/community_power.csv`](data/community_power.csv) |
| Seeing a Vulkan/RADV failure on a huge MoE | Check for per-buffer allocation limits, not only total memory. | MiniMax-M2.7 hit the same 830472192-byte RADV allocation failure on 1-node and RPC follower paths. | [`data/community_rpc_failures.csv`](data/community_rpc_failures.csv), [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md) |

## Results Wanted

Have a Strix Halo / Ryzen AI MAX system? Please share results, even if they are slower, failed, or contradict this guide.

- Open a [benchmark report](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new?template=benchmark-report.md) with your system, BIOS UMA setting, kernel, Mesa/ROCm versions, backend, model, command, CSV/raw output, and notes.
- Open a [power / efficiency report](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new?template=power-report.md) if you can measure wall power, UPS power, or validated board power during the same benchmark command.
- Open a [model request](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new?template=model-request.md) if there is a model/backend combination that should be tested.
- Use [Discussions](https://github.com/hogeheer499-commits/strix-halo-guide/discussions) for setup questions, comparisons, and early results that are not ready for a benchmark issue yet.
- Power telemetry is useful if you have reliable wall-power data; it helps turn raw tokens/sec into tokens-per-watt context for buying, cooling, and always-on server decisions.
- Current community reports live in [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`COMMUNITY_NIMO.md`](COMMUNITY_NIMO.md), [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md), [`USB4_CLUSTER_TUNING.md`](USB4_CLUSTER_TUNING.md), and the `community_*` CSVs listed in [`data/README.md`](data/README.md).
- See [`SHARE.md`](SHARE.md) for short Reddit/HN/forum text and the current social preview image if you want to share the guide.

## Best Current Setup Tested Here

These are the AMD Strix Halo / Ryzen AI MAX+ 395 configurations behind this guide's measured results. Pick the starting point that matches what you want to do; each result applies to the exact versions it was recorded with.

New to local AI? Follow the [complete start route](LOCAL_CHAT_START.md). It
keeps installation, the first answer, the GPU check and help with errors on one
page, and treats a browser interface as the next step for daily use. The
measured profiles below were recorded on an existing setup. Boot and answer
checks passed after a fresh VM install/reboot, alongside separate GPU-container
checks on November 12; a full fresh hardware install remains open.

Choose the backend by what you are trying to do:

| Use case | Do this first | Why |
|----------|---------------|-----|
| You want to get local AI running | Follow [the complete start route](LOCAL_CHAT_START.md). | Installation, a visible answer, a GPU check and help with errors on one page. |
| You want to reproduce the headline speed rows | Use [Reproduce One Headline Result](#reproduce-one-headline-result). | Exact model, quant, build, and command matter for benchmark comparisons. |
| You want a local API server or MTP tests | Read [MTP/speculative decoding](MTP_SPECULATIVE_DECODING.md) and use `llama-server`. | Supports serving, batching, long-context tests, and speculative decoding. |
| You have many parallel local requests | Read [SERVER_SHOOTOUT.md](SERVER_SHOOTOUT.md) for the measured Lemonade `llamacpp-rocm` b1259 profile before planning a new comparison. | The 8-16 parallel advice was measured on 2026-05-05. [Lemonade v11.9.0](https://github.com/lemonade-sdk/lemonade/releases/tag/v11.9.0), checked September 19, is available but unqualified here and has not inherited that result. |
| You are testing prompt-heavy, vLLM, or future server paths | Read [BACKEND_CROSSOVER.md](BACKEND_CROSSOVER.md) and [VLLM_BASELINE.md](VLLM_BASELINE.md). | Useful for prompt processing, batching, vLLM, and long-context experiments. |

Once your first answer has passed its checks, choose a model and an interface for your daily work from [the start route](LOCAL_CHAT_START.md). To compare numbers, use the exact commands and evidence links in [Reproduce One Headline Result](#reproduce-one-headline-result), the [AI/search setup summary](STRIX_HALO_LOCAL_LLM_SETUP.md), [headline claim index](data/headline_claims.csv), and raw evidence under [`data/raw/`](data/raw/).

<a id="20-second-summary"></a>

### Runtime And Evidence Summary

| Question | Current answer |
| --- | --- |
| Best beginner route | Ollama with Vulkan/RADV; **0.40.16 is the default for new installations**. It was checked in isolation on an existing host on 2026-11-16; a fresh install, a full reboot, normal service upgrade, browser integration and Qwen3.8 are not yet tested on it. [Evidence and boot-check failure](data/raw/2026-11-16/ollama-upgrade-qualification/). Historical 0.31.2 reboot and 0.32.13 Qwen3.8 measurements keep their original scope. |
| Current Qwen3.8 route | Official Qwen3.8 27B `Q4_K_M` measured 292.49 prompt t/s and 20.42 generation t/s through the Ollama API with Ollama-default MTP drafting (`draft_num_predict 4`; not a no-draft result); a separate matched control on Ollama 0.32.15 (2026-09-26) measured 12.89 t/s without drafting versus 22.71 t/s with default MTP; image, tools, thinking, and exact retrieval through 50,059 prompt tokens passed. [Read the route comparison.](QWEN38_STRIX_HALO.md) |
| Fast direct 30B-class route | Qwen3-Coder 30B-A3B `Q4_K_S` reached 100.99 tg128 on official b9851; it is a speed-first quant, not the balanced default. |
| Largest direct GGUF tested | DeepSeek V4 Flash 284B `UD-IQ2_XXS` loaded as a 90.86GB low-bit artifact and measured 13.27 tg128; capacity proof, not broad quality. |
| Experimental server frontier | Repeat-confirmed local MTP/server profiles reach 101-141 t/s, but prompt shape, draft acceptance, runtime, and quant are part of each claim. |
| Cross-system confidence | 13 systems or independent sources and 10 credited community benchmark contributors, with community data separated from first-party Beelink rows. |
| Trust model | Every headline maps to structured/raw evidence or an explicit caveat; failed paths and negative results remain public. |
| Commercial independence | No affiliate links are present as of September 19, 2026. Future affiliate/vendor support must be disclosed and cannot buy ranking, positive conclusions, or removal of accurate negative findings. |

## Headline Evidence

The machine-readable index for these rows is [`data/headline_claims.csv`](data/headline_claims.csv).

Dates below are measurement dates. A row being from May does not mean it is stale; it means later checks did not produce a stronger replacement headline. The latest controls and current-model rows are documented in [`CURRENT_MODELS.md`](CURRENT_MODELS.md), [`BENCHMARKS.md`](BENCHMARKS.md), [`PERFORMANCE_NOTES.md`](PERFORMANCE_NOTES.md), and the raw evidence links below.

| Claim | Date | Backend | Model | Result | CSV | Raw | Chart | Notes |
|-------|------|---------|-------|--------|-----|-----|-------|-------|
| Fastest direct 30B-class Qwen MoE route | 2026-06-02; b9544 control 2026-06-07 | llama.cpp Vulkan/RADV b9467; b9544 | Qwen3-30B-A3B-Instruct-2507 IQ4_XS | 100.04 tg128 r50, 1416.03 pp512; b9544 control 103.18 tg128 r10 | [`benchmarks`](data/benchmarks.csv) | [`raw r50`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/qwen3-30b-2507-iq4xs-b9467-r50.csv), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) | n/a | first local direct `llama-bench` row above 100 t/s; separate general-instruct Qwen route; not the Qwen3-Coder headline or balanced default |
| Fastest current small-MoE scout | 2026-06-05; b9544 control 2026-06-07 | llama.cpp Vulkan/RADV 2016bf2; b9544 | LFM2.5 8B-A1B Q4_K_M | 168.96 tg128, 3414.61 pp512; generation-only 170.02 tg128; b9544 control 176.48 tg128 r10 | [`benchmarks`](data/benchmarks.csv) | [`raw latest/int-dot`](data/raw/2026-06-05/latest-llamacpp-intdot-regression/), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) | n/a | small active-parameter MoE speed/currentness row; not a 30B-class model replacement |
| Largest current direct GGUF capacity route | 2026-07-16 | llama.cpp Vulkan/RADV b10034 | DeepSeek V4 Flash 284B UD-IQ2_XXS | 155.64 pp512 / 13.27 tg128 r3; deterministic answer `9` | [`benchmarks`](data/benchmarks.csv) | [`raw direct pass`](data/raw/2026-07-16/deepseek-v4-flash-ud-iq2-xxs/) | n/a | pinned 90.86GB ordinary GGUF; direct load/basic-correctness capacity proof, not a speed or broad quality recommendation |
| Current 120B-class direct GGUF route | 2026-06-05; b9544 control 2026-06-07 | llama.cpp Vulkan/RADV 2016bf2; b9544 | Nemotron 3 Super 120B-A12B UD-IQ4_XS | 18.43 tg128, 294.99 pp512; b9544 control 18.93 tg128 r3 | [`benchmarks`](data/benchmarks.csv) | [`raw latest/int-dot`](data/raw/2026-06-05/latest-llamacpp-intdot-regression/), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) | n/a | direct 120B-class MoE route on one 128GB Strix Halo system; capacity/current-model proof, not a speed headline |
| Fastest measured short-context coding MoE speed-first quant | 2026-06-30 | llama.cpp Vulkan/RADV b9851 official release binary | Qwen3-Coder 30B-A3B Q4_K_S | 100.99 tg128 r50, 1423.05 pp512 | [`benchmarks`](data/benchmarks.csv) | [`raw r50`](data/raw/2026-06-30/latest-llamacpp-b9851-vulkan-sentinel/qwen3-coder-q4ks-b9851-p512-n128-r50.csv) | n/a | speed-first lower-quality quant; not the balanced UD default; older b9179 strict-clean row remains preserved at 98.51 t/s |
| Fast balanced short-context coding MoE | 2026-05-07 | llama.cpp Vulkan/RADV b9049 | Qwen3-Coder 30B-A3B UD-Q4_K_XL | 96.76 tg128, 1320.52 pp512 | [`max campaign`](data/max_performance_campaign.csv) | [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen3-coder-top-confirm-r20/guide.csv) | n/a | max-performance r20 confirmation; previous b9010 peak was 97.24 t/s |
| Default Qwen3.6 direct path | 2026-05-07 | llama.cpp Vulkan/RADV b9049 | Qwen3.6 35B-A3B UD-Q4_K_M | 62.56 tg128, 1059.45 pp512 | [`benchmarks`](data/benchmarks.csv) | [`raw run`](data/raw/2026-05-07/latest-stack-rerun/clean-b9049-rerun/qwen36-35b-b9049-clean-r20.csv) | [`chart`](charts/backend_spot_check.svg) | clean latest-stack r20 rerun; rounds to 63 t/s |
| Fastest measured Qwen3.6 speed-first quant | 2026-05-07 | llama.cpp Vulkan/RADV b9049 | Qwen3.6 35B-A3B Q4_0 | 81.30 tg128, 1243.51 pp512 | [`max campaign`](data/max_performance_campaign.csv) | [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen36-top-confirm-r20/q4-0-ub2048.csv) | n/a | speed-first lower-quality quant; not the default all-round recommendation without a quality sanity check |
| Historical Ollama service path | 2026-07-10 | Ollama 0.31.2 system service Vulkan/RADV | Qwen3.6 35B-A3B Q4_K_M | 60.57 t/s warm API generation average | [`benchmarks`](data/benchmarks.csv) | [`raw service run`](data/raw/2026-07-10/ollama-0312-buyer-path/) | n/a | normal service-upgrade path; iGPU, vision, service restart, and full-host reboot persistence passed; later controlled local binaries did not reproduce a version-wide slowdown |
| Experimental Qwen3.6 MTP server path | 2026-05-27 | `llama-server` Vulkan/RADV b9360 | Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn | 101.16 t/s best local average over six prompts; t16 repeats at 101.15 / 101.10 / 101.06 t/s; 93.29 t/s GMKtec community average on b9235 | [`MTP CSV`](data/mtp_speculative.csv) | [`local raw`](data/raw/2026-05-27/latest-llamacpp-b9360/), [`GMKtec raw`](data/raw/2026-05-19/community-gmktec-mtp-issue18/) | n/a | server/speculative result; localweights Q8-next-token-head quant; not the direct `llama-bench` headline |
| Experimental Gemma 4 QAT MTP server path | 2026-06-12 | `llama-server` Vulkan/RADV ac4cddeb0 | Gemma 4 26B-A4B IT QAT UD-Q4_K_XL + Q4_0 MTP head | 102.69 t/s cold repeat; 107.42 t/s T3-only repeat; 110.00 t/s best repeat; 73.96 t/s no-spec baseline | [`MTP CSV`](data/mtp_speculative.csv) | [`cold raw`](data/raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/), [`T3-only raw`](data/raw/2026-06-12/gemma4-26b-qat-mtp-t3-only-repeat-ac4cddeb/), [`warm raw`](data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/) | n/a | historical server/speculative result with matched QAT MTP head; sampled coding outputs failed and profile is not recommended (see the [saved-output review](BEST_KNOWN_PROFILES.md#historical-throughput-sampled-coding-outputs-failed)); host-workload sensitive; not direct `llama-bench` |
| Experimental CHADROCK ROCmFP4 MTP server path | 2026-06-21 | `llama-server` ROCmFPX/RADV helper route | CHADROCK ACE/SABER 35B ROCmFP4 | 140.40 and 139.93 t/s gen512 high-acceptance repeats; 127.77 t/s gen2048 check | [`MTP CSV`](data/mtp_speculative.csv) | [`raw helper repro`](data/raw/2026-06-21/rocmfpx-chadrock-ace-saber-helper-repro/) | n/a | server/speculative result with `ciru-ai/ROCmFPX`; prompt/acceptance-sensitive; not direct `llama-bench` |
| Historical May 80B Qwen-family path | 2026-05-16 | llama.cpp Vulkan/RADV b9172 | Qwen3-Next 80B-A3B UD-Q4_K_XL | 59.06 tg128, 751.70 pp512 | [`benchmarks`](data/benchmarks.csv) | [`raw r20`](data/raw/2026-05-16/latest-stack-b9172/qwen3-next-confirm-r20/qwen3-next-80b-b9172-ub1024-r20.csv) | n/a | b9172 improved this 80B MoE path versus the older 54.92 t/s b8933 row |
| gpt-oss-120b loaded locally | 2026-05-07 | llama.cpp Vulkan/RADV b9049 | gpt-oss-120b MXFP4 split GGUF | 55.57 tg128, 726.99 pp512, 293.73 pp65536 r1 | [`max campaign`](data/max_performance_campaign.csv) | [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/gpt-oss-120b-long-context-vulkan/) | n/a | performance evidence only; no model-quality eval; pp65536 is one repeat |
| User-local Ollama comparator | 2026-07-02 | Ollama 0.31.1 local binary Vulkan/RADV | Qwen3.6 35B-A3B Q4_K_M | 71.82 t/s warm API generation average | [`benchmarks`](data/benchmarks.csv) | [`raw API run`](data/raw/2026-07-02/ollama-0311-qwen36-buyer-path/) | n/a | 9 warm API runs after one cold run; required `OLLAMA_IGPU_ENABLE=1`; faster than the earlier normal-service check, but a later controlled comparison found no version-wide 0.31.2 regression |
| Best measured Qwen3.6 server split | 2026-05-05 | Vulkan/RADV and Lemonade ROCm | Qwen3.6 35B-A3B UD-Q4_K_M | Vulkan wins 1-4 parallel; Lemonade ROCm wins 8-16 | [`server data`](data/server_shootout.csv) | [`raw sweep`](data/raw/2026-05-05/server-shootout/full-sweep-qwen36-workstation-baseline/summary.csv) | n/a | 5 reps per concurrency, 0 errors |
| HIP/Vulkan workload split | 2026-05-07 | Vulkan/RADV and ROCm/HIP from b9049 source | Qwen3.6 35B-A3B, Qwen3-Coder 30B-A3B | HIP won pp16384; Vulkan won tg128 on both local Qwen rows | [`max campaign`](data/max_performance_campaign.csv) | [`same-source matrix`](data/raw/2026-05-07/max-performance-campaign/benchmarks/same-build-hip-vulkan-b9049/) | n/a | HIP binary reports unknown build id due container git safe-directory, but source checkout was b9049 |
| Best measured Qwen3-Coder local API point | 2026-05-03 | `llama-server` Vulkan/RADV b9010 | Qwen3-Coder 30B-A3B UD-Q4_K_XL | 173.16 aggregate t/s at `-np 8` | [`multi-user`](data/multi_user.csv) | [`raw summary`](data/raw/2026-05-03/multi-user-coder/qwen3-coder-30b-ud-llama-server-multi-user-summary.csv) | [`chart`](charts/multi_user_aggregate.svg) | `-np 16` regressed |
| 128K filled-context Qwen3.6 decode completed | 2026-05-03 | `llama-server` Vulkan/RADV b9010 | Qwen3.6 35B-A3B UD-Q4_K_M | 32.23 t/s decode after 128K fill, no truncation | [`filled KV`](data/filled_kv_decode.csv) | [`raw 128K summary`](data/raw/2026-05-03/filled-kv-decode-128k/filled-kv-decode-128k-summary.csv) | [`chart`](charts/filled_kv_decode.svg) | f16 KV, synthetic long prompt |
| Real documents are slower than synthetic repeated prompts | 2026-05-03 | `llama-server` Vulkan/RADV b9010 | Qwen3.6 35B-A3B and Qwen3-Next 80B-A3B | real 64K prompt ingest was 24-33% slower; decode barely changed | [`filled KV`](data/filled_kv_decode.csv) | [`real-corpus summary`](data/raw/2026-05-03/filled-kv-decode-real-corpus/filled-kv-decode-real-corpus-summary.csv) | [`chart`](charts/real_vs_synthetic.svg) | avoids overclaiming synthetic prompt speed |

## Reproduce One Headline Result

Pick the row that matches what you want to verify. The balanced coding row is the best first reproduction target for most users. The direct 100 t/s row is useful if you specifically want to verify the fastest measured 30B-class Qwen speed scout. Keep them separate: they use different model files, quants, builds, and quality tradeoffs.

### Balanced Qwen3-Coder Row

```bash
AMD_VULKAN_ICD=RADV \
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json \
~/llama-cpp-upstream-2026-05-07/build-vulkan/bin/llama-bench \
  -m ~/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf \
  -fa 1 -ngl 999 -mmp 0 -p 0 -n 128 -r 20 -o csv
```

Measured local result: 96.76 tg128 in the max-performance b9049 campaign: [`raw CSV`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen3-coder-top-confirm-r20/guide.csv). This is the practical balanced Qwen3-Coder row. The fastest first-party Qwen3-Coder row is now 100.99 tg128 with Q4_K_S on the official b9851 Vulkan release binary, but that is a speed-first quant rather than the balanced default: [`raw b9851 r50`](data/raw/2026-06-30/latest-llamacpp-b9851-vulkan-sentinel/qwen3-coder-q4ks-b9851-p512-n128-r50.csv). The older b9179 strict-clean 98.51 t/s row remains preserved for historical host-state context: [`raw b9179 r50`](data/raw/2026-05-16/break-97-24-strict-noise-settings/b9179-q4-k-s-r50.csv).

### Direct 100 t/s Qwen3 30B Speed Scout

Use this only if you have the exact `Qwen3-30B-A3B-Instruct-2507` `IQ4_XS-3.63bpw` GGUF and a comparable b9467 Vulkan/RADV build. Adjust the binary and model paths to your checkout; the flags, model hash, build, and raw CSV are the reproducibility anchors. This is a direct `llama-bench` result, but it is not Qwen3-Coder and not the balanced default.

```bash
AMD_VULKAN_ICD=RADV \
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json \
~/llama-cpp-b9467/build-vulkan/bin/llama-bench \
  -m ~/models/Qwen3-30B-A3B-Instruct-2507-IQ4_XS-3.63bpw.gguf \
  -fa 1 -ngl 999 -mmp 0 -b 2048 -ub 512 -t 16 --poll 50 -p 512 -n 128 -r 50 -o csv
```

Measured local result: 100.04 tg128 and 1416.03 pp512 on the r50 confirmation: [`raw r50`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/qwen3-30b-2507-iq4xs-b9467-r50.csv), [`model hash`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/model-iq4xs.sha256), [`scout notes`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/README.md).

## Not Yet Proven Here

- A first-party Beelink wall-power tokens-per-watt claim. Local amdgpu `PPT` telemetry exists, and community Corsair wall-power rows exist, but the guide still needs a Beelink wall-meter run before publishing Beelink J/token claims.
- Same-machine Windows versus Linux performance. Windows LM Studio and WSL2/HIP community rows now exist, but they are not same-machine, same-model, same-shape comparisons against native Linux Vulkan/RADV.
- A default or balanced first-party 100 t/s Qwen3-Coder claim. The first-party Qwen3-Coder `Q4_K_S` speed-first row now reaches 100.99 t/s on b9851, but the practical balanced `UD-Q4_K_XL` row remains in the 96-99.6 t/s class depending on build/repeat length. A tuned community GMKtec report touched 100.0 t/s on Qwen3-Coder, and a separate first-party Qwen3-30B-A3B-Instruct-2507 IQ4_XS route reached 100.04 t/s, but those are separate evidence categories.
- Production-ready FastFlowLM inference. In the May 16 preflight the kernel saw `amdxdna` and `/dev/accel/accel0`, but XRT/FastFlowLM user-space was not installed, so FastFlowLM inference remains untested here. [Our December 10 Qwen4 measurements](QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10) used HawgAuto's HTR runtime.
- A broadly useful DFlash/PFlash speedup on Strix Halo. The official Gemma 4 31B QAT target and matched DFlash sidecar now load and serve on b10066, but DFlash `n_max=8` was 5.54% slower at 5,471 prompt tokens and 20.42% slower at 21,855 on the measured synthetic shapes because acceptance stayed low. Representative chat, coding, and reasoning prompts still need separate profiling.
- A vLLM/DFlash server path that competes with `llama-server` or Ollama for a real 35B Strix Halo use case. Plain AWQ without the gated DFlash drafter was only a smoke test here at about 25 t/s.
- A pinned current-HIP long-context comparison against the current Vulkan/RADV path. Historical external rocWMMA evidence exists, but upstream removed that kernel in 2026 and the older local lhl branch failed to load the current Qwen3.6 GGUFs.
- Multi-machine clustering numbers from this guide's own hardware. Community RPC and USB4 tuning data exists in [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md) and [`USB4_CLUSTER_TUNING.md`](USB4_CLUSTER_TUNING.md), but it is not a local Beelink headline claim.

## Do Not Copy These Claims Without Matching Setup

These numbers are local measurements from one primary machine: a Beelink GTR9 Pro with Ryzen AI MAX+ 395 and 128GB LPDDR5X-8000. Treat the headline results as directional unless your setup matches the measured run closely.

Performance depends on the exact hardware SKU, RAM configuration, BIOS UMA setting, IOMMU setting, firmware, kernel, Mesa/RADV version, ROCm version, Vulkan ICD selection, power profile, GPU clocks, thermal state, backend commit/build flags/container image, model file, quant type, model hash/path, context length, prompt length, generated token count, batch size, parallel slots, request concurrency, API endpoint, environment variables, and background system load.

If your setup differs, rerun the benchmark scripts and cite the date, command, CSV, raw log, chart, model file, and backend version with any copied claim.

## Reuse And Citing The Numbers

Other projects and sites already read the data in this repository (see [`TRACTION.md`](TRACTION.md#where-the-data-is-reused-checked-2026-09-30)), and a number copied without its qualification can say more than the measurement shows. See [License](#license) for reuse terms. When you cite a headline, keep its qualification next to it, and give the date, the commit or release you read, and the source file.

| Headline | Keep this qualification with it | Source |
| --- | --- | --- |
| 20.42 generation t/s, Qwen3.8 27B | Ollama API with Ollama-default MTP drafting (`draft_num_predict 4`), Ollama 0.32.13, one 128GB Beelink; not a no-draft result. A matched control on 2026-09-26 (Ollama 0.32.15, same blob and harness, routine background load) measured 12.89 t/s without drafting and 22.71 t/s with MTP. | [`QWEN38_STRIX_HALO.md`](QWEN38_STRIX_HALO.md), [raw control](data/raw/2026-09-26/qwen38-27b-ollama-03215-mtp-vs-nodraft/) |
| 141.37 t/s, CHADROCK ROCmFP4 | `llama-server` speculative decoding on the exact 3946-token reference prompt at 100% mean draft acceptance (three repeats, 140.84-141.79 range); not `llama-bench`. The 1K and 8K profiles measured 78.00 and 83.85 t/s as acceptance fell. | [`MTP_SPECULATIVE_DECODING.md`](MTP_SPECULATIVE_DECODING.md), [`data/best_known_profiles.csv`](data/best_known_profiles.csv) |
| 60.57 t/s, Qwen3.6 35B-A3B on Ollama | Ollama 0.31.2 system service, measured 2026-07-10 on the tag's earlier manifest `07d35212591f`; the current tag is an MTP build. A matched check on 2026-09-26 (Ollama 0.32.15, different harness: compare its arms with each other, not with 60.57) measured 70.25 t/s on the old manifest, 74.51 t/s on the current MTP manifest, and 70.35 t/s on the same blob without drafting. | [raw bundle](data/raw/2026-09-26/qwen36-35b-a3b-ollama-03215-manifest-mtp-check/) |
| 101.16 t/s (Qwen3.6 MTP) and 110.00 t/s (Gemma 4 QAT MTP) | `llama-server` speculative decoding with a matched MTP head; prompt shape and host workload change the result (Gemma 4: 102.69 t/s cold repeat, 73.96 t/s no-spec baseline). | [`MTP_SPECULATIVE_DECODING.md`](MTP_SPECULATIVE_DECODING.md), [`data/mtp_speculative.csv`](data/mtp_speculative.csv) |
| 100.99 and 100.04 t/s | Direct `llama-bench` tg128 at short context on one machine: a speed-first quant (Qwen3-Coder `Q4_K_S`) and a separate general-instruct model. Not server or MTP results. | [`data/headline_claims.csv`](data/headline_claims.csv) |

All first-party numbers come from one Beelink GTR9 Pro with 128GB; community rows are labeled as such. The notes for each headline claim are in [`data/headline_claims.csv`](data/headline_claims.csv). To cite this repository, use [`CITATION.cff`](CITATION.cff) and add the commit hash or release tag you used and the date you read it.

## Maintenance And Evidence Status

[![Date of the last broad evidence review](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fhogeheer499-commits%2Fstrix-halo-guide%2Fmain%2Fdata%2Fpublic_state.json&query=%24.evidence_reviewed&label=evidence%20reviewed&color=0ea5e9&style=flat)](#maintenance-and-evidence-status)
[![Validate](https://img.shields.io/github/actions/workflow/status/hogeheer499-commits/strix-halo-guide/validate.yml?branch=main&label=validate&style=flat)](https://github.com/hogeheer499-commits/strix-halo-guide/actions/workflows/validate.yml)

**Maintenance update: November 8, 2026.** Model choices by RAM and task, corrected setup evidence, selected release and issue states, 192GB order phases and service details: [MAINTENANCE_REVIEW_2026-11-08.md](MAINTENANCE_REVIEW_2026-11-08.md). The [November 9 broad evidence review](ACTIVE_EVIDENCE_REVIEW_2026-11-09.md) follows this scoped update; historical measurements keep their original dates.

**December 21, 2026.** [Fail-Safe’s Qwen4 comparisons](QWEN4_CROSS_CHECKS.md) cover time to first text, long prompts and generation speed. Since December 24 they also compare [one user against eight requests at once](QWEN4_CROSS_CHECKS.md#one-user-or-eight-at-once) and list [four reasons to reject a faster update](QWEN4_CROSS_CHECKS.md#four-reasons-to-reject-a-faster-update). The [evidence review](ACTIVE_EVIDENCE_REVIEW_2026-12-21.md) lists the sources checked and the limits of each result.

**November 29, 2026.** The
[previous review](ACTIVE_EVIDENCE_REVIEW_2026-11-29.md) describes the earlier
setup scope, model artifacts, benchmarks, buyer guidance and remaining source
gaps. Qwen3.8 27B is measured through the official Ollama route, labelled as
Ollama-default MTP drafting. The September 26 Ollama 0.32.15 control retains its measured
12.89 t/s without drafting and 22.71 t/s with default MTP. The
[upstream check](ROCM_VLLM_BUGWATCH.md#november-29-2026-source-check) records
Ollama 0.40.19, `llama.cpp` v1.1.0 and numbered prerelease b12847 as
available, not measured or qualified here.
The [advisory check](SECURITY.md#november-29-2026-advisory-source-check) has the
pin and coverage limits. See [`data/public_state.json`](data/public_state.json)
for review and publication state.

Older changes are in the [Changelog](#changelog).

## Documentation Map

Project website: <https://strixhaloguide.com/>. This GitHub repository remains the source of truth for setup commands, benchmark claims, and raw evidence.

> Measured primarily on one Beelink GTR9 Pro. Community results are kept separate from local headline claims. This repository ships docs, scripts, data, and charts only; no `.exe`, binary `.zip`, browser extensions, or model weights. Raw evidence, commands, caveats, and corrections are linked so results can be checked instead of taken on trust.

| Need | Source of truth |
| --- | --- |
| Full beginner route | [Install, check the result and fix errors](LOCAL_CHAT_START.md); [manual reference](#phase-1-bios-configuration) |
| Current Qwen3.8 decision | [`QWEN38_STRIX_HALO.md`](QWEN38_STRIX_HALO.md) and [`data/qwen38_route_matrix.csv`](data/qwen38_route_matrix.csv) |
| Known-good workload profiles | [`BEST_KNOWN_PROFILES.md`](BEST_KNOWN_PROFILES.md) and [`data/best_known_profiles.csv`](data/best_known_profiles.csv) |
| Auditable benchmark claims | [Headline Evidence](#headline-evidence), [`data/headline_claims.csv`](data/headline_claims.csv), and [`data/raw/`](data/raw/) |
| Cross-OEM buyer evidence | [`SYSTEM_EVIDENCE_MATRIX.md`](SYSTEM_EVIDENCE_MATRIX.md), [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), and [`BUYER_PATH_VALIDATION.md`](BUYER_PATH_VALIDATION.md) |
| Current blockers and test priorities | [`CURRENT_MODELS.md`](CURRENT_MODELS.md), [`ROCM_VLLM_BUGWATCH.md`](ROCM_VLLM_BUGWATCH.md), and [`data/current_test_queue.csv`](data/current_test_queue.csv) |

| File | Purpose |
|------|---------|
| [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) | Exact machine, BIOS/software state, commands, raw data paths, and chart generation. |
| [`SERVER_SHOOTOUT.md`](SERVER_SHOOTOUT.md) | Practical local-AI-server comparison: Ollama, `llama-server`, Lemonade ROCm, and vLLM candidates. |
| [`ENGINES.md`](ENGINES.md) | Inference engines for Strix Halo (Gufo, Halogen, forks, Lemonade, LM Studio, Ollama, `llama.cpp`): licence, claim class of each headline, our [five Qwen4 setups](QWEN4_FIVE_SETUPS.md), questions to ask before running a community engine, and Ollama compared with other servers. |
| [`WINDOWS_START.md`](WINDOWS_START.md) | Starting on Windows: Variable Graphics Memory and the open large-model loading reports, AMD's official Windows routes, LM Studio versions and open issues, display-off throttling. Community and vendor sources, not measured by this guide. |
| [`LAPTOPS_AND_HOMELAB.md`](LAPTOPS_AND_HOMELAB.md) | Laptops and tablets, Proxmox/LXC and VMs, clusters (RPC, Ray), one 192GB box against two 128GB boxes, extra GPUs and the NAS form. Community sources, not measured by this guide. |
| [`BACKEND_CROSSOVER.md`](BACKEND_CROSSOVER.md) | HIP versus Vulkan workload split: prompt processing versus token generation. |
| [`POWER_BASELINE.md`](POWER_BASELINE.md) | Local amdgpu `PPT` telemetry status and Beelink power-sampling caveats. |
| [`PERFORMANCE_NOTES.md`](PERFORMANCE_NOTES.md) | Narrow notes on strict-stack reruns, failed headline reproduction attempts, and useful negative model results. |
| [`CURRENT_MODELS.md`](CURRENT_MODELS.md) | Current-model triage: latest model scouts, speed versus capability framing, and practical next-test value. |
| [`UNSLOTH_STRIX_HALO.md`](UNSLOTH_STRIX_HALO.md) | Measured local fine-tuning, GGUF export, ROCm deployment, persistence, and troubleshooting path. |
| [`data/current_test_queue.csv`](data/current_test_queue.csv) | Machine-readable current test priorities, readiness, artifact size, blockers, and evidence questions. |
| [`ROCM_VLLM_BUGWATCH.md`](ROCM_VLLM_BUGWATCH.md) | Fast-moving ROCm/vLLM upstream issue and release watchlist. |
| [`BENCHMARKS.md`](BENCHMARKS.md) | Compact benchmark source-of-truth for current README numbers. |
| [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md) | Independent benchmark reports from other Strix Halo systems, kept separate from headline claims. |
| [`COMMUNITY_FEEDBACK.md`](COMMUNITY_FEEDBACK.md) | Community feedback loop: trust friction, public corrections, and how criticism turns into reproducible evidence. |
| [`COMMUNITY_NIMO.md`](COMMUNITY_NIMO.md) | Nimo AI Mini PC community bundle with large-model, MTP, StepFun, Qwen 122B, Gemma 4 QAT/MTP assistant-head, and thermal context. |
| [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md) | Community multi-node `llama.cpp` RPC over USB4 results, kept separate from single-machine headline claims. |
| [`USB4_CLUSTER_TUNING.md`](USB4_CLUSTER_TUNING.md) | Community USB4 latency tuning for active Strix Halo cluster nodes. |
| [`THERMAL_STABILITY.md`](THERMAL_STABILITY.md) | Scoped Corsair/Sixunited sustained-inference evidence: SCLK tradeoffs, bounded stock controls, fan-module/service checks, raw telemetry, and upstream safety work. |
| [`ROCMFP4_CHADROCK.md`](ROCMFP4_CHADROCK.md) | Advanced ROCmFP4 / CHADROCK tuned-GGUF route tracking. The exact first-party reference profile averaged 141.37 t/s across three repeats at 100% acceptance, but other prompt shapes were much slower; it is not the beginner/default setup path or a direct `llama-bench` replacement. |
| [`UPSTREAM_CONTRIBUTIONS.md`](UPSTREAM_CONTRIBUTIONS.md) | Accepted upstream engineering work in `llama.cpp`, LocalAI, Qwen Code, OpenTelemetry GenAI, NVIDIA AICR, and vLLM GGUF tooling, with direct review links and claim boundaries. |
| [`CONTRIBUTORS.md`](CONTRIBUTORS.md) | Community benchmark contributor credits and contribution path. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | What data is most useful, which issue template to use, and how community reports become structured evidence. |
| [`data/headline_claims.csv`](data/headline_claims.csv) | Machine-readable map from public headline claims to data, raw evidence, charts, and notes. |
| [`data/README.md`](data/README.md) | Structured CSV schema and raw-data conventions. |
| [`charts/README.md`](charts/README.md) | Generated chart inventory and regeneration command. |
| [`SHARE.md`](SHARE.md) | Copyable Reddit/HN/forum/Discord text and share links. |
| [`SECURE_LOCAL_AI.md`](SECURE_LOCAL_AI.md) | Checklist for securing a local AI box: network exposure, shared servers, community recipes, containers, clusters, SSH, RAG and agents, firmware, with dated public sources and what is not tested here. |
| [`SECURITY.md`](SECURITY.md) | Official-source and impersonation reporting policy, plus the dated advisory status of the pinned components. |
| [`SUPPORT.md`](SUPPORT.md), [`SERVICES.md`](SERVICES.md) | How to support ongoing testing, or request scoped professional help, without changing the evidence-first benchmark policy. |
| [`ONE_PAGE_BRIEF.md`](ONE_PAGE_BRIEF.md), [`PARTNERSHIP.md`](PARTNERSHIP.md), [`SPONSORSHIP.md`](SPONSORSHIP.md), [`VENDOR_DISCLOSURE.md`](VENDOR_DISCLOSURE.md) | Vendor/partner-facing explanation of how the technical proof layer reduces buyer adoption friction while preserving independence, including how vendors can report factual corrections. |
| [`BUYER_USE_CASES.md`](BUYER_USE_CASES.md), [`SPONSOR_ROADMAP.md`](SPONSOR_ROADMAP.md), [`TRACTION.md`](TRACTION.md) | Buyer-use-case, roadmap, and public-evidence docs, including where this repository's data is reused by other projects. |

## Table of Contents

- [Quick Start (6 Steps)](#quick-start-6-steps)
- [Setup Script](#setup-script)
- [Start Here](#start-here)
- [Runtime And Evidence Summary](#runtime-and-evidence-summary)
- [Maintenance And Evidence Status](#maintenance-and-evidence-status)
- [Qwen3.8 On Strix Halo](QWEN38_STRIX_HALO.md)
- [Measured Routes And Limits](#measured-routes-and-limits)
- [Workload Routes And Caveats](#workload-routes-and-caveats)
- [Community-Tested Rules Of Thumb](#community-tested-rules-of-thumb)
- [Results Wanted](#results-wanted)
- [Community Results](COMMUNITY_RESULTS.md)
- [Best Current Setup Tested Here](#best-current-setup-tested-here)
- [Headline Evidence](#headline-evidence)
- [Reproduce One Headline Result](#reproduce-one-headline-result)
- [Not Yet Proven Here](#not-yet-proven-here)
- [Do Not Copy These Claims Without Matching Setup](#do-not-copy-these-claims-without-matching-setup)
- [Reuse And Citing The Numbers](#reuse-and-citing-the-numbers)
- [Documentation Map](#documentation-map)
- [Hardware](#hardware)
- [What You Can Run](#what-you-can-run)
- [Benchmark Results](#benchmark-results)
  - [Benchmark Charts](#benchmark-charts)
  - [Ollama Vulkan (RADV)](#ollama-vulkan-radv)
  - [llama-server Multi-User Serving](#llama-server-multi-user-serving-b9010)
  - [ROCm HIP (llama.cpp)](#rocm-hip-llamacpp)
  - [Backend Comparison](#backend-comparison-table)
  - [Hardware Comparison](#hardware-comparison)
  - [Long Context Performance](#long-context-performance)
- [Backend Decision Guide](#backend-decision-guide)
- [Server Shootout](SERVER_SHOOTOUT.md)
- [Setup Script Details](#setup-script-details)
- [Phase 1: BIOS Configuration](#phase-1-bios-configuration)
- [Phase 2: Ubuntu 24.04 Installation](#phase-2-ubuntu-2404-installation)
- [Phase 3: Kernel Configuration](#phase-3-kernel-configuration)
- [Phase 4: Performance Tuning](#phase-4-performance-tuning)
- [Phase 5: Ollama Setup (Vulkan)](#phase-5-ollama-setup-vulkan)
- [Phase 6: Benchmarking](#phase-6-benchmarking)
- [Phase 7: ROCm with llama.cpp (Containers)](#phase-7-rocm-with-llamacpp-containers)
- [Phase 8: vLLM Serving](#phase-8-vllm-serving)
- [Phase 9: Multi-Node Clustering (RDMA)](#phase-9-multi-node-clustering-rdma)
- [Phase 10: SSH and Remote Access](#phase-10-ssh-and-remote-access)
- [Vulkan Driver Comparison](#vulkan-driver-comparison)
- [Key Findings and Corrections](#key-findings-and-corrections)
- [Known Issues](#known-issues)
- [Troubleshooting](#troubleshooting)
- [Kernel and ROCm Compatibility](#kernel-and-rocm-compatibility)
- [Power Measurement Status](#power-measurement-status)
- [Testing Checklist](#testing-checklist)
- [Model Recommendation Guide](#model-recommendation-guide)
- [Cost: Local vs Cloud](#cost-local-vs-cloud)
- [Buying Guide](#buying-guide)
- [Glossary](#glossary)
- [FAQ](#faq)
- [Community Resources](#community-resources)
- [Credits and References](#credits-and-references)
- [Contributing](#contributing)
- [Changelog](#changelog)
- [License](#license)

---

## Hardware

AMD now publicly frames Ryzen AI Halo-class systems as a local-AI and developer-platform direction. This repository is the independent practical layer: copyable setup, measured rows, raw evidence, failures, and community reproductions. It is not official AMD or OEM endorsement. See [`RYZEN_AI_HALO_CONTEXT.md`](RYZEN_AI_HALO_CONTEXT.md).

### Evidence Coverage: 13 Systems Or Independent Sources

The count is **10 described owner systems plus 3 independently attributable
external evidence sources**. One physical owner system counts once regardless
of how many results it contributes; separate physical machines count
separately even when they are the same product or belong to the same
contributor. External packages whose unique hardware identity cannot be safely
proved remain labelled as sources. This makes the public `13 systems/sources`
claim auditable without treating every row as an equal-quality benchmark.

For a reviewer-friendly cross-OEM view of what each source proves, how the evidence classes differ, and which validation is still missing, see the [`AMD Strix Halo System Evidence Matrix`](SYSTEM_EVIDENCE_MATRIX.md). A machine-readable version is available at [`data/system_evidence_matrix.csv`](data/system_evidence_matrix.csv).

| Evidence source | Systems/sources counted | Running total | Evidence |
|-----------------|------------------------:|--------------:|----------|
| Primary Beelink GTR9 Pro | 1 | 1 | First-party raw evidence throughout this repository |
| Corsair AI Workstation 300 fleet | 3 | 4 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`THERMAL_STABILITY.md`](THERMAL_STABILITY.md), [`data/community_results.csv`](data/community_results.csv) |
| GMKtec EVO-X2 native contributor system | 1 | 5 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`data/raw/2026-05-14/community-gmktec-native-issue16/`](data/raw/2026-05-14/community-gmktec-native-issue16/) |
| GMKtec EVO-X2 tuned Reddit report | 1 | 6 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw note`](data/raw/2026-06-02/community-reddit-look-qwen-coder/) |
| Minisforum MS-S1-Max | 1 | 7 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw report`](data/raw/2026-06-02/community-windows-lmstudio-issue3/) |
| Nimo AI Mini PC | 1 | 8 | [`COMMUNITY_NIMO.md`](COMMUNITY_NIMO.md) |
| Second Beelink GTR9 Pro owner stack | 1 | 9 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw report`](data/raw/2026-06-12/community-devoidfury-cachyos-rocm-zendnn/) |
| ciru-ai GMKtec EVO-X2 NixOS/NPU artifact | 1 | 10 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`source artifact`](https://github.com/ciru-ai/strix-halo-evo-x2-evidence) |
| Minix Elite ER939 Ai | 1 | **11** | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw report`](data/raw/2026-06-24/community-minix-er939-ollama-issue27/) |
| Third independent Beelink GTR9 Pro unit | 1 | 12 | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`raw report`](data/raw/2026-08-21/community-reddit-ornery-ub-clamp/) |
| Kyanite Labs GMKtec EVO-X2 Qwen3.8 package | 1 | **13** | [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`scope note`](data/raw/2026-08-25/qwen38-community-runtime-update/), [source artifact](https://github.com/KyaniteLabs/qwen38-27b-strix-halo) |

### Hardware Context

This table is a product/context map, not an endorsement list or the source of the thirteen-source count above. Rows without linked community evidence are useful hardware context only.

| System | CPU | GPU | RAM | Notes |
|--------|-----|-----|-----|-------|
| **Beelink GTR9 Pro** | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X-8000 | This guide's primary test system |
| Corsair AI Workstation 300 | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X-8000 | Three community systems reproduced the Qwen3-Coder path |
| Framework Desktop | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X-8000 | Used by kyuz0, lhl |
| GMKtec EVO-X2 | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 96GB or 128GB LPDDR5X-8000 | Native 96GB community rows reproduce Qwen3.6 and add a stock Gemma 4 direct control; a separate corrected 96GB Kyanite package reaches 262K-class Qwen3.8 retrieval on a patched HIP route; a tuned Reddit report touched 100.0 t/s on Qwen3-Coder `Q4_K_S`; [community hardware list](https://strixhalo.wiki/Hardware/) |
| Minisforum MS-S1-Max | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X | Windows LM Studio community serving report imported; not a same-shape Linux comparison |
| Nimo AI Mini PC | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X | Community issue #4 bundle imported; adds compact-chassis large-model serving, MTP, StepFun/Qwen 122B, Gemma 4 QAT/MTP assistant-head follow-up data, and thermal context |
| HP ZBook Ultra G1a | Ryzen AI MAX+ 395 | Radeon 8060S (40 CU) | 128GB LPDDR5X-8000 | Workstation laptop |

### Strix Halo Specs

| Component | Spec |
|-----------|------|
| CPU | AMD Ryzen AI MAX+ 395 (16 cores / 32 threads, Zen 5) |
| GPU | Radeon 8060S (gfx1151, RDNA 3.5, 40 CUs) |
| RAM | 96GB or 128GB unified LPDDR5X-8000 depending on vendor; primary measured system is 128GB (~215 GB/s measured, 256 GB/s theoretical) |
| NPU | RyzenAI-npu5 (XDNA 2) |

> **Why this hardware?** 96GB/128GB unified memory shared between CPU and GPU means you can run **70B+ models entirely on the GPU** -- something an RTX 4090 (24GB VRAM) cannot do. You trade raw bandwidth (~215 GB/s vs ~1 TB/s on this Beelink) for the ability to run larger model artifacts (not automatically higher task quality) on one compact machine. Price changes quickly by vendor; check the [Buying Guide](#buying-guide) before making a purchase decision.

---

## What You Can Run

Real-world generation speeds measured on the Beelink GTR9 Pro, primarily with Vulkan/RADV. Speeds marked with * are via `llama-bench` direct; others are via Ollama unless noted. Use this table to choose a first model, then follow the evidence links above before copying a benchmark claim.

| Model | Size | Type | Generation Speed | Use Case |
|-------|------|------|------------------|----------|
| Qwen3-0.6B (Q8_0) | 0.8 GB | Dense | 266 t/s * | Ultra-fast tiny model |
| Llama 2 7B | 3.8 GB | Dense | 48-52 t/s | Testing, lightweight tasks |
| Qwen2.5-VL 7B | 6.0 GB | Vision | 21.4 t/s | Image understanding |
| LFM2.5-VL 1.6B (Q4_0) | 1.19 GB with projector | Vision | functional local pass | Lightweight official-GGUF image route; one-image smoke, not a speed/quality headline |
| Qwen3-ASR 0.6B (Q8_0) | 0.95 GB with projector | Speech | functional local pass | Short offline English transcription; experimental audio path |
| LFM2.5 8B-A1B (Q4_K_M) | 5.1 GB | MoE | **170.0 t/s** * | Fastest current small-MoE scout; not a 30B-class replacement |
| Gemma 4 26B-A4B IT QAT (UD-Q4_K_XL) | 14.2 GB | MoE | **74.8 t/s** direct; **102.7-110.0 t/s** MTP server | Historical throughput; sampled server coding answers failed and this profile is not recommended (see the [saved-output review](BEST_KNOWN_PROFILES.md#historical-throughput-sampled-coding-outputs-failed)). Direct `llama-bench` is separate and does not establish task quality |
| Qwen3-30B-A3B-Instruct-2507 (IQ4_XS) | 13.9 GB | MoE | **100.0 t/s** * | Fastest direct 30B-class Qwen row; general-instruct route, not Qwen3-Coder |
| Qwen3-Coder 30B-A3B (Q4_K_S) | 17.5 GB | MoE | **101.0 t/s** * | Fastest measured coding speed; speed-first quant, not the balanced default |
| Qwen3-Coder 30B-A3B (UD-Q4_K_XL) | 17.7 GB | MoE | **97 t/s** * | Measured balanced-quant candidate; no matched quality score; current b9049 measured 96.76 t/s and previous b9010 peak was 97.24 t/s |
| Qwen3.6 35B-A3B (Q4_0) | 19.7 GB | MoE | **81 t/s** * | Fastest measured Qwen3.6 speed-first quant; use a balanced quant if quality matters more than raw speed |
| Qwen3.6 35B-A3B (Q4_K_M / UD-Q4_K_M) | 20-22 GB | MoE | **63 t/s** * | Balanced direct path; separate speed-first/alternate quants reach higher but need quality sanity |
| Qwen3.5 35B-A3B | 23 GB | MoE | 48-**65 t/s** | General purpose, coding (65 with measured direct llama.cpp builds) |
| Qwen3-Coder 30B-A3B (Q8_0) | 32 GB | MoE | 51 t/s | Coding (higher-bit quant; no matched quality evaluation) |
| Qwen3-Coder-Next | 51 GB | MoE (80B total / 3B active) | 38-39 t/s | Coding MoE; size is the measured artifact, not parameter count |
| Llama 3.1 70B (Q4_K_M) | 42 GB | Dense | **4.7-4.9 t/s** | Dense 70B capacity; artifact exceeds 24GB VRAM without offload |
| Llama 4 Scout 109B (Q4_K_M) | 61 GB | MoE | **18.3 t/s** * | 109B artifact on a mini PC; exceeds 24GB VRAM without offload |
| Nemotron 3 Nano 30B-A3B (IQ4_XS) | 18.2 GB | MoE | **76.0 t/s** * | Measured NVIDIA Nemotron 30B-class route (June 2026); the newer Nemotron 3.5 Lightning was measured on 2026-09-26 as a routine direct scout ([66.80 tg128 on b11146](CURRENT_MODELS.md#2026-09-26-30b-class-scout-b11146-routine)); no recommendation between the two |
| DeepSeek V4 Flash 284B (UD-IQ2_XXS) | 90.9 GB | MoE | **13.3 t/s** * | Largest current direct ordinary-GGUF capacity proof; low-bit quant, not a quality recommendation |
| Nemotron 3 Super 120B-A12B (UD-IQ4_XS) | 64.5 GB | MoE | **18.4 t/s** * | Current 120B-class GGUF route on one 128GB Strix Halo |
| gpt-oss-120b MXFP4 | 63.4 GB | MoE | **55.6 t/s** * | 117B-parameter open-weight model; local load and long-context speed check |
| Qwen3-Next 80B-A3B (UD-Q4_K_XL) | 42.90 GiB | MoE | **59 t/s** * | 80B model, 256K context -- a separate 80B MoE route |
| Kimi K2.5 1T (4-node cluster) | 375 GB artifact; 512GB aggregate RAM | MoE | distributed | [AMD technical article](https://www.amd.com/en/developer/resources/technical-articles/2026/how-to-run-a-one-trillion-parameter-llm-locally-an-amd.html) |

---

<a id="what-you-can-run-quick-snapshot"></a>

### Measured Routes And Limits

These measured routes keep speed, capacity and task limits separate. See [Headline Evidence](#headline-evidence) for the audit trail.

| What you want to do | Measured local result | Practical takeaway | Evidence |
|---------------------|-----------------------|--------------------|----------|
| Fastest direct 30B-class Qwen MoE row | Qwen3-30B-A3B-Instruct-2507 IQ4_XS: 100.04 t/s direct llama.cpp Vulkan/RADV on b9467; b9544 control measured 103.18 tg128 r10 | First local direct `llama-bench` row above 100 t/s. Treat it as a separate general-instruct Qwen route, not as a Qwen3-Coder replacement or balanced-default claim. | [`headline claims`](data/headline_claims.csv), [`raw r50`](data/raw/2026-06-02/qwen3-30b-a3b-2507-direct-scout/qwen3-30b-2507-iq4xs-b9467-r50.csv), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) |
| Fastest current small-MoE scout | LFM2.5 8B-A1B Q4_K_M: 168.96 tg128 in pp512/tg128, 170.02 t/s generation-only, b9544 control at 176.48 tg128 r10 | Shows how fast newer small active-parameter MoE routes can be on Strix Halo. Do not compare it as a 30B-class coding/reasoning replacement. | [`headline claims`](data/headline_claims.csv), [`raw latest/int-dot`](data/raw/2026-06-05/latest-llamacpp-intdot-regression/), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) |
| Fastest local coding speed | Qwen3-Coder 30B-A3B Q4_K_S: 100.99 t/s direct llama.cpp Vulkan/RADV on the official b9851 release binary; older strict-clean b9179 row measured 98.51 t/s | Speed-first quant candidate. Use it when raw t/s matters and you accept the quality tradeoff. This is direct `llama-bench`, not MTP/server speculation. | [`headline claims`](data/headline_claims.csv), [`b9851 raw r50`](data/raw/2026-06-30/latest-llamacpp-b9851-vulkan-sentinel/qwen3-coder-q4ks-b9851-p512-n128-r50.csv), [`older strict-clean raw r50`](data/raw/2026-05-16/break-97-24-strict-noise-settings/b9179-q4-k-s-r50.csv) |
| Fast balanced local coding model | Qwen3-Coder 30B-A3B UD-Q4_K_XL: 96.76 t/s direct llama.cpp Vulkan/RADV on b9049 (2026-05-07) | Coding-speed row for the balanced quant: a speed measurement, not a coding-quality ranking. Third-party quality signals and public scores are in [`docs/models.md`](docs/models.md). | [`headline claims`](data/headline_claims.csv), [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen3-coder-top-confirm-r20/guide.csv) |
| Newer Qwen coding model | Qwen3-Coder-Next 80B-A3B IQ4_XS: 61.91 t/s direct llama.cpp Vulkan/RADV on b9467 | Separate Coder-Next speed evidence; this measurement does not compare coding capability or quality with the 30B model. | [`benchmarks CSV`](data/benchmarks.csv), [`raw run`](data/raw/2026-06-02/modern-model-clean-followup/) |
| Easy local chat setup | Qwen3.6 35B-A3B Q4_K_M: 60.57 t/s warm API generation through the normal Ollama 0.31.2 system service with `OLLAMA_IGPU_ENABLE=1`; vision, service restart, and full-host reboot persistence passed | This historical service result used manifest `07d35212591f`; it does not establish the current tag's speed. A later controlled local-binary comparison measured 0.31.1/0.31.2/0.32.0 at 72.55/73.19/73.20 t/s, so do not treat the earlier 60.57-versus-71.82 gap as a version-wide regression. | [`headline claims`](data/headline_claims.csv), [`raw service run`](data/raw/2026-07-10/ollama-0312-buyer-path/), [`raw controlled comparison`](data/raw/2026-07-16/ollama-0311-0312-0320-controlled/) |
| Fine-tune, export, and reload a local model | Pinned ROCm 7.2 Unsloth route: Radeon GPU gate, one SFT step, checkpoint inference, `Q4_K_M` GGUF export, ROCm `llama.cpp` inference, and post-restart artifact load all passed | End-to-end developer workflow evidence on a retail box. The Qwen3 0.6B one-step run is a plumbing smoke, not a quality or performance headline. | [`Unsloth guide`](UNSLOTH_STRIX_HALO.md), [`raw evidence`](data/raw/2026-07-21/unsloth-rocm72-train-export-smoke/) |
| Fast all-rounder direct path | Qwen3.6 35B-A3B UD-Q4_K_M: 62.56 t/s direct llama.cpp Vulkan/RADV on b9049 (2026-05-07) | Use this when you care more about speed and control than the easiest UI. | [`headline claims`](data/headline_claims.csv), [`raw run`](data/raw/2026-05-07/latest-stack-rerun/clean-b9049-rerun/qwen36-35b-b9049-clean-r20.csv) |
| Fastest Qwen3.6 direct path | Qwen3.6 35B-A3B Q4_0: 81.30 t/s direct llama.cpp Vulkan/RADV on b9049 (2026-05-07) | Speed-first option. Use the default/balanced quant if quality matters more than raw t/s. | [`max campaign`](data/max_performance_campaign.csv), [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/qwen36-top-confirm-r20/q4-0-ub2048.csv) |
| Qwen3.6 27B dense control | Official Qwen3.6 27B MTP Q8_0: 7.61-7.74 t/s without MTP, 14.59-14.69 t/s with the best MTP setting; a direct b9467 `llama-bench` follow-up measured 7.70 t/s tg128 | Useful practical row for people comparing 27B versus 35B-A3B. It runs, but this dense Q8 route is much slower than the 35B-A3B MoE paths and is not a speed candidate. | [`Performance notes`](PERFORMANCE_NOTES.md#qwen36-27b-mtp-q8_0-status), [`MTP CSV`](data/mtp_speculative.csv), [`raw b9235`](data/raw/2026-05-19/qwen36-27b-mtp-q8-llamacpp-9235/), [`raw latest`](data/raw/2026-06-01/qwen36-27b-mtp-latest-de6f727/), [`raw b9467`](data/raw/2026-06-02/reddit-look-int-dot-reproduction/) |
| Experimental Qwen3.6 MTP server path | Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn: 101.16 t/s best local Beelink six-prompt average on b9360, with t16 repeats at 101.15 / 101.10 / 101.06 t/s; first GMKtec community reproduction reached 93.29 t/s on b9235 | Advanced speculative-decoding route. Useful if you are testing a local API server; keep separate from direct `llama-bench`. | [`MTP notes`](MTP_SPECULATIVE_DECODING.md), [`MTP CSV`](data/mtp_speculative.csv), [`local raw`](data/raw/2026-05-27/latest-llamacpp-b9360/), [`GMKtec raw`](data/raw/2026-05-19/community-gmktec-mtp-issue18/) |
| Experimental Gemma 4 QAT MTP server path | Gemma 4 26B-A4B QAT UD-Q4_K_XL + matched Q4_0 MTP head: 110.00 t/s best repeat, 107.42 t/s T3-only repeat, 102.69 t/s cold repeat, 73.96 t/s no-spec baseline on ac4cddeb0 | Historical server throughput, not a practical recommendation: six sampled saved coding answers failed their tasks in both no-spec and MTP records; see the [saved-output review](BEST_KNOWN_PROFILES.md#historical-throughput-sampled-coding-outputs-failed). These are server/speculative results, separate from direct `llama-bench`. | [`headline claims`](data/headline_claims.csv), [`MTP CSV`](data/mtp_speculative.csv), [`warm raw`](data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/), [`cold raw`](data/raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/), [`T3-only raw`](data/raw/2026-06-12/gemma4-26b-qat-mtp-t3-only-repeat-ac4cddeb/) |
| Official Gemma 4 31B QAT multimodal route | Official Q4_0 GGUF: 308.28 pp512 / 11.38 tg128 direct on b10066; narrow text, `STRIX 395` vision, and native calculator tool-call smokes passed | Current dense Google-model compatibility route for buyers who value text, vision, and tools over maximum decode speed. The matched Q8_0 DFlash sidecar loaded but was slower on the measured 5.5K/21.9K synthetic prompt shapes because acceptance stayed low. | [`benchmarks CSV`](data/benchmarks.csv), [`MTP CSV`](data/mtp_speculative.csv), [`raw evidence`](data/raw/2026-07-18/gemma4-31b-qat-dflash-b10066/) |
| Experimental CHADROCK ROCmFP4 MTP server path | CHADROCK ACE/SABER 35B ROCmFP4 through `ciru-ai/ROCmFPX`: 141.37 t/s mean across three repeats on the exact 3946-token reference profile, with 100% mean draft acceptance | Fastest repeat-confirmed server/speculative reference profile in the guide, but not a universal speed. Separate 1K/8K/16K profiles measured 78.00/83.85/107.23 t/s as acceptance changed. Treat as advanced ROCmFPX/CHADROCK evidence, not a direct `llama-bench` replacement. | [`ROCMFP4_CHADROCK.md`](ROCMFP4_CHADROCK.md), [`raw stability profile`](data/raw/2026-07-16/rocmfpx-chadrock-stability-profile/), [`MTP CSV`](data/mtp_speculative.csv) |
| Frontier-size agent server | Step 3.7 Flash 198B-A11B ROCmFPX Q3 plus Q8 MTP draft: 23.84 t/s matched 4K no-spec baseline, 34.50 t/s 4K MTP, 33.83 t/s 16K MTP, native tool-call pass, and 256K allocation | Shows capacity and a native tool-call smoke on 128GB unified memory; it does not qualify a complete agent task. Advanced pinned runtime; server/MTP result, and the 48K row has one repeat. | [`ROCmFPX guide`](ROCMFP4_CHADROCK.md#step-37-q3-qualityplus-first-party-reproduction), [`raw evidence`](data/raw/2026-07-16/step37-rocmfpx-q3-qualityplus/), [`MTP CSV`](data/mtp_speculative.csv) |
| 80B MoE coding/reasoning experiments | Qwen3-Next 80B-A3B UD-Q4_K_XL: 59.06 t/s direct llama.cpp Vulkan/RADV on b9172 | Historical May 80B Qwen-family path measured here; use when model size and 256K context matter more than smallest footprint. | [`headline claims`](data/headline_claims.csv), [`raw r20`](data/raw/2026-05-16/latest-stack-b9172/qwen3-next-confirm-r20/qwen3-next-80b-b9172-ub1024-r20.csv) |
| Open-weight 120B reasoning model | gpt-oss-120b MXFP4: 55.57 t/s direct llama.cpp Vulkan/RADV on b9049 (2026-05-07) | 128GB unified memory can run a 117B-parameter MoE locally; this is speed evidence, not a model-quality eval. | [`headline claims`](data/headline_claims.csv), [`raw run`](data/raw/2026-05-07/max-performance-campaign/benchmarks/gpt-oss-120b-long-context-vulkan/) |
| Current 120B-class GGUF capacity route | Nemotron 3 Super 120B-A12B UD-IQ4_XS: 18.43 t/s direct llama.cpp Vulkan/RADV, b9544 control at 18.93 tg128 r3 | Answers a different buyer question: yes, a current 120B-class MoE GGUF route can run directly on one 128GB Strix Halo box. | [`headline claims`](data/headline_claims.csv), [`raw latest/int-dot`](data/raw/2026-06-05/latest-llamacpp-intdot-regression/), [`b9544 control`](data/raw/2026-06-07/latest-llamacpp-b9544-regression/) |
| Current NVIDIA Omni/FP4 route | The same Nemotron 3 Nano Omni MXFP4 artifact improved from 56.56 tg128 on b9747 to 64.26 on b10034; a separate NVFP4 + F16 projector route measured 53.21 tg128 and correctly read `STRIX 395` from an image | Shows both current runtime maintenance and a first-party image-capable Nemotron route. The OCR check is not broad vision/audio/video validation and neither row replaces the Qwen speed headlines. | [`benchmarks CSV`](data/benchmarks.csv), [`raw MXFP4 sentinel`](data/raw/2026-07-16/nemotron-omni-mxfp4-b10034-sentinel/), [`raw multimodal scout`](data/raw/2026-07-16/nemotron-omni-nvfp4-multimodal/) |
| Current agent/reasoning scouts | Nemotron Cascade 2 30B-A3B `IQ4_XS`: 78.95 tg128; Qwen AgentWorld 35B-A3B `UD-IQ4_XS`: rate withheld pending retained-run provenance with a correct terminal-world smoke and 128K allocation pass | These answer current-model and agent-use-case questions without pretending every new model is a speed headline. Cascade's forced no-think prefix did not hide reasoning; AgentWorld's 128K result is an allocation smoke, not a filled-context quality claim. | [`CURRENT_MODELS.md`](CURRENT_MODELS.md), [`Cascade evidence`](data/raw/2026-07-16/nemotron-cascade2-iq4xs/), [`AgentWorld evidence`](data/raw/2026-07-16/agentworld-iq4xs/) [Curator: exact retained-run disagreement](EVIDENCE_CORRECTIONS.md#agentworld-retained-run-disagreement); rate provenance pending. |
| Local API for tools or several clients | Qwen3-Coder 30B-A3B b9979: 228.18 aggregate t/s stock at np8; opt-in density+dense16 reached 234.12 at np9, while density alone reached 266.07 at np16 | A software dispatch cliff, not memory capacity, can limit multi-user value. Keep stock for low concurrency; advanced users should compare density Vulkan and ROCm at their exact target. | [`MOE_CONCURRENCY.md`](MOE_CONCURRENCY.md), [`summary CSV`](data/moe_density_gate_summary.csv), [`30B chart`](charts/moe_density_gate_30b.svg) |
| FP16 vLLM at 8-16 concurrent requests | Official ROCm 7.14 image, PyTorch 2.11, Qwen3-0.6B: `TORCH_BLAS_PREFER_HIPBLASLT=1` improved aggregate throughput by 40.50% / 38.96% / 41.54% at concurrency 8/9/16 | This reproduces AMD's Ryzen AI batch-8+ workaround without changing the host. It is a small-model FP16 server A/B, not a direct GGUF or 27B/35B claim; concurrency 4 was slightly slower. | [`ROCm/vLLM notes`](ROCM_VLLM_BUGWATCH.md), [`processed A/B`](data/rocm_714_hipblaslt_ab.csv), [`raw evidence`](data/raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/) |
| Historical ROCm/HIP `llama.cpp` allocation smoke | Official b10046, Qwen3-0.6B Q8_0: 4666.05 pp512 / 208.73 tg128; full 120,124 MiB free UMA detected and `ROCm_Host` buffers allocated | Reproduced full-UMA discovery without `HSA_OVERRIDE_GFX_VERSION`, but open issue #26209 and the model-scoped [v0.4.1 mitigation controls](RUNTIME_QUALIFICATION_2026-09-19.md) do not make the tiny smoke qualify long-context, multimodal, multi-slot, or practical-model correctness. | [`ROCm/HIP notes`](ROCM_VLLM_BUGWATCH.md), [`raw evidence`](data/raw/2026-07-16/llamacpp-b10046-rocm-integrated-host-buffer/) |
| Long documents or codebase context | Qwen3.6 35B-A3B: 32.23 t/s decode after a filled 128K KV cache | Long-context use is possible, but prompt ingestion cost matters. | [`filled KV CSV`](data/filled_kv_decode.csv), [`chart`](charts/filled_kv_decode.svg) |
| Large-model proof point | MiniMax M2.7 230B-class MoE loaded and generated locally; Llama 4 Scout 109B measured 18.32 t/s historically | These are load/generation results on one compact PC, not evidence of broad task quality. | [`CURRENT_MODELS.md`](CURRENT_MODELS.md), [`benchmarks CSV`](data/benchmarks.csv) |

## Benchmark Results

Benchmarks below were run on 2026-03-20, 2026-03-21, 2026-04-26, 2026-05-03, 2026-05-07, 2026-05-16, 2026-05-26, 2026-05-27, 2026-05-31, 2026-06-01, 2026-06-02, 2026-06-05, 2026-06-07, 2026-06-11, 2026-06-12, 2026-06-21, 2026-06-30, and 2026-07-02. Primary benchmark system: Beelink GTR9 Pro. Recorded local runs used kernel 6.19.4, Mesa RADV 26.0.2-26.1.3 where captured, AMDVLK removed, and `tuned` `accelerator-performance` where captured; individual raw directories and CSV rows are the source of truth for exact run metadata, and some older or scout rows intentionally record missing metadata as `not recorded`. Before new benchmarks, record and verify the selected power/background policy; require tuned only for a tuned-profile reproduction.

These rows are included because they answer practical setup questions: which model to try first, which backend removes the most friction, which paths are only experimental, and which results are strong enough to cite.

### Benchmark Charts

These generated SVGs summarize the current structured benchmark data. The CSV files in `data/` and raw logs in `data/raw/` remain the source of truth; regenerate charts with `python3 scripts/generate_charts.py`.

| Multi-user serving | Long-context prompt scaling |
|--------------------|-----------------------------|
| <img src="charts/multi_user_aggregate.svg" alt="llama-server multi-user aggregate throughput chart" width="455"> | <img src="charts/long_context_prompt.svg" alt="Direct llama-bench long-context prompt processing chart" width="455"> |

| Filled-KV decode | KV-cache quantization tradeoff |
|------------------|-------------------------------|
| <img src="charts/filled_kv_decode.svg" alt="decode speed after filled KV cache chart" width="455"> | <img src="charts/kv_cache_tradeoff.svg" alt="Qwen3.6 KV-cache quantization tradeoff chart" width="455"> |

| Real versus synthetic prompts | Backend spot check |
|-------------------------------|--------------------|
| <img src="charts/real_vs_synthetic.svg" alt="real documentation corpus versus synthetic prompt chart" width="455"> | <img src="charts/backend_spot_check.svg" alt="Vulkan RADV versus ROCm HIP spot check chart" width="455"> |

### Ollama Vulkan (RADV)

**Qwen3.6-35B-A3B** (Q4_K_M, ~20-23GB, MoE):

| Prompt Tokens | Prompt Eval | Generation | Notes |
|---------------|-------------|------------|-------|
| 16 | 546 t/s | **93.7 t/s** | 2026-11-14 fresh Quick Start tag on isolated Ollama 0.31.2 (manifest `a7eb95c53bcf`, tag-default MTP, `think=false`); 9-run warm mean, range 79.2–102.1; ordinary background activity, so routine evidence, not a headline; not a fresh hardware install ([raw](data/raw/2026-11-14/ollama-0312-fresh-quickstart/)) |
| 25 | 944 t/s | **71.8 t/s** | 2026-07-02 user-local Ollama 0.31.1 binary sanity check; required `OLLAMA_IGPU_ENABLE=1`; 9-run warm average after one cold run |
| 19 | 158 t/s | **50.5 t/s** | Controlled 2026-05-07 API warm average across 10 runs; matches 0.21.2 |
| 20 | 163 t/s | 45.6 t/s | Older result, superseded by controlled API run |
| 22 | 174 t/s | 45.4 t/s | Older result, superseded by controlled API run |

**Qwen3.5-35B-A3B** (Q4_K_M, ~23GB, MoE -- Ollama 0.20.4):

| Prompt Tokens | Prompt Eval | Generation | vs Previous (Mesa 26.0.1) |
|---------------|-------------|------------|---------------------------|
| 14 | 121.3 t/s | **48.0 t/s** | tg +4.8% |
| 23 | 182.3 t/s | **47.5 t/s** | tg +4.4% |
| 122 | 456.7 t/s | **47.4 t/s** | tg +4.2% |

**Qwen3-Coder 30B-A3B** (Q8_0, ~32GB, MoE):

| Prompt Tokens | Prompt Eval | Generation | Notes |
|---------------|-------------|------------|-------|
| 12 | 118.3 t/s | **51.4 t/s** | Fastest via Ollama |
| 21 | 205.2 t/s | **51.3 t/s** | Higher-bit quant than Q4_K_M; quality not evaluated here |

**Qwen3-Coder-Next** (~51GB artifact, 80B total / 3B active MoE):

| Prompt Tokens | Prompt Eval | Generation | vs Previous |
|---------------|-------------|------------|-------------|
| 12 | 90.7 t/s | **39.1 t/s** | tg +2.9% |
| 21 | 129.5 t/s | **38.4 t/s** | tg +3.8% |
| 120 | 301.2 t/s | **37.9 t/s** | NEW |

**Other Models:**

| Model | Size | Prompt Tokens | pp (t/s) | tg (t/s) |
|-------|------|---------------|----------|----------|
| Llama 2 7B | 3.8 GB | 24 | 384.6 | 52.0 |
| Qwen2.5-VL 7B | 6.0 GB | 23 | 81.7 | 21.4 |
| Qwen3.5 35B (no-think) | 23 GB | 14 | 127.1 | 47.4 |

**Llama 3.1 70B** (Q4_K_M, 42GB, Dense -- the "doesn't fit on RTX 4090" showcase):

| Prompt Tokens | Prompt Eval | Generation | Notes |
|---------------|-------------|------------|-------|
| 14 | 22.1 t/s | 4.9 t/s | Cold start |
| 23 | 36.8 t/s | 4.8 t/s | Realistic chat |
| 122 | 79.6 t/s | 4.7 t/s | Long prompt |

> A rough weight-streaming estimate is 215 GB/s divided by 42 GB, or about 5.1 t/s, compared with the observed 4.8 t/s. This simplified model omits compute, KV/cache traffic and implementation effects; it is not a proven ceiling or evidence that optimization cannot help. The artifact cannot fit wholly in an RTX 4090's 24GB VRAM; partial CPU offload is a separate memory/latency tradeoff.

> The historical combined Mesa/power-profile change was reported alongside higher generation rates. It does not isolate a tuned-only effect or establish a universal percentage across models.

### llama-server Multi-User Serving (b9010)

Single-user `llama-bench` tells you the ceiling for one stream. For a real local API box, the more practical question is what happens when multiple tools or users hit `llama-server` at the same time.

**Qwen3.6-35B-A3B** (UD-Q4_K_M, Vulkan RADV, llama.cpp b9010, continuous batching, 4096 context tokens per slot):

| `-np` | Concurrent Requests | Aggregate Generation | Avg per Request | Mean TTFT | Mean request decode interval | Notes |
|-------|---------------------|----------------------|-----------------|-----------|----------|-------|
| 1 | 1 | 59.21 t/s | 59.21 t/s | 0.117 s | 16.1 ms | Server/API baseline |
| 2 | 2 | 92.21 t/s | 46.11 t/s | 0.198 s | 20.3 ms | Good scaling |
| 4 | 4 | 130.81 t/s | 32.71 t/s | 0.237 s | 29.0 ms | Strong batching gain |
| 8 | 8 | **161.98 t/s** | 20.25 t/s | 0.307 s | 47.4 ms | Practical sweet spot |
| 16 | 16 | 165.98 t/s | 10.38 t/s | 0.547 s | 92.9 ms | Throughput plateau |

> **Takeaway:** continuous batching makes Strix Halo look much stronger as a local API server than single-user tg numbers suggest. `-np 8` delivers about **2.7x** the `-np 1` aggregate throughput while keeping TTFT around 0.3 seconds. `-np 16` works with no errors in this test, but aggregate throughput barely improves while per-user speed drops sharply.

**Qwen3-Coder 30B-A3B** (UD-Q4_K_XL, Vulkan RADV, llama.cpp b9010, continuous batching, 4096 context tokens per slot):

| `-np` | Concurrent Requests | Aggregate Generation | Avg per Request | Mean TTFT | Mean request decode interval | Notes |
|-------|---------------------|----------------------|-----------------|-----------|----------|-------|
| 1 | 1 | 90.20 t/s | 90.20 t/s | 0.079 s | 10.6 ms | Server/API baseline |
| 2 | 2 | 121.65 t/s | 60.83 t/s | 0.133 s | 15.5 ms | Good scaling |
| 4 | 4 | 157.41 t/s | 39.36 t/s | 0.207 s | 24.0 ms | Strong batching gain |
| 8 | 8 | **173.16 t/s** | 21.65 t/s | 0.382 s | 43.5 ms | Practical sweet spot |
| 16 | 16 | 129.56 t/s | 8.10 t/s | 0.571 s | 119.9 ms | Regression |

> **Coding server takeaway:** `-np 8` is also the best measured setting for Qwen3-Coder, but here `-np 16` is actively worse. More parallel slots are not automatically better.

Raw data: `data/multi_user.csv`, `data/raw/2026-05-03/multi-user/`, and `data/raw/2026-05-03/multi-user-coder/`.

<a id="llama-bench-direct-key-llamacpp-builds-b9049-b9010-and-b8460-vs-kyuz0-containers-b8298"></a>

### llama-bench Direct -- Key llama.cpp Builds (b9049, b9010, and b8460) vs kyuz0 Containers (b8298)

> **Historical Qwen3.5-35B-A3B comparison (2026-03-21):** b8298 to b8460 improved pp512 by about 24% and tg128 by about 25% on the recorded Vulkan pair. The build includes changes such as [PR #19625](https://github.com/ggml-org/llama.cpp/pull/19625), [PR #20551](https://github.com/ggml-org/llama.cpp/pull/20551) and [PR #20334](https://github.com/ggml-org/llama.cpp/pull/20334), but this endpoint comparison does not isolate their individual contributions.
>
> **Important caveats:**
> - The 25% observation is scoped to that Qwen3.5 pair. Qwen3-Coder's recorded 86.81→87.11 t/s pair did not show that gain. Small changes on dense models do not prove a bandwidth ceiling.
> - For [kyuz0's containers](https://github.com/kyuz0/amd-strix-halo-toolboxes), inspect the actual binary revision and image digest. A tag or rebuild policy does not prove an already-installed container contains a particular update.
> - **WARNING: AMDVLK silently overrides RADV.** If AMDVLK is installed, its `/etc/vulkan/icd.d/amd_icd64.json` takes priority over RADV. This reduced pp speed by about 39% in the recorded pair (1080 -> 660 pp512) without any visible error. Always set `AMD_VULKAN_ICD=RADV` or uninstall AMDVLK entirely: `sudo dpkg -r amdvlk && sudo rm -f /etc/vulkan/icd.d/amd_icd64.json`. Check your driver: RADV shows `(RADV STRIX_HALO) (radv)` with `shared memory: 65536` in llama-bench output. AMDVLK shows `(AMD open-source driver)` with `shared memory: 32768`. We [originally reported this as a llama.cpp regression](https://github.com/ggml-org/llama.cpp/issues/22375) -- it wasn't.

**Qwen3.5-35B-A3B** (Q4_K_M, 19.9GB, MoE) -- the biggest improvement:

| Build | Driver | pp128 | pp512 | tg128 | vs old RADV |
|-------|--------|-------|-------|-------|-------------|
| **b8460 (newer March build)** | **RADV** | **623** | **1080** | **64.85** | **pp +24%, tg +25%** |
| b8460 (newer March build) | AMDVLK | 521 | 663 | 64.10 | pp -24%, tg +23% |
| b8298 (kyuz0) | RADV | 583 | 868 | 52.06 | baseline |
| b8298 (kyuz0) | AMDVLK | 479 | 576 | 56.08 | |

> **Beginner rule: use RADV for Vulkan. Do not install AMDVLK.** In the newer b8460 Vulkan comparison, RADV is faster than AMDVLK on both pp (+63%) and tg (+1.2%), and AMDVLK can silently hijack your Vulkan driver. Advanced note: ROCm/HIP is a different backend, not a Vulkan driver. HIP can still be worth testing for long prompts, RAG ingest, and other prompt-processing-heavy workloads.

Extended context scaling (b8460 RADV):

| pp512 | pp2048 | pp4096 | pp8192 | Drop at 8K |
|-------|--------|--------|--------|------------|
| **1080** | **1057** | **1049** | **1049** | **-3%** |

> pp is virtually flat from 512 to 8192 tokens. Only 3% drop at 8K context.

**Qwen3-Coder 30B-A3B** (Q4_K_S speed-first and UD-Q4_K_XL balanced, MoE):

| Build | Driver | pp512 | tg128 | Notes |
|-------|--------|-------|-------|-------|
| **b9851** | **RADV** | **1423** | **100.99** | Official release binary; Q4_K_S speed-first quant; not the balanced default |
| **b9179** | **RADV** | **1396** | **98.51** | Q4_K_S speed-first quant, strict-clean r50 confirmation |
| **b9049** | **RADV** | **1321** | **96.76** | 2026-05-07 max-performance guide-flags r20 confirmation |
| **b9010** | **RADV** | **1346** | **97.24** | Controlled 2026-05-03 two-run r20 average |
| b8460 | RADV | 1342 | 87.11 | Previous headline |
| b8298 (kyuz0) | RADV | 1350 | 86.81 | ~same (model was already at ceiling) |

> A controlled May 2026 rerun moved the balanced Qwen3-Coder 30B headline from 87 t/s to 97 t/s on b9010 Vulkan RADV. The 2026-05-07 b9049 max-performance campaign measured 96.76 t/s on UD-Q4_K_XL. A later strict-clean b9179 run measured 98.51 t/s with Q4_K_S, and the official b9851 Vulkan release binary lifted the same speed-first quant to 100.99 t/s. This is still not the default balanced row.

**Gemma 4 26B-A4B historical non-QAT baseline** (UD-Q4_K_M, 15.7GB, MoE) -- tested on b8933 (earliest build with Gemma 4 support):

| Build | Driver | pp512 | tg128 | Notes |
|-------|--------|-------|-------|-------|
| **b8933** | **RADV** | **1142** | **48.46** | early non-QAT Gemma 4 MoE baseline |

> This row is historical and non-QAT. The separate **Gemma 4 26B-A4B IT QAT UD-Q4_K_XL** route measured **74.80 t/s direct** and **102.69 cold / 107.42 T3-only / 110.00 best-repeat t/s** through a matched MTP `llama-server` route. Sampled saved server coding answers failed in both no-spec and MTP records, so this QAT server profile is not a practical recommendation; see the [saved-output review](BEST_KNOWN_PROFILES.md#historical-throughput-sampled-coding-outputs-failed). Keep direct and server/speculative speed evidence separate from task correctness.
>
> The older non-QAT Gemma row was slower than the recorded Qwen MoE routes. Attention dimensions, mixed attention and active-parameter traffic are possible contributors, alongside runtime implementation. These unmatched rows do not isolate a cause or rule out llama.cpp improvements; the later non-QAT b9851 result reached 55.45 t/s.
>
> **KV precision caveat:** an [external KL experiment](https://localbench.substack.com/p/kv-cache-quantization-benchmark) reported q8_0 KV KL 0.377 for Gemma 26B-A4B versus 0.108 for **Gemma 31B**, about 3.49×. It compared output distributions against an f16-KV reference; this is not a factor of downstream task-quality loss and not a comparison with Qwen. Keep f16 KV as this guide's conservative tested profile; lower-precision KV needs artifact/workload-specific qualification.

**Llama 4 Scout 109B** (Q4_K_M, 60.9GB, MoE -- 109B total params, 17B active):

| Build | Driver | pp512 | tg128 | Notes |
|-------|--------|-------|-------|-------|
| **b8933** | **RADV** | **331** | **18.32** | 109B model running on a mini PC |

> The recorded 109B artifact ran at 18.3 t/s on the 128GB system and cannot fit wholly in 24GB VRAM. A nominal 17B-active-at-4-bit bandwidth estimate gives roughly 25 t/s at 215 GB/s, but omits mixed-quant bytes, KV/cache traffic and compute; it is a rough model, not an established performance ceiling.

**Qwen3-Next 80B-A3B** (UD-Q4_K_XL, 42.90 GiB, MoE -- 80B total params, 3B active, 256K context):

| Build | Driver | pp512 | tg128 | Notes |
|-------|--------|-------|-------|-------|
| **b9172** | **RADV** | **752** | **59.06** | May 2026 b9172 strict-profile r20 confirmation; historical May 80B Qwen-family path |
| **b8933** | **RADV** | **657** | **54.92** | 80B model at 55 t/s |

> 80 billion parameters running at 59 t/s on a mini PC. This measured Qwen3-family MoE has 80B total with only 3B active parameters and a 256K context window. Despite being 42.90 GiB of reported llama-bench model bytes (46.06 decimal GB), the MoE routing keeps only 3B params active per token. The measured route reached 59 t/s versus 38 t/s for the separate Qwen3-Coder-Next 80B-A3B artifact/runtime row. This is not a matched architecture or quality comparison. The 2026-05-16 b9172 check improved this row, while Qwen3-Coder, Qwen3.6, and gpt-oss did not improve on the same latest-stack rerun.

**Qwen3.6-35B-A3B** (Q4_K_M, 19.9GB, MoE -- drop-in upgrade from Qwen3.5, released April 2026):

| Build | Driver | pp512 | tg128 | Notes |
|-------|--------|-------|-------|-------|
| **b9049** | **RADV** | **1059** | **62.56** | Clean 2026-05-07 latest-stack r20 rerun |
| **b8460** | **RADV** | **1064** | **63.76** | Same speed as Qwen3.5 |
| **b9010** | **RADV** | **1109** | **63.06** | UD-Q4_K_M controlled rerun; plain Q4 blob not loadable by upstream b9010 |
| b8933 | RADV | 1040 | 63.66 | No regression between builds |

> Qwen3.6 is a measured runtime-compatible successor on these routes; this guide has not established a general coding/reasoning-quality improvement over Qwen3.5. Older April data showed a 13% UD-Q4_K_M penalty, but the controlled May b9010 and b9049 reruns did **not** reproduce that large gap. Prefer plain Q4_K_M when you have a direct-compatible GGUF, but treat the old "UD is always 13% slower" warning as superseded until same-build plain-vs-UD is rerun.

### ROCm HIP -- historical kernel 6.19.4 / b8460 route

The March/May b8460 route on kernel 6.19.4 required
`HSA_OVERRIDE_GFX_VERSION=11.5.1` + `HSA_ENABLE_SDMA=0`. Those variables
belong to this dated comparison and are not the current default. Current
ROCm builds that detect the iGPU natively as `gfx1151` should be run without
a global HSA architecture override.

| Build | pp128 | pp512 | tg128 | Notes |
|-------|-------|-------|-------|-------|
| **b8460 (newer March build, kernel 6.19.4)** | **547** | **1047** | **54.67** | **tg +14% vs b8301** |
| b8301 (self-compiled, kernel 6.19.4) | 542 | 1059 | 47.87 | old build |
| b8301 (self-compiled, kernel 6.18.14) | 488 | 996 | 48.80 | previous best |

> ROCm's historical pair improved from 47.87 to **54.67** tg128 (+14%). Vulkan RADV remained faster in the recorded short-context pair: 1080 versus 1047 pp512 (+3%) and 64.85 versus 54.67 tg128 (+19%). These endpoint deltas cannot be decomposed into generic and Vulkan-specific optimization percentages without isolated A/B evidence. HIP batching and prompt-heavy workloads remain separate tests; the removed rocWMMA kernel is historical evidence.

**ROCm HIP spot check (2026-05-03, b8460 HIP build):**

| Model | Quant | ROCm pp512 | ROCm tg128 | Vulkan Reference |
|-------|-------|------------|------------|------------------|
| Qwen3.6 35B-A3B | UD-Q4_K_M | 1186 | 52.7 | Vulkan b9010: 1109 pp, 63.1 tg |
| Qwen3-Coder 30B-A3B | UD-Q4_K_XL | 1285 | 73.7 | Vulkan b9010: 1346 pp, 97.2 tg |

> This HIP run required `LD_LIBRARY_PATH=/usr/local/lib/ollama/rocm` plus the HSA override and emitted a missing `TensileLibrary_lazy_gfx1151.dat` warning. Treat it as a ROCm HIP baseline, not a tuned rocBLASLt/rocWMMA result. Vulkan RADV remains the recommended short-context generation backend.

**Build version matters enormously:**

| What we tested | pp512 | tg128 | Lesson |
|----------------|-------|-------|--------|
| Ollama Vulkan RADV (b8298) | ~457 (via API) | 47.4 | Ollama adds overhead |
| llama-bench RADV (b8298) | 868 | 52.06 | Eliminating Ollama helps |
| llama-bench RADV **(b8460)** | **1080** | **64.85** | **Updating llama.cpp = +25%** |
| ROCm HIP (b8301, HSA fix) | 1059 | 47.87 | Old build, unfair comparison |
| ROCm HIP **(b8460, HSA fix)** | **1047** | **54.67** | **ROCm got +14% tg from same update** |

> The early Qwen3.5 pair showed a substantial build-to-build gain. That observation supports checking the exact runtime before tuning, but does not promise that newer builds improve every MoE or that dense models cannot improve.

**Batch size and ubatch tuning results (b8298, for reference):**

We swept batch sizes 64-2048 and ubatch sizes 32-1024. Result: **default 512 is optimal.** No headroom via tuning -- the improvement came from updating the build.

**Pinned candidate build: llama.cpp v0.4.1 with Vulkan**

This is a source/CLI-aligned candidate example, not a locally qualified replacement
for the measured builds. Use a new directory; do not overwrite a working checkout.
The v0.4.1 parsers use `--load-mode` instead of the removed load flags
([upstream change](https://github.com/ggml-org/llama.cpp/pull/28334)). `auto` below
is a starting policy, not a measured optimum. Historical commands retain their
original flags and build IDs.

```bash
git clone --branch v0.4.1 --depth 1 https://github.com/ggml-org/llama.cpp llama.cpp-v0.4.1-vulkan
cd llama.cpp-v0.4.1-vulkan
CC=/usr/bin/gcc CXX=/usr/bin/g++ cmake -B build -S . \
  -DGGML_VULKAN=ON \
  -DCMAKE_BUILD_TYPE=Release \
  -G "Unix Makefiles"
cmake --build build -j$(nproc)

# Inspect this binary's CLI before the first candidate smoke
./build/bin/llama-bench --help
# Candidate benchmark (not a published performance result)
AMD_VULKAN_ICD=RADV ./build/bin/llama-bench \
  -m ~/models/your-model.gguf \
  -fa on -ngl 999 --load-mode auto -p 512 -n 128
```

### Historical ROCm workaround for the measured b8460 / kernel 6.19.x route

```bash
# Reproduce only the dated b8460 / kernel 6.19.x evidence:
export HSA_OVERRIDE_GFX_VERSION=11.5.1
export HSA_ENABLE_SDMA=0
export ROCBLAS_USE_HIPBLASLT=1
```

Do not add this override globally by default for current ROCm images. First run
`llama-cli --list-devices`; if the current stack already reports `gfx1151`,
leave `HSA_OVERRIDE_GFX_VERSION` unset.

**Llama 2 7B** (Q4_K_M, 3.8GB, Dense):

| Driver | pp128 | pp512 | pp1024 | tg128 |
|--------|-------|-------|--------|-------|
| **RADV** | **1154** | **1377** | **1356** | 48.12 |
| AMDVLK | 335 | 327 | 325 | 48.02 |

> AMDVLK was 3-4X slower on pp for the recorded Llama 2 7B pair. A 2 GiB allocation limit is a possible contributor, not an isolated causal measurement; the measured beginner route uses RADV.

**Qwen3-0.6B** (Q8_0, 762MB, Dense) -- maximum throughput:

| Driver | pp128 | pp512 | tg128 |
|--------|-------|-------|-------|
| RADV | **10,313** | **13,112** | **266** |

### ROCm HIP (llama.cpp)

> **Historical note (March 2026):** The measured b8460/kernel 6.19.4
> combination detected the iGPU incorrectly without
> `HSA_OVERRIDE_GFX_VERSION=11.5.1` and `HSA_ENABLE_SDMA=0`. Preserve those
> variables when reproducing that exact row. Current ROCm images with native
> `gfx1151` support should not inherit the workaround.

**Previous results on kernel 6.18.14** (for reference -- these worked):

| Build | Model | pp128 | pp512 | tg128 |
|-------|-------|-------|-------|-------|
| Self-compiled b8301, FA on, -mmp 0 | Qwen3.5-35B-A3B Q4_K_M | 488 | 996 | 48.8 |
| kyuz0 b8298, FA on | Qwen3.5-35B-A3B Q4_K_M | 306 | 520 | 55.3 |
| kyuz0 b8298, FA off | Qwen3.5-35B-A3B Q4_K_M | 352 | 524 | 53.8 |
| kyuz0 b8189, FA + hipBLASLt | Llama 2 7B Q4_K_M | 1163 | 1261 | 45.07 |

**Vulkan llama-bench Direct (kyuz0 containers, b8298) -- March 2026:**

| Driver | Model | pp128 | pp256 | pp512 | pp1024 | tg128 |
|--------|-------|-------|-------|-------|--------|-------|
| **RADV** | Qwen3.5-35B-A3B Q4_K_M | **503.67** | - | **858.88** | - | 52.15 |
| **AMDVLK** | Qwen3.5-35B-A3B Q4_K_M | 477.28 | - | 575.59 | - | **55.54** |
| **RADV** | Llama 2 7B Q4_K_M | **1153.53** | **1364.45** | **1377.18** | **1355.88** | 48.12 |
| **AMDVLK** | Llama 2 7B Q4_K_M | 334.50 | 337.96 | 327.35 | 325.33 | 48.02 |

> **Critical finding (b8298):** The recorded AMDVLK Llama 2 7B pp result was 3-4X slower. Its reported 2 GiB single-buffer limit is a hypothesis for investigation, not a proven sole cause. On MoE models, AMDVLK was slightly faster on tg (+6.5%) with b8298, but **this advantage disappeared with b8460** -- see the [key build comparison](#llama-bench-direct-key-llamacpp-builds-b9049-b9010-and-b8460-vs-kyuz0-containers-b8298). For beginners: keep AMDVLK removed and use RADV for Vulkan.

**Vulkan RADV vs ROCm HIP (same build b8460, Qwen3.5-35B-A3B):**

| Metric | Ollama (b8298) | Vulkan RADV (b8460) | ROCm HIP (b8460) | Best |
|--------|----------------|---------------------|-------------------|------|
| pp512 | ~457 | **1080** | 1047 | **Vulkan RADV** |
| tg128 | 47.4 | **64.85** | 54.67 | **Vulkan RADV** |

> **Vulkan RADV wins on both pp512 and tg128 for this Qwen3.5 b8460 short-context pair.** ROCm works on kernel 6.19.x with the HSA override fix, and newer spot checks show HIP can win longer prompt-processing rows. Use `llama-bench` or `llama-server` directly instead of Ollama to avoid the measured short-context overhead on Qwen3.6. As upstream context rather than a local measurement, open [`ollama/ollama#15601`](https://github.com/ollama/ollama/issues/15601), rechecked 2026-08-30, reports about 34 t/s through Ollama's b7437-era vendored `llama.cpp` versus 52-56 t/s standalone (roughly a 56% gap) because the vendored tree lacks newer Vulkan Wave32 FlashAttention and graphics-queue changes; whether Ollama 0.33.2 closed that gap is unknown.

### Backend Comparison Table

Based on our measurements and [lhl's detailed testing](https://github.com/lhl/strix-halo-testing):

| Backend | Best For | pp (relative) | tg (relative) | Context Scaling | Setup Difficulty |
|---------|----------|---------------|---------------|-----------------|------------------|
| Ollama + Vulkan RADV | General use, chat | Good | Good | Degrades at 8K+ | Easiest |
| llama.cpp + Vulkan RADV (container) | Best-tested generation-heavy GGUF path | Best-tested in measured short-context rows | **Best-tested short-context generation** | Degrades at 8K+ | Easy |
| llama.cpp + Vulkan AMDVLK | Not recommended | Slower than RADV on b8460 | Slower on the recorded dense pair; cause not isolated | Degrades at 8K+ | Easy |
| ROCm HIP | Batch processing | Excellent | Good | Poor at 32K+ | Medium (needs HSA fix on 6.19.x) |
| vLLM (TheRock) | API serving | Good | Good | Good | Hard |

> **rocWMMA route removed (2026-08-30 note):** the earlier "ROCm + rocWMMA (tuned) for long context" row is retracted. This guide measured a 73% regression on the ROCm 7.2 rocWMMA container (see Known Issues), and upstream `llama.cpp` removed the rocWMMA FlashAttention kernel entirely in [PR #26046](https://github.com/ggml-org/llama.cpp/pull/26046) (merged 2026-07-24); HIP builds now always use the newer MMA kernel. External rocWMMA columns in older tables below are historical evidence only.

### Hardware Comparison

Capacity and bandwidth are hardware context, not matched inference benchmarks.

| Hardware | Memory capacity context | Workload evidence in this guide |
|----------|-------------------------|---------------------------------|
| RTX 4090 / RTX 3090 | 24GB dedicated VRAM; host offload is a separate route | Older 100-122 / 100-112 t/s ranges lacked exact matched artifact/build/workload provenance and are not a buying-performance comparison |
| Apple Mac Studio | Configuration-dependent unified memory; verify exact SKU | No matched first-party comparison here |
| Beelink GTR9 Pro tested system | 128GB physical unified RAM; OS/KV/runtime need headroom | Direct Qwen3-Coder Q4_K_S 100.99 tg128 and gpt-oss-120b 55.57 tg128 are separate model/quant/build rows |
| NVIDIA DGX Spark | 128GB unified memory | External 52-56 t/s gpt-oss-120b reports are contextual; matching a model family does not establish identical artifact/backend/prompt/cache conditions |

Do not rank these systems from unmatched ranges or capacity alone. The earlier
Beelink $4,349 US snapshot was checked August 29, 2026; other older price mentions
are not a current exact-SKU comparison. Use the dated buyer snapshots and verify
complete-system configuration, region and availability before a purchase decision.
External context: [NVIDIA](https://www.nvidia.com/en-us/products/workstations/dgx-spark/),
[Framework discussion](https://community.frame.work/t/dgx-spark-vs-strix-halo-initial-impressions/77055),
[lhl's tests](https://github.com/lhl/strix-halo-testing).

### Long Context Performance

Local prompt-processing scaling on the May 2026 b9010 Vulkan RADV stack:

| Model | 4K pp | 8K pp | 16K pp | 32K pp | 64K pp | Notes |
|-------|-------|-------|--------|--------|--------|-------|
| Qwen3.6 35B-A3B UD-Q4_K_M | 1082 | 1089 | 1025 | 909 | 740 | 68% of 4K speed retained at 64K |
| Qwen3-Next 80B-A3B UD-Q4_K_XL | 742 | 736 | 700 | 645 | 544 | 73% of 4K speed retained at 64K |

> **Local result:** long-prompt ingestion remains usable through 64K on both tested MoE models. This table measures prompt processing, not generation after a fully occupied KV cache. Raw data: `data/long_context.csv` and `data/raw/2026-05-03/long-context/`.

Filled-KV decode through `llama-server` on the same stack:

| Model | Prompt | KV | Prompt Eval | Decode After Fill | Wall Time |
|-------|--------|----|-------------|-------------------|-----------|
| Qwen3.6 35B-A3B | 32K | f16 | 1217 t/s | 51.0 t/s | 29.5 s |
| Qwen3.6 35B-A3B | 32K | q4_0 | 1049 t/s | 56.0 t/s | 33.6 s |
| Qwen3.6 35B-A3B | 64K | f16 | 932 t/s | 41.4 t/s | 73.5 s |
| Qwen3.6 35B-A3B | 64K | q4_0 | 750 t/s | 51.3 t/s | 90.0 s |
| Qwen3.6 35B-A3B | 128K | f16 | 617 t/s | 32.2 t/s | 216.7 s |
| Qwen3-Next 80B-A3B | 32K | f16 | 973 t/s | 46.2 t/s | 36.5 s |
| Qwen3-Next 80B-A3B | 64K | f16 | 753 t/s | 38.2 t/s | 90.5 s |
| Qwen3-Next 80B-A3B | 128K | f16 | 498 t/s | 29.1 t/s | 268.5 s |

> **KV-cache takeaway:** q4_0/q8_0 KV improves Qwen3.6 decode speed after the context is filled, but slows prompt ingestion enough that full first-turn wall time is worse than f16 in this benchmark. Use f16 for first-turn long prompts. Consider q4_0/q8_0 only when memory pressure or long continued generation matters more than prompt-ingest speed. The 128K f16 rows completed without truncation. Raw data: `data/filled_kv_decode.csv`, `data/raw/2026-05-03/filled-kv-decode/`, and `data/raw/2026-05-03/filled-kv-decode-128k/`.

Real-corpus 64K check using this guide's own documentation files:

| Model | Prompt Type | Tokens | Prompt Eval | Decode After Fill | Wall Time |
|-------|-------------|--------|-------------|-------------------|-----------|
| Qwen3.6 35B-A3B | synthetic repeated token | 65,533 | 932 t/s | 41.4 t/s | 73.5 s |
| Qwen3.6 35B-A3B | real guide corpus | 65,120 | 706 t/s | 40.8 t/s | 95.4 s |
| Qwen3-Next 80B-A3B | synthetic repeated token | 65,532 | 753 t/s | 38.2 t/s | 90.5 s |
| Qwen3-Next 80B-A3B | real guide corpus | 63,507 | 505 t/s | 37.8 t/s | 129.4 s |

> **Real-corpus takeaway:** synthetic repeated-token prompts are optimistic for prompt ingest. Real documentation text slowed prompt eval by 24-33%, while decode-after-fill barely changed. Raw data: `data/raw/2026-05-03/filled-kv-decode-real-corpus/`.

Based on [lhl's measurements](https://github.com/lhl/strix-halo-testing) with gpt-oss-120b (tg32):

| Context | Vulkan AMDVLK | ROCm Standard | ROCm rocWMMA-tuned |
|---------|---------------|---------------|---------------------|
| 2K | 50.05 t/s | 46.56 t/s | 48.97 t/s |
| 4K | 46.11 t/s | 38.25 t/s | 45.42 t/s |
| 8K | 43.15 t/s | 32.65 t/s | 43.55 t/s |
| 16K | 38.46 t/s | 25.50 t/s | 40.91 t/s |
| 32K | 31.54 t/s | 17.82 t/s | **36.43 t/s** |

> **Historical external result:** at 32K context, standard ROCm dropped to 17.82 t/s and Vulkan held 31.54 t/s (1.8X faster), while lhl's tuned rocWMMA branch was the **overall winner on that dated stack at 36.43 t/s**—2X faster than standard ROCm and 15% faster than Vulkan. Upstream removal means this is not current build guidance.

Historical external evidence at 130K tokens from
[strixhalo.wiki](https://strixhalo.wiki/AI/llamacpp-performance) is preserved
below. The wiki's public mirror repository lists 2025-11-01 as the last change to that page
([history](https://github.com/kyuz0/strixhalo-homelab/commits/main/AI/llamacpp-performance.md),
checked 2026-10-02), so its content may predate the 2026-07-24 rocWMMA removal and
ROCm 7.x/10.0; do not use it as current build guidance.

| Backend | pp512 (t/s) | tg128 (t/s) |
|---------|-------------|-------------|
| Vulkan RADV | 17 | 13 |
| ROCm | 41 | 5 |
| ROCm rocWMMA-tuned | 51 | 13 |

---

## Backend Decision Guide

**Which backend should I use?**

| You want | Use | Why |
|---|---|---|
| Easiest working chat/API path | Ollama + Vulkan/RADV (system service) | Measured 60-73 t/s class on Qwen3.6, survives restarts, vision works. |
| Fastest short-context generation | Direct llama.cpp / llama-server + Vulkan/RADV | ~100 t/s class on Qwen3-Coder 30B on official release binaries. |
| More than 8 concurrent users on MoE | Check your build at the expected load | [Qwen3-Coder on Vulkan](MOE_CONCURRENCY.md) lost 41% of total writing speed going from eight to nine on b12321 in December. The drop disappeared on b13682. |
| Long context or a specific workload | The matching measured route in [`BEST_KNOWN_PROFILES.md`](BEST_KNOWN_PROFILES.md) | Per-workload routes with caveats instead of stale one-line advice. |

Note: an earlier version of this diagram recommended the rocWMMA-tuned ROCm branch for long context. That route measured a 73% regression on ROCm 7.2 and failed to load current Qwen3.6 GGUFs here — see [Things That DON'T Work](#things-that-dont-work-dont-waste-your-time) before copying it.

### Easy Route: kyuz0 Toolboxes

Prefer a pre-built runtime? [kyuz0's toolboxes](https://github.com/kyuz0/amd-strix-halo-toolboxes) include a Vulkan/RADV llama.cpp image. Upstream now recommends its AI Toolbox Cockpit to install them.

- **Checked here (November 16, 2026):** an existing pinned July image (llama.cpp b10182) detected the Radeon 8060S and completed a three-repeat Qwen3-Coder 30B benchmark on our Beelink, using rootless Podman and a read-only local GGUF.
- **Not tested:** the current image, the Cockpit install and a fresh host.

[Commands, image digest and limits](data/raw/2026-11-16/kyuz0-toolbox-check/README.md).

<a id="use-this-if-you-want"></a>

### Workload Routes And Caveats

| Goal | Start with | Why | Evidence |
|------|------------|-----|----------|
| Easiest local chat | Ollama 0.40.16 with Vulkan/RADV for new installations | Checked in isolation on an existing host on 2026-11-16; a fresh install, a full reboot, normal service upgrade, browser integration and Qwen3.8 are not yet tested on 0.40.16 ([test scope](LOCAL_CHAT_START.md#version-and-security-status)). See [`SECURE_LOCAL_AI.md`](SECURE_LOCAL_AI.md#the-short-version) for prompt/log/cache boundaries. | [November 16 evidence and boot-check failure](data/raw/2026-11-16/ollama-upgrade-qualification/). The 60.57 t/s 0.31.2 service row is historical; no matched speedup claim follows. |
| Fast coding or scripts on one machine | `llama-server` Vulkan/RADV | fastest measured Qwen3.6 path at 1-4 parallel requests | [`SERVER_SHOOTOUT.md`](SERVER_SHOOTOUT.md) |
| Speculative decoding experiments | `llama-server` MTP / ROCmFPX on the measured builds | measured server speedups on Qwen3.6 MTP GGUFs, Gemma 4 QAT matched MTP heads, and CHADROCK ROCmFP4; Qwen3.6 reached about 101.1 t/s on b9360, Gemma 4 26B-A4B QAT reached 110.0 t/s best-repeat, and the exact CHADROCK reference profile averaged 141.37 t/s over three repeats at 100% draft acceptance | [`MTP_SPECULATIVE_DECODING.md`](MTP_SPECULATIVE_DECODING.md), [`ROCMFP4_CHADROCK.md`](ROCMFP4_CHADROCK.md), [`data/mtp_speculative.csv`](data/mtp_speculative.csv) |
| Several local tools or users hitting one API | Start with stock Vulkan up to 8; above that, compare opt-in density Vulkan and Lemonade ROCm on the exact model | b9979 repeats show density recovers the Vulkan np9 cliff, but the backend winner differs between the tested 30B and 80B models | [`MOE_CONCURRENCY.md`](MOE_CONCURRENCY.md), [`data/moe_density_gate_summary.csv`](data/moe_density_gate_summary.csv) |
| Long local documents or codebase context | `llama-server` Vulkan/RADV first, test ROCm/HIP for prompt-heavy ingestion | 128K prompt plus generation completed; HIP can win prompt processing | [`data/filled_kv_decode.csv`](data/filled_kv_decode.csv), [`BACKEND_CROSSOVER.md`](BACKEND_CROSSOVER.md) |
| Prompt-heavy ROCm experiments | Keep a reproducible ROCm/HIP + ZenDNN path available, but do not treat it as a decode-speed headline. | A community Beelink GTR9 Pro on CachyOS / kernel 7.0.11 / ROCm 7.2.4 / ZenDNN measured Qwen3.6 27B MTP `UD-Q6_K_XL` at 303.20 pp5000 on ROCm versus 155.89 pp5000 on Vulkan, while decode stayed around 8 t/s on both backends. | [`BACKEND_CROSSOVER.md`](BACKEND_CROSSOVER.md#community-beelink-cachyos-rocmzendnn-crossover), [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md#beelink-gtr9-pro-cachyos-rocmzendnn-crossover) |
| NPU sidecar work | Treat the NPU as a possible low-overhead sidecar, not as a replacement for the main iGPU LLM path. | A ciru-ai GMKtec EVO-X2 NixOS artifact kept IOMMU enabled and measured only +3.29% main 64k iGPU workload latency with concurrent NPU load, versus +68.96% with a comparable iGPU auxiliary load. The same package reports FastFlowLM-NPU LFM2.5 1.2B at 32k around 1646 prompt tok/s, 38.18 decode tok/s, and about 2.09GiB RSS. | [`COMMUNITY_RESULTS.md#gmktec-evo-x2-nixos--npu--rocmfp4-evidence-package`](COMMUNITY_RESULTS.md#gmktec-evo-x2-nixos--npu--rocmfp4-evidence-package), [`data/community_ciru_evox2_metrics.csv`](data/community_ciru_evox2_metrics.csv) |
| vLLM-style serving experiments | Start with isolated ROCm containers; for ROCm 7.14 plus PyTorch before 2.14, A/B `TORCH_BLAS_PREFER_HIPBLASLT=1` at batch 8+ | The local Qwen3-0.6B FP16 A/B measured about 39-42% more aggregate throughput at concurrency 8/9/16. This validates the setting and container path, but no practical 27B/35B vLLM throughput claim exists yet. | [`processed A/B`](data/rocm_714_hipblaslt_ab.csv), [`ROCM_VLLM_BUGWATCH.md`](ROCM_VLLM_BUGWATCH.md) |
| Sustained inference on a Corsair/Sixunited AXB35 system | Verify the expected EC/fan module and dependent services after every kernel update before applying a clock cap. | A strict three-system campaign found a useful 2400 MHz fleet tradeoff, but historical journals also showed missing `ec_su_axb35` modules and failed fan services after updates. The root cause remains unresolved and the cap is not universal. | [`THERMAL_STABILITY.md`](THERMAL_STABILITY.md), [`data/community_thermal_sclk.csv`](data/community_thermal_sclk.csv) |

## Setup Script Details

The short version is in [Setup Script](#setup-script). This section keeps the full scope, version pinning, the unattended `curl | bash` route and how to undo the changes.

**Scope before running:** this automatic route is for 128GB-class systems with
at least 120GiB visible RAM on Ubuntu 24.04. It is not a general 64GB/96GB
installer, and it stops above about 136GiB visible RAM: 192GB-class systems
(for example Ryzen AI Max+ PRO 495) are not qualified, so do not reuse the 128GB
values there. The check reads OS-visible RAM only, so a 192GB system with a
large BIOS UMA reserve can still pass it; confirm your installed memory first.
Ubuntu 26.04 is **not qualified** by this guide; the script stops on any OS
other than Ubuntu 24.04 unless you deliberately pass
`STRIX_HALO_ALLOW_UNQUALIFIED_OS=1` to it (for example
`STRIX_HALO_ALLOW_UNQUALIFIED_OS=1 bash setup.sh`). Configuration
handling has offline fixture coverage; the revised script's fresh-install and
upgrade paths still need hardware qualification. Review the script and existing
configuration first: a later conflict can stop a partially completed run; this
is not a transactional installer with a complete automatic rollback.

If `/etc/default/grub.d/` contains any `*.cfg` files, the script stops before
changing the system and asks for manual review. These files can override the
boot settings it writes. This conservative check also stops for harmless
fragments; keep them and use the [manual boot-settings reference](#step-32-configure-grub-boot-parameters).

**Existing-user result, September 19:** [the scoped qualification](RUNTIME_QUALIFICATION_2026-09-19.md)
passed text, separate-model image, executed tools and pinned WebUI on the
existing Ollama 0.32.15 service after restart. The fresh-install
reboot result is historical evidence for 0.31.2. The [November 16 isolated 0.40.16 qualification](data/raw/2026-11-16/ollama-upgrade-qualification/) has a failed boot check. These tests
are not a new clean-install or full-host-reboot qualification.

Fresh installations request **Ollama 0.40.16**. Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested. The boot check failed because the host had three identical `amdgpu.cwsr_enable=0` arguments; no boot configuration was changed. [Raw evidence](data/raw/2026-11-16/ollama-upgrade-qualification/).
An existing installation is retained, with its version reported; it is not
automatically downgraded. Set `OLLAMA_VERSION` explicitly to test another
release. This pins only the requested runtime: model tags, Mesa and other
packages can change, so record the actual stack and complete the reboot/GPU
checks before comparing with a measured profile. See
[Ollama version selection](https://docs.ollama.com/linux#installing-specific-versions).

**Before you change anything:** the [complete start route](LOCAL_CHAT_START.md)
walks through the prerequisites, disk checks, the expected output of each step
and help when something fails. The script edits GRUB, adds the kisak Mesa PPA
and runs a full `apt upgrade -y`; the [manual undo table](#undo-the-setup-script)
is untested on hardware. Ollama has no password, so keep its API on loopback.
Published advisories include the historical 0.31.2 pin; read the
[security status](SECURITY.md#security-status-of-pinned-components). If you
already have a working setup, back it up and test the restore before running
the script.

Both the `git clone` route in [Setup Script](#setup-script) and the `curl | bash` route below run the
unpinned `main` branch, which has not been fresh-install qualified on hardware.
For a reproducible run, review the script and pin it to a tag or commit you have
reviewed (`git checkout <tag-or-commit>` before `bash setup.sh`, or replace
`main` in the raw URL with that commit). No tag is currently marked as
fresh-install qualified for the revised script.

Inspect the script first with `less setup.sh` before running it: it edits GRUB boot parameters, adds the kisak Mesa PPA, and runs a full `apt upgrade`.

For unattended copy/paste installs, the same script can also be run as:

```bash
curl -fsSL https://raw.githubusercontent.com/hogeheer499-commits/strix-halo-guide/main/setup.sh | bash
```

This also adds the kisak Mesa PPA and runs a full `apt upgrade -y`, and it
fetches unpinned `main` (see the pinning note above). Install the tools from the
`apt install` line in [Setup Script](#setup-script) first; if a required tool is
missing, the script stops before it changes anything.

This installs the Linux-side Vulkan/RADV + Ollama path, configures Ollama for Vulkan, pulls a model, and prepares a verification benchmark. If the script changes boot parameters, reboot first and then run `bash ~/bench-ollama.sh`.

### Undo the setup script

> **Untested on hardware:** these manual reversal steps have not been run on the
> test system. Review each one against your own configuration first, and only
> undo what the script actually changed on your machine.

| Change made by `setup.sh` | Manual reversal |
|---|---|
| Added `amdgpu.gttsize=131072 ttm.pages_limit=31457280 amdgpu.cwsr_enable=0` to `GRUB_CMDLINE_LINUX_DEFAULT` | `sudoedit /etc/default/grub`, remove only those parameters, run `sudo update-grub`, reboot and check `/proc/cmdline` |
| Installed `/etc/systemd/system/ollama.service.d/60-strix-halo-guide.conf` | `sudo rm /etc/systemd/system/ollama.service.d/60-strix-halo-guide.conf`, then `sudo systemctl daemon-reload` and `sudo systemctl restart ollama` |
| Added `ppa:kisak/kisak-mesa` and ran `apt upgrade -y` | `sudo apt install ppa-purge && sudo ppa-purge ppa:kisak/kisak-mesa` (downgrades the PPA packages to Ubuntu's versions); other packages upgraded by `apt upgrade` are not reverted |
| Added your user to `render` and/or `video` | Only if the script added them: `sudo gpasswd -d "$USER" render` / `video`, then log out and back in |
| Wrote `~/bench-ollama.sh` | `rm ~/bench-ollama.sh` |
| Pulled `qwen3.6:35b-a3b` | `ollama rm qwen3.6:35b-a3b` |
| Installed Ollama (fresh installs only) and `vulkan-tools` if missing | Follow [Ollama's Linux uninstall steps](https://docs.ollama.com/linux#uninstall); `sudo apt remove vulkan-tools` |
| With `POWER_POLICY=tuned` only: installed/enabled `tuned` | `sudo systemctl disable --now tuned`, then restore your previous power manager |

## Phase 1: BIOS Configuration

Do this BEFORE installing the OS.

### Step 1.1: Set UMA Frame Buffer Size

Navigate to `Integrated Graphics` then `UMA Frame Buffer Size` and set it to **512MB** if your BIOS exposes that option. If your vendor BIOS only exposes **2GB** as the minimum, leave it at 2GB; do not flash or fight the BIOS only to chase 512MB.

> **Why?** On the primary Beelink 128GB system, the default BIOS setting reserved ~97GB for GPU VRAM and left only ~31GB visible to the OS. Setting UMA to 512MB lets Linux see almost all system RAM. Some vendor BIOSes use 2GB as the lowest fixed reserve; that is fine if Linux still sees the large system-memory pool. Vulkan/RADV uses GTT system memory, so the fixed UMA reserve is not the total memory available to the iGPU path. The practical check is `free -h`: a 128GB box should show roughly 124-126GiB usable, not ~31GiB.

### Step 1.2: Choose the IOMMU policy

For a normal system, leave IOMMU **Enabled** or at the firmware default. This preserves NPU access, RDMA/VFIO/passthrough support, and mobile suspend behavior.

Use `amd_iommu=off` only as an optional profile for an always-on desktop benchmark box where the NPU and suspend do not matter. [lhl's memory-bandwidth testing](https://github.com/lhl/strix-halo-testing) measured about 6% faster memory reads with IOMMU off (234 vs 221 GB/s), and this guide's primary Beelink headline runs used that profile. It is a reproducibility choice, not a universal requirement: a GMKtec EVO-X2 community Vulkan/RADV run with translated IOMMU mode reproduced the guide within about 2%.

> **Laptop/tablet and NPU warning:** a reproduced ROG Flow Z13 case found that `amd_iommu=off` prevented s0i3 hardware sleep, leaving 0% s0ix residency, spinning fans, heat, and battery drain. The Linux `amdxdna` driver also now refuses to run without IOMMU because the NPU firmware requires it. See [kyuz0 issue #104](https://github.com/kyuz0/amd-strix-halo-toolboxes/issues/104) and [Linux commit `a8878e19`](https://github.com/torvalds/linux/commit/a8878e19d2f5205ad1f170fc230c2cc25a3b9390).

---

## Phase 2: Ubuntu 24.04 Installation

### Step 2.1: Install Ubuntu 24.04 LTS

Install Ubuntu 24.04 LTS Desktop with default settings. After installation, install the tools the later steps use (`vulkaninfo` comes from `vulkan-tools`; the Ollama archive needs `zstd`):

```bash
sudo apt update &&
sudo apt install -y git curl python3 zstd software-properties-common vulkan-tools &&
sudo apt upgrade -y
```

Then run `uname -r`. On a 6.8 kernel, install `linux-generic-hwe-24.04` and reboot; see [Kernel Version](#step-31-kernel-version).

### Step 2.2: Use X11 Only If Needed

If a specific Ubuntu 24.04 remote-desktop, screen-sharing or monitoring tool needs X11, edit GDM's daemon section. Headless inference does not require this desktop change.

```bash
sudoedit /etc/gdm3/custom.conf
```

Under `[daemon]`, uncomment or set `WaylandEnable=false`. If `[daemon]` is missing,
create that section and place the key immediately beneath it. Keep other sections
and settings intact; do not append the key under `[debug]`. Repeated edits should
leave one active key in `[daemon]`. Reboot deliberately after saving your work.

> **Ubuntu 26.04 LTS** (released April 2026) ships with Linux 7.0, Mesa 26.0, and native `apt install rocm`. However, 26.04 is **Wayland-only** (X11 switch above does not work) and it is **not qualified by this guide**; community 26.04 reports stay separate from first-party results. On 24.04, use the stock Ubuntu HWE kernel (`linux-hwe-7.0` has been in noble-updates since 2026-05-28; the September 19 acceptance ran `7.0.0-31`) and Mesa RADV from the [kisak PPA](https://launchpad.net/~kisak/+archive/ubuntu/kisak-mesa). Mainline kernel PPA builds are unsupported and receive no security updates, so this guide no longer recommends them. AMD's [RDNA3.5 system notes](https://rocm.docs.amd.com/en/latest/how-to/system-optimization/rdna3-5.html) list Ubuntu 24.04 HWE `6.17.0-19.19~24.04.2` or later as the minimum. As of 2026-09-25, the point releases Ubuntu 24.04.5 (2026-09-10) and 26.04.1 (2026-08-27) exist; neither has been measured here. **Upgrading is not needed for LLM performance.** This guide stays on 24.04 LTS.

---

## Phase 3: Kernel Configuration

### Step 3.1: Kernel Version

For a new installation, use the [supported Ubuntu HWE track](https://ubuntu.com/kernel/lifecycle). Ubuntu 24.04 Server defaults to GA 6.8; `linux-generic-hwe-24.04` selects the HWE track. Install it and reboot if you are still on GA 6.8. A version number above 6.8 alone does not establish a supported or tested setup.

> **Measured setup:** historical headline runs used kernel 6.19.4; the September 19 existing-user acceptance used 7.0.0-31. This is not a request to upgrade a working kernel.
> - Older kernels may have gfx1151 stability or ROCm issues.
> - The dated b8460/kernel 6.19.4 ROCm route used the documented `11.5.1`
>   override because that stack otherwise reported the iGPU incorrectly.
> - Current ROCm images that already detect native `gfx1151` should run
>   without a global HSA architecture override.
> - Treat kernel guidance here as this guide's tested state, not a universal support matrix.

Check your kernel:

```bash
uname -r
```

### Step 3.2: Configure GRUB Boot Parameters

The following is the recorded **128GB Beelink memory profile**, with a small UMA
reserve. It is not a preset for 96GB systems. No automatic smaller-RAM profile is
qualified here; retain distribution defaults and investigate actual runtime
allocation failures before choosing host-specific limits.

Use `sudoedit /etc/default/grub` and preserve unrelated parameters in
`GRUB_CMDLINE_LINUX_DEFAULT`. For the selected 128GB profile, its relevant
parameters are:

```text
amdgpu.gttsize=131072 ttm.pages_limit=31457280 amdgpu.cwsr_enable=0
```

| Parameter | Recorded scope |
|-----------|----------------|
| `amdgpu.gttsize=131072` | 128 GiB GTT limit; not preallocated VRAM or proof that a 128 GiB model fits |
| `ttm.pages_limit=31457280` | 120 GiB limit with 4 KiB pages; OS, context and runtime still need headroom |
| `amdgpu.cwsr_enable=0` | Recorded setting: disables compute wave save/restore (CWSR), the mechanism for mid-wave compute preemption; the known gfx1151 workaround for MES firmware hangs in [ROCm/ROCm#5590](https://github.com/ROCm/ROCm/issues/5590). Qualify against the selected kernel/workload |
| `amd_iommu=off` | Optional historical desktop profile; disables NPU access and can break deep suspend |

> **`gttsize` deprecation (checked 2026-09-25):** upstream kernel master
> (7.3-rc4) logs that configuring `gttsize` via the module parameter is
> deprecated in favour of `ttm.pages_limit`. Because this profile's GTT size
> (128 GiB) differs from its TTM limit (120 GiB), that code also logs an
> "unusual" GTT/TTM mismatch warning. AMD's RDNA3.5 notes raise only the TTM
> limit (`amd-ttm --set`). The recorded profile is unchanged until a reversible
> reboot A/B (TTM-only vs this profile; `cwsr_enable` on vs off) is measured.

Leave IOMMU at its normal default for the buyer route. Preserve existing
configuration and resolve conflicting parameter values before running:

```bash
sudo update-grub
```

Reboot deliberately, then compare `/proc/cmdline` and the live module parameters
with the chosen profile. A second setup run before reboot still has pending
boot changes. Kernel versions can change parameter support and effective limits.

### Step 3.3: Review Existing AMD GPU Modprobe Configuration

Use one reviewed source for each module option. Earlier guide revisions wrote
`/etc/modprobe.d/amdgpu_llm_optimized.conf` with `gttsize=122800`, conflicting
with the GRUB value above. The script now stops for manual migration if that
legacy file exists and does not create a competing modprobe profile.

Inspect all relevant `modprobe.d` files, preserve administrator options, and
resolve duplicate/conflicting values deliberately. If you change module options
embedded in initramfs, run `sudo update-initramfs -u -k all` and require success
before rebooting. Do not infer live state from the presence of a file.

### Step 3.4: Verify GPU Access

Use the distribution's device rules. Do not create world-writable (`0666`) KFD or DRM rules. Older revisions of this guide created `/etc/udev/rules.d/99-amd-kfd.rules`; review and back up that file, remove only the obsolete guide rules, and reload rules/reboot before checking permissions. Preserve any unrelated administrator rules. The script stops for manual review when that legacy file exists.

On the Ubuntu route, add your interactive user to both GPU groups, then log out and back in:

```bash
sudo usermod -aG render,video "$USER"
```

Inspect the actual device owners, modes and service identity:

```bash
id
ls -l /dev/dri/renderD* /dev/kfd
systemctl show ollama -p User -p Group -p SupplementaryGroups
```

Vulkan needs access to its render node; ROCm also needs KFD access. A missing KFD node does not by itself disqualify Vulkan. If Ollama runs as the `ollama` user, check `id ollama` separately: your login's groups do not grant the service access. Add only the group that owns the required device to the actual service account, then restart the service and verify GPU offload. Distribution rules and service restrictions vary; these checks are not a hardware qualification.

---

## Phase 4: Performance Tuning

### Step 4.1: Install and Configure tuned

Choose and record one power policy per route/campaign. The script preserves the
existing policy by default; `POWER_POLICY=tuned bash setup.sh` selects the older
`accelerator-performance` reproduction profile and stops if a conflicting daemon
is active. The commands below are for deliberately selecting that profile, not a
universal benchmark prerequisite. Controlled desktop-performance/DPM-auto runs
are also retained in [Reproducibility](REPRODUCIBILITY.md).

```bash
sudo apt install tuned -y
sudo systemctl disable --now power-profiles-daemon
sudo systemctl enable --now tuned
sudo tuned-adm profile accelerator-performance
```

Verify:

```bash
tuned-adm active
# Expected: Current active profile: accelerator-performance
systemctl is-active power-profiles-daemon
# Expected: inactive
```

> Power-policy effects depend on the workload and stack. The historical combined driver/policy observations do not isolate a universal tuned percentage. The 221/234 GB/s external comparison concerns the IOMMU experiment, not a matched tuned-only test.

> Avoid competing power-policy managers. For a tuned reproduction, verify tuned is active and power-profiles-daemon inactive. For a different recorded policy, verify that policy instead; do not alter it merely to pass an older checklist.

### Step 4.2: Upgrade Mesa Vulkan Drivers

The default Mesa on Ubuntu 24.04 is significantly slower. Upgrade to Mesa 26.0.2 or newer from the kisak-mesa PPA. Exact driver metadata is recorded per run in the CSV and raw evidence when available.

```bash
sudo add-apt-repository ppa:kisak/kisak-mesa
sudo apt update
sudo apt upgrade -y
```

Verify:

```bash
vulkaninfo --summary 2>&1 | grep driverInfo
# Expected: Mesa 26.0.2+ RADV from kisak-mesa PPA.
```

> **Impact:** Mesa 25.2.8 to 26.0.1 gave **+9% prompt eval** (87 to 96 t/s). Mesa 26.0.1 to 26.0.2 gave an additional small improvement.

> **Note:** Investigate DKMS failures before treating an upgrade as complete; see [Troubleshooting](#troubleshooting).

### Step 4.3: Verify GPU Clock

Record clocks under the actual workload. A 2900 MHz target belongs to the older high-DPM desktop profile, not every model, OEM or idle state:

```bash
cat /sys/class/drm/card*/device/pp_dpm_sclk
# Asterisk identifies the currently selected state; compare with the recorded profile.
```

> A historical stack was observed stuck at 900 MHz. Low clocks can also reflect idle/light load, thermal or power policy; inspect utilization and the selected profile before diagnosing a fault.

### Step 4.4: Linux Firmware

```bash
dpkg-query -W 'linux-firmware*'
```

> **Firmware compatibility:** `linux-firmware-20251125` is an upstream firmware tag with a documented Strix Halo ROCm failure history in Fedora (`rpm`) packaging, where that update has since been recalled ([toolbox source](https://github.com/kyuz0/amd-strix-halo-toolboxes)). Ubuntu version strings (for example `20240318.git3b128b60-...`) never contain that tag, so on Ubuntu you cannot identify the affected state by that name. If symptoms began after a firmware update, inspect the exact package versions and your distribution's available versions. The guide's historical working Ubuntu package is recorded in [Reproducibility](REPRODUCIBILITY.md); it is not a universal firmware guarantee.
>
> **Ubuntu 24.04 package split (checked 2026-09-25):** since 2026-09-03, `linux-firmware` in noble-updates is a metapackage. The AMD GPU blobs ship in the separate `linux-firmware-amd-graphics` package. Checking, restoring or holding only `linux-firmware` no longer controls the amdgpu firmware; check, hold or restore `linux-firmware-amd-graphics` instead. Downgrading the metapackage to an older monolithic `0ubuntu2.x` package reshuffles the split packages; review what apt proposes before confirming.
>
> ```bash
> dpkg-query -W 'linux-firmware*'
> apt-cache policy linux-firmware-amd-graphics linux-firmware
> ```
> Select an unaffected package available for your distribution, install that exact version using its package manager, then reboot and repeat the GPU/model checks. A version from another distribution is not a safe substitute. No known-good `linux-firmware-amd-graphics` version has been qualified by the guide. `apt-mark hold` only prevents package changes: it does **not** downgrade firmware. If you temporarily hold a restored working package (on Ubuntu 24.04: `linux-firmware-amd-graphics`, not only the metapackage), record the reason and revisit the hold when a suitable update is verified.

---

## Phase 5: Ollama Setup (Vulkan)

Ollama is the easiest way to run LLMs on Strix Halo. With the right configuration, it works great.

### Step 5.1: Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=0.40.16 sh
```

### Step 5.2: Configure Ollama for Vulkan

Ollama 0.40.16 is the default for new installations. It was checked in
isolation on an existing host on 2026-11-16; a fresh install, a full reboot,
normal service upgrade and browser integration are not yet tested on it
([test scope](LOCAL_CHAT_START.md#version-and-security-status)).
The script retains existing runtimes; verify their actual running version
separately. Qwen3.8 is an explicit model opt-in; its historical 0.32.13
measurements do not qualify that model on the new pin.

> **Historical update (April 2026):** The measured Ollama 0.20.4/kernel
> 6.19.x ROCm route used `HSA_OVERRIDE_GFX_VERSION=11.5.1`
> ([ollama/ollama#14855](https://github.com/ollama/ollama/issues/14855)).
> That row measured 42.4 t/s versus 46.6 t/s on Vulkan for Qwen3.5-35B.
> Current native-`gfx1151` ROCm builds should be tested without a global HSA
> override; Vulkan remains the easier measured beginner path.

```bash
sudo systemctl edit ollama
```

Preserve existing settings and add the following between the comment lines. Check for existing assignments first; resolve conflicting values deliberately. The automated script uses a separate `60-strix-halo-guide.conf` and refuses conflicts instead of replacing your `override.conf`.

```ini
[Service]
Environment="OLLAMA_VULKAN=1"
Environment="OLLAMA_IGPU_ENABLE=1"
Environment="HIP_VISIBLE_DEVICES=-1"
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_CONTEXT_LENGTH=8192"
Environment="AMD_VULKAN_ICD=RADV"
Environment="VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json"
Environment="OLLAMA_NUM_PARALLEL=1"
```

Reload and inspect the effective environment before restarting. Later drop-ins can override values; `EnvironmentFile` and `UnsetEnvironment` can change the final environment too. Review those manually if present. Do not paste service environment output publicly: it can contain credentials.

```bash
sudo systemctl daemon-reload
systemctl show ollama -p Environment -p EnvironmentFiles -p UnsetEnvironment
sudo systemctl restart ollama
```

| Variable | Purpose |
|----------|---------|
| `OLLAMA_VULKAN=1` | Select the measured Vulkan route; backend performance depends on workload |
| `OLLAMA_IGPU_ENABLE=1` | Let current Ollama builds use the Strix Halo integrated GPU instead of dropping it during GPU discovery |
| `HIP_VISIBLE_DEVICES=-1` | Disable HIP device enumeration (avoids ROCm fallback) |
| `OLLAMA_FLASH_ATTENTION=1` | Enable flash attention on the selected runtime; verify workload behavior |
| `OLLAMA_CONTEXT_LENGTH=8192` | Limit context to prevent OOM (increase if needed) |
| `AMD_VULKAN_ICD=RADV` | Force RADV driver (faster than AMDVLK for general use) |
| `VK_ICD_FILENAMES=...` | Explicitly point to RADV ICD file |
| `OLLAMA_NUM_PARALLEL=1` | Single request at a time (maximizes single-request speed) |

### Step 5.3: Pull Models

```bash
# Control MoE model (~22.6GB of blobs on 2026-10-14; tags move): measured for speed, not ranked for general or coding quality (see docs/models.md)
# The historical ~60 t/s 0.31.2 row used manifest 07d35212591f. The current tag has
# draft_num_predict 2 (MTP); a 2026-09-26 matched check stayed in that performance class.
# Record ollama list and ollama show --parameters before comparing results.
ollama pull qwen3.6:35b-a3b

# Current official dense multimodal model, measured route in this guide (~18GB)
# Needs Ollama 0.32.12 or later; the 0.40.16 pin is newer.
# Measured on 0.32.13. Qwen3.8 on 0.40.16 is untested here.
# The plain tag carries draft_num_predict 4, so it gives the MTP build (registry check 2026-09-30).
# The artifact is identified by its model blob (f5f1dd8920d4) next to the manifest ID; to reproduce
# the measurement exactly, pin qwen3.8:27b-mtp-q4_K_M (MTP) or qwen3.8:27b-q4_K_M (no draft).
ollama pull qwen3.8:27b

# Higher quality MoE, Q8_0 quantization (~32GB)
ollama pull qwen3-coder:30b-a3b-q8_0

# Google's MoE model, strong reasoning (~16GB)
ollama pull gemma4:26b-a4b

# Large coding MoE (80B total, 3B active) for complex tasks (~51GB)
ollama pull qwen3-coder-next
```

### Step 5.4: Test

```bash
ollama run qwen3.6:35b-a3b
```

Verify a useful text response and inspect `ollama ps` plus runtime logs for GPU offload. Speed alone does not establish correct setup; match the exact model/runtime/profile before comparing rates.

---

## Phase 6: Benchmarking

### Step 6.1: Text API Smoke Check

From a local checkout of this guide:

```bash
bash scripts/ollama_smoke.sh
bash scripts/ollama_smoke.sh qwen3-coder-next 'Explain backpropagation in simple terms.'
```

The setup script also installs the same helper as `~/bench-ollama.sh`. It serializes
quoted/multiline prompts, bounds HTTP duration, requests up to 128 output tokens,
and rejects HTTP errors, empty/incomplete responses and invalid timing counters.
Natural completion can be shorter. This is a smoke check, not a controlled
throughput comparison: inspect `ollama ps` and runtime logs to verify actual GPU
offload, then use the [reproducibility protocol](REPRODUCIBILITY.md).

### Step 6.2: Longer Prompt Smoke Check

```bash
bash scripts/ollama_smoke.sh qwen3.6:35b-a3b \
  'Review a Python web application architecture covering sessions, database access, caching, background jobs and error handling. Explain the tradeoffs with concrete examples.'
```

Record the actual input/output token counts, cache policy, warmup and repetitions
before comparing rates. A longer instruction is not by itself a long-context test.

### Prompt Length Impact on Speed

Prompt processing speed scales with prompt length due to GPU parallelism:

| Prompt Tokens | pp (qwen3.5:35b-a3b) | pp (qwen3-coder-next) |
|---------------|----------------------|-----------------------|
| 12-14 | 121 t/s | 91 t/s |
| 21-23 | 182 t/s | 130 t/s |
| 120-122 | 457 t/s | 301 t/s |

---

## Phase 7: ROCm with llama.cpp (Containers)

For ROCm-specific workloads, batch processing, and long-context experiments, use llama.cpp with ROCm via [kyuz0 containers](https://github.com/kyuz0/amd-strix-halo-toolboxes). For short-context MoE inference, current measured results still favor Vulkan RADV.

> **Current rule:** start with no global `HSA_OVERRIDE_GFX_VERSION` and verify
> that `llama-cli --list-devices` reports `gfx1151`. A 2026-07-29 Beelink /
> Ubuntu validation found that a stale host
> `HSA_OVERRIDE_GFX_VERSION=11.0.0` was inherited by Distrobox, changed
> detection to `gfx1100`, and crashed current ROCm 7.2.4. Removing it restored
> native `gfx1151` detection and inference. The older `11.5.1` workaround is
> retained only for reproducing the dated b8460/kernel 6.19.4 rows.

### Step 7.1: Install Distrobox and Podman

```bash
sudo apt install podman distrobox -y
```

> **Note:** Ubuntu 24.04 ships both `distrobox` (1.7.0 in noble universe, checked 2026-09-25) and a `podman-toolbox` package. This guide uses Distrobox; earlier guide notes reported GPU-access problems with the default `toolbox` on Ubuntu, which has not been re-qualified. If you need a newer Distrobox than the Ubuntu package, install a pinned upstream release after reviewing it; do not pipe an unpinned script into `sudo sh`.

### Step 7.2: Create the ROCm Container

The `rocm-7.2` command below is a dated reproduction route, not a floating latest
recommendation. The upstream toolbox now documents a `rocm-10.0` stable route;
use its current instructions and pin an image digest for a new qualification
campaign. This guide has not promoted that available image to its measured default.

```bash
distrobox create llama-rocm-72 \
  --image docker.io/kyuz0/amd-strix-halo-toolboxes:rocm-7.2 \
  --additional-flags "--device /dev/dri --device /dev/kfd --group-add video --group-add render --group-add sudo --security-opt seccomp=unconfined"
```

**Container risk (checked 2026-09-30):** this image comes from a third party and is
selected by a moving tag, not a digest. The command runs it without the default
seccomp profile (`--security-opt seccomp=unconfined`) and with the `sudo` group, and
Distrobox gives the container access to your home directory. These flags come from
the toolbox's own instructions, and this guide has not tested whether the image works
without them. Record and pin an image digest, and see
[Containers and closed binaries](SECURE_LOCAL_AI.md#containers-and-closed-binaries).

### Step 7.3: Enter and Test

```bash
distrobox enter llama-rocm-72
rocm-smi  # Should show your gfx1151 GPU
```

### Step 7.4: Run llama-bench

The following is a **historical reproduction command**, not a v0.4.1 example.
The `rocm-7.2` tag alone does not pin a binary: match the archived build/digest
and inspect `llama-bench --help` before using its old `-mmp` flag. For a new
candidate, use the explicitly versioned build example instead.

```bash
export ROCBLAS_USE_HIPBLASLT=1
llama-bench -m ~/models/your-model.gguf -fa 1 -ngl 999 -mmp 0 -p 128,512 -n 128
```

**Critical flags:**

| Flag | Impact | Notes |
|------|--------|-------|
| `-fa 1` | Flash attention | Recorded profile; validate model/build support |
| `-mmp 0` (--no-mmap) | Disable mmap | Recorded route; compare load/memory behavior for the selected stack |
| `ROCBLAS_USE_HIPBLASLT=1` | Historical environment setting | Effect depends on the runtime path; no universal improvement established |
| `-ngl 999` | Full GPU offload | Use all available VRAM |

> The kyuz0 pre-built binary includes the critical compiler flag `--amdgpu-unroll-threshold-local=600` which works around the [LLVM compiler regression](https://github.com/llvm/llvm-project/issues/147700) in ROCm 7+. Self-compiled binaries without this flag may be significantly slower.

### Step 7.5: Self-Compiling llama.cpp for ROCm

Pinned v0.4.1 ROCm/HIP route: **scoped Coder/Gemma controls passed**, not all-model correctness. See [the exact test limits](RUNTIME_QUALIFICATION_2026-09-19.md). Use a
separate checkout/build; retain the known control. See the
[HIP correctness queue](ROCM_VLLM_BUGWATCH.md#next-watch-items) before promotion.

```bash
# Inside a ROCm container
git clone --branch v0.4.1 --depth 1 https://github.com/ggml-org/llama.cpp llama.cpp-v0.4.1-hip
cd llama.cpp-v0.4.1-hip

# Current HIP build
cmake -B build -S . \
  -DGGML_HIP=ON \
  -DAMDGPU_TARGETS="gfx1151" \
  -DCMAKE_HIP_FLAGS="-mllvm --amdgpu-unroll-threshold-local=600" \
  -DCMAKE_BUILD_TYPE=Release

cmake --build build -j$(nproc)
```

> **Upstream change (2026-08-30 review):** do not pass
> `GGML_HIP_ROCWMMA_FATTN`. [`llama.cpp` PR #26046](https://github.com/ggml-org/llama.cpp/pull/26046),
> merged 2026-07-24, removed the rocWMMA FlashAttention implementation; HIP
> builds now use the newer MMA kernel. The older local and external rocWMMA
> material in [`ROCM_ROCWMMA_BASELINE.md`](ROCM_ROCWMMA_BASELINE.md) is
> historical evidence only.

---

## Phase 8: vLLM Serving

[kyuz0's vLLM toolboxes](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes) enable API serving on gfx1151. Treat vLLM as a separate serving benchmark path, not as something to install into the host Python environment.

The command below preserves the May `:stable` reproduction route. Upstream now
uses `:latest` for its verified vLLM route and `:dev` for development. Those moving
tags are not immutable benchmark identities: select and record a digest, then
qualify the exact image before treating it as a new recommendation.

Local preflight status: `vllm-gfx1151` was created and smoke-tested on 2026-05-03 with the `:stable` image. See [`VLLM_BASELINE.md`](VLLM_BASELINE.md). This is setup evidence, not a throughput benchmark.

```bash
distrobox create vllm-gfx1151 \
  --home "$HOME/distrobox/vllm-gfx1151" \
  --image docker.io/kyuz0/vllm-therock-gfx1151:stable \
  --additional-flags "--device /dev/kfd --device /dev/dri --group-add video --group-add render --security-opt seccomp=unconfined"

distrobox enter vllm-gfx1151
rocm-smi
# Historical small-model smoke shape; this moving image is not an immutable pin.
VLLM_DISABLE_COMPILE_CACHE=1 vllm serve Qwen/Qwen3-0.6B \
  --host 127.0.0.1 --port 18001 \
  --max-model-len 2048 --max-num-seqs 1 --gpu-memory-utilization 0.20 \
  --dtype auto --attention-backend TRITON_ATTN --enforce-eager
# In another terminal: curl --fail http://127.0.0.1:18001/health
# Inspect ss -ltn: port 18001 must be loopback-only; test other-device denial.
```

The same container caveat applies (checked 2026-09-30): third-party image, moving
tag, `--security-opt seccomp=unconfined` and host integration. A separate home keeps application files apart but is not a security sandbox. Do not use the launcher's unspecified HOST default; the explicit vllm command above supplies --host. Keep the vLLM
server on loopback; the text of AMD's clustering playbooks read on 2026-09-30 binds it to
`0.0.0.0` and contains no authentication or exposure note (not exhaustively checked), see
[Clusters](SECURE_LOCAL_AI.md#clusters).

Record vLLM results separately from llama.cpp server results. At minimum, capture image tag, ROCm/TheRock build, model, quant, max context, concurrency, aggregate throughput, TTFT, p50/p95 latency, memory use, and any kernel compile/cache warmup behavior.

**Known vLLM issues on gfx1151:**

1. **Qwen3.5 block_size validation** ([issue #28](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes/issues/28)): Hybrid mamba/attention models compute `block_size=1056` which gets rejected by a hardcoded whitelist. Fix available in the issue.
2. **MIOpen encoder hang** ([issue #30](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes/issues/30)): Vision models hang during kernel search because MIOpen lacks pre-compiled solver DBs for gfx1151. Workaround: disable encoder profiling.

**Tested models on vLLM:**

| Model | Max Context |
|-------|-------------|
| Llama-3.1-8B | 128K |
| Gemma-3-12b | 128K |
| Qwen3-Coder-30B-A3B (GPTQ 4-bit) | 256K |
| gpt-oss-120b | 128K |
| Qwen3-Next-80B-A3B (GPTQ Int4) | 256K |

---

## Phase 9: Multi-Node Clustering (RDMA)

For models that exceed 128GB, you can cluster multiple Strix Halo machines using RDMA.

From [kyuz0's vLLM clustering guide](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes):

**Hardware needed:**
- 2x Strix Halo machines (e.g., Framework Desktop)
- 2x Intel E810-CQDA1 100GbE NICs
- 1x DAC cable (direct attach copper, no switch needed for 2 nodes)

**Performance:**
- ~50 Gbps bandwidth, ~5 us latency (vs ~70-100 us TCP/IP)
- TP=2 across two 128GB machines provides 256GB aggregate physical RAM, with per-node runtime/headroom constraints; it is not one universally shared allocation pool.
- This two-node RDMA/vLLM route is separate from [AMD's February 25 demonstration](https://www.amd.com/en/developer/resources/technical-articles/2026/how-to-run-a-one-trillion-parameter-llm-locally-an-amd.html): four Framework 128GB nodes, llama.cpp RPC, a 375GB Kimi K2.5 UD-Q2_K_XL artifact and 5Gbps Ethernet. That external capacity demonstration does not qualify trillion-parameter inference on the two-node recipe.

**Additional kernel parameter for clustering:**

```
pci=realloc
```

**Network configuration:**

```bash
# Set MTU to 9000 (jumbo frames)
sudo ip link set <interface> mtu 9000
```

---

## Phase 10: SSH and Remote Access

### Step 10.1: Install SSH and fail2ban

```bash
sudo apt install openssh-server fail2ban -y
```

### Step 10.2: Disable Root Login

```bash
sudo sed -i 's/^#*PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
sudo systemctl restart ssh
```

> fail2ban starts automatically and blocks IPs after repeated failed login attempts. It reduces failed-login noise; it does not replace key login and a firewall (Steps 10.3 and 10.4).

### Step 10.3: Use Key Login, Then Turn Off Passwords

On your client, create a key and install it on the box. Confirm that key login
works from a second terminal before changing anything on the server:

```bash
ssh-keygen -t ed25519
ssh-copy-id <user>@<box>
```

Only then set `PasswordAuthentication no` in `/etc/ssh/sshd_config` (see
[`sshd_config(5)`](https://man.openbsd.org/sshd_config)) and restart `ssh`, keeping
the first session open until the second login works. `fail2ban` reduces noise; key
login and a firewall do more.

Then check what sshd actually uses, not what the file says:

```bash
sudo sshd -T | grep -E "^(passwordauthentication|permitrootlogin|pubkeyauthentication)"
```

`sshd -T` prints the effective configuration. The Ubuntu 24.04 manual page for
`sshd_config(5)` says that for each keyword "the first obtained value will be used",
and that the Debian `openssh-server` package includes `/etc/ssh/sshd_config.d/*.conf`
at the start of the configuration file, so options set there override those in
`/etc/ssh/sshd_config`
([manual page](https://manpages.ubuntu.com/manpages/noble/en/man5/sshd_config.5.html),
read 2026-10-02). A drop-in with `PasswordAuthentication yes` can therefore leave
password login on although your own line says `no`. If the output shows
`passwordauthentication yes`, find the file that sets it with
`sudo grep -ri passwordauthentication /etc/ssh/sshd_config /etc/ssh/sshd_config.d/`
and change that one. The same check covers `PermitRootLogin` from Step 10.2.

### Step 10.4: Limit Who Can Reach SSH And Open WebUI

- Allow port 22 only from your LAN or a VPN, for example
  `sudo ufw allow from <lan-subnet> to any port 22 proto tcp`, and do not forward it
  on your router. ufw is disabled after installation
  ([ufw(8)](https://manpages.ubuntu.com/manpages/noble/en/man8/ufw.8.html), Ubuntu
  24.04, read 2026-10-02), so a rule does nothing until `sudo ufw enable`; allow your
  own SSH source before you enable it. Docker-published ports bypass ufw and Tailscale
  accepts tailnet traffic early; see
  [Network exposure](SECURE_LOCAL_AI.md#network-exposure).
- Check the firewall with `sudo ufw status numbered`. It lists each rule with its
  number, and a firewall reported as inactive applies no rule. ufw(8) says rule
  ordering is important and the first match wins: a narrow allow rule does not close
  port 22 while a broader allow such as `22/tcp ALLOW Anywhere` is in the list. Remove
  that rule by its number with `sudo ufw delete <number>`. With IPv6 enabled, ufw(8)
  says deleting a generic rule by number deletes only the specified rule, so look in the
  numbered list for the matching IPv6 entry (shown with `(v6)`), delete it too and run
  `sudo ufw status numbered` again to confirm that both are gone.
- Check IPv6: `ss -ltn 'sport = :22'` showing `[::]:22` means a global address may
  be reachable. Whether your router blocks inbound IPv6 is router-specific, so test
  from outside your network.
- Reach Open WebUI remotely through a tunnel instead of an open port:
  `ssh -N -L 127.0.0.1:3000:127.0.0.1:3000 <user>@<box>`, then open `http://127.0.0.1:3000` on
  your client. This matches the candidate's explicit `HOST=127.0.0.1` and `PORT=3000`;
  verify the actual listener before relying on the tunnel.

These steps and checks are standard OpenSSH and ufw practice and are **not tested
here** on this guide's own system. The statements about `sshd_config` and ufw come
from the Ubuntu 24.04 manual pages (read 2026-10-02).

---

## Vulkan Driver Comparison

We tested both Vulkan drivers via llama-bench. Results depend heavily on the llama.cpp build version:

**With kyuz0 containers (b8298):**

| Driver | Model | pp512 | tg128 |
|--------|-------|-------|-------|
| **RADV** | Qwen3.5-35B-A3B | **859** | 52.15 |
| AMDVLK | Qwen3.5-35B-A3B | 576 | **55.54** |
| **RADV** | Llama 2 7B | **1377** | 48.12 |
| AMDVLK | Llama 2 7B | 327 | 48.02 |

**With newer tested llama.cpp (b8460) -- AMDVLK advantage is gone:**

| Driver | Model | pp512 | tg128 |
|--------|-------|-------|-------|
| **RADV** | Qwen3.5-35B-A3B | **1080** | **64.85** |
| AMDVLK | Qwen3.5-35B-A3B | 663 | 64.10 |

> AMDVLK is [discontinued](https://github.com/GPUOpen-Drivers/AMDVLK/discussions/416). **Uninstall it** -- even inactive, its ICD file silently hijacks Vulkan and halves your pp speed. See [AMDVLK warning above](#things-that-dont-work-dont-waste-your-time).

> **Our recommendation:** Use **RADV**. AMDVLK is [discontinued](https://github.com/GPUOpen-Drivers/AMDVLK/discussions/416) (last release April 2025). In the recorded newer Vulkan driver comparison, RADV won both pp and tg. AMDVLK's reported 2 GiB buffer limit is a possible contributor to the 3-4X slower pp on the dense-model pair, not an isolated causal result. The measured beginner route uses RADV.

**Optimal ubatch sizes per driver** (from lhl's testing):
- AMDVLK: `-ub 512`
- RADV: `-ub 1024`
- ROCm HIP: `-ub 2048`

---

## Key Findings and Corrections

> These findings correct several common recommendations found in other Strix Halo guides.

### Things That DON'T Work (Don't Waste Your Time)

| Issue | Common Advice | Reality | What Happens If You Try |
|-------|---------------|---------|------------------------|
| Ollama HIP/ROCm | "Always add an HSA architecture override" | The dated Ollama 0.20.4/kernel 6.19 route needed `11.5.1`; current native-`gfx1151` builds should start without a global override | Verify the detected architecture and keep Vulkan as the easier measured beginner path |
| `iommu=pt` for speed alone | "Use pass-through only for more speed" | No benefit over default in lhl's memory-read test | Still useful when IOMMU-dependent NPU, suspend, RDMA, VFIO, or passthrough behavior matters |
| AMDVLK for all workloads | "AMDVLK is fastest" | [Project discontinued](https://github.com/GPUOpen-Drivers/AMDVLK/discussions/416) (last release April 2025). RADV beats AMDVLK on both pp (+63%) and tg. **Worse: even if you don't use AMDVLK, its ICD file (`/etc/vulkan/icd.d/amd_icd64.json`) silently hijacks Vulkan and halves your pp speed.** You won't see an error -- just mysteriously slow prompt processing | **Uninstall it completely:** `sudo dpkg -r amdvlk && sudo rm -f /etc/vulkan/icd.d/amd_icd64.json`. Verify with llama-bench: RADV shows `(RADV STRIX_HALO)` with `shared memory: 65536`. AMDVLK shows `(AMD open-source driver)` with `shared memory: 32768` |
| rocWMMA on upstream llama.cpp | "Enable for 2x speed" | [73% regression](https://github.com/ggml-org/llama.cpp/issues/19984) on ROCm 7.2 | Massively slower prompt processing |
| BIOS VRAM increase for speed | "More GPU VRAM = faster" | Zero speed difference, but a very large fixed UMA reserve can cripple OS-visible RAM and GTT capacity. Use 512MB if available; 2GB is fine when that is the vendor minimum. | If Linux only sees ~31GB on a 128GB box, large models will not load |
| ROCm 7.0 RC | "Use ROCm 7 RC" | Segfaults on kernel 6.18.14+ | `HSA_STATUS_ERROR` crash |
| Reusing old HSA overrides on a current ROCm image | "Keep the workaround forever" | A stale host `11.0.0` override was inherited by Distrobox and changed native `gfx1151` to `gfx1100` | Current ROCm 7.2.4 crashed in `libamdhip64`; unsetting the obsolete override restored inference |
| linux-firmware-20251125 (upstream tag; Fedora packaging) | Auto-update | Breaks ROCm on Strix Halo | Instability, crashes; on Ubuntu 24.04 check `linux-firmware-amd-graphics` ([Step 4.4](#step-44-linux-firmware)) |
| PyTorch / HuggingFace Transformers | "Any model/runtime combination will be fast" | A [reported 70B decode workload](https://github.com/pytorch/pytorch/issues/171687) spent 92-95% of decode time in hipMemcpy and reported ~1.5 t/s versus 4.8 t/s for its llama.cpp comparison | Workload-specific transfer bottleneck, not a verdict on all PyTorch UMA support. The guide separately documents scoped Unsloth and vLLM successes; qualify the exact workload |

### Things That DO Work

| Optimization | Impact | How |
|-------------|--------|-----|
| Mesa 25.2.8 to 26.0.2 | **+9-10% pp** | `sudo add-apt-repository ppa:kisak/kisak-mesa` |
| Flash Attention | **+13% pp** | `-fa 1` or `OLLAMA_FLASH_ATTENTION=1` |
| Load policy | Historical **+22% pp128** on the recorded stack | Not a universal optimum. Old builds used `-mmp 0`; v0.4.1 uses `--load-mode`. Compare load time, memory and correctness on the exact build |
| hipBLASLt | **+8% tg** | `ROCBLAS_USE_HIPBLASLT=1` (ROCm only) |
| tuned accelerator-performance | Historical reproduction profile; no isolated universal gain established | Optional; preserve or record the selected power policy and avoid competing managers |
| RADV over AMDVLK | **+63% pp, +1.2% tg** | Uninstall AMDVLK entirely (see above). `AMD_VULKAN_ICD=RADV` works too but is easy to forget |
| `OLLAMA_IGPU_ENABLE=1` | Avoids CPU-only Ollama on current builds | Required for both the Ollama 0.31.1 local-binary comparator and the normal 0.31.2 service path on the measured Beelink system |
| `amd_iommu=off` | **About +6% memory reads in one measured desktop test** | Optional benchmark profile; do not use for NPU or mobile suspend workflows |
| BIOS UMA/VRAM reserve low enough | OS sees ~124-126GiB instead of ~31GiB on 128GB systems; GTT gets the large shared pool | No speed change from 512MB vs sane low reserves, but required to avoid losing most system RAM. Use 512MB if available; 2GB is fine when that is the vendor minimum |
| `HIP_VISIBLE_DEVICES=-1` | Fixes Ollama crash | Required for Vulkan-only mode |
| LLVM unroll workaround | Restores ROCm 7+ perf | `-mllvm --amdgpu-unroll-threshold-local=600` |
| lhl's rocWMMA-tuned | **Historical external 2X tg at 32K context** | Removed upstream path; preserve as dated evidence, not current build guidance |
| **Runtime version** | The historical b8298-to-b8460 MoE comparison improved substantially | Preserve that dated result; test newer pinned builds separately rather than promising an upgrade gain |
| No global HSA architecture override on current native-`gfx1151` builds | Avoids silently forcing the wrong target | Verify `gfx1151`; use `11.5.1` only to reproduce the dated b8460/kernel 6.19.4 route |

---

## Known Issues

### Current Upstream Compatibility Alerts

Before changing kernels, ROCm containers, Ollama deployment type, or DeepSeek environment variables, check the scoped [`ROCm and vLLM bugwatch`](ROCM_VLLM_BUGWATCH.md#current-strix-halo-compatibility-alerts). It currently tracks:

- one kernel-specific ComfyUI/FLUX load deadlock report;
- a reported ROCm `mmap` limit above 64GB on one Ubuntu 26.04 setup;
- a container-only Ollama UMA-reporting regression;
- a Windows bare-metal `llama.cpp` ROCm performance regression;
- a DeepSeek ROCm environment-variable trap where defining a variable as `0` can still enable its path; and
- an older ROCm playbook failure that AMD reports as passing with current pinned wheels.

These are troubleshooting signals, not proof that every Strix Halo system or every version is affected. Match the exact OS, kernel, backend, deployment type, and artifact before applying a workaround.

### Corsair/Sixunited Custom Fan Control After Kernel Updates (Community Evidence)

Fail-Safe's three-system Corsair AI Workstation 300 campaign found that two systems had previously booted without the out-of-tree `ec_su_axb35` module after a kernel update, causing dependent custom fan/power services to fail. That is a plausible major contributor to the earlier sustained-load event, not a proven sole root cause and not evidence that every Corsair or Strix Halo system needs a clock cap.

If you use this custom fan path, verify the module and services after kernel updates before sustained inference. The contributor's measured 2400 MHz tradeoff is scoped to the tested fleet. See [`THERMAL_STABILITY.md`](THERMAL_STABILITY.md) for commands, charts, raw evidence, limitations, and the merged upstream fan-reset source change and installed-version qualification gap.

### Historical kernel 6.19.x ROCm GPU misidentification (March 2026)

**Symptoms on that dated stack:** Without the workaround, ROCm containers
segfaulted. `ggml_cuda_init` reported `gfx1100 (0x1100)` instead of
`gfx1151`.

**Dated fix:** These variables were used for the measured b8460/kernel 6.19.4
route:

```bash
export HSA_OVERRIDE_GFX_VERSION=11.5.1
export HSA_ENABLE_SDMA=0
```

With this fix, ROCm worked on that measured setup and improved prompt
processing versus the older 6.18.14 row. It is historical reproduction
metadata, not the current default.

<a id="current-rocm-migration-check-july-2026"></a>

### ROCm migration check (July 2026)

Current ROCm builds with native Strix Halo support should report `gfx1151`.
Before debugging a current container, check the host and container:

```bash
printenv HSA_OVERRIDE_GFX_VERSION
llama-cli --list-devices
```

If an old override is set, remove it from host shell/service startup files
and retry with:

```bash
env -u HSA_OVERRIDE_GFX_VERSION llama-cli --list-devices
```

The [Kyuz0 toolbox cross-OEM validation](data/raw/2026-07-29/kyuz0-toolbox-cross-oem-validation/)
contains the exact Beelink/Ubuntu failure, kernel log, corrected repeats,
image digests, and minimal rootless Podman commands.

### Qwen3.5 ROCm Hang Bug ([ROCm #6027](https://github.com/ROCm/ROCm/issues/6027))

**Symptoms:** Qwen3.5 models (35B-A3B and 27B) hang during `load_tensors` on ROCm. CPU pegs at 99.9%.

**Historical status:** the cited report is closed. The submitted conservative one-layer attempt also hung; closure does not establish that this guide's exact model/build is now qualified.

The reported `--n-gpu-layers 1` attempt is a preserved failure, not a workaround. Match the model, artifact, runtime and logs against a known working route before retrying; do not infer success from newer availability alone.

### GPU Clock Bug

**Symptoms:** GPU stays at 900 MHz instead of 2900 MHz, causing ~8% performance loss.

**Check:**

```bash
cat /sys/class/drm/card*/device/pp_dpm_sclk
# Should show: 2: 2900Mhz *
```

For a deliberate reproduction of the older high-DPM desktop profile only, record
the existing state before a temporary change, then restore that exact state after
the test. First identify the intended GPU device; do not write through a wildcard
on a multi-GPU system.

```bash
# Read current state for the GPU you identified; change only as part of a selected profile.
cat /sys/class/drm/card*/device/power_dpm_force_performance_level
```

### GFX1151 1.5X VGPR Capacity

Newer kernels (6.18.4+) recognize gfx1151's 1.5X VGPR capacity compared to standard gfx11 chips. This enables better occupancy for compute shaders. If you're on an older kernel, you may not be getting full performance.

---

## Troubleshooting

<details>
<summary><strong>DKMS mt7925 WiFi Errors During apt install</strong></summary>

You'll see this on every `apt install`:

```
Error! Bad return status for module build on kernel: 6.18.14-061814-generic
dkms autoinstall failed for mt76-mt7925(10)
```

The original system could use its in-kernel WiFi driver despite this DKMS failure.
Do not assume that applies to your adapter/kernel, or that the displayed module
version matches the installed package. Inspect the actual state first:

```bash
dkms status
lspci -k
```

</details>

<details>
<summary><strong>Prompt Processing Slower Than Expected (llama.cpp -ub Silently Clamped)</strong></summary>

If prompt processing (pp512) is well below the guide's figures while generation looks normal, check your batch flags: `-ub` larger than `-b` is silently clamped to `min(n_batch, n_ubatch)` with no warning or error. A community GTR9 Pro report measured pp512 733.90 with `-b 256 -ub 1024` versus 945.83 with `-b 2048 -ub 512` (+28.9%), generation unchanged. Also check Mesa: stock Ubuntu 24.04 Mesa 25.2.8 versus kisak 26.1.7 measured a further +16.9% pp512 on the same benchmark, and no reboot is needed -- restarting `llama-server` picks up the new userspace RADV driver. See [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md).

</details>

<details>
<summary><strong>Ollama Runs But Is Very Slow (Silent CPU-Only Fallback)</strong></summary>

If generation works but speed is far below the numbers in this guide (for example single-digit t/s on a 30B MoE model), Ollama has likely dropped the integrated GPU and is running CPU-only. Measured 0.31.x builds can detect the Radeon 8060S and still drop the iGPU path when `OLLAMA_IGPU_ENABLE=1` is missing.

```bash
# Check whether the model is actually on GPU
ollama ps
journalctl -u ollama --no-pager | grep -iE "vulkan|igpu|gpu" | tail -20

# Use the complete service block in Step 5.2 if this matches the selected route.
```

</details>

<details>
<summary><strong>Ollama "Out of Memory" Even with Small Models</strong></summary>

Unexpected backend selection was one historical cause on the measured Ollama
stack. OOM can also reflect model size, context/KV allocation, concurrency,
available memory or a runtime defect. Inspect the exact version, selected backend
and logs before changing configuration:

```bash
# Check current Ollama environment
systemctl show ollama | grep Environment

ollama ps
free -h
journalctl -u ollama -n 50 --no-pager
```

If the logs establish that the intended Vulkan profile is missing, use the
complete `[Service]` / `Environment=` block in [Step 5.2](#step-52-configure-ollama-for-vulkan),
preserving unrelated settings and checking effective conflicts before restart.

</details>

<details>
<summary><strong>ROCm container reports gfx1100 or segfaults</strong></summary>

First check whether a legacy host override is forcing the wrong architecture:

```bash
printenv HSA_OVERRIDE_GFX_VERSION
env -u HSA_OVERRIDE_GFX_VERSION llama-cli --list-devices
```

On current native-`gfx1151` stacks, keep the override unset. A stale
`HSA_OVERRIDE_GFX_VERSION=11.0.0` caused current ROCm 7.2.4 to report
`gfx1100` and crash during model load on the measured Beelink/Distrobox
route. Only use `11.5.1` when deliberately reproducing the older
b8460/kernel 6.19.4 evidence above.

</details>

<details>
<summary><strong>Verifying GPU Memory Configuration</strong></summary>

```bash
# Check TTM pages limit
cat /sys/module/ttm/parameters/pages_limit

# Check GTT size
cat /sys/module/amdgpu/parameters/gttsize

# Check Vulkan driver
vulkaninfo --summary 2>&1 | grep -E "driverName|driverInfo"

# Check OS-visible RAM
free -h

# Check GPU memory allocation
for file in /sys/class/drm/card*/device/mem_info*; do
  echo "$file: $(cat $file)"
done
```

</details>

<details>
<summary><strong>rocm-smi Shows Wrong VRAM</strong></summary>

For APUs with unified memory, a small `mem_info_vram_total` can reflect the fixed
UMA reserve. GTT limits depend on RAM, kernel and the selected profile; ~128 GiB
is not a universal expectation or a promise that a model of that size fits.

</details>

<details>
<summary><strong>tuned Not Running After Reboot</strong></summary>

Apply this only if you selected the tuned reproduction profile. A different
recorded desktop-performance policy can deliberately leave tuned inactive.

```bash
# Check status
tuned-adm active

# If not running:
sudo systemctl disable --now power-profiles-daemon
sudo systemctl enable --now tuned
sudo tuned-adm profile accelerator-performance

# Verify it persists
tuned-adm active
systemctl is-active power-profiles-daemon
```

</details>

<details>
<summary><strong>GPU Stuck at Low Clock Speed</strong></summary>

```bash
# Check current clock
cat /sys/class/drm/card*/device/pp_dpm_sclk

# Compare under load with the selected campaign's power policy.
# Do not make a temporary high-DPM diagnostic persistent by default.
```

</details>

---

## Kernel and ROCm Compatibility

Historical compatibility snapshot from the March/May test campaign:

| Kernel | ROCm 6.4.4 | ROCm 7.2 | ROCm 7 Nightly | Vulkan (Ollama) |
|--------|------------|----------|----------------|-----------------|
| 6.17.7 | Works (with right firmware) | Unknown | Works | Works |
| 6.18.4-6.18.14 | Works (patched) | Works | Works | Works |
| **6.19.4** | **Works (HSA fix)** | **Works (HSA fix)** | **Unknown** | **Works** |

As of 2026-08-30, [ROCm Core SDK 10.0.0](https://rocm.docs.amd.com/en/latest/about/release-notes.html)
is released and lists `gfx1151` in its official supported-hardware table.
Nothing in this guide has installed or qualified ROCm 10.0; this historical
matrix and the measured ROCm 7.2/7.14 evidence remain unchanged.

**Rules for interpreting this dated matrix:**
- Kernel 6.18.4+ changed gfx1151 handling; use current ROCm builds/containers instead of old ROCm RC builds
- The measured b8460/kernel 6.19.4 route used `HSA_OVERRIDE_GFX_VERSION=11.5.1`
- The documented linux-firmware-20251125 failure (an upstream tag, reported in Fedora packaging) applies to the recorded stack; investigate exact package/runtime combinations, and on Ubuntu 24.04 the `linux-firmware-amd-graphics` package
- A later date alone does not qualify firmware; preserve known-working package metadata and retest after changes

> **Current measured recommendation:** use a current ROCm build with native
> `gfx1151` support and no global HSA architecture override. Keep the older
> variables only in commands that reproduce the dated rows. Before publishing
> benchmark numbers, also verify kernel, ROCm version, Mesa, AMDVLK removal,
> GPU clock, and `tuned` status.

---

## Power Measurement Status

Beelink wall-power efficiency is not published yet. `powercap` is empty on this system, but `amdgpu` exposes `PPT` telemetry through `power1_average` / `power1_input`. A 2026-05-16 local PPT run measured roughly 111-113 W during Qwen3-Coder/Qwen3.6 Vulkan workloads, but this is GPU/APU telemetry, not wall power.

Community wall-power data does exist from Corsair AI Workstation 300 systems. The current issue #6 cross-section measures about 150 W / 1.6 J/token for Qwen3-Coder, 148 W / 2.0 J/token for Qwen3.6, 174 W / 3.1 J/token for gpt-oss-120b, and 137 W / 3.4 J/token for Qwen3-Coder-Next during sustained generation. Use that as practical community context, not as a Beelink claim.

A separate three-system Corsair thermal/SCLK campaign reports Linux AMDGPU socket-power telemetry from 80.90 W at a 2200 MHz cap to 118.71 W at 2600 MHz, plus 119.54 W mean in bounded stock controls. Those are socket-power readings, not wall power or Beelink measurements. See [`THERMAL_STABILITY.md`](THERMAL_STABILITY.md).

See [`POWER_BASELINE.md`](POWER_BASELINE.md), [`COMMUNITY_RESULTS.md#whole-system-power`](COMMUNITY_RESULTS.md#whole-system-power), [`data/community_power.csv`](data/community_power.csv), [`data/beelink_power_telemetry.csv`](data/beelink_power_telemetry.csv), and `scripts/sample_power.py` before adding tokens-per-watt claims.

---

## Testing Checklist

After completing setup, verify each item:

- [ ] `free -h` shows most of your installed memory, not ~31GB (~124GiB on 128GB systems; lower on 96GB systems)
- [ ] `vulkaninfo --summary` shows the intended RADV driver; September 19 acceptance used Mesa 26.2.3, while historical benchmark rows retain their own driver metadata. Do not upgrade solely to match this checklist.
- [ ] Record the selected power policy and verify its active manager; tuned is required only for a tuned reproduction
- [ ] Check GPU clocks/utilization under the actual workload against that profile, not an idle universal 2900 MHz threshold
- [ ] Compare live GTT/TTM values with the selected RAM/kernel profile; 31457280 pages is the recorded 128GB-system limit, not a 96GB preset
- [ ] `ollama --version` returns without error
- [ ] A useful text task succeeds; `ollama ps` and runtime logs establish actual GPU offload independently of speed
- [ ] `systemctl show ollama | grep Environment` includes `OLLAMA_VULKAN=1` and `OLLAMA_IGPU_ENABLE=1`
- [ ] `cat /etc/default/grub | grep CMDLINE` includes the GTT/TTM parameters; `amd_iommu=off` appears only if you deliberately selected the optional desktop benchmark profile
- [ ] Record the exact kernel/runtime pair; current native gfx1151 ROCm starts without a global HSA override, while dated reproduction commands retain theirs
- [ ] Record the exact firmware package and verify the selected runtime after any change; version dates alone do not prove compatibility

---

## Community Resources

Repository availability checked 2026-11-16.

- [kyuz0/amd-strix-halo-toolboxes](https://github.com/kyuz0/amd-strix-halo-toolboxes) -- Container recipes for Strix Halo inference runtimes; pin the image digest.
- [kyuz0/amd-strix-halo-vllm-toolboxes](https://github.com/kyuz0/amd-strix-halo-vllm-toolboxes) -- vLLM serving + RDMA clustering
- [kyuz0/amd-strix-halo-gfx1151-toolboxes](https://github.com/kyuz0/amd-strix-halo-gfx1151-toolboxes) -- Meta repository with all toolboxes
- [kyuz0 Backend Benchmarks Dashboard](https://kyuz0.github.io/amd-strix-halo-toolboxes/) -- Interactive benchmark comparison
- [lhl/strix-halo-testing](https://github.com/lhl/strix-halo-testing) -- Deep performance research and rocWMMA patches
- [nabe2030/hip-vs-vulkan-evo-x2](https://github.com/nabe2030/hip-vs-vulkan-evo-x2) -- Independent HIP versus Vulkan workload-crossover benchmark on Strix Halo
- [hec-ovi/vllm-awq4-qwen](https://github.com/hec-ovi/vllm-awq4-qwen) -- Experimental Qwen3.6 AWQ/DFlash vLLM path for Strix Halo
- [strixhalo.wiki](https://strixhalo.wiki/AI/llamacpp-with-ROCm) and [llm-tracker.info](https://llm-tracker.info/AMD-Strix-Halo-(Ryzen-AI-Max+-395)-GPU-Performance) -- historical community references; their content may predate the 2026-07-24 rocWMMA removal and ROCm 7.x/10.0, so do not follow their rocWMMA advice as current guidance. Dates (checked 2026-10-02): the wiki's public mirror repository lists 2025-11-01 as the last change to its [llama.cpp performance page](https://github.com/kyuz0/strixhalo-homelab/commits/main/AI/llamacpp-performance.md) and 2026-08-26 (commit message: internal link fixes) for its [llama.cpp with ROCm page](https://github.com/kyuz0/strixhalo-homelab/commits/main/AI/llamacpp-with-ROCm.md); the ROCm page opens with a recommendation dated August 2025 and carries its own warning that the rocWMMA path should not be used with ROCm 7.0.2 and later; llm-tracker.info shows the date May 17, 2025 on the page and the same date in its sitemap, without saying that it is an update date
- [Level1Techs Forum](https://forum.level1techs.com/t/strix-halo-ryzen-ai-max-395-llm-benchmark-results/233796) -- Community benchmark results
- [Framework Community](https://community.frame.work/t/pytorch-w-flash-attention-vllm-for-strix-halo/74736) -- Framework Desktop discussions
- [ROCm Strix Halo Optimization Guide](https://rocm.docs.amd.com/en/latest/how-to/system-optimization/strixhalo.html) -- Official AMD guide

---

## Model Recommendation Guide

Use the [Strix Halo model hub](https://strixhaloguide.com/strix-halo-models/)
for a web view that separates models measured by this guide from artifacts
verified to exist but not measured here, plus dated 128GB published-size fit
tiers. The tables below remain the canonical in-repository setup guidance.

Not sure which model to run? Here's what we recommend based on use case. Recommendations reviewed 2026-08-30; wording corrected September 5. Speeds belong to different measured guide rows, not a matched quality evaluation. Advertised context is not a locally qualified context limit.

| I want to... | Model | Size | Speed | Why |
|--------------|-------|------|-------|-----|
| **Fastest 30B-class Qwen direct row** | Qwen3-30B-A3B-Instruct-2507 (IQ4_XS) | 13.9 GB | 100.0 t/s | First direct `llama-bench` row above 100 t/s; general-instruct, not coding-specific |
| **Code** (best speed) | Qwen3-Coder 30B-A3B (Q4_K_S) | 17.5 GB | 101.0 t/s | Fastest measured coding speed on official b9851 Vulkan; speed-first quant |
| **Code** (balanced quant) | Qwen3-Coder 30B-A3B (UD-Q4_K_XL) | 17.7 GB | 96-97 t/s | Coding-speed row for the balanced quant, MoE architecture; a speed measurement, not a quality ranking ([`docs/models.md`](docs/models.md)) |
| **Code** (higher-bit quant) | Qwen3-Coder 30B-A3B (Q8_0) | 32 GB | 51 t/s | Same model, higher fidelity quantization |
| **Chat** (general) | Qwen3.6 35B-A3B (Q4_K_M) | 20 GB | **63 t/s** | Measured general-chat starting point; task quality depends on the workload |
| **Chat** (no thinking) | Qwen3.6 35B-A3B (no-think) | 20 GB | 63 t/s | Same speed, direct answers |
| **Code** (80B MoE; advertised 256K ctx) | Qwen3-Next 80B-A3B | 42.90 GiB | **59 t/s** | 80B MoE, only 3B active, 256K context |
| **Coding-model experiment** | Qwen3-Coder-Next | 51 GB | 38 t/s | 80B-A3B coding MoE; no local quality ranking established |
| **Historical Google throughput; not recommended** | Gemma 4 26B-A4B IT QAT | 14.2 GB | 74.8 t/s direct; 102.7-110.0 t/s MTP server | Six sampled saved server coding answers failed; see the [saved-output review](BEST_KNOWN_PROFILES.md#historical-throughput-sampled-coding-outputs-failed). Historical speed is not useful-output qualification; direct and server measurements remain separate |
| **Analyze images** | Qwen3.8 27B (`qwen3.8:27b`) | ~18 GB | 20.4 t/s | Current official dense multimodal route, measured here with image, tools, and thinking; Ollama API with Ollama-default MTP drafting; requires Ollama 0.32.12 or later, measured on 0.32.13 |
| **Largest direct GGUF capacity tested** | DeepSeek V4 Flash 284B-A13B (UD-IQ2_XXS) | 90.9 GB | 13.3 t/s | Load and basic arithmetic passed; low-bit quality and real-task usefulness remain unqualified |
| **"Can it run?"** | Llama 4 Scout 109B | 61 GB | 18 t/s | 109B artifact on one 128GB machine; exceeds 24GB VRAM without offload |
| **Process documents** | Qwen3.6 35B-A3B (Q4_K_M) | 20 GB | 63 t/s | Fast enough for RAG pipelines |
| **Learn / experiment** | LFM2.5 8B-A1B (Q4_K_M) | ~5 GB | 169-176 t/s | Small current MoE, fastest practical-model rows measured here |
| **Throughput testing** | Qwen3-0.6B (Q8_0) | 0.8 GB | 266 t/s | Speed ceiling benchmark |

**How to install any model:**

```bash
# Via Ollama (easiest)
ollama pull qwen3.6:35b-a3b

# For llama-bench direct (need GGUF file)
# Download from huggingface.co, place in ~/models/
```

### Understanding Model Names

```
  Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf
  |     |      |   |   |        |  |
  |     |      |   |   |        |  +-- Quantization (see Glossary)
  |     |      |   |   |        +-- "Unsloth Dynamic" quant method
  |     |      |   |   +-- Fine-tuned for instructions
  |     |      |   +-- 3B Active parameters (MoE)
  |     |      +-- 30B Total parameters
  |     +-- Optimized for coding
  +-- Model family (by Alibaba)
```

---

## Cost: Local vs Cloud

### Is a Strix Halo system worth it vs paying for cloud AI?

Compare the exact task, quality requirement and actual bill. Local throughput does
not establish equivalence with a hosted model, and buying hardware does not remove
all software, power, maintenance or time costs.

**Illustrative token-fee scenario, checked September 13, 2026:** Claude Sonnet 5
standard pricing is $2 per million input tokens and $10 per million output tokens.
Ten million uncached input tokens plus one million output tokens therefore costs
$30 in base token fees. This excludes tools, cache writes/reads, batch discounts,
regional premiums and tax. It is not a claim that a local Qwen model performs the
same work at the same quality. [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing).

For your own scenario:

```text
API cost = input_tokens / 1e6 × input_tariff
         + output_tokens / 1e6 × output_tariff + cache/tools/other fees
Electricity = days × (active_W × active_hours + idle_W × idle_hours) / 1000 × price_per_kWh
Monthly ownership = purchase_cost / assumed_lifetime_months + electricity + maintenance
```

For example, **assumed**, unmeasured 120 W active for one hour/day plus 30 W idle
for 23 hours/day costs $3.65 over 30 days at $0.15/kWh. At 140 W active it is $3.74.
At Eurostat household electricity prices for the second half of 2025 (page checked
2026-09-30: about €0.2896/kWh EU average, about €0.3869/kWh Germany) the same
assumed duty cycle costs €7.04 (EU average) or €9.40 (Germany) over 30 days. A
continuous 140 W load (an assumption inside the community-reported sustained-generation
range of 137.4-173.6 W) is about 1,226 kWh per year, or about €355 (EU average) and
€474 (Germany). Tweakers measured desktop idle of 11.6 W (Framework Desktop) and
12.8 W (GMKtec EVO-X2) with CPU-load tests, not LLM inference. See
[electricity cost with EU tariffs](https://strixhaloguide.com/best-strix-halo-mini-pc/#electricity-cost-with-eu-tariffs).
These duty cycles are explicit assumptions, not inferred from token counts.
The dated $4,349 Beelink example amortized over an assumed 60 months adds $72.48
per month before maintenance/resale. Beelink wall power remains
[unmeasured here](POWER_BASELINE.md); amdgpu PPT is not a wall-meter substitute.

Break-even exists only when verified avoided spending exceeds incremental local
costs, and hardware remains useful long enough. No payback period or subscription
replacement is established by this guide.

Local inference **can** keep prompts on the machine after artifacts are provisioned,
provided models, embeddings, tools and integrations also run locally. Optional cloud,
web-search and remote-tool features change that boundary. Capacity and latency still
limit requests, and refusal/filter behavior depends on the selected weights and
application. Review [Ollama's cloud/offline controls](https://docs.ollama.com/faq)
for the exact deployed version.

---

## Use Cases

### AI Coding Assistant (Claude Code, Cursor, Continue.dev)

Ollama exposes API routes that some coding clients can use, but endpoint/schema
compatibility does not establish a working client workflow. Choose the exact client
version and follow its provider configuration, authentication and context guidance.
For Claude Code, use the [official Ollama integration recipe](https://docs.ollama.com/integrations/claude-code),
including its documented native/compatible protocol requirements.

The local endpoint is `http://127.0.0.1:11434`; an OpenAI-compatible client normally
uses its `/v1` route. Confirm the model ID with the running server. Then verify one
useful coding task, any required tool execution, error handling and restart behavior.
This guide's direct `llama-bench` and API smokes do not qualify every Cursor,
Continue or Claude Code version, nor measure coding-quality parity with hosted models.

**Cursor is not an offline-local guarantee:** its [BYOK documentation](https://prod.cursor.com/help/models-and-usage/api-keys)
(checked September 19, 2026) says requests pass through Cursor's servers for
prompt building and Tab uses Cursor's own models. A localhost URL or your own
API key does not establish that those features stay on-device. Verify the
specific client/function/network path; do not expose an unauthenticated local
model server to make a cloud-mediated client reach it.

Coding and computer-use agents that read repository files, web pages or tool output
are exposed to prompt injection as well; see
[RAG and agents](SECURE_LOCAL_AI.md#rag-and-agents).

### ChatGPT-like Web Interface (Open WebUI)

`setup.sh` does not install Open WebUI; get a terminal answer from Ollama first. For a new setup, use [the Linux loopback-only candidate and acceptance checklist](LOCAL_CHAT_START.md#2-optional-browser-ui-linux-docker-engine). It pins Open WebUI 0.11.4 by registry digest, sets the UI host and port explicitly, and reaches a loopback-only native Ollama without widening its API listener.

- **Tested:** the same digest passed an [isolated component check on October 15](data/raw/2026-10-15/ollama-0312-webui-0114-isolated-acceptance/) with Ollama 0.31.2: first admin/login, a visible GPU answer, closed signup, anonymous-request rejection, loopback listeners and UI/runtime restart.
- **Not qualified:** fresh native installation, the exact default-port/named-volume command, full-host reboot, restore, browser integration with Ollama 0.40.16 and current security.

**Historical, scoped client result:** Open WebUI 0.10.2 passed discovery, visible Qwen3.6 output and restart checks against the existing Ollama 0.32.15 route. The measured host was LAN-reachable, **not local-only**. Keep [that qualification](RUNTIME_QUALIFICATION_2026-09-19.md) as historical evidence; its bridge command is not a fresh local-only installation recipe.

**Security status, read 2026-10-03:** 47 of the 165 published Open WebUI advisories include 0.10.2 in their affected ranges (15 high, 31 medium, 1 low). The same advisory review found no ranges including 0.11.4; that is not a general safety guarantee. Turning community sharing off addresses one condition and does not patch the old image. Environment settings normally lose to persistent database values; the new candidate uses a separate volume and explicit nonpersistent configuration. The [November 9 recheck](SECURITY.md#november-9-2026-recheck) does include 0.11.4 in a later channel-webhook advisory and adds new Ollama/llama.cpp reports; the older count is historical. See [SECURITY.md](SECURITY.md#open-webui) for the source and scope.

The historical 0.10.2 digest remains in the qualification report. A patched release is not qualified here; priority 40 in [the test queue](data/current_test_queue.csv) tracks text, image, tool, login, restart, reboot and network acceptance. Use the same UI port in your [SSH tunnel](LOCAL_CHAT_START.md#3-use-from-another-computer).

Privacy depends on models, embeddings, tools and integrations. Provision artifacts first and verify that every enabled component stays local before claiming offline operation; a local UI alone does not prove this.

### RAG (Document Q&A)

For querying your own documents locally:

```bash
# 1. Pull an embedding model
ollama pull nomic-embed-text

# 2. Use Open WebUI's built-in RAG (easiest)
#    or set up LangChain + ChromaDB for custom pipelines
```

**Documents are untrusted input (checked 2026-09-30).** A document, web page or
repository file that a RAG assistant or an agent reads can carry instructions that the
model may follow (indirect prompt injection,
[OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)). Treat
retrieved text as data, not instructions; do not load images or links from answers
automatically; run agents in a sandbox without secrets; and have a person approve
actions such as file writes, shell commands and network calls. That section
summarises public sources; the guide has not tested these controls. See
[RAG and agents](SECURE_LOCAL_AI.md#rag-and-agents).

For a more current local embedding route, NVIDIA Llama Nemotron Embed 1B v2 now has a first-party CPU sanity pass. It ranked a relevant Strix Halo UMA passage above an unrelated passage, returned 2048-dimensional embeddings, and reproduced the exact vector in a fresh offline process. Follow the pinned [`reproduction and raw evidence`](data/raw/2026-07-25/nemotron-embed-1b-v2-official/). Keep this scoped to local functionality: a real Dutch/English corpus, long documents, batch throughput, memory, and ROCm acceleration still need measurement.

### Fine-Tuning And GGUF Export

The measured [Unsloth Strix Halo path](UNSLOTH_STRIX_HALO.md) uses an isolated ROCm 7.2 container. It completed a Radeon GPU gate, one-step SFT smoke, checkpoint inference, `Q4_K_M` export, ROCm `llama.cpp` inference, and a post-restart load from the host-persisted artifact.

Start there before attempting a longer QLoRA campaign. The smoke proves the workflow, not useful adaptation quality or large-model training performance.

### Speech Recognition

The official Qwen3-ASR 0.6B Q8_0 GGUF now has a first-party `llama.cpp` b10107 Vulkan/RADV pass. It transcribed a known short English sample as `Front, center.` and returned the exact transcript after a fresh process. Use the exact command in the [`reproduction and raw evidence`](data/raw/2026-07-25/qwen3-asr-06b-official-gguf/).

This proves a local load/transcription path, not general ASR quality. Dutch/multilingual accuracy, long audio, streaming, real-time factor, the 1.7B tradeoff, and word-error rate remain open; `llama.cpp` currently labels audio support experimental.

### Lightweight Image Understanding

The official LFM2.5-VL 1.6B Q4_0 GGUF plus Q8_0 projector now has a first-party `llama.cpp` b10107 Vulkan/RADV pass. It correctly read the guide title, AMD Strix Halo platform, `101.0 t/s`, `140.4 t/s`, and `128 GB` from the repository image, then repeated the exact answer in a fresh process. Use the exact command in the [`reproduction and raw evidence`](data/raw/2026-07-25/lfm25-vl-16b-official-gguf/).

This is the low-download, lightweight vision route in the measured profiles. It is one image-functionality check, not a scored screenshot/photo/document benchmark.

### Image Generation

This guide has not run image generation. A community [ComfyUI toolbox](https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes) is a ROCm container with bundled ComfyUI workflows for gfx1151. Its README (checked 2026-10-02) lists HunyuanVideo 1.5, LTX-2.3, MiniMax-H3, Qwen Image, Qwen Image Edit and Wan 2.2 workflows; Flux is not on that list. For Vulkan-only: the `stable-diffusion.cpp` README lists a Vulkan backend (checked 2026-10-02); whether it works on gfx1151 with the RADV driver was not checked here. Third-party run times and open problems are in the [model hub](docs/models.md#image-and-video).

AMD also publishes an [official native-Windows ComfyUI route](https://rocm.blogs.amd.com/artificial-intelligence/comfyui-windows/README.html) for Windows 11 24H2, current Adrenalin drivers, and ROCm 7.2.1, covering SDXL, Flux, and WAN workflows. That is useful official setup guidance, but this guide has not reproduced it on the Beelink or compared it with the measured Linux paths.

### Voice / TTS

The [current model evidence](CURRENT_MODELS.md) records a narrow Qwen3-TTS English speech generation and ASR back-check. A complete listen-answer-speak workflow, Dutch quality and streaming remain unqualified. Chatterbox and third-party voice applications are not established by that test. Third-party speech routes, none run here, are listed in the [model hub](docs/models.md#speech).

---

## Buying Guide

The MAX+ 395 systems compared here share that APU; other Strix Halo variants must be checked separately. AMD's CES 2026 announcement (2026-01-05) added the Ryzen AI Max+ 392 (12 cores) and 388 (8 cores) with the full 40-CU Radeon 8060S. The later Ryzen AI Max PRO 490/485 use 32-CU Radeon 8050S graphics. None of these is measured here, and 395 results do not qualify them. The web [buyer comparison](https://strixhaloguide.com/best-strix-halo-mini-pc/) carries the dated source links, the Ryzen AI Max PRO 400 hardware context and a [128GB or 192GB?](https://strixhaloguide.com/best-strix-halo-mini-pc/#128gb-or-192gb) section. Memory options include 64GB, 96GB, or 128GB LPDDR5X-8000 depending on vendor and variant; the Ryzen AI Max PRO 495 systems add a 192GB option (most vendors state LPDDR5X-8533; neither that speed nor the 192GB setup is measured or qualified here). The differentiators are memory size, form factor, cooling, ports, support, stock status, price, and how much public evidence exists for the exact chassis.

**Newest storefront snapshot: observations of September 30, 2026.** The [exact-SKU snapshot](BUYER_SNAPSHOT_2026-10-01.md) (rows also in [`data/buyer_price_snapshot_2026-09-30.csv`](data/buyer_price_snapshot_2026-09-30.csv)) records, with country, currency and tax status per row: US store prices in USD, EU manufacturer-store prices with seller terms as stated on the pages, Dutch and German retailer listings, and the first Ryzen AI Max PRO 495 (192GB) systems. For example, Framework's NL store listed a 192GB Desktop DIY Edition at €7,659 (VAT included per the store; pre-order, ships in November) and the 128GB DIY edition as out of stock. These are seller listings, not delivered checkout quotes.

**Earlier storefront snapshot: September 19, 2026.** Use the [exact-SKU snapshot](BUYER_SNAPSHOT_2026-09-19.md) for source URLs, variant identifiers, stock/ETA, seller terms and unresolved checkout fields. US-facing/USD examples: GMKtec EVO-X2 **128GB/2TB $3,649.99** (64GB/1TB is a different $2,199.99 offer), Beelink GTR9 Pro **128GB/2TB $4,349** pre-sale, Bosgame M5 **128GB/2TB $2,999**, Minisforum MS-S1 MAX **128GB/2TB $3,799** with early-October shipping, and Nimo **128GB/2TB $3,899.99** with delivery ETA unresolved. These are not delivered checkout quotes.

In the September 19 snapshot, Framework's 128GB **mainboard** was not a complete PC and its quote was unresolved (the Framework NL store prices are in the September 30 snapshot). Corsair's exact 128GB/4TB SKU was out of stock with price unresolved. HP's selected laptop quote was unresolved on that date. No older price was silently refreshed. GMKtec EVO-X3 uses MAX+ 395 in the observed offers; EVO-X2 evidence does not automatically qualify EVO-X3.

The [July CSV](data/buyer_price_snapshot_2026-07-27.csv) and [September 13 snapshot](BUYER_SNAPSHOT_2026-09-13.md) remain historical. The first Ryzen AI Max PRO 400 Series (announced by AMD on 2026-05-20) systems with 192GB opened for order between 2026-09-28 and 2026-09-30, with shipping from mid-October to November (dated table: [PRO 400 systems](https://strixhaloguide.com/best-strix-halo-mini-pc/#ryzen-ai-max-pro-400-systems-checked-2026-09-30), checked 2026-09-30); none is measured here, and none inherits 128GB results. AMD calls Micro Center the "first global launch partner" for its Ryzen AI Halo reference platform (AMD post of 2026-07-06); no Micro Center price is used here. A footnote on AMD's Ryzen AI Halo product page (checked 2026-09-30) states a retail price of $3,999 (USD; testing as of May 2026); that is a price AMD states in a performance footnote, not a store observation.

| System | Evidence depth and buying limitation |
|---|---|
| Beelink GTR9 Pro | Deepest first-party evidence here; not proof of superior hardware, support or value. Confirm board/NIC revision. |
| GMKtec EVO-X2 | Native/WSL2 community and external evidence; no first-party exact-retail-SKU buyer-path test. Keep 96GB external results separate from current 128GB offers. |
| Corsair AI Workstation 300 | Three community fleet systems plus power/RPC evidence; not three new matched retail setup campaigns. |
| Nimo AI Mini PC | Attributed large-model/server/MTP and thermal context; not a general support-quality claim. |
| Minisforum MS-S1 MAX | Windows LM Studio serving evidence; no matched native-Linux OEM speed ranking. |
| Bosgame / Framework / HP | Potential workload fits, but no same-shape first-party buyer-path reproduction here; mainboard and laptop categories need separate total-cost comparisons. |

> **Board/NIC revision note (Beelink GTR9 Pro):** Some, but not all, original v1.0 systems with Intel E610-XT2 networking have reported NIC recovery/disconnection failures. Beelink has published update guidance and later introduced the v2.2 board with Realtek RTL8127 networking. Because field reports vary by unit and revision, confirm the exact board/NIC version with the seller and contact Beelink support with the serial number when troubleshooting. See the [Beelink forum thread](https://bbs.bee-link.com/d/7762-gtr-9-pro-ethernet-malfunction-under-load) and Beelink's [Q1 2026 BIOS summary](https://www.bee-link.com/blogs/all/bios-update-summary-for-q1-2026). Independent press ([ComputerBase](https://www.computerbase.de/news/pc-systeme/gtr9-pro-beelinks-2-400-euro-strix-halo-pc-ist-von-problemen-geplagt.95273/), 2025-12-03, before the v2.2 board) reported reproducible system crashes under a local LLM run via the Intel E610 LAN ports; the ports worked again only after the power cable was removed.

**How to compare the systems:** compare memory configuration, dated delivered
price/availability, evidence depth, cooling/thermals, firmware/support, ports,
expandability and workload fit. Beelink's deeper first-party evidence is not a
universal value win; Framework's modularity is not measured support superiority;
network ports alone do not qualify a cluster. Affiliate commission is not a
selection criterion.

> **Important:** many Chinese mini PCs in this class, including Bosgame, GMKtec, and Beelink, appear to use closely related Sixunited platform designs. Do not assume every config is literally identical, but the first native GMKtec EVO-X2 community run reproduced the guide's Qwen3.6 Vulkan/RADV row within about 2%. Pick based on price, memory size, ports, cooling, and support.

### Windows vs Linux

| Route | Evidence here | Decision limit |
|---|---|---|
| Native Linux | Strongest first-party Vulkan/RADV evidence; scoped HIP and experimental vLLM routes | Follow the exact measured build/driver recipe; no universal kernel/HSA requirement |
| Native Windows | Community LM Studio serving/API report; AMD's external Windows 11 24H2 / ROCm 7.2.1 ComfyUI recipe (dated; ROCm 10.0 now lists Windows 11 25H2 for Ryzen AI Max, unmeasured here) | Not a local reproduction of image generation or matched Linux throughput test |
| WSL2 | Community GMKtec HIP baseline with a different TG512 workload | Separate from native Windows; not a general OS speed ranking or qualified vLLM path |

Model fit and setup effort depend on configuration and workload on all three routes; neither a fixed usable-memory allowance nor lower setup effort is established here.

> Linux is strongly recommended for Strix Halo LLM work because it is the path with the strongest native Vulkan/RADV evidence. Windows is now represented by a community MS-S1-Max LM Studio report: Qwen3.6 Q4_K_M through LM Studio measured a 89.49 tok/s script average across mixed prompts, with long 512-token prompt rows around 69-70 tok/s. That is useful Windows serving/API evidence, not a same-shape comparison against native Linux `llama-bench`. One GMKtec EVO-X2 community report also measured WSL2/HIP at 44.05 t/s on a TG512 Qwen3.6 generation-only run, while the same contributor's native Ubuntu Vulkan/RADV run measured 61.52 t/s on the guide's TG128 shape. Treat both as useful Windows-path baselines, not a clean same-machine Windows-vs-Linux conclusion.

---

## Glossary

New to local LLMs? Here's what the technical terms mean.

<details>
<summary><strong>Click to expand glossary</strong></summary>

**APU** -- Accelerated Processing Unit: a processor combining CPU and GPU capabilities. Strix Halo shares system memory between them; capacity depends on the selected 64GB, 96GB or 128GB configuration.

**GGUF** -- The GGML model-file format used by llama.cpp to store model weights and metadata needed to run inference.

**Quantization** -- Reducing the precision of model weights to use less memory and run faster. Common types:
- **Q4_K_M** -- 4-bit quantization, medium quality. Good balance of size and quality.
- **Q8_0** -- 8-bit quantization. Better quality, ~2x the size of Q4.
- **UD-Q4_K_XL** -- Unsloth Dynamic 4-bit. Uses higher precision for important layers.
- **BF16** -- A 16-bit floating-point format, reduced precision relative to FP32. Larger than the listed low-bit weight formats; task quality still requires evaluation.

**MoE (Mixture of Experts)** -- A model architecture where only a subset of parameters are active for each token. A "30B-A3B" model has 30 billion total parameters but only activates 3 billion per token, making it much faster than a dense 30B model while retaining most of the intelligence.

**Dense Model** -- A model where all parameters are used for every token. Slower but potentially smarter per parameter count. A dense 7B model uses all 7 billion parameters for every token.

**Token** -- The basic unit of text for LLMs. Roughly 3/4 of a word in English. "Hello, how are you?" is about 6 tokens.

**Prompt Processing (pp)** -- How fast the model reads your input. Measured in tokens/second. Higher is better. A pp of 800 t/s means the model can read ~600 words per second.

**Token Generation (tg)** -- Output tokens per second during generation. Responsiveness also depends on model loading, prompt processing, first-token latency and task length; a decode rate alone does not establish instant interaction.

**Unified Memory** -- System memory shared between CPU and GPU rather than separate discrete-GPU VRAM. Available model capacity depends on installed RAM, firmware and driver limits, weights, KV cache, runtime buffers and OS headroom; it is not a guaranteed 120GB model budget.

**GTT (Graphics Translation Table)** -- GPU mappings into system memory. The guide's large GTT/TTM limits belong to its recorded 128GB Beelink profile, not a universal setting or guaranteed usable model budget; preserve OS headroom and qualify other RAM sizes separately.

**Vulkan** -- A graphics/compute API. On Strix Halo, Vulkan is the most reliable backend for LLM inference via Ollama.

**ROCm** -- AMD's GPU compute platform (like NVIDIA's CUDA). Provides the HIP
backend for llama.cpp. Current native-`gfx1151` builds should start without a
global `HSA_OVERRIDE_GFX_VERSION`; the older `11.5.1` setting belongs only to
the dated b8460/kernel 6.19.4 evidence. Vulkan RADV is still faster for the
measured generation rows, while HIP can win prompt-processing-heavy rows.

**RADV** -- Mesa's open-source Vulkan driver for AMD GPUs. AMD's only supported open-source Vulkan driver since AMDVLK was discontinued. Fastest measured default path here for Ollama, llama.cpp generation, and low-concurrency local API work.

**AMDVLK** -- AMD's former open-source Vulkan driver. [Discontinued](https://github.com/GPUOpen-Drivers/AMDVLK/discussions/416) (last release April 2025). **Uninstall it** -- even inactive, its ICD file silently hijacks Vulkan and halves pp speed.

**Ollama** -- A tool that makes running LLMs as easy as `ollama run model-name`. Handles model downloading, GPU acceleration, and provides an API. Uses Vulkan on Strix Halo.

**llama.cpp** -- The open-source C++ library that powers most local LLM inference. Supports Vulkan, ROCm/HIP, and CPU backends.

**Flash Attention** -- An optimized attention algorithm that reduces memory usage and improves speed. Always enable it on Strix Halo (`-fa 1` or `OLLAMA_FLASH_ATTENTION=1`).

**tuned** -- A Linux daemon that applies system performance profiles. `accelerator-performance` is used in some historical runs; its effect is workload-specific and the guide does not establish a universal tuned-only percentage gain.

</details>

---

## FAQ

<details>
<summary><strong>What is the difference between Ollama and llama.cpp? Why is llama.cpp faster?</strong></summary>

**Ollama and llama.cpp are separate applications.** Ollama adds model management, service APIs and backend selection; these measured GGUF routes use its bundled llama.cpp-derived runner. Do not assume every Ollama model uses an identical engine or commit to a standalone build.

So why can llama.cpp direct be faster on Qwen3.6 and Qwen3-Coder? Two reasons:

1. **Wrapper/API overhead and run conditions.** Ollama adds layers between you and the GPU: model loading, API translation, memory management, and service behavior. The normal Ollama 0.31.2 service path measured 60.57 t/s and passed iGPU, vision, restart, and reboot checks. A separate 0.31.1 run reached 71.82 t/s, while a later same-port/same-cache comparison put 0.31.1, 0.31.2, and 0.32.0 in the same 72.55-73.20 t/s class. Both service paths required `OLLAMA_IGPU_ENABLE=1` so the Strix Halo iGPU was not dropped during GPU discovery.

2. **Bundled version.** Ollama ships with a specific llama.cpp version baked in. Direct source builds can pick up new `llama.cpp` optimizations earlier. The March b8298-to-b8460 jump gave +25% on some MoE Vulkan rows; later rows are tracked separately in [`BENCHMARKS.md`](BENCHMARKS.md).

Ollama prioritizes model/service management; standalone llama.cpp exposes explicit build and runtime controls. Neither a version number nor a newer source checkout guarantees a faster or more reliable workflow. Some community users report that Ollama is slower than `llama-server`, Unsloth Studio or Lemonade on Strix Halo (claims of third parties, not reproduced here); this guide's own comparison rows are dated and measure different shapes. See [`ENGINES.md`](ENGINES.md#ollama-compared-with-other-servers) and [`SERVER_SHOOTOUT.md`](SERVER_SHOOTOUT.md).

**What should you use?**

| Use case | Recommendation |
|----------|---------------|
| Historical reboot-qualified measurement | **Ollama 0.31.2 system service** -- the recorded path reached 60.57 t/s on Qwen3.6 with `OLLAMA_IGPU_ENABLE=1` and survived restart/reboot. This does not qualify the revised install script or every client. Controlled isolated 0.31.1/0.31.2/0.32.0 binaries later measured in the same 72.55-73.20 t/s class. |
| Want explicit local API/runtime control | **llama-server** with Vulkan/RADV -- use the [server measurements](SERVER_SHOOTOUT.md) for the exact model, cache, API and concurrency profile. Direct `llama-bench` results are not server/API throughput expectations |
| Using kyuz0 containers | **kyuz0** -- record the image digest and bundled runtime. A rebuilt moving tag is a new candidate, not an inherited qualification |
| Benchmarking | **llama-bench** -- direct runtime benchmark without HTTP/client serving; not an overhead-free or pure-GPU measurement |

**Pinned llama-server route (scoped Qwen3-Coder acceptance):**

```bash
# Start llama-server with your model (OpenAI-compatible API on port 8080)
# From its parent directory, enter the v0.4.1 Vulkan checkout built above.
# Candidate only, not an arbitrary latest binary.
cd llama.cpp-v0.4.1-vulkan
./build/bin/llama-server --help
AMD_VULKAN_ICD=RADV ./build/bin/llama-server \
  -m ~/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf \
  -ngl 999 -fa on --load-mode auto -c 8192 \
  --cache-ram 0 --no-cache-idle-slots \
  --host 127.0.0.1 --port 8080
```

For a client that supports this endpoint, configure `http://localhost:8080/v1`
and verify its model ID, protocol and tool behavior. [The September 19 qualification](RUNTIME_QUALIFICATION_2026-09-19.md) passed the scoped direct/server acceptance controls with this model on a Vulkan `llama-server` (v0.4.1), but its summary records neither the two cache flags above nor the full command line, and it allocated 16,384 context across two slots rather than `-c 8192`. The command shown is therefore a candidate built from that result, not the exact tested command. It is not a speed promise or a replacement for the reboot-qualified Ollama route.

This example is local-only. Remote serving needs a separately reviewed bind address, authentication, TLS and network access policy; consult the [llama-server documentation](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) before exposing it.

**Prompt-cache flags (mitigation reported by others, not tested here):** with the
default prompt cache, `llama-server` can place an unrelated, finished conversation
into the slot of a new request, so an answer can belong to another conversation
([llama.cpp#27148](https://github.com/ggml-org/llama.cpp/issues/27148), open on
2026-09-30; reporters reproduced it on Strix Halo with ROCm, and whether Vulkan is
affected is not established). The reporters' mitigation is `--cache-ram 0
--no-cache-idle-slots`, added to the command above. The September 19 qualification
does not mention these flags, so its scoped result does not cover them. The
llama-server documentation describes `--cache-ram 0` as disabling that cache, so a
prompt whose slot was reused is processed again; what this costs was not measured
here. See [shared servers](SECURE_LOCAL_AI.md#shared-servers).

</details>

<details>
<summary><strong>Can I run useful coding and chat models locally?</strong></summary>

Yes. Qwen3.6-35B-A3B and Qwen3-Coder 30B-A3B are fast enough here for practical local chat, coding, scripts, and tool use. This guide measures local performance, not model quality against hosted systems.

</details>

<details>
<summary><strong>Do I need Linux? Can I use Windows?</strong></summary>

Linux gives the best-tested performance and the strongest native Vulkan/RADV evidence, and many community sources recommend Linux for this hardware. Windows works for Vulkan-based inference via Ollama/LM Studio, and AMD's Adrenalin 25.8.1+ drivers added Variable Graphics Memory support for up to 96GB VGM. **Caveats from community reports (checked 2026-09-30, not measured here):** one community Windows report with VGM at 96GB listed about 31.6GB usable by Windows, and [LM Studio issue #1790](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1790) (opened 2026-04-13, reported on Adrenalin 26.3.1, still open on 2026-10-01) describes loads of models above about 48 to 64GB failing even with 96GB VGM; whether Adrenalin 26.9.x changes that is unknown. The guide now includes a Windows MS-S1-Max LM Studio serving/API report and a GMKtec EVO-X2 WSL2/HIP baseline. Treat both as useful Windows-path evidence, not proof that Windows matches native Linux `llama-bench`. AMD's official Windows routes, LM Studio versions and open issues, and display-off throttling are collected in [`WINDOWS_START.md`](WINDOWS_START.md).

**ROCm on Windows (checked 2026-09-25, unmeasured here):** AMD's ROCm Core SDK 10.0.0 release notes list Windows 11 25H2 with AMD Software: Adrenalin Edition 26.8.1 as supported for Ryzen AI Max, and `llama.cpp` publishes `win-rocm-10.0` release builds whose target list includes `gfx1151`. The guide has not measured either route; this is not evidence of parity with Linux, and no Windows speed claim follows from it.

</details>

<details>
<summary><strong>Is 128GB enough for the biggest models?</strong></summary>

A 128GB configuration supports the specific large artifacts documented here, not every 70B Q4 or 120B model. Fit depends on exact weights, context/KV cache, runtime buffers, concurrent sequences, firmware and OS headroom. For larger models, two 128GB systems can provide 256GB aggregate physical RAM through a separately configured distributed runtime, subject to per-node limits and overhead. AMD demonstrated a 4-node cluster running a 1 trillion parameter model.

</details>

<details>
<summary><strong>How does this compare to a Mac Studio?</strong></summary>

Prices, availability, and external benchmark numbers change quickly; treat this as a dated comparison snapshot. Earlier May 2026 Mac Studio M4 Max 128GB price snapshots around $3,699 are superseded: Apple [announced](https://www.apple.com/newsroom/2026/08/apple-introduces-new-mac-studio-with-m5-max-and-m5-ultra/) the Mac Studio with M5 Max and M5 Ultra on 2026-08-25, available from 2026-09-22. On 2026-09-25 and again on 2026-09-30 the US Apple Store listed M5 Max 36GB/512GB at $2,499, M5 Max 64GB/1TB at $3,099 and M5 Ultra 96GB/1TB at $5,499, plus (2026-09-30) an M5 Ultra configuration from $6,799; the 128GB M5 Max price was not captured, and the 512GB M5 Ultra option was listed as coming late October. No M5 performance comparison is made here; for third-party measurements from the Dutch press see [What European reviews report](https://strixhaloguide.com/best-strix-halo-mini-pc/#what-european-reviews-report-claims-of-third-parties). Beelink's official GTR9 Pro US price snapshot is $4,349 (September 19, 2026, [snapshot](BUYER_SNAPSHOT_2026-09-19.md); unchanged on September 30, 2026, [snapshot](BUYER_SNAPSHOT_2026-10-01.md)), and this guide measures 71.82-101.0 t/s on the larger current Vulkan/Ollama headline paths, depending on model, backend, and quant, with ~215 GB/s bandwidth; Qwen3.6 also has an 81.30 t/s speed-first quant row, and smaller active-parameter MoE scouts can be higher. This guide does not establish a matched Apple-versus-Strix per-model winner. Strix Halo's advantages are Linux flexibility, ROCm/vLLM ecosystem access, dual 10GbE on some systems, and broader vendor choice with lower-priced alternatives.

</details>

<details>
<summary><strong>Why is my speed lower than the guide says?</strong></summary>

Common causes:
1. **Different power policy** -- Record the active manager and compare it with the exact reference run. Only a tuned-profile reproduction requires `accelerator-performance` with power-profiles-daemon inactive. Another recorded policy is valid; no fixed percentage gain is promised.
2. **Old Mesa drivers** -- Check `vulkaninfo --summary | grep driverInfo`. Should be Mesa 26.0.2+ from the kisak-mesa PPA; exact driver metadata is recorded per run when available.
3. **Using Ollama instead of llama-bench** -- Ollama and direct `llama-bench` are different claim categories. The fully qualified 0.31.2 system service measured 60.57 t/s on Qwen3.6; controlled isolated 0.31.1/0.31.2/0.32.0 binaries later measured 72.55-73.20 t/s. All used `OLLAMA_IGPU_ENABLE=1`. The 96-101 t/s Qwen rows are direct `llama-bench`, not Ollama.
4. **Unexpected GPU clock under load** -- Inspect the correct GPU's `pp_dpm_sclk` and compare with the reference workload, power limit and temperatures. The recorded Beelink 2900MHz state is not a universal idle or other-OEM requirement.
5. **Wrong BIOS VRAM setting** -- Check `free -h`. On a 128GB system it should show roughly ~124-126GiB OS-visible memory; a 96GB system will be lower. If a 128GB box only shows ~31GiB, lower the UMA Frame Buffer reserve in BIOS. Use 512MB if available; if your vendor minimum is 2GB, leave it at 2GB.
6. **Different model/quantization** -- The 100.99 t/s Qwen3-Coder result is specifically Qwen3-Coder-30B-A3B Q4_K_S via RADV on official b9851 Vulkan. The older strict-clean b9179 row for the same speed-first quant remains 98.51 t/s. The 100.04 t/s result is a separate Qwen3-30B-A3B-Instruct-2507 IQ4_XS route. The balanced Qwen3-Coder UD-Q4_K_XL row is 96-99.6 t/s depending on build/repeat length. Larger or denser models are slower.

</details>

<details>
<summary><strong>Can I use this for AI coding assistants like Cursor or Continue.dev?</strong></summary>

Some client functions can use Ollama's compatible API, but this does not qualify
every client, autocomplete feature or offline workflow. Start with the
[client-specific caveats](#ai-coding-assistant-claude-code-cursor-continuedev),
then test a named version, real task and tool round-trip. Cursor's documented
server-mediated BYOK path must not be described as an all-local coding route.

</details>

<details>
<summary><strong>Can I run image generation (Stable Diffusion, Flux)?</strong></summary>

This guide has not run image generation. A community [ComfyUI toolbox](https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes) bundles ROCm workflows for image and video generation on gfx1151; its README (checked 2026-10-02) lists HunyuanVideo 1.5, LTX-2.3, MiniMax-H3, Qwen Image, Qwen Image Edit and Wan 2.2, and Flux is not among them. Third-party run times and open problems are in the [model hub](docs/models.md#image-and-video).

</details>

<details>
<summary><strong>Can I fine-tune models on this hardware?</strong></summary>

Yes, with limitations. The guide now has a measured [Unsloth/ROCm train-to-GGUF path](UNSLOTH_STRIX_HALO.md): GPU detection, a one-step SFT smoke, checkpoint inference, GGUF export, ROCm `llama.cpp` inference, and post-restart artifact loading all passed on the retail Beelink. That proves the toolchain, not useful training quality or large-model speed. For longer campaigns, kyuz0's [fine-tuning toolbox](https://github.com/kyuz0/amd-strix-halo-gfx1151-toolboxes) remains another ecosystem route. Full fine-tuning of large models is not practical compared with datacenter GPUs; use LoRA/QLoRA and validate held-out quality.

</details>

---

## Credits and References

Repository availability checked 2026-11-16.

- [kyuz0](https://github.com/kyuz0/amd-strix-halo-toolboxes) -- Maintainer of the Strix Halo toolbox ecosystem
- [lhl](https://github.com/lhl/strix-halo-testing) -- Deep performance research, historical rocWMMA patches, IOMMU/bandwidth testing
- pablo-ross -- Original GMKtec EVO-X2 setup guide (repository unavailable when checked 2026-11-16).
- [TechnigmaAI / Hardware Corner](https://www.hardware-corner.net/strix-halo-llm-optimization/) -- Alternative optimization guide
- [AMD](https://www.amd.com/en/developer/resources/technical-articles/2026/how-to-run-a-one-trillion-parameter-llm-locally-an-amd.html) -- Trillion-parameter LLM clustering article
- [Lychee-Technology](https://github.com/Lychee-Technology/llama-cpp-for-strix-halo) -- Pre-built llama.cpp binaries for gfx1151
- [kisak-mesa PPA](https://launchpad.net/~kisak/+archive/ubuntu/kisak-mesa) -- Latest Mesa drivers for Ubuntu
- [GPUOpen-Drivers/AMDVLK](https://github.com/GPUOpen-Drivers/AMDVLK) -- Discontinued AMD Vulkan driver; kept here only as context for the ICD hijacking issue

---

## Contributing

Found something that's wrong, outdated, or missing?

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full contribution path and the highest-value data currently wanted.

1. Open a [benchmark report](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new?template=benchmark-report.md) with hardware, BIOS, kernel, driver, model, backend, command, and raw output.
2. Open a [power / efficiency report](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new?template=power-report.md) with wall-power or board-power readings, idle baseline, sample interval, raw readings, and the exact benchmark command.
3. Use [Discussions](https://github.com/hogeheer499-commits/strix-halo-guide/discussions) for setup questions, early results, and comparisons.
4. PRs welcome -- especially from other Strix Halo systems (Framework, GMKtec, HP ZBook).
5. If you find a new optimization, include before/after benchmarks.

---

## For Vendors, Partners, And Reviewers

This guide is primarily a technical resource for AMD Strix Halo local-AI users. For vendors, reviewers, and partners, it also documents a reproducible way to reduce buyer setup friction and validate real-world local-AI use cases without weakening independent benchmark discipline.

Start with the public [vendor and reviewer overview](https://strixhaloguide.com/partners/), then inspect the linked GitHub evidence, raw artifacts, negative results, disclosure policy, and upstream contribution record here.

Start with [`ONE_PAGE_BRIEF.md`](ONE_PAGE_BRIEF.md) and [`PARTNERSHIP.md`](PARTNERSHIP.md). Supporting docs cover [`SPONSORSHIP.md`](SPONSORSHIP.md), [`VENDOR_DISCLOSURE.md`](VENDOR_DISCLOSURE.md), [`BUYER_USE_CASES.md`](BUYER_USE_CASES.md), [`SPONSOR_ROADMAP.md`](SPONSOR_ROADMAP.md), and [`TRACTION.md`](TRACTION.md). How vendors can report a factual error, how vendor responses are recorded and how hardware provenance is disclosed: [How We Work With Vendors](VENDOR_DISCLOSURE.md#how-we-work-with-vendors).

No affiliate links are present as of September 19, 2026. The links added on October 1, 2026
were checked by URL pattern for tracking parameters and affiliate-network domains and none was
found (the destinations themselves were not inspected). If monetized product
links are added later, each relevant link will be labeled and recorded in the
public [`affiliate link registry`](data/affiliate_link_registry.csv). Affiliate
commission does not determine benchmark conclusions, product inclusion, or
ranking.

## Support This Guide

This guide stays free and evidence-first. If it saved you setup time or helped you choose hardware/software, the most useful support is a GitHub star, a benchmark report, a correction, or a pull request.

Financial support may fund hardware, storage, model downloads, testing time, and ongoing maintenance, but it does not influence benchmark conclusions. See [`SUPPORT.md`](SUPPORT.md) for the funding policy.

For private setup help, an independent reproduction, or a scoped OEM
buyer-path pilot, see [`SERVICES.md`](SERVICES.md). The public guide remains
free, and paid work does not buy positive conclusions.

---

## Changelog

### 2026-10-01 -- Corrections, Security Notes, Buyer Prices, Engines And Vendor Pages

- **Qwen3.8 matched control recorded everywhere:** the 20.42 t/s result is an Ollama-default MTP result. The matched no-draft control on Ollama 0.32.15 (2026-09-26) measured 12.89 t/s without drafting versus 22.71 t/s with default MTP; the model pages, profile and claim indexes, the route matrix and the share text now give the measured result instead of "queued", and [`EVIDENCE_CORRECTIONS.md`](EVIDENCE_CORRECTIONS.md) records the corrected label. [`data/mtp_speculative.csv`](data/mtp_speculative.csv) gained the Ollama API rows and [`data/benchmarks.csv`](data/benchmarks.csv) gained `speculation` and `evidence_class` columns. The 2026-09-26 entry below keeps its original wording.
- **Labels:** the 2026-09-26 b11146 re-check is renamed "controlled re-check (not a fully idle host)"; "latest control" labels carry dates; routine scout rows for Nemotron 3.5 Lightning, Laguna XS 2.1 and Muse Glimmer 30B are in [`CURRENT_MODELS.md`](CURRENT_MODELS.md#2026-09-26-30b-class-scout-b11146-routine); an artifact is identified by its model-blob digest next to the manifest ID.
- **Dated upstream state (2026-09-30):** [bugwatch recheck](ROCM_VLLM_BUGWATCH.md#2026-09-30-upstream-recheck) (Ollama 0.35.0 and 0.35.1-rc0, marked pre-release on 2026-09-30, with 0.35.0 listed as the latest release by 2026-10-01 and unqualified; `llama.cpp` b11265, Lemonade v2026.40.0 stable, an amdgpu kernel fix, the `llama-server` prompt-cache report, ROCm-runner carry-over reports, AMD playbook CI failures, AMD security bulletins), new rows in [`data/current_test_queue.csv`](data/current_test_queue.csv), and a raw-folder index for 2026-08-15 to 2026-09-26 in [`data/README.md`](data/README.md).
- **Security:** new [`SECURE_LOCAL_AI.md`](SECURE_LOCAL_AI.md) checklist (network exposure, shared servers, community recipes, containers, clusters, SSH, RAG and agents, firmware) and a dated advisory status in [`SECURITY.md`](SECURITY.md). The setup commands gained key-login, firewall, prompt-cache and container notes; steps that are not tested here say so.
- **Buyer pages:** a [storefront snapshot of 2026-09-30](BUYER_SNAPSHOT_2026-10-01.md) with country, currency and tax status per row, the first Ryzen AI Max PRO 495 (192GB) listings (none measured here), a 128GB-or-192GB section and European buying notes in the web buyer comparison.
- **New pages:** [`ENGINES.md`](ENGINES.md), [`WINDOWS_START.md`](WINDOWS_START.md) and [`LAPTOPS_AND_HOMELAB.md`](LAPTOPS_AND_HOMELAB.md) collect community and vendor sources and label what this guide did not verify; `docs/models.md` gained a capability-versus-fit table and an other-workloads section.
- **Vendor pages and reuse:** [How We Work With Vendors](VENDOR_DISCLOSURE.md#how-we-work-with-vendors) describes the correction route; [`TRACTION.md`](TRACTION.md) lists where the data is reused; a new README section asks readers to keep each headline's qualification when citing it. Issue and pull-request templates and the CI workflows were updated, and the tests are documented as needing Linux or WSL.
- **Review record:** [`ACTIVE_EVIDENCE_REVIEW_2026-10-01.md`](ACTIVE_EVIDENCE_REVIEW_2026-10-01.md) records what was checked on 2026-09-30 and what that date does not certify.

### 2026-09-26 -- Audit Fixes: Labels, Setup Safety And Dated Upstream State

- **Qwen3.8 route relabelled, numbers unchanged:** the 292.49/20.42 t/s Ollama result is now labelled as an Ollama API result with Ollama-default MTP drafting (`draft_num_predict 4`), not a no-draft result; a matched no-draft control is queued. `qwen3.8:27b` requires Ollama 0.32.12 or later. The `qwen3.6:35b-a3b` beginner row is tied to its measured manifest because the tag now resolves to an MTP build.
- **Setup safety:** `setup.sh` stops on non-24.04 systems (explicit override) and above the 128GB class; the one-liner is documented as unpinned `main`; firmware checks target `linux-firmware-amd-graphics`; the recorded boot profile, including `amdgpu.cwsr_enable=0`, is quoted identically everywhere; an undo section was added.
- **Security:** [`SECURITY.md`](SECURITY.md) lists advisories affecting pinned Ollama and Open WebUI versions, a lookalike-repository warning, the canonical site, and a private route for script vulnerabilities.
- **Dated upstream state (2026-09-25):** runtime availability, ROCm 10 vendor scope, new models and dates, and a re-triaged [`data/current_test_queue.csv`](data/current_test_queue.csv). Availability does not upgrade any measurement.
- **Buyer and vendor pages:** announced PRO 400-series hardware (not measured), dated Apple/NVIDIA context, EU prices, daily-use links, per-OEM coverage, a new dated star snapshot and a private-first contact route.

### 2026-09-19 -- Active-Evidence Review And Scoped Runtime Qualification

- **Active recommendation surfaces reviewed:** [`ACTIVE_EVIDENCE_REVIEW_2026-09-19.md`](ACTIVE_EVIDENCE_REVIEW_2026-09-19.md) records what was reviewed and which boundaries apply. It is not a remeasurement date for historical benchmarks.
- **Existing-user and isolated runtime qualification:** [`RUNTIME_QUALIFICATION_2026-09-19.md`](RUNTIME_QUALIFICATION_2026-09-19.md) separates the existing Ollama 0.32.15 service/client pass, the useful-but-not-default isolated 0.34.2 candidate, and `llama.cpp` v0.4.1 direct/server/HIP controls. Official Qwen3.8 on the candidate and a new full-host reboot remain unqualified.
- **Buyer and vendor evidence refreshed:** a new [storefront snapshot](BUYER_SNAPSHOT_2026-09-19.md) and a [vendor proof summary](VENDOR_PROOF_SUMMARY.md) were added; the September 13 snapshot became historical.
- **Canonical publication recorded:** active guidance and canonical publication sources were synchronized, and the verified deployment was recorded in `data/public_state.json` without refreshing the evidence date.

### 2026-09-13 -- Setup, Evidence-Contract And Buyer-Guidance Repair

- **Setup and scripts repaired:** existing configuration and raw evidence were preserved while setup and measurement scripts were corrected; offline regression tests (`python3 -m unittest discover -s tests`) were added and run in CI next to the validator.
- **Evidence corrections recorded:** [`EVIDENCE_CORRECTIONS.md`](EVIDENCE_CORRECTIONS.md) corrects or qualifies authored interpretation while retaining original submissions and raw measurements; measurement semantics and provenance were corrected across benchmark, community and data docs.
- **Dated snapshots refreshed:** upstream state and a [buyer snapshot](BUYER_SNAPSHOT_2026-09-13.md) were refreshed and public claims qualified.

### 2026-09-08 -- GMKtec Four-Model Follow-Up

- **Issue #4 follow-up imported:** the GMKtec native contributor's four-model follow-up was added to community results, MTP notes, current-model guidance, contributor credit and the system matrix, with the submitted CSVs preserved under `data/raw/2026-08-26/community-gmktec-issue4/`. It stays community evidence, separate from first-party rows.

### 2026-09-05 -- August 30 Evidence Integrated And Buyer Comparisons Clarified

- **August 30 evidence integrated:** the b10687 sentinel and first Qwen3.8-Flash-Next rows were reviewed into structured claims, benchmarks and the model hub, with setup and model claims corrected.
- **Buyer comparisons clarified:** the buyer page now separates memory fit and dated price evidence more clearly.
- **Guide mirrors point to project-domain pages:** mirrored web pages now point to the verified strixhaloguide.com routes.

### 2026-08-30 -- Evidence-Count Split, Runtime Targets And Upstream State

- **Auditable coverage split:** the evidence count is documented as described owner systems plus independently attributable external sources, with a per-row identity basis, and the validator enforces it.
- **Runtime targets refreshed:** Ollama 0.33.2 and `llama.cpp` b10687 became current checked, still-unqualified targets; measured claims stayed pinned to their tested versions.
- **Stale claims fixed:** the retracted rocWMMA long-context row was removed after upstream removed the rocWMMA FlashAttention kernel; ROCm 10.0 and Lemonade 11.8.0 were recorded as checked but unqualified; buyer pricing was refreshed with dated spot-checks.
- **New web pages and title rule:** troubleshooting and model-hub pages were published with validator coverage, and the maintainer title convention ("software engineer") was documented.
- **New raw sentinel lane:** a b10687 current-stack sentinel and a first Qwen3.8-Flash-Next measurement were added as raw evidence, labelled as not comparable with the pinned headline controls.

### 2026-08-25 -- Qwen3.8 Decision Layer, GMKtec Portability, And Public Freshness

- **Current Qwen3.8 decision layer published:** the guide now separates its measured official Ollama route from external 262K-class validation, stock community MTP, tuned ROCm/DFlash reports, and an unpublished-sidecar performance lead. A matched route ladder is the next performance test; community values are not promoted into guide-owned headlines.
- **Selected public-state checks:** the validator checks evidence-review age, required text fragments on named local pages, coverage arithmetic and declared affiliate-registry state. It does not prove all numbers or prose are synchronized, absence of undisclosed links, rendered website correctness or deployed-site freshness. Scheduled validation is not a substitute for claim/source review.
- **Buyer, contributor, and vendor routes tightened:** the protected SEO/hook introduction now leads directly into audience-specific decisions; a dedicated Qwen web page and share card, current responsible-share copy, current traction evidence, contribution guardrails, and explicit affiliate-ranking firewall remove ambiguity without turning the README into an advertisement.
- **mottledMantis' Gemma row fully imported:** preserved the issue CSV and provenance, added the stock b9235 GMKtec result (1209.08 pp512 / 53.02 tg128) to community data, benchmarks, current-model guidance, contributor credit, and the system matrix. Decode is in the same practical band as the newer 54.18-55.45 t/s Beelink controls; unmatched model bytes/hash, build, Mesa, mmap, repeats, and host state prevent an OEM ranking.
- **Qwen3.8 evidence split sharpened:** the measured Ollama 0.32.13 Beelink route remains the buyer baseline through 50,059 prompt tokens. A corrected 96GB GMKtec public package adds 13/13 exact retrieval up to a 261,130-token needle and a 6/6 image pilot, proving 262K-class operation can work while remaining an advanced patched-HIP route.
- **HIP correctness warning corrected:** the earlier b10046 result is now scoped to small-model full-UMA allocation evidence. Open `llama.cpp` issue #26209 and PR #25863 make a stock b10622-versus-fix exact-output A/B the highest-priority runtime test before long-context, vision, or multi-slot HIP guidance is promoted.
- **Runtime targets refreshed:** `llama.cpp` v0.3.0 / b10622 and Ollama 0.32.15 are current checked releases, not locally qualified replacements. The Ollama qualification now includes the reported Qwen3.8 Anthropic-compatible `xhigh` failure mode.
- **Community map expanded to 13 systems/sources and 10 contributors:** the Kyanite Labs GMKtec evidence package is counted separately from first-party and other GMKtec owner rows.

### 2026-08-21 -- Second GTR9 Pro Reproduction And -ub Clamp Finding

- **Community map expanded to 12 systems/sources and 9 contributors:** Ornery_Specialist_83 independently reproduced the first-party Beelink Qwen3.6 ~62-63 t/s figure on a second GTR9 Pro unit and documented the silent `llama.cpp` `-ub > -b` clamp (+28.9% pp512 after correction) plus a measured stock-Mesa-to-kisak uplift (+16.9% pp512). Added to the rules of thumb, troubleshooting, community results, and the evidence matrix.

### 2026-07-27 -- Buyer Price Snapshot Refresh

- **Official storefronts rechecked:** the buyer table now records the displayed configuration, price, and availability state for GMKtec, Bosgame, Framework, Beelink, Corsair, Minisforum, Nimo, and HP. GMKtec's official EU listing is recorded separately because its 128GB price and availability differ materially from the US listing. The configuration-level source, price, and fulfillment state are preserved in [`data/buyer_price_snapshot_2026-07-27.csv`](data/buyer_price_snapshot_2026-07-27.csv). The dated snapshot is deliberately not a tax-, shipping-, coupon-, or regional-cart quote.
- **Material changes reflected:** Beelink's listed 128GB+2TB price is now $4,349 and remains pre-sale with a stated 35-day ship window; Corsair's listed 128GB/4TB price is $3,399.99 and currently out of stock; and Minisforum's listed 128GB+2TB Max AI Compute Edition price is $3,639 with mid-August estimated shipping. The current Beelink value is also used in the hardware comparison and break-even examples.

### 2026-07-25 -- Current Runtime, Lightweight Vision, Speech, And Retrieval

- **Ollama 0.32.3 isolated qualification passed:** same-cache Qwen3.6 measured **73.13 t/s** versus **73.20 t/s** on 0.31.2 with exact outputs. Qwen2.5-VL fully offloaded to the iGPU, read the test image correctly, and repeated after process restart. The installed 0.31.2 service remains the default until current 0.32.5 passes a normal package upgrade and full-host reboot.
- **Official `llama.cpp` b10107 capability routes added:** LFM2.5-VL 1.6B correctly read the guide image and Qwen3-ASR 0.6B transcribed a short known English sample. Both reproduced exactly after a fresh process. These are scoped function/restart smokes, not broad vision or speech-quality benchmarks.
- **Modern local embedding route added:** Llama Nemotron Embed 1B v2 ranked a relevant Strix Halo UMA passage above an unrelated passage, returned 2048-dimensional embeddings, and reproduced the exact vector offline. The measured route used CPU and remains a tiny retrieval sanity check rather than multilingual-corpus or ROCm evidence.
- **PR #25666 independently checked:** the Qwen3.6 MTP stock-versus-PR A/B preserved exact generated outputs and **80.187%** draft acceptance. Warm repeats were only **0.55%** faster on the PR head, so the result is recorded as correctness/no-regression evidence rather than a performance headline.

### 2026-07-21 -- Corsair Thermal/SCLK Evidence And Fan-Control Correction

- **Strict three-system campaign imported:** Fail-Safe's matched Corsair AI Workstation 300 sweep now has normalized CSV rows, two generated charts, a complete raw bundle, analyzer, contamination checks, cap/reset harness, and bounded stock controls.
- **Scoped buyer guidance:** 2400 MHz was the best measured conservative tradeoff on this fleet; moving to 2600 MHz added 6.39% prompt throughput and 0.87% generation while mean AMDGPU socket power increased 21.70%. This is not a universal cap recommendation.
- **Root-cause framing corrected:** historical logs showed missing `ec_su_axb35` modules and failed dependent services after kernel updates on two systems. The guide records this as a plausible major confounder, keeps the root cause unresolved, and tracks the then-open fan-reset patch (merged August 20; installed-version qualification remains separate).

### 2026-07-16 -- Current Runtime, Frontier Capacity, And ROCm 7.14

- **Current direct capacity:** DeepSeek V4 Flash 284B `UD-IQ2_XXS` loaded and generated from a pinned 90.86GB ordinary GGUF on official `llama.cpp` b10034 at **155.64 pp512 / 13.27 tg128**. A deterministic smoke answered correctly; this remains low-bit capacity/current-model evidence rather than a speed or broad quality recommendation.
- **Current agent/server route:** Step 3.7 Flash 198B-A11B ROCmFPX Q3 plus its Q8 MTP draft measured **34.50 t/s at 4K** and **33.83 t/s at 16K**, passed a native tool call, and allocated 256K context on one 128GB Beelink.
- **ROCm 7.14 workaround reproduced:** in the pinned official ROCm 7.14 / PyTorch 2.11 / vLLM image, enabling hipBLASLt improved Qwen3-0.6B FP16 aggregate throughput by **40.50% / 38.96% / 41.54%** at concurrency 8/9/16. Concurrency 1 was unchanged and 4 was slightly slower, so this is a batch-8+ server profile rather than a universal tuning rule.
- **HIP integrated-host-buffer allocation reproduced (historical scope):** official `llama.cpp` b10046 detected the full Strix Halo UMA pool and allocated `ROCm_Host` model/output/compute buffers without a gfx-version override. The 2026-08-25 recheck limits this to small-model allocation/setup evidence because later upstream long-context/multimodal correctness reports were outside this smoke's coverage.
- **July runtime checks:** b10034 showed a drop on two model shapes ([December update for Qwen3-Coder](MOE_CONCURRENCY.md)). A same-cache Ollama 0.31.1/0.31.2/0.32.0 comparison found no material version regression; current Nemotron Omni, Cascade, AgentWorld, Audex, and CHADROCK routes were also rechecked with scoped evidence.

### 2026-07-06 -- b9888 Vulkan Sentinel And DeepSeek V4 Flash Route Triage

- **Official b9888 Vulkan sentinel checked:** Qwen3-Coder 30B-A3B `Q4_K_S` measured **1404.73 pp512 / 98.12 tg128 r50** on b9888 with the b9851/b9859-matching command shape, and **98.59 t/s** generation-only. `UD-Q4_K_XL` measured **1410.82 pp512 / 96.53 tg128 r5**.
- **Claim boundary preserved:** b9888 is the latest official `llama.cpp` runtime control, but it does not replace the stronger b9851 Qwen3-Coder **100.99 t/s** speed-first headline.
- **DeepSeek V4 Flash route triaged again:** current routes include very large ordinary GGUF artifacts, a 92.8GiB `IQ2_M` GGUF candidate whose download was too slow to complete in this pass, and a smaller 46.98GiB REAP route that needs a separate ds4 runtime. No local pass/fail or speed claim is published yet.

### 2026-07-02 -- Ollama 0.31.1 Buyer Path And b9859 Runtime Control

- **Ollama easy-path sanity check updated:** a user-local Ollama 0.31.1 binary on port 11435 measured **71.82 t/s** warm API generation mean on `qwen3.6:35b-a3b`, with a 71.62-72.05 t/s warm range after one cold run. This is Ollama API / buyer-path evidence, not direct `llama-bench`.
- **Important setup fix:** current Ollama builds can drop the Strix Halo iGPU during GPU discovery unless `OLLAMA_IGPU_ENABLE=1` is set. The setup script and README environment guidance now include that variable.
- **Official b9859 Vulkan sentinel checked:** Qwen3-Coder 30B-A3B `Q4_K_S` measured **1413.38 pp512 / 98.48 tg128 r50** on b9859 with the b9851-matching command shape, and **99.09 t/s** generation-only. `UD-Q4_K_XL` measured **1411.76 pp512 / 97.01 tg128 r5**; Gemma 4 26B-A4B `UD-Q4_K_M` measured **1323.39 pp512 / 54.18 tg128 r5**.
- **Claim boundary preserved:** b9859 is a useful current-runtime control, but it does not replace the stronger b9851 Qwen3-Coder **100.99 t/s** speed-first headline.

### 2026-07-01 -- Corsair MiMo V2.5 Capacity Evidence

- **Fail-Safe added a Corsair MiMo V2.5 capacity row:** issue #26 reports MiMo-V2.5 `UD-IQ2_M`, described by `llama-bench` as `mimo2 310B.A15B IQ2_M - 2.7 bpw`, on Corsair AI Workstation 300 `ai-2` with Fedora 44, kernel 7.0.12, Mesa RADV 25.3.6 inside the kyuz0 Vulkan container, and IOMMU off.
- **Claim boundary preserved:** the pasted CSV row is **30.65 pp512** with `n_gen=0`, so this guide treats it as prompt-processing capacity evidence, not as a tg128/generation headline.
- **Vendor/buyer value:** the row includes wall-power/GPU telemetry: Home Assistant wall power 29.7-162.4 W with a 114.14 W mean, GPU edge 40-75 C, and GPU socket power 14.098-104.021 W with a 70.92 W mean. This strengthens the Corsair evidence layer beyond Qwen speed rows.

### 2026-06-30 -- b9851 Qwen3-Coder Direct 100 t/s And Minix ER939 Community Row

- **Qwen3-Coder direct speed-first row crossed 100 t/s:** the exact `Q4_K_S` Qwen3-Coder 30B-A3B file measured **1423.05 pp512 / 100.99 tg128 r50** on the official `llama.cpp` b9851 Ubuntu Vulkan release binary with explicit `-dev Vulkan0`. This is direct `llama-bench` evidence, not MTP/server speculation. The older b9179 strict-clean **98.51 t/s** row remains preserved as historical context.
- **Balanced Qwen3-Coder latest-build control improved:** `UD-Q4_K_XL` measured **1416.79 pp512 / 99.55 tg128 r5** on b9851. Treat this as a short latest-build control unless a longer repeat is needed.
- **Gemma direct control stayed secondary:** Gemma 4 26B-A4B `UD-Q4_K_M` measured **1326.52 pp512 / 55.45 tg128 r5** on b9851, so the existing Gemma 4 26B-A4B QAT MTP route remains the useful high-throughput Gemma path.

- **Community map expanded to 11 systems/sources:** papagenic contributed a Minix Elite ER939 Ai Ollama 0.30.10 report for `qwen3.6:35b-a3b` on Ubuntu 26.04, kernel 7.0.0-22, Mesa 26.1.3, BIOS UMA 1G, and IOMMU disabled.
- **Claim boundary preserved:** the row is useful buyer-path evidence for Minix/Ollama/Ubuntu 26.04, but it is not a direct `llama-bench` headline because backend/Vulkan ICD, script details, repeats, and warm/cold state are not yet confirmed.
- **Public traction snapshot refreshed:** the guide reached **192 GitHub stars**, **9 forks**, and **4 watchers** in the 2026-07-02 GitHub API snapshot. This remains a small-niche demand signal; the main value is still reproducible public evidence that reduces buyer setup friction.
- **Runtime watchlist refreshed:** the `llama.cpp` b9851 sentinel is now measured; the later 2026-07-02 check separately measured `llama.cpp` b9859 and a user-local Ollama 0.31.1 sanity path.

### 2026-06-21 -- Traction Snapshot And ROCmFP4 Watch Lane

- **Public traction snapshot refreshed:** the guide reached **160+ GitHub stars** and **10 Strix Halo-class systems represented** in the 2026-06-21 snapshot. This is a small-niche demand signal; the main vendor value remains reproducible public evidence that reduces buyer setup friction.
- **ROCmFP4 / CHADROCK advanced lane added:** [`ROCMFP4_CHADROCK.md`](ROCMFP4_CHADROCK.md) tracks the `rocmfp4-llama` / tuned-GGUF route separately from the beginner Vulkan/RADV/Ollama path and from first-party direct `llama-bench` headline rows.
- **ROCmFP4 Crown Halo smoke added:** the `jcbtc/qwen3.6-35b-a3b-crown-halo-mtp-dynamic` artifact now has first-party Beelink load/API/MTP smoke evidence. It runs, but the high-speed community dynamic-MTP band is not yet reproduced on this HIP-only Beelink route.
- **CHADROCK ACE/SABER stability profile added:** the `jcbtc/chadrock-35b-ace-saber-rocmfp4-mtp` artifact loads and serves on the guide's Beelink/RADV path with the pinned `ciru-ai/ROCmFPX` runner. The exact 3946-token reference profile averaged 141.37 t/s over three gen512 repeats at 100% draft acceptance; 1K/8K/16K profiles measured 78.00/83.85/107.23 t/s. This is strong advanced-lane evidence and practical acceptance guidance, but still separate from direct `llama-bench` rows.
- **Nemotron 3 Nano Omni b9747 smoke added:** `unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF` `MXFP4_MOE` loads and runs directly on the official `llama.cpp` b9747 Vulkan binary at 1277.60 pp512 / 56.56 tg128. This is current NVIDIA Omni/FP4 support evidence, not a new speed headline.
- **Current model watchlist refreshed:** Kimi-K2.7-Code, GLM-5.2, MiniMax-M3, Nemotron 3 Nano Omni NVFP4/MXFP4, DeepSeek V4 Flash REAP, `llama.cpp` b9747, and Ollama 0.30.10 were triaged for practical guide value.

### 2026-06-14 -- Ciru-ai EVO-X2 NixOS / NPU / ROCmFP4 Artifact

- **GMKtec EVO-X2 NixOS evidence package linked:** ciru-ai published a public artifact for GMKtec EVO-X2 / NixOS / IOMMU-on / NPU-aware Strix Halo benchmarking, including sanitized CSV/SQLite exports and a compact public metrics index.
- **NPU sidecar evidence added:** the artifact reports +3.29% main 64k iGPU workload latency with concurrent NPU load versus +68.96% with a comparable iGPU auxiliary load, plus FastFlowLM-NPU LFM2.5 1.2B at 32k around 1646 prompt tok/s and 38.18 decode tok/s.
- **ROCmFP4 and quality-eval context added:** selected Chadrock/Qwopus/Qwen3.6/Gemma/CrownV7 rows are linked as community tuned-route evidence with quality metrics. These are not first-party Beelink direct `llama-bench` headlines.

### 2026-06-12 -- Gemma 4 QAT MTP Repeat And Guide Freshness

- **Gemma 4 26B-A4B QAT MTP repeat documented:** the matched-head `llama-server` route measured **102.69 t/s** cold, **107.42 t/s** with only T3 left among known local services, and **110.00 t/s** as the best repeat on `ac4cddeb0`. This is server/speculative evidence, not a direct `llama-bench` replacement.
- **Current setup routing improved:** the README now sends new users to `setup.sh` first, then Ollama/Open WebUI for local chat, and only then to direct `llama.cpp`, MTP, Lemonade, or ROCm/vLLM paths when they need benchmark or server control.
- **Community Beelink CachyOS ROCm/ZenDNN row added:** devoidfury contributed a second Beelink owner stack with CachyOS, kernel 7.0.11, ROCm 7.2.4, local ZenDNN, and Qwen3.6 27B MTP `UD-Q6_K_XL`. ROCm roughly doubled pp5000 versus Vulkan on that setup while decode stayed around 8 t/s, making it backend-crossover evidence rather than a decode headline.

### 2026-06-11 -- Latest ac4cddeb0 Controls And Gemma QAT Route

- **Latest-control rows added:** Qwen3-30B-A3B-Instruct-2507 stayed above 100 t/s at **100.38 t/s**, LFM2.5 stayed in the 170 t/s class at **171.17 t/s**, and Nemotron 3 Super stayed in the 18 t/s capacity class at **18.24 t/s**.
- **Gemma 4 QAT direct route added:** Gemma 4 26B-A4B IT QAT `UD-Q4_K_XL` measured **74.80 t/s** direct and became the practical current Google-model row, replacing the older non-QAT Gemma 4 row as the recommendation.
- **Negative/control evidence preserved:** Qwen3.6 27B NVFP4 loaded but was not a speed route on this Vulkan/RADV path, and the MTP smoke result remained too slow to recommend.

### 2026-06-07 -- b9544 Regression Controls

- **No Vulkan/RADV sentinel regression found:** Qwen3-30B-A3B-Instruct-2507 measured **103.18 t/s**, the exact Qwen3-Coder Q4_K_S speed-first file reproduced the 98 t/s class at **98.02 t/s r50** and **98.49 t/s generation-only**, and Qwen3-Coder UD-Q4_K_XL stayed in the 96-97 t/s class.
- **Small-MoE and capacity rows held up:** LFM2.5 measured **176.48 t/s**, and Nemotron 3 Super measured **18.93 t/s** on the b9544 control.

### 2026-06-05 -- Latest/int-dot Scout Rows

- **New speed and capacity scouts added:** LFM2.5 8B-A1B reached **170.02 t/s** generation-only, Nemotron 3 Nano reached **75.97 t/s**, and Nemotron 3 Super 120B-A12B reached **18.43 t/s** direct on one 128GB Strix Halo system.
- **Failure data kept:** DeepSeek V4 Flash and other large-model routes stayed documented as blocked or impractical where model distribution, architecture support, or storage/runtime requirements prevented a clean local benchmark.

### 2026-06-03 -- Nimo AI Mini PC Community Bundle

- **Nimo AI Mini PC evidence added:** boxwrench contributed a Ryzen AI MAX+ 395 / Radeon 8060S / 128GB Nimo bundle in issue #4 with system metadata, reproducibility notes, raw benchmark rows, thermal telemetry, and model-specific follow-ups.
- **Community map now covers 8 systems:** the guide now tracks Beelink first-party data plus three Corsair systems, two GMKtec sources, MS-S1-Max, and Nimo community evidence. This was later expanded to 11 systems/sources with a second Beelink owner stack, ciru-ai's GMKtec EVO-X2 NixOS/NPU artifact, and papagenic's Minix Elite ER939 Ai Ollama report.
- **Large-model buyer context added:** Nimo rows cover Qwen 3.5/3.6 35B, Qwen 122B-class serving, Qwen3-Coder-Next, StepFun Step-3.7-Flash, GPT-OSS/Gemma notes in the raw bundle, and DFlash negative/control evidence. These are community serving/eval rows, not first-party direct `llama-bench` headline claims.
- **Gemma 4 QAT follow-up added:** boxwrench added Gemma 4 12B, 26B-A4B, and 31B QAT Q4_0 rows with matched MTP assistant-head comparisons. The useful lesson is not a homepage headline; it is that matched QAT assistant heads can materially improve single-stream decode and acceptance. Atomic PR #26 later fixed the reported `PARALLEL=2` Gemma 4 MTP crash, so fresh post-merge 2-slot community numbers are now the useful follow-up.
- **Vendor/adoption value improved:** [`COMMUNITY_NIMO.md`](COMMUNITY_NIMO.md) summarizes what the Nimo bundle proves and what it does not prove, so vendors/reviewers can see how additional hardware reduces setup and buyer uncertainty without turning community data into endorsement language.

### 2026-06-02 -- Direct 100 t/s, Windows, And Tuned GMKtec Evidence

- **First local direct 100 t/s row added:** Qwen3-30B-A3B-Instruct-2507 `IQ4_XS` reached **100.04 t/s** tg128 r50 and **1416.03 t/s** pp512 on llama.cpp b9467 / Vulkan/RADV. This is a direct `llama-bench` result, but it is explicitly kept separate from the Qwen3-Coder 98.51 t/s headline and the Qwen3.6 MTP server route.
- **Windows LM Studio evidence added:** bennos1911 contributed a Minisforum MS-S1-Max Windows 11 / LM Studio 0.4.15 / Qwen3.6 Q4_K_M serving report with benchmark script, CSV output, and hardware telemetry. It is documented as Windows-path evidence, not as a same-shape Linux `llama-bench` comparison.
- **Tuned GMKtec 100 t/s report added:** Look_Over_There contributed a Reddit GMKtec EVO-X2 Qwen3-Coder `Q4_K_S` b9467 report where most short-context runs were around **99.90 t/s** and the best observed run reached **100.0 t/s** after about 10 runs. It is explicitly labeled as tuned thermal/power-policy evidence because the system had heatsink repaste, memory-pad reseating, lower reported temperatures, and GPU/CPU high-performance policy.
- **Community signal updated:** community results now include Beelink first-party data plus Corsair, GMKtec, and MS-S1-Max community evidence across Linux Vulkan/RADV, WSL2/HIP, Windows LM Studio, wall-power, RPC, USB4 tuning, and tuned thermal/power-policy reports.

### 2026-06-01 -- Watchlist, Controls, And Sharing Hygiene

- **Upstream watch rechecked:** ROCm production remains **7.2.4**, vLLM has moved to **0.22.1**, and the previous isolated Ollama **0.24.0** check did not change the then-installed Ollama 0.23.1 guidance at that time.
- **No new headline from latest llama.cpp direct reruns:** the 2026-06-01 `de6f727aa` Qwen3-Coder direct check measured **95.55 t/s** tg128 with `mmap=0`, so the direct headline stays at **98.51 t/s** on the b9179 strict-clean speed-first row.
- **Qwen3.6 27B MTP control confirmed:** the latest-build rerun measured **7.61 t/s** without MTP and **14.69 t/s** with MTP, so the official dense 27B Q8_0 route remains useful negative evidence rather than a speed candidate. Details live in [`PERFORMANCE_NOTES.md`](PERFORMANCE_NOTES.md).
- **Community hygiene improved:** responsible-sharing guidance was added to [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SHARE.md`](SHARE.md), and Fail-Safe's `.gitignore` PR added macOS/Windows cache-file ignores for cleaner community contributions.

### 2026-05-27 -- Latest b9360 MTP Breaks 100 t/s Server Average

- **MTP route crossed 100 t/s broad average:** llama.cpp b9360 (`6b4e4bd58`) with Mesa/RADV 26.1.1 pushed Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn to **101.16 t/s** best six-prompt average with `draft-n=2`, `--poll 100`, and `-ub 1024`. Three t16 repeats landed at **101.15 / 101.10 / 101.06 t/s**.
- **At that date, still not a direct 100 t/s claim:** b9360 direct Qwen3-Coder Q4_K_S measured **97.23 tg128**, and UD-Q4_K_XL measured **92.60 tg128**. The Qwen3-Coder direct row remained b9179 Q4_K_S **98.51 t/s** and balanced b9049/b9010 **96-97 t/s** until the later 2026-06-02 guide update added a separate Qwen3-30B-A3B-Instruct-2507 direct 100.04 t/s row.
- Added raw evidence under `data/raw/2026-05-27/latest-llamacpp-b9360/` and updated `BENCHMARKS.md`, `MTP_SPECULATIVE_DECODING.md`, `data/benchmarks.csv`, `data/mtp_speculative.csv`, and `data/headline_claims.csv`.

### 2026-05-26 -- Latest b9334 MTP And Direct Rerun

- **MTP route improved again:** llama.cpp b9334 (`192d8ae`) with Mesa/RADV 26.1.1 raised the local Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn six-prompt average to **98.57 t/s** with `draft-n=3`; the best b9334 prompt reached **116.75 t/s**.
- **At that point, still not a broad 100 t/s claim:** repeated b9334 MTP runs landed around **97.76-98.57 t/s** depending on thread/poll settings. This was close and valuable, but later got superseded by the b9360 `-ub 1024` MTP rerun.
- **Direct latest-stack check stayed below the headline:** llama.cpp b9334 direct Qwen3-Coder Q4_K_S measured **96.27 tg128**, and UD-Q4_K_XL measured **94.15 tg128**. The existing direct headline remains the b9179 Q4_K_S **98.51 t/s** strict-clean row and the balanced b9049/b9010 **96-97 t/s** UD row.
- Added raw evidence under `data/raw/2026-05-26/latest-llamacpp-b9334/` and updated `BENCHMARKS.md`, `MTP_SPECULATIVE_DECODING.md`, `data/benchmarks.csv`, `data/mtp_speculative.csv`, and `data/headline_claims.csv`.

### 2026-05-26 -- GMKtec Qwen3-Coder Full Follow-Up

- **GMKtec Qwen3-Coder full row:** mottledMantis added the requested full `pp512/tg128` Qwen3-Coder 30B-A3B UD-Q4_K_XL b9235 run on GMKtec EVO-X2: **1157.29 pp512 / 91.40 tg128**.
- **Command-shape caveat preserved:** the full row used `-b 512 -ub 512`, `flash_attn=0`, and `use_mmap=1`, so it is documented as portability and flag-sensitivity evidence, not as an apples-to-apples replacement for the Beelink headline row.
- Added the raw CSV under `data/raw/2026-05-19/community-gmktec-qwen-coder-issue17/` and updated `COMMUNITY_RESULTS.md`, `CONTRIBUTORS.md`, `BENCHMARKS.md`, `SHARE.md`, and `data/community_results.csv`.

### 2026-05-20 -- GMKtec MTP And Qwen3-Coder Community Follow-Up

- **GMKtec MTP reproduction:** mottledMantis reproduced the exact Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn route from the guide on a GMKtec EVO-X2 with Ubuntu 26.04, kernel 7.0.0-15, Mesa RADV 26.0.3, and llama.cpp b9235. `draft-n=2` averaged **93.29 t/s** over six prompts, slightly above the local Beelink b9235 92.30 t/s row. This strengthens the MTP route but still is not a broad 100 t/s claim.
- **GMKtec Qwen3-Coder baseline:** the same contributor added a Qwen3-Coder 30B-A3B UD-Q4_K_XL b9235 generation-only row at **92.11 t/s**. This is lower than the Beelink/Corsair b9049 rows, but useful as a GMKtec/latest-stack baseline and as evidence that build/model/source/host-state details matter.
- Added raw community artifacts under `data/raw/2026-05-19/community-gmktec-*`, updated `COMMUNITY_RESULTS.md`, `data/community_results.csv`, and `data/mtp_speculative.csv`.

### 2026-05-19 -- Latest llama.cpp MTP Rerun

- **Latest MTP master rerun at the time:** llama.cpp b9235 (`d14ce3dab`) raised the Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn six-prompt average to **92.30 t/s** with `draft-n=3`. The fastest prompt in this rerun was **109.21 t/s**; the older b9187 sweep held the best single-prompt MTP result at **110.61 t/s** until the later b9334 rerun.
- **Official 27B MTP Q8_0 checked:** `ggml-org/Qwen3.6-27B-MTP-GGUF` was tested on the same b9235 Vulkan/RADV stack. It reached **7.74 t/s** without MTP and **14.59 t/s** with the best MTP setting, making it a useful negative result rather than a speed/headline candidate.
- Added raw evidence under `data/raw/2026-05-19/` and updated the MTP CSV/claim index.

### 2026-05-17 -- MTP, Wall Power, And Community Flow

- **MTP speculative decoding documented:** Qwen3.6 35B-A3B MTP IQ4_XS-Q8nextn reached **90.80 t/s** average over six `llama-server` prompts and **110.61 t/s** on the best prompt. This is a server/speculative result, not a replacement for the direct `llama-bench` headline and not a broad 100 t/s average.
- **Qwen3-Coder ngram server route checked:** Qwen3-Coder Q4_K_S with `llama-server` ngram speculation reached **95.21 t/s** average, below the direct 98.51 t/s speed-first headline.
- **Community wall-power cross-section added:** Fail-Safe's Corsair AI Workstation 300 power data now covers Qwen3-Coder, Qwen3.6, gpt-oss-120b, and Qwen3-Coder-Next, with sustained generation rows from about **137-174 W** and **1.6-3.4 J/token**.
- **Contribution flow tightened:** `CONTRIBUTING.md` and the benchmark/power issue templates now ask for the metadata needed to turn community reports into structured evidence.
- Added raw evidence under `data/raw/2026-05-17/` and `data/raw/2026-05-10/community-power-issue6/`.

### 2026-05-16 -- Latest-Stack b9172 Spot Check

- **Qwen3-Next 80B improved:** llama.cpp b9172 with Vulkan/RADV confirmed **59.06 t/s** tg128 and **751.70 pp512**, replacing the old 54.92 t/s b8933 row as the historical May 80B Qwen-family result.
- **Qwen3-Coder speed-first peak:** b9179 plus Q4_K_S confirmed **98.51 t/s** r50 after fixing the `tuned`/`power-profiles-daemon` conflict and pausing benchmark noise. This is a speed-first quant row, not the balanced UD default.
- **No main headline speedup from b9172:** Qwen3-Coder UD, Qwen3.6, and gpt-oss-120b did not beat the current b9049/b9010 balanced headline rows.
- **Ollama 0.24.0 isolated check:** Qwen3.6 measured **49.05 t/s** warm generation, effectively identical to the same-prompt Ollama 0.23.1 control at **49.09 t/s**.
- **ROCm nuance confirmed again:** Lemonade ROCm b1259 won Qwen3-Next pp512 (**800.38** vs Vulkan **751.70**), but Vulkan/RADV won tg128 (**59.06** vs ROCm **49.57**). The guide now avoids "RADV wins everything" wording and keeps the beginner rule focused on generation-heavy GGUF chat/coding.
- Added raw evidence under `data/raw/2026-05-16/`.

### 2026-05-07 -- Latest-Stack Rerun

- **llama.cpp b9049 rerun:** Qwen3-Coder 30B-A3B measured **96.76 t/s** generation in the max-performance guide-flags confirmation; Qwen3.6 35B-A3B measured **62.56 t/s** on the balanced UD row and **81.30 t/s** on the speed-first Q4_0 row.
- **Ollama upgraded to 0.23.1:** Qwen3.6 API warm average remained **50.51 t/s**, matching the 0.21.2 baseline.
- **gpt-oss-120b local check:** ggml-org MXFP4 split GGUF loaded locally and measured **55.57 t/s** tg128, **726.99 t/s** pp512, and prompt processing through 65K tokens via llama.cpp b9049 Vulkan/RADV.
- **HIP/Vulkan workload split added:** local spot check shows HIP winning pp16384 and Vulkan winning tg128 on both Qwen3.6 and Qwen3-Coder rows; see [`BACKEND_CROSSOVER.md`](BACKEND_CROSSOVER.md).
- **ROCm/vLLM bugwatch added:** current upstream ROCm/vLLM release and issue status moved to [`ROCM_VLLM_BUGWATCH.md`](ROCM_VLLM_BUGWATCH.md).
- **Headline range tightened:** current direct llama.cpp headline range became **63-97 t/s** for the balanced rows. The previous b9010 Qwen3-Coder peak of **97.24 t/s** remains in the data as historical evidence, and Qwen3.6 added an **81.30 t/s** speed-first quant row.
- Added clean raw evidence under `data/raw/2026-05-07/latest-stack-rerun/clean-b9049-rerun/`.

### 2026-05-03 -- Controlled Qwen3-Coder Headline Rerun

- **Qwen3-Coder 30B-A3B benchmark updated:** controlled b9010 Vulkan RADV rerun averaged **97.24 t/s** generation and 1346 pp512 across two separate `-r 20` runs.
- **Qwen3.6 UD rerun:** controlled b9010 Vulkan RADV rerun averaged **63.06 t/s** generation and 1109 pp512 across two separate `-r 20` runs. The old "UD costs 13%" warning was not reproduced on the current stack.
- **Ollama Qwen3.6 rerun:** controlled API test averaged **50.5 t/s** warm generation across 10 runs, replacing the older 45-46 t/s easy-path claim. Current Qwen3.6 Ollama overhead is about 20-21%, not ~30%.
- **Multi-user Qwen3.6 serving:** `llama-server` continuous batching reached **162 t/s aggregate** at `-np 8` with ~0.31 s TTFT, then plateaued at 166 t/s at `-np 16`.
- **Multi-user Qwen3-Coder serving:** `llama-server` continuous batching reached **173 t/s aggregate** at `-np 8`; `-np 16` regressed to 130 t/s aggregate.
- **Local long-context prompt scaling:** Qwen3.6 processed 64K prompts at **740 t/s** and Qwen3-Next 80B processed 64K prompts at **544 t/s** on Vulkan RADV.
- **Filled-KV decode:** Qwen3.6 generated **41.4 t/s after a 64K f16 prompt**; q4_0 KV raised decode to **51.3 t/s** but increased total request time from 73.5 s to 90.0 s because prompt ingest slowed.
- **128K filled-KV decode:** Qwen3.6 generated **32.2 t/s after 128K** and Qwen3-Next 80B generated **29.1 t/s after 128K**, both without truncation.
- **Real-corpus 64K check:** using this guide's own documentation as the prompt, Qwen3.6 decoded at **40.8 t/s after ~65K tokens** and Qwen3-Next 80B at **37.8 t/s after ~64K tokens**. Prompt ingest was slower than synthetic prompts, but decode-after-fill barely changed.
- **ROCm HIP spot check:** current local HIP b8460 path is usable with the HSA override, but remains behind Vulkan for short-context tg: Qwen3.6 **52.7 t/s** and Qwen3-Coder **73.7 t/s**.
- At that point, the headline range moved from **65-87 t/s** to **65-97 t/s**. This was later tightened to **63-97 t/s** for balanced rows in the 2026-05-07 rerun, extended to **63-98.5 t/s** by the 2026-05-16 Qwen3-Coder speed-first Q4_K_S row, extended with a separate **100.04 t/s** Qwen3-30B-A3B-Instruct-2507 IQ4_XS direct row on 2026-06-02, and later lifted to **101.0 t/s** for Qwen3-Coder Q4_K_S on official b9851. The previous 87.11 t/s result remains in `data/benchmarks.csv` as historical-local data.
- Added raw benchmark output under `data/raw/2026-05-03/` so the new headline can be audited.

### 2026-05-01 -- Price Audit + Documentation Reconciliation

- **Beelink price audit:** The official GTR9 Pro page now lists the 128GB+2TB variant at **$4,399** with a $4,699 compare-at price. Earlier snapshots and checkout prices were substantially lower, so the guide no longer uses the old lower Beelink figure as a headline claim.
- Removed stale "Strix Halo is much cheaper than DGX Spark" wording. At the current Beelink official price, the gap to DGX Spark is only about $300, while lower-priced Strix Halo systems still exist.
- Updated cost, hardware comparison, buying guide, and Mac Studio FAQ language so price-sensitive claims are clearly date-bound.

### 2026-04-26 -- April Update + Qwen3.6 + Qwen3-Next 80B Benchmarks

- **AMDVLK ICD hijacking discovered:** All "pp regression" findings (b8460 vs b8933, Mesa 26.0.2 vs 26.0.5) were caused by AMDVLK's `/etc/vulkan/icd.d/amd_icd64.json` silently overriding RADV. No actual regression exists. [Corrected on #22375](https://github.com/ggml-org/llama.cpp/issues/22375). All benchmarks re-verified on actual RADV
- **Qwen3.6-35B-A3B benchmark:** **64 t/s** tg, 1064 pp512 via Vulkan RADV. Drop-in replacement for Qwen3.5 with better coding/reasoning quality, identical speed. The old UD-Q4_K_M penalty note is superseded by the May 2026 controlled rerun.
- **Qwen3-Next 80B-A3B benchmark:** **55 t/s** tg, 657 pp512 via Vulkan RADV (b8933). 80B MoE (3B active) with 256K context window. The separate Qwen3-Coder-Next 80B-A3B MoE row measured 38 t/s (architecture label corrected September 5)
- **Gemma 4 26B-A4B benchmark:** 48.5 t/s tg, 1142 pp512 via Vulkan RADV (b8933). Included a KV-cache warning; September 2026 correction: the external ~3.5× KL ratio compares Gemma 26B with Gemma 31B, not Qwen or downstream task-quality loss.
- **Llama 4 Scout 109B benchmark:** 18.3 t/s tg, 331 pp512 via Vulkan RADV (b8933). 109B parameter model running on a mini PC; this artifact exceeds 24GB VRAM without offload
- Merged PR #1: vulkan-tools install check in setup.sh (thanks @ignasivt)
- Updated April price snapshot for Beelink, Corsair, and GMKtec; superseded by the May 1 price audit above
- Added linux-firmware-20251125 source attribution and downgrade instructions
- Added Ubuntu 26.04 LTS note (Wayland-only, testing in progress)
- **Ollama upgraded to 0.21.2:** FA now enabled by default. Original Qwen3.6 via Ollama result was 45.5 t/s; superseded by the May 2026 controlled 50.5 t/s rerun.
- **Ollama ROCm confirmed working** on gfx1151 with `HSA_OVERRIDE_GFX_VERSION=11.5.1` (Ollama 0.20.4). Benchmarked: 42.4 t/s tg vs Vulkan's 46.6 t/s (-9%). Vulkan still recommended for speed

### 2026-03-21 -- Performance Breakthrough + Beginner Content

**Performance discoveries:**
- llama.cpp b8298 to b8460 = +25% tg and +24% pp on MoE models (52 to 65 t/s tg, 868 to 1080 pp512)
  - Key PRs: #19625 (FA refactor), #20551 (graphics queue), #20334 (GDN shader)
  - +25% breaks down as ~14% generic (both backends got this) + ~11% Vulkan-specific
  - Dense models show <2% change (already at bandwidth ceiling)
- RADV now beats AMDVLK on both pp AND tg with latest build (old AMDVLK tg advantage gone)
- Exceeded theoretical tg ceiling: measured 65 t/s vs calculated max of ~57 t/s. The standard formula (bandwidth / active_model_size) underestimates MoE performance because it ignores caching and memory access optimizations in newer llama.cpp builds. The real ceiling is a moving target.
- RADV now beats ROCm on both pp (1080 vs 1047) and tg (65 vs 55) on same b8460 build
- ROCm works on kernel 6.19.4 with `HSA_OVERRIDE_GFX_VERSION=11.5.1` + `HSA_ENABLE_SDMA=0`
- ROCm b8460 got +14% tg from generic improvements (47.87 to 54.67)
- Batch/ubatch sweep: default 512 is optimal, no tuning headroom left

**New benchmarks:**
- Llama 3.1 70B (4.8 t/s, 94% of theoretical ceiling, doesn't fit on RTX 4090)
- Qwen3-Coder-30B UD-Q4_K_XL (87 t/s tg via RADV, superseded by the May 2026 97 t/s controlled rerun)
- Qwen3-0.6B (266 t/s tg, 13,112 pp512)
- Extended context scaling (pp flat from 512 to 8K, only 3% drop)

**Beginner content:**
- Ollama vs llama.cpp FAQ with browser analogy and llama-server setup
- Model recommendation guide (10 use cases)
- Cost comparison (local vs cloud with break-even analysis)
- Buying guide (7 systems with a historical March 2026 price snapshot and Beelink board/NIC revision guidance)
- Glossary (20+ terms for beginners)
- FAQ (8 common questions)
- Use cases (Claude Code, Cursor, RAG, image gen, TTS)
- Windows vs Linux comparison

**Infrastructure:**
- One-command setup script (`setup.sh`)
- Auto-update script for llama.cpp (`update-and-build.sh`)
- CONTRIBUTING.md and initial GitHub issue templates; expanded in later May updates for benchmarks, power reports, model requests, bugs, suggestions, and impersonation/security reports
- Historical launch release v1.0.0; current release history is preserved on the [GitHub Releases page](https://github.com/hogeheer499-commits/strix-halo-guide/releases).
- 19 topics for discoverability
- GitHub stars + last-commit badges

**Fixes:**
- At that time, prices were verified against current retail (March 2026 snapshot)
- Historical DGX Spark wording called the comparison apples-to-apples; September correction: exact artifact/backend/cache/workload matching was not established (see Hardware Comparison)
- Fixed 12 outdated "ROCm broken on 6.19.x" references
- A low BIOS UMA reserve is mandatory, not just speed-neutral: use 512MB if available, but 2GB is fine when that is the vendor minimum
- Vulkan Driver Comparison updated with b8460 data
- RADV_PERFTEST env vars (cswave32, nogttspill) tested and found to be -10% slower. Don't use.
- Posted findings on [llama.cpp Vulkan discussion](https://github.com/ggml-org/llama.cpp/discussions/10879#discussioncomment-16235771)

### 2026-03-20 -- Major Rewrite

- Complete rewrite with live benchmarks on current system
- Added: Kernel 6.19.x ROCm fix (HSA_OVERRIDE_GFX_VERSION=11.5.1)
- Added: Mesa 26.0.2 results (+4-5% tg improvement over 26.0.1)
- Added: qwen3-coder:30b-a3b-q8_0 benchmarks (51.4 t/s -- fastest model in that initial run)
- Added: Long context performance data from lhl (Vulkan vs ROCm at 32K)
- Added: rocWMMA status update (upstream broken, lhl's tuned branch works)
- Added: vLLM setup and known issues
- Added: RDMA clustering section
- Added: Kernel/ROCm compatibility matrix
- Added: linux-firmware-20251125 warning
- Added: LLVM compiler regression workaround
- Added: Qwen3.5 ROCm hang bug (ROCm #6027)
- Added: Backend decision guide
- Added: Testing checklist
- Added: Collapsible troubleshooting sections
- Updated: ROCm HIP works on kernel 6.19.4 with HSA override (even +6% faster pp than 6.18.14)
- Updated: All benchmark numbers re-measured
- Updated: Replaced `nano` instructions with `tee` for copy-paste ready commands
- Corrected: rocWMMA is no longer blanket "don't use" -- lhl's tuned branch is best for long context
- Historical benchmark correction: `iommu=pt` did not improve the measured memory-read result; later buyer guidance separated the faster `amd_iommu=off` desktop profile from NPU and mobile-suspend requirements

### Initial Release

- Basic setup guide based on pablo-ross' GMKtec guide
- Ollama Vulkan configuration
- ROCm container setup

---

## Next Useful Tests

These are the highest-value tests to add next, because they answer practical buyer/setup questions that current evidence only partially covers:

- **Lemonade/FastFlowLM NPU on Linux:** the May 16 preflight showed `amdxdna` and `/dev/accel/accel0` (NPU firmware version not recorded), but XRT/FastFlowLM are not installed. Next step is a separate NPU lane. Prerequisites per the FastFlowLM Linux guide (checked 2026-09-25): an IOMMU-on boot profile (the measured desktop host boots with `amd_iommu=off`), the `amdxdna` driver from kernel 7.0 or later or `amdxdna-dkms`, NPU firmware 1.1.0.0 or later (check with `flm validate`), and XRT from `ppa:lemonade-team/stable` (`libxrt-npu2`). Then reboot, run `flm validate`, and test small Qwen/Gemma rows for speed and power.
- **Same-machine Windows native Vulkan/Ollama/LM Studio vs Linux:** Windows LM Studio and WSL2/HIP now have community baselines, but the most useful beginner answer is still a same-machine native Windows app result versus native Linux Vulkan/RADV with the same model and benchmark shape.
- **More GMKtec/Bosgame/Framework native Linux reproductions:** The first GMKtec native result matched within about 2%; more vendors turn the guide from one-machine evidence into a platform map.
- **DeepSeek V4 Flash current route:** the pinned 90.86GB ordinary `UD-IQ2_XXS` GGUF now loads and generates directly on official b10034 at 13.27 tg128 and passes a basic deterministic check. The smaller 46.98GiB REAP route still needs its separate ds4 runtime; future work should compare quality/runtime tradeoffs rather than repeat the resolved ordinary-GGUF load test.
- **Tokens per watt with wall-power data:** Fail-Safe supplied valuable Corsair wall-power telemetry, and this guide now has Beelink amdgpu PPT telemetry. A Beelink wall-meter run would make the efficiency story publishable.
- **NPU/iGPU telemetry tooling:** `xdna-top` and similar tools could make NPU-sidecar and iGPU contention claims easier to verify, but should be documented as instrumentation until they produce measured model rows.
- **Lucebox / DFlash / PFlash:** highest-upside experimental route for 27B long-prompt + generation workloads, but the old preflight lacked a developer toolchain; an isolated HIP toolchain now built the v0.4.1 controls, but this does not qualify Lucebox/DFlash; older rocWMMA design notes are historical after the 2026 upstream removal.
- **vLLM/AWQ/DFlash throughput:** keep this experimental until it has a reproducible OpenAI-compatible server row that competes with `llama-server`/Ollama for a real use case. Plain AWQ smoke works, but it is not the fastest default.
- **Strix Halo successors:** AMD announced the Ryzen AI Max PRO 400 Series (formerly Gorgon Halo) on 2026-05-20. The first PRO 495 systems with 192GB opened for order between 2026-09-28 and 2026-09-30, with shipping from mid-October to November (dated table in the [buyer comparison](https://strixhaloguide.com/best-strix-halo-mini-pc/#ryzen-ai-max-pro-400-systems-checked-2026-09-30), checked 2026-09-30). It is a comparison target, not current setup advice; 192GB configurations are not qualified here and none is measured. Later Medusa Halo / Ryzen AI Max 500 remains a future target (rumored only, not confirmed by AMD).

---

## License

Which terms apply depends on the material itself, not on the file it is in.

- **Code.** The guide's original scripts, tests, templates, configuration, and code examples are under the [MIT License](LICENSE), including commands and scripts embedded in documentation.
- **Text and data.** The guide's original prose, first-party benchmark data, and its selection and arrangement of records, including normalization in CSV and JSON exports, are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([full text](LICENSE-CC-BY-4.0.txt)). This covers the guide's own visual presentation of data in [generated charts](charts/README.md). The source data keeps its own terms. Facts may be used freely wherever no permission is required.
- **Other artwork.** For standalone images such as the site icon and social previews, refer to the terms supplied with the asset or with the revision you obtained.
- **Contributions and external material.** Keep the original terms and credits for community reports and measurements, quotes, third-party code, model cards, copied images, and logos, including material embedded in a guide page, chart, or [raw bundle](data/raw/). Examples include the external rows in [long_context.csv](data/long_context.csv) and [the model export](data/strix_halo_models.json), and [Fail-Safe's original Corsair graph](data/raw/2026-07-18/community-failsafe-corsair-thermal-sclk-issue24/contributor-graph.svg). See the [contributor credits](CONTRIBUTORS.md) and source notes. Trademark rights remain with their holders.

Earlier MIT grants continue to apply to copies received under those terms. The contributions by Tsopic and Martin Kask to the [July 2026 price snapshot](data/buyer_price_snapshot_2026-07-27.csv) and README in [PR #29](https://github.com/hogeheer499-commits/strix-halo-guide/pull/29) retain their original MIT terms. Include the [MIT copyright and permission notice](LICENSE) when redistributing copies or substantial portions of MIT material.

Example attribution for an adapted table of first-party data:

> Adapted from the [backend crossover benchmark data](https://github.com/hogeheer499-commits/strix-halo-guide/blob/main/data/backend_crossover.csv) by Jesse van Dijk ([Strix Halo Guide](https://strixhaloguide.com/)), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: selected rows and rounded throughput to one decimal place.

---

*Found this guide useful? Give it a star on GitHub -- it helps other Strix Halo owners find it. Found something wrong? [Open an issue](https://github.com/hogeheer499-commits/strix-halo-guide/issues/new/choose).*
