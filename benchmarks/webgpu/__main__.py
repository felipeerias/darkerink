# SPDX-License-Identifier: MPL-2.0
"""Run WebGPU transport candidates in Chromium and score their checkpoints."""
import argparse
from copy import copy
import hashlib
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import brushes, materials
from .browser import ASSETS, read_frames, replay_sources, run_browser
from .oracle import MATERIAL_CASES, SOURCES, evaluate, export_run, prepare
from .suite import compare_suite


def configuration(candidate, case, bundle, accelerated):
    """Choose kernels before replay. Never retry a failed control with another solver."""
    spec = bundle["spec"]
    relief = spec.get("surface") is not None
    if candidate != "sweeps" and (accelerated or relief):
        raise ValueError("Parallel or relief cases require sweeps")
    config = dict(solver=candidate, parallel=relief, raster=False, sparse=False)
    exclusions = {}
    if accelerated:
        config.update(parallel=True, sparse=True)
        if len(spec.get("colourants", [None])) > 2 or max(spec["nx"], spec["ny"]) > 1024:
            if relief:
                raise ValueError("Relief exceeds parallel sweep limits")
            config["parallel"] = False
            exclusions["parallel"] = "Parallel sweeps support two pigments and at most 1024 cells per axis"
        if not bundle.get("strokes"):
            exclusions["raster"] = "No brush in this workload"
        elif case in ("brush-turn-edge", "brush-deposit-only", "wet-cross-flat", "wet-cross-tooth",
                      "simultaneous"):
            # The trailing tuft can cross a boundary even when every pose is inside.
            exclusions["raster"] = "Clipped brush contact requires the ordinary brush map"
        elif max(spec["nx"], spec["ny"]) > 4095:
            exclusions["raster"] = "Sheet exceeds strip coordinate range"
        else:
            config["raster"] = True
    return config, exclusions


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
        config, exclusions = configuration(candidate, case, bundle, args.parallel)
        bundle.update(candidate=candidate, repeat=args.repeat, software=args.software, variant=config)
        sources = replay_sources(candidate)
        timing = run_browser(browser, bundle, sources, work, software=args.software, windowed=args.windowed,
                             timeout=args.timeout, ozone=args.ozone)
        if timing["variant"] != config:
            raise RuntimeError("Browser used an unexpected configuration")
        spec = bundle["spec"]
        frames = read_frames(work, spec["nx"], spec["ny"], len(bundle["times"]), len(spec.get("colourants", [None])),
                             coats=spec.get("coats"), lifting=spec.get("lifting", False),
                             brushes=len(bundle.get("strokes", [])))
        export = work / "export"
        export.mkdir()
        export_run(scene, frames, export, surface=spec.get("surface"))
        assessment = evaluate(scene, case, export, refine_time=args.refine_reference)
        revision_files = {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()}
        times = [r["completed_ms"] for r in timing["warm_samples"]]
        meta = {"config": config, "exclusions": exclusions,
                "candidate": candidate, "case": case, "cells_xy": [spec["nx"], spec["ny"]],
                "physical_end_s": bundle["times"][-1], "scale": args.scale,
                "solver_step_divisor": args.solver_step_divisor, "solver_maximum_step_s": spec["step"],
                "shifted": args.shifted and case == "finite-drop", "software_requested": args.software, "windowed": args.windowed,
                "chromium": subprocess.check_output([browser, "--version"], text=True).strip(),
                "host": platform.platform(), "ozone": args.ozone, "source_sha256": revision_files, "input_bundle_sha256": bundle_hash, "timing": timing,
                "warm_median_ms": statistics.median(times)}
        for name, obj in [("pilot-run", meta), ("evaluation", assessment)]:
            (export/f"{name}.json").write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")
        export.rename(directory)
    passed = assessment["controls"]["passed"]
    if exclusions:
        print(f"{case} exclusions: {exclusions}", flush=True)
    print(f"{candidate} / {case}: controls={'PASS' if passed else 'FAIL'}, quality={assessment['quality_status']}, "
          f"warm {meta['warm_median_ms']:.2f} ms, {directory}", flush=True)
    return assessment, meta


