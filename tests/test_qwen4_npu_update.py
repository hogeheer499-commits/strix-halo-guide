"""Tie the December 10 NPU section to its raw data in data/raw/2026-12-10/qwen4-npu (first run, runtime 0e96acd),
data/raw/2026-12-10/qwen4-npu/c7a6d9b (the newer runtime that the main table uses), quality/ (40 short tasks)
and opencode/ (the coding-agent test against the runtime's HTTP server)."""

from datetime import datetime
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
RAW = ROOT / "data/raw/2026-12-10/qwen4-npu"
RAW_README = (RAW / "README.md").read_text()
NEW = RAW / "c7a6d9b"
NEW_README = (NEW / "README.md").read_text()
QUAL = RAW / "quality"
QUAL_README = (QUAL / "README.md").read_text()
OC = RAW / "opencode"
OC_README = (OC / "README.md").read_text()
UPSTREAM = (NEW / "upstream-lines.txt").read_text()
HEADING = "## Qwen4 on the NPU (December 10)\n"
SECTION = PAGE.split(HEADING, 1)[1].split("\n## ", 1)[0]
LINES = SECTION.splitlines()
STEPS = SECTION.split("### How to get it working\n", 1)[1].split("\n### ", 1)[0]
SAFETY = SECTION.split("### Safety notes for c7a6d9b\n", 1)[1].split("\n### ", 1)[0]
QUALITY = SECTION.split("### Answer quality and a coding agent\n", 1)[1].split("\n### ", 1)[0]
NOT_TESTED = SECTION.split("### What we did not test\n", 1)[1].split("\n### ", 1)[0]
LIMIT = SECTION.split("### Why the older runtime stayed near 40 tok/s\n", 1)[1].split("\n### ", 1)[0]
OVERLAP = SECTION.split("### NPU and GPU at the same time\n", 1)[1].split("\n### ", 1)[0]
# The maker's published figures (README of HawgAuto/HTR-xdna-server, lines 34 and 46, the same at 0e96acd and c7a6d9b).
MAKER = {"base": 44.2, "chat": 71.4, "edit": 137.6}
MAKER_README = "https://github.com/HawgAuto/HTR-XDNA2-server-/blob/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c/README.md?plain=1"
# Last line of the complete edited file in the code-edit task.
EDIT_LAST_LINE = "    out.write_text(json.dumps(summarize(readings), indent=2))"
# The settings the wrapper passes to every run (maker's 16-thread settings plus the four options that stay off).
SAFE_OFF = ("HTR_PLE_UMA=0", "HTR_PLE_UMA_WARM=0", "HTR_PLE_FP8G=0", "HTR_SAM_RING=0")
# Claims that the quality review ruled out for the public text (KWALITEIT, December 10). Lower case.
FORBIDDEN = ("same quality", "lossless", "identical outputs", "proves non-inferiority", "zero regressions",
             "zero math ability", "directly parseable json", "works out of the box", "all attempts passed",
             "tested at temperature 0", "npu-only", "no cpu work", "faster than the gpu", "best coding model")
QUALITY_ROWS = ("a1", "a2", "b0", "bm", "bs")
KINDS = ("fact", "math", "json", "python", "edit")


# ---- first run (0e96acd, parent folder) ----

def rows(name):
    return [json.loads(line) for line in (RAW / name).read_text().splitlines() if line.startswith("{")]


def counted(name, workload=None):
    return [r for r in rows(name) if not r["warmup"] and (workload is None or r.get("workload") == workload)]


def measured(name, workload=None):
    return [r["decode_tps"] for r in counted(name, workload)]


def medians(name):
    out = {}
    for r in counted(name):
        out.setdefault(r["workload"], []).append(r["decode_tps"])
    return {k: median(v) for k, v in out.items()}


# ---- newer runtime (c7a6d9b folder) ----

def new_rows(label):
    return [json.loads(line) for line in (NEW / f"run-{label}.jsonl").read_text().splitlines() if line.startswith("{")]


def new_counted(label, workload=None):
    return [r for r in new_rows(label) if not r["warmup"] and (workload is None or r.get("workload") == workload)]


def new_medians(label):
    out = {}
    for r in new_counted(label):
        out.setdefault(r["workload"], []).append(r["decode_tps"])
    return {k: median(v) for k, v in out.items()}


def conversations(label):
    """Per counted conversation: decode tokens over decode time, as described in the c7a6d9b README."""
    by_round = {}
    for r in new_counted(label):
        by_round.setdefault(r["round"], []).append(r)
    return [sum(r["tokens_out"] - 1 for r in turns) / sum(r["decode_s"] for r in turns) for turns in by_round.values()]


def edit_speeds(label):
    return [r["decode_tps"] for r in new_counted(label, "code_edit")]


LAUNCHES = {r["label"]: r for r in map(json.loads, (NEW / "launches.jsonl").read_text().splitlines())}
REPLAYS = [r for r in map(json.loads, (NEW / "grens-base.jsonl").read_text().splitlines()) if r["kind"] == "replay"]


def replay(setting, key="ms_per_step"):
    values = [r[key] if key == "ms_per_step" else r["phase_ms_per_step"][key] for r in REPLAYS if r["setting"] == setting]
    assert len(values) == 6, setting
    return median(values)


def f1(value):
    return f"{value:.1f}"


def f2(value):
    return f"{value:.2f}"


def span(values):
    return f"{min(values):.1f}–{max(values):.1f}"


def table_row(start):
    return next(line for line in (x.replace("**", "") for x in LINES) if line.startswith(f"| {start}"))


def above(ours, maker):
    return round(100 * (ours / maker - 1))


def overlap():
    npu, gpu = rows("npu-overlap.jsonl"), rows("gpu-overlap.jsonl")
    lo, hi = min(r["start_unix"] for r in npu), max(r["end_unix"] for r in npu)
    inside = [r["decode_tps"] for r in gpu if r["start_unix"] >= lo and r["end_unix"] <= hi]
    return hi - lo, inside


def closed_code_block(text):
    return text.count("```") >= 2


def complete_edit(text):
    return ("class LogReading" in text and "class Reading" not in text and "min(values)" in text
            and EDIT_LAST_LINE in text and closed_code_block(text))


def figures():
    base = new_medians("b-new-base")
    return {
        "base": base, "old_base": new_medians("b-old-base"),
        "chat": median(conversations("d-prefix")), "chat_same": median(conversations("d-direct-new")),
        "chat_old": median(conversations("d-direct-old")),
        "edit": median(edit_speeds("c-k6-m08-best")), "edit_same": median(edit_speeds("c-k4-ngram")),
        "edit_old": median(edit_speeds("b-old-k4")),
    }


