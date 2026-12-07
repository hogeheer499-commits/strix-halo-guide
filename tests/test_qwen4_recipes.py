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
        section = PAGE.split("### Recommended Strix Halo recipes")[1].split("### Thinking and sampling")[0]
        self.assertEqual([recipe["command"] for recipe in RECIPES],
                         re.findall(r"```bash\n(.*?)\n```", section, re.S))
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
            disk = recipe["free_disk_gb"]
            if disk["value"] is not None:
                self.assertIn(disk["citation"], PAGE)
                self.assertIn(f"{disk['value']} GB", disk["citation"])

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

    def test_source_links_identify_guide_sections_or_pinned_files(self):
        for recipe in [*RECIPES, DATA["starting_profile"]]:
            fields = ("command_source", "runtime_source")
            for source in [recipe[key] for key in fields] + [
                item["source"] for item in [recipe["download_gb"], recipe["free_disk_gb"],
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
        self.assertIn(command, PAGE)
        self.assertIn(command, (ROOT / "README.md").read_text())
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

    def test_ram_copy_for_both_systems_lives_in_shared_data(self):
        self.assertEqual(set(DATA["ram"]), {"32", "64", "96", "128", "192"})
        self.assertEqual(DATA["windows"]["smaller_model_ram"], ["32"])
        self.assertIn("smaller Windows chat model", DATA["windows"]["small_text"])
        self.assertEqual(DATA["linux_check_supported_ram"], ["64", "96", "128"])
        advice = DATA["ram"]["64"]
        self.assertEqual((advice["text"] + advice["code_note"]).count("swapping"), 1)
        self.assertIn("same Q4", advice["code_note"])
        self.assertIn("Share your GPU, settings and what happened", DATA["labels"]["unsupported_gpu"])

    def test_daily_archive_and_size_match_the_recipe(self):
        profile = RECIPES[1]
        pin = DATA[profile["daily_run"]["runtime"]]
        self.assertEqual(profile["daily_run"]["expected_answer"], "LIMOEN-47")
        self.assertEqual(pin["source"], profile["runtime_source"])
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
