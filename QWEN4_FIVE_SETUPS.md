# How long does Qwen4 take to answer on Strix Halo?

**On a fresh 32K document, we saw the first text in 9 to 10 seconds with Crucible and Gufo. The two llama.cpp builds and Ollama took 30 to 33 seconds.** For a second question on the same document, llama.cpp b13682 started first, in 2 seconds.

Gufo and Crucible are programs that run AI models locally. We tried both alongside Ollama and two builds of llama.cpp on one 128 GB Beelink GTR9 Pro with a Radeon 8060S. We used the same prompts across setups. The Qwen4-35B-A3B files, prediction helpers and graphics backends differed. We can compare the experience of running each setup. We cannot assign the gap to one piece of software.

## One document, then a follow-up

| December 24, 2026 | Crucible 0.56.0 | Gufo 0.44.0 | llama.cpp b13682 | llama.cpp b13171 | Ollama 0.40.25 |
| --- | ---: | ---: | ---: | ---: | ---: |
| First text on a new 32,789-token document | 8.8 s | 10.1 s | 30.2 s | 31.6 s | 33.1 s |
| First text on a follow-up | 4.6 s | 2.7 s | 2.0 s | 2.3 s | 2.3 s |
| Writing rate across three tasks, tokens/s | 118.3 | 110.5 | 80.7 | 73.8 | 79.1 |
| Python task alone, tokens/s | 132.6 | 149.8 | 90.2 | 83.6 | 84.6 |
| 8 simultaneous requests, total tokens/s | 282.5 | 206.9 | 114.1 | 98.3 | 79.0 |
| 16 simultaneous requests, total tokens/s | 402.6 | 217.8 | 164.5 | 155.8 | 123.1 |
| Correct out of 180 | 142 | 145 | 146 | 146 | 152 |

We used the balanced power profile, temperature zero and thinking off. Times and rates are medians across three fresh starts per setup. Each document row and the three-task writing row cover nine requests each. Python alone covers three. The simultaneous rows cover six groups each and include the time to read the prompts. All writing samples reached the fixed limit of 1,024 tokens for one request or 256 each for simultaneous requests. Those rows measure throughput. They do not tell you when a useful answer would be complete.

Gufo and Crucible used HIP. Ollama and llama.cpp used Vulkan with two draft tokens. Only the two llama.cpp builds shared both model and helper files. We did not test how turning off speculative decoding would affect these simultaneous requests. In a [separate December 11 test](QWEN4_STRIX_HALO.md#ciru-masterclass), Loom also started in 9.1 seconds with a different 32K prompt.

## Five documents at once

On December 25 we sent five different synthetic office logs at once, each about 5,700 tokens. Each request asked for its own file number and a short summary. We timed the last of the five replies. For each setup we ran three groups after each of three starts.

| Median across nine groups | Ollama 0.40.25 | Gufo 0.44.0 |
| --- | ---: | ---: |
| All five had started writing | 25.8 s | 10.4 s |
| All five had finished writing | 36.7 s | 14.7 s |
| Range for the last reply to finish | 34.0–40.8 s | 14.1–15.1 s |

All 45 replies per setup ended naturally and contained the right number. None contained another number from the group. We checked the numbers, not the quality of the summaries. This was an API test on one PC with different model files. It does not measure a chat interface or establish privacy between accounts. We excluded a separate short-task comparison because three of five replies per group hit the output limit on both setups.

## What about accuracy?

Each setup answered 180 lookup, addition and counting questions once. We scored the requested number. One Crucible reply hit its 64-token limit after giving the correct number. These scores do not establish which setup is better at programming, reasoning or writing.

We also gave each setup 32 questions alone and in groups of eight on each of three starts. Gufo returned identical answer text in 96 of 96 pairs and Crucible in 95 of 96. Both got 81 right in each condition. All of these replies ended before the limit. [See the questions, answers and timings](data/raw/2026-12-24/qwen4-five-setups/README.md).

**Memory matters.** In a separate Crucible run with a 48 GiB reserve, memory use rose from 26 to 45 GiB in about nine minutes and our safety check stopped the run. With an 82 GiB reserve it stayed around 31 GiB over 15 minutes. Those readings come from private host logs. This short run cannot establish long-term stability.

## Why Ollama gave us 79.1 and 92.2

The [December 6 recipe](QWEN4_STRIX_HALO.md#recommended-strix-halo-recipes) averaged two short code replies on native Ollama 0.40.21 with a 4,096-token context. Their rates were 89.36 and 95.03 tokens/s. On December 24 we used 0.40.25 in a container, a 33,792-token context and three tasks with 1,024 output tokens each. The median was 79.1 across tasks and 84.6 on Python.

On December 25 we repeated the short prompts with the tuned recipe in containers on both versions. We started each version three times and ran five rounds of code, short answer and prose per start.

| Code generation, tokens/s | Ollama 0.40.21 | Ollama 0.40.25 |
| --- | ---: | ---: |
| First code reply per start, range | 76.3–77.1 | 43.8–45.1 |
| Next four per start, range | 80.8–90.4 | 95.7–96.6 |
| Mean of the first two per start, December 6 method | 82.6–83.1 | 69.9–70.7 |
| Median of all 15 | 89.1 | 96.2 |

The newer build wrote the first code reply more slowly and subsequent replies faster. Neither version reproduced 92.2 with the two-reply calculation. The native run and container runs differ, and we did not isolate the cause or repeat the default settings.

[December 25 data, prompts and calculation script](data/raw/2026-12-25/strix-retests/README.md) · [Tested recipes](QWEN4_STRIX_HALO.md#recommended-strix-halo-recipes) · [Earlier community comparison](https://github.com/sergeant82d/strix-halo-llm-tests)

If you want help installing local AI on your PC, see [setup services](SERVICES.md).