class NewRuntimeTableTests(unittest.TestCase):
    def test_runs_come_from_the_named_runtime_and_settings(self):
        for label in ("b-new-base", "d-prefix", "c-k6-m08-best", "d-direct-new", "c-k4-ngram"):
            self.assertEqual(LAUNCHES[label]["runtime"], "c7a6d9b")
        for label in ("b-old-base", "d-direct-old", "b-old-k4"):
            self.assertEqual(LAUNCHES[label]["runtime"], "0e96acd")
        for new, old in (("b-new-base", "b-old-base"), ("d-direct-new", "d-direct-old"), ("c-k4-ngram", "b-old-k4")):
            with self.subTest(pair=new):
                for key in ("script", "mode", "args", "env", "timeout", "privileges"):
                    self.assertEqual(LAUNCHES[new][key], LAUNCHES[old][key])
        self.assertEqual({L["exit"] for L in LAUNCHES.values()}, {0})

    def test_best_row(self):
        fig = figures()
        row = table_row("c7a6d9b with model f60bd1c, fastest settings we measured")
        chat, edit = conversations("d-prefix"), edit_speeds("c-k6-m08-best")
        self.assertEqual((len(chat), len(edit)), (7, 7))
        self.assertIn(f"| {span(fig['base'].values())} | {f1(fig['chat'])} · {span(chat)} | {f1(fig['edit'])} · "
                      f"{span(edit)} |", row)
        self.assertEqual((span(fig["base"].values()), f1(fig["chat"]), f1(fig["edit"])), ("45.2–46.3", "73.7", "160.0"))
        for label in ("run-b-new-base", "run-d-prefix", "run-c-k6-m08-best"):
            self.assertIn(f"(data/raw/2026-12-10/qwen4-npu/c7a6d9b/{label}.jsonl)", row)

    def test_same_settings_row(self):
        fig = figures()
        row = table_row("c7a6d9b with f60bd1c, same settings as the older commit")
        self.assertIn(f"| {span(fig['base'].values())} | {f1(fig['chat_same'])} · {span(conversations('d-direct-new'))} "
                      f"| {f1(fig['edit_same'])} · {span(edit_speeds('c-k4-ngram'))} |", row)
        self.assertEqual((f1(fig["chat_same"]), f1(fig["edit_same"])), ("73.4", "154.9"))

    def test_older_runtime_row(self):
        fig = figures()
        row = table_row("0e96acd with f60bd1c, same morning")
        self.assertIn(f"| {span(fig['old_base'].values())} | {f1(fig['chat_old'])} · {span(conversations('d-direct-old'))} "
                      f"| {f1(fig['edit_old'])} · {span(edit_speeds('b-old-k4'))} |", row)
        self.assertEqual((span(fig["old_base"].values()), f1(fig["chat_old"]), f1(fig["edit_old"])),
                         ("39.5–39.8", "63.9", "137.1"))

    def test_maker_row(self):
        row = table_row("Maker's figure")
        self.assertIn(f"| {MAKER['base']} | {MAKER['chat']} | {MAKER['edit']} |", row)
        self.assertIn(f"({MAKER_README}#L34)", row)
        self.assertIn(f"({MAKER_README}#L46)", row)

    def test_base_notes(self):
        new, old = new_medians("b-new-base"), new_medians("b-old-base")
        self.assertEqual(sorted(new), ["chat", "code", "code_edit"])
        for label in ("b-new-base", "b-old-base"):
            for workload in ("chat", "code", "code_edit"):
                rs = new_counted(label, workload)
                self.assertEqual(len(rs), 5)
            self.assertLessEqual(max(r["tokens_out"] for r in new_rows(label)), 256)
        self.assertEqual({w: {r["tokens_in"] for r in new_counted("b-new-base", w)} for w in new},
                         {"chat": {37}, "code": {71}, "code_edit": {298}})
        self.assertIn(f"chat {f1(new['chat'])}, code {f1(new['code'])} and code edit {f1(new['code_edit'])} on c7a6d9b; "
                      f"{f1(old['chat'])}, {f1(old['code'])} and {f1(old['code_edit'])} on 0e96acd", SECTION)
        self.assertTrue(all(v > MAKER["base"] for v in new.values()))
        chat_only = median(r["decode_tps"] for r in new_counted("e-base", "chat"))
        self.assertLess(chat_only, MAKER["base"])
        self.assertIn(f"A separate chat-only series on c7a6d9b gave {f1(chat_only)} tok/s, below the maker's 44.2", SECTION)
        longer = new_counted("g-base-complete", "code")
        self.assertGreater(max(r["tokens_out"] for r in longer), 256)
        self.assertIn(f"(512-token cap), new code ran at {f1(median(r['decode_tps'] for r in longer))} tok/s", SECTION)
        for label in ("b-new-base", "b-old-base"):
            edits = new_counted(label, "code_edit")
            self.assertEqual({r["tokens_out"] for r in edits}, {256})
            self.assertEqual(LAUNCHES[label]["args"], ["--samples", "5"])  # the script's default cap of 256
        self.assertIn('parser.add_argument("--max-tokens", type=nonnegative_int, default=256)',
                      (NEW / "scripts/measure_chat.py").read_text())
        self.assertIn("Every base reply to the code-edit prompt stopped at the 256-token cap, on both commits.", SECTION)

    def test_chat_notes(self):
        for label in ("d-prefix", "d-direct-new", "d-direct-old"):
            data = new_rows(label)
            self.assertEqual({r["turn"] for r in data}, {1, 2, 3, 4})
            self.assertEqual({r["round"] for r in new_counted(label)}, set(range(1, 8)))
            self.assertEqual({(r["mtp_k"], r["margin"], r["max_tokens"], r["mode"]) for r in data}, {(3, 1.2, 256, "mtp")})
            self.assertEqual(max(r["tokens_in"] for r in data), 881)
        self.assertEqual({r["prefix_cache_mb"] for r in new_rows("d-prefix")}, {3072})
        self.assertGreater(sum(r["prefix_hits"] for r in new_counted("d-prefix")), 0)
        self.assertEqual(sum(r.get("prefix_hits", 0) for r in new_counted("d-direct-new")), 0)
        self.assertEqual(sum(r.get("prefix_hits", 0) for r in new_counted("d-direct-old")), 0)
        self.assertIn("(up to 881 prompt tokens), up to 256 new tokens per turn, MTP only with the runtime's default "
                      "`mtp_k=3` and margin 1.2", SECTION)
        self.assertIn("with a 3 GiB prefix cache", SECTION)
        others = ("d-fc-bf16", "d-mtp-noscreen", "d-k2", "d-k4", "d-margin08", "d-stacked")
        speeds = [median(conversations(label)) for label in others]
        self.assertTrue(all(s < median(conversations("d-prefix")) for s in speeds))
        self.assertEqual({r["prefix_cache_mb"] for label in others for r in new_rows(label)}, {3072})
        self.assertIn(f"Six other chat settings we tried with the prefix cache were slower ({span(speeds)})", SECTION)
        best = new_counted("d-prefix")
        self.assertEqual((len(best), sum(r["tokens_out"] == 256 for r in best)), (28, 28))
        self.assertIn("All 28 measured replies reached the 256-token limit.", SECTION)
        first_turns = [r for r in best if r["turn"] == 1]
        self.assertEqual(len(first_turns), 7)
        self.assertTrue(all(r["prefix_hits"] > 0 for r in first_turns))
        self.assertIn("the prefix cache stayed warm across the seven conversations", SECTION)
        self.assertIn("The 73.7 tok/s figure measures decode after the first token.", SECTION)
        per_reply = f1(median(r["decode_tps"] for r in best))
        self.assertNotEqual(per_reply, f1(median(conversations("d-prefix"))))
        self.assertIn("the median of the 28 separate `decode_tps` values is a different number", SECTION)
        self.assertEqual(sum(r["tokens_out"] == 256 for r in new_counted("d-direct-old")), 27)
        self.assertIn("(on 0e96acd 27 of 28)", NEW_README)

    def test_code_edit_notes(self):
        best = new_counted("c-k6-m08-best", "code_edit")
        self.assertEqual({(r["mtp_k"], r["margin"], r["drafter"], r["max_tokens"]) for r in best},
                         {(6, 0.8, "dualsam", 512)})
        same = new_rows("c-k4-ngram") + new_rows("b-old-k4")
        self.assertEqual({(r["mtp_k"], r["margin"], r["drafter"]) for r in same}, {(4, 1.2, "ngram")})
        self.assertEqual({r["tokens_in"] for r in best}, {298})
        self.assertEqual(len(best), 7)
        self.assertTrue(all(complete_edit(r["output_text"]) for r in best))
        self.assertEqual({r["tokens_out"] for r in best}, {268})
        self.assertEqual(len({r["output_sha256"] for r in best}), 1)
        every = [r for p in sorted(NEW.glob("run-c-*.jsonl")) for r in new_counted(p.name[4:-6], "code_edit")]
        every += new_counted("b-old-k4", "code_edit")
        self.assertEqual(len(every), 70)
        self.assertTrue(all(complete_edit(r["output_text"]) for r in every))
        self.assertEqual({r["tokens_out"] for r in every}, {268})
        self.assertEqual(len({r["output_sha256"] for r in every}), 1)
        caps = {LAUNCHES[p.name[4:-6]]["args"][LAUNCHES[p.name[4:-6]]["args"].index("--max-tokens") + 1]
                for p in NEW.glob("run-c-*.jsonl")}
        caps.add(LAUNCHES["b-old-k4"]["args"][LAUNCHES["b-old-k4"]["args"].index("--max-tokens") + 1])
        self.assertEqual(caps, {"512"})
        self.assertEqual({LAUNCHES[p.name[4:-6]]["mode"] for p in NEW.glob("run-c-*.jsonl")} | {LAUNCHES["b-old-k4"]["mode"]},
                         {"stacked"})
        self.assertIn("All 70 measured runs of the stacked edit with a 512-token limit, ten settings on both commits, "
                      "returned the same complete file with the same 268 tokens, with the class renamed everywhere and "
                      "`min(values)` added.", SECTION)
        labels = [p.name[4:-6] for p in NEW.glob("run-c-*.jsonl")]
        self.assertEqual(len(labels), 9)
        speeds = [median(edit_speeds(label)) for label in labels]
        self.assertEqual(max(speeds), median(edit_speeds("c-k6-m08-best")))
        self.assertTrue(all(s > MAKER["edit"] for s in speeds))
        self.assertIn(f"All nine stacked settings we tried on c7a6d9b were above the maker's figure ({span(speeds)})",
                      SECTION)
        prompt = (NEW / "scripts/measure_chat.py").read_text()
        self.assertIn("Rename the class Reading to LogReading everywhere in this file and add a min field to the summary",
                      prompt)

    def test_long_prompts(self):
        for label, tokens, count in (("g-long-default", 1733, "130"), ("g-4096-nohead", 5933, "430"),
                                     ("g-4096-autohead", 5933, "430")):
            data = new_rows(label)
            self.assertEqual({r["tokens_in"] for r in data}, {tokens})
            self.assertTrue(all(f"All {count} " in r["output_text"] for r in data))
        short = median(r["prefill_s"] for r in new_counted("g-long-default"))
        long = median(r["prefill_s"] for r in new_counted("g-4096-nohead"))
        auto = median(r["prefill_s"] for r in new_counted("g-4096-autohead"))
        self.assertIn(f"a synthetic 1,733-token log took {f2(short)} s to read and a 5,933-token one {f2(long)} s", SECTION)
        self.assertEqual(f2(long), f2(auto))
        self.assertIn(f"switching it on did not speed up prefill ({f2(long)} s either way)", STEPS)
        self.assertEqual(LAUNCHES["g-4096-autohead"]["env"][-1], "HTR_NPU_PF_MOE_HEAD_MIN_CC=-1")

    def test_first_run_numbers(self):
        base = medians("r3-maker-base.jsonl")
        chat = median(measured("r3-multiturn-mtp.jsonl"))
        edit = median(measured("r3-k4t512-stacked.jsonl", "code_edit"))
        self.assertIn(f"Our first NPU run earlier that night, on 0e96acd with other scripts, gave {span(base.values())}, "
                      f"{f1(chat)} and {f1(edit)} tok/s for the three tests.", SECTION)


class NpuHeadlineTests(unittest.TestCase):
    def test_heading_body_and_speed_line(self):
        fig = figures()
        base = fig["base"].values()
        shares = (f"{min(above(v, MAKER['base']) for v in base)}–{max(above(v, MAKER['base']) for v in base)}%",
                  f"{above(fig['chat'], MAKER['chat'])}%", f"{above(fig['edit'], MAKER['edit'])}%")
        self.assertEqual(shares, ("2–5%", "3%", "16%"))
        self.assertIn(f"**Qwen4 on the Strix Halo NPU: {f1(fig['edit'])} tok/s on a Python code edit, with the Radeon idle**",
                      SECTION)
        self.assertIn(f"- Speed: {span(base)} tok/s without speculation, {f1(fig['chat'])} tok/s in a four-turn chat with "
                      f"MTP and {f1(fig['edit'])} tok/s on the code edit with stacked speculation. That is {shares[0]}, "
                      f"{shares[1]} and {shares[2]} above the maker's published figures for those tasks; the maker does "
                      "not publish the prompts behind them.", SECTION)
        chat_only = median(r["decode_tps"] for r in new_counted("e-base", "chat"))
        self.assertIn(f"On one 128 GB Beelink, Qwen4 generated {f1(fig['edit'])} tokens per second on one small Python "
                      f"edit and {f1(fig['chat'])} in a four-turn chat. Our best results in all three categories exceeded "
                      "the figures in the runtime's README. The maker does not publish the prompts behind those figures. "
                      f"A separate base-chat run reached {f1(chat_only)} tokens per second, below the maker's "
                      f"{MAKER['base']}.", SECTION.split("\n- ", 1)[0])
        self.assertTrue(min(fig["base"].values()) > MAKER["base"] and fig["chat"] > MAKER["chat"]
                        and fig["edit"] > MAKER["edit"])

    def test_older_runtime_line(self):
        fig = figures()
        head = replay("old_split_full_head", "lm_head") - replay("default_open", "lm_head")
        step = replay("old_split_full_head") - replay("default_open")
        self.assertEqual((f1(head), f2(step)), ("3.1", "3.45"))
        self.assertIn(f"- Older runtime: with identical settings, the older commit 0e96acd gave "
                      f"{span(fig['old_base'].values())}, {f1(fig['chat_old'])} and {f1(fig['edit_old'])} tok/s the same "
                      f"morning, against {span(fig['base'].values())}, {f1(fig['chat_same'])} and {f1(fig['edit_same'])} "
                      f"on c7a6d9b. In a replay on the newer commit, a 2-bit preselection cut the step picking each next "
                      f"token from {f2(replay('old_split_full_head', 'lm_head'))} to "
                      f"{f2(replay('default_open', 'lm_head'))} ms, about {f1(head)} of the {f2(step)} ms per token between "
                      "the older settings and the defaults.", SECTION)

    def test_it_works_line(self):
        self.assertIn("- It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
                      "once-per-second samples during these runs. All 70 measured runs of the stacked edit with a "
                      "512-token limit returned the same complete file.", SECTION)

    def test_every_maker_percentage_says_the_prompts_are_unpublished(self):
        for text in (SECTION, README):
            for line in text.splitlines():
                if re.search(r"\b\d+(?:–\d+)?% above the maker", line):
                    with self.subTest(line=line[:60]):
                        self.assertIn("the maker does not publish the prompts behind them", line)
        self.assertIn("The maker's README does not specify the prompts behind those figures", SECTION)

    def test_gpu_cost_line_and_overlap_table(self):
        window, inside = overlap()
        self.assertEqual(round(window), 17)
        self.assertEqual(len(inside), 4)
        gpu_alone = median(r["decode_tps"] for r in rows("gpu-solo-voor.jsonl"))
        gpu_after = median(r["decode_tps"] for r in rows("gpu-solo-na.jsonl"))
        npu_alone = median(measured("npu-referentie.jsonl"))
        npu_both = median(measured("npu-overlap.jsonl"))
        gpu_both = median(inside)
        gpu_change = round(100 * (gpu_both / gpu_alone - 1))
        npu_change = round(100 * (npu_both / npu_alone - 1))
        self.assertEqual((gpu_change, npu_change), (-15, -37))
        self.assertIn(f"- GPU cost: on the older runtime, in one {round(window)}-second overlap with our earlier "
                      f"eight-thread setup and a repetitive NPU prompt, Qwen4 on the Radeon fell from {f1(gpu_alone)} to "
                      f"{f1(gpu_both)} tok/s (−{-gpu_change}%) and the NPU fell from {f1(npu_alone)} to {f1(npu_both)} "
                      f"tok/s (−{-npu_change}%). We have not repeated this on c7a6d9b.", SECTION)
        npu_env = (RAW / "scripts/meet-npu.sh").read_text()
        self.assertIn("OMP_NUM_THREADS=8", npu_env)
        self.assertEqual({r["workload"] for r in rows("npu-overlap.jsonl")}, {"repeat"})
        gpu_row = table_row("Radeon GPU")
        self.assertIn(f"{f1(gpu_alone)} tok/s · 15 requests | {f1(gpu_both)} tok/s · 4 requests | −{-gpu_change}%",
                      gpu_row)
        npu_row = table_row("NPU, stacked speculation")
        self.assertIn(f"{f1(npu_alone)} tok/s · 3 runs | {f1(npu_both)} tok/s · 3 runs | −{-npu_change}%", npu_row)
        self.assertEqual(len(measured("npu-referentie.jsonl")), 3)
        self.assertEqual(len(measured("npu-overlap.jsonl")), 3)
        self.assertEqual(len(rows("gpu-solo-voor.jsonl")), 15)
        self.assertIn(f"The two median decode rates add to {f1(gpu_both + npu_both)} tok/s across separate outputs. "
                      "Combined wall-clock throughput was not measured.", OVERLAP)
        self.assertIn(f"The GPU ran at {f1(gpu_after)} tok/s again afterwards.", OVERLAP)
        self.assertIn("This was on the older runtime `0e96acd`.", OVERLAP)

    def test_sum_of_medians_stays_in_the_overlap_section(self):
        window, inside = overlap()
        total = f1(median(inside) + median(measured("npu-overlap.jsonl")))
        self.assertEqual(total, "80.5")
        self.assertEqual(PAGE.count(total), 1)
        self.assertIn(total, OVERLAP)
        self.assertNotIn(total, README)
        self.assertNotIn("Together they produced", SECTION)
        for text in SiteMirrorTests.SITE_TEXT + (SiteMirrorTests.HOME_LINE,):
            self.assertNotIn(total, text)

    def test_radeon_idle_during_the_table_runs(self):
        samples = []
        for line in (NEW / "gpu-busy.txt").read_text().splitlines():
            if not line.startswith("#"):
                t, busy, gtt = line.split()
                samples.append((float(t), int(busy), int(gtt)))
        for label in ("b-new-base", "b-old-base", "d-prefix", "d-direct-new", "d-direct-old", "c-k6-m08-best",
                      "c-k4-ngram", "b-old-k4"):
            data = new_rows(label)
            lo, hi = min(r["start_unix"] for r in data), max(r["end_unix"] for r in data)
            window = [s for s in samples if lo <= s[0] <= hi]
            with self.subTest(file=label):
                self.assertGreaterEqual(len(window), 10)
                self.assertEqual(max(s[1] for s in window), 0)
                self.assertEqual(len({s[2] for s in window}), 1)  # no GPU memory allocated either
        self.assertIn("During the runs in the table the Radeon stayed at 0% busy and its GTT memory did not change", SECTION)
        self.assertIn("That does not prove the GPU was never touched", SECTION)


