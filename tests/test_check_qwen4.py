"""Offline regression tests for check_qwen4. All inference and download data is synthetic."""

from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from scripts import check_qwen4 as check


FULL_GPU_LOG = """llama_prepare_model_devices: using device Vulkan0 (Radeon 8060S Graphics (RADV STRIX_HALO)) (0000:c6:00.0) - 92000 MiB free
load_tensors: offloaded 49/49 layers to GPU
load_tensors:      Vulkan0 model buffer size = 12345.00 MiB
srv server_on_listening: listening on http://127.0.0.1:39521
"""
LISTENER_PORT = 51001
VULKAN_SUMMARY = """Devices:
========
GPU0:
    vendorID    = 0x1002
    deviceID    = 0x1586
    deviceType  = PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU
    deviceName  = AMD Radeon 8060S Graphics (RADV STRIX_HALO)
    driverID    = DRIVER_ID_MESA_RADV
    driverName  = radv
    driverInfo  = Mesa 26.0.6
    apiVersion  = 1.4.0
GPU1:
    vendorID    = 0x10005
    deviceType  = PHYSICAL_DEVICE_TYPE_CPU
    deviceName  = llvmpipe
"""
FAKE_HOST = {"os": "ubuntu-24.04", "ram_gib": 124.9, "ram_class": 128, "available_gib": 90.0}
FAKE_MEMORY = {"MemTotal": 125 * check.GIB, "MemAvailable": 90 * check.GIB}
PART1_REPORT = Path(check.__file__).resolve().parents[1] / "data/raw/2026-12-05/qwen4-first-check/selftest-part1.json"


def fixture_answer(body: dict) -> tuple[str, str]:
    prompt = body["messages"][0]["content"]
    if prompt == check.CODE_PROMPT:
        return " LIMOEN-47\n", "stop"
    if prompt == check.EXTRACTION_PROMPT:
        return '{"carrier": null, "date": "2031-07-14", "crates": 27}', "stop"
    return "01. " + "Fixture output " * 60, "length"


def sse(*frames) -> bytes:
    return b"".join(b"data: " + json.dumps(frame).encode() + b"\n\n" for frame in frames) + b"data: [DONE]\n\n"


@contextmanager
def fake_api(application):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self.respond(None)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.respond(body)

        def respond(self, body):
            path = self.path
            code, headers, raw = application(path, body)
            if isinstance(raw, dict):
                raw = json.dumps(raw).encode()
            chunks = [(0, raw)] if isinstance(raw, bytes) else raw
            self.send_response(code)
            self.send_header("Content-Length", str(sum(len(chunk) for _, chunk in chunks)))
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            try:
                for delay, chunk in chunks:
                    time.sleep(delay)
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

    while True:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        if server.server_port not in check.EXCLUDED_LLAMA_PORTS:
            break
        server.server_close()

    with server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield server.server_address
        finally:
            server.shutdown()
            thread.join()


class FakeLlama:
    def __init__(self):
        self.payloads = []
        self.transform = lambda raw: raw

    def __call__(self, path, body):
        if path == "/props":
            return 200, {}, {
                "total_slots": 1, "model_alias": check.LLAMA_ALIAS,
                "default_generation_settings": {"n_ctx": 2048},
                "model_path": "/home/private-user/private-model.gguf",
            }
        self.payloads.append(body)
        answer, finish = fixture_answer(body)
        events = [
            {"choices": [{"delta": {"role": "assistant", "content": " "}}]},
            {"choices": [{"delta": {"content": answer}, "finish_reason": None}]},
            {"choices": [{"delta": {}, "finish_reason": finish}]},
            {"choices": [], "usage": {"prompt_tokens": 512, "completion_tokens": body["max_tokens"],
                                      "prompt_tokens_details": {"cached_tokens": 0}},
             "timings": {"predicted_ms": 2000, "predicted_n": body["max_tokens"]}},
        ]
        for event in events:
            event["model"] = check.LLAMA_ALIAS
        return 200, {"Content-Type": "text/event-stream"}, self.transform(sse(*events))


class FakeOllama:
    def __init__(self, loaded=False):
        self.calls = []
        self.loaded = loaded
        self.version = "0.40.21"
        self.cloud_disabled = True
        self.tag = check.OLLAMA_TAG
        self.digest = check.OLLAMA_REFERENCE
        self.vram = 44_123_456_789
        self.context = 2048
        self.ps_count = 0
        self.ps_overrides = {}
        self.chat_count = 0
        self.load_duration = {}

    def __call__(self, path, body):
        self.calls.append((path, body))
        if path == "/api/version":
            value = {"version": self.version}
        elif path == "/api/status":
            value = {"cloud": {"disabled": self.cloud_disabled}}
        elif path == "/api/tags":
            value = {"models": [{"model": self.tag, "size": 37_000_000_000, "digest": self.digest}]}
        elif path == "/api/show":
            value = {"details": {"format": "gguf", "quantization_level": "Q4_K_M"},
                     "serving_context_length": self.context}
        elif path == "/api/ps":
            row = {"name": self.tag, "digest": self.digest, "size": 44_123_456_789,
                   "size_vram": self.vram, "context_length": self.context,
                   "expires_at": "2099-01-01T00:00:00.123456789Z"}
            override = self.ps_overrides.get(self.ps_count, {})
            value = {"models": [row | override] if self.loaded and override is not None else []}
            self.ps_count += 1
        elif path == "/api/chat":
            answer, finish = fixture_answer(body)
            load = self.load_duration.get(self.chat_count, 800_000 if self.loaded else 1_000_000_000)
            self.chat_count += 1
            events = [
                {"message": {"role": "assistant", "thinking": "", "content": answer}, "done": False},
                {"message": {"role": "assistant", "content": ""}, "done": True, "done_reason": finish,
                 "prompt_eval_count": 512, "prompt_eval_cached_count": 500 if self.loaded else 0,
                 "eval_count": body["options"]["num_predict"], "eval_duration": 2_000_000_000,
                 "load_duration": load},
            ]
            self.loaded = True
            return 200, {"Content-Type": "application/x-ndjson"}, b"".join(
                json.dumps(event).encode() + b"\n" for event in events
            )
        else:
            return 404, {}, {}
        return 200, {"Content-Type": "application/json"}, value


class ModelFilesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.data = b"pretend weights"
        self.artifact = check.Artifact("fixture.gguf", len(self.data), hashlib.sha256(self.data).hexdigest())
        self.target = self.folder / self.artifact.name
        self.part = self.target.with_suffix(".gguf.part")

    def opener(self, data, status=200, content_range=""):
        class FixtureResponse(io.BytesIO):
            pass

        class FixtureOpener:
            def open(inner, request, timeout):
                inner.request = request
                response = FixtureResponse(data)
                response.status = status
                response.headers = {"Content-Range": content_range}
                return response

        return FixtureOpener()

    def test_prepare_resumes_and_rechecks_full_sha(self):
        self.part.write_bytes(self.data[:7])
        opener = self.opener(self.data[7:], 206, f"bytes 7-{len(self.data) - 1}/{len(self.data)}")
        check.fetch_file(self.folder, self.artifact, opener)
        self.assertIn(f"/resolve/{check.REVISION}/", opener.request.full_url)
        self.assertEqual(opener.request.get_header("Range"), "bytes=7-")
        self.assertEqual(self.target.read_bytes(), self.data)
        self.assertFalse(self.part.exists())

    def test_resume_rejects_bad_prefix_even_when_range_is_valid(self):
        self.part.write_bytes(b"bad")
        opener = self.opener(self.data[3:], 206, f"bytes 3-{len(self.data) - 1}/{len(self.data)}")
        with self.assertRaisesRegex(check.CheckError, "SHA-256 mismatch.*fixture.gguf.part"):
            check.fetch_file(self.folder, self.artifact, opener)
        self.assertTrue(self.part.exists())
        self.assertFalse(self.target.exists())

    def test_resume_rejects_ignored_or_incorrect_range(self):
        self.part.write_bytes(self.data[:2])
        for opener in (self.opener(self.data), self.opener(self.data[3:], 206, "bytes 3-13/14")):
            with self.subTest(opener=opener), self.assertRaisesRegex(check.CheckError, "could not resume"):
                check.fetch_file(self.folder, self.artifact, opener)
            self.assertEqual(self.part.read_bytes(), self.data[:2])
            self.assertFalse(self.target.exists())

    def test_interrupted_download_leaves_partial_file(self):
        with self.assertRaisesRegex(check.CheckError, "Rerun --prepare to resume"):
            check.fetch_file(self.folder, self.artifact, self.opener(self.data[:5]))
        self.assertEqual(self.part.read_bytes(), self.data[:5])
        self.assertFalse(self.target.exists())

    def test_complete_partial_can_be_published_offline(self):
        self.part.write_bytes(self.data)
        check.fetch_file(self.folder, self.artifact, None)
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_offline_verification_names_all_missing_parts(self):
        missing = check.Artifact("other.gguf", self.artifact.size, self.artifact.sha256)
        with patch.object(check, "build_opener", side_effect=AssertionError("attempted network")):
            with self.assertRaisesRegex(check.CheckError, "fixture.gguf, other.gguf"):
                check.verify_models(self.folder, (self.artifact, missing), False, {})

    def test_offline_verification_rejects_changed_file(self):
        self.target.write_bytes(b"x" * self.artifact.size)
        with self.assertRaisesRegex(check.CheckError, "SHA-256 mismatch for fixture.gguf"):
            check.verify_models(self.folder, (self.artifact,), False, {})

    def test_disk_gate_counts_only_remaining_bytes(self):
        self.part.write_bytes(self.data[:7])
        enough = check.shutil._ntuple_diskusage(0, 0, 2 * check.GIB + len(self.data) - 8)
        with patch.object(check.shutil, "disk_usage", return_value=enough), \
                patch.object(check, "build_opener", side_effect=AssertionError("attempted network")):
            with self.assertRaisesRegex(check.CheckError, "Choose another --model-dir"):
                check.verify_models(self.folder, (self.artifact,), True, {})

    def test_directory_lock_blocks_conflicting_prepare(self):
        with check.model_lock(self.folder, prepare=False):
            with self.assertRaisesRegex(check.CheckError, "Another copy"):
                with check.model_lock(self.folder, prepare=True):
                    self.fail("exclusive lock unexpectedly acquired")


