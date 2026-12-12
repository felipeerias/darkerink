# SPDX-License-Identifier: MPL-2.0
"""Paired tests across the completed material replays."""
import json

import numpy as np
from PIL import Image

from benchmarks.tools.compare import PIGMENTS, WATER
from .oracle import MATERIAL_CASES, mass_limit


def _final(directory):
    run = json.loads((directory/"run.json").read_text())
    last = run["observations"][-1]["frame"]
    with np.load(directory/(last+".npz"), allow_pickle=False) as archive:
        fields = {k: archive[k].astype(float) for k in (*WATER, *PIGMENTS)}
    with Image.open(directory/(last+".png")) as image:
        return run["scene"], fields, np.array(image, dtype=int)


def paired_checks(directory):
    errors = []
    stock, dilute = [_final(directory/case) for case in ("ink-stock", "ink-dilute")]
    scene, fields, rgb = stock
    area = scene["spacing_mm"]**2
    dose = scene["actions"][0]["pigment_ug"]["carbon"]
    ratio = dose/dilute[0]["actions"][0]["pigment_ug"]["carbon"]
    ink_error = np.abs(fields["deposited"]-ratio*dilute[1]["deposited"]).sum()*area
    limit = mass_limit(dose, scene["observations_s"][-1], scene["step_s"])
    if ink_error > limit or rgb.sum() >= dilute[2].sum():
        errors.append("Ink dilution lost proportional deposition or relative darkness")
    for i in range(len(scene["observations_s"])):
        with (np.load(directory/"ink-stock"/f"frame-{i:03d}.npz", allow_pickle=False) as a,
              np.load(directory/"ink-dilute"/f"frame-{i:03d}.npz", allow_pickle=False) as b):
            if any(not np.array_equal(a[k], b[k]) for k in WATER):
                errors.append(f"Ink dilution changed the carrier at checkpoint {i}")

    wet, blue, yellow = [_final(directory/case) for case in
                         ("wet-mix", "glaze-blue-over-yellow", "glaze-yellow-over-blue")]
    scene = wet[0]
    loads = np.array([sum(a["pigment_ug"].get(p, 0.) for a in scene["actions"]) for p in scene["paints"]])
    limits = mass_limit(loads, scene["observations_s"][-1], scene["step_s"])
    for glaze in (blue, yellow):
        diff = np.abs(glaze[1]["deposited"] - wet[1]["deposited"]).sum(axis=(1, 2))*scene["spacing_mm"]**2
        if (diff > limits).any():
            errors.append("Changing glaze order changed local pigment inventories")
    contrasts = [int(np.abs(a[2]-b[2]).max()) for a, b in ((blue, yellow), (wet, blue), (wet, yellow))]
    if min(contrasts) <= 5:
        errors.append("Mixture and reversed coats lack the reference contrast")
    return dict(passed=not errors, errors=errors, stock_equivalent_l1_ug=float(ink_error),
                stock_limit_ug=limit, reversed_max_levels=contrasts[0],
                wet_vs_blue_max_levels=contrasts[1], wet_vs_yellow_max_levels=contrasts[2])


def compare_materials(out, candidates):
    results = {}
    adapter = None
    for candidate in candidates:
        directory = out/candidate
        cases = {}
        source = None
        for case in MATERIAL_CASES:
            meta = json.loads((directory/case/"pilot-run.json").read_text())
            report = json.loads((directory/case/"evaluation.json").read_text())
            timing = meta["timing"]
            if adapter is not None and adapter != timing["adapter"]:
                raise ValueError("Adapter changed between material replays")
            if source is not None and source != meta["source_sha256"]:
                raise ValueError("Build changed between material replays")
            adapter = timing["adapter"]
            source = meta["source_sha256"]
            cases[case] = dict(controls=report["controls"]["passed"], quality=report["quality_status"],
                               input_sha256=meta["input_bundle_sha256"], checkpoints=len(report["controls"]["checkpoints"]),
                               max_optics_levels=max(cp["optical_max_error_levels"] for cp in report["controls"]["checkpoints"]),
                               max_cpu_rgb_rmse=max(cp["rgb"]["rmse_levels"] for cp in report["strict_cpu"]["checkpoints"]),
                               median_ms=meta["warm_median_ms"], samples_ms=[r["completed_ms"] for r in timing["warm_samples"]],
                               buffer_bytes=timing["solver_buffer_bytes"]+timing["renderer_buffer_bytes"])
        pairs = paired_checks(directory)
        passed = pairs["passed"] and all(r["controls"] for r in cases.values())
        results[candidate] = dict(passed=passed, cases=cases, pairs=pairs, source_sha256=source)
        print(f"{candidate} material controls: {'PASS' if passed else 'FAIL'}", *pairs["errors"], flush=True)
    summary = dict(adapter=adapter, chromium=meta["chromium"], host=meta["host"], scale=meta["scale"],
                   solver_step_divisor=meta["solver_step_divisor"], candidates=results)
    (out/"materials.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    return all(r["passed"] for r in results.values())
