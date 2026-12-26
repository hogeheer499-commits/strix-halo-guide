# Qwen4 on Strix Halo | Cross-checks for Fail-Safe

20 December 2026, updated 25 December 2026

Thank you, Fail-Safe. Your decision to revisit long prompts changed what we measured on the Beelink. We could reproduce the direction of the slowdown on CROWN, while MASTERCLASS was close to even. Below are the numbers behind that distinction. Your Corsair measurements are labelled separately throughout.

## What changed on one Corsair workstation?

[Fail-Safe measured node C in issue #35](https://github.com/hogeheer499-commits/strix-halo-guide/issues/35#issuecomment-7572839914) with a 2400 MHz GPU cap and Qwen4 serving stopped. Two separate comparisons help explain why a faster benchmark may leave the wait for a long document unchanged.

**Processing the prompt and generating tokens.** These are direct benchmarks on the same Unsloth Qwen4-35B-A3B `UD-Q4_K_XL` model, with MTP off. The first column measures processing a 512-token prompt. The second measures generating 128 tokens. Both rates are in tokens per second.

| Node C, Fail-Safe | Prompt processing | Generation |
| --- | ---: | ---: |
| llama.cpp b13023, Vulkan, IOMMU on, 5 repeats | 805.74 ± 8.00 | 48.53 ± 0.14 |
| llama.cpp b13023, Vulkan, IOMMU off, 5 repeats | 864.49 ± 9.59 | 49.43 ± 0.10 |
| Gufo 0.40.0, ROCm/HIP, IOMMU on, 3 repeats | 2504.98 ± 5.63 | 57.20 ± 0.62 |

With IOMMU on, Gufo processed the prompt about 3.1 times as fast as llama.cpp. Generation improved by about 18%. The two benchmarks use different software and backends. Disabling IOMMU made the NPU unavailable on this machine.

**Updating Qwen4’s built-in MTP weights.** Fail-Safe then used Gufo 0.40.0 with one slot, a draft limit of 7, thinking off and no prompt cache. Three sessions per file alternated between the December 4 and December 7 weights. These are medians from the server log.

| Task | December 4 | December 7 | Runs per file |
| --- | ---: | ---: | ---: |
| One Python function, tokens/s | 109.30 | 146.15 | 6 |
| One prose prompt, tokens/s | 62.60 | 61.60 | 6 |
| One short answer, tokens/s | 90.80 | 89.35 | 6 |
| First text on fresh 29.6K documents, seconds | 10.26 | 10.26 | 9 |
| Generation on those documents, tokens/s | 76.40 | 80.30 | 9 |

The Python prompt gained 33.7%. The first text on a fresh document still took 10.26 seconds. If document lookup is your main task, time the wait for the first answer separately from generation speed.

## One user or eight at once?

Fail-Safe ran three setups on the same Corsair workstation on December 18, with production traffic moved to the other two machines. The GPU was capped at 2400 MHz and IOMMU was off. Gufo used Unsloth `UD-Q4_K_XL` with MTP. Loom used Ciru MASTERCLASS with DFlash2, so the engine and the model files both differ.

| Node B, Fail-Safe | Gufo 0.42.0 | Gufo 0.43.0 | Loom 0.3.0, MASTERCLASS |
| --- | ---: | ---: | ---: |
| One code prompt, tokens/s | 152.5 | 161.7 | 228.3 |
| One prose prompt, tokens/s | 69.0 | 70.0 | 90.2 |
| First text at about 32K tokens, seconds | 10.23 | 10.14 | 8.47 |
| First text at about 120K tokens, seconds | 40.94 | 40.71 | 32.42 |
| Four requests at once, total tokens/s | 150.5 | 173.1 | 182.1 |
| Eight requests at once, total tokens/s | 191.8 | 232.9 | 225.9 |
| GSM8K math questions correct | 40/40 | 40/40 | 39/40 |
| HumanEval coding tasks correct | 19/20 | 19/20 | 19/20 |
| Hidden codes found in long prompts | 6/6 | 6/6 | 6/6 |

Speeds and waits are client-side medians of three. Each request in the four- and eight-request tests had a 512-token cap. Those rows show throughput and cannot tell us when every answer was complete. Both Gufo columns come from [issue #41](https://github.com/hogeheer499-commits/strix-halo-guide/issues/41). The Loom column comes from [issue #40](https://github.com/hogeheer499-commits/strix-halo-guide/issues/40), an earlier session that day in which Gufo 0.42.0 came within 1% of the figures above. We recalculated the speeds and waits from [Fail-Safe's raw files](https://github.com/user-attachments/files/36743329/strix-halo-guide-40-41-raw-scrubbed.zip) (SHA-256 `37de48c44a0b5dd064a15aed5699567995bf65cdd4798358f33664ff3d329997`).

- **One person, long documents or code:** Loom with MASTERCLASS was faster. The first text on a 120K prompt came about 8 seconds sooner than on Gufo 0.43.0.
- **Eight requests at once:** Gufo 0.43.0 and Loom were about 3% apart, in separate sessions. That gap is too small to base a choice on.
- **Already on Gufo 0.42.0:** 0.43.0 raised total speed by 15% at four requests and 21% at eight. All 74 replies in the first single-request quality pass were identical between the two versions.

**Energy.** At four requests, whole-system energy at the wall worked out to 0.67 joules per token on Loom and 0.89 on Gufo 0.43.0, warm-up included. The plug reports about every five seconds, so figures from runs this short are approximate. At eight it was 0.60 against 0.66, and that one is rougher still: during Loom's 72-second run the plug reported only twice, both in the first five seconds.

The quality checks ran one request at a time. They don't show whether replies stay correct with eight requests running, and they didn't cover sampled output (temperature above 0) or replies with thinking on.

## Four reasons to reject a faster update

We asked Fail-Safe what would rule out an update on production machines, even with 20% more throughput. [The answer](https://github.com/hogeheer499-commits/strix-halo-guide/issues/41#issuecomment-7980153144), roughly in order:

> 1. Correctness regressions in coding or tool calls. Malformed tool calls, broken streaming/SSE framing, or quiet quality drift on coding and reasoning tasks would sink it. 20% faster wrong code, or agent loops that break, is a net loss.
> 2. Memory and long-context stability. OOMs, swap pressure, or prefix-cache eviction problems at 128K context, especially with other models sharing a node, because one crash takes that node out of rotation.
> 3. Breaking the server or OpenAI-API contract. Dropped headers or endpoints, or changed /ready, /health or metrics behavior that breaks the load balancer's health checks and prefix-cache routing.
> 4. Operational friction. If I can't roll it out one node at a time and roll back to the previous image in seconds when it misbehaves under real agent traffic, I'd hold off.
>
> Fail-Safe

The two reports above cover only part of this list: short coding tasks, 120K prompts and swap use. Tool calls, cache eviction, health endpoints and rollback were not tested, so check those on your own setup before you upgrade.

## Is a larger model worth the wait?

On December 24, Fail-Safe compared Qwen4-35B-A3B with Mistral's NemoChonk-Nano-95B-A7B-Preview on the same Corsair workstation, again capped at 2400 MHz with IOMMU off. [Issue #42](https://github.com/hogeheer499-commits/strix-halo-guide/issues/42) has the full settings. The figures below are as reported. We have not recalculated them or run the larger model ourselves.

| Node B, Fail-Safe | Qwen4, Gufo 0.44.0 | NemoChonk Nano, Gufo 0.44.0 | NemoChonk Nano, Crucible 0.57.0 |
| --- | ---: | ---: | ---: |
| One code prompt, tokens/s | 162.5 | 86.1 | 142.3 |
| One prose prompt, tokens/s | 69.8 | 62.4 | 90.9 |
| First text on a new 32K prompt, seconds | 10.7 | 15.5 | 14.7 |
| First text on a new 64K prompt, seconds | 21.3 | 31.6 | 30.4 |
| Four requests at once, total tokens/s | 172.0 | 106.1 | 171.8 |
| GSM8K math questions correct | 40/40 | 39/40 | 40/40 |
| HumanEval coding tasks correct | 19/20 | 19/20 | 20/20 |
| Hidden codes found in long prompts | 6/6 | 6/6 | 6/6 |
| Tool calls correct | 7/8 | 8/8 | 7/8 |
| Average time per math or coding task, seconds | 1.24 | 2.84 | 2.28 |
| Lowest memory still available, GiB | 58.7 | 41.7 | 61.1 |

- **Already using Qwen4:** on these small checks the scores differ by one task at most, and Qwen4 gave its first text sooner and finished the math and coding tasks sooner. Fail-Safe's code audit below came out differently, so for reviewing large code changes the larger model may be worth a try.
- **Trying NemoChonk Nano:** Crucible wrote faster than Gufo here, but the weights differed. On Gufo the prose prompt used all 512 tokens on reasoning and never reached an answer, so the 62.4 in the table describes reasoning text. In a separate speed test, 13 of 18 Gufo replies had no answer either.
- **Reasoning costs time:** Qwen4 ran with thinking off. NemoChonk Nano ran with reasoning set to `low`. On six tasks, `high` took 55% longer than `low` on Gufo and 43% longer on Crucible, and both settings passed all six.

**A harder test: auditing a real code change.** Because both models were near the top on the small checks, Fail-Safe [gave each the same job](https://github.com/hogeheer499-commits/strix-halo-guide/issues/42#issuecomment-8048735578): audit a 35-file merge in a public React and TypeScript project for bugs, through a coding agent, with the same prompt. Fail-Safe then checked every reported regression by hand against the code before and after the merge.

| One run each, Fail-Safe | Qwen4, Gufo 0.44.0 | NemoChonk Nano, Crucible 0.57.0 |
| --- | ---: | ---: |
| Confirmed regressions found | 1 of 4 | 4 of 4 |
| Runnable tests written to check its findings | 0 | 5 |
| Time taken | 28 min 32 s | 46 min 16 s |

This is one run per model on one code change, and Fail-Safe did the checking. The two setups also differed in engine, weights and context size (131K for Qwen4, 256K for NemoChonk Nano), so the result cannot be credited to the model alone. The four regressions are the ones that were found and confirmed, so there may be others that neither model caught. We have not repeated it.

## Six lookups from Fail-Safe

[Fail-Safe's six rebuilt prompts](https://gist.github.com/Fail-Safe/f8a02ad018040815c7914f7693f6c6bd) are our reference set. The suffix gives the depth of a hidden code as a percentage of the text. All 18 Beelink replies returned just the right code. [Our replies](#beelink-replies) use one request per cell, temperature 0, seed 42, thinking off, a 32-token cap and zero cached tokens.

Time to first token in seconds. Our first three timing columns use client timings. **[Fail-Safe, issue #37](https://github.com/hogeheer499-commits/strix-halo-guide/issues/37)** reported Gufo ranges by length on different hardware and weights. The ranges cover the original prompts. The rebuilt 120K prompts were slightly shorter here.

| Prompt | Input tokens here | Loom, CROWN | Loom, MASTERCLASS | `llama.cpp` | Gufo 0.41.0, Fail-Safe |
| --- | ---: | ---: | ---: | ---: | ---: |
| `32k_d10` | 32,025 | 23.5 | 15.3 | 33.0 | 10.7 to 10.9 |
| `32k_d50` | 31,908 | 11.3 | 9.3 | 31.9 | 10.7 to 10.9 |
| `32k_d92` | 31,988 | 11.3 | 9.3 | 31.9 | 10.7 to 10.9 |
| `120k_d10` | 120,018 | 56.7 | 41.9 | 180.2 | 43.6 to 43.7 |
| `120k_d50` | 120,172 | 44.1 | 44.3 | 183.2 | 43.6 to 43.7 |
| `120k_d92` | 120,052 | 46.0 | 35.4 | 177.4 | 43.6 to 43.7 |

Each `d10` was the first generation request after startup. On CROWN, `120k_d10` took 44.5 s after a warm-up instead of 56.7 s. Both Loom columns used DFlash2. Our Vulkan `llama.cpp` recipe used `b13023`, ggml-org `Q4_K_M` and MTP depth 2, with context raised to 139,264 for the long prompts.

## DFlash2 or MTP for long agent prompts

**Short-prompt decode gains may not carry over to long agent prompts.** [Fail-Safe's Gufo 0.41.0 comparison on node B](https://github.com/hogeheer499-commits/strix-halo-guide/issues/38#issuecomment-7608576589) used the same tool-heavy prompts for both modes. These are server medians for six requests per length and mode. DFlash2 got the first token out sooner but wrote more slowly.

| Approximate input | MTP first token (ms) | DFlash2 first token (ms) | MTP tok/s | DFlash2 tok/s |
| --- | ---: | ---: | ---: | ---: |
| 21.6K | 6,702 | 6,365 | 127.9 | 113.3 |
| 45K | 14,123 | 13,453 | 104.4 | 99.1 |
| 65K | 20,935 | 19,646 | 109.7 | 99.3 |

[Fail-Safe's counters for the first repetition of each logs prompt](https://github.com/hogeheer499-commits/strix-halo-guide/issues/38#issuecomment-7627951804) show why acceptance alone is a poor speed guide. DFlash2 accepted a higher share in all three and still wrote more slowly.

| Input tokens | Mode | tok/s | Drafts accepted / proposed | Lookup accepted / proposed | Draft rounds | Tokens per round | ms per round |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 21,623 | MTP | 127.8 | 604 / 773 | 3 / 10 | 196 | 4.08 | 31.9 |
| 21,623 | DFlash2 | 113.4 | 529 / 667 | 0 / 5 | 233 | 3.43 | 30.3 |
| 45,193 | MTP | 104.2 | 531 / 845 | 28 / 142 | 269 | 2.97 | 28.5 |
| 45,193 | DFlash2 | 101.9 | 490 / 698 | 1 / 45 | 246 | 3.25 | 31.9 |
| 66,716 | MTP | 109.5 | 556 / 834 | 17 / 60 | 244 | 3.28 | 29.9 |
| 66,716 | DFlash2 | 99.3 | 479 / 664 | 10 / 35 | 253 | 3.16 | 31.9 |

These ratios divide all 800 tokens and all time after the first token by counted draft rounds. [Some steps can fall outside those rounds](https://github.com/hogeheer499-commits/strix-halo-guide/issues/38#issuecomment-7643570188), so milliseconds per round cannot tell us how long verification alone took.

We built our own histories from two OpenCode runs, with 20.9K, 45.6K and 66.5K input tokens. Each ended with a request for analysis, a patch or a log review. We ran each twice with thinking on, one at a time, with no cached tokens. Four short controls used thinking off. Both sets used temperature 0 and seed 42.

| Median paired change in decode speed with DFlash2 vs MTP | Loom, CROWN | Loom, MASTERCLASS | [Gufo, Fail-Safe (#38)](https://github.com/hogeheer499-commits/strix-halo-guide/issues/38) |
| --- | ---: | ---: | ---: |
| Short prompts | +9.5% | +17.5% | +11.1% |
| Long prompts, all | -5.7% | +0.9% | -11.9% |
| Long, analyze | -8.3% | -3.4% | -18.1% |
| Long, patch | -4.8% | +1.4% | -11.9% |
| Long, logs | -6.7% | +1.9% | -9.4% |

We paired each prompt and repetition before taking the median. Our client-side medians on long prompts were 93.2 tok/s with MTP-3 and 87.4 with DFlash2 on CROWN, and 130.2 and 131.5 on MASTERCLASS. All 18 long pairs per package matched, but every run hit the 800-token limit while still thinking. We measured the speed of that thinking text. There were no final answers to grade.

## Beelink replies

| Prompt | Loom, CROWN | Loom, MASTERCLASS | `llama.cpp` |
| --- | --- | --- | --- |
| `32k_d10` | `ORCHID-1607` | `ORCHID-1607` | `ORCHID-1607` |
| `32k_d50` | `BASALT-5513` | `BASALT-5513` | `BASALT-5513` |
| `32k_d92` | `TAMARIND-1499` | `TAMARIND-1499` | `TAMARIND-1499` |
| `120k_d10` | `SEXTANT-8468` | `SEXTANT-8468` | `SEXTANT-8468` |
| `120k_d50` | `GOSSAMER-6743` | `GOSSAMER-6743` | `GOSSAMER-6743` |
| `120k_d92` | `CINNABAR-2154` | `CINNABAR-2154` | `CINNABAR-2154` |
