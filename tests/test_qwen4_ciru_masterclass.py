"""Recompute the December 11 guide claims from the published source records."""
from datetime import datetime
import json
from pathlib import Path
import re
import shlex
from statistics import median
import unittest

from test_qwen4_mtp_draft_depth import PAGE, ROOT, validator

RAW = ROOT / "data/raw/2026-12-11/qwen4-ciru-masterclass"
SECTION = PAGE.split("**Measured on our Beelink (December 11).**", 1)[1].split("\n#### ", 1)[0]
PREFILL = ("ciru-dflash2", "ciru-mtp3", "llama-mtp2", "llama-ar")
DECODE = ("ciru-ar", "ciru-mtp3", "ciru-dflash2", "llama-mtp2", "llama-mtp4")
CATEGORIES = ("code", "math", "json", "prose", "refactor")
STANDS = ("S1", "S2", "S3", "S4")


def payload(path):
    return json.loads((RAW / path).read_text())


def rows(path):
    return [json.loads(line) for line in (RAW / path).read_text().splitlines()]


def measured(path, mode):
    return [r for r in rows(path) if r["phase"] == "measure" and r["mode"] == mode]


def decode_rate(row):
    return (row["tokens"] - 1) / row["post_first_s"]


def pooled(data):
    return sum(r["tokens"] - 1 for r in data) / sum(r["post_first_s"] for r in data)


def table_row(prefix):
    line = next(line for line in SECTION.splitlines() if line.startswith(f"| {prefix}"))
    return [cell.strip() for cell in line.strip("|").split("|")]


def c4_rate(row):
    return sum(r["tokens"] for r in row["requests"]) / row["wall_s"]


