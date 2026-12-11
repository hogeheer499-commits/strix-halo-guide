"""Tie the December 10 MTP draft-depth section, the Ciru MASTERCLASS entry and the README start line to their sources."""

import hashlib
import json
from pathlib import Path
import re
from statistics import median
import unittest

from test_measurement_contracts import load

validator = load("validate_repo")

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "QWEN4_STRIX_HALO.md").read_text()
README = (ROOT / "README.md").read_text()
RAW = ROOT / "data/raw/2026-12-10/qwen4-mtp-draft-depth"
RAW_README = (RAW / "README.md").read_text()
IOMMU_RAW = ROOT / "data/raw/2026-12-10/qwen4-iommu-gpu"
RECIPES = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
SECTION = PAGE.split("## MTP draft depth\n", 1)[1].split("\n## ", 1)[0]
RECIPE = SECTION.split("### Code recipe with draft depth 4\n", 1)[1]
DEC9 = PAGE.split("## December 9: new MTP weights, old against new\n", 1)[1].split("\n## ", 1)[0]
DEC9_TRY = DEC9.split("### Try the new MTP file with the Q4 recipe\n", 1)[1]
CIRU = PAGE.split("#### Ciru MASTERCLASS\n", 1)[1].split("**Measured on our Beelink", 1)[0]
OLD_DRAFT = "qwen4-35b-a3b-gguf/mtp-Qwen4-35B-A3B-Q8_0.gguf"
NEW_DRAFT = "qwen4-mtp-a13293c9/mtp-Qwen4-35B-A3B-Q8_0.gguf"
DEPTHS = {"new": (2, 3, 4, 5, 7), "old": (2, 4)}
TASKS = ("code", "prose", "short")
# Fenced code blocks of README.md at 4b6554e (61 blocks, fence lines included, joined with "\n\0\n").
README_BLOCKS = (61, "bc81a6499623237fe4a12fa1e6537914783042ec511363fdd9b43ce60f4a6ef3")
# The site line for /qwen4-strix-halo/ repeats this guide sentence word for word.
SITE_LINE = ("With the new MTP file, guessing up to 4 tokens instead of 2 raised output from 81.7 to 91.1 tok/s "
             "(+11.5%) on our Beelink's Python prompt.")
# The site links that line to #mtp-draft-depth with the section's bold first line as link text.
SITE_LINK = "December 10: deeper MTP drafts for code"
FS_IDEA = "https://github.com/hogeheer499-commits/strix-halo-guide/issues/35#issuecomment-7572839914"
FS_REPLY = "https://github.com/hogeheer499-commits/strix-halo-guide/issues/35#issuecomment-7590275818"
DISCUSSION = "https://github.com/hogeheer499-commits/strix-halo-guide/discussions/36"
# Maker's claims, read from benchmarks/v60-dflash2-sozo.json (SHA-256 736c7383…4c4d) and benchmarks/mtp-1207-sozo.json
# (SHA-256 6fff9a37…4cc2) of ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS, identical at c73767c and dc001c12.
CIRU_REV = "dc001c12c613709035cf9ea5185a0a2a48781c21"
CIRU_POOLED = {"dflash": 185.16, "mtp": 148.36, "ar": 79.78}
CIRU_DFLASH = {"code": 172.19, "math": 215.51, "json": 178.47, "prose": 131.66, "refactor": 290.15, "long_ctx": 188.25}
CIRU_PARITY_1207 = {3: "4/4", 4: "0/4", 5: "0/4"}
# v60-dflash2-sozo.json, sealed_6prompt_greedy: two flags per workload, exact_match_vs_ar and exact_match_vs_v57_mtp,
# each true for all six workloads (exact_parity_vs_ar and exact_parity_vs_v57_mtp: "6/6").
CIRU_V60_MATCHES = {"exact_match_vs_ar": "6/6", "exact_match_vs_v57_mtp": "6/6"}
# Ollama qwen4:35b-a3b: the manifest we pinned on December 6 (see the Ollama section), still served on December 10.
OLLAMA_MANIFEST = "2590105c1e3f"


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def measured():
    """Recompute every table value from the measured rows of runs/*/speed.jsonl (speeds unrounded)."""
    data = {}
    for run in sorted((RAW / "runs").iterdir()):
        result = json.loads((run / "result.json").read_text())
        key = (result["which"], int(result["label"][1:]))
        entry = data.setdefault(key, {"sessions": [], **{t: {"v": [], "acc": [0, 0], "len": [], "end": []} for t in TASKS}})
        entry["sessions"].append(run.name)
        for row in rows(run / "speed.jsonl"):
            if row["phase"] != "measured":
                continue
            task = entry[row["task"]]
            task["v"].append(row["timings"]["predicted_per_second"])
            task["acc"][0] += row["timings"]["draft_n_accepted"]
            task["acc"][1] += row["timings"]["draft_n"]
            task["len"].append(row["usage"]["completion_tokens"])
            task["end"].append(row["finish_reason"])
    return data


