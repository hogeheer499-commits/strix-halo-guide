"""Keep the helper and website choices tied to the published Qwen4 guide."""

import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_qwen4 as check

PAGE = (ROOT / "QWEN4_STRIX_HALO.md").read_text()
DATA = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
RECIPES = DATA["recipes"]


class RecipeDataTests(unittest.TestCase):
    def test_commands_match_guide(self):
        guide = (ROOT / "QWEN4_STRIX_HALO.md").read_bytes()
        section = guide.split(b"### Recommended Strix Halo recipes")[1].split(b"### Start a manual 2K trial")[0]
        introduction, *recipes_in_guide = re.split(rb"^\*\*[1-3]\. ", section, flags=re.M)
        self.assertNotIn(b"```bash", introduction)
        copy = json.loads((ROOT / "data/qwen4_wizard/copy.json").read_text())
        for recipe, recipe_in_guide in zip(RECIPES, recipes_in_guide, strict=True):
            with self.subTest(recipe=recipe["id"]):
                commands = [recipe["command"]]
                if "chat_command" in recipe:
                    commands.append(recipe["chat_command"])
                else:
                    request = recipe["first_request"]
                    commands.append(request["command"])
                    instructions = (f'{copy["manual_ready"]}\n\n{request["text"]}\n\n'
                                    f'```bash\n{request["command"]}\n```')
                    self.assertIn(instructions.encode(), recipe_in_guide)
                self.assertEqual([command.encode() for command in commands],
                                 re.findall(rb"```bash\n(.*?)\n```", recipe_in_guide, re.S))
        self.assertEqual([recipe["goal"] for recipe in RECIPES], list(DATA["goals"]))

    def test_measured_values_match_their_evidence_rows(self):
        for recipe, row_id in zip(RECIPES, ("B1", "X1", "X2"), strict=True):
            with self.subTest(recipe=recipe["id"]):
                row = next(line for line in PAGE.splitlines() if line.startswith(f"| **`{row_id}`"))
                peak = recipe["peak_gtt_gib"]
                self.assertEqual(peak["citation"], row_id)
                self.assertIn(f"| {peak['value']:.1f} GiB /", row)
                for key, metric in recipe["metrics"].items():
                    metric_row = (next(line for line in PAGE.splitlines() if line.startswith("| **`B2`"))
                                  if key.startswith("agent_") else row)
                    value = str(metric["value"])
                    citation = re.escape(metric["citation"])
                    self.assertRegex(metric_row.replace("**", ""), rf"(?<![\d.]){re.escape(value)}\s+{citation}\b")

    def test_file_totals_and_pins_match_guide(self):
        artifacts = DATA["artifacts"]
        for item in (*check.TEXT, check.MTP):
            record = artifacts[item.name]
            self.assertEqual((record["bytes"], record["sha256"]), (item.size, item.sha256))
        self.assertEqual(RECIPES[0]["manifest_sha256"], check.OLLAMA_REFERENCE)

        for recipe in [*RECIPES, DATA["starting_profile"]]:
            records = [artifacts[name] for name in recipe["artifacts"]]
            for record in records:
                self.assertGreater(record["bytes"], 0)
                self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")
                if recipe["backend"] == "llamacpp":
                    self.assertEqual(record["url"], f"https://huggingface.co/{check.REPO}/resolve/"
                                                     f"{check.REVISION}/{record['name']}")
            metric = recipe["download_gb"]
            sizes = DATA["file_size_gb"]
            size = sum(item["bytes"] for item in records) / sizes["bytes_per_gb"]
            digits = sizes["decimal_places"]
            self.assertEqual(f"{metric['value']:.{digits}f}", f"{size:.{digits}f}")
            citations = metric["citation"].split(" + ")
            if len(citations) == 2:
                weights, draft = citations
                self.assertIn(f"(`{weights}`)", PAGE)
                self.assertIn(f"(`{draft}`)", PAGE)
                self.assertEqual(weights, f"{sum(item['bytes'] for item in records[:-1]) / 1e9:.2f} GB")
                self.assertEqual(draft, f"{records[-1]['bytes'] / 1e9:.2f} GB")
                self.assertIn(f"**{size:.{digits}f} GB**", PAGE)
            else:
                self.assertIn(metric["citation"], PAGE)
                self.assertEqual(f"{metric['value']:.2f}", f"{sum(item['bytes'] for item in records) / 1e9:.2f}")
    def test_disk_budgets_cover_measured_peaks_and_match_the_guide(self):
        headroom = DATA["disk_headroom_bytes"]
        unit = 10 ** (9 - DATA["file_size_gb"]["decimal_places"])
        self.assertGreater(headroom, 0)
        starting = DATA["starting_profile"]
        archive = DATA["self_test_runtime"]
        daily_archive = DATA["daily_runtime"]
        for recipe in [*RECIPES, starting]:
            with self.subTest(recipe=recipe["id"]):
                disk = recipe["disk_space"]
                model_bytes = sum(DATA["artifacts"][name]["bytes"] for name in recipe["artifacts"])
                manual_extra = (daily_archive["bytes"] + daily_archive["expanded_bytes"]
                                if recipe["backend"] == "llamacpp" else 0)
                manual = disk["manual"]
                self.assertGreaterEqual(manual["peak_bytes"], model_bytes + manual_extra)
                self.assertEqual(manual["total_bytes"], -(-(manual["peak_bytes"] + headroom) // unit) * unit)
                manual_line = f'Manual command: about {manual["total_bytes"] / 1e9:.2f} GB free.'
                if recipe.get("daily_run") and manual["total_bytes"] == disk["helper"]["total_bytes"]:
                    both = f'Local setup helper or manual command: about {manual["total_bytes"] / 1e9:.2f} GB free.'
                    self.assertIn(both, PAGE)
                else:
                    self.assertIn(manual_line, PAGE)

                runtimes = []
                if recipe.get("radeon_check"):
                    runtimes.append(archive)
                if recipe.get("daily_run"):
                    runtimes.append(DATA[recipe["daily_run"]["runtime"]])
                helper = disk["helper"]
                if not runtimes:
                    self.assertIsNone(helper)
                    continue
                download = model_bytes + sum(runtime["bytes"] for runtime in runtimes)
                self.assertEqual(helper["download_bytes"], download)
                self.assertGreaterEqual(helper["peak_bytes"], download + max(r["expanded_bytes"] for r in runtimes))
                self.assertEqual(helper["total_bytes"], -(-(helper["peak_bytes"] + headroom) // unit) * unit)
                if recipe is starting or manual["total_bytes"] != helper["total_bytes"]:
                    self.assertIn(f'Local setup helper: about {helper["total_bytes"] / 1e9:.2f} GB free.', PAGE)

        standalone = archive["disk_space"]
        q4_bytes = sum(item.size for item in check.TEXT)
        self.assertGreaterEqual(standalone["peak_bytes"], q4_bytes + archive["bytes"] + archive["expanded_bytes"])
        self.assertGreaterEqual(standalone["total_bytes"], standalone["peak_bytes"] + 2 * check.GIB)
        self.assertEqual(standalone["total_bytes"] % unit, 0)
        quick_start = PAGE.split("### 1. Check the disk and the Radeon")[1].split("### 2.")[0]
        self.assertIn(f'Terminal check: about {standalone["total_bytes"] / 1e9:.2f} GB free.', quick_start)
        self.assertNotRegex(PAGE, r"temporary, verified copy|can clone the files|copy-on-write")

    def test_ram_windows_and_starting_profile_match_guide(self):
        fit = PAGE.split("## Which quant fits my RAM?")[1].split("## Run the offline Radeon check")[0]
        for ram, advice in DATA["ram"].items():
            self.assertIn(f"**{ram} GB**", fit)
            if ram == "128":
                self.assertIn("128 GB Beelink", advice["text"])
            else:
                for value in re.findall(r"(?<![A-Z_])(?:\b\d+(?:\.\d+)?)(?: GB| GiB|K|S)", advice["text"]):
                    self.assertIn(value, fit)
        self.assertEqual(DATA["measured_ram_gb"], 128)
        self.assertEqual(len(DATA["windows"]["steps"]), 3)
        windows = PAGE.split("## Windows and LM Studio")[1].split("## Settings for daily use")[0]
        for step in DATA["windows"]["steps"]:
            for token in ("8060S", "2,048", "LIMOEN-47", "64K"):
                if token in step:
                    self.assertIn(token, windows)
        baseline = re.search(r"```bash\n(.*?)\n```", PAGE.split("### Thinking and sampling")[1], re.S)[1]
        self.assertIn("2K and one slot", fit)
        self.assertIn("--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU", fit)
        self.assertEqual(DATA["starting_profile"]["command"],
                         baseline.replace("--ctx-size 4096", "--ctx-size 2048")
                         .replace("--lazy-mode auto", "--lazy-mode on -ot per_layer_token_embd=CPU"))

    def test_manual_2k_instructions_match_the_picker(self):
        profile = DATA["starting_profile"]
        section = PAGE.split("### Start a manual 2K trial\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn(f'```bash\n{profile["command"]}\n```', section)
        self.assertIn(f'```bash\n{profile["first_request"]["command"]}\n```', section)
        self.assertIn(DATA["daily_runtime"]["url"], section)
        for directory in set(profile["artifact_dirs"].values()):
            self.assertIn(f'`{directory}/`', section)

    def test_source_links_identify_guide_sections_or_pinned_files(self):
        for recipe in [*RECIPES, DATA["starting_profile"]]:
            fields = ("command_source", "runtime_source")
            for source in [recipe[key] for key in fields] + [
                item["source"] for item in [recipe["download_gb"],
                                           *recipe.get("metrics", {}).values()]
            ]:
                if source.startswith("QWEN4_STRIX_HALO.md#"):
                    slug = source.split("#", 1)[1]
                    headings = [re.sub(r"[^\w -]", "", line.lstrip("# ").lower()).replace(" ", "-")
                                for line in PAGE.splitlines() if line.startswith("#")]
                    self.assertIn(slug, headings)
                else:
                    self.assertTrue(source.startswith("https://"))


    def test_document_recipe_scopes_the_32k_claim_and_links_open_code_evidence(self):
        docs = RECIPES[1]
        context = docs["context_tokens"]
        self.assertIn(context["citation"], docs["command"])
        self.assertIn(f"{context['value']:,}", docs["result_text"])
        self.assertIn("0 of 6", docs["result_text"])
        comparison = "The tuned 32K recipe began replying in 30.7 seconds. Our baseline took 46.0 seconds."
        self.assertIn(comparison, docs["result_text"])
        self.assertIn(comparison, PAGE)
        self.assertIn("0/6", PAGE)
        self.assertIn("30.64 GiB", DATA["ram"]["32"]["text"])
        self.assertIn("full load", DATA["ram"]["32"]["text"])
        for entry in DATA["opencode"].values():
            path = Path(entry["source"])
            self.assertFalse(path.is_absolute())
            self.assertNotIn("..", path.parts)
            self.assertTrue((ROOT / path).is_file())

    def test_round_two_copy_and_evidence_links(self):
        command = "python3 scripts/qwen4_wizard.py --folder ~/qwen4-setup"
        copy = json.loads((ROOT / "data/qwen4_wizard/copy.json").read_text())
        clone = re.search(r"```bash\n(git clone --depth 1 [^\n]+ &&\n  cd strix-halo-guide)\n```", PAGE)[1]
        readme = (ROOT / "README.md").read_text()
        readme_intro = readme.split("\n| ", 1)[0].split("\n## Run Qwen4 on your Strix Halo\n", 1)[1]
        page_prerequisites = "\n\n".join(PAGE[:PAGE.index(clone)].rsplit("\n\n", 7)[-7:])
        readme_prerequisites = readme.split("\n### Qwen4 launcher prerequisites\n", 1)[1].split("\n## ", 1)[0]
        for prerequisites in (page_prerequisites, readme_prerequisites):
            for requirement in ("Git", "Python 3.10 or later", "Mesa RADV", "vulkaninfo",
                                copy["ubuntu_vulkan_install"],
                                "Open a terminal in the folder where you want to keep the guide"):
                self.assertIn(requirement, prerequisites)
        self.assertIn(
            f"```bash\n{clone}\n```\n\nFrom the guide folder, run this command and open the address it prints."
            f"\n\n```bash\n{command}\n```",
            PAGE,
        )
        self.assertIn("](#qwen4-launcher-prerequisites)", readme_intro)
        self.assertIn(f"```bash\n{clone} &&\n{command}\n```", readme_intro)
        self.assertNotIn("--folder ./qwen4-setup", PAGE)
        self.assertIn("Found: {gpu} on {os}. You chose {ram} GB of RAM.",
                      json.loads((ROOT / "data/qwen4_wizard/copy.json").read_text())["machine_ok"])
        self.assertIn("50.43 tok/s warm median", PAGE)

        self.assertIn("measured by our benchmark runner on December 6", PAGE)
        self.assertIn("warm-decode=50.43t/s", (ROOT / "data/raw/2026-12-07/qwen4-radeon-check.txt").read_text())
        self.assertIn("The check does not support that GPU yet.", PAGE)
        self.assertIn("4/4 tests in **3/3 runs**", PAGE)
        self.assertIn("22.6 s", PAGE)
        self.assertIn("data/raw/2026-12-07/qwen4-opencode.json", PAGE)

    def test_qwen4_site_links_at_the_guide_entry_points(self):
        site = "https://strixhaloguide.com/qwen4-strix-halo/"
        qwen38 = (ROOT / "QWEN38_STRIX_HALO.md").read_text().split("\n\n")
        self.assertEqual(qwen38[1],
                         f"Newer model: Qwen4-35B-A3B on Strix Halo, with tested settings and a PC picker. {site}")
        self.assertEqual(PAGE.split("\n\n")[1],
                         f"[Choose your PC and get setup steps]({site}?from=qwen4#config-builder), or "
                         f"[see the tested settings and benchmark charts]({site}?from=qwen4).")
        readme = (ROOT / "README.md").read_text()
        start = readme.split("\n## Run Qwen4 on your Strix Halo\n", 1)[1].split("\n| ", 1)[0]
        paragraphs = start.strip().split("\n\n")
        settings = paragraphs.index(
            f"**All tested settings and charts:** [Qwen4 on Strix Halo]({site}?from=readme) · [technical guide](QWEN4_STRIX_HALO.md)"
        )
        self.assertTrue(paragraphs[settings - 1].startswith("**Other RAM size or Windows?**"))
        command = next(n for n, text in enumerate(paragraphs) if text.startswith("```bash"))
        self.assertTrue(paragraphs[command + 1].startswith("**Rather do it together?** [Live Setup]("))

    def test_paid_help_links_name_live_setup_and_their_source(self):
        services = "https://strixhaloguide.com/services/"
        sources = {"README.md": ("readme", "fixes"), "QWEN4_STRIX_HALO.md": ("qwen4", "fixes"), "LOCAL_CHAT_START.md": ("fixes",),
                   "docs/troubleshooting.md": ("fixes",), "docs/amd-strix-halo-setup.md": ("fixes",)}
        for name, allowed in sources.items():
            text = (ROOT / name).read_text()
            self.assertNotIn("Setup Rescue", text)
            links = re.findall(re.escape(services) + r"[^)\s]*", text)
            self.assertTrue(links, name)
            for link in links:
                self.assertRegex(link, r"\?from=(" + "|".join(allowed) + r")#(live-setup|team)$")
        self.assertIn('<a id="setup-rescue"></a>', (ROOT / "SERVICES.md").read_text())

    def test_ollama_chat_command_matches_the_guide(self):
        chat = RECIPES[0]["chat_command"]
        self.assertEqual(chat, "ollama run qwen4-tuned")
        self.assertIn(f"```bash\n{chat}\n```", PAGE)

    def test_repair_instructions_use_a_fresh_report_name(self):
        row = next(line for line in PAGE.splitlines() if line.startswith("| **`FAIL reason=gpu-device`"))
        self.assertIn("An earlier copy of this guide had a bug in the check, fixed on December 7. "
                      "It was our bug, not your machine.", row)
        self.assertIn("Update the guide (`git pull`) and run the check again with a new report name, "
                      "for example `--json qwen4-self-test-2.json`. The check never overwrites an earlier report.", row)

    def test_final_copy_connects_manual_and_helper_steps(self):
        copy = json.loads((ROOT / "data/qwen4_wizard/copy.json").read_text())
        for key in ("manual_ready", "download_existing", "before_start", "manual_ollama"):
            self.assertIn(copy[key], PAGE)
        self.assertIn("A program already running as your user can still change a file between the check and its use.", PAGE)
        self.assertIn("Used **Start Qwen4** in the local helper? Copy the config from step 5 after the server starts, "
                      "and copy it again after every restart.", PAGE)
        self.assertIn(DATA["windows"]["steps"][0], PAGE.replace("**", ""))
        self.assertIn(copy["connect_project_setup"], PAGE.replace("`", ""))
        self.assertIn('data-copy="connect_project_setup"', (ROOT / "data/qwen4_wizard/index.html").read_text())
        chat = RECIPES[0]
        manual = PAGE.split("**1. Fastest daily chat", 1)[1].split("```bash", 1)[0]
        self.assertIn(copy["ollama_fallback"].format(version=f'`{chat["minimum_version"]}`'), manual)
        for recipe in [*RECIPES[1:], DATA["starting_profile"]]:
            self.assertNotIn("server is listening", recipe["first_request"]["text"])
            self.assertIn("second terminal", recipe["first_request"]["text"])
            self.assertIn("LIMOEN-47", recipe["first_request"]["text"])

    def test_ram_copy_for_both_systems_lives_in_shared_data(self):
        self.assertEqual(set(DATA["ram"]), {"32", "64", "96", "128", "192"})
        self.assertEqual(DATA["windows"]["smaller_model_ram"], ["32"])
        first = DATA["windows"]["steps"][0]
        self.assertIn("System → Runtime and select a Qwen4-capable Vulkan llama.cpp runtime.", first)
        self.assertTrue(first.endswith(
            "Check that it selects your Radeon: an 8060S, or an 8065S on the 192 GB Framework."))
        self.assertIn("smaller Windows chat model", DATA["windows"]["small_text"])
        self.assertEqual(DATA["linux_check_supported_ram"], ["64", "96", "128"])
        advice = DATA["ram"]["64"]
        self.assertEqual((advice["text"] + advice["code_note"]).count("swapping"), 1)
        self.assertIn("same Q4", advice["code_note"])
        self.assertIn("Share your GPU, settings and what happened", DATA["labels"]["unsupported_gpu"])

    def test_daily_archive_and_size_match_the_recipe(self):
        pin = DATA["daily_runtime"]
        self.assertNotIn("daily_run", RECIPES[0])
        for profile in RECIPES[1:]:
            self.assertEqual(profile["daily_run"]["expected_answer"], "LIMOEN-47")
            self.assertEqual(DATA[profile["daily_run"]["runtime"]]["source"], profile["runtime_source"])
            self.assertIn(f"--ctx-size {profile['context_tokens']['value']}", profile["command"])
            self.assertIn("--host 127.0.0.1 --port 8080", profile["command"])
        self.assertIn("b13023", pin["name"])
        self.assertRegex(pin["sha256"], r"^[0-9a-f]{64}$")
        for runtime in (pin, DATA["self_test_runtime"]):
            self.assertEqual(f'{runtime["download_gb"]:.2f}', f'{runtime["bytes"] / 1e9:.2f}')


    def test_self_test_uses_the_archive_documented_in_the_guide(self):
        pin = DATA["self_test_runtime"]
        self.assertIn(pin["name"], pin["url"])
        self.assertIn(check.LLAMA_BUILD.split("-")[0], pin["url"])
        self.assertIn(pin["sha256"], PAGE)


if __name__ == "__main__":
    unittest.main()
