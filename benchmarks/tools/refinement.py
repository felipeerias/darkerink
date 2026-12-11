# SPDX-License-Identifier: MPL-2.0
"""Compare a v1 scene at the same physical checkpoints, with fixed source loads and material."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
from pathlib import Path

import numpy as np

from reference.painting import Painting


def area_average(array, factor):
    """Conservatively restrict cell-average fields over the last two axes."""
    ny, nx = array.shape[-2:]
    if factor < 1 or ny % factor or nx % factor:
        raise ValueError("Restriction requires an integer number of complete cell blocks")
    return array.reshape((*array.shape[:-2], ny//factor, factor, nx//factor, factor)).mean(
        axis=(-1, -3), dtype=np.float64)


def solve(input_):
    scene, ratio, step_ratio = input_
    scene = deepcopy(scene)
    scene["spacing_mm"] /= ratio
    scene["step_s"] /= step_ratio
    scene["brush_step_s"] = scene.get("brush_step_s",scene["step_s"]*step_ratio)/step_ratio
    painting = Painting(scene)
    output = []
    for t in scene["observations_s"]:
        painting.advance_to(t)
        sheet = painting.sheet
        rgb = np.moveaxis(painting.image().astype(float), -1, 0)
        output.append((t, area_average(sheet.surface_water, ratio), area_average(sheet.pore_water, ratio),
                       area_average(sheet.deposited, ratio), area_average(rgb, ratio), painting.observe()))
    return output


def compare(base, other, cell_area):
    rows = []
    for a,b in zip(base,other):
        if a[0]!=b[0]:
            raise ArithmeticError("Comparison checkpoints differ")
        # Integrated absolute error measures displacement as well as net mass changes.
        rows.append({"time_s":a[0], "surface_water_l1_ug":np.sum(np.abs(a[1]-b[1]))*cell_area,
                     "pore_water_l1_ug":np.sum(np.abs(a[2]-b[2]))*cell_area,
                     "retained_pigment_l1_ug_per_species":(np.abs(a[3]-b[3]).sum(axis=(1,2))*cell_area).tolist(),
                     "display_rgb_rmse_levels":np.sqrt(np.mean((a[4]-b[4])**2)),
                     "max_water_budget_error_ug":max(abs(p[-1]["water_error_ug"]) for p in (a,b)),
                     "max_species_budget_error_ug":max(max(map(abs,p[-1]["pigment_error_ug"])) for p in (a,b))})
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",type=Path)
    parser.add_argument("--jobs",type=int,default=1)
    args=parser.parse_args()
    scene=json.loads(args.scene.read_text())
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        base, time, mesh = list(pool.map(solve,[(scene,1,1),(scene,1,2),(scene,2,2)]))
    area=scene["spacing_mm"]**2
    print(json.dumps({"paints":list(scene["paints"]), "final_base":base[-1][-1],
                      "time_refinement":compare(base,time,area), "space_at_refined_step":compare(time,mesh,area)},
                     indent=2,allow_nan=False))


if __name__=="__main__":
    main()