def med(which, depth, task):
    return median(measured()[(which, depth)][task]["v"])


def pct(a, b):
    return 100 * (a / b - 1)


def cell(task):
    """Median, lowest and highest from the unrounded speeds, rounded only for display."""
    v, (accepted, drafted) = task["v"], task["acc"]
    return f"{median(v):.2f} · {min(v):.2f}–{max(v):.2f} · {100 * accepted / drafted:.1f}% ({accepted:,}/{drafted:,})"


def table_row(depth):
    line = next(line for line in SECTION.splitlines() if re.match(rf"\| {depth}( \(recipe 2\))? \|", line))
    return [c.strip().replace("**", "") for c in line.strip("|").split("|")]


def bash_blocks(text):
    return re.findall(r"```bash\n(.*?)\n```", text, re.S)


def one_line(block):
    return " ".join(block.replace("\\\n", " ").split())


def readme_blocks(text):
    out, cur, fence = [], None, None
    for line in text.split("\n"):
        match = re.match(r"^(\s*)(`{3,}|~{3,})", line)
        if cur is None and match:
            cur, fence = [line], match.group(2)
        elif cur is not None:
            cur.append(line)
            if line.strip().startswith(fence[0] * len(fence)) and line.strip().strip(fence[0]) == "":
                out.append("\n".join(cur))
                cur = None
    return out


