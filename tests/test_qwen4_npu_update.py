"""Tie the December 10 NPU section to its raw data in data/raw/2026-12-10/qwen4-npu."""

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
HEADING = "## Qwen4 on the NPU (December 10)\n"
SECTION = PAGE.split(HEADING, 1)[1].split("\n## ", 1)[0]
LINES = SECTION.splitlines()
STEPS = SECTION.split("### How to get it working\n", 1)[1].split("\n### ", 1)[0]
OVERLAP = SECTION.split("### NPU and GPU at the same time\n", 1)[1].split("\n### ", 1)[0]
# The maker's published figures (README of HawgAuto/HTR-xdna-server at 0e96acd, lines 34 and 46).
MAKER = {"base": 44.2, "chat": 71.4, "edit": 137.6}
MAKER_OTHER = ("89.6", "92.2", "60.4", "141.4", "171.9", "228.2")
# Last line of the complete edited file in the code-edit task.
EDIT_LAST_LINE = "    out.write_text(json.dumps(summarize(readings), indent=2))"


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


def f1(value):
    return f"{value:.1f}"


def span(values):
    return f"{min(values):.1f}–{max(values):.1f}"


def table_row(start):
    return next(line for line in LINES if line.startswith(f"| {start}")).replace("**", "")


def share(ours, maker):
    return round(100 * ours / maker)


def overlap():
    npu, gpu = rows("npu-overlap.jsonl"), rows("gpu-overlap.jsonl")
    lo, hi = min(r["start_unix"] for r in npu), max(r["end_unix"] for r in npu)
    inside = [r["decode_tps"] for r in gpu if r["start_unix"] >= lo and r["end_unix"] <= hi]
    return hi - lo, inside


def closed_code_block(text):
    return text.count("```") >= 2


def log_window(step):
    """Start and end time of one step in run-log.txt, for files whose rows carry no timestamps."""
    log = (RAW / "run-log.txt").read_text().splitlines()
    start = next(line for line in log if f" start {step} " in line)
    end = next(line for line in log if f" einde {step}:" in line)
    return tuple(datetime.fromisoformat(line.split(" ", 1)[0]).timestamp() for line in (start, end))