class SetupAndPrefillTests(unittest.TestCase):
    def test_setup_sizes_and_public_metadata(self):
        record = payload("setup.json")
        hardware = record["hardware"]
        start = datetime.fromisoformat(record["window_cet"]["start"])
        end = datetime.fromisoformat(record["window_cet"]["last_agent_run_ended"])
        window_end = record["window_cet"]["reported_end"]
        self.assertLess(end.strftime("%H:%M"), window_end)
        self.assertIn(f"same {hardware['ram_gb']} GB {hardware['system']}", SECTION)
        self.assertIn(f"on {start:%B %d, %Y} between {start:%H:%M} and {window_end} CET", SECTION)
        ciru, llama = record["masterclass"], record["llama_cpp"]
        self.assertIn(f"MASTERCLASS {ciru['release']} (revision `{ciru['revision'][:8]}`) with Loom {ciru['loom']}", SECTION)
        self.assertIn(f"build `{llama['build']}` on {llama['backend']}, ggml-org `{llama['gguf']}` with MTP draft depth 2", SECTION)
        llama_command = (RAW / "prefill/llama-mtp2/commands.txt").read_text()
        for arg in ("--ctx-size 33792", "--batch-size 2048", "--ubatch-size 2048", "--spec-draft-n-max 2"):
            self.assertIn(arg, llama_command)
        caps = {}
        for folder in ("prefill/ciru-dflash2", "prefill/ciru-mtp3", "eight-rows"):
            command = (RAW / folder / "commands.txt").read_text()
            caps[folder] = int(re.search(r"--memory_bytes=(\d+)", command)[1]) / 1e9
        maker_cap = payload("upstream/readme-settings.json")["memory_bytes"] / 1e9
        self.assertIn(f"at {caps['prefill/ciru-dflash2']:g} GB instead of the {maker_cap:g} GB", SECTION)
        self.assertIn(f"{caps['prefill/ciru-mtp3']:g} GB for one MTP run, {caps['eight-rows']:g} GB for one run", SECTION)
        self.assertEqual(payload("eight-rows/preset.json")["rows"], 8)
        files = payload("upstream/package-files.json")
        ciru_bytes, weights_bytes = (sum(row["size"] for row in files[name])
                                    for name in ("masterclass", "ggml_q4_k_m"))
        draft = files["ggml_mtp_draft"]
        draft_bytes = draft["size"]
        recipe_bytes = weights_bytes + draft_bytes
        self.assertEqual(len(files["ggml_q4_k_m"]), 3)
        self.assertEqual((ciru_bytes, weights_bytes, draft_bytes, recipe_bytes),
                         (42_880_399_477, 32_897_838_496, 2_006_806_176, 34_904_644_672))
        recipe_file = json.loads((ROOT / "data/qwen4_recipes.json").read_text())["artifacts"][draft["path"]]
        self.assertEqual((draft_bytes, draft["source"]), (recipe_file["bytes"], recipe_file["source"]))
        self.assertIn(f"--spec-draft-model ./models/{draft['path']}", llama_command)
        self.assertIn(f"The package is {ciru_bytes / 1e9:.1f} GB; our `llama.cpp` recipe uses "
                      f"{recipe_bytes / 1e9:.1f} GB of model files ({weights_bytes / 1e9:.1f} GB of "
                      f"ggml-org `Q4_K_M` weights plus the {draft_bytes / 1e9:.1f} GB MTP draft).", SECTION)
        pypi = payload("upstream/loom-release.json")
        release = min(item["upload_time_iso_8601"] for item in pypi["files"])
        self.assertIn(f"Loom {pypi['version']} was released on {datetime.fromisoformat(release):%B %d, %Y}", SECTION)
        commits = payload("upstream/commits.json")
        releases = [re.search(r"MASTERCLASS (v[\d.]+):", c["title"])[1]
                    for c in reversed(commits) if c["title"].startswith("Release ")]
        fix, = [c for c in commits if c["title"].startswith("Fix chat.loom")]
        self.assertIn(f"two releases ({' and '.join(releases)}) and a chat template fix on December 9 and 10", SECTION)
        self.assertEqual({c["date"][:10] for c in commits}, {"2026-12-09", "2026-12-10"})
        self.assertIn(f"/commit/{fix['id']}", SECTION)
        self.assertIn('"to prevent non-thinking agent loops"', SECTION)
        self.assertIn("to prevent non-thinking agent loops", fix["title"])
        self.assertIn("%default_thinking = scalar.constant true", (RAW / "upstream/template-changes.txt").read_text())
        self.assertIn("32 requests at once, thinking-on decode throughput", SECTION)

    def test_prefill_table_and_maker_comparison(self):
        labels = ("Ciru, DFlash2 preset", "Ciru, MTP-3 preset", "`llama.cpp` recipe, MTP depth 2", "`llama.cpp`, no draft")
        expected_lengths = (2049, 8192, 32768)
        header = table_row("Setup")
        self.assertEqual(header[1:4], [f"{n:,} tokens" for n in expected_lengths])
        self.assertIn("each cell is the median of three requests", SECTION)
        waits = []
        prompt_sets = []
        for engine, label in zip(PREFILL, labels):
            records = rows(f"prefill/{engine}/runs.jsonl")
            self.assertEqual({r["cached_tokens"] for r in records}, {0})
            prompt_sets.append({(r["prompt_tokens"], r["prompt_sha256"]) for r in records})
            cells = []
            for length in expected_lengths:
                segment = [r for r in records if r["prompt_tokens"] == length]
                self.assertEqual(len(segment), 3)
                tok_s = median(r["prompt_tokens"] / r["ttft_s"] for r in segment)
                cells.append(f"{tok_s:,.1f}" + (" tok/s" if engine == PREFILL[0] and length == 2049 else ""))
            waits.append(median(r["ttft_s"] for r in segment))
            self.assertEqual(table_row(label)[1:], cells + [f"{waits[-1]:.1f} s"])
        self.assertTrue(all(values == prompt_sets[0] for values in prompt_sets))
        self.assertIn(f"At 32,768 tokens Ciru started answering {waits[2] / waits[0]:.1f} times sooner", SECTION)
        largest_prompt = max(length for length, _ in prompt_sets[0])
        self.assertIn(f"fresh prompts longer than {largest_prompt:,} tokens", SECTION)

        sweep = payload("upstream/prefill.json")
        cooled, = [r for r in sweep["points"] if r["target_tokens"] == 32768]
        warm = [r["prefill_tok_s"] for run in sweep["other_passes"] for r in run["points"]
                if r["target_tokens"] == 32768]
        self.assertEqual(len(warm), 3)
        self.assertIn(f"{cooled['prefill_tok_s']:,.1f} tok/s at {cooled['prompt_tokens']:,} input tokens after "
                      f"a cooldown and a median of {median(warm):,.1f}", SECTION)
        records = [r for r in rows("eight-rows/prefill.jsonl") if r["phase"] == "measure" and r["prompt_tokens"] == 32768]
        self.assertEqual(len(records), 3)
        self.assertIn(f"we measured {median(r['prompt_tokens'] / r['ttft_s'] for r in records):,.1f}", SECTION)

    def test_prefill_clock_and_power_limit(self):
        records = [r for r in rows("eight-rows/prefill.jsonl") if r["target_tokens"] == 32768 and r["phase"] == "measure"]
        intervals = [(r["start_mono_ns"], r["start_mono_ns"] + int(r["ttft_s"] * 1e9)) for r in records]
        samples = rows("eight-rows/gpu-clock.jsonl")
        active = [r["gpu_sclk_mhz"] for r in samples if r["busy"] >= 80
                  and any(start <= r["monotonic_ns"] <= end for start, end in intervals)]
        cooled, = [r for r in payload("upstream/prefill.json")["points"] if r["target_tokens"] == 32768]
        self.assertIn(f"During our 32K prompt reading the median GPU clock was {median(active):,.0f} MHz "
                      f"with a power limit active; the maker lists {cooled['sclk_mhz']:,.0f} MHz for his full "
                      "32K request, without saying in which phase it was measured.", SECTION)
        firmware = rows("eight-rows/firmware.jsonl")
        for counter in ("throttle_residency_fppt", "throttle_residency_sppt"):
            delta = sum(b[counter] - a[counter] for a, b in zip(firmware, firmware[1:])
                        if any(start <= a["monotonic_ns"] <= b["monotonic_ns"] <= end for start, end in intervals))
            self.assertGreater(delta, 0)
        self.assertIn("with a power limit active", SECTION)


