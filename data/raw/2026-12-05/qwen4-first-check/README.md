# Qwen4 first Beelink measurements

**Shared workstation, exploratory · December 5, 2026.** The measurements use one 128 GB Beelink GTR9 Pro with a Ryzen AI MAX+ 395, Radeon 8060S, Ubuntu 24.04.5, Vulkan/RADV (Mesa 26.3.1) and llama.cpp b12992-a274a3948. See the [guide measurements](../../../../QWEN4_STRIX_HALO.md#measured-on-our-beelink) and [runtime settings](runtime.json), which preserve model hashes, runtime arguments and the GPU layer counts. Model paths are reduced to filenames and the server address and port are placeholders. Private host, account and process details are omitted.

## Direct llama-bench

The original JSONL numerical fields and per-sample times in nanoseconds are preserved. For each of five samples, divide the number of test tokens by its runtime in seconds. Report the mean and sample standard deviation of those five rates separately for pp512 and tg128. The model-size fields record the runtime-reported bytes. The release files on disk can differ slightly.

| Capture | Observed power | Raw benchmark |
| --- | --- | --- |
| Part 2, Qwen4 ggml-org split Q4_K_M at revision 06c1bf24 | balanced during workload | [Sample data](ggml-balanced-bench.jsonl) |
| Part 1, same ggml-org files | balanced before, power-saver after | [Sample data](ggml-earlier-bench.jsonl) |
| Part 1, Ollama Q4_K_M weight file from the manifest in the runtime settings | power-saver before and after | [Sample data](ollama-weights-bench.jsonl) |

The Ollama weight file was run through the same direct llama-bench executable. Native Ollama remains unmeasured. There was no closing reference run. File and power conditions limit comparisons between the rows.

## Native completion timing

The [4K](context-4k.jsonl) and [16K](context-16k.jsonl) captures contain three fresh speed samples per depth, with synthetic token inputs, a single slot, zero cached prompt tokens and 128 forced output tokens. The native `/completion` requests streamed the response. The client timed the first nonempty text since starting the request. The input and decode rates are reported by the server, which uses 127 timed decode intervals for a 128-token sample. The 4K and 16K rows are medians. Speed-only generated text is omitted. Lookup records retain their response text, exact-match results and cache counts. The lookup series asked for a fixed code in the fresh prompt and another code in a follow-up that shared its prefix. The additional 4K document series asked for a code and section.

The [32K capture](context-32k-single.jsonl) contains one complete speed request. The next request was interrupted by a host memory guard. The campaign recorded exit 97 for a memory step. The single request supplies no median, exact-lookup result or memory requirement at 32K.

### Replay the context inputs

The [context fixture](fixtures/context_inputs.py) uses the [synthetic Brindle Harbor document](fixtures/brindle_harbor.md) to build the exact prompts. Start the pinned Vulkan server with one slot and the arguments under `context-4k` or `context-16k` in [runtime.json](runtime.json), using its local address and port. Pass `context_requests` a depth of `4096` or `16384` and a function `tokenize(text, add_special=False)` that sends `{"content": text, "add_special": add_special, "parse_special": false}` to `/tokenize` and returns the `tokens` array.

Send each yielded payload to `/completion` in order on the same slot. The fixture supplies the repeat seeds, output caps, cache flags and expected lookup answers. For a lookup pass, compare the complete stripped response to the expected text and require `stop_type` to be `eos` or `word`. Record `cache_n` and `prompt_n` from the final timing event and time the first visible text at the client. The fixture builds requests without starting a server.

## English task fixtures

Compare the [Qwen4](tasks-qwen4.jsonl) and [Qwen3.6](tasks-qwen36.jsonl) request results. Each model saw the same four synthetic English prompts, with seeds 2417–2419, thinking and MTP off, and no prompt cache reuse. Each used its own chat template in a 16K slot. Both used temperature 0.7, top-p 0.80, top-k 20, min-p 0, presence penalty 1.5 and repeat penalty 1.0. Output limits per turn were 512 tokens for the document, 1,536 for the patch, 192 for the tool and 256 for the short answer.

- The [synthetic document](fixtures/brindle_harbor.md) and [answer key](fixtures/document_questions.json) cover four cited facts and one absent fact. The corrected [grader](fixtures/graders.py) accepts the optional “Locker” prefix on the locker answer and accepts JSON code fences for this task.
- The [code request](fixtures/code_request.txt), [starter code](fixtures/code_project/windows.py), [public tests](fixtures/code_project/test_windows.py) and [hidden tests](fixtures/hidden_tests.py) describe the small Python patch. The corrected grader recounts the submitted patch hunks and runs six public and six hidden tests on a temporary copy. Temporary prefixes in failure traces are redacted.
- The tool schema, expected arguments and seed-dependent tickets are in the [grader](fixtures/graders.py). Passing requires the correct tool call and the exact final reply after the tool result. The arithmetic prompt and its exact expected reply are also in the grader.

### Earlier file comparison

The [Part 1 task answers](tasks-part1-regraded.jsonl) contain the 27 document, Python patch and tool attempts made on three Qwen4 files. The runs used llama-server b12992 with thinking and MTP off, the same prompts and seeds, and the same sampling settings and request limits documented above. Each row keeps the visible answers, stop reasons, tool names and arguments, and the result of applying the same corrected grader. Local paths, per-call IDs and patch failure traces are omitted. See the [power observations](power-profile.csv) for the run endpoints.

The ggml-org split files and Ollama text blob match the hashes in [runtime.json](runtime.json). The Unsloth `UD-Q4_K_XL` weights are from revision `85a51187`. The two shard SHA-256 values, in order, are `c70ce391c1a6bb464837e52c5c5648292cb48b7ab38fb01b2238ed0676b97cb8` and `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`.

## Memory and power

[Guard memory records](memory-peaks.json) preserve the last GTT reading before launch and the guard's extrema for loading and running. Take the lower available-RAM value and each higher peak value across the two phases when both phases exist. Subtract pre-launch GTT from peak host GTT and divide bytes by 2³⁰ for GiB. System RAM and GTT share physical memory. The process-group peak is the value reported for that scope and is insufficient on its own to infer total host memory pressure.

[Power observations](power-profile.csv) retain the original phase and profile for each poll, in run order. Part 1 records endpoints. For Part 2 use the polls labelled `during-workload` when describing the measured requests or benchmark. Preparation for both 4K and 16K included power-saver samples.

## Earlier functional checks

The [2K self-test](selftest-part1.json) preserves the initial checker’s `FAIL`, its original prompt and the returned text. The run offloaded 41/41 GPU layers and returned the correct known code. The extraction had the right values inside a Markdown code fence. Offline tests of the updated checker accept that response. This run has one timing response, which reached the 128-token cap, and ended before warm sampling. The self-test’s 49.38 tokens/s uses 128 generated tokens divided by 2.591919 s. The server’s 49.00 tokens/s uses 127 timed intervals. The [power observations](power-profile.csv) record power-saver before the run and balanced afterwards.

The [image capture](vision-part1.jsonl) records three wrong readings of [the same synthetic image](../../2026-07-16/nemotron-omni-nvfp4-multimodal/vision-test.png). The [runtime settings](runtime.json) retain the Q8 projector filename, Vulkan backend and image batch sizes from the log.
