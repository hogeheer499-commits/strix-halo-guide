#!/usr/bin/env python3
"""Verify a pinned Qwen4 download and run a local Strix Halo text self-test."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import http.client
import io
import json
import math
import os
from pathlib import Path
import platform
from random import SystemRandom
import re
import secrets
import shutil
import signal
import stat
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

if sys.platform == "linux":
    import fcntl


GIB = 1024**3
CHUNK = 1024**2
REPO = "ggml-org/Qwen4-35B-A3B-GGUF"
REVISION = "06c1bf24df22f0045948928730f4ac8169a81f30"
LLAMA_BUILD = "b12992-a274a3948"
LLAMA_ALIAS = "qwen4-check"
OLLAMA_TAG = "qwen4:35b-a3b"
OLLAMA_LOCAL = f"{OLLAMA_TAG}:local"
OLLAMA_MINIMUM = (0, 40, 21)
CTX = 2048
OUTPUT_TOKENS = 128
WARM_SAMPLES = 3
EXCLUDED_LLAMA_PORTS = frozenset({11434, 11435, 18499, 18620})
AUTO_LLAMA_PORTS = tuple(port for port in range(49152, 65536) if port not in EXCLUDED_LLAMA_PORTS)
AUTO_PORT_ATTEMPTS = 5
TERM_GRACE_S = 1.0
KILL_GRACE_S = 1.0
MAX_SERVER_LOG = 16 * CHUNK
SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGALRM) if sys.platform == "linux" else ()
RADEON_8060S = re.compile(r"\b8060S\b", re.I)


@dataclass(frozen=True)
class Artifact:
    name: str
    size: int
    sha256: str


TEXT = (
    Artifact("Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf", 10_948_032,
             "3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c"),
    Artifact("Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf", 27_989_660_224,
             "5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634"),
    Artifact("Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf", 4_897_230_240,
             "70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7"),
)
MTP = Artifact("mtp-Qwen4-35B-A3B-Q8_0.gguf", 2_006_806_176,
               "665a2bdff3350c3fece326cb27c93d181ef1a24eeaf7490cc07b9127714ab0e4")

CODE_PROMPT = "Test note: delivery on Tuesday, 18 boxes, code LIMOEN-47. Reply with the code only."
EXTRACTION_PROMPT = (
    'Fictional delivery note: On 2031-07-14, the depot received 27 crates of blue pebbles. '
    'The clerk signed the receipt. Return exactly one JSON object with keys "date", "crates", '
    'and "carrier". Include each requested key once and use null for missing information. '
    'Use an ISO date and an integer crate count. Return one JSON object. You may wrap it '
    'in a single Markdown code block that opens with three backticks and the lowercase tag json. '
    'Put the closing fence on its own line. Return no other text.'
)
SPEED_PROMPT = (
    "Copy the following fictional depot record exactly, one line per entry, starting at "
    "entry 01. Output only the record, no introduction or Markdown.\n\n"
    + "\n".join(
        f"{i:02d}. Depot staff counted {i + 11} wooden trays with blue labels, "
        "checked the paper seal, and returned each tray to the north shelf."
        for i in range(1, 17)
    )
)


class CheckError(Exception):
    """A failure with an actionable diagnostic and a safe result code."""

    def __init__(self, code: str, message: str, *, filename: str | None = None):
        super().__init__(message)
        self.code = code
        self.filename = filename


class ApiError(CheckError):
    def __init__(self, path: str, status: int = 0):
        self.status = status
        detail = f"returned HTTP {status}" if status else "could not be reached or stopped replying"
        super().__init__("local-api", f"The local API at {path} {detail}.")


def progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def meminfo() -> dict[str, int]:
    return {
        name: int(value.split()[0]) * 1024
        for line in Path("/proc/meminfo").read_text().splitlines()
        for name, value in [line.split(":", 1)]
        if name in {"MemTotal", "MemAvailable"}
    }


def host_info(installed_ram_gb: int | None = None) -> dict:
    try:
        os_release = platform.freedesktop_os_release()
    except OSError:
        os_release = {}
    # A distro ID and numeric release are the only OS strings admitted to the result line.
    distro = os_release.get("ID", "")
    version = os_release.get("VERSION_ID", "")
    known_distros = {"arch", "bazzite", "debian", "endeavouros", "fedora", "linuxmint", "manjaro",
                     "nixos", "opensuse", "opensuse-leap", "opensuse-tumbleweed", "pop", "ubuntu"}
    os_label = distro if distro in known_distros else "linux"
    if re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){0,3}", version):
        os_label += f"-{version}"
    memory = meminfo()
    total = memory.get("MemTotal", 0) / GIB
    return {
        "os": os_label, "kernel": platform.release(), "ram_gib": round(total, 1),
        "ram_class": installed_ram_gb, "available_gib": round(memory.get("MemAvailable", 0) / GIB, 1),
    }


def memory_gate(host: dict, model_bytes: int, resident: bool = False) -> None:
    memory = meminfo()
    available = memory.get("MemAvailable", 0) / GIB
    required = 8 if resident else math.ceil(model_bytes / GIB + 12)
    visible = memory.get("MemTotal", host["ram_gib"] * GIB) / GIB
    if available < required or visible < 52:
        raise CheckError(
            "memory",
            f"Linux sees {visible:.1f} GiB total, with {available:.1f} GiB available. "
            f"This run needs at least 52 GiB visible and {required} GiB available. "
            "Firmware memory reserved for the iGPU can reduce both Linux readings. "
            "Close other workloads and check the iGPU reservation. 64 GB is untested.",
        )


@contextmanager
def model_lock(folder: Path, prepare: bool, *, create: bool = True):
    if prepare and create:
        folder.mkdir(parents=True, exist_ok=True)
    if not folder.is_dir():
        raise CheckError("missing-part", f"Missing {TEXT[0].name} in the model directory. Run --prepare first.")
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, (fcntl.LOCK_EX if prepare else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise CheckError("model-busy", "Another copy is using this model directory. Try again after it finishes.") from exc
        yield
    finally:
        os.close(fd)


def file_size(path: Path) -> int | None:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise CheckError("model-file", f"{path.name} must be a regular file in the model directory.")
    return path.stat().st_size if path.is_file() else None


def verify_file(path: Path, artifact: Artifact) -> None:
    size = file_size(path)
    if size is None:
        raise CheckError("missing-part", f"Missing {artifact.name}. Run --prepare and keep all GGUF parts in the same folder.")
    if size != artifact.size:
        raise CheckError("part-size", f"Wrong size for {path.name}. Move that file aside and run --prepare again.",
                         filename=path.name)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * CHUNK), b""):
            digest.update(block)
    if digest.hexdigest() != artifact.sha256:
        raise CheckError("part-hash", f"SHA-256 mismatch for {path.name}. Move that file aside and run --prepare again.",
                         filename=path.name)


class HttpsRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise CheckError("download", "The model download redirected to a non-HTTPS URL.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_file(folder: Path, artifact: Artifact, opener, *, private_partial: bool = False) -> None:
    target = folder / artifact.name
    if file_size(target) is not None:
        verify_file(target, artifact)
        return
    part = target.with_name(target.name + ".part")
    offset = file_size(part) or 0
    if offset > artifact.size:
        raise CheckError("part-size", f"Wrong size for {part.name}. Move that file aside and run --prepare again.")
    if offset < artifact.size:
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{artifact.name}"
        headers = {"Accept-Encoding": "identity"}
        if offset:
            headers["Range"] = f"bytes={offset}-"
        progress(f"Downloading {artifact.name} from byte {offset:,} of {artifact.size:,}.")
        try:
            with opener.open(Request(url, headers=headers), timeout=30) as response:
                range_expected = f"bytes {offset}-{artifact.size - 1}/{artifact.size}"
                if offset and (response.status != 206 or response.headers.get("Content-Range") != range_expected):
                    raise CheckError("download-range", f"The server could not resume {part.name} safely. "
                                     "Try again or move the partial file aside to restart it.")
                if not offset and response.status != 200:
                    raise CheckError("download", f"Unexpected response for {artifact.name}. Try --prepare again.")
                total = offset
                next_update = time.monotonic() + 15
                flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
                if private_partial:
                    flags |= os.O_NONBLOCK
                with os.fdopen(os.open(part, flags, 0o600), "ab") as handle:
                    if private_partial:
                        opened = os.fstat(handle.fileno())
                        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                                or opened.st_uid != os.getuid() or opened.st_size != offset):
                            raise CheckError("partial-link", part.name)
                    while block := response.read(CHUNK):
                        total += len(block)
                        if total > artifact.size:
                            raise CheckError("part-size", f"The download sent too much data for {part.name}.")
                        handle.write(block)
                        if time.monotonic() >= next_update:
                            progress(f"{artifact.name}: {total / GIB:.2f} / {artifact.size / GIB:.2f} GiB.")
                            next_update = time.monotonic() + 15
                    handle.flush()
                    os.fsync(handle.fileno())
        except (URLError, OSError, http.client.HTTPException) as exc:
            raise CheckError("download", f"Download interrupted for {artifact.name}. Rerun --prepare to resume.") from exc
        if total != artifact.size:
            raise CheckError("download", f"Download interrupted for {artifact.name}. Rerun --prepare to resume.")
    verify_file(part, artifact)
    # Publish only a complete verified file. A simultaneous non-cooperating writer wins.
    try:
        os.link(part, target)
    except FileExistsError as exc:
        raise CheckError("model-busy", f"{target.name} appeared during download. Verify it by rerunning --prepare.") from exc
    part.unlink()


def verify_models(folder: Path, artifacts: tuple[Artifact, ...], prepare: bool, report: dict) -> None:
    if prepare:
        remaining = 0
        for artifact in artifacts:
            target = folder / artifact.name
            size = file_size(target)
            if size is not None and size != artifact.size:
                raise CheckError("part-size", f"Wrong size for {target.name}. Move that file aside and run --prepare again.")
            if size is None:
                part = target.with_name(target.name + ".part")
                partial = file_size(part) or 0
                if partial > artifact.size:
                    raise CheckError("part-size", f"Wrong size for {part.name}. Move that file aside and run --prepare again.")
                remaining += artifact.size - partial
        free = shutil.disk_usage(folder).free
        progress(f"Disk: {free / GIB:.1f} GiB free, {remaining / GIB:.2f} GiB to download.")
        if remaining and free < remaining + 2 * GIB:
            raise CheckError("disk", f"Need {(remaining + 2 * GIB) / GIB:.2f} GiB free on the model volume "
                             f"including 2 GiB spare. Only {free / GIB:.2f} GiB is free. Choose another --model-dir.")
        opener = build_opener(HttpsRedirect())
    else:
        missing = [item.name for item in artifacts if file_size(folder / item.name) is None]
        if missing:
            raise CheckError("missing-part", "Missing: " + ", ".join(missing) + ". Run --prepare to fetch them.")
    files = report.setdefault("files", [])
    for artifact in artifacts:
        progress(f"Checking SHA-256: {artifact.name}")
        if prepare:
            fetch_file(folder, artifact, opener)
        else:
            verify_file(folder / artifact.name, artifact)
        files.append(asdict(artifact))


def child_env() -> dict[str, str]:
    env = {
        key: value for key, value in os.environ.items()
        if not key.startswith(("LLAMA_", "GGML_")) and key not in {"DISPLAY", "WAYLAND_DISPLAY"}
    }
    env["LC_ALL"] = "C"
    return env


def run_probe(command: list[str], env: dict[str, str]) -> str:
    try:
        result = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace", timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CheckError("runtime", f"Could not run {Path(command[0]).name}. Check the runtime installation.") from exc
    if result.returncode:
        raise CheckError("runtime", f"{Path(command[0]).name} failed. Check the runtime and its shared libraries.")
    return result.stdout


def llama_version(binary: str, env: dict[str, str]) -> str:
    runtime = shutil.which(os.path.expanduser(binary))
    if runtime is None:
        raise CheckError("runtime", "llama-server was not found. Use --llama-server with the official b12992 Vulkan binary.")
    output = run_probe([runtime, "--version"], env)
    match = re.search(r"build\s+(\d+),\s+commit\s+([0-9a-f]+)", output, re.I)
    if match is None or match[1] != "12992" or not match[2].lower().startswith("a274a3948"):
        raise CheckError("runtime-version", "Use the official llama.cpp b12992 Vulkan build (a274a3948). "
                         "Older builds can reject the Qwen4 architecture (qwen4exp, also called qwen4_moe).")
    if not Path(runtime).resolve().with_name("libggml-vulkan.so").is_file():
        raise CheckError("vulkan", "The b12992 executable is missing its Vulkan backend beside it. "
                         "Extract the complete official Vulkan archive and use its llama-server.")
    # Keep the executable path supplied by the caller, including a symlink.
    return str(Path(runtime).absolute())


def vulkan_devices(summary: str) -> list[dict[str, str]]:
    return [
        dict(re.findall(r"^\s*(\w+)\s*=\s*(.*?)\s*$", block, re.M))
        for block in re.split(r"^\s*GPU\d+:\s*$", summary, flags=re.M)[1:]
    ]


def vulkan_preflight(env: dict[str, str]) -> dict[str, str]:
    if shutil.which("vulkaninfo") is None:
        raise CheckError("vulkan", "vulkaninfo is missing. Install your Linux distribution's vulkan-tools and Mesa RADV packages.")
    command = ["vulkaninfo", "--summary"]

    def devices() -> list[dict[str, str]]:
        try:
            return vulkan_devices(run_probe(command, env))
        except CheckError as exc:
            raise CheckError("vulkan", "Vulkan enumeration failed. Check Mesa RADV and access to the AMD render device.") from exc

    def is_8060s(device: dict) -> bool:
        return (device.get("vendorID", "").lower() == "0x1002"
                and device.get("deviceType") == "PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU"
                and device.get("driverID") in {"DRIVER_ID_MESA_RADV", "VK_DRIVER_ID_MESA_RADV"}
                and RADEON_8060S.search(device.get("deviceName", "")) is not None)

    visible = devices()
    targets = [device for device in visible if is_8060s(device)]
    if len(targets) != 1:
        raise CheckError("vulkan", "Expected one AMD Radeon 8060S iGPU using Mesa RADV. "
                         "A generic Strix Halo or gfx1151 name cannot confirm the GPU model. "
                         "Check vulkaninfo --summary, render-device access and Vulkan driver selection.")
    non_cpu = [device for device in visible if device.get("deviceType") != "PHYSICAL_DEVICE_TYPE_CPU"]
    if len(non_cpu) != 1:
        device_id = targets[0].get("deviceID", "")
        if not re.fullmatch(r"0x[0-9a-fA-F]{4}", device_id):
            raise CheckError("vulkan", "Could not isolate the Strix Halo Vulkan device from the other GPUs.")
        env["DRI_PRIME"] = f"1002:{device_id[2:]}!"
        env.pop("MESA_VK_DEVICE_SELECT", None)
        isolated = [device for device in devices() if device.get("deviceType") != "PHYSICAL_DEVICE_TYPE_CPU"]
        if len(isolated) != 1 or not is_8060s(isolated[0]):
            raise CheckError("vulkan", "Could not isolate the Radeon 8060S RADV iGPU. Select it with Mesa DRI_PRIME and retry.")
    return {key: targets[0].get(key, "") for key in ("deviceName", "driverName", "driverInfo", "apiVersion")}


def llama_failure(log: str) -> CheckError | None:
    if re.search(r"\baddress already in use\b|\b(?:couldn.t|could not|failed to) bind (?:the )?"
                 r"(?:HTTP server socket|server socket|loopback (?:address|port))\b", log, re.I):
        return CheckError("port", "The requested loopback port is busy. Drop --port to let llama-server choose a free port.")
    if re.search(r"\b(?:fall(?:ing|en)? back|fell back|fall-back|fallback)\s+(?:to|on)\s+(?:the\s+)?CPU\b"
                 r"|\bCPU[- ]fallback\b", log, re.I):
        return CheckError("gpu-offload", "llama-server reported an explicit CPU fallback. Check Vulkan and the iGPU memory limit.")
    if re.search(r"unknown model arch|unrecognized model arch|unsupported architecture", log, re.I):
        return CheckError("runtime-version", "This llama-server does not recognize Qwen4 (qwen4exp/qwen4_moe). Use b12992 Vulkan.")
    if re.search(r"VK_ERROR_DEVICE_LOST|\bdevice lost\b", log, re.I):
        return CheckError("gpu-device-lost", "The Vulkan device stopped responding. End this run and check the RADV driver before retrying.")
    if re.search(r"out[-_ ]?of[-_ ]?(?:(?:device|host)[-_ ]?)?memory|failed to allocate|cannot allocate", log, re.I):
        return CheckError("gpu-memory", "The model could not allocate GPU/shared RAM. Free memory and check the iGPU memory limit.")
    if re.search(r"invalid device.*Vulkan0|unknown device.*Vulkan0|no Vulkan devices", log, re.I):
        return CheckError("vulkan", "llama-server cannot see the RADV Vulkan device. Use the official Vulkan build and check Mesa RADV.")
    return None


def llama_model_gpu(log: str, role: str) -> dict:
    selected = list(re.finditer(r"llama_prepare_model_devices: using device (\S+) \(([^\n]+)\)", log))
    if len(selected) != 1:
        raise CheckError("gpu-device", f"The log does not identify a single Vulkan device for the {role} model.")
    match = selected[0]
    device, raw_name = match.group(1), match.group(2)
    pci_match = re.match(r"^(.*)\)\s+\(([0-9a-fA-F]{4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-9a-fA-F])$", raw_name)
    name, pci_address = (pci_match.group(1), pci_match.group(2)) if pci_match else (raw_name, None)
    line_start = log.rfind("\n", 0, match.start()) + 1
    line_end = log.find("\n", match.end())
    device_line = log[line_start:(len(log) if line_end == -1 else line_end)].strip()
    if device != "Vulkan0" or "RADV" not in name.upper() or not RADEON_8060S.search(name):
        raise CheckError("gpu-device", f"The log does not identify a Radeon 8060S RADV iGPU for the {role} model.")
    offload = re.findall(r"\boffloaded (\d+)/(\d+) layers to GPU\b", log)
    if len(offload) != 1:
        raise CheckError("gpu-offload", f"The log does not identify the layer offload for the {role} model.")
    done, total = map(int, offload[0])
    if done != total or total <= 0:
        raise CheckError("gpu-offload", f"The log does not show full GPU layer offload for the {role} model. "
                         "Check the shared GPU memory limit and close other workloads.")
    buffers = [float(size) for size in re.findall(r"\bVulkan0\s+model buffer size\s*=\s*(\d+(?:\.\d+)?) MiB\b", log)]
    if not buffers or not all(math.isfinite(size) for size in buffers) or not any(size > 0 for size in buffers):
        raise CheckError("gpu-offload", f"The log does not show a positive Vulkan0 model buffer for the {role} model.")
    result = {"device": device, "device_name": name, "offloaded": done, "layers": total,
              "vulkan_model_buffers_mib": buffers, "device_line": device_line}
    if pci_address is not None:
        result["pci_address"] = pci_address
    return result


def llama_gpu(log: str, mtp_folder: Path | None = None, *, target_name: str = TEXT[0].name,
              draft_path: Path | None = None) -> dict:
    if failure := llama_failure(log):
        raise failure
    scope = "Full GPU layer offload reported by llama-server for Radeon 8060S RADV"
    if mtp_folder is None:
        return {"scope": scope, **llama_model_gpu(log, "target")}
    loads = list(re.finditer(r"\bloading (model|draft model) '([^\r\n]+)'\s*$", log, re.M))
    expected = [("model", str(mtp_folder / target_name)), ("draft model", str(draft_path or mtp_folder / MTP.name))]
    if [load.groups() for load in loads] != expected:
        raise CheckError("mtp", "The log does not identify separate loads of the verified target and MTP draft files.")
    target, draft = loads
    target_gpu = llama_model_gpu(log[target.end():draft.start()], "target")
    draft_gpu = llama_model_gpu(log[draft.end():], "MTP draft")
    if "adding speculative implementation 'draft-mtp'" not in log[draft.end():]:
        raise CheckError("mtp", "The log does not show the requested MTP implementation initialized.")
    return {"scope": scope, **target_gpu, "mtp_draft": draft_gpu}


def terminate_group(process: subprocess.Popen) -> None:
    # The group may outlive its leader. Only the group created by this script is signalled.
    for signum, grace in ((signal.SIGTERM, TERM_GRACE_S), (signal.SIGKILL, KILL_GRACE_S)):
        try:
            os.killpg(process.pid, signum)
        except ProcessLookupError:
            process.poll()
            return
        end = time.monotonic() + grace
        while time.monotonic() < end:
            process.poll()
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.025)
    raise CheckError("cleanup", "The owned llama-server group did not exit after SIGKILL. Check the local process and driver.")


@contextmanager
def defer_signals():
    pending: list[int] = []
    handlers = {signum: signal.signal(signum, lambda fired, _: pending.append(fired)) for signum in SIGNALS}
    try:
        yield
    finally:
        for signum, handler in handlers.items():
            signal.signal(signum, handler)
        if pending:
            os.kill(os.getpid(), pending[0])


@contextmanager
def own_server(command: list[str], env: dict[str, str]):
    process = None
    with tempfile.TemporaryFile() as logs:
        try:
            with defer_signals():
                process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                           stdout=logs, stderr=subprocess.STDOUT, start_new_session=True)
            yield process, logs
        finally:
            if process is not None:
                with defer_signals():
                    terminate_group(process)


def read_log(logs) -> str:
    # pread keeps the child writer's shared file position intact.
    size = os.fstat(logs.fileno()).st_size
    if size > MAX_SERVER_LOG:
        raise CheckError("server-log", "The owned server log exceeded the verification limit. Check llama-server diagnostics.")
    return os.pread(logs.fileno(), size, 0).decode("utf-8", errors="replace")


def llama_command(runtime: str, folder: Path, port: int, mtp: bool) -> list[str]:
    if not 1 <= port <= 65535 or port in EXCLUDED_LLAMA_PORTS:
        raise CheckError("port", "The owned llama-server requires an allowed, explicit loopback port.")
    command = [
        runtime, "-m", str(folder / TEXT[0].name), "--alias", LLAMA_ALIAS,
        "--offline", "--host", "127.0.0.1", "--port", str(port),
        "--device", "Vulkan0", "--gpu-layers", "all", "--fit", "off",
        "--ctx-size", str(CTX), "--parallel", "1", "--batch-size", "256", "--ubatch-size", "128",
        "--load-mode", "mmap", "--lazy-mode", "auto", "--cache-ram", "0",
        "--no-mmproj", "--no-webui", "--no-warmup", "--no-context-shift", "--reasoning", "off",
        "--verbosity", "4",
        "--spec-type", "draft-mtp" if mtp else "none",
    ]
    if mtp:
        command += ["--spec-draft-model", str(folder / MTP.name),
                    "--spec-draft-device", "Vulkan0", "--spec-draft-ngl", "all"]
    return command


def wait_llama(process, logs, expected_port: int) -> str:
    while True:
        log = read_log(logs)
        if failure := llama_failure(log):
            raise failure
        if process.poll() is not None:
            raise CheckError("server-start", f"llama-server exited during startup (exit {process.returncode}). "
                             "Check the b12992 Vulkan binary, shared GPU memory and model parts.")
        listeners = re.findall(r"\blistening on (\S+)", log)
        if listeners:
            if listeners != [f"http://127.0.0.1:{expected_port}"] or expected_port in EXCLUDED_LLAMA_PORTS:
                raise CheckError("server-listener", "The owned llama-server reported an unexpected listening address.")
            return log
        if meminfo().get("MemAvailable", 0) < 8 * GIB:
            raise CheckError("memory", "Available RAM dropped below 8 GiB while loading. The owned llama-server was stopped.")
        time.sleep(0.2)


@contextmanager
def ready_llama(runtime: str, folder: Path, requested_port: int, mtp: bool, env: dict[str, str],
                *, server_owner=None, command_for_port=None):
    ports = (requested_port,) if requested_port else SystemRandom().sample(AUTO_LLAMA_PORTS, AUTO_PORT_ATTEMPTS)
    for port in ports:
        command = (command_for_port(port) if command_for_port else llama_command(runtime, folder, port, mtp))
        start = time.monotonic()
        with (server_owner or own_server)(command, env) as (process, logs):
            try:
                log = wait_llama(process, logs, port)
            except CheckError as exc:
                if requested_port or exc.code != "port":
                    raise
                continue
            yield port, log, logs, time.monotonic() - start, process
            return
    raise CheckError("port", "The owned llama-server could not bind any of the automatic loopback ports. "
                     "Retry or supply a free allowed port with --port.")


def ollama_address(value: str) -> tuple[str, int]:
    try:
        parts = urlsplit(value if "://" in value else "http://" + value)
        host = parts.hostname
        port = parts.port if parts.port is not None else 11434
    except ValueError as exc:
        raise CheckError("ollama-host", "Use a loopback Ollama address such as 127.0.0.1:11434.") from exc
    if (parts.scheme != "http" or host not in {"127.0.0.1", "::1", "localhost"}
            or parts.username is not None or parts.path not in ("", "/")
            or parts.query or parts.fragment or not 1 <= port <= 65535):
        raise CheckError("ollama-host", "Use a loopback Ollama address such as 127.0.0.1:11434.")
    return ("127.0.0.1" if host == "localhost" else host), port


def json_object(raw: bytes) -> dict:
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise CheckError("api-response", "The local API returned invalid JSON.") from exc
    if not isinstance(value, dict):
        raise CheckError("api-response", "The local API did not return a JSON object.")
    return value


@contextmanager
def local_response(address: tuple[str, int], path: str, payload: dict | None = None,
                   api_key: str | None = None, timeout: float = 65):
    # Direct numeric-loopback HTTP. http.client uses no proxies and follows no redirects.
    host, port = address
    if host not in {"127.0.0.1", "::1"}:
        raise CheckError("local-api", "The self-test can connect only to numeric loopback.")
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    try:
        connection.request("POST" if payload is not None else "GET", path,
                           body=json.dumps(payload).encode() if payload is not None else None, headers=headers)
        with connection.getresponse() as response:
            if response.status != 200:
                raise ApiError(path, response.status)
            yield response
    except (OSError, http.client.HTTPException) as exc:
        raise ApiError(path) from exc
    finally:
        connection.close()


def api_json(address: tuple[str, int], path: str, body: dict | None = None,
             api_key: str | None = None) -> dict:
    with local_response(address, path, body, api_key, timeout=10) as response:
        raw = response.read(4 * CHUNK + 1)
    if len(raw) > 4 * CHUNK:
        raise CheckError("api-response", f"The local API returned too much data at {path}.")
    value = json_object(raw)
    if value.get("error"):
        raise CheckError("api-response", f"The local API reported an error at {path}.")
    return value


def positive_int(value, label: str) -> int:
    if type(value) is not int or value <= 0:
        raise CheckError("api-response", f"The local API did not report a valid {label}.")
    return value


def seconds(value, divisor: int, label: str) -> float:
    if type(value) not in (int, float) or not 0 < value < divisor * 86_400:
        raise CheckError("timing", f"The local API did not report a valid {label}.")
    return value / divisor


def field(record: dict, key: str) -> dict:
    value = record.get(key)
    return value if isinstance(value, dict) else {}


@dataclass
class Reply:
    text: str
    finish: str
    ttft_s: float
    wall_s: float
    prompt_tokens: int | None
    cached_prompt_tokens: int | None
    output_tokens: int | None
    decode_s: float | None
    load_s: float | None = None


def chat(address: tuple[str, int], backend: str, prompt: str, max_tokens: int,
         api_key: str | None = None, measure: bool = False, *, llama_alias: str = LLAMA_ALIAS,
         chat_template_kwargs: dict | None = None) -> Reply:
    llama = backend == "llamacpp"
    payload = {
        "model": llama_alias if llama else OLLAMA_LOCAL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
    }
    if llama:
        path = "/v1/chat/completions"
        payload.update(max_tokens=max_tokens, temperature=0, seed=47, cache_prompt=False,
                       stream_options={"include_usage": True})
        if chat_template_kwargs is not None:
            payload["chat_template_kwargs"] = chat_template_kwargs
    else:
        path = "/api/chat"
        payload.update(think=False, options={"num_ctx": CTX, "num_predict": max_tokens,
                                             "temperature": 0, "seed": 47})
    start = time.monotonic()
    first = None
    parts: list[str] = []
    finish = None
    complete = False
    usage: dict = {}
    timings: dict = {}
    total = 0
    with local_response(address, path, payload, api_key, timeout=120) as response:
        while raw := response.readline(CHUNK + 1):
            total += len(raw)
            if len(raw) > CHUNK or total > 4 * CHUNK:
                raise CheckError("api-response", "The local API response was larger than expected.")
            if not raw.strip() or (llama and not raw.startswith(b"data:")):
                continue
            data = raw[5:].strip() if llama else raw.strip()
            if llama and data == b"[DONE]":
                complete = True
                break
            event = json_object(data)
            if event.get("error") or event.get("remote_host") or event.get("remote_model"):
                raise CheckError("inference", "The local inference request failed. Check the backend's local logs.")
            if llama:
                choices = event.get("choices", [])
                if not isinstance(choices, list) or len(choices) > 1 or any(not isinstance(c, dict) for c in choices):
                    raise CheckError("api-response", "llama-server returned an invalid choice list.")
                if (choices or "model" in event) and event.get("model") != llama_alias:
                    raise CheckError("model-identity", "The response did not identify the expected qwen4-check model. "
                                     "Check which server is listening on the local port.")
                choice = choices[0] if choices else {}
                delta = field(choice, "delta")
                finish = choice.get("finish_reason") or finish
                usage = field(event, "usage") or usage
                timings = field(event, "timings") or timings
            else:
                delta = field(event, "message")
                if event.get("done") is True:
                    finish = event.get("done_reason")
                    usage = event
                    complete = True
            if any(delta.get(key) for key in ("thinking", "reasoning_content", "reasoning", "tool_calls")):
                raise CheckError("inference", "The backend returned reasoning or tool calls with thinking disabled.")
            content = delta.get("content")
            if content is not None and not isinstance(content, str):
                raise CheckError("api-response", "The local API returned invalid visible content.")
            if content:
                if first is None and content.strip():
                    first = time.monotonic()
                parts.append(content)
            if complete:
                break
    if not complete or finish not in ("stop", "length") or first is None:
        raise CheckError("inference", "The response lacked visible text or a complete stop/length marker. Check the local backend.")
    wall = time.monotonic() - start
    text = "".join(parts)
    load = None
    if not llama and usage.get("load_duration") is not None:
        load = seconds(usage["load_duration"], 10**9, "load duration")
    if not measure:
        return Reply(text, finish, first - start, wall, None, None, None, None, load)
    if llama:
        prompt_tokens = positive_int(usage.get("prompt_tokens"), "prompt token count")
        output_tokens = positive_int(usage.get("completion_tokens"), "output token count")
        cached = field(usage, "prompt_tokens_details").get("cached_tokens")
        decode = seconds(timings.get("predicted_ms"), 1000, "decode duration")
    else:
        prompt_tokens = positive_int(usage.get("prompt_eval_count"), "prompt token count")
        output_tokens = positive_int(usage.get("eval_count"), "output token count")
        cached = usage.get("prompt_eval_cached_count")
        decode = seconds(usage.get("eval_duration"), 10**9, "decode duration")
    if cached is not None and (type(cached) is not int or not 0 <= cached <= prompt_tokens):
        raise CheckError("api-response", "The backend returned an invalid cached prompt token count.")
    if not 64 <= output_tokens <= max_tokens or (finish == "length" and output_tokens != max_tokens):
        raise CheckError("sample-length", "The speed response did not meet its 64–128 token workload. "
                         "Check model/version and ensure thinking is off.")
    return Reply(text, finish, first - start, wall, prompt_tokens, cached, output_tokens, decode, load)


OLLAMA_REFERENCE = "2590105c1e3ff8b0af8a47323af2ad954b1d4d547ff93b56ec765f9967d397cd"


def tagged_model(payload: dict) -> dict | None:
    models = payload.get("models")
    if not isinstance(models, list) or any(not isinstance(row, dict) for row in models):
        raise CheckError("api-response", "Ollama did not return a model list.")
    rows = [row for row in models if row.get("name") == OLLAMA_TAG or row.get("model") == OLLAMA_TAG]
    if len(rows) > 1:
        raise CheckError("ollama-tag", "Ollama returned more than one matching runner for the model. Use an unambiguous local tag.")
    return rows[0] if rows else None


def digest_for(model: dict) -> str:
    raw = model.get("digest")
    value = raw.removeprefix("sha256:") if isinstance(raw, str) else ""
    if not re.fullmatch(r"[a-f0-9]{64}", value):
        raise CheckError("ollama-tag", "Ollama did not report a valid model manifest digest.")
    return value


def ollama_preflight(address: tuple[str, int], report: dict) -> tuple[int, str]:
    try:
        version = api_json(address, "/api/version").get("version")
    except ApiError as exc:
        raise CheckError("ollama-unavailable", "Could not reach an existing local Ollama server. Check --ollama-host.") from exc
    match = re.fullmatch(r"(\d{1,4})\.(\d{1,4})\.(\d{1,4})", version if isinstance(version, str) else "")
    if match is None or tuple(map(int, match.groups())) < OLLAMA_MINIMUM:
        raise CheckError("ollama-version", "Ollama 0.40.21 or newer is required for the local Qwen4 tag.")
    try:
        cloud = field(api_json(address, "/api/status"), "cloud")
    except ApiError as exc:
        raise CheckError("ollama-cloud", "Could not verify the server's cloud setting through /api/status.") from exc
    if cloud.get("disabled") is not True:
        raise CheckError("ollama-cloud", "Ollama cloud features must be off on the existing server. "
                         "Set OLLAMA_NO_CLOUD=1 on the server and verify its /api/status before retrying.")
    model = tagged_model(api_json(address, "/api/tags"))
    if model is None:
        raise CheckError("ollama-tag", f"Missing local tag {OLLAMA_TAG}. Run 'ollama pull {OLLAMA_TAG}' during setup, then retry offline.")
    if model.get("remote_host") or model.get("remote_model"):
        raise CheckError("ollama-cloud", "The Ollama tag points to a remote model. Use the local weight download.")
    digest = digest_for(model)
    if digest != OLLAMA_REFERENCE:
        raise CheckError("ollama-tag", "The installed Ollama manifest differs from the official tag checked by this script. "
                         "Check the guide for a newer verified manifest before running.")
    size = positive_int(model.get("size"), "Ollama model size")
    info = api_json(address, "/api/show", {"model": OLLAMA_LOCAL, "options": {"num_ctx": CTX}})
    details = field(info, "details")
    if (info.get("remote_host") or info.get("remote_model") or details.get("format") != "gguf"
            or details.get("quantization_level") != "Q4_K_M"):
        raise CheckError("ollama-tag", "Expected a local GGUF Q4_K_M model for the official Ollama tag.")
    serving = positive_int(info.get("serving_context_length"), "Ollama serving context")
    if serving != CTX:
        raise CheckError("context", f"Ollama reported a {serving}-token serving context for a {CTX}-token request.")
    report.update(build=version, model=OLLAMA_TAG, digest=digest, quant="Q4_K_M", context_requested=CTX,
                  local_transport="loopback; cloud disabled; explicit :local tag",
                  model_verification="Pinned Ollama manifest identity via API")
    return size, digest


def ollama_gpu(row: dict | None, digest: str) -> dict:
    if row is None:
        raise CheckError("gpu-offload", "Ollama /api/ps no longer lists the model. Check its runner and keep-alive settings.")
    if digest_for(row) != digest:
        raise CheckError("ollama-tag", "The running model digest differs from the verified local tag. Retry on an idle server.")
    size = positive_int(row.get("size"), "Ollama runner size")
    vram = row.get("size_vram")
    if type(vram) is not int or vram != size:
        raise CheckError("gpu-offload", "Ollama does not show 100% GPU residency. Check the iGPU memory limit "
                         "and the runner backend. CPU or partial offload does not pass.")
    context = positive_int(row.get("context_length"), "Ollama runner context")
    if context != CTX:
        raise CheckError("context", f"Ollama /api/ps reported {context} tokens for a {CTX}-token trial. "
                         "Retry on an otherwise idle Ollama server.")
    return {"scope": "Ollama-reported GPU allocation", "digest": digest,
            "size": size, "size_vram": vram, "context": context}


def ollama_expiry(row: dict) -> float:
    # Ollama serializes a Go time.Time as RFC 3339, with up to 9 fractional digits.
    raw = row.get("expires_at", "")
    if isinstance(raw, str):
        normalized = re.sub(r"\.(\d+)", lambda match: "." + match[1][:6].ljust(6, "0"), raw)
        try:
            expiry = datetime.fromisoformat(normalized.removesuffix("Z") + "+00:00" if raw.endswith("Z") else normalized)
            if expiry.tzinfo is not None:
                return expiry.timestamp()
        except (ValueError, OverflowError):
            pass
    raise CheckError("ollama-residency", "Ollama did not report a valid runner expiry. Use an idle server with model retention.")


def check_answers(request, report: dict) -> None:
    code = request(CODE_PROMPT, 24)
    checks = report.setdefault("checks", {})
    valid_code = code.finish == "stop" and code.text.strip() == "LIMOEN-47"
    checks["known_answer"] = {"ok": valid_code, "prompt": CODE_PROMPT, "response": code.text, "finish": code.finish}
    if not valid_code:
        raise CheckError("known-answer", "The exact-code check failed. Verify the model, chat template and thinking settings.")
    extraction = request(EXTRACTION_PROMPT, 96)
    try:
        def unique_object(pairs):
            obj = dict(pairs)
            if len(obj) != len(pairs):
                raise ValueError("duplicate key")
            return obj

        # Markdown recognizes up to three spaces before either fence, with no tab indentation.
        text = extraction.text.replace("\r\n", "\n").replace("\r", "\n")
        fenced = re.fullmatch(
            r"(?:[ \t]*\n)* {0,3}```json[ \t]*\n(.*)\n {0,3}`{3,}[ \t]*(?:\n[ \t]*)*",
            text, flags=re.DOTALL,
        )
        payload = fenced[1] if fenced else extraction.text
        fields = json.loads(payload, object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        fields = None
    valid_extraction = (extraction.finish == "stop" and isinstance(fields, dict)
                        and type(fields.get("crates")) is int
                        and fields == {"date": "2031-07-14", "crates": 27, "carrier": None})
    checks["extraction"] = {"ok": valid_extraction, "prompt": EXTRACTION_PROMPT,
                            "response": extraction.text, "finish": extraction.finish}
    if not valid_extraction:
        raise CheckError("extraction", "Expected one JSON object with the exact date, integer count and a null missing carrier. "
                         "One enclosing json code block with valid opening and closing fences is allowed. "
                         "The reply must stop normally.")
    progress(f"Known code: {code.text.strip()}")
    progress(f"Extracted fields: {json.dumps(fields)}")


def exercise(request, report: dict, first_phase: str, repeat_phase: str = "warm") -> None:
    report["speed_prompt"] = SPEED_PROMPT
    samples = report.setdefault("samples", [])

    def sample(phase: str) -> None:
        progress(f"Measuring {phase} response ({len(samples) + 1}/{1 + WARM_SAMPLES}).")
        reply = request(SPEED_PROMPT, OUTPUT_TOKENS, measure=True)
        if reply.prompt_tokens + reply.output_tokens > report["context"]:
            raise CheckError("context", "The reported sample did not fit the active context window.")
        row = asdict(reply)
        row.update(phase=phase, decode_tps=reply.output_tokens / reply.decode_s)
        samples.append(row)

    sample(first_phase)
    progress("Checking the exact code and missing-field extraction.")
    check_answers(request, report)
    for _ in range(WARM_SAMPLES):
        sample(repeat_phase)
    repeat = [row for row in samples if row["phase"] == repeat_phase]
    report[repeat_phase] = {
        "samples": len(repeat),
        "ttft_s": statistics.median(row["ttft_s"] for row in repeat),
        "decode_tps": statistics.median(row["decode_tps"] for row in repeat),
        "decode_tps_range": [min(row["decode_tps"] for row in repeat), max(row["decode_tps"] for row in repeat)],
    }


def llama_test(args, report: dict, runtime: str, folder: Path, env: dict[str, str]) -> None:
    api_key = secrets.token_urlsafe(24)
    env["LLAMA_API_KEY"] = api_key
    report.update(build=LLAMA_BUILD, model=REVISION, quant="Q4_K_M", context_requested=CTX,
                  local_transport="loopback; llama-server --offline", spec="mtp" if args.mtp else "none",
                  model_verification="SHA-256 of every GGUF part before load")
    progress("Starting the owned offline llama-server. The first request will use a fresh process.")
    owner = getattr(args, "server_owner", None)
    options = {"server_owner": owner} if owner else {}
    with ready_llama(runtime, folder, args.port, args.mtp, env, **options) as (port, log, logs, startup_s, process):
        try:
            report["startup_s"] = startup_s
            report["gpu"] = llama_gpu(log, folder if args.mtp else None)
            address = ("127.0.0.1", port)
            props = api_json(address, "/props", api_key=api_key)
            context = field(props, "default_generation_settings").get("n_ctx")
            if context != CTX or props.get("total_slots") != 1 or props.get("model_alias") != LLAMA_ALIAS:
                raise CheckError("context", "The owned server did not confirm the expected model alias, one slot and 2K context.")
            report["context"] = context

            def verify_gpu():
                if failure := llama_failure(read_log(logs)):
                    raise failure
                if process.poll() is not None:
                    raise CheckError("server-exit", "The owned llama-server exited during the check.")

            def request(prompt, limit, measure=False):
                if meminfo().get("MemAvailable", 0) < 8 * GIB:
                    raise CheckError("memory", "Available RAM dropped below 8 GiB. The owned llama-server was stopped.")
                verify_gpu()
                reply = chat(address, "llamacpp", prompt, limit, api_key, measure)
                verify_gpu()
                return reply

            exercise(request, report, "cold")
            final_log = read_log(logs)
            report["gpu"] = llama_gpu(final_log, folder if args.mtp else None)
            if args.json:
                report["server_log"] = final_log
        except CheckError as exc:
            if exc.code in {"deadline", "interrupted", "server-log"}:
                raise
            failure_log = read_log(logs)
            detail = llama_failure(failure_log)
            if detail is not None and detail.code != exc.code:
                raise detail from exc
            if args.json and exc.code == "extraction":
                report["server_log"] = failure_log
            raise


def ollama_test(args, report: dict, host: dict) -> None:
    address = ollama_address(args.ollama_host)
    size, digest = ollama_preflight(address, report)
    initial = tagged_model(api_json(address, "/api/ps"))
    baseline_gpu = ollama_gpu(initial, digest) if initial is not None else None
    if initial is not None:
        progress("Ollama reports the model already resident. The cold sample is unavailable.")
    else:
        progress("Ollama reports the model absent. The first request will include loading.")
    memory_gate(host, size, resident=initial is not None)
    probes = report.setdefault("ollama_probes", [])
    report.update(spec="service-default",
                  gpu_evidence="Ollama /api/ps snapshots around each trial on an otherwise idle server; no runner ID",
                  repeat_scope="Matching GPU residency before and after each request. "
                               "The API cannot distinguish a resident runner from a reload between snapshots.")

    def request(prompt, limit, measure=False):
        nonlocal baseline_gpu
        if meminfo().get("MemAvailable", 0) < 8 * GIB:
            raise CheckError("memory", "Available RAM dropped below 8 GiB. The client stopped sending requests.")
        name = "speed" if measure else {CODE_PROMPT: "known-answer", EXTRACTION_PROMPT: "extraction"}[prompt]
        evidence = {"trial": name, "before": None, "after": None}
        probes.append(evidence)
        before = tagged_model(api_json(address, "/api/ps"))
        if before is not None:
            evidence["before"] = ollama_gpu(before, digest)
        if evidence["before"] != baseline_gpu:
            raise CheckError("ollama-residency", "The Ollama runner changed or disappeared before a trial. "
                             "Retry on an idle server with model retention.")
        expiry = ollama_expiry(before) if before is not None else None
        if before is not None:
            evidence["before_expires_at"] = before["expires_at"]
        started = time.time()
        if expiry is not None and expiry <= started:
            raise CheckError("ollama-residency", "The Ollama runner expired before a trial. No repeat sample was recorded.")
        try:
            reply = chat(address, "ollama", prompt, limit, measure=measure)
        except ApiError as exc:
            if exc.status == 404:
                raise CheckError("ollama-tag", f"Ollama could not open the local tag {OLLAMA_TAG}. "
                                 "Check that the model is still installed.") from exc
            raise

        after = tagged_model(api_json(address, "/api/ps"))
        gpu = ollama_gpu(after, digest)
        evidence["after"] = gpu
        evidence["load_s"] = reply.load_s
        if baseline_gpu is not None and gpu != baseline_gpu:
            raise CheckError("ollama-residency", "Ollama's runner allocation changed during a trial. Retry on an idle server.")
        if expiry is not None and (reply.load_s is None or started + reply.load_s >= expiry):
            raise CheckError("ollama-residency", "Runner acquisition was unreported or could have exceeded the prior expiry. "
                             "No repeat sample was recorded. Retry with enough model retention.")
        baseline_gpu = gpu
        if len(probes) == 1:
            report.update(gpu=gpu, context=gpu["context"])
        return reply

    exercise(request, report, "already-loaded" if initial is not None else "cold", repeat_phase="repeat")


def share_line(report: dict, code: str | None = None) -> str:
    backend = report["backend"]
    if code is not None:
        return f"FAIL | backend={backend} | reason={code}"
    host = report["host"]
    llama = backend == "llamacpp"
    phase = "warm" if llama else "repeat"
    repeated = report[phase]
    first = report["samples"][0]
    gpu = f'{report["gpu"]["offloaded"]}/{report["gpu"]["layers"]}' if llama else "100%-ollama"
    device = "Radeon-8060S-RADV" if llama else "ollama-reported"
    installed = f' | installed-RAM={host["ram_class"]}GB' if host["ram_class"] is not None else ""
    repeat_scope = "" if llama else " | repeat-scope=resident-before-and-after"
    model = REVISION[:8] if llama else report["digest"][:12]
    cold = f'{first["ttft_s"]:.3f}s' if first["phase"] == "cold" else "n/a"
    cold_decode = f'{first["decode_tps"]:.2f}t/s' if first["phase"] == "cold" else "n/a"
    return (
        f'PASS | device={device} | Linux-visible-RAM={host["ram_gib"]:.1f}GiB{installed} | OS={host["os"]}'
        f' | backend={backend} | build={report["build"]} | model={model}/Q4_K_M'
        f' | ctx={report["context"]} | GPU={gpu} | spec={report["spec"]} | extraction=pass'
        f' | cold-TTFT={cold} | cold-decode={cold_decode} | {phase}-TTFT={repeated["ttft_s"]:.3f}s'
        f' | {phase}-decode={repeated["decode_tps"]:.2f}t/s | samples={repeated["samples"]}{repeat_scope}'
    )


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="The extraction reply must stop normally and contain a single JSON object, "
               "optionally enclosed in one Markdown code block tagged json.",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true", help="Check prerequisites and prepare the pinned files.")
    mode.add_argument("--self-test", action="store_true", help="Run the offline text self-test.")
    parser.add_argument("--backend", choices=("llamacpp", "ollama"), default="llamacpp",
                        help="Use the pinned llama.cpp check or the experimental Ollama API check.")
    parser.add_argument("--model-dir", type=Path, default=Path("qwen4-35b-a3b-gguf"))
    parser.add_argument("--llama-server", default="llama-server", metavar="PATH")
    parser.add_argument("--port", type=int, default=0, help="Owned llama-server loopback port (default: automatic).")
    parser.add_argument("--ollama-host", default="127.0.0.1:11434")
    parser.add_argument("--mtp", action="store_true",
                        help="Experimental llama.cpp check with a separately obtained, verified MTP draft.")
    parser.add_argument("--installed-ram-gb", type=int, choices=(64, 96, 128),
                        help="Record the installed memory class if you know it.")
    parser.add_argument("--timeout", type=int, metavar="SECONDS",
                        help="Total time including JSON and result output (default: 900 for self-test and 21600 for prepare). "
                             "Owned-server cleanup has up to 2 additional seconds.")
    parser.add_argument("--json", type=Path, nargs="?", const=Path("qwen4-self-test.json"), metavar="FILE",
                        help="Write a local JSON report to a new file. For a retry, choose a new name such as qwen4-self-test-2.json.")
    args = parser.parse_args(argv)
    if args.timeout is not None and not 1 <= args.timeout <= 86_400:
        parser.error("--timeout must be between 1 and 86400 seconds")
    if not 0 <= args.port <= 65535:
        parser.error("--port must be 0 (automatic) or between 1 and 65535")
    if args.port in EXCLUDED_LLAMA_PORTS:
        parser.error(f"--port {args.port} is reserved and cannot be used for the owned llama-server")
    if args.backend == "ollama" and (args.mtp or args.port):
        parser.error("--mtp and --port apply only to llama.cpp")
    if args.mtp and not args.self_test:
        parser.error("--mtp requires --self-test and a separately obtained draft file")
    return args


@contextmanager
def deadline(limit: int):
    committed = False

    def interrupted(signum, _):
        if committed:
            return
        if signum == signal.SIGALRM:
            raise CheckError("deadline", "The total time limit expired. Rerun --prepare to resume or adjust --timeout if appropriate.")
        raise CheckError("interrupted", "The run was interrupted.")

    def commit():
        nonlocal committed
        committed = True

    handlers = {signum: signal.signal(signum, interrupted) for signum in SIGNALS}
    signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        yield commit
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        for signum, handler in handlers.items():
            signal.signal(signum, handler)


def run(args, report: dict) -> None:
    host = host_info(args.installed_ram_gb)
    report["host"] = host
    ram_label = f'{host["ram_class"]} GB installed (user supplied)' if host["ram_class"] else "installed RAM class unknown"
    if host["ram_class"] == 64:
        ram_label += ", 64 GB untested"
    progress(f'{host["os"]} | {ram_label} | {host["ram_gib"]:.1f} GiB visible to Linux'
             f' | {host["available_gib"]:.1f} GiB available now | {args.backend}')
    progress("Firmware reservations for an iGPU can reduce the RAM visible to Linux.")
    if args.backend == "ollama":
        if args.prepare:
            address = ollama_address(args.ollama_host)
            size, digest = ollama_preflight(address, report)
            resident = tagged_model(api_json(address, "/api/ps"))
            if resident is not None:
                ollama_gpu(resident, digest)
            memory_gate(host, size, resident=resident is not None)
        else:
            ollama_test(args, report, host)
        return
    env = child_env()
    runtime = llama_version(args.llama_server, env)
    report["vulkan"] = vulkan_preflight(env)
    report["build"] = LLAMA_BUILD
    progress(f"llama.cpp {LLAMA_BUILD} | Radeon 8060S detected through Mesa RADV.")
    test_mtp = args.self_test and args.mtp
    model_bytes = sum(item.size for item in TEXT) + (MTP.size if test_mtp else 0)
    folder = args.model_dir.expanduser().resolve()
    if args.prepare:
        memory_gate(host, model_bytes)
    with model_lock(folder, args.prepare):
        verify_models(folder, TEXT, args.prepare, report)
        if test_mtp:
            progress(f"Checking SHA-256 of the separately obtained MTP draft: {MTP.name}")
            try:
                verify_file(folder / MTP.name, MTP)
            except CheckError as exc:
                raise CheckError("mtp-file", f"Could not verify {MTP.name} ({exc.code}). "
                                 "Obtain the pinned MTP draft separately and place it in the model directory.") from exc
            report["files"].append(asdict(MTP))
        # Re-read MemAvailable after any large hash or download and before loading.
        memory_gate(host, model_bytes)
        if args.self_test:
            llama_test(args, report, runtime, folder, env)


@contextmanager
def write_report(path: Path, report: dict):
    # Keep the original inode available for rollback, including interruption inside link().
    with tempfile.TemporaryDirectory(dir=path.parent, ignore_cleanup_errors=True) as staging:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=staging, delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(report, handle, indent=2, allow_nan=False)
            handle.write("\n")
        try:
            os.link(temporary, path)
            yield
        except BaseException:
            with suppress(FileNotFoundError):
                if os.path.samestat(temporary.stat(), path.lstat()):
                    path.unlink()
            raise


def write_line(stream, line: str, *, wait: bool = True) -> None:
    try:
        fd = stream.fileno()
    except io.UnsupportedOperation:
        print(line, file=stream, flush=True)
        return
    data = (line + "\n").encode()
    # Write directly so a timed-out pipe write cannot leave a success line in a Python buffer.
    blocking = os.get_blocking(fd)
    if blocking and not wait:
        os.set_blocking(fd, False)
    try:
        if os.write(fd, data) != len(data):
            raise OSError("Incomplete result output")
    finally:
        if blocking and not wait:
            os.set_blocking(fd, True)


def output_failure(report: dict, failure: CheckError) -> None:
    result = share_line(report, failure.code)
    try:
        write_line(sys.stdout, result, wait=False)
    except OSError:
        # A full or closed stdout can have caused the failure. Report it on stderr if possible.
        with suppress(OSError):
            write_line(sys.stderr, result, wait=False)
    with suppress(OSError):
        write_line(sys.stderr, str(failure), wait=False)


def main(argv=None, *, server_owner=None) -> int:
    args = parse_args(argv)
    args.server_owner = server_owner
    report = {"backend": args.backend, "mode": "prepare" if args.prepare else "self-test"}
    if sys.platform != "linux" or sys.version_info < (3, 10):
        progress("Use native Linux with Python 3.10 or later.")
        print(share_line(report, "platform"))
        return 2
    limit = args.timeout or (21_600 if args.prepare else 900)
    failure = None
    try:
        with deadline(limit) as commit, ExitStack() as reports:
            if args.json and (args.json.exists() or args.json.is_symlink() or not args.json.parent.is_dir()):
                raise CheckError("report", "Choose a new --json file in an existing writable directory.")
            try:
                run(args, report)
            except CheckError as exc:
                if exc.code in {"deadline", "interrupted"}:
                    raise
                failure = exc
            except OSError as exc:
                failure = CheckError("local-io", f"A local I/O operation failed ({exc.strerror or type(exc).__name__}). "
                                     "Check free space, file permissions and runtime paths.")
            if failure is None:
                report["status"] = "PREPARED" if args.prepare else "PASS"
            else:
                report.update(status="FAIL", reason=failure.code, diagnostic=str(failure))
                if failure.filename:
                    report["file"] = failure.filename
            if args.json:
                try:
                    reports.enter_context(write_report(args.json, report))
                except OSError as exc:
                    message = "Could not write the local JSON report. Choose a new file in a writable directory."
                    if failure is None:
                        raise CheckError("report", message) from exc
                    progress(message)
            if failure:
                progress(str(failure))
                line = share_line(report, failure.code)
            elif args.prepare:
                line = f"PREPARED | backend={args.backend} | next=--self-test"
            else:
                line = share_line(report)
            write_line(sys.stdout, line)
            commit()
    except CheckError as exc:
        failure = exc
    except OSError as exc:
        failure = CheckError("local-io", f"A local I/O operation failed ({exc.strerror or type(exc).__name__}). "
                             "Check free space, file permissions and runtime paths.")
    else:
        return 2 if failure else 0
    output_failure(report, failure)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
