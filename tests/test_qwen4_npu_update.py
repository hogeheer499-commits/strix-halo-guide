"""Tie the December 10 NPU section to its raw data in data/raw/2026-12-10/qwen4-npu (first run, runtime 0e96acd)
and data/raw/2026-12-10/qwen4-npu/c7a6d9b (the newer runtime that the main table uses)."""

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
HEADING = "## Qwen4 on the NPU (December 10)\n"
SECTION = PAGE.split(HEADING, 1)[1].split("\n## ", 1)[0]
LINES = SECTION.splitlines()
STEPS = SECTION.split("### How to get it working\n", 1)[1].split("\n### ", 1)[0]
SAFETY = SECTION.split("### Safety notes for c7a6d9b\n", 1)[1].split("\n### ", 1)[0]
LIMIT = SECTION.split("### Why the older runtime stayed near 40 tok/s\n", 1)[1].split("\n### ", 1)[0]
OVERLAP = SECTION.split("### NPU and GPU at the same time\n", 1)[1].split("\n### ", 1)[0]
# The maker's published figures (README of HawgAuto/HTR-xdna-server, lines 34 and 46, the same at 0e96acd and c7a6d9b).
MAKER = {"base": 44.2, "chat": 71.4, "edit": 137.6}
MAKER_README = "https://github.com/HawgAuto/HTR-XDNA2-server-/blob/c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c/README.md?plain=1"
# Last line of the complete edited file in the code-edit task.
EDIT_LAST_LINE = "    out.write_text(json.dumps(summarize(readings), indent=2))"
# The settings the wrapper passes to every run (maker's 16-thread settings plus the four options that stay off).
SAFE_OFF = ("HTR_PLE_UMA=0", "HTR_PLE_UMA_WARM=0", "HTR_PLE_FP8G=0", "HTR_SAM_RING=0")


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
        row = table_row("c7a6d9b with model f60bd1c, best settings we found")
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
        self.assertIn("In all 70 counted runs of the ten code-edit settings on both commits, the reply was the same complete "
                      "file with identical tokens (268), with the class renamed everywhere and `min(values)` added.", SECTION)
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
        self.assertIn(f"{f1(fig['edit'])} is the speed of one small Python edit, not of chat: our four-turn chat reached "
                      f"{f1(fig['chat'])} tokens per second once the model started answering.", SECTION)
        self.assertIn("all three of our tests came out above the maker's published figures", SECTION)

    def test_older_runtime_line(self):
        fig = figures()
        self.assertIn(f"- Older runtime: with identical settings, the older commit 0e96acd gave "
                      f"{span(fig['old_base'].values())}, {f1(fig['chat_old'])} and {f1(fig['edit_old'])} tok/s the same "
                      f"morning, against {span(fig['base'].values())}, {f1(fig['chat_same'])} and {f1(fig['edit_same'])} "
                      f"on c7a6d9b. For base decode, almost all of the gain comes from a 2-bit preselection that cut the "
                      f"step picking each next token from {f2(replay('old_split_full_head', 'lm_head'))} to "
                      f"{f2(replay('default_open', 'lm_head'))} ms.", SECTION)

    def test_it_works_line(self):
        self.assertIn("- It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
                      "once-per-second samples during these runs. On the code edit, all 70 runs across both commits and ten "
                      "settings returned the same complete file.", SECTION)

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
        self.assertIn(f"With the older commit's split of work and the full LM head, it took "
                      f"{f2(replay('old_split_full_head', 'lm_head'))} ms of each "
                      f"{f2(replay('old_split_full_head'))} ms token", LIMIT)
        self.assertIn(f"{f1(replay('default_open', 'gdn_linear'))} ms for the linear-attention projections and "
                      f"{f1(replay('default_open', 'moe_routed'))} ms for the routed experts", LIMIT)
        settings = {r["setting"] for r in REPLAYS}
        self.assertEqual(len(settings), 12)
        self.assertIn("with twelve settings in one process (two rounds of three prompts)", LIMIT)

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
        self.assertIn("On the code edit, every setting matched the full LM head exactly.", LIMIT)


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
        self.assertIn("We built with GCC 13.3.0 inside Bubblewrap, without network and without access to the NPU or GPU.",
                      STEPS)
        self.assertIn("check out commit `c7a6d9b282b29f4a0b99e4cb54b2ee5afc0d978c`", STEPS)
        self.assertIn("hrx-system](https://github.com/ROCm/hrx-system) v0.3.0", STEPS)
        self.assertIn("leave `venv/` where it was during the build", STEPS)

    def test_run_commands_match_the_launch_records(self):
        commands = self.run_commands()
        self.assertEqual(len(commands), 3)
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
        self.assertEqual([c.split()[2] for c in commands], ["b-new-base", "d-prefix", "c-k6-m08-best"])

    def test_safe_environment(self):
        env = re.search(r"```text\n(.*?)\n```", STEPS, re.S).group(1).split()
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
        self.assertIn("each writes `logs/run-<label>.jsonl`", STEPS)

    def test_grub_block_keeps_the_backup_and_reboot_is_separate(self):
        blocks = self.blocks()
        guarded = next(b for b in blocks if b.startswith("sudo test ! -e /etc/default/grub.voor-npu-2026-12-09"))
        self.assertLess(guarded.index("sudo test ! -e"), guarded.index("sudo cp -a"))
        self.assertLess(guarded.index("sudo cp -a"), guarded.index("sudo cmp"))
        self.assertLess(guarded.index("sudo cmp"), guarded.index("sudo sed"))
        self.assertIn("sudo systemctl reboot", blocks)  # a block of its own
        update = blocks.index("sudo update-grub && sudo grep -c 'amd_iommu=off' /boot/grub/grub.cfg")
        self.assertEqual(blocks[update + 1], "sudo systemctl reboot")
        self.assertIn("Restart only after `update-grub` succeeded", STEPS)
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
                     "after all runs, showed `1.1.2.65`.",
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
        self.assertIn("at 07:41 CET, after all runs, `cat /sys/class/accel/accel0/device/fw_version` printed `1.1.2.65`",
                      NEW_README)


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
        self.assertIn("at least 45 GB of memory available", SAFETY)
        self.assertIn("one NPU job at a time, your own text prompts only", SAFETY)
        self.assertIn("let it listen on `127.0.0.1` only", SAFETY)
        self.assertIn("Heavy work on both at the same time can hang some Strix Halo hosts", SAFETY)
        self.assertIn("Gufo's install guide warns that heavy GPU and NPU work at the same time can hang", OVERLAP)
        self.assertEqual(len([line for line in sums.splitlines() if re.match(r"[0-9a-f]{64}  kernels/", line)]), 110)


