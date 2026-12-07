#!/usr/bin/env python3
"""Serve the local Qwen4 setup helper and own its download and inference jobs."""

from __future__ import annotations

import argparse
from contextlib import suppress
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
from threading import Lock
import time

import check_qwen4 as check


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "data/qwen4_wizard"
DATA = json.loads((ROOT / "data/qwen4_recipes.json").read_text())
COPY = json.loads((ASSETS / "copy.json").read_text())
PROFILES = {recipe["id"]: recipe for recipe in [*DATA["recipes"], DATA["starting_profile"]]}
STATIC = {
    "": ("index.html", "text/html; charset=utf-8"),
    "app.js": ("app.js", "text/javascript; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
}
LOOPBACK = "127.0.0.1"
LOAD_PATTERN = re.compile(r"\bloading (model|draft model) '([^\r\n]+)'\s*$", re.M)


def plan(ram, goal):
    if not isinstance(ram, str) or ram not in DATA["ram"]:
        return None
    if not isinstance(goal, str) or goal not in DATA["goals"]:
        return None
    profile = DATA["ram"][ram]["profile"]
    if profile == "by-goal":
        return next(item["id"] for item in DATA["recipes"] if item["goal"] == goal)
    return profile


def local_artifacts(profile):
    artifacts = []
    for name in profile["artifacts"]:
        entry = DATA["artifacts"][name]
        expected_url = f"https://huggingface.co/{check.REPO}/resolve/{check.REVISION}/{name}"
        if (entry["name"] != name or entry["url"] != expected_url
                or not re.fullmatch(r"[a-zA-Z0-9_.-]+\.gguf", name)
                or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
                or type(entry["bytes"]) is not int or entry["bytes"] <= 0):
            raise check.CheckError("artifact", "The recipe does not contain a pinned GGUF artifact.")
        artifacts.append(check.Artifact(name, entry["bytes"], entry["sha256"]))
    return tuple(artifacts)


def emit(phase, **details):
    print(json.dumps({"phase": phase, **details}), flush=True)


def loopback_port():
    while True:
        with socket.socket() as sock:
            sock.bind((LOOPBACK, 0))
            port = sock.getsockname()[1]
        if port not in check.EXCLUDED_LLAMA_PORTS:
            return port


def server_command(folder, profile, port, env):
    command = shlex.split(profile["command"].replace("\\\n", ""))
    runtime = folder / command[0]
    version = check.run_probe([str(runtime), "--version"], env)
    if not re.search(r"\bbuild\s+13023,\s+commit\s+7258196bf\b", version, re.I):
        raise check.CheckError("runtime-version", "The recipe requires the pinned Vulkan build.")
    if not runtime.resolve().with_name("libggml-vulkan.so").is_file():
        raise check.CheckError("runtime-version", "The runtime is missing the Vulkan library beside it.")

    command[0] = str(runtime)
    for option in ("-m", "--spec-draft-model"):
        if option in command:
            index = command.index(option) + 1
            model_name = Path(command[index]).name
            if model_name not in profile["artifacts"]:
                raise check.CheckError("artifact", "The command does not use a pinned model.")
            command[index] = str(folder / model_name)
    command[command.index("--port") + 1] = str(port)
    if command[command.index("--host") + 1] != LOOPBACK or "--offline" not in command:
        raise check.CheckError("server-listener", "The recipe must use the offline loopback server.")
    return [*command, "--verbosity", "4"]


def gpu_proof(log, command):
    primary = command[command.index("-m") + 1]
    expected = [("model", primary)]
    if "--spec-draft-model" in command:
        expected.append(("draft model", command[command.index("--spec-draft-model") + 1]))
    loads = list(LOAD_PATTERN.finditer(log))
    if [match.groups() for match in loads] != expected:
        raise check.CheckError("gpu-device", "The server log did not identify the verified model files.")
    if len(loads) == 1:
        return check.llama_model_gpu(log[loads[0].end():], "target")
    target = check.llama_model_gpu(log[loads[0].end():loads[1].start()], "target")
    draft = check.llama_model_gpu(log[loads[1].end():], "MTP draft")
    if "adding speculative implementation 'draft-mtp'" not in log[loads[1].end():]:
        raise check.CheckError("mtp", "The server did not start the requested draft mode.")
    return {**target, "mtp_draft": draft}


def inference_check(address, key, command):
    alias = command[command.index("--alias") + 1]
    props = check.api_json(address, "/props", api_key=key)
    ctx = int(command[command.index("--ctx-size") + 1])
    if (props.get("model_alias") != alias or props.get("total_slots") != 1
            or check.field(props, "default_generation_settings").get("n_ctx") != ctx):
        raise check.CheckError("model-identity", "The server did not confirm the expected model and context.")

    body = {
        "model": alias,
        "messages": [{"role": "user", "content": check.CODE_PROMPT}],
        "max_tokens": 128,
        "temperature": 0,
        "seed": 47,
        "stream": False,
        "cache_prompt": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    with check.local_response(address, "/v1/chat/completions", body, key, timeout=120) as response:
        raw = response.read(4 * check.CHUNK + 1)
    if len(raw) > 4 * check.CHUNK:
        raise check.CheckError("api-response", "The response exceeded the self-test limit.")
    reply = check.json_object(raw)
    choices = reply.get("choices")
    if reply.get("model") != alias or not isinstance(choices, list) or len(choices) != 1:
        raise check.CheckError("model-identity", "The response did not identify the expected model.")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise check.CheckError("api-response", "The response did not contain a valid answer.")
    message = check.field(choice, "message")
    answer = message.get("content")
    if (choice.get("finish_reason") != "stop" or not isinstance(answer, str)
            or answer.strip() != "LIMOEN-47" or message.get("tool_calls")):
        raise check.CheckError("inference", "The model did not return the expected text.")
    tokens = check.positive_int(check.field(reply, "usage").get("completion_tokens"), "output token count")
    decode = check.seconds(check.field(reply, "timings").get("predicted_ms"), 1000, "decode duration")
    return round(tokens / decode, 2)


def serve_model(folder, profile, env):
    key = secrets.token_urlsafe(32)
    env["LLAMA_API_KEY"] = key
    port = loopback_port()
    command = server_command(folder, profile, port, env)
    emit("starting")
    with tempfile.NamedTemporaryFile(prefix="qwen4-server-", suffix=".log", dir=folder, delete=False) as log:
        # Keep the runtime in the worker's process group so Pause/Stop and Ctrl+C
        # can terminate the entire group, even during startup or inference.
        process = None
        try:
            with check.deadline(300):
                process = subprocess.Popen(command, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                           stdout=log, stderr=subprocess.STDOUT)
                startup = check.wait_llama(process, log, port)
                proof = gpu_proof(startup, command)
                rate = inference_check((LOOPBACK, port), key, command)
                if failure := check.llama_failure(check.read_log(log)):
                    raise failure
            if process.poll() is not None:
                raise check.CheckError("server-exit", "The runtime exited after the response.")
            emit("running", tok_s=rate, gpu=proof, port=port, key=key)
            while process.poll() is None:
                if failure := check.llama_failure(check.read_log(log)):
                    raise failure
                time.sleep(0.5)
            raise check.CheckError("server-exit", "The runtime exited.")
        finally:
            if process is not None:
                stop_model(process)


def stop_model(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1)


def run_worker(action, folder, profile):
    try:
        artifacts = local_artifacts(profile)
        env = check.child_env()
        check.vulkan_preflight(env)
        host = check.host_info()
        size = sum(item.size for item in artifacts)
        check.memory_gate(host, size)
        prepare = action == "download"
        emit("downloading" if prepare else "verifying-start")
        # Hold an exclusive folder lock across downloads, verification and loading.
        with check.model_lock(folder, True):
            check.verify_models(folder, artifacts, prepare, {})
            if prepare:
                emit("verified")
            else:
                check.memory_gate(host, size)
                serve_model(folder, profile, env)
    except check.CheckError as exc:
        print(str(exc), file=sys.stderr, flush=True)
        emit("error", code=exc.code)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr, flush=True)
        emit("error", code="operation")
        return 1
    return 0


class Job:
    def __init__(self, action, folder, profile, ram, goal):
        self.action = action
        self.profile = profile
        self.ram = ram
        self.goal = goal
        self.events = tempfile.TemporaryFile(dir=folder)
        try:
            self.process = subprocess.Popen(
                [sys.executable, __file__, "--folder", str(folder), "--worker", action, profile],
                stdin=subprocess.DEVNULL, stdout=self.events, start_new_session=True,
            )
        except BaseException:
            self.events.close()
            raise

    def snapshot(self):
        exited = os.waitid(os.P_PID, self.process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
        data = check.read_log(self.events)
        events = data[:data.rfind("\n") + 1].splitlines()
        default_phase = "downloading" if self.action == "download" else "verifying-start"
        update = json.loads(events[-1]) if events else {"phase": default_phase}
        if exited and update.get("phase") not in {"verified", "error"}:
            update = {"phase": "error", "code": "operation"}
        return {"busy": not exited, "profile": self.profile, "ram": self.ram, "goal": self.goal, **update}

    def close(self):
        try:
            check.terminate_group(self.process)
        finally:
            self.events.close()


def opencode_config(profile, update):
    entry = (DATA["opencode"] or {}).get(profile)
    if not entry or update.get("phase") != "running":
        return None
    config = deepcopy(entry["config"])
    # Point the verified config at this session's owned, authenticated API.
    for provider in config.get("provider", {}).values():
        options = provider.get("options", {})
        if re.fullmatch(r"http://127\.0\.0\.1:\d+/v1/?", options.get("baseURL", "")):
            options.update(baseURL=f"http://{LOOPBACK}:{update['port']}/v1", apiKey=update["key"])
    return config


class Wizard:
    def __init__(self, folder, machine):
        self.folder = folder
        self.machine = machine
        self.guard = Lock()
        self.job = None
        self.last = {"phase": "idle", "busy": False}
        self.closing = False

    def state(self):
        if self.job is None:
            return self.last
        update = self.job.snapshot()
        config = opencode_config(self.job.profile, update)
        if config is not None:
            update["opencode"] = config
        update.pop("key", None)
        update.pop("port", None)
        if not update["busy"]:
            self.job.close()
            self.job = None
            self.last = update
        elif update.get("phase") == "downloading" and self.download_complete():
            update["phase"] = "checking"
        return update

    def download_complete(self):
        for artifact in local_artifacts(PROFILES[self.job.profile]):
            paths = [self.folder / artifact.name, self.folder / (artifact.name + ".part")]
            try:
                if all(check.file_size(path) != artifact.size for path in paths):
                    return False
            except check.CheckError:
                return False
        return True

    def action(self, action, body):
        with self.guard:
            current = self.state()
            if self.closing:
                return 409, current
            if action in {"pause", "stop"}:
                want = "download" if action == "pause" else "start"
                if self.job is None or self.job.action != want:
                    return 409, current
                profile = self.job.profile
                self.job.close()
                self.job = None
                self.last = {"phase": "paused" if action == "pause" else "stopped",
                             "busy": False, "profile": profile}
                return 200, self.last
            profile = plan(body.get("ram"), body.get("goal"))
            if not self.machine["gpu"] or profile is None or PROFILES[profile]["backend"] != "llamacpp":
                return 422, {"phase": "error", "code": "unsupported"}
            if current["busy"]:
                return 409, current
            self.job = Job(action, self.folder, profile, body["ram"], body["goal"])
            return 202, self.state()

    def close(self):
        with self.guard:
            self.closing = True
            if self.job is not None:
                self.job.close()
                self.job = None


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, *_):
        # The request target contains the session token.
        pass

    def send(self, status, content=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        if content:
            with suppress(BrokenPipeError, ConnectionResetError):
                self.wfile.write(content)

    def json(self, status, record):
        self.send(status, json.dumps(record).encode(), "application/json")

    def route(self, *, post=False):
        origins = self.headers.get_all("Origin", [])
        expected = [self.server.origin]
        if (self.headers.get_all("Host") != [self.server.host]
                or origins not in ([expected] if post else [[], expected])
                or self.headers.get("Sec-Fetch-Site") == "cross-site"
                or not self.path.startswith("/") or self.path.startswith("//")):
            self.send(403)
            return None
        _, token, route = (self.path.split("/", 2) + [""])[:3]
        if not token.isascii() or not secrets.compare_digest(token, self.server.token):
            self.send(403)
            return None
        if self.path == f"/{token}" or "?" in route or "#" in route:
            self.send(404)
            return None
        return route

    def do_GET(self):
        route = self.route()
        if route is None:
            return
        if route in STATIC:
            file, mime = STATIC[route]
            self.send(200, (ASSETS / file).read_bytes(), mime)
        elif route == "setup":
            data = {**DATA, "opencode": list((DATA["opencode"] or {}).keys())}
            self.json(200, {"data": data, "copy": COPY, "machine": self.server.wizard.machine})
        elif route == "state":
            with self.server.wizard.guard:
                result = self.server.wizard.state()
            self.json(200, result)
        else:
            self.send(404)

    def do_POST(self):
        route = self.route(post=True)
        if route is None:
            return
        if route not in {"start", "download", "stop", "pause"}:
            self.send(404)
            return
        lengths = self.headers.get_all("Content-Length", [])
        if (self.headers.get("Content-Type") != "application/json" or self.headers.get("Transfer-Encoding")
                or len(lengths) != 1 or not re.fullmatch(r"[1-9][0-9]{0,2}", lengths[0])):
            self.send(400)
            return
        try:
            body = check.json_object(self.rfile.read(int(lengths[0])))
        except (check.CheckError, OSError):
            self.send(400)
            return
        try:
            status, state = self.server.wizard.action(route, body)
        except (OSError, check.CheckError) as exc:
            print(str(exc), file=sys.stderr, flush=True)
            status, state = 500, {"phase": "error", "code": "operation"}
        self.json(status, state)


class LocalServer(ThreadingHTTPServer):
    def __init__(self, wizard):
        self.wizard = wizard
        self.token = secrets.token_urlsafe(32)
        super().__init__((LOOPBACK, 0), Handler)
        self.host = f"{LOOPBACK}:{self.server_port}"
        self.origin = f"http://{self.host}"
        self.url = f"{self.origin}/{self.token}/"


def machine_info(folder):
    host = check.host_info()
    try:
        gpu = check.vulkan_preflight(check.child_env())["deviceName"]
    except check.CheckError:
        gpu = None
    return {"gpu": gpu, "ram_gib": host["ram_gib"], "os": host["os"],
            "free_gb": round(shutil.disk_usage(folder).free / 1e9, 1)}


def main():
    parser = argparse.ArgumentParser(description=COPY["cli_description"])
    parser.add_argument("--folder", required=True, type=Path, help=COPY["cli_folder"])
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info < (3, 10):
        parser.error(COPY["linux_only"])
    folder = args.folder.expanduser().resolve()
    if args.worker:
        action, profile_id = args.worker
        profile = PROFILES.get(profile_id)
        if action in {"download", "start"} and profile and profile["backend"] == "llamacpp":
            return run_worker(action, folder, profile)
        return 2
    try:
        folder.mkdir(parents=True, exist_ok=True)
        wizard = Wizard(folder, machine_info(folder))
        with LocalServer(wizard) as server:
            print(COPY["cli_open"].format(url=server.url), flush=True)

            def stop(*_):
                raise KeyboardInterrupt

            previous = signal.signal(signal.SIGTERM, stop)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
                previous_int = signal.signal(signal.SIGINT, signal.SIG_IGN)
                try:
                    wizard.close()
                finally:
                    signal.signal(signal.SIGINT, previous_int)
                    signal.signal(signal.SIGTERM, previous)
    except (OSError, check.CheckError) as exc:
        print(COPY["cli_error"], file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
