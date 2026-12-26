# December 25, 2026 on a 128 GB Beelink GTR9 Pro

Three separate experiments on the same shared Ryzen AI Max+ 395 / Radeon 8060S PC in balanced mode. Run `python3 check.py` here to recompute the tables. Run `python3 prompts.py` for the synthetic prompts. The JSON Lines files keep measured values and test outputs. Host paths, process details and absolute clock readings are excluded.

## Eight and nine parallel sequences

[batched.jsonl](batched.jsonl) contains the benchmark output with build, start and pair added. Each Vulkan build ran three times. Within each start the sequence counts were 8, 9, 8, 9 in that order. We used the Qwen3-Coder-30B-A3B-Instruct UD-Q4_K_XL GGUF for both builds.

```sh
llama-batched-bench -m MODEL.gguf -c 65536 -ngl 999 -fa on \
  -ctk q4_0 -ctv q4_0 --load-mode none -npp 512 -ntg 128 \
  -npl 8,9,8,9 --output-format jsonl
```

Take the mean of the six `speed_tg` values at each count. This is the aggregate generation rate. The change is the nine-stream mean divided by the eight-stream mean, minus one. The benchmark also reports prompt processing and total time separately. See [the dated results and limitations](../../../../MOE_CONCURRENCY.md).

## Ollama recipe check

[ollama.jsonl](ollama.jsonl) contains all 90 responses. Three starts for each container version, using the [same recipe](../../../../QWEN4_STRIX_HALO.md#recommended-strix-halo-recipes) on Vulkan, one slot, context 4,096 and two draft tokens. The local model created from `qwen4:35b-a3b` had the same manifest digest on both versions (`8644c538f59b` prefix). After the load check we repeated code, short answer and prose in that order five times. We sent each prompt as a new user message to `/api/chat` with streaming and thinking off, temperature 0, seed 2417 and a 256-token limit. The server's generation rate is eval_count divided by eval_duration in seconds. Wall time includes the rest of the request. Repeat numbers start at zero.

## Five documents at once

[documents.jsonl](documents.jsonl) contains the 90 document responses. Three starts per setup, three groups per start. Each group sent five requests concurrently. Each asked for a file number and a short summary of a different synthetic inspection log. The five prompts ran after a warm-up and a group of short writing tasks. Each document request had a new message history. Model versions and files match the [December 24 rows](../../2026-12-24/qwen4-five-setups/README.md). Gufo used five sessions, DFlash2 and a 4 GiB prompt cache. Ollama used five slots and two draft tokens. Both used 8,192 tokens per slot, streaming, thinking off, temperature 0 and a 300-token output limit.

`wait` and `seconds` measure each request to first and last text. `group_seconds` measures from the earliest request start to the last text across the five, repeated on every row in that group. Count each group once. Our check matches the expected file number and searches the answer for the other four numbers. It cannot certify security or grade the summary. The separate short tasks and follow-ups are excluded from this file and the timing claims.

## Excluded attempts

Only complete starts entered the tables. The local archive includes 12 failed Ollama recipe starts without an answer file and two interrupted five-request runs. Checks stopped work for memory pressure, other activity or startup problems. For the batch comparison, 11 attempt directories contained no measurements. [One more b12321 attempt](excluded-b12321.jsonl) produced two pairs but lacked the completion record. Its writing rates were 227.26 vs 150.57 and 254.31 vs 151.57 tokens/s. We kept these four rows separate and cannot verify why finalization failed. A separate server experiment also had five abandoned attempts. No server trial entered the batch comparison.
