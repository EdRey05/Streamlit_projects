"""Start local Streamlit servers with bounded startup checks."""
import http.client
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time


def running(child):
    process, port = child
    if process.poll() is not None:
        return False
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=0.5)
    try:
        connection.request("GET", "/_stcore/health")
        return connection.getresponse().status == 200 and process.poll() is None
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def discard(child):
    process, _ = child
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def launch(directory, entry, args):
    root = Path(directory)
    if not (root / entry).is_file():
        raise FileNotFoundError(f"Missing entry script in {root}")
    local = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = str(local) if local.is_file() else sys.executable
    for port in range(8502, 8600):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
        command = [python, "-m", "streamlit", "run", entry,
                   "--server.address", "127.0.0.1", "--server.port", str(port),
                   "--server.headless", "true"]
        if args:
            command.extend(["--", *args])
        with tempfile.TemporaryFile() as log:
            process = subprocess.Popen(command, cwd=root, stdout=subprocess.DEVNULL, stderr=log)
            child = process, port
            deadline = time.monotonic() + 20
            while process.poll() is None and time.monotonic() < deadline:
                if running(child):
                    return child
                time.sleep(0.15)
            discard(child)
            log.seek(max(0, log.seek(0, 2) - 800))
            detail = log.read().decode(errors="replace").strip()
            if "already in use" not in detail.lower():
                raise RuntimeError(detail or "Server startup timed out or exited.")
    raise RuntimeError("No available local ports.")
