# SPDX-License-Identifier: MPL-2.0
"""Score every exported field and RGB against CPU v1 at the actual render grid."""
import json

import numpy as np
from PIL import Image

from .scenes import CHECKS
from .targets import FIELDS


def score(targets, frames, spacing, out, *, coats=4):
    results = []
    for tick, (state, rgb, remaining, _) in zip(CHECKS, frames, strict=True):
        expected = json.loads((targets/f"{tick}.json").read_text())
        n = len(expected["supplied_pigment_ug"])
        water = expected["supplied_water_ug"]
        colour = np.array(expected["supplied_pigment_ug"])
        load = np.column_stack([expected["brush_remaining_water_ug"], expected["brush_remaining_pigment_ug"]])
        if not np.isfinite(state).all() or not np.isfinite(remaining).all() or np.any(state < 0):
            results.append(dict(tick=tick, passed=False, errors=["Negative inventory, history overflow or nonfinite state"]))
            continue
        fields = {"surface_water": state[..., 0], "pore_water": state[..., 1]}
        for j, key in enumerate(FIELDS[2:]):
            fields[key] = state[..., 2+j:2+4*n:4].transpose(2, 0, 1)
        evap = 2 + 4*n
        area = spacing**2
        lost = area * state[..., evap].sum(dtype=float)
        bound = fields["deposited"]
        layers = state[..., evap+1:evap+1+coats*n].reshape(*rgb.shape[:2], coats, n).transpose(2, 3, 0, 1)
        active = bound - layers.sum(axis=0, dtype=float)
        errors = []
        if np.any(active < 0) or np.any(fields["pore_deposit"] > bound):
            errors.append("Invalid deposit partition")
        deltas = {}
        with np.load(targets/f"{tick}.npz", allow_pickle=False) as cpu:
            for key, values in fields.items():
                delta = np.abs(values-cpu[key]).sum(axis=(-1, -2))*area
                deltas[key] = np.atleast_1d(delta).tolist()
            sealed = cpu["layers"][:-1]
            if len(sealed) > len(layers):
                errors.append("Insufficient coat history")
            else:
                diff = np.abs(layers.astype(float))
                diff[:len(sealed)] = np.abs(layers[:len(sealed)]-sealed)
                deltas["sealed"] = (area * diff.sum(axis=(0, 2, 3))).tolist()
        werr = abs(area * sum(fields[k].sum(dtype=float) for k in FIELDS[:2]) + lost - water)
        cerr = abs(area*sum(fields[k].sum(axis=(1, 2), dtype=float) for k in FIELDS[2:5]) - colour)
        if werr > 1e-6 + water*1e-5 or np.any(cerr > 1e-6 + colour*1e-5):
            errors.append("Mass balance")
        if np.max(abs(load-remaining)) > 1e-7:
            errors.append("Reservoir")
        if abs(lost-expected["evaporated_water_ug"]) > 1e-6 + water*1e-4:
            errors.append("Evaporation")
        for key, delta in deltas.items():
            if np.any(np.array(delta) > 1e-6 + 1e-4*(water if key in FIELDS[:2] else colour)):
                errors.append(key)
        with Image.open(targets/f"{tick}.png") as image:
            difference = np.abs(rgb.astype(float) - np.asarray(image))
        rms = float(np.sqrt(np.mean(difference**2)))
        if rms > .1 or difference.max() > 2:
            errors.append("RGB")
        Image.fromarray(rgb).save(out/f"{tick}.png")
        results.append(dict(tick=tick, passed=not errors, errors=errors, field_l1_ug=deltas,
                            water_residual_ug=werr, pigment_residual_ug=cerr.tolist(),
                            reservoir_max_ug=float(np.max(abs(load-remaining))), rgb_rmse=rms,
                            rgb_max=int(difference.max()), changed_pixels=int((difference.max(axis=-1)>0).sum())))
    return dict(passed=all(r["passed"] for r in results), checkpoints=results)
