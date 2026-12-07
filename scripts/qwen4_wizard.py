#!/usr/bin/env python3
"""Serve the local Qwen4 setup helper and own its download and inference jobs."""

from __future__ import annotations

import argparse
from contextlib import nullcontext, redirect_stdout, suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
from threading import Lock
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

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


def plan(ram, goal):
    if not isinstance(ram, str) or ram not in DATA["ram"]:
        return None
    if not isinstance(goal, str) or goal not in DATA["goals"]:
        return None
    profile = DATA["ram"][ram]["profile"]
    if profile == "by-goal":
        return next(item["id"] for item in DATA["recipes"] if item["goal"] == goal)
    return profile


def safe_folder(folder, *, create=False):
    """Require a private work directory and ancestors other users cannot replace."""
    for parent in reversed(folder.parents):
        if create:
            parent.mkdir(mode=0o700, exist_ok=True)
        mode = parent.lstat()
        if (not stat.S_ISDIR(mode.st_mode) or mode.st_uid not in {0, os.getuid()}
                or (mode.st_mode & 0o022 and not mode.st_mode & stat.S_ISVTX)):
            raise check.CheckError("folder", "Choose a directory below ancestors you can trust.")
    if create:
        folder.mkdir(mode=0o700, exist_ok=True)
    mode = folder.lstat()
    if not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o077:
        raise check.CheckError("folder", "Use a new folder or an existing folder you own with mode 0700.")
    return folder


def model_folder(folder, name, *, create=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise check.CheckError("artifact", "The recipe must use a plain model subdirectory name.")
    return safe_folder(folder / name, create=create)


def pinned_artifact(entry):
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", entry["name"])
            or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
            or type(entry["bytes"]) is not int or entry["bytes"] <= 0):
        raise check.CheckError("artifact", "The recipe does not contain a valid artifact pin.")
    return check.Artifact(entry["name"], entry["bytes"], entry["sha256"])


def local_artifacts(profile):
    for name in profile["artifacts"]:
        entry = DATA["artifacts"][name]
        artifact = pinned_artifact(entry)
        expected = f"https://huggingface.co/{check.REPO}/resolve/{check.REVISION}/{name}"
        if artifact.name != name or entry["url"] != expected or not name.endswith(".gguf"):
            raise check.CheckError("artifact", "The recipe does not contain a pinned GGUF artifact.")
        yield profile["artifact_dirs"][name], artifact, entry["url"], "gguf"


def runtime_artifact():
    entry = DATA["self_test_runtime"]
    artifact = pinned_artifact(entry)
    release = check.LLAMA_BUILD.split("-", 1)[0]
    expected = f"https://github.com/ggml-org/llama.cpp/releases/download/{release}/{artifact.name}"
    if artifact.name != f"llama-{release}-bin-ubuntu-vulkan-x64.tar.gz" or entry["url"] != expected:
        raise check.CheckError("artifact", "The self-test must use the official pinned Vulkan archive.")
    return artifact, expected, "self_test_runtime"


def allow_download(url, hosts):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in hosts
            or parsed.netloc != parsed.hostname):
        raise check.CheckError("download-host", "The download URL is outside the configured HTTPS hosts.")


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


def check_partial(path):
    if check.file_size(path) is not None and path.lstat().st_nlink != 1:
        raise check.CheckError("partial-link", f"{path.name} must not be a hard link.")


def download(folder, profile):
    files = [(model_folder(folder, name, create=True), artifact, url, kind)
             for name, artifact, url, kind in local_artifacts(profile)]
    if profile.get("radeon_check"):
        files.append((folder, *runtime_artifact()))
    remaining = 0
    for directory, artifact, _, _ in files:
        target = directory / artifact.name
        partial = target.with_name(target.name + ".part")
        check_partial(partial)
        if check.file_size(target) is None:
            remaining += max(0, artifact.size - (check.file_size(partial) or 0))
    if remaining and shutil.disk_usage(folder).free < remaining + 2 * check.GIB:
        raise check.CheckError("disk", "Allow space for the remaining downloads plus 2 GiB spare.")
    for directory, artifact, url, kind in files:
        with check.model_lock(directory, True) if directory != folder else nullcontext():
            check_partial(directory / (artifact.name + ".part"))
            check.progress(f"Checking SHA-256: {artifact.name}")
            check.fetch_file(directory, artifact, PinnedDownload(url, DATA["download_hosts"][kind]))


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
                raise check.CheckError("runtime-archive", "The Vulkan archive contains an unsafe entry.")
            members[parts[1]] = member
        for required in ("llama-server", "libggml-vulkan.so"):
            if required not in members or not members[required].isfile():
                raise check.CheckError("runtime-archive", "The archive is missing the executable or Vulkan library.")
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
                raise check.CheckError("runtime-archive", "The Vulkan archive contains an invalid library link.")
    return root / "llama-server"


