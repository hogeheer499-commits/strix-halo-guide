#!/usr/bin/env python3
"""Serve the local Qwen4 setup helper and own its download and inference jobs."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout, suppress
import ctypes
import errno
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from threading import Lock
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

sys.dont_write_bytecode = True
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
DAILY_PORT = 8080
JOB_PREFIX = ".qwen4-job-"
PR_SET_CHILD_SUBREAPER = 36
START_ACTIONS = {"start": "radeon_check", "daily": "daily_run"}


class WizardError(check.CheckError):
    pass


def problem(code, **values):
    message = COPY["terminal"].get(code, COPY["errors"].get(code, COPY["errors"]["operation"]))
    return WizardError(code, message.format(**values), filename=values.get("file"))


def terminal_error(exc):
    if isinstance(exc, WizardError):
        return exc
    if isinstance(exc, check.CheckError):
        if exc.filename and exc.code in {"part-hash", "part-size"}:
            return COPY[exc.code.replace("-", "_") + "_file"].format(file=exc.filename)
        if exc.code in {"model-file", "partial-link"}:
            return problem(exc.code, file=exc.filename) if exc.filename else str(exc)
        return problem(exc.code)
    return problem("operation")


def job_env(staging, base):
    env = {key: base[key] for key in ("PATH", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR", "DRI_PRIME")
           if key in base}
    for key in ("HOME", "TMPDIR", "TMP", "TEMP", "XDG_CACHE_HOME", "XDG_CONFIG_HOME",
                "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR", "MESA_SHADER_CACHE_DIR"):
        env[key] = str(staging)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def plan(ram, goal):
    if not isinstance(ram, str) or ram not in DATA["ram"]:
        return None
    if not isinstance(goal, str) or goal not in DATA["goals"]:
        return None
    profile = DATA["ram"][ram]["profile"]
    if profile == "by-goal":
        return next(item["id"] for item in DATA["recipes"] if item["goal"] == goal)
    return profile


def safe_folder(folder, *, create=False, model_subfolder=False):
    """Require a private work directory and ancestors other users cannot replace."""
    for parent in reversed(folder.parents):
        try:
            mode = parent.lstat()
        except FileNotFoundError as exc:
            raise problem("folder-parent-missing") from exc
        if (not stat.S_ISDIR(mode.st_mode) or mode.st_uid not in {0, os.getuid()}
                or (mode.st_mode & 0o022 and not mode.st_mode & stat.S_ISVTX)):
            raise problem("folder-ancestor")
    try:
        mode = folder.lstat()
    except FileNotFoundError:
        if not create:
            raise
        folder.mkdir(mode=0o700, exist_ok=True)
        mode = folder.lstat()
    if not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid():
        if model_subfolder:
            raise problem("model-folder", file=folder.name)
        raise problem("folder")
    if mode.st_mode & 0o077:
        if model_subfolder:
            raise problem("model-folder-mode", file=folder.name)
        raise problem("folder")
    return folder


def model_folder(folder, name, *, create=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise problem("artifact")
    return safe_folder(folder / name, create=create, model_subfolder=True)


def pinned_artifact(entry):
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", entry["name"])
            or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
            or type(entry["bytes"]) is not int or entry["bytes"] <= 0):
        raise problem("artifact")
    return check.Artifact(entry["name"], entry["bytes"], entry["sha256"])


def local_artifacts(profile):
    for name in profile["artifacts"]:
        entry = DATA["artifacts"][name]
        artifact = pinned_artifact(entry)
        expected = f"https://huggingface.co/{check.REPO}/resolve/{check.REVISION}/{name}"
        if artifact.name != name or entry["url"] != expected or not name.endswith(".gguf"):
            raise problem("artifact")
        yield profile["artifact_dirs"][name], artifact, entry["url"], "gguf"


def runtime_artifact(key="self_test_runtime"):
    entry = DATA[key]
    artifact = pinned_artifact(entry)
    build = check.LLAMA_BUILD if key == "self_test_runtime" else entry["build"]
    release = build.split("-", 1)[0]
    expected = f"https://github.com/ggml-org/llama.cpp/releases/download/{release}/{artifact.name}"
    if artifact.name != f"llama-{release}-bin-ubuntu-vulkan-x64.tar.gz" or entry["url"] != expected:
        raise problem("artifact")
    return artifact, expected, key


def allow_download(url, hosts):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in hosts
            or parsed.netloc != parsed.hostname):
        raise problem("download-host")


class PinnedDownload(check.HttpsRedirect):
    """Supply the fixed artifact URL while retaining the checker's resume and SHA-256 handling."""

    def __init__(self, url, hosts):
        self.url = url
        self.hosts = hosts
        allow_download(url, hosts)
        self.opener = build_opener(ProxyHandler({}), self)

    def open(self, request, timeout):
        return self.opener.open(Request(self.url, headers=dict(request.header_items())), timeout=timeout)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allow_download(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def require_owned_file(path, metadata, *, links=1):
    if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
            or metadata.st_nlink != links or metadata.st_mode & 0o022):
        raise problem("model-file", file=path.name)