class DraftDepthTableTests(unittest.TestCase):
    def test_runs_cover_the_published_depths_and_change_only_the_depth(self):
        data = measured()
        self.assertEqual(sorted(data), sorted((w, d) for w, ds in DEPTHS.items() for d in ds))
        base = {"new": None, "old": None}
        for run in sorted((RAW / "runs").iterdir()):
            result = json.loads((run / "result.json").read_text())
            command = (run / "command.txt").read_text().strip()
            depth = int(result["label"][1:])
            with self.subTest(run=run.name):
                self.assertTrue(run.name.endswith(f"-{result['label']}-{result['which']}"))
                self.assertIn(f"--spec-draft-n-max {depth} ", command)
                self.assertIn(f"--spec-draft-model {NEW_DRAFT if result['which'] == 'new' else OLD_DRAFT} ", command)
                self.assertEqual(result["mtp_file"], NEW_DRAFT if result["which"] == "new" else OLD_DRAFT)
                self.assertFalse(result["other_gpu_work_seen"])
                self.assertEqual(result["stop"]["returncode"], 0)
                self.assertIn(f"loading draft model '{result['mtp_file']}'", (run / "server.log").read_text())
                generic = command.replace(f"--spec-draft-n-max {depth} ", "--spec-draft-n-max N ")
                if result["which"] == "old":
                    generic = generic.replace(OLD_DRAFT, NEW_DRAFT)
                base["new"] = base["new"] or generic
                self.assertEqual(generic, base["new"])
                for line in rows(run / "guard.jsonl"):
                    if "power_profile" in line:
                        self.assertEqual(line["power_profile"], "balanced")
        self.assertEqual({k: len(v["sessions"]) for k, v in data.items()},
                         {("new", 2): 2, ("new", 3): 1, ("new", 4): 1, ("new", 5): 1, ("new", 7): 1,
                          ("old", 2): 2, ("old", 4): 2})

    def test_table_matches_recomputed_raw_values(self):
        data = measured()
        columns = [("code", "new"), ("code", "old"), ("prose", "new"), ("prose", "old"), ("short", "new"),
                   ("short", "old")]
        for depth in (2, 3, 4, 5, 7):
            row = table_row(depth)
            runs = {w: len(data[(w, depth)]["code"]["v"]) for w in ("new", "old") if (w, depth) in data}
            starts = {w: len(data[(w, depth)]["sessions"]) for w in runs}
            if len(set(runs.values())) == 1:
                self.assertEqual(row[1], f"{runs['new']} ({starts['new']})")
            else:
                self.assertEqual(row[1], f"new {runs['new']} ({starts['new']}), old {runs['old']} ({starts['old']})")
            for index, (task, which) in enumerate(columns, start=2):
                with self.subTest(depth=depth, task=task, which=which):
                    if (which, depth) in data:
                        self.assertEqual(row[index], cell(data[(which, depth)][task]))
                    else:
                        self.assertEqual(row[index], "not tested")

    def test_bold_marks_the_fastest_depth_in_each_column(self):
        data = measured()
        lines = [line for line in SECTION.splitlines() if re.match(r"\| [2-7]( \(recipe 2\))? \|", line)]
        for index, (task, which) in enumerate([("code", "new"), ("code", "old"), ("prose", "new"), ("prose", "old"),
                                               ("short", "new"), ("short", "old")], start=2):
            best = max(DEPTHS[which], key=lambda d: median(data[(which, d)][task]["v"]))
            bold = [int(line.split("|")[1].split()[0]) for line in lines if line.split("|")[index + 1].strip().startswith("**")]
            self.assertEqual(bold, [best], (task, which))
        self.assertIn("Bold: the fastest depth in each column.", SECTION)

    def test_summary_file_matches_the_recomputed_values(self):
        data = measured()
        summary = json.loads((RAW / "summary.json").read_text())["settings"]
        self.assertEqual(len(summary), len(data))
        for (which, depth), entry in data.items():
            stored = summary[f"{which}-{depth}"]
            self.assertEqual(stored["sessions"], [f"runs/{s}" for s in entry["sessions"]])
            for task in TASKS:
                with self.subTest(which=which, depth=depth, task=task):
                    t = stored["tasks"][task]
                    self.assertEqual(t["values"], entry[task]["v"])
                    self.assertEqual((t["draft_n_accepted"], t["draft_n"]), tuple(entry[task]["acc"]))
                    # Median first, then round: the stored median is not the median of rounded speeds.
                    self.assertEqual(t["median"], round(median(entry[task]["v"]), 2))
                    self.assertEqual((t["min"], t["max"]), (round(min(entry[task]["v"]), 2),
                                                            round(max(entry[task]["v"]), 2)))
        self.assertIn("median, min and max are computed from the unrounded values",
                      json.loads((RAW / "summary.json").read_text())["note"])
        self.assertIn("unrounded; the median, minimum and maximum are computed from those values", RAW_README)

    def test_medians_are_rounded_after_taking_the_median(self):
        # The eight cells where rounding first would shift the median by 0.01 (December 10 review).
        expected = {("new", 2, "code"): "81.70", ("new", 3, "code"): "88.35", ("new", 3, "prose"): "52.39",
                    ("new", 4, "prose"): "46.06", ("old", 4, "prose"): "43.07", ("old", 4, "short"): "48.90",
                    ("new", 5, "code"): "91.83", ("new", 7, "short"): "37.76"}
        for (which, depth, task), text in expected.items():
            with self.subTest(which=which, depth=depth, task=task):
                self.assertEqual(f"{med(which, depth, task):.2f}", text)
                rounded_first = median([round(v, 2) for v in measured()[(which, depth)][task]["v"]])
                self.assertNotEqual(f"{rounded_first:.2f}", text)
        self.assertIn("Medians are taken from the unrounded speeds, then rounded.", SECTION)

    def test_headline_and_bullets_follow_from_the_medians(self):
        code = {d: med("new", d, "code") for d in DEPTHS["new"]}
        old = {d: med("old", d, "code") for d in DEPTHS["old"]}
        self.assertIn(SITE_LINE, SECTION)
        self.assertEqual(f"With the new MTP file, guessing up to 4 tokens instead of 2 raised output from "
                         f"{code[2]:.1f} to {code[4]:.1f} tok/s (+{pct(code[4], code[2]):.1f}%) on our Beelink's "
                         "Python prompt.", SITE_LINE)
        self.assertEqual((f"{pct(code[4], code[2]):.1f}", f"{code[4]:.1f}", f"{code[2]:.1f}"), ("11.5", "91.1", "81.7"))
        self.assertIn(f"Python prompt, new MTP file: {code[4]:.1f} tok/s at depth 4 and {code[5]:.1f} at depth 5, "
                      f"against {code[2]:.1f} at depth 2 (+{pct(code[4], code[2]):.1f}% and "
                      f"+{pct(code[5], code[2]):.1f}%). At depth 7 it fell back to {code[7]:.1f}.", SECTION)
        acc = {k: 100 * v["code"]["acc"][0] / v["code"]["acc"][1] for k, v in measured().items()}
        self.assertIn(f"Python prompt, old MTP file: {old[4]:.1f} tok/s at depth 4 against {old[2]:.1f} at depth 2 "
                      f"(−{-pct(old[4], old[2]):.1f}%). Its draft acceptance fell from {acc[('old', 2)]:.1f}% to "
                      f"{acc[('old', 4)]:.1f}%; with the new file it fell from {acc[('new', 2)]:.1f}% to "
                      f"{acc[('new', 4)]:.1f}%.", SECTION)
        prose = {d: med("new", d, "prose") for d in (2, 4)}
        short = {d: med("new", d, "short") for d in (2, 4)}
        # One decimal straight from the unrounded median (55.0498 -> 55.0), never from an already rounded value.
        self.assertEqual(f"{prose[2]:.1f}", "55.0")
        self.assertIn(f"At depth 4, the new file slowed from {prose[2]:.1f} to {prose[4]:.1f} tok/s on our prose prompt "
                      f"(−{-pct(prose[4], prose[2]):.1f}%) and from {short[2]:.1f} to {short[4]:.1f} on our "
                      f"short-answer prompt (−{-pct(short[4], short[2]):.1f}%).", SECTION)
        for which in ("new", "old"):
            for task in ("prose", "short"):
                fastest = max(DEPTHS[which], key=lambda d: med(which, d, task))
                self.assertEqual(fastest, 2, (which, task))
                self.assertLess(med(which, 4, task), med(which, 2, task))
        self.assertLess(old[4], old[2])
        self.assertIn("Our prose and short-answer prompts both ran slower at depth 4, so we keep depth 2 as the default.",
                      SECTION)
        self.assertIn("The older MTP file also slowed down on the Python prompt at depth 4.", SECTION)
        self.assertNotIn("made code", SECTION)

    def test_fail_safe_paragraph(self):
        gain2 = pct(med("new", 2, "code"), med("old", 2, "code"))
        gain4 = pct(med("new", 4, "code"), med("old", 4, "code"))
        self.assertIn(f"on our Python prompt, the new file was {gain2:.1f}% faster than the old one at depth 2 and "
                      f"{gain4:.1f}% faster at depth 4.", SECTION)
        self.assertIn("**Consistent with Fail-Safe's guess.**", SECTION)
        self.assertIn(f"]({FS_IDEA})", SECTION)
        self.assertIn(f"]({FS_REPLY})", SECTION)
        self.assertIn("not acceptance per position", SECTION)
        self.assertIsNone(re.search(r"\bprov(e|es|en|ed)\b|\bconfirm", SECTION, re.I))

    def test_answer_lengths_and_endings(self):
        data = measured()
        self.assertEqual({n for v in data.values() for n in v["code"]["len"]}, {119})
        prose = [n for v in data.values() for n in v["prose"]["len"]]
        self.assertEqual((min(prose), max(prose)), (176, 214))
        self.assertIn(f"Prose answers were {min(prose)}–{max(prose)} tokens long", SECTION)
        self.assertIn("Every measured answer to our Python prompt was 119 tokens long.", SECTION)
        self.assertIn("We used the [recipe 2](#try-the-new-mtp-file-with-the-q4-recipe) server settings for both MTP "
                      "files", SECTION)
        self.assertIn("Answers to the Python prompt (`code`) were 119 tokens long in every measured run.", RAW_README)
        ends = data[("new", 4)]
        self.assertEqual([e for t in TASKS for e in ends[t]["end"]], ["stop"] * 6)
        self.assertIn("with the new file at depth 4, all six measured requests ended normally", RECIPE)
        self.assertIn(f"Prose answers differed between depths ({min(prose)}–{max(prose)} tokens)", RAW_README)

    def test_gpu_busy_before_start_is_described_without_a_cause(self):
        busy = {}
        for run in sorted((RAW / "runs").iterdir()):
            which = json.loads((run / "result.json").read_text())["which"]
            before = next(line for line in rows(run / "guard.jsonl") if line["phase"] == "before-start")
            busy.setdefault(which, []).append(before["gpu_busy"])
        self.assertEqual({w: v[0] for w, v in busy.items()}, {"new": 0, "old": 0})
        later = [b for v in busy.values() for b in v[1:]]
        self.assertEqual((min(later), max(later)), (65, 69))
        self.assertIn(f"showed {min(later)}–{max(later)}% busy. Our activity check raised no flags "
                      "(`other_gpu_work_seen: false`). The snapshots do not identify the source of the GPU load.",
                      RAW_README)
        self.assertNotIn("running average", RAW_README)

    def test_iommu_was_on_for_these_runs(self):
        boot = (IOMMU_RAW / "boot-check.txt").read_text()
        current = boot.split("-- boot 0 (covers the December 10 runs", 1)[1]
        self.assertNotIn("amd_iommu=off", current.split("\n-- boot 0, now: grep", 1)[0])
        self.assertIn("  0 <boot-id> Thu 2026-12-10 04:31:51 CET", boot)
        started = [json.loads((run / "result.json").read_text())["started"] for run in (RAW / "runs").iterdir()]
        self.assertTrue(all(s >= "2026-12-10T04:31:51" for s in started))
        self.assertIn("IOMMU was on for these runs and off on December 9", SECTION)


