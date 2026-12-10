# Qwen4 on the NPU with runtime c7a6d9b — December 10, 2026

**Shared workstation · December 10, 2026, 06:02–06:47 CET.** Same machine and boot as our first run in the [parent folder](../README.md): one 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S), Ubuntu 24.04, kernel `7.0.0-44-generic`, IOMMU on, `balanced` power profile, `amdxdna` driver 0.7.0 with the NPU firmware file 1.1.2.65 linked as `npu_7.sbin`. Runtime [HawgAuto/HTR-xdna-server](https://github.com/HawgAuto/HTR-XDNA2-server-/tree/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c) at `c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c` (repository since renamed `HTR-XDNA2-server-`); for comparison, the older `0e96acddb25afdad437f696809a7ee1e507c330c` ran in the same session with the same scripts and settings. Model [hstolte/Qwen4-35B-A3B-HTR-SO4](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) at `f60bd1c5f1c6c09e07554c365e40201a6ee9fd72` (the 34 text-model files listed in the [parent README](../README.md#text-model-files)). The model ran through the runtime's Python interface from our own scripts, not through the maker's HTTP server. See [`QWEN4_STRIX_HALO.md`](../../../../../QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10).

Setup checks: the power profile was `balanced` before every run (our preflight log). [`fw-readout.txt`](fw-readout.txt) is a readout later in the same boot, after all runs: the system had been up since 04:31 CET, before our first run, `cat /sys/class/accel/accel0/device/fw_version` printed `1.1.2.65`, and the kernel log shows the driver loading `npu_7.sbin` at 04:37 and no later reload.

The answer-quality test on 40 short tasks is in [`../quality/`](../quality/README.md) and the OpenCode test against the runtime's HTTP server in [`../opencode/`](../opencode/README.md).

## Files

Each `run-*.jsonl` row is one reply. Rows with `"warmup": true` are not counted. Speed is `decode_tps` = (`tokens_out` − 1) / `decode_s`. Most files start with one plain-text load line from the runtime (`[Qwen4-35B-A3B NPU] Loaded …`). All `run-*.jsonl` files are byte-identical to the originals; see [`SHA256SUMS`](SHA256SUMS). The label in each file name is the first argument of [`scripts/run-measure.sh`](scripts/run-measure.sh); [`launches.jsonl`](launches.jsonl) lists, per label, the runtime commit, the script, the mode, the arguments, the environment and the exit code. [`script-versions.jsonl`](script-versions.jsonl) gives, per label, the SHA-256 of the benchmark script as our integrity log recorded it before the run, and whether it equals the published copy in `scripts/`.

| File | What it is | Used for in the guide |
| --- | --- | --- |
| `run-a-smoke.jsonl` | The first run of the session: base on c7a6d9b, `chat` prompt, one reply of at most 12 tokens without warm-up, with `HTR_NPU_PF_MOE=0` | The first short test in step 4 |
| `run-b-new-base.jsonl`, `run-b-old-base.jsonl` | Base, no speculation, on c7a6d9b and on 0e96acd: three prompts (`chat` 37 prompt tokens, `code` 71, `code_edit` 298), up to 256 new tokens, 1 warm-up + 5 runs each | Base 45.2–46.3 and 39.5–39.8 tok/s |
| `run-e-base.jsonl` | Base on c7a6d9b, `chat` prompt only, 1 warm-up + 5 runs | The separate chat series at 43.1 tok/s |
| `run-g-base-complete.jsonl` | Base on c7a6d9b, `code` prompt with a 512-token cap | New code at 46.1 tok/s with room for longer answers |
| `run-c-*.jsonl`, `run-b-old-k4.jsonl` | Code edit with stacked speculation, 512-token cap, 1 warm-up + 7 runs. `k3`–`k6` = `--mtp-k`, `m08`/`m12` = margin 0.8/1.2; `c-k4-ngram` and `b-old-k4` use the older n-gram drafter (`DRAFTER=ngram`), all other `c-*` files the Dual-SAM drafter. `b-old-k4` ran on 0e96acd | Code edit 160.0 (`c-k6-m08-best`), 154.9 (`c-k4-ngram`) and 137.1 (`b-old-k4`); range of the nine c7a6d9b settings 148.6–160.0 |
| `run-d-direct-new.jsonl`, `run-d-direct-old.jsonl` | Four-turn chat with MTP only (`mtp_k=3`, margin 1.2), direct generation that reads the whole prompt again each turn ([`scripts/measure_multiturn.py`](scripts/measure_multiturn.py)); round 0 is the warm-up, rounds 1–7 count | Chat 73.4 on c7a6d9b and 63.9 on 0e96acd |
| `run-d-prefix.jsonl` | The same chat through the runtime's own request scheduler with a 3 GiB prefix cache ([`scripts/measure_prefix.py`](scripts/measure_prefix.py), which loads the two scheduler classes from the runtime's `src/qwen4_server.py` without HTTP); round 0 is the warm-up, rounds 1–7 count | Chat 73.7 tok/s (72.2–77.3) |
| `run-d-fc-bf16.jsonl`, `run-d-mtp-noscreen.jsonl`, `run-d-k2.jsonl`, `run-d-k4.jsonl`, `run-d-margin08.jsonl`, `run-d-stacked.jsonl` | The prefix-cache chat with one change each (BF16 MTP projections, MTP preselection off, `mtp_k` 2 or 4, margin 0.8, stacked with Dual-SAM); rounds 1–5 count | The six slower chat settings, 66.8–73.4 |
| `run-g-long-default.jsonl`, `run-g-4096-nohead.jsonl`, `run-g-4096-autohead.jsonl` | Base on c7a6d9b with a synthetic log of 130 or 430 numbered variants of one log line (1,733 or 5,933 prompt tokens) and a one-sentence summary request, 48-token cap, 1 warm-up + 3 runs. `autohead` switches the prefill option `HTR_NPU_PF_MOE_HEAD_MIN_CC` to automatic | Longer prompts: 1.06 s and 3.14 s to read, right count in every reply |
| `grens-base.jsonl` | Replay of the same 96 tokens per base prompt in one process (2 rounds × 3 prompts) with 11 configurations under 12 labels, with the runtime's own phase timers ([`scripts/limit_profile.py`](scripts/limit_profile.py)). `kind` is `setup`, `generation`, `reference`, `replay`, `paired_tokens`, `selection` or `complete`; `setting` `default_open` and `default_close` are the same default at the start and end. The phase timers are elapsed times: `moe_routed` covers the whole expert block, including the shared expert, processor and NPU work and waiting | LM head 3.65 → 0.51 ms; 21.55 and 25.00 ms per token; 19–28 of 576 tokens differ in every setting; all 192 code-edit predictions equal to the full head |
| `gpu-busy.txt` | `gpu_busy_percent` and GTT use once per second from our sampling loop, 06:02:41–06:32:43 CET | Radeon at 0% busy, GTT unchanged, during the runs in the main table |
| `build-sha256.txt` | SHA-256 of the three libraries we built, of the `libiree.so` we built against, and of all 110 prebuilt NPU programs in `kernels/`, with the six that are new since 0e96acd listed at the top | Build check; the NPU program without source code |
| `run-log.txt` | Start and end time and exit code of every run in that session (Dutch: `einde` = end). Runs not in this folder were exploratory variants; `exit 75` means our memory guard postponed the run before the NPU was opened | Order of the runs |
| `fw-readout.txt` | NPU firmware version, boot time and the `amdxdna` kernel lines of that boot, read after all runs (host name replaced) | Firmware step |
| `upstream-lines.txt` | Lines quoted from the runtime at c7a6d9b: the maker's figures (README lines 34 and 46), the server's defaults (temperature 1.0, top-p 0.95, all interfaces, batch size), the start script, the fallback chat format and the two conditions under which the engine uses the new prefill program | Maker's figures, HTTP rules, safety notes |
| [`scripts/`](scripts/) | `run-measure.sh` (the wrapper), `preflight.sh` and `guard.py` (its checks), `measure_chat.py`, `measure_multiturn.py`, `measure_prefix.py` and `limit_profile.py` | Reproduction |

