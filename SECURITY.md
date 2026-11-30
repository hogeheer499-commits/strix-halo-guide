# Security Policy

## Official Source

The canonical repository for this guide is:

```text
https://github.com/hogeheer499-commits/strix-halo-guide
```

The canonical website is `https://strixhaloguide.com/`.

This project publishes documentation, shell scripts, benchmark data, charts,
and source archives. It does not publish Windows installers, `.exe` files,
binary `.zip` packages, browser extensions, or model weights.

GitHub-generated source archives for tagged releases are expected. Extra binary
download assets are not part of this project unless they are explicitly
documented in this repository by the maintainer.

**Lookalike repositories and websites (checked 2026-09-25):** copies can use
this guide's name. At least one unrelated repository with the same name (plus a
GitHub Pages copy) links a `.zip` bundle and tells Windows users to run an
`.exe`. None of them is part of this project. Do not download or run files from
anywhere except the canonical repository. This guide does not ship `.exe` files
or binary `.zip` packages; the setup route is the reviewed shell script from the
canonical repository.

## What To Report

Please report:

- repos, websites, or packages that claim to be the official source for this guide;
- executable downloads or ZIP bundles promoted under this guide's name;
- modified setup commands that point away from this repository without saying so;
- benchmark tables copied from this guide while changing the hardware, model,
  quant, or backend provenance.

If the report does not include private credentials or sensitive logs, open a
GitHub issue here:

```text
https://github.com/hogeheer499-commits/strix-halo-guide/issues
```

Do not paste passwords, API keys, private SSH keys, or private model URLs into
public issues. If a public report needs redaction, describe the issue without
the secret and state that private details are available.

### Vulnerabilities In `setup.sh` Or Other Scripts

Report security issues in `setup.sh` or other scripts privately, not in a public
issue: use GitHub private vulnerability reporting on this repository (Security
tab, "Report a vulnerability") if it is enabled, or email
`hogeheer499@gmail.com`. Include the affected file and commit, and wait for a
response before publishing details.

## Verification

Before running commands from any Strix Halo guide, check that URLs point to:

```text
github.com/hogeheer499-commits/strix-halo-guide
raw.githubusercontent.com/hogeheer499-commits/strix-halo-guide
strixhaloguide.com
```

Third-party forks and mirrors may be useful, but they are not validated by this
project and should be treated as unofficial.

## Security Status Of Pinned Components

