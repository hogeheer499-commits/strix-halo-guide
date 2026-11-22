# Ollama 0.40.16 isolated Quick Start qualification

**Runtime/GPU/known-answer/listeners pass; boot fails.** The current host has
three copies of `amdgpu.cwsr_enable=0`; the checker requires exactly one.
This run does not complete fresh-install, normal service-upgrade or full-host
reboot acceptance, and does not authorize an installer-pin change.

Measured 2026-11-16 on the existing 128GB Beelink GTR9 Pro / Ryzen AI MAX+ 395,
Ubuntu 24.04.5, kernel 7.0.0-38, Mesa 26.2.6, Vulkan/RADV. Routine background
load, not a headline benchmark, strict-clean or matched version comparison.

## Artifacts

- [v0.40.16](https://github.com/ollama/ollama/releases/tag/v0.40.16), published
  2026-11-09, is the latest stable in the requested feed; v0.40.17-rc0 is a
  prerelease (`latest-releases.txt`, `release-source.json`).
- Official `ollama-linux-amd64.tar.zst`, 1545767640 bytes,
  SHA256 `87bfafb2acbc89b2e6a1be0a9043de6aa75fb450696f86bc426e65fc448f788d`. Matches GitHub's asset digest and published `sha256sum.txt`;
  installer/checksum-list hashes also match (`runtime-verification.json`).
- Extracted only in the user model filesystem. No sudo, installer execution,
  `/usr` write or service change. The main archive contains
  `lib/ollama/vulkan/libggml-vulkan.so`; no separate Vulkan asset is listed.
  See [archive paths](archive-file-list.txt) and [upstream source notes](upstream-source-review.json).
- Used the requested model-store root. The old model was nested under its
  `models/` directory and absent from the root, so the Quick Start tag was
  pulled again. `pull.jsonl` ends in success. The old local/API model manifest is
  `a7eb95c53bcf96b4bdd008d0fab4a5dac88047d9c1a7a9ab88ed453423fbd87c`; the new local wrapper hashes to
  `0045084c714238cfcba2f06e6ce1112dacc299798b34535196efd7f04ae8ec4f` and includes that old
  manifest as a layer. All original layer/config digests match, but local
  manifest bytes differ (`artifact-identity-analysis.json`).
  Main blob: `d372de8e934898a59e6ccfabc3368474711384d8f1fd4d22d87a3f0a45400cdc`.
  `model-artifact.json` and `model-show.json` retain the artifact and runtime options.
- Upstream `LLAMA_CPP_VERSION`: 0.31.2 = b9888; 0.40.16 = b12177.

## Environment and method

Own user servers on `127.0.0.1:11446`, never the shared 11434/11435/18499
services. Exact user paths are in the private handoff; captures redact home
prefixes. Preserved all setup.sh settings: `OLLAMA_VULKAN=1`,
`OLLAMA_IGPU_ENABLE=1`, `HIP_VISIBLE_DEVICES=-1`, `OLLAMA_FLASH_ATTENTION=1`,
`OLLAMA_CONTEXT_LENGTH=8192`, `AMD_VULKAN_ICD=RADV`,
`VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json`,
`OLLAMA_NUM_PARALLEL=1`. Isolation adds the requested `OLLAMA_MODELS`,
`OLLAMA_HOST=127.0.0.1:11446`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NOPRUNE=1`,
`OLLAMA_NO_CLOUD=1`. Server logs confirm cloud disabled (`environment.json`).

Imported the unchanged November 14 harness and used its complete
`series('quickstart-visible', 'hello how are you', {'num_predict': 128}, think=False)`:
one unloaded-model request + nine warm, two seconds apart, below-50C cooldown,
no OS page-cache flush. Context 8192; tag-default MTP=2, not a no-draft control.
Rate = `eval_count / eval_duration * 1e9`. Sources/parameters are recorded in
`method-source-hashes.json` and `run-method.json`.

**One test-port correction:** overriding its API URL did not change the old
harness's hard-coded CLI host on line 138 (11445). The initial final-CLI call
therefore failed against the wrong target. This was my test adaptation error,
not an Ollama 0.40.16 failure. Its stderr was not retained by the old harness;
source proves the wrong port (`initial-failure-analysis.json`, `failure.json`).
No shared protected port was used. The first own process stopped cleanly.
One new own process on 11446 ran the correct-port CLI and existing checker
module, unchanged, with `PORT=11446`; see `recheck-method.json`. Printed checker
listener labels still say 11434, but the TCP parser/request port was 11446.
The probe-time `--help` has no host/port options (`checker-help.txt`).

## Results

- **Model/GPU:** 42/42 layers offloaded to Radeon 8060S / Vulkan RADV. Saved
  `/api/ps` has size = size_vram = 22,071,161,650 bytes, context 8192,
  `llamacpp` runner. Correct-port `ollama ps` exits 0 and prints **100% GPU**
  (`acceptance-ps.txt/.json`, both server logs).
- **Known answer:** unchanged helper exits 0, `STRIX_CHECK=391`, completed with
  `True stop`, **PASS**. Separate real CLI `ollama run ... --think=false` also
  exits 0 with exactly `STRIX_CHECK=391` (`answer.txt`, `terminal-answer.txt`).
- **Listeners:** unchanged checker listener function, port set to 11446,
  **PASS** on IPv4 loopback only (`listeners.txt`). Allocation-only report also
  exits 0 and identifies 0.40.16/GPU (`report.txt`); it is not an extra boot or
  answer test. See `check-results.json` for separate scopes.
- **Boot: FAIL**, exit 1. `amdgpu.cwsr_enable=0` occurs three times, not zero;
  the checker prints `MISSING` because it requires exactly one. Other required
  parameters and render/video groups pass. No boot config or checker bypass.
  `boot.txt`, `boot-observation.json` retain the negative result.
- **Speed:** cold 55.41 t/s; nine-warm mean
  **85.24 t/s**, range
  79.66–92.35.
  Ten visible replies, all `done_reason=stop`, 20–48 output tokens. CSV/summary
  were recovered from the ten raw responses after the initial final-CLI failure;
  the ten API requests themselves were complete and were not rerun.
  **Routine background-load API evidence, not a headline or a matched speedup.**
- Before loading: 103–104GiB available, 80GiB during inference. Desktop GPU
  descriptors and 1% pre-run GPU busy were seen; unreadable process directories
  prevent excluding every container/GPU workload. No other workload was stopped.
  See `background-load.json`, `host-snapshot.json`, `during-run.json` and 1Hz
  telemetry. Memory was not tight.
- Both own server PIDs (3631837, 3838453) were identity-checked and stopped
  with SIGTERM, return 0. 11446 is closed afterwards (`shutdown.json`,
  `recheck-shutdown.json`, `final-isolation-check.json`). Internal llama-server
  runners use ephemeral loopback ports shown in their logs; final checks also
  cover those ports.

## CVEs: source review, not exploit verification

The [43 stable releases reviewed](release-notes-reviewed.json) run from 0.31.2
through 0.40.16. Their descriptions name none of the five checked CVEs. The
CNA records give the relevant affected ranges.

- [CVE-2026-103663](https://cveawg.mitre.org/api/cve/CVE-2026-103663): description
  names **0.35.0** as fixed. Structured affected range starts at 0.34.2, with
  earlier versions unknown, so this record alone does not prove 0.31.2 affected.
  0.40.16 is above the stated fix boundary.
- [CVE-2026-108836](https://cveawg.mitre.org/api/cve/CVE-2026-108836): through
  0.34.1, fixed **0.34.2**. Patch #18512 is an ancestor of 0.40.16.
- [CVE-2026-85180](https://cveawg.mitre.org/api/cve/CVE-2026-85180): affected
  0.30.0–0.33.2 includes 0.31.2; **no explicitly confirmed fixed release**.
  Issue #17041 remains open. Redirect PRs #18512/#18533 are included in 0.40.16,
  but that does not prove this distinct CVE fixed. Status remains unconfirmed.
- [CVE-2026-102697](https://cveawg.mitre.org/api/cve/CVE-2026-102697) /
  [CVE-2026-86289](https://cveawg.mitre.org/api/cve/CVE-2026-86289): already
  addressed in 0.31.2 / 0.31.2-rc1; these do not affect stable 0.31.2.

`CVE-*.json` and `upstream-*.json` retain source links, version and ancestry facts, and guide-authored summaries.
No blanket security clearance follows from the newer version number.

## Handoff and repository validation

`pin-inventory.csv`: 136 non-raw tracked text occurrences in
34 files, each with file/line, exact original/proposed text and condition.
25 proposals are deferred; boot PASS and full install/service/reboot scope remain
open. Historical measured rows retain their original versions.
`pin-extra-blocks.json` supplies whole-paragraph replacements.
`pin-final-snapshot.json` pins line numbers to the checkout at handoff.
No setup, guide, docs, brain or existing measurement/index file was edited by
this task; no staging, commit, push or publication.

Validator passes (3613 tracked files), all 115 unit tests pass, scoped
`git diff --check` passes; new JSON/CSV/whitespace checks are retained.
The shared checkout advanced and the checker changed outside this task;
probe-time and recheck source hashes are both recorded. The original two
measurement source files and setup.sh retained their hashes. Repository tests
validate their recorded checkout, not a completed boot/install qualification.