class NpuTableTests(unittest.TestCase):
    def test_base_row(self):
        base = medians("r3-maker-base.jsonl")
        self.assertEqual(sorted(base), ["chat", "code", "code_edit"])
        for workload in base:
            self.assertEqual(len(measured("r3-maker-base.jsonl", workload)), 3)
        row = table_row("Base:")
        self.assertIn(f"{span(base.values())} tok/s, the range of the three medians (chat {f1(base['chat'])}, "
                      f"code {f1(base['code'])}, code edit {f1(base['code_edit'])})", row)
        self.assertEqual(span(base.values()), "39.8–40.0")
        self.assertIn(f"{MAKER['base']} tok/s", row)
        self.assertEqual({share(v, MAKER["base"]) for v in base.values()}, {90})
        self.assertIn("| 90% |", row)
        self.assertLessEqual(max(r["tokens_out"] for r in rows("r3-maker-base.jsonl")), 256)
        self.assertIn("up to 256 new tokens", row)

    def test_multi_turn_row(self):
        values = measured("r3-multiturn-mtp.jsonl")
        self.assertEqual(len(values), 12)
        self.assertEqual({r["turn"] for r in rows("r3-multiturn-mtp.jsonl")}, {1, 2, 3, 4})
        self.assertEqual({r["round"] for r in counted("r3-multiturn-mtp.jsonl")}, {1, 2, 3})
        row = table_row("Multi-turn chat with MTP:")
        self.assertIn(f"{f1(median(values))} tok/s · {span(values)} · 12 turns", row)
        self.assertEqual(f1(median(values)), "67.3")
        self.assertIn(f"{MAKER['chat']} tok/s", row)
        self.assertIn(f"| {share(median(values), MAKER['chat'])}% |", row)

    def test_code_edit_row(self):
        data = rows("r3-k4t512-stacked.jsonl")
        self.assertEqual({r["mtp_k"] for r in data}, {4})
        self.assertGreater(max(r["tokens_out"] for r in data), 256)  # the 512-token cap
        values = measured("r3-k4t512-stacked.jsonl", "code_edit")
        row = table_row("Code edit with stacked speculation")
        self.assertIn(f"{f1(median(values))} tok/s · {span(values)} · 3 runs", row)
        self.assertEqual(f1(median(values)), "136.3")
        self.assertIn("`mtp_k=4`", row)
        self.assertIn(f"{MAKER['edit']} tok/s", row)
        self.assertIn(f"| {share(median(values), MAKER['edit'])}% |", row)
        prompts = {r["tokens_in"] for r in data if r["workload"] == "code_edit"}
        self.assertEqual(prompts, {298})
        self.assertIn("a 298-token prompt asked for a class rename and one extra summary field", row)
        prompt = (RAW / "scripts/bench_chat2.py").read_text()
        self.assertIn("Rename the class Reading to LogReading everywhere in this file and add a min field to the summary",
                      prompt)

    def test_code_edit_output_check(self):
        complete = counted("r3-k4t512-stacked.jsonl", "code_edit")
        self.assertEqual(len(complete), 3)
        self.assertEqual({r["tokens_out"] for r in complete}, {268})
        self.assertEqual(len({r["output_sha256"] for r in complete}), 1)
        for r in complete:
            text = r["output_text"]
            self.assertIn("class LogReading", text)
            self.assertNotIn("class Reading", text)
            self.assertIn("min(values)", text)
            self.assertIn(EDIT_LAST_LINE, text)
            self.assertTrue(closed_code_block(text))
        self.assertIn("with the 512-token cap, all three replies were the same complete file (268 tokens), with the "
                      "class renamed everywhere and `min(values)` added", SECTION)
        capped = counted("r3-maker-stacked.jsonl", "code_edit")
        values = [r["decode_tps"] for r in capped]
        for r in capped:
            last = r["output_text"].rstrip("\n").splitlines()[-1]
            self.assertEqual(r["tokens_out"], 256)
            self.assertFalse(closed_code_block(r["output_text"]))
            self.assertTrue(EDIT_LAST_LINE.startswith(last) and last != EDIT_LAST_LINE)
        self.assertIn(f"the same code edit ran at {f1(median(values))} tok/s ({span(values)}), and all three replies "
                      "stopped in the final line", SECTION)
        self.assertIn("In all three runs with a 512-token cap, the edited Python file came back complete.", SECTION)

    def test_new_code_stands_alone(self):
        data = counted("r3-k5-stacked.jsonl", "code")
        values = [r["decode_tps"] for r in data]
        self.assertEqual({r["mtp_k"] for r in rows("r3-k5-stacked.jsonl")}, {5})
        self.assertEqual({r["tokens_in"] for r in data}, {71})
        self.assertIn(f"`mtp_k=5` ran at {f1(median(values))} tok/s ({span(values)}, 3 runs)", SECTION)
        self.assertEqual(f1(median(values)), "96.2")
        unfinished = [r for r in data if r["tokens_out"] == 256 and not closed_code_block(r["output_text"])]
        self.assertEqual(len(unfinished), 2)
        self.assertIn("two of the three replies reached the 256-token cap before finishing the function", SECTION)
        maker_numbers = [str(v) for v in MAKER.values()] + list(MAKER_OTHER)
        for text in (PAGE, README):
            for line in text.splitlines():
                if "96.2" in line:
                    for number in maker_numbers:
                        self.assertNotIn(number, line)
                    self.assertFalse(line.startswith("|"), "96.2 must not sit in a comparison table")
        self.assertIn("so there is nothing to compare it with", SECTION)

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


