# Qwen4 MTP draft depth, new and old MTP file — December 10, 2026

**Shared workstation, exploratory · December 10, 2026, 15:10–15:16 CET.** One 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S, Ubuntu 24.04), llama.cpp `b13023` (`7258196bf`) on Vulkan, `balanced` power profile, IOMMU on (see [`../qwen4-iommu-gpu/boot-check.txt`](../qwen4-iommu-gpu/boot-check.txt); the December 9 MTP runs had IOMMU off). All files in this folder are redacted for public release: local paths are reduced to the folder names the guide uses (`./llama-b13023/`, `qwen4-35b-a3b-gguf/`, `qwen4-mtp-a13293c9/`), and private hostnames, accounts, process IDs and details of other processes on the machine are omitted. See [`QWEN4_STRIX_HALO.md`](../../../../QWEN4_STRIX_HALO.md#mtp-draft-depth).

## What was compared

- **Server:** recipe 2 (`llama-long-docs`) from [`data/qwen4_recipes.json`](../../../qwen4_recipes.json), with the paths, the port (`18743`), `--spec-draft-model` and `--spec-draft-n-max` changed. `--spec-draft-n-max` is the only option that differs between the run folders of one MTP file. See `command.txt` in each run folder.
- **New MTP file:** `mtp-Qwen4-35B-A3B-Q8_0.gguf` from ggml-org revision `a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11` (SHA-256 `26cf4dec3de9cbca3ed3f5a72278b091f86ab90320d4eaffc2b1557b744f7eb2`), at depths 2, 3, 4, 5 and 7.
- **Old MTP file:** the same file name from ggml-org revision `06c1bf24df22f0045948928730f4ac8169a81f30` (SHA-256 `665a2bdff3350c3fece326cb27c93d181ef1a24eeaf7490cc07b9127714ab0e4`), the file the guide's recipes and the local setup helper pin, at depths 2 and 4.
- **Main model:** the three ggml-org `Q4_K_M` parts at revision `06c1bf24`, unchanged.
- **Order:** new file at depth 2, 4, 7, 3, 5 and 2 again (15:10–15:14), then the old file at depth 4, 2, 4 and 2 (15:14–15:16). A fresh server for every session.
- **Requests per session:** one warm-up round (not counted) and two measured rounds of the same three prompts as on December 9, temperature 0, seed 2417, 256-token cap, thinking off:
  - `short`: "In two sentences, explain what unified memory means on a laptop chip."
  - `code`: "Write a Python function `merge_intervals(intervals)` that merges overlapping closed intervals and returns them sorted. Include a short docstring and no explanation outside the code."
  - `prose`: "Write a calm 180-word paragraph about a ferry crossing at dawn, in plain English."
- There was no 32K document probe in these sessions.

## Files

- [`summary.json`](summary.json) — per MTP file and depth: the sessions, every measured speed value, the median, minimum, maximum, number of runs, accepted and drafted tokens, acceptance and the completion lengths behind the guide table. Each speed value is `timings.predicted_per_second` of a `measured` row in `speed.jsonl`, unrounded; the median, minimum and maximum are computed from those values and then rounded to two decimals. Acceptance is the sum of `timings.draft_n_accepted` divided by the sum of `timings.draft_n`. It is recomputed from the `speed.jsonl` files in this folder.
- [`versions.txt`](versions.txt) — llama.cpp version and the SHA-256 of both MTP files and the three `Q4_K_M` parts. The hashes were recomputed on December 9 for the same files ([`../../2026-12-09/qwen4-mtp-update/versions.txt`](../../2026-12-09/qwen4-mtp-update/versions.txt)); on December 10 we read their size and modification time again and did not rehash them.
- `runs/<time>-<label>/` — one folder per server session. The label is `n<depth>-new` for the new MTP file and `o<depth>-old` for the old one. Per session: `command.txt` (the server command), `server.log` (shows which draft model was loaded and the draft acceptance per request), `speed.jsonl` (warm-up and measured requests with the server timings), `guard.jsonl` (power profile, GPU busy percentage and available memory before start, after the speed rounds and after stop) and `result.json` (start, stop and whether other GPU work was seen).
  - New file: [`n2` first](runs/20261210T151055-n2-new/) · [`n4`](runs/20261210T151122-n4-new/) · [`n7`](runs/20261210T151150-n7-new/) · [`n3`](runs/20261210T151226-n3-new/) · [`n5`](runs/20261210T151251-n5-new/) · [`n2` second](runs/20261210T151321-n2-new/).
  - Old file: [`o4` first](runs/20261210T151420-o4-old/) · [`o2` first](runs/20261210T151453-o2-old/) · [`o4` second](runs/20261210T151520-o4-old/) · [`o2` second](runs/20261210T151551-o2-old/).

## What we redacted

- Local paths in `command.txt`, `server.log` and `result.json` (`mtp_file`) are replaced by the guide's folder names; the measured port `18743` is kept.
- Removed from `result.json`: the server process ID (also inside `stop`) and `other_worked`, a check on other processes on the machine that listed their process IDs; only its outcome is kept, as `other_gpu_work_seen`.
- Removed from `guard.jsonl`: monotonic clock readings, process IDs and the CPU time and state of other services on the machine.
- Not included: `resources.jsonl` (per-second resource samples that also list other services), `server.pid`, `stop.jsonl` (its outcome is in `result.json`), the measurement script (it contains local paths and the names of other services; it is the December 9 script with the draft depth as a setting and without the 32K probe) and the session log.

## Limits

- One machine, one afternoon, one prompt per type. Depth 2 (both files) and depth 4 with the old file had two server starts; the other depths one start, so two measured runs each.
- The new-file sessions all ran before the old-file sessions; they were not taken in turns.
- Answers to the Python prompt (`code`) were 119 tokens long in every measured run. Prose answers differed between depths (176–214 tokens) and, at depths 2 and 3, also between the two measured rounds of one session, despite temperature 0. Short answers were 87 or 88 tokens.
- llama.cpp reports accepted and drafted tokens per request, not acceptance per draft position.
- Before the first session with each file, the GPU reported 0% busy (`gpu_busy` in `guard.jsonl`). The other sessions started just after a previous server stopped and showed 65–69% busy. Our activity check raised no flags (`other_gpu_work_seen: false`). The snapshots do not identify the source of the GPU load.
- Not tested at these depths: other prompts, a fresh 32K document, Ollama, the `Q8_0` recipe 3 and thinking mode.
