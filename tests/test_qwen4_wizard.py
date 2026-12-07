"""Offline checks for the local web boundary, pinned files and job cleanup."""

from contextlib import contextmanager, redirect_stdout
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import io
import json
import os
from pathlib import Path
import select
import shutil
import signal
import socket
import stat
import subprocess
import tarfile
import sys
import tempfile
from threading import Thread
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qwen4_wizard as wizard


def fixture_lstat(path, original, ancestors):
    info = original(path)
    if str(path) in ancestors and info.st_uid == os.getuid() and stat.S_ISDIR(info.st_mode):
        return os.stat_result((info.st_mode & ~stat.S_IWGRP, *info[1:]))
    return info


def write_private(path, data):
    path.write_bytes(data)
    path.chmod(0o600)


@contextmanager
def temporary_work_root():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # A group-shared scratch directory may contain the isolated fixture.
        # Only simulate modes outside the fixture; its own directories stay real.
        original = Path.lstat
        ancestors = {str(path) for path in root.parents}

        def lstat(path):
            return fixture_lstat(path, original, ancestors)

        with patch.object(Path, "lstat", lstat):
            yield root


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
        for key in ("title", "loading", "load_error", "no_script"):
            self.assertIn(wizard.COPY[key].encode(), body)
        self.assertNotIn(b"{copy:", body)
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        for route in ("app.js", "style.css", "setup", "state"):
            self.assertEqual(self.request("GET", self.prefix + route)[0], 200)
        payload = json.loads(self.request("GET", self.prefix + "setup")[2])
        self.assertEqual(payload["data"]["opencode"], wizard.DATA["opencode"])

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
            ("start", b'{"ram":"128","goal":"code"}', 422),
            ("daily", b'{"ram":"64","goal":"code"}', 422),
            ("daily", b'{"ram":"128","goal":"chat"}', 422),
            ("start", b'{"ram":"192","goal":"documents"}', 422),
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

    def test_opencode_is_scoped_to_the_daily_recipe(self):
        for profile, entry in wizard.DATA["opencode"].items():
            model = wizard.PROFILES[profile]["command"].split("--alias ", 1)[1].split()[0]
            options = entry["config"]["provider"]["qwen4"]["options"]
            self.assertEqual(options["baseURL"], "http://127.0.0.1:8080/v1")
            self.assertEqual(entry["config"]["model"], f"qwen4/{model}")


