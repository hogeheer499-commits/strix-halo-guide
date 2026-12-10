# Qwen4 on the NPU — December 10, 2026

**Shared workstation, exploratory · December 10, 2026, 04:32–05:19 CET.** One 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S), Ubuntu 24.04, kernel `7.0.0-44-generic`, IOMMU on, `balanced` power profile unless noted, `amdxdna` driver 0.7.0 with the NPU firmware file 1.1.2.65 linked as `npu_7.sbin` (see [Firmware switch](#firmware-switch)). Runtime [HawgAuto/HTR-xdna-server](https://github.com/HawgAuto/HTR-XDNA2-server-/tree/0e96acddb25afdad437f696809a7ee1e507c330c) at `0e96acddb25afdad437f696809a7ee1e507c330c` (repository since renamed `HTR-XDNA2-server-`), model [hstolte/Qwen4-35B-A3B-HTR-SO4](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) at `f60bd1c5f1c6c09e07554c365e40201a6ee9fd72` (text-model files only). The model ran through the runtime's Python interface (`qwen4_runner.Qwen4NpuModel`) from our own scripts, as an ordinary user without a sandbox, not through the maker's HTTP server. See [`QWEN4_STRIX_HALO.md`](../../../../QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10).

This folder holds our first run, on runtime `0e96acd`. The run with the newer runtime `c7a6d9b` from later that morning, which the guide's main table uses, is in [`c7a6d9b/`](c7a6d9b/README.md). The answer-quality test on 40 short tasks is in [`quality/`](quality/README.md) and the OpenCode test against the runtime's HTTP server in [`opencode/`](opencode/README.md).

We ran our December 9 MTP tests with IOMMU off, and our December 10 draft-depth tests and overnight Radeon runs with it on. The `gpu-*.jsonl` files here contain the overnight Radeon measurements.

## Files

Each `.jsonl` row is one generation. Rows with `"warmup": true` are not counted. Speed is `decode_tps` = (`tokens_out` − 1) / `decode_s`. Some files start with one plain-text load line from the runtime (`[Qwen4-35B-A3B NPU] Loaded …`). All `.jsonl` files are byte-identical to the originals; see [`SHA256SUMS`](SHA256SUMS).

| File | What it is | Used for in the guide |
| --- | --- | --- |
| `r3-maker-base.jsonl`, `r3-maker-mtp.jsonl`, `r3-maker-stacked.jsonl` | Round 3, the maker's start-script environment ([`scripts/meet-chat2.sh`](scripts/meet-chat2.sh) `maker base mtp stacked`): three workloads (`chat` 37 prompt tokens, `code` 71, `code_edit` 298), 256 new tokens, 1 warm-up + 3 runs each, `mtp_k=3` | Base 39.8–40.0 tok/s; code edit 132.8 at `mtp_k=3`; MTP on new code 89.5 |
| `r3-multiturn-mtp.jsonl`, `r3-multiturn-stacked.jsonl` | Four-turn chat with earlier answers in the context, 3 GiB prefix cache ([`scripts/bench_multiturn.py`](scripts/bench_multiturn.py)); round 0 is the warm-up, rounds 1–3 count (12 turns) | Multi-turn chat with MTP 67.3 tok/s (58.6–71.2) |
| `r3-k2-stacked.jsonl`, `r3-k4-stacked.jsonl`, `r3-k5-stacked.jsonl`, `r3-k4m08-stacked.jsonl`, `r3-k4t512-stacked.jsonl`, `r3-k6t512-stacked.jsonl` | Stacked speculation with other `mtp_k` values; `m08` = `--margin 0.8`, `t512` = 512-token cap. Each row records `mtp_k` and `margin` | Code edit 136.3 tok/s (`k4t512`); new code 96.2 tok/s (`k5`, no longer quoted in the guide) |
| `r3-perf-base.jsonl`, `r3-perf-mtp.jsonl`, `r3-perf-stacked.jsonl` | Round 3 again with the `performance` power profile | No gain from `performance` |
| `r3-omp32-base.jsonl`, `r3-omp15-base.jsonl`, `r3-spininf-base.jsonl` | Base in the maker's environment with one change per file (the first two change two related settings): `OMP_NUM_THREADS=32 OMP_PLACES=threads`; `OMP_NUM_THREADS=15 PLE_GATHER_MAX_THREADS=15`; `GOMP_SPINCOUNT=infinite`. Run with the `performance` profile ([`scripts/meet-var.sh`](scripts/meet-var.sh)) | 32 threads 18.5–21.4, 15 threads 29.9–30.3, spin count no change |
| `chat-base.jsonl`, `chat-mtp.jsonl`, `chat-stacked.jsonl` | Round 2, our first chat script ([`scripts/meet-chat.sh`](scripts/meet-chat.sh), [`scripts/bench_chat.py`](scripts/bench_chat.py)): 8 threads, no thread pinning, 1 GiB row cache; prompts `uitleg` (explain), `code`, `samenvatting` (summary) | Base 21.1–21.4 tok/s with 8 threads; three different outputs (`output_sha256`) in three runs per prompt at temperature 0 and seed 42 |
| `npu-referentie.jsonl`, `npu-overlap.jsonl` | NPU alone and NPU while the GPU was busy ([`scripts/meet-npu.sh`](scripts/meet-npu.sh) `samen`, [`scripts/bench.py`](scripts/bench.py) `stacked --workloads repeat --lengths 512`): repetitive 512-token prompt, 128 new tokens, 8-thread environment | NPU 58.9 alone, 37.3 together |
| `gpu-solo-voor.jsonl`, `gpu-overlap.jsonl`, `gpu-solo-na.jsonl` | Our own `llama-server` on the Radeon (ggml-org Qwen4 `Q4_K_M`, llama.cpp `b13023`, Vulkan, `--ctx-size 4096`, no MTP; command in `meet-npu.sh`), driven by [`scripts/gpu_lus.py`](scripts/gpu_lus.py): 128-token replies, `decode_tps` = `timings.predicted_per_second`. `voor` = before, `na` = after | GPU 50.6 alone; 43.2 for the 4 requests that started and ended inside the NPU window (first `start_unix` to last `end_unix` in `npu-overlap.jsonl`, warm-up included: 17 s) |
| `gpu-busy.txt` | `gpu_busy_percent` and GTT use once per second from our sampling loop, 04:32:44–05:19:37 | Radeon at 0% busy during the runs without the GPU test (once-per-second samples; this does not prove the GPU was never opened) |
| `run-log.txt` | Run log with start and end time, exit code and power profile of every step (Dutch). Cut at 05:19:37; later tuning runs that night are not part of this publication | Order, power profile per run, firmware switch |
| `host-before.txt` | Host check at 04:32, before the firmware switch: kernel command line without `amd_iommu=off`, 35 IOMMU groups, firmware `1.0.0.166`, no `SVA bind device failed` | Setup |
| `kernel-log.txt` | `amdxdna` and `amdgpu` kernel lines of that boot. At 04:37:30 the driver loaded `amdnpu/17f0_11/npu_7.sbin` after the link was added and the driver reloaded | Firmware step |
| `amdf-info.txt` | `amdf-info --device=xdna --activate` after the switch: `Activation: OK` | Setup |
| [`scripts/`](scripts/) | Measurement scripts with machine-specific checks removed and local paths shortened (see below). [`scripts/analyse_avond.py`](scripts/analyse_avond.py) computed the overlap window | Reproduction |

Labels inside the logs and scripts are Dutch: `verloop` = run log, `voor`/`na` = before/after, `energiestand` = power profile, `samen` = together, `referentie` = reference, `ronde` = round.

### How each round was started

`meet-chat2.sh` and `meet-var.sh` write `r3-<label>-<mode>.jsonl`. The log records the label and the extra environment variables, but not the extra script arguments, so the last four lines below are reconstructed from the file names, the `mtp_k`/`margin` fields in each row and the reply lengths:

```text
bash meet-chat2.sh maker base mtp stacked
bash meet-chat2.sh perf base mtp stacked
bash meet-var.sh spininf base GOMP_SPINCOUNT=infinite
bash meet-var.sh omp32 base OMP_NUM_THREADS=32 OMP_PLACES=threads
bash meet-var.sh omp15 base OMP_NUM_THREADS=15 PLE_GATHER_MAX_THREADS=15
BENCH=bench_multiturn.py bash meet-var.sh multiturn mtp        # reconstructed
EXTRA="--mtp-k 5" bash meet-var.sh k5 stacked                  # reconstructed; likewise k2, k4
EXTRA="--mtp-k 4 --margin 0.8" bash meet-var.sh k4m08 stacked  # reconstructed
EXTRA="--mtp-k 4 --max-tokens 512" bash meet-var.sh k4t512 stacked  # reconstructed; likewise k6t512
```

`bench_chat2.py` got its `--mtp-k` and `--margin` options at 05:14, after the `maker` and `perf` rounds. Those rows have no `mtp_k` field; they used the runner's defaults (`mtp_k=3`, `mtp_min_margin=1.2` in `qwen4_runner.generate_stream`).

## Firmware switch

At 04:32 the driver had loaded firmware `1.0.0.166` (`host-before.txt`). `amdf-info --activate` succeeded, but the first real run (`npu-rookproef`) ended with exit 1 at 04:33:15 (`run-log.txt`). Its error output was overwritten by the successful rerun at 04:38. Our notes recorded the error as `libamdf FIRMWARE status 0x00000001`; no file here contains it. We linked `npu_7.sbin` to the 1.1.2.65 file and reloaded the driver. At 04:37:30 the kernel logged `Load firmware amdnpu/17f0_11/npu_7.sbin` (`kernel-log.txt`), and every later run finished with exit 0. We did not save the version readout right after the reload, so the version 1.1.2.65 comes from the file the link points to; a readout later in the same boot, after all runs, printed `1.1.2.65`, and the kernel log shows no later driver reload ([`c7a6d9b/fw-readout.txt`](c7a6d9b/fw-readout.txt)). The `SVA bind device failed` message with IOMMU off is from an earlier boot and is not in this folder.

## Reproducing the runs

The scripts expect one benchmark folder with the scripts at its top level, the runtime at `0e96acd` in `runtime/` (built with the maker's `scripts/build_hal.sh` and `scripts/build_qwen4.sh`), the text-model files in `model/`, a Python environment in `venv/` (we used `numpy` 2.2.6, `tokenizers` 0.23.3, `Jinja2` 3.1.6 and the hrx-loom 0.3.0 wheel, which provides `libiree.so`), and writable `logs/avond/` and `avondplan/home/` folders. `meet-chat2.sh` does not create `logs/avond/`. `meet-npu.sh` also contains the steps for the first contact, the smoke test and the overlap; its checks of other work on the shared machine were removed, so do not use it as a safety check. We did not test a fresh install from these files.

### Text-model files

The 34 files we downloaded from the model at revision `f60bd1c5f1c6c09e07554c365e40201a6ee9fd72` (56,973,018,880 bytes in total; names, sizes and hashes matched the Hugging Face metadata). The model repository has 59 files; we left out the other 25, among them the vision files, the Jinja chat template and the four `.py` files.

```text
codebook_i8.npy
codebook_k5_i8.npy
embed_tokens.bf16.bin
lut_k5_vldb4x32.bin
lut_vldb4x32.bin
manifest_mtp.json
manifest_qwen4.json
params_mtp.npz
params_qwen4.npz
ple_bf16_00.bin
ple_bf16_01.bin
ple_bf16_02.bin
ple_bf16_03.bin
ple_bf16_04.bin
ple_bf16_05.bin
ple_bf16_06.bin
ple_bf16_07.bin
ple_ssd_manifest.json
scales_moe.bin
scales_mtp_moe.bin
tokenizer.json
weights_bf16_aux.bin
weights_dense_so4_k5.bin
weights_moe_00.bin
weights_moe_01.bin
weights_moe_02.bin
weights_moe_03.bin
weights_mtp_aux_bf16.bin
weights_mtp_dense_so4.bin
weights_mtp_moe.bin
wsum_dense.bin
wsum_moe.bin
wsum_mtp_dense.bin
wsum_mtp_moe.bin
```

## Redaction and privacy check

The data files (`*.jsonl`) are unchanged. In the text files and scripts, the experiment folder became `.`, the llama.cpp folder `./llama-b13023`, the GGUF folder `qwen4-35b-a3b-gguf/` (the guide's names), the host name `<host>` and the root file-system UUID `<redacted>`. Lines about other services and users on the shared machine, a refused port of another service, local notes and internal review documents were replaced by `[redacted]` or removed from comments (in `meet-npu.sh` with a no-op `:` so the script still parses). Not included: the full per-second host log (only the three columns in `gpu-busy.txt`), process-ID files, the GPU server log, the memory-guard log, empty error files, round 1 (`npu-base/mtp/stacked`), the end-of-night check and everything after 05:19:37.

Check over this folder after the copy: a search for the account name, the host name, the names of people and of other services on the machine (with the real values, kept out of this repository), absolute home and temp paths, system service names, process IDs, IPv4 addresses other than 127.0.0.1, the word `user`, and port numbers. The general part runs as a test, `test_public_data_has_no_machine_specific_details` in [`tests/test_qwen4_npu_update.py`](../../../../tests/test_qwen4_npu_update.py).

Result on December 10, 2026: no account name, host name, names, absolute home or temp paths, service names, process IDs or other IPv4 addresses. The word `user` occurs only in the Bubblewrap option `--unshare-user` in `meet-npu.sh` and in chat roles. The only port numbers are `:8102` (the runtime's own port, checked to be free) and `:18742` (our own `llama-server`). Outside `scripts/`, the word `pid` does not occur; inside `scripts/` it is only a shell variable name.

## Limits

- One machine, one night. Each NPU median uses three runs after a warm-up (the chat: 12 turns in three rounds); the GPU baseline used 15 requests and the overlap 4. The NPU output differs between runs even at temperature 0, so the spread includes different texts, not only machine noise.
- The longest NPU prompt was 881 tokens. Only `bench.py` refuses prompts over 1,000 tokens; the other scripts use short fixed prompts.
- The overlap test lasted 17 seconds, with a repetitive prompt on the NPU and our first 8-thread environment.
- The variant runs `omp32`, `omp15` and `spininf` used the `performance` power profile; `performance` showed no consistent gain in `r3-perf-*.jsonl`.
- The maker's README does not describe the prompts behind those figures; our workloads follow the README's labels.
