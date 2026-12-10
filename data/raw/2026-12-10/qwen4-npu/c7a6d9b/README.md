# Qwen4 on the NPU with runtime c7a6d9b — December 10, 2026

**Shared workstation · December 10, 2026, 06:02–06:47 CET.** Same machine and boot as our first run in the [parent folder](../README.md): one 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S), Ubuntu 24.04, kernel `7.0.0-44-generic`, IOMMU on, `balanced` power profile, `amdxdna` driver 0.7.0 with the NPU firmware file 1.1.2.65 linked as `npu_7.sbin`. Runtime [HawgAuto/HTR-xdna-server](https://github.com/HawgAuto/HTR-XDNA2-server-/tree/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c) at `c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c` (repository since renamed `HTR-XDNA2-server-`); for comparison, the older `0e96acddb25afdad437f696809a7ee1e507c330c` ran in the same session with the same scripts and settings. Model [hstolte/Qwen4-35B-A3B-HTR-SO4](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) at `f60bd1c5f1c6c09e07554c365e40201a6ee9fd72` (the 34 text-model files listed in the [parent README](../README.md#text-model-files)). The model ran through the runtime's Python interface from our own scripts, not through the maker's HTTP server. See [`QWEN4_STRIX_HALO.md`](../../../../../QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10).

Setup checks: the power profile was `balanced` before every run (our preflight log). The system had been up since 04:31 CET, before our first run, and at 07:41 CET, after all runs, `cat /sys/class/accel/accel0/device/fw_version` printed `1.1.2.65`.

## Files

Each `run-*.jsonl` row is one reply. Rows with `"warmup": true` are not counted. Speed is `decode_tps` = (`tokens_out` − 1) / `decode_s`. Most files start with one plain-text load line from the runtime (`[Qwen4-35B-A3B NPU] Loaded …`). All `run-*.jsonl` files are byte-identical to the originals; see [`SHA256SUMS`](SHA256SUMS). The label in each file name is the first argument of [`scripts/run-measure.sh`](scripts/run-measure.sh); [`launches.jsonl`](launches.jsonl) lists, per label, the runtime commit, the script, the mode, the arguments, the environment and the exit code.

| File | What it is | Used for in the guide |
| --- | --- | --- |
| `run-b-new-base.jsonl`, `run-b-old-base.jsonl` | Base, no speculation, on c7a6d9b and on 0e96acd: three prompts (`chat` 37 prompt tokens, `code` 71, `code_edit` 298), up to 256 new tokens, 1 warm-up + 5 runs each | Base 45.2–46.3 and 39.5–39.8 tok/s |
| `run-e-base.jsonl` | Base on c7a6d9b, `chat` prompt only, 1 warm-up + 5 runs | The separate chat series at 43.1 tok/s |
| `run-g-base-complete.jsonl` | Base on c7a6d9b, `code` prompt with a 512-token cap | New code at 46.1 tok/s with room for longer answers |
| `run-c-*.jsonl`, `run-b-old-k4.jsonl` | Code edit with stacked speculation, 512-token cap, 1 warm-up + 7 runs. `k3`–`k6` = `--mtp-k`, `m08`/`m12` = margin 0.8/1.2; `c-k4-ngram` and `b-old-k4` use the older n-gram drafter (`DRAFTER=ngram`), all other `c-*` files the Dual-SAM drafter. `b-old-k4` ran on 0e96acd | Code edit 160.0 (`c-k6-m08-best`), 154.9 (`c-k4-ngram`) and 137.1 (`b-old-k4`); range of the nine c7a6d9b settings 148.6–160.0 |
| `run-d-direct-new.jsonl`, `run-d-direct-old.jsonl` | Four-turn chat with MTP only (`mtp_k=3`, margin 1.2), direct generation that reads the whole prompt again each turn ([`scripts/measure_multiturn.py`](scripts/measure_multiturn.py)); round 0 is the warm-up, rounds 1–7 count | Chat 73.4 on c7a6d9b and 63.9 on 0e96acd |
| `run-d-prefix.jsonl` | The same chat through the runtime's own request scheduler with a 3 GiB prefix cache ([`scripts/measure_prefix.py`](scripts/measure_prefix.py), which loads the two scheduler classes from the runtime's `src/qwen4_server.py` without HTTP); round 0 is the warm-up, rounds 1–7 count | Chat 73.7 tok/s (72.2–77.3) |
| `run-d-fc-bf16.jsonl`, `run-d-mtp-noscreen.jsonl`, `run-d-k2.jsonl`, `run-d-k4.jsonl`, `run-d-margin08.jsonl`, `run-d-stacked.jsonl` | The prefix-cache chat with one change each (BF16 MTP projections, MTP preselection off, `mtp_k` 2 or 4, margin 0.8, stacked with Dual-SAM); rounds 1–5 count | The six slower chat settings, 66.8–73.4 |
| `run-g-long-default.jsonl`, `run-g-4096-nohead.jsonl`, `run-g-4096-autohead.jsonl` | Base on c7a6d9b with a synthetic log of 130 or 430 identical lines (1,733 or 5,933 prompt tokens) and a one-sentence summary request, 48-token cap, 1 warm-up + 3 runs. `autohead` switches the prefill option `HTR_NPU_PF_MOE_HEAD_MIN_CC` to automatic | Longer prompts: 1.06 s and 3.14 s to read, right count in every reply |
| `grens-base.jsonl` | Replay of the same 96 tokens per base prompt with twelve settings in one process (2 rounds × 3 prompts), with the runtime's own phase timers ([`scripts/limit_profile.py`](scripts/limit_profile.py)). `kind` is `setup`, `generation`, `reference`, `replay`, `paired_tokens`, `selection` or `complete`; `setting` `default_open` and `default_close` are the default at the start and end | LM head 3.65 → 0.51 ms; 21.55 and 25.00 ms per token; 19–28 of 576 tokens differ in every setting |
| `gpu-busy.txt` | `gpu_busy_percent` and GTT use once per second from our sampling loop, 06:02:41–06:32:43 CET | Radeon at 0% busy, GTT unchanged, during the runs in the main table |
| `build-sha256.txt` | SHA-256 of the three libraries we built, of the `libiree.so` we built against, and of all 110 prebuilt NPU programs in `kernels/`, with the six that are new since 0e96acd listed at the top | Build check; the NPU program without source code |
| `run-log.txt` | Start and end time and exit code of every run in that session (Dutch: `einde` = end). Runs not in this folder were exploratory variants; `exit 75` means our memory guard postponed the run before the NPU was opened | Order of the runs |
| [`scripts/`](scripts/) | `run-measure.sh` (the wrapper), `measure_chat.py`, `measure_multiturn.py`, `measure_prefix.py` and `limit_profile.py` | Reproduction |