class NpuHeadlineTests(unittest.TestCase):
    def test_three_answer_lines(self):
        base = medians("r3-maker-base.jsonl").values()
        chat = median(measured("r3-multiturn-mtp.jsonl"))
        edit = median(measured("r3-k4t512-stacked.jsonl", "code_edit"))
        shares = [share(chat, MAKER["chat"]), share(edit, MAKER["edit"])] + sorted({share(v, MAKER["base"]) for v in base})
        self.assertEqual(shares, [94, 99, 90])
        self.assertIn(f"- Speed: {f1(chat)} tok/s in a four-turn chat with MTP, {f1(edit)} tok/s on the code edit with "
                      f"stacked speculation and {span(base)} tok/s without speculation. That is {shares[0]}%, "
                      f"{shares[1]}% and {shares[2]}% of the maker's published figures for those tasks; the maker does "
                      "not publish the prompts behind them.", SECTION)
        self.assertIn(f"**Qwen4 on the Strix Halo NPU: {f1(edit)} tok/s on a Python code edit, with the Radeon idle**",
                      SECTION)
        self.assertIn("- It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
                      "once-per-second samples during these runs.", SECTION)
        self.assertIn(f"If you want the Radeon free for another job, Qwen4 can generate text on the NPU and the processor "
                      f"cores of the Ryzen AI Max+ 395. Our four-turn chat reached {f1(chat)} tokens per second once the "
                      f"model started answering; {f1(edit)} is the speed of one small Python edit, not of chat.", SECTION)

    def test_every_maker_percentage_says_the_prompts_are_unpublished(self):
        for text in (SECTION, README):
            for line in text.splitlines():
                if re.search(r"\b(90|94|99)%", line) and "maker" in line:
                    with self.subTest(line=line[:60]):
                        self.assertTrue("prompts" in line or line.startswith("|"))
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
        self.assertIn(f"- GPU cost: in one {round(window)}-second overlap with our earlier eight-thread setup and a "
                      f"repetitive NPU prompt, Qwen4 on the Radeon fell from {f1(gpu_alone)} to {f1(gpu_both)} tok/s "
                      f"(−{-gpu_change}%) and the NPU fell from {f1(npu_alone)} to {f1(npu_both)} tok/s "
                      f"(−{-npu_change}%).", SECTION)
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

    def test_radeon_idle_during_npu_only_runs(self):
        samples = []
        for line in (RAW / "gpu-busy.txt").read_text().splitlines():
            if not line.startswith("#"):
                t, busy, gtt = line.split()
                samples.append((float(t), int(busy), int(gtt)))
        windows = {}
        for name in ("r3-maker-base.jsonl", "r3-maker-mtp.jsonl", "r3-maker-stacked.jsonl",
                     "r3-k4t512-stacked.jsonl", "r3-k5-stacked.jsonl"):
            data = rows(name)
            windows[name] = (min(r["start_unix"] for r in data), max(r["end_unix"] for r in data))
        windows["r3-multiturn-mtp.jsonl"] = log_window("variant multiturn mtp")
        for name, (lo, hi) in windows.items():
            window = [s for s in samples if lo <= s[0] <= hi]
            with self.subTest(file=name):
                self.assertGreater(len(window), 30)
                self.assertEqual(max(s[1] for s in window), 0)
                self.assertEqual(len({s[2] for s in window}), 1)  # no GPU memory allocated either
        self.assertIn("During the NPU-only runs the Radeon stayed at 0% busy and its GTT memory did not change", SECTION)
        self.assertIn("That does not prove the GPU was never touched", SECTION)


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
        self.assertIn("Start with the maker's 16-thread settings on the 16-core Ryzen AI Max+ 395.", SECTION)
        for wrong in ("one setting at a time", "It needs", "Use 16"):
            self.assertNotIn(wrong, SECTION)
            self.assertNotIn(wrong, README.split("**Other RAM size")[0])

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
        self.assertIn(f"our longest NPU prompt was {longest} tokens", SECTION)
        self.assertIn("MAX_PROMPT = 1000", (RAW / "scripts/bench.py").read_text())
        for script in ("bench_chat.py", "bench_chat2.py", "bench_multiturn.py"):
            self.assertNotIn("MAX_PROMPT", (RAW / "scripts" / script).read_text())
        self.assertIn("Our first script, `bench.py`, refuses prompts over 1,000 tokens", SECTION)
        self.assertIn("two clients sharing the NPU", SECTION)
        self.assertNotIn("two requests at once", SECTION)


