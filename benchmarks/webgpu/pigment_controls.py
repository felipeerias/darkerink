# SPDX-License-Identifier: MPL-2.0
"""Isolate pigment drift at the first wet checkpoint by disabling individual mechanisms."""
import argparse
import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np

from benchmarks.webgpu.browser import ASSETS, read_frames, replay_sources, run_browser
from benchmarks.webgpu.exchange_oracle import analytical_runs
from benchmarks.webgpu.oracle import mass_limit, prepare


def run(browser, candidate, divisor, windowed, software, scale=1):
    sources = replay_sources(candidate)
    for mode in ("full", "local only", "flow only", "all off", "capture only", "infiltration only"):
        scene, bundle = prepare("finite-drop", scale=scale, until=2.5)
        spec = bundle["spec"]
        paper, paint = spec["paper"], spec["colourant"]
        if mode in ("local only", "all off", "capture only", "infiltration only"):
            paper.update(surface_diffusivity_mm2_s=0., pore_diffusivity_mm2_s=0.)
        if mode in ("flow only", "all off", "capture only"):
            paper.update(infiltration_per_s=0., evaporation_ug_mm2_s=0.)
        if mode in ("flow only", "all off", "infiltration only"):
            paint.update(capture_per_s=0., release_per_s=0.)
        if mode == "capture only":
            paint["release_per_s"] = 0.
        if mode == "infiltration only":
            paper["evaporation_ug_mm2_s"] = 0.
        spec["step"] /= divisor
        bundle.update(candidate=candidate, repeat=1, software=software)
        dose = scene["actions"][0]["pigment_ug"]["ultramarine"]
        end = bundle["times"][-1]
        limit = mass_limit(dose, end, scene["step_s"])
        with TemporaryDirectory() as scratch:
            work = Path(scratch)
            run_browser(browser, bundle, sources, work, software=software, windowed=windowed, timeout=90)
            for time, (state, _) in zip(bundle["times"], read_frames(work, spec["nx"], spec["ny"], len(bundle["times"])), strict=True):
                if not np.isfinite(state).all() or (state < 0).any():
                    raise ValueError("Invalid inventory in pigment control")
                if time == end:
                    # The deposited slot already includes the pore-origin and sealed subsets.
                    accounted = state[..., 2:5].sum(dtype=np.float64)*spec["spacing"]**2
                    residual = dose-accounted
                    # A uniform dye concentration follows the water through every face.
                    # This detects a conservative transfer going to the wrong neighbour.
                    tracer_error = None
                    if mode == "flow only":
                        concentration = dose / scene["actions"][0]["water_ug"]
                        expected = concentration * state[..., 0].astype(float)
                        tracer_error = np.abs(state[..., 2] - expected).sum()*spec["spacing"]**2
                    yield dict(candidate=candidate, scale=scale, solver_step_divisor=divisor, mode=mode,
                               pigment_residual_ug=residual, tracer_l1_ug=tracer_error, limit_ug=limit,
                               passed=abs(residual) <= limit and (tracer_error is None or tracer_error <= limit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", default="sweeps", choices=sorted(p.parent.name for p in (ASSETS/"candidates").glob("*/index.js")))
    parser.add_argument("--browser", default="chromium")
    parser.add_argument("--solver-step-divisor", type=int, default=32)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--analytic", action="store_true", help="Compare compartment fields with exact capture and rewetting solutions")
    parser.add_argument("--analytic-case", help="Run an individual named analytical case")
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--software", action="store_true")
    args = parser.parse_args()
    executable = shutil.which(args.browser)
    if not executable or args.output.exists() or min(args.solver_step_divisor, args.scale) < 1:
        parser.error("Specify an installed browser, a fresh CSV path and positive scale and step factors")
    options = (executable, args.candidate, args.solver_step_divisor, args.windowed, args.software, args.scale)
    if args.analytic or args.analytic_case:
        rows = list(analytical_runs(*options, only=args.analytic_case))
        if not rows:
            parser.error(f"Unknown analytical case: {args.analytic_case}")
    else:
        rows = list(run(*options))
    with args.output.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        checkpoint = f" at {row['time_s']} s" if "time_s" in row else ""
        print(f"{row['mode']}{checkpoint}: {row['pigment_residual_ug']:.7g} µg, {'PASS' if row['passed'] else 'FAIL'}")
    raise SystemExit(0 if all(r["passed"] for r in rows) else 1)
