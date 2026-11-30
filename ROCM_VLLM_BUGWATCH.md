# ROCm and vLLM Bugwatch

**Latest broad source check: November 29, 2026.** Availability and issue states
describe public sources. Local acceptance keeps its own dates and builds.
[Review scope and gaps](ACTIVE_EVIDENCE_REVIEW_2026-11-29.md).

**September 19 scoped qualification:** [the existing-user runtime result](RUNTIME_QUALIFICATION_2026-09-19.md)
separates the 0.32.15 service/client pass, useful-but-not-default isolated 0.34.2,
and v0.4.1 direct/server/HIP controls. Historical reboot default 0.31.2 and
Qwen3.8-on-0.32.13 measurements remain separate; official Qwen3.8 on the candidate
and a new full-host reboot are not qualified.

Status: September 19 functional update above; historical sections and external issue/release rows retain their own checked dates. A document review does not silently recheck every upstream issue.

This file tracks fast-moving upstream items that affect Strix Halo local AI work. It is intentionally separate from the README so the public guide stays stable even when upstream ROCm/vLLM issues move.

**New-install pin, November 16:** Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested.
[Raw evidence and duplicate-argument boot failure](data/raw/2026-11-16/ollama-upgrade-qualification/).
The older runtime, speed and reboot records below retain their measured versions.

## November 29, 2026 Source Check

