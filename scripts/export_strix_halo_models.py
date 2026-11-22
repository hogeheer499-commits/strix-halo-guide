#!/usr/bin/env python3
"""Export cited Strix Halo model evidence as a deterministic JSON dataset."""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import quote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path("data/strix_halo_models.json")
SITE = "https://strixhaloguide.com/"
REPOSITORY = "https://github.com/hogeheer499-commits/strix-halo-guide"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
LABELS = {
    "measured-local": "first_party",
    "historical-local": "first_party",
    "measured-local-real-world": "first_party",
    "measured-local-negative": "first_party",
    "smoke-test": "first_party",
    "community-reported": "community",
    "candidate-not-measured": "untested",
}
# Each source names its own metric, workload and build scope. Throughputs from
# different files need not describe the same task, harness or aggregation.
TABLES = {
    "benchmarks.csv": (
        "benchmark", "tool", "build_or_version",
        "system kernel mesa_or_driver driver evidence_class speculation notes",
        "model_size_bytes model_size_gib prompt_tokens context_tokens pp_test_tokens tg_test_tokens pp_tps tg_tps",
    ),
    "community_results.csv": (
        "community_report", "tool_build", None,
        "system cpu_gpu ram_bios_uma os_kernel mesa_or_rocm workload notes",
        "pp_tps tg_tps stddev_pp stddev_tg",
    ),
    "mtp_speculative.csv": (
        "speculative", "tool", "build_or_version",
        "system kernel mesa_or_driver driver model_source spec_type server_flags run_id notes",
        "draft_n prompts n_predict mean_tps min_tps max_tps",
    ),
    "server_shootout.csv": (
        "server", "server", "tool_build",
        "driver api_surface endpoint_tested streaming_tested tool_calling_tested concurrency "
        "max_context tokens_per_request limitations notes",
        "aggregate_tps_mean mean_ttft_s p95_ttft_s repeat_mean_p95_request_mean_decode_interval_ms",
    ),
}


def optional(value):
    return None if value in ("", "not stated", "n/a", "pending") else value


def quantity(value):
    value = optional(value)
    if value is None:
        return None
    return int(value) if value.isdecimal() else float(value)


def evidence_url(root, source):
    url = urlsplit(source)
    if url.scheme == "https" and url.hostname:
        return source
    local = root / source
    if Path(source).is_absolute() or not source or not local.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Unexpected evidence locator: {source!r}")
    if not local.exists():
        raise ValueError(f"Missing local evidence: {source}")
    view = "tree" if local.is_dir() else "blob"
    return f"{REPOSITORY}/{view}/main/{quote(source)}"


def records(root):
    for filename, (kind, runtime_column, build_column, scope_columns, metric_columns) in TABLES.items():
        csv_path = Path("data", filename)
        with (root / csv_path).open(encoding="utf-8", newline="") as source_file:
            reader = csv.DictReader(source_file)
            for row in reader:
                label = LABELS[row["status"]]
                model = optional(row["model"])
                if model is None:
                    # A bare runtime candidate has no model to index.
                    continue
                yield {
                    "model": model,
                    "quantization": optional(row["quant"]),
                    "record_kind": kind,
                    "evidence_label": label,
                    "source_status": row["status"],
                    "date": optional(row["date"]),
                    "runtime": optional(row[runtime_column]),
                    "build_or_version": optional(row[build_column]) if build_column else None,
                    "backend": optional(row["backend"]),
                    "scope": {column: optional(row[column]) for column in scope_columns.split()},
                    "metrics": {} if label == "untested" else {
                        column: quantity(row[column]) for column in metric_columns.split()
                    },
                    "provenance": {
                        "csv_path": csv_path.as_posix(),
                        "csv_line": reader.line_num,
                        "evidence_url": evidence_url(root, row["source"]),
                        "contributor": optional(row.get("contributor", "")),
                        "model_size_source": optional(row.get("model_size_source", "")),
                    },
                }


def render(root=ROOT):
    dataset = {
        "schema_version": 1,
        "canonical_url": SITE,
        "attribution": "Strix Halo Guide",
        "license": {
            "id": "CC-BY-4.0",
            "url": LICENSE_URL,
            "scope": "The guide's selection and normalization of data in this export.",
        },
        "records": list(records(root)),
    }
    return json.dumps(dataset, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the committed export is stale")
    args = parser.parse_args()
    path = ROOT / OUTPUT
    generated = render()
    if args.check:
        if not path.is_file() or path.read_bytes() != generated.encode("utf-8"):
            parser.exit(1, f"{OUTPUT} is stale; rerun {Path(__file__).name}.\n")
    else:
        path.write_text(generated, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
