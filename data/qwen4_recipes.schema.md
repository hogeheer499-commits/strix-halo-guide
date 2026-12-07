# Qwen4 recipe data

`qwen4_recipes.json` is the input for the website builder and the local helper.
`schema_version` is 2. `guide_revision` identifies the public baseline.
The `disk_space` object replaces the version 1 `free_disk_gb` estimate.

- `goals` maps goal IDs to English labels. Each entry in `recipes` has an ID, a
  goal ID, model and runtime labels, result text, a backend, artifact names,
  and a verbatim copyable command with its guide section. Use `ram[installed_gb].profile` to
  select a result: `by-goal` uses that goal's recipe, `q4-start` uses
  `starting_profile`, and `null` points the reader to `links.smaller_model`.
  Show `ram[installed_gb].text` and add `code_note` only with the code goal,
  when present. For Windows, use `windows.small_text` and `links.smaller_model`
  for RAM sizes in `windows.smaller_model_ram`. Otherwise use `windows.text`
  and `windows.steps` without a command. `linux_check_supported_ram` lists the
  RAM choices that offer the 8060S check. Use `labels.check_radeon` and
  `labels.check_radeon_hint` there and `labels.unsupported_gpu` for the
  Framework 8065S route.
- Each artifact maps its filename to exact `bytes` (decimal bytes),
  `sha256` (hex), `url` and `source`. Ollama entries describe registry
  layers and its pinned `manifest_sha256`. `text_blob` identifies the entry
  in `artifacts` whose SHA-256 should appear in the Modelfile.
  `minimum_version` is the minimum tested Ollama version. Only the GGUF
  backend uses the helper's automatic downloader.
- `artifact_dirs` maps each GGUF filename to its directory relative to the
  chosen work folder. It follows the paths in the copyable daily command.
  `radeon_check.model_dir`, when present, locates the three pinned Q4 shards
  for the separate 2K self-test. The documents and Q8 recipes both support
  starting a daily server from the helper.
- `self_test_runtime` pins the official b12992 Ubuntu Vulkan archive by
  `name`, `bytes`, `sha256`, `url` and `source`. `daily_run.runtime` points
  to `daily_runtime`, whose `build` also pins the executable build and commit.
  The daily run checks the pinned recipe with `daily_run.prompt` and
  `daily_run.expected_answer` and leaves the server running on loopback.
  Each runtime's `expanded_bytes` is the sum of regular-file sizes in
  its pinned release archive. Symlinks do not add another copy.
  `download_hosts` lists the exact HTTPS hosts accepted for each automatic
  download type, including redirects.
- `preparation` is an optional ordered list of manual setup steps.
  `first_request` provides the manual smoke-test command after the daily
  runtime starts. Both use `text`, `command` and `source`.
- The optional `context_tokens` is the configured slot size, with a guide
  citation. Use the result copy for retrieval limits.
- `download_gb`, `peak_gtt_gib` and each `metrics` entry
  record `value`, `source` (guide file and anchor) and `citation` (the
  exact wording, evidence row ID or unit). For download size, sum exact
  artifact bytes first, divide by `file_size_gb.bytes_per_gb`, then round
  once to `file_size_gb.decimal_places`. `download_gb.value` is that rounded
  total. When including runtimes, list each archive separately and sum all
  unrounded byte counts for the combined total. The runtime
  `download_gb` numbers give the rounded size of each archive.
  Keep GTT scoped to the named run and 128 GB host, and hide it for the
  starting profile and Windows.
- `disk_space` gives starting free-space budgets in bytes for an empty
  folder. Render totals in decimal GB using `file_size_gb`. The top-level
  `disk_headroom_bytes` includes spare space for file system overhead,
  logs and caches.
  - `manual.total_bytes` sums `download_bytes`, `expanded_runtime_bytes`
    and headroom. It includes the daily archive and its extracted files
    for llama.cpp. Ollama assumes an installed daemon and counts its model
    blobs and headroom.
  - `helper` is null for Ollama. `helper.download_bytes` sums the pinned
    model parts and all runtime archives for the profile.
    `helper.runs` records the temporary model copies, archive copy and
    extracted runtime separately for each check or daily server.
  - `helper.total_with_full_copy_bytes` sums downloads, headroom and the
    largest single run's temporary files. `helper.total_with_reflink_bytes`
    instead adds only the largest extracted runtime to the downloads and
    headroom. Use the full-copy budget when file system support is unknown.
    A reflink budget assumes all staged copies can share blocks with their
    originals and those blocks stay unchanged. Before downloading, apply the
    largest run budget to the bytes still missing. Use the reduced budget only
    after the helper has tested clones into the chosen folder.
- `opencode` is null until verified. A populated value maps recipe IDs
  to objects with `config` (an OpenCode JSON object) and `source` (the
  supporting evidence path relative to the guide repo). Serve a config for
  its matched manual daily recipe on port 8080. For the helper's running
  daily server, set the provider's `options.apiKey` to an OpenCode file
  reference using the session's `api_key_file` from the state response.
- Guide proof paths in `source`, `command_source`, `runtime_source` and
  `adjustments_source` are relative to the repository root and can include a
  Markdown fragment. Resolve them against the exact guide revision selected
  for the site build. Absolute proof URLs are reserved for external upstream
  evidence such as a release tag, pinned GGUF revision or manifest digest.
  Navigation URLs in `links` lead to the reader's current guide and site.