The maker's README does not describe the prompts behind its figures; our workloads follow the README's labels.

## How the chat and code-edit figures are computed

- **Four-turn chat:** per conversation, the sum of (`tokens_out` − 1) over its four turns divided by the sum of `decode_s`; the figure is the median over the counted conversations. This is not the median of the separate `decode_tps` values. On c7a6d9b every counted turn reached the 256-token cap (on 0e96acd 27 of 28), so most chat replies were cut off at the end. In `run-d-prefix` the prefix cache stayed warm across conversations: even the first turn of every counted conversation had a cache hit (`prefix_hits`).
- **Code edit:** the median of `decode_tps` over the seven counted runs. All 70 counted runs in the ten stacked code-edit files (512-token cap) returned the same complete file. The base files use the same edit prompt with a 256-token cap; there every reply stopped at the cap. A reply is complete when it contains `class LogReading`, no `class Reading`, `min(values)`, the original last line of the file and a closed code block.
- **Base:** the median per prompt; the guide gives the range of the three medians.

## Build

We cloned the runtime, checked out `c7a6d9b`, and built it with GCC 13.3.0 inside Bubblewrap (own network namespace, no `/dev/accel`, no `/dev/dri`, `bash -euxo pipefail`, so the build stopped at the first failed check). The inner build commands from our build log, with our folders replaced by `$P` (the runtime in `$P/runtime`, the Python environment with the [hrx-loom 0.3.0 wheel](https://github.com/ROCm/hrx-system/releases/download/v0.3.0/hrx_loom-0.3.0-py3-none-manylinux_2_39_x86_64.whl), SHA-256 `6252bb0df262351175bdb2c4aaca22ffa63d80d791659aa4d2fa5c92a0af426f`, in `$P/venv`, the [hrx-system headers at `e2c41a7`](https://github.com/ROCm/hrx-system/tree/e2c41a720363911c04606ce0f4417e2d55630352/runtime/src) (v0.3.0) in `$P/headers`). Our log also shows checks that only make sense inside that isolated shell (no NPU or GPU device visible) and a check for five IREE symbols; they are left out here:

```text
cd "$P/runtime"
test "$(gcc -dumpfullversion)" = 13.3.0
export IREE_HEADERS_DIR="$P/headers/runtime/src" LIBIREE_PATH="$P/venv/bin/libiree.so"
test -r "$IREE_HEADERS_DIR/iree/hal/api.h"
printf '%s  %s\n' 99b699686b7a67dd44e50c1c90b7f0eb4e38cba3d494fec4f5dbcd02a1a72b3c "$LIBIREE_PATH" | sha256sum --check
bash scripts/build_hal.sh
bash scripts/build_qwen4.sh
sha256sum libxdna_hal.so libqwen4_so4.so libqwen4_ple_ssd.so
```

Both build scripts ended with exit code 0 and GCC printed no warnings. `libxdna_hal.so` records the absolute path of `libiree.so`, so a build in another folder has another hash for that library. Inside Bubblewrap the build script also printed `awk: command not found` while showing the library size; that message is harmless. All 38 Qwen4 NPU programs that were already logged at 0e96acd kept the same hash; six files are new.

## Reproducing the runs

The scripts expect one folder with the runtime in `runtime/` (and, only for the `old` comparison runs, a git checkout of 0e96acd in `runtime-0e96acd/`), the text-model files in `model/`, the Python environment in `venv/` (`numpy` 2.2.6, `tokenizers` 0.23.3, `Jinja2` 3.1.6 and the hrx-loom 0.3.0 wheel, under Python 3.12.3), the scripts in `scripts/` and a copy of `build-sha256.txt`. The first command is the short test that ran first; then the fastest setting per task, one at a time:

```text
cd "$P"
bash scripts/run-measure.sh a-smoke new measure_chat.py base HTR_NPU_PF_MOE=0 -- --no-warmup --samples 1 --max-tokens 12 --workload chat
bash scripts/run-measure.sh b-new-base new measure_chat.py base -- --samples 5
bash scripts/run-measure.sh d-prefix new measure_prefix.py mtp -- --rounds 7 --mtp-k 3 --margin 1.2 --prefix-cache-mb 3072
bash scripts/run-measure.sh c-k6-m08-best new measure_chat.py stacked DRAFTER=dualsam -- --samples 7 --workload code_edit --mtp-k 6 --margin 0.8 --max-tokens 512
```

Check the exit code and the new `logs/run-<label>.jsonl` after each command. The other labels follow from `launches.jsonl`: extra settings such as `DRAFTER=ngram` come after the mode, the benchmark options after `--`. The wrapper refuses a label that already has results, so choose a new label to measure again. The published scripts are the final versions from the session; `script-versions.jsonl` shows which runs used earlier revisions of `measure_chat.py` (not kept) and which had no hash recorded. Some of them also recorded fewer fields: the rows of `a-smoke`, `b-new-base`, `b-old-base`, `b-old-k4`, `c-k4-ngram` and `c-k4-dualsam` have no `max_tokens` field. The grens-base replay ran as `python -IB scripts/limit_profile.py <output.jsonl>` with `env -i`, `setpriv --no-new-privs`, a 595-second time limit, the maker's 16-thread settings and `HTR_PLE_UMA=0` (see `env` in its `setup` row). We did not test a fresh install from these files.

## Redaction and privacy check

The `run-*.jsonl` files are unchanged. Changed for publication:

- `scripts/run-measure.sh`: our absolute folder paths became paths relative to the script's folder and the old runtime moved to `runtime-0e96acd/`. The lock file, the integrity checks, the preflight and the guard stay, in the same order. The integrity check compares the 110 prebuilt NPU programs and `libiree.so` with `build-sha256.txt` (for 0e96acd with the git objects of that commit) and checks that the HAL links to your `venv/bin/libiree.so`. Our original also compared the three libraries we built with our build log; your own build in another folder has other hashes, so this copy records them in the integrity log. Removed: the check that the model folder was our pinned copy and the status line of other services. The environment, time limit, `setpriv` start, private `HOME` and `TMPDIR` and arguments are unchanged. After a failed run it writes `logs/stop.txt` (our original: `meet-stop.txt`) and refuses further runs until that file is moved away.
- `scripts/preflight.sh` (our `vooraf.sh`): the host name and the status of other services on our machine are removed and the messages translated; the 45 GiB minimum, the 30-minute wait, the device check and the check for open NPU descriptors are unchanged.
- `scripts/guard.py`: the status and CPU-time checks of other services and a stricter pre-start mode for heavy tests are removed and the messages translated. Our guard read GPU load from our own sampling log when that was running; this copy always reads it from sysfs. The limits are unchanged: at least 45 GiB available before and during the run, at most 64 MiB of swap growth, memory pressure (`some avg10`) below 1.0, no NPU, I/O or driver error in the output or the kernel log, and new output at least every 90 seconds. If your account cannot read the kernel log, `kernel_rc` in the host log is not 0 and you have to watch `journalctl -k` yourself.
- We tested the published wrapper, preflight and guard with a stand-in for the Python program that does not open the NPU: a normal run, and a refusal when the lock was held, the label existed, `libiree.so` had the wrong hash, `logs/stop.txt` existed or a refused path option was given; the guard stopped a run on an NPU error line and after 90 seconds without output. We have not run the published copies on the NPU itself.
- `scripts/limit_profile.py` (run as `grens-base/meet.py`): absolute paths became relative ones, and the CPU-time accounting of other services on the machine was removed.
- `grens-base.jsonl`: the `model` and `runtime` paths in the `setup` row and the per-row CPU time of other services were removed; everything else is unchanged.
- `launches.jsonl`: written from our per-run host logs, without paths, `HOME` and `TMPDIR` (both pointed to private folders next to the scripts), and without memory samples and the status of other services.
- `script-versions.jsonl`: the script hashes from our integrity logs, without paths. `our_wrapper_sha256` and `our_guard_sha256` are hashes of our unpublished originals; they only show which runs used the same version.
- `fw-readout.txt`: the host name replaced by `<host>`.
- `build-sha256.txt`: the hash lines from our build log, with the path of `libiree.so` shortened to `venv/bin/libiree.so`.
- `gpu-busy.txt`: three columns from our per-second host log.
- `run-log.txt`: unchanged.

Not included: the per-run host logs and preflight logs (they hold the machine name, other services and kernel lines of the whole machine), runs with other model weights, the UMA runs and a few exploratory variants.

Check over this folder after the copy: a search for the account name, the host name, the names of people and of other services on the machine (with the real values, kept out of this repository), absolute home, temp and system paths, control-group paths and process IDs. Model replies mention other tools (`OpenAI-compatible`, `gpt-oss`, `Docker`); those are generated text. The general part runs as a test, `test_public_data_has_no_machine_specific_details` in [`tests/test_qwen4_npu_update.py`](../../../../../tests/test_qwen4_npu_update.py).

## Limits

- One machine, one morning. Base uses five runs per prompt, the chat seven conversations, the code edit seven runs, each after a warm-up. The NPU output differs between runs even at temperature 0, so the spread includes different texts, not only machine noise.
- The 160.0 tok/s code edit is the best of nine stacked settings and the 73.7 tok/s chat the best of seven settings with the prefix cache; the comparison rows with the same settings as 0e96acd are 154.9 and 73.4.
- All base and chat replies were capped at 256 new tokens; most stopped at the cap.
- The long prompts repeat one numbered log line; they do not show how the model handles real documents.
- Answer quality beyond the code edit and the token replay is in [`../quality/`](../quality/README.md): 40 short tasks, not the workloads of this folder.