class CodeRecipeTests(unittest.TestCase):
    def test_recipe_changes_only_the_draft_depth(self):
        (server,) = bash_blocks(RECIPE)
        dec9_server = bash_blocks(DEC9_TRY)[1]
        self.assertEqual(server, dec9_server.replace("--spec-draft-n-max 2", "--spec-draft-n-max 4"))
        self.assertEqual(dec9_server.count("--spec-draft-n-max 2"), 1)
        recipe = next(r for r in RECIPES["recipes"] if r["id"] == "llama-long-docs")["command"]
        self.assertEqual(one_line(server),
                         one_line(recipe.replace(OLD_DRAFT, NEW_DRAFT).replace("--spec-draft-n-max 2",
                                                                               "--spec-draft-n-max 4")))
        self.assertIn("with one change: `--spec-draft-n-max 4` instead of `2`.", RECIPE)

    def test_recipe_is_the_measured_command_with_the_guide_port(self):
        (server,) = bash_blocks(RECIPE)
        (run,) = sorted((RAW / "runs").glob("*-n4-new"))
        measured_command = (run / "command.txt").read_text().strip()
        self.assertEqual(measured_command.replace("--port 18743", "--port 8080"), one_line(server))
        self.assertIn("with the guide's folder names and port 8080 (we measured on port 18743)", RECIPE)

    def test_choice_of_four_over_five(self):
        code = (med("new", 4, "code"), med("new", 5, "code"))
        self.assertIn(f"depth 5 was {pct(code[1], code[0]):.1f}% faster on our Python prompt, but slower on our prose "
                      f"({med('new', 5, 'prose'):.1f} against {med('new', 4, 'prose'):.1f} tok/s) and short-answer "
                      f"prompts ({med('new', 5, 'short'):.1f} against {med('new', 4, 'short'):.1f}).", RECIPE)

    def test_untested_cases_are_named(self):
        self.assertIn("We tested one prompt per task. We did not test a fresh 32K document, Ollama, the `Q8_0` recipe 3 "
                      "or thinking mode at these depths.", RECIPE)
        # Ollama bundles its weights in one model blob; we only say its tag still points to the December 6 manifest.
        self.assertIn(f"As of December 10, Ollama's `qwen4:35b-a3b` tag still points to the manifest we tested on "
                      f"December 6 (`{OLLAMA_MANIFEST}`). [Reference manifest][ollmanifest]", RECIPE)
        self.assertIn(f"pinned manifest `{OLLAMA_MANIFEST}`", PAGE)
        self.assertIn("\n[ollmanifest]: https://registry.ollama.ai/v2/library/qwen4/manifests/35b-a3b\n", PAGE)
        self.assertNotIn("still ships the older MTP file", PAGE)
        self.assertIn("The local setup helper and the recipes above still use depth 2.", RECIPE)
        self.assertEqual({m for m in re.findall(r"--spec-draft-n-max (\d)", RECIPES["recipes"].__repr__())}, {"2"})