def check_partial(target):
    part = target.with_name(target.name + ".part")
    try:
        metadata = part.lstat()
    except FileNotFoundError:
        return
    if metadata.st_nlink == 1:
        require_owned_file(part, metadata)
        return
    with suppress(FileNotFoundError):
        final = target.lstat()
        # A previous fetch can be interrupted between publishing and unlinking .part.
        # With both names accounted for here, remove the alias before verifying the target.
        if metadata.st_nlink == 2 and os.path.samestat(metadata, final):
            require_owned_file(target, final, links=2)
            part.unlink()
            return
    raise problem("partial-link", file=part.name)


def download_files(folder, profile, *, create=False):
    for name, artifact, url, kind in local_artifacts(profile):
        directory = model_folder(folder, name, create=True) if create else folder / name
        yield directory, artifact, url, kind
    if profile.get("radeon_check"):
        yield folder, *runtime_artifact()
    if profile.get("daily_run"):
        yield folder, *runtime_artifact(profile["daily_run"]["runtime"])


def require_download_space(folder, profile, remaining):
    helper = profile["disk_space"]["helper"]
    required = remaining + helper["total_bytes"] - helper["download_bytes"]
    if shutil.disk_usage(folder).free < required:
        shown_gb = -(-required // 10_000_000) / 100
        raise problem("disk-space", size=f"{shown_gb:.2f}")


def make_read_only(path):
    # Never chmod through a link to a file outside the chosen folder.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        metadata = os.fstat(handle.fileno())
        require_owned_file(path, metadata)
        if stat.S_IMODE(metadata.st_mode) != 0o400:
            os.fchmod(handle.fileno(), 0o400)


def download(folder, profile):
    files = list(download_files(folder, profile, create=True))
    with ExitStack() as locks:
        for directory in sorted({directory for directory, *_ in files} - {folder}):
            locks.enter_context(check.model_lock(directory, True, create=False))
        remaining = 0
        for directory, artifact, _, _ in files:
            target = directory / artifact.name
            try:
                check_partial(target)
                with suppress(FileNotFoundError):
                    require_owned_file(target, target.lstat())
                size = check.file_size(target)
                source = target if size is not None else target.with_name(target.name + ".part")
                if size is None:
                    size = check.file_size(source) or 0
                    remaining += artifact.size - size
                if size > artifact.size or (source == target and size != artifact.size):
                    raise check.CheckError("part-size", COPY["errors"]["part-size"], filename=source.name)
            except check.CheckError as exc:
                if exc.code == "model-file" and not exc.filename:
                    exc.filename = target.name
                print(COPY["terminal"]["file"].format(file=exc.filename or artifact.name),
                      file=sys.stderr, flush=True)
                raise
        require_download_space(folder, profile, remaining)
        for directory, artifact, url, kind in files:
            print(COPY["terminal"]["checking"].format(file=artifact.name), file=sys.stderr, flush=True)
            target = directory / artifact.name
            partial = False
            try:
                partial = check.file_size(target) is None
                with redirect_stderr(io.StringIO()):
                    check.fetch_file(directory, artifact, PinnedDownload(url, DATA["download_hosts"][kind]),
                                     private_partial=True)
                make_read_only(target)
            except check.CheckError as exc:
                if exc.code in {"part-size", "part-hash", "model-file", "partial-link"} and not exc.filename:
                    exc.filename = target.name + (".part" if partial else "")
                print(COPY["terminal"]["file"].format(file=exc.filename or artifact.name),
                      file=sys.stderr, flush=True)
                raise


def unpack_runtime(archive, staging, dirname):
    """Accept the release's flat directory, regular files and internal library symlinks."""
    root = staging / dirname
    root.mkdir(mode=0o700)
    with tarfile.open(archive, "r:gz") as package:
        members = {}
        for member in package:
            parts = PurePosixPath(member.name).parts
            if (parts == (dirname,) and member.isdir() and member.name == dirname):
                continue
            if (len(parts) != 2 or parts[0] != dirname or member.name != "/".join(parts)
                    or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", parts[1])
                    or parts[1] in members or not (member.isfile() or member.issym())
                    or (member.issym() and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", member.linkname))):
                raise problem("runtime-archive")
            members[parts[1]] = member
        for required in ("llama-server", "libggml-vulkan.so"):
            if required not in members or not members[required].isfile():
                raise problem("runtime-archive")
        extracted_bytes = sum(member.size for member in members.values() if member.isfile())
        if shutil.disk_usage(staging).free < extracted_bytes:
            raise problem("disk-space", size=f"{extracted_bytes / 1e9:.2f}")
        for name, member in members.items():
            dest = root / name
            if member.issym():
                dest.symlink_to(member.linkname)
            else:
                with package.extractfile(member) as original, dest.open("xb") as extracted:
                    shutil.copyfileobj(original, extracted)
                dest.chmod(0o700 if member.mode & 0o111 else 0o600)
        for link in root.iterdir():
            if link.is_symlink() and (link.resolve(strict=True).parent != root or not link.is_file()):
                raise problem("runtime-archive")
    return root / "llama-server"


@contextmanager
def worker_server(command, env):
    # This process stays in the worker's group, including while the worker is stopped.
    with tempfile.TemporaryFile(dir=env["TMPDIR"]) as logs:
        process = None
        try:
            with check.defer_signals():
                process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                           stdout=logs, stderr=subprocess.STDOUT)
            yield process, logs
        finally:
            if process is not None:
                with check.defer_signals():
                    process.terminate()
                    try:
                        process.wait(timeout=check.TERM_GRACE_S)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=check.KILL_GRACE_S)


def verify_artifact(path, artifact):
    try:
        with suppress(FileNotFoundError):
            require_owned_file(path, path.lstat())
        check.verify_file(path, artifact)
        make_read_only(path)
    except check.CheckError as exc:
        exc.filename = path.name
        print(COPY["terminal"]["file"].format(file=path.name), file=sys.stderr, flush=True)
        raise


def prepare_runtime(folder, staging, key):
    artifact, _, _ = runtime_artifact(key)
    archive = folder / artifact.name
    verify_artifact(archive, artifact)
    return unpack_runtime(archive, staging, artifact.name.split("-bin-", 1)[0])


def self_test(folder, profile, staging):
    models = model_folder(folder, profile["radeon_check"]["model_dir"])
    paths = [models / artifact.name for artifact in check.TEXT]
    for path in paths:
        with suppress(FileNotFoundError):
            require_owned_file(path, path.lstat())
    runtime = prepare_runtime(folder, staging, "self_test_runtime")
    report_file = staging / "qwen4-self-test.json"
    emit("starting")
    output = io.StringIO()

    def own_verified_server(command, env):
        # The checker has verified each model before asking us to start its server.
        for path in paths:
            make_read_only(path)
        return worker_server(command, env)

    with redirect_stdout(output), redirect_stderr(output):
        status = check.main(["--self-test", "--llama-server", str(runtime),
                             "--model-dir", str(models), "--json", str(report_file)],
                            server_owner=own_verified_server)
    if not report_file.is_file():
        raise problem("interrupted" if status and "reason=interrupted" in output.getvalue() else "operation")
    published = folder / f"qwen4-self-test-{secrets.token_hex(8)}.json"
    os.link(report_file, published)
    print(COPY["terminal"]["report"].format(file=published.name), file=sys.stderr, flush=True)
    report = json.loads(report_file.read_text())
    if status != 0 or report["status"] != "PASS":
        if failure := output.getvalue():
            print(failure, file=sys.stderr, end="", flush=True)
        raise check.CheckError(report.get("reason", "operation"), report.get("diagnostic", ""),
                               filename=report.get("file"))
    emit("passed", gpu=report["gpu"], tok_s=round(report["warm"]["decode_tps"], 2))


def daily_run(folder, profile, staging):
    try:
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((LOOPBACK, DAILY_PORT))
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise problem("daily-port") from exc
        raise

    settings = profile["daily_run"]
    key = settings["runtime"]
    runtime = prepare_runtime(folder, staging, key)
    models = {artifact.name: (folder / directory / artifact.name, artifact)
              for directory, artifact, *_ in local_artifacts(profile)}
    for path, artifact in models.values():
        verify_artifact(path, artifact)
    env = check.child_env()
    build = DATA[key]["build"]
    output = check.run_probe([str(runtime), "--version"], env)
    number, commit = build[1:].split("-", 1)
    if not re.search(rf"\bbuild\s+{number},\s+commit\s+{commit}\b", output, re.I):
        raise problem("runtime-version")
    check.vulkan_preflight(env)
    check.memory_gate(check.host_info(), sum(artifact.size for _, artifact in models.values()))
    api_key = secrets.token_urlsafe(24)
    env["LLAMA_API_KEY"] = api_key
    command = shlex.split(profile["command"].replace("\\\n", ""))
    command[0] = str(runtime)
    for flag in ("-m", "--spec-draft-model"):
        index = command.index(flag) + 1
        command[index] = str(models[Path(command[index]).name][0])
    alias = command[command.index("--alias") + 1]
    ctx = profile["context_tokens"]["value"]
    port_index = command.index("--port") + 1
    target = Path(command[command.index("-m") + 1])
    draft = Path(command[command.index("--spec-draft-model") + 1])

    def for_port(port):
        args = command.copy()
        args[port_index] = str(port)
        return [*args, "--verbosity", "4"]

    emit("starting")
    try:
        with ExitStack() as server:
            with check.deadline(900) as done:
                port, log, logs, _, process = server.enter_context(
                    check.ready_llama(str(runtime), staging, DAILY_PORT, True, env,
                                      server_owner=worker_server, command_for_port=for_port))
                check.llama_gpu(log, target.parent, target_name=target.name, draft_path=draft)
                address = LOOPBACK, port
                props = check.api_json(address, "/props", api_key=api_key)
                if (props.get("model_alias") != alias or props.get("total_slots") != 1
                        or check.field(props, "default_generation_settings").get("n_ctx") != ctx):
                    raise problem("context")
                if check.meminfo().get("MemAvailable", 0) < 8 * check.GIB:
                    raise problem("memory")
                reply = check.chat(address, "llamacpp", settings["prompt"], check.OUTPUT_TOKENS,
                                   api_key, llama_alias=alias, chat_template_kwargs={"enable_thinking": False})
                gpu = check.llama_gpu(check.read_log(logs), target.parent, target_name=target.name, draft_path=draft)
                if process.poll() is not None or reply.text.strip() != settings["expected_answer"]:
                    raise problem("first-answer")
                key_file = staging / "api-key"
                with os.fdopen(os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as key:
                    key.write(api_key)
                done()
            emit("running", url=f"http://{LOOPBACK}:{port}", port=port,
                 api_key_file=str(key_file), answer=reply.text, gpu=gpu)
            process.wait()
            raise problem("daily-exit")
    except check.CheckError as exc:
        if exc.code == "port":
            raise problem("daily-port") from exc
        raise


def emit(phase, **details):
    print(json.dumps({"phase": phase, **details}), flush=True)


def run_worker(action, folder, profile, staging):
    try:
        safe_folder(folder)
        safe_folder(staging)
        emit("downloading" if action == "download" else "verifying-start")
        with check.model_lock(folder, True, create=False):
            if action == "download":
                download(folder, profile)
                emit("verified")
            elif action == "start":
                self_test(folder, profile, staging)
            else:
                with ExitStack() as locks:
                    for directory in sorted(set(profile["artifact_dirs"].values())):
                        model_dir = model_folder(folder, directory)
                        locks.enter_context(check.model_lock(model_dir, False))
                    daily_run(folder, profile, staging)
    except check.CheckError as exc:
        print(terminal_error(exc), file=sys.stderr, flush=True)
        details = {"file": exc.filename} if exc.filename else {}
        emit("error", code=exc.code, **details)
        return 1
    except (OSError, ValueError, RuntimeError, tarfile.TarError, subprocess.SubprocessError):
        print(problem("operation"), file=sys.stderr, flush=True)
        emit("error", code="operation")
        return 1
    except KeyboardInterrupt:
        return 1
    return 0


def adopt_workers():
    # Reap orphaned members of our job group if its worker has to be killed.
    if ctypes.CDLL(None, use_errno=True).prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0):
        raise OSError(ctypes.get_errno(), "prctl")


class Job:
    def __init__(self, action, folder, profile, ram, goal):
        self.action = action
        self.profile = profile
        self.ram = ram
        self.goal = goal
        self.recorded_verification = False
        self.staging = Path(tempfile.mkdtemp(prefix=JOB_PREFIX, dir=folder))
        self.events = None
        try:
            self.events = tempfile.TemporaryFile(dir=self.staging)
            self.process = subprocess.Popen(
                [sys.executable, "-E", "-s", "-B", __file__, "--folder", str(folder), "--worker",
                 action, profile, self.staging.name],
                stdin=subprocess.DEVNULL, stdout=self.events, start_new_session=True,
                cwd=self.staging, env=job_env(self.staging, os.environ),
            )
        except BaseException:
            if self.events is not None:
                self.events.close()
            shutil.rmtree(self.staging)
            raise

    def exited(self):
        return os.waitid(os.P_PID, self.process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None

    def snapshot(self):
        exited = self.exited()
        data = check.read_log(self.events)
        events = data[:data.rfind("\n") + 1].splitlines()
        default_phase = "downloading" if self.action == "download" else "verifying-start"
        update = json.loads(events[-1]) if events else {"phase": default_phase}
        if exited and update.get("phase") not in {"verified", "passed", "error"}:
            update = {"phase": "error", "code": "operation"}
        return {"busy": not exited, "profile": self.profile, "ram": self.ram, "goal": self.goal,
                "action": self.action, **update}

    def close(self):
        pid = self.process.pid
        if self.process.returncode is None:
            # Leave the group leader unreaped until after the group signal, so its ID
            # cannot be reused even if the worker has already exited.
            with suppress(ProcessLookupError):
                os.kill(pid, signal.SIGTERM)
            end = time.monotonic() + 2
            while not self.exited() and time.monotonic() < end:
                time.sleep(0.025)
            with suppress(ProcessLookupError):
                os.killpg(pid, signal.SIGKILL)
            self.process.wait(timeout=2)
        end = time.monotonic() + 2
        while True:
            try:
                child, _ = os.waitpid(-pid, os.WNOHANG)
            except ChildProcessError:
                break
            if not child:
                if time.monotonic() >= end:
                    raise problem("cleanup")
                time.sleep(0.025)
        self.events.close()
        shutil.rmtree(self.staging)


class Wizard:
    def __init__(self, folder, machine):
        self.folder = folder
        self.machine = machine
        self.guard = Lock()
        self.job = None
        self.last = {"phase": "idle", "busy": False}
        self.verified = {}
        self.closing = False

    def state(self):
        if self.job is None:
            return self.last
        job = self.job
        update = job.snapshot()
        profile = PROFILES[job.profile]
        if not job.recorded_verification and update["phase"] in {"verified", "passed", "running"}:
            available = self.available_files(profile)
            required = self.required_files(profile).get(job.action, available)
            self.verified.setdefault(job.profile, {}).update(
                {name: available[name] for name in required if name in available})
            job.recorded_verification = True
        if not update["busy"]:
            self.job.close()
            self.job = None
            self.last = update
        elif update.get("phase") == "downloading" and self.download_complete():
            update["phase"] = "checking"
        return update

    def download_complete(self):
        profile = PROFILES[self.job.profile]
        try:
            for folder, artifact, *_ in download_files(self.folder, profile):
                paths = [folder / artifact.name, folder / (artifact.name + ".part")]
                if all(check.file_size(path) != artifact.size for path in paths):
                    return False
        except check.CheckError:
            return False
        return True

    def available_files(self, profile):
        available = {}
        for folder, artifact, *_ in download_files(self.folder, profile):
            path = folder / artifact.name
            try:
                safe_folder(folder)
                metadata = path.lstat()
                if stat.S_ISREG(metadata.st_mode) and metadata.st_size == artifact.size:
                    available[artifact.name] = (metadata.st_dev, metadata.st_ino, metadata.st_size,
                                                metadata.st_mtime_ns, metadata.st_ctime_ns)
            except (OSError, check.CheckError):
                continue
        return available

    @staticmethod
    def required_files(profile):
        required = {}
        if profile.get("radeon_check"):
            required["start"] = {DATA["self_test_runtime"]["name"], *(item.name for item in check.TEXT)}
        if daily := profile.get("daily_run"):
            required["daily"] = {DATA[daily["runtime"]]["name"], *profile["artifacts"]}
        return required

    def ready_actions(self, inventories):
        """Report which starts have their files. The worker still verifies them."""
        return {
            name: [action for action, files in self.required_files(PROFILES[name]).items()
                   if files <= available.keys()]
            for name, available in inventories.items()
        }

    def status(self, state):
        inventories = {name: self.available_files(profile) for name, profile in PROFILES.items()
                       if profile["backend"] == "llamacpp"}
        ready = self.ready_actions(inventories)
        verified = [name for name, available in inventories.items()
                    if ready[name] and len(ready[name]) == len(self.required_files(PROFILES[name]))
                    and self.verified.get(name) == available]
        return {**state, "ready_actions": ready, "verified_profiles": verified}

    def action(self, action, body):
        with self.guard:
            current = self.state()
            if self.closing:
                return 409, current
            if action in {"pause", "stop"}:
                allowed = {"download"} if action == "pause" else START_ACTIONS
                if self.job is None or self.job.action not in allowed:
                    return 409, current
                job = self.job
                job.close()
                self.job = None
                self.last = {"phase": "paused" if action == "pause" else "stopped", "busy": False,
                             "profile": job.profile, "ram": job.ram, "goal": job.goal, "action": job.action}
                return 200, self.last
            profile = plan(body.get("ram"), body.get("goal"))
            if (not self.machine["gpu"] or body.get("ram") not in DATA["linux_check_supported_ram"]
                    or profile is None or PROFILES[profile]["backend"] != "llamacpp"):
                return 422, {"phase": "error", "code": "unsupported"}
            if action in START_ACTIONS and not PROFILES[profile].get(START_ACTIONS[action]):
                return 422, {"phase": "error", "code": "unsupported"}
            if current["busy"]:
                return 409, {**current, "notice": "daily-busy"} if action == "daily" else current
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
            content = (ASSETS / file).read_bytes()
            if route == "":
                content = re.sub(rb"\{copy:(\w+)\}", lambda match: escape(COPY[match[1].decode()]).encode(), content)
            self.send(200, content, mime)
        elif route == "setup":
            self.json(200, {"data": DATA, "copy": COPY, "machine": self.server.wizard.machine})
        elif route == "state":
            with self.server.wizard.guard:
                wizard = self.server.wizard
                result = wizard.status(wizard.state())
            self.json(200, result)
        else:
            self.send(404)

    def do_POST(self):
        route = self.route(post=True)
        if route is None:
            return
        if route not in {"start", "daily", "download", "stop", "pause"}:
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
        except (OSError, check.CheckError, subprocess.SubprocessError) as exc:
            code = exc.code if isinstance(exc, check.CheckError) else "operation"
            print(terminal_error(exc), file=sys.stderr, flush=True)
            status, state = 500, {"phase": "error", "code": code}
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
    error = None
    try:
        with tempfile.TemporaryDirectory(prefix=JOB_PREFIX, dir=folder) as temp:
            gpu = check.vulkan_preflight(job_env(Path(temp), check.child_env()))["deviceName"]
    except check.CheckError:
        gpu = None
        if shutil.which("vulkaninfo") is None:
            error = "vulkaninfo-missing"
    return {"gpu": gpu, "error": error, "ram_gib": host["ram_gib"], "os": host["os"],
            "free_gb": round(shutil.disk_usage(folder).free / 1e9, 1), "folder": str(folder)}


def main():
    parser = argparse.ArgumentParser(description=COPY["cli_description"])
    parser.add_argument("--folder", required=True, type=Path, help=COPY["cli_folder"])
    parser.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info < (3, 10):
        parser.error(COPY["linux_only"])
    folder = args.folder.expanduser().absolute()
    if ".." in folder.parts:
        parser.error(COPY["cli_folder"])
    if args.worker:
        action, profile_id, job_name = args.worker
        profile = PROFILES.get(profile_id)
        if (re.fullmatch(r"\.qwen4-job-[a-zA-Z0-9_]+", job_name)
                and profile and profile["backend"] == "llamacpp"
                and (action == "download" or action in START_ACTIONS and profile.get(START_ACTIONS[action]))):
            def interrupt(*_):
                raise KeyboardInterrupt

            signal.signal(signal.SIGTERM, interrupt)
            return run_worker(action, folder, profile, folder / job_name)
        return 2
    try:
        safe_folder(folder, create=True)
        for name in sorted({directory for profile in PROFILES.values()
                            for directory in profile.get("artifact_dirs", {}).values()}):
            try:
                (folder / name).lstat()
            except FileNotFoundError:
                model_folder(folder, name, create=True)
        adopt_workers()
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
    except (OSError, check.CheckError, subprocess.SubprocessError) as exc:
        print(COPY["cli_error"], file=sys.stderr)
        print(terminal_error(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