| Source | Availability observed November 29 |
| --- | --- |
| [Ollama](https://github.com/ollama/ollama/releases) | Stable 0.40.19, November 26. 0.40.20-rc0 is a prerelease. The 0.40.17 notes list an integrated-GPU Vulkan allocation fix. These builds still need local acceptance. |
| [llama.cpp stable](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.0) and [numbered feed](https://github.com/ggml-org/llama.cpp/releases) | v1.1.0, November 26, and numbered prerelease b12847, November 29, 18:11 UTC. The November 12 b12321 batched sentinel and September 26 b11146 direct rerun answer different questions. |
| [Mesa](https://docs.mesa3d.org/relnotes/26.3.1.html) and [AMD Core SDK](https://rocm.docs.amd.com/en/latest/about/release-notes.html) | Mesa 26.3.1, November 18. AMD's current Core SDK notes cover 10.2.0. The [ROCm repository feed](https://github.com/ROCm/ROCm/releases) separately lists rocm-7.14.0. |
| [Open WebUI](https://github.com/open-webui/open-webui/releases), [Lemonade](https://github.com/lemonade-sdk/lemonade/releases) and [rocm-cli](https://github.com/ROCm/rocm-cli/releases) | Stable releases 0.13.5, v2026.48.3 and v0.3.0, respectively. No new browser, server or packaging qualification. |
| [vLLM](https://github.com/vllm-project/vllm/releases) and [SGLang](https://github.com/sgl-project/sglang/releases) | Stable v0.34.0 and v0.5.23, respectively. No new Strix Halo serving qualification. |

HIP [#26209](https://github.com/ggml-org/llama.cpp/issues/26209) and
[#28211](https://github.com/ggml-org/llama.cpp/issues/28211) are closed as not
planned. The guide has no verified correction for the reported behavior.
Vulkan Q8 [PR #31196](https://github.com/ggml-org/llama.cpp/pull/31196) is open
and unmerged. The [advisory check](SECURITY.md#november-29-2026-advisory-source-check)
records published ranges and limits.

## November 9, 2026 Broad Recheck

Official GitHub release feeds and latest endpoints read with the GitHub API on
November 9; Mesa uses its official release-note site, not an unofficial GitHub
mirror. No software was installed or benchmarked.

| Source | Observed availability | Boundary |
| --- | --- | --- |
| [Ollama releases](https://github.com/ollama/ollama/releases) | Stable **0.40.15**, November 3; 0.40.13 (October 28) added LFM3 on Linux/Windows | Available, not qualified. No prerelease in the ten returned records; not a complete prerelease census. |
| [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) | Latest semantic release **v0.9.0**, November 4; newest numbered entry **b12211**, November 8 16:48 UTC, marked prerelease | Separate release streams; b11146 remains the latest locally measured numbered build. |
| [Lemonade releases](https://github.com/lemonade-sdk/lemonade/releases) | Stable **v2026.45.3**, November 4; candidate-v2026.46.1 is prerelease | Later than the measured Lemonade route; no performance inheritance. |
| [ROCm/ROCm releases](https://github.com/ROCm/ROCm/releases), [Core SDK notes](https://rocm.docs.amd.com/en/latest/about/release-notes.html) | Repository latest is **rocm-7.14.0**, July 16; official docs now describe **Core SDK 10.1.0** | The older repository tag is not the whole SDK release state. Vendor support claims do not qualify this guide's host. |
| [Mesa release notes](https://docs.mesa3d.org/relnotes.html), [26.2.6](https://docs.mesa3d.org/relnotes/26.2.6.html) | **26.2.6**, October 28, latest linked release-note entry | Bug-fix release, not this guide's measured driver or a tested PPA upgrade. |
| [Open WebUI](https://github.com/open-webui/open-webui/releases) | **0.13.3**, November 8 | Not qualified; [advisory coverage limits](SECURITY.md#november-9-2026-recheck) remain. |
| [rocm-cli](https://github.com/ROCm/rocm-cli/releases) | Stable **v0.2.1**, October 29; v0.3.0-rc.1, November 6, prerelease | Not the measured packaging build. |
| [vLLM](https://github.com/vllm-project/vllm/releases), [SGLang](https://github.com/sgl-project/sglang/releases) | vLLM **0.32.0** stable; **0.33.0rc3** is a release candidate by name even though GitHub's prerelease flag is false. SGLang **0.5.23**, November 2 | Availability only, no new gfx1151 correctness or serving acceptance. |

The three statuses in the November 8 table were repeated: #26209 remains closed
as not planned, #28211 remains open, and PR #31196 remains open/unmerged.
[Security sources](SECURITY.md#november-9-2026-recheck) also add new NVD reports
for the older Ollama and llama.cpp pins and repeat the named cache-leak reports.
Other dated issue, community-engine and firmware entries below were not silently
renewed by this check.

## November 8, 2026 Scoped Recheck

Release and status observations only; no runtime was installed or tested.

| Source | Observed state | What it establishes |
| --- | --- | --- |
| [Ollama 0.40.15](https://github.com/ollama/ollama/releases/tag/v0.40.15) | Latest release returned by GitHub; published November 3, 22:52 UTC | Adds MiMo V2.6 support. It does not qualify the new model on Strix Halo or replace the 0.31.2 reboot pin, 0.32.15 existing-service evidence or 0.32.13 Qwen measurement. |
| [Ollama 0.40.13](https://github.com/ollama/ollama/releases/tag/v0.40.13) | Published October 28 | Release notes extend LFM3, including audio/omni, to Linux and Windows. The older macOS-only note no longer describes LFM3 availability in general; these routes remain untested here. |
| [llama.cpp v0.9.0](https://github.com/ggml-org/llama.cpp/releases/tag/v0.9.0) | Latest release returned by GitHub; published November 4, 13:08 UTC | Available test base, not a measured improvement or local qualification. |
| [#26209 Regression after c7d8722: llama-server generates infinite "/" tokens in agent mode](https://github.com/ggml-org/llama.cpp/issues/26209) | **Closed October 16 as not planned** | Closure is not evidence of a correctness fix. Historical results keep their original scope. |
| [#28211 Eval bug: HIP/ROCm on gfx1151, wrong logits triggered by prompts longer than n_ubatch](https://github.com/ggml-org/llama.cpp/issues/28211) | **Open** | An upstream correctness report, not reproduced in this review; retain exact-output controls for the selected build and workload. |
| [#31196 vulkan: reuse Q8_0 weights in MMVQ for 9–16 columns](https://github.com/ggml-org/llama.cpp/pull/31196) | **Open, unmerged** | Proposed code, not a released fix or a measured gain for this guide. |

The [Open WebUI advisory conditions](SECURITY.md#open-webui) were also re-read.
This scoped pass does not renew the broad October 1 evidence review.

## Current Upstream Snapshot

Availability checked September 25, 2026. “Latest available” below is not
“latest measured” or “recommended”: nothing in this table was installed,
measured or qualified on the guide's machine unless a row says so, and release
notes for other GPUs are not `gfx1151` evidence.

| Component | Latest available on 2026-09-25 | Guide status |
| --- | --- | --- |
| `llama.cpp` | Semantic [v0.5.0](https://github.com/ggml-org/llama.cpp/releases/tag/v0.5.0) = b11146 (2026-09-23); latest numbered build b11191 (2026-09-25) | v0.4.1 keeps the scoped September 19 qualification; as of 2026-09-25, b10687 was the latest locally measured numbered sentinel. Update: v0.5.0 (b11146) was measured locally on 2026-09-26 as a controlled re-check on a host that was not fully idle ([BENCHMARKS.md](BENCHMARKS.md)) and is not qualified here; the newest build seen at the 2026-09-30 recheck below, b11265 (2026-09-29), was not measured. v0.5.0 raises the RPC protocol major version to 7, so every RPC node needs a matching build. HIP #28935 (RDNA3.5 MoE tile heuristic, in v0.5.0) and Vulkan #27952 (int8 coopmat1 matmul, merged after v0.5.0 and present in b11191) are test targets, not transferred gains. |
| Ollama | Stable [0.34.4](https://github.com/ollama/ollama/releases/tag/v0.34.4) (bundles llama.cpp b11081); pre-release [0.40.0-rc0](https://github.com/ollama/ollama/releases/tag/v0.40.0-rc0) | 0.31.2 remains the reboot-qualified default and 0.32.13 the Qwen3.8 measurement runtime; 0.34.2 had isolated controls on September 19. 0.34.4 is unqualified; [#17906](https://github.com/ollama/ollama/issues/17906) was still open. |
| vLLM | [0.30.0](https://github.com/vllm-project/vllm/releases/tag/v0.30.0) (published 2026-09-22; TheRock base moved to ROCm 10.0); a community `kyuz0/vllm-therock-gfx1151` tag with vLLM 0.30.0 and ROCm 10.0.0 was pushed 2026-09-23 | Available, unqualified. The measured vLLM lane remains the isolated ROCm 7.14 small-model A/B. Before any 0.30.0 run: the release removes the ROCm fallback from CUDA_VISIBLE_DEVICES to HIP_VISIBLE_DEVICES, so set HIP_VISIBLE_DEVICES explicitly, and it removes the GPTQ activation-ordering kernels including the RDNA3 path (#54809); whether that affects the guide's earlier AWQ smoke is untested. |
| SGLang | [0.5.20](https://github.com/sgl-project/sglang/releases/tag/v0.5.20) (2026-09-18) adds a `gfx1151` Docker image (PR #33939: ROCm 7.2.4, PyTorch 2.9.1, triton attention backend) | Available, unqualified; no local smoke. |
| Lemonade | [v2026.39.1](https://github.com/lemonade-sdk/lemonade/releases/tag/v2026.39.1) (2026-09-23; date-based versions, FastFlowLM 1.0.5, bundled llama.cpp b10825); `llamacpp-rocm` b1332 (2026-09-25, ROCm 10.2.0a nightly) | Available, unqualified. The measured Lemonade concurrency profile remains `llamacpp-rocm` b1259 from 2026-05-05. |
| AMD `rocm-cli` | First stable [v0.1.0](https://github.com/ROCm/rocm-cli/releases) tag on 2026-09-23 | The 2026-08-09 scout binary reported `rocm 0.1.0` but was built from untagged commit `ec2bcb3`, before the stable tag; the PR #177 packaging pass and its caveats stay as measured. The stable tag is not qualified here. |
| ROCm 10.0.0 vendor support scope | AMD [ROCm Core SDK 10.0.0 release notes](https://rocm.docs.amd.com/en/latest/about/release-notes.html) (dated 2026-08-26): Ryzen OS matrix Ubuntu 26.04 GA (7.0 inbox driver), Ubuntu 24.04.4 with the 6.17 OEM kernel, Windows 11 25H2 with Adrenalin 26.8.1; vLLM 0.27.0 validated with `gfx1151` in its target list; SGLang 0.5.15 validated without `gfx1151`; AMD SMI 26.5.0 to 27.0.0 (breaking library version); [TheRock 7.14.1](https://github.com/ROCm/TheRock/releases) quality release 2026-08-31 | Vendor documentation, not local qualification. The guide's measured host (Ubuntu 24.04 with the HWE 7.0 kernel) is outside AMD's listed Ryzen matrix; that is a support-scope fact, not evidence that the host is broken. ROCm 10's Ryzen vLLM/ComfyUI known issue is scoped to `gfx1103`. Vendor uplift claims are not transferred. |

Previous snapshot, checked September 19, 2026: [llama.cpp semantic v0.4.1](https://github.com/ggml-org/llama.cpp/releases/tag/v0.4.1),
[Ollama 0.34.2](https://github.com/ollama/ollama/releases/tag/v0.34.2),
[Lemonade 11.9.0](https://github.com/lemonade-sdk/lemonade/releases/tag/v11.9.0),
[vLLM 0.29.0](https://github.com/vllm-project/vllm/releases/tag/v0.29.0), and
[SGLang 0.5.20](https://github.com/sgl-project/sglang/releases/tag/v0.5.20) are
available. Semantic releases and numbered llama.cpp builds are separate labels.
Availability does not replace the Ollama 0.31.2 reboot-qualified default,
0.32.13 Qwen3.8 measurements or exact older concurrency profiles.

### Historical August 30 Release Triage

The following release descriptions retain what was checked on August 30;
“latest” in this table means that date, not the September snapshot.

| Area | Current status | Why it matters |
|------|----------------|----------------|
| `llama.cpp` release | [`llama.cpp` v0.3.0](https://github.com/ggml-org/llama.cpp/releases/tag/v0.3.0) is the latest semantic release and [b10687](https://github.com/ggml-org/llama.cpp/releases/tag/b10687) the latest numbered build checked; b10330 retains the broader local feature qualification; b10687 has a separate August 30 short Vulkan sentinel/scout in [BENCHMARKS.md](BENCHMARKS.md#2026-08-30-vulkan-sentinel-and-flash-next-scout). | v0.3.0 adds GLM-4.5-Air MTP, DeepSeek 4 tensor-split/multi-sequence fixes, multimodal changes, and slot-fit diagnostics, but none is a transferred `gfx1151` performance/correctness claim. Current HIP integrated-host-buffer correctness remains under an open regression/fix A/B. |
| Ollama release | [`Ollama 0.33.2`](https://github.com/ollama/ollama/releases/tag/v0.33.2) is the latest stable release checked. | The measured Qwen3.8 route remains 0.32.13 and the installed, fully reboot-qualified beginner service remains 0.31.2. Qualify 0.33.2 before upgrading guidance; include native and Anthropic-compatible Qwen3.8 thinking levels because issue #17906 reports an `xhigh` mapping failure. |
| ROCm production release | [`ROCm Core SDK 10.0.0`](https://rocm.docs.amd.com/en/latest/about/release-notes.html) is the latest release checked here on 2026-08-30; its release notes are dated 2026-08-26. [`ROCm 7.14.0`](https://github.com/ROCm/ROCm/releases/tag/rocm-7.14.0), published 2026-07-16, remains the version used by the guide's measured 7.14 rows. | The 10.0 supported-hardware table now includes `gfx1151` under RDNA 3.5 and calls out improved roofline support for `gfx1150`/`gfx1151`/`gfx1152`, but nothing in this guide has installed or qualified ROCm 10.0 locally. |
| ROCm Ryzen AI inference note | ROCm 7.14.0 documents lower-than-expected LLM inference on Ryzen AI MAX / MAX+ with PyTorch earlier than 2.14 in some FP16 vLLM workloads at batch 8+, with `TORCH_BLAS_PREFER_HIPBLASLT=1` as the workaround. | The isolated local A/B reproduced the expected threshold: +40.50%, +38.96%, and +41.54% aggregate throughput at concurrency 8, 9, and 16, with no material gain at 1 and a -0.77% result at 4. This remains an FP16 vLLM rule, not universal llama.cpp or Vulkan tuning. |
| vLLM release | [`vLLM 0.26.0`](https://github.com/vllm-project/vllm/releases/tag/v0.26.0) is the latest normal upstream release checked here. ROCm 7.14.0 validates an older vLLM lane, which is not the same as claiming that upstream 0.26.0 is validated on this machine. | It adds AMD-relevant DeepSeek V4, sparse/prefill, MiniMax-M3, and Qwen MoE work. Use a pinned isolated environment and treat those as test targets, not transferred `gfx1151` gains. |
| SGLang release | [`SGLang 0.5.17`](https://github.com/sgl-project/sglang/releases/tag/v0.5.17) is the latest upstream release checked here. ROCm 7.14.0 validates an older SGLang lane. | Use a pinned isolated smoke before treating the release as a `gfx1151` route. MI350/`gfx950` release evidence does not transfer automatically to Strix Halo. |
| AMD Lemonade release | [`Lemonade v11.8.0`](https://github.com/lemonade-sdk/lemonade/releases/tag/v11.8.0), released 2026-08-27, is the latest release checked here on 2026-08-30. | It adds the experimental `ds4`/DwarfStar backend for DeepSeek V4 Flash on Strix Halo GPUs plus RPG-HaloTales-V2 and Flux-2-Klein catalog entries. The guide has not qualified v11.8.0; its measured Lemonade concurrency profile remains `llamacpp-rocm` b1259 from 2026-05-05. |
| AMD memory controls | [AMD SMI 26.5](https://rocm.docs.amd.com/projects/amdsmi/en/latest/how-to/amdsmi-cli-tool.html) exposes `set --mem-carveout` and `set --gtt` controls. Rechecked 2026-09-25: ROCm Core SDK 10.0.0 ships AMD SMI 27.0.0, and the linked docs now describe 27.0.0. Its `--mem-carveout` prerequisites are Linux 7.0 or later (or a distribution backport), a VBIOS advertising ATCS function 0xA plus IGP info table v2.3, root and a reboot; `--gtt` writes a modprobe file, rebuilds the initramfs when dracut is present and needs a reboot. Support on the Beelink VBIOS has not been checked with `amd-smi static`. | This is the current supported control surface, but it is reboot- and root-sensitive. Keep the guide's measured legacy boot parameters until a reversible local A/B proves support, usable memory, model loading, restart behavior, performance, and rollback. |
| Strix Halo unified memory reporting | [`ROCm/hip#3892`](https://github.com/ROCm/hip/issues/3892) is now closed as of 2026-05-29. | Still verify inside any ROCm/vLLM container before making a capacity/autoscheduling claim; closed upstream does not prove every local bundle has the fix. |
| Older 15.5GB VRAM aperture issue | [`ROCm/legacy-rocm-build#5444`](https://github.com/ROCm/legacy-rocm-build/issues/5444) is closed. | Keep as troubleshooting context; not a current headline blocker. |
| MES memory-access fault report | [`ROCm/legacy-rocm-build#5724`](https://github.com/ROCm/legacy-rocm-build/issues/5724) is closed. | Still relevant when diagnosing firmware/kernel regressions. |
| Qwen ROCm load/hang report | [`ROCm/ROCm#6027`](https://github.com/ROCm/ROCm/issues/6027) is closed. | Historical context for why the guide keeps ROCm notes conservative. |
| vLLM ROCm non-causal attention | [`vllm-project/vllm#40176`](https://github.com/vllm-project/vllm/pull/40176) is merged. | Relevant to ROCm attention support and newer vLLM container paths. |
| vLLM DFlash SWA proposal | [`vllm-project/vllm#40898`](https://github.com/vllm-project/vllm/pull/40898) was closed without merging; rechecked September 13. | A successor or equivalent support is not established here. Closure is not local qualification; do not keep waiting for this PR to merge. |

## Current Strix Halo Compatibility Alerts

These are narrowly scoped upstream reports, not blanket claims about Strix Halo, Linux, ROCm, or the named runtimes. Check the exact operating system, kernel, deployment type, backend, and environment-variable behavior before applying a workaround.

| Scope | Upstream status | Practical reading |
| --- | --- | --- |
| Kernel 7.0.0-28 + ComfyUI + PyTorch/ROCm unified-memory FLUX loading | [`ROCm/ROCm#6508`](https://github.com/ROCm/ROCm/issues/6508) is open. The report reproduces a silent KFD work-queue deadlock on kernel 7.0.0-28 while kernel 6.17.0-35 works on the same 128GB Strix Halo system. Smaller PyTorch tests and a 23GB ROCm `llama.cpp` load still worked. Update 2026-09-30: on 2026-09-29 the reporter wrote that the cause is in the kernel, not ROCm (the workflow hangs on 7.0.0-28 and completes on 7.0.0-34). The upstream stable ChangeLog 7.0.13 lists `drm/amdgpu: drop retry loop in amdgpu_hmm_range_get_pages`, and Ubuntu's `linux-hwe-7.0` changelog carries that fix from 7.0.0-29 (Launchpad bug 2158267); 7.0.0-28 was the `noble-updates` kernel from 2026-07-16 to 2026-08-17 and 7.0.0-34 reached `noble-updates` on 2026-09-22 (sources: kernel.org ChangeLog-7.0.13, Ubuntu changelog, Launchpad; checked 2026-09-30). | Affected HWE kernel 7.0.0-28 (upstream 7.0.12); fix from 7.0.0-29 (upstream 7.0.13); a current HWE kernel is the indicated route. The guide's HIP/ROCm rows measured on 7.0.0-28 (Kyuz0 ROCm 7.2.4 image 2026-07-29, b10330 ROCm qualification 2026-08-08, Qwen3-Next HIP MTP 2026-08-09, `rocm-cli` scouts) ran on a kernel with this known amdgpu regression; whether it influenced those numbers is unknown and no number is changed. New HIP runs should use 7.0.0-29 or later. Do not generalize this to every kernel-7.0 or ROCm workload. If a FLUX workflow stalls at VAE load after a kernel update, preserve the working kernel as a boot option and compare there before changing the model or reinstalling the full stack. |
| ROCm/HIP `mmap` above 64GB on Ubuntu 26.04 | [`ROCm/ROCm#6501`](https://github.com/ROCm/ROCm/issues/6501) is open. One `gfx1151` report says Vulkan works, ROCm works with `--no-mmap`, and an HRX HIP binding also allows the allocation. | For a large ROCm GGUF that stalls during mapping, compare load policies on the exact same artifact before concluding that it does not fit. The reported old build used `--no-mmap`; v0.4.1 uses `--load-mode none` for a no-mmap candidate. This is not a locally qualified fix. Keep this separate from Vulkan guidance and from the guide's older prompt-processing `--no-mmap` measurements. Update 2026-09-30: a commenter expects the fix via `ROCm/rocm-systems#10962`, merged 2026-09-23; it is not in a ROCm release yet (ROCm 10.0.0 is dated 2026-08-26). |
| Ollama 0.30+ ROCm container memory detection | [`ollama/ollama#16462`](https://github.com/ollama/ollama/issues/16462) remains open and is explicitly about Docker/Podman deployments that expose roughly 2GB instead of the full unified-memory pool. Community workarounds include Vulkan or unified-memory environment settings. | This is not evidence that the guide's native Ollama system-service path is broken. Container users should verify the startup memory report and actual offload before pulling a large model. |
| Unsloth Windows ROCm prebuilt b10079 | [`unslothai/unsloth#7371`](https://github.com/unslothai/unsloth/issues/7371) reports roughly 11 tok/s on b10079 versus 39 tok/s on b10069 for two Qwen3.6 MTP routes. Still open when checked 2026-09-26: one commenter reported the regression resolved on Strix Halo with a lemonade-sdk Ubuntu build (b10448), an Unsloth maintainer replied that this does not cover the Windows prebuilt originally reported, and a later commenter reported it fixed on a Ryzen 7 7840U. | Treat this as a Windows/prebuilt regression report, not a Linux or generic Unsloth result. Pin a known-good prebuilt when comparing speeds and record the exact bundled `llama.cpp` build. |
| DeepSeek V4 through ROCm/HIP `llama.cpp` | [`ggml-org/llama.cpp#25436`](https://github.com/ggml-org/llama.cpp/issues/25436) reports garbled output on Strix Halo. A key follow-up notes that defining `GGML_CUDA_ENABLE_UNIFIED_MEMORY=0` can still enable the code path because the implementation checks whether the variable exists. | If output is corrupted, remove the variable completely for the control run; do not assume assigning `0` disables it. Vulkan working on the same model is a useful comparator, not proof that every ROCm build is broken. |
| AMD Unsloth playbook NaN loss on `gfx1151` | [`amd/playbooks#611`](https://github.com/amd/playbooks/issues/611) reports NaNs with an older ROCm 7.2 environment. AMD replied at the time that the current playbook uses ROCm 7.14 and passed on Strix Halo in its CI; that reply is dated, and later CI issues report failures (see the update). Update 2026-09-30: since 2026-09-23 the automatically opened issues of the playbooks CI report failures on the self-hosted `halo` runners: [`amd/playbooks#975`](https://github.com/amd/playbooks/issues/975) (Unsloth quick-train, Linux; repeated 2026-09-24 to 2026-09-27), [`#979`](https://github.com/amd/playbooks/issues/979) (lemonade-chat-gemma, Windows; 2026-09-24 to 2026-09-28), [`#1011`](https://github.com/amd/playbooks/issues/1011) (gaia lemonade-chat-qwen, Windows; 2026-09-25 to 2026-09-28) and [`#988`](https://github.com/amd/playbooks/issues/988) (pytorch-rocm-llms, Windows; opened 2026-09-24). The cause is unknown and not reproduced here. | Match the playbook's pinned wheel versions before adding compiler workarounds. The guide's measured pinned workflow remains a functional smoke, not proof that every Unsloth/ROCm combination is safe. |
| ComfyUI/LTX-2.3 nondeterministic ROCm hangs | [`ROCm/TheRock#9261`](https://github.com/ROCm/TheRock/issues/9261) remains open. The reporter corrected the initial environment: on supported Ubuntu 24.04/HWE 6.17 with matching PyTorch, the earlier `mmap` regression disappeared, while nondeterministic GPU hangs in the larger ComfyUI/LTX-2.3 workflow still reproduced. | Keep the corrected supported-kernel result separate from unsupported kernel-7.0 observations. Do not convert this into a blanket ROCm or `mmap` warning; preserve full workflow, kernel, PyTorch/ROCm, and hang diagnostics when reproducing. |
| `llama.cpp` HIP direct `ROCm_Host` compute buffers on integrated GPUs | [#26209 Regression after c7d8722: infinite "/" tokens](https://github.com/ggml-org/llama.cpp/issues/26209) is closed as not planned (November 8 recheck), not proven fixed. [PR #25863](https://github.com/ggml-org/llama.cpp/pull/25863) closed unmerged; [revert #28604](https://github.com/ggml-org/llama.cpp/pull/28604) shipped in v0.4.1. [Scheduler PR #27311](https://github.com/ggml-org/llama.cpp/pull/27311) remains open (September 19 check). Community A/Bs report repeated/garbled output on long-context, vision, or multi-slot workloads after the direct host-compute path was enabled, while avoiding it restores correctness. Historical b10687 source still marks the APU integrated and permits that buffer path. | Treat the local b10046 result as allocation/setup evidence only: its tiny model did not qualify long-context, multimodal, or multi-slot correctness. The September 19 [scoped A/B](RUNTIME_QUALIFICATION_2026-09-19.md) passed released v0.4.1 Coder retrieval/two-slot controls where historical b10687 failed; both passed the Gemma image fixture. Qwen3.8 and maximum usable memory remain unqualified; UMA total/free telemetry was inconsistent. Vulkan evidence is a comparator, not proof that every HIP path fails. |
| Ollama Qwen3.8 Anthropic-compatible `xhigh` thinking | [`ollama/ollama#17906`](https://github.com/ollama/ollama/issues/17906) reports that 0.32.13 and 0.32.15 map `xhigh` to `high`, which Qwen3.8 rejects; native `/api/chat` works in the report. | This is an upstream compatibility report, not a local reproduction or a model-wide failure. Use the native API or a supported thinking level as a scoped workaround and include both API shapes in the 0.32.15 qualification. |
| Ollama vendored `llama.cpp` build on `gfx1151` | Rechecked 2026-09-25: the vendored build is identifiable from each Ollama tag's `LLAMA_CPP_VERSION` file: 0.31.2 = b9888, 0.32.13 = b10380, 0.33.2 = b10630, 0.34.2 = b10969, 0.34.4 = b11081. [`ollama/ollama#15601`](https://github.com/ollama/ollama/issues/15601) is still open; it asked Ollama to vendor a `llama.cpp` after 2026-03-15 (for the Vulkan changes #19625 and #20551), and both changes are already contained in b9888, so every Ollama version this guide uses (0.31.2 and later) includes them. The b7437-era report of a roughly 56% gap (about 34 t/s versus 52-56 t/s standalone) is obsolete as a code-level description. | Whether any performance gap between Ollama and a standalone `llama-server` of the same build remains has **not been measured** by this guide; do not assume it closed or persists. `OLLAMA_IGPU_ENABLE=1` is still required for the current AMD iGPU Vulkan route. A matched A/B needs identical flags and MTP off. |
| Ollama Vulkan long-prompt prefill on `gfx1151` (added 2026-09-25) | [`ollama/ollama#17870`](https://github.com/ollama/ollama/issues/17870) (closed as not planned) is a community report on Ollama 0.32.13, `qwen3.8:27b` and RADV: a roughly 120K-token prompt failed with an amdgpu compute-ring timeout / `ErrorDeviceLost` at defaults and completed with `num_batch=128`. The reporter saw no penalty at 16K. | Community report, not a guide measurement or fix. The guide's own 56,051-token `ErrorDeviceLost` on the same Ollama version used `-b 2048 -ub 2048` with the MTP draft enabled, so thresholds and MTP state differ. `num_batch=128` and `GGML_VK_MAX_NODES_PER_SUBMIT` (llama.cpp #24872, in b10380) are test targets with MTP on and off, not recommendations. |
| Ollama bundled ROCm backend output above ~4K tokens on `gfx1151` (added 2026-09-25) | [`ollama/ollama#17895`](https://github.com/ollama/ollama/issues/17895) is open: the ROCm backend returns wrong output from about 3.5-4K prompt tokens (fully confused beyond about 8K) while Vulkan and CPU are correct on the same machine. Reported on Ollama 0.32.5-0.32.14 (Debian 13 and Windows 11). Separately, [`ollama/ollama#16719`](https://github.com/ollama/ollama/issues/16719) (closed as a duplicate of #16462) reports GPU-budget clamping on a native Ubuntu 24.04.4 install with a 96GiB BIOS carveout. | This is the reason the guide's service keeps `OLLAMA_VULKAN=1` and `HIP_VISIBLE_DEVICES=-1`. Untested here on 0.33 or 0.34; no local reproduction. #16719 is a large-carveout setup, unlike the guide's low-UMA + GTT route. |
| ROCm/TheRock idle and runtime issues on `gfx1151` (added 2026-09-25) | Open upstream: [`ROCm/TheRock#7578`](https://github.com/ROCm/TheRock/issues/7578) (two or more idle resident ROCm compute clients keep `gpu_busy` at 100%, sclk at 2900 MHz and package power about 25 W above idle); [`ROCm/TheRock#7051`](https://github.com/ROCm/TheRock/issues/7051) (pip-bundled ROCR 1.21.0 busy-spins one CPU core after any PyTorch GPU op; ROCR 1.18 unaffected); [`ROCm/TheRock#5985`](https://github.com/ROCm/TheRock/issues/5985) (`rocminfo` segfaults with a TheRock nightly on Ubuntu 26.04 / kernel 7.0.0-1005-oem, while Ubuntu's ROCm 7.1 packages work). The `ROCm/ROCm` repository now says new issues and discussions go to [`ROCm/TheRock`](https://github.com/ROCm/TheRock). | Scoped to ROCm/TheRock routes (vLLM TheRock images, Lemonade `llamacpp-rocm`, pip ROCR 1.21), not the default Vulkan Ollama path. #7578 and #7051 can confound background-load, idle-power and efficiency claims: record the ROCR version and resident ROCm clients in host snapshots. Not reproduced locally. |
| Qwen3.8 with very large tool schemas | [`ggml-org/llama.cpp#27615`](https://github.com/ggml-org/llama.cpp/issues/27615) reports a substantial long-response slowdown with 139 tool definitions on b10488. | Not Strix-Halo-specific and not yet confirmed. Preserve it as an agent-workload test lead: compare no tools, a small schema, and the large schema with identical prompts and generated-token targets before adding guidance. |
| vLLM FP8 MoE on `gfx1151` (added 2026-09-26) | [`lemonade-sdk/vllm-rocm#44`](https://github.com/lemonade-sdk/vllm-rocm/issues/44) is open (no replies when checked 2026-09-26). The reporter's `vllm-omni0.25.0rc1-rocm7.15.0-gfx1151` bundle, run with its own launcher rather than through Lemonade, stops `Qwen/Qwen3.6-35B-A3B-FP8` during model construction, before weights load; the BF16 `Qwen/Qwen3.6-35B-A3B` reportedly serves in the same environment. In upstream vLLM v0.30.0, [`RocmPlatform.supports_fp8()`](https://github.com/vllm-project/vllm/blob/v0.30.0/vllm/platforms/rocm.py#L1009-L1010) returns true only for CDNA and RDNA4 targets, so `gfx1151` is not treated as FP8-capable there. | External report plus a source reading, not a guide reproduction. Check this startup gate before planning an FP8 serving test on `gfx1151`. The matching Lemonade FP8 recipe was not shown failing, and this is not a general vLLM or FP8 verdict. |
| Text from an earlier request appearing in a later answer on the ROCm runner (added 2026-09-30) | [`ggml-org/llama.cpp#29092`](https://github.com/ggml-org/llama.cpp/issues/29092) and [`ollama/ollama#18528`](https://github.com/ollama/ollama/issues/18528) are open (both opened 2026-09-18). They report that the ROCm/HIP `llama-server` bundled with Ollama 0.32.14 and 0.34.1 places text of an earlier request into a later answer with Qwen3.6-35B-A3B and Qwen3.8-27B; commenters do not reproduce it with self-built stock `llama.cpp` builds, including builds after #28604. [`lemonade-sdk/lemonade#3610`](https://github.com/lemonade-sdk/lemonade/issues/3610) (open, 2026-09-17) is a different symptom: wrong output above about 5K prompt tokens on Lemonade's bundled `llamacpp:rocm`, with Vulkan correct. | Scoped to the ROCm runner. The guide's default Ollama route uses Vulkan with `HIP_VISIBLE_DEVICES=-1`, which these reports do not describe as affected; the guide has not reproduced any of them (a probe is queued in [`data/current_test_queue.csv`](data/current_test_queue.csv)). This is separate from the `llama-server` prompt-cache report below, whose mechanism is described as independent of the backend. If several people share one server, a carry-over of text between requests is a privacy risk. |
| `llama-server` prompt cache can restore an earlier conversation into a new request (added 2026-09-30) | [`ggml-org/llama.cpp#27148`](https://github.com/ggml-org/llama.cpp/issues/27148) is open (since 2026-08-15, labelled stale, updated 2026-09-30). With the default `--cache-ram` (8192 MiB) and `--cache-idle-slots`, the report says `llama-server` can restore the prompt of a finished, unrelated conversation into a slot that serves a new request; the model then answers the old conversation and the API's `cached_tokens` stays 0. A second reporter reproduced it on Strix Halo (`gfx1151`, ROCm, router mode with `--models-max 1`, one user, successive requests): 3 of 3 affected, 0 of 3 with `--no-cache-idle-slots` or with `--cache-ram 0`. A fix PR, [`#27624`](https://github.com/ggml-org/llama.cpp/pull/27624), has been open since 2026-08-23. | The reporters' mitigation for a shared server or several agents is `--cache-ram 0 --no-cache-idle-slots` (with `-np N` the first reporter says both are needed). It is a mitigation by the reporters, not tested here. Not reproduced on the Beelink, on Vulkan or outside router mode; whether Ollama (own runner) is affected has not been examined. The guide's pinned `llama-server` command did not set these flags on 2026-09-30; the 2026-10-01 update adds them to the command as the reporters' mitigation, which is not tested here. A contaminated answer can look like a hallucination. |
| Unsloth Studio / Desktop unified-memory variable on HIP builds (added 2026-09-30) | [`unsloth/Qwen3.8-Flash-Next-GGUF` discussion #30](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF/discussions/30) (open since 2026-08-27; Unsloth replied on 2026-08-31 that it was most likely an AMD and `llama.cpp` specific problem and that a fix was in progress) reports that Unsloth Studio/Desktop sets `GGML_CUDA_ENABLE_UNIFIED_MEMORY=1` on a HIP build, with nonsense output on large models; [discussion #52](https://huggingface.co/unsloth/Qwen3.8-Flash-Next-GGUF/discussions/52) reports the same cause with an A/B test. The reported workaround is `UNSLOTH_DISABLE_UNIFIED_MEMORY=1`. | Consistent with the entries above: the variable must be absent, not set to `0`. Not reproduced here; whether Unsloth has since fixed it in Studio/Desktop was not checked. |
| LM Studio ROCm runtime on `gfx1151` (added 2026-09-30) | LM Studio 0.4.25 (2026-09-19) was the latest release on 2026-09-30; 0.4.17 (2026-06-26) notes Strix Halo support through its `llama.cpp` 2.22.1 runtime (a maintainer said it uses ROCm 7) and turns integrated GPUs off under Vulkan by default (what that means for Strix Halo was not checked). Open user reports: [`lmstudio-bug-tracker#1502`](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1502) (Linux, runtime 2.29.0, 2026-08-19: Qwen works, Gemma 4 gets stuck in `<unused24>` tokens on ROCm and is correct on Vulkan and CPU) and [`#2310`](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2310) (Windows: wrong output with the ROCm runtime after 2.25; one report with no maintainer reply when checked). Upstream [`ggml-org/llama.cpp#26239`](https://github.com/ggml-org/llama.cpp/issues/26239) (open, updated 2026-09-10) reports Gemma 4 `<unused49>` output on `gfx1151` HIP. [`#2376`](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2376) (tool calls on the ROCm runtime) is reported fixed in runtime 2.47.0. | User reports, not confirmed by LM Studio, and Gemma 4-specific as described. The guide's only LM Studio measurement is community-reported (0.4.15, Vulkan, 2026-06-02); runtime version numbers are separate from app version numbers. Not tested here. |
| AMD security bulletins for RCCL and the Linux GPU driver (added 2026-09-30) | [`AMD-SB-6033`](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-6033.html) (published 2026-09-30) describes an RCCL weakness where a compromised cluster node or a same-network attacker could possibly execute code; AMD lists ROCm 7.14 as the fix and names only Instinct products, so exposure of RCCL builds for `gfx1151` is not stated. [`AMD-SB-6034`](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-6034.html) (2026-09-08): in the GPU driver a local unprivileged user can crash the kernel; Ryzen AI Max 300 is in the affected list, the fix is in Radeon Software for Linux 26.13, and AMD gives no status for Ubuntu's inbox kernel. | AMD's product-security (PSIRT) pages are a source to follow for ROCm and driver issues. Treat multi-node RCCL as a trusted-network-only setup and use ROCm 7.14 or later where AMD lists the fix; SB-6034 matters for hosts shared with other local users. Neither was checked against the guide's host. |

## 2026-09-30 Upstream Recheck

Availability and issue status checked 2026-09-30 (sources: GitHub API, the Ollama
registry, release notes). Nothing here was installed, measured or qualified on the
guide's machine.

- **Ollama:** the latest stable release is still
  [0.34.4](https://github.com/ollama/ollama/releases/tag/v0.34.4) (2026-09-23).
  [0.35.0](https://github.com/ollama/ollama/releases/tag/v0.35.0) (2026-09-28) and
  [0.35.1-rc0](https://github.com/ollama/ollama/releases/tag/v0.35.1-rc0)
  (2026-09-29) are GitHub pre-releases and unqualified. Update 2026-10-01 (GitHub
  releases API): 0.35.0 is now returned as the latest release (no longer marked
  pre-release); it stays unqualified here and nothing else in this bullet was rechecked. Bundled `llama.cpp`: 0.34.4
  and 0.35.0 = b11081, 0.35.1-rc0 = b11232 (0.40.0-rc0 = b11081). The environment
  variables used by `setup.sh` are unchanged in the sources from 0.31.2 through
  0.35.1-rc0 (source comparison, not tested). The registry tags are unchanged from
  2026-09-26: `qwen3.6:35b-a3b` is manifest `096fdbd02fe6` with `draft_num_predict 2`;
  `qwen3.8:27b` and `qwen3.8:27b-mtp-q4_K_M` carry `draft_num_predict 4`;
  `qwen3.8:27b-q4_K_M` has no draft; the three Qwen3.8 tags use the same model blob
  `f5f1dd8920d4`. Issues #17895, #17906, #16462 and #15601 are still open without
  new activity; #17870 is closed as not planned.
- **llama.cpp:** v0.5.0 (b11146) is still the latest semantic release; the latest
  numbered build is b11265 (2026-09-29 23:24 UTC). Since b11191 (builds read from the
  merge commits): [#29182](https://github.com/ggml-org/llama.cpp/pull/29182) (b11265)
  makes the Vulkan `mul_mat_id` tile choice MoE-aware; its author measured about
  +10% prefill on a Sarvam 30B model on a Radeon 8050S (RADV STRIX_HALO) with flat
  generation, which is a test target for the guide's MoE rows and not a transferable
  gain. [#29638](https://github.com/ggml-org/llama.cpp/pull/29638) (b11259) stops
  accepting draft tokens after end of generation; its author reports that with
  Qwen3.8-27B and `draft-mtp` earlier builds cached three extra tokens per answer,
  so the next turn reprocessed the whole previous answer. That affects v0.5.0; the
  effect on Ollama versions through 0.35.1-rc0 is not verified.
  [#28956](https://github.com/ggml-org/llama.cpp/pull/28956) (b11224) fixes wrong
  Vulkan results for a `mul_mat` on a slice of a larger cache; the PR names a Qwen3
  autoregressive path with `--no-fa`, not the general Qwen3 language-model path, and
  the guide does not use `--no-fa`. [#29437](https://github.com/ggml-org/llama.cpp/pull/29437)
  (b11201) reverts #28849, which is in v0.5.0: server tests on v0.5.0 with `-np`
  above 1 and no `-c` choose a different context than later builds, so pass an
  explicit `-c`. `--load-mode`, `--spec-type` and `--spec-draft-n-max` still exist on
  b11264 (source reading).
- **Lemonade:** v2026.40.0 has been the stable release since 2026-09-30 17:46 UTC
  (previous stable v2026.39.1). Its release notes (candidate of 2026-09-23) say
  streaming models now run on AMD integrated GPUs by sizing against the APU GTT pool
  instead of the fixed VRAM carve-out; the change concerns the availability filter
  for models that stream from disk, not model sizing in general. The OpenMOSS ROCm
  backend was removed (the notes say ROCm builds ran about 40x slower than Vulkan;
  a claim of the vendor, not specific to Strix Halo). `llamacpp-rocm` b1335
  (2026-09-29) runs on ROCm 10.2.0a20260929 and lists `gfx1151`; the snapshot above
  names b1332. Available, unqualified; the guide's measured Lemonade profile is
  still `llamacpp-rocm` b1259 from 2026-05-05.

## 2026-08-30 Upstream Recheck

- AMD [released ROCm 10.0 on 2026-08-26/27](https://www.phoronix.com/news/AMD-ROCm-10.0),
  moving directly from the 7.x line to 10.0 to simplify versioning. The official
  [ROCm Core SDK 10.0.0 release notes](https://rocm.docs.amd.com/en/latest/about/release-notes.html)
  list `gfx1151` in the supported-hardware table for the first time, mention
  improved roofline support for Strix Halo/Gorgon Halo-class targets, local LLM
  fine-tuning for Ryzen AI Max, a six-week release cadence, and replacement of
  the Windows HIP SDK by the ROCm Core SDK. [AMD's reported 3.3x average](https://www.phoronix.com/news/AMD-ROCm-10.0)
  inference uplift versus ROCm 7 is a ROCm.AI/Hyperloom vendor claim, not guide
  evidence. No public Strix Halo `llama.cpp` benchmark on ROCm 10.0 was verified
  in this 2026-08-30 review, and the guide has neither installed nor qualified
  ROCm 10.0 locally. The measured ROCm 7.14 rows and its documented
  [`libhipblas.so.3` packaging issue](https://github.com/ggml-org/llama.cpp/issues/25807)
  remain unchanged.
- [`llama.cpp` PR #26046](https://github.com/ggml-org/llama.cpp/pull/26046),
  merged 2026-07-24, removed the HIP rocWMMA FlashAttention implementation;
  current HIP builds use the newer MMA kernel and
  `GGML_HIP_ROCWMMA_FATTN` is obsolete. Older rocWMMA rows remain historical
  external or negative evidence, not build guidance.
- [`Lemonade v11.8.0`](https://github.com/lemonade-sdk/lemonade/releases/tag/v11.8.0),
  released 2026-08-27, adds the experimental `ds4`/DwarfStar DeepSeek V4 Flash
  backend for Strix Halo GPUs and the RPG-HaloTales-V2 and Flux-2-Klein catalog
  entries. It is current but unqualified here; the guide's measured Lemonade
  recommendation is still the b1259 concurrency run from
  [2026-05-05](SERVER_SHOOTOUT.md#qwen36-full-sweep).
- [`ollama/ollama#15601`](https://github.com/ollama/ollama/issues/15601) remained
  open on 2026-08-30 and attributes an externally reported roughly 56% `gfx1151`
  performance gap to Ollama's older vendored `llama.cpp`. Corrected 2026-09-25:
  each Ollama tag names its vendored build in `LLAMA_CPP_VERSION` (0.33.2 =
  b10630), and the changes #15601 asked for are included since 0.31.2 (b9888);
  see the compatibility alert above. A remaining performance gap has not been
  measured by this guide.

## 2026-08-25 Qwen3.8 And HIP Correctness Recheck

- The official Qwen3.8 27B Ollama 0.32.13 route remains the first-party buyer
  baseline: 292.49 prompt t/s and 20.42 generation t/s over nine warm repeats
  (Ollama API with Ollama-default MTP drafting, `draft_num_predict 4`; relabelled
  2026-09-26, not a no-draft result),
  with image, tools, thinking, and exact retrieval passing through 50,059 prompt
  tokens. The recoverable 56,051-token Vulkan DeviceLost remains scoped to that
  exact stack.
- Kyanite Labs' corrected 96GB GMKtec EVO-X2 package reports 13/13 exact
  retrieval cases, including 261,130 evaluated tokens, and a 6/6 image pilot on
  a patched/reverted b10435-era HIP route. This shows 262K-class Qwen3.8 can
  work on Strix Halo, but does not turn an unmerged patch into the beginner
  default. A three-prompt matched A/B also measured 15.1 seconds with MTP versus
  17.8 seconds without speculation for 200 tokens; repetition-heavy peak rows
  remain excluded from normal speed guidance.
- Official v0.3.0 and numbered build b10687 are the latest `llama.cpp` releases
  checked in the August 30 upstream review. The b10687 short Vulkan sentinel does not qualify HIP or replace the broader feature checks. Open issue #26209 still exposes a more
  important correctness question: the b10046 small-model `ROCm_Host` allocation
  smoke was too narrow to validate direct integrated-host compute for long,
  multimodal, or multi-slot workloads.
- Ollama 0.34.2 was the unmeasured buyer-path target at the September 19 check (see the current snapshot above for later availability). Keep the measured
  0.32.13 Qwen3.8 route and reboot-qualified 0.31.2 service visible until text,
  vision, tools, thinking levels, restart, and reboot all pass locally.
- Full source and scope notes are preserved in
  [`data/raw/2026-08-25/qwen38-community-runtime-update/`](data/raw/2026-08-25/qwen38-community-runtime-update/).

## 2026-08-09 Release And Runtime Recheck

- Official `llama.cpp` b10330 completed a narrow `gfx1151` HIP qualification with the practical 43GiB Qwen3-Next target. Default mapping, `--no-mmap`, and `HIP_LAUNCH_BLOCKING=1` produced coherent output around 50-51 t/s. Setting `GGML_CUDA_ENABLE_UNIFIED_MEMORY=1` repeatedly produced corrupted short fragments, even though the tiny architecture test passed. The safe control is to leave that environment variable unset. Raw evidence: [`data/raw/2026-08-08/b10330-gfx1151-rocm-qualification/`](data/raw/2026-08-08/b10330-gfx1151-rocm-qualification/).
- A matched b10330 Qwen3-Next MTP A/B exposed a backend crossover. Vulkan direct averaged 60.24 t/s but Vulkan MTP fell to 12.47 t/s despite high acceptance. HIP direct averaged 50.78 t/s and HIP MTP reached 83.56 t/s, 62.7-66.5% above the matched HIP controls. Exact commands and per-prompt hashes are under [`data/raw/2026-08-09/qwen3-next-80b-mtp-b10330/`](data/raw/2026-08-09/qwen3-next-80b-mtp-b10330/).
- Qwen3-TTS 1.7B produced a 4.16-second repeat sample in 1.27 seconds of reported model processing on b10330 Vulkan/RADV. Qwen3-ASR transcribed the intended sentence back correctly. This is an English functionality/round-trip smoke with an upstream experimental-audio warning, not a voice-quality or multilingual benchmark. Raw evidence: [`data/raw/2026-08-09/qwen3-tts-17b-b10330-vulkan/`](data/raw/2026-08-09/qwen3-tts-17b-b10330-vulkan/).
- AMD's experimental `rocm-cli` build that reported 0.1.0 (untagged commit `ec2bcb3`, before the first stable v0.1.0 tag of 2026-09-23) required a packaging workaround after installation. PR #177 with Lemonade 11.5.1 then completed fresh detection, install, serve, OpenAI-compatible response, and stop on Radeon 8060S without that workaround. Missing `XDG_RUNTIME_DIR`, absolute local-GGUF handling, and stale upgraded-state labels remain adoption caveats. Evidence: [`data/raw/2026-08-09/rocm-cli-010-isolated-scout/`](data/raw/2026-08-09/rocm-cli-010-isolated-scout/) and [`data/raw/2026-08-09/rocm-cli-pr177-gfx1151-live/`](data/raw/2026-08-09/rocm-cli-pr177-gfx1151-live/).

## 2026-07-13 Local Runtime Recheck

- The normal Ollama system service was upgraded and measured on 0.31.2. Qwen3.6 reached 60.57 t/s warm API generation with full iGPU offload; Qwen2.5-VL 7B vision, service restart, and full-host-reboot persistence passed. A separate user-local 0.31.1 run reached 71.82 t/s, but the controlled comparison below shows that this was not a version-wide 0.31.2 regression.
- Official `llama.cpp` b9979 was measured in the multi-user MoE campaign. The resulting Vulkan dispatch cliff and opt-in AMD/RADV recovery evidence are documented in [`MOE_CONCURRENCY.md`](MOE_CONCURRENCY.md).
- These measured updates supersede the easy-path/runtime statements in the dated 2026-07-06 section below; that section remains as a historical watch snapshot.

## 2026-07-16 Release And Runtime Recheck

- ROCm 7.14.0 is now the current production release. The release adds newer AI framework coverage and publishes a specific Ryzen AI MAX / MAX+ performance note for some FP16 vLLM workloads at batch 8 or greater.
- The official workaround is `TORCH_BLAS_PREFER_HIPBLASLT=1` when using PyTorch versions earlier than 2.14. An isolated official ROCm 7.14 / PyTorch 2.11 / vLLM A/B on this `gfx1151` system measured 480.98 versus 675.79 aggregate t/s at concurrency 8, 540.67 versus 751.33 at 9, and 896.83 versus 1269.40 at 16. At concurrency 1 the change was +0.10%; at 4 it was -0.77%.
- This is a successful reproduction of the release-note workaround for the pinned FP16 Qwen3-0.6B server workload. It is not interchangeable with the older llama.cpp `ROCBLAS_USE_HIPBLASLT=1` evidence and is not a universal recommendation for quantized models or low concurrency. Raw evidence is under [`data/raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/`](data/raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/); the compact A/B is [`data/rocm_714_hipblaslt_ab.csv`](data/rocm_714_hipblaslt_ab.csv).
- vLLM 0.25.1 and SGLang 0.5.15.post1 are newer upstream than the versions validated in ROCm 7.14.0. Record that distinction instead of presenting the newest package combination as supported by default.
- ROCm 7.14 lists significantly longer LLM warmup times on some Radeon GPUs with vLLM 0.21.0 through 0.25.0; AMD's published workaround is to use a release before 0.21.0 or 0.26.0 and later. At this checkpoint the latest upstream version checked was 0.25.1, so cache/warmup timing remained part of every local vLLM report.
- ROCm 7.14 also marks Radeon SGLang support as initial. For the validated image family, AMD advises `SGLANG_USE_AITER=false` and `SGLANG_ROCM_FUSED_DECODE_MLA=false`; some MoE and Qwen3-ASR routes still need newer upstream fixes. Treat these as official setup caveats, not local performance claims.
- A controlled same-cache Ollama comparison measured 0.31.1, 0.31.2, and 0.32.0 at 72.55, 73.19, and 73.20 t/s respectively over nine warm requests. The earlier 60.57-versus-71.82 observation was not a version-wide regression.
- Official llama.cpp b10046 was the latest release checked at this checkpoint. It includes merged PR #24233, which restores the integrated-device property for HIP builds. The official b10046 ROCm binary locally detected 120,124 MiB free UMA and used `ROCm_Host` model, output, and compute buffers on `gfx1151` without `HSA_OVERRIDE_GFX_VERSION`. The release binary needed the existing Ollama ROCm library path on this host; this is a compatibility/setup result, not a replacement Vulkan speed run.

## 2026-07-27 Release And Runtime Recheck

- At this checkpoint, `llama.cpp` b10156, Ollama 0.32.5, vLLM 0.26.0, and SGLang 0.5.16 were the latest audited upstream releases in their respective lanes. The August snapshot above supersedes this release list.
- Isolated Ollama 0.32.3 measured 73.13 t/s versus 73.20 t/s on the controlled 0.31.2 binary with exact text outputs. Qwen2.5-VL fully offloaded to the iGPU, read the test image correctly, and repeated after a process restart. This makes 0.32.3 a clean upgrade candidate, not a full system-service qualification.
- Ollama 0.32.5 was the buyer-path target at this checkpoint because it contained the Qwen3 mixed-expert-quant and speculative-draft quantization fixes introduced in 0.32.4. Its own release delta was MLX-only, so no AMD gain was assumed. The August target is 0.32.6.
- vLLM 0.26.0 and SGLang 0.5.16 contained AMD-relevant changes at this checkpoint, but their datacenter-GPU release notes did not become `gfx1151` claims without isolated local reproductions.

## 2026-07-29 Kyuz0 Toolbox Cross-OEM Recheck

- Current Kyuz0 Vulkan/RADV and ROCm 7.2.4 images loaded and served the same
  30B Qwen GGUF on a Beelink GTR9 Pro with Ubuntu 24.04. This is a second
  OEM/OS compatibility result, not a universal backend ranking.
- Both images completed rootless Podman runs using only the required GPU
  devices and a read-only model mount. No `--privileged`, host-root mount,
  added capability, custom seccomp policy, host IPC, or host PID namespace
  was required on this host.
- The current Ubuntu-aware refresh script survived Distrobox
  create/enter/refresh/re-enter cycles for both backends.
- A stale host `HSA_OVERRIDE_GFX_VERSION=11.0.0` inherited by Distrobox forced
  current ROCm 7.2.4 from native `gfx1151` to `gfx1100` and caused an exit-139
  crash in `libamdhip64`. Removing the obsolete override restored native
  detection and clean inference. Current native-`gfx1151` builds should not
  inherit historical architecture overrides.
- Exact image digests, model hash, raw repeats, API smokes, refresh logs, and
  the failing/corrected ROCm outputs are under
  [`data/raw/2026-07-29/kyuz0-toolbox-cross-oem-validation/`](data/raw/2026-07-29/kyuz0-toolbox-cross-oem-validation/).

## 2026-07-06 Watch Recheck

No benchmark recommendation changed in this recheck:

- ROCm production remains 7.2.4 in this guide's checked production lane.
- vLLM moved to 0.24.0 upstream. Treat this as a container/watchlist update only; it does not make vLLM/DFlash a guide recommendation without a clean local Strix Halo reproduction.
- `llama.cpp` latest official release moved to b9888 and was measured as a Vulkan/RADV sentinel. It reproduced the Qwen3-Coder 98 t/s class, but did not replace the stronger b9851 100.99 t/s direct speed-first headline.
- Ollama latest remains 0.31.1 in the checked easy-path lane; the measured local buyer-path claim is still the 2026-07-02 user-local 0.31.1 run with `OLLAMA_IGPU_ENABLE=1`.

## 2026-06-12 Watch Recheck

No benchmark recommendation changed in this recheck:

- ROCm production remains 7.2.4.
- vLLM remains 0.22.1 as the latest normal upstream vLLM release checked here.
- `llama.cpp` latest release moved beyond the earlier b9544 checkpoint to b9601. This is an update-watch signal only; the guide's measured local controls remain tied to their exact commits and raw evidence.
- Ollama latest release moved to 0.30.7, while the installed local guide path remains Ollama 0.23.1 until an isolated update check proves that changing it helps the easy buyer path.
- Keep host-wide ROCm/Ollama/llama.cpp updates out of benchmark campaigns unless the whole campaign is explicitly about testing that update.

## Local ROCm State

This guide machine does not currently have a host-wide `/opt/rocm` install, `rocminfo`, or `hipcc` on `PATH`.

Available ROCm paths:

| Path | Status |
|------|--------|
| `/usr/local/lib/ollama/rocm` | Ollama-bundled ROCm runtime libraries; includes HIP/rocBLAS/hipBLAS 7.2-series libraries used by local HIP spot checks. |
| `rocm/dev-ubuntu-24.04:7.2-complete` | Docker image is present locally. Useful for isolated experiments, not used as a host install. |
| Lemonade `llamacpp-rocm` b1259 bundle | Measured server path with ROCm 7.13-era bundled libraries; strongest measured aggregate throughput at 8-16 parallel Qwen3.6 requests. |
| Official ROCm 7.14 RDNA vLLM image | Isolated image digest `sha256:5b0389109bb2db9346d3f0f971c4c99eba7e5e72cfa57e9a2a9b4ac67477771d` initialized on `gfx1151`; PyTorch 2.11 / HIP 7.14 / vLLM 0.23.1.dev1 FP16 A/B completed without request errors. The host ROCm stack was not changed. |
| Official llama.cpp b10046 ROCm binary | Historical allocation/setup smoke: full UMA discovery and `ROCm_Host` model/output/compute allocations worked on a tiny model without a gfx override. That tiny-model smoke does not qualify long-context, multimodal, multi-slot, or practical-model correctness; see the [November 8 status](#november-8-2026-scoped-recheck). Required `LD_LIBRARY_PATH=/usr/local/lib/ollama/rocm_v7_2` on this host. |
| Local b10330 ROCm 7.14 source build | Narrow Qwen3-Next HIP and MTP qualification passed without a gfx override. Leave `GGML_CUDA_ENABLE_UNIFIED_MEMORY` unset; the enabled control corrupted practical-model output. |
| AMD `rocm-cli` PR #177 / Lemonade 11.5.1 | Fresh isolated install and tiny-model serving passed on Radeon 8060S. This is packaging/lifecycle evidence with remaining runtime-directory, local-path, and upgraded-state caveats, not a performance recommendation. |

Do not install ROCm, PyTorch, TheRock, or vLLM directly into the host Python environment for this guide. Prefer containers or self-contained extracted bundles so failed experiments do not corrupt the workstation setup.

## 2026-05-16 Local Refresh

Raw refresh:

- [`data/raw/2026-05-16/vllm-preflight-refresh/`](data/raw/2026-05-16/vllm-preflight-refresh/)
- [`data/raw/2026-05-16/lucebox-dflash-preflight/`](data/raw/2026-05-16/lucebox-dflash-preflight/)

Local container status:

- `vllm-gfx1151` still starts.
- ROCm SMI inside the container sees Radeon 8060S / `gfx1151`.
- Container versions:
  - vLLM `0.19.2rc1.dev113+g6aa057c9d.d20260422.rocm713`
  - PyTorch `2.13.0a0+rocm7.13.0a20260422`
  - Triton `3.7.0+git6aa07328.rocm7.13.0a20260422`
- Existing local AWQ smoke remains about 25 t/s at `np=1`, so plain AWQ is not a default-speed win.

Lucebox DFlash/PFlash status:

- Lucebox is a high-upside experimental lead for Qwen3.5/Qwen3.6 27B DFlash/PFlash on Strix Halo.
- Local clone succeeded, but HIP CMake preflight failed because this host has no ROCm root / `hipcc`.
- The next safe path is an isolated ROCm/HIP developer container or toolbox with `hipcc`, not a host-wide ROCm developer install. The older Lucebox rocWMMA design notes are historical and do not make the removed `llama.cpp` option current guidance.

## 2026-05-23 Upstream Watch Refresh

ROCm 7.13.0 Preview is the new high-signal watch item for this guide, but not a reason to mutate the host install.

Relevant upstream signals:

- ROCm 7.13.0 Preview documents vLLM Docker images and pip packages with architecture-specific images including AMD Ryzen AI APUs `gfx1150`, `gfx1151`, and `gfx1152`.
- The same preview documents RCCL multi-node optimization for AMD Ryzen AI Max 300 systems over Ethernet, targeting distributed inference workloads with tensor parallelism and expert parallelism across up to four nodes.
- ROCm Compute Profiler now calls out RDNA 3.5 support for AMD Ryzen AI Max 300 series profiling and analysis.

Practical guide interpretation:

- Keep the public default unchanged: Vulkan/RADV remains the measured beginner path for normal GGUF chat/coding generation.
- Treat ROCm 7.13 Preview as the next isolated vLLM/RCCL/container lane, not a host-wide upgrade.
- If tested, capture container image digest, ROCm component versions, `rocminfo`, model source/hash, startup logs, TTFT, throughput, and failure modes before adding claims.

## 2026-05-31 Upstream Watch Refresh

Latest watch changes:

- ROCm production moved to 7.2.4 on 2026-05-29.
- vLLM moved to 0.22.0 on 2026-05-29.
- `ROCm/hip#3892` is closed, but any local ROCm/vLLM path should still record memory reporting from inside the actual container or bundle before claiming full unified-memory scheduler behavior.
- `vllm-project/vllm#40898` remains open, so DFlash/SWA support is still a watch item rather than a reproduced guide claim.
- Latest local `llama.cpp` b9442 direct Qwen3-Coder check did not improve the Qwen3-Coder direct row; that remains b9179 Q4_K_S at 98.51 t/s. A later b9467 scout added a separate Qwen3-30B-A3B-Instruct-2507 IQ4_XS direct 100.04 t/s row, and the experimental MTP server route remains b9360 at about 101.1 t/s.

## 2026-06-01 Watch Recheck

No new public guide claim changed in the 2026-06-01 recheck:

- ROCm production remained 7.2.4 as the latest checked production release.
- vLLM remained 0.22.0 as the latest checked normal upstream release.
- Local installed Ollama remained 0.23.1; the previous isolated Ollama 0.24.0 API check already found no speedup versus the same-prompt 0.23.1 control.
- Local `llama.cpp` latest-stack evidence moved to `de6f727aa` on 2026-06-01. The direct Qwen3-Coder Q4_K_S check measured 95.55 t/s tg128 with `mmap=0`, so it is useful negative evidence, not a new headline.
- Keep ROCm/vLLM/DFlash work in isolated containers or extracted bundles until a reproducible 27B/35B serving row beats or complements the existing `llama-server` and Ollama paths.

## 2026-06-07 Watch Recheck

No benchmark recommendation changed in this recheck:

- `llama.cpp` latest release was b9544 at this checkpoint, while the local source checkout used for recent experiments was behind that release. This made a latest-release regression run useful before telling users to update.
- Ollama latest release was 0.30.6 at this checkpoint, while the installed local Ollama remained 0.23.1. This was a buyer-facing update candidate because Ollama is the easiest setup path.
- ROCm production remains 7.2.4.
- vLLM moved to 0.22.1. Treat this as a watch/update signal only; it does not make vLLM/DFlash a guide recommendation without a clean local reproduction.
- Atomic TurboQuant PR #26 for Gemma 4 MTP `PARALLEL=2` has merged. The Nimo Gemma 4 QAT/MTP route remains an advanced path until fresh post-merge 1-slot and 2-slot numbers are measured with exact Atomic commit, command, acceptance rate, single-stream decode, and aggregate throughput.

## vLLM AWQ/DFlash Lead

[`hec-ovi/vllm-awq4-qwen`](https://github.com/hec-ovi/vllm-awq4-qwen) is now an important Strix Halo lead:

- Qwen3.6-27B AWQ-INT4.
- DFlash speculative decoding.
- OpenAI-compatible API, vision, tools, and 256K context claims.
- Docker-first setup.
- Reported single-stream and 3-stream throughput, plus custom HIP prefill kernel work.

Local status in this guide: not reproduced yet. The repo requires a heavier Docker build, model downloads, and at least one gated drafter-model acceptance path. Until reproduced locally, it belongs in the candidate/experimental bucket, not in headline measured numbers.

## Practical Impact On The Guide

The README recommendation should stay conservative:

- Vulkan/RADV remains the default for easiest chat and fastest measured generation.
- ROCm/HIP is relevant for prompt-heavy workloads, high-concurrency server paths, vLLM, AWQ/DFlash, and current-HIP long-context work, but current `llama.cpp` integrated-host compute must pass exact-output controls because historical corruption reports and the still-open [#28211 wrong-logits report](https://github.com/ggml-org/llama.cpp/issues/28211) cover important workload shapes (November 8 recheck). Historical rocWMMA rows are not a future build target.
- vLLM is now locally reproduced for an isolated Qwen3-0.6B FP16 hipBLASLt A/B, but it remains experimental for the guide's practical 27B/35B model class until a comparable larger-model serving run is measured.
- Host-wide ROCm upgrades should be avoided during benchmark campaigns unless the whole run is dedicated to testing that stack.

## Next Watch Items

1. Qualify the latest stable Ollama on the test day (0.34.4 checked 2026-09-30) through the normal system-service path, including Qwen3.8 text, vision, tools, native and Anthropic-compatible thinking levels, service restart, and a full host reboot.
2. Run a historical stock b10687 versus released v0.4.1 HIP mitigation correctness/memory A/B with exact short, 4K/16K nonce, vision, multi-slot, and long-retrieval outputs before promoting current integrated-host buffers.
3. Repeat the measured ROCm 7.14 hipBLASLt A/B on a practical 27B/35B FP16 or supported low-precision model before promoting it from a small-model server proof to a normal operator profile.
4. If the v0.4.1 mitigation A/B passes, repeat it on a practical 27B/35B GGUF and record performance, full-UMA visibility, and whether a self-contained package can avoid the manual Ollama library path.
5. Recheck warmup behavior on vLLM 0.30.0 (available 2026-09-25; AMD's ROCm 10.0.0 notes validate vLLM 0.27.0 including `gfx1151`) in a pinned isolated image before treating any newer lane as a Radeon default; the measured July 16 lane is `0.23.1.dev1+g9ddef7117.d20260715` on ROCm 7.14, as recorded by both [hipBLASLt-off](data/raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/hipblaslt-off/container-versions.json) and [hipBLASLt-on](data/raw/2026-07-16/rocm-714-vllm-hipblaslt-ab/hipblaslt-on/container-versions.json) containers. This version correction does not qualify a newer vLLM build.
6. Seek a supported successor implementation for DFlash/SWA; `vllm-project/vllm#40898` closed unmerged and is not a runnable support guarantee.
7. Use the SGLang 0.5.20 `gfx1151` image (ROCm 7.2.4, triton attention; available 2026-09-25) for the next isolated smoke and keep affected MoE/ASR routes labeled experimental.
8. Verify local memory reporting inside the exact ROCm 7.14.0, TheRock, vLLM, or Ollama container before making a capacity or autoscheduling claim.
9. Preserve a known-working kernel as a boot option during ComfyUI/FLUX kernel qualification, and compare there before rebuilding the whole stack.
10. For DeepSeek ROCm controls, remove `GGML_CUDA_ENABLE_UNIFIED_MEMORY` from the environment instead of setting it to `0`.
11. Recheck ROCm 7.14.0 RCCL notes before any future multi-node Strix Halo claim; AMD-SB-6033 (2026-09-30) lists ROCm 7.14 as the RCCL fix and does not state whether `gfx1151` builds are exposed.
12. If installing ROCm 7.14.0 host-wide becomes necessary, treat it as a dedicated maintenance window and record a new system snapshot before publishing numbers.

## 2026-10-03 Availability And Patch Recheck

Primary release/advisory sources read October 3. These are available candidates,
not a transfer of the old measurements or a blind upgrade recommendation.

| Component | Observed source | Qualification boundary |
|---|---|---|
| Ollama | [0.35.1 stable](https://github.com/ollama/ollama/releases/tag/v0.35.1) | Existing 0.31.2 full-reboot and 0.34.2 isolated results retain their original versions; normal upgrade/client/reboot acceptance remains open |
| llama.cpp | [b11379](https://github.com/ggml-org/llama.cpp/releases/tag/b11379), published October 3; semantic [v0.5.0](https://github.com/ggml-org/llama.cpp/releases/tag/v0.5.0) | b11146 remains latest locally measured; [probabilistic drafting #27694](https://github.com/ggml-org/llama.cpp/pull/27694) is opt-in and not tested here |
| Mesa | [26.2.4](https://docs.mesa3d.org/relnotes/26.2.4.html), October 1 | ACO/GFX11 correctness and RADV fixes; discrete PCIe gains are not demonstrated on this integrated GPU |
| SGLang | [0.5.21](https://github.com/sgl-project/sglang/releases/tag/v0.5.21), October 2 | Contains both SafeUnpickler hardening changes; exact CVE fixed-version status and local gfx1151 qualification not established |
| Open WebUI | [0.11.4](https://github.com/open-webui/open-webui/releases/tag/v0.11.4) | [Pinned local candidate](LOCAL_CHAT_START.md); no client/reboot qualification in this October 3 review. The later [October 15 component check](data/raw/2026-10-15/ollama-0312-webui-0114-isolated-acceptance/) passed; fresh native installation, full-host reboot, restore and current security remain unqualified. Historical 0.10.2 is not new-install advice |

[Loader padding-overflow #26979](https://github.com/ggml-org/llama.cpp/pull/26979)
and [tensor parsing overflow checks #29384](https://github.com/ggml-org/llama.cpp/pull/29384)
are present in the later numbered builds. No new CVE or directly exploitable RCE
was established from these changes. Treat untrusted model files as a separate
update/qualification concern alongside network advisories.