class LimitTests(unittest.TestCase):
    def test_limit_table(self):
        for label, setting in (("Default", "default_open"), ("2-bit preselection off (full LM head)", "screen_off"),
                               ("Older split of work and full LM head, as on 0e96acd", "old_split_full_head"),
                               ("Older split of work only", "old_dense_split")):
            with self.subTest(setting=setting):
                self.assertIn(f"| {label} | {f2(replay(setting))} | {f2(replay(setting, 'lm_head'))} |", LIMIT)
        self.assertEqual((f2(replay("default_open")), f2(replay("old_split_full_head"))), ("21.55", "25.00"))
        self.assertEqual((f2(replay("default_open", "lm_head")), f2(replay("old_split_full_head", "lm_head"))),
                         ("0.51", "3.65"))
        for r in REPLAYS:
            self.assertEqual(r["steps"], 96)
            self.assertEqual(r["counter_problems"], [])
        self.assertEqual({r["config"]["screen"] for r in REPLAYS if r["setting"] in ("screen_off", "old_split_full_head")},
                         {0})

    def test_limit_text(self):
        saved = replay("old_dense_split") - replay("default_open")
        self.assertIn(f"the re-tuned split of work between NPU and processor saves only {f2(saved)} ms", LIMIT)
        self.assertIn(f"the final token-selection step took {f2(replay('old_split_full_head', 'lm_head'))} ms with the "
                      f"older settings and {f2(replay('default_open', 'lm_head'))} ms with the defaults", LIMIT)
        self.assertIn(f"The timers recorded {f1(replay('default_open', 'gdn_linear'))} ms in the linear-attention "
                      f"projections and {f1(replay('default_open', 'moe_routed'))} ms in the full expert block, including "
                      "synchronization.", LIMIT)
        self.assertIn("These are elapsed phase times, not pure processor time", LIMIT)
        head = replay("old_split_full_head", "lm_head") - replay("default_open", "lm_head")
        step = replay("old_split_full_head") - replay("default_open")
        self.assertIn(f"a token took {f2(replay('old_split_full_head'))} ms against {f2(replay('default_open'))} ms with "
                      f"the defaults: the head accounts for about {f1(head)} of those {f2(step)} ms", LIMIT)
        settings = {r["setting"] for r in REPLAYS}
        self.assertEqual(len(settings), 12)
        configs = {json.dumps(r["config"], sort_keys=True) for r in REPLAYS}
        self.assertEqual(len(configs), 11)  # default_open and default_close are the same configuration
        self.assertEqual({json.dumps(r["config"], sort_keys=True) for r in REPLAYS if r["setting"] == "default_open"},
                         {json.dumps(r["config"], sort_keys=True) for r in REPLAYS if r["setting"] == "default_close"})
        self.assertIn("We tested 11 configurations, measuring the default at both the start and the end", LIMIT)
        self.assertIn("in one process (two rounds of three prompts)", LIMIT)
        self.assertNotIn("twelve settings", SECTION + NEW_README)

    def test_token_differences(self):
        per_setting = {}
        for r in REPLAYS:
            per_setting.setdefault(r["setting"], [0, 0])
            per_setting[r["setting"]][0] += r["unequal_to_reference"]
            per_setting[r["setting"]][1] += r["steps"]
        self.assertEqual({v[1] for v in per_setting.values()}, {576})
        lo, hi = min(v[0] for v in per_setting.values()), max(v[0] for v in per_setting.values())
        self.assertIn(f"predicted {lo} to {hi} of the 576 replayed tokens differently from the reference run", LIMIT)
        self.assertGreaterEqual(per_setting["screen_off"][0], lo)  # the full LM head differs too
        pairs = [r for r in map(json.loads, (NEW / "grens-base.jsonl").read_text().splitlines())
                 if r["kind"] == "paired_tokens" and r["prompt"] == "code_edit"]
        self.assertEqual(len(pairs), 2)
        self.assertTrue(all(set(p["mismatches_to_screen_off"].values()) == {0} for p in pairs))
        self.assertEqual(sum(p["steps"] for p in pairs), 192)
        self.assertIn("On the fixed code-edit replay, every configuration agreed with the full head on all 192 "
                      "predictions.", LIMIT)
        others = [r for r in map(json.loads, (NEW / "grens-base.jsonl").read_text().splitlines())
                  if r["kind"] == "paired_tokens" and r["prompt"] in ("chat", "code")]
        self.assertEqual(len(others), 4)
        self.assertTrue(any(p["mismatches_to_screen_off"]["default_open"] != p["mismatches_to_screen_off"]["default_close"]
                            for p in others))
        self.assertIn("Chat and new-code predictions varied, including when we repeated the default.", LIMIT)
        self.assertNotIn("added no measurable", SECTION)


class ThreadFindingTests(unittest.TestCase):
    def test_thread_variants(self):
        first = medians("chat-base.jsonl")
        self.assertIn(f"base speed was {span(first.values())} tok/s, about half", SECTION)
        eight = (RAW / "scripts/meet-chat.sh").read_text()
        self.assertIn("OMP_NUM_THREADS=8", eight)
        self.assertIn("PLE_GATHER_MAX_THREADS=8", eight)
        self.assertNotIn("OMP_PROC_BIND", eight)
        self.assertIn("ple_cache_bytes=1024**3", (RAW / "scripts/bench_chat.py").read_text())
        self.assertIn("8 threads (`PLE_GATHER_MAX_THREADS=8` too), no thread pinning, a 1 GiB row cache", SECTION)
        maker = medians("r3-maker-base.jsonl")
        self.assertIn(f"`OMP_PLACES=cores`, a 2 GiB row cache) it ran at {span(maker.values())} tok/s", SECTION)
        for name, text in (("r3-omp32-base.jsonl",
                            "(`OMP_NUM_THREADS=32 OMP_PLACES=threads`, so the placement changed too): {} tok/s"),
                           ("r3-omp15-base.jsonl", "15 threads, with `PLE_GATHER_MAX_THREADS=15` as well: {} tok/s"),
                           ("r3-spininf-base.jsonl", "instead of `300000`, the only single change: {} tok/s, no change")):
            with self.subTest(file=name):
                self.assertIn(text.format(span(medians(name).values())), SECTION)
        log = (RAW / "run-log.txt").read_text()
        self.assertIn("start variant omp32 base (OMP_NUM_THREADS=32 OMP_PLACES=threads;", log)
        self.assertIn("start variant omp15 base (OMP_NUM_THREADS=15 PLE_GATHER_MAX_THREADS=15;", log)
        self.assertIn("start variant spininf base (GOMP_SPINCOUNT=infinite;", log)
        for variant in ("spininf", "omp32", "omp15"):
            self.assertRegex(log, rf"start variant {variant} base \([^)]*energiestand performance\)")
        self.assertIn("We made this mistake ourselves.", SECTION)
        self.assertIn("Start with the maker's 16-thread settings on the 16-core Ryzen AI Max+ 395; all c7a6d9b runs above "
                      "used them.", SECTION)
        self.assertIn("Other settings we tried on 0e96acd, starting from the maker's:", SECTION)
        for launch in LAUNCHES.values():
            self.assertIn("OMP_NUM_THREADS=16", launch["env"])
        for wrong in ("one setting at a time", "It needs", "Use 16"):
            self.assertNotIn(wrong, SECTION)
            self.assertNotIn(wrong, README.split("**Other RAM size")[0])

    def test_performance_profile_showed_no_consistent_gain(self):
        perf = {m: medians(f"r3-perf-{m}.jsonl") for m in ("base", "mtp", "stacked")}
        bal = {m: medians(f"r3-maker-{m}.jsonl") for m in ("base", "mtp", "stacked")}
        self.assertIn(
            f"base {span(perf['base'].values())} tok/s, new code with MTP {f1(perf['mtp']['code'])}, "
            f"stacked code edit {f1(perf['stacked']['code_edit'])}, against {span(bal['base'].values())}, "
            f"{f1(bal['mtp']['code'])} and {f1(bal['stacked']['code_edit'])} with `balanced`", SECTION)
        self.assertIn("No consistent gain from the `performance` power profile in these short runs", SECTION)
        self.assertIn("(energiestand performance)", (RAW / "run-log.txt").read_text())
        self.assertNotIn("made no difference", SECTION)
        self.assertIn("`balanced` power profile", SECTION)
        self.assertIn("the power profile was `balanced` before every run", NEW_README)

    def test_non_deterministic_output(self):
        for mode in ("base", "mtp", "stacked"):
            hashes = {}
            for r in counted(f"chat-{mode}.jsonl"):
                hashes.setdefault(r["workload"], set()).add(r["output_sha256"])
            with self.subTest(mode=mode):
                self.assertEqual({len(v) for v in hashes.values()}, {3})
        self.assertIn("the same question gave three different answers in three runs, in all three modes", SECTION)

    def test_prompt_limits(self):
        longest = max(r["tokens_in"] for p in RAW.glob("*.jsonl") if not p.name.startswith("gpu-")
                      for r in rows(p.name))
        self.assertEqual(longest, 881)
        self.assertIn(f"on 0e96acd our longest NPU prompt was {longest} tokens", SECTION)
        self.assertIn("MAX_PROMPT = 1000", (RAW / "scripts/bench.py").read_text())
        for script in ("bench_chat.py", "bench_chat2.py", "bench_multiturn.py"):
            self.assertNotIn("MAX_PROMPT", (RAW / "scripts" / script).read_text())
        self.assertIn("our first script, `bench.py`, refuses prompts over 1,000 tokens", SECTION)
        newest = max(r["tokens_in"] for p in NEW.glob("run-*.jsonl") for r in new_rows(p.name[4:-6]))
        self.assertEqual(newest, 5933)
        self.assertIn("On c7a6d9b the synthetic 1,733- and 5,933-token prompts above worked", SECTION)
        self.assertIn("Not tested: real documents over 1,000 tokens, two clients sharing the NPU", SECTION)
        self.assertNotIn("two requests at once", SECTION)


