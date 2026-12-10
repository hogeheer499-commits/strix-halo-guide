# Answer quality on 40 short tasks — December 10, 2026

**Shared workstation · December 10, 2026, 07:48–08:04 CET.** Same Beelink, boot, model and runtime builds as [`../c7a6d9b/`](../c7a6d9b/README.md). Model [hstolte/Qwen4-35B-A3B-HTR-SO4](https://huggingface.co/hstolte/Qwen4-35B-A3B-HTR-SO4/tree/f60bd1c5f1c6c09e07554c365e40201a6ee9fd72) at `f60bd1c` in every row below. See [`QWEN4_STRIX_HALO.md`](../../../../../QWEN4_STRIX_HALO.md#answer-quality-and-a-coding-agent).

## What was measured

Forty hand-written English tasks, eight of each kind: short facts, arithmetic, JSON extraction from a note, small Python functions and edits to a short Python file. Every row got the same prompts (38 to 188 prompt tokens, the same prompt-token hash per task). Each task ran in a fresh context with temperature 0, seed 42, thinking off, a 4,096-token context and no prefix cache, after one unscored warm-up per process (the settings line and the warm-up are in each run's `.stderr`; every answer row has `prefix_hits` 0). The two speed runs with the prefix cache and the 512-token code edit are separate workloads; these tasks are short and independent.

| Row | Runtime | Decoding | Decoding settings as in |
| --- | --- | --- | --- |
| `a1`, `a2` | 0e96acd | base, two runs in separate processes (`a1` before the new-runtime rows, `a2` after them) | — |
| `b0` | c7a6d9b | base | the base row of the speed table |
| `bm` | c7a6d9b | MTP only, `mtp_k=3`, margin 1.2 | the four-turn chat speed row |
| `bs` | c7a6d9b | stacked: MTP with the Dual-SAM drafter, `mtp_k=6`, margin 0.8 | the code-edit speed row |

## Files

| File | What it is |
| --- | --- |
| `tasks.jsonl` | The 40 tasks with their full messages, first output budget and check rule |
| `hidden/*.json` | Answer keys and hidden tests: accepted names, exact numbers, expected JSON values, 52 hidden tests for the eight Python functions and 55 for the eight edits |
| `grade.py`, `sandbox_worker.py` | The grader. It runs model code only inside Bubblewrap with seccomp and resource limits (it needs unprivileged Bubblewrap with its own network namespace) |
| `selftest`, `selftest.log` | The offline self-test before any model ran: all 40 reference answers pass, all 25 deliberately wrong answers fail |
| `runs/<row>.jsonl` | First answers, one row per task: text, token IDs, token hash, finish reason, `truncated`, counters and timings |
| `runs/<row>.grade.json` | Grading of the first answers (`pass`, `fail` or `truncated` per task, totals per kind) |
| `runs/<row>-budget2.jsonl` | The same five task IDs again with twice the output budget: `edit-folders`, `fact-dactyl`, `math-blend`, `math-shifts`, `math-tokens` |
| `runs/<row>.supplemented.jsonl`, `runs/<row>.supplemented.grade.json` | The first answers with those five replaced by the double-budget answers, and their grading. **These are the scores in the guide.** |
| `runs/<row>.gpu.jsonl`, `runs/<row>-budget2.gpu.jsonl` | Radeon `gpu_busy_percent` once per second during each run; every sample is 0 |
| `runs/<row>.stderr`, `runs/<row>-budget2.stderr` | The runtime's load lines, the settings of the run (mode, drafter, `mtp_k`, margin, context, temperature, seed, thinking) and the unscored warm-up |

Each `grade.json` records the SHA-256 of the answer file it graded (`input_sha256`) and of `tasks.jsonl` (`tasks_sha256`). Run it yourself with `python3 -IB grade.py runs/a1.supplemented.jsonl`.

## Why five tasks were rerun

The predeclared rule: any task ID that was cut short at its output budget in any row of the session was rerun once, in every row, with twice the budget, and the new answer replaced the first one for that ID, also where the first answer had passed. Three of the five IDs were cut short in the rows here (`math-tokens` in `a2`, `math-shifts` in `b0` and `bs`, `edit-folders` in `bm`, `math-tokens` in `bs`); `fact-dactyl` and `math-blend` were cut short only in rows of the same session that are not published here. After the rerun no answer in these five rows was cut short. Two first answers that had passed failed on the rerun: `edit-folders` in `a1` and `math-blend` in `bs` (the number `22.5` became `**22.5**`).

## Scores after the rerun (passed out of 8 per kind)

| Row | Facts | Arithmetic | JSON | Python | Edit | Passed / 40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `a1` | 6 | 0 | 7 | 7 | 7 | 27 |
| `a2` | 6 | 0 | 7 | 7 | 6 | 26 |
| `b0` | 6 | 0 | 7 | 7 | 7 | 27 |
| `bm` | 6 | 0 | 8 | 7 | 7 | 28 |
| `bs` | 6 | 0 | 8 | 7 | 7 | 28 |

- 26 tasks passed in both `a1` and `a2`. `b0`, `bm` and `bs` passed all 26. Every task that passed in `b0` also passed in `bm` and in `bs`; both gained `json-repair`.
- Every row scored 0/8 on arithmetic under the required format ("Answer with only the exact number"). The answers mix formatting errors and wrong calculations. On `math-meters` both old runs started with a wrong number and then corrected the result to 980 cm; all three new rows wrote that 9.8 m is 1000 cm.
- `json-repair` in `bm` and `bs` is one correct object inside a Markdown code fence. The grader accepts one fence; a plain JSON parser on the whole reply would not.
- No row met our predeclared requirement for a quality recommendation: at least 75% in every kind. The old runtime did not meet it either.
- Temperature 0 does not make the output repeatable here: only 15 of the 40 first answers of `a1` and `a2` had identical tokens.

## Limits

- 40 short, independent prompts written for this test. They say nothing about long conversations, long documents, the prefix-cache chat or the maker's workloads; the runtime author has not published the prompts behind their figures.
- One run per row on the new runtime and two on the old one. The set is small; the comparison is a count, not a proof that the faster settings never answer worse.

## Redaction

The task, key, grader and answer files are unchanged copies. Not included: the per-run host logs and preflight logs (machine name and other services), the runner script (it uses our private folder layout) and rows of the session that are not part of this publication. Check over this folder: the same generic privacy test as for the rest of the raw data, `test_public_data_has_no_machine_specific_details` in [`tests/test_qwen4_npu_update.py`](../../../../../tests/test_qwen4_npu_update.py).
