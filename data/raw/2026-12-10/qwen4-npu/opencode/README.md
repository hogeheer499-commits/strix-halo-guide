# OpenCode against the local Qwen4 NPU server — December 10, 2026

**Shared workstation · December 10, 2026, 07:40–07:45 CET.** Same Beelink, boot, model `f60bd1c` and runtime `c7a6d9b` build as [`../c7a6d9b/`](../c7a6d9b/README.md), this time through the runtime's own OpenAI-compatible HTTP server (`src/qwen4_server.py`). This is an observation on one prepared machine, not a tested install route. See [`QWEN4_STRIX_HALO.md`](../../../../../QWEN4_STRIX_HALO.md#answer-quality-and-a-coding-agent).

## The task

The same OpenCode 2.4.5 binary, JavaScript task, three starting files and client container as our GPU runs of December 7 and 9 ([OpenCode with Qwen4](../../../../../QWEN4_STRIX_HALO.md#opencode-with-qwen4)). The prompt was: "Inspect ledger.mjs, report.mjs, and test-ledger.mjs. Run node --test. Fix the expense ledger and report so only positive cents count, empty input has no top category (null), ties are alphabetical, the report lines are sorted, and the unused DEBUG_MARKER is removed. Edit ledger.mjs and report.mjs only. Run node --test again and summarize the result." After each run a separate container ran the four unchanged tests (`node --test test-ledger.mjs`) on the result.

## How the server ran

- [`server-command.txt`](server-command.txt): the exact start command with our folders replaced by placeholders. Empty environment, the maker's 16-thread settings, the four options switched off as in the speed runs plus `HTR_NPU_PF_MOE=0`, empty GPU visibility, `setpriv --no-new-privs`, a 900-second time limit, `--host 127.0.0.1` on an unused high port, `--no-vision --max-batch 1 --max-seq 8192 --mtp-k 3 --mtp-min-margin 1.2`. The server uses its default Dual-SAM drafter next to native MTP. One server stayed up for the three runs, so its prefix cache stayed warm between them.
- The server ran under our exclusive NPU lock with at least 45 GiB available, and a guard watched memory, memory pressure, progress and the kernel log.
- [`server-venv-versions.txt`](server-venv-versions.txt): the server needs more Python packages than the direct runner, among them FastAPI, Uvicorn, Pydantic, Pillow and a CPU build of PyTorch. It imports the image packages even with `--no-vision`. We installed them from hashed binary wheels in a separate Python 3.12 environment.
- The model folder held links to the `f60bd1c` files plus Qwen's official compatibility chat template, [`tokenizer-compat/chat_template.jinja` at revision `e45bb9529f2e6c3f4c2c91984926a3e1619f296d`](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/e45bb9529f2e6c3f4c2c91984926a3e1619f296d/tokenizer-compat/chat_template.jinja) (SHA-256 `33d8fe1cbc49b3320af4afe54b00b9cb14dbf26745e2284fa601bbf46eb958e0`), saved as `chat_template.jinja`.
- The client container had no network and no accelerator and reached the server through a local socket relay. [`opencode.json`](opencode.json) is its configuration: the OpenAI-compatible provider, model alias `qwen4-tuned`, tools on, at most 2,048 output tokens. The display name (`Q4_K_M`) and the context label (33,792) were carried over from our GPU configuration; the server context was 8,192.

## Files

| File | What it is |
| --- | --- |
| `scores.jsonl` | One row per run (tests, turns, wall time, tool calls and errors, prompt and generated tokens per turn, stop reasons, Radeon samples, lowest available memory, server counters) and one row for the server session |
| `run-N/summary.json` | The harness summary per run: changed files, test file untouched, shell exit codes, per-turn HTTP status and token counts |
| `run-N/tool-sequence.json` | The agent's tool calls in order (tool, status, path or command), taken from the client's event log |
| `run-N/request-params.json` | Per request to the server: the top-level keys, whether temperature or top-p was sent, `max_tokens`, number of tools, streaming. Taken from the request bodies |
| `run-N/verification.stdout` | The separate test run after the agent finished |
| `tool-smoke/` | The tool-call smoke test before the runs (`request.json`, temperature 0), answered once with the runtime's fallback template (`fallback-template*.out`) and once with Qwen's template (`qwen-template*.out`), each non-streaming and streaming |
| `aborted-attempt/` | The guard's stop record and the separate test result of the earlier attempt that did not finish |
| `server-start-stop.json` | An earlier server start for the smoke test that the guard stopped under memory pressure, before any agent request |

## Results

| Run | Tests | Turns | Client wall time (s) | Tool calls, errors | Longest prompt (tokens) | Radeon samples at 0% |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 4/4 | 6 | 17.418 | 7, 0 | 7,636 | 17 of 17 |
| 2 | 4/4 | 5 | 10.413 | 7, 0 | 7,403 | 10 of 10 |
| 3 | 4/4 | 6 | 13.016 | 7, 0 | 6,829 | 13 of 13 |

- Each run read the three files, ran the tests, edited or rewrote `ledger.mjs` and `report.mjs`, and ran the tests again. Only those two files changed; the test file stayed byte for byte the same. Every turn ended with `tool_calls` or, the last one, `stop`; none ended at the output limit.
- The first request of every run had 4,416 prompt tokens with 11 tool definitions. No request sent a temperature or top-p, so the server used its defaults of 1.0 and 0.95 ([`../c7a6d9b/upstream-lines.txt`](../c7a6d9b/upstream-lines.txt), `src/qwen4_server.py` lines 940 and 941).
- Wall time is the client container's time, including OpenCode's own start and the tool runs. The server API reports no decode time per turn, so these runs give no decode speed and no comparison with the GPU.
- Without the template, the runtime fell back to a plain chat format that leaves out the tool definitions: the smoke request came back with HTTP 200, 24 prompt tokens and no tool call ("I don't have a tool called `lookup_capital` …"). With Qwen's template the same request had 180 prompt tokens and returned a structured `lookup_capital` call with `{"country": "France"}` and finish reason `tool_calls`, streaming and non-streaming.
- **The aborted attempt.** In the attempt before these three runs, with the same settings, the guard stopped the server during the sixth request because memory pressure rose (`some avg10=7.36`, with about 98 GiB still available and no swap growth). The files were already repaired and the separate test run passed 4/4, but the agent never finished its last turn, so it does not count as a completed run. We did not find the cause of the memory pressure.

## Limits

One small two-file task, three completed runs and one aborted attempt, one machine that was already prepared (built runtime, server environment, model folder with the template, container image, OpenCode binary). A fresh install route for this agent setup, other agents, larger projects, longer contexts and the quality of the agent's code beyond these four tests are untested.

## Redaction

`scores.jsonl` holds only the rows of this series. `server-command.txt` has our folders replaced by placeholders; everything else in it is unchanged. `opencode.json`, `summary.json`, `verification.stdout`, the smoke-test files, `server-venv-versions.txt` and the two stop records are unchanged copies. `tool-sequence.json` and `request-params.json` were generated from the client event logs and request bodies, which are not included because OpenCode's system prompt and tool output contain container paths. Not included: the host logs, the harness script and the model folder.
