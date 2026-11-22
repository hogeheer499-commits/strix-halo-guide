# llama.cpp b12321 Vulkan MoE Concurrency Sentinel

Date: 2026-11-12

System: Beelink GTR9 Pro, Ryzen AI MAX+ 395 / Radeon 8060S, 128 GB unified memory.

This sentinel checks whether the 8-to-9 parallel-sequence throughput cliff
documented in [`MOE_CONCURRENCY.md`](../../../../MOE_CONCURRENCY.md) still
exists in the official `llama.cpp` b12321 Ubuntu Vulkan build. That build
includes upstream pull request
[#29182](https://github.com/ggml-org/llama.cpp/pull/29182) ("vulkan: MOE aware
mul_mat_id tile selection"), merged on 2026-09-29.

The official b10034 build from the
[July sentinel](../../2026-07-16/llamacpp-b10034-vulkan-sentinel/) was run in
the same session as a control, interleaved with the first three b12321 repeats,
so the two builds share the same kernel, Mesa, power state and day.

## Source And Model

- current release: `llama.cpp` b12321, source commit `09338b85e8b230742fa56f93a1d9f0bf006ca2d3`
- current release-asset SHA-256: `b59b32ec229cd8e8c62a5965c8733376143d865147b511a7bfc242a2a6e357cd`
- control release: `llama.cpp` b10034, source commit `505b1ed15ca80e2a19f12ff4ac365e40fb374053`
- Qwen3-Coder 30B-A3B `UD-Q4_K_XL`: SHA-256 `2841aa314d916434860cfb8990347528dcdfe5c350dbcb9d1461dbee88ff2533`, re-hashed on the run date

Only the 30B model was measured. The Qwen3-Next 80B-A3B artifact from the July
sentinel was no longer on the test system, so the 80B row has no November
counterpart.

Library hashes, host state and driver are in
[`host-snapshot.txt`](host-snapshot.txt).

## Command Shape

```bash
llama-batched-bench \
  -m MODEL.gguf \
  -c 65536 -ngl 999 -fa on \
  -ctk q4_0 -ctv q4_0 --load-mode none \
  -npp 512 -ntg 128 -npl 8,9 \
  --output-format jsonl
```

b12321 no longer accepts `--no-mmap`; the same setting is now
`--load-mode none`. The control build was run with `--no-mmap`, as in July. The
first attempt used `--no-mmap` for both builds and b12321 exited at once:
[`first-attempt-b12321-no-mmap.stderr.txt`](first-attempt-b12321-no-mmap.stderr.txt).
That attempt is not part of the result.

The wrapper waits for a sub-50 C start, records one-second sysfs telemetry and
aborts at 95 C.

## Result

| Build | Repeats | np8 decode mean | np9 decode mean | 8-to-9 change | Read |
| --- | ---: | ---: | ---: | ---: | --- |
| b10034, same-day control | 3 | 238.31 t/s | 143.97 t/s | -39.59% | Cliff reproduces on the July build. |
| b12321, current official | 8 | 256.30 t/s | 162.06 t/s | -36.77% | Cliff persists. |

Both rates are higher on b12321 than on the control (np8 +7.6%, np9 +12.6%),
but the drop from eight to nine sequences is about as deep as before.

The b12321 np9 repeats were tightly grouped: 159.25-162.60 t/s. The np8 repeats
were not: 229.46 t/s on the first run, then values near 255 and near 264 t/s
(254.08-264.28 over repeats 2-8). Every np8 value is the first measurement
after a model load, so this spread may be a warm-up effect; it was not
investigated. Leaving out the first repeat gives 260.14 t/s at np8 and a change
of -37.73%.

This is a latest-runtime regression sentinel, not a new speed headline. It
shows that b12321 has not removed the concurrency cliff on this model. The
b9979 campaign remains the source for the opt-in density-gate comparison; that
patch was not rebuilt or re-measured against b12321.

## Limits

- One system, one model, one day.
- Host differences from July: kernel 7.0.0-38 instead of 6.19.4, Mesa 26.2.6,
  power profile `balanced`, GPU DPM level `auto`. The same-day control exists
  because of these differences.
- The first three b12321 repeats were interleaved with the control; repeats 4-8
  were added afterwards because of the np8 spread.

## Evidence

- [`summary.csv`](summary.csv): parsed prompt, decode and combined throughput per repeat
- `qwen30-b10034-r*.jsonl`, `qwen30-b12321-r*.jsonl`: complete benchmark output per repeat
- `qwen30-*.stderr.txt`: backend warnings per repeat
- `qwen30-*.telemetry.csv`: one-second temperature, PPT, clock and utilization telemetry
- [`telemetry-summary.json`](telemetry-summary.json): aggregate telemetry scope and values
- [`run-sentinel.sh`](run-sentinel.sh), [`run-sentinel-extra.sh`](run-sentinel-extra.sh): the benchmark wrappers; local paths were replaced by `~`-style defaults for publication
- [`host-snapshot.txt`](host-snapshot.txt): host, build, model and driver state

`amdgpu` `power1_average` is package telemetry, not measured wall power.