class DownloadTests(unittest.TestCase):
    def test_download_gate_covers_the_displayed_budget_for_every_choice(self):
        with temporary_work_root() as root:
            for ram in wizard.DATA["ram"]:
                for goal in wizard.DATA["goals"]:
                    name = wizard.plan(ram, goal)
                    profile = wizard.PROFILES.get(name)
                    supported = ram in wizard.DATA["linux_check_supported_ram"]
                    if not supported or not profile or profile["backend"] != "llamacpp":
                        with self.subTest(ram=ram, goal=goal):
                            status, _ = wizard.Wizard(root, {"gpu": "fixture"}).action(
                                "download", {"ram": ram, "goal": goal})
                            self.assertEqual(status, 422)
                        continue
                    disk = profile["disk_space"]["helper"]
                    required = disk["total_bytes"]
                    with (
                        self.subTest(ram=ram, goal=goal),
                        patch.object(wizard.shutil, "disk_usage") as usage,
                        patch.object(wizard, "make_read_only"),
                        patch.object(wizard.check, "fetch_file") as fetch,
                    ):
                        usage.return_value = SimpleNamespace(free=required - 1)
                        with self.assertRaises(wizard.WizardError) as caught:
                            wizard.download(root, profile)
                        self.assertEqual(caught.exception.code, "disk-space")
                        fetch.assert_not_called()
                        shown_bytes = round(float(f"{required / 1e9:.2f}") * 1e9)
                        for free in (required, shown_bytes):
                            usage.return_value = SimpleNamespace(free=free)
                            wizard.download(root, profile)
                            self.assertEqual(fetch.call_count, len(list(wizard.download_files(root, profile))))
                            fetch.reset_mock()

    def test_budget_accounts_for_existing_files_and_partial_bytes(self):
        with temporary_work_root() as root:
            profile = wizard.PROFILES["llama-long-docs"]
            files = list(wizard.download_files(root, profile, create=True))
            directory, complete, *_ = files[0]
            with (directory / complete.name).open("wb") as existing:
                existing.truncate(complete.size)
            (directory / complete.name).chmod(0o600)
            directory, partial, *_ = files[1]
            write_private(directory / (partial.name + ".part"), b"partial")
            disk = profile["disk_space"]["helper"]
            required = disk["total_bytes"] - complete.size - len(b"partial")
            with (
                patch.object(wizard.shutil, "disk_usage") as usage,
                patch.object(wizard, "make_read_only"),
                patch.object(wizard.check, "fetch_file") as fetch,
            ):
                usage.return_value = SimpleNamespace(free=required - 1)
                with self.assertRaises(wizard.WizardError):
                    wizard.download(root, profile)
                fetch.assert_not_called()
                usage.return_value = SimpleNamespace(free=required)
                wizard.download(root, profile)
                self.assertEqual(fetch.call_count, len(files))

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

            with (patch.object(wizard.check, "build_opener", return_value=LocalTransport()),
                  patch.object(wizard.shutil, "disk_usage", return_value=SimpleNamespace(free=4 * wizard.check.GIB))):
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

    def test_transport_refuses_redirect_to_another_host(self):
        hits = []

        class FakeDownload(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                hits.append(self.headers["Host"])
                if self.path == "/initial":
                    self.send_response(302)
                    self.send_header("Location", "https://unexpected.example/final")
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()

        with serving(ThreadingHTTPServer(("127.0.0.1", 0), FakeDownload)) as server:
            class FixtureTLS(HTTPSHandler):
                def https_open(self, request):
                    return self.do_open(lambda *_args, **_kwargs: HTTPConnection(
                        "127.0.0.1", server.server_port, timeout=3), request)

            def transport(*handlers):
                return build_opener(*handlers, FixtureTLS())

            with patch.object(wizard, "build_opener", side_effect=transport):
                url = "https://huggingface.co/initial"
                refused = wizard.PinnedDownload(url, ["huggingface.co"])
                with self.assertRaises(wizard.check.CheckError) as caught:
                    refused.open(Request(url), timeout=3)
                self.assertEqual(caught.exception.code, "download-host")
                allowed = wizard.PinnedDownload(url, ["huggingface.co", "unexpected.example"])
                with allowed.open(Request(url), timeout=3) as response:
                    self.assertEqual(response.status, 200)
        self.assertEqual(hits, ["huggingface.co", "huggingface.co", "unexpected.example"])

    def test_private_folder_and_partial_links(self):
        with temporary_work_root() as root:
            target = root / "outside"
            target.mkdir(mode=0o700)
            link = root / "link"
            link.symlink_to(target)
            with self.assertRaisesRegex(wizard.check.CheckError, "folder"):
                wizard.safe_folder(link)
            with self.assertRaisesRegex(wizard.check.CheckError, "directories"):
                wizard.safe_folder(link / "below", create=True)
            self.assertFalse((target / "below").exists())
            open_dir = root / "shared"
            open_dir.mkdir(mode=0o755)
            open_dir.chmod(0o755)
            with self.assertRaisesRegex(wizard.check.CheckError, "0700"):
                wizard.safe_folder(open_dir)
            profile = wizard.PROFILES["q4-start"]
            model_dir = wizard.model_folder(root, profile["radeon_check"]["model_dir"], create=True)
            name = wizard.check.TEXT[0].name
            original = target / "original"
            original.write_bytes(b"fixture")
            part = model_dir / (name + ".part")
            for make_link, error in ((os.symlink, "model-file"), (os.link, "partial-link")):
                with self.subTest(error=error):
                    make_link(original, part)
                    with patch.object(wizard.check, "fetch_file") as fetch:
                        with self.assertRaises(wizard.check.CheckError) as caught:
                            wizard.download(root, profile)
                        self.assertEqual(caught.exception.code, error)
                        fetch.assert_not_called()
                    part.unlink()
            self.assertEqual(original.read_bytes(), b"fixture")

    def test_only_the_chosen_folder_can_be_created(self):
        with temporary_work_root() as root:
            missing = root / "missing"
            with self.assertRaises(wizard.WizardError) as caught:
                wizard.safe_folder(missing / "nested" / "chosen", create=True)
            self.assertEqual(caught.exception.code, "folder-parent-missing")
            self.assertEqual(str(caught.exception), wizard.COPY["errors"]["folder-parent-missing"])
            self.assertFalse(missing.exists())
            shared = root / "shared"
            shared.mkdir()
            shared.chmod(0o770)
            with self.assertRaises(wizard.WizardError) as caught:
                wizard.safe_folder(shared / "chosen", create=True)
            self.assertEqual(caught.exception.code, "folder-ancestor")
            self.assertFalse((shared / "chosen").exists())
            chosen = root / "chosen"
            self.assertEqual(wizard.safe_folder(chosen, create=True), chosen)
            self.assertEqual(stat.S_IMODE(chosen.stat().st_mode), 0o700)

    def test_rejected_runtime_never_reaches_version_probe(self):
        profile = wizard.PROFILES["q4-start"]
        for invalid in ("pin", "symlink", "absolute", "parent", "escape"):
            with self.subTest(invalid=invalid), temporary_work_root() as folder:
                model = wizard.model_folder(folder, profile["radeon_check"]["model_dir"], create=True)
                for artifact in wizard.check.TEXT:
                    write_private(model / artifact.name, b"fixture")
                pin = dict(wizard.DATA["self_test_runtime"])
                archive = folder / pin["name"]
                references = {
                    "absolute": ("/tmp/outside-fixture", b"x", False),
                    "parent": ("llama-b12992/../outside-fixture", b"x", False),
                    "escape": ("llama-b12992/libbad.so", "../outside-fixture", True),
                }
                bad = folder / "elsewhere" if invalid == "symlink" else archive
                write_runtime(bad, references.get(invalid))
                if invalid == "symlink":
                    archive.symlink_to(bad)
                pin.update(bytes=bad.stat().st_size, sha256=hashlib.sha256(bad.read_bytes()).hexdigest())
                if invalid == "pin":
                    pin["sha256"] = "0" * 64
                staging = folder / "staging"
                staging.mkdir()
                with patch.dict(wizard.DATA, self_test_runtime=pin), patch.object(wizard.check, "run_probe") as probe:
                    with self.assertRaises(wizard.check.CheckError):
                        wizard.self_test(folder, profile, staging)
                    probe.assert_not_called()

    def test_verified_download_stays_in_place_and_rejects_external_hardlinks(self):
        data = b"good"
        artifact = wizard.check.Artifact("fixture.gguf", len(data), hashlib.sha256(data).hexdigest())
        profile = wizard.PROFILES["q4-start"]
        with temporary_work_root() as root:
            folder = wizard.safe_folder(root / "setup", create=True)
            target = folder / artifact.name
            partial = target.with_name(target.name + ".part")
            write_private(partial, data)
            inode = partial.stat().st_ino
            entry = (folder, artifact, "https://huggingface.co/fixture", "gguf")
            with (patch.object(wizard, "download_files", return_value=[entry]),
                  patch.object(wizard, "require_download_space")):
                wizard.download(folder, profile)
                self.assertEqual(list(folder.iterdir()), [target])
                self.assertEqual(target.stat().st_ino, inode)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o400)

                external = root / "external.gguf"
                external.write_bytes(data)
                external.chmod(0o640)
                target.unlink()
                os.link(external, target)
                with self.assertRaises(wizard.WizardError) as caught:
                    wizard.download(folder, profile)
                self.assertEqual((caught.exception.code, caught.exception.filename), ("model-file", target.name))
                self.assertTrue(os.path.samefile(external, target))
                self.assertEqual(stat.S_IMODE(external.stat().st_mode), 0o640)

    def test_rejects_unsafe_model_and_archive_before_hashing(self):
        data = b"good"
        profile = wizard.PROFILES["llama-long-docs"]
        for kind, name in (("gguf", "fixture.gguf"), ("daily_runtime", "fixture.tar.gz")):
            for unsafe in ("foreign owner", "group writable", "other writable", "nonregular", "hard link"):
                with self.subTest(kind=kind, unsafe=unsafe), temporary_work_root() as root:
                    directory = root if kind == "daily_runtime" else wizard.model_folder(root, "gguf", create=True)
                    target = directory / name
                    artifact = wizard.check.Artifact(name, len(data), hashlib.sha256(data).hexdigest())
                    if unsafe == "nonregular":
                        target.mkdir()
                    else:
                        write_private(target, data)
                    if unsafe in {"group writable", "other writable"}:
                        target.chmod(0o620 if unsafe == "group writable" else 0o602)
                    if unsafe == "hard link":
                        os.link(target, root / "outside")
                    lstat = Path.lstat

                    def metadata(path):
                        info = lstat(path)
                        if path == target and unsafe == "foreign owner":
                            return os.stat_result((*info[:4], os.getuid() + 1, *info[5:]))
                        return info

                    with (patch.object(Path, "lstat", metadata),
                          patch.object(wizard, "download_files", return_value=[(directory, artifact, "", kind)]),
                          patch.object(wizard.check, "verify_file") as verify,
                          patch.object(wizard.check, "fetch_file") as fetch):
                        for operation in (lambda: wizard.download(root, profile),
                                          lambda: wizard.verify_artifact(target, artifact)):
                            with self.assertRaises(wizard.WizardError) as caught:
                                operation()
                            self.assertEqual((caught.exception.code, caught.exception.filename), ("model-file", name))
                            self.assertIn("regular copy", str(caught.exception))
                        fetch.assert_not_called()
                        verify.assert_not_called()

    def test_public_model_subfolder_tells_reader_how_to_make_it_private(self):
        profile = wizard.PROFILES["q4-start"]
        with temporary_work_root() as root:
            name = profile["radeon_check"]["model_dir"]
            folder = root / name
            folder.mkdir()
            folder.chmod(0o755)
            with self.assertRaises(wizard.WizardError) as caught:
                wizard.download(root, profile)
            self.assertEqual((caught.exception.code, caught.exception.filename), ("model-folder-mode", name))
            self.assertIn(f"chmod 700 -- {name}", str(caught.exception))
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o755)
            folder.chmod(0o700)
            self.assertEqual(wizard.model_folder(root, name), folder)

    def test_missing_vulkaninfo_has_its_own_machine_error(self):
        with temporary_work_root() as root, patch.dict(os.environ, PATH=str(root)):
            machine = wizard.machine_info(root)
        self.assertIsNone(machine["gpu"])
        self.assertEqual(machine["error"], "vulkaninfo-missing")

    def test_interrupted_publication_checks_the_final_file_after_removing_the_internal_alias(self):
        profile = wizard.PROFILES["q4-start"]
        with temporary_work_root() as root:
            target = root / "fixture.gguf"
            part = target.with_suffix(".gguf.part")
            write_private(target, b"fixed")
            os.link(target, part)
            artifact = wizard.check.Artifact(target.name, 5, hashlib.sha256(b"fixed").hexdigest())
            entry = (root, artifact, "https://huggingface.co/fixture", "gguf")
            with (patch.object(wizard, "download_files", return_value=[entry]),
                  patch.object(wizard, "require_download_space")):
                wizard.download(root, profile)
                self.assertFalse(part.exists())
                self.assertEqual(target.read_bytes(), b"fixed")
                self.assertEqual(target.stat().st_nlink, 1)

                target.chmod(0o600)
                write_private(target, b"wrong")
                os.link(target, part)
                with self.assertRaises(wizard.check.CheckError) as caught:
                    wizard.download(root, profile)
                self.assertEqual(caught.exception.code, "part-hash")
                self.assertFalse(part.exists())
                self.assertEqual(target.stat().st_nlink, 1)

                os.link(target, part)
                external = root / "external"
                os.link(target, external)
                with self.assertRaises(wizard.WizardError) as caught:
                    wizard.download(root, profile)
                self.assertEqual(caught.exception.code, "partial-link")
                self.assertEqual(external.stat().st_nlink, 3)

    def test_download_checks_partial_inode_before_writing_after_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            outside = folder / "outside"
            outside.write_bytes(b"existing")
            artifact = wizard.check.Artifact("fixture.gguf", 4, hashlib.sha256(b"good").hexdigest())

            class FakeResponse(io.BytesIO):
                status = 200

            class SwapAfterPreflight:
                def open(self, request, timeout):
                    os.link(outside, folder / "fixture.gguf.part")
                    return FakeResponse(b"good")

            with self.assertRaises(wizard.check.CheckError) as caught:
                wizard.check.fetch_file(folder, artifact, SwapAfterPreflight(), private_partial=True)
            self.assertEqual(caught.exception.code, "partial-link")
            self.assertEqual(outside.read_bytes(), b"existing")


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
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