class GpuTests(unittest.TestCase):
    def test_llama_command_requests_gpu_evidence_logging_with_or_without_mtp(self):
        for mtp in (False, True):
            with self.subTest(mtp=mtp):
                command = check.llama_command("llama-server", Path("models"), 52719, mtp=mtp)
                self.assertEqual(command.count("--verbosity"), 1)
                self.assertEqual(command[command.index("--verbosity") + 1], "4")

    def test_vulkan_preflight_detects_radv_and_rejects_amdvlk(self):
        with patch.object(check.shutil, "which", return_value="/usr/bin/vulkaninfo"), \
                patch.object(check, "run_probe", return_value=VULKAN_SUMMARY):
            self.assertEqual(check.vulkan_preflight({})["driverName"], "radv")
        with patch.object(check.shutil, "which", return_value="/usr/bin/vulkaninfo"), \
                patch.object(check, "run_probe", return_value=VULKAN_SUMMARY.replace("DRIVER_ID_MESA_RADV", "AMDVLK")):
            with self.assertRaisesRegex(check.CheckError, "Mesa RADV"):
                check.vulkan_preflight({})

    def test_vulkan_preflight_isolates_the_integrated_gpu(self):
        second = VULKAN_SUMMARY.replace("PHYSICAL_DEVICE_TYPE_CPU", "PHYSICAL_DEVICE_TYPE_DISCRETE_GPU")
        env = {}
        with patch.object(check.shutil, "which", return_value="/usr/bin/vulkaninfo"), \
                patch.object(check, "run_probe", side_effect=(second, VULKAN_SUMMARY)):
            self.assertEqual(check.vulkan_preflight(env)["driverName"], "radv")
        self.assertEqual(env["DRI_PRIME"], "1002:1586!")

    def test_only_an_explicit_8060s_passes_vulkan_preflight_and_log_check(self):
        for name in ("Radeon 8050S (RADV STRIX_HALO)", "Radeon 8065S (RADV STRIX_HALO)",
                     "RADV STRIX_HALO", "RADV gfx1151"):
            summary = VULKAN_SUMMARY.replace("AMD Radeon 8060S Graphics (RADV STRIX_HALO)", name)
            log = FULL_GPU_LOG.replace("Radeon 8060S Graphics (RADV STRIX_HALO)", name)
            with self.subTest(name=name), patch.object(check.shutil, "which", return_value="/usr/bin/vulkaninfo"), \
                    patch.object(check, "run_probe", return_value=summary):
                with self.assertRaisesRegex(check.CheckError, "Radeon 8060S"):
                    check.vulkan_preflight({})
                with self.assertRaisesRegex(check.CheckError, "Radeon 8060S"):
                    check.llama_gpu(log)

    def test_llama_log_requires_selected_vulkan_gpu_and_full_offload(self):
        self.assertEqual(check.llama_gpu(FULL_GPU_LOG)["offloaded"], 49)
        for log in (
            FULL_GPU_LOG.replace("49/49", "15/49"),
            FULL_GPU_LOG.replace("49/49", "0/49"),
            FULL_GPU_LOG.replace("49/49", "0/0"),
            FULL_GPU_LOG.replace("Vulkan0 model buffer", "     CPU model buffer"),
            FULL_GPU_LOG.replace("Radeon 8060S Graphics (RADV STRIX_HALO)", "RADV discrete GPU"),
            FULL_GPU_LOG.replace("RADV STRIX_HALO", "AMDVLK STRIX_HALO"),
            FULL_GPU_LOG.replace("using device Vulkan0", "using device CPU"),
            FULL_GPU_LOG + "load_tensors: offloaded 0/1 layers to GPU",
        ):
            with self.subTest(log=log), self.assertRaises(check.CheckError):
                check.llama_gpu(log)

    def test_mtp_log_accepts_the_verified_draft_in_its_own_model_directory(self):
        target = Path("models-q8") / "target.gguf"
        draft = Path("models-q4") / check.MTP.name
        log = (f"loading model '{target}'\n{FULL_GPU_LOG}"
               f"loading draft model '{draft}'\n{FULL_GPU_LOG}"
               "adding speculative implementation 'draft-mtp'\n")
        result = check.llama_gpu(log, target.parent, target_name=target.name, draft_path=draft)
        self.assertEqual(result["mtp_draft"]["offloaded"], 49)
        with self.assertRaisesRegex(check.CheckError, "verified target and MTP draft files"):
            check.llama_gpu(log, target.parent, target_name=target.name, draft_path=draft.with_suffix(".part"))

    def test_pinned_server_flags(self):
        cmd = check.llama_command("fake", Path("/models"), LISTENER_PORT, False)
        for option, value in {"--port": str(LISTENER_PORT), "--host": "127.0.0.1", "--parallel": "1",
                              "--device": "Vulkan0", "--gpu-layers": "all", "--reasoning": "off",
                              "--spec-type": "none", "--fit": "off", "--ctx-size": "2048"}.items():
            self.assertEqual(cmd[cmd.index(option) + 1], value)
        self.assertIn("--offline", cmd)
        self.assertIn("--no-mmproj", cmd)
        self.assertIn("--no-webui", cmd)
        self.assertIn("--no-warmup", cmd)
        self.assertTrue(cmd[cmd.index("-m") + 1].endswith(check.TEXT[0].name))
        mtp = check.llama_command("fake", Path("/models"), LISTENER_PORT, True)
        self.assertIn("draft-mtp", mtp)
        self.assertTrue(mtp[mtp.index("--spec-draft-model") + 1].endswith(check.MTP.name))

    def test_startup_logs_have_specific_diagnostics(self):
        for log, code in (
            ("couldn't bind HTTP server socket", "port"),
            ("unknown model architecture: qwen4exp", "runtime-version"),
            ("VK_ERROR_DEVICE_LOST", "gpu-device-lost"),
            ("ErrorOutOfDeviceMemory", "gpu-memory"),
            ("invalid device: Vulkan0", "vulkan"),
        ):
            with self.subTest(log=log):
                self.assertEqual(check.llama_failure(log).code, code)

    def test_busy_port_rejected_without_connecting(self):
        args = check.parse_args(["--self-test", "--port", str(LISTENER_PORT)])
        with patch.object(check, "own_server") as own, patch.object(
            check, "read_log", return_value="init: couldn't bind HTTP server socket"
        ), patch.object(check, "api_json") as api:
            own.return_value.__enter__.return_value = (None, None)
            with self.assertRaisesRegex(check.CheckError, "loopback port is busy"):
                check.llama_test(args, {}, "fake", Path("/models"), {})
        self.assertEqual(own.call_count, 1)
        api.assert_not_called()

    def test_reserved_ports_are_rejected_before_start_or_network(self):
        for port in (11434, 11435, 18499, 18620):
            with self.subTest(port=port), redirect_stderr(io.StringIO()) as err, patch.object(
                check, "run"
            ) as run:
                with self.assertRaises(SystemExit) as exc:
                    check.main(["--self-test", "--port", str(port)])
                self.assertEqual(exc.exception.code, 2)
                self.assertIn(f"--port {port} is reserved", err.getvalue())
                run.assert_not_called()
                with self.assertRaises(check.CheckError):
                    check.llama_command("fake", Path("/models"), port, False)
                self.assertNotIn(port, check.AUTO_LLAMA_PORTS)
        self.assertEqual(check.ollama_address("127.0.0.1"), ("127.0.0.1", 11434))

    def test_auto_retries_bind_conflict_after_own_process_cleanup(self):
        lifecycle = []
        folder = Path("/models")

        @contextmanager
        def owned(command, _env):
            port = int(command[command.index("--port") + 1])
            lifecycle.append(("start", port))
            log = "init: couldn't bind HTTP server socket" if port == LISTENER_PORT else (
                FULL_GPU_LOG.replace("39521", str(port)))
            try:
                yield Mock(returncode=None, **{"poll.return_value": None}), log
            finally:
                lifecycle.append(("cleanup", port))

        with patch.object(check, "own_server", owned), patch.object(check, "read_log", side_effect=lambda log: log), \
                patch.object(check.SystemRandom, "sample", return_value=[LISTENER_PORT, LISTENER_PORT + 1]) as choose:
            with check.ready_llama("fake", folder, 0, False, {}) as (port, *_):
                self.assertEqual(port, LISTENER_PORT + 1)
                self.assertEqual(lifecycle, [("start", LISTENER_PORT), ("cleanup", LISTENER_PORT), ("start", port)])
        choose.assert_called_once_with(check.AUTO_LLAMA_PORTS, check.AUTO_PORT_ATTEMPTS)
        self.assertEqual(lifecycle[-1], ("cleanup", LISTENER_PORT + 1))

    def test_rejects_unexpected_listener_without_retry_or_api_call(self):
        args = check.parse_args(["--self-test"])
        for listener in ("127.0.0.1:11435", "127.0.0.1:18620", "127.0.0.1:51002", "0.0.0.0:51001"):
            log = FULL_GPU_LOG.replace("127.0.0.1:39521", listener)
            with self.subTest(listener=listener), patch.object(check, "own_server") as own, patch.object(
                check, "read_log", return_value=log
            ), patch.object(check.SystemRandom, "sample", return_value=[LISTENER_PORT, LISTENER_PORT + 1]), \
                    patch.object(check, "api_json") as api:
                own.return_value.__enter__.return_value = (Mock(**{"poll.return_value": None}), None)
                with self.assertRaises(check.CheckError) as error:
                    check.llama_test(args, {}, "fake", Path("/models"), {})
                self.assertEqual(error.exception.code, "server-listener")
                self.assertEqual(own.call_count, 1)
                api.assert_not_called()

    def test_llama_requires_positive_vulkan_buffer_and_rejects_cpu_fallback(self):
        cpu_buffer = "load_tensors: CPU model buffer size = 31000.00 MiB\n"
        self.assertEqual(check.llama_gpu(FULL_GPU_LOG + cpu_buffer)["vulkan_model_buffers_mib"], [12345.0])
        with self.assertRaisesRegex(check.CheckError, "positive Vulkan0 model buffer"):
            check.llama_gpu(FULL_GPU_LOG.replace("12345.00", "0.00") + cpu_buffer)
        for fallback in ("fell back to CPU", "falling back to the CPU backend", "using CPU fallback"):
            with self.subTest(fallback=fallback), self.assertRaisesRegex(check.CheckError, "explicit CPU fallback"):
                check.llama_gpu(FULL_GPU_LOG + fallback + "\n")

    def test_llama_checks_middle_of_log_and_rejects_unverifiable_oversized_log(self):
        with tempfile.TemporaryFile() as logs:
            logs.write(FULL_GPU_LOG.encode() + b"\n" * check.CHUNK + b"falling back to CPU\n" + b"\n" * check.CHUNK)
            logs.flush()
            with self.assertRaisesRegex(check.CheckError, "explicit CPU fallback"):
                check.llama_gpu(check.read_log(logs))
            with patch.object(check, "MAX_SERVER_LOG", check.CHUNK), self.assertRaisesRegex(
                check.CheckError, "log exceeded the verification limit"
            ):
                check.read_log(logs)

    def test_mtp_requires_separate_proof_for_the_expected_target_and_draft(self):
        folder = Path("/models")
        model_proof = FULL_GPU_LOG.split("srv server_on_listening")[0]
        main = f"srv load_model: loading model '{folder / check.TEXT[0].name}'\n" + model_proof
        draft_header = f"srv load_model: loading draft model '{folder / check.MTP.name}'\n"
        draft = model_proof.replace("49/49", "3/3").replace("12345.00", "1910.00")
        init = "common_speculative_init: adding speculative implementation 'draft-mtp'\n"
        proof = check.llama_gpu(main + draft_header + draft + init, folder)
        self.assertEqual(proof["offloaded"], 49)
        self.assertEqual(proof["mtp_draft"]["offloaded"], 3)
        for log in (
            main + init,
            main + draft_header + init,
            main + draft_header + draft.replace("3/3", "2/3") + init,
            main + draft_header + draft.replace("1910.00", "0.00") + init,
            main + draft_header + draft,
            main + draft_header.replace(check.MTP.name, "wrong.gguf") + draft + init,
            main.replace("49/49", "48/49") + draft_header + draft + init,
        ):
            with self.subTest(log=log), self.assertRaises(check.CheckError):
                check.llama_gpu(log, folder)

    def test_low_ram_message_marks_64_gb_untested(self):
        with patch.object(check, "meminfo", return_value={"MemAvailable": 20 * check.GIB}):
            with self.assertRaisesRegex(check.CheckError, "64 GB is untested"):
                check.memory_gate({"ram_gib": 62}, sum(item.size for item in check.TEXT))

    def test_ram_class_is_never_guessed_from_linux_visible_memory(self):
        memory = {"MemTotal": 62 * check.GIB, "MemAvailable": 54 * check.GIB}
        with patch.object(check, "meminfo", return_value=memory):
            unknown = check.host_info()
            known = check.host_info(128)
        self.assertIsNone(unknown["ram_class"])
        self.assertEqual((known["ram_class"], known["ram_gib"], known["available_gib"]), (128, 62, 54))
        with patch.object(check, "meminfo", return_value=memory | {"MemTotal": 50 * check.GIB,
                                                                  "MemAvailable": 47 * check.GIB}):
            with self.assertRaisesRegex(check.CheckError, r"50\.0 GiB total.*47\.0 GiB available.*reserved for the iGPU"):
                check.memory_gate(known, sum(item.size for item in check.TEXT))


