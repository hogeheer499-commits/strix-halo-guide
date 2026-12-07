# Qwen4 recipe data

`qwen4_recipes.json` is the input for the website builder and the local helper.
`schema_version` is 1. `guide_revision` identifies the public baseline.

- `goals` maps goal IDs to English labels. Each entry in `recipes` has an ID, a
  goal ID, model and runtime labels, result text, a backend, artifact names,
  and a verbatim copyable command with its guide section. Use `ram[installed_gb].profile` to
  select a result: `by-goal` uses that goal's recipe, `q4-start` uses
  `starting_profile`, and `null` points the reader to `links.smaller_model`.
  Show `ram["64"].code_note` with the 64 GB code goal. For Windows use
  `windows.text` and `windows.steps` without a command.
- Each artifact maps its filename to exact `bytes` (decimal bytes),
  `sha256` (hex), `url` and `source`. Ollama entries describe registry
  layers and its pinned `manifest_sha256`. Only the GGUF backend uses the
  helper's automatic downloader.
- `artifact_dirs` maps each GGUF filename to its directory relative to the
  chosen work folder. It follows the paths in the copyable daily command.
  `radeon_check.model_dir`, when present, locates the three pinned Q4 shards
  for the separate 2K self-test. Q8 uses the manual daily recipe.
- `self_test_runtime` pins the official b12992 Ubuntu Vulkan archive by
  `name`, `bytes`, `sha256`, `url` and `source`.
  `download_hosts` lists the exact HTTPS hosts accepted for each automatic
  download type, including redirects.
- `preparation` is an optional ordered list of manual setup steps.
  `first_request` provides the manual smoke-test command after the daily
  runtime starts. Both use `text`, `command` and `source`.
- The optional `context_tokens` is the configured slot size, with a guide
  citation. Use the result copy for retrieval limits.
- `download_gb`, `free_disk_gb`, `peak_gtt_gib` and each `metrics` entry
  record `value`, `source` (guide file and anchor) and `citation` (the
  exact wording, evidence row ID or unit). Download GB copies the guide's
  rounded text-weight and draft/projector totals. Use artifact bytes for
  download estimates and the file-size bar. A null disk plan means the
  guide only gives the download size. Leave room beyond the download.
  Keep GTT scoped to the named run and 128 GB host, and hide it for the
  starting profile and Windows.
- `opencode` is null until verified. A populated value maps recipe IDs
  to objects with `config` (an OpenCode JSON object) and `source` (the
  supporting evidence path relative to the guide repo). Serve a config for
  its matched manual daily recipe on port 8080.
- Guide proof paths in `source`, `command_source`, `runtime_source` and
  `adjustments_source` are relative to the repository root and can include a
  Markdown fragment. Resolve them against the exact guide revision selected
  for the site build. Absolute proof URLs are reserved for external upstream
  evidence such as a release tag, pinned GGUF revision or manifest digest.
  Navigation URLs in `links` lead to the reader's current guide and site.
