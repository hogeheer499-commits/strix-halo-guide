# Fresh Quick Start model on isolated Ollama 0.31.2

Measured on 2026-11-14, on the existing 128GB Beelink GTR9 Pro host:
Ubuntu 24.04.5, kernel 7.0.0-38, Mesa 26.2.6 kisak, Vulkan/RADV.
This is a fresh model download and runtime isolation check, not a fresh
hardware installation, upgrade, reboot, browser or recovery qualification.

## Artifacts and boundaries

- The official `v0.31.2` Linux amd64 archive matches GitHub's SHA256
  `2c88f0f31a959bac5a3cad4cc5296ec568551d4aa79f548f554adb2b575b3133`.
  See `runtime-source.json` and `runtime-verification.json`.
- A new, empty model directory pulled the registry tag. Both the registry
  response and local manifest hash to
  `a7eb95c53bcf96b4bdd008d0fab4a5dac88047d9c1a7a9ab88ed453423fbd87c`.
  Weight blob: `d372de8e934898a59e6ccfabc3368474711384d8f1fd4d22d87a3f0a45400cdc`.
  All five blobs were independently SHA256-verified (`artifact-sha256.json`).
  Download progress is in `pull.jsonl`; parameters and template in
  `model-parameters.txt` and `model-show.json`.
- Only the separate loopback instance/model directory was used. System
  Ollama 0.40.8 and its existing model cache were left alone. Before downloading,
  `df` showed 47GiB free on root and 263GiB on the model filesystem; the latter
  held the runtime, archive and 22.6GB of new blobs. No models were deleted.
- `host-snapshot.json`, `background-dri.json` and `cleanliness.txt` record
  ordinary desktop/CPU/VM/container background activity. Some process GPU
  descriptors were unreadable without extra rights. Pre-run GPU busy was 1%,
  and system Ollama had no loaded models. This is routine existing-host
  evidence, not strict-clean headline or efficiency qualification.

## Method and results

Each arm unloads the model, waits for an edge temperature below 50C, then sends
one cold-model request and nine warm requests, two seconds apart. Cold means
unloaded model, not a flushed OS file cache. All use `/api/generate`,
`stream=false` and `num_predict=128`. Generation rate is the API's
`eval_count / eval_duration * 1e9`; the mean excludes the cold run.
Prompt rates use the API counters, including their prompt-cache behavior.

- `historical-nodraft`: **70.11 t/s**, warm range 68.82–70.71; cold 56.33.
  Historical prompt, temperature 0, context 2048, explicit `draft_num_predict=0`.
- `historical-tag-default`: **80.95 t/s**, warm range 79.48–82.21; cold 74.93.
  Same prompt/options, current tag's default `draft_num_predict=2`.
- `quickstart-tag-default`: **97.05 t/s**, warm range 91.04–102.73; cold 89.81.
  `hello how are you`, tag sampling/thinking/draft defaults, context 8192.
- `quickstart-visible`: **93.72 t/s**, warm range 79.23–102.14; cold 92.57.
  Same Quick Start settings with the repaired helper's `think=false`.
  All ten visible answers completed with `done_reason=stop`, using 18–39 output
  tokens. The first three arms used all 128 tokens for thinking and produced
  **no visible answer**. Their rates do not demonstrate usable answers.

Every response, exact request, per-run CSV, GPU allocation and 1Hz temperature/
amdgpu-PPT trace is retained under its arm name. `summary.json` and
`telemetry-summary.json` give derived statistics. The peak edge temperature
was 55C; peak sampled PPT was 113W. PPT is not wall power, and the whole-series
telemetry includes loading and pauses; it is not energy-per-token evidence.

### Relation to the July 10 headline

The historical 60.57 t/s row used manifest `07d35212591f`, no drafting,
2048-token slots and `OLLAMA_NUM_PARALLEL=2`. Its raw response retains the
tokenized request. Decoding that prefix with the new blob's GGUF vocabulary
recovers `Write exactly 128 tokens explaining why reproducible local AI
benchmarks matter.` (`historical-prompt.json`). The standalone July 10 driver
and complete request options were not retained. Temperature 0/context 2048
follow the preserved July 2 driver and July 16 controlled harness; an exact
byte-for-byte July 10 request reconstruction cannot be certified.

The historical arms request the recorded July service environment, including
65536 default context, batch 512 and parallelism 2, with context 2048 in each
request. The fresh tag's runner warns that its architecture does not support
parallel requests and actually starts **`-np 1`**. No attempt was made to force
unsupported parallelism. The default-MTP launch adds
`--spec-type draft-mtp --spec-draft-n-max 2`; the no-draft launch omits them.
Both offload 42/42 layers. See the complete redacted `server.log`.

For the Quick Start arms the separate process was restarted with setup.sh's
8192 context and parallelism 1 (`quickstart-environment.json`); the runner's
default batch is 1024 (`quickstart-server.log`). This is not a matched
regression or speedup comparison against July or between the two harnesses.

## Answer and smoke acceptance

- `smoke.txt`: the repaired `scripts/ollama_smoke.sh` from `2697805` completed
  with a visible response and valid timing counters (exit 0, 95.0 generation
  t/s for its separate 54-token response).
- `answer.txt`: `STRIX_CHECK=391`, `Completion: True stop`, `PASS`, exit 0.
- `acceptance-ps.txt` / `.json`: `100% GPU`; runner logs: 42/42 layers offloaded.
- `terminal-transcript.txt`: an additional real noninteractive CLI answer and
  `ollama ps`.

Port adaptations retain the original checks. For smoke, native curl
`connect-to` routes only its hard-coded localhost:11434 connection to the test
port 11445, and the Ollama CLI uses `OLLAMA_HOST`. The answer helper uses the
existing October 15 acceptance method: import the module and set `PORT=11445`.
Its listener/parser/deadline/known-answer checks run normally; its success
message still prints the hard-coded 11434. This does not qualify the default
port command against the shared host service. See `measure.py`.

## Earlier installation evidence

`november12-vm-acceptance.txt` preserves the fresh Ubuntu 24.04.5 desktop VM's
post-reboot boot/answer PASS and `100% CPU`. The clean real-GPU container's
answer PASS/`100% GPU` and the repaired smoke result are in
`november12-container-acceptance.txt` and `november12-smoke-fix.txt`.
These are labelled excerpts, not new runs; source hashes are recorded in
`november12-source-hashes.json`. The earlier October VM failure remains in its
original evidence bundle. A complete fresh install on the hardware itself is
still pending.

`shutdown.json` confirms the separate listener/process stopped, system Ollama
still has no loaded models and GPU busy returned to 1% desktop activity.
Downloaded test artifacts remain available; the system model cache was not
changed. Local usernames/paths and device UUIDs were redacted from captures;
ANSI controls and trailing line whitespace were removed where present.
