"""Offline checks for the local web boundary, pinned files and job cleanup."""

from contextlib import contextmanager, redirect_stdout
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
from threading import Thread
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qwen4_wizard as wizard


@contextmanager
def serving(server):
    with server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(timeout=3)


class HttpTests(unittest.TestCase):
    def setUp(self):
        machine = {"gpu": "AMD Radeon 8060S (fake)", "ram_gib": 120, "free_gb": 99, "os": "ubuntu-24.04"}
        self.wizard = wizard.Wizard(Path("."), machine)
        manager = serving(wizard.LocalServer(self.wizard))
        self.server = manager.__enter__()
        self.addCleanup(manager.__exit__, None, None, None)
        self.addCleanup(self.wizard.close)
        self.prefix = "/" + self.server.token + "/"

    def request(self, method, path, headers=None, body=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_page_and_local_assets(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, headers, body = self.request("GET", self.prefix)
        self.assertEqual(status, 200)
        self.assertIn(b"Qwen4 on Strix Halo", body)
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        for route in ("app.js", "style.css", "setup", "state"):
            self.assertEqual(self.request("GET", self.prefix + route)[0], 200)
        payload = json.loads(self.request("GET", self.prefix + "setup")[2])
        self.assertEqual(payload["data"]["opencode"], list((wizard.DATA["opencode"] or {}).keys()))

    def test_host_origin_and_token_gate_precedes_actions(self):
        safe = {"Origin": self.server.origin, "Content-Type": "application/json"}
        attempts = [
            ("/start", safe),
            ("/different-token/start", safe),
            (self.prefix + "start", {**safe, "Host": "stranger.example"}),
            (self.prefix + "start", {**safe, "Origin": "https://stranger.example"}),
            (self.prefix + "start", {**safe, "Origin": "null"}),
            (self.prefix + "start", {"Content-Type": "application/json"}),
            (self.prefix + "start", {**safe, "Sec-Fetch-Site": "cross-site"}),
        ]
        with patch.object(self.wizard, "action") as action:
            for path, headers in attempts:
                with self.subTest(path=path, header_names=list(headers)):
                    self.assertEqual(self.request("POST", path, headers, b"{}")[0], 403)
            action.assert_not_called()
        self.assertEqual(self.request("GET", self.prefix + "state", {"Host": "localhost"})[0], 403)
        self.assertEqual(self.request("GET", self.prefix + "state", {"Origin": "https://stranger.example"})[0], 403)

    def test_post_restricts_route_content_type_and_profile(self):
        headers = {"Origin": self.server.origin, "Content-Type": "application/json"}
        cases = [
            ("download", b'{"ram":"32","goal":"chat"}', 422),
            ("download", b'{"ram":"128","goal":"chat"}', 422),
            ("download", b'{"ram":"128","goal":["code"]}', 422),
            ("download", b'{"ram":"64","goal":"../code"}', 422),
            ("download", b'[]', 400),
            ("unavailable", b'{}', 404),
        ]
        with patch.object(wizard, "Job") as job:
            for action, body, expected in cases:
                self.assertEqual(self.request("POST", self.prefix + action, headers, body)[0], expected)
            job.assert_not_called()

    def test_ram_choice_preserves_measured_and_candidate_settings(self):
        self.assertEqual(wizard.plan("128", "code"), "llama-best-code")
        self.assertEqual(wizard.plan("64", "code"), "q4-start")
        self.assertEqual(wizard.plan("192", "documents"), "q4-start")
        self.assertIsNone(wizard.plan("32", "chat"))

    def test_opencode_is_only_returned_for_a_verified_matching_recipe(self):
        update = {"phase": "running", "port": 12345, "key": "fixture-key"}
        self.assertIsNone(wizard.opencode_config("q4-start", update))
        saved = {"provider": {"llama": {"options": {"baseURL": "http://127.0.0.1:8080/v1"}}}}
        entries = {"llama-best-code": {"config": saved, "source": "fixture"}}
        with patch.dict(wizard.DATA, {"opencode": entries}):
            self.assertIsNone(wizard.opencode_config("llama-long-docs", update))
            self.assertIsNone(wizard.opencode_config("llama-best-code", {"phase": "starting"}))
            result = wizard.opencode_config("llama-best-code", update)
        self.assertEqual(result["provider"]["llama"]["options"],
                         {"baseURL": "http://127.0.0.1:12345/v1", "apiKey": "fixture-key"})
        self.assertNotIn("apiKey", saved["provider"]["llama"]["options"])


class DownloadTests(unittest.TestCase):
    def test_pinned_small_file_download_resume_and_hash_rejection(self):
        good = b"small fixed download fixture\n"
        invalid = b"bad" + good[3:]
        artifact = wizard.check.Artifact("fixture.gguf", len(good), hashlib.sha256(good).hexdigest())
        recorded_ranges = []

        class FakeDownload(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                offset = self.headers.get("Range")
                recorded_ranges.append(offset)
                position = int(offset[6:-1]) if offset else 0
                body = self.server.body[position:]
                self.send_response(206 if offset else 200)
                if offset:
                    self.send_header("Content-Range", f"bytes {position}-{len(good) - 1}/{len(good)}")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with serving(ThreadingHTTPServer(("127.0.0.1", 0), FakeDownload)) as server:
            url = f"http://127.0.0.1:{server.server_port}/fixture"
            transport = build_opener(ProxyHandler({}))

            class LocalTransport:
                def open(self, request, timeout):
                    self_request = f"https://huggingface.co/{wizard.check.REPO}/resolve/{wizard.check.REVISION}/fixture.gguf"
                    if request.full_url != self_request:
                        raise AssertionError(request.full_url)
                    return transport.open(Request(url, headers=dict(request.header_items())), timeout=timeout)

            with patch.object(wizard.check, "build_opener", return_value=LocalTransport()):
                with tempfile.TemporaryDirectory() as folder:
                    folder = Path(folder)
                    server.body = good
                    (folder / "fixture.gguf.part").write_bytes(good[:9])
                    wizard.check.verify_models(folder, (artifact,), True, {})
                    self.assertEqual((folder / "fixture.gguf").read_bytes(), good)
                    self.assertFalse((folder / "fixture.gguf.part").exists())
                    wizard.check.verify_models(folder, (artifact,), False, {})

                with tempfile.TemporaryDirectory() as folder:
                    folder = Path(folder)
                    server.body = invalid
                    with self.assertRaises(wizard.check.CheckError) as caught:
                        wizard.check.verify_models(folder, (artifact,), True, {})
                    self.assertEqual(caught.exception.code, "part-hash")
                    self.assertTrue((folder / "fixture.gguf.part").exists())
                    self.assertFalse((folder / "fixture.gguf").exists())
        self.assertEqual(recorded_ranges, ["bytes=9-", None])

    def test_worker_stops_at_existing_checker_refusal(self):
        profile = wizard.PROFILES["llama-long-docs"]
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as events:
            with patch.object(wizard.check, "vulkan_preflight"), patch.object(wizard.check, "memory_gate"), \
                 patch.object(wizard.check, "verify_models", side_effect=wizard.check.CheckError("part-hash", "test")), \
                 patch.object(wizard, "serve_model") as start:
                self.assertEqual(wizard.run_worker("start", Path(folder), profile), 1)
            self.assertEqual(json.loads(events.getvalue().splitlines()[-1])["code"], "part-hash")
            start.assert_not_called()


FAKE_VULKAN = """#!/usr/bin/env python3
print('''GPU0:
  vendorID = 0x1002
  deviceType = PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU
  driverID = DRIVER_ID_MESA_RADV
  deviceName = AMD Radeon 8060S (fake)
  driverName = radv
''')
"""

FAKE_RUNTIME = r"""#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

def arg(name):
    return sys.argv[sys.argv.index(name) + 1]

if "--version" in sys.argv:
    print("build 13023, commit 7258196bf")
    raise SystemExit(0)

key = os.environ["LLAMA_API_KEY"]
assert arg("--host") == "127.0.0.1"
assert "--offline" in sys.argv
port = int(arg("--port"))
alias = arg("--alias")
ctx = int(arg("--ctx-size"))

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, value):
        assert self.headers["Authorization"] == "Bearer " + key
        raw = json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        assert self.path == "/props"
        self.send({"model_alias": alias, "total_slots": 1, "default_generation_settings": {"n_ctx": ctx}})

    def do_POST(self):
        assert self.path == "/v1/chat/completions"
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert request["model"] == alias and not request["stream"]
        self.send({"model": alias, "choices": [{"message": {"content": "LIMOEN-47"}, "finish_reason": "stop"}],
                   "usage": {"completion_tokens": 6}, "timings": {"predicted_ms": 120}})

with HTTPServer(("127.0.0.1", port), Handler) as server:
    Path("fake-runtime.json").write_text(json.dumps({"pid": os.getpid(), "port": port}))
    for role, option in (("model", "-m"), ("draft model", "--spec-draft-model")):
        print(f"loading {role} '{arg(option)}'", flush=True)
        print("llama_prepare_model_devices: using device Vulkan0 (AMD Radeon 8060S (RADV STRIX_HALO))")
        print("load_tensors: offloaded 41/41 layers to GPU")
        print("load_tensors: Vulkan0 model buffer size = 123.00 MiB")
    print("adding speculative implementation 'draft-mtp'")
    print(f"listening on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()
"""


class LifecycleTests(unittest.TestCase):
    def test_real_wizard_process_verifies_starts_and_cleans_up_fake_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            elected = root / "example folder"
            elected.mkdir()
            runtime = elected / "llama-b13023"
            runtime.mkdir()
            (runtime / "libggml-vulkan.so").touch()
            fake_runtime = runtime / "llama-server"
            fake_runtime.write_text(FAKE_RUNTIME)
            fake_runtime.chmod(0o700)
            fake_vulkan = root / "vulkaninfo"
            fake_vulkan.write_text(FAKE_VULKAN)
            fake_vulkan.chmod(0o700)
            memory = root / "meminfo"
            memory.write_text("MemTotal: 125829120 kB\nMemAvailable: 115343360 kB\n")

            shutil.copytree(ROOT / "data/qwen4_wizard", root / "data/qwen4_wizard")
            data = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
            profile = data["recipes"][1]
            for name in profile["artifacts"]:
                contents = name.encode()
                (elected / name).write_bytes(contents)
                data["artifacts"][name].update(bytes=len(contents), sha256=hashlib.sha256(contents).hexdigest())
            (root / "data/qwen4_recipes.json").write_text(json.dumps(data))
            (root / "scripts").mkdir()
            shutil.copy(ROOT / "scripts/qwen4_wizard.py", root / "scripts")
            # Supply only the host's fixture input. The checker functions in the fixture copy
            # still execute their real validation and process/API code.
            checker = (ROOT / "scripts/check_qwen4.py").read_text()
            (root / "scripts/check_qwen4.py").write_text(checker.replace('"/proc/meminfo"', repr(str(memory))))
            proc = subprocess.Popen(
                [sys.executable, "-u", str(root / "scripts/qwen4_wizard.py"), "--folder", str(elected)],
                env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}"},
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            try:
                self.assertTrue(select.select([proc.stdout], [], [], 4)[0])
                origin_and_token = proc.stdout.readline().decode().strip().split()[-1]
                parsed = urlsplit(origin_and_token)
                origin = f"http://{parsed.netloc}"

                def invoke(route, post=False):
                    body = b'{"ram":"128","goal":"documents"}' if post else None
                    client = build_opener(ProxyHandler({}))
                    with client.open(Request(origin_and_token + route, data=body,
                                             headers={"Origin": origin, "Content-Type": "application/json"}), timeout=3) as response:
                        return json.load(response)

                def until_phase(phase):
                    end = time.monotonic() + 6
                    while time.monotonic() < end:
                        state = invoke("state")
                        if state["phase"] == phase:
                            return state
                        self.assertNotEqual(state["phase"], "error", state)
                        time.sleep(0.03)
                    self.fail(f"Timed out waiting for {phase}")

                def assert_runtime_closed():
                    info = json.loads((elected / "fake-runtime.json").read_text())
                    connection = HTTPConnection("127.0.0.1", info["port"], timeout=1)
                    try:
                        with self.assertRaises(ConnectionRefusedError):
                            connection.connect()
                    finally:
                        connection.close()

                invoke("download", True)
                until_phase("verified")
                invoke("start", True)
                state = until_phase("running")
                self.assertEqual(state["tok_s"], 50)
                self.assertEqual(state["gpu"]["offloaded"], 41)
                self.assertFalse("key" in state, "The raw server key must stay out of the state")
                options = state["opencode"]["provider"]["qwen4"]["options"]
                runtime_port = json.loads((elected / "fake-runtime.json").read_text())["port"]
                self.assertEqual(options["baseURL"], f"http://127.0.0.1:{runtime_port}/v1")
                self.assertTrue(bool(options.get("apiKey")), "OpenCode requires the session key")
                self.assertEqual(
                    options["body"], data["opencode"][profile["id"]]["config"]["provider"]["qwen4"]["options"]["body"]
                )
                self.assertEqual(invoke("stop", True)["phase"], "stopped")
                assert_runtime_closed()

                invoke("start", True)
                until_phase("running")
                proc.send_signal(signal.SIGINT)
                self.assertEqual(proc.wait(timeout=5), 0)
                assert_runtime_closed()
                connection = HTTPConnection("127.0.0.1", parsed.port, timeout=1)
                try:
                    with self.assertRaises(ConnectionRefusedError):
                        connection.connect()
                finally:
                    connection.close()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
