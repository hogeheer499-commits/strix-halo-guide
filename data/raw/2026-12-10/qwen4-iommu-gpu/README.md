# Qwen4 on the Radeon with IOMMU on and off — `llama-bench`, December 9 and 10, 2026

**Shared workstation, exploratory.** One 128 GB Beelink GTR9 Pro (Ryzen AI Max+ 395, Radeon 8060S, Ubuntu 24.04, kernel `7.0.0-44-generic`), llama.cpp `b13023` (`7258196bf`) on Vulkan, the ggml-org `Q4_K_M` file at revision `06c1bf24` (the same three parts as in [`../qwen4-mtp-draft-depth/versions.txt`](../qwen4-mtp-draft-depth/versions.txt)). IOMMU off on December 9, on on December 10, with a reboot in between. All files are redacted for public release: the local model path is reduced to the guide's folder name `qwen4-35b-a3b-gguf/`, and private hostnames, accounts, process IDs and details of other processes on the machine are omitted. See [`QWEN4_STRIX_HALO.md`](../../../../QWEN4_STRIX_HALO.md#how-to-get-it-working), step 1.

## The command

Both days used these settings (the December 9 command, from `iommu-off-2026-12-09-r1-command.txt`, first line):

```text
./llama-b13023/llama-bench -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf -dev Vulkan0 -ngl 99 -fa on -ctk f16 -ctv f16 -lm mmap -lzm auto -b 256 -ub 128 -p 512 -n 128 -r 5 -v -o jsonl
```

The December 10 command line was not saved as a file. Its `jsonl` rows record the same build and settings as the December 9 rows: `n_batch` 256, `n_ubatch` 128, `flash_attn` 1, `type_k` and `type_v` `f16`, `n_gpu_layers` 99, `devices` `Vulkan0`, `load_mode` `mmap`, `lazy_mode` `auto`, `n_prompt` 512 and `n_gen` 128, with five samples each.

## Results

Each value is `avg_ts` of one row (the mean of its five samples).

| Run | IOMMU | When (CET) | `pp512` tok/s | `tg128` tok/s | File |
| --- | --- | --- | ---: | ---: | --- |
| December 9, r1 | off | 19:25 | 926.03 | 50.34 | [`iommu-off-2026-12-09-r1.jsonl`](iommu-off-2026-12-09-r1.jsonl) |
| December 9, r2 | off | 19:59 | 898.95 | 51.10 | [`iommu-off-2026-12-09-r2.jsonl`](iommu-off-2026-12-09-r2.jsonl) |
| December 10, run 1 | on | 15:28 | 794.67 | 49.31 | [`iommu-on-2026-12-10-run1.jsonl`](iommu-on-2026-12-10-run1.jsonl) |
| December 10, run 2 | on | 15:28 | 852.37 | 49.77 | [`iommu-on-2026-12-10-run2.jsonl`](iommu-on-2026-12-10-run2.jsonl) |
| December 10, run 3 | on | 15:28 | 854.36 | 49.93 | [`iommu-on-2026-12-10-run3.jsonl`](iommu-on-2026-12-10-run3.jsonl) |

- `pp512`: 833.80 tok/s with IOMMU on (mean of all three runs) against 912.49 with IOMMU off (mean of r1 and r2), 8.6% lower. Without run 1, the mean with IOMMU on is 853.37 (6.5% lower).
- `tg128`: 49.67 tok/s with IOMMU on (mean of all three runs) against 50.72 with IOMMU off, 2.1% lower.
- Run 1 with IOMMU on was the lowest `pp512` run; its first sample was 761.2 tok/s. We do not know why.

## Files

- `iommu-on-2026-12-10-run1.jsonl`, `-run2.jsonl`, `-run3.jsonl` — the three runs with IOMMU on, in this order, 15:28–15:29 CET.
- [`iommu-on-2026-12-10-meta.txt`](iommu-on-2026-12-10-meta.txt) — start and end times. Its first lines belong to an earlier series in the same boot (14:54–14:56) and record the `balanced` power profile, no `amd_iommu=off` on the kernel command line (`cmdline-iommu-off=0`) and 35 IOMMU groups. The lines starting with `schoon` ("clean") belong to the three runs above.
- `iommu-off-2026-12-09-r1.jsonl` and `-r2.jsonl` — the `pp512`/`tg128` rows of two December 9 runs, copied unchanged apart from the model path. Each comes with its `-command.txt` (the second line is a separate 16K prompt test that is not used here), `-result.json` (return codes, a scan of the error output and whether other GPU work was seen) and `-guard.jsonl` (power profile `balanced`, GPU busy percentage and available memory before and after).
- [`boot-check.txt`](boot-check.txt) — where the IOMMU state comes from: the kernel journal shows `amd_iommu=off` on the command line of the boot that ran from December 6 21:47 to December 10 04:31, which includes both December 9 runs, and three `SVA bind device failed` errors from the NPU driver in that boot. The current boot started on December 10 at 04:31 without that option, has 35 IOMMU groups and includes the December 10 runs.

## Left out

- Three earlier IOMMU-on series from December 10, 14:54–14:56, are not included. They used other settings (flash attention `auto` and load mode `auto` instead of `on` and `mmap`), so they are not comparable with the December 9 runs.
- The error output of the December 10 runs (only `llama-bench` start-up lines with local paths) is not included.

## What we redacted

- The local model path in the `jsonl` rows and command files is replaced by `qwen4-35b-a3b-gguf/`; the `llama-bench` path by `./llama-b13023/`.
- Removed from the December 9 result and guard files: process IDs, monotonic clock readings and the CPU time and state of other services on the machine. Only the outcome `other_gpu_work_seen` is kept.
- In `boot-check.txt`: the hostname, the boot IDs and the root file-system UUID.

## Limits

- We ran two tests with IOMMU off and three with it on, on one machine on consecutive days, with a reboot in between. The two December 9 runs already differed by 3% in `pp512`. These runs cannot separate the effect of the IOMMU setting from the change of day and the reboot.
- For the December 10 runs, the power profile and other GPU work were not recorded separately; the power profile was `balanced` at 14:54 and in the MTP draft-depth runs at 15:10–15:16 ([`../qwen4-mtp-draft-depth/`](../qwen4-mtp-draft-depth/README.md)).
- This is a synthetic `llama-bench` test, not a chat or server workload.
