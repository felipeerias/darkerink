# SPDX-License-Identifier: MPL-2.0
"""Compare six complete CPU-painted drawings with the public Madono Fig. 5."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.optimize import minimize_scalar

from research import STUDIES
from research.studies.marks.measure import source_images, drawings, drawing_metrics
from reference.painting import Painting
from reference.optics.reflectance import render_srgb
from reference.transport.sheet import Paper, Colourant


PITCH_MM = .25
WATER = 12.
CARBON = .24
INTERVAL_S = 2.
PAPER = Paper()
INK = Colourant(capture_per_s=np.log(2.)/60.)
METRICS = ("width_px", "gap_percent", "junction_darkness", "image_rmse")
THRESHOLDS = (.10, .15, .20)
LEGACY = STUDIES / "marks/drawings.csv"


def block_coverage(mask, factor):
    """Integrate native binary paint coverage over each square solver cell."""
    ny, nx = mask.shape
    if factor < 1 or ny % factor or nx % factor:
        raise ValueError("Downsampling must divide both native dimensions exactly")
    return mask.reshape(ny//factor, factor, nx//factor, factor).mean(axis=(1, 3))


def simulate(task):
    labels, factor, step = task
    ny, nx = labels.shape
    painting = Painting({"version":1, "size_mm":[nx*PITCH_MM, ny*PITCH_MM], "spacing_mm":factor*PITCH_MM,
                         "step_s":step, "paints":{"carbon":asdict(INK)}, "paper":asdict(PAPER),
                         "actions":[], "observations_s":[0.]})
    for index in range(1, labels.max()+1):
        painting.advance_to((index-1)*INTERVAL_S)
        coverage = block_coverage(labels == index, factor)
        painting.apply(WATER*coverage, {"carbon":CARBON*coverage})
    sheet = painting.sheet
    while np.any(sheet.surface_water) or np.any(sheet.pore_water):
        if sheet.time_s > 4_000.:
            raise ArithmeticError("Drawing still contains water at 4000 model seconds")
        painting.advance_to(sheet.time_s+step)
    expected_area = np.count_nonzero(labels)*PITCH_MM**2
    np.testing.assert_allclose([sheet.supplied_water_ug, *sheet.supplied_pigment_ug],
                               [WATER*expected_area, CARBON*expected_area], rtol=1.e-12)
    np.testing.assert_allclose(sheet.deposited.sum()*painting.spacing**2, CARBON*expected_area, rtol=1.e-12)
    # Returning the layers retains their physical order for each render.
    return painting.optical_layers(), painting.observe()


def camera_image(layers, mass_scale, native_shape):
    """Use the painting renderer, then register cell centres to native pixel centres."""
    paper = Image.fromarray(render_srgb({"carbon":np.zeros((1, 1))})).convert("L").getpixel((0, 0))
    rgb = render_srgb([{"carbon":a[0]} for a in layers], mass_scale_ug_mm2=mass_scale)
    darkness = np.clip(1.-np.asarray(Image.fromarray(rgb).convert("L"), float)/paper, 0., 1.)
    # The paper figure is sampled on a 292 × 292 raster. This interpolation
    # only reconstructs the output tone, and creates no deposited mass.
    rows, cols = np.indices(native_shape, dtype=float)
    row = (rows+.5)*darkness.shape[0]/native_shape[0]-.5
    col = (cols+.5)*darkness.shape[1]/native_shape[1]-.5
    return ndimage.map_coordinates(darkness, (row, col), order=1, mode="nearest")


def fit(layers, reference):
    def objective(log_scale):
        image = camera_image(layers, np.exp(log_scale), reference.shape)
        return np.mean((image-reference)**2)
    result = minimize_scalar(objective, method="bounded", bounds=(-7., 4.), options={"xatol":2.e-4})
    if not result.success or min(result.x+7., 4.-result.x) < .01:
        raise ArithmeticError("Optical fit failed or reached the search boundary")
    return float(np.exp(result.x))


def evaluate(data, fields, factor, step, scale):
    results = []
    for row, (drawing, state) in enumerate(zip(data, fields), 1):
        trace, _, junction, length, ref, _ = drawing
        layers, diagnostics = state
        prediction = camera_image(layers, scale, ref.shape)
        core = ndimage.distance_transform_edt(trace) >= 2.5
        for threshold in THRESHOLDS:
            actual = np.array(drawing_metrics(ref, ref, length, core, junction, threshold))
            model = np.array(drawing_metrics(prediction, ref, length, core, junction, threshold))
            results.append(dict(row=row, threshold=threshold, factor=factor, step_s=step,
                                observed=dict(zip(METRICS, actual)), predicted=dict(zip(METRICS, model)),
                                signed_errors=dict(zip(METRICS, model-actual)), dry_s=diagnostics["time_s"],
                                applied_water_ug=diagnostics["supplied_water_ug"],
                                water_error_ug=diagnostics["water_error_ug"],
                                pigment_error_ug=diagnostics["pigment_error_ug"][0]))
    return results


def summarize(rows):
    return {key:dict(mean_signed=float(np.mean([r[key] for r in rows])),
                     mean_absolute=float(np.mean([abs(r[key]) for r in rows])))
            for key in METRICS}


def legacy_scores():
    with LEGACY.open() as stream:
        table = {(int(r["row"]), r["model"]):np.array([float(r[key]) for key in METRICS])
                 for r in csv.DictReader(stream) if float(r["threshold"]) == .15}
    return {name:summarize([dict(zip(METRICS, table[index, name]-table[index, "observed"]))
                            for index in range(2, 7)]) for name in ("hard", "soft", "depleted")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Checksum-verified public conference PDF")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--refine", action="store_true", help="repeat with a shorter step and a finer grid")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tables = list(drawings(source_images(args.pdf, "madono", Path(tmp))))
    meshes = [(4, 2.)]
    if args.refine:
        meshes += [(4, 1.), (2, 1.)]
    tasks = [(row[-1], factor, step) for factor, step in meshes for row in tables]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        states = list(pool.map(simulate, tasks))
    scale = fit(states[0][0], tables[0][4])
    results, summary = [], {}
    for i, (factor, step) in enumerate(meshes):
        group = evaluate(tables, states[6*i:6*(i+1)], factor, step, scale)
        holdout = [r["signed_errors"] for r in group if r["threshold"] == .15 and r["row"] > 1]
        summary[f"factor_{factor}_step_{step:g}"] = summarize(holdout)
        results.extend(group)
    print(json.dumps(dict(optical_mass_scale_ug_mm2=scale, published_pixel_pitch_assumed_mm=PITCH_MM,
                          applied_water_ug_mm2=WATER, applied_carbon_ug_mm2=CARBON, interval_s=INTERVAL_S,
                          paper=asdict(PAPER), colourant=asdict(INK), holdout_mean_errors=summary,
                          legacy_holdout_mean_errors=legacy_scores(), rows=results), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
