"""Tie the December 9 MTP comparison and the issue #35 community result to their raw data."""

import csv
import json
from pathlib import Path
import re
from statistics import median
import unittest

from test_measurement_contracts import load

validator = load("validate_repo")

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "QWEN4_STRIX_HALO.md").read_text()
RAW = ROOT / "data/raw/2026-12-09/qwen4-mtp-update"
OPENCODE = RAW / "opencode-qwen4-vs-qwen3-coder"
RECIPES = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
SECTION = PAGE.split("## December 9: new MTP weights, old against new\n", 1)[1].split("\n## ", 1)[0]
TRY = SECTION.split("### Try the new MTP file with the Q4 recipe\n", 1)[1]
OLD_DRAFT = "qwen4-35b-a3b-gguf/mtp-Qwen4-35B-A3B-Q8_0.gguf"
NEW_DRAFT = "qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf"
NEW_SHA = "26cf4dec3de9cbca3ed3f5a72278b091f86ab90320d4eaffc2b1557b744f7eb2"
NEW_REVISION = "a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11"


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def measured():
    """Recompute every table value from speed.jsonl and context.jsonl."""
    data = {w: {"code": [], "prose": [], "short": [], "doc_ttft": [], "doc_tg": [], "acc": {}} for w in ("old", "new")}
    for run in sorted((RAW / "runs").glob("*-r?-*")):
        which = json.loads((run / "result.json").read_text())["which"]
        for row in rows(run / "speed.jsonl"):
            if row["phase"] != "measured":
                continue
            timings = row["timings"]
            data[which][row["task"]].append(round(timings["predicted_per_second"], 2))
            acc = data[which]["acc"].setdefault(row["task"], [0, 0])
            acc[0] += timings["draft_n_accepted"]
            acc[1] += timings["draft_n"]
        for row in rows(run / "context.jsonl"):
            if row["mode"] == "speed":
                data[which]["doc_ttft"].append(round(row["ttft_s"], 2))
                data[which]["doc_tg"].append(round(row["timings"]["predicted_per_second"], 2))
                acc = data[which]["acc"].setdefault("doc", [0, 0])
                acc[0] += row["timings"]["draft_n_accepted"]
                acc[1] += row["timings"]["draft_n"]
    return data


def cell(values):
    return f"{median(values):.2f} · {min(values):.2f}–{max(values):.2f} · {len(values)}"


def table_row(label):
    return next(line for line in SECTION.splitlines() if line.startswith(f"| {label} |")).replace("**", "")


def bash_blocks(text):
    return re.findall(r"```bash\n(.*?)\n```", text, re.S)


class MtpComparisonTests(unittest.TestCase):
    def test_table_matches_recomputed_raw_values(self):
        data = measured()
        summary = json.loads((RAW / "analyse.json").read_text())["summary"]
        for label, key in (("Code (tok/s)", "code"), ("Prose (tok/s)", "prose"),
                           ("Fresh 32K document, first text (s, lower is better)", "doc_ttft"),
                           ("Extra: 32K document, writing speed (tok/s)", "doc_tg"),
                           ("Extra: short answer (tok/s)", "short")):
            with self.subTest(row=label):
                row = table_row(label)
                for which in ("old", "new"):
                    values = data[which][key]
                    self.assertEqual(values, summary[which][key]["values"])
                    self.assertIn(cell(values), row)
        for label, key in (("Code (tok/s)", "code"), ("Prose (tok/s)", "prose"),
                           ("Fresh 32K document, first text (s, lower is better)", "doc"),
                           ("Extra: short answer (tok/s)", "short")):
            row = table_row(label)
            old, new = data["old"]["acc"][key], data["new"]["acc"][key]
            for accepted, drafted in (old, new):
                self.assertIn(f"{100 * accepted / drafted:.1f}% ({accepted:,}/{drafted:,})", row)

    def test_headline_lines_follow_from_the_medians(self):
        data = measured()
        code = [median(data[w]["code"]) for w in ("old", "new")]
        prose = [median(data[w]["prose"]) for w in ("old", "new")]
        ttft = [median(data[w]["doc_ttft"]) for w in ("old", "new")]
        self.assertIn(f"Code: {code[1]:.1f} tok/s with the new file, {code[0]:.1f} with the old one "
                      f"(+{100 * (code[1] / code[0] - 1):.1f}%).", SECTION)
        self.assertIn(f"Prose: {prose[1]:.1f} tok/s against {prose[0]:.1f} (+{100 * (prose[1] / prose[0] - 1):.1f}%).",
                      SECTION)
        self.assertIn("First words on a fresh 32K-token document: 30.5 s against 30.6 s. No real difference.", SECTION)
        self.assertEqual((round(ttft[1], 1), round(ttft[0] + 1e-9, 1)), (30.5, 30.7))
        self.assertGreater(min(data["new"]["doc_ttft"]), min(data["old"]["doc_ttft"]))  # ranges overlap
        for key in ("code", "prose"):
            self.assertEqual(len(data["old"][key]), 6)
            self.assertEqual(len(data["new"][key]), 6)
            self.assertGreater(min(data["new"][key]), max(data["old"][key]))
        self.assertIn("Six runs per file (nine for the 32K document), taken in turns.", SECTION)

    def test_try_section_reuses_recipe_two_with_only_the_new_draft_file(self):
        recipe = next(r for r in RECIPES["recipes"] if r["id"] == "llama-long-docs")
        download, server = bash_blocks(TRY)
        self.assertEqual(server, recipe["command"].replace(OLD_DRAFT, NEW_DRAFT))
        self.assertEqual(recipe["command"].count(OLD_DRAFT), 1)
        self.assertIn(f"/resolve/{NEW_REVISION}/mtp-Qwen4-35B-A3B-Q8_0.gguf", download)
        self.assertIn(f"'{NEW_SHA}' '{NEW_DRAFT}'", download)
        self.assertTrue(download.endswith("sha256sum --check"))
        self.assertIn("2,006,806,176 bytes", TRY)
        self.assertIn("We have not tested the new file with the `Q8_0` recipe 3 yet.", TRY)
        # The measured command is the same server command with the measurement port.
        for run in sorted((RAW / "runs").glob("*-new")):
            measured_command = (run / "command.txt").read_text().strip()
            self.assertEqual(measured_command.replace("--port 18741", "--port 8080"),
                             " ".join(server.replace("\\\n", " ").split()))

    def test_recipes_still_pin_the_older_mtp_file(self):
        mtp = RECIPES["artifacts"]["mtp-Qwen4-35B-A3B-Q8_0.gguf"]
        self.assertEqual(mtp["sha256"], "665a2bdff3350c3fece326cb27c93d181ef1a24eeaf7490cc07b9127714ab0e4")
        self.assertIn("/06c1bf24df22f0045948928730f4ac8169a81f30/", mtp["url"])
        self.assertEqual(mtp["bytes"], 2006806176)
        versions = (RAW / "versions.txt").read_text()
        self.assertIn(f"{NEW_SHA}  {NEW_DRAFT}", versions)
        self.assertIn(f"{mtp['sha256']}  {OLD_DRAFT}", versions)

    def test_new_anchors_exist(self):
        headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", PAGE, re.M)}
        for anchor in ("december-9-new-mtp-weights-old-against-new", "try-the-new-mtp-file-with-the-q4-recipe"):
            self.assertIn(anchor, headings)
        self.assertIn("(#try-the-new-mtp-file-with-the-q4-recipe)", PAGE)


