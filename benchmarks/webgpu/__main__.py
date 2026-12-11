# SPDX-License-Identifier: MPL-2.0
"""Run WebGPU transport candidates in Chromium and score their checkpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
from tempfile import TemporaryDirectory

from .browser import ASSETS, read_frames, replay_sources, run_browser
from .oracle import evaluate, export_run, prepare


def run(args, browser, candidate, case):
    scene, bundle = prepare(case, args.scale, args.shifted and case == "finite-drop", args.until)
    directory = args.out / candidate / case
    if directory.exists():
        raise ValueError(f"Result already exists: {directory}. Choose a new output directory.")
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as scratch:
        work = Path(scratch)
        bundle_hash = hashlib.sha256(json.dumps(bundle, sort_keys=True, allow_nan=False).encode()).hexdigest()
        # Keep the scene, prescribed observations and CPU scoring clock fixed.
        bundle["spec"]["step"] /= args.solver_step_divisor
        bundle.update(candidate=candidate, repeat=args.repeat, software=args.software)
        sources = replay_sources(candidate)
        timing = run_browser(browser, bundle, sources, work, software=args.software, windowed=args.windowed, timeout=args.timeout)
        spec = bundle["spec"]
        frames = read_frames(work, spec["nx"], spec["ny"], len(bundle["times"]))
        export = work / "export"
        export.mkdir()
        export_run(scene, frames, export)
        assessment = evaluate(scene, case, export, refine_time=args.refine_reference)
        revision_files = {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()}
        times = [r["completed_ms"] for r in timing["warm_samples"]]
        meta = {"candidate": candidate, "case": case, "cells_xy": [spec["nx"], spec["ny"]],
                "physical_end_s": bundle["times"][-1], "scale": args.scale,
                "solver_step_divisor": args.solver_step_divisor, "solver_maximum_step_s": spec["step"],
                "shifted": args.shifted and case == "finite-drop", "software_requested": args.software, "windowed": args.windowed,
                "chromium": subprocess.check_output([browser, "--version"], text=True).strip(),
                "host": platform.platform(), "source_sha256": revision_files, "input_bundle_sha256": bundle_hash, "timing": timing,
                "warm_median_ms": statistics.median(times)}
        for name, obj in [("pilot-run", meta), ("evaluation", assessment)]:
            (export/f"{name}.json").write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")
        export.rename(directory)
    passed = assessment["controls"]["passed"]
    print(f"{candidate} / {case}: controls={'PASS' if passed else 'FAIL'}, "
          f"warm {meta['warm_median_ms']:.2f} ms, {directory}", flush=True)
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--candidate", action="append", choices=sorted(p.parent.name for p in (ASSETS/"candidates").glob("*/index.js")))
    parser.add_argument("--case", action="append", choices=["dry-idle", "finite-drop", "flooded-prefix"])
    parser.add_argument("--scale", type=int, default=1, help="Multiply cells per axis at fixed sheet size")
    parser.add_argument("--until", type=float, help="Stop at this physical time in seconds")
    parser.add_argument("--shifted", action="store_true", help="Change the finite drop position and dose")
    parser.add_argument("--browser", help="Path or command name of a Chromium-family browser")
    parser.add_argument("--windowed", action="store_true", help="Use the desktop display to access a hardware adapter unavailable in headless mode")
    parser.add_argument("--software", action="store_true", help="Explicitly request SwiftShader")
    parser.add_argument("--refine-reference", type=int, default=1, help="Also score against this many CPU time subdivisions on the same grid")
    parser.add_argument("--solver-step-divisor", type=int, default=1,
                        help="Divide only the candidate's maximum time step, keeping the reference and observation times fixed")
    parser.add_argument("--repeat", type=int, default=3, help="Warm runs per candidate and scene")
    parser.add_argument("--timeout", type=int, default=240, help="Browser wall-clock limit per case in seconds")
    args = parser.parse_args()
    browsers = [args.browser] if args.browser else ["chromium", "google-chrome", "chrome"]
    browser = next(filter(None, map(shutil.which, browsers)), None)
    if not browser:
        parser.error("Supply --browser with an installed Chromium executable")
    if min(args.repeat, args.scale, args.timeout, args.refine_reference, args.solver_step_divisor) < 1:
        parser.error("repeat, scale, timeout and both time subdivision factors must be positive")
    ok = True
    for case in dict.fromkeys(args.case or ["dry-idle", "finite-drop", "flooded-prefix"]):
        for candidate in dict.fromkeys(args.candidate or ["sweeps", "unsplit"]):
            ok = run(args, browser, candidate, case) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
