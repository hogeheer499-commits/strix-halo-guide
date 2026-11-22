import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SETUP = (ROOT / 'setup.sh').read_text()


class SetupOutcomeTests(unittest.TestCase):
    def test_generated_smoke_helper_matches_source(self):
        embedded = SETUP.split("tee \"$SMOKE_HELPER\" > /dev/null << 'SCRIPT'\n", 1)[1].split('\nSCRIPT', 1)[0]
        self.assertEqual(embedded + '\n', (ROOT / 'scripts/ollama_smoke.sh').read_text())

    def test_serialization_and_http_response_failures(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            curl = directory / 'curl'
            curl.write_text('#!/usr/bin/env python3\nimport os,sys\nfrom pathlib import Path\nPath(os.environ["CAPTURE"]).write_text(sys.stdin.read())\nprint(os.environ["RESPONSE"])\nsys.exit(int(os.environ.get("CURL_STATUS","0")))\n')
            curl.chmod(0o755)
            response = {'done': True, 'response': 'Useful text', 'prompt_eval_count': 5,
                        'prompt_eval_duration': 100, 'eval_count': 2, 'eval_duration': 200, 'total_duration': 400}
            env = dict(os.environ, PATH=str(directory) + os.pathsep + os.environ['PATH'],
                       CAPTURE=str(directory / 'request.json'), RESPONSE=json.dumps(response), PYTHONOPTIMIZE='1')
            prompt = 'Quoted "text"\nand a backslash \\ plus $literal'
            command = ['bash', str(ROOT / 'scripts/ollama_smoke.sh'), 'model"name', prompt]
            result = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads((directory / 'request.json').read_text())
            self.assertEqual(payload['prompt'], prompt)
            self.assertEqual(payload['model'], 'model"name')
            # A thinking model can spend all 128 tokens on reasoning and return an empty response.
            self.assertIs(payload['think'], False)
            for invalid in ('not json', '{}', json.dumps(dict(response, done=False)), json.dumps(dict(response, response=''))):
                result = subprocess.run(command, env=dict(env, RESPONSE=invalid), capture_output=True)
                self.assertNotEqual(result.returncode, 0)
            result = subprocess.run(command, env=dict(env, CURL_STATUS='22'), capture_output=True)
            self.assertNotEqual(result.returncode, 0)

    def run_runtime_fixture(self, model_rows, **overrides):
        block = SETUP.split("# Phase 5: Ollama Setup", 1)[1].split("# Create benchmark script", 1)[0]
        prelude = r"""
set -euo pipefail
REBOOT_REQUIRED=0
OLLAMA_VERSION=0.40.16
log() { echo "$1"; }
warn() { :; }
info() { :; }
err() { echo "$1" >&2; }
configure_ollama() { :; }
ollama() {
    printf 'ollama %s: %s\n' "$OLLAMA_HOST" "$*" >&2
    if [ "$1" = --version ]; then
        printf 'fixture version on %s\n' "$OLLAMA_HOST"
    elif [ "$1" = list ]; then
        printf 'NAME ID SIZE MODIFIED\n%s\n' "$MODEL_ROWS"
        return "${LIST_STATUS:-0}"
    fi
}
curl() {
    printf 'curl %s: %s\n' "$OLLAMA_HOST" "$*" >&2
    case "$*" in
        */api/tags) echo '{"models":[]}' ;;
        */api/generate*) echo '{"done":true,"response":"text","prompt_eval_count":1,"prompt_eval_duration":1,"eval_count":1,"eval_duration":1}' ;;
        *) return 21 ;;
    esac
}
"""
        return subprocess.run(
            ['bash', '-c', prelude + block],
            env={**os.environ, 'MODEL_ROWS': model_rows, 'LIST_STATUS': '0', **overrides},
            capture_output=True, text=True,
        )

    def test_fallback_and_backup_are_not_the_target_tag(self):
        fallback = "qwen3X6:35b-a3b id 23GB now\nqwen3.6:35b-a3b-backup id 23GB now"
        result = self.run_runtime_fixture(fallback)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ollama 127.0.0.1:11434: pull qwen3.6:35b-a3b\n", result.stderr)
        result = self.run_runtime_fixture(fallback + "\nqwen3.6:35b-a3b id 23GB now")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("qwen3.6:35b-a3b already available", result.stdout)
        self.assertNotIn(": pull ", result.stderr)

    def test_client_override_cannot_redirect_list_pull_or_http_checks(self):
        override = 'http://different-server.invalid:6200'
        result = self.run_runtime_fixture('', OLLAMA_HOST=override)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(override, result.stderr)
        self.assertIn('fixture version on 127.0.0.1:11434', result.stdout)
        for call in ('list', 'pull qwen3.6:35b-a3b'):
            self.assertIn(f'ollama 127.0.0.1:11434: {call}\n', result.stderr)
        for endpoint in ('tags', 'generate'):
            self.assertIn(f'http://127.0.0.1:11434/api/{endpoint}', result.stderr)
        self.assertEqual(result.stderr.count('curl 127.0.0.1:11434:'), 2)

    def test_quick_start_commands_select_the_local_endpoint(self):
        local = "OLLAMA_HOST=http://127.0.0.1:11434 ollama"
        self.assertIn(f'{local} run qwen3.6:35b-a3b"', SETUP.split("# Summary", 1)[1])
        readme = (ROOT / "README.md").read_text()
        step = next(line for line in readme.splitlines() if line.startswith("6. **Chat:**"))
        self.assertIn(f"`{local} run qwen3.6:35b-a3b`", step)
        self.assertIn(f"`{local} ps`", step)
        models = (ROOT / "docs/models.md").read_text()
        rows = [line for line in models.splitlines() if line.startswith('| <a id="ram-')]
        self.assertEqual(len(rows), 5)
        for row in rows:
            with self.subTest(row=row):
                self.assertIn(f"`{local} run ", row)

    def test_model_list_error_stops_before_download(self):
        result = self.run_runtime_fixture('', LIST_STATUS='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Could not list models', result.stderr)
        self.assertNotIn(': pull ', result.stderr)
        self.assertNotIn('/api/generate', result.stderr)

    def test_grub_missing_conflicting_and_pending_rerun(self):
        block = SETUP.split('GRUB_FILE=', 1)[1].split('# Modprobe configuration', 1)[0]
        block = 'GRUB_FILE=' + block
        block = block.replace('/etc/default/grub', '${FIXTURE_DIR}/grub').replace('/proc/cmdline', '${FIXTURE_DIR}/cmdline')
        prelude = 'set -euo pipefail\nREBOOT_REQUIRED=0\nlog() { :; }; info() { :; }; warn() { :; }; err() { echo "$1" >&2; }; sudo() { "$@"; }; update-grub() { :; }\n'
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            env = dict(os.environ, FIXTURE_DIR=temporary)
            (directory / 'grub.d').mkdir()
            grub = directory / 'grub'
            grub.write_text('# keep this comment\nGRUB_TIMEOUT=5\n')
            (directory / 'cmdline').write_text('quiet splash\n')
            command = ['bash', '-c', prelude + block + '\necho "$REBOOT_REQUIRED"']
            for _ in range(2):
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), '1')
            self.assertEqual(grub.read_text().count('GRUB_CMDLINE_LINUX_DEFAULT='), 1)
            self.assertIn('GRUB_TIMEOUT=5', grub.read_text())
            grub.write_text('GRUB_CMDLINE_LINUX_DEFAULT="quiet amdgpu.gttsize=1"\n')
            result = subprocess.run(command, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('gttsize=1', grub.read_text())

    def test_grub_dropins_stop_before_any_mutation(self):
        block = 'GRUB_FILE=' + SETUP.split('GRUB_FILE=', 1)[1].split('# Modprobe configuration', 1)[0]
        block = block.replace('/etc/default/grub', '${FIXTURE_DIR}/grub').replace('/proc/cmdline', '${FIXTURE_DIR}/cmdline')
        params = 'amdgpu.gttsize=131072 ttm.pages_limit=31457280 amdgpu.cwsr_enable=0'
        prelude = '''set -euo pipefail
REBOOT_REQUIRED=0
log() { :; }; info() { :; }; warn() { :; }; err() { echo "$1" >&2; }
sudo() { printf '%s\\n' "$*" >> "$FIXTURE_DIR/mutations"; "$@"; }
update-grub() { :; }
'''
        # This is the same shell sourcing order used by grub-mkconfig. Verify
        # the actual override, rather than mocking a desired effective value.
        source_grub = '''. "$1/grub"
for fragment in "$1"/grub.d/*.cfg; do
    [ ! -e "$fragment" ] || . "$fragment"
done
printf '%s\\n' "$GRUB_CMDLINE_LINUX_DEFAULT"
'''
        for base_value in ('quiet', 'quiet ' + params):
            with self.subTest(base_value=base_value), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                grub = directory / 'grub'
                original = 'GRUB_CMDLINE_LINUX_DEFAULT="' + base_value + '"\n'
                grub.write_text(original)
                (directory / 'cmdline').write_text('quiet ' + params + '\n')
                fragments = directory / 'grub.d'
                fragments.mkdir()
                cloud = fragments / '50-cloudimg-settings.cfg'
                cloud_text = 'GRUB_CMDLINE_LINUX_DEFAULT="console=tty1 console=ttyS0"\n'
                cloud.write_text(cloud_text)
                effective = subprocess.run(['/bin/sh', '-c', source_grub, 'fixture', temporary],
                                           capture_output=True, text=True, check=True)
                self.assertEqual(effective.stdout.strip(), 'console=tty1 console=ttyS0')
                result = subprocess.run(['bash', '-c', prelude + block + '\necho CONTINUED'],
                                        env=dict(os.environ, FIXTURE_DIR=temporary),
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('GRUB drop-in needs manual review', result.stderr)
                self.assertIn('can override', result.stderr)
                self.assertNotIn('CONTINUED', result.stdout)
                self.assertFalse((directory / 'mutations').exists())
                self.assertEqual(grub.read_text(), original)
                self.assertEqual(cloud.read_text(), cloud_text)

    def test_grub_dropin_path_not_a_directory_stops_before_mutation(self):
        block = 'GRUB_FILE=' + SETUP.split('GRUB_FILE=', 1)[1].split('# Modprobe configuration', 1)[0]
        block = block.replace('/etc/default/grub', '${FIXTURE_DIR}/grub').replace('/proc/cmdline', '${FIXTURE_DIR}/cmdline')
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            original = 'GRUB_CMDLINE_LINUX_DEFAULT="quiet"\n'
            (directory / 'grub').write_text(original)
            (directory / 'grub.d').write_text('# unexpected file\n')
            prelude = 'set -euo pipefail\nerr() { echo "$1" >&2; }; sudo() { touch "$FIXTURE_DIR/mutations"; return 99; }\n'
            result = subprocess.run(['bash', '-c', prelude + block],
                                    env=dict(os.environ, FIXTURE_DIR=temporary),
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Cannot inspect GRUB drop-in directory', result.stderr)
            self.assertFalse((directory / 'mutations').exists())
            self.assertEqual((directory / 'grub').read_text(), original)

    def test_readiness_exhaustion_cannot_continue(self):
        block = SETUP.split('OLLAMA_READY=0', 1)[1].split('# Pull recommended model', 1)[0]
        command = 'set -euo pipefail\nerr() { :; }; log() { :; }; sleep() { :; }; curl() { printf "{}"; }; OLLAMA_READY=0' + block
        result = subprocess.run(['bash', '-c', command], capture_output=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