class ApiTests(unittest.TestCase):
    def test_ttft_waits_for_visible_content_and_excludes_the_stream_tail(self):
        fake = FakeLlama()

        def delayed(path, body):
            code, headers, raw = fake(path, body)
            first, visible, rest = raw.split(b"\n\n", 2)
            return code, headers, [(0, first + b"\n\n"), (0.10, visible + b"\n\n"), (0.10, rest)]

        with fake_api(delayed) as address:
            reply = check.chat(address, "llamacpp", check.CODE_PROMPT, 24)
        self.assertGreaterEqual(reply.ttft_s, 0.08)
        self.assertGreaterEqual(reply.wall_s - reply.ttft_s, 0.08)

    def test_openai_stream_uses_visible_text_real_counts_and_backend_duration(self):
        fake = FakeLlama()
        with fake_api(fake) as address:
            reply = check.chat(address, "llamacpp", check.SPEED_PROMPT, 128, measure=True)
        self.assertEqual((reply.prompt_tokens, reply.output_tokens), (512, 128))
        self.assertEqual(reply.decode_s, 2.0)
        self.assertGreater(reply.ttft_s, 0)
        self.assertLessEqual(reply.ttft_s, reply.wall_s)
        self.assertEqual(reply.finish, "length")
        self.assertFalse(fake.payloads[0]["cache_prompt"])
        self.assertTrue(fake.payloads[0]["stream_options"]["include_usage"])

    def test_openai_missing_done_and_untrusted_counts_fail(self):
        fake = FakeLlama()
        for transform, message in (
            (lambda raw: raw.replace(b"data: [DONE]\n\n", b""), "complete stop/length"),
            (lambda raw: raw.replace(b'"completion_tokens": 128', b'"completion_tokens": true'), "output token count"),
            (lambda raw: raw.replace(b'"predicted_ms": 2000', b'"predicted_ms": -1'), "decode duration"),
        ):
            fake.transform = transform
            with self.subTest(message=message), fake_api(fake) as address:
                with self.assertRaisesRegex(check.CheckError, message):
                    check.chat(address, "llamacpp", check.SPEED_PROMPT, 128, measure=True)

    def test_llama_workflow_uses_fake_server_and_never_puts_private_data_in_share_line(self):
        fake = FakeLlama()
        report = {"backend": "llamacpp", "host": FAKE_HOST}
        with fake_api(fake) as address:
            args = check.parse_args(["--self-test", "--port", str(address[1]), "--json"])
            @contextmanager
            def owned(_command, env):
                self.assertIn("LLAMA_API_KEY", env)
                with tempfile.TemporaryFile() as logs:
                    logs.write(FULL_GPU_LOG.replace("39521", str(address[1])).encode())
                    logs.flush()

                    class Stub:
                        def poll(self):
                            return None

                    yield Stub(), logs

            with patch.object(check, "own_server", owned), patch.object(check, "meminfo", return_value=FAKE_MEMORY):
                check.llama_test(args, report, "/home/private-user/fake-runtime", Path("/home/private-user"), {})
        self.assertEqual([row["phase"] for row in report["samples"]], ["cold", "warm", "warm", "warm"])
        self.assertEqual(report["warm"]["decode_tps"], 64)
        self.assertTrue(report["checks"]["known_answer"]["ok"])
        self.assertTrue(report["checks"]["extraction"]["ok"])
        self.assertIn("Vulkan0", report["server_log"])
        self.assertEqual(report["gpu"]["device_name"], "Radeon 8060S Graphics (RADV STRIX_HALO)")
        self.assertEqual(report["gpu"]["pci_address"], "0000:c6:00.0")
        self.assertIn("llama_prepare_model_devices: using device Vulkan0", report["gpu"]["device_line"])
        line = check.share_line(report)
        self.assertIn("GPU=49/49", line)
        self.assertIn("Linux-visible-RAM=124.9GiB | installed-RAM=128GB", line)
        self.assertIn("samples=3", line)
        for private in ("/home", "private-user", "127.0.0.1", "c6:00.0", "LIMOEN-47", "Wooden trays"):
            self.assertNotIn(private, line)
        report["host"] = FAKE_HOST | {"ram_class": None, "ram_gib": 62.0}
        line = check.share_line(report)
        self.assertIn("Linux-visible-RAM=62.0GiB", line)
        self.assertNotIn("installed-RAM=", line)

    def test_llama_rejects_correct_answers_from_a_different_model_even_with_valid_log(self):
        fake = FakeLlama()
        fake.transform = lambda raw: raw.replace(b'"model": "qwen4-check"', b'"model": "different-model"')
        with fake_api(fake) as address, patch.object(check, "ready_llama") as ready, \
                patch.object(check, "meminfo", return_value=FAKE_MEMORY), \
                patch.object(check, "read_log", return_value=FULL_GPU_LOG), redirect_stderr(io.StringIO()):
            ready.return_value.__enter__.return_value = (
                address[1], FULL_GPU_LOG, None, 0.1, Mock(**{"poll.return_value": None})
            )
            with self.assertRaises(check.CheckError) as error:
                check.llama_test(check.parse_args(["--self-test"]), {}, "fake", Path("/models"), {})
        self.assertEqual(error.exception.code, "model-identity")

    def test_llama_rejects_answer_if_owned_server_exits(self):
        process = Mock(**{"poll.side_effect": (None, 1)})
        with patch.object(check, "ready_llama") as ready, patch.object(
            check, "api_json", return_value=FakeLlama()("/props", None)[2]
        ), patch.object(check, "meminfo", return_value=FAKE_MEMORY), patch.object(
            check, "chat", return_value=check.Reply("LIMOEN-47", "stop", 0.1, 0.2, 512, 0, 128, 2.0)
        ), patch.object(check, "read_log", return_value=FULL_GPU_LOG), redirect_stderr(io.StringIO()):
            ready.return_value.__enter__.return_value = (LISTENER_PORT, FULL_GPU_LOG, None, 0.1, process)
            with self.assertRaises(check.CheckError) as error:
                check.llama_test(check.parse_args(["--self-test"]), {}, "fake", Path("/models"), {})
        self.assertEqual(error.exception.code, "server-exit")

    def test_llama_rejects_runtime_cpu_fallback_on_answer_probe(self):
        state = {"log": FULL_GPU_LOG}

        def fake_chat(_address, _backend, prompt, _limit, *_args):
            if prompt == check.CODE_PROMPT:
                state["log"] += "sched: falling back to CPU\n"
            return check.Reply("LIMOEN-47", "stop", 0.1, 0.2, 512, 0, 128, 2.0)

        with patch.object(check, "ready_llama") as ready, patch.object(
            check, "api_json", return_value=FakeLlama()("/props", None)[2]
        ), patch.object(check, "meminfo", return_value=FAKE_MEMORY), patch.object(
            check, "chat", side_effect=fake_chat
        ), patch.object(check, "read_log", side_effect=lambda _: state["log"]), redirect_stderr(io.StringIO()):
            ready.return_value.__enter__.return_value = (
                LISTENER_PORT, FULL_GPU_LOG, None, 0.1, Mock(**{"poll.return_value": None})
            )
            with self.assertRaisesRegex(check.CheckError, "explicit CPU fallback"):
                check.llama_test(check.parse_args(["--self-test"]), {}, "fake", Path("/models"), {})

    def test_extraction_accepts_bare_json_and_one_json_code_block(self):
        report_part1 = json.loads(PART1_REPORT.read_text(encoding="utf-8"))
        self.assertEqual((report_part1["status"], report_part1["reason"]), ("FAIL", "extraction"))
        fenced = report_part1["checks"]["extraction"]["response"]
        bare = '{"carrier": null, "date": "2031-07-14", "crates": 27}'
        for answer in (bare, fenced, f"\r\n```json\r\n{bare}\r\n```\r\n",
                       f" \t\n   ```json\t\n{bare}\n   ````\t\n \t"):
            report = {}

            def request(prompt, _limit):
                if prompt == check.CODE_PROMPT:
                    return check.Reply("LIMOEN-47", "stop", 0.1, 0.2, None, None, None, None)
                self.assertIn("opens with three backticks and the lowercase tag json", prompt)
                self.assertIn("Put the closing fence on its own line. Return no other text.", prompt)
                return check.Reply(answer, "stop", 0.1, 0.2, None, None, None, None)

            with self.subTest(answer=answer), redirect_stderr(io.StringIO()):
                check.check_answers(request, report)
                self.assertTrue(report["checks"]["extraction"]["ok"])
                self.assertEqual(report["checks"]["extraction"]["response"], answer)

    def test_extraction_rejects_invented_and_duplicate_fields(self):
        for bad in (
            '{"carrier":"Courier A","date":"2031-07-14","crates":27}',
            '{"carrier":"Courier A","carrier":null,"date":"2031-07-14","crates":27}',
            '{"carrier":null,"date":"2031-07-14","crates":27.0}',
            '{"carrier":null,"date":"2031-07-14","crates":27,"extra":false}',
            '{"date":"2031-07-14","crates":27}',
        ):
            for answer in (bad, f"```json\n{bad}\n```"):
                with self.subTest(answer=answer):
                    self.assert_failed_extraction(answer)

    def test_extraction_rejects_text_and_invalid_wrappers(self):
        bare = '{"carrier": null, "date": "2031-07-14", "crates": 27}'
        fenced = f"```json\n{bare}\n```"
        for answer in (f"Here is the result:\n{fenced}", f"{fenced}\nDone.",
                       f"{fenced}\n{fenced}", f"{bare}\n{bare}", f"```json\n{bare}\nDone.\n```",
                       f"```\n{bare}\n```", f"```text\n{bare}\n```", f"```JSON\n{bare}\n```",
                       f"````json\n{bare}\n````", f"```json\n{bare}", f"{bare}\n```",
                       f"```json\n{bare}\n``", f"```json\n{bare}\n    ```",
                       f"    ```json\n    {bare}\n    ```", f"    ```json\n{bare}\n```",
                       f"\t```json\n{bare}\n```", f"```json\n{bare}\n\t```",
                       f"```json\n{bare}\n``` Done."):
            with self.subTest(answer=answer):
                self.assert_failed_extraction(answer)
        self.assert_failed_extraction(fenced, finish="length")

    def assert_failed_extraction(self, answer, finish="stop"):
        report = {}

        def request(prompt, _limit):
            if prompt == check.CODE_PROMPT:
                return check.Reply("LIMOEN-47", "stop", 0.1, 0.2, None, None, None, None)
            return check.Reply(answer, finish, 0.1, 0.2, None, None, None, None)

        with self.assertRaisesRegex(check.CheckError, "null missing carrier"):
            check.check_answers(request, report)
        self.assertTrue(report["checks"]["known_answer"]["ok"])
        self.assertFalse(report["checks"]["extraction"]["ok"])

    def test_llama_extraction_failure_saves_diagnostics_without_warm_samples(self):
        bad_answer = '```json\n{"date":"2031-07-14","crates":27,"carrier":null}\n    ```'
        fake = FakeLlama()
        original_answer = fixture_answer

        def wrong_extraction(body):
            if body["messages"][0]["content"] == check.EXTRACTION_PROMPT:
                return bad_answer, "stop"
            return original_answer(body)

        def run(args, report):
            report["host"] = FAKE_HOST
            check.llama_test(args, report, "fake", Path("/models"), {})

        with tempfile.TemporaryDirectory() as temporary, fake_api(fake) as address, \
                patch.object(check, "run", side_effect=run), patch.object(check, "ready_llama") as ready, \
                patch.object(check, "meminfo", return_value=FAKE_MEMORY), \
                patch.object(check, "read_log", return_value=FULL_GPU_LOG), redirect_stdout(io.StringIO()) as out, \
                patch(f"{__name__}.fixture_answer", side_effect=wrong_extraction), redirect_stderr(io.StringIO()):
            ready.return_value.__enter__.return_value = (
                address[1], FULL_GPU_LOG, None, 0.1, Mock(**{"poll.return_value": None})
            )
            path = Path(temporary) / "report.json"
            self.assertEqual(check.main(["--self-test", "--json", str(path)]), 2)
            report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(out.getvalue(), "FAIL | backend=llamacpp | reason=extraction\n")
        self.assertEqual((report["status"], report["reason"]), ("FAIL", "extraction"))
        self.assertEqual([row["phase"] for row in report["samples"]], ["cold"])
        self.assertEqual(report["checks"]["extraction"]["response"], " " + bad_answer)
        self.assertEqual(report["server_log"], FULL_GPU_LOG)

    def test_ollama_cold_and_preloaded_keep_service_ownership(self):
        for loaded in (False, True):
            with self.subTest(loaded=loaded):
                fake = FakeOllama(loaded=loaded)
                report = {"backend": "ollama", "host": FAKE_HOST}
                with fake_api(fake) as address, patch.object(check, "meminfo", return_value=FAKE_MEMORY):
                    args = check.parse_args(["--self-test", "--backend", "ollama",
                                             "--ollama-host", f"{address[0]}:{address[1]}"])
                    check.ollama_test(args, report, FAKE_HOST)
                chats = [body for path, body in fake.calls if path == "/api/chat"]
                self.assertEqual(len(chats), 6)
                self.assertTrue(all(body["model"] == check.OLLAMA_LOCAL and body["think"] is False
                                    and "keep_alive" not in body for body in chats))
                self.assertFalse(any(path in {"/api/pull", "/api/delete"} for path, _ in fake.calls))
                self.assertEqual(report["samples"][0]["phase"], "already-loaded" if loaded else "cold")
                self.assertEqual(report["repeat"]["samples"], 3)
                self.assertEqual(report["context"], 2048)
                self.assertEqual(report["samples"][-1]["cached_prompt_tokens"], 500)
                trials = report["ollama_probes"]
                self.assertEqual([trial["trial"] for trial in trials],
                                 ["speed", "known-answer", "extraction", "speed", "speed", "speed"])
                self.assertEqual([path for path, _ in fake.calls][5:], ["/api/ps", "/api/chat", "/api/ps"] * 6)
                self.assertEqual(trials[0]["before"] is not None, loaded)
                for trial in trials:
                    self.assertEqual(trial["after"]["digest"], check.OLLAMA_REFERENCE)
                    self.assertEqual(trial["after"]["size"], trial["after"]["size_vram"])
                    self.assertEqual(trial["after"]["context"], 2048)
                for trial in trials[1:]:
                    self.assertEqual(trial["before"], trial["after"])
                self.assertIn("GPU=100%-ollama", check.share_line(report))
                self.assertIn("repeat-TTFT=", check.share_line(report))
                self.assertNotIn("warm-", check.share_line(report))
                self.assertEqual("cold-TTFT=n/a" in check.share_line(report), loaded)

    def test_ollama_rejects_wrong_context_on_either_side_of_all_six_trials(self):
        for trial in range(6):
            for after in (0, 1):
                fake = FakeOllama(loaded=True)
                fake.ps_overrides[1 + trial * 2 + after] = {"context_length": 4096}
                report = {}
                with self.subTest(trial=trial, after=after), fake_api(fake) as address, \
                        patch.object(check, "meminfo", return_value=FAKE_MEMORY), redirect_stderr(io.StringIO()):
                    args = check.parse_args(["--self-test", "--backend", "ollama",
                                             "--ollama-host", f"{address[0]}:{address[1]}"])
                    with self.assertRaises(check.CheckError) as error:
                        check.ollama_test(args, report, FAKE_HOST)
                self.assertEqual(error.exception.code, "context")
                self.assertEqual(fake.chat_count, trial + after)
                self.assertNotIn("repeat", report)

    def test_ollama_rejects_missing_or_changed_residency_evidence(self):
        for snapshot, override, reason in (
            (2, None, "gpu-offload"),
            (3, {"digest": "a" * 64}, "ollama-tag"),
            (4, {"size_vram": None}, "gpu-offload"),
            (5, {"size_vram": 123}, "gpu-offload"),
            (6, {"context_length": None}, "api-response"),
            (7, None, "ollama-residency"),
            (8, {"size": 20, "size_vram": 20}, "ollama-residency"),
        ):
            fake = FakeOllama(loaded=True)
            fake.ps_overrides[snapshot] = override
            report = {}
            with self.subTest(snapshot=snapshot, override=override), fake_api(fake) as address, \
                    patch.object(check, "meminfo", return_value=FAKE_MEMORY), redirect_stderr(io.StringIO()):
                args = check.parse_args(["--self-test", "--backend", "ollama",
                                         "--ollama-host", f"{address[0]}:{address[1]}"])
                with self.assertRaises(check.CheckError) as error:
                    check.ollama_test(args, report, FAKE_HOST)
            self.assertEqual(error.exception.code, reason)
            self.assertNotIn("repeat", report)
            if snapshot >= 7:
                self.assertEqual([row["phase"] for row in report["samples"]], ["already-loaded"])

    def test_ollama_excludes_expired_or_unproven_residency_from_repeat_median(self):
        for seconds_to_expiry, load, number_of_chats in (
            (0, 800_000, 3), (10, 20_000_000_000, 4), (10, None, 4), (None, 800_000, 3),
        ):
            fake = FakeOllama(loaded=True)
            now = datetime(2031, 7, 14, tzinfo=timezone.utc).timestamp()
            expires_at = (datetime.fromtimestamp(now + seconds_to_expiry, timezone.utc).isoformat()
                          if seconds_to_expiry is not None else None)
            fake.ps_overrides[7] = {"expires_at": expires_at}
            fake.load_duration[3] = load
            report = {}
            with self.subTest(expiry=seconds_to_expiry, load=load), fake_api(fake) as address, \
                    patch.object(check, "meminfo", return_value=FAKE_MEMORY), \
                    patch.object(check.time, "time", return_value=now), redirect_stderr(io.StringIO()):
                args = check.parse_args(["--self-test", "--backend", "ollama",
                                         "--ollama-host", f"{address[0]}:{address[1]}"])
                with self.assertRaises(check.CheckError) as error:
                    check.ollama_test(args, report, FAKE_HOST)
            self.assertEqual(error.exception.code, "ollama-residency")
            self.assertEqual(fake.chat_count, number_of_chats)
            self.assertEqual([row["phase"] for row in report["samples"]], ["already-loaded"])
            self.assertNotIn("repeat", report)

    def test_ollama_reload_inside_prior_expiry_is_only_reported_as_repeat(self):
        fake = FakeOllama(loaded=True)
        now = datetime(2031, 7, 14, tzinfo=timezone.utc).timestamp()
        expiry = datetime.fromtimestamp(now + 120, timezone.utc).isoformat()
        fake.ps_overrides[7] = {"expires_at": expiry}
        fake.load_duration[3] = 15_000_000_000
        report = {"backend": "ollama", "host": FAKE_HOST}
        with fake_api(fake) as address, patch.object(check, "meminfo", return_value=FAKE_MEMORY), \
                patch.object(check.time, "time", return_value=now), redirect_stderr(io.StringIO()):
            args = check.parse_args(["--self-test", "--backend", "ollama",
                                     "--ollama-host", f"{address[0]}:{address[1]}"])
            check.ollama_test(args, report, FAKE_HOST)
        self.assertEqual(report["samples"][1]["load_s"], 15)
        self.assertEqual([row["phase"] for row in report["samples"]], ["already-loaded", "repeat", "repeat", "repeat"])
        self.assertEqual(report["repeat"]["samples"], 3)
        self.assertIn("reload between snapshots", report["repeat_scope"])
        self.assertNotIn("warm", report)
        self.assertNotIn("warm", check.share_line(report))
        self.assertIn("repeat-scope=resident-before-and-after", check.share_line(report))

    def test_ollama_preflight_denies_unsafe_inputs_before_chat(self):
        cases = [
            ("version", "0.40.20", "ollama-version"),
            ("cloud_disabled", False, "ollama-cloud"),
            ("cloud_disabled", "true", "ollama-cloud"),
            ("tag", "some-other-model", "ollama-tag"),
            ("digest", "a" * 64, "ollama-tag"),
            ("context", 4096, "context"),
        ]
        for attribute, value, reason in cases:
            fake = FakeOllama()
            setattr(fake, attribute, value)
            with self.subTest(attribute=attribute, value=value), fake_api(fake) as address:
                with self.assertRaises(check.CheckError) as error:
                    check.ollama_preflight(address, {})
            self.assertEqual(error.exception.code, reason)
            self.assertNotIn("/api/chat", [path for path, _ in fake.calls])

    def test_ollama_cpu_and_partial_residency_fail(self):
        for value in (0, 2, None, True):
            row = {"size": 10, "size_vram": value, "digest": check.OLLAMA_REFERENCE, "context_length": 2048}
            with self.subTest(vram=value), self.assertRaisesRegex(check.CheckError, "100% GPU residency"):
                check.ollama_gpu(row, check.OLLAMA_REFERENCE)

    def test_loopback_only_and_no_redirects_or_proxy(self):
        self.assertEqual(check.ollama_address("localhost:15000"), ("127.0.0.1", 15000))
        self.assertEqual(check.ollama_address("http://[::1]:15000"), ("::1", 15000))
        for val in ("https://localhost", "http://example.test", "http://192.0.2.1:9999",
                    "http://localhost@192.0.2.1", "http://localhost/#ignored"):
            with self.subTest(val=val), self.assertRaises(check.CheckError):
                check.ollama_address(val)
        with fake_api(lambda *_: (302, {"Location": "http://example.invalid"}, {})) as address:
            with patch.dict(os.environ, {"HTTP_PROXY": "http://example.invalid:9999", "NO_PROXY": ""}):
                with self.assertRaises(check.ApiError) as error:
                    check.api_json(address, "/api/version")
        self.assertEqual(error.exception.status, 302)

    def test_total_deadline_interrupts_a_stream_with_no_idle_gap(self):
        # The deadline uses wall time, even while a peer drips data within HTTP's idle timeout.
        def slow(_path, _body):
            return 200, {}, [(0.02, b"\n")] * 15

        with fake_api(slow) as address, self.assertRaises(check.CheckError) as error:
            with check.deadline(0.10):
                check.chat(address, "llamacpp", check.CODE_PROMPT, 24)
        self.assertEqual(error.exception.code, "deadline")


