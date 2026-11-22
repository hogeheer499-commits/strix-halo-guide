# kyuz0 Vulkan/RADV toolbox check — 2026-11-16

**Pass for the existing pinned July image:** rootless Podman detected the Radeon
8060S and completed all three pp512/tg128 repetitions with the local 30B GGUF.
This is a routine compatibility measurement with background load, not a headline
benchmark or a qualification of today's floating image tag or Cockpit installer.

## Sources and scope

Read [kyuz0's README](https://github.com/kyuz0/amd-strix-halo-toolboxes/blob/52563952ec9deb759faf3b8a1c7c69f1ac05adab/README.md)
at source commit `52563952ec9deb759faf3b8a1c7c69f1ac05adab`.
Upstream recommends AI Toolbox Cockpit for normal installation and updates,
and lists `vulkan-radv` as its stable compatibility choice. Its manual Vulkan
creation example uses Toolbx, followed by `llama-cli --list-devices`; inference
uses full GPU offload, flash attention and resident loading.

The task explicitly requested Podman and reuse of a suitable local image.
Therefore this check reused the guide's previously proven
[minimal rootless Podman route](../../2026-07-29/kyuz0-toolbox-cross-oem-validation/README.md),
with `-fa on --load-mode none` following upstream's inference guidance.
`on` is the spelling documented by this binary's benchmark help for enabled
flash attention. Names, `--pull=never`, `--network=none` and the existing storage
root constrain this run. This is a direct Podman adaptation, not an execution
of the preferred Cockpit installation or the Toolbx create/enter commands.

## Host and exact artifacts

- Beelink GTR9 Pro, Ryzen AI MAX+ 395 / Radeon 8060S; Ubuntu 24.04.5 LTS,
  kernel `7.0.0-38-generic`; rootless Podman `4.9.3`.
- Image tag: `docker.io/kyuz0/amd-strix-halo-toolboxes:vulkan-radv`.
- Manifest digest: `sha256:dd3f8423e847d98752d799ba04fc30139a152f27e1e13e8684ad52ab7e4d39f2`.
- Image ID: `sha256:67407c6f3a8a91a04a1af1e483669a4531e5a70dd41638465e622843cc571867`.
- Image created `2026-07-29T17:27:26Z`; size `1972386863` bytes (1.97 GB).
  No image was pulled. This does not establish the digest of today's upstream tag.
- Bundled llama.cpp: `10182 (afeebe103)`; container Mesa/RADV package
  `mesa-vulkan-drivers-25.3.6-3.fc43.x86_64`.
- Model: `Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf`, already on disk;
  complete file size `17665334432` bytes; read-only single-file bind mount.
- Model SHA-256: `2841aa314d916434860cfb8990347528dcdfe5c350dbcb9d1461dbee88ff2533`.
  This matches the July check. The benchmark's `model_size=17659361280`
  reports tensor bytes, not the full GGUF file size.

See [image inspection](local-image-inspect.json), [model hash](model-sha256.txt),
[runtime stdout](runtime.stdout) and [runtime stderr](runtime.stderr).

## Commands and acceptance

Local account paths in this evidence bundle use the `${HOME}` placeholder.
The `--root` option below reuses this host's pre-existing model-disk image store;
it is unnecessary when an image is in the normal Podman store. It does not
require root privileges. Full executed argument vectors are in
[commands.jsonl](commands.jsonl).

GPU check used the same image, device and read-only mount as below, with
`--name kyuz0-check-20261116-runtime` and the command `llama-cli --list-devices`.
It returned `Vulkan0: AMD Radeon 8060S Graphics (RADV GFX1151)`; exit status 0.
The same short-lived container recorded version, benchmark help and Mesa package.

```bash
podman --root "${HOME}/models/.podman-kyuz0-validation" run \
  --rm --pull=never --name kyuz0-check-20261116-bench --network=none \
  --device /dev/dri \
  -v "${HOME}/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf:/models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf:ro" \
  sha256:67407c6f3a8a91a04a1af1e483669a4531e5a70dd41638465e622843cc571867 \
  llama-bench -m /models/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL.gguf \
  -p 512 -n 128 -r 3 -b 2048 -ub 512 \
  -ngl 999 -fa on --load-mode none -dev Vulkan0 -o jsonl
```

Run: `2026-11-16T01:36:15+01:00` to `01:36:25+01:00`; exit status 0.
pp512: **1224.58 ± 4.07 t/s**; three samples 1220.36, 1228.48, 1224.90.
tg128: **93.21 ± 0.67 t/s**; three samples 93.6951, 93.4943, 92.4418.
The JSON confirms Vulkan0, 999 GPU layers, flash attention enabled, resident
loading and three samples per test. Raw output: [benchmark.jsonl](benchmark.jsonl),
[stderr](benchmark.stderr), [exit record](benchmark-exit.json).
The AMX diagnostic in stderr did not prevent completion; no CPU fallback is
inferred from that diagnostic.

## Comparison and background conditions

The guide's [benchmark CSV](../../../benchmarks.csv) has a 2026-07-29 Vulkan/RADV
row for the same GGUF and `10182 afeebe103`: **1370.47 pp512 / 92.16 tg128**.
The current routine measurement is lower on prompt processing and similar on
generation. This is not a regression or improvement finding: the older row used
five repeats and mmap loading, a different host kernel and different background
conditions. The previous raw model hash and image digest match this run.
The [captured CSV rows](guide-comparison-rows.json) use the historical
512-token shorthand for pp512. The generation rows are separate tg128 tests.

Before the run, `free -g` reported 124 GiB total and 103 GiB available, with
6 GiB of swap already used. The one-second sampling during this short benchmark
reported at least 87.40 GiB available, load average 3.15–3.27, two Ollama-named
processes (aggregate RSS at most 78.42 MiB) and GPU busy up to 98%.
These samples do not isolate activity from other processes, rule out a concurrent
Ollama request or measure its interference. No unrelated workload was stopped.
See [memory before](memory-before.stdout), [memory after](memory-after.stdout)
and [aggregate telemetry](telemetry.jsonl); no raw process command lines were saved.

## License, cleanup and checks

On 2026-11-16 GitHub reported `license: null` for kyuz0's repository, and the
recursive source tree contained no LICENSE, LICENCE, COPYING or NOTICE file.
Thus a repository license could not be established. The image's MIT labels are
inherited Fedora base-image labels and do not establish a license for kyuz0's
recipes. See [repository API capture](upstream-repository.json),
[license-path query output](upstream-license-paths.txt) and
[source/query metadata](upstream-source.json).

Both own containers (`kyuz0-check-20261116-runtime` and
`kyuz0-check-20261116-bench`) used `--rm` and were absent after completion.
The two pre-existing containers in the selected store were left untouched. The existing
image was retained. Root free space was 41.84 GB before the captured run,
41.71 GB minimum during the benchmark and 41.69 GB at the post-run snapshot,
above both the 25 GB floor and 30 GB retention threshold. No cleanup of others'
images, models or processes was performed. See [containers before](containers-before.stdout),
[containers after](containers-after.stdout), [disk before](disk-before.stdout),
[disk after](disk-after.stdout) and [discovery caveat](setup-notes.txt).

Repository validation passed (3547 tracked files); unit tests passed (114 tests).
The new evidence files also received explicit link, sensitive-content, JSON,
result and cleanup checks because the repository validator scans tracked files.
No README/docs/CSV recommendation or headline was changed, committed or pushed.
Cockpit, a fresh installation, the current remote image, ROCm, API serving,
answer quality and long-context behavior were not tested in this run.
