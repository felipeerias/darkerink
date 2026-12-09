# SPDX-License-Identifier: MPL-2.0
"""Compare exported flowering-branch checkpoints with the frozen CPU reference."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image


SCENES = Path(__file__).with_name("scenes")
OBSERVATIONS = SCENES / "flowering-branch-observations.csv"
SPATIAL = SCENES / "flowering-branch-spatial.csv"
TIMES = {20., 1305., 2200.}


def spatial_rows(out):
    rows = []
    with (out/"observations.csv").open() as stream:
        for i, observation in enumerate(csv.DictReader(stream)):
            time = float(observation["time_s"])
            if time not in TIMES:
                continue
            frame = f"frame-{i:03d}"
            with np.load(out/(frame+".npz")) as data, Image.open(out/(frame+".png")) as image:
                if data["time_s"].item() != time:
                    raise ValueError(f"{frame} field time differs from observation")
                fields = {n: data[n] for n in ("surface_water", "pore_water")}
                for name in ("surface_pigment", "pore_pigment", "deposited", "pore_deposit"):
                    for paint, field in zip(data["paints"], data[name], strict=True):
                        fields[f"{paint}_{name}"] = field
                rgb = np.asarray(image.convert("RGB"))
                area = data["spacing_mm"].item()**2
                ny, nx = data["surface_water"].shape
                for iy, (a, b) in enumerate(zip([0, ny//2], [ny//2, ny])):
                    for ix, (c, d) in enumerate(zip([0, nx//2], [nx//2, nx])):
                        region = np.s_[a:b, c:d]
                        row = {"time_s": time, "tile_y": iy, "tile_x": ix}
                        row.update({k+"_ug": np.sum(v[region])*area for k, v in fields.items()})
                        row.update(zip(("mean_R", "mean_G", "mean_B"), rgb[region].mean(axis=(0, 1))))
                        rows.append(row)
    return rows


def read_table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def compare(label, actual, expected):
    if len(actual) != len(expected) or not expected:
        raise ValueError(f"{label}: expected {len(expected)} rows, got {len(actual)}")
    for i, (a, e) in enumerate(zip(actual, expected)):
        if a.keys() != e.keys():
            raise ValueError(f"{label} row {i}: different columns")
        for key in e:
            v = float(a[key])
            if not np.isclose(v, float(e[key]), atol=1.e-6, rtol=0.):
                raise ValueError(f"{label} row {i} {key}: expected {e[key]}, got {v}")
    print(f"{label}: {len(actual)} rows agree")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="folder written by reference.painting --fields")
    out = p.parse_args().out
    compare("sheet observations", read_table(out/"observations.csv"), read_table(OBSERVATIONS))
    compare("quadrant observations", spatial_rows(out), read_table(SPATIAL))