class LifecycleTests(unittest.TestCase):
    def test_prepare_downloads_only_the_three_text_shards(self):
        downloads = []
        archive = tuple(check.Artifact(item.name, 1, hashlib.sha256(b"x").hexdigest()) for item in check.TEXT)

        def fake_download(_folder, artifact, _opener):
            downloads.append(artifact.name)

        with tempfile.TemporaryDirectory() as temporary, redirect_stderr(io.StringIO()) as err, \
                patch.object(check, "TEXT", archive), patch.object(check, "meminfo", return_value=FAKE_MEMORY), \
                patch.object(check, "llama_version", return_value="fake"), patch.object(check, "vulkan_preflight"), \
                patch.object(check, "fetch_file", side_effect=fake_download), patch.object(check, "llama_test") as run:
            args = check.parse_args(["--prepare", "--model-dir", temporary, "--installed-ram-gb", "128"])
            report = {}
            check.run(args, report)
        self.assertEqual(downloads, [item.name for item in archive])
        self.assertEqual([item["name"] for item in report["files"]], downloads)
        self.assertIn("128 GB installed (user supplied) | 125.0 GiB visible to Linux | 90.0 GiB available now",
                      err.getvalue())
        run.assert_not_called()
        for flag, diagnostic in (("--mtp", "requires --self-test"), ("--with-mmproj", "unrecognized arguments")):
            with self.subTest(flag=flag), redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                check.parse_args(["--prepare", flag])
            self.assertIn(diagnostic, err.getvalue())

    def test_mtp_self_test_requires_local_draft_with_matching_sha_before_loading(self):
        digest = hashlib.sha256(b"good").hexdigest()
        archive = tuple(check.Artifact(item.name, 4, digest) for item in check.TEXT)
        draft = check.Artifact(check.MTP.name, 4, digest)
        with tempfile.TemporaryDirectory() as temporary, redirect_stderr(io.StringIO()), \
                patch.object(check, "TEXT", archive), patch.object(check, "MTP", draft), \
                patch.object(check, "meminfo", return_value=FAKE_MEMORY), patch.object(check, "llama_version"), \
                patch.object(check, "vulkan_preflight"), patch.object(check, "llama_test") as start, \
                patch.object(check, "build_opener") as network:
            folder = Path(temporary)
            for item in archive:
                (folder / item.name).write_bytes(b"good")
            args = check.parse_args(["--self-test", "--mtp", "--model-dir", temporary])
            draft_path = folder / draft.name
            for contents, reason in ((None, "missing-part"), (b"oops", "part-hash")):
                if contents is not None:
                    draft_path.write_bytes(contents)
                with self.subTest(reason=reason), self.assertRaisesRegex(check.CheckError, reason) as error:
                    check.run(args, {})
                self.assertEqual(error.exception.code, "mtp-file")
                start.assert_not_called()
            draft_path.write_bytes(b"good")
            report = {}
            check.run(args, report)
            self.assertEqual(report["files"][-1]["sha256"], digest)
            start.assert_called_once()
            network.assert_not_called()

    def test_cli_ollama_prepare_does_not_infer_and_self_test_emits_one_result(self):
        fake = FakeOllama()
        with fake_api(fake) as address, patch.object(check, "host_info", return_value=FAKE_HOST), \
                patch.object(check, "meminfo", return_value=FAKE_MEMORY), redirect_stderr(io.StringIO()):
            opts = ["--backend", "ollama", "--ollama-host", f"{address[0]}:{address[1]}"]
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(check.main(["--prepare", *opts]), 0)
            self.assertEqual(out.getvalue(), "PREPARED | backend=ollama | next=--self-test\n")
            self.assertNotIn("/api/chat", [path for path, _ in fake.calls])
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(check.main(["--self-test", *opts]), 0)
            self.assertTrue(out.getvalue().startswith("PASS | "))
            self.assertEqual(len(out.getvalue().splitlines()), 1)

    def test_cli_ollama_mixed_context_fails_after_a_valid_sample(self):
        fake = FakeOllama()
        fake.ps_overrides[8] = {"context_length": 4096}
        with fake_api(fake) as address, patch.object(check, "host_info", return_value=FAKE_HOST), \
                patch.object(check, "meminfo", return_value=FAKE_MEMORY), redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check.main(["--self-test", "--backend", "ollama",
                                         "--ollama-host", f"{address[0]}:{address[1]}"]), 2)
        self.assertEqual(out.getvalue(), "FAIL | backend=ollama | reason=context\n")

    def test_owned_group_cleaned_on_success_error_interrupt_and_timeout(self):
        for action in (None, "error", "interrupt", "deadline"):
            with self.subTest(action=action):
                process = None
                duration = 0.1 if action == "deadline" else 3
                try:
                    with check.deadline(duration):
                        with check.own_server([sys.executable, "-c", "import time; time.sleep(60)"],
                                              check.child_env()) as (process, _):
                            if action == "error":
                                raise RuntimeError("fixture error")
                            if action == "interrupt":
                                os.kill(os.getpid(), signal.SIGINT)
                            if action == "deadline":
                                time.sleep(10)
                except (RuntimeError, check.CheckError) as error:
                    self.assertIsNotNone(action)
                    if isinstance(error, check.CheckError):
                        self.assertEqual(error.code, "interrupted" if action == "interrupt" else "deadline")
                else:
                    self.assertIsNone(action)
                self.assertIsNotNone(process.poll())
                with self.assertRaises(ProcessLookupError):
                    os.killpg(process.pid, 0)

    def test_main_generates_one_share_line_and_local_failure_report(self):
        with tempfile.TemporaryDirectory() as temporary, redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()) as err, patch.object(
                    check, "run", side_effect=check.CheckError("fixture-code", "Private local diagnostic", filename="fixture.gguf")
                ):
            report_path = Path(temporary) / "report.json"
            rc = check.main(["--self-test", "--json", str(report_path)])
            payload = json.loads(report_path.read_text())
        self.assertEqual(rc, 2)
        self.assertEqual(out.getvalue(), "FAIL | backend=llamacpp | reason=fixture-code\n")
        self.assertIn("Private local diagnostic", err.getvalue())
        self.assertEqual(payload["status"], "FAIL")
        self.assertEqual(payload["file"], "fixture.gguf")

    def test_deadline_interrupts_json_write_and_discards_partial_file(self):
        def slow_dump(_report, stream, **_kwargs):
            self.assertGreater(signal.getitimer(signal.ITIMER_REAL)[0], 0)
            stream.write('{"status":')
            time.sleep(10)

        with tempfile.TemporaryDirectory() as temporary, redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()), patch.object(check, "run"), \
                patch.object(check.json, "dump", side_effect=slow_dump):
            path = Path(temporary) / "report.json"
            started = time.monotonic()
            self.assertEqual(check.main(["--self-test", "--timeout", "1", "--json", str(path)]), 2)
            self.assertLess(time.monotonic() - started, 2.5)
            self.assertEqual(list(path.parent.iterdir()), [])
        self.assertEqual(out.getvalue(), "FAIL | backend=llamacpp | reason=deadline\n")

    def test_deadline_immediately_after_link_rolls_back_published_success(self):
        real_link = os.link

        def link_then_alarm(source, destination):
            real_link(source, destination)
            self.assertEqual(json.loads(destination.read_text())["status"], "PASS")
            os.kill(os.getpid(), signal.SIGALRM)

        with tempfile.TemporaryDirectory() as temporary, redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()), patch.object(check, "run"), \
                patch.object(check.os, "link", side_effect=link_then_alarm):
            folder = Path(temporary)
            self.assertEqual(check.main(["--self-test", "--json", str(folder / "result.json")]), 2)
            self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual(out.getvalue(), "FAIL | backend=llamacpp | reason=deadline\n")

    def test_deadline_interrupts_a_full_stdout_pipe_without_leaving_a_success_report(self):
        child = (
            "from unittest.mock import patch\n"
            "from scripts import check_qwen4 as check\n"
            "import sys\n"
            "with patch.object(check, 'run'):\n"
            "    sys.exit(check.main(sys.argv[1:]))\n"
        )
        read_fd, write_fd = os.pipe()
        try:
            os.set_blocking(write_fd, False)
            chunk = b"x" * 4096
            filled = 0
            while True:
                try:
                    filled += os.write(write_fd, chunk)
                except BlockingIOError:
                    break
            os.set_blocking(write_fd, True)
            with tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary)
                completed = subprocess.run(
                    [sys.executable, "-B", "-c", child, "--prepare", "--timeout", "1",
                     "--json", str(folder / "result.json")],
                    cwd=Path(check.__file__).resolve().parents[1], stdout=write_fd,
                    stderr=subprocess.PIPE, timeout=4, check=False,
                )
                self.assertEqual(list(folder.iterdir()), [])
            self.assertEqual(completed.returncode, 2)
            self.assertIn(b"FAIL | backend=llamacpp | reason=deadline", completed.stderr)
            os.set_blocking(read_fd, False)
            self.assertEqual(os.read(read_fd, filled + 4096), b"x" * filled)
        finally:
            os.close(write_fd)
            os.close(read_fd)

    def test_owned_group_gets_bounded_cleanup_after_deadline_when_term_is_ignored(self):
        command = [sys.executable, "-c", "import signal, time\n"
                   "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                   "print('ready', flush=True)\n"
                   "time.sleep(60)"]
        started = time.monotonic()
        with patch.object(check, "TERM_GRACE_S", 0.1), self.assertRaises(check.CheckError) as error:
            with check.deadline(1):
                with check.own_server(command, check.child_env()) as (process, logs):
                    while "ready" not in check.read_log(logs):
                        time.sleep(0.01)
                    time.sleep(10)
        self.assertEqual(error.exception.code, "deadline")
        self.assertEqual(process.poll(), -signal.SIGKILL)
        self.assertLess(time.monotonic() - started, 2.5)
        with self.assertRaises(ProcessLookupError):
            os.killpg(process.pid, 0)

    def test_report_does_not_replace_an_existing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "old.json"
            path.write_text("original")
            with self.assertRaises(FileExistsError), check.write_report(path, {"status": "PASS"}):
                self.fail("An existing file cannot be linked over")
            self.assertEqual(path.read_text(), "original")
            self.assertEqual(list(path.parent.iterdir()), [path])