def stage_model(source, destination):
    # A replacement of the original path cannot change this job's private name.
    before = source.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise check.CheckError("model-file", f"{source.name} must be a regular file.")
    os.link(source, destination, follow_symlinks=False)
    if not os.path.samestat(before, destination.lstat()):
        raise check.CheckError("model-file", f"{source.name} changed while preparing the model.")


def self_test(folder, profile):
    model = model_folder(folder, profile["radeon_check"]["model_dir"])
    for item in check.TEXT:
        if check.file_size(model / item.name) is None:
            raise check.CheckError("missing-part", f"Missing {item.name}.")
    artifact, _, _ = runtime_artifact()
    cached = folder / artifact.name
    size = check.file_size(cached)
    if size is None:
        raise check.CheckError("missing-part", f"Missing {artifact.name}.")
    if size != artifact.size:
        raise check.CheckError("part-size", f"Wrong size for {artifact.name}.")
    with check.model_lock(model, False), tempfile.TemporaryDirectory(prefix=".qwen4-check-", dir=folder) as temp:
        staging = Path(temp)
        archive = staging / artifact.name
        with os.fdopen(os.open(cached, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as download_file:
            if not stat.S_ISREG(os.fstat(download_file.fileno()).st_mode):
                raise check.CheckError("runtime-archive", "The Vulkan archive must be a regular file.")
            with archive.open("xb") as output:
                shutil.copyfileobj(download_file, output)
        check.verify_file(archive, artifact)
        runtime = unpack_runtime(archive, staging, artifact.name.split("-bin-", 1)[0])
        for item in check.TEXT:
            stage_model(model / item.name, staging / item.name)
        report_file = folder / f"qwen4-self-test-{secrets.token_hex(8)}.json"
        emit("starting")
        with redirect_stdout(sys.stderr):
            status = check.main(["--self-test", "--llama-server", str(runtime),
                                 "--model-dir", str(staging), "--json", str(report_file)])
        if not report_file.is_file():
            raise check.CheckError("operation", "The Radeon check did not leave a report.")
        report = json.loads(report_file.read_text())
        if status != 0 or report["status"] != "PASS":
            raise check.CheckError(report.get("reason", "operation"), "The Radeon check failed. See the terminal.")
        emit("passed", gpu=report["gpu"], tok_s=round(report["warm"]["decode_tps"], 2))


def emit(phase, **details):
    print(json.dumps({"phase": phase, **details}), flush=True)


def run_worker(action, folder, profile):
    try:
        safe_folder(folder)
        emit("downloading" if action == "download" else "verifying-start")
        with check.model_lock(folder, True):
            if action == "download":
                download(folder, profile)
                emit("verified")
            else:
                self_test(folder, profile)
    except check.CheckError as exc:
        print(str(exc), file=sys.stderr, flush=True)
        emit("error", code=exc.code)
        return 1
    except (OSError, ValueError, RuntimeError, tarfile.TarError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr, flush=True)
        emit("error", code="operation")
        return 1
    except KeyboardInterrupt:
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
                env={key: value for key, value in os.environ.items() if not key.startswith("LD_")},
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
        if exited and update.get("phase") not in {"verified", "passed", "error"}:
            update = {"phase": "error", "code": "operation"}
        return {"busy": not exited, "profile": self.profile, "ram": self.ram, "goal": self.goal, **update}

    def close(self):
        try:
            self.process.terminate()
            try:
                # The checker owns a separate server group and handles SIGTERM itself.
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                check.terminate_group(self.process)
        finally:
            self.events.close()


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
        if not update["busy"]:
            self.job.close()
            self.job = None
            self.last = update
        elif update.get("phase") == "downloading" and self.download_complete():
            update["phase"] = "checking"
        return update

    def download_complete(self):
        profile = PROFILES[self.job.profile]
        files = [(self.folder / name, artifact) for name, artifact, _, _ in local_artifacts(profile)]
        if profile.get("radeon_check"):
            files.append((self.folder, runtime_artifact()[0]))
        try:
            for folder, artifact in files:
                paths = [folder / artifact.name, folder / (artifact.name + ".part")]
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
            if action == "start" and not PROFILES[profile].get("radeon_check"):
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
            self.json(200, {"data": DATA, "copy": COPY, "machine": self.server.wizard.machine})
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
            "free_gb": round(shutil.disk_usage(folder).free / 1e9, 1), "folder": str(folder)}


def main():
    parser = argparse.ArgumentParser(description=COPY["cli_description"])
    parser.add_argument("--folder", required=True, type=Path, help=COPY["cli_folder"])
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info < (3, 10):
        parser.error(COPY["linux_only"])
    folder = args.folder.expanduser().absolute()
    if ".." in folder.parts:
        parser.error(COPY["cli_folder"])
    if args.worker:
        action, profile_id = args.worker
        profile = PROFILES.get(profile_id)
        if (profile and profile["backend"] == "llamacpp"
                and (action == "download" or action == "start" and profile.get("radeon_check"))):
            def interrupt(*_):
                raise KeyboardInterrupt

            signal.signal(signal.SIGTERM, interrupt)
            return run_worker(action, folder, profile)
        return 2
    try:
        safe_folder(folder, create=True)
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
