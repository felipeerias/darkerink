# SPDX-License-Identifier: MPL-2.0
"""Launch a browser with a loopback connection scoped to one replay."""
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
from threading import Event, Thread
from time import monotonic

import numpy as np


ASSETS = Path(__file__).resolve().parents[2] / "webgpu"


class CheckpointAudit:
    """Compare uninterrupted renders and states with the diagnostic run's bytes."""
    def __init__(self, count, repeat):
        self.count = count
        self.prefix = min(count-1, max(1, (count-1)//2))
        self.expected = Counter({count-1: repeat + 1})  # warm-up and timed runs
        self.expected[self.prefix] += 1
        self.audits = Counter()
        self.digests = {}

    def record(self, kind, index, data):
        digest = hashlib.sha256(data).digest()
        if kind == "frame":
            if index in self.digests:
                raise ValueError("Duplicate diagnostic frame")
            self.digests[index] = digest
        elif self.digests.get(index) != digest:
            raise ValueError(f"Uninterrupted replay differs from diagnostic checkpoint {index}")
        else:
            self.audits[index] += 1

    def verify(self):
        if len(self.digests) != self.count:
            raise ValueError("Missing diagnostic checkpoints")
        if self.audits != self.expected:
            raise ValueError("Missing or extra timed/prefix checkpoint audits")


def replay_sources(candidate):
    directory = ASSETS / "candidates" / candidate
    files = [*ASSETS.glob("*.js"), *ASSETS.glob("*.wgsl"), *directory.rglob("*.js"), *directory.rglob("*.wgsl")]
    sources = {p.relative_to(ASSETS).as_posix(): p.read_bytes() for p in sorted(files)}
    for name in ("replay.js", "observation.js"):
        sources[name] = Path(__file__).with_name(name).read_bytes()
    return sources


def field_stride(count, coats=None):
    # The WGSL cell ends on a vec2 boundary.
    if coats is None:
        coats = 1 if count == 1 else 2
    return 2 * ((4 + count * (4 + coats)) // 2)


def run_browser(browser, bundle, sources, work, *, software, windowed, timeout, ozone=None, window_size=None, smoke=False):
    spec = bundle["spec"]
    cells = spec["nx"] * spec["ny"]
    pigments = len(spec.get("colourants", [None]))
    frame_bytes = cells * 4 * (1 + field_stride(pigments, spec.get("coats")))
    if spec.get("lifting"):
        frame_bytes += cells * 4 * (1 + pigments)
    frame_bytes += 8 * (1 + pigments) * len(bundle.get("strokes", []))
    count = len(bundle["times"])
    audit = CheckpointAudit(count, bundle["repeat"])
    payload = json.dumps({**bundle, "auditIndex": audit.prefix}, allow_nan=False).encode()
    prefix = "/" + secrets.token_urlsafe(24) + "/"
    done = Event()
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, status, body=b"", mime="text/plain"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self.path.startswith(prefix):
                return self.reply(404)
            resource = self.path[len(prefix):]
            if not resource:
                return self.reply(200, b'<!doctype html><meta charset="utf-8"><script type="module" src="replay.js"></script>', "text/html")
            if resource == "bundle":
                return self.reply(200, payload, "application/json")
            if resource not in sources:
                return self.reply(404)
            mime = {".js": "text/javascript", ".bin": "application/octet-stream"}
            self.reply(200, sources[resource], mime.get(Path(resource).suffix, "text/plain"))

        def do_POST(self):
            if not self.path.startswith(prefix):
                return self.reply(404)
            resource = self.path[len(prefix):]
            try:
                size = int(self.headers.get("Content-Length", -1))
                if smoke and resource == "smoke":
                    if not 0 < size <= 65536:
                        raise ValueError("Invalid smoke report")
                    result["timings"] = json.loads(self.rfile.read(size))
                    self.reply(200)
                    done.set()
                    return
                if resource in ("result", "error"):
                    if not 0 <= size <= 1_000_000:
                        raise ValueError("Unexpected report size")
                    data = self.rfile.read(size).decode()
                    if resource == "error":
                        result["error"] = data
                    else:
                        audit.verify()
                        timings = json.loads(data)
                        if len(timings["warm_samples"]) != bundle["repeat"]:
                            raise ValueError("Timing sample count differs from workload")
                        result["timings"] = timings
                    self.reply(200)
                    done.set()
                    return
                kind, index = resource.split("/")
                i = int(index)
                if kind not in ("frame", "audit") or not 0 <= i < count or size != frame_bytes:
                    raise ValueError("Unexpected frame dimensions or index")
                data = self.rfile.read(size)
                if len(data) != size:
                    raise ValueError("Incomplete frame")
                audit.record(kind, i, data)
                if kind == "frame":
                    (work/f"frame-{i}.bin").write_bytes(data)
                self.reply(200)
            except (KeyError, TypeError, ValueError, OSError) as error:
                self.reply(400, str(error).encode())
                result["error"] = str(error)
                done.set()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}{prefix}"
        args = [browser, "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--disable-component-update",
                "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                "--enable-unsafe-webgpu", f"--user-data-dir={work/'profile'}"]
        if not windowed:
            args.append("--headless")
        if window_size:
            args.append(f"--window-size={window_size[0]},{window_size[1]}")
        if ozone == "xvfb":
            auth = work.resolve()/"xauth"
            auth.touch(mode=0o600)
            args = ["xvfb-run", "-a", "-f", str(auth), "--server-args=-screen 0 1440x1000x24",
                    *args, "--ozone-platform=x11"]
        elif ozone:
            args.append(f"--ozone-platform={ozone}")
        if software:
            args.extend(["--enable-unsafe-swiftshader", "--use-webgpu-adapter=swiftshader"])
        else:
            args.append("--enable-gpu")
            if sys.platform.startswith("linux"):
                args.extend(["--enable-features=Vulkan", "--use-angle=vulkan"])
                if not windowed:
                    args.append("--disable-vulkan-surface")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with (work/"browser.log").open("wb") as log, subprocess.Popen(
                    [*args, url], stdout=log, stderr=log, start_new_session=ozone == "xvfb") as process:
                deadline = monotonic() + timeout
                try:
                    while not done.wait(.2):
                        if process.poll() is not None:
                            raise RuntimeError(f"Browser exited ({process.returncode})")
                        if monotonic() > deadline:
                            raise TimeoutError(f"Browser did not finish within {timeout}s")
                finally:
                    if process.poll() is None:
                        if ozone == "xvfb":
                            os.killpg(process.pid, signal.SIGTERM)
                        else:
                            process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
        except (RuntimeError, TimeoutError) as error:
            tail = (work/"browser.log").read_text(errors="replace")[-2000:]
            raise RuntimeError(f"{error}\n{tail}") from error
        finally:
            server.shutdown()
            thread.join()
    if "error" in result:
        raise RuntimeError(result["error"] + "\n" + (work/"browser.log").read_text(errors="replace")[-3000:])
    return result["timings"]


def read_frames(work, nx, ny, count, pigments=1, *, coats=None, lifting=False, brushes=0):
    stride = field_stride(pigments, coats)
    cells = nx * ny
    for i in range(count):
        data = (work/f"frame-{i}.bin").read_bytes()
        fields = np.frombuffer(data, dtype="<f4", count=cells*stride).reshape(ny, nx, stride)
        rgba = np.frombuffer(data, dtype=np.uint8, offset=fields.nbytes, count=cells*4).reshape(ny, nx, 4)
        offset = fields.nbytes + rgba.nbytes
        if lifting or brushes:
            lifted = None
            if lifting:
                lifted = np.frombuffer(data, dtype="<f4", offset=offset, count=(1+pigments)*cells)
                lifted = lifted.reshape(1+pigments, ny, nx)
                offset += lifted.nbytes
            remaining = np.frombuffer(data, dtype="<f8", offset=offset).reshape(brushes, 1+pigments)
            yield fields, rgba[:, :, :3], remaining, lifted
        else:
            if len(data) != offset:
                raise ValueError("Unexpected frame data after image")
            yield fields, rgba[:, :, :3]