class NpuLinksAndBundleTests(unittest.TestCase):
    def test_anchors_and_readme_lines(self):
        headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", PAGE, re.M)}
        for anchor in ("qwen4-on-the-npu-december-10", "how-to-get-it-working", "npu-and-gpu-at-the-same-time",
                       "what-we-did-not-test", "safety-notes-for-c7a6d9b"):
            self.assertIn(anchor, headings)
        self.assertIn("(#how-to-get-it-working)", SECTION)
        self.assertEqual(README.count("(QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10)"), 2)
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
        listed = {line.split("  ", 1)[1] for line in (NEW / "SHA256SUMS").read_text().splitlines()}
        present = {p.relative_to(NEW).as_posix() for p in NEW.rglob("*") if p.is_file()} - {"README.md", "SHA256SUMS"}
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
        "the Ryzen AI Max+ 395. With the runtime's newer commit, all three of our tests came out above the maker's "
        "published figures. 160.0 is the speed of one small Python edit, not of chat: our four-turn chat reached 73.7 "
        "tokens per second once the model started answering. We used HawgAuto's third-party runtime and measured it "
        "on our Beelink.",
        "It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
        "once-per-second samples during these runs. On the code edit, all 70 runs across both commits and ten settings "
        "returned the same complete file.",
        "Speed: 45.2–46.3 tok/s without speculation, 73.7 tok/s in a four-turn chat with MTP and 160.0 tok/s on the "
        "code edit with stacked speculation. That is 2–5%, 3% and 16% above the maker's published figures for those "
        "tasks; the maker does not publish the prompts behind them.",
        "Older runtime: with identical settings, the older commit 0e96acd gave 39.5–39.8, 63.9 and 137.1 tok/s the "
        "same morning, against 45.2–46.3, 73.4 and 154.9 on c7a6d9b. For base decode, almost all of the gain comes "
        "from a 2-bit preselection that cut the step picking each next token from 3.65 to 0.51 ms.",
        "GPU cost: on the older runtime, in one 17-second overlap with our earlier eight-thread setup and a repetitive "
        "NPU prompt, Qwen4 on the Radeon fell from 50.6 to 43.2 tok/s (−15%) and the NPU fell from 58.9 to 37.3 tok/s "
        "(−37%). We have not repeated this on c7a6d9b.",
        "To get it working we turned IOMMU on, linked the newer NPU firmware and built the runtime at commit c7a6d9b "
        "with four new options switched off. For speed, keep the maker's 16-thread settings: on the older runtime, "
        "eight threads reached about half the base speed, and 32 threads was also slower.",
        "Base: five runs per prompt; chat: seven four-turn conversations; code edit: seven runs, each after a warm-up. "
        "Temperature 0, thinking off, up to 256 new tokens (512 for the code edit). One machine, one morning.",
        "A separate chat-only series on c7a6d9b gave 43.1 tok/s, below the maker's 44.2, so base speed depends on the "
        "prompt and the run.",
        "The GPU numbers elsewhere in this guide were measured with IOMMU off; compare these NPU numbers only with "
        "the GPU numbers from the same night.",
        "One new NPU program has no published source code, and the runtime waits for the NPU without a time limit "
        "of its own, so we ran every test under an outer time limit.",
        "Gufo's install guide warns that heavy GPU and NPU work at the same time can hang some Strix Halo hosts "
        "until power-cycled. AMD reports a BIOS fix tested on one Halo system; check your manufacturer's release "
        "notes. Our 17-second test does not establish long-run stability.",
        "Not tested: real documents over 1,000 tokens, two clients sharing the NPU, long sessions and the maker's "
        "HTTP server.",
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


if __name__ == "__main__":
    unittest.main()