def campaign(args, browser, candidates):
    """Qualify a complete build/step pair, retaining the raw reports for review."""
    from .drop_quality import PROFILE, TARGETS, verdict
    from .exchange_oracle import analytical_runs

    args.out.mkdir(parents=True, exist_ok=False)
    results = {}
    adapter = None
    for candidate in candidates:
        cases = {}
        build = None
        campaign_config = None
        for case in ("dry-idle", "flooded-prefix", "finite-drop", "shifted", "reserve-drop"):
            options = copy(args)
            if case == "shifted":
                options.shifted = True
                options.out = args.out / case
            report, meta = run(options, browser, candidate, "finite-drop" if options.shifted else case)
            timing = meta["timing"]
            if adapter is not None and adapter != timing["adapter"]:
                raise RuntimeError("Adapter changed within campaign")
            adapter = timing["adapter"]
            if build is not None and build != meta["source_sha256"]:
                raise RuntimeError("Candidate changed within campaign")
            build = meta["source_sha256"]
            if campaign_config is not None and campaign_config != meta["config"]:
                raise RuntimeError("Configuration changed within campaign")
            campaign_config = meta["config"]
            control = report["controls"]["passed"]
            status = report["quality_status"]
            if case in ("dry-idle", "flooded-prefix"):
                status = "passed" if control else "failed"
            cases[case] = dict(status=status, controls=control, strict_cpu=report["strict_cpu"]["passed"],
                               config=meta["config"], exclusions=meta["exclusions"],
                               input_sha256=meta["input_bundle_sha256"], median_ms=meta["warm_median_ms"],
                               samples_ms=[r["completed_ms"] for r in timing["warm_samples"]],
                               buffer_bytes=timing["solver_buffer_bytes"] + timing["renderer_buffer_bytes"])
        rows = list(analytical_runs(browser, candidate, args.solver_step_divisor, args.windowed, args.software,
                                    expected_adapter=adapter, variant=campaign_config, ozone=args.ozone))
        if build != {name: hashlib.sha256(data).hexdigest() for name, data in replay_sources(candidate).items()}:
            raise RuntimeError("Candidate changed during analytical checks")
        if len(rows) != 50 or len({(r["mode"], r["time_s"]) for r in rows}) != 50:
            raise RuntimeError("The fixed drop profile requires 50 distinct analytical observations")
        for row in rows:
            row["passed"] = bool(row["passed"])
        failed = [dict(mode=r["mode"], time_s=r["time_s"]) for r in rows if not r["passed"]]
        status = verdict([r["status"] for r in cases.values()] + ["passed" if rows and not failed else "failed"])
        results[candidate] = dict(cases=cases, source_sha256=build, analytical_config=campaign_config,
                                  analytical_checks=len(rows),
                                  failed_checks=failed, status=status, eligible=status == "passed")
        (args.out/candidate/"analytical.json").write_text(json.dumps(rows, default=float, allow_nan=False, indent=2)+"\n")
        print(f"{candidate}: {status}, {len(rows)-len(failed)}/{len(rows)} analytical checks", flush=True)
    summary = dict(profile=PROFILE, targets_sha256=hashlib.sha256(TARGETS.read_bytes()).hexdigest(),
                   solver_step_divisor=args.solver_step_divisor, chromium=meta["chromium"], host=meta["host"],
                   adapter=adapter, ozone=args.ozone, windowed=args.windowed, candidates=results)
    (args.out/"comparison.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    return all(r["eligible"] for r in results.values())


def main():
    if sys.argv[1:2] == ["smoke"]:
        from .smoke import main as smoke
        return smoke(sys.argv[2:])
    if sys.argv[1:2] == ["pace"]:
        from .pace.__main__ import main as measure
        return measure(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--candidate", action="append", choices=sorted(p.parent.name for p in (ASSETS/"candidates").glob("*/index.js")))
    parser.add_argument("--parallel", action="store_true",
                        help="Exercise parallel sweeps, strip raster and sparse optics where supported, recording exclusions")
    parser.add_argument("--case", action="append", choices=list(SOURCES))
    parser.add_argument("--materials", action="store_true", help="Run all ink, overlap, glaze and flooded-sheet cases")
    parser.add_argument("--brushes", action="store_true", help="Run moving brushes, crossings and paired blot tests")
    parser.add_argument("--campaign", action="store_true", help="Require all drop quality and analytical checks")
    parser.add_argument("--scale", type=int, default=1, help="Multiply cells per axis at fixed sheet size")
    parser.add_argument("--until", type=float, help="Stop at this physical time in seconds")
    parser.add_argument("--shifted", action="store_true", help="Change the finite drop position and dose")
    parser.add_argument("--browser", help="Path or command name of a Chromium-family browser")
    parser.add_argument("--windowed", action="store_true", help="Use the desktop display to access a hardware adapter unavailable in headless mode")
    parser.add_argument("--ozone", choices=("x11", "wayland", "xvfb"), help="Select a windowed Linux display backend")
    parser.add_argument("--software", action="store_true", help="Explicitly request SwiftShader")
    parser.add_argument("--refine-reference", type=int, default=1, help="Also score against this many CPU time subdivisions on the same grid")
    parser.add_argument("--solver-step-divisor", type=int, default=1,
                        help="Divide only the candidate's maximum time step, keeping the reference and observation times fixed")
    parser.add_argument("--repeat", type=int, default=3, help="Warm runs per candidate and scene")
    parser.add_argument("--timeout", type=int, default=240, help="Browser wall-clock limit per case in seconds")
    args = parser.parse_args()
    if args.ozone:
        args.windowed = True
    browsers = [args.browser] if args.browser else ["chromium", "google-chrome", "chrome"]
    browser = next(filter(None, map(shutil.which, browsers)), None)
    if not browser:
        parser.error("Supply --browser with an installed Chromium executable")
    if min(args.repeat, args.scale, args.timeout, args.refine_reference, args.solver_step_divisor) < 1:
        parser.error("repeat, scale, timeout and both time subdivision factors must be positive")
    candidates = list(dict.fromkeys(args.candidate or ["sweeps", "unsplit"]))
    if args.parallel or (args.case and "wet-cross-tooth" in args.case):
        if args.candidate and candidates != ["sweeps"]:
            parser.error("--parallel and wet-cross-tooth require the sweeps candidate")
        candidates = ["sweeps"]
    if args.brushes:
        if args.campaign or args.materials or args.case or args.shifted or args.until is not None or args.out.exists():
            parser.error("Brush comparisons require a fresh directory and complete scenes")
        args.case = brushes.BRUSH_CASES
    if args.materials:
        if args.campaign or args.case or args.shifted or args.until is not None or args.out.exists():
            parser.error("Material comparisons require a fresh directory and complete scenes")
        args.case = MATERIAL_CASES
    if args.campaign:
        if args.case or args.shifted or args.scale != 1 or args.until is not None or args.out.exists():
            parser.error("A campaign needs a fresh output path and the complete standard workloads")
        return 0 if campaign(args, browser, candidates) else 1
    ok = True
    for case in dict.fromkeys(args.case or ["dry-idle", "finite-drop", "flooded-prefix"]):
        for candidate in candidates:
            report, _ = run(args, browser, candidate, case)
            ok = report["controls"]["passed"] and ok
    if args.materials:
        ok = compare_suite(args.out, candidates, "materials", MATERIAL_CASES, materials.paired_checks) and ok
    if args.brushes:
        ok = compare_suite(args.out, candidates, "brushes", brushes.BRUSH_CASES, brushes.paired_checks) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
