import os
import socket
import subprocess
import sys
import time
from pathlib import Path

API_DIR = Path(__file__).resolve().parent
PYTHON_EXE = sys.executable

LOG_PATH = API_DIR / "watchdog.log"
RESTART_DELAY_SECONDS = 3
RECHECK_INTERVAL_SECONDS = 2
HEALTH_CHECK_HOST = "127.0.0.1"
HEALTH_CHECK_PORT = 8000


def log(message: str):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")
    print(f"[{timestamp}] {message}")


def port_is_in_use(port: int) -> bool:
    """Return True if something is already LISTENING on the given port.

    This is the key check: if a healthy API is already bound to the port, the
    watchdog must NOT spawn a duplicate (which would crash with
    "address already in use" and cause a restart loop).
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex((HEALTH_CHECK_HOST, port))
            return result == 0
    except Exception:
        return False


def is_api_healthy() -> bool:
    """Return True only if something is actually accepting connections on 8000."""
    return port_is_in_use(HEALTH_CHECK_PORT)


def start_api():
    cmd = [PYTHON_EXE, "main.py"]
    log(f"Starting API: {' '.join(cmd)}")
    return subprocess.Popen(
        cmd,
        cwd=str(API_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )


def monitor():
    proc = None

    while True:
        # 1) If a healthy API is already running on the port, do NOT manage it.
        #    Leave it alone and keep monitoring — never spawn a duplicate.
        if is_api_healthy():
            if proc is not None:
                log("Detected a healthy API already listening on port "
                    f"{HEALTH_CHECK_PORT}. Stopping our managed instance and "
                    "leaving the running one alone.")
                try:
                    proc.terminate()
                except Exception:
                    pass
                proc = None
            time.sleep(RECHECK_INTERVAL_SECONDS)
            continue

        # 2) Port is free. If we have no managed instance, start one.
        if proc is None:
            proc = start_api()

        # 3) Check whether the managed instance has exited.
        exit_code = proc.poll()
        if exit_code is not None:
            log(f"API exited with code {exit_code}.")
            proc = None
            # Double-check the port is still free right before restarting.
            # If something else took the port in the meantime, don't fight it.
            if not is_api_healthy():
                log(f"Restarting in {RESTART_DELAY_SECONDS}s...")
                time.sleep(RESTART_DELAY_SECONDS)
            continue

        # 4) Drain stdout lines for logging (non-blocking-ish).
        try:
            line = proc.stdout.readline()
        except Exception:
            line = ""
        if line:
            log(line.rstrip())

        time.sleep(RECHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    log("Watchdog started (health-check mode)")
    try:
        monitor()
    except KeyboardInterrupt:
        log("Watchdog stopped by user.")
