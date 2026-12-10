# SPDX-License-Identifier: MPL-2.0
"""Test a finite surface-storage depth against the three Fabriano wet preparations."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from reference.transport.sheet import PaintSheet
from .paint_washes import INITIAL_WATER, RADIUS, THRESHOLDS, quadrant
from .wash_research import PAPER, PIGMENT, RESULTS, SPAN, dose, finish, water_pattern


PREPARATIONS = {"I": ("grid", 1.), "II": ("islands", .5), "III": ("internal", 0.)}


def storage_sheet(shape, spacing, depth, wetted_faces=None):
    """An unresolved pocket at every cell must overflow to conduct across a face."""
    if not np.isfinite(depth) or depth < 0.:
        raise ValueError("Storage depth must be finite and nonnegative")
    sheet = PaintSheet(shape, spacing_mm=spacing, paper=PAPER, colourants=[PIGMENT])
    if depth:
        # Reuse the existing sill flux and connected-film dispersion. The
        # symmetric sills encode an effective storage depth on a flat sheet.
        for axis, film in enumerate((sheet.surface_water, sheet.surface_water.T)):
            if wetted_faces is None:
                sill = np.broadcast_to(depth, film[:, :-1].shape)
            else:
                wet = wetted_faces.T if axis else wetted_faces
                sill = np.where(wet[:, :-1] & wet[:, 1:], 0., depth)
            sheet._sill_rises.append((sill, sill))
    return sheet


def simulate(task):
    stage, depth, spacing, dt, keep_wet_paths = task
    radius = quadrant(SPAN, spacing)
    geometry, share = PREPARATIONS[stage]
    mask = water_pattern(radius.shape, spacing, geometry)
    disk = radius <= RADIUS
    if share and (np.any(disk & ~mask) or not np.isclose(mask.mean(), .36)):
        raise ValueError("Mesh must resolve initial wet area and cover the drop")
    sheet = storage_sheet(radius.shape, spacing, depth, mask if keep_wet_paths else None)
    if share:
        sheet.add(water=mask*(INITIAL_WATER*share/mask.mean()))
    sheet.add(layer="pore", water=INITIAL_WATER*(1.-share))
    dose(sheet, disk)
    error = finish(sheet, dt)
    deposit = sheet.deposited[0]
    area = 4*spacing**2
    diameters = [2*np.sqrt(area*np.count_nonzero(deposit >= cutoff)/np.pi) for cutoff in THRESHOLDS]
    return dict(stage=stage, storage_um=depth, keep_wet_paths=keep_wet_paths, spacing_mm=spacing, step_s=dt,
                diameter_mm=diameters, max_boundary_ug_mm2=max(deposit[-1].max(), deposit[:, -1].max()),
                drying_s=sheet.time_s, supplied_pigment_ug=4*sheet.supplied_pigment_ug[0],
                water_error_ug=4*error["water_error_ug"], pigment_error_ug=4*error["pigment_error_ug"][0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--out", type=Path, default=RESULTS/"storage.json")
    args = parser.parse_args()
    # Fractions of the known areal water loading, shared by all preparations.
    # Reserve the mixed preparation. Select on III early, then keep the
    # selected threshold for I/II, III late and the two refinement axes.
    with ProcessPoolExecutor(args.jobs, mp_context=get_context("spawn")) as pool:
        depths = [0., INITIAL_WATER/16, INITIAL_WATER/4, INITIAL_WATER, 4*INITIAL_WATER]
        train = list(pool.map(simulate, [("III", depth, .9375, 5., False) for depth in depths]))
        photos = json.loads((RESULTS/"stains.json").read_text())["panels"]
        target = next(p for p in photos if p["stage"] == "III" and p["deposition_stage"] == "early")
        early_mm = next(m["equivalent_diameter_mm"] for m in target["thresholds"]
                        if m["chroma_above_background"] == 8)
        low, high = next((a["storage_um"], b["storage_um"]) for a, b in zip(train, train[1:])
                         if a["diameter_mm"][1] >= early_mm >= b["diameter_mm"][1])
        # The measured footprint is a cell count, so the loss has plateaus.
        # Keep the best actual simulation after five bracket refinements.
        for _ in range(5):
            mid = .5*(low+high)
            trial = simulate(("III", mid, .9375, 5., False))
            train.append(trial)
            if trial["diameter_mm"][1] > early_mm:
                low = mid
            else:
                high = mid
        selected = min(train, key=lambda row: abs(row["diameter_mm"][1]-early_mm))["storage_um"]
        tasks = [(s, selected, h, dt, keep) for h, dt in ((.9375, 5.), (.9375, 2.5), (.625, 2.5))
                 for s in PREPARATIONS for keep in ((False,) if s == "III" else (False, True))
                 if (s, h, dt) != ("III", .9375, 5.)]
        evaluation = list(pool.map(simulate, tasks))
    result = dict(cutoffs_ug_mm2=THRESHOLDS, early_internal_target_mm=early_mm,
                  selected_depth_um=selected, internal_fit=train, transfer_and_refinement=evaluation)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
