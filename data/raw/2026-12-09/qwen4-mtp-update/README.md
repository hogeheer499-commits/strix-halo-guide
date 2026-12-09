# Qwen4 new MTP file, old against new — December 9, 2026

**Shared workstation, exploratory · December 9, 2026.** One 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S, Ubuntu 24.04.5), llama.cpp `b13023` (`7258196bf`) on Vulkan, `balanced` power profile. All files in this folder are redacted for public release: local paths are reduced to the folder names the guide uses (`./llama-b13023/`, `qwen4-35b-a3b-gguf/`, `qwen4-mtp-a13293c9/`), and private hostnames, accounts, process IDs and details of other processes on the machine are omitted. HTTP bodies, per-second resource logs and the 32K prompt texts are not included. See [`QWEN4_STRIX_HALO.md`](../../../../QWEN4_STRIX_HALO.md#december-9-new-mtp-weights-old-against-new).

## What was compared

- **Old MTP file:** `mtp-Qwen4-35B-A3B-Q8_0.gguf` from ggml-org revision `06c1bf24` (SHA-256 `665a2bdf…14ab0e4`), the file the guide's recipes and the local setup helper pin.
- **New MTP file:** the same file name from ggml-org revision `a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11` (SHA-256 `26cf4dec3de9cbca3ed3f5a72278b091f86ab90320d4eaffc2b1557b744f7eb2`, 2,006,806,176 bytes). The three `Q4_K_M` main-model parts are unchanged.
- **Server:** recipe 2 (`llama-long-docs`) from [`data/qwen4_recipes.json`](../../../qwen4_recipes.json), with only the paths, the port (`18741`) and `--spec-draft-model` changed. See `command.txt` in each run folder.
- **Order:** a load test with the new file, then six server sessions taken in turns (old, new, old, new, old, new). Each session: one warm-up round (not counted), two measured speed rounds (short, code, prose; temperature 0, seed 2417, 256-token cap, thinking off), then the 32K context probe: three fresh 32,768-token documents (seeds 2417–2419, `cache_prompt` off, 128-token reply; `speed` rows in `context.jsonl`), each also with an exact lookup (`lookup`) and a cached follow-up (`follow-up`). The client is the same as for the December 6 `X1` job in [`../../2026-12-06/qwen4-knoppenkaart/combo-checks.json`](../../2026-12-06/qwen4-knoppenkaart/combo-checks.json).

## Files

- [`analyse.json`](analyse.json) — per-session summary and, under `summary`, the median, minimum, maximum, number of runs and accepted/drafted tokens behind every number in the guide table. Each speed value is `timings.predicted_per_second` of a `measured` row in `speed.jsonl`; each 32K value is `ttft_s` or `timings.predicted_per_second` of a `speed` row in `context.jsonl`.
- [`versions.txt`](versions.txt) — `llama-server --version` and the SHA-256 of the MTP files and the three `Q4_K_M` parts, recomputed before the runs, plus the SHA-256 of the Qwen3-Coder file used in the OpenCode comparison.
- `runs/<time>-<session>/` — per server session: `command.txt`, `server.log` (shows which draft model was loaded), `speed.jsonl`, `context.jsonl` (not in the load test), `guard.jsonl` (power profile, GPU busy percentage and available memory before start, after the speed round and after stop) and `result.json` (start, stop and whether other GPU work was seen).
  - [`runs/20261209T165715-loadtest-new/`](runs/20261209T165715-loadtest-new/) — the new file loads on `b13023` and answers `LIMOEN-47`.
  - Old file: [`r1`](runs/20261209T165744-r1-old/) · [`r2`](runs/20261209T170535-r2-old/) · [`r3`](runs/20261209T171316-r3-old/). New file: [`r1`](runs/20261209T170143-r1-new/) · [`r2`](runs/20261209T170928-r2-new/) · [`r3`](runs/20261209T171704-r3-new/).
- [`opencode-qwen4-vs-qwen3-coder/`](opencode-qwen4-vs-qwen3-coder/) — the same small OpenCode 2.4.5 task as [`../../2026-12-07/qwen4-opencode.json`](../../2026-12-07/qwen4-opencode.json), run three times with Qwen3-Coder 30B-A3B `UD-Q4_K_XL` (`c1`–`c3`, `--spec-type none`) and three times with Qwen4 `Q4_K_M` plus the new MTP file (`q1`–`q3`), in turns, with a fresh server per run. Per run: `command.txt`, `opencode.json` (client config), `summary.json` (pass, tests passed, turns, tool calls and errors, client wall time in `runtime.wall_s`, per-turn server timings), `verification.stdout` (the four original tests, run independently) and `guard.jsonl`.

## Limits

- One machine, one day. The speed prompts run at temperature 0 with a fixed seed, so each file gave the same text and the same draft counts in every session; the spread between runs is machine noise. The six runs per file come from three separate server starts.
- Both files ran faster than the December 6 `X1` figure (74.0 tok/s code). The December 6 job used a different runner; why today's numbers are higher is not established.
- `gpu_busy` before start was 57–68% for every session after the first, because the previous session's server had just stopped (the counter is a running average). Other GPU work was not seen in any session (`other_gpu_work_seen: false`).
- Exact 32K lookups stayed wrong with both files (`correct: false` on all 9 `lookup` rows per file), as on December 6: the reply continued past the code. The `Q8_0` recipe 3 was not run with the new file.
- The OpenCode comparison is one small task with three runs per model. Qwen3-Coder used Qwen4's server command and sampling; only the model file, the alias and the MTP options differ (`--spec-type none` instead of the draft-model options). Its own recommended sampling was not tested.
