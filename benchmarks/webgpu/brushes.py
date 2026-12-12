# SPDX-License-Identifier: MPL-2.0
"""Timed handle inputs and independent controls for brush delivery and blotting."""
import json

import numpy as np

from reference.brush.contact import BrushStroke

BRUSH_CASES = ("brush-deposit-only", "brush-turn-edge", "wet-cross-flat", "simultaneous",
               "rewet-permanent", "rewet-mobile", "rewet-unblotted")


def strokes(scene):
    return [a for a in scene["actions"] if a["kind"] == "stroke"]


def coat_count(scene):
    if strokes(scene) or any(a["kind"] == "lift" for a in scene["actions"]):
        return 4  # Allow repeated local wetting at the advancing brush edge.
    return 1 if len(scene["paints"]) == 1 else 2


def brushes(scene):
    h = scene["spacing_mm"]
    shape = tuple(round(length/h) for length in reversed(scene["size_mm"]))
    for action in strokes(scene):
        if action.get("dry_contact"):
            raise ValueError("Flat brush controls require full contact")
        yield BrushStroke(shape, h, action["points"], water_ug=action["water_ug"],
                          pigment_ug=[action.get("pigment_ug", {}).get(p, 0.) for p in scene["paints"]],
                          **{k: action[k] for k in ("transfer_length_mm", "dwell_speed_mm_s", "full_water_ug",
                                                     "turning_contact", "movements") if k in action})


def handle_paths(scene):
    # Resolve authored gestures and redundant knots once. The browser receives
    # no contact geometry, doses, inventory observations or painted fields.
    for a, brush in zip(strokes(scene), brushes(scene), strict=True):
        points = brush.handle_points.tolist()
        stops = points if a.get("movements") else a["points"]
        yield dict(points=points, stops=[p[0] for p in stops], water=a["water_ug"],
                   pigment=[a.get("pigment_ug", {}).get(p, 0.) for p in scene["paints"]],
                   transfer=a.get("transfer_length_mm", 25.), dwell=a.get("dwell_speed_mm_s", 1.),
                   turning=a.get("turning_contact", False))


class BrushControl:
    """Replay only contact quadrature in float64, independent of either sheet solver."""
    def __init__(self, scene):
        self.brushes = list(brushes(scene))
        self.area = scene["spacing_mm"]**2
        self.dose = None

    def observe(self, time, row, sample, errors):
        remaining = []
        for brush in self.brushes:
            water, pigment = brush.advance_to(time)
            dose = np.concatenate([water[None], pigment])
            self.dose = dose if self.dose is None else self.dose + dose
            remaining.append([brush.remaining_water_ug, *brush.remaining_pigment_ug])
        if remaining:
            actual = np.column_stack((row["brush_remaining_water_ug"], row["brush_remaining_pigment_ug"]))
            error = float(np.max(np.abs(actual - remaining)))
            sample["reservoir_max_error_ug"] = error
            if error > 1.e-9:
                errors.append("Brush reservoir differs from independent contact quadrature")
        return remaining

    def check_deposit(self, frame, sample, errors):
        actual = np.concatenate([frame["surface_water"][None], frame["surface_pigment"]])
        l1 = np.abs(actual-self.dose).sum(axis=(1, 2))*self.area
        # Densities accumulate multiple rounded, positive float32 impulses.
        limit = 1.e-6 + 8*np.finfo(np.float32).eps*self.dose.sum(axis=(1, 2))*self.area
        sample.update(dose_l1_ug=l1.tolist(), dose_limit_ug=limit.tolist())
        if (l1 > limit).any() or np.any(actual[self.dose == 0] != 0):
            errors.append("Cumulative brush footprint differs from contact quadrature")
        if any(frame[k].any() for k in ("pore_water", "pore_pigment", "deposited")):
            errors.append("Paint left the isolated surface")