class AnchorAndLinkTests(unittest.TestCase):
    NEW_ANCHORS = ("mtp-draft-depth", "code-recipe-with-draft-depth-4", "ciru-masterclass")

    def test_github_slugs(self):
        headings = [validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", PAGE, re.M)]
        for anchor in self.NEW_ANCHORS + ("qwen4-on-the-npu-december-10", "try-the-new-mtp-file-with-the-q4-recipe"):
            with self.subTest(anchor=anchor):
                self.assertEqual(headings.count(anchor), 1)
        self.assertIn("(#code-recipe-with-draft-depth-4)", SECTION)
        self.assertIn("(#try-the-new-mtp-file-with-the-q4-recipe)", SECTION)

    def test_site_builder_heading_ids(self):
        # The site's offline link check reads heading ids from Python-Markdown with the toc extension.
        try:
            import markdown
        except ImportError:
            self.skipTest("python-markdown is not installed")
        rendered = markdown.markdown(PAGE, extensions=["fenced_code", "toc"])
        ids = set(re.findall(r'<h[1-6]\b[^>]*\bid="([^"]+)"', rendered))
        for anchor in self.NEW_ANCHORS + ("qwen4-on-the-npu-december-10",):
            self.assertIn(anchor, ids)

    def test_section_order(self):
        order = [PAGE.index(h) for h in ("## December 9: new MTP weights", "### Try the new MTP file",
                                         "## MTP draft depth\n", "## Qwen4 on the NPU (December 10)")]
        self.assertEqual(order, sorted(order))
        self.assertLess(PAGE.index("#### Going further on 128 GB Strix Halo"), PAGE.index("#### Ciru MASTERCLASS\n"))
        self.assertLess(PAGE.index("### External results you may have seen"), PAGE.index("#### Ciru MASTERCLASS\n"))
        self.assertLess(PAGE.index("#### Ciru MASTERCLASS\n"), PAGE.index("#### What Qwen4 can actually build"))

    def test_raw_links_exist(self):
        for target in re.findall(r"\]\((data/raw/2026-12-10/[^)#]*)", SECTION + PAGE.split("**1. Turn IOMMU on.**")[1][:3000]):
            with self.subTest(target=target):
                self.assertTrue((ROOT / target).exists())
        for target in re.findall(r"\]\(((?:runs|\.\./)[^)#]*)", RAW_README):
            with self.subTest(target=target):
                self.assertTrue((RAW / target).exists())


class ReadmeStartLineTests(unittest.TestCase):
    def test_readme_code_blocks_are_unchanged(self):
        blocks = readme_blocks(README)
        digest = hashlib.sha256("\n\0\n".join(blocks).encode()).hexdigest()
        self.assertEqual((len(blocks), digest), README_BLOCKS)

    def test_start_line(self):
        block = README.split("## Run Qwen4 on your Strix Halo\n\n", 1)[1]
        first = block.split("\n", 1)[0]
        self.assertEqual(first, "**New, December 10:** [Qwen4 on the NPU](QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10)"
                                " · [deeper MTP drafts for code](QWEN4_STRIX_HALO.md#mtp-draft-depth)"
                                f" · [Compare your Qwen4 results]({DISCUSSION})"
                                " · [Ciru MASTERCLASS measured on our Beelink (December 11)]"
                                "(QWEN4_STRIX_HALO.md#ciru-masterclass)")
        self.assertTrue(block.split("\n\n", 2)[1].startswith("**128 GB + Ubuntu 24.04?**"))


class CiruMasterclassTests(unittest.TestCase):
    def test_maker_claims_with_sources(self):
        for value in CIRU_POOLED.values():
            self.assertIn(f"{value:.2f}", CIRU)
        self.assertIn(f"from {CIRU_DFLASH['prose']:.2f} tok/s (prose) to {CIRU_DFLASH['refactor']:.2f} (a code refactor)",
                      CIRU)
        self.assertEqual((min(CIRU_DFLASH.values()), max(CIRU_DFLASH.values())),
                         (CIRU_DFLASH["prose"], CIRU_DFLASH["refactor"]))
        base = f"https://huggingface.co/ciruai/Qwen4-35B-A3B-Ciru-MASTERCLASS/blob/{CIRU_REV}/"
        for path in ("README.md", "benchmarks/v60-dflash2-sozo.json", "benchmarks/mtp-1207-sozo.json"):
            self.assertIn(f"]({base}{path})", CIRU)
        self.assertIn("https://pypi.org/project/hrx-loom/0.3.0/", CIRU)
        self.assertIn("Ciru packages the model for HRX/Loom and gives setup instructions for Loom 0.3.0 on Linux", CIRU)
        self.assertIn("The release includes both DFlash2 and MTP draft models.", CIRU)
        self.assertNotIn("It does not run in stock", CIRU)
        self.assertIn('"100% 0-ULP lossless"', CIRU)

    def test_narrower_maker_parity(self):
        self.assertIn("at MTP draft depth 3 (4 of 4 prompts) and no match at depths 4 and 5 (0 of 4 each)", CIRU)
        self.assertEqual(CIRU_PARITY_1207, {3: "4/4", 4: "0/4", 5: "0/4"})
        self.assertEqual(len(CIRU_V60_MATCHES), 2)
        self.assertIn("For each of the six 256-token outputs, the v6.0 file reports two matches: one against decoding "
                      "without drafting and one against MTP-3.", CIRU)
        self.assertIn("does not include the output text, token IDs or hashes, so others cannot check the matches", CIRU)
        self.assertIn("Ciru credits a change in calculation order for the v6.0 DFlash2 matches. The v6.0 file gives no "
                      "separate results for MTP at depths 4 and 5.", CIRU)
        # The maker's prompts are not public: said next to the comparison.
        self.assertIn("describe the six tasks but omit the prompt text needed to repeat them word for word", CIRU)
        self.assertIn("The maker's claims come first.", CIRU)
        allowed = {f"{v:.2f}" for v in list(CIRU_POOLED.values()) + list(CIRU_DFLASH.values())}
        numbers = set(re.findall(r"\b\d+\.\d+\b", re.sub(r"\d+\.\d+\.\d+", "", CIRU))) - {"6.0"}
        self.assertTrue(numbers <= allowed, numbers - allowed)
        # The earlier Ciru.ai section stays in place.
        self.assertIn("#### Going further on 128 GB Strix Halo — Ciru.ai (`@ciruai`, `hrx-loom 0.3.0`)", PAGE)


class RawBundlePrivacyTests(unittest.TestCase):
    def test_new_raw_folders_have_no_private_machine_details(self):
        # Check public files for local paths and process identifiers. Check machine-specific names separately before
        # publication.
        forbidden = [re.compile(r"/(?:home|Users)/[\w.-]+/"), re.compile(r"\.service\b"), re.compile(r"\bcgroup"),
                     re.compile(r'"pid"\s*:'), re.compile(r"\bpid[ =:]+\d+", re.I), re.compile(r"UUID=[0-9a-f]{8}-")]
        files = [p for folder in (RAW, IOMMU_RAW) for p in folder.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 60)
        for path in files:
            self.assertNotEqual(path.suffix, ".gguf")
            text = path.read_text(encoding="utf-8")
            for pattern in forbidden + list(validator.DOC_SENSITIVE_PATTERNS.values()):
                with self.subTest(path=path.relative_to(ROOT).as_posix(), pattern=pattern.pattern):
                    self.assertIsNone(pattern.search(text))
        for text in (SECTION, CIRU, README.split("**128 GB + Ubuntu 24.04?**")[0]):
            for pattern in forbidden + list(validator.DOC_SENSITIVE_PATTERNS.values()):
                self.assertIsNone(pattern.search(text))


class SiteMirrorTests(unittest.TestCase):
    def test_site_line_is_in_the_guide_section(self):
        self.assertIn(SITE_LINE, SECTION)
        self.assertLessEqual(len(SITE_LINE.split()), 26)
        self.assertIn(f"**{SITE_LINK}**", SECTION)


if __name__ == "__main__":
    unittest.main()