The maker's README does not describe the prompts behind its figures; our workloads follow the README's labels.

## How the chat and code-edit figures are computed

- **Four-turn chat:** per conversation, the sum of (`tokens_out` − 1) over its four turns divided by the sum of `decode_s`; the figure is the median over the counted conversations. On c7a6d9b every counted turn reached the 256-token cap (on 0e96acd 27 of 28), so most chat replies were cut off at the end.
- **Code edit:** the median of `decode_tps` over the seven counted runs. A reply is complete when it contains `class LogReading`, no `class Reading`, `min(values)`, the original last line of the file and a closed code block.
- **Base:** the median per prompt; the guide gives the range of the three medians.

## Build

We cloned the runtime, checked out `c7a6d9b`, and built it with GCC 13.3.0 inside Bubblewrap (own network namespace, no `/dev/accel`, no `/dev/dri`). The commands from our build log, with our folders replaced by `$P` (the runtime in `$P/runtime`, the Python environment with the hrx-loom 0.3.0 wheel in `$P/venv`, the hrx-system v0.3.0 headers in `$P/headers`):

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

Both build scripts ended with exit code 0 and GCC printed no warnings. Inside Bubblewrap the build script also printed `awk: command not found` while showing the library size; that message is harmless. All 38 Qwen4 NPU programs that were already logged at 0e96acd kept the same hash; six files are new.