def arg(name):
    return sys.argv[sys.argv.index(name) + 1]

if "--version" in sys.argv:
    print("build 13023, commit 7258196bf" if "b13023" in sys.argv[0] else "build 12992, commit a274a3948")
    raise SystemExit(0)

key = os.environ["LLAMA_API_KEY"]
assert arg("--host") == "127.0.0.1"
assert "--offline" in sys.argv
port = int(arg("--port"))
alias = arg("--alias")
ctx = int(arg("--ctx-size"))
work = Path.cwd().parent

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
        assert request["model"] == alias and request["stream"]
        if alias in {"qwen4-tuned", "qwen4-q8-code"}:
            assert request["chat_template_kwargs"] == {"enable_thinking": False}
        while (work / "hold").exists():
            time.sleep(0.10)
        prompt = request["messages"][0]["content"]
        if "Fictional delivery note" in prompt:
            answer = '{"date": "2031-07-14", "crates": 27, "carrier": null}'
            tokens = 24
        elif "LIMOEN-47" in prompt:
            answer = "LIMOEN-47"
            tokens = 6
        else:
            answer = "A repeated sample."
            tokens = 100
        event = {"model": alias, "choices": [{"delta": {"content": answer}, "finish_reason": "stop"}],
                 "usage": {"prompt_tokens": 533, "completion_tokens": tokens},
                 "timings": {"predicted_ms": 2000}}
        output = ("data: " + json.dumps(event) + "\n\ndata: [DONE]\n\n").encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(output)))
        self.end_headers()
        self.wfile.write(output)