class OpenCodeComparisonTests(unittest.TestCase):
    def test_paragraph_matches_the_run_summaries(self):
        runs = {}
        for folder in sorted(OPENCODE.iterdir()):
            label = folder.name.split("-")[1]
            summary = json.loads((folder / "summary.json").read_text())
            runs[label] = summary
            with self.subTest(run=label):
                self.assertEqual(summary["label"], label)
                self.assertTrue(summary["passed"])
                self.assertEqual(summary["tests_passed"], 4)
                self.assertEqual(summary["tool_errors"], 0)
                self.assertIn("# pass 4\n# fail 0", (folder / "verification.stdout").read_text())
        self.assertEqual(sorted(runs), ["c1", "c2", "c3", "q1", "q2", "q3"])
        self.assertEqual({runs[f"q{i}"]["task_turns"] for i in (1, 2, 3)}, {5})
        self.assertEqual({runs[f"c{i}"]["task_turns"] for i in (1, 2, 3)}, {7, 8})
        gaps = [runs[f"c{i}"]["runtime"]["wall_s"] - runs[f"q{i}"]["runtime"]["wall_s"] for i in (1, 2, 3)]
        self.assertTrue(all(1 <= gap <= 3 for gap in gaps), gaps)
        self.assertIn("Qwen4 needed fewer turns (5 against 7 or 8) and finished 1 to 3 seconds sooner per run.", PAGE)
        self.assertIn("(data/raw/2026-12-09/qwen4-mtp-update/opencode-qwen4-vs-qwen3-coder/)", PAGE)


class RawBundlePrivacyTests(unittest.TestCase):
    def test_redacted_bundle_has_no_private_machine_details(self):
        # Assembled at run time so this file does not match its own scan.
        forbidden = [re.compile("/" + "home/"), re.compile(r"\b[\w-]+-GTR" + r"-Pro\b"),
                     re.compile(r"\." + "service\b"), re.compile("api" + r"\.sock"),
                     re.compile(r'"' + r'pid"\s*:'), re.compile("other_llama" + "_ticks")]
        files = [p for p in RAW.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 50)
        for path in files:
            self.assertNotEqual(path.suffix, ".gguf")
            text = path.read_text(encoding="utf-8")
            for pattern in forbidden + list(validator.DOC_SENSITIVE_PATTERNS.values()):
                with self.subTest(path=path.relative_to(ROOT).as_posix(), pattern=pattern.pattern):
                    self.assertIsNone(pattern.search(text))
        self.assertFalse([p for p in RAW.rglob("work") if p.is_dir()])


class CommunityResultTests(unittest.TestCase):
    def test_issue_35_stays_out_of_headline_claims(self):
        issue = "strix-halo-guide/issues/35"
        self.assertNotIn(issue, (ROOT / "data/headline_claims.csv").read_text())
        with (ROOT / "data/community_results.csv").open(newline="") as handle:
            rows35 = [row for row in csv.DictReader(handle) if row["source"].endswith(issue)]
        self.assertEqual(len(rows35), 4)
        self.assertTrue(all(row["status"] == "community-reported" for row in rows35))
        self.assertIn("[fs35]: https://github.com/hogeheer499-commits/" + issue, PAGE)
        self.assertIn("#### 40 real coding tasks on two Corsair boxes — Fail-Safe (Gufo 0.40.0, ROCm/HIP)", PAGE)
        self.assertIn("It is community evidence. We have not reproduced it", PAGE)


if __name__ == "__main__":
    unittest.main()