**Selected sources rechecked November 29, 2026.** This is a review of published reports,
not a full audit or an exploit test. Earlier entries below retain their own
read dates unless the new recheck explicitly repeats them. Sources are project
advisory lists and issue trackers, [NVD](https://nvd.nist.gov/) and AMD
[Product Security](https://www.amd.com/en/resources/product-security.html).
Practical exposure guidance is in [SECURE_LOCAL_AI.md](SECURE_LOCAL_AI.md).

### November 29, 2026 Advisory Source Check

The [Open WebUI advisory](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vvh-g22g-jq6r)
still lists versions 0.7.0 through releases before 0.12.2 as affected, which
includes the guide's 0.11.4 browser component pin.
[NVD CVE-2026-85180](https://nvd.nist.gov/vuln/detail/CVE-2026-85180) and
[Ollama #17041](https://github.com/ollama/ollama/issues/17041) still did not
confirm a fixed release. Newer Ollama versions require their own verification.

Selected newly published llama.cpp records list affected build ranges. These
matter when you reuse an old runtime from a dated reproduction:

| Record | Published build range |
| --- | --- |
| [CVE-2026-133710](https://nvd.nist.gov/vuln/detail/CVE-2026-133710), model file loader | b11003 up to b12556, excluding b12556 |
| [CVE-2026-137057](https://nvd.nist.gov/vuln/detail/CVE-2026-137057), grammar parser | b7118 up to b12604, excluding b12604 |
| [CVE-2026-137567](https://nvd.nist.gov/vuln/detail/CVE-2026-137567), RPC server | b11450 up to b12658, excluding b12658 |

The NVD publication-window searches included unrelated products. Repository
advisory feeds and these searches have different coverage. The AMD SB-6033 and
SB-6034 pages could not be read in this round. Keep runtime services local and
use only model files you trust. See the [review scope](ACTIVE_EVIDENCE_REVIEW_2026-11-29.md).

### November 16, 2026 Ollama Pin Update

**New-install default: Ollama 0.40.16.** Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested. The boot check failed because the host had three identical `amdgpu.cwsr_enable=0` arguments; no boot configuration was changed.
[Raw qualification and retained CNA records](data/raw/2026-11-16/ollama-upgrade-qualification/).

- **CVE-2026-108836:** the reviewed CNA record names **0.34.2** as fixed;
  0.40.16 is above that boundary and includes PR #18512.
- **CVE-2026-103663:** the reviewed CNA description names **0.35.0** as fixed,
  below 0.40.16. Its structured affected range starts at 0.34.2, with earlier
  versions unknown; this record alone does not prove 0.31.2 affected.
- **CVE-2026-85180:** **no confirmed fixed release** in the reviewed records.
  PRs #18512/#18533 are included in 0.40.16, but that does not establish a fix
  for this distinct CVE. Issue #17041 remained open.

This is a source review, not an exploit test or a blanket security clearance.
Keep the API on loopback and do not pull untrusted artifacts. The dated
reviews below retain their historical versions and source limits.

### November 9, 2026 Recheck

**The tested pins are not a current security recommendation.** The NVD keyword
queries `Ollama`, `llama.cpp`, `Open WebUI` and `ROCm` returned 46, 50, 180 and 4
records respectively, all within one response per query. Matches can concern
other products; these totals are not counts of vulnerabilities affecting a pin.
Newly published relevant reports since the September 30 check include:

| Component / report | Published report and boundary | Consequence for this guide |
| --- | --- | --- |
| Ollama [CVE-2026-103663](https://nvd.nist.gov/vuln/detail/CVE-2026-103663) (October 8; NVD Awaiting Analysis) | Path traversal in `/api/pull` via layer digests; possible code execution on restart if the process can write the runtime library directory, including root in the Docker configuration described by NVD. The CNA lists **0.34.2 to before 0.35.0** as affected; earlier versions are unknown. The linked CERT.PL page returned HTTP 403 in this check, so its text was not independently read. | The affected range does not establish whether the older 0.31.2, 0.32.13 and 0.32.15 functional pins are affected. Do not expose their API or accept model-pull requests from untrusted users; loopback does not make an untrusted pull safe. No exploit or patched replacement was qualified here. |
| Ollama [CVE-2026-108836](https://nvd.nist.gov/vuln/detail/CVE-2026-108836) (October 12; Deferred) | Pull-API SSRF through model-name validation, through 0.34.1; NVD names 0.34.2 / [PR #18512](https://github.com/ollama/ollama/pull/18512) as the fix. | Includes the older pins. This is a separate CVE from CVE-2026-85180; it does not establish that the latter is fixed. |
| llama.cpp [CVE-2026-107183](https://nvd.nist.gov/vuln/detail/CVE-2026-107183) (October 7; Awaiting Analysis) | Chat-parser use-after-free / double-free before **b11393**, reachable through a crafted `/completion` request. [PR #29942](https://github.com/ggml-org/llama.cpp/pull/29942) merged October 4. | Older measured builds are not cleared for untrusted server requests by their functional checks. |
| llama.cpp [CVE-2026-116829](https://nvd.nist.gov/vuln/detail/CVE-2026-116829) and [CVE-2026-116840](https://nvd.nist.gov/vuln/detail/CVE-2026-116840) (October 27; Awaiting Analysis) | GGUF integer overflows: **b10398 before b11301**, and **b5854 before b11275**, respectively. [PR #29384](https://github.com/ggml-org/llama.cpp/pull/29384) and [PR #26979](https://github.com/ggml-org/llama.cpp/pull/26979) are merged. | Both ranges include the b10687 and b11146 measurements. A measured speed does not make a build suitable for loading untrusted GGUF files. |
| llama.cpp [CVE-2026-116816](https://nvd.nist.gov/vuln/detail/CVE-2026-116816) (October 27; Awaiting Analysis) | PLaMo tokenizer out-of-bounds write via a crafted model, **b5899 before b10261**. | Includes older build numbers such as b10034; the guide's other-model smoke is not a parser security test. |
| llama.cpp [CVE-2026-118375](https://nvd.nist.gov/vuln/detail/CVE-2026-118375) and [CVE-2026-119052](https://nvd.nist.gov/vuln/detail/CVE-2026-119052) (October 28–29; Awaiting Analysis) | RPC RDMA stack overwrite **b8841 before b11865** and RPC oversized-message denial of service **b2877 before b11935**. [PR #30399](https://github.com/ggml-org/llama.cpp/pull/30399) and [PR #31204](https://github.com/ggml-org/llama.cpp/pull/31204) are merged. | Additional reasons to keep RPC isolated; the older specific RPC-RCE fix below does not cover these reports. |
| llama.cpp [CVE-2026-116467](https://nvd.nist.gov/vuln/detail/CVE-2026-116467) and [CVE-2026-116096](https://nvd.nist.gov/vuln/detail/CVE-2026-116096) (October 26 and 25; Deferred) | Mirostat assertion through 0.7.0; the linked [PR #29992](https://github.com/ggml-org/llama.cpp/pull/29992) is closed unmerged. The Pocket-TTS/mmproj report names b11796 as an abort-based mitigation, while [PR #29360](https://github.com/ggml-org/llama.cpp/pull/29360) remains open. | No blanket parser/sampler safety claim or locally qualified replacement follows from the latest release number. |

**Coverage and repeated checks.** The repository advisory endpoints returned
13 llama.cpp advisories and zero published entries for Ollama and ROCm/ROCm.
Zero entries is not evidence that those components have no vulnerabilities:
NVD and AMD publish relevant reports separately. The Open WebUI repository feed
returned 100 entries but repeated IDs on the next page (also with a 50-entry
page size). The global pip affected-version query for `open-webui@0.11.4`
returned zero despite the directly readable advisory below including that pin.
Neither feed establishes a complete current count. The old 47/165 count below
remains an October 2 observation, not a new census.

GHSA-3vvh-g22g-jq6r was re-read and still includes **0.11.4** with the same
channel/webhook conditions and patch 0.12.2. Open WebUI **0.13.3** is available
(release November 8), not locally qualified. NVD's later October WebUI records
read in this query describe pre-0.11.4 ranges; they do not clear 0.11.4.
CVE-2026-85180 still has no named fixed release in the NVD record, and
[Ollama #17041](https://github.com/ollama/ollama/issues/17041) remains open.
The NVD statuses of CVE-2026-102697 / CVE-2026-86289 remain Awaiting Analysis /
Deferred; CVE-2026-86317 remains Deferred and CVE-2026-34159 Analyzed, still
naming b8492 as patched for that specific RPC RCE.
The conversation-cache reports #27148, #18528 and #29092 and proposed fix
#27624 remain open (the PR is unmerged). Their mitigations were not tested here.
AMD-SB-6033 / AMD-SB-6034 were re-read; the former corrected its product-table
CVE on October 6, as recorded below. Firmware bulletins and all other historical
security claims below were not comprehensively rechecked.

### Open WebUI

**Scoped recheck 2026-11-08:** [GHSA-3vvh-g22g-jq6r](https://github.com/open-webui/open-webui/security/advisories/GHSA-3vvh-g22g-jq6r),
published October 18, includes the component-tested 0.11.4 pin in its affected
range (>=0.7.0,<0.12.2; patched in 0.12.2). Channel members can impersonate a
channel webhook. Preconditions are enabled channels, at least one channel
webhook, a member with write access and knowledge of the webhook ID (readable
from webhook messages, so not a secret). The advisory says disabled channels or
no channel webhooks are not affected. Keep these features off for the local
single-user candidate; this has not been exploit-tested here. Version 0.12.3
was observed on October 21 and is not locally qualified. That earlier review
received duplicate 100-record feed pages, so it was not a complete advisory
census. This November check re-read only the named advisory; it is not a
security clearance.
[Review scope](MAINTENANCE_REVIEW_2026-11-08.md). Older counts below retain their
original check dates.

- **47 published advisories include the historical 0.10.2 image (counted 2026-10-02).**
  Method: the count of published advisories whose affected-version range includes
  0.10.2, taken from Open WebUI's GitHub security advisories
  ([advisory list](https://github.com/open-webui/open-webui/security/advisories),
  read through the repository advisories API with `state=published`, checked
  2026-10-02). Of 165 published advisories, 47
  include 0.10.2: 15 rated high, 31 medium and 1 low, none critical. The newest
  advisory in the list was published on 2026-09-28. This counts advisories as
  published, not separate weaknesses. It does not say which of them can be used against
  a single-user, loopback-only setup: that was not assessed here, and no advisory was
  tested here.
- **Two groups.** 13 of the 47 (3 high, 10 medium) belong to the batch of 19 advisories
  published on 2026-09-27 and 2026-09-28; all 19 list 0.11.4 (released 2026-09-21) as
  the patched version. The other 34 (12 high, 21 medium, 1 low) were published between
  2026-08-02 and 2026-09-09 and list 0.11.0 or 0.11.1 as the patched version.
  CVE-2026-70491 (0.10.2 and earlier, fixed in 0.11.0; checked 2026-09-25) is one of the
  34. The digest-pinned 0.10.2 image from the September 19 qualification is in the affected range of all 47; the current optional browser command pins 0.11.4.
- **[GHSA-vpq8-f445-hcq7](https://github.com/open-webui/open-webui/security/advisories/GHSA-vpq8-f445-hcq7)**
  (high, CVSS 8.1, affects 0.7.0 up to but excluding 0.11.4): the community-stats
  message listener does not check `event.origin`. According to the advisory, any
  website visited by a signed-in user can obtain that user's session token, and
  no attacker account is needed. The advisory names community sharing
  (`ENABLE_COMMUNITY_SHARING`, enabled by default) as a precondition and says
  deployments with it disabled are not affected. The attack runs in the user's own
  browser, so binding the server to loopback does not appear to prevent it (our
  reading of the advisory, not tested here).
- **With default settings, `ENABLE_COMMUNITY_SHARING=False` does not change an existing data volume.** In Open WebUI's
  source (`backend/open_webui/models/config.py`, tags v0.10.2 and v0.11.4, read
  2026-10-02) the start-up step that stores default values says "Existing DB values
  take precedence over defaults", and the setting is stored as
  `ui.enable_community_sharing` (`backend/open_webui/config.py`; the variable defaults
  to on). A data volume on which Open WebUI has already started therefore keeps its
  stored value and, with default settings, ignores the variable. In the same source,
  `ENABLE_PERSISTENT_CONFIG=False` makes Open WebUI use the environment values and not
  store admin changes (read in the source, not tested here). For an existing volume with default
  settings, turn community sharing
  off in the admin settings: in the v0.10.2 source the General tab of the admin
  settings has an "Enable Community Sharing" switch
  (`src/lib/components/admin/Settings/General.svelte`). Neither the variable nor the
  switch was tested here; the menu path comes from the source, not from clicking through
  it.
- **Historical qualification, separate from installation advice.** The digest-pinned 0.10.2 image has the older September 19 qualification
  ([`RUNTIME_QUALIFICATION_2026-09-19.md`](RUNTIME_QUALIFICATION_2026-09-19.md)); do not install it on that basis.
  The pinned 0.11.4 image passed a separate [isolated component check on October 15](data/raw/2026-10-15/ollama-0312-webui-0114-isolated-acceptance/): new data, first admin/login, a visible answer, closed signup, rejected anonymous requests, loopback listeners and UI/runtime restart. This does not qualify a fresh native installation, host reboot, restore or current security status. The row with `priority` 40
  ("Patched Open WebUI qualification and advisory recheck") in
  [`data/current_test_queue.csv`](data/current_test_queue.csv) tracks it. Releases
  0.11.1 to 0.11.3 are not patched releases: the affected ranges of all 19 advisories
  in the batch include 0.11.3 (for example GHSA-f9xp-mfmq-x6cg, high, 0.11.1 to
  0.11.3), and on 2026-10-02 no published advisory listed 0.11.4 as affected. If you
  choose a new installation, use [the pinned loopback-only 0.11.4 candidate](LOCAL_CHAT_START.md#2-optional-browser-ui-linux-docker-engine), not 0.10.2. Rerun the acceptance
  checks of the September 19 qualification and report the result.
- **If you stay on the pin,** keep it bound to loopback, turn community sharing off as
  described above and do not create accounts for untrusted users. These steps reduce
  exposure. They do not make the pinned image a patched one.

### Ollama

- **CVE-2026-85180** (SSRF through cross-host redirects when pulling tensor
  layers): NVD status "Awaiting Analysis" (last modified 2026-09-10, checked
  2026-09-30). The linked VulnCheck advisory lists Ollama 0.30.0 through 0.33.2 as
  affected. That range includes the historical `setup.sh` default 0.31.2, the
  Qwen3.8 route on 0.32.13 and the qualified existing 0.32.15 service.
  [ollama#17041](https://github.com/ollama/ollama/issues/17041) was still open on
  2026-09-30. NVD, VulnCheck and Ollama name no fixed release.
- **Redirect changes in 0.34.2 and 0.34.3:** Ollama PRs
  [#18512](https://github.com/ollama/ollama/pull/18512) (merged 2026-09-17,
  tightens redirect handling for registry requests in `x/transfer/download.go`,
  the file NVD points to; v0.34.2 is its merge commit) and
  [#18533](https://github.com/ollama/ollama/pull/18533) (merged 2026-09-19,
  cross-host redirects only among allowlisted hosts; in v0.34.3) change the code
  path of this CVE. Neither Ollama, NVD nor VulnCheck names them as the fix for this CVE, so this
  guide does not call CVE-2026-85180 fixed in any version.
- **0.31.2 is the lower bound for two further CVEs:** CVE-2026-102697 (NVD:
  0.14.0 up to but excluding 0.31.2; the experimental agent mode's Bash approval
  can be bypassed by control operators appended to an approved command, reachable
  through prompt injection) and CVE-2026-86289 (NVD: up to 0.31.1; integer
  overflow in the GGUF v1 string decoder, addressed in 0.31.2-rc1). At NVD the
  first is "Awaiting Analysis" and the second "Deferred" (checked 2026-09-30).
- **Cloud features:** Ollama's FAQ documents a local-only mode,
  `OLLAMA_NO_CLOUD=1` (or `disable_ollama_cloud` in `~/.ollama/server.json`),
  which turns off cloud models and web search
  ([FAQ](https://docs.ollama.com/faq), checked 2026-09-30). Documented, not tested
  here; `setup.sh` does not set it.

### Other runtimes the guide tests or plans to test

- **vLLM:** CVE-2026-90553 (NVD, "Analyzed": vLLM before 0.28.0, remote code
  execution through a processor loader that ignores `trust_remote_code`) and
  [GHSA-25q3-v2hm-8vpf](https://github.com/vllm-project/vllm/security/advisories/GHSA-25q3-v2hm-8vpf)
  (high, before 0.28.0, a negative token id can stop the engine). The vLLM build
  recorded in [`VLLM_BASELINE.md`](VLLM_BASELINE.md) (0.19.2rc1.dev113) is in that
  range. Newer vLLM has not been qualified here. Two additional high advisories,
  read 2026-10-03, cover versions before 0.22.0:
  [GHSA-94f4-hr76-p5j6](https://github.com/vllm-project/vllm/security/advisories/GHSA-94f4-hr76-p5j6)
  describes API-key authentication bypass (the advisory excludes deployment
  behind an RFC-conforming proxy); a key on the historical baseline does not
  replace network isolation.
  [GHSA-q8gq-377p-jq3r](https://github.com/vllm-project/vllm/security/advisories/GHSA-q8gq-377p-jq3r)
  requires a malicious cross-encoder model plus `python -O`/`PYTHONOPTIMIZE=1`.
  These conditions are not demonstrated by the Qwen loopback smoke. No exploit
  was tested; both advisories name 0.22.0 as the patch boundary.
- **SGLang:** CVE-2026-86793 (NVD, 9.8 critical, status "Deferred"):
  unauthenticated pickle deserialization through `/update_weights_from_tensor`
  when no auth keys are configured; NVD names no versions. The hardening PRs
  [#39858](https://github.com/sgl-project/sglang/pull/39858) (merged 2026-09-17)
  and [#40259](https://github.com/sgl-project/sglang/pull/40259) (merged
  2026-09-19) are not part of the 0.5.20 release (GitHub's compare view shows
  that the v0.5.20 tag contains neither commit, checked 2026-09-30). Run SGLang
  only on loopback, with auth keys, and without that endpoint reachable (not tested
  here).
- **llama.cpp RPC:** upstream describes the RPC backend as a fragile,
  insecure proof of concept. CVE-2026-86317 (NVD, "Deferred": llama.cpp up to
  0.4.0, a remote reachable assertion in `rpc_server::deserialize_tensor`; the
  upstream issue was closed as inactive). A source reading of v0.5.0 on 2026-09-30
  showed no dimension check in that function (not tested).
  [GHSA-j8rj-fmpv-wcxw](https://github.com/ggml-org/llama.cpp/security/advisories/GHSA-j8rj-fmpv-wcxw)
  (CVE-2026-34159, critical, CVSS 9.8, published 2026-03-26, checked 2026-10-02) is titled
  "Unauthenticated RCE via GRAPH_COMPUTE buffer=0 bypass in llama.cpp RPC backend". The
  advisory says no authentication is required, only TCP access to the RPC server port
  (default 50052), to run commands as the server's user. It lists llama.cpp
  `<= b7991` as affected and names no patched version. It also says the RPC backend must
  be enabled at build time and defaults to localhost.
  [NVD](https://nvd.nist.gov/vuln/detail/CVE-2026-34159) identifies b8492 as patched
  and links [fix 39bf0d3](https://github.com/ggml-org/llama.cpp/commit/39bf0d3c6a95803e0f41aaba069ffbee26721042).
  The fix is contained in both v0.4.1 and v0.5.0 (upstream compare and source
  read 2026-10-03). These pins contain the fix for this specific RCE; no exploit
  was tested here. This does not add authentication or make RPC safe on an open
  network. Use
  RPC only over a direct point-to-point link, never on a LAN or tailnet address; see
  [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md).
- **AMD's clustering playbooks** ([`amd/playbooks`](https://github.com/amd/playbooks),
  read 2026-09-30) start `rpc-server` and `llama-server` with `--host 0.0.0.0`,
  and the RCCL playbook starts a Ray head on port 6379, serves vLLM on `0.0.0.0`
  (port 7000) without an API key and connects Open WebUI with authentication set to
  none. The Ray documentation says that anyone who can reach the Ray dashboard,
  jobs or client ports can execute arbitrary code, and that
  token authentication (Ray 2.52.0 and later) does not replace network isolation
  ([Ray security](https://docs.ray.io/en/latest/ray-security/index.html)). Not tested
  here.
- **AMD-SB-6033 (RCCL, CVSS 7.7):** a compromised peer or an attacker on the same
  network may execute code in the RCCL process. AMD lists ROCm 7.14 (2026-07-15)
  as the mitigation and names only Instinct accelerators; whether a Ryzen AI Max
  system is affected is not stated. The November 9 recheck finds CVE-2026-43598 in both description and product table; AMD records an October 6 correction of the old product-table mismatch. This remains an Instinct product list, not a Ryzen qualification.
- **AMD-SB-6034 (CVE-2026-43603, CVSS 6.9):** a local user can crash the kernel
  through a NULL pointer dereference in the AMD GPU Linux driver. AMD lists the
  Ryzen AI Max 300 series with "Radeon Software for Linux 26.13" (2026-07-20) as
  the mitigation; AMD gives no status for distribution kernels. Relevant to boxes
  shared with local users (rechecked 2026-11-09, not tested here).

### Text from another conversation

- **llama.cpp [#27148](https://github.com/ggml-org/llama.cpp/issues/27148)**
  (open since 2026-08-15, label "stale", checked 2026-09-30): with the default
  `--cache-ram` (8192 MiB) and `--cache-idle-slots` (on), `llama-server` can place
  an unrelated, finished conversation into the slot for a new request, so the
  model answers the wrong conversation while `cached_tokens` shows 0. Reporters
  reproduced it on Strix Halo (ROCm, `gfx1151`), including router mode with a
  single user. Their mitigation is `--cache-ram 0 --no-cache-idle-slots`; with
  several parallel slots they report needing both. A fix
  ([#27624](https://github.com/ggml-org/llama.cpp/pull/27624)) was open on
  2026-09-30. Not reproduced here; whether Vulkan builds or Ollama are affected is
  unknown.
- **Ollama [#18528](https://github.com/ollama/ollama/issues/18528) and llama.cpp
  [#29092](https://github.com/ggml-org/llama.cpp/issues/29092)** (open, reported
  2026-09-18): the ROCm `llama-server` bundled with Ollama 0.32.14 and 0.34.1
  emits earlier requests' text in later responses with Qwen3.6-35B-A3B and
  Qwen3.8-27B. A commenter on #29092 reports no leak with self-built master (HIP
  and Vulkan) in a three-request probe. The guide's Ollama setup runs Vulkan with
  HIP devices hidden; this guide has not reproduced the leak on either backend.
- **Preprint, not on Strix Halo:** the preprint
  [arXiv 2609.18526](https://arxiv.org/abs/2609.18526) (2026-09-16, not peer
  reviewed) tested llama.cpp commit 388d39f3e, LM Studio 0.4.21 and Ollama 0.20.5
  on an NVIDIA GPU. It reports that with `--slot-save-path` one client with a
  valid API key could restore another client's saved conversation (200 of 200
  trials), that a shared prompt-prefix cache gives a timing signal measurable over
  a WAN, that prompts stay readable in process memory, that LM Studio logs prompts
  in plain text with `logSensitiveData` enabled (no such traces with it
  disabled), and that Ollama left no prompt traces and made no outbound traffic in
  205 sessions. Claims of a third party; none reproduced here.

### Firmware

AMD ties fixes for the Ryzen AI Max 300 series to `StrixHaloPI-FP11` versions
that the system vendor must include in a BIOS; each bulletin says to ask the OEM
for the BIOS update. Checked 2026-09-30:

| AMD bulletin | Subject | Fixed in `StrixHaloPI-FP11` |
|---|---|---|
| [AMD-SB-4013](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-4013.html) | Client processor vulnerabilities, February 2026 | 1.0.0.1 (2025-03-20), 1.0.0.1c (2025-08-18) |
| [AMD-SB-7055](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-7055.html) | RDSEED failure on "Zen 5" | 1.0.0.2a (2025-11-25) |
| [AMD-SB-4017](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-4017.html) | Client processor vulnerabilities, May 2026 | 1.0.0.2a (2025-11-25); 1.0.0.2b (2025-12-29, listed under "Ryzen AI MAX") |
| [AMD-SB-7064](https://www.amd.com/en/resources/product-security/bulletin/amd-sb-7064.html) | TPM reference code errata | 1.0.0.2c (fTPM only), 1.0.0.2d (Pluton, 2026-08-09) |

Update route according to the sources:

- **Framework Desktop:** BIOS 3.06 (2026-08-03) lists AMD PI 1.0.0.2c and six
  security fixes; Framework publishes it to LVFS for `fwupd`
  ([release page](https://resources.frame.work/downloads/desktop/amd-ryzen-ai-max-300/3.06/)).
- **HP Z2 Mini G1a and ZBook Ultra G1a:** listed on LVFS (Z2 Mini G1a system
  update 1.2.2.0). Which AMD PI that BIOS contains: to verify in HP's release notes.
- **Beelink, GMKtec, Minisforum, Bosgame, ASUS ROG Flow Z13:** searches on
  [LVFS](https://fwupd.org/lvfs/search) found no listing on 2026-09-30. LVFS device
  pages sit behind a bot check, so this is not proof. Use the vendor's BIOS
  downloads and release notes, and ask the vendor which AMD PI a BIOS contains.

The BIOS version and AMD PI of this guide's first-party test system are not
recorded for the published runs ([`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)).

### What to do until fixed releases are qualified

- Keep Ollama on its loopback default (`127.0.0.1:11434`); do not expose an
  unauthenticated Ollama listener to a LAN, a tailnet or the internet.
- Pull models only from registries you trust.
- Open WebUI: do not install the historical 0.10.2 pin, which 47 published
  advisories include (see above). The 0.11.4 pin has the limited October 15
  component evidence above, not a current security qualification; the October 18 advisory above includes it. Keep channels and channel webhooks disabled. Keep it bound to loopback, turn community sharing off (in the admin
  settings on an existing volume; from source, not clicked through here) and do not create accounts for untrusted users. If you
  upgrade, pin by digest, rerun the acceptance checks and report the result.
- Do not share one `llama-server` between people or agents of different trust
  without the cache settings above, and avoid `--slot-save-path` on shared servers.
- Keep `rpc-server`, Ray and vLLM off the LAN; see
  [`SECURE_LOCAL_AI.md`](SECURE_LOCAL_AI.md#clusters).
- Before pasting a community recipe, check its bind addresses (`0.0.0.0`), passwords
  stored in scripts, container privileges (`seccomp=unconfined`, `label=disable`,
  `SYS_PTRACE`, `--ipc=host`) and any closed binary that gets `/dev/kfd`; see the
  [recipe checklist](SECURE_LOCAL_AI.md#community-recipes-checklist) and
  [containers](SECURE_LOCAL_AI.md#containers-and-closed-binaries). The container
  commands in the README come from a third party's instructions, use moving tags and
  can share your home directory; a separate Distrobox home is still not a sandbox.
- SSH: key login, `PasswordAuthentication no`, a firewall, an IPv6 check and a VPN or
  `ssh -L` tunnel instead of an open port. Check the effective settings with
  `sudo sshd -T` and `sudo ufw status numbered`, because a drop-in file or an existing
  broader firewall rule can undo your change; see [SSH](SECURE_LOCAL_AI.md#ssh).
- RAG and agents: treat documents, web pages and repository files as data, not
  instructions (OWASP LLM01:2025); see [RAG and agents](SECURE_LOCAL_AI.md#rag-and-agents).

Found an error or a missing advisory? See [What To Report](#what-to-report).