class SetupStepTests(unittest.TestCase):
    # Every command in "How to get it working" is copied from a tested source: the evening plan (GRUB block
    # 1a/1b, the restore commands and the post-restart checks), the firmware step of the pre-run review, our build log
    # (folders replaced by $P) or the wrapper calls in launches.jsonl. The two echo messages of the GRUB block were
    # translated into English.
    SYSTEM = {
        "stat -c '%A %U:%G %n' /dev/accel/accel0",
        "id -Gn | grep -ow render",
        "grep -c amd_iommu=off /proc/cmdline",
        "ls /sys/kernel/iommu_groups | wc -l",
        "journalctl -k -b | grep -i amdxdna",
        "sudo test ! -e /etc/default/grub.voor-npu-2026-12-09 "
        "&& sudo cp -a /etc/default/grub /etc/default/grub.voor-npu-2026-12-09 "
        "&& sudo cmp /etc/default/grub /etc/default/grub.voor-npu-2026-12-09 "
        "&& sudo sed -E -i '/^GRUB_CMDLINE_LINUX_DEFAULT=/s/ amd_iommu=off( |\")/\\1/' /etc/default/grub "
        "&& echo \"CHANGED\" || echo \"STOP: do not update the boot menu, check first\"",
        "grep GRUB_CMDLINE_LINUX_DEFAULT /etc/default/grub",
        "diff /etc/default/grub.voor-npu-2026-12-09 /etc/default/grub",
        "sudo update-grub && sudo grep -c 'amd_iommu=off' /boot/grub/grub.cfg",
        "sudo systemctl reboot",
        "sudo cp -a /etc/default/grub.voor-npu-2026-12-09 /etc/default/grub",
        "cat /sys/class/accel/accel0/device/fw_version",
        "sudo ln -s npu.sbin.1.1.2.65 /lib/firmware/amdnpu/17f0_11/npu_7.sbin",
        "sudo modprobe -r amdxdna",
        "sudo modprobe amdxdna",
        "sudo rm /lib/firmware/amdnpu/17f0_11/npu_7.sbin && sudo modprobe -r amdxdna && sudo modprobe amdxdna",
    }

    def blocks(self):
        return [re.sub(r"\s*\\\n\s*", " ", block) for block in re.findall(r"```bash\n(.*?)\n```", STEPS, re.S)]

    @staticmethod
    def readme_block(heading):
        part = NEW_README.split(heading, 1)[1]
        return re.search(r"```text\n(.*?)\n```", part, re.S).group(1).splitlines()

    def run_commands(self):
        return [c for b in self.blocks() for c in b.splitlines() if c.startswith("bash scripts/run-measure.sh ")]

    def test_commands_are_the_tested_ones(self):
        build = set(self.readme_block("## Build\n"))
        allowed = self.SYSTEM | build | set(self.readme_block("## Reproducing the runs\n"))
        seen = set()
        for block in self.blocks():
            for command in block.splitlines():
                with self.subTest(command=command):
                    self.assertIn(command, allowed)
                    seen.add(command)
        self.assertEqual(seen, allowed)
        self.assertIn("You make them at your own risk.", STEPS)
        self.assertEqual(STEPS.count("Way back"), 2)

    def test_build_block_matches_what_we_built(self):
        build = self.readme_block("## Build\n")
        self.assertIn('export IREE_HEADERS_DIR="$P/headers/runtime/src" LIBIREE_PATH="$P/venv/bin/libiree.so"', build)
        sums = (NEW / "build-sha256.txt").read_text()
        libiree = re.search(r"([0-9a-f]{64})  venv/bin/libiree\.so", sums).group(1)
        self.assertIn(f"printf '%s  %s\\n' {libiree} \"$LIBIREE_PATH\" | sha256sum --check", build)
        for lib in ("libxdna_hal.so", "libqwen4_so4.so", "libqwen4_ple_ssd.so"):
            self.assertRegex(sums, rf"\n[0-9a-f]{{64}}  {lib}\n")
        self.assertIn("test \"$(gcc -dumpfullversion)\" = 13.3.0", build)
        self.assertIn("These are the inner build commands. Our full build ran in an isolated shell that stopped on the "
                      "first failed check: GCC 13.3.0 inside Bubblewrap, without network and without access to the NPU or "
                      "GPU, with `bash -euxo pipefail`.", STEPS)
        self.assertIn("check out commit `c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c`", STEPS)
        self.assertIn("hrx-system](https://github.com/ROCm/hrx-system) v0.3.0, [commit `e2c41a7`]"
                      "(https://github.com/ROCm/hrx-system/tree/e2c41a720363911c04606ce0f4417e2d55630352/runtime/src)", STEPS)
        wheel = ("[hrx-loom 0.3.0 wheel](https://github.com/ROCm/hrx-system/releases/download/v0.3.0/"
                 "hrx_loom-0.3.0-py3-none-manylinux_2_39_x86_64.whl)")
        digest = "6252bb0df262351175bdb2c4aaca22ffa63d80d791659aa4d2fa5c92a0af426f"
        for text in (STEPS, NEW_README):
            self.assertIn(wheel, text)
            self.assertIn(digest, text)
        self.assertIn("leave `venv/` where it was during the build", STEPS)
        self.assertIn("The HAL records the absolute path to libiree.so, so building in a different folder changes its hash.",
                      STEPS)
        self.assertIn("Return to your benchmark folder before running the measurements.", STEPS)
        self.assertIn("set `P` to that path in your shell", STEPS)

    def test_run_commands_match_the_launch_records(self):
        commands = self.run_commands()
        self.assertEqual(len(commands), 4)
        for command in commands:
            with self.subTest(command=command[:60]):
                words = command.split()[2:]
                label, release, script, mode = words[:4]
                rest = words[4:]
                cut = rest.index("--")
                extra, args = rest[:cut], rest[cut + 1:]
                launch = LAUNCHES[label]
                self.assertEqual((release, launch["runtime"]), ("new", "c7a6d9b"))
                self.assertEqual((script, mode), (launch["script"], launch["mode"]))
                self.assertEqual(args, launch["args"])
                base_env = LAUNCHES["b-new-base"]["env"]
                self.assertEqual(launch["env"], base_env + extra)
        self.assertEqual([c.split()[2] for c in commands], ["a-smoke", "b-new-base", "d-prefix", "c-k6-m08-best"])
        smoke = new_counted("a-smoke")
        self.assertEqual(len(new_rows("a-smoke")), 1)
        self.assertEqual((len(smoke), smoke[0]["tokens_out"], smoke[0]["workload"]), (1, 12, "chat"))
        self.assertEqual(LAUNCHES["a-smoke"]["exit"], 0)
        self.assertEqual(min(LAUNCHES, key=lambda label: LAUNCHES[label]["launch_unix"]), "a-smoke")
        self.assertIn("ours had 12 output tokens", STEPS)

    def test_run_commands_are_separate_blocks_after_cd(self):
        # One benchmark per block, so a failure is visible before the next one starts.
        run_blocks = [b for b in self.blocks() if "run-measure.sh" in b]
        self.assertEqual(len(run_blocks), 4)
        self.assertEqual(run_blocks[0].splitlines()[0], 'cd "$P"')
        for block in run_blocks:
            self.assertEqual(sum(line.startswith("bash scripts/run-measure.sh ") for line in block.splitlines()), 1)
        self.assertLess(STEPS.index("Run one command at a time."), STEPS.index('cd "$P"'))
        for text in ("check the exit code and that file before you start the next",
                     "Stop if memory pressure rises, progress stops, or the NPU or storage reports an error.",
                     "Check that the job has exited before continuing.",
                     "After a driver timeout or reset, stop the series and investigate before retrying.",
                     "The time limit stops the process; it does not guarantee that a stalled driver recovers.",
                     "We required at least 45 GiB of available memory before and during the run.",
                     "Before each run, verify the pinned runtime and kernel hashes, check the library paths and make sure "
                     "the NPU is free.",
                     "These are start settings, not build options.",
                     "The wrapper uses a private home and temporary directory.",
                     "These commands use the settings recorded for each workload. The published scripts are the final "
                     "versions from the session. Some earlier runs used an earlier script revision and recorded fewer "
                     "fields"):
            with self.subTest(text=text[:40]):
                self.assertIn(text, STEPS)
        self.assertIn("then disabled four options when running the benchmarks", SECTION)
        self.assertNotIn("with four new options switched off", SECTION)

    def test_wrapper_keeps_the_checks_we_ran(self):
        wrapper = (NEW / "scripts/run-measure.sh").read_text()
        order = ["exec 9>> \"$logs/npu.lock\"", "flock -n 9", '[[ "$(git rev-parse HEAD)" == "$commit" ]]',
                 'sha256sum --strict -c <<< "$kernels"', "(NEEDED)", 'bash "$work/preflight.sh"',
                 '"$work/guard.py" "$stem"', "/usr/bin/timeout --signal=TERM --kill-after=15s 1500"]
        positions = [wrapper.index(item) for item in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('"$root/build-sha256.txt"', wrapper)
        self.assertIn("iree_sha=" + re.search(r"([0-9a-f]{64})  venv/bin/libiree\.so",
                                              (NEW / "build-sha256.txt").read_text()).group(1), wrapper)
        self.assertIn('> "$logs/stop.txt"', wrapper)
        self.assertIn('[[ ! -e "$logs/stop.txt" ]]', wrapper)
        guard = (NEW / "scripts/guard.py").read_text()
        for limit in ("MIN_KIB = 45 * 1024**2", "initial_swap - swap > 64 * 1024", ">= 1.0", "now - last_progress > 90",
                      '"/usr/bin/journalctl", "-k"', "if initial_avail < MIN_KIB:"):
            self.assertIn(limit, guard)
        preflight = (NEW / "scripts/preflight.sh").read_text()
        self.assertIn("min_kib=$((45 * 1024 * 1024))", preflight)
        self.assertIn('if [[ "$fd" -ef "$device" ]]', preflight)
        self.assertIn("logs/stop.txt", STEPS)
        self.assertIn("We have not run the published copies on the NPU itself.", NEW_README)

    def test_safe_environment(self):
        # The environment block is the text block that starts with PATH= (step 1 also has a llama-bench text block).
        env = re.search(r"```text\n(PATH=.*?)\n```", STEPS, re.S).group(1).split()
        self.assertEqual(env, LAUNCHES["b-new-base"]["env"])
        wrapper = (NEW / "scripts/run-measure.sh").read_text()
        for setting in env:
            self.assertIn(f" {setting} ", wrapper.replace("\\\n", " "))
        for setting in SAFE_OFF:
            self.assertIn(setting, env)
        self.assertIn("Keep the four options `HTR_PLE_UMA=0 HTR_PLE_UMA_WARM=0 HTR_PLE_FP8G=0 HTR_SAM_RING=0` off", STEPS)
        self.assertEqual(LAUNCHES["b-new-base"]["timeout"], ["timeout", "--signal=TERM", "--kill-after=15s", "1500"])
        self.assertIn("/usr/bin/timeout --signal=TERM --kill-after=15s 1500", wrapper)
        self.assertEqual(1500 / 60, 25)
        self.assertIn("under a 25-minute time limit", STEPS)
        self.assertIn("/usr/bin/env -i ", wrapper)
        self.assertIn("/usr/bin/setpriv --no-new-privs", wrapper)
        for refused in ("HTR_TGT_LM_SCREEN_CACHE", "HTR_SPEC_COST_JSON", "HTR_MTP_DRAFT_LM_K3"):
            self.assertIn(f"{refused}=*", wrapper)
            self.assertIn(f"`{refused}`", SAFETY)
        self.assertIn("These lines are for reference, not a shell recipe", STEPS)

    def test_benchmark_folder_matches_what_the_scripts_expect(self):
        wrapper = (NEW / "scripts/run-measure.sh").read_text()
        chat = (NEW / "scripts/measure_chat.py").read_text()
        self.assertIn('"$root/venv/bin/python"', wrapper)
        self.assertIn("runtime=$root/runtime\n", wrapper)
        self.assertIn("logs=$root/logs", wrapper)
        self.assertIn("ROOT = Path(__file__).resolve().parents[1]", chat)
        self.assertIn('ROOT / "model"', chat)
        for folder in ("`runtime/`", "`model/`", "`venv/`", "`headers/runtime/src/`", "`scripts/`"):
            self.assertIn(folder, STEPS)
        self.assertIn("We did not test a fresh install from these files", STEPS)
        self.assertIn("Each writes `logs/run-<label>.jsonl`", STEPS)
        self.assertIn("a copy of [`build-sha256.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/build-sha256.txt) in `$P` itself",
                      STEPS)

    def test_grub_block_keeps_the_backup_and_reboot_is_separate(self):
        blocks = self.blocks()
        guarded = next(b for b in blocks if b.startswith("sudo test ! -e /etc/default/grub.voor-npu-2026-12-09"))
        self.assertLess(guarded.index("sudo test ! -e"), guarded.index("sudo cp -a"))
        self.assertLess(guarded.index("sudo cp -a"), guarded.index("sudo cmp"))
        self.assertLess(guarded.index("sudo cmp"), guarded.index("sudo sed"))
        update = "sudo update-grub && sudo grep -c 'amd_iommu=off' /boot/grub/grub.cfg"
        restore = "sudo cp -a /etc/default/grub.voor-npu-2026-12-09 /etc/default/grub"
        # Both routes: update and restart are blocks of their own, in this order, with the check in between.
        self.assertEqual([i for i, b in enumerate(blocks) if b == update], [4, 7])
        self.assertEqual([i for i, b in enumerate(blocks) if b == "sudo systemctl reboot"], [5, 8])
        self.assertEqual(blocks[6], restore)
        fences = [m.start() for m in re.finditer(r"```bash\n", STEPS)]
        between_there = STEPS[fences[4]:fences[5]]
        between_back = STEPS[fences[7]:fences[8]]
        self.assertIn("The last line should print `0`. Restart only after `update-grub` succeeded", between_there)
        self.assertIn("Continue only after the backup has been restored, the boot menu has updated successfully and the "
                      "check prints at least 1. If any step fails, stop here.", between_back)
        self.assertIn("If this reports an error, stop here.", STEPS[fences[6]:fences[7]])
        self.assertIn("if a backup with that name already exists, the whole block stops and changes nothing", STEPS)
        self.assertIn("press `e`, add ` amd_iommu=off` after `splash` on the line that starts with `linux`", STEPS)
        self.assertIn("A `0` on the first line means this boot has no `amd_iommu=off` option", STEPS)
        self.assertIn("Even then, check that the second line is above 0 (we had 35)", STEPS)
        self.assertIn("If `diff` shows nothing, the option is set somewhere else", STEPS)

    def test_firmware_step_stops_where_we_did_not_test(self):
        blocks = self.blocks()
        for command in ("sudo ln -s npu.sbin.1.1.2.65 /lib/firmware/amdnpu/17f0_11/npu_7.sbin",
                        "sudo modprobe -r amdxdna", "sudo modprobe amdxdna"):
            self.assertIn(command, blocks)  # one command per block, with a check after it
        for text in ("If it prints `1.1.2.65`, skip this step.",
                     "We tested the change only from `1.0.0.166`; with any other version, stop here.",
                     "If this reports `File exists`, stop and leave that file in place",
                     "If this reports that the module is in use, stop, close the program using the NPU",
                     "If loading fails with a signature error, stop and check your distribution's signed driver. "
                     "We did not test changing Secure Boot.",
                     "Way back, only for a link you created in this step:",
                     "We did not save the version readout right after the reload; a readout later in the same boot, "
                     "after all runs, showed `1.1.2.65`, and the kernel log shows no later driver reload "
                     "([`c7a6d9b/fw-readout.txt`](data/raw/2026-12-10/qwen4-npu/c7a6d9b/fw-readout.txt)).",
                     "We did not test whether the link still loads after a cold start",
                     "Our notes recorded `libamdf FIRMWARE status 0x00000001`.",
                     "Ubuntu's own firmware package did not put it there"):
            with self.subTest(text=text[:40]):
                self.assertIn(text, STEPS)

    def test_firmware_evidence_in_the_raw_files(self):
        before = (RAW / "host-before.txt").read_text()
        self.assertIn("-- firmware:\n1.0.0.166\n", before)
        self.assertIn("-- amd_iommu=off in cmdline (verwacht 0):\n0\n", before)
        self.assertIn("-- IOMMU-groepen (verwacht > 0):\n35\n", before)
        self.assertIn("crw-rw---- root:render /dev/accel/accel0", before)
        self.assertIn("Load firmware amdnpu/17f0_11/npu_7.sbin", (RAW / "kernel-log.txt").read_text())
        self.assertIn("Activation: OK", (RAW / "amdf-info.txt").read_text())
        log = (RAW / "run-log.txt").read_text()
        self.assertIn("einde NPU npu-rookproef: exit 1", log)
        self.assertIn("einde NPU npu-rookproef: exit 0", log)
        self.assertNotIn("libamdf FIRMWARE", "".join(p.read_text() for p in RAW.glob("*.txt")))
        self.assertIn("Our notes recorded the error as `libamdf FIRMWARE status 0x00000001`; no file here contains it.",
                      RAW_README)
        self.assertIn("We did not save the version readout right after the reload", RAW_README)
        readout = (NEW / "fw-readout.txt").read_text()
        self.assertIn("$ cat /sys/class/accel/accel0/device/fw_version\n1.1.2.65\n", readout)
        boot = datetime.fromisoformat(re.search(r"\$ uptime -s\n(.+)\n", readout).group(1) + "+01:00")
        when = datetime.fromisoformat(re.search(r"\$ date -Is\n(.+)\n", readout).group(1))
        loads = [line for line in readout.splitlines() if "Load firmware" in line]
        self.assertTrue(loads[-1].startswith("2026-12-10T04:37:30+01:00 ") and loads[-1].endswith("npu_7.sbin"))
        for launch in LAUNCHES.values():
            self.assertLess(boot.timestamp(), launch["launch_unix"])
            self.assertLess(launch["launch_unix"], when.timestamp())
        self.assertNotIn("07:41", NEW_README + RAW_README + SECTION)
        self.assertIn("(c7a6d9b/fw-readout.txt)", RAW_README)


class IommuCostTests(unittest.TestCase):
    """Step 1 weighs IOMMU on against Radeon speed with llama-bench rows from data/raw/2026-12-10/qwen4-iommu-gpu."""
    IOMMU = ROOT / "data/raw/2026-12-10/qwen4-iommu-gpu"
    ON = ("iommu-on-2026-12-10-run1.jsonl", "iommu-on-2026-12-10-run2.jsonl", "iommu-on-2026-12-10-run3.jsonl")
    OFF = ("iommu-off-2026-12-09-r1.jsonl", "iommu-off-2026-12-09-r2.jsonl")
    SETTINGS = ("build_commit", "build_number", "model_filename", "n_batch", "n_ubatch", "type_k", "type_v",
                "n_gpu_layers", "flash_attn", "devices", "load_mode", "lazy_mode", "split_mode", "n_threads")

    def bench(self, names):
        out = {"pp": [], "tg": [], "rows": []}
        for name in names:
            for row in map(json.loads, (self.IOMMU / name).read_text().splitlines()):
                out["rows"].append(row)
                self.assertEqual(len(row["samples_ts"]), 5)
                if (row["n_prompt"], row["n_gen"]) == (512, 0):
                    out["pp"].append(row["avg_ts"])
                elif (row["n_prompt"], row["n_gen"]) == (0, 128):
                    out["tg"].append(row["avg_ts"])
        return out

    def test_same_build_file_and_flags_on_both_days(self):
        on, off = self.bench(self.ON), self.bench(self.OFF)
        self.assertEqual((len(on["pp"]), len(on["tg"]), len(off["pp"]), len(off["tg"])), (3, 3, 2, 2))
        reference = {k: off["rows"][0][k] for k in self.SETTINGS}
        self.assertEqual(reference["build_commit"], "7258196bf")
        self.assertEqual((reference["n_batch"], reference["n_ubatch"], reference["flash_attn"], reference["load_mode"]),
                         (256, 128, 1, "mmap"))
        for row in on["rows"] + off["rows"]:
            self.assertEqual({k: row[k] for k in self.SETTINGS}, reference)
        command = (self.IOMMU / "iommu-off-2026-12-09-r1-command.txt").read_text().splitlines()[0]
        block = re.search(r"```text\n(\./llama-b13023/llama-bench .*?)\n```", STEPS, re.S).group(1)
        self.assertEqual(block, command)
        self.assertEqual((self.IOMMU / "iommu-off-2026-12-09-r2-command.txt").read_text().splitlines()[0], command)
        for flag in ("-b 256", "-ub 128", "-fa on", "-lm mmap", "-lzm auto", "-p 512", "-n 128", "-r 5"):
            self.assertIn(f" {flag} ", command + " ")

    def test_table_and_percentages(self):
        on, off = self.bench(self.ON), self.bench(self.OFF)
        rows_md = {line.split("|")[1].strip(): [c.strip() for c in line.split("|")[2:4]]
                   for line in STEPS.splitlines() if line.startswith("| IOMMU ")}
        self.assertEqual(rows_md["IOMMU off, December 9 (2 runs)"],
                         [" · ".join(f"{v:.1f}" for v in off["pp"]), " · ".join(f"{v:.1f}" for v in off["tg"])])
        self.assertEqual(rows_md["IOMMU on, December 10 (3 runs)"],
                         [" · ".join(f"{v:.1f}" for v in on["pp"]), " · ".join(f"{v:.1f}" for v in on["tg"])])
        self.assertEqual(min(on["pp"]), on["pp"][0])  # the lower first run
        # All runs first; the run without the lower first IOMMU-on run only as a second figure.
        pp_all, pp_two, pp_off = sum(on["pp"]) / 3, sum(on["pp"][1:]) / 2, sum(off["pp"]) / 2
        tg_on, tg_off = sum(on["tg"]) / 3, sum(off["tg"]) / 2

        def lower(a, b):
            return f"{100 * (1 - a / b):.1f}"

        self.assertEqual((lower(pp_all, pp_off), lower(pp_two, pp_off), lower(tg_on, tg_off)), ("8.6", "6.5", "2.1"))
        self.assertIn(f"Across all runs, prompt reading averaged {pp_all:.1f} tok/s with IOMMU on and {pp_off:.1f} with "
                      f"it off ({lower(pp_all, pp_off)}% lower). Using only the last two IOMMU-on runs gives "
                      f"{pp_two:.1f} tok/s ({lower(pp_two, pp_off)}% lower). Writing averaged {tg_on:.1f} versus "
                      f"{tg_off:.1f} tok/s ({lower(tg_on, tg_off)}% lower).", STEPS)
        self.assertIn(f"Even the two December 9 prompt-reading runs differed by about "
                      f"{round(100 * (off['pp'][0] / off['pp'][1] - 1)):.0f}%.", STEPS)
        # No full attribution to IOMMU: the setting, the day and a reboot changed together.
        self.assertIn("**Radeon speed with IOMMU on and off.**", STEPS)
        self.assertIn("Our NPU driver required IOMMU. The Radeon ran slower in the IOMMU-on tests, but these runs "
                      "cannot isolate the effect of that setting.", STEPS)
        self.assertIn("The table at the top of this step shows the Radeon speeds we observed with each setting.", STEPS)
        for text in ("costs the Radeon", "accepting this cost", "For the effect of IOMMU on Radeon speed"):
            self.assertNotIn(text, STEPS)
        self.assertIn("(data/raw/2026-12-10/qwen4-iommu-gpu/)", STEPS)
        self.assertNotIn("We did not measure the effect of this boot setting", STEPS)
        readme = (self.IOMMU / "README.md").read_text()
        self.assertIn(f"{pp_all:.2f} tok/s with IOMMU on (mean of all three runs) against {pp_off:.2f} with IOMMU off "
                      f"(mean of r1 and r2), {lower(pp_all, pp_off)}% lower. Without run 1, the mean with IOMMU on is "
                      f"{pp_two:.2f} ({lower(pp_two, pp_off)}% lower).", readme)
        self.assertIn(f"{tg_on:.2f} tok/s with IOMMU on (mean of all three runs) against {tg_off:.2f}", readme)
        self.assertIn("These runs cannot separate the effect of the IOMMU setting from the change of day and the reboot.",
                      readme)

    def test_npu_intro_names_only_runs_the_boot_check_covers(self):
        """The IOMMU sentence in the NPU intro names dated runs whose boot the kernel journal extract covers."""
        boot = (self.IOMMU / "boot-check.txt").read_text()
        self.assertIn("-1 <boot-id> Sun 2026-12-06 21:47:55 CET Thu 2026-12-10 04:31:31 CET", boot)
        self.assertIn("  0 <boot-id> Thu 2026-12-10 04:31:51 CET Thu 2026-12-10 16:19:18 CET", boot)
        off_from, off_to = datetime.fromisoformat("2026-12-06T21:47:55+01:00"), datetime.fromisoformat("2026-12-10T04:31:31+01:00")
        on_from = datetime.fromisoformat("2026-12-10T04:31:51+01:00")
        on_to = datetime.fromisoformat("2026-12-10T16:19:18+01:00")
        # December 9 MTP runs: inside the boot with amd_iommu=off.
        dec9 = sorted((ROOT / "data/raw/2026-12-09/qwen4-mtp-update/runs").iterdir())
        self.assertEqual(len(dec9), 7)
        for run in dec9:
            result = json.loads((run / "result.json").read_text())
            times = [datetime.strptime(run.name[:15], "%Y%m%dT%H%M%S").replace(tzinfo=off_from.tzinfo)]
            times += [datetime.fromisoformat(result[key]) for key in ("started", "ended") if key in result]
            for when in times:
                self.assertTrue(off_from < when < off_to, (run.name, when))
        # December 10 draft-depth runs: inside the current boot without amd_iommu=off.
        depth = [json.loads(p.read_text()) for p in sorted((ROOT / "data/raw/2026-12-10/qwen4-mtp-draft-depth/runs").glob("*/result.json"))]
        self.assertEqual(len(depth), 10)
        for result in depth:
            for key in ("started", "ended"):
                self.assertTrue(on_from < datetime.fromisoformat(result[key]) < on_to, result[key])
        # Overnight Radeon runs in this folder (gpu-*.jsonl): also inside the current boot, which host-before.txt
        # confirms at 04:32 with no amd_iommu=off and 35 IOMMU groups.
        starts = [row["start_unix"] for name in ("gpu-solo-voor.jsonl", "gpu-overlap.jsonl", "gpu-solo-na.jsonl")
                  for row in map(json.loads, (RAW / name).read_text().splitlines()) if "start_unix" in row]
        self.assertGreater(len(starts), 30)
        for start in starts:
            self.assertTrue(on_from.timestamp() < start < on_to.timestamp(), start)
        host = (RAW / "host-before.txt").read_text()
        self.assertIn("== 2026-12-10T04:32:36+01:00", host)
        self.assertIn("-- amd_iommu=off in cmdline (verwacht 0):\n0\n", host)
        self.assertIn("-- IOMMU-groepen (verwacht > 0):\n35\n", host)
        sentence = ("We ran our December 9 MTP tests with IOMMU off, and our December 10 draft-depth tests and overnight "
                    "Radeon runs with it on.")
        self.assertIn(sentence + " The table in [step 1](#how-to-get-it-working) has runs with both settings. For a "
                      "same-night Radeon comparison, see [NPU and GPU at the same time](#npu-and-gpu-at-the-same-time).",
                      SECTION)
        self.assertIn(sentence + " The `gpu-*.jsonl` files here contain the overnight Radeon measurements.", RAW_README)
        self.assertNotIn("elsewhere in this guide were measured with IOMMU off", PAGE)
        self.assertNotIn("elsewhere in this guide were measured with IOMMU off", RAW_README)

    def test_iommu_state_comes_from_the_boot_log(self):
        boot = (self.IOMMU / "boot-check.txt").read_text()
        before, after = boot.split("-- boot 0 (covers the December 10 runs", 1)
        self.assertIn("-1 <boot-id> Sun 2026-12-06 21:47:55 CET Thu 2026-12-10 04:31:31 CET", before)
        self.assertIn(" amd_iommu=off ", before)
        self.assertIn("SVA bind device failed", before)
        self.assertNotIn("amd_iommu=off ", after.split("-- boot 0, now:", 1)[0])
        self.assertIn("ls /sys/kernel/iommu_groups | wc -l\n35\n", after)
        times = [row["test_time"] for name in self.OFF for row in map(json.loads, (self.IOMMU / name).read_text().splitlines())]
        self.assertTrue(all("2026-12-06T20:47:55Z" < t < "2026-12-10T03:31:31Z" for t in times), times)
        times = [row["test_time"] for name in self.ON for row in map(json.loads, (self.IOMMU / name).read_text().splitlines())]
        self.assertTrue(all(t > "2026-12-10T03:31:51Z" for t in times), times)
        meta = (self.IOMMU / "iommu-on-2026-12-10-meta.txt").read_text()
        self.assertIn("cmdline-iommu-off=0 groepen=35", meta)
        self.assertIn("schoon start 2026-12-10T15:28:00+01:00", meta)
        for name in self.OFF:
            result = json.loads((self.IOMMU / name.replace(".jsonl", "-result.json")).read_text())
            self.assertFalse(result["other_gpu_work_seen"])
            self.assertEqual(result["runs"][0], {"name": "pp512_tg128", "returncode": 0, "wall_s": result["runs"][0]["wall_s"]})


class SafetyTests(unittest.TestCase):
    def test_safety_notes(self):
        sums = (NEW / "build-sha256.txt").read_text()
        header = [line for line in sums.splitlines() if line.startswith("#   ")]
        self.assertEqual(len(header), 6)
        self.assertTrue(any(line.endswith("kernels/qwen4/resident_so4_pf_moe.xdna") for line in header))
        self.assertIn("For `kernels/qwen4/resident_so4_pf_moe.xdna` the repository contains no source code or generator",
                      SAFETY)
        self.assertIn("The newer commit adds six prebuilt NPU programs.", SAFETY)
        self.assertIn("The host waits for the NPU without a deadline of its own.", SAFETY)
        self.assertIn("at least 45 GiB of memory available and stopped it if that dropped during the run", SAFETY)
        self.assertIn("one NPU job at a time, your own text prompts only", SAFETY)
        self.assertIn("For the HTTP test, bind to 127.0.0.1 on an unused high port, set `--no-vision` and `--max-batch 1`, "
                      "and send one request at a time with your own text as a string.", STEPS)
        self.assertIn("For the maker's HTTP server, follow the rules at the end of step 4.", SAFETY)
        self.assertIn("The runner loads this prebuilt program at startup. The runtime can select it for eligible prefill "
                      "blocks of 1,024 tokens or more. A separate scheduling option becomes eligible at 4,096 tokens. We "
                      "compared the binary hashes across commits. Rebuilding the new Qwen4 program from source remains "
                      "unverified.", SAFETY)
        self.assertIn("M >= 1024 && e->has_bo_moe", UPSTREAM)
        self.assertIn("((M >= 4096) ? 256 : 0)", UPSTREAM)
        self.assertIn("--host 0.0.0.0", UPSTREAM)
        self.assertIn('--max-batch "${MAX_BATCH:-8}"', UPSTREAM)
        self.assertIn("with up to eight requests at once by default", STEPS)
        self.assertIn("that limit does not guarantee that a stalled driver recovers", SAFETY)
        self.assertIn("we compared their hashes across commits, but did not rebuild them from source", NOT_TESTED)
        self.assertNotIn("we did not rebuild them from source or compare them", SECTION)
        self.assertIn("Heavy work on both at the same time can hang some Strix Halo hosts", SAFETY)
        self.assertIn("Gufo's install guide warns that heavy GPU and NPU work at the same time can hang", OVERLAP)
        self.assertEqual(len([line for line in sums.splitlines() if re.match(r"[0-9a-f]{64}  kernels/", line)]), 110)


class NpuLinksAndBundleTests(unittest.TestCase):
    def test_anchors_and_readme_lines(self):
        headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", PAGE, re.M)}
        for anchor in ("qwen4-on-the-npu-december-10", "how-to-get-it-working", "npu-and-gpu-at-the-same-time",
                       "what-we-did-not-test", "safety-notes-for-c7a6d9b", "answer-quality-and-a-coding-agent"):
            self.assertIn(anchor, headings)
        self.assertIn("(#how-to-get-it-working)", SECTION)
        # The Qwen4 teaser line, and since December 10 also the "New, December 10" line at the top of the start block.
        self.assertEqual(README.count("(QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10)"), 3)
        fig = figures()
        self.assertIn(f"{f1(fig['chat'])} tok/s in a four-turn chat with MTP and {f1(fig['edit'])} tok/s on a Python code "
                      "edit on our Beelink, with the Radeon idle.", README)
        self.assertIn("We used IOMMU, updated the NPU firmware, built the runtime at commit `c7a6d9b` and kept the maker's "
                      "16-thread settings for speed", README)
        self.assertNotIn("no local NPU LLM row is published yet", README)
        self.assertIn("FastFlowLM inference remains untested here.", README)
        readme_headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", README, re.M)}
        self.assertIn("step-12-choose-the-iommu-policy", readme_headings)
        self.assertIn("(README.md#step-12-choose-the-iommu-policy)", SECTION)
        raw_headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", RAW_README, re.M)}
        self.assertIn("text-model-files", raw_headings)
        self.assertIn("firmware-switch", raw_headings)
        self.assertIn("(data/raw/2026-12-10/qwen4-npu/README.md#text-model-files)", SECTION)
        self.assertIn("(c7a6d9b/README.md)", RAW_README)
        self.assertIn("(../README.md#text-model-files)", NEW_README)

    def test_every_linked_raw_file_exists(self):
        for target in re.findall(r"\]\((data/raw/2026-12-10/qwen4-npu/[^)#]*)", SECTION):
            with self.subTest(target=target):
                self.assertTrue((ROOT / target).exists() or "*" in target)

    def test_text_model_file_list(self):
        block = RAW_README.split("### Text-model files\n", 1)[1]
        names = re.search(r"```text\n(.*?)\n```", block, re.S).group(1).split()
        self.assertEqual(len(names), 34)
        self.assertEqual(len(set(names)), 34)
        self.assertFalse([n for n in names if n.endswith(".py") or "vision" in n])

    def test_section_sits_between_december_9_and_the_measurements(self):
        self.assertLess(PAGE.index("## December 9: new MTP weights"), PAGE.index(HEADING))
        self.assertLess(PAGE.index(HEADING), PAGE.index("## Measured on our Beelink"))

    def test_data_files_match_their_checksums(self):
        sums = (RAW / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(sums), len(list(RAW.glob("*.jsonl"))))
        for folder, lines in ((RAW, sums), (NEW, (NEW / "SHA256SUMS").read_text().splitlines())):
            for line in lines:
                digest, name = line.split("  ", 1)
                with self.subTest(file=f"{folder.name}/{name}"):
                    self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        for folder in (NEW, QUAL, OC):
            with self.subTest(folder=folder.name):
                lines = (folder / "SHA256SUMS").read_text().splitlines()
                for line in lines:
                    digest, name = line.split("  ", 1)
                    self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
                listed = {line.split("  ", 1)[1] for line in lines}
                present = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {"README.md",
                                                                                                         "SHA256SUMS"}
                self.assertEqual(listed, present)

    def test_evidence_window_ends_with_the_last_run(self):
        self.assertFalse((RAW / "end.txt").exists())
        self.assertNotIn("end.txt", RAW_README)
        log = (RAW / "run-log.txt").read_text().splitlines()
        self.assertTrue(log[-1].startswith("2026-12-10T05:19:37+01:00 einde variant k6t512 stacked"))
        new_log = (NEW / "run-log.txt").read_text()
        for label in LAUNCHES:
            self.assertIn(f" start {label} ", new_log)
            self.assertIn(f" einde {label} exit 0", new_log)

    def test_public_data_has_no_machine_specific_details(self):
        # Check the public data for machine-specific paths, process IDs and unredacted identifiers.
        # Only general patterns here; the patterns are split so this file does not match them itself.
        generic = {
            "home path": re.compile(r"(?<![\w.])/" + "home/"),
            "macOS home path": re.compile(r"(?<![\w.])/" + "Users/"),
            "temp path": re.compile(r"(?<![\w.])/" + "tmp/"),
            "root home path": re.compile(r"(?<![\w.])/" + "root/"),
            "control-group path": re.compile(r"c" + r"group"),
            "systemd unit name": re.compile(r"[\w-]\." + r"service\b"),
            "process id field": re.compile(r'"' + r'pid"\s*:'),
            "process id value": re.compile(r"\bp" + r"id[ =:]+\d+", re.I),
            "file-system UUID": re.compile(r"UUID=[0-9a-f]{8}-"),
            "IPv4 address": re.compile(r"\b(?!127\.0\.0\.1\b|0\.0\.0\.0\b|1\.0\.0\.166\b|1\.1\.2\.65\b)"
                                       r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
        }
        generic.update(validator.DOC_SENSITIVE_PATTERNS)
        files = [p for p in RAW.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 70)
        texts = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in files}
        texts["QWEN4_STRIX_HALO.md (NPU section)"] = SECTION
        for where, text in texts.items():
            for name, pattern in generic.items():
                with self.subTest(path=where, pattern=name):
                    self.assertIsNone(pattern.search(text))


class SiteMirrorTests(unittest.TestCase):
    """The strixhaloguide.com NPU block repeats these sentences word for word; keep them in the guide."""
    SITE_TEXT = (
        "New · December 10, 2026",
        "Qwen4 on the Strix Halo NPU: 160.0 tok/s on a Python code edit, with the Radeon idle",
        "If you want the Radeon free for another job, Qwen4 can generate text on the NPU and the processor cores of "
        "the Ryzen AI Max+ 395. On one 128 GB Beelink, Qwen4 generated 160.0 tokens per second on one small Python "
        "edit and 73.7 in a four-turn chat. Our best results in all three categories exceeded the figures in the "
        "runtime's README. The maker does not publish the prompts behind those figures. A separate base-chat run "
        "reached 43.1 tokens per second, below the maker's 44.2. We used HawgAuto's third-party runtime at its newer "
        "commit.",
        "It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
        "once-per-second samples during these runs. All 70 measured runs of the stacked edit with a 512-token limit "
        "returned the same complete file.",
        "Speed: 45.2–46.3 tok/s without speculation, 73.7 tok/s in a four-turn chat with MTP and 160.0 tok/s on the "
        "code edit with stacked speculation. That is 2–5%, 3% and 16% above the maker's published figures for those "
        "tasks; the maker does not publish the prompts behind them.",
        "Quality: in 40 short tasks at temperature 0, the chat and code-edit settings each passed 28/40, against 27/40 "
        "and 26/40 in two runs on the older runtime, and every setting scored 0/8 on arithmetic. In three completed "
        "OpenCode runs of one JavaScript repair on the NPU server, all four tests passed each time; an earlier attempt "
        "was stopped under memory pressure.",
        "Older runtime: with identical settings, the older commit 0e96acd gave 39.5–39.8, 63.9 and 137.1 tok/s the "
        "same morning, against 45.2–46.3, 73.4 and 154.9 on c7a6d9b. In a replay on the newer commit, a 2-bit "
        "preselection cut the step picking each next token from 3.65 to 0.51 ms, about 3.1 of the 3.45 ms per token "
        "between the older settings and the defaults.",
        "GPU cost: on the older runtime, in one 17-second overlap with our earlier eight-thread setup and a repetitive "
        "NPU prompt, Qwen4 on the Radeon fell from 50.6 to 43.2 tok/s (−15%) and the NPU fell from 58.9 to 37.3 tok/s "
        "(−37%). We have not repeated this on c7a6d9b.",
        "To get it working we turned IOMMU on, linked the newer NPU firmware and built runtime c7a6d9b, then disabled "
        "four options when running the benchmarks. For speed, keep the maker's 16-thread settings: on the older "
        "runtime, eight threads reached about half the base speed, and 32 threads was also slower.",
        "Base: five runs per prompt; chat: seven four-turn conversations; code edit: seven runs, each after a warm-up. "
        "Temperature 0, thinking off, up to 256 new tokens (512 for the code edit). One machine, one morning.",
        "We ran our December 9 MTP tests with IOMMU off, and our December 10 draft-depth tests and overnight Radeon "
        "runs with it on.",
        "One new NPU program has no published source code, and the runtime waits for the NPU without a time limit "
        "of its own, so we ran every test under an outer time limit.",
        "Gufo's install guide warns that heavy GPU and NPU work at the same time can hang some Strix Halo hosts "
        "until power-cycled. AMD reports a BIOS fix tested on one Halo system; check your manufacturer's release "
        "notes. Our 17-second test does not establish long-run stability.",
        "Not tested: real documents over 1,000 tokens, two clients sharing the NPU, long sessions and speed through "
        "the maker's HTTP server.",
    )
    HOME_LINE = "New · December 10: Qwen4 on the NPU, measured. 160.0 tok/s on a Python code edit, with the Radeon idle."

    def test_site_sentences_are_in_the_guide_section(self):
        plain = SECTION.replace("`", "")
        for text in self.SITE_TEXT:
            with self.subTest(text=text[:40]):
                self.assertIn(text, plain)

    def test_home_line_repeats_the_date_figure_and_claim_of_the_heading(self):
        label, heading = self.SITE_TEXT[0], self.SITE_TEXT[1]
        news = self.HOME_LINE.partition(" · ")[2]
        self.assertTrue(news.startswith(label.split(" · ")[1].rsplit(",", 1)[0] + ":"))
        figure = re.search(r"[0-9]+(?:\.[0-9]+)? tok/s", news)[0]
        self.assertIn(figure, heading)
        self.assertIn(news.rsplit(". ", 1)[-1].removesuffix("."), heading)


# ---- answer quality (quality/) and the OpenCode test (opencode/) ----

def quality_rows(name):
    return {r["id"]: r for r in map(json.loads, (QUAL / "runs" / name).read_text().splitlines())}


def quality_grade(name):
    return json.loads((QUAL / "runs" / name).read_text())


def passed(row):
    return {t["id"] for t in quality_grade(f"{row}.supplemented.grade.json")["tasks"] if t["status"] == "pass"}


def oc_runs():
    return [r for r in map(json.loads, (OC / "scores.jsonl").read_text().splitlines()) if "run" in r]


def thousands(value):
    return f"{value:,}"


class QualityDataTests(unittest.TestCase):
    def test_task_set_grader_and_self_test(self):
        tasks = [json.loads(line) for line in (QUAL / "tasks.jsonl").read_text().splitlines()]
        self.assertEqual(len(tasks), 40)
        self.assertEqual({k: sum(t["kind"] == k for t in tasks) for k in KINDS}, {k: 8 for k in KINDS})
        hidden = {kind: sum(len(json.loads((QUAL / "hidden" / f"{t['id']}.json").read_text())["cases"])
                            for t in tasks if t["kind"] == kind) for kind in ("python", "edit")}
        self.assertEqual(hidden, {"python": 52, "edit": 55})
        self.assertIn("52 hidden tests for the eight Python functions and 55 for the eight edits", QUAL_README)
        self.assertEqual({p.stem for p in (QUAL / "hidden").glob("*.json")}, {t["id"] for t in tasks})
        log = (QUAL / "selftest.log").read_text()
        self.assertIn("PASS: 40 reference answers, 107 hidden code tests, 25 deliberate wrong answers", log)
        self.assertEqual(sum(1 for line in log.splitlines() if line.startswith("reference [") and line.endswith("] pass")),
                         40)
        self.assertIn("all 40 reference answers pass, all 25 deliberately wrong answers fail", QUAL_README)

    def test_settings_of_each_row(self):
        expected = {"a1": ("old-base", "base", "none", 0), "a2": ("old-base", "base", "none", 0),
                    "b0": ("new-base", "base", "none", 0), "bm": ("new-mtp", "mtp", "none", 3),
                    "bs": ("new-stacked", "stacked", "dualsam", 6)}
        for row, (config, mode, drafter, k) in expected.items():
            for run in (row, f"{row}-budget2"):
                with self.subTest(run=run):
                    line = next(json.loads(x) for x in (QUAL / "runs" / f"{run}.stderr").read_text().splitlines()
                                if x.startswith('{"config"'))
                    self.assertEqual((line["config"], line["mode"], line["drafter"], line["mtp_k"]),
                                     (config, mode, drafter, k))
                    self.assertEqual((line["temperature"], line["seed"], line["enable_thinking"], line["max_seq"]),
                                     (0, 42, False, 4096))
                    self.assertEqual(line["margin"], 0.8 if row == "bs" else 1.2)
                    answers = quality_rows(f"{run}.jsonl").values()
                    self.assertEqual({r["config"] for r in answers}, {config})
                    self.assertEqual({r["counters"]["prefix_hits"] for r in answers}, {0})
        # The two faster rows use the decoding settings of the chat and code-edit speed rows.
        self.assertEqual((LAUNCHES["d-prefix"]["mode"], LAUNCHES["d-prefix"]["args"][2:6]),
                         ("mtp", ["--mtp-k", "3", "--margin", "1.2"]))
        self.assertEqual((LAUNCHES["c-k6-m08-best"]["mode"], LAUNCHES["c-k6-m08-best"]["env"][-1],
                          LAUNCHES["c-k6-m08-best"]["args"][4:8]),
                         ("stacked", "DRAFTER=dualsam", ["--mtp-k", "6", "--margin", "0.8"]))
        self.assertIn("The two faster settings are the decoding settings of the chat and code-edit rows above", QUALITY)
        prompts = {row: {i: (r["prompt_tokens"], r["prompt_token_sha256"]) for i, r in quality_rows(f"{row}.jsonl").items()}
                   for row in QUALITY_ROWS}
        self.assertEqual(len({json.dumps(v, sort_keys=True) for v in prompts.values()}), 1)
        sizes = [n for n, _ in prompts["a1"].values()]
        self.assertEqual((min(sizes), max(sizes)), (38, 188))
        self.assertIn("(38 to 188 prompt tokens, the same prompt-token hash per task)", QUAL_README)

    def test_grades_belong_to_the_published_answers(self):
        tasks_sha = hashlib.sha256((QUAL / "tasks.jsonl").read_bytes()).hexdigest()
        for row in QUALITY_ROWS:
            for name in (row, f"{row}.supplemented"):
                with self.subTest(file=name):
                    grade = quality_grade(f"{name}.grade.json")
                    self.assertEqual(grade["input_sha256"],
                                     hashlib.sha256((QUAL / "runs" / f"{name}.jsonl").read_bytes()).hexdigest())
                    self.assertEqual(grade["tasks_sha256"], tasks_sha)
                    self.assertEqual(len(grade["tasks"]), 40)

    def test_double_budget_rerun(self):
        ids = {"edit-folders", "fact-dactyl", "math-blend", "math-shifts", "math-tokens"}
        truncated = set()
        for row in QUALITY_ROWS:
            first, again, merged = (quality_rows(f"{row}.jsonl"), quality_rows(f"{row}-budget2.jsonl"),
                                    quality_rows(f"{row}.supplemented.jsonl"))
            with self.subTest(row=row):
                self.assertEqual(set(again), ids)
                self.assertFalse(any(r["truncated"] for r in again.values()))
                for task_id, answer in merged.items():
                    self.assertEqual(answer, again[task_id] if task_id in ids else first[task_id])
                self.assertEqual(quality_grade(f"{row}.supplemented.grade.json")["totals"]["all"]["truncated"], 0)
                truncated |= {t["id"] for t in quality_grade(f"{row}.grade.json")["tasks"] if t["status"] == "truncated"}
        self.assertEqual(truncated, {"math-tokens", "math-shifts", "edit-folders"})
        self.assertIn("Three of the five IDs were cut short in the rows here", QUAL_README)
        self.assertIn("Five tasks were rerun in every configuration with twice the output budget after at least one "
                      "initial answer was cut short.", QUALITY)
        self.assertEqual(passed("a1") & {"edit-folders"}, set())
        self.assertIn("edit-folders", {t["id"] for t in quality_grade("a1.grade.json")["tasks"] if t["status"] == "pass"})

    def test_scores_and_the_quality_block(self):
        totals = {row: quality_grade(f"{row}.supplemented.grade.json")["totals"] for row in QUALITY_ROWS}
        count = {row: totals[row]["all"]["pass"] for row in QUALITY_ROWS}
        self.assertEqual(count, {"a1": 27, "a2": 26, "b0": 27, "bm": 28, "bs": 28})
        stable = passed("a1") & passed("a2")
        self.assertEqual(len(stable), 26)
        for row in ("b0", "bm", "bs"):
            self.assertLessEqual(stable, passed(row))
        for row in ("bm", "bs"):
            self.assertLessEqual(passed("b0"), passed(row))
        self.assertEqual({totals[row]["math"]["pass"] for row in QUALITY_ROWS}, {0})
        self.assertFalse([row for row in QUALITY_ROWS if all(totals[row][k]["pass"] >= 6 for k in KINDS)])
        for row in QUALITY_ROWS:
            line = f"| `{row}` | " + " | ".join(str(totals[row][k]["pass"]) for k in KINDS) + f" | {count[row]} |"
            self.assertIn(line, QUAL_README)
        olds = [quality_rows(f"{row}.supplemented.jsonl")["math-meters"]["text"] for row in ("a1", "a2")]
        news = [quality_rows(f"{row}.supplemented.jsonl")["math-meters"]["text"] for row in ("b0", "bm", "bs")]
        self.assertTrue(all("980 cm" in text for text in olds))
        self.assertTrue(all("9.8 m = 1000 cm" in text and "980" not in text for text in news))
        block = (f"We measured Qwen4 on one Beelink using 40 short English tasks at temperature 0. With the current "
                 f"weights, the old runtime passed {count['a1']}/40 and {count['a2']}/40 in two runs. On the new runtime, "
                 f"base decoding passed {count['b0']}/40, MTP alone passed {count['bm']}/40, and MTP with Dual-SAM passed "
                 f"{count['bs']}/40. Both faster settings retained all {len(stable)} tasks passed by both old runs, with "
                 "zero new failures against the new base run. Five tasks were rerun in every configuration with twice the "
                 "output budget after at least one initial answer was cut short.\n\nAll of these configurations scored "
                 "0/8 on arithmetic under the required number-only format. We saw both formatting errors and wrong "
                 "calculations. On one conversion, both old runs eventually corrected their answer to 980 cm, while all "
                 "three new settings said 9.8 m was 1,000 cm. None met our predeclared requirement of at least 75% in "
                 "every category. We tested short, independent prompts. The separate speed runs used different "
                 "workloads, and the runtime author has not published the prompts used for their figures.")
        self.assertIn(block, QUALITY)
        a1, a2 = quality_rows("a1.jsonl"), quality_rows("a2.jsonl")
        self.assertEqual(sum(a1[i]["token_sha256"] == a2[i]["token_sha256"] for i in a1), 15)
        self.assertIn("only 15 of the 40 first answers of `a1` and `a2` had identical tokens", QUAL_README)

    def test_quality_line_at_the_top(self):
        count = {row: quality_grade(f"{row}.supplemented.grade.json")["totals"]["all"]["pass"] for row in QUALITY_ROWS}
        runs = oc_runs()
        self.assertEqual(count["bm"], count["bs"])
        self.assertIn(f"- Quality: in 40 short tasks at temperature 0, the chat and code-edit settings each passed "
                      f"{count['bm']}/40, against {count['a1']}/40 and {count['a2']}/40 in two runs on the older runtime, "
                      f"and every setting scored 0/8 on arithmetic. In {['zero', 'one', 'two', 'three'][len(runs)]} "
                      "completed OpenCode runs of one JavaScript repair on the NPU server, all four tests passed each "
                      "time; an earlier attempt was stopped under memory pressure.", SECTION)

    def test_radeon_idle_during_the_quality_runs(self):
        for row in QUALITY_ROWS:
            for name in (f"{row}.gpu.jsonl", f"{row}-budget2.gpu.jsonl"):
                with self.subTest(file=name):
                    samples = [json.loads(line)["gpu_busy_pct"] for line in (QUAL / "runs" / name).read_text().splitlines()]
                    self.assertGreater(len(samples), 5)
                    self.assertEqual(set(samples), {0})


class OpenCodeDataTests(unittest.TestCase):
    def test_runs_and_the_opencode_block(self):
        runs = oc_runs()
        self.assertEqual([r["run"] for r in runs], ["run-1", "run-2", "run-3"])
        self.assertEqual({(r["pass"], r["tests"], r["versie"]) for r in runs}, {(True, 4, "opencode v2.4.5")})
        self.assertEqual([r["beurten"] for r in runs], [6, 5, 6])
        tools = sum(r["tool_calls"] for r in runs)
        self.assertEqual((tools, sum(r["tool_err"] for r in runs)), (21, 0))
        gpu = sum(r["gpu_samples"] for r in runs)
        self.assertEqual(({v for r in runs for v in r["gpu_values_pct"]}, gpu), ({0}, 40))
        longest = max(max(r["prompt_tokens"]) for r in runs)
        self.assertEqual({r["prompt_tokens"][0] for r in runs}, {4416})
        self.assertEqual({reason for r in runs for reason in r["stop_reasons"]}, {"tool_calls", "stop"})
        command = (OC / "server-command.txt").read_text()
        context = int(re.search(r"--max-seq (\d+)", command).group(1))
        for flag in ("--host 127.0.0.1", "--no-vision", "--max-batch 1", "--mtp-k 3 --mtp-min-margin 1.2", "env -i",
                     "setpriv --no-new-privs", *SAFE_OFF):
            self.assertIn(flag, command)
        times = [f"{r['tijd_s']:.3f}" for r in runs]
        block = ("We ran OpenCode 2.4.5 on one Beelink against the local Qwen4 NPU server with the current weights. Across "
                 "three completed runs of the same two-file JavaScript repair, all four unchanged tests passed each time "
                 "in a separate container. The agent tested before and after the edit in every run and recorded zero tool "
                 f"errors across {tools} tool calls. An earlier attempt was stopped under memory pressure before the agent "
                 "finished its final turn.\n\nThe stock fallback template omitted the tool definitions. We loaded Qwen's "
                 "official compatibility chat template, verified structured tool calls in both streaming and "
                 "non-streaming responses, and used the server defaults of temperature 1.0 and top-p 0.95 for the agent "
                 f"runs. The client took {times[0]}, {times[1]} and {times[2]} seconds with one server shared across the "
                 f"three runs. The longest prompt contained {thousands(longest)} tokens with the server context set to "
                 f"{thousands(context)}. All {gpu} once-per-second Radeon samples during those runs read 0%. We tested "
                 "this setup on a prepared machine.")
        self.assertIn(block, QUALITY)
        self.assertEqual(len({r["reeks"] for r in map(json.loads, (OC / "scores.jsonl").read_text().splitlines())}), 1)
        self.assertIn("This is an observation, not a setup recipe", QUALITY)

    def test_each_run_tested_before_and_after_and_changed_only_the_two_files(self):
        for run in ("run-1", "run-2", "run-3"):
            with self.subTest(run=run):
                summary = json.loads((OC / run / "summary.json").read_text())
                self.assertEqual((summary["changed"], summary["test_untouched"], summary["passed"],
                                  summary["tests_passed"], summary["tool_errors"]),
                                 (["ledger.mjs", "report.mjs"], True, True, 4, 0))
                sequence = json.loads((OC / run / "tool-sequence.json").read_text())
                self.assertEqual({t["status"] for t in sequence}, {"completed"})
                tests = [i for i, t in enumerate(sequence) if t["tool"] == "shell" and "node --test" in t["input"]]
                edits = [i for i, t in enumerate(sequence) if t["tool"] in ("edit", "write")]
                self.assertTrue(tests and edits and tests[0] < edits[0] and tests[-1] > edits[-1])
                self.assertEqual({t["input"].rsplit("/", 1)[-1] for t in sequence if t["tool"] in ("edit", "write")},
                                 {"ledger.mjs", "report.mjs"})
                output = (OC / run / "verification.stdout").read_text()
                self.assertIn("# tests 4\n", output)
                self.assertIn("# pass 4\n", output)
                self.assertIn("# fail 0\n", output)

    def test_sampling_defaults_and_template(self):
        for run in ("run-1", "run-2", "run-3"):
            params = json.loads((OC / run / "request-params.json").read_text())
            self.assertTrue(params)
            self.assertFalse(any(p["temperature_sent"] or p["top_p_sent"] for p in params))
            self.assertEqual({p["tools"] for p in params}, {11})
            self.assertEqual({p["max_tokens"] for p in params}, {2048})
        self.assertIn("src/qwen4_server.py:940:     temperature: float | None = 1.0", UPSTREAM)
        self.assertIn("src/qwen4_server.py:941:     top_p: float | None = 0.95", UPSTREAM)
        smoke = OC / "tool-smoke"
        self.assertEqual(json.loads((smoke / "request.json").read_text())["temperature"], 0)
        fallback = (smoke / "fallback-template.out").read_text()
        self.assertNotIn("tool_calls", fallback)
        self.assertIn("I don't have a tool called `lookup_capital`", fallback)
        self.assertIn('"prompt_tokens":24', fallback)
        self.assertNotIn('"tool_calls"', (smoke / "fallback-template-stream.out").read_text())
        with_template = (smoke / "qwen-template.out").read_text()
        self.assertIn('"name":"lookup_capital","arguments":"{\\"country\\": \\"France\\"}"', with_template)
        self.assertIn('"finish_reason":"tool_calls"', with_template)
        self.assertIn('"prompt_tokens":180', with_template)
        stream = (smoke / "qwen-template-stream.out").read_text()
        self.assertIn('"name": "lookup_capital"', stream)
        self.assertIn('"finish_reason": "tool_calls"', stream)
        config = json.loads((OC / "opencode.json").read_text())
        model = config["provider"]["qwen4"]["models"]["qwen4-tuned"]
        self.assertEqual((config["provider"]["qwen4"]["options"]["body"]["max_tokens"], model["limit"]["context"],
                          model["tool_call"]), (2048, 33792, True))
        self.assertIn("e45bb9529f2e6c3f4c2c91984926a3e1619f296d/tokenizer-compat/chat_template.jinja", QUALITY)
        self.assertIn("33d8fe1cbc49b3320af4afe54b00b9cb14dbf26745e2284fa601bbf46eb958e0", OC_README)

    def test_aborted_attempt(self):
        stop = json.loads((OC / "aborted-attempt/stop.json").read_text())
        self.assertIn("some avg10=7.36", stop["guard_failure"])
        self.assertIn("103104916 KiB", stop["guard_failure"])
        self.assertEqual(round(103104916 / 1024**2), 98)
        self.assertIn("(`some avg10=7.36`, with about 98 GiB still available and no swap growth)", OC_README)
        self.assertIn("# pass 4\n", (OC / "aborted-attempt/verification.stdout").read_text())
        self.assertIn("some avg10=2.35", json.loads((OC / "server-start-stop.json").read_text())["guard_failure"])


class PublicTextTests(unittest.TestCase):
    TEXTS = {"section": SECTION, "readme line": README.split("**Other RAM size")[0], "raw README": RAW_README,
             "c7a6d9b README": NEW_README, "quality README": QUAL_README, "opencode README": OC_README}

    def test_no_claim_beyond_the_quality_review(self):
        texts = dict(self.TEXTS, site=" ".join(SiteMirrorTests.SITE_TEXT + (SiteMirrorTests.HOME_LINE,)))
        for where, text in texts.items():
            for phrase in FORBIDDEN:
                with self.subTest(where=where, phrase=phrase):
                    self.assertNotIn(phrase, text.lower())
        self.assertNotIn("recommend", SECTION.lower())
        self.assertIn("fastest settings we measured", SECTION)

    def test_the_other_weights_stay_out(self):
        texts = dict(self.TEXTS, site=" ".join(SiteMirrorTests.SITE_TEXT + (SiteMirrorTests.HOME_LINE,)))
        for where, text in texts.items():
            with self.subTest(where=where):
                self.assertIsNone(re.search(r"\bK3\b", text))
                self.assertNotIn("ff8a8b0", text)

    def test_script_versions_per_run(self):
        published = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (NEW / "scripts").glob("measure_*.py")}
        versions = {v["label"]: v for v in map(json.loads, (NEW / "script-versions.jsonl").read_text().splitlines())}
        self.assertEqual(set(versions), set(LAUNCHES))
        for label, v in versions.items():
            with self.subTest(label=label):
                self.assertEqual(v["script"], LAUNCHES[label]["script"])
                if v["script_sha256"] is None:
                    self.assertIsNone(v["same_as_published_script"])
                else:
                    self.assertEqual(v["same_as_published_script"], v["script_sha256"] == published[v["script"]])
        self.assertEqual([versions[label]["same_as_published_script"] for label in ("d-prefix", "c-k6-m08-best")],
                         [True, True])
        self.assertTrue(versions["c-k6-m08-best"]["script_sha256"].startswith("8b6887cd"))
        self.assertTrue(versions["c-k4-ngram"]["script_sha256"].startswith("17a6fe07"))
        self.assertIn(False, {v["same_as_published_script"] for v in versions.values()})
        short = {label for label in LAUNCHES if "max_tokens" not in new_rows(label)[0]}
        self.assertEqual(short, {"a-smoke", "b-new-base", "b-old-base", "b-old-k4", "c-k4-ngram", "c-k4-dualsam"})
        self.assertIn("the rows of " + ", ".join(f"`{x}`" for x in ("a-smoke", "b-new-base", "b-old-base", "b-old-k4",
                                                                   "c-k4-ngram")) + " and `c-k4-dualsam` have no "
                      "`max_tokens` field", NEW_README)


if __name__ == "__main__":
    unittest.main()