class SetupStepTests(unittest.TestCase):
    # Every command in "How to get it working" is copied from a tested source: the evening plan (GRUB block
    # 1a/1b, the restore commands and the post-restart checks), the firmware step of the pre-run review, or the
    # run log. The only edit is that the two echo messages of the GRUB block were translated into English.
    ALLOWED = {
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

    def test_commands_are_the_tested_ones(self):
        seen = set()
        for block in self.blocks():
            for command in block.splitlines():
                with self.subTest(command=command):
                    self.assertIn(command, self.ALLOWED)
                    seen.add(command)
        self.assertEqual(seen, self.ALLOWED)
        self.assertIn("bash meet-chat2.sh maker base mtp stacked", STEPS)
        self.assertIn("bash meet-chat2.sh maker base mtp stacked", RAW_README)
        self.assertIn("start ronde3 maker base", (RAW / "run-log.txt").read_text())
        self.assertIn("You make them at your own risk.", STEPS)
        self.assertEqual(STEPS.count("Way back"), 2)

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
                     "We did not save the post-reload version readout",
                     "we did not test whether the link still loads after a cold start",
                     "Our notes recorded `libamdf FIRMWARE status 0x00000001`."):
            with self.subTest(text=text[:40]):
                self.assertIn(text, STEPS)

    def test_benchmark_folder_matches_what_the_scripts_expect(self):
        chat2 = (RAW / "scripts/meet-chat2.sh").read_text()
        bench = (RAW / "scripts/bench_chat2.py").read_text()
        self.assertIn("$P/venv/bin/python", chat2)
        self.assertIn("H=$P/avondplan/home", chat2)
        self.assertIn("$P/logs/avond/", chat2)
        self.assertIn("root / 'runtime' / 'src'", bench)
        self.assertIn("Qwen4NpuModel(root / 'model'", bench)
        for folder in ("`runtime/`", "`model/`", "`venv/`", "`logs/avond/` and `avondplan/home/`"):
            self.assertIn(folder, STEPS)
        self.assertIn("We did not test a fresh install from these files", STEPS)

    def test_thread_settings_match_what_we_ran(self):
        env = re.search(r"```text\n(.*?)\n```", STEPS, re.S).group(1).split()
        ran = (RAW / "scripts/meet-chat2.sh").read_text()
        for setting in env:
            self.assertIn(f" {setting} ", ran)
        self.assertIn("OMP_NUM_THREADS=16", env)
        self.assertIn("OMP_PROC_BIND=close", env)
        self.assertIn("OMP_PLACES=cores", env)
        self.assertIn("These two lines are for reference, not a shell recipe", STEPS)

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
        self.assertIn("We did not save the post-reload version readout", RAW_README)


