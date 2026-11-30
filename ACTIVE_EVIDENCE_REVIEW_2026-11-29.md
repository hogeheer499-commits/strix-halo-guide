# Active evidence review · November 29, 2026

This review covers the guide's current setup, model choices, benchmark claims,
buyer guidance and public service paths on the November 22 guide baseline
(`bea1e86`). Sources and release metadata were read on November 29. Earlier
measurements, install evidence and storefront quotes retain their dates.

## Recommendations and evidence

| Surface | What this review establishes |
| --- | --- |
| [Setup](LOCAL_CHAT_START.md#version-and-security-status), [installer](setup.sh) and [troubleshooting](docs/troubleshooting.md) | A new installation requests Ollama 0.40.16. The [November 16 result](data/raw/2026-11-16/ollama-upgrade-qualification/) is an isolated existing-host check. GPU placement, the known answer and the listener passed. The boot check failed on duplicate host arguments. Fresh install, full reboot, normal upgrade, browser and Qwen3.8 acceptance remain open for this pin. The public website served older 0.31.2 installer guidance on November 29. |
| [RAM/model guide](docs/models.md#what-can-i-run-with-my-ram) and [Qwen3.8](QWEN38_STRIX_HALO.md) | The current Qwen3.6 tag's advertised weight digest starts with `d372de8e9348`, matching the November 16 test weight. The Qwen3.8 registry lists model weight `f5f1dd8920d4` and projector `ac3714bfddde` for both the plain and no-draft tags. Drafting evidence comes from the dated runtime checks. Registry/Hugging Face metadata for MiMo, Bolt and Super VL was readable. File sizes and layer identities are evidence of the published artifacts. RAM fit on other configurations, task quality and compatibility still need their own checks. |
| [Benchmarks](BENCHMARKS.md), [profiles](BEST_KNOWN_PROFILES.md) and [reproduction](REPRODUCIBILITY.md) | The [claim index](data/headline_claims.csv) and linked raw records retain the DeepSeek 284B capacity scope, the gpt-oss-120b direct row and the Qwen3.8 API/MTP controls. The November 12 [b12321 Vulkan sentinel](data/raw/2026-11-12/llamacpp-b12321-vulkan-sentinel/) is a newer locally measured numbered build than the September b11146 direct check. Its result is scoped to one 30B MoE and the 8-to-9 slot cliff. No headline rates changed. |
| [Upstream](ROCM_VLLM_BUGWATCH.md#november-29-2026-source-check) and [published advisories](SECURITY.md#november-29-2026-advisory-source-check) | The public Ollama stable feed lists 0.40.19 and the llama.cpp stable endpoint lists v1.1.0. Release notes and named reports are evidence of availability and published findings. They do not qualify a new guide default. |
| [Buyer guidance](docs/best-strix-halo-mini-pc.md) | The Beelink, GMKtec and Minisforum EU sample returned HTTP 429. The Framework NL configurator could not reliably be read. Corsair's US listing marked SKU CS-9080003-NA out of stock. No exact checkout quote, fresh broad market comparison or delivery was verified. |
| [Partnership](PARTNERSHIP.md), [brief](ONE_PAGE_BRIEF.md), [disclosure](VENDOR_DISCLOSURE.md), [traction](TRACTION.md) and [services](SERVICES.md) | The public repository API reported 374 stars and 29 forks. The affiliate registry remains empty, and a tracking-parameter scan of the checked public surfaces found no affiliate destinations. The service page lists the terms and an email address. Both the GitHub intake page and its raw copy were readable in the follow-up check. Email delivery was not tested. Public counts establish interest in the repository only. |

## Source scope

- [Ollama releases](https://api.github.com/repos/ollama/ollama/releases), [llama.cpp stable](https://api.github.com/repos/ggml-org/llama.cpp/releases/latest), [llama.cpp numbered feed](https://api.github.com/repos/ggml-org/llama.cpp/releases), [Mesa](https://docs.mesa3d.org/relnotes/26.3.1.html), [AMD Core SDK](https://rocm.docs.amd.com/en/latest/about/release-notes.html), and official release feeds for the other software in the [availability table](ROCM_VLLM_BUGWATCH.md#november-29-2026-source-check).
- Public GitHub advisory feeds, [Open WebUI pin advisory](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vvh-g22g-jq6r), [NVD](https://nvd.nist.gov/) named records and publication-window keyword searches, and selected upstream issue states. The AMD SB-6033 and SB-6034 bulletins did not load for this review. No full advisory census was available.
- Ollama registry manifests for [Qwen3.6](https://registry.ollama.ai/v2/library/qwen3.6/manifests/35b-a3b), [Qwen3.8 plain](https://registry.ollama.ai/v2/library/qwen3.8/manifests/27b), [Qwen3.8 no-draft](https://registry.ollama.ai/v2/library/qwen3.8/manifests/27b-q4_K_M) and [MiMo](https://registry.ollama.ai/v2/library/mimo-v2.6/manifests/9b), and publisher tree metadata for [Bolt](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-GGUF/tree/e0fecb69cb3e5e4c5e8a056fa2aec98c78e91246) and [Super VL](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF/tree/99144d1d7a318f045f1412a85bbb807f3c8a17a0).
- Store observations use the seller links on the [buyer page](docs/best-strix-halo-mini-pc.md). The [public GitHub API](https://api.github.com/repos/hogeheer499-commits/strix-halo-guide) was the source of project counts.

November 29 is a review date. Hardware measurements, model runs, installation,
reboot, fresh checkout quotes, email delivery and publication of this revision
require their own evidence. Unchecked firmware, Windows, community claims and
older buyer snapshots remain dated.