class DecodeAndConcurrencyTests(unittest.TestCase):
    def test_greedy_rates_and_narrow_refactor(self):
        table = payload("upstream/decode.json")["sealed_6prompt_greedy"]
        maker = {r["name"]: r["v60_dflash_tg_tps"] for r in table["workloads"]}
        data = [measured(f"decode/{engine}/runs.jsonl", "greedy") for engine in DECODE]
        for engine_rows in data:
            self.assertEqual(len(engine_rows), 15)
            self.assertEqual({r["tokens"] for r in engine_rows}, {256})
            self.assertEqual({r["request_settings"]["temperature"] for r in engine_rows}, {0})
            self.assertEqual({r["thinking"] for r in engine_rows}, {""})
        for category in CATEGORIES:
            rates = []
            for engine_rows in data:
                matched = [r for r in engine_rows if r["key"] == f"category-{category}"]
                self.assertEqual(len(matched), 3)
                rates.append(f"{median(map(decode_rate, matched)):.2f}")
            self.assertEqual(table_row("JSON" if category == "json" else category.title())[1:], rates + [f"{maker[category]:.2f}"])
        self.assertEqual(table_row("Pooled")[1:],
                         [f"{pooled(engine_rows):.2f}" for engine_rows in data]
                         + [f"{table['pooled_v60_dflash_tg_tps']:.2f} (six prompts)"])
        self.assertEqual(len(maker), 6)
        ratio = pooled(data[2]) / pooled(data[3])
        self.assertAlmostEqual(ratio, 2, delta=0.05)
        for category in ("code", "math", "json"):
            test = [decode_rate(r) for r in data[2] if r["key"] == f"category-{category}"]
            self.assertLess(abs(median(test) / maker[category] - 1), 0.06)
        control = measured("refactor/runs.jsonl", "greedy")
        original = [row for row in control if row["key"] == "category-refactor"]
        narrow = measured("refactor/runs.jsonl", "refactor-control")
        self.assertEqual((len(original), len(narrow)), (3, 3))
        self.assertEqual({row["prompt_sha256"] for row in original},
                         {row["prompt_sha256"] for row in data[2] if row["key"] == "category-refactor"})
        self.assertEqual(payload("decode/ciru-dflash2/preset.json")["prefill_capacity"], 4096)
        self.assertEqual(payload("refactor/preset.json")["prefill_capacity"], 16384)
        self.assertIn(f"with a larger prefill capacity, DFlash2 reached {median(map(decode_rate, original)):.2f} "
                      f"tok/s on our refactor prompt and {median(map(decode_rate, narrow)):.2f} tok/s", SECTION)

    def test_sampling_and_serial_parity(self):
        model = payload("upstream/decode.json")["additional_modes"]["stochastic_default"]
        self.assertIn("temperature=1.0, top_p=0.95, top_k=20", model["protocol"])
        sampling = [measured(f"decode/{name}/runs.jsonl", "sampling") for name in
                    ("ciru-dflash2", "ciru-ar", "llama-mtp2", "llama-mtp4")]
        for data in sampling:
            self.assertEqual(len(data), 24)
            self.assertEqual(len({r["key"] for r in data}), 8)
            self.assertEqual({tuple(r["request_settings"][k] for k in ("temperature", "top_p", "top_k", "seed"))
                              for r in data}, {(1.0, 0.95, 20, 2417)})
        a, b, c, d = (pooled(data) for data in sampling)
        self.assertIn(f"and our fixed seed 2417 over eight prompts, DFlash2 wrote {a:.2f} tok/s, Ciru without drafting {b:.2f}, and our recipe "
                      f"{c:.2f} ({d:.2f} at draft depth 4). The maker reports {model['v60_dflash_tg_tps']:.2f}", SECTION)

        def outputs(data):
            return {(r["key"], r["repeat"], r["prompt_sha256"]): r["text"] for r in data}

        self.assertEqual(outputs(sampling[0]), outputs(sampling[1]))
        self.assertIn(f"DFlash2 matched in {len(sampling[0])} of {len(sampling[0])}", SECTION)
        control = outputs(measured("decode/ciru-ar/runs.jsonl", "greedy"))
        for engine, preset in (("ciru-mtp3", "MTP-3"), ("ciru-dflash2", "DFlash2")):
            self.assertEqual(outputs(measured(f"decode/{engine}/runs.jsonl", "greedy")), control)
            self.assertIn(f"{len(control)} of {len(control)} {'runs ' if preset == 'MTP-3' else ''}for {preset}", SECTION)

    def test_four_requests_and_same_server_serial_control(self):
        compact = measured("concurrency/four-rows-compact/runs.jsonl", "c4")
        full = measured("concurrency/four-rows-1m/runs.jsonl", "c4")
        maker_setup = measured("eight-rows/concurrency.jsonl", "c4")
        for data in (compact, full, maker_setup):
            self.assertEqual([len(group["requests"]) for group in data], [4] * 3)
        group = sorted(compact, key=c4_rate)[1]
        maker = payload("upstream/decode.json")["additional_modes"]["concurrent_c4"]["aggregate_e2e_tps"]
        rates = [r["tokens"] / r["wall_s"] for r in group["requests"]]
        self.assertIn(f"{c4_rate(group):.2f} tok/s in total with four rows (the maker lists {maker:.2f}), "
                      f"or {min(rates):.0f} to {max(rates):.0f} tok/s per stream", SECTION)
        self.assertIn(f"eight-row preset we measured {median(map(c4_rate, maker_setup)):.2f}", SECTION)
        serial = {(r["key"], r["repeat"], r["prompt_sha256"]): r["text"] for r in
                  measured("concurrency/four-rows-compact/runs.jsonl", "greedy")}
        different = []
        for group in compact:
            different.extend(r["text"] != serial[r["key"], group["repeat"], r["prompt_sha256"]]
                             for r in group["requests"])
        self.assertTrue(all(different))
        self.assertIn("the DFlash2 text differed from the same prompt run alone on the same server in "
                      f"{sum(different)} of {len(different)} cases; we did not run four requests at once "
                      "without drafting.", SECTION)


