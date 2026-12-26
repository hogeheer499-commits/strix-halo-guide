# Partnership Overview

**Active-surface review: November 29, 2026.** [Review scope](ACTIVE_EVIDENCE_REVIEW_2026-11-29.md): historical technical results, relationship declarations and external listing/reuse observations retain their stated dates. No new vendor endorsement, relationship, sales or support-cost outcome is established.

For the latest bounded technical outcomes and the missing exact-SKU retail
proof, read [the vendor proof summary](VENDOR_PROOF_SUMMARY.md). No measured
sales, conversion or support-cost effect is claimed.

`strix-halo-guide` is an independent, evidence-backed AMD Strix Halo / Ryzen AI MAX+ 395 local-AI setup and benchmark guide. It turns scattered setup details into reproducible instructions, benchmark reports, raw logs, CSVs, charts, and caveats so developers and buyers can evaluate real local-LLM workflows before committing time or money to a system.

Public partner overview: <https://strixhaloguide.com/partners/>

Canonical technical evidence: <https://github.com/hogeheer499-commits/strix-halo-guide>

## The Buyer And Developer Problem

Strix Halo local-AI hardware is powerful, but the setup path is fragmented, confusing, and hard to trust. Buyers often have to piece together BIOS settings, Linux versus Windows tradeoffs, Vulkan/RADV, ROCm, Ollama, `llama.cpp`, model formats, quantization choices, context settings, server behavior, and benchmark claims from disconnected posts and issues.

That uncertainty creates adoption friction. A technically strong AI PC can still be commercially under-leveraged if buyers cannot easily reproduce good results or understand which results apply to their workflow.

**New-install pin, November 16:** Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested.
[Raw evidence and duplicate-argument boot failure](data/raw/2026-11-16/ollama-upgrade-qualification/).
The older runtime, speed and reboot records below retain their measured versions.

## Value Proposition

This guide reduces setup friction, provides reproducible benchmark evidence, and helps buyers evaluate AMD local-AI hardware with clearer expectations. It gives developers and buyers a practical path from "what should I install?" to "which backend, model, and settings should I try first?"

The repo also has a visible public project signal: 374 GitHub stars and 29 forks
as of 2026-11-29 (GitHub repository API; 371 stars and 27 forks on 2026-11-09),
plus 10 credited community benchmark contributors and 13 Strix Halo-class owner
systems or independent sources represented as of the 2026-09-19 evidence review. These public
counts should not be treated as attributable buyer conversion or the main
value proposition. The main value is the proof layer below: reproducible
public evidence that makes the hardware easier to evaluate, trust, support,
review, and buy.

The technical proof layer already includes:

