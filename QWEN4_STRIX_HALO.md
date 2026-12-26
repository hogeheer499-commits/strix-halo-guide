# Qwen4-35B-A3B on AMD Strix Halo

[Choose your PC and get setup steps](https://strixhaloguide.com/qwen4-strix-halo/?from=qwen4#config-builder), or [see the tested settings and benchmark charts](https://strixhaloguide.com/qwen4-strix-halo/?from=qwen4).

**Qwen4 runs well on a 128 GB Strix Halo, but the default settings leave speed behind and one memory-saving option breaks it.** We ran 55 tests on a Beelink GTR9 Pro (Radeon 8060S, Dec 6, 2026) to find out which settings are worth changing.

**December 24–25 update.** [Compare five Qwen4 setups](QWEN4_FIVE_SETUPS.md), including Gufo and Crucible. The table below describes the original December 6 runs. Neither container in our [Ollama retest](QWEN4_FIVE_SETUPS.md#why-ollama-gave-us-791-and-922) matched the original two-reply code average.

## Pick your setup in 10 seconds

| You want… | Use this | What we measured |
| --- | --- | --- |
| **Everyday chat and code, least effort** | Ollama + a 3-line settings file (~36.98 GB download) → [Recipe 1](#recommended-strix-halo-recipes) | **92.2 tok/s** code · **80.9** short answers · **64.8** prose (stock default gave 70.8 / 56.1 / 50.0) |
| **Documents around 32K tokens** | `llama.cpp` with larger read batches (34.90 GB model download) → [Recipe 2](#recommended-strix-halo-recipes) | 33,792-token slot · fresh 32K first text in **30.7 s** instead of 46.0 s · exact lookups **0/6** |
| **The best code results we measured** | `llama.cpp` + the larger `Q8_0` file + thinking (51.01 GB model download) → [Recipe 3](#recommended-strix-halo-recipes) | Python repair **3/3** (smaller Q4 file: 1/3), **45.45 s** median · coding agent **4/4** tests in **22.6 s** |

All three were measured on one 128 GB machine. Other RAM size? Start at [Which quant fits my RAM?](#which-quant-fits-my-ram).

## Use the local Linux setup helper

On Ubuntu 24.04, you need Git, Python 3.10 or later, Mesa RADV and `vulkaninfo` (from `vulkan-tools`). Use a filesystem that supports hard links, such as ext4 or Btrfs.

If `vulkaninfo` is missing, install `vulkan-tools`:

```bash
sudo apt install -y vulkan-tools
```

Open a terminal in the folder where you want to keep the guide. If you already have this version, open a terminal in its directory.

```bash
git clone --depth 1 https://github.com/hogeheer499-commits/strix-halo-guide &&
  cd strix-halo-guide
```

From the guide folder, run this command and open the address it prints.

```bash
python3 scripts/qwen4_wizard.py --folder ~/qwen4-setup
```

Use a new folder in your home directory that only you can write to. Files the helper downloads are checked against a pinned SHA-256 before use. Everything the helper saves lands in the one folder you choose. Its offline Radeon check uses b12992 with the Q4 text weights at 2K and stops when the check finishes. Choose **Start Qwen4** to run the documents or Q8_0 recipe until you press **Stop Qwen4** or Ctrl+C. [View the launcher script](scripts/qwen4_wizard.py). You can also [compare setups with the online recipe picker](https://strixhaloguide.com/qwen4-strix-halo/?from=qwen4#config-builder).

**Rather do it together?** The guide stays free and complete. [Live Setup](https://strixhaloguide.com/services/?from=qwen4#live-setup) is one remote session on your own PC: you start the connection, we set up Qwen4, and you see every command before it runs. Up to 90 minutes, at a fixed price, for 128 GB with Ubuntu 24.04. It ends with Qwen4 answering, or with the exact blocker and the next steps in writing.

## Three things we learned

- **Ollama's default was slower than off.** `qwen4:35b-a3b` ships with a draft-ahead setting of 4. For prose that ran at 50.0 tok/s, against 63.6 with drafting switched off. Setting it to 2 is the fix. <sub>(`draft_num_predict 2`; use `1` for long prose: 72.9 tok/s)</sub>
- **A separate 128K setup found one code.** In B4, a fresh synthetic document (`131,072` tokens in a `132,096`-token slot, MTP off) reached its first words in **151.9 s** at 25.5 GiB peak graphics memory and found the planted code. The cached follow-up returned a heading instead of the second code. The compressed `q8_0` cache produced only `////` on 1 of 3 seeds at 64K, so keep the default. <sub>(`-b 2048 -ub 2048`, `f16` KV; 32K wait 27.6 s with MTP off)</sub>
- With Q8_0 and thinking enabled, our Python repair passed in all three attempts. `Q8_0` with thinking and `MTP 2` finished the Python repair in **45.45 s** median (`-34.4%` vs 69.28 s without MTP) and completed a multi-file coding-agent loop in 6 turns with `0` tool errors (including literal empty `new_text: ""`).

**Curious how far it can go?** Two community builders gave permission to share their own results, which we have not reproduced. **Ciru.ai (`@ciruai`)** reached **93.8 tok/s** single-stream (**207.2 tok/s** across 4 streams) on a 128 GB Strix Halo with a custom runtime (`hrx-loom 0.3.0`). **Box Wrench (`@boxwrenchx`)** let Qwen4 build playable games, CAD engines and the 8-World Voxel benchmark unattended across **76 runs**—on two Radeon AI PRO R9700 GPUs rather than a Strix Halo. **Fail-Safe** ran **40 hidden-test coding tasks** on two Corsair Strix Halo boxes with Gufo 0.40.0 and the same Unsloth file we tested: **29 passed**, at about **2 J per token** at the wall. [See community builds & demos →](#external-results-you-may-have-seen)

![Qwen4-35B-A3B default vs tuned summary on 128 GB Strix Halo](charts/qwen4_before_after_tuning.svg)

Our benchmark runner measured a full hardware `PASS` for the offline `llama.cpp` 2K self-test on December 6. The native Ollama `0.40.21` Vulkan check also passed that day (`balanced`). On one English prompt offering two tools, Qwen4 succeeded in 3/3 attempts on both `llama.cpp` and Ollama (Qwen3.6: 0/3). Both models returned four documented facts and flagged the missing fifth fact in 3/3 attempts. [Copyable tuned recipes](#recommended-strix-halo-recipes) · [Beelink measurements and limits](#measured-on-our-beelink)

**On Linux with a Radeon 8060S?** Run the [2K check](#run-the-offline-radeon-check) and share your one-line result in [GitHub Discussions](https://github.com/hogeheer499-commits/strix-halo-guide/discussions). **On a 192 GB Framework with a Radeon 8065S?** The check does not support that GPU yet. Share your GPU, settings and what happened instead.

To try the same ggml-org `Q4_K_M` weights on Linux, start with one 2,048-token slot. The 32.90 GB model alone takes about **44 minutes at 100 Mbit/s** under ideal conditions, before verification and load. A Framework Desktop with a Radeon 8060S can use these instructions as a starting point. The 192 GB Radeon 8065S configuration needs its own check. [Qwen model card and Apache 2.0 license][qwen]

[Pick a quant](#which-quant-fits-my-ram) · [Run the GPU check](#run-the-offline-radeon-check) · [Copyable tuned recipes](#recommended-strix-halo-recipes) · [Knob map](#which-settings-are-worth-changing) · [Compare Qwen4 and Qwen3.6](#should-i-switch-from-qwen36) · [Use Ollama](#ollama-on-linux) · [Windows and LM Studio](#windows-and-lm-studio) · [Fix a failure](#troubleshooting)

## Which quant fits my RAM?

| Installed RAM | What to try | Evidence and limits |
| --- | --- | --- |
| **32 GB** | Use the [smaller chat model](docs/models.md#ram-32gb) first. Lower-bit Qwen4 with its lookup table on SSD is an experiment. | The pinned Q4 uses about 30.64 GiB of files before the OS, context and runtime. A fully resident Q4 session would leave too little headroom. There is no 32 GB Qwen4 task result here. |
| **64 GB** | Start with **ggml-org Q4_K_M**, lazy loading, 2K and one slot. Consider 8–32K only after the text check and a real longer prompt with RAM to spare. | On a physical 64 GB EVO-X2 with earlier ggml-org files and Vulkan b12973, the owner reported Q8 swapping with about 2.8 GB free. With `--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`, they reported about 21.2 GB free with a warm cache. Their 80K document task finished in about 119 seconds on Q4 and 121 seconds on Q8. This guide's split Q4 route is unmeasured on 64 GB. [EVO-X2 owner test][evo64] |
| **96 GB** | Start with **ggml-org Q4_K_M**. Compare Unsloth Q4 or ggml-org Q8 only with a task you can grade. | Candidate settings for physical 96 GB. Use the vendor's memory profile and check available RAM, actual prompt tokens and swap. |
| **128 GB** | **ggml-org Q4_K_M** first. Compare **Unsloth UD-Q4_K_XL** on the same task. Try **ggml-org Q8_0** if Q4 misses details you can verify. | We measured this Q4 on a 128 GB Beelink with the Radeon 8060S. More bits increase storage and memory cost. Compare formats using a task you can grade. [Measurements](#measured-on-our-beelink) |
| **192 GB** | **Q4_K_M** is a candidate for a first text trial. Compare Q8_0 on a task you can grade. | The 192 GB Framework Desktop uses Ryzen AI Max+ PRO 495 and Radeon **8065S**. The Linux self-test below requires an **8060S**. This guide has no measured Qwen4 result for the 192 GB configuration. [192 GB buyer notes](docs/best-strix-halo-mini-pc.md#128gb-or-192gb) |

These are published file sizes on disk, shown in decimal GB and converted to binary GiB. Runtime RAM use depends on which pages are resident, the context and working buffers. [ggml-org file metadata][ggfiles] · [Unsloth files][unsfiles] · [Ollama manifest][ollmanifest]

| Artifact | Text weights on disk | Optional or bundled files |
| --- | ---: | --- |
| ggml-org `Q4_K_M`, `06c1bf24`, 3 parts | 32.90 GB / 30.64 GiB | Separate Q8 image projector (0.61 GB) and Q8 MTP draft (2.01 GB) |
| Unsloth `UD-Q4_K_XL`, `85a51187`, 2 parts | 36.24 GB / 33.75 GiB | Built-in MTP head, separate BF16 image projector |
| ggml-org `Q8_0`, `06c1bf24`, 3 parts | 49.00 GB / 45.64 GiB | Same separate ggml-org projector and draft. Q4_K_M and Q8_0 both use IQ4_NL for the lookup table at this revision. |
| Unsloth `UD-Q8_K_XL`, `85a51187`, 2 parts | 62.29 GB / 58.01 GiB | Its own table and quant recipe. Check draft compatibility with your runtime. |
| Ollama `qwen4:35b-a3b` | 36.08 GB / 33.60 GiB | Bundled 0.90 GB BF16 projector. About 36.98 GB together. |

**Why is a 35B model this big?** About 3B of the 35B main parameters are active per token. There is also a roughly 20B-parameter n-gram lookup table, called PLE, and an optional roughly 2B-parameter MTP draft head. The lookup table is about 10.73 GiB in the pinned ggml-org Q4. Lazy loading reads its rows from the memory-mapped file as needed. Linux can cache those pages in RAM, so cold SSD reads and warm repeats can behave differently. Add the OS, working buffers and context to the planning budget. Dedicated UMA and dynamic GTT on this iGPU draw from the same physical RAM. [Qwen model card][qwen] · [ggml-org conversion notes][ggmodel] · [AMD memory setup][amdmemory]

On the shared 128 GB Beelink, we also tried three Qwen4 files in llama-server with one fixed English prompt per task and three seeds. Power profiles were recorded at the two endpoints of each run. These scores apply to these files and prompts in llama.cpp. For a matched `balanced` speed comparison of these files on `b13023`, and our `Q8_0` results on the Python repair task (3/3 with thinking on), see [Which settings are worth changing?](#which-settings-are-worth-changing). [Saved answers and grading][evidence-part1-tasks]

| Qwen4 file in llama-server | Document extraction | Tool round trip | Python repair | Power before → after |
| --- | ---: | ---: | ---: | --- |
| ggml-org `Q4_K_M` | 3/3 | 3/3 | 1/3 | power-saver → balanced |
| Unsloth `UD-Q4_K_XL` | 3/3 | 3/3 | 0/3 | power-saver → balanced |
| Ollama `Q4_K_M` weight file | 3/3 | 3/3 | 0/3 | balanced → balanced |

## Run the offline Radeon check

Start on native x86-64 Ubuntu 24.04 with a Radeon 8060S. Follow the [Ubuntu installation section](README.md#phase-2-ubuntu-2404-installation) if you need Ubuntu. You need Git. Open a terminal in the folder where you want to keep the guide. If you already have this version, open a terminal in its directory. Check that `scripts/check_qwen4.py` is present.

```bash
git clone --depth 1 https://github.com/hogeheer499-commits/strix-halo-guide &&
  cd strix-halo-guide
```

### 1. Check the disk and the Radeon

From the guide directory, use Bash, Python 3.10 or later, Mesa RADV, `vulkaninfo` (Ubuntu's `vulkan-tools` package), `curl`, `sha256sum` (from `coreutils`) and `tar`. Use a filesystem that supports hard links, such as ext4 or Btrfs. Terminal check: about 35.20 GB free. Close other large workloads for the first check.

Using the local setup helper for the Radeon check on **64 or 96 GB RAM**? Local setup helper: about 33.12 GB free. On **128 GB RAM**, choose the [documents recipe](#recommended-strix-halo-recipes) and use its helper disk space figure.

```bash
df -h .
free -h
vulkaninfo --summary
```

If `vulkaninfo` is missing, install `vulkan-tools` from the Ubuntu package manager and repeat this step. Wait until it lists an integrated AMD **Radeon 8060S** with the Mesa RADV driver before downloading. A generic name such as `STRIX_HALO` or `gfx1151` alone leaves the GPU model unverified. In `free -h`, this text check requires at least **52 GiB total visible to Linux and 43 GiB available**, including before `--prepare` downloads the model. If either is lower, close large workloads and check your machine's firmware memory allocation. A large fixed reservation can leave too little visible RAM even on a machine with 64 GB or more installed. [AMD memory setup][amdmemory] · [Framework memory instructions][framework] · [128 GB Ubuntu boot profile](README.md#phase-1-bios-configuration)

### 2. Download and verify the runtime and weights

Download the Ubuntu Vulkan build **b12992**, commit `a274a3948`, and keep its shared libraries beside the executable. If you already have this verified runtime and all three verified GGUF parts, go to step 3. If you just have the runtime, run only the Python command below. [llama.cpp b12992 release][b12992]

```bash
curl -fLO https://github.com/ggml-org/llama.cpp/releases/download/b12992/llama-b12992-bin-ubuntu-vulkan-x64.tar.gz &&
  printf '%s  %s\n' '9ba95dc6ab2ee30011d1c7c640587c7be82bf4b94cd531cb363651a0f7e0d893' 'llama-b12992-bin-ubuntu-vulkan-x64.tar.gz' |
  sha256sum --check &&
  tar -xzf llama-b12992-bin-ubuntu-vulkan-x64.tar.gz
```

```bash
python3 scripts/check_qwen4.py --prepare --llama-server ./llama-b12992/llama-server
```

Wait for `PREPARED`. The helper downloads just the three pinned Q4_K_M parts into `qwen4-35b-a3b-gguf/` and verifies each SHA-256. Run the same command again after a dropped connection to resume. If a complete file fails verification, move the filename identified in the error aside and retry. The older 36 GB single-file conversion has different hashes. Use `--model-dir /path/to/your/folder` with both commands if you keep the parts somewhere else. [Pinned GGUF files][ggfiles] · [Self-test source](scripts/check_qwen4.py)

### 3. Run the offline check

You can disconnect now. Keep `vmstat 1` visible in a second terminal and read the new rows after the first summary row. If `si` and `so` keep showing swap activity and the desktop slows down, press **Ctrl+C** in the self-test terminal. The helper shuts down the server it started.

**Hardware status.** On December 6, 2026, our benchmark runner measured a full hardware `PASS` with the `b12992` self-test on our 128 GB Beelink (`balanced`): all 41/41 layers offloaded to Radeon 8060S RADV (`19,861.44 MiB` Vulkan model buffer), both `known_answer` and `extraction` checks passed, with one cold and three warm runs. [December 6 self-test PASS][evidence-1206-runner] Earlier December 5 attempts had hit a memory-pressure guard and a strict JSON-fence check that is now fixed. [Earlier 2K result][evidence-selftest] A replay with external networking blocked and a separate Framework hardware result remain open.

```bash
python3 scripts/check_qwen4.py --self-test --llama-server ./llama-b12992/llama-server --json qwen4-self-test.json
```

On December 7, this exact command passed on our 128 GB Beelink: 41/41 layers on the Radeon 8060S and 50.43 tok/s warm median. [December 7 corrected command result][evidence-1207-check]

On success, expect `Known code: LIMOEN-47`, an `Extracted fields:` line with date `2031-07-14`, `crates` equal to `27` and `carrier` equal to `null`, then a line beginning with `PASS` and identifying `Radeon-8060S-RADV`. A failure prints `FAIL` with a reason. The check verifies the shards again and uses its own loopback server and API key. It checks the response model ID, one slot at 2,048 tokens, both answers and full GPU layer offload in that session. GPU activity during generation requires a separate observation. [llama-server b12992 options][llserver]

The extraction reply must stop normally and contain exactly one valid JSON object. It may be bare or inside a single Markdown code block that opens with three backticks and the lowercase tag `json`. Put the closing fence on its own line with at least three backticks. Either fence may start with up to three spaces. Extra text and duplicate fields fail the check. For another attempt, keep the first report and choose a new filename, such as `--json qwen4-self-test-2.json`.

For a hardware result, save a new local JSON report with both answers, the server log and all three warm samples. Record activity on the selected GPU during a request if you can. The copyable result labels Linux-visible RAM and adds installed RAM only if supplied, for example with `--installed-ram-gb 128`. Its llama.cpp decode rate divides output tokens by the server-reported decode time. Keep the report local until you have removed paths and other private details. The first request uses a fresh server and may benefit from Linux's file cache after checksum verification. The self-test's runtime, including JSON and result output, defaults to a 15-minute limit, plus up to two seconds for owned-server cleanup.

In the `PASS` measured by our benchmark runner on December 6 (`balanced`, 533 prompt tokens, 0 cached, 128-token cap), the cold sample reached first visible text in **0.854 s** (**50.29 tokens/s**). Across the three warm repeats, median time to first visible text was **0.781 s** and median decode speed was **50.38 tokens/s** (range **50.24–50.47 tokens/s**). In the archived December 5 single-sample capture before the fence fix, first text appeared after 1.02 s at 49.38 tokens/s self-test (49.00 tokens/s server). [December 6 self-test PASS][evidence-1206-runner] · [Archived December 5 capture][evidence-selftest]

## Ollama on Linux

Ollama added Qwen4 support in **0.40.21**. Check the running daemon. The guide's Qwen3.6 Quick Start pins **0.40.16** for new installations. This recipe needs Ollama `0.40.21` or newer. Install or update Ollama, or pick a llama.cpp recipe below, which the helper can download for you. For a separate, already working local Ollama installation, select its loopback address and disable cloud features in the server configuration before testing. [Ollama 0.40.21 release][ollrelease] · [Ollama local-only configuration][olloffline]

```bash
export OLLAMA_HOST=127.0.0.1:11434
curl --noproxy '*' -fsS "http://$OLLAMA_HOST/api/version"
```

Continue on 0.40.21 or a newer release that supports the model. Pull the tag once. Tags can move. Before testing, save the short manifest ID from `ollama list` and the matching full digest from `/api/tags`. In the Modelfile output, record the text blob from `FROM` and the model's `PARAMETER` lines. The reference prefixes were `2590105c1e3f` for the manifest and `daea797ee6a0` for the text blob on December 5, 2026. [Tag][olltag] · [Reference manifest][ollmanifest]

```bash
ollama pull qwen4:35b-a3b &&
  ollama list &&
  curl --noproxy '*' -fsS "http://$OLLAMA_HOST/api/tags" &&
  ollama show --modelfile qwen4:35b-a3b
```

On a systemd installation, open `journalctl -u ollama -n 100 -f` in a second terminal. Match the runner start line to this model's blob and the request you are about to make. For a manually started daemon, inspect its terminal log. Make one native API request with thinking and MTP off.

```bash
curl --noproxy '*' -fsS --max-time 180 "http://$OLLAMA_HOST/api/chat" \
  -H 'Content-Type: application/json' --data-binary @- <<'JSON' && ollama ps
{
  "model": "qwen4:35b-a3b",
  "messages": [{"role": "user", "content": "Test note: delivery on Tuesday, 18 boxes, code LIMOEN-47. Reply with the code only."}],
  "think": false,
  "stream": false,
  "keep_alive": "5m",
  "options": {"num_ctx": 2048, "num_predict": 24, "draft_num_predict": 0, "temperature": 0}
}
JSON
```

Record the visible answer (`message.content` should be `LIMOEN-47`), `done: true` and `done_reason: "stop"`. Expect the matching model at **100% GPU** with context 2048 in `ollama ps`. Record the runner start line, device and backend from the log. If you cannot match a runner line that identifies the backend, report **backend unverified**. The status shows allocation at the moment you inspect it. If the row disappeared, make a fresh request and check immediately. The bundled tag defaults to four draft tokens (`draft_num_predict: 4`), which **slowed prose and short answers down** in our December 6 tests (`50.0` vs `63.6 tok/s` off); override it to `1` (prose) or `2` (code) via request options or a custom `Modelfile` (see [Recipe 1](#recommended-strix-halo-recipes)). [Ollama tag parameters][olltag] · [Ollama Vulkan docs][ollgpu]

On December 6, 2026, our isolated native Ollama `0.40.21` Vulkan run returned `PASS` on the 128 GB Beelink (`balanced`, pinned manifest `2590105c1e3f`, text blob `daea797ee6a0`). The live runner log confirmed `Vulkan0` on **AMD Radeon 8060S Graphics (RADV)** with **42/42 GPU layers** (`20,695.5 MiB` model buffer, `94%` peak GPU busy, `size_vram = size = 22.2 GB`). At 2,048 context with the tag's default MTP 4, the cold request took **22.1 s** to first text (`21.4 s` loading, **103.1 tok/s** decode) and three repeats averaged a **96.1 tok/s** median (**0.045 s** median TTFT with `529/533` cached prompt tokens). Three warm native tool round-trips all passed (**3/3**, median **1.12 s**). A separate 4,096-context sweep measured `draft_num_predict` 0–4—see [Which settings are worth changing?](#which-settings-are-worth-changing). [December 6 Ollama PASS][evidence-1206]

## Windows and LM Studio

The Qwen4 catalog entry supports thinking, image input and tools. The **LM Studio route on a Windows Beelink with 64 GB reserved for graphics and a 64K task is unverified here**. A fixed 64 GB GPU allocation on a 128 GB machine and an installed 64 GB machine have different memory budgets. Gufo-Win's published performance applies to Gufo-Win. [LM Studio catalog][lm] · [Windows owner's setup question][winquestion] · [Gufo-Win 0.8.0][gufowin]

1. In LM Studio, open **System → Runtime** and select a Qwen4-capable **Vulkan llama.cpp** runtime. Check that it selects your Radeon: an 8060S, or an 8065S on the 192 GB Framework. This guide has no verified minimum LM Studio runtime build.
2. Load a Q4 from the Qwen4 catalog. Set context to 2,048, start with one chat, and set **Reasoning Effort → Off** for the first check. Ask the fictional code question above. Check the load panel or runtime log for actual AMD offload and the chat for `LIMOEN-47`.
3. Before changing the BIOS, check the effective GPU budget, system RAM headroom and the vendor's memory instructions. Increase context in steps. To see whether this setup helps your existing Qwen3.8 workload, run the same document task on Qwen3.8 and Qwen4 at a 64K context, with the same input and output budget. Record the answer, time to first visible text, Task Manager GPU activity during generation and remaining system memory. Include the app, inference runtime, driver, quant, GPU allocation and whether MTP was active. This configuration still awaits an owner result. [LM Studio per-model settings][lmload] · [Framework memory instructions][framework] · [Windows setup reference](WINDOWS_START.md)

## Settings for daily use

### Recommended Strix Halo recipes

Use the [online setup picker](https://strixhaloguide.com/qwen4-strix-halo/?from=qwen4#config-builder) to choose your PC or runtime. Compare the three measured recipes below. For the [local Linux setup helper](#use-the-local-linux-setup-helper), use a new folder in your home directory that only you can write to. Run the daily llama.cpp commands from that work folder after extracting b13023 alongside the model directories. For a manual start, download the named GGUF files from [the pinned revision][ggfiles] and save them at the paths in the command. Keep every numbered shard next to the first one.

Reusing files you already have? Copy each file into the subfolder listed under Model, files and disk space. Keep runtime archives in the folder you chose. The helper checks them before use. Before every start the helper checks the files again against their pinned SHA-256. A program already running as your user can still change a file between the check and its use.

These three copyable recipes come directly from our December 6 tuning and combined-setting checks on the 128 GB Beelink GTR9 Pro (`b13023` Vulkan/RADV and Ollama `0.40.21`, `balanced`). Keep `b12992` only for the pinned self-test above; use **`b13023`** (or newer, including the `#33701` named-tool fix, `#33702`/`#33778` MTP fixes and `#33800` RDNA3/4 Vulkan vision speedup) for daily work. [llama.cpp b13023 release][b13023] · [Full knob map](#which-settings-are-worth-changing)

**1. Fastest daily chat and code on Ollama (verified `Modelfile` fixing slow default `draft_num_predict 4`):**

Manual command: about 37.06 GB free. You need Ollama installed for this recipe. Run it in your terminal. This recipe needs Ollama `0.40.21` or newer. Install or update Ollama, or pick a llama.cpp recipe below, which the helper can download for you.

In our 4,096-context native `/api/chat` speed sweep (`think: false`, temperature `0`, 256-token cap, second set without per-job power logging), the stock `qwen4:35b-a3b` default of `draft_num_predict 4` slowed prose down from `63.6` to `50.0 tok/s`, whereas `draft_num_predict 2` reached **91.4 tok/s** on code and **77.7 tok/s** on short answers, and `1` reached **72.9 tok/s** on prose and **87.7 tok/s** on code. We then verified the `ollama create` alias below directly on the Beelink (`B1`, `balanced`, `size_vram = size = 22.2 GB`, `context_length = 4096`) **without** passing `draft_num_predict` or `num_ctx` in the API request: it averaged **92.2 tok/s** on code (`89.4 / 95.0`), **80.9 tok/s** on short answers (`81.9 / 79.9`), and **64.8 tok/s** on prose (`61.6 / 68.0`). Use `draft_num_predict 1` if you write mostly long prose:

```bash
cat <<'EOF' > Modelfile.qwen4-tuned
FROM qwen4:35b-a3b
PARAMETER num_ctx 4096
PARAMETER draft_num_predict 2
EOF
ollama create qwen4-tuned -f Modelfile.qwen4-tuned
```

Then start a chat with the tuned model.

```bash
ollama run qwen4-tuned
```

**2. Documents around 32K tokens + fast code on `llama.cpp` (`b13023`, `-b 2048 -ub 2048`, `f16` KV, `MTP 2`):**

Local setup helper: about 35.16 GB free. Manual command: about 35.12 GB free.

Requires the three pinned ggml-org `Q4_K_M` shards (`32.90 GB`) plus `mtp-Qwen4-35B-A3B-Q8_0.gguf` (`2.01 GB`) from revision `06c1bf24` (**34.90 GB** for both). Tested combined (`X1`, `balanced`): **74.0 tok/s** code (82.4% draft acceptance) and peak GTT **24.3 GiB**. The tuned 32K recipe began replying in 30.7 seconds. Our baseline took 46.0 seconds. Exact 32K lookups remained `0/6` because replies continued past the code. Keep `--cache-type-k f16 --cache-type-v f16`: `q8_0` KV cache produced only `////` on 1 of 3 seeds at 64K. Drop `--spec-type draft-mtp` (use `--spec-type none`) if you want the fastest measured 32K first-token wait (**27.6 s**, second set), or drop back to `-b 256 -ub 128` if your workflow sends many tiny cached follow-ups (`0.29 s` vs `2.08–2.28 s`).

<sub>New · December 9, 2026</sub> Qwen's new MTP file, measured: code 4.7% faster. [Get the new file](#try-the-new-mtp-file-with-the-q4-recipe)

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias qwen4-tuned --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 33792 --parallel 1 \
  --batch-size 2048 --ubatch-size 2048 --flash-attn on \
  --cache-type-k f16 --cache-type-v f16 --load-mode mmap --lazy-mode auto \
  --cache-ram 0 --no-mmproj --no-webui --jinja \
  --spec-type draft-mtp --spec-draft-model qwen4-35b-a3b-gguf/mtp-Qwen4-35B-A3B-Q8_0.gguf \
  --spec-draft-device Vulkan0 --spec-draft-ngl all --spec-draft-n-max 2 \
  --reasoning off --temp 0.7 --top-p 0.80 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0
```

The server needs a moment to load the model. Wait until its terminal shows `model loaded` and `listening on`, then send your first request.

Send this request from a second terminal and look for LIMOEN-47 in the reply.

```bash
curl --noproxy '*' -fsS --max-time 180 http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' --data-binary @- <<'JSON'
{
  "model": "qwen4-tuned",
  "messages": [
    {
      "role": "user",
      "content": "Test note: delivery on Tuesday, 18 boxes, code LIMOEN-47. Reply with the code only."
    }
  ],
  "max_tokens": 128,
  "stream": false,
  "chat_template_kwargs": {
    "enable_thinking": false
  }
}
JSON
```

**3. Best measured coding accuracy on 128 GB (`ggml-org Q8_0` + thinking + `MTP 2`):**

Local setup helper or manual command: about 51.23 GB free.

Requires the three pinned ggml-org `Q8_0` shards (`49.00 GB`) plus `mtp-Qwen4-35B-A3B-Q8_0.gguf` (`2.01 GB`) from revision `06c1bf24` (**51.01 GB** for both). On our Python repair task (3 seeds, client request with `"max_tokens": 6144` and `"chat_template_kwargs": {"enable_thinking": true, "reasoning_effort": "high"}`), Q4 passed 1/3 and `Q8_0` with thinking passed **3/3** (vs 0/3 on non-thinking `Q8_0`). Median time to a correct `Q8_0` reply was **69.28 s** (range 61.13–72.75 s, second set) with MTP off and **45.45 s** (range 45.34–48.31 s, **-34.4%** median latency, `X2`, `balanced`, peak GTT **37.2 GiB**) with `MTP 2`. In our multi-file local coding-agent loop (`B2`, `balanced`), the same profile passed **4/4** unit tests in **6 turns / 22.6 s** with `0` tool errors and handled literal empty `new_text: ""` replacements cleanly. For non-thinking `Q8_0` with `-b 2048 -ub 2048` and `MTP 2`, the temperature-0 code speed prompt reached **64.1 tok/s** (`X3`, `balanced`).

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-ggml-q8/Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf \
  --alias qwen4-q8-code --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 16384 --parallel 1 \
  --batch-size 256 --ubatch-size 128 --flash-attn on \
  --cache-type-k f16 --cache-type-v f16 --load-mode mmap --lazy-mode auto \
  --cache-ram 0 --no-mmproj --no-webui --jinja \
  --spec-type draft-mtp --spec-draft-model qwen4-35b-a3b-gguf/mtp-Qwen4-35B-A3B-Q8_0.gguf \
  --spec-draft-device Vulkan0 --spec-draft-ngl all --spec-draft-n-max 2 \
  --reasoning on --reasoning-format deepseek \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 \
  --presence-penalty 0 --repeat-penalty 1.0
```

Send coding requests to `http://127.0.0.1:8080/v1/chat/completions` with `"max_tokens": 6144` (or higher) and `"chat_template_kwargs": {"enable_thinking": true, "reasoning_effort": "high"}` so thinking has room to finish before visible code starts.

The server needs a moment to load the model. Wait until its terminal shows `model loaded` and `listening on`, then send your first request.

Send this request from a second terminal and look for LIMOEN-47 in the reply.

```bash
curl --noproxy '*' -fsS --max-time 180 http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' --data-binary @- <<'JSON'
{
  "model": "qwen4-q8-code",
  "messages": [
    {
      "role": "user",
      "content": "Test note: delivery on Tuesday, 18 boxes, code LIMOEN-47. Reply with the code only."
    }
  ],
  "max_tokens": 6144,
  "stream": false,
  "chat_template_kwargs": {
    "enable_thinking": true,
    "reasoning_effort": "high"
  }
}
JSON
```

### Start a manual 2K trial

Manual command: about 33.12 GB free. For daily use, extract the official b13023 Ubuntu Vulkan archive here so llama-b13023 is next to the model folders. Start the server with the command below and stop it in its terminal when you finish.

- [llama-b13023-bin-ubuntu-vulkan-x64.tar.gz](https://github.com/ggml-org/llama.cpp/releases/download/b13023/llama-b13023-bin-ubuntu-vulkan-x64.tar.gz)
- Download the three pinned Q4_K_M parts from [the pinned revision][ggfiles]. Save these files together in `qwen4-35b-a3b-gguf/`.

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias qwen4-check --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 2048 --parallel 1 \
  --batch-size 256 --ubatch-size 128 --jinja --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU \
  --cache-ram 0 --no-mmproj --no-webui --spec-type none \
  --reasoning off --temp 0.7 --top-p 0.80 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0
```

The server needs a moment to load the model. Wait until its terminal shows `model loaded` and `listening on`, then send your first request.

#### Send the first 2K test request

Send this request from a second terminal and look for LIMOEN-47 in the reply.

```bash
curl --noproxy '*' -fsS --max-time 180 http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' --data-binary @- <<'JSON'
{
  "model": "qwen4-check",
  "messages": [
    {
      "role": "user",
      "content": "Test note: delivery on Tuesday, 18 boxes, code LIMOEN-47. Reply with the code only."
    }
  ],
  "max_tokens": 128,
  "stream": false,
  "chat_template_kwargs": {
    "enable_thinking": false
  }
}
JSON
```

### Thinking and sampling

Use the deterministic settings above for the check. For regular use, Qwen publishes these two sampling profiles. [Qwen model card][qwen]

| Setting | Direct chat or extraction | Thinking for multi-step work |
| --- | ---: | ---: |
| Temperature | 0.7 | 1.0 |
| Top P | 0.80 | 0.95 |
| Top K | 20 | 20 |
| Min P | 0 | 0 |
| Presence penalty | 1.5 | 0 |
| Repeat penalty | 1.0 | 1.0 |

Manual command: about 33.12 GB free.

Keep **b12992** for the self-test. For a minimal baseline server without MTP, use **b13023** (or **b13000**+) in its own directory. Confirm the Radeon device with `--list-devices` and use its label if it differs from `Vulkan0`. [llama.cpp b13023 release][b13023] · [llama.cpp b13000 release][b13000] · [b13000 argument definitions][llargs]

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias qwen4-check --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 4096 --parallel 1 \
  --batch-size 256 --ubatch-size 128 --jinja --load-mode mmap --lazy-mode auto \
  --cache-ram 0 --no-mmproj --no-webui --spec-type none \
  --reasoning off --temp 0.7 --top-p 0.80 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0
```

Send daily chat requests without a `"temperature": 0` override to use the server's sampling settings. For thinking at server startup use `--reasoning on --temp 1 --top-p 0.95 --presence-penalty 0` in place of those four settings. On b13000, a request can use `chat_template_kwargs.enable_thinking: false` for direct mode, or set it to `true` with `reasoning_effort: "high"` inside the same object. Avoid conflicting template fields. [llama.cpp b13000 request handling][llthinking]

On Ollama 0.40.21 use native `"think": false` or `"think": "high"`. On its OpenAI-compatible endpoint use top-level `"reasoning_effort": "none"` or `"high"`. In LM Studio use the chat's **Reasoning Effort** control. Allow room for thinking and visible output in the context. Qwen suggests `low` for limited thinking and `xhigh` for difficult tasks. [Ollama v0.40.21 API adapter][ollthinking] · [LM Studio controls][lm] · [Qwen model card][qwen]

Give thinking enough room and a guard: in two independent community reports, a single reply used the entire output cap on thinking and never called a tool or wrote a fix (16,384 tokens in [issue #35][fs35]; 32,768 in the Box Wrench runs below).

### Context and the lookup table

After the 2K check, start with a 4K slot for short work. For a full 4,096-token prompt, allow room for the reply. Our probe used a 5,120-token slot. Try 16K when your input needs it and check memory and wait time before going further. [Context measurements](#how-long-does-a-fresh-document-take) On Ollama, change `options.num_ctx` and check the new context in `ollama ps`. Leave enough context for the template, history, tools and output. At each context length, try three requests: a new document, a second new document of similar length and a follow-up on the first with the same prefix. Ask for two known facts at different positions plus one missing fact. Record actual input and reused tokens if reported, retrieval correctness, time to first visible text and memory. If the second document displaces the first document from the cache, record that too. A changed system prompt or tool schema can trigger reprocessing. A request can also queue behind a busy slot.

For **one FP16-cache slot in llama.cpp b13000**, without MTP or rollback snapshots, budget about 25 KiB per allocated token plus 63 MiB of recurrent state. Approximately 0.16 GiB at 4K, 0.84 GiB at 32K, 3.19 GiB at 128K and 6.31 GiB at 256K are **calculated, not measured**. These values cover the KV cache, sparse-attention index and fixed state. Add weights, lookup-table residency, compute and load peaks, and OS headroom. One measured setting on a 128 GB machine does not predict physical 64 GB fit. Watch `MemAvailable`, swap and the AMD DRM device's `mem_info_gtt_used` and `mem_info_vram_used` if exposed. Keep the counters separate because they can describe the same physical pages. [llama.cpp cache source][llcache] · [Recurrent state source][llstate] · [8060S memory-fitting issue][llfit]

Qwen lists **1,048,576 tokens** as the model's limit. A Gufo 0.40.0 user on 128 GB Strix Halo reports ingesting **1,048,297** tokens with UD-Q4_K_XL and taking about **544 seconds** to first token on a cold synthetic retrieval request. That community result gives a sense of the wait on that configuration. For the setup above, choose a window based on successful retrieval and acceptable waiting time on your own input. [Qwen model card][qwen] · [Gufo user's settings and measurements][million]

### MTP, images and tools

- **MTP (drafting several future tokens):** test it after measuring the same task with it off. For the ggml-org split files on llama.cpp b13000, obtain the pinned `mtp-Qwen4-35B-A3B-Q8_0.gguf` and replace `--spec-type none` with `--spec-type draft-mtp --spec-draft-model /path/to/mtp-Qwen4-35B-A3B-Q8_0.gguf --spec-draft-device Vulkan0 --spec-draft-ngl all --spec-draft-n-max 2`. For Unsloth UD-Q4_K_XL, use its built-in draft head on a compatible build. On native Ollama try `options.draft_num_predict` 0, 1 and 2. Check startup logs for the draft and measure prompt processing, accepted drafts and time to a correct result. Code, JSON and long prose can react differently. [ggml-org model notes][ggmodel] · [Unsloth guide][unsdocs] · [b13000 argument definitions][llargs]
- **Images:** replace `--no-mmproj` with `--mmproj /path/to/mmproj-Qwen4-35B-A3B-Q8_0.gguf` for the pinned ggml-org set. Send one small local PNG with a known answer as an `image_url` data URI to the v1 endpoint. Ollama bundles a projector and takes bare base64 strings in the user message's `images` array on `/api/chat`. Try one legible label or chart value first. Vision adds image tokens and encoder memory. The model card documents video on separate backends. In our December 5 `b12992` check on a 640 × 320 image, the projector ran on Vulkan and the model misread the image on all three attempts. [Image task attempts][evidence-vision] On December 6 on a different 1440 × 768 image, `b13023` Vulkan (MTP off) was right in 2/3 attempts (1.7–2.0 s) and Lemonade ROCm (MTP 2) in 3/3 (1.7 s average)—see [Which settings are worth changing?](#which-settings-are-worth-changing). Those runs do not establish a minimum version; a broader image check, video and audio remain unmeasured here. [llama.cpp multimodal API][llvision] · [Ollama vision API][ollvision] · [Qwen model card][qwen]
- **Local coding and tools:** on llama.cpp use `--jinja` with the model's template, and use **b13000 or a build containing #33701** for forced named-tool choice. Point your client to the local v1 endpoint with the exact server model ID and context. Run the harmless round trip below before giving an agent a repo. Keep function output, final text and elapsed time. Ollama's native API uses its own tool-result format. Use automatic tool selection on Ollama's 0.40.21 v1 adapter. Test empty-string arguments, streaming and repeated calls separately. [Named-choice fix][lltool] · [Empty-argument issue][llempty] · [Ollama tools][olltools] · [OpenCode provider setup][opencode]

<details>
<summary>Copyable image and tool requests for llama.cpp b13000</summary>

**Image.** Restart the daily server above with `--mmproj /path/to/mmproj-Qwen4-35B-A3B-Q8_0.gguf` in place of `--no-mmproj`. Save a small local `sample.png` showing a blue square on a white background. Run this Python snippet beside it. Expect `blue`.

```python
import base64
import json
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

image = base64.b64encode(Path("sample.png").read_bytes()).decode("ascii")
body = {
    "model": "qwen4-check",
    "stream": False,
    "max_tokens": 64,
    "chat_template_kwargs": {"enable_thinking": False},
    "messages": [{"role": "user", "content": [
        {"type": "text", "text": "What color is the square at the center? Reply with one word."},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + image}},
    ]}],
}
request = Request(
    "http://127.0.0.1:8080/v1/chat/completions",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"},
)
with build_opener(ProxyHandler({})).open(request, timeout=180) as response:
    answer = json.load(response)["choices"][0]["message"]["content"]
print(answer.strip())
```

**Tools.** With the daily server and `--jinja`, offer two functions and force `echo_color`. The client checks that the one structured call contains `{"color": "blue"}` and sends back `BLUE-17` as its result. Expect the final answer `BLUE-17`. The measured comparison below used automatic choice between two tools.

```python
import json
from urllib.request import ProxyHandler, Request, build_opener

client = build_opener(ProxyHandler({}))
url = "http://127.0.0.1:8080/v1/chat/completions"


def chat(messages, tools, choice):
    body = {
        "model": "qwen4-check", "messages": messages, "tools": tools,
        "tool_choice": choice, "max_tokens": 256, "temperature": 0, "stream": False,
    }
    request = Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with client.open(request, timeout=180) as response:
        return json.load(response)["choices"][0]


tools = [
    {
        "type": "function",
        "function": {
            "name": f"echo_{field}", "description": f"Echo a {field}.",
            "parameters": {
                "type": "object", "properties": {field: {"type": "string"}}, "required": [field],
            },
        },
    }
    for field in ("color", "shape")
]
messages = [{"role": "user", "content": "Call echo_color with the color blue."}]
reply = chat(messages, tools, {"type": "function", "function": {"name": "echo_color"}})
assistant_message = reply["message"]
call, = assistant_message["tool_calls"]
assert call["function"]["name"] == "echo_color"
assert json.loads(call["function"]["arguments"]) == {"color": "blue"}
messages.extend([
    assistant_message,
    {"role": "tool", "tool_call_id": call["id"], "content": "BLUE-17"},
    {"role": "user", "content": "Reply with the tool result verbatim."},
])
final = chat(messages, tools, "none")
assert final["finish_reason"] == "stop" and final["message"]["content"].strip() == "BLUE-17"
print(final["message"]["content"].strip())
```

</details>

## December 9: new MTP weights, old against new

<sub>New · December 9, 2026</sub>

**Qwen's new MTP file, measured: code 4.7% faster**

Qwen replaced the MTP file on December 7. That is the small helper model that speeds up writing; the main model did not change. We ran the old file against the new one on the same day, with the same settings, on llama.cpp b13023 with Vulkan.

- Code: 82.5 tok/s with the new file, 78.7 with the old one (+4.7%).
- Prose: 55.2 tok/s against 52.6 (+5.0%).
- First words on a fresh 32K-token document: 30.5 s against 30.6 s. No real difference.

Six runs per file (nine for the 32K document), taken in turns. For code and prose, the slowest run with the new file was still faster than the fastest run with the old one.

| Test (recipe 2, `Q4_K_M`, `b13023` Vulkan, `balanced`) | Old MTP file (`06c1bf24`): median · lowest–highest · runs | New MTP file (`a13293c9`): median · lowest–highest · runs | Draft acceptance, old → new | Difference | Published December 6 (`X1`) |
| --- | --- | --- | --- | --- | --- |
| Code (tok/s) | **78.74** · 77.37–79.00 · 6 | **82.47** · 81.07–82.86 · 6 | 84.1% (444/528) → **91.7%** (462/504) | **+4.7%**, no overlap | 74.0 tok/s · 82.4% (155/188) |
| Prose (tok/s) | **52.56** · 52.00–53.57 · 6 | **55.19** · 54.60–56.47 · 6 | 37.4% (507/1,356) → 42.2% (564/1,338) | **+5.0%**, no overlap | 49.9 tok/s |
| Fresh 32K document, first text (s, lower is better) | **30.65** · 30.37–30.84 · 9 | **30.49** · 30.41–30.92 · 9 | 29.6% (423/1,428) → 33.0% (453/1,371) | −0.5%, ranges overlap: **no difference** | 30.7 s |
| Extra: 32K document, writing speed (tok/s) | 42.45 · 40.53–46.93 · 9 | 46.68 · 41.31–47.70 · 9 | see the row above | ranges overlap | 39.25–45.14 (3 runs) |
| Extra: short answer (tok/s) | 62.03 · 60.40–62.35 · 6 | 63.64 · 62.15–64.41 · 6 | 53.6% (270/504) → 58.8% (282/480) | +2.6%, ranges just overlap | 60.5 tok/s |

- Both files ran faster today than the 74.0 tok/s we published on December 6. We have not found out why yet, so compare old and new from today, not today against December 6.
- At the time of this check, Ollama’s `qwen4:35b-a3b` shipped the older file. The 92.2 tok/s result belongs to [December 6](QWEN4_FIVE_SETUPS.md#why-ollama-gave-us-791-and-922).

[Get the new file](#try-the-new-mtp-file-with-the-q4-recipe) · [Raw logs](data/raw/2026-12-09/qwen4-mtp-update/)

### Try the new MTP file with the Q4 recipe

This is [recipe 2](#recommended-strix-halo-recipes) with one change: `--spec-draft-model` points at the new file. It is the server command we measured above, with the guide's folder names and port 8080 (we measured on port 18741). The new file has the same name as the older one, so keep it in its own folder, `qwen4-mtp-a13293c9/`, next to `qwen4-35b-a3b-gguf/`. It needs about 2.01 GB more disk space.

**1. Download the new file and check it.** From the folder that holds `llama-b13023/` and `qwen4-35b-a3b-gguf/`, run this and wait for `OK`. The file is 2,006,806,176 bytes, from revision `a13293c9`. [ggml-org files at that revision](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11)

```bash
curl -fL --create-dirs -o qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf \
  https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/resolve/a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11/mtp-Qwen4-35B-A3B-Q8_0.gguf &&
  printf '%s  %s\n' '26cf4dec3de9cbca3ed3f5a72278b091f86ab90320d4eaffc2b1557b744f7eb2' 'qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf' |
  sha256sum --check
```

**2. Start recipe 2 with the new file.**

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias qwen4-tuned --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 33792 --parallel 1 \
  --batch-size 2048 --ubatch-size 2048 --flash-attn on \
  --cache-type-k f16 --cache-type-v f16 --load-mode mmap --lazy-mode auto \
  --cache-ram 0 --no-mmproj --no-webui --jinja \
  --spec-type draft-mtp --spec-draft-model qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf \
  --spec-draft-device Vulkan0 --spec-draft-ngl all --spec-draft-n-max 2 \
  --reasoning off --temp 0.7 --top-p 0.80 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0
```

**3. Check the reply.** The server needs a moment to load the model. Wait until its terminal shows `model loaded` and `listening on`. Then send the recipe 2 test request from a second terminal and look for LIMOEN-47 in the reply. In our load test the new file answered `LIMOEN-47`.

We have not tested the new file with the `Q8_0` recipe 3 yet. The local setup helper (`scripts/qwen4_wizard.py`) and the `llama.cpp` recipes above still use the older file from revision `06c1bf24`.

Not working on your machine? Start with the [troubleshooting table](#troubleshooting).

## MTP draft depth

<sub>New · December 10, 2026</sub>

**December 10: deeper MTP drafts for code**

With the new MTP file, guessing up to 4 tokens instead of 2 raised output from 81.7 to 91.1 tok/s (+11.5%) on our Beelink's Python prompt. Our prose and short-answer prompts both ran slower at depth 4, so we keep depth 2 as the default. The older MTP file also slowed down on the Python prompt at depth 4.

- Python prompt, new MTP file: 91.1 tok/s at depth 4 and 91.8 at depth 5, against 81.7 at depth 2 (+11.5% and +12.4%). At depth 7 it fell back to 86.6.
- Python prompt, old MTP file: 65.3 tok/s at depth 4 against 77.9 at depth 2 (−16.1%). Its draft acceptance fell from 84.1% to 48.8%; with the new file it fell from 91.7% to 80.4%.
- Prose and short-answer prompts: depth 2 was the fastest depth we tested, with both files. At depth 4, the new file slowed from 55.0 to 46.1 tok/s on our prose prompt (−16.3%) and from 63.2 to 54.4 on our short-answer prompt (−13.9%).

Depth is `--spec-draft-n-max`: the most tokens the MTP file may guess per step. We used the [recipe 2](#try-the-new-mtp-file-with-the-q4-recipe) server settings for both MTP files, with llama.cpp `b13023`, Vulkan and the ggml-org `Q4_K_M` main model. We sent the same three prompts as on December 9 (one Python, one prose and one short-answer prompt), at temperature 0 with a fixed seed, a 256-token limit and thinking off. Each server start ran one warm-up round and two measured rounds. Depth 2 (both files) and depth 4 with the old file had two starts each; the other depths one. The new-file starts ran first (15:10–15:14 CET), then the old file (15:14–15:16), on one Beelink on December 10. IOMMU was on for these runs and off on December 9, so compare depths within this table, not with the December 9 table.

| Depth (`--spec-draft-n-max`) | Runs (server starts) | Code, new MTP file | Code, old MTP file | Prose, new | Prose, old | Short answer, new | Short answer, old |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 (recipe 2) | 4 (2) | 81.70 · 81.38–81.88 · 91.7% (308/336) | **77.87** · 76.78–78.38 · 84.1% (296/352) | **55.05** · 54.59–55.52 · 42.2% (376/892) | **52.41** · 52.26–52.79 · 37.4% (338/904) | **63.16** · 62.71–63.67 · 58.8% (188/320) | **61.20** · 60.67–61.69 · 53.6% (180/336) |
| 3 | 2 (1) | 88.35 · 87.79–88.92 · 85.9% (170/198) | not tested | 52.39 · 52.33–52.44 · 33.5% (176/525) | not tested | 61.79 · 61.54–62.04 · 47.2% (102/216) | not tested |
| 4 | new 2 (1), old 4 (2) | 91.10 · 90.93–91.27 · 80.4% (180/224) | 65.33 · 65.24–65.39 · 48.8% (312/640) | 46.06 · 45.94–46.17 · 25.2% (206/816) | 43.07 · 42.91–43.13 · 21.7% (396/1,824) | 54.37 · 54.18–54.56 · 36.1% (104/288) | 48.90 · 48.60–49.11 · 29.4% (188/640) |
| 5 | 2 (1) | **91.83** · 91.29–92.38 · 78.3% (188/240) | not tested | 40.90 · 40.87–40.93 · 20.6% (202/980) | not tested | 46.13 · 45.77–46.49 · 27.0% (100/370) | not tested |
| 7 | 2 (1) | 86.61 · 86.18–87.04 · 66.0% (194/294) | not tested | 32.05 · 31.95–32.16 · 13.4% (180/1,344) | not tested | 37.76 · 37.33–38.20 · 19.3% (100/518) | not tested |

Each cell: median tok/s · lowest–highest · draft acceptance (accepted/drafted tokens). Code is our Python prompt. Medians are taken from the unrounded speeds, then rounded. Bold: the fastest depth in each column. We ran the old file only at depths 2 and 4.

- Every measured answer to our Python prompt was 119 tokens long. Prose answers were 176–214 tokens long, so the prose speeds compare slightly different texts.
- llama.cpp reports accepted and drafted tokens per request, not per draft position.

**Consistent with Fail-Safe's guess.** In [issue #35](https://github.com/hogeheer499-commits/strix-halo-guide/issues/35#issuecomment-7572839914), Fail-Safe saw a much larger code gain from the new MTP file in Gufo, which drafts up to 7 tokens per step, and guessed that the update mainly improves the later draft positions. Our runs are consistent with that: on our Python prompt, the new file was 4.9% faster than the old one at depth 2 and 39.4% faster at depth 4. We counted only total accepted tokens, not acceptance per position, so this does not show where the gain comes from. [Our reply in issue #35](https://github.com/hogeheer499-commits/strix-halo-guide/issues/35#issuecomment-7590275818)

[Code recipe](#code-recipe-with-draft-depth-4) · [Raw logs](data/raw/2026-12-10/qwen4-mtp-draft-depth/)

### Code recipe with draft depth 4

This is [recipe 2 with the new MTP file](#try-the-new-mtp-file-with-the-q4-recipe) with one change: `--spec-draft-n-max 4` instead of `2`. Download and check the new file with step 1 there first. It is the server command we measured above, with the guide's folder names and port 8080 (we measured on port 18743). We chose 4 over 5: depth 5 was 0.8% faster on our Python prompt, but slower on our prose (40.9 against 46.1 tok/s) and short-answer prompts (46.1 against 54.4).

```bash
./llama-b13023/llama-server \
  -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias qwen4-tuned --offline --host 127.0.0.1 --port 8080 \
  --device Vulkan0 --gpu-layers all --fit off --ctx-size 33792 --parallel 1 \
  --batch-size 2048 --ubatch-size 2048 --flash-attn on \
  --cache-type-k f16 --cache-type-v f16 --load-mode mmap --lazy-mode auto \
  --cache-ram 0 --no-mmproj --no-webui --jinja \
  --spec-type draft-mtp --spec-draft-model qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf \
  --spec-draft-device Vulkan0 --spec-draft-ngl all --spec-draft-n-max 4 \
  --reasoning off --temp 0.7 --top-p 0.80 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0
```

Check it with the recipe 2 test request, as in step 3 there. We did not send that test request at depth 4; with the new file at depth 4, all six measured requests ended normally (`finish_reason` `stop`). For mostly prose or chat, keep depth 2.

We tested one prompt per task. We did not test a fresh 32K document, Ollama, the `Q8_0` recipe 3 or thinking mode at these depths. As of December 10, Ollama's `qwen4:35b-a3b` tag still points to the manifest we tested on December 6 (`2590105c1e3f`). [Reference manifest][ollmanifest] The local setup helper and the recipes above still use depth 2.

## Qwen4 on the NPU (December 10)

<sub>New · December 10, 2026</sub>

**Qwen4 on the Strix Halo NPU: 160.0 tok/s on a Python code edit, with the Radeon idle**

If you want the Radeon free for another job, Qwen4 can generate text on the NPU and the processor cores of the Ryzen AI Max+ 395. On one 128 GB Beelink, Qwen4 generated 160.0 tokens per second on one small Python edit and 73.7 in a four-turn chat. Our best results in all three categories exceeded the figures in the runtime's README. The maker does not publish the prompts behind those figures. A separate base-chat run reached 43.1 tokens per second, below the maker's 44.2. We used HawgAuto's third-party runtime at its newer commit.

- It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our once-per-second samples during these runs. All 70 measured runs of the stacked edit with a 512-token limit returned the same complete file.
- Speed: 45.2–46.3 tok/s without speculation, 73.7 tok/s in a four-turn chat with MTP and 160.0 tok/s on the code edit with stacked speculation. That is 2–5%, 3% and 16% above the maker's published figures for those tasks; the maker does not publish the prompts behind them.
- Quality: in 40 short tasks at temperature 0, the chat and code-edit settings each passed 28/40, against 27/40 and 26/40 in two runs on the older runtime, and every setting scored 0/8 on arithmetic. In three completed OpenCode runs of one JavaScript repair on the NPU server, all four tests passed each time; an earlier attempt was stopped under memory pressure.
- Older runtime: with identical settings, the older commit 0e96acd gave 39.5–39.8, 63.9 and 137.1 tok/s the same morning, against 45.2–46.3, 73.4 and 154.9 on c7a6d9b. In a replay on the newer commit, a 2-bit preselection cut the step picking each next token from 3.65 to 0.51 ms, about 3.1 of the 3.45 ms per token between the older settings and the defaults.
- GPU cost: on the older runtime, in one 17-second overlap with our earlier eight-thread setup and a repetitive NPU prompt, Qwen4 on the Radeon fell from 50.6 to 43.2 tok/s (−15%) and the NPU fell from 58.9 to 37.3 tok/s (−37%). We have not repeated this on c7a6d9b.

To get it working we turned IOMMU on, linked the newer NPU firmware and built runtime c7a6d9b, then disabled four options when running the benchmarks. For speed, keep the maker's 16-thread settings: on the older runtime, eight threads reached about half the base speed, and 32 threads was also slower. [Steps below](#how-to-get-it-working).

Base: five runs per prompt; chat: seven four-turn conversations; code edit: seven runs, each after a warm-up. Temperature 0, thinking off, up to 256 new tokens (512 for the code edit). One machine, one morning.

We measured on one Beelink GTR9 Pro (128 GB) on December 10, 2026, 06:02–06:47 CET: Ubuntu 24.04, kernel 7.0.0-44, IOMMU on, `balanced` power profile, `amdxdna` driver 0.7.0 with the NPU firmware file 1.1.2.65 ([step 2](#how-to-get-it-working)). Runtime: [HawgAuto/HTR-xdna-server](https://github.com/HawgAuto/HTR-XDNA2-server-/tree/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c) at commit `c7a6d9b` (the repository has since been renamed `HTR-XDNA2-server-`); the older commit `0e96acd` ran on the same machine, model and settings for comparison. Model: [hstolte/Qwen4-35B-A3B-HTR-SO4](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) at revision `f60bd1c`, the pre-quantized checkpoint listed in the runtime's README, not a GGUF file. For the speed table we ran the model through the runtime's Python interface with our own scripts, not through the maker's HTTP server; only the OpenCode test below used that server. During the runs in the table the Radeon stayed at 0% busy and its GTT memory did not change ([`c7a6d9b/gpu-busy.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/gpu-busy.txt)). That does not prove the GPU was never touched: the runtime's AMD library can open it briefly at start to read its properties.

We ran our December 9 MTP tests with IOMMU off, and our December 10 draft-depth tests and overnight Radeon runs with it on. The table in [step 1](#how-to-get-it-working) has runs with both settings. For a same-night Radeon comparison, see [NPU and GPU at the same time](#npu-and-gpu-at-the-same-time).

| Runtime and model (decode tok/s, temperature 0, thinking off) | Base, no speculation | Four-turn chat with MTP | Code edit, stacked speculation | Raw data |
| --- | --- | --- | --- | --- |
| **c7a6d9b with model f60bd1c, fastest settings we measured** | **45.2–46.3** | **73.7** · 72.2–77.3 | **160.0** · 156.9–160.7 | [`run-b-new-base`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-b-new-base.jsonl) · [`run-d-prefix`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-d-prefix.jsonl) · [`run-c-k6-m08-best`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-c-k6-m08-best.jsonl) |
| c7a6d9b with f60bd1c, same settings as the older commit | 45.2–46.3 | 73.4 · 69.8–76.3 | 154.9 · 153.8–157.2 | [`run-b-new-base`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-b-new-base.jsonl) · [`run-d-direct-new`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-d-direct-new.jsonl) · [`run-c-k4-ngram`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-c-k4-ngram.jsonl) |
| 0e96acd with f60bd1c, same morning | 39.5–39.8 | 63.9 · 62.0–66.8 | 137.1 · 136.6–137.2 | [`run-b-old-base`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-b-old-base.jsonl) · [`run-d-direct-old`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-d-direct-old.jsonl) · [`run-b-old-k4`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-b-old-k4.jsonl) |
| Maker's figure (README at `c7a6d9b`: "`B=1` base", "chat MTP", "stacked") | 44.2 | 71.4 | 137.6 | [line 34](https://github.com/HawgAuto/HTR-XDNA2-server-/blob/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c/README.md?plain=1#L34), [46](https://github.com/HawgAuto/HTR-XDNA2-server-/blob/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c/README.md?plain=1#L46) |

What each column measures (median, then lowest–highest):

- **Base:** one request without speculation, three prompts (chat 37 prompt tokens, new code 71, code edit 298), up to 256 new tokens, one warm-up and five runs each. The figure is the range of the three medians: chat 45.2, code 46.3 and code edit 46.1 on c7a6d9b; 39.5, 39.8 and 39.6 on 0e96acd. A separate chat-only series on c7a6d9b gave 43.1 tok/s, below the maker's 44.2, so base speed depends on the prompt and the run. With room for longer answers (512-token cap), new code ran at 46.1 tok/s. Every base reply to the code-edit prompt stopped at the 256-token cap, on both commits. Raw data: [`run-e-base`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-e-base.jsonl), [`run-g-base-complete`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-g-base-complete.jsonl).
- **Four-turn chat:** four questions in one conversation, each turn with the earlier answers in the context (up to 881 prompt tokens), up to 256 new tokens per turn, MTP only with the runtime's default `mtp_k=3` and margin 1.2. One warm-up and seven conversations; each conversation counts as its decode tokens divided by its decode time, and the figure is the median of the seven. The 73.7 tok/s figure measures decode after the first token. All 28 measured replies reached the 256-token limit. The fastest row used the runtime's own request scheduler with a 3 GiB prefix cache, which reuses the earlier turns; the prefix cache stayed warm across the seven conversations. The other rows read the whole prompt again every turn. Six other chat settings we tried with the prefix cache were slower (66.8–73.4). To check the figure, sum `tokens_out − 1` and `decode_s` per conversation, divide, and take the median of the seven; the median of the 28 separate `decode_tps` values is a different number.
- **Code edit:** a 298-token prompt asks for a class rename and one extra summary field in a short Python file, up to 512 new tokens, one warm-up and seven runs. The fastest row used the newer Dual-SAM drafter with `mtp_k=6` and margin 0.8; the comparison rows used the older n-gram drafter with `mtp_k=4` and margin 1.2. All nine stacked settings we tried on c7a6d9b were above the maker's figure (148.6–160.0). All 70 measured runs of the stacked edit with a 512-token limit, ten settings on both commits, returned the same complete file with the same 268 tokens, with the class renamed everywhere and `min(values)` added.
- The maker's README does not specify the prompts behind those figures, so our tests follow the README's labels, not the maker's exact workload. Speeds are decode speeds: tokens per second after the prompt has been read.
- **Longer prompts on c7a6d9b:** a synthetic 1,733-token log took 1.06 s to read and a 5,933-token one 3.14 s, and every reply named the right number of log entries ([`run-g-long-default`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-g-long-default.jsonl), [`run-g-4096-nohead`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-g-4096-nohead.jsonl)). These prompts repeat one numbered log line, so they say nothing about real documents.
- Our first NPU run earlier that night, on 0e96acd with other scripts, gave 39.8–40.0, 67.3 and 136.3 tok/s for the three tests. The thread, power-profile and overlap tests below come from that run; its raw data is in [`data/raw/2026-12-10/qwen4-npu/`](data/raw/2026-12-10/qwen4-npu/README.md).

### Answer quality and a coding agent

We measured Qwen4 on one Beelink using 40 short English tasks at temperature 0. With the current weights, the old runtime passed 27/40 and 26/40 in two runs. On the new runtime, base decoding passed 27/40, MTP alone passed 28/40, and MTP with Dual-SAM passed 28/40. Both faster settings retained all 26 tasks passed by both old runs, with zero new failures against the new base run. Five tasks were rerun in every configuration with twice the output budget after at least one initial answer was cut short.

All of these configurations scored 0/8 on arithmetic under the required number-only format. We saw both formatting errors and wrong calculations. On one conversion, both old runs eventually corrected their answer to 980 cm, while all three new settings said 9.8 m was 1,000 cm. None met our predeclared requirement of at least 75% in every category. We tested short, independent prompts. The separate speed runs used different workloads, and the runtime author has not published the prompts used for their figures.

The two faster settings are the decoding settings of the chat and code-edit rows above (MTP alone with `mtp_k=3` and margin 1.2; MTP with Dual-SAM at `mtp_k=6` and margin 0.8), without the prefix cache. Tasks, hidden tests, grader, every answer and the grading: [`quality/`](data/raw/2026-12-10/qwen4-npu/quality/README.md).

We ran OpenCode 2.4.5 on one Beelink against the local Qwen4 NPU server with the current weights. Across three completed runs of the same two-file JavaScript repair, all four unchanged tests passed each time in a separate container. The agent tested before and after the edit in every run and recorded zero tool errors across 21 tool calls. An earlier attempt was stopped under memory pressure before the agent finished its final turn.

The stock fallback template omitted the tool definitions. We loaded Qwen's official compatibility chat template, verified structured tool calls in both streaming and non-streaming responses, and used the server defaults of temperature 1.0 and top-p 0.95 for the agent runs. The client took 17.418, 10.413 and 13.016 seconds with one server shared across the three runs. The longest prompt contained 7,636 tokens with the server context set to 8,192. All 40 once-per-second Radeon samples during those runs read 0%. We tested this setup on a prepared machine.

This is an observation, not a setup recipe: the server needs extra Python packages, a model folder with [Qwen's template at revision `e45bb95`](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/e45bb9529f2e6c3f4c2c91984926a3e1619f296d/tokenizer-compat/chat_template.jinja) and the HTTP rules at the end of [step 4](#how-to-get-it-working), and we did not test that route from a clean install. Server command, client configuration, scores, tool order and test output: [`opencode/`](data/raw/2026-12-10/qwen4-npu/opencode/README.md).

### Why the older runtime stayed near 40 tok/s

We replayed the same 96 tokens of each base prompt in one process (two rounds of three prompts) and read the runtime's built-in timers. We tested 11 configurations, measuring the default at both the start and the end ([`c7a6d9b/grens-base.jsonl`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/grens-base.jsonl), script [`limit_profile.py`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/scripts/limit_profile.py)):

| Setting on c7a6d9b, base decode | ms per token | Of which: LM head |
| --- | --- | --- |
| Default | 21.55 | 0.51 |
| 2-bit preselection off (full LM head) | 24.97 | 3.68 |
| Older split of work and full LM head, as on 0e96acd | 25.00 | 3.65 |
| Older split of work only | 21.68 | 0.51 |

The LM head is the last step of every token: it scores the whole vocabulary to pick the next token. On c7a6d9b, the final token-selection step took 3.65 ms with the older settings and 0.51 ms with the defaults, because the newer commit first narrows the candidates with a 2-bit preselection. With the older split of work and the full LM head, a token took 25.00 ms against 21.55 ms with the defaults: the head accounts for about 3.1 of those 3.45 ms, and the re-tuned split of work between NPU and processor saves only 0.13 ms. The timers recorded 7.9 ms in the linear-attention projections and 6.1 ms in the full expert block, including synchronization. These are elapsed phase times, not pure processor time: the expert timer covers the shared expert, processor and NPU work and the waiting between them.

Every setting, the full LM head included, predicted 19 to 28 of the 576 replayed tokens differently from the reference run, because the NPU output varies between runs even at temperature 0. On the fixed code-edit replay, every configuration agreed with the full head on all 192 predictions. Chat and new-code predictions varied, including when we repeated the default.

### Use the maker's thread settings: we got this wrong first

The runtime splits the work between the NPU and the processor cores, so the processor thread settings matter for speed. We made this mistake ourselves. Our first script, on 0e96acd, used 8 threads (`PLE_GATHER_MAX_THREADS=8` too), no thread pinning, a 1 GiB row cache and slightly different prompts: base speed was 21.1–21.4 tok/s, about half. With the settings from the maker's start script (16 threads, one per physical core, `OMP_PROC_BIND=close`, `OMP_PLACES=cores`, a 2 GiB row cache) it ran at 39.8–40.0 tok/s. Several settings changed at once, so this shows the gap, not which setting caused it. Start with the maker's 16-thread settings on the 16-core Ryzen AI Max+ 395; all c7a6d9b runs above used them.

Other settings we tried on 0e96acd, starting from the maker's:

- 32 threads, one per hardware thread (`OMP_NUM_THREADS=32 OMP_PLACES=threads`, so the placement changed too): 18.5–21.4 tok/s, about half again.
- 15 threads, with `PLE_GATHER_MAX_THREADS=15` as well: 29.9–30.3 tok/s.
- `GOMP_SPINCOUNT=infinite` instead of `300000`, the only single change: 39.6–39.8 tok/s, no change.

All of these still gave answers; only the speed changed. These three runs used the `performance` power profile. **No consistent gain from the `performance` power profile in these short runs:** base 39.5–40.0 tok/s, new code with MTP 86.5, stacked code edit 133.2, against 39.8–40.0, 89.5 and 132.8 with `balanced`. [`r3-omp32-base.jsonl`](data/raw/2026-12-10/qwen4-npu/r3-omp32-base.jsonl) · [`r3-omp15-base.jsonl`](data/raw/2026-12-10/qwen4-npu/r3-omp15-base.jsonl) · [`r3-spininf-base.jsonl`](data/raw/2026-12-10/qwen4-npu/r3-spininf-base.jsonl) · [`chat-base.jsonl`](data/raw/2026-12-10/qwen4-npu/chat-base.jsonl) (8 threads) · [`r3-perf-*.jsonl`](data/raw/2026-12-10/qwen4-npu/)

### How to get it working

These steps change system settings: the kernel command line, the NPU firmware file the driver loads, and a kernel module. You make them at your own risk. Steps 1 and 2 each have a way back. We ran them once, on Ubuntu 24.04 with kernel 7.0.0-44. Run the commands one at a time and read the output before you go on.

**Device access.** On our Ubuntu install the NPU device belonged to `root:render`:

```bash
stat -c '%A %U:%G %n' /dev/accel/accel0
id -Gn | grep -ow render
```

The second command should print `render`. If your account cannot read and write the device, resolve device access with your administrator before you start the benchmark.

**1. Turn IOMMU on.** The NPU driver does not work with IOMMU off.

**Radeon speed with IOMMU on and off.** We tested our Beelink with IOMMU off on December 9 and on after a reboot on December 10. The logs show the same build, model and benchmark settings on both days. Here is the December 9 command:

```text
./llama-b13023/llama-bench -m qwen4-35b-a3b-gguf/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf -dev Vulkan0 -ngl 99 -fa on -ctk f16 -ctv f16 -lm mmap -lzm auto -b 256 -ub 128 -p 512 -n 128 -r 5 -v -o jsonl
```

| `llama-bench`, `b13023` Vulkan, ggml-org `Q4_K_M` | Reading a 512-token prompt (`pp512`, tok/s) | Writing 128 tokens (`tg128`, tok/s) |
| --- | --- | --- |
| IOMMU off, December 9 (2 runs) | 926.0 · 898.9 | 50.3 · 51.1 |
| IOMMU on, December 10 (3 runs) | 794.7 · 852.4 · 854.4 | 49.3 · 49.8 · 49.9 |

Across all runs, prompt reading averaged 833.8 tok/s with IOMMU on and 912.5 with it off (8.6% lower). Using only the last two IOMMU-on runs gives 853.4 tok/s (6.5% lower). Writing averaged 49.7 versus 50.7 tok/s (2.1% lower). Our NPU driver required IOMMU. The Radeon ran slower in the IOMMU-on tests, but these runs cannot isolate the effect of that setting. We ran the tests on consecutive days on one machine, with a reboot in between. Even the two December 9 prompt-reading runs differed by about 3%. [Raw data](data/raw/2026-12-10/qwen4-iommu-gpu/)

Check the current boot:

```bash
grep -c amd_iommu=off /proc/cmdline
ls /sys/kernel/iommu_groups | wc -l
journalctl -k -b | grep -i amdxdna
```

A `0` on the first line means this boot has no `amd_iommu=off` option (grep then also reports "no match", which is fine here). Even then, check that the second line is above 0 (we had 35) and that the driver log shows `Initialized amdxdna_accel_driver` without `SVA bind device failed`. If both look right, go to step 2. If there are no IOMMU groups while the option is absent, IOMMU may be off in the BIOS; we did not test that case.

If the first line printed `1`, remove the option. The first command keeps your original GRUB backup safe: if a backup with that name already exists, the whole block stops and changes nothing. Paste it as one block:

```bash
sudo test ! -e /etc/default/grub.voor-npu-2026-12-09 \
  && sudo cp -a /etc/default/grub /etc/default/grub.voor-npu-2026-12-09 \
  && sudo cmp /etc/default/grub /etc/default/grub.voor-npu-2026-12-09 \
  && sudo sed -E -i '/^GRUB_CMDLINE_LINUX_DEFAULT=/s/ amd_iommu=off( |")/\1/' /etc/default/grub \
  && echo "CHANGED" || echo "STOP: do not update the boot menu, check first"
```

Continue only if it printed `CHANGED`. Then check that the only change is the removed option:

```bash
grep GRUB_CMDLINE_LINUX_DEFAULT /etc/default/grub
diff /etc/default/grub.voor-npu-2026-12-09 /etc/default/grub
```

The first command should print your old line without `amd_iommu=off`, and `diff` should show only that one line, old and new. If `diff` shows nothing, the option is set somewhere else (for example in `GRUB_CMDLINE_LINUX`): stop here, because this step changed nothing and we did not test other places. Otherwise update the boot menu:

```bash
sudo update-grub && sudo grep -c 'amd_iommu=off' /boot/grub/grub.cfg
```

The last line should print `0`. Restart only after `update-grub` succeeded:

```bash
sudo systemctl reboot
```

After the restart, run the three checks at the top of this step again: expect `0`, a number above 0, and no `SVA bind device failed`.

If the machine does not start normally: this needs the GRUB menu at boot (ours showed it for 5 seconds). Choose Ubuntu, press `e`, add ` amd_iommu=off` after `splash` on the line that starts with `linux` (at the end of that line if it has no `splash`), and boot with Ctrl+X. That applies to that one boot only. Then use the way back below.

Way back. First restore the backup:

```bash
sudo cp -a /etc/default/grub.voor-npu-2026-12-09 /etc/default/grub
```

If this reports an error, stop here. Then update the boot menu and count the restored option:

```bash
sudo update-grub && sudo grep -c 'amd_iommu=off' /boot/grub/grub.cfg
```

Continue only after the backup has been restored, the boot menu has updated successfully and the check prints at least 1. If any step fails, stop here. Then restart:

```bash
sudo systemctl reboot
```

Both sides of our overlap test had IOMMU on. The table at the top of this step shows the Radeon speeds we observed with each setting. [lhl's memory test](README.md#step-12-choose-the-iommu-policy) read memory about 6% faster with IOMMU off (234 vs 221 GB/s); that is a memory-read test by someone else, not a token speed on this Beelink.

**2. Load the newer NPU firmware.** Check the version:

```bash
cat /sys/class/accel/accel0/device/fw_version
```

If it prints `1.1.2.65`, skip this step. We tested the change only from `1.0.0.166`; with any other version, stop here.

The first run failed with firmware 1.0.0.166: the NPU opened, but the first real computation did not. Our notes recorded `libamdf FIRMWARE status 0x00000001`. The kernel 7.0 driver first looks for `amdnpu/17f0_11/npu_7.sbin`. That name was unused on our Ubuntu 24.04 install, so the driver loaded the old firmware. Upstream linux-firmware points `npu_7.sbin` at `npu.sbin.1.1.2.65`, and that file was already in `/lib/firmware/amdnpu/17f0_11/` on our machine. Ubuntu's own firmware package did not put it there: that package links `npu.sbin` to 1.0.0.166. If the file is not on yours, stop: we did not test getting it.

Close every program that uses the NPU. Then run these one at a time. First the link:

```bash
sudo ln -s npu.sbin.1.1.2.65 /lib/firmware/amdnpu/17f0_11/npu_7.sbin
```

If this reports `File exists`, stop and leave that file in place: your system already has its own `npu_7.sbin`. Next, unload the driver:

```bash
sudo modprobe -r amdxdna
```

If this reports that the module is in use, stop, close the program using the NPU and try again. Then load the driver:

```bash
sudo modprobe amdxdna
```

If loading fails with a signature error, stop and check your distribution's signed driver. We did not test changing Secure Boot. Last, check:

```bash
cat /sys/class/accel/accel0/device/fw_version
journalctl -k -b | grep -i amdxdna
```

Expect `1.1.2.65` and a new line `Load firmware amdnpu/17f0_11/npu_7.sbin`. After we linked the 1.1.2.65 file and reloaded the driver, our kernel logged `npu_7.sbin` and the run succeeded. We did not save the version readout right after the reload; a readout later in the same boot, after all runs, showed `1.1.2.65`, and the kernel log shows no later driver reload ([`c7a6d9b/fw-readout.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/fw-readout.txt)). We did not test whether the link still loads after a cold start.

Way back, only for a link you created in this step:

```bash
sudo rm /lib/firmware/amdnpu/17f0_11/npu_7.sbin && sudo modprobe -r amdxdna && sudo modprobe amdxdna
cat /sys/class/accel/accel0/device/fw_version
```

The version should be the one you had before (ours was `1.0.0.166`).

**3. Build the runtime at `c7a6d9b`.** This step only adds files to a folder of your own; to undo it, delete that folder. Choose an absolute path for it and set `P` to that path in your shell; below, `$P` stands for that folder. Put in it:

- the runtime in `runtime/`: clone [HawgAuto/HTR-XDNA2-server-](https://github.com/HawgAuto/HTR-XDNA2-server-), run `git fetch origin c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c` inside the clone and then check out commit `c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c`. The fetch is needed because the maker's branch history changed after our measurement: on December 12 a plain clone no longer contained this commit, and the fetch by full hash still worked;
- the 34 text-model files of the [model at revision `f60bd1c`](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) in `model/` (list in the [raw-data README](data/raw/2026-12-10/qwen4-npu/README.md#text-model-files)); we left out the other files, among them the vision files and the four `.py` files;
- a Python 3.12 environment in `venv/` with `numpy`, `tokenizers` and `Jinja2` (we used 2.2.6, 0.23.3 and 3.1.6) and the [hrx-loom 0.3.0 wheel](https://github.com/ROCm/hrx-system/releases/download/v0.3.0/hrx_loom-0.3.0-py3-none-manylinux_2_39_x86_64.whl) (SHA-256 `6252bb0df262351175bdb2c4aaca22ffa63d80d791659aa4d2fa5c92a0af426f`) installed, which puts `libiree.so` in `venv/bin/`;
- the IREE runtime headers from [hrx-system](https://github.com/ROCm/hrx-system) v0.3.0, [commit `e2c41a7`](https://github.com/ROCm/hrx-system/tree/e2c41a720363911c04606ce0f4417e2d55630352/runtime/src), in `headers/runtime/src/`;
- our scripts from [`c7a6d9b/scripts/`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/scripts/) in `scripts/`, and a copy of [`build-sha256.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/build-sha256.txt) in `$P` itself.

We did not test a fresh install from these files. These are the inner build commands. Our full build ran in an isolated shell that stopped on the first failed check: GCC 13.3.0 inside Bubblewrap, without network and without access to the NPU or GPU, with `bash -euxo pipefail`. In an ordinary terminal, run them one line at a time and stop at the first error. They are the commands from our build log, with our folders replaced by `$P`:

```bash
cd "$P/runtime"
test "$(gcc -dumpfullversion)" = 13.3.0
export IREE_HEADERS_DIR="$P/headers/runtime/src" LIBIREE_PATH="$P/venv/bin/libiree.so"
test -r "$IREE_HEADERS_DIR/iree/hal/api.h"
printf '%s  %s\n' 99b699686b7a67dd44e50c1c90b7f0eb4e38cba3d494fec4f5dbcd02a1a72b3c "$LIBIREE_PATH" | sha256sum --check
bash scripts/build_hal.sh
bash scripts/build_qwen4.sh
sha256sum libxdna_hal.so libqwen4_so4.so libqwen4_ple_ssd.so
```

`sha256sum --check` should print `OK`, and both build scripts should end without an error. Compare the last command with our hashes in [`build-sha256.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/build-sha256.txt); with another compiler or `libiree.so` they will differ. The HAL records the absolute path to libiree.so, so building in a different folder changes its hash. Check that the HAL points to your verified library; the wrapper in step 4 does this before every run, so leave `venv/` where it was during the build. Return to your benchmark folder before running the measurements. The direct runner needs no other Python packages; the maker's HTTP server does.

**4. Run it with the safe settings.** Before each run, verify the pinned runtime and kernel hashes, check the library paths and make sure the NPU is free. We required at least 45 GiB of available memory before and during the run. Our wrapper [`run-measure.sh`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/scripts/run-measure.sh) does this in the same order as in our runs: a lock file so only one NPU job runs at a time; the runtime commit, its source files, `libiree.so` and all 110 prebuilt NPU programs against `build-sha256.txt`; the HAL's link to your `venv/bin/libiree.so`; then [`preflight.sh`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/scripts/preflight.sh) (at least 45 GiB available, the NPU not open in another process of yours). It starts the benchmark under [`guard.py`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/scripts/guard.py), which stops it when available memory drops below 45 GiB, swap use grows, memory pressure rises, the NPU, driver or storage reports an error, or no output appears for 90 seconds. The benchmark itself starts with an empty environment (`env -i`), without new privileges (`setpriv --no-new-privs`), with a private home and temporary directory, under a 25-minute time limit, and with only these settings:

```text
PATH=/usr/bin:/bin LC_ALL=C.UTF-8
OMP_NUM_THREADS=16 OMP_PROC_BIND=close OMP_PLACES=cores GOMP_SPINCOUNT=300000 OPENBLAS_NUM_THREADS=1
PLE_GATHER_NOWAIT_MAX=256 PLE_GATHER_SPIN_ITERS=0 PLE_GATHER_MAX_THREADS=16 HTR_PLE_ROW_CACHE_BYTES=2147483648
HTR_PLE_UMA=0 HTR_PLE_UMA_WARM=0 HTR_PLE_FP8G=0 HTR_SAM_RING=0 HTR_NPU_PF_MOE_HEAD_MIN_CC=0
TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 ROCR_VISIBLE_DEVICES= HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES=
```

These lines are for reference, not a shell recipe; the wrapper passes the values itself. The first two lines after `PATH` are the maker's 16-thread settings. These are start settings, not build options. Keep the four options `HTR_PLE_UMA=0 HTR_PLE_UMA_WARM=0 HTR_PLE_FP8G=0 HTR_SAM_RING=0` off: the first two stop the runtime from mapping all 41 GB of PLE files into memory and from asking the system to read them ahead, `HTR_PLE_FP8G=0` keeps it on the BF16 files this model ships with, and `HTR_SAM_RING=0` stops the server's drafter from reusing one request's output in the next. `HTR_NPU_PF_MOE_HEAD_MIN_CC=0` switches off a prefill scheduling option that the runtime otherwise turns on for prefill blocks of 4,096 tokens or more; with a 5,933-token prompt, switching it on did not speed up prefill (3.14 s either way).

Run one command at a time. Stop if memory pressure rises, progress stops, or the NPU or storage reports an error. Check that the job has exited before continuing. After a driver timeout or reset, stop the series and investigate before retrying. The time limit stops the process; it does not guarantee that a stalled driver recovers. After a failed run the wrapper writes `logs/stop.txt` and refuses the next run until you have looked at the cause and moved that file away. It also refuses a label that already has results, so choose a new label to measure again.

Go to your benchmark folder and start with the short first test we also ran first: one reply of at most 12 tokens to the chat prompt, with one more prefill option switched off:

```bash
cd "$P"
bash scripts/run-measure.sh a-smoke new measure_chat.py base HTR_NPU_PF_MOE=0 -- --no-warmup --samples 1 --max-tokens 12 --workload chat
```

It should exit with code 0 and write one row to `logs/run-a-smoke.jsonl`; ours had 12 output tokens ([`run-a-smoke.jsonl`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/run-a-smoke.jsonl)). Then the fastest settings we measured, one task at a time. Each writes `logs/run-<label>.jsonl`, one row per reply, with the speed in `decode_tps`; check the exit code and that file before you start the next. Base:

```bash
bash scripts/run-measure.sh b-new-base new measure_chat.py base -- --samples 5
```

Four-turn chat with MTP only (`mtp_k=3`, margin 1.2, the defaults) and a 3 GiB prefix cache:

```bash
bash scripts/run-measure.sh d-prefix new measure_prefix.py mtp -- --rounds 7 --mtp-k 3 --margin 1.2 --prefix-cache-mb 3072
```

Code edit with stacked speculation, the Dual-SAM drafter, `mtp_k=6`, margin 0.8 and a 512-token cap:

```bash
bash scripts/run-measure.sh c-k6-m08-best new measure_chat.py stacked DRAFTER=dualsam -- --samples 7 --workload code_edit --mtp-k 6 --margin 0.8 --max-tokens 512
```

These commands use the settings recorded for each workload. The published scripts are the final versions from the session. Some earlier runs used an earlier script revision and recorded fewer fields; [`script-versions.jsonl`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/script-versions.jsonl) lists, per run, the hash of the benchmark script where we recorded it. The wrapper uses a private home and temporary directory. The wrapper, preflight and guard are our own scripts with the parts for our shared machine removed (see the [raw-data README](data/raw/2026-12-10/qwen4-npu/c7a6d9b/README.md)). These settings only apply to the process you start; there is nothing to undo. The maker's own layout (`.venv/`, `models/`) is a separate path we did not test.

We used the maker's HTTP server only for the OpenCode test. For the HTTP test, bind to 127.0.0.1 on an unused high port, set `--no-vision` and `--max-batch 1`, and send one request at a time with your own text as a string. The maker's start script listens on all network interfaces with up to eight requests at once by default ([`upstream-lines.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/upstream-lines.txt)).

### Safety notes for c7a6d9b

A static review of all changes from 0e96acd to c7a6d9b found no new network functions or downloads in the Linux path. Two points matter most. One new NPU program has no published source code, and the runtime waits for the NPU without a time limit of its own, so we ran every test under an outer time limit. In detail:

- **One NPU program without source.** The newer commit adds six prebuilt NPU programs. For `kernels/qwen4/resident_so4_pf_moe.xdna` the repository contains no source code or generator, so only its hash is known ([`build-sha256.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/build-sha256.txt)). The runner loads this prebuilt program at startup. The runtime can select it for eligible prefill blocks of 1,024 tokens or more. A separate scheduling option becomes eligible at 4,096 tokens. We compared the binary hashes across commits. Rebuilding the new Qwen4 program from source remains unverified. The two conditions are in [`upstream-lines.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/upstream-lines.txt).
- **No time limit inside the runtime.** The host waits for the NPU without a deadline of its own. If the NPU stalls, the process hangs until something outside stops it, and a driver reset can affect other programs on the NPU. Run it under an outer time limit, as the wrapper does; that limit does not guarantee that a stalled driver recovers.
- **Memory.** Some new buffers are used without checking that the memory was available, so a failed allocation can crash the process. We started each run only with at least 45 GiB of memory available and stopped it if that dropped during the run.
- **Our rules for every run:** one NPU job at a time, your own text prompts only, an ordinary user account, `env -i`, `setpriv --no-new-privs`, an outer time limit and the four options above switched off. Leave out the path options for a screen cache, a cost calibration and extra draft weights (`HTR_TGT_LM_SCREEN_CACHE`, `HTR_SPEC_COST_JSON`, `HTR_MTP_DRAFT_LM_K3`); the wrapper refuses them. For the maker's HTTP server, follow the rules at the end of step 4.
- **GPU and NPU together.** Heavy work on both at the same time can hang some Strix Halo hosts; see the warning in the next section.

### NPU and GPU at the same time

We ran Qwen4 on the Radeon (`Q4_K_M`, llama.cpp `b13023`, Vulkan, no MTP, 128-token replies) and Qwen4 on the NPU at the same time, both with IOMMU on. This was on the older runtime `0e96acd`. The NPU side still used our first 8-thread setup and a repetitive 512-token prompt, which suits speculation.

| Same night, IOMMU on, runtime 0e96acd | Alone (median) | At the same time (median) | Change | Raw data |
| --- | --- | --- | --- | --- |
| Radeon GPU, Qwen4 `Q4_K_M` | 50.6 tok/s · 15 requests | 43.2 tok/s · 4 requests | −15% | [`gpu-solo-voor.jsonl`](data/raw/2026-12-10/qwen4-npu/gpu-solo-voor.jsonl) · [`gpu-overlap.jsonl`](data/raw/2026-12-10/qwen4-npu/gpu-overlap.jsonl) |
| NPU, stacked speculation, repetitive 512-token prompt | 58.9 tok/s · 3 runs | 37.3 tok/s · 3 runs | −37% | [`npu-referentie.jsonl`](data/raw/2026-12-10/qwen4-npu/npu-referentie.jsonl) · [`npu-overlap.jsonl`](data/raw/2026-12-10/qwen4-npu/npu-overlap.jsonl) |

- The NPU-alone run had the GPU model loaded but idle.
- The two median decode rates add to 80.5 tok/s across separate outputs. Combined wall-clock throughput was not measured.
- The overlap lasted 17 seconds, including the NPU warm-up, and only 4 GPU requests fell fully inside it. The kernel log showed no driver errors and the machine kept running. The GPU ran at 50.6 tok/s again afterwards. Treat this as a first look, not a test under sustained load; we did not repeat it with the 16-thread settings or on c7a6d9b.

**Warning:** Gufo's install guide warns that heavy GPU and NPU work at the same time can hang some Strix Halo hosts until power-cycled. AMD reports a BIOS fix tested on one Halo system; check your manufacturer's release notes. Our 17-second test does not establish long-run stability. We did not check this Beelink's BIOS for that fix. Save your work before you put heavy load on both. Sources: [Gufo install guide](https://github.com/gufo-org/gufo/blob/main/docs/install.md), [AMD's reply in amd/xdna-driver#1605](https://github.com/amd/xdna-driver/issues/1605#issuecomment-6931569425).

### What we did not test

Not tested: real documents over 1,000 tokens, two clients sharing the NPU, long sessions and speed through the maker's HTTP server. In more detail:

- Long prompts: on 0e96acd our longest NPU prompt was 881 tokens (turn 4 of the chat), and our first script, `bench.py`, refuses prompts over 1,000 tokens. On c7a6d9b the synthetic 1,733- and 5,933-token prompts above worked; we did not test real documents of that length. The OpenCode prompts reached 7,636 tokens.
- Two clients sharing the NPU (the maker's `B=4` and `B=8` figures). One GPU request next to one NPU request is the overlap test above.
- Long sessions: each of our runs lasted minutes, not hours.
- Speed through the maker's HTTP server: the speed table used the runtime's Python interface. The OpenCode test used the server, which reports no decode speed per turn. The maker's start script listens on all network interfaces (`--host 0.0.0.0`).
- Answer quality beyond 40 short tasks and one small coding-agent task; see [Answer quality and a coding agent](#answer-quality-and-a-coding-agent).
- Where the runtime's prebuilt NPU programs (`.xdna` files) come from: we compared their hashes across commits, but did not rebuild them from source.
- Why the output is not repeatable: at temperature 0 with a fixed seed, the same question gave three different answers in three runs, in all three modes ([`chat-*.jsonl`](data/raw/2026-12-10/qwen4-npu/)). We did not look into the cause.
- Power use, other machines, other kernels and other runtime commits.

[How to get it working](#how-to-get-it-working) · [Raw data and scripts](data/raw/2026-12-10/qwen4-npu/c7a6d9b/) · [Quality data](data/raw/2026-12-10/qwen4-npu/quality/) · [OpenCode data](data/raw/2026-12-10/qwen4-npu/opencode/)

## Measured on our Beelink

**Shared workstation, exploratory · December 5–6, 2026.** Beelink GTR9 Pro, Ryzen AI MAX+ 395, Radeon 8060S, 128 GB physical RAM, Ubuntu 24.04.5, Vulkan/RADV (Mesa 26.3.1). The December 5 subsections below used llama.cpp `b12992-a274a3948` (Part 2 sampled the power profile throughout each workload; Part 1 recorded endpoints only). The December 6 tuning and combo sections below use `b13023` unless noted. [December 5 raw evidence][evidence] · [December 6 raw evidence][evidence-1206]

### Short-prompt benchmark

`pp512` times reading 512 input tokens. `tg128` times generating 128 tokens in a separate test. Both figures are means ± sample standard deviation from five samples per test, with MTP off.

| Model file in direct llama-bench | Observed power profile | pp512 (tok/s) | tg128 (tok/s) | Evidence |
| --- | --- | ---: | ---: | --- |
| Qwen4 ggml-org Q4_K_M | **balanced during workload** | **929.73 ± 9.22** | **50.05 ± 0.12** | [Part 2 samples][evidence-bench] |
| Same Qwen4 ggml-org Q4_K_M | balanced before, power-saver after | 924.35 ± 9.24 | 49.71 ± 0.09 | [Part 1 samples][evidence-bench-old] |
| Qwen4 Ollama Q4_K_M weight file in llama.cpp | power-saver before and after | 948.14 ± 9.65 | 63.84 ± 0.34 | [Part 1 samples][evidence-blob] |

The two ggml runs offloaded 41/41 layers. The Ollama weight file offloaded 42/42 layers in **llama-bench**. Because the December 5 Ollama-file run used a different power profile and skipped the closing reference run, use the December 6 matched `b13023` `balanced` table for file comparisons—see [Same-profile model comparison](#same-profile-model-comparison) and the December 6 native Ollama `PASS` in [Measurements still open](#measurements-still-open). [December 5 benchmark settings and power records][evidence]

### How long does a fresh document take?

These native llama-server `/completion` speed requests used the ggml-org Q4_K_M, one slot, MTP off, and `balanced` during the workload. Each used a fresh synthetic prompt and generated 128 tokens. Time to first visible text starts when the local client sends the request to an already-running server. It excludes server start and weight loading. Each row is the median of three fresh requests with zero reused prompt tokens.

| Fresh input | Configured slot | First visible text (TTFT) | Prompt (tok/s) | Decode (tok/s) |
| --- | ---: | ---: | ---: | ---: |
| [4,096 tokens][evidence-4k] (`b12992`, `b256/ub128`, median of 3) | 5,120 | **5.27 s** | 777.61 | 45.30 |
| [16,384 tokens][evidence-16k] (`b12992`, `b256/ub128`, median of 3) | 17,408 | **21.77 s** | 752.91 | 44.29 |
| [131,072 tokens (128K)][evidence-1206] (`b13023`, `b2048/ub2048`, 1 fresh run) | 132,096 | **151.87 s** | 863.07 | 33.50 |

![Fresh document wait and decode speed from 4K to 128K on 128 GB Strix Halo](charts/qwen4_context_scaling.svg)

For a fresh document, budget for that initial wait before the first answer text appears. In a separate lookup test at 4K and 16K, three follow-ups per depth reused 3,964 tokens at 4K and 16,252 tokens at 16K, with 132 new tokens processed each time. Their median wait was **0.24 s at 4K** and **0.27 s at 16K**. All six lookup replies at each depth began with the correct code and continued to the 32-token cap. Exact completions were **0/6** at each depth and **0/6** in the additional 4K document lookup. If your app needs an exact code or JSON, check the full answer and its stop reason. [4K requests][evidence-4k] · [16K requests][evidence-16k] · [Prompt fixture and replay method][evidence-context-inputs]

At 32K on December 5 (`b12992`), one exploratory request reached first visible text in **45.70 s** with 32,768 fresh tokens in a 33,792-token slot, before a host-memory guard stopped the next request. [32K capture][evidence-32k] On December 6 (`b13023`, `f16` cache, `balanced`):
- **32K & 64K:** at batch `256/128`, fresh TTFT was **46.0 s** at 32K (cached follow-up **0.29 s**) and **101.1 s** at 64K (101–104 s in the second set; cached follow-up **0.329 s** with `65,404` reused + `132` new tokens). Switching to `-b 2048 -ub 2048` cut 32K fresh TTFT to **27.6 s** (MTP off, second set) and **30.7 s** (combined with `MTP 2`, `balanced`), with 32K cached follow-ups at `2.08–2.28 s`.
- **128K (`B4`, `balanced`, 86/86 profile samples):** with `-b 2048 -ub 2048` and `f16` KV cache in a `132,096`-token slot, the fresh `131,072`-token document reached first text in **151.87 s** (**863.07 tok/s** prompt, **33.50 tok/s** decode), returned the embedded needle (`QUARRY-814`), and peaked at **25.55 GiB GTT** (**87.50 GiB** min free RAM on 128 GB). A cached follow-up reused `129,024` tokens and processed `2,172` new tokens in **3.40 s** TTFT (**35.53 tok/s** decode), though on this raw `/completion` continuation it echoed the document heading instead of answering the second code (`contains_follow: false`). [December 6 raw evidence][evidence-1206]

For comparison, a community Gufo 0.40.0 run on a Corsair AI Workstation 300 reached first token in **14.2 s at 38,747 tokens** and **37.3 s at 96,355 tokens** (about 800 cached prefix tokens, default batching, same Unsloth file). That is a different machine and engine, and we have not reproduced it. [Issue #35][fs35]

### Memory headroom on the 128 GB system

The table shows the lowest available system RAM, the peak memory reported for our process group and the largest increase in host GPU GTT from just before launch. The window includes loading and running. GTT uses the same physical RAM as the OS. Use each counter on its own and check available RAM and swap while loading. These readings describe headroom on our machine, with its memory settings and workloads. [Memory records and method][evidence-memory]

| Workload, balanced while measuring | Lowest available RAM (GiB) | Peak process-group memory (GiB) | Peak host GTT increase (GiB) |
| --- | ---: | ---: | ---: |
| Qwen4 direct pp512 / tg128 | 92.236 | 0.446 | +19.609 |
| Qwen4 native completion, 4K input | 91.965 | 20.400 | +19.733 |
| Qwen4 native completion, 16K input | 91.880 | 0.418 | +20.032 |
| Qwen4 chat tasks, 16K slot | 87.588 | 0.590 | +20.005 |
| Qwen3.6 chat tasks, 16K slot | 91.867 | 20.635 | +19.928 |

### Should I switch from Qwen3.6?

We compared one fixed English prompt per task with three seeds on the same Beelink. Both models used Q4_K_M weights, their own chat template, the same non-thinking sampling settings and output limits, a 16K slot, MTP off, and no prompt cache reuse. The tool task offered two tools and let the model choose. Test several prompts from your own workflow before switching. [Qwen4 tasks][evidence-q4-tasks] · [Qwen3.6 tasks][evidence-q36-tasks] · [Fixtures and grading][evidence-fixtures]

| Task | Qwen4 ggml-org | Qwen3.6 35B-A3B | What happened |
| --- | ---: | ---: | --- |
| Document extraction | **3/3** · 13.28 s to first text · 16.90 s to correct reply | **3/3** · 12.20 s to first text · 14.52 s to correct reply | Both found four facts with the right sections and marked the missing policy number as absent. The corrected grader accepts an optional “Locker” prefix. |
| Python patch | **1/3** · 4.85 s | **3/3** · 5.00 s | The corrected grader recounts patch hunks before applying them and runs 12 tests. Two Qwen4 patches crashed on empty input. |
| Tool round trip | **3/3** · 2.94 s | **0/3** · — | Qwen4 called the right tool with the required arguments and returned the exact ticket. Qwen3.6 produced text without a tool call on this route. |
| Short answer, exact format | **0/3** · — | **0/3** · — | Qwen4 got the arithmetic right with extra text. Qwen3.6 reached the token limit without the requested answer. |

The archived arithmetic grader allowed differences in letter case and spacing and an optional final period. On a separate exact-match check, none of the three replies from either model matched `FULL=38; LEFT=6` after trimming outer whitespace and requiring a normal stop.

Timings use successful attempts only. With several successes, the table shows their median. Qwen3.6 remains the guide's [Quick Start](README.md#quick-start-6-steps) model. For an agent, test a tool call and its final reply before giving it a repo. For code, run your tests and include empty inputs and other edge cases. For image chat or exact retrieval with separate guide evidence, see the [Qwen3.8 27B route](QWEN38_STRIX_HALO.md).

### Which settings are worth changing?

**Shared workstation, exploratory · December 6, 2026.** Same **Beelink GTR9 Pro** (Ryzen AI Max+ 395, Radeon 8060S, 128 GB, Ubuntu 24.04), Vulkan and llama.cpp `b13023` unless a row says otherwise. One job at a time. The monitor recorded no other GPU work, no GPU fault and no out-of-memory action during the jobs. The first set (13 rows), the afternoon combined-recipe set (`X1–X3`) and the follow-up verification set (`B1–B4`: Ollama `Modelfile`, two coding-agent runs and 128K context) verified `balanced` on every job. The second tuning sweep (36 jobs) ran without per-job power-profile logging. Benchmark figures (`pp512`, `tg128`, 16K prompt) average two to five repeats; MTP speed tests use two repeats per prompt. Task scores use three seeds, so they are indicative. [December 6 raw evidence][evidence-1206]

![Qwen4-35B-A3B default vs tuned summary on 128 GB Strix Halo](charts/qwen4_before_after_tuning.svg)

**MTP 0–4** below is the number of draft tokens per step: off (`0`) or 1–4 (`options.draft_num_predict` on Ollama; the draft count in llama.cpp, set with `--spec-draft-n-max` in the ggml-org recipes above).

| Setting | What we measured | What it means for you |
| --- | --- | --- |
| **MTP, ggml-org draft file** (llama.cpp) | Speed test (one prompt per type, temp 0, 256 tokens): code **46.9 → 73.0 tok/s** at MTP 2; short answer 47.2 → 60.2 at MTP 2; prose **46.3 → 53.0** at MTP 1 (48.5 at MTP 2); MTP 3 stayed below MTP 2. Paired `balanced` task run (temp 0.7, 3 seeds): draft acceptance was **82.3%** (`380/462`) on code (`1/3` off at **4.82 s** vs `1/3` on at **3.92 s**, different passing seeds), **78.0%** (`259/332`) on short arithmetic (`0/3` both), and **39.0%** (`1,125/2,886`) on prose (`2/3` off at **16.82 s** median vs `1/3` on at **16.36 s**). | MTP 2 is fastest for code and short answers (high draft acceptance); MTP 1 is fastest for prose. MTP 3 stayed slower than MTP 2. |
| **MTP, Unsloth built-in head** (llama.cpp) | Same speed test: code **48.3 → 77.8 tok/s** at MTP 2; prose **47.5 → 56.6** at MTP 1; short answer 47.7 off, 58.2 at MTP 1 and 56.7 at MTP 2. MTP 3 stayed below MTP 2. | Same pattern as ggml-org, except short answers were slightly faster at MTP 1 here. |
| **MTP on Ollama** (`draft_num_predict`, 4,096 context) | Native `/api/chat` speed test (`think: false`, temp 0, 256 tokens): Off (`0`) 63.6–63.8 tok/s across all three tasks. `1`: code 87.7, prose **72.9**, short 73.4 (65.4 / 81.5). `2`: code **91.4**, prose 65.5, short **77.7** (79.4 / 75.9). `4` (the tag default): code 70.8, prose **50.0**, short **56.1**. Ollama reloaded the model on every draft-setting change. | The tag default of `4` was **slower than off** for prose and short answers; `1` or `2` beat off every time. Override `draft_num_predict` yourself (see [Recipe 1](#recommended-strix-halo-recipes)). |
| **Larger batch** (`-b 2048 -ub 2048` vs `-b 256 -ub 128`) | Reading a 16K prompt: **878 → 1,329 tok/s (+51%)**. Fresh 32K document (`f16` cache, MTP off): mean time to first text **46.0 s** (first set, `balanced`) **→ 27.6 s** (second set). Tested follow-up on the same document: 0.29 s → 2.08 s, because 2,048 tokens were reprocessed instead of 132. | Use `-b 2048 -ub 2048` for long documents. With many tiny cached follow-ups it adds ~2 s per turn. |
| **ggml-org Q8_0 with thinking on** | One Python patch task, 6,144-token cap, batch 256/128 (`reasoning_effort: high`). Q4 passed 1/3 (both thinking off and thinking on; two thinking replies held a diff plus extra text and failed format grading), non-thinking Q8_0 passed 0/3, and **Q8_0 with thinking passed 3/3**. Median time to a correct Q8_0 reply was **69.28 s** (range 61.13–72.75 s, second set) with MTP off and **45.45 s** (range 45.34–48.31 s, **-34.4%** median latency, `X2`, `balanced`) with `MTP 2`. Direct `Q8_0` benchmark: `pp512` 843.7, `tg128` 44.1 tok/s (-12.9% vs Q4); 16K prompt 1,313.8 tok/s with `-b 2048 -ub 2048`. Peak GTT 35–38.5 GiB vs 20–26 GiB for Q4. | On this Python repair, Q4 passed 1/3 and Q8_0 with thinking passed 3/3; adding `MTP 2` cut median Q8_0 latency from 69.28 s to 45.45 s (-34.4%). One task, three seeds. |
| **q8_0 KV cache** vs `f16` | Depth benchmark: same speed at 32K; at 64K, decode 41.0 → 44.0 tok/s. 64K lookup test (three seeds, each with one speed prompt plus two exact-graded lookup questions = 6 graded replies per cache type): with `f16`, every graded reply began with the right code and ran to the 32-token cap (0/6 exact, matching 4K and 16K). With `q8_0`, **one of the three seeds returned only slashes (`////`) on all three prompts** (also 0/6 exact). | Keep `f16` KV cache for long documents. |
| **ROCm vs Vulkan** (Lemonade `b1399`, upstream `13012` / `4066b9d40`, vs Vulkan `b13023`) | ROCm first, Vulkan second, matched settings. Short benchmark: prompt 925 vs 933 tok/s, decode **41.8 vs 50.7**. 16K prompt: 1,302 vs 1,329. At 32K depth: prompt **891.5 vs 849.1 (+5%)**, decode **35.0 vs 45.0**. Official `b13023` ROCm build (Lemonade libraries second in path): prompt 903, decode 41.5. | Vulkan generated faster in every comparison. ROCm won only on prompt reading at 32K depth (+5%). |
| **Images** | One 1440 × 768 test image. `b13023` Vulkan (MTP off, first set): **2/3 correct** in 1.7–2.0 s. Lemonade ROCm (MTP 2, second set): **3/3**, 1.7 s average. Earlier December 5 `b12992` check used a different 640 × 320 image and scored 0/3. | Usable result on `b13023` on one image. These tests do not establish a minimum version, because the earlier 0/3 used a different image. |
| **Updating `b12992 → b13023`** | Vulkan, ggml-org Q4_K_M, batch 256/128: `pp512` 932.6 vs 933.0 tok/s, `tg128` 50.7 vs 50.7. | No baseline speed difference; the value of `b13023` is in the upstream MTP, image and named-tool fixes. |
| **Lookup table (PLE) placement** | Four placements: lazy from SSD, lazy off, CPU RAM, and lazy on CPU. Prompt 889–905, decode 49.2–50.1 tok/s. Job time 29 s with lazy on vs 39–40 s with lazy off (internal load 19.5 s vs 30 s). Peak GTT 20.4 GiB every time. | Same token speed in all four; lazy loading starts ~10 s faster. This 128 GB test does not prove resident memory use or 64 GB fit. |

Our ROCm rows compare two `llama.cpp` builds. A different engine on ROCm can behave very differently: in [issue #35][fs35], `gufo bench` (Gufo 0.40.0, ROCm/HIP) read the same Unsloth `UD-Q4_K_XL` file at **2,504.98 tok/s** `pp512` and generated **57.20 tok/s** `tg128` on a Corsair AI Workstation 300 with its GPU clock capped at 2400 MHz. Our `llama.cpp` Vulkan figures are 854.9 and 51.8 tok/s. Machine, build and batch differ, so treat this as a lead, not as a verdict.

![16K prompt reading speed by batch size](charts/qwen4_batch_16k.svg)

![MTP draft depth on ggml-org Q4_K_M](charts/qwen4_mtp_ggml.svg)

![MTP draft depth on Unsloth UD-Q4_K_XL](charts/qwen4_mtp_unsloth.svg)

![MTP draft depth on Ollama 0.40.21](charts/qwen4_mtp_ollama.svg)

![Prompt reading Vulkan vs ROCm](charts/qwen4_rocm_prompt.svg)

![Generation speed Vulkan vs ROCm](charts/qwen4_rocm_gen.svg)

#### Combined recipe verification (`b13023`, `balanced`)

To confirm that the winning knobs work together rather than only in isolation, we ran three combined jobs (`X1–X3`) and four follow-up verification jobs (`B1–B4`) with `balanced` sampled before, during and after every job (zero interruptions). [Combined and Option B raw evidence][evidence-1206]

| Combined setup (`b13023`, Vulkan, `balanced`) | What we measured | Peak GTT / min free RAM |
| --- | --- | ---: |
| **`X1` · Q4_K_M + `-b 2048 -ub 2048` + `f16` KV + `MTP 2`** | Speed test (temp 0, 2 repeats): code **74.0 tok/s** (`155/188` = 82.4% accepted), short **60.5 tok/s**, prose **49.9 tok/s**. Fresh 32K doc TTFT: **30.7 s** mean (vs 46.0 s default, +3.1 s vs 27.6 s without MTP); 32K follow-up **2.28 s** (58–66 tok/s decode; exact lookup remained `0/6`). | 24.3 GiB / 82.0 GiB |
| **`X2` · Q8_0 + thinking (6,144 cap) + `MTP 2`** | Python repair task (3 seeds, batch 256/128, `reasoning_effort: high`): **3/3 correct** in **45.45 s**, **45.34 s**, **48.31 s** (median **45.45 s** vs **69.28 s** without MTP, **-34.4%**). | 37.2 GiB / 69.0 GiB |
| **`X3` · Q8_0 + `-b 2048 -ub 2048` + `MTP 2`** (thinking off) | Server speed test (temp 0, 2 repeats): code **64.1 tok/s** (`148/188` = 78.7% accepted; direct `llama-bench` `Q8_0` reference was 44.1 tok/s on a different prompt), short **51.8 tok/s**, prose **48.2 tok/s**. | 38.2 GiB / 69.0 GiB |
| **`B1` · Ollama `0.40.21` `Modelfile` (`draft_num_predict 2`)** | Created `qwen4-tuned-check` via `ollama create` and sent requests **without** `draft_num_predict` or `num_ctx` in the payload: **92.2 tok/s** code, **80.9 tok/s** short, **64.8 tok/s** prose (`size_vram = size = 22.2 GB`, `context_length = 4096`). | 22.6 GiB / 85.0 GiB |
| **`B4` · Q4_K_M + `-b 2048 -ub 2048` + `f16` KV at 128K** | Fresh `131,072`-token document: **151.87 s** TTFT (**863.1 tok/s** prompt, **33.5 tok/s** decode), returned embedded needle `QUARRY-814`. Cached follow-up (`129,024` reused + `2,172` new): **3.40 s** TTFT (**35.5 tok/s** decode; echoed heading instead of second code on `/completion`). | 25.5 GiB / 87.5 GiB |

#### End-to-end local coding agent (`b13023`, `balanced`)

To test real multi-step tool use rather than a single one-shot patch, we ran a bounded 10-turn coding-agent loop inside a scratch 3-file Python repo (`ledger.py`, `report.py`, `test_ledger.py`) offering four OpenAI-compatible tools (`list_files`, `read_file`, `replace_in_file`, `run_tests`). The agent had to diagnose two logic bugs, remove a `DEBUG_MARKER = True` line using `replace_in_file` with an empty string `new_text: ""`, leave `test_ledger.py` untouched, and pass all four `unittest` checks.

| Agent profile (`b13023`, Vulkan, `balanced`, `16K` slot) | Unit tests | Turns / tool calls / errors | Literal `new_text: ""` | Draft accept / decode | Wall time | Peak GTT |
| --- | ---: | ---: | :---: | ---: | ---: | ---: |
| **`B2` · `Q8_0` + thinking (`high`, 6,144 cap) + `MTP 2`** | **4/4 PASS** | **6 turns** · 10 calls · **0 errors** | **Yes (OK)** | **70.8%** (`637/900`) · 59–68 tok/s | **22.6 s** | 37.2 GiB |
| **`B3` · `Q4_K_M` + `-b 2048 -ub 2048` + `MTP 2`** (thinking off) | **4/4 PASS** | **9 turns** · 10 calls · **0 errors** | No (rewrote surrounding lines) | **75.7%** (`563/744`) · 57–75 tok/s | **16.8 s** | 23.3 GiB |

Both profiles fixed all bugs cleanly without touching `test_ledger.py` and finished with zero tool-schema errors. `Q8_0` with thinking batched multiple parallel tool calls per turn (6 turns vs 9) and literally followed the empty-string `new_text: ""` instruction; non-thinking `Q4_K_M` finished 5.8 s faster by deleting the line via a surrounding-block replacement instead. One small synthetic repo, one seed per profile. [Coding-agent traces][evidence-1206]

#### OpenCode with Qwen4

We ran the real OpenCode CLI (2.4.5) against Qwen4 on our 128 GB Beelink, with llama.cpp `b13023` on Vulkan and MTP 2. The task: fix a small expense ledger and its formatter, two files, four unit tests.

| Recipe | Result | Turns | Time | Tool errors |
| --- | --- | --- | --- | --- |
| Recipe 3 · `Q8_0`, thinking on | 4/4 tests in **3/3 runs** | 5–6 | 31.4–32.6 s | 0 |
| Recipe 2 · `Q4_K_M`, thinking off | 4/4 tests in **3/3 runs** | 6 | 20.2–23.8 s | 0 |

llama.cpp reused the prompt cache in all 29 follow-up requests, and the thinking runs never stalled before an answer. Other GPU work was running during 3 of the 6 runs. This is one small JavaScript task on one machine. Larger repositories, long sessions and the desktop app are untested.

We also ran Qwen3-Coder 30B-A3B on the same small OpenCode task. Both models passed 3 of 3 runs with no tool errors. Qwen4 needed fewer turns (5 against 7 or 8) and finished 1 to 3 seconds sooner per run. This is one small task: it does not show which model codes better in general. Qwen4 ran with its MTP helper, Qwen3-Coder without. [December 9 run data](data/raw/2026-12-09/qwen4-mtp-update/opencode-qwen4-vs-qwen3-coder/)

Started recipe 2 (`qwen4-tuned`) or recipe 3 (`qwen4-q8-code`) by hand on 128 GB? Copy the matching [OpenCode config](https://strixhaloguide.com/qwen4-strix-halo/?from=qwen4#opencode). For the manual 2K trial (`qwen4-check`), [send the first test request](#send-the-first-2k-test-request). Used **Start Qwen4** in the local helper? Copy the config from step 5 after the server starts, and copy it again after every restart. [Run data](data/raw/2026-12-07/qwen4-opencode.json)

With OpenCode installed, save the copied text as `opencode.json` in your project folder. Keep Qwen4 running and start `opencode` from that folder.

#### Same-profile model comparison

All four files below ran in the first set on llama.cpp `b13023` Vulkan, batch 256/128, five repeats, MTP off, with `balanced` recorded on every profile sample (18–27 checks per row), followed by a closing ggml-org check.

| Model file in direct `llama-bench` (`b13023`, `balanced`) | pp512 (tok/s) | tg128 (tok/s) |
| --- | ---: | ---: |
| Qwen4 ggml-org `Q4_K_M` | 864.1 ± 19.4 | 49.8 ± 0.3 |
| Qwen4 Unsloth `UD-Q4_K_XL` | 854.9 | 51.8 |
| Qwen4 Ollama weights in `llama.cpp` | 837.1 | 64.2 |
| Qwen3.6 35B-A3B `Q4_K_M` (control) | 971.1 | 80.4 |
| Qwen4 ggml-org `Q4_K_M` (closing check) | 915.4 | 49.2 |

The ggml-org `pp512` figure moved from 864.1 to 915.4 in the closing check, and to 933.0 in the second set under the same settings, so treat small `pp512` differences cautiously. Decode (`tg128`) stayed steady (49.8 vs 49.2). The Ollama weights in `llama.cpp` without MTP (64.2 tok/s) match native Ollama at MTP 0 (63.6–63.8 tok/s).

**Limits of this run**

- **MTP depth rows measure speed only.** The sweeps (`0–3` on ggml/Unsloth; `0, 1, 2, 4` on Ollama) come from a temperature-0 speed test (two repeats per prompt). The paired temperature-0.7 task runs (3 seeds) established accepted draft counts and passing completion times (`code` 1/3 at 4.82 s off vs 1/3 at 3.92 s on, different seeds; `prose` 2/3 at 16.82 s median off vs 1/3 at 16.36 s on), which are too small for a quality ranking.
- **Prompt speed moved between runs.** Under identical settings (ggml-org Q4_K_M, `b13023`, batch 256/128), `pp512` was 864.1 ± 19.4, 915.4 in the closing check, and 933.0 in the second set. Keep that spread in mind for small prompt-speed differences.
- **The Ollama MTP sweep job failed its own post-check.** The check expected a 2,048 context while the sweep ran at 4,096. All 24 Ollama replies were valid, ending at `size_vram = size = 22.2 GB`.
- **Why native Ollama reads 96.1 tok/s in the self-test vs 63.6–63.8 tok/s at MTP 0:** different setups. The self-test speed loop repeated a 128-token depot-list copy prompt at 2,048 context with the tag's default MTP 4 and `529/533` cached prompt tokens (JSON extraction was a separate functional check). The MTP sweep ran at 4,096 context on separate prompts (`50.0–91.4 tok/s` across depths `0, 1, 2, 4`).
- **Resident memory and 64 GB fit were not measured.** `MemAvailable` treats part of Linux's file cache as reclaimable, and GTT is a device-wide counter. The resident size of the lookup table and whether these settings fit on 64 GB remain unmeasured.
- **The exact short answer stayed at 0/3 in every setting.** The grader accepts only `FULL=38; LEFT=6`. Completed replies gave the right counts with extra working; some replies hit the token limit.

#### Quick picks

- **Chat (Ollama):** create a local alias with `draft_num_predict` set to `2` (code / short answers) or `1` (long prose) instead of the slow tag default `4`—see [Recipe 1](#recommended-strix-halo-recipes).
- **Chat & long documents (`llama.cpp`):** `b13023` Vulkan, `ggml-org Q4_K_M`, `-b 2048 -ub 2048`, `f16` KV cache, and `MTP 2` for code/mixed use (`MTP 1` for long prose, or `--spec-type none` for the fastest 32K prefill)—see [Recipe 2](#recommended-strix-halo-recipes).
- **Code on 128 GB:** `ggml-org Q8_0` + thinking on + 6,144+ output cap + `MTP 2` (**3/3** in 45–48 s on our Python task)—see [Recipe 3](#recommended-strix-halo-recipes).
- **Images:** worked on `b13023` Vulkan (2/3) and Lemonade ROCm (3/3) on our one 1440 × 768 test image.
- **ROCm:** no reason to switch for single-request work here; Vulkan generated faster in every comparison.

### Measurements still open

| Question | What we will measure |
| --- | --- |
| Native Ollama | **Verified `PASS` + `Modelfile` alias verified on Beelink (`0.40.21`, `balanced`).** Pinned manifest `2590105c1e3f` and text blob `daea797ee6a0`, live `Vulkan0` Radeon 8060S runner (`42/42` layers, `94%` peak GPU busy, `size_vram = size = 22.2 GB`), cold TTFT 22.1 s (21.4 s load), 103.1 tok/s cold / 96.1 tok/s repeat median (2K repeated 128-token depot-list speed prompt, default MTP 4, `529/533` cached prompt tokens; separate extraction passed), and **3/3 warm tool round-trips** (median **1.12 s**). Separate 4K sweep measured `draft_num_predict` `0, 1, 2, 4` (**50.0–91.4 tok/s**), and `B1` (`balanced`) verified that an `ollama create` `Modelfile` with `draft_num_predict 2` applies automatically without per-request overrides (**92.2 / 80.9 / 64.8 tok/s**). Still open: multi-turn streaming tools and empty-string arguments on Ollama. |
| MTP | **Measured across speeds, draft acceptance, completion time, combined recipes and agent loops.** Speed sweep (`0–3` on ggml/Unsloth; `0, 1, 2, 4` on Ollama); paired `balanced` task runs recorded accepted draft rates (**82.3%** code, **78.0%** short, **39.0%** prose) and passing times (`code` 1/3 at 4.82 s off vs 1/3 at 3.92 s on, different seeds; `prose` 2/3 at 16.82 s median off vs 1/3 at 16.36 s on); combined `X1–X3` and agent loops `B2–B3` (`70.8%–75.7%` draft acceptance) all completed (`balanced`). Still open: broader multi-prompt quality ranking across MTP depths. |
| Thinking | **Partly measured (6,144-token limit).** Under the old limits (256 and 1,536 tokens, first set), all six thinking attempts stopped at the limit. With 6,144 tokens, Q4 scored document 3/3, tool 3/3, code 1/3 (two replies held a diff plus extra text and failed format grading), and short answer 0/3. On the code task, ggml-org `Q8_0` scored **3/3** (median **69.28 s** without MTP; **45.45 s** with `MTP 2`, `-34.4%`) vs 0/3 without thinking, and passed the multi-file coding-agent loop **4/4** in **22.6 s** (6 turns). Still open: more tasks, more seeds, and paired off/on latency across tasks. |
| Vision | **One 1440 × 768 image measured on `b13023`.** Vulkan with MTP off (first set, `balanced`): 2/3 in 1.7–2.0 s. Lemonade ROCm with MTP 2 (second set): 3/3, 1.7 s average. Earlier December 5 0/3 on `b12992` used a different 640 × 320 image (`STRIX 395` read as `STRIX305`). [Image task attempts][evidence-vision] Still open: several images with known labels and values under matched MTP settings. |
| 32K, 64K and 128K | **Measured end to end through 128K (`131,072` tokens).** `f16` cache, batch `256/128` (`balanced`): fresh TTFT **46.0 s** at 32K and **101.1 s** at 64K (101–104 s in the second set); cached follow-up median **0.29 s** at 32K and **0.329 s** at 64K (`65,404` reused + `132` new; exact lookup `0/6`). With `-b 2048 -ub 2048`, 32K dropped to **27.6 s** (MTP off, second set) and **30.7 s** (with `MTP 2`, `balanced`; follow-up `2.08–2.28 s`), and **128K (`B4`, `balanced`)** completed in **151.87 s** fresh TTFT (**863.1 tok/s** prompt, **33.5 tok/s** decode, **25.55 GiB** peak GTT, needle `QUARRY-814` hit; cached follow-up **3.40 s** TTFT / **35.5 tok/s**, echoed heading on `/completion`). Depth `llama-bench` (`b2048`, `f16`, second set): `pp512` 849 / `tg128` 45.0 at 32K, and `pp512` 667 / `tg128` 41.0 at 64K (44.0 with `q8_0` KV, where 1/3 seeds output only `////`). Still open: resident memory breakdown and multi-turn chat retrieval at 128K+. |
| Same-profile comparison | **Measured on `b13023` (`balanced`).** All four files ran in `llama.cpp b13023`, batch 256/128, five repeats, with `balanced` observed on every profile sample (16–27 checks per row), plus a closing ggml-org check—see [Same-profile model comparison](#same-profile-model-comparison). |
| Editor workflow | **First multi-file coding-agent loop verified (`b13023`, `balanced`).** Both `Q8_0` + thinking + `MTP 2` (`B2`: **6 turns**, **22.6 s**, literal `new_text: ""` OK, `0` errors) and `Q4_K_M` + `-b 2048 -ub 2048` + `MTP 2` (`B3`: **9 turns**, **16.8 s**, `0` errors) fixed all bugs and passed **4/4** unit tests without touching the test file—see [End-to-end local coding agent](#end-to-end-local-coding-agent-b13023-balanced). Still open: larger real-repo tasks in an interactive editor client (such as OpenCode or Cline) with streaming tool calls. |
| Complete 2K self-test | **`PASS` measured by our benchmark runner on December 6** on the Beelink with `llama.cpp b12992` (`balanced`): full offload (`41/41` layers), extraction passed, cold **0.854 s / 50.29 tok/s**, three warm runs **0.781 s / 50.38 tok/s** median (range 50.24–50.47). Still open: Framework hardware. |
| Offline replay | **Not yet measured with external networking blocked.** Repeat a synthetic text task after model setup, including the client and a missing-file check. |

<!--
<<MEASURE: part3 native Ollama multi-turn streaming tools and empty-string arguments>>
<<MEASURE: part3 MTP broader multi-prompt quality ranking across depths>>
<<MEASURE: part3 thinking off/on across more tasks and seeds, including paired latency>>
<<MEASURE: part3 vision across several labelled images under matched MTP settings>>
<<MEASURE: part3 resident memory headroom at 32K and 64K>>
<<MEASURE: part3 text replay with external networking blocked>>
-->

### External results you may have seen

The numbers below are **external community and vendor measurements**, kept strictly separate from our first-party Beelink `llama.cpp` / Ollama runs above. Both **Ciru.ai (`@ciruai`)** and **Box Wrench (`@boxwrenchx`)** gave explicit permission to share and credit their December 2026 Qwen4 findings here.

#### Going further on 128 GB Strix Halo — Ciru.ai (`@ciruai`, `hrx-loom 0.3.0`)

If you want to explore beyond stock `llama.cpp` and Ollama on a 128 GB Strix Halo, **Ciru Inference Lab (`@ciruai`)** published December 6 measurements on a 128 GB GMKtec EVO-X2 (Ryzen AI Max+ 395, Radeon 8060S) running **`hrx-loom 0.3.0`** with custom `ws128` kernels and 3-token MTP drafting across four slots. [Ciru.ai Strix Halo report][ciru-strix] · [Fast102 weights][ciru-fast102] · [Ultra weights][ciru-ultra]

| Ciru.ai Strix Halo build (`hrx-loom 0.3.0`, 128 GB EVO-X2) | Weights / server budget | Single-stream decode (300 tok) | 4-stream aggregate | Prompt speed (33K) | BF16 top-1 agreement / mean KL |
| --- | --- | ---: | ---: | ---: | ---: |
| **[CiruHalo-Fast102][ciru-fast102]** (`IQ4_NL` H32 + exact `Q8_0` PLE) | 42.84 GB / 68 GB | **93.83 tok/s** | **207.2 tok/s** | 2,451.6 tok/s | 89.50% · 0.0603 KL |
| **[CiruHaloUltra][ciru-ultra]** (`Q8_0` + BF16 hyperconnections) | 59.40 GB / 84 GB | **64.52 tok/s** | **132.4 tok/s** | **2,573.1 tok/s** | **94.46%** · **0.0169 KL** (-79%) |
| Stock Loom default (`Q4_K_M`, same EVO-X2) | 36.01 GB / 83 GB | 84.87 tok/s | 194.6 tok/s | 2,574.4 tok/s | 88.06% · 0.0804 KL |

In the same report, `CiruHaloUltra` retrieved an exact code at 31,994 prompt tokens in **13.09 s** TTFT (`12.39 s` on stock Loom), identified a test image, and passed a tool-calling check. These builds require the `hrx-loom` runtime rather than stock `llama.cpp` or Ollama and have not yet been independently reproduced on our Beelink.

**How does that compare to a discrete 32 GB RTX 5090?** In a companion December 6 benchmark, **Ciru.ai (`@ciruai`)** ran a custom Blackwell Edition on one RTX 5090 (SGLang, MTP-3) at **563.9 tok/s** decode and **20,254 tok/s** prefill at 69K tokens (3.32× faster decode than stock RadixArk NVFP4 without MTP), hitting an exact retrieval needle at **990,555** tokens in **76.23 s** (**368.4 tok/s** decode). [Ciru.ai Blackwell report][ciru-5090] That sets a clear buyer boundary: a discrete 32 GB 5090 delivers roughly 6–9× the decode speed of a Strix Halo mini-PC, while a 128 GB Strix Halo keeps 49–60 GB `Q8_0` weights plus long context in one quiet, low-power box.

#### Ciru MASTERCLASS

**Ciru MASTERCLASS v6.0** ([`ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS`](https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/tree/dc001c12c613709035cf9ea5185a0a2a48781c21)) is a Qwen4-35B-A3B release by Ciru.ai (`@ciruai`), published on Hugging Face on December 9, 2026 and tuned for Strix Halo. Ciru packages the model for HRX/Loom and gives setup instructions for Loom 0.3.0 on Linux ([`hrx-loom` 0.3.0](https://pypi.org/project/hrx-loom/0.3.0/)). The release includes both DFlash2 and MTP draft models. The maker's claims come first. Our own measurements on the Beelink, from December 11, follow under "Measured on our Beelink".

What the maker reports ([model card](https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/blob/dc001c12c613709035cf9ea5185a0a2a48781c21/README.md) · [`v60-dflash2-sozo.json`](https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/blob/dc001c12c613709035cf9ea5185a0a2a48781c21/benchmarks/v60-dflash2-sozo.json)):

- On a 128 GB Ryzen AI Max+ 395 with Loom 0.3.0, one request at a time, temperature 0, thinking off and 256 output tokens per prompt: 185.16 tok/s with the DFlash2 preset (`vision-dflash-1m-c8`), 148.36 with the MTP-3 preset and 79.78 without drafting (`vision-ar`), pooled over six prompts and counting the tokens after the first one. Per prompt, the DFlash2 figure ranged from 131.66 tok/s (prose) to 290.15 (a code refactor).
- The card calls the release "100% 0-ULP lossless" and says every v6.0 output in that six-prompt test matched decoding without drafting and the MTP-3 preset bit for bit (6/6).

What the maker's own files show about that claim:

- For each of the six 256-token outputs, the v6.0 file reports two matches: one against decoding without drafting and one against MTP-3. It does not include the output text, token IDs or hashes, so others cannot check the matches from it.
- An earlier benchmark file in the same repository, [`mtp-1207-sozo.json`](https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/blob/dc001c12c613709035cf9ea5185a0a2a48781c21/benchmarks/mtp-1207-sozo.json), reports exact matches with decoding without drafting at MTP draft depth 3 (4 of 4 prompts) and no match at depths 4 and 5 (0 of 4 each). Ciru credits a change in calculation order for the v6.0 DFlash2 matches. The v6.0 file gives no separate results for MTP at depths 4 and 5.
- The model card and benchmark file describe the six tasks but omit the prompt text needed to repeat them word for word.

These figures come from a different runtime, quantization and prompt set than our `llama.cpp` tables, so they are not a like-for-like comparison with our numbers.

**Measured on our Beelink (December 11).** We ran MASTERCLASS v6.0 (revision `c73767c2`) with Loom 0.3.0 on the same 128 GB Beelink GTR9 Pro as the rest of this guide, on December 11, 2026 between 00:30 and 03:25 CET. Because this machine is shared, we capped Loom's memory pool at 24 GB instead of the 110 GB in the maker's README (26 GB for one MTP run, 42 GB for one run with the maker's eight-row preset). The comparison is our published `llama.cpp` recipe on the same machine: build `b13023` on Vulkan, ggml-org `Q4_K_M` with MTP draft depth 2. Ciru's package uses a different quantization and a different runtime, so this compares two complete setups, not two engines on the same file.

*Reading a fresh prompt.* The same English text at three lengths, nothing cached, one request at a time. Speed is prompt tokens divided by the time to the first output token; each cell is the median of three requests.

| Setup | 2,049 tokens | 8,192 tokens | 32,768 tokens | Wait at 32,768 |
|---|---:|---:|---:|---:|
| Ciru, DFlash2 preset | 3,418.4 tok/s | 3,561.4 | 3,594.8 | 9.1 s |
| Ciru, MTP-3 preset | 3,275.3 | 3,408.9 | 3,470.2 | 9.4 s |
| `llama.cpp` recipe, MTP depth 2 | 1,141.7 | 1,176.8 | 999.7 | 32.8 s |
| `llama.cpp`, no draft | 1,231.6 | 1,279.6 | 1,081.4 | 30.3 s |

At 32,768 tokens Ciru started answering 3.6 times sooner than our recipe. The maker's own DFlash2 sweep lists 3,898.7 tok/s at 32,766 input tokens after a cooldown and a median of 3,634.0 over three warm rounds, with his text and his eight-row preset. With that preset and a 42 GB pool we measured 3,683.2.

*Writing.* Five prompts of our own in the maker's categories (his prompts are not published), 256 output tokens, temperature 0, thinking off, one request at a time. Decode tok/s after the first token, median of three runs.

| Prompt | Ciru, no draft | Ciru, MTP-3 | Ciru, DFlash2 | `llama.cpp`, MTP depth 2 | `llama.cpp`, MTP depth 4 | Maker, DFlash2 (his prompts) |
|---|---:|---:|---:|---:|---:|---:|
| Code (Dijkstra) | 77.82 | 143.80 | 165.77 | 76.09 | 78.02 | 172.19 |
| Math (ridge derivation) | 77.63 | 170.06 | 226.42 | 85.94 | 98.36 | 215.51 |
| JSON (cluster spec) | 77.84 | 162.64 | 172.47 | 83.68 | 90.55 | 178.47 |
| Prose (technical essay) | 77.86 | 111.07 | 99.98 | 61.73 | 56.29 | 131.66 |
| Refactor (rate limiter) | 77.53 | 140.14 | 142.56 | 77.25 | 82.03 | 290.15 |
| Pooled | 77.73 | 142.31 | 150.33 | 75.87 | 78.12 | 185.16 (six prompts) |

DFlash2 wrote about twice as fast as our recipe on these prompts and stayed below the maker's pooled figure. Code, math and JSON came close to his numbers; prose and the refactor did not. The refactor figure depends heavily on the prompt: in a separate run with a larger prefill capacity, DFlash2 reached 143.09 tok/s on our refactor prompt and 305.91 tok/s when asked for one narrow edit and the rest verbatim.

With the model card's default sampling (temperature 1.0, top-p 0.95, top-k 20) and our fixed seed 2417 over eight prompts, DFlash2 wrote 135.93 tok/s, Ciru without drafting 77.24, and our recipe 69.95 (69.47 at draft depth 4). The maker reports 170.78 on his prompts.

*Is the output the same as without drafting?* With one request at a time, yes in every case we checked. At temperature 0 the visible text matched Ciru without drafting in 15 of 15 runs for MTP-3 and 15 of 15 for DFlash2; at temperature 1.0 with the same seed, DFlash2 matched in 24 of 24. Our streams returned visible text without token IDs, so we compared the text, not the tokens. With four requests at once, the DFlash2 text differed from the same prompt run alone on the same server in 12 of 12 cases; we did not run four requests at once without drafting.

*Four requests at once.* 201.56 tok/s in total with four rows (the maker lists 201.68), or 50 to 63 tok/s per stream. With the maker's eight-row preset we measured 197.99.

*Quality and a coding agent.* On our 40 short graded tasks, DFlash2 passed 25 of 40 with thinking off, with every answer identical across two fresh server starts. Arithmetic scored 0 of 8, mostly on our number-only output format. OpenCode 2.4.5 completed a two-file JavaScript repair in 3 of 3 runs, and tool calls worked.

*Does it loop in an agent?* On December 10 the maker changed the chat template so that thinking is on unless a client turns it off, "to prevent non-thinking agent loops" ([commit `dc001c12`](https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/commit/dc001c12c613709035cf9ea5185a0a2a48781c21)). We ran a longer OpenCode task (eight regressions in eight files, nine tests, 24 to 28 agent steps per run) three times in each of four settings: old and new template, thinking setting left out or explicitly off.

| Template | Thinking setting in the request | Runs passing 9 of 9 tests | Median run time |
|---|---|---:|---:|
| Before the change (`c73767c2`) | left out | 3 of 3 | 24.6 s |
| Before the change | off | 3 of 3 | 25.1 s |
| After the change (`dc001c12`) | left out, so thinking is on | 3 of 3 | 53.6 s |
| After the change | off | 3 of 3 | 25.9 s |

No run looped, with either template. So we could not reproduce the loop, and we cannot say whether the change prevents it. Our requests set temperature 0, which leaves out one part of the condition the commit describes. With the new default the same task took about twice as long, and the 40 tasks scored 27 of 40 instead of 25, taking 3.5 and 3.7 times as long as the old default in our two repeats. In a separate 16-turn session that grew to 61,440 input tokens, all 16 short answers were correct.

One thing to know if you use OpenCode: it sends background requests to summarize the conversation, and Loom answered 29 of 30 of those with HTTP 409, reporting that the session already had an active or queued request. The runs still finished.

*What it costs.* The package is 42.9 GB; our `llama.cpp` recipe uses 34.9 GB of model files (32.9 GB of ggml-org `Q4_K_M` weights plus the 2.0 GB MTP draft). Loom 0.3.0 was released on November 21, 2026, and the MASTERCLASS package got two releases (v5.7 and v6.0) and a chat template fix on December 9 and 10. The recipes earlier in this guide are unchanged.

*What we did not test.* The maker's own prompts (not published), 32 requests at once, thinking-on decode throughput, fresh prompts longer than 32,768 tokens, conversations longer than 61,440 tokens, image input, and agent sessions that run for hours. During our 32K prompt reading the median GPU clock was 2,373 MHz with a power limit active; the maker lists 2,871 MHz for his full 32K request, without saying in which phase it was measured. How much of the remaining gap that explains is unproven.

Raw runs, commands with neutralized paths, prompts and outputs: [`data/raw/2026-12-11/qwen4-ciru-masterclass/`](data/raw/2026-12-11/qwen4-ciru-masterclass/README.md). Credit to Ciru.ai for the package, RadixArk for the DFlash2 drafter and AMD's HRX/Loom team for the runtime.

#### What Qwen4 can actually build unattended — Box Wrench (`@boxwrenchx`)

To see what Qwen4-35B-A3B can build end to end when left completely alone inside an agent harness, **Box Wrench (`@boxwrenchx`)** published **76 unattended runs** on two AMD Radeon AI PRO R9700 GPUs (`Radiance 2.6`, tensor-parallel 2, `int8` + DFlash2, `~230 tok/s` single session, high reasoning), graded by hidden automated checkers the model never sees. [Box Wrench live showcase][wrench] · [Repository & evidence][wrenchrepo] · [CC BY 4.0][wrenchlicense]

- **10 of 13 graded builds hit full marks**, including live browser-playable simulations, games and parametric CAD mechanisms: **Planetary gearbox (35/35)**, **12:1 gearbox (30/30)**, **Solar-system orrery (21/21)**, **Crystal Pass tower defense (16/16)**, **Frostslide puzzle game (14/14)**, **Inline-4 engine (12/12)**, **Theo Jansen walking leg (11/11)**, **WTF Index data story (47/47)**, and the **8-World Voxel Art Benchmark** (all 8 worlds loaded with zero console errors in 1 h 41 m total) plus the original [interactive voxel pagoda][wrenchdemo].
- **Honest failure notes included:** their Geneva drive failed twice when a single reply spent the entire **32,768-token** output cap on thinking before emitting any tool call—mirroring our own finding that thinking mode needs a generous output cap and guardrails. On a separate **128 GB Strix Halo** system with human assistance, **6 of 8** tasks produced the requested files (the Unity scene and printable OpenSCAD model were missing). [Assisted Strix Halo tasks][wrenchtasks]

#### 40 real coding tasks on two Corsair boxes — Fail-Safe (Gufo 0.40.0, ROCm/HIP)

**Fail-Safe**, who also contributed the guide's Corsair reproduction, power and thermal work, ran a 40-task coding eval on Qwen4 and posted it in [issue #35][fs35]. The setup was two Corsair AI Workstation 300 systems (Ryzen AI MAX+ 395, Radeon 8060S, 128 GB) running **Gufo 0.40.0** on ROCm/HIP. The model file was the **same Unsloth `UD-Q4_K_XL` file as our Beelink row** (revision `85a51187`, matching SHA-256). It is community evidence. We have not reproduced it, and it stays separate from our own measurements, as the author asked.

| What was measured (Fail-Safe, December 7–8, 2026) | Result |
| --- | ---: |
| Coding tasks passed, graded by hidden tests (multi-file, long-context, 30–60-turn agent sessions; Python, Rust, Go, TypeScript, JavaScript, Bash) | **29 / 40** (easy 4/4, medium 9/9, hard 16/27) |
| Decode speed per request during the agent sessions (MTP on, 67.7% draft acceptance, 93.6% prompt-cache hit) | **89.2 tok/s** median (original run; 89.0 in the revised 29/40 run) |
| Fresh long documents (38,747–96,355 tokens) | **14.2–37.3 s** to first token, about 2,560–2,690 tok/s prefill |
| Whole-system wall power, 2 serving boxes, per generated token | **2.03 J** (upper bound; other clients shared the cluster) · **1.74 J** in a clean re-run |
| `gufo bench` on one box, MTP off (`pp512` / `tg128`) | **2,504.98 / 57.20 tok/s** · with MTP: 2,387.13 / 79.95 |

What to keep in mind:

- **Not like-for-like with our table.** Different machine, OS (Fedora 45, kernel 7.3.4), engine and backend, and the GPU clock was capped at 2400 MHz. In the author's words: "The ~89 tok/s should **not** be read as faster than the guide's 51.8 tg128." The `pp512` gap (2,505 vs our 854.9) uses the same file, but build, batch and machine differ.
- **One sample per task** (the author estimates about ±7 points). The harness was fixed mid-run and two tasks were re-run. The task prompts and hidden tests are private, so others cannot rerun the same set.
- **Production cluster.** In the main segment, 14.4% of requests came from other clients, so the 2.03 J/token figure is an upper bound.
- **Failures are published.** One of the 11 failures came from a single reply spending the whole 16,384-token output cap on thinking without writing a fix. Budget your output cap with thinking on.

Gufo 0.41.0 (December 8) has since added a DFlash2 drafter and fixed an MTP bug near 125,000-token prompts. These numbers are from 0.40.0. [Issue #35 with raw rows][fs35] · [Gufo releases][gufo-rel]

[Qwen4 on Strix Halo | Cross-checks for Fail-Safe](QWEN4_CROSS_CHECKS.md)

#### Other community and vendor data points

| Source | What was actually measured |
| --- | --- |
| GMKtec EVO-X2 owner, 128 GB | A matched Vulkan Q8_0 comparison without MTP at 8K reported 46.3 decode t/s for Qwen3.6 and 41.6 for Qwen4 with its table in RAM. The tester reused source text. There was no paired task score. [Owner results][evo128] |
| Sypherin, 128 GB Strix Halo | With the earlier ggml-org Q4 and Vulkan `59b7165`, short generation went from 53.2 to 62.0 t/s with MTP. Long prose went from 45.5 to 43.4 t/s. [Published settings and server results][sypherin] |
| Radeon Arena, Radeon 8060S | The ROCm 7.2.1 stack reported 35.2 API output t/s with one request and about 129 t/s total with 32 simultaneous requests, Unsloth UD-Q4_K_M, 512 input and 128 output tokens, MTP off. The single-request rate includes time to first token. [Method and results][radeon] |
| AMD, Ryzen AI MAX+ PRO 395 | AMD reports 92 t/s on Linux with HRX-Loom 0.3.0, Q4_K_M, three draft tokens and three repeats of one question. [AMD measurement SHO-81][amdqwen] |
| AkitaOnRails, Radeon 8060S | One multi-step coding task scored 100/100 using Qwen4 UD-IQ4_NL, ROCm and MTP in about 38 minutes. Inkling 2 Mini reached the same score on a different stack in about 6 minutes. [Task write-up][akita] · [Qwen4 task output][akitaresult] |

**At 64K and 128K, which backend and how long is the wait?** Start with Vulkan for this guide. In one community Q5_K test with 64K of filled context on a Radeon 8060S, decode was 40.5 tokens/s on Vulkan and 30.3 on ROCm. The author gave neither an exact build nor a file hash. [Community Vulkan/ROCm comparison][q5backend] On our Beelink with the pinned ggml-org Q4 (`b13023` Vulkan, `f16` cache), time to first visible text was **101.1 s** at 64K (`b256/ub128`, `balanced`, 101–104 s in the second set; 64K depth benchmark `b2048`: 667 tok/s prompt, 41.0 tok/s decode) and **151.87 s** at **128K** (`b2048/ub2048`, `balanced`, 863.1 tok/s prompt, 33.5 tok/s decode, 25.55 GiB peak GTT)—see [How long does a fresh document take?](#how-long-does-a-fresh-document-take).

**Does the text check need an NPU?** It uses the Radeon iGPU. The roughly 4,000 tokens/s headline from the Gufo fork measures prompt processing with NPU assistance. Decode measures how quickly answer tokens appear. [4K tokens/s report][npupost] · [Gufo fork measurements and setup][gufork]

Keep backend comparisons tied to the same model, build, batch size, cache types, context depth and MTP mode. Report single-request latency, aggregate throughput and direct `llama-bench` separately. The basic route uses one model and one slot. A second loaded model and concurrent requests each use more shared memory and need their own latency and memory test. The published vLLM recipe targets other GPUs, and Radeon Arena documented a kernel-image failure on its tested 8060S ROCm image. There is no validated vLLM or SGLang 8060S route for this configuration here. [Launch integration recipes][hfqwen] · [Radeon Arena engine notes][radeon] · [Reproducibility rules](REPRODUCIBILITY.md)

## Troubleshooting

**Still stuck after the table below?** In a paid [Live Setup](https://strixhaloguide.com/services/?from=fixes#live-setup) session we start at the step that failed and debug it with you, live on your own PC. For 128 GB with Ubuntu 24.04.

<small>Paid help never changes what we measure or publish.</small>

| Symptom | Check and next action |
| --- | --- |
| **`FAIL reason=gpu-device` on a machine that works?** | An earlier copy of this guide had a bug in the check, fixed on December 7. It was our bug, not your machine. Update the guide (`git pull`) and run the check again with a new report name, for example `--json qwen4-self-test-2.json`. The check never overwrites an earlier report. |
| Download cut off or a shard is missing | Re-run `--prepare`. Keep all three parts together at the pinned revision. If a complete file fails SHA-256 verification, move the filename named in the error aside and retry. |
| `unknown pre-tokenizer type: 'qwen4'` or unsupported architecture | Check the actual runtime build and exact GGUF. Older runtimes can predate `qwen4exp`. Use the pinned Vulkan release for the text check, update LM Studio's inference runtime, or use an Ollama daemon that supports Qwen4. [Upstream Qwen4 support][llqwen] · [Ollama release][ollrelease] |
| Ollama says model missing or uses an unexpected blob | Read `/api/version` on the correct port, check `ollama list`, and pull `qwen4:35b-a3b` on that local daemon if absent. Expect manifest `2590105c1e3f` in the tag listing and text blob `daea797ee6a0` in the Modelfile. Its bundled files differ from the split ggml-org release. [Model tag][olltag] |
| CPU, a partial layer count, or no verified Radeon 8060S | Check `vulkaninfo --summary` and `llama-server --list-devices`. Confirm actual device selection in the start log. If the output gives only a generic family name, treat the model as unverified. For Ollama, check the live runner backend as well as `ollama ps`. Use the AMD Vulkan runtime and check OS-visible RAM and driver limits. |
| `FAIL` with `reason=extraction` | In the local JSON report, read `checks.extraction.response` and `checks.extraction.finish`. The reply must stop normally and contain one valid JSON object with exactly the date, integer crate count and `null` for the missing carrier. If it uses a `json` code block, check that both fences are on their own lines and start with at most three spaces. Keep the report for the failed attempt. |
| `FAIL` with `reason=report` | Choose a new filename in an existing writable directory, for example `--json qwen4-self-test-2.json`. |
| Load stalls, device loss, swap growth or out-of-memory | Stop the attempt. Free memory and reduce the problem to 2K, one slot and text only. Check GTT, the log and SSD activity. Lazy mmap can lower initial pressure, while the runtime's fit estimate may miss resident table pages. Repeat only with stable memory and a working device. [8060S fitter report][llfit] |
| HTTP 500 after setting thinking off, blank text or capped output | Check the exact endpoint and setting above. Use one consistent thinking setting. Examine `content`, reasoning, tool-call fields and the finish reason. For the short check use thinking off. For actual reasoning tasks allow enough output budget to reach visible text. [Thinking issue][llthinkbug] |
| Repetition, mixed languages or invented details | Reset repeat penalty to 1.0. If language mixing continues, compare a lower presence penalty with the same prompt and other settings. Grade Q4 and a higher precision on the same document, including a missing fact. Qwen flags high presence penalty as a possible cause of mixing. [Qwen sampling notes][qwen] |
| A later turn gets slow | Check evaluated and cached prompt tokens, truncation and whether a slot is busy. Compare a new session with a repeated prefix. If latency climbs after adding MTP, try it off at the same context and compare time to correct completion. |
| Image ignored or rejected | Check the matching projector and API field. Verify it by asking for one known label on a small image, then check the log for actual image processing and its context cost. [llama.cpp multimodal API][llvision] |
| Agent loops or prints raw tool markup | Check the template and runtime, use the client in a scratch directory with a small turn limit, and inspect structured calls including their IDs and arguments. Confirm the client sends the tool result back. Test empty strings and normal completion. [Named-choice fix][lltool] · [Empty-argument issue][llempty] |

If you compare results across Beelink, Framework, GMKtec, HP, Corsair or Minisforum, include the exact machine, physical RAM, BIOS allocation, OS/kernel, driver, runtime build, model hash or manifest, configured and used context, MTP mode, answer check and timing. For Windows, include the LM Studio app and inference runtime separately. Keep raw logs local until you have removed private paths and unrelated metadata. For power, label wall measurements and GPU telemetry separately. The [system matrix](SYSTEM_EVIDENCE_MATRIX.md) and [contribution guide](CONTRIBUTING.md) show how to report a scoped result. For a cross-platform reference, the 64 GB EVO-X2 owner also tested an M1 Max on their own task and software stack. [Owner comparison][evo64]

[qwen]: https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/849378c8db0d4537b7c6731738147378729d8920/README.md
[ggfiles]: https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/06c1bf24df22f0045948928730f4ac8169a81f30
[ggmodel]: https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/blob/06c1bf24df22f0045948928730f4ac8169a81f30/README.md
[unsfiles]: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c
[unsdocs]: https://unsloth.ai/docs/models/qwen4
[b12992]: https://github.com/ggml-org/llama.cpp/releases/tag/b12992
[b13000]: https://github.com/ggml-org/llama.cpp/releases/tag/b13000
[b13023]: https://github.com/ggml-org/llama.cpp/releases/tag/b13023
[llserver]: https://github.com/ggml-org/llama.cpp/blob/b12992/tools/server/README.md
[llargs]: https://github.com/ggml-org/llama.cpp/blob/b13000/common/arg.cpp
[llqwen]: https://github.com/ggml-org/llama.cpp/pull/33626
[llcache]: https://github.com/ggml-org/llama.cpp/blob/b13000/src/llama-memory-hybrid-idx.cpp
[llstate]: https://github.com/ggml-org/llama.cpp/blob/b13000/src/llama-memory-recurrent.cpp
[llfit]: https://github.com/ggml-org/llama.cpp/issues/33662
[llthinking]: https://github.com/ggml-org/llama.cpp/blob/b13000/tools/server/server-common.cpp
[llthinkbug]: https://github.com/ggml-org/llama.cpp/issues/33743
[llvision]: https://github.com/ggml-org/llama.cpp/blob/b13000/docs/multimodal.md
[lltool]: https://github.com/ggml-org/llama.cpp/pull/33701
[llempty]: https://github.com/ggml-org/llama.cpp/issues/33752
[hfqwen]: https://huggingface.co/blog/qwen4
[olltag]: https://ollama.com/library/qwen4:35b-a3b
[ollmanifest]: https://registry.ollama.ai/v2/library/qwen4/manifests/35b-a3b
[ollrelease]: https://github.com/ollama/ollama/releases/tag/v0.40.21
[olloffline]: https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features
[ollthinking]: https://github.com/ollama/ollama/blob/v0.40.21/openai/openai.go
[ollgpu]: https://github.com/ollama/ollama/blob/v0.40.21/docs/gpu.mdx#vulkan-gpu-support
[ollvision]: https://github.com/ollama/ollama/blob/v0.40.21/docs/capabilities/vision.mdx
[olltools]: https://github.com/ollama/ollama/blob/v0.40.21/docs/capabilities/tool-calling.mdx
[lm]: https://lmstudio.ai/models/qwen/qwen4-35b-a3b
[lmload]: https://lmstudio.ai/docs/app/advanced/per-model
[opencode]: https://opencode.ai/docs/providers/
[winquestion]: https://www.reddit.com/r/LocalLLM/comments/1ycoe1t/anyone_running_qwen435ba3b_on_a_strix_halo/
[gufowin]: https://github.com/jaacMusic/gufo-win/releases/tag/v0.8.0
[evo64]: https://lilting.ch/en/articles/qwen4-35b-a3b-evo-x2-m1max-test
[evo128]: https://www.reddit.com/r/Qwen_AI/comments/1ycyijp/compare_qwen3635b_versus_qwen435b_on_strix_halo/
[million]: https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/68
[sypherin]: https://github.com/sypherin/strix-halo-setup/blob/28fdac676a090abb067fb02de2ae936c08123994/README.md#qwen4-35b-a3b-on-llamacpp-vulkan
[radeon]: https://radeon-arena.com/blog/model-qwen4-35b-a3b/
[q5backend]: https://www.reddit.com/r/LocalLLaMA/comments/1ycj1sr/qwen4_35ba3b_q5_k_a_rocm_vs_vulkan_comparison_on/
[gufork]: https://github.com/mikealanni/gufo/blob/759fd63f73b17b33c933f92e198ab0827540e176/docs/models/qwen4-35b-a3b/README.md
[npupost]: https://www.reddit.com/r/StrixHalo/comments/1yd4gpb/qwen4_35b_4k_what_did_you_say_4k/
[amdmemory]: https://rocm.docs.amd.com/en/docs-7.2.0/how-to/system-optimization/strixhalo.html
[amdqwen]: https://www.amd.com/en/blogs/2026/run-qwen4-35b-a3b-on-amd-ryzen-ai-max-agentic-and-pcs-radeon-gpus.html
[framework]: https://knowledgebase.frame.work/changing-memory-allocation-amd-ryzen-ai-max-300-series-By1LG5Yrll
[akita]: https://akitaonrails.com/en/2026/12/04/llm-open-source-benchmark-qwen-4-35b-the-new-champion/
[akitaresult]: https://github.com/akitaonrails/llm-opensource-benchmark/blob/218c41735f8dd6080ad175d4c9a458b4f541accc/results/strix/qwen4-35b-a3b-iq4_nl-quality/report.json
[wrench]: https://boxwrench.github.io/qwen4-35b-a3b-wrench/
[wrenchrepo]: https://github.com/boxwrench/qwen4-35b-a3b-wrench
[wrenchdemo]: https://boxwrench.github.io/qwen4-35b-a3b-wrench/assets/live/qwen4-voxel-high/index.html
[wrenchtasks]: https://boxwrench.github.io/qwen4-35b-a3b-wrench/assets/reference/strix-halo-tasks/RESULTS.md
[wrenchlicense]: https://creativecommons.org/licenses/by/4.0/
[ciru-strix]: https://llm.ciru.ai/research/qwen4-35b-ciru-ultra/
[ciru-5090]: https://llm.ciru.ai/research/qwen4-35b-blackwell/
[ciru-fast102]: https://huggingface.co/ciruai/Qwen4-35B-A3B-CiruHalo-Fast102
[ciru-ultra]: https://huggingface.co/ciruai/Qwen4-35B-A3B-CiruHaloUltra
[fs35]: https://github.com/hogeheer499-commits/strix-halo-guide/issues/35
[gufo-rel]: https://github.com/gufo-org/gufo/releases

[evidence]: data/raw/2026-12-05/qwen4-first-check/README.md
[evidence-1206]: data/raw/2026-12-06/qwen4-knoppenkaart/README.md
[evidence-selftest]: data/raw/2026-12-05/qwen4-first-check/selftest-part1.json
[evidence-power]: data/raw/2026-12-05/qwen4-first-check/power-profile.csv
[evidence-bench]: data/raw/2026-12-05/qwen4-first-check/ggml-balanced-bench.jsonl
[evidence-bench-old]: data/raw/2026-12-05/qwen4-first-check/ggml-earlier-bench.jsonl
[evidence-blob]: data/raw/2026-12-05/qwen4-first-check/ollama-weights-bench.jsonl
[evidence-4k]: data/raw/2026-12-05/qwen4-first-check/context-4k.jsonl
[evidence-16k]: data/raw/2026-12-05/qwen4-first-check/context-16k.jsonl
[evidence-32k]: data/raw/2026-12-05/qwen4-first-check/context-32k-single.jsonl
[evidence-context-inputs]: data/raw/2026-12-05/qwen4-first-check/README.md#replay-the-context-inputs
[evidence-memory]: data/raw/2026-12-05/qwen4-first-check/README.md#memory-and-power
[evidence-q4-tasks]: data/raw/2026-12-05/qwen4-first-check/tasks-qwen4.jsonl
[evidence-q36-tasks]: data/raw/2026-12-05/qwen4-first-check/tasks-qwen36.jsonl
[evidence-fixtures]: data/raw/2026-12-05/qwen4-first-check/README.md#english-task-fixtures
[evidence-part1-tasks]: data/raw/2026-12-05/qwen4-first-check/README.md#earlier-file-comparison
[evidence-vision]: data/raw/2026-12-05/qwen4-first-check/vision-part1.jsonl

[evidence-1206-runner]: data/raw/2026-12-06/qwen4-knoppenkaart/selftest-llamacpp-pass.json
[evidence-1207-check]: data/raw/2026-12-07/qwen4-radeon-check.txt
