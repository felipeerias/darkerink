# SPDX-License-Identifier: MPL-2.0
"""Compare Figure 2 front shapes even after matching each maximum stain height."""
import argparse
import hashlib
from importlib import import_module
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

from reference.cases.strips import ink_dilution, ink_strip
from reference.cases.painting.paint_transfer import simulate_strip


HERE = Path(__file__).resolve().parent
plate = import_module("research.studies.japanese-ink-strip.figure2")
scanner = import_module("research.studies.japanese-ink-strip.measure")
NEIGHBOURS = scanner.EIGHT_NEIGHBOURS


def connected(mask):
    """Eight-connected stain in a mask whose first row adjoins the bath."""
    seeds = np.zeros_like(mask)
    seeds[0] = mask[0]
    return ndimage.binary_propagation(seeds, NEIGHBOURS, mask=mask)


def column_heights(mask):
    rows = np.arange(1, mask.shape[0] + 1)
    return np.max(mask * rows[:, None], axis=0)


def measure_plate(pdf):
    with pdf.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != scanner.STUDY["study"]["pdf_sha256"]:
            raise ValueError("Expected the publisher PDF identified in observations.toml")
    observations = []
    with tempfile.TemporaryDirectory() as folder:
        prefix = Path(folder) / "plate"
        subprocess.run(["pdfimages", "-f", "3", "-l", "3", "-j", str(pdf), str(prefix)], check=True)
        with Image.open(prefix.with_name("plate-000.jpg")) as image:
            for name, (bounds, _) in plate.PANELS.items():
                panel = 255 - np.asarray(image.crop(bounds))
                geom = plate.measure_panel(panel, scanner.STUDY["protocol"])
                pitch = geom["width_based_mm_per_figure_pixel"]
                margin = round(1 / pitch)
                line = geom["marked_line_panel_row"]
                strip = panel[:line, margin:-margin][::-1]
                for estimate in geom["estimates"]:
                    mask = connected(strip <= estimate["print_level"])
                    heights = column_heights(mask)
                    tenth, median, ninetieth = np.quantile(heights, [.1, .5, .9]) * pitch
                    observations.append(dict(condition=name.split("_")[1], plate_width_px=panel.shape[1],
                                             contrast_fraction=estimate["fraction_from_ink_to_paper"],
                                             max_rows=int(heights.max()), pitch_mm=pitch,
                                             dip_pitch_mm=geom["immersion_depth_based_mm_per_figure_pixel"],
                                             median_mm=median, span_mm=ninetieth - tenth))
    return observations


def matched_span_range(load, max_rows, margin_rows=1):
    """Bound every visible front's central-80% span with an apex within margin_rows.

    A monotone local optical response makes the connected masks nested. Search
    positive loading levels for the two bounding masks and bound each quantile
    independently. The result can overestimate the range of achievable spans.
    """
    levels = np.unique(load[load > 0])
    if not levels.size:
        return None

    def last_reaching(height):
        # Search in cutoff order. Every path reaching this height has a prefix
        # below it, so only the first height rows participate in this test.
        lo, hi = -1, len(levels)
        while hi - lo > 1:
            mid = (hi + lo) // 2
            if connected(load[:height] >= levels[mid])[-1].any():
                lo = mid
            else:
                hi = mid
        return lo

    low_rows, high_rows = max(1, max_rows - margin_rows), max_rows + margin_rows
    if low_rows > load.shape[0]:
        return None
    tight = last_reaching(low_rows)
    loose = 0 if high_rows >= load.shape[0] else last_reaching(high_rows + 1) + 1
    if tight < loose:
        return None
    q_tight, q_loose = [np.quantile(column_heights(connected(load >= levels[i])), [.1, .9])
                        for i in (tight, loose)]
    return [max(0., q_tight[1] - q_loose[0]), q_loose[1] - q_tight[0]]


def pixel_load(deposit, spacing, record, vertical_pitch):
    # Match the printed plate's pixel pitch and physical crop at both edges.
    width = record["plate_width_px"]
    pitch = record["pitch_mm"]
    margin = round(1 / pitch)
    x = (np.arange(margin, width - margin) + .5) * pitch
    rows = int((ink_strip.HEIGHT - ink_strip.DEPTH) / vertical_pitch)
    y = ink_strip.DEPTH + (np.arange(rows) + .5) * vertical_pitch
    yy, xx = np.meshgrid(y / spacing - .5, x / spacing - .5, indexing="ij")
    return ndimage.map_coordinates(deposit, (yy, xx), order=1, mode="nearest", prefilter=False)


def compare(observations, seeds, spacing, step_scale, dip_scale):
    rows = []
    for seed in seeds:
        for trial, diffusivity, conditions in [
            ("stock_mobility", ink_dilution.STOCK_D, ("stock", "diluted")),
            ("fit_dilute_pale", ink_dilution.PALE_D, ("diluted",)),
        ]:
            sheet, _ = simulate_strip(diffusivity, seed=seed, h=spacing, step_scale=step_scale,
                                      conditions=conditions)
            for pigment, condition in enumerate(conditions):
                selected = [r for r in observations if r["condition"] == condition]
                vertical_pitch = selected[0]["dip_pitch_mm" if dip_scale else "pitch_mm"]
                load = pixel_load(sheet.deposited[pigment], spacing, selected[0], vertical_pitch)
                for record in selected:
                    span = matched_span_range(load, record["max_rows"])
                    rows.append(dict(trial=trial, condition=condition, seed=seed, spacing_mm=spacing,
                                     step_scale=step_scale, contrast_fraction=record["contrast_fraction"],
                                     vertical_scale="dip" if dip_scale else "width",
                                     apex_mm=record["max_rows"] * vertical_pitch,
                                     plate_span_mm=record["span_mm"] * vertical_pitch / record["pitch_mm"],
                                     model_span_bounds_mm=None if span is None
                                     else [v * vertical_pitch for v in span]))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--measure-plate", type=Path, metavar="PUBLISHER_PDF")
    p.add_argument("--seeds", type=int, nargs="+", default=list(ink_strip.SEEDS))
    p.add_argument("--spacing", type=float, default=.25, help="cell width in mm")
    p.add_argument("--step-scale", type=float, default=1.)
    p.add_argument("--dip-scale", action="store_true", help="infer vertical scale from the 5 mm dip depth")
    args = p.parse_args()
    if args.measure_plate:
        output = measure_plate(args.measure_plate)
    else:
        records = json.loads((HERE / "front-observations.json").read_text())
        output = compare(records, args.seeds, args.spacing, args.step_scale, args.dip_scale)
    print(json.dumps(output, indent=2, allow_nan=False))
