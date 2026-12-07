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
  supporting evidence link). Serve a config only for its matched recipe.
  In the helper, a provider whose `options.baseURL` is a numeric IPv4
  loopback endpoint ending in `/v1` gets this session's port and API key.
