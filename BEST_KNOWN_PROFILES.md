# Best Known Strix Halo Local-AI Profiles

**September 19 scoped qualification:** [the existing-user runtime result](RUNTIME_QUALIFICATION_2026-09-19.md)
separates the 0.32.15 service/client pass, useful-but-not-default isolated 0.34.2,
and v0.4.1 direct/server/HIP controls. Historical reboot default 0.31.2 and
Qwen3.8-on-0.32.13 measurements remain separate; official Qwen3.8 on the candidate
and a new full-host reboot are not qualified.

**Profiles reviewed:** November 29, 2026.

This is a compact recommendation index, not another benchmark leaderboard. It turns qualified evidence into a practical first choice for common workloads; the separate historical-throughput section is not a recommendation. The machine-readable source is [`data/best_known_profiles.csv`](data/best_known_profiles.csv); detailed caveats remain in the linked evidence pages.

[November 9 advisory recheck](SECURITY.md#november-9-2026-recheck): historical functional acceptance is not current security clearance, including for the Ollama pins and older llama.cpp builds.

## Start Here

| You want | Start with | Measured signal | Important caveat |
| --- | --- | --- | --- |
| Existing-service text, image, tools and browser | Ollama 0.32.15 Vulkan/RADV; Qwen3.6 text, Qwen2.5-VL image, Devstral tools; pinned Open WebUI 0.10.2 | Correct visible outputs and genuine tool execution after service restart | [September 19 scope](RUNTIME_QUALIFICATION_2026-09-19.md): not a fresh install or new full-host reboot; backend was LAN-reachable, not local-only. Open WebUI 0.10.2 is in the affected range of 47 published advisories, 15 of them rated high (count of published advisories whose affected range includes 0.10.2, Open WebUI's GitHub security advisories, checked 2026-10-02); do not install this historical image; the 0.11.4 candidate has separate October 15 component acceptance, but a later channel-webhook advisory includes it ([Open WebUI security status](SECURITY.md#open-webui)). |
| New-install local chat default | Ollama 0.40.16 / Vulkan-RADV; Qwen3.6 35B-A3B | [November 16 isolated check](data/raw/2026-11-16/ollama-upgrade-qualification/) | Ollama 0.40.16 passed an isolated existing-host check on 2026-11-16 (100% GPU, known-answer and listener checks); a fresh install and a full reboot on 0.40.16 are not yet tested. Normal service upgrade, browser integration and Qwen3.8 compatibility on 0.40.16 are also untested. The boot check failed because the host had three identical `amdgpu.cwsr_enable=0` arguments; no boot configuration was changed. |
| Historical reboot-qualified API baseline | Ollama 0.31.2 Vulkan/RADV; Qwen3.6 35B-A3B for text, separate Qwen2.5-VL for vision | 60.57 t/s warm Qwen3.6 text API mean; separate-model vision, service restart and reboot passed | Set `OLLAMA_IGPU_ENABLE=1`. Browser/client integration needs its own acceptance test. Historical 0.31.2 text/vision/reboot evidence; Qwen3.8 remains measured separately on 0.32.13. |
| Current official dense multimodal chat | Ollama 0.32.13 system service with Vulkan/RADV, Qwen3.8 27B Q4_K_M | 292.49 prompt t/s and 20.42 generation t/s warm API mean over nine repeats, measured as Ollama API with Ollama-default MTP drafting (`draft_num_predict 4`; `draft-mtp` logged in the same-service 64K run; per-run log for the 4K warm runs not captured); image, tool-call, thinking, and exact retrieval passed through 50,059 prompt tokens | Requires Ollama 0.32.12 or later; measured on 0.32.13. Not a no-draft result; a separate matched control on Ollama 0.32.15 measured 12.89 t/s without drafting versus 22.71 t/s with Ollama-default MTP on the same model blob (2026-09-26, routine background load; [raw evidence](data/raw/2026-09-26/qwen38-27b-ollama-03215-mtp-vs-nodraft/)). Use `/api/chat` for the qualified long-context path. A 56,051-token attempt caused a recoverable Vulkan device-loss on this exact stack; the advertised 262K and broad quality remain unqualified. Not a direct speed headline. |
| Fastest measured direct coding route | llama.cpp Vulkan/RADV, Qwen3-Coder 30B-A3B Q4_K_S | 100.99 tg128 r50 | Speed-first quant, not the balanced quality default. |
| Balanced direct coding | llama.cpp Vulkan/RADV, Qwen3-Coder 30B-A3B UD-Q4_K_XL | 96.76 tg128 r20 | Use this when the quant tradeoff matters more than the last few t/s. |
| Qwen3-Coder 30B-A3B around 16 parallel sequences | Lemonade ROCm b1259, UD-Q4_K_XL | 287.64 aggregate decode t/s mean | [Measured July 13, 2026](MOE_CONCURRENCY.md#qwen3-coder-30b-a3b): three repeats at np16 in the density-gate campaign. The May Qwen3.6 sweep is a different model/campaign. Newer Lemonade releases require separate qualification. |
| 80B service around 16 parallel sequences | b9979 Vulkan with opt-in AMD/RADV density gate | 150.82 aggregate decode t/s mean | Experimental patch while upstream issue #25356 remains open. |
| A direct 120B-class GGUF on one box | Nemotron 3 Super 120B-A12B UD-IQ4_XS | 18.43 tg128 | Capacity proof, not a speed result. |
| Maximum measured direct ordinary-GGUF capacity | DeepSeek V4 Flash 284B UD-IQ2_XXS | 155.64 pp512 / 13.27 tg128; deterministic smoke answered `9` | 90.86GB low-bit artifact. Use as a capacity/current-model scout, not as a speed or broad quality recommendation. |
| A frontier-size local agent with tools and long context | Step 3.7 Flash ROCmFPX Q3 QualityPlus plus Q8 MTP draft | 34.50 t/s at 4K; 33.83 t/s at 16K; native tool call and 256K allocation passed | 198B-total / about 11B-active advanced server route. Pinned ROCmFPX runtime; not direct `llama-bench`, and the 256K result is allocation rather than a filled-context quality test. |
| FP16 vLLM at 8-16 concurrent requests | ROCm 7.14 official RDNA image with `TORCH_BLAS_PREFER_HIPBLASLT=1` | +40.50% / +38.96% / +41.54% aggregate throughput at concurrency 8/9/16 | Measured with Qwen3-0.6B FP16 and PyTorch 2.11. Small-model server profile, not proof for quantized or practical 27B/35B models; concurrency 4 was slightly slower. |
| NPU work beside an iGPU LLM | Treat the NPU as a sidecar | Community artifact measured +3.29% main-workload latency with NPU load | Community/NixOS/IOMMU-on evidence; not the beginner path. |
| A tuned high-acceptance MTP reference profile | ROCmFPX CHADROCK ACE/SABER 35B | 141.37 t/s mean across three exact 3946-token-profile repeats | Advanced and prompt-shape-specific. The 1K and 8K profiles fell to 78.00 and 83.85 t/s as draft acceptance dropped; measure real workloads. |
| Current 30B-class image understanding | Nemotron 3 Nano Omni NVFP4 plus F16 projector | 53.21 tg128 language row; `STRIX 395` image OCR smoke passed | Experimental multimodal CLI and one small image check only; no broad vision, audio, video, or production claim. |
| Fine-tune, export, and reload a small local model | Pinned Unsloth ROCm 7.2 container plus bundled ROCm `llama.cpp` | Radeon GPU gate, one SFT step, checkpoint inference, `Q4_K_M` export, local GGUF inference, and post-restart load all passed | Functional Qwen3 0.6B plumbing smoke. It does not prove useful fine-tuning quality, large-model training, or headline speed. Follow [`UNSLOTH_STRIX_HALO.md`](UNSLOTH_STRIX_HALO.md). |
| Lightweight local image understanding | Official LFM2.5-VL 1.6B Q4_0 plus Q8_0 projector on b10107 Vulkan/RADV | Correctly read the guide image and produced an exact fresh-process repeat; cached process took 1.89 seconds | One-image function/restart smoke, not broad vision quality. Follow the exact [`raw route`](data/raw/2026-07-25/lfm25-vl-16b-official-gguf/). |
| Short offline speech transcription | Official Qwen3-ASR 0.6B Q8_0 plus Q8_0 projector on b10107 Vulkan/RADV | Transcribed `Front, center.` exactly across fresh processes; cached process took 1.13 seconds | Short clean English smoke only. No Dutch, streaming, long-audio, WER, or production claim; `llama.cpp` audio is experimental. Follow the exact [`raw route`](data/raw/2026-07-25/qwen3-asr-06b-official-gguf/). |
| Qwen3-Next 80B speculative serving | b10330 ROCm/HIP with the matched MTP-only Q4_K_M sidecar | 83.52 t/s short and 83.60 t/s at 3K; 62.7-66.5% over matched HIP direct with exact observed output hashes | Backend-specific real-workstation qualification, not a strict-clean headline. The same sidecar was a severe regression on Vulkan despite high acceptance. Follow the [`backend A/B`](data/raw/2026-08-09/qwen3-next-80b-mtp-b10330/). |
| Short offline speech synthesis | Official Qwen3-TTS 1.7B Q4_K_M plus Q8_0 projector on b10330 Vulkan/RADV | 4.16 seconds of audio in 1.27 seconds reported model processing (`3.27x` real time); ASR preserved the intended sentence | Experimental audio route with unsupported-operation and possible reduced-quality warnings. No voice-quality, multilingual, deterministic-audio, or production claim. Follow the [`raw route`](data/raw/2026-08-09/qwen3-tts-17b-b10330-vulkan/). |
| Local document embeddings | NVIDIA Llama Nemotron Embed 1B v2 through Sentence Transformers on CPU | Relevant cosine 0.41061 versus unrelated 0.03095; 2048 dimensions and exact offline repeat | Tiny retrieval sanity check, not a corpus, multilingual, long-document, ROCm, or quality benchmark. Follow the exact [`raw route`](data/raw/2026-07-25/nemotron-embed-1b-v2-official/). |

Qwen3.8 needs an extra route decision because current public values are not
measured under one protocol. The guide's official Ollama result, the external
262K-class GMKtec validation, stock community MTP, tuned ROCm/DFlash reports,
and the unpublished-sidecar lead are separated in
[`QWEN38_STRIX_HALO.md`](QWEN38_STRIX_HALO.md) and
[`data/qwen38_route_matrix.csv`](data/qwen38_route_matrix.csv).

## Historical Throughput: Sampled Coding Outputs Failed

**Scoped saved-output review 2026-10-14:** Gemma 4 26B-A4B QAT with the matched MTP
head is not a practical recommendation. The historical server measurements
remain 102.69 cold / 107.42 T3-only / 110.00 best-repeat t/s; they are not direct
`llama-bench` results and do not establish useful answers.

The first two records (Python quicksort and C++ CSV parsing) in each of
[`nospec.jsonl`](data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/nospec.jsonl),
the [best-repeat bundle](data/raw/2026-06-11/gemma4-26b-qat-mtp-sixprompt-ac4cddeb/repeat-best-draft3-ub512-poll50/repeat.jsonl)
and the [cold-repeat bundle](data/raw/2026-06-12/gemma4-26b-qat-mtp-cold-repeat-ac4cddeb/repeat.jsonl)
contain repetition or invalid code instead of the requested implementation.
These six sampled outputs fail the requested coding tasks. This is a review of
saved answers, not a new runtime run or a full evaluation of every prompt.
The sampled harness used plain completion requests capped at 192 output tokens;
this review does not identify a template, harness, quant or runtime root cause,
or judge the general Gemma family.
Failures occur in both sampled no-spec and MTP records, so this does not isolate
MTP as the cause. Re-qualify visible output correctness on a stated task set
before recommending this exact profile again; preserve the raw speed evidence.

## Rules

- A profile is included only when it points to measured local or clearly labeled community evidence.
- Direct, API/server, MTP, concurrency, capacity, and NPU results remain separate.
- Experimental profiles do not replace the setup-script default.
- The exact model, quant, runtime, concurrency, context, and host state still matter.
- For the b9979 multi-user decision, use [`MOE_CONCURRENCY.md`](MOE_CONCURRENCY.md) rather than copying one aggregate number into a single-user comparison.

For a new installation, begin with the [README setup script](README.md#setup-script). Move to these profiles only after the basic Ollama/Vulkan path works.
