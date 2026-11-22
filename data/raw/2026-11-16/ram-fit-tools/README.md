# RAM-fit tool checks — 2026-11-16

Both tools recognize the Ryzen AI MAX+ 395 / Strix Halo shared-memory system.
llmfit reports 124.94 for both RAM and the shared GPU pool, matching Linux's
124.94 GiB usable total on this 128GB Beelink GTR9 Pro. whichllm reports the same
system RAM in bytes, but its GPU total is **128.5 GiB**, exceeding both physical
capacity and the Linux total. Do not use that GPU figure as an available-memory
budget. This is a hardware-detection and CLI check, not a model-fit or speed
measurement.

## Installation and commands

Installed both PyPI packages into a new, isolated Python virtual environment,
without sudo or changes to the system Python: llmfit **1.1.20**, whichllm
**0.6.8**, Python **3.12.3**. Both upstream READMEs document pip installation:
[llmfit](https://github.com/AlexsJones/llmfit#uv--pip),
[whichllm](https://github.com/Andyyyy64/whichllm#quick-start).
Versions are recorded in [versions.json](versions.json).

With that environment's executables on PATH, all four commands exited **0**:

```bash
llmfit system --json
llmfit --max-context 4096 recommend --json --limit 3
whichllm hardware --json
whichllm --context-length 4096 --top 3 --json
```

[commands.txt](commands.txt) records UTC timestamps and exit codes. The JSON
files below retain selected fields from actual stdout, with their values
unchanged. Provider paths, disk space, the optional RAM-bandwidth probe and
unrelated catalog fields are omitted. Generated model-run commands are omitted
because they were not executed.

## Observed hardware and limitation

- [llmfit-system.json](llmfit-system.json): CPU and GPU identify `AMD RYZEN AI
  MAX+ 395 w/ Radeon 8060S`, GPU is marked integrated, `unified_memory: true`,
  `total_ram_gb: 124.94` and `gpu_vram_gb: 124.94`. Those numeric values match
  GiB, despite the field names.
- [whichllm-hardware.json](whichllm-hardware.json): `Strix Halo [Radeon
  Graphics]`, `shared_memory: true`, `ram_bytes: 134153773056`,
  `vram_bytes: 137975824384`.
- [hardware-reference.txt](hardware-reference.txt): `/proc/meminfo` reports
  `MemTotal: 131009544 kB` (134,153,773,056 bytes / 124.94 GiB). The AMD sysfs
  values are 536,870,912 bytes VRAM and 137,438,953,472 bytes GTT. Their sum is
  exactly whichllm's 137,975,824,384 bytes / 128.5 GiB. The installed whichllm
  0.6.8 code, `whichllm/hardware/amd.py`, `_make_gpu`, adds VRAM and GTT for
  shared-memory APUs. That configured limit is not physical memory.
- The recommendation output still uses 135,828,340,736 bytes / 126.5 GiB after
  whichllm's default 2 GiB headroom, above Linux's 124.94 GiB total. The hardware
  name and shared-memory classification pass; the GPU memory budget does not.
  Leave room for the operating system, runtime and context with either tool.

The upstream detection fixes are merged:
[llmfit #842 — resolve generic AMD/ATI Strix Halo identity](https://github.com/AlexsJones/llmfit/pull/842)
and [whichllm #154 — detect Strix Halo by AMD PCI id](https://github.com/Andyyyy64/whichllm/pull/154),
checked 2026-11-16. The latter deliberately uses a family name rather than
inferring an exact GPU SKU from the PCI ID.

## Recommendation output is not guide evidence of model fit

[llmfit-recommend.json](llmfit-recommend.json) and
[whichllm-recommend.json](whichllm-recommend.json) show three recommendations
at a requested 4,096-token context. Their rankings, fit labels, bandwidth
assumptions and token rates belong to the tools. They are not new guide
recommendations or measured generation speeds. whichllm used its index built
2026-11-15T10:58:04Z.

No model was downloaded or loaded, and no inference or network-exposure test
was performed for this bundle. Background workloads remained active and were
not controlled; available RAM changes between commands. Only this native Linux
128GB host was checked, not 32/64/96/192GB machines or Windows. No memory override
was supplied to hide the detected discrepancy.
