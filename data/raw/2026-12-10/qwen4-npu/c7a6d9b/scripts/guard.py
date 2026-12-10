"""Watch one already time-limited benchmark process and stop it on host trouble.

Published copy of the memory guard we ran on December 10, 2026 (see ../README.md). Removed for publication:
the status and CPU-time checks of other services on our shared machine and a stricter pre-start mode for
heavy tests. The guard read GPU load from our own once-per-second sampling log when that log was running;
this copy always reads it from sysfs. Messages are translated from Dutch. The limits are unchanged.

Usage: python3 -IB guard.py STEM COMMAND [ARGS ...]
Writes STEM.jsonl (the command's stdout), STEM.stderr and STEM.host.jsonl (the guard's samples).
"""

import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

MIN_KIB = 45 * 1024**2  # 45 GiB of MemAvailable, before and during the run
HOST_ERROR = re.compile(
    r"(?:amdxdna|xdna|accel0|nvme|blk_update_request).*(?:timed? out|timeout|TDR|reset|error|fail|abort)"
    r"|(?:Buffer I/O error|Out of memory: Killed process)", re.I
)
RUN_ERROR = re.compile(
    r"(?:\bTDR\b|Input/output error|I/O error|DEVICE_LOST|DEADLINE_EXCEEDED|"
    r"\[xdna_hal\].*(?:error|failed|timeout)|\b(?:NPU|PLE|io_uring)\b.*(?:I/O.*fail|timed? out|device lost)|"
    r"(?<![a-z])(?:forward|prefill|verify).*failed)", re.I
)


def gpu_busy_percent():
    for path in Path("/sys/class/drm").glob("card[0-9]/device/gpu_busy_percent"):
        if (path.parent / "driver").resolve().name == "amdgpu":
            try:
                return int(path.read_text().strip())
            except (OSError, ValueError):
                return None
    return None


def npu_process_rss(parent):
    try:
        children = Path(f"/proc/{parent}/task/{parent}/children").read_text().split()
    except OSError:
        return None
    for child in children:
        try:
            status = Path(f"/proc/{child}/status").read_text()
            match = re.search(r"^VmHWM:[ \t]+(\d+) kB", status, re.M)
            if match:
                return int(match.group(1))
        except OSError:
            continue
    return None


def availability():
    fields = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    return tuple(int(fields[name].split()[0]) for name in ("MemAvailable", "SwapFree"))


def own_device_holders():
    device = Path("/dev/accel/accel0")
    holders = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            for fd in (proc / "fd").iterdir():
                if fd.is_symlink() and fd.readlink() == device:
                    holders.append(str(fd))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return holders


def terminate(proc):
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)


def main():
    stem = Path(sys.argv[1])
    launch_at = time.time()
    initial_avail, initial_swap = availability()
    if initial_avail < MIN_KIB:
        raise RuntimeError(f"Launch gate: MemAvailable {initial_avail} KiB is below {MIN_KIB} KiB")
    if own_device_holders():
        raise RuntimeError("One of your processes already has the NPU open")

    jsonl = stem.with_suffix(".jsonl")
    stderr = stem.with_suffix(".stderr")
    with jsonl.open("x") as out, stderr.open("x") as err, stem.with_suffix(".host.jsonl").open("x") as host:
        print(json.dumps({"launch_unix": launch_at, "command": sys.argv[2:],
                          "avail_kib": initial_avail, "swap_kib": initial_swap,
                          "min_launch_kib": MIN_KIB}), file=host, flush=True)
        started = time.monotonic()
        last_progress = started
        last_out_size = 0
        check_again = started
        next_gpu = started
        kernel_since = launch_at
        problem = None
        proc = subprocess.Popen(sys.argv[2:], stdout=out, stderr=err, start_new_session=True)
        try:
            with stderr.open() as errors, jsonl.open() as output:
                while True:
                    available, swap = availability()
                    now = time.monotonic()
                    stdout_size = jsonl.stat().st_size
                    if stdout_size != last_out_size:
                        last_out_size = stdout_size
                        last_progress = now
                    pressure = Path("/proc/pressure/memory").read_text().splitlines()
                    print(json.dumps({"ts": time.time(), "avail_kib": available, "swap_kib": swap,
                                      "pressure": pressure, "stdout_bytes": stdout_size,
                                      "process_vm_hwm_kib": npu_process_rss(proc.pid)}), file=host, flush=True)
                    if now >= next_gpu:
                        print(json.dumps({"ts": time.time(), "gpu_busy_pct": gpu_busy_percent()}), file=host, flush=True)
                        next_gpu = now + 1
                    log_delta = errors.read() + "\n".join(
                        line for line in output.read().splitlines() if not line.startswith("{")
                    )
                    if available < MIN_KIB:
                        problem = f"MemAvailable below 45 GiB: {available} KiB"
                    elif initial_swap - swap > 64 * 1024:
                        problem = f"Swap use grew by {initial_swap - swap} KiB"
                    elif float(pressure[0].split()[1].partition("=")[2]) >= 1.0:
                        problem = f"Memory pressure: {pressure[0]}"
                    elif match := RUN_ERROR.search(log_delta):
                        problem = f"NPU/I/O: {match.group()}"
                    elif now - last_progress > 90:
                        problem = "90 seconds without new output"
                    exit_code = proc.poll()
                    if now >= check_again or exit_code is not None:
                        through = time.time()
                        kernel = subprocess.run(
                            ["/usr/bin/journalctl", "-k", "--no-pager", "-q",
                             "--since", f"@{kernel_since:.6f}", "--until", f"@{through:.6f}",
                             "-o", "short-iso"], text=True, capture_output=True, timeout=3,
                        )
                        kernel_since = through
                        print(json.dumps({"ts": through, "kernel_rc": kernel.returncode,
                                          "kernel": kernel.stdout}), file=host, flush=True)
                        if match := HOST_ERROR.search(kernel.stdout):
                            problem = problem or f"Kernel log: {match.group()}"
                        check_again = now + 5
                    if problem or exit_code is not None:
                        break
                    time.sleep(0.5)
        finally:
            terminate(proc)
        holders = own_device_holders()
        if holders:
            problem = problem or f"NPU still open: {holders}"
        print(json.dumps({"end_unix": time.time(), "exit": proc.returncode, "problem": problem,
                          "own_holders": holders}), file=host, flush=True)
        if problem or proc.returncode:
            print(problem or f"Benchmark exit {proc.returncode}", file=sys.stderr)
            return 1
        return 0


def interrupted(_signum, _frame):
    raise InterruptedError("Guard was stopped")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    sys.exit(main())
