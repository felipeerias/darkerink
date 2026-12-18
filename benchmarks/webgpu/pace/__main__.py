# SPDX-License-Identifier: MPL-2.0
"""Measure complete browser frames, with audited fields and a same-grid CPU reference."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from ..browser import run_browser, replay_sources, read_frames
from ..oracle import prewet_input
from .compare import report
from .paper import SIZE_MM, paper_input, sheet_bytes
from .quality import score
from .scenes import CASES, CHECKS, FRAMES, HZ, PREWET, workload
from .targets import digest, reference_frames

HERE = Path(__file__).parent
VARIANTS = {"sweeps": dict(solver="sweeps"), "unsplit": dict(solver="unsplit"),
            "raster": dict(solver="sweeps", raster=True),
            "parallel": dict(solver="sweeps", raster=True, parallel=True, sparse=True)}


def assets(variant):
    files = replay_sources(variant["solver"])
    files["replay.js"] = (HERE/"run.js").read_bytes()
    files["playback.js"] = (HERE/"playback.js").read_bytes()
    return files


def add_paper(files, width):
    surface = paper_input(width)
    files[surface["url"]] = sheet_bytes(width)
    return surface


def preview(widths, variant, stock=None, prewet=None):
    files = assets(variant)
    del files["replay.js"], files["observation.js"]
    files["studio.html"] = (HERE/"index.html").read_bytes()
    files["viewer.js"] = (HERE/"viewer.js").read_bytes()
    bundles = {w: {c: workload(c, w) for c in CASES} for w in widths}
    surfaces = {w: add_paper(files, w) for w in widths} if variant.get("parallel") else {}
    wetting = {layer: prewet_input(dict(PREWET, layer=layer), SIZE_MM) for layer in ("surface", "pore")}
    files["inputs.json"] = json.dumps(dict(cases=CASES, bundles=bundles, variant=variant, surfaces=surfaces,
                                          wetting=wetting, prewet=prewet,
                                          stock=stock or ("coldpress" if surfaces else "flat"), hz=HZ),
                                     allow_nan=False).encode()
    return files


def serve_preview(args, parser):
    from ..studio import serve
    if args.case or len(args.variant or []) > 1 or args.out:
        parser.error("--serve displays all four scenes for a single variant without an output directory")
    variant = VARIANTS[(args.variant or ["parallel"])[0]]
    files = preview(args.width or [480, 960], variant, args.paper, args.prewet)
    with serve(files, args.port) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/ in a WebGPU browser. Ctrl+C stops the server.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def summarize(samples, paced=False, count=FRAMES):
    service, gaps, submit, advance, fps = [], [], [], [], []
    callbacks_after_next_submit = 0
    for sample in samples:
        rows = sample["frames"]
        if [r["tick"] for r in rows] != list(range(1, count+1)):
            raise ValueError("Incomplete frame trace")
        starts = np.array([r["start_ms"] for r in rows])
        done = np.array([r["done_ms"] for r in rows])
        js = np.array([r["advance_js_ms"] for r in rows])
        queued = np.array([r["submit_ms"] for r in rows])
        if (not np.isfinite([starts, done, js, queued]).all() or np.any(queued < js) or np.any(js < 0)
                or np.any(done-starts+1e-5 < queued) or np.any(np.diff(starts) < 0)
                or starts[-1] <= starts[0]):
            raise ValueError("Invalid frame trace")
        # A callback delivered after the next submission includes time for
        # which JS was busy drawing that frame. Exclude equal timer readings.
        callbacks_after_next_submit += int(np.sum(done[:-1] > starts[1:] + queued[1:] + 1e-5))
        gaps.extend(np.diff(starts))
        service.extend(done-starts)
        submit.extend(queued)
        advance.extend(js)
        fps.append(1000*(len(rows)-1)/(starts[-1]-starts[0]) if paced
                   else 1000*len(rows)/(done[-1]-starts[0]))

    def stats(series):
        return dict(zip(("p50", "p95", "p99", "max"), np.percentile(series, [50, 95, 99, 100]).tolist()))

    return dict(fps=float(np.median(fps)), runs_fps=fps, completion_ms=stats(service),
                gap_ms=stats(gaps), submit_ms=stats(submit), advance_js_ms=stats(advance),
                callbacks_after_next_submit=callbacks_after_next_submit,
                over_budget=float(np.mean(np.array(service) > 1000/HZ)),
                long_gaps=int(np.sum(np.array(gaps) > 1.5*1000/HZ)), frames=len(service))


def run(args, case, variant, width, targets, source):
    payload = workload(case, width, args.paper, args.prewet)
    files = source.copy()
    if args.paper == "coldpress":
        add_paper(files, width)
    ticks = payload.pop("times")
    payload.update(ticks=ticks, times=[i/HZ for i in CHECKS], checks=CHECKS, hz=HZ)
    scene_hash = digest(payload)
    payload.update(variant=VARIANTS[variant], paced=args.paced, repeat=args.repeat, software=args.software)
    out = args.out/str(width)/case/variant
    out.mkdir(parents=True, exist_ok=False)
    spec = payload["spec"]
    print(f"{case} {width} × {spec['ny']} {args.paper} {args.prewet or 'dry'} {variant}", flush=True)
    with TemporaryDirectory(dir=out) as tmp:
        timing = run_browser(args.browser, payload, files, Path(tmp), software=args.software,
                             windowed=args.windowed, timeout=args.timeout, ozone=args.ozone,
                             window_size=(max(1100, width+80), max(840, spec["ny"]+160)))
        frames = read_frames(Path(tmp), width, spec["ny"], len(CHECKS), len(spec.get("colourants", [None])),
                             coats=spec["coats"], brushes=len(payload["strokes"]))
        quality = score(targets, frames, spec["spacing"], out, coats=spec["coats"])
    stats = summarize(timing["warm_samples"], args.paced)
    record = dict(case=case, width=width, height=spec["ny"], variant=variant, config=VARIANTS[variant],
                  paper=args.paper, prewet=args.prewet,
                  mode="paced" if args.paced else "serial", hz=HZ, controls=quality, metrics=stats,
                  adapter=timing["adapter"], chromium=args.version, platform=platform.platform(), windowed=args.windowed,
                  ozone=args.ozone, scorer_sha256=hashlib.sha256((HERE/"quality.py").read_bytes()).hexdigest(),
                  input_sha256=scene_hash, cpu_target=targets.name, explicit_gpu_bytes=timing["explicit_gpu_bytes"],
                  cold_setup_ms=timing["cold_setup_ms"], viewport=timing["viewport"],
                  warm_setup_ms=[r["setup_ms"] for r in timing["warm_samples"]],
                  build={k: hashlib.sha256(v).hexdigest() for k, v in source.items()})
    if args.paced:
        record["redraw"] = summarize([dict(frames=timing["redraw"])], paced=True, count=HZ)
    raw = dict(record, samples=timing["warm_samples"], redraw_frames=timing.get("redraw"))
    (out/"run.json").write_text(json.dumps(raw, allow_nan=False, indent=2)+"\n")
    print(f"  {'PASS' if quality['passed'] else 'FAIL'}  {stats['fps']:.1f} fps  "
          f"p95 {stats['completion_ms']['p95']:.2f} ms  JS advance {stats['advance_js_ms']['p95']:.2f} ms  "
          f"{stats['long_gaps']} long gaps", flush=True)
    if not quality["passed"]:
        print([c["errors"] for c in quality["checkpoints"]], flush=True)
    return record


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m benchmarks.webgpu pace", description=__doc__)
    p.add_argument("out", type=Path, nargs="?")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--serve", action="store_true", help="Preview the same frames on loopback")
    mode.add_argument("--compare", type=Path, nargs=2, metavar=("BEFORE", "AFTER"))
    p.add_argument("--max-regression", type=float, help="Fail comparison if any p95 increases by more than this percent")
    p.add_argument("--port", type=int, default=8074)
    p.add_argument("--cache", type=Path, default=Path("tmp/pace/targets"))
    p.add_argument("--width", type=int, action="append")
    p.add_argument("--case", choices=CASES, action="append")
    p.add_argument("--paper", choices=("flat", "coldpress"), help="Benchmark stock or initial preview selection")
    p.add_argument("--prewet", choices=("surface", "pore"), help="Prewet a central strip before the first stroke")
    p.add_argument("--variant", choices=VARIANTS, action="append")
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--browser", default="chromium")
    p.add_argument("--windowed", action="store_true")
    p.add_argument("--ozone", choices=("x11", "wayland", "xvfb"), help="Select a Chromium display backend on Linux")
    p.add_argument("--software", action="store_true")
    p.add_argument("--paced", action="store_true", help="Submit at display callbacks up to 60 Hz")
    args = p.parse_args(argv)
    if args.max_regression is not None and not np.isfinite(args.max_regression):
        p.error("Regression threshold must be finite")
    if args.compare:
        try:
            return report(args.compare, args.max_regression)
        except (ValueError, OSError, KeyError) as e:
            p.error(str(e))
    if args.max_regression is not None:
        p.error("--max-regression requires --compare")
    variants = list(dict.fromkeys(args.variant or ["parallel"]))
    if args.paper == "coldpress" and any(not VARIANTS[v].get("parallel") for v in variants):
        p.error("Cold-press transport requires the parallel solver")
    if any(w < 48 or w % 3 for w in args.width or ()):
        p.error("Choose widths divisible by three and at least 48 pixels")
    if "parallel" in variants and any(w > 1024 for w in args.width or ()):
        p.error("The parallel solver supports up to 1024 cells per axis")
    if args.serve:
        return serve_preview(args, p)
    args.paper = args.paper or "flat"
    if not args.out:
        p.error("Choose a fresh output directory or --serve")
    if args.out.exists():
        p.error(f"{args.out} already exists. Choose a fresh output directory")
    if args.paced or args.ozone:
        args.windowed = True
    args.browser = shutil.which(args.browser)
    if not args.browser or not 1 <= args.repeat <= 30 or args.timeout < 1:
        p.error("Choose an installed browser, 1–30 repeats and positive timeout")
    args.version = subprocess.check_output([args.browser, "--version"], text=True).strip()
    args.out.mkdir(parents=True, exist_ok=False)
    sources = {v: assets(VARIANTS[v]) for v in variants}
    results = []
    for width in dict.fromkeys(args.width or [480]):
        for case in dict.fromkeys(args.case or CASES):
            targets = reference_frames(case, width, args.cache, args.paper, args.prewet)
            for variant in variants:
                record = run(args, case, variant, width, targets, sources[variant])
                if results and results[0]["adapter"] != record["adapter"]:
                    raise RuntimeError("Adapter changed during measurement")
                results.append(record)
                (args.out/"summary.json").write_text(json.dumps(results, allow_nan=False, indent=2)+"\n")
    return 0 if all(r["controls"]["passed"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