class QualityAndAgentTests(unittest.TestCase):
    def test_quality_runs_scores_and_total_api_time(self):
        task_ids = {row["id"] for row in rows("quality/tasks.jsonl")}
        all_times = {}
        for stand in STANDS:
            outputs = []
            all_times[stand] = []
            for run in (1, 2):
                prefix = f"quality/{stand}/run{run}/"
                answers = rows(prefix + "quality.jsonl")
                outputs.append({r["id"]: r["text"] for r in answers})
                self.assertEqual(outputs[-1].keys(), task_ids)
                all_times[stand].append(sum(r["wall_s"] for r in answers))
                grades = payload(prefix + "answers-for-grade.grade.json")["tasks"]
                self.assertEqual({r["id"] for r in grades}, task_ids)
                self.assertEqual(sum(r["status"] == "pass" for r in grades), 27 if stand == "S3" else 25)
                math = [r for r in grades if r["kind"] == "math"]
                self.assertEqual(len(math), 8)
                if stand != "S3":
                    self.assertTrue(all(r["reason"] == "not the exact requested number" and r["status"] == "fail"
                                        for r in math))
            self.assertEqual(*outputs)
        first, second = (new / old for new, old in zip(all_times["S3"], all_times["S1"]))
        self.assertIn(f"27 of {len(task_ids)} instead of 25, taking {first:.1f} and {second:.1f} times "
                      "as long as the old default in our two repeats.", SECTION)
        self.assertIn(f"passed 25 of {len(task_ids)} with thinking off", SECTION)
        self.assertIn("Arithmetic scored 0 of 8", SECTION)

    def test_quality_commands_include_the_measurement_and_launch_settings(self):
        record = (RAW / "quality/commands.txt").read_text()
        self.assertIn("[shared measurement command and launch settings](quality/commands.txt)",
                      (RAW / "README.md").read_text())
        self.assertIn("temperature=0; seed=42; completion cap=8192", record)
        client, *launches = (shlex.split(line) for line in record.splitlines() if line.startswith("/usr/bin/python3"))
        self.assertEqual(client, ["/usr/bin/python3", "-B", "./harness/experiment.py", "q-old", "q-new"])
        self.assertEqual(len(launches), 4)
        self.assertEqual([("--overlay" in launch) for launch in launches], [False, False, True, True])
        for launch in launches:
            for flag, value in (("--context", "32768"), ("--prefill", "4096"),
                                ("--pool", "24000000000"), ("--max-tokens", "8192")):
                self.assertEqual(launch[launch.index(flag) + 1], value)

    def test_short_opencode_repairs_and_tool_calls(self):
        for stand in STANDS:
            for run in range(1, 4):
                prefix = f"opencode-short/{stand}/run{run}/"
                result = payload(prefix + "result.json")
                self.assertEqual(result["changed"], ["ledger.mjs", "report.mjs"])
                self.assertEqual(result["version"], "opencode v2.4.5")
                self.assertTrue(result["passed"])
                self.assertTrue(payload(prefix + "tool-probe.json")["tool_calls"])
                self.assertIn("# pass 4", (RAW / prefix / "verification.stdout").read_text())
        self.assertIn("OpenCode 2.4.5 completed a two-file JavaScript repair in 3 of 3 runs", SECTION)

    def test_long_opencode_steps_medians_and_compaction(self):
        fixture = RAW / "opencode-long/task"
        modules = {path.name for path in fixture.glob("*.mjs") if not path.name.endswith(".test.mjs")}
        self.assertEqual(len(modules), 8)
        self.assertEqual(len(list(fixture.glob("*.test.mjs"))), 1)
        self.assertTrue((fixture / "README.md").is_file())
        summarize = []
        steps = []
        medians = {}
        for stand in STANDS:
            times = []
            for run in range(1, 4):
                prefix = f"opencode-long/{stand}/run{run}/"
                result = payload(prefix + "result.json")
                self.assertTrue(result["passed"])
                self.assertEqual(set(result["changed"]), modules)
                self.assertEqual(result["tests"]["pass"], result["tests"]["tests"])
                self.assertEqual(result["tests"]["pass"], 9)
                self.assertIn("# pass 9", (RAW / prefix / "verification.stdout").read_text())
                times.append(result["wall_s"])
                analysis = payload(prefix + "analysis.json")
                self.assertEqual(analysis["cli_stop"], "completed")
                self.assertFalse(analysis["limit_loops"])
                self.assertFalse(analysis["same_outcome_cycles"])
                events = rows(prefix + "events.jsonl")
                steps.append(sum(r["type"] == "step_finish" for r in events))
                self.assertEqual(steps[-1], analysis["steps"])
                requests = rows(prefix + "requests.jsonl")
                summarize.extend(r for r in requests if r["purpose"] == "compaction")
                self.assertEqual({r["settings"]["temperature"] for r in requests}, {0})
            medians[stand] = median(times)
        self.assertIn(f"{min(steps)} to {max(steps)} agent steps per run", SECTION)
        self.assertIn("eight regressions in eight files, nine tests", SECTION)
        self.assertEqual(re.findall(r"\| 3 of 3 \| (\d+\.\d) s \|", SECTION), [f"{m:.1f}" for m in medians.values()])
        self.assertAlmostEqual(medians["S3"] / medians["S1"], 2, delta=0.2)
        refused = [r for r in summarize if r["http"] == 409]
        error_messages = {r["response"]["error"]["message"] for r in refused}
        self.assertEqual(error_messages, {"session already has an active or queued request"})
        self.assertIn(f"answered {len(refused)} of {len(summarize)} of those with HTTP 409, reporting that "
                      "the session already had an active or queued request.", SECTION)

    def test_long_cached_session(self):
        data = rows("long-session/turns.jsonl")
        self.assertEqual(len(data), 16)
        self.assertTrue(all(r["tool_correct"] and r["passed"] and r["observed"] == r["expected"] for r in data))
        longest = max(r["prompt_tokens"] for r in data)
        self.assertIn(f"{len(data)}-turn session that grew to {longest:,} input tokens, "
                      f"all {len(data)} short answers were correct", SECTION)
        self.assertIn(f"conversations longer than {longest:,} tokens", SECTION)
        capacity = payload("long-session/preset.json")["context_capacity"]
        self.assertIn(f"The {longest:,}-token conversation used session caching with a {capacity:,}-token context capacity.",
                      (RAW / "README.md").read_text())