class NpuLinksAndBundleTests(unittest.TestCase):
    def test_anchors_and_readme_lines(self):
        headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", PAGE, re.M)}
        for anchor in ("qwen4-on-the-npu-december-10", "how-to-get-it-working", "npu-and-gpu-at-the-same-time",
                       "what-we-did-not-test"):
            self.assertIn(anchor, headings)
        self.assertIn("(#how-to-get-it-working)", SECTION)
        self.assertEqual(README.count("(QWEN4_STRIX_HALO.md#qwen4-on-the-npu-december-10)"), 2)
        self.assertIn("We used IOMMU, updated the NPU firmware and kept the maker's 16-thread settings for speed", README)
        self.assertNotIn("no local NPU LLM row is published yet", README)
        self.assertIn("FastFlowLM inference remains untested here.", README)
        readme_headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", README, re.M)}
        self.assertIn("step-12-choose-the-iommu-policy", readme_headings)
        self.assertIn("(README.md#step-12-choose-the-iommu-policy)", SECTION)
        raw_headings = {validator.github_slug(m) for m in re.findall(r"^#{1,6}\s+(.+?)\s*$", RAW_README, re.M)}
        self.assertIn("text-model-files", raw_headings)
        self.assertIn("firmware-switch", raw_headings)
        self.assertIn("(data/raw/2026-12-10/qwen4-npu/README.md#text-model-files)", SECTION)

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
        for line in sums:
            digest, name = line.split("  ", 1)
            with self.subTest(file=name):
                self.assertEqual(hashlib.sha256((RAW / name).read_bytes()).hexdigest(), digest)

    def test_evidence_window_ends_with_the_last_run(self):
        self.assertFalse((RAW / "end.txt").exists())
        self.assertNotIn("end.txt", RAW_README)
        log = (RAW / "run-log.txt").read_text().splitlines()
        self.assertTrue(log[-1].startswith("2026-12-10T05:19:37+01:00 einde variant k6t512 stacked"))

    def test_public_data_has_no_machine_specific_details(self):
        # Check the public data for machine-specific paths, process IDs and unredacted identifiers.
        # Only general patterns here; the patterns are split so this file does not match them itself.
        generic = {
            "home path": re.compile(r"(?<![\w.])/" + "home/"),
            "macOS home path": re.compile(r"(?<![\w.])/" + "Users/"),
            "temp path": re.compile(r"(?<![\w.])/" + "tmp/"),
            "process id field": re.compile(r'"' + r'pid"\s*:'),
            "process id value": re.compile(r"\bp" + r"id[ =:]+\d+", re.I),
            "file-system UUID": re.compile(r"UUID=[0-9a-f]{8}-"),
            "IPv4 address": re.compile(r"\b(?!127\.0\.0\.1\b|0\.0\.0\.0\b|1\.0\.0\.166\b|1\.1\.2\.65\b)"
                                       r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
        }
        generic.update(validator.DOC_SENSITIVE_PATTERNS)
        files = [p for p in RAW.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 40)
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
        "Qwen4 on the Strix Halo NPU: 136.3 tok/s on a Python code edit, with the Radeon idle",
        "If you want the Radeon free for another job, Qwen4 can generate text on the NPU and the processor cores of "
        "the Ryzen AI Max+ 395. Our four-turn chat reached 67.3 tokens per second once the model started answering; "
        "136.3 is the speed of one small Python edit, not of chat. We used HawgAuto's third-party runtime and "
        "measured it on our Beelink against the maker's own figures.",
        "It works: Qwen4 ran on the NPU and the processor cores, and the Radeon reported 0% busy in our "
        "once-per-second samples during these runs. In all three runs with a 512-token cap, the edited Python file "
        "came back complete.",
        "Speed: 67.3 tok/s in a four-turn chat with MTP, 136.3 tok/s on the code edit with stacked speculation and "
        "39.8–40.0 tok/s without speculation. That is 94%, 99% and 90% of the maker's published figures for those "
        "tasks; the maker does not publish the prompts behind them.",
        "GPU cost: in one 17-second overlap with our earlier eight-thread setup and a repetitive NPU prompt, Qwen4 on "
        "the Radeon fell from 50.6 to 43.2 tok/s (−15%) and the NPU fell from 58.9 to 37.3 tok/s (−37%).",
        "To get it working we turned IOMMU on and linked the newer NPU firmware. For speed, keep the maker's "
        "16-thread settings: our first setup, with eight threads, reached about half the base speed, and 32 threads "
        "was also slower.",
        "Each NPU median uses three runs after a warm-up; the chat uses 12 turns across three rounds. Temperature 0, "
        "thinking off, up to 256 new tokens (512 for the code edit). One machine, one night.",
        "The GPU numbers elsewhere in this guide were measured with IOMMU off; compare these NPU numbers only with "
        "the GPU numbers from the same night.",
        "Gufo's install guide warns that heavy GPU and NPU work at the same time can hang some Strix Halo hosts "
        "until power-cycled. AMD reports a BIOS fix tested on one Halo system; check your manufacturer's release "
        "notes. Our 17-second test does not establish long-run stability.",
        "Not tested: prompts over 1,000 tokens, two clients sharing the NPU, long sessions and the maker's HTTP server.",
    )
    HOME_LINE = "New · December 10: Qwen4 on the NPU, measured. 136.3 tok/s on a Python code edit, with the Radeon idle."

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