def check_painting(case, frame, row, sample, errors):
    t = row["time_s"]
    surface = frame["surface_pigment"]
    pore = frame["pore_pigment"]
    bound = frame["deposited"]
    wet = frame["surface_water"].any() or frame["pore_water"].any()
    if case == "brush-deposit-only":
        if row["evaporated_water_ug"]:
            errors.append("Water evaporated from the isolated brush test")
        return
    if t in (140, 150, 290) and (wet or surface.any() or pore.any()):
        errors.append("Unexpected wet sheet at dry checkpoint")
    if case == "brush-turn-edge":
        if t == .8 and not (surface + pore + bound)[:, :, 0].any():
            errors.append("Missing clipped first contact")
        if t == 3 and (not frame["pore_water"].any() or not bound.any() or not row["evaporated_water_ug"]):
            errors.append("Missing transport, retention or evaporation during fold")
    if case in ("wet-cross-flat", "simultaneous"):
        if t == 1.3:
            if not surface[0].any() or bool(surface[1].any()) != (case == "simultaneous"):
                errors.append("Wrong brush active on the first leg")
        if t == 5.7:
            sample["wet_overlap_cells"] = int(np.all(surface > 0, axis=0).sum())
            if not sample["wet_overlap_cells"]:
                errors.append("Missing wet crossing")
            y, x = np.indices(surface.shape[1:])
            for k, (along, across) in enumerate(((x, y), (y, x))):
                mass = surface[k].astype(float) + pore[k] + bound[k]
                if mass.any():
                    def variance(axis):
                        centre = np.average(axis, weights=mass)
                        return np.average((axis-centre)**2, weights=mass)
                    if variance(along) <= variance(across):
                        errors.append("Expected horizontal blue and vertical yellow")
        if t == 150:
            totals = bound.sum(axis=(1, 2), keepdims=True, dtype=float)
            normalized = bound / np.where(totals > 0, totals, 1.)
            sample["dry_overlap"] = float(np.minimum(*normalized).sum())
            if sample["dry_overlap"] <= .05:
                errors.append("Insufficient overlap of dry colourants")
    if case.startswith("rewet-"):
        mobile = case != "rewet-permanent"
        if t == 141:
            if abs(row["surface_water_ug"]-135.) > 1.e-4 or surface.any() or pore.any() or not row["sealed_optical_layers"]:
                errors.append("Clear rewetting must seal dry ink before exchange")
        if t == 144.5 and bool(surface.any()) != mobile:
            errors.append("Wrong pigment release after clear water")
        if t >= 145 and case != "rewet-unblotted":
            lifted = row["lifted_pigment_ug"][0]
            if not 0. < row["lifted_water_ug"] < 55. or (lifted <= .05 if mobile else lifted != 0.):
                errors.append("Unexpected partial blot of water or carbon")


def paired_checks(directory):
    from .oracle import _impulses
    runs = {case: json.loads((directory/case/"run.json").read_text()) for case in BRUSH_CASES}
    errors = []

    def at(case, time):
        i = runs[case]["scene"]["observations_s"].index(time)
        with np.load(directory/case/f"frame-{i:03d}.npz", allow_pickle=False) as frame:
            return dict(frame)

    def loads(case):
        return np.array([[row["supplied_water_ug"], *row["supplied_pigment_ug"]]
                         for row in runs[case]["observations"]])

    source = loads("brush-deposit-only")
    if not np.array_equal(source, loads("brush-turn-edge")):
        errors.append("Activating sheet dynamics changed the supplied dose")
    if not np.array_equal(source[4], source[5]) or not (0 < source[1, 0] < source[4, 0] < source[6, 0] < 210.):
        errors.append("Unexpected delivery during initial contact, lift or touchdown")
    staggered, simultaneous = loads("wet-cross-flat"), loads("simultaneous")
    if (staggered[1, 2] != 0 or simultaneous[1, 2] <= 0 or
            np.max(np.abs(staggered[-1]-simultaneous[-1])) > 1.e-9):
        errors.append("Changing the crossing times must preserve total brush doses")

    mobile = runs["rewet-mobile"]
    scene = mobile["scene"]
    demand, = (a for a in _impulses(scene) if a.get("lift"))
    time = demand["time"]
    i = scene["observations_s"].index(time)
    before, after = at("rewet-unblotted", time), at("rewet-mobile", time)
    film = before["surface_water"].astype(float)
    requested = np.zeros_like(film)
    requested.flat[demand["indices"]] = np.float32(demand["water"])
    water = np.minimum(film, requested)
    fraction = np.divide(water, film, out=np.zeros_like(film), where=film > 0)
    pigment = before["surface_pigment"] * fraction
    expected = np.concatenate([water[None], pigment])
    active = np.concatenate([after["surface_water"][None], after["surface_pigment"]])
    original = np.concatenate([film[None], before["surface_pigment"]])
    removed = np.load(directory/"rewet-mobile"/f"lifted-{i:03d}.npy", allow_pickle=False)
    area = scene["spacing_mm"]**2
    error = np.maximum(np.abs(removed-expected), np.abs(active-(original-expected))).sum(axis=(1, 2))*area
    limit = 1.e-6 + 4*np.finfo(np.float32).eps*original.sum(axis=(1, 2))*area
    if (error > limit).any():
        errors.append("Blot failed to remove just the demanded local suspension")
    for field in ("pore_water", "pore_pigment", "deposited", "pore_deposit"):
        if not np.array_equal(before[field], after[field]):
            errors.append(f"Blot changed {field} at the instant of contact")
    fixed = np.load(directory/"rewet-permanent"/f"lifted-{i:03d}.npy", allow_pickle=False)
    if not np.array_equal(removed[0], fixed[0]) or fixed[1:].any():
        errors.append("Release changed lifted water or permanent ink was blotted")
    return dict(passed=not errors, errors=errors, clipped_dose_ug=source[1].tolist(), final_dose_ug=source[-1].tolist(),
                blot_l1_ug=error.tolist(), blot_limit_ug=limit.tolist(),
                lifted_ug=(removed.sum(axis=(1, 2), dtype=float)*area).tolist())