class RawPrivacyTests(unittest.TestCase):
    def test_public_evidence_has_no_local_paths_ports_or_runtime_identifiers(self):
        forbidden = [
            r"/(?:home|Users|run/user|mnt)/[\w.-]+/",
            r"\b(?:localhost|127\.0\.0\.1):\d+",
            r"\b(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b",
            r"\.(?:service|timer|slice)\b(?!\()",
            r"\b(?:cgroup|inference_pids)\b",
            r'(?i)\b(?:pid|thread[_ -]?id|session[_ -]?id)\b["\s:=]+[\w-]{3,}',
            r"\b(?:ses|msg|prt)_[a-zA-Z0-9]{10,}",
            r"\b(?:--internal-guard|--port)\s+\d+",
            r"(?:stream|decode)_measure\.py\s+[^\n]*\s\d{6,}$",
        ]
        for path in RAW.rglob("*"):
            if not path.is_file():
                continue
            with self.subTest(path=path.relative_to(RAW)):
                content = re.sub(r"\b10\.(?:0|96)\.0\.0/\d+\b", "", path.read_text())
                for pattern in forbidden:
                    self.assertIsNone(re.search(pattern, content, re.M), pattern)
                for pattern in validator.DOC_SENSITIVE_PATTERNS.values():
                    self.assertIsNone(pattern.search(content), pattern)
        self.assertTrue((ROOT / re.search(r"\]\((data/raw/2026-12-11/[^)]+)\)", SECTION)[1]).is_file())


if __name__ == "__main__":
    unittest.main()
