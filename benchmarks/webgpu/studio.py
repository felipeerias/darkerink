# SPDX-License-Identifier: MPL-2.0
"""Serve the brush workbench on loopback, exposing only its bundled inputs and modules."""
import argparse
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from .browser import replay_sources
from .oracle import prepare


def resources(scale):
    files = {}
    for candidate in ("sweeps", "unsplit"):
        files.update(replay_sources(candidate))
    del files["replay.js"], files["observation.js"]
    for name in ("studio.html", "studio.js"):
        files[name] = Path(__file__).with_name(name).read_bytes()
    cases = {case: prepare(case, scale=scale)[1] for case in
             ("wet-cross-flat", "simultaneous", "brush-turn-edge", "brush-deposit-only")}
    ink = cases["brush-turn-edge"]
    sketch = deepcopy(cases["wet-cross-flat"])
    sketch["spec"]["colourants"].append(ink["spec"]["colourant"])
    sketch["spec"]["paints"].append("carbon")
    sketch["optics"]["spectra"].append({k: ink["optics"][k] for k in ("k", "s")})
    sketch["strokes"] = []
    cases["sketch"] = sketch
    files["inputs.json"] = json.dumps(cases, allow_nan=False).encode()
    return files


def serve(files, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            name = "studio.html" if self.path == "/" else self.path.removeprefix("/")
            if name not in files:
                return self.send_error(404)
            mime = {".html": "text/html", ".js": "text/javascript", ".json": "application/json"}
            self.send_response(200)
            content_type = mime.get(Path(name).suffix, "text/plain") + "; charset=utf-8"
            self.send_header("Content-Type", "application/octet-stream" if name.endswith(".bin") else content_type)
            self.send_header("Content-Length", str(len(files[name])))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(files[name])

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8073)
    parser.add_argument("--scale", type=int, choices=range(1, 17), default=6, help="Cells per axis relative to the bench")
    args = parser.parse_args()
    with serve(resources(args.scale), args.port) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/ in a WebGPU browser. Ctrl+C stops the server.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
