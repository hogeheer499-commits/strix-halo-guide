# Ciru CROWN on Strix Halo, December 12, 2026: quality answers

Raw answers and grades for Ciru CROWN on the same 40 short graded tasks we used for [MASTERCLASS on December 11](../../2026-12-11/qwen4-ciru-masterclass/README.md). Same shared 128 GB Beelink GTR9 Pro with an AMD Ryzen AI Max+ 395 and Radeon 8060S. The runs took place on December 12 between 03:24 and 03:27 CET.

This folder holds the quality answers only. Our other CROWN measurements from the same night are not in this folder.

## Result

| Package | Passed | Facts | Math | JSON | Python | Edits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CROWN `9f3d324a`, series 1 | 28 of 40 | 6 of 8 | 0 of 8 | 8 of 8 | 7 of 8 | 7 of 8 |
| CROWN `9f3d324a`, series 2 | 28 of 40 | 6 of 8 | 0 of 8 | 8 of 8 | 7 of 8 | 7 of 8 |
| MASTERCLASS `c73767c2`, setting S2 (December 11) | 25 of 40 | 5 of 8 | 0 of 8 | 8 of 8 | 6 of 8 | 6 of 8 |

All 40 CROWN answers were identical between the two series. The 12 tasks CROWN missed are the same 12 in both series, and MASTERCLASS missed those 12 plus three more. [`quality/misses.md`](quality/misses.md) shows each missed task with the prompt, the reference and both literal answers.

Both packages scored 0 of 8 on math because every answer included working where only the correct number was allowed. The final number was also wrong twice for CROWN and once for MASTERCLASS. `misses.md` lists the final number of each answer next to the reference.

## Setup

- Model: `ciruai/Qwen4-35B-A3B-Ciru-CROWN`, revision `9f3d324ad503ec9c3e1dfd140e396c1815193d79`.
- Engine: the patched Loom build that ships in the CROWN package.
- Preset `vision-dflash`, one row, one session at a time with a fresh session for each request, context 32,768, prefill capacity 4,096, memory pool 44 GB, all cache settings zero.
- Requests: temperature 0, seed 42, thinking explicitly off, one request at a time. Every request reported zero cached prompt tokens.
- MASTERCLASS setting S2 used stock Loom 0.3.0 with a 24 GB pool, so the comparison is between two complete packages with different runtimes and memory pool sizes.

## Files

| Files | Contents |
| --- | --- |
| [`quality/run1/`](quality/run1/), [`quality/run2/`](quality/run2/) | Two series after separate server starts. `quality.jsonl` has one row per request with the visible answer, token counts and timing. `answers-for-grade.jsonl` is the grader input and `answers-for-grade.grade.json` the per-task outcome with the reason for each fail. |
| [`quality/misses.md`](quality/misses.md) | The 12 missed tasks side by side with MASTERCLASS S2. |
| [Task prompts](../../2026-12-11/qwen4-ciru-masterclass/quality/tasks.jsonl) and [grading references](../../2026-12-11/qwen4-ciru-masterclass/quality/hidden/) | Unchanged from December 11, in the MASTERCLASS folder. The task file hash in every grade file is the same. |

## Limits

Forty short tasks are a small sample, and we have not run a smaller model on this set. Thinking was off; with thinking on, MASTERCLASS scored 27 of 40 on December 11 and we did not repeat that for CROWN. We did not measure the maker's own quality claims.

Credit to Ciru.ai for the package, RadixArk for the DFlash2 drafter and AMD's HRX/Loom team for the runtime.
