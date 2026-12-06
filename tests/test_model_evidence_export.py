"""Offline checks of the versioned model-evidence schema and its CSV inputs."""

from collections import Counter
import csv
import json
import math
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from test_measurement_contracts import load


ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "data/strix_halo_models.json"
exporter = load("export_strix_halo_models")

METRICS = {
    "benchmark": {"model_size_bytes", "model_size_gib", "prompt_tokens", "context_tokens",
                  "pp_test_tokens", "tg_test_tokens", "pp_tps", "tg_tps"},
    "community_report": {"pp_tps", "tg_tps", "stddev_pp", "stddev_tg"},
    "speculative": {"draft_n", "prompts", "n_predict", "mean_tps", "min_tps", "max_tps"},
    "server": {"aggregate_tps_mean", "mean_ttft_s", "p95_ttft_s",
               "repeat_mean_p95_request_mean_decode_interval_ms"},
}
SOURCE_KIND = {
    "data/benchmarks.csv": "benchmark",
    "data/community_results.csv": "community_report",
    "data/mtp_speculative.csv": "speculative",
    "data/server_shootout.csv": "server",
}


class ModelEvidenceExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = EXPORT.read_bytes()
        cls.data = json.loads(cls.raw)

    def test_versioned_schema_and_reproducible_export(self):
        self.assertEqual(self.raw, exporter.render(ROOT).encode("utf-8"))
        self.assertEqual(set(self.data), {"schema_version", "canonical_url", "attribution", "license", "records"})
        self.assertEqual(self.data["schema_version"], 1)
        self.assertEqual(self.data["canonical_url"], "https://strixhaloguide.com/")
        self.assertEqual(self.data["attribution"], "Strix Halo Guide")
        self.assertEqual(set(self.data["license"]), {"id", "url", "scope"})
        self.assertEqual(self.data["license"]["id"], "CC-BY-4.0")
        self.assertEqual(self.data["license"]["url"], "https://creativecommons.org/licenses/by/4.0/")
        self.assertTrue(self.data["license"]["scope"])

        self.assertIsInstance(self.data["records"], list)
        labels = Counter()
        for item in self.data["records"]:
            with self.subTest(provenance=item["provenance"]):
                self.assertEqual(set(item), {
                    "model", "quantization", "record_kind", "evidence_label", "source_status", "date",
                    "runtime", "build_or_version", "backend", "scope", "metrics", "provenance",
                })
                self.assertIsInstance(item["model"], str)
                self.assertTrue(item["model"])
                for field in ("quantization", "date", "runtime", "build_or_version", "backend"):
                    self.assertTrue(item[field] is None or isinstance(item[field], str))
                self.assertIsInstance(item["scope"], dict)
                self.assertTrue(all(x is None or isinstance(x, str) for x in item["scope"].values()))
                self.assertEqual(set(item["provenance"]), {
                    "csv_path", "csv_line", "evidence_url", "contributor", "model_size_source",
                })
                self.assertEqual(item["record_kind"], SOURCE_KIND[item["provenance"]["csv_path"]])
                self.assertIs(type(item["provenance"]["csv_line"]), int)
                self.assertGreaterEqual(item["provenance"]["csv_line"], 2)
                url = urlsplit(item["provenance"]["evidence_url"])
                self.assertEqual(url.scheme, "https")
                self.assertTrue(url.hostname)

                label = item["evidence_label"]
                labels[label] += 1
                self.assertEqual(set(item["metrics"]), set() if label == "untested" else METRICS[item["record_kind"]])
                for value in item["metrics"].values():
                    self.assertTrue(value is None or (type(value) in (int, float) and math.isfinite(value)))
        self.assertEqual(set(labels), {"first_party", "community", "untested"})

    def test_each_row_has_matching_source_identity_and_measurements(self):
        expected = {}
        for csv_path in SOURCE_KIND:
            with (ROOT / csv_path).open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    if row["model"] not in ("", "pending"):
                        expected[csv_path, reader.line_num] = row
        for item in self.data["records"]:
            source = item["provenance"]
            location = (source["csv_path"], source["csv_line"])
            with self.subTest(location=location):
                row = expected.pop(location)
                self.assertEqual(item["model"], row["model"])
                self.assertEqual(item["source_status"], row["status"])
                label = {"community-reported": "community", "candidate-not-measured": "untested"}.get(
                    row["status"], "first_party"
                )
                self.assertEqual(item["evidence_label"], label)
                if row["source"].startswith("https://"):
                    self.assertEqual(source["evidence_url"], row["source"])
                else:
                    self.assertTrue((ROOT / row["source"]).exists())
                    self.assertTrue(source["evidence_url"].startswith(
                        "https://github.com/hogeheer499-commits/strix-halo-guide/"
                    ))
                self.assertEqual(source["contributor"], row.get("contributor") or None)
                self.assertEqual(source["model_size_source"], row.get("model_size_source") or None)
                if source["model_size_source"]:
                    self.assertTrue((ROOT / source["model_size_source"]).is_file())
                for field, value in item["metrics"].items():
                    raw = row[field]
                    self.assertEqual(value, None if raw in ("", "not stated", "n/a", "pending") else float(raw))
        self.assertEqual(expected, {})

    def test_direct_runs_keep_test_lengths_separate_from_filled_context(self):
        direct = [r for r in self.data["records"]
                  if r["record_kind"] == "benchmark" and r["scope"]["evidence_class"] == "direct-llama-bench"]
        self.assertEqual(len(direct), 81)
        self.assertEqual(sum(r["provenance"]["model_size_source"] is not None for r in direct), 66)
        for item in direct:
            with self.subTest(provenance=item["provenance"]):
                m = item["metrics"]
                self.assertIsNone(m["prompt_tokens"])
                self.assertIsNone(m["context_tokens"])
                self.assertEqual(m["pp_test_tokens"], 512 if m["pp_tps"] is not None else None)
                self.assertEqual(m["tg_test_tokens"], 128 if m["tg_tps"] is not None else None)
        self.assertEqual(sum(r["metrics"]["pp_test_tokens"] is None for r in direct), 1)

        deepseek = next(r for r in direct if r["model"].startswith("DeepSeek V4 Flash"))
        with (ROOT / deepseek["provenance"]["model_size_source"]).open(newline="") as handle:
            runs = {(int(r["n_prompt"]), int(r["n_gen"]), int(r["n_depth"])) for r in csv.DictReader(handle)}
        self.assertEqual(runs, {(512, 0, 0), (0, 128, 0)})

    def test_community_mtp_contributor_is_preserved(self):
        imported = [r for r in self.data["records"] if r["record_kind"] == "speculative"
                    and r["provenance"]["evidence_url"].endswith("/community-gmktec-mtp-issue18")]
        self.assertEqual(len(imported), 3)
        self.assertEqual({r["provenance"]["contributor"] for r in imported}, {"mottledMantis"})


if __name__ == "__main__":
    unittest.main()