def gpu_log():
    print("llama_prepare_model_devices: using device Vulkan0 (AMD Radeon 8060S (RADV STRIX_HALO))")
    print("load_tensors: offloaded 41/41 layers to GPU")
    print("load_tensors: Vulkan0 model buffer size = 123.00 MiB")

with HTTPServer(("127.0.0.1", port), Handler) as server:
    for variable in ("HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "MESA_SHADER_CACHE_DIR", "TMPDIR"):
        (Path(os.environ[variable]) / ("cache-fixture-" + variable)).touch()
    workspace = {"pid": os.getpid(), "worker": os.getppid(), "port": port, "stage": str(Path.cwd()),
                 "log_location": os.readlink("/proc/self/fd/1")}
    assert "SSLKEYLOGFILE" not in os.environ
    marker = work / "fake-runtime.json"
    temporary_marker = marker.with_suffix(".tmp")
    temporary_marker.write_text(json.dumps(workspace))
    temporary_marker.replace(marker)
    target = Path(arg("-m"))
    assert target.is_file() and target.parent.parent == work
    assert not list(Path.cwd().glob("*.gguf"))
    print(f"loading model '{arg('-m')}'")
    gpu_log()
    if "b13023" in sys.argv[0]:
        assert ctx == {"qwen4-tuned": 33792, "qwen4-q8-code": 16384}[alias]
        assert arg("--reasoning") == {"qwen4-tuned": "off", "qwen4-q8-code": "on"}[alias]
        assert arg("--spec-draft-n-max") == "2"
        print(f"loading draft model '{arg('--spec-draft-model')}'")
        draft = Path(arg("--spec-draft-model"))
        assert draft.is_file() and draft.parent.parent == work
        assert (draft.parent != target.parent) == (alias == "qwen4-q8-code")
        gpu_log()
        print("adding speculative implementation 'draft-mtp'")
    print(f"listening on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()
"""


def write_runtime(path, extra=None):
    dirname = path.name.split("-bin-", 1)[0] if "-bin-" in path.name else "llama-b12992"
    files = [
        (f"{dirname}/llama-server", FAKE_RUNTIME.encode(), False),
        (f"{dirname}/libggml-vulkan.so", b"fixture Vulkan library", False),
        (f"{dirname}/libggml-vulkan.so.1", "libggml-vulkan.so", True),
    ]
    if extra:
        files.append(extra)
    with tarfile.open(path, "w:gz") as archive:
        for name, value, symlink in files:
            entry = tarfile.TarInfo(name)
            if symlink:
                entry.type = tarfile.SYMTYPE
                entry.linkname = value
                archive.addfile(entry)
            else:
                entry.size = len(value)
                entry.mode = 0o700 if name.endswith("/llama-server") else 0o600
                archive.addfile(entry, io.BytesIO(value))
    path.chmod(0o600)


class LifecycleTests(unittest.TestCase):
    def test_real_wizard_process_verifies_starts_and_cleans_up_fake_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            elected = root / "example folder"
            elected.mkdir(mode=0o700)
            fake_vulkan = root / "vulkaninfo"
            fake_vulkan.write_text(FAKE_VULKAN)
            fake_vulkan.chmod(0o700)
            runtime_mark = elected / "fake-runtime.json"
            hold = elected / "hold"
            outside_cache = root / "outside-cache"
            outside_cache.mkdir()

            shutil.copytree(ROOT / "data/qwen4_wizard", root / "data/qwen4_wizard")
            data = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
            for profile in data["recipes"][1:]:
                for name in profile["artifacts"]:
                    directory = elected / profile["artifact_dirs"][name]
                    directory.mkdir(mode=0o700, exist_ok=True)
                    contents = name.encode()
                    write_private(directory / name, contents)
                    data["artifacts"][name].update(bytes=len(contents), sha256=hashlib.sha256(contents).hexdigest())
            for key in ("self_test_runtime", "daily_runtime"):
                pin = data[key]
                archive = elected / pin["name"]
                write_runtime(archive)
                pin.update(bytes=archive.stat().st_size, sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
            (root / "data/qwen4_recipes.json").write_text(json.dumps(data))
            (root / "scripts").mkdir()
            self.assertEqual(wizard.DAILY_PORT, 8080)
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                daily_port = listener.getsockname()[1]
                launcher = (ROOT / "scripts/qwen4_wizard.py").read_text()
                (root / "scripts/qwen4_wizard.py").write_text(
                    launcher.replace("DAILY_PORT = 8080", f"DAILY_PORT = {daily_port}", 1))
            names = [item.name for item in (*wizard.check.TEXT, wizard.check.MTP)]
            fixture = {name: data["artifacts"][name] for name in names}
            source = (ROOT / "scripts/check_qwen4.py").read_text()
            (root / "scripts/check_qwen4.py").write_text(source + (
                "\nmeminfo = lambda: {'MemTotal': 120 * GIB, 'MemAvailable': 110 * GIB}\n"
                "shutil.disk_usage = lambda _path: shutil._ntuple_diskusage(200 * GIB, 70 * GIB, 130 * GIB)\n"
                f"pins = {fixture!r}\n"
                "TEXT = tuple(Artifact(a.name, pins[a.name]['bytes'], pins[a.name]['sha256']) for a in TEXT)\n"
                "MTP = Artifact(MTP.name, pins[MTP.name]['bytes'], pins[MTP.name]['sha256'])\n"
                f"\n{inspect.getsource(fixture_lstat)}\n"
                f"ancestors = {set(map(str, root.parents))!r}\n"
                "original_lstat = Path.lstat\n"
                "Path.lstat = lambda path: fixture_lstat(path, original_lstat, ancestors)\n"
            ))
            env = {**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                   "SSLKEYLOGFILE": str(outside_cache / "tls.log")}
            for name in ("HOME", "TMPDIR", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "MESA_SHADER_CACHE_DIR"):
                env[name] = str(outside_cache)
            for name in ("PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"):
                env.pop(name, None)
            def outside_files():
                return {path for path in root.rglob("*") if not path.is_relative_to(elected)}

            outside_before = outside_files()
            probe = subprocess.run(
                [sys.executable, str(root / "scripts/qwen4_wizard.py"), "--help"],
                env=env, capture_output=True, timeout=5,
            )
            self.assertEqual(probe.returncode, 0)
            self.assertEqual(outside_files(), outside_before)
            proc = subprocess.Popen(
                [sys.executable, "-u", str(root / "scripts/qwen4_wizard.py"), "--folder", str(elected)],
                env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            try:
                self.assertTrue(select.select([proc.stdout], [], [], 4)[0])
                origin_and_token = proc.stdout.readline().decode().strip().split()[-1]
                parsed = urlsplit(origin_and_token)
                origin = f"http://{parsed.netloc}"

                def invoke(route, post=False, goal="documents", conflict=False):
                    body = json.dumps({"ram": "128", "goal": goal}).encode() if post else None
                    client = build_opener(ProxyHandler({}))
                    request = Request(origin_and_token + route, data=body,
                                      headers={"Origin": origin, "Content-Type": "application/json"})
                    if conflict:
                        with self.assertRaises(HTTPError) as caught:
                            client.open(request, timeout=5)
                        with caught.exception as response:
                            self.assertEqual(response.code, 409)
                            return json.load(response)
                    with client.open(request, timeout=5) as response:
                        return json.load(response)

                def until_phase(phase):
                    end = time.monotonic() + 8
                    while time.monotonic() < end:
                        state = invoke("state")
                        if state["phase"] == phase and state["busy"] == (phase == "running"):
                            return state
                        if phase != "error":
                            self.assertNotEqual(state["phase"], "error", state)
                        time.sleep(0.03)
                    self.fail(f"Timed out waiting for {phase}")

                def assert_runtime_closed():
                    info = json.loads(runtime_mark.read_text())
                    self.assertFalse(Path(f"/proc/{info['pid']}").exists())
                    self.assertFalse(Path(f"/proc/{info['worker']}").exists())
                    self.assertFalse(Path(info["stage"]).exists())
                    self.assertTrue(Path(info["stage"]).is_relative_to(elected), info)
                    self.assertTrue(info["log_location"].startswith(info["stage"] + "/"), info)
                    with self.assertRaises(ConnectionRefusedError):
                        HTTPConnection("127.0.0.1", info["port"], timeout=1).connect()

                def wait_for_runtime():
                    end = time.monotonic() + 8
                    while not runtime_mark.exists() and time.monotonic() < end:
                        time.sleep(0.02)
                    self.assertTrue(runtime_mark.exists())

                archive = elected / data["daily_runtime"]["name"]
                model = elected / "qwen4-35b-a3b-gguf" / wizard.check.TEXT[0].name
                check_archive = elected / data["self_test_runtime"]["name"]
                part = archive.with_name(archive.name + ".part")
                good_archive = archive.read_bytes()
                archive.unlink()
                self.assertEqual(invoke("state")["ready_actions"]["llama-long-docs"], ["start"])
                self.assertEqual(invoke("start", True)["action"], "start")
                checked = until_phase("passed")
                for verified in (model, check_archive):
                    self.assertEqual(stat.S_IMODE(verified.stat().st_mode), 0o400)
                self.assertEqual(checked["ready_actions"]["llama-long-docs"], ["start"])
                self.assertNotIn("llama-long-docs", checked["verified_profiles"])
                assert_runtime_closed()
                runtime_mark.unlink()
                write_private(part, bytes(len(good_archive) + 1))
                invoke("download", True)
                error = until_phase("error")
                self.assertEqual((error["code"], error["file"]), ("part-size", part.name))
                self.assertFalse(archive.exists())
                part.write_bytes(bytes(len(good_archive)))
                invoke("download", True)
                self.assertEqual(until_phase("error")["file"], part.name)
                self.assertTrue(part.exists())
                self.assertFalse(archive.exists())
                part.unlink()
                write_private(archive, good_archive)
                self.assertEqual(invoke("state")["ready_actions"]["llama-long-docs"], ["start", "daily"])

                self.assertEqual(invoke("download", True)["action"], "download")
                until_phase("verified")
                self.assertIn("llama-long-docs", invoke("state")["verified_profiles"])
                self.assertEqual(stat.S_IMODE(model.stat().st_mode), 0o400)
                original = model.read_bytes()
                model.chmod(0o600)
                model.write_bytes(bytes(len(original)))
                self.assertNotIn("llama-long-docs", invoke("state")["verified_profiles"])
                for action in ("start", "daily"):
                    with self.subTest(corrupt=action):
                        invoke(action, True)
                        rejected = until_phase("error")
                        self.assertEqual((rejected["code"], rejected["file"]), ("part-hash", model.name))
                        self.assertFalse(runtime_mark.exists())
                model.write_bytes(original)
                invoke("download", True)
                until_phase("verified")
                invoke("start", True)
                state = until_phase("passed")
                self.assertIn("llama-long-docs", state["verified_profiles"])
                self.assertEqual(state["tok_s"], 50)
                self.assertEqual(state["gpu"]["offloaded"], 41)
                reports = [json.loads(path.read_text()) for path in elected.glob("qwen4-self-test-*.json")]
                self.assertEqual(sum(report["status"] == "PASS" for report in reports), 2)
                proof = next(report for report in reports if report["status"] == "PASS")
                self.assertTrue(proof["checks"]["known_answer"]["ok"])
                self.assertTrue(proof["checks"]["extraction"]["ok"])
                self.assertEqual(proof["warm"]["samples"], 3)
                assert_runtime_closed()

                runtime_mark.unlink()
                with socket.socket() as occupied:
                    occupied.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    occupied.bind(("127.0.0.1", daily_port))
                    occupied.listen()
                    invoke("daily", True)
                    self.assertEqual(until_phase("error")["code"], "daily-port")
                    self.assertFalse(runtime_mark.exists())

                for goal, alias in (("documents", "qwen4-tuned"), ("code", "qwen4-q8-code")):
                    with self.subTest(goal=goal):
                        profile = next(recipe for recipe in data["recipes"] if recipe["goal"] == goal)
                        targets = [elected / profile["artifact_dirs"][name] / name for name in profile["artifacts"]]
                        for target in [archive, *targets]:
                            target.chmod(0o600)
                        invoke("daily", True, goal=goal)
                        daily = until_phase("running")
                        for target in [archive, *targets]:
                            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o400)
                        self.assertEqual(daily["action"], "daily")
                        self.assertEqual(daily["answer"], "LIMOEN-47")
                        self.assertEqual(daily["gpu"]["mtp_draft"]["offloaded"], 41)
                        self.assertEqual(daily["port"], daily_port)
                        self.assertEqual(daily["url"], f"http://127.0.0.1:{daily_port}")
                        key_file = Path(daily["api_key_file"])
                        self.assertTrue(key_file.is_relative_to(elected))
                        self.assertEqual(stat.S_IMODE(key_file.stat().st_mode), 0o600)
                        self.assertNotIn(key_file.read_text(), json.dumps(daily))
                        reply = wizard.check.chat(("127.0.0.1", daily_port), "llamacpp", "Another request",
                                                  128, key_file.read_text(), llama_alias=alias,
                                                  chat_template_kwargs={"enable_thinking": False})
                        self.assertEqual(reply.text, "A repeated sample.")
                        duplicate = invoke("daily", True, goal=goal, conflict=True)
                        self.assertEqual((duplicate["phase"], duplicate["notice"]), ("running", "daily-busy"))
                        self.assertEqual(invoke("stop", True)["phase"], "stopped")
                        self.assertIn(daily["profile"], invoke("state")["verified_profiles"])
                        assert_runtime_closed()
                        self.assertFalse(key_file.exists())
                        runtime_mark.unlink()

                hold.touch()
                invoke("start", True)
                wait_for_runtime()
                self.assertEqual(invoke("stop", True)["phase"], "stopped")
                assert_runtime_closed()

                hold.unlink()
                runtime_mark.unlink()
                invoke("daily", True)
                until_phase("running")
                info = json.loads(runtime_mark.read_text())
                os.kill(info["worker"], signal.SIGSTOP)
                proc.send_signal(signal.SIGINT)
                self.assertEqual(proc.wait(timeout=8), 0)
                assert_runtime_closed()
                self.assertFalse(list(elected.glob(".qwen4-job-*")))
                self.assertEqual(outside_files(), outside_before)
                self.assertFalse(list(outside_cache.iterdir()))
                with self.assertRaises(ConnectionRefusedError):
                    HTTPConnection("127.0.0.1", parsed.port, timeout=1).connect()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                _, terminal = proc.communicate(timeout=8)
            self.assertIn(f"File: {part.name}\n", terminal.decode())
            self.assertEqual(terminal.decode().count(f"File: {part.name}\n"), 2)


MANUAL_FIXTURE = r"""#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

program = Path(sys.argv[0]).name
args = sys.argv[1:]
ready = Path("ready-model")
weights = Path("ollama-weights")
if program == "llama-server":
    model = Path(args[args.index("-m") + 1])
    shards = sorted(model.parent.glob(model.name.split("-00001-")[0] + "-000*-of-00003.gguf"))
    assert len(shards) == 3 and shards[0] == model
    if "--spec-draft-model" in args:
        assert Path(args[args.index("--spec-draft-model") + 1]).is_file()
    assert args[args.index("--host") + 1] == "127.0.0.1" and "--offline" in args
    ready.write_text(args[args.index("--alias") + 1])
elif program == "ollama":
    assert args and args[0] in ("pull", "list", "show", "create", "ps")
    if args[0] == "pull":
        assert args[1] == "qwen4:35b-a3b"
        weights.touch()
    elif args[0] == "create":
        assert weights.exists()
        assert "FROM qwen4:35b-a3b" in Path(args[3]).read_text()
        assert "PARAMETER draft_num_predict 2" in Path(args[3]).read_text()
        ready.write_text(args[1])
    elif args[0] == "ps":
        assert ready.read_text() == "qwen4-tuned"
        print("100% GPU")
    else:
        assert weights.exists()
else:
    url, = [arg for arg in args if arg.startswith("http://")]
    assert url.startswith("http://127.0.0.1:")
    if url.endswith("/api/version"):
        version = os.environ.get("OLLAMA_FIXTURE_VERSION", "0.40.21")
        if not version:
            raise SystemExit(7)
        print(json.dumps({"version": version}))
    elif url.endswith("/api/tags"):
        assert weights.exists()
        print(json.dumps({"models": [{"name": "qwen4:35b-a3b"}]}))
    else:
        request = json.load(sys.stdin)
        assert request["model"] == ready.read_text()
        assert request["messages"][0]["content"].count("LIMOEN-47") == 1
        if url.endswith("/api/chat"):
            assert request["model"] == "qwen4-tuned" and request["think"] is False
            assert "options" not in request
        else:
            assert url.endswith("/v1/chat/completions")
            if request["model"] == "qwen4-q8-code":
                assert request["max_tokens"] == 6144 and request["chat_template_kwargs"]["enable_thinking"]
        print("LIMOEN-47")
"""


@unittest.skipUnless(shutil.which("node"), "Node.js is needed for the offline UI fixture")
class WizardCopyTests(unittest.TestCase):
    def test_profile_copy_uses_shared_ram_data_bytes_and_ollama_pins(self):
        result = subprocess.run(
            ["node", str(ROOT / "tests/qwen4_wizard_ui.cjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class ManualRecipeTests(unittest.TestCase):
    def test_missing_and_old_ollama_stop_before_the_pull(self):
        recipe = wizard.PROFILES["ollama-chat"]
        steps = "\n".join(step["command"] for step in recipe["preparation"])
        for version in ("", "0.40.16"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for binary in ("ollama", "curl"):
                    path = folder / binary
                    path.write_text(MANUAL_FIXTURE)
                    path.chmod(0o700)
                result = subprocess.run(
                    ["bash", "-eu", "-c", steps], cwd=folder, capture_output=True, timeout=5,
                    env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "OLLAMA_FIXTURE_VERSION": version},
                )
                self.assertEqual(result.returncode, 1)
                self.assertFalse((folder / "ollama-weights").exists())

    def test_select_prepare_start_and_first_reply_for_every_manual_recipe(self):
        for ram, goal in (("128", "chat"), ("128", "documents"), ("128", "code"), ("64", "chat")):
            recipe = wizard.PROFILES[wizard.plan(ram, goal)]
            with self.subTest(recipe=recipe["id"]), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for binary in ("ollama", "curl", "llama-b13023/llama-server"):
                    path = folder / binary
                    path.parent.mkdir(exist_ok=True)
                    path.write_text(MANUAL_FIXTURE)
                    path.chmod(0o700)
                if recipe["backend"] == "llamacpp":
                    for directory, artifact, _, _ in wizard.local_artifacts(recipe):
                        path = folder / directory / artifact.name
                        path.parent.mkdir(exist_ok=True)
                        path.touch()
                steps = [*recipe.get("preparation", []), recipe, recipe["first_request"]]
                result = subprocess.run(
                    ["bash", "-eu", "-c", "\n".join(step["command"] for step in steps)],
                    cwd=folder, env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"},
                    text=True, capture_output=True, timeout=8,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("LIMOEN-47", result.stdout)
                if recipe["backend"] == "ollama":
                    self.assertIn("100% GPU", result.stdout)


if __name__ == "__main__":
    unittest.main()
