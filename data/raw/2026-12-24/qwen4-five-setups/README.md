# Qwen4-35B-A3B in five setups, December 24, 2026

These runs support [How long does Qwen4 take to answer on Strix Halo?](../../../../QWEN4_FIVE_SETUPS.md).

| File | Contents |
| --- | --- |
| [`requests.csv`](requests.csv) | One row per request (3,473 rows): setup, start, test, token counts, time to first text, total time, output speed, whether the answer was right, and a hash of the answer text. |
| [`answers.jsonl`](answers.jsonl) | The full answer text for the documents, long answers and checkable questions. |
| [`tasks.json`](tasks.json) | The exact prompts for the documents, long answers and checkable questions. The archive documents and order lists are invented. The short writing prompts for simultaneous requests and the endurance run are not included. |
| [`summary.csv`](summary.csv) | Medians with lowest, highest and count, recomputed from `requests.csv`. |

**How speed is calculated.** All times come from our own client. Output speed is the number of tokens after the first one, divided by the time between the first and last piece of text. Prompt speed is prompt tokens divided by time to first text. For simultaneous requests, the total is all output tokens in the group divided by the time from the first request sent to the last text received.

**How answers are checked.** A document answer counts when the code appears in it. A question counts when the number the answer gives is right, with or without explanation.

## Exact versions

| Setup | Engine | Weights and drafter |
| --- | --- | --- |
| `llama.cpp` | Builds `b13171` and `b13682`, Vulkan | ggml-org `Q4_K_M` with the Q8_0 MTP draft, depth 2 |
| Crucible 0.56.0 | `ghcr.io/jaedync/crucible-strix-halo@sha256:0daed82ef87515b9ccfe7b8a0448f6b3dbe58e00bf4b542f237facf4f7c0f2e7` | `heni86/Qwen4-35B-A3B-exl3-4.0bpw-hq` at `dcb026fade48763e2fa70eb56e6fb477589dee81`, built-in MTP |
| Gufo 0.44.0 | `ghcr.io/gufo-org/toolboxes/gufo-runtime@sha256:c8700c98daa1d75c2b3a719f08ef2a56f827a84e43d633d6c8288b3e6d9ea7d1` | `unsloth/Qwen4-35B-A3B-GGUF` `UD-Q4_K_XL` at `3260a77d6f04ad2a5b227b1915b6a1d148140fad`; `gufo-org/Qwen4-35B-A3B-DFlash2-GGUF` `Q4_K_M` at `66d7eb473e4a26ce6331e7cf78a2551b439e341a` |
| Ollama 0.40.25 | `docker.io/ollama/ollama`, Vulkan | `qwen4:35b-a3b`, manifest `2590105c1e3f`, model blob `daea797ee6a0`, `draft_num_predict 2` |

## Engine settings

```text
llama-server --ctx-size 33792 --parallel 1 --batch-size 2048 --ubatch-size 2048 --flash-attn on --cache-type-k f16 --cache-type-v f16 --spec-type draft-mtp --spec-draft-n-max 2 --reasoning off
crucible     --ctx 33792 --streams 1 --memory-reserve-gib 48
gufo         --speculative dflash2 --context 33792 --sessions 1 --cache-ram-bytes 4294967296 --think off
ollama       OLLAMA_VULKAN=1 OLLAMA_FLASH_ATTENTION=1 OLLAMA_CONTEXT_LENGTH=33792 OLLAMA_NUM_PARALLEL=1
```

For simultaneous requests every engine had 16 slots of 4,096 tokens, and Gufo's prompt cache was off. In the endurance run Crucible used `--memory-reserve-gib 82`.

## What is left out

We kept 13 stopped attempts in a separate directory (9 document, 3 simultaneous and 1 endurance). A second incomplete Crucible endurance run stayed in the results directory. That makes 14 exclusions. Safety limits, startup checks and other work on the shared machine interrupted runs. We used completed replacements only. The final Crucible endurance run used a larger reserve. Host logs and incomplete runs stay private. The Crucible memory figures on the page come from those private resource logs and cannot be recalculated from this folder.