## Reproducing the runs

The scripts expect one folder with the runtime in `runtime/` (and, only for the `old` comparison runs, 0e96acd in `runtime-0e96acd/`), the text-model files in `model/`, the Python environment in `venv/` (`numpy` 2.2.6, `tokenizers` 0.23.3, `Jinja2` 3.1.6 and the hrx-loom 0.3.0 wheel, under Python 3.12.3) and the scripts in `scripts/`. From that folder:

```text
bash scripts/run-measure.sh b-new-base new measure_chat.py base -- --samples 5
bash scripts/run-measure.sh d-prefix new measure_prefix.py mtp -- --rounds 7 --mtp-k 3 --margin 1.2 --prefix-cache-mb 3072
bash scripts/run-measure.sh c-k6-m08-best new measure_chat.py stacked DRAFTER=dualsam -- --samples 7 --workload code_edit --mtp-k 6 --margin 0.8 --max-tokens 512
```

The other labels follow from `launches.jsonl`: extra settings such as `DRAFTER=ngram` come after the mode, the benchmark options after `--`. The grens-base replay ran as `python -IB scripts/limit_profile.py <output.jsonl>` with `env -i`, `setpriv --no-new-privs`, a 595-second time limit, the maker's 16-thread settings and `HTR_PLE_UMA=0` (see `env` in its `setup` row). We did not test a fresh install from these files.

## Redaction and privacy check

The `run-*.jsonl` files are unchanged. Changed for publication:

- `scripts/run-measure.sh`: our absolute folder paths became paths relative to the script's folder, the old runtime moved to `runtime-0e96acd/`, and the parts that only make sense on our shared machine are removed: the lock file that kept one NPU job at a time, the memory guard (it also sampled memory and GPU load and stopped a run on kernel errors), the preflight log and the integrity check of every library and NPU program against our build log. The guard's output capture became a plain redirect to `logs/run-<label>.jsonl` and `.stderr`. The environment, time limit, `setpriv` start and arguments are unchanged.
- `scripts/limit_profile.py` (run as `grens-base/meet.py`): absolute paths became relative ones, and the CPU-time accounting of other services on the machine was removed.
- `grens-base.jsonl`: the `model` and `runtime` paths in the `setup` row and the per-row CPU time of other services were removed; everything else is unchanged.
- `launches.jsonl`: written from our per-run host logs, without paths, `HOME` and `TMPDIR`, and without memory samples and the status of other services.
- `build-sha256.txt`: the hash lines from our build log, with the path of `libiree.so` shortened to `venv/bin/libiree.so`.
- `gpu-busy.txt`: three columns from our per-second host log.
- `run-log.txt`: unchanged.

Not included: the per-run host logs and preflight logs (they hold the machine name, other services and kernel lines of the whole machine), the K3 model runs, the UMA runs and a few exploratory variants.

Check over this folder after the copy: a search for the account name, the host name, the names of people and of other services on the machine (with the real values, kept out of this repository), absolute home, temp and system paths, control-group paths and process IDs. Model replies mention other tools (`OpenAI-compatible`, `gpt-oss`, `Docker`); those are generated text. The general part runs as a test, `test_public_data_has_no_machine_specific_details` in [`tests/test_qwen4_npu_update.py`](../../../../../tests/test_qwen4_npu_update.py).

## Limits

- One machine, one morning. Base uses five runs per prompt, the chat seven conversations, the code edit seven runs, each after a warm-up. The NPU output differs between runs even at temperature 0, so the spread includes different texts, not only machine noise.
- The 160.0 tok/s code edit is the best of nine stacked settings and the 73.7 tok/s chat the best of seven settings with the prefix cache; the comparison rows with the same settings as 0e96acd are 154.9 and 73.4.
- All base and chat replies were capped at 256 new tokens; most stopped at the cap.
- The long prompts repeat one line; they do not show how the model handles real documents.
- Answer quality was checked on the code edit and in the token replay only.