- Setup and workflow guidance in [`README.md`](README.md).
- Accepted upstream engineering in [`UPSTREAM_CONTRIBUTIONS.md`](UPSTREAM_CONTRIBUTIONS.md): 19 merged engineering PRs across 13 projects, with direct merge and review links, including `llama.cpp`, the AMD-sponsored open-source Lemonade local-AI server, a Strix Halo detection fix in llmfit, OpenAI's official .NET SDK, and Kubernetes SIG inference-perf, plus 3 merged listing/docs PRs (counts reconciled 2026-11-09). This demonstrates the ability to move from reproduction through validation and upstream review without misrepresenting those merges as vendor endorsement or Strix Halo performance fixes.
- Current buyer-path setup checks, including the normal Ollama 0.31.2 system-service route with `OLLAMA_IGPU_ENABLE=1`, 60.57 t/s Qwen3.6 generation (measured 2026-07-10 on the `qwen3.6:35b-a3b` tag's earlier manifest `07d35212591f`; the tag now points to an MTP build, and a matched check on 2026-09-26 found the same performance class, see the [raw bundle](data/raw/2026-09-26/qwen36-35b-a3b-ollama-03215-manifest-mtp-check/)), working vision, and restart/reboot persistence. A controlled same-port/same-cache comparison puts isolated 0.31.1, 0.31.2, and 0.32.0 local binaries in the same 72.55-73.20 t/s class. A later isolated 0.32.3 qualification preserved exact output at 73.13 t/s versus 73.20 t/s on the controlled 0.31.2 binary and passed iGPU vision plus process restart. Qwen3.8 27B is separately measured on Ollama 0.32.13 with multimodal/tool/thinking and 50K-context evidence. The installed 0.31.2 service remains the full-reboot-qualified general buyer default until a newer release completes the normal package-upgrade/Qwen3.8/full-reboot matrix. Ollama 0.34.2 passed isolated available-model controls on 2026-09-19; later stable releases are not qualified here (the latest stable release recorded, with its check date, is in [`data/public_state.json`](data/public_state.json)). See [`QWEN38_STRIX_HALO.md`](QWEN38_STRIX_HALO.md).
- A repeatable [`BUYER_PATH_VALIDATION.md`](BUYER_PATH_VALIDATION.md) protocol for measuring retail-box-to-working-local-AI friction through timed checkpoints, intervention counts, restart persistence, and public evidence links without inventing a current time-to-result claim.
- Reproducibility notes in [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).
- Current benchmark snapshot in [`BENCHMARKS.md`](BENCHMARKS.md).
- **Example of a version check.** [Eight vs nine](MOE_CONCURRENCY.md) on Qwen3-Coder 30B: aggregate writing speed fell 37% on b12321 in November. On December 25 we reproduced the drop on b12321 and saw no drop on b13682. One PC, Vulkan, benchmark batches. We publish the inputs, the repeated measurements and the limits of the comparison.
- Direct current-model capacity evidence: a pinned 90.86GB DeepSeek V4 Flash 284.33B ordinary GGUF loaded and generated on one 128GB Beelink through official b10034 Vulkan/RADV. This is explicitly scoped as low-bit capacity/basic-correctness evidence rather than a speed or broad quality claim.
- End-to-end local model-development evidence in [`UNSLOTH_STRIX_HALO.md`](UNSLOTH_STRIX_HALO.md): a digest-pinned ROCm 7.2 route passed Radeon GPU detection, one-step SFT, checkpoint inference, `Q4_K_M` GGUF export, ROCm `llama.cpp` inference, artifact persistence, and post-restart loading. The tiny smoke remains explicitly separated from useful fine-tuning quality or performance claims.
- Claim-to-evidence mapping in [`data/headline_claims.csv`](data/headline_claims.csv).
- Structured data in [`data/`](data/README.md).
- Raw logs and CSVs in [`data/raw/`](data/raw/).
- Generated charts in [`charts/`](charts/README.md).
- Community validation in [`COMMUNITY_RESULTS.md`](COMMUNITY_RESULTS.md), [`COMMUNITY_RPC.md`](COMMUNITY_RPC.md), and [`USB4_CLUSTER_TUNING.md`](USB4_CLUSTER_TUNING.md).

**Corrections (2026-09-26).** The Qwen3.8 27B result of 20.42 generation t/s is an Ollama-default MTP result (`draft_num_predict 4`), not a no-draft baseline: a matched control on the same Ollama 0.32.15 blob and harness measured 12.89 t/s without drafting and 22.71 t/s with Ollama-default MTP ([`QWEN38_STRIX_HALO.md`](QWEN38_STRIX_HALO.md), [raw bundle](data/raw/2026-09-26/qwen38-27b-ollama-03215-mtp-vs-nodraft/)). The 60.57 t/s Qwen3.6 row was measured on the tag's earlier manifest; the matched check on the current MTP manifest found the same performance class. The Ollama 0.32.3 response-hash match was qualified because seven of nine visible responses were empty strings ([`EVIDENCE_CORRECTIONS.md`](EVIDENCE_CORRECTIONS.md#ollama-0323-response-hash-match)). Both 2026-09-26 controls were routine measurements with a known background workload.

## Commercial Leverage

High-end local-AI hardware can be technically strong but commercially under-leveraged if buyers cannot easily reproduce good results. This project turns scattered setup knowledge into public evidence and practical buyer confidence.

That creates a win-win:

- Buyers get a trustworthy path to local AI.
- AMD, OEMs, reviewers, and system vendors get fewer adoption barriers and more credible public proof of what the hardware can do.
- The project gets access to more systems, firmware, drivers, and technical context to produce better public evidence.
- The guide remains independent, transparent, and honest.

## Who This Is Useful For

- AMD Developer Relations, Ryzen AI, ROCm, and related software teams.
- Beelink, Framework, GMKtec, Corsair, Minisforum, and other Strix Halo system vendors.
- Reviewers, newsletters, YouTube creators, and technical publications.
- System integrators building local-AI workstations or appliances.
- Local-AI developers choosing between Ollama, `llama.cpp`, ROCm, vLLM, and server workflows.
- AI-PC buyers deciding whether Strix Halo fits their real workflow.

## What Partners Can Provide

Possible support includes:

- Technical contact for setup, firmware, driver, or reproducibility questions.
- Review unit.
- Loaner hardware.
- Early BIOS or firmware access.
- Early driver, ROCm, Ryzen AI, or local-AI software access.
- Sponsorship for a clearly scoped benchmark campaign.
- Longer-term hardware support for ongoing regression and cross-version testing.
- Engineering feedback on reproducibility, setup blockers, or driver behavior.

These are options, not demands. The useful collaboration is access to hardware, software, and context that lets the guide produce better public evidence.

There are no affiliate links as of 2026-09-19; any future affiliate link follows [`VENDOR_DISCLOSURE.md`](VENDOR_DISCLOSURE.md).

## What I Can Deliver

- Reproducible setup guide for a specific system, OS, backend, and model path.
- Benchmark report with command lines, versions, settings, caveats, and interpretation.
- Raw logs, CSVs, generated charts, and claim-to-evidence links.
- Troubleshooting notes for failed paths, regressions, firmware issues, and driver blockers.
- Reproducible software-bottleneck reports that connect an upstream backend issue to buyer-facing guidance, second-system validation requests, and firmware/fan/engineering questions.
- Reproducible local fine-tuning, export, and deployment workflows for a named system and task.
- Buyer use-case documentation that translates technical results into practical decisions.
- Timed retail-box-to-working-local-AI validation with setup interventions, failures, and restart persistence documented.
- Disclosure-compliant public writeup for sponsored, loaned, gifted, or early-access work.
- Vendor-neutral technical findings, including negative results when they are accurate.

Current fixed and scoped professional-service options are listed in
[`SERVICES.md`](SERVICES.md). A paid scope does not weaken the disclosure or
independence rules below.

## Independence

This guide does not sell paid-positive reviews. Sponsorship, loaned hardware, gifted hardware, affiliate links, or early-access software must be disclosed clearly. Vendors may correct factual errors, but they do not receive editorial control over benchmark conclusions. Affiliate commission does not determine product ranking, test inclusion, or whether accurate negative findings remain public; see [`VENDOR_DISCLOSURE.md`](VENDOR_DISCLOSURE.md).

No fake claims, hidden influence, unsupported marketing language, or undisclosed vendor involvement.

## Contact

Maintainer: software engineer; Strix Halo guide maintainer.

For collaboration, service, or partner inquiries, email the maintainer privately at info@strixhaloguide.com (see [`SERVICE_INTAKE.md`](SERVICE_INTAKE.md) for paid scopes). Do not put confidential material in a public GitHub issue. Public issues and discussions are for technical corrections and benchmark reports only.

The request is reviewed first. Work starts only after the scope, deliverables, schedule, price, confidentiality, publication status, and payment terms are confirmed in writing (see [`SERVICES.md`](SERVICES.md)).
