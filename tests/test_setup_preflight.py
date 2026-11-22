"""Offline fixtures for setup.sh preflight blocks; never runs the installer."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SETUP = (ROOT / 'setup.sh').read_text()
BLOCK = SETUP.split('# BEGIN PREFLIGHT GUARDS', 1)[1].split('\n', 1)[1].split('# END PREFLIGHT GUARDS', 1)[0]
UBUNTU_2404 = 'ID=ubuntu\nVERSION_ID="24.04"\n'
EARLY_PREFLIGHT = SETUP.split('# Pre-flight checks\n', 1)[0]


class DependencyPreflightTests(unittest.TestCase):
    # Closed PATH: the host must not supply a tool missing from a fixture.
    COMMON_TOOLS = ('curl python3 id grep free awk sudo systemctl cut tr sed tee '
                    'update-grub usermod apt add-apt-repository mktemp cat cmp '
                    'mkdir install rm seq sleep uname head date').split()
    FRESH_TOOLS = 'sh zstd tar gzip dirname xargs ln useradd getent whoami'.split()

    def run_preflight(self, missing=(), existing=False, version=None):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            tools = set(self.COMMON_TOOLS + self.FRESH_TOOLS) - set(missing)
            if existing:
                tools.add('ollama')
            for tool in tools:
                path = directory / tool
                # Availability checks may inspect these files, never run them.
                path.write_text('#!/bin/bash\nprintf "UNEXPECTED_TOOL_EXECUTION\\n" >&2\nexit 88\n')
                path.chmod(0o755)
            env = dict(os.environ, PATH=temporary)
            env.pop('OLLAMA_VERSION', None)
            if version is not None:
                env['OLLAMA_VERSION'] = version
            env.pop('BASH_ENV', None)
            marker = directory / 'mutation-reached'
            command = EARLY_PREFLIGHT + '\nprintf "RUNTIME=%s\\n" "$OLLAMA_VERSION"\nprintf mutated > "$1"\necho CONTINUED\n'
            result = subprocess.run(['/bin/bash', '-c', command, 'fixture', str(marker)],
                                    env=env, capture_output=True, text=True)
            return result, marker.exists()

    def assert_stopped(self, result, mutated, tools):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(mutated, result.stdout)
        self.assertNotIn('CONTINUED', result.stdout)
        self.assertNotIn('STATUS:PASS', result.stdout)
        self.assertNotIn('UNEXPECTED_TOOL_EXECUTION', result.stderr)
        for tool in tools:
            self.assertIn(tool, result.stdout + result.stderr)

    def test_missing_common_dependencies_stop_before_mutation_on_both_paths(self):
        for existing in (False, True):
            for tool in self.COMMON_TOOLS:
                with self.subTest(existing=existing, tool=tool):
                    result, mutated = self.run_preflight(missing=(tool,), existing=existing)
                    self.assert_stopped(result, mutated, (tool,))

    def test_fresh_install_requires_extraction_and_bootstrap_tools_early(self):
        for tool in self.FRESH_TOOLS:
            with self.subTest(tool=tool):
                result, mutated = self.run_preflight(missing=(tool,))
                self.assert_stopped(result, mutated, (tool,))

    def test_reports_multiple_missing_dependencies_together(self):
        missing = ('curl', 'python3', 'zstd', 'systemctl')
        result, mutated = self.run_preflight(missing=missing)
        self.assert_stopped(result, mutated, missing)

    def test_fresh_install_with_prerequisites_continues_without_running_tools(self):
        result, mutated = self.run_preflight()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(mutated)
        self.assertIn('CONTINUED', result.stdout)
        self.assertIn('RUNTIME=0.40.16', result.stdout)
        self.assertNotIn('UNEXPECTED_TOOL_EXECUTION', result.stderr)

    def test_explicit_runtime_override_is_retained(self):
        result, mutated = self.run_preflight(version='0.40.17-rc0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(mutated)
        self.assertIn('RUNTIME=0.40.17-rc0', result.stdout)
        self.assertNotIn('UNEXPECTED_TOOL_EXECUTION', result.stderr)

    def test_existing_runtime_does_not_require_or_execute_fresh_installer_tools(self):
        result, mutated = self.run_preflight(missing=self.FRESH_TOOLS, existing=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(mutated)
        self.assertIn('CONTINUED', result.stdout)
        self.assertNotIn('UNEXPECTED_TOOL_EXECUTION', result.stderr)


class PreflightGuardTests(unittest.TestCase):
    def run_guard(self, os_release, ram_gb, allow=None):
        with tempfile.TemporaryDirectory() as temporary:
            release = Path(temporary) / 'os-release'
            release.write_text(os_release)
            block = BLOCK.replace('/etc/os-release', str(release))
            prelude = ('set -euo pipefail\n'
                       'warn() { echo "WARN $1"; }; err() { echo "ERR $1" >&2; }\n'
                       'free() { printf "              total\\nMem:  %s 1 1\\n" "$FIXTURE_RAM"; }\n')
            env = dict(os.environ, FIXTURE_RAM=str(ram_gb))
            env.pop('STRIX_HALO_ALLOW_UNQUALIFIED_OS', None)
            if allow is not None:
                env['STRIX_HALO_ALLOW_UNQUALIFIED_OS'] = allow
            return subprocess.run(['bash', '-c', prelude + block + '\necho PASSED'],
                                  env=env, capture_output=True, text=True)

    def test_recorded_ubuntu_and_128gb_class_passes(self):
        result = self.run_guard(UBUNTU_2404, 124)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('PASSED', result.stdout)
        self.assertNotIn('WARN', result.stdout)

    def test_unqualified_os_stops_without_override(self):
        for release in ('ID=ubuntu\nVERSION_ID="26.04"\n', 'ID=fedora\nVERSION_ID=43\n', ''):
            result = self.run_guard(release, 124)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('not qualified', result.stderr)

    def test_unqualified_os_override_warns(self):
        result = self.run_guard('ID=ubuntu\nVERSION_ID="26.04"\n', 124, allow='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('WARN', result.stdout)
        self.assertIn('PASSED', result.stdout)

    def test_ram_bounds(self):
        for ram in (61, 119, 137, 186):
            result = self.run_guard(UBUNTU_2404, ram)
            self.assertNotEqual(result.returncode, 0, ram)
            self.assertNotIn('PASSED', result.stdout)
        self.assertIn('192GB', self.run_guard(UBUNTU_2404, 186).stderr)
        for ram in (120, 136):
            self.assertEqual(self.run_guard(UBUNTU_2404, ram).returncode, 0, ram)

    def test_unreadable_ram_stops(self):
        result = self.run_guard(UBUNTU_2404, 'unknown')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('PASSED', result.stdout)
        self.assertIn('Could not read visible RAM', result.stderr)

    def test_override_does_not_bypass_ram_upper_bound(self):
        result = self.run_guard(UBUNTU_2404, 186, allow='1')
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