class UsageTests(unittest.TestCase):
    def test_guide_lists_prerequisites_and_copyable_pinned_self_test_commands(self):
        page = Path(check.__file__).resolve().parents[1] / "QWEN4_STRIX_HALO.md"
        usage = page.read_text().split("## Run the offline Radeon check", 1)[1].split("## Ollama on Linux", 1)[0]
        checkout, _, download, prepare, self_test = re.findall(r"```bash\n(.*?)```", usage, re.S)
        self.assertIn("git clone --depth 1 https://github.com/hogeheer499-commits/strix-halo-guide", checkout)
        self.assertIn("cd strix-halo-guide", checkout)
        self.assertIn("52 GiB total visible to Linux and 43 GiB available", usage)
        archive = "llama-b12992-bin-ubuntu-vulkan-x64.tar.gz"
        self.assertIn(f"/releases/download/b12992/{archive}", download)
        self.assertIn("9ba95dc6ab2ee30011d1c7c640587c7be82bf4b94cd531cb363651a0f7e0d893", download)
        self.assertLess(download.index("sha256sum --check"), download.index(f"tar -xzf {archive}"))
        for command_block, mode in ((prepare, "prepare"), (self_test, "self_test")):
            command = shlex.split(command_block)
            self.assertEqual(command[:2], ["python3", "scripts/check_qwen4.py"])
            args = check.parse_args(command[2:])
            self.assertTrue(getattr(args, mode))
            self.assertEqual(args.backend, "llamacpp")
            self.assertFalse(args.mtp)
            self.assertEqual(args.llama_server, "./llama-b12992/llama-server")
        for utility in ("curl", "sha256sum", "tar", "vulkan-tools"):
            self.assertIn(f"`{utility}`", usage.split("### 2.", 1)[0])


if __name__ == "__main__":
    unittest.main()
