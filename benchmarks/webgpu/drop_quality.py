# SPDX-License-Identifier: MPL-2.0
"""Fixed-source numerical acceptance profile for complete 40 × 30 drop replays."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .drop_refinement import FIELDS, differences, measure, trajectory
from .oracle import mass_limit, prepare

TARGETS = Path(__file__).with_name("drop-targets.npz")
PROFILE = "fixed-drop-v1"
TARGET_SHA256 = "915d461e32d1b2dde5bd736ae117bb560ddae6689b6d1071f9c50d9d20b0be15"
REFINEMENTS = ((1, 8), (1, 16), (1, 32), (2, 32), (4, 32))
METRICS = (*(name + "_l1_ug" for name in FIELDS), "surface_water_r90_mm_absdiff",
           "pore_water_axis_variance_contrast_absdiff", "rgb_rmse_levels")


def key(scene):
    return hashlib.sha256(json.dumps(scene, sort_keys=True, allow_nan=False).encode()).hexdigest()


def freeze(output):
    """Freeze only CPU fields. All comparisons use the same initial cell averages."""
    data = {}
    for case, shifted in [("finite-drop", False), ("finite-drop", True), ("reserve-drop", False)]:
        scene, _ = prepare(case, shifted=shifted)
        series = []
        for scale, divisor in REFINEMENTS:
            _, frames = trajectory((scene, scale, divisor, "fixed-cells"))
            series.append([[frame.fields[k] for k in FIELDS] for frame in frames.values()])
        data[key(scene)] = np.array(series)
    with output.open("xb") as f:
        np.savez_compressed(f, **data)


def verdict(statuses):
    if "failed" in statuses:
        return "failed"
    if not statuses or "unresolved" in statuses:
        return "unresolved"
    return "passed"


def compare_frame(candidate, references, spacing, dose, time, step):
    """Compare a candidate and a fixed dt/8 CPU budget against two finer targets."""
    base, earlier, temporal, coarser, spatial = references
    results = {}
    for axis, previous, target in (("time", earlier, temporal), ("space", coarser, spatial)):
        error = differences(candidate, target, spacing**2)
        budget = differences(base, target, spacing**2)
        increment = differences(previous, target, spacing**2)
        for metric in METRICS:
            if budget[metric] is None:
                # Shape is undefined below the study's 1% reservoir cutoff.
                # Absolute field errors still apply to every reservoir.
                continue
            if metric.endswith("_l1_ug"):
                supply = dose["water_ug"] if "water" in metric else dose["pigment_ug"]["ultramarine"]
                rounding = mass_limit(supply, time, step)
            elif metric == "rgb_rmse_levels":
                rounding = 1 / np.sqrt(candidate.rgb.size)  # one code in one channel
            else:
                rounding = np.finfo(np.float32).eps * max(1., budget[metric])
            row = results.setdefault(metric, {})
            if increment[metric] is None:
                row[axis] = {"status": "unresolved"}
                continue
            limit = float(budget[metric] + increment[metric] + rounding)
            passed = error[metric] is not None and error[metric] <= limit
            row[axis] = {"error": error[metric], "limit": limit,
                         "status": "passed" if passed else "failed"}

    for row in results.values():
        votes = [r["status"] for r in row.values()]
        row["status"] = votes[0] if len(votes) == 2 and votes[0] == votes[1] else "unresolved"
    return {"time_s": time, "metrics": results, "status": verdict([r["status"] for r in results.values()])}


def assess(scene, directory):
    """Return no verdict for a different grid, event schedule or dose."""
    if hashlib.sha256(TARGETS.read_bytes()).hexdigest() != TARGET_SHA256:
        raise ValueError("Drop references differ from the frozen numerical profile")
    with np.load(TARGETS, allow_pickle=False) as frozen:
        if key(scene) not in frozen:
            return None
        targets = frozen[key(scene)]
    spacing = scene["spacing_mm"]
    dose, = scene["actions"]
    checkpoints = []
    for i, time in enumerate(scene["observations_s"]):
        if time <= dose["time_s"]:
            continue  # exact source and blank already checked by the independent controls
        name = directory / f"frame-{i:03d}"
        with np.load(name.with_suffix(".npz"), allow_pickle=False) as archive:
            fields = {k: archive[k] if k.endswith("water") else archive[k][0] for k in FIELDS}
        with Image.open(name.with_suffix(".png")) as image:
            candidate = measure(fields, 1, spacing, dose, np.array(image))
        references = [measure(dict(zip(FIELDS, frame, strict=True)), 1, spacing, dose)
                      for frame in targets[:, i]]
        checkpoints.append(compare_frame(candidate, references, spacing, dose, time, scene["step_s"]))
    return {"profile": PROFILE, "targets_sha256": TARGET_SHA256,
            "status": verdict([cp["status"] for cp in checkpoints]), "checkpoints": checkpoints}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh path for the CPU reference archive")
    freeze(parser.parse_args().output)
