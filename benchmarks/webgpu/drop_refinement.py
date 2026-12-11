# SPDX-License-Identifier: MPL-2.0
"""Resolve spatial, temporal and source sensitivity of the WebGPU finite-drop pilot."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks.tools.refinement import area_average
from benchmarks.webgpu.oracle import prepare
from reference.optics.reflectance import render_srgb
from reference.painting import Painting


SCALES = (1, 2, 4)
SUBDIVISIONS = (1, 2, 4, 8, 16, 32)
SOURCES = ("native-disk", "fixed-cells")
FIELDS = ("surface_water", "pore_water", "surface_pigment", "pore_pigment", "deposited", "pore_deposit")
SHAPES = ("surface_water", "pore_water", "deposited", "pore_deposit")
WET_LEVELS = (0.1, 1., 5.)  # µg/mm²
ORDER_METRICS = (*(key+"_l1_ug" for key in FIELDS), "rgb_rmse_levels",
                 *(key+"_r90_mm_absdiff" for key in SHAPES),
                 "pore_water_axis_variance_contrast_absdiff", "pore_deposit_axis_variance_contrast_absdiff",
                 "pore_deposit_ug_absdiff")


@dataclass
class Frame:
    fields: dict
    observables: dict
    rgb: np.ndarray


def central_widths(field, spacing):
    """Axial spans of the central 90% of mass, uniform density inside each cell."""
    widths = []
    for axis in (0, 1):  # y rows sum to an x marginal; x columns sum to a y marginal
        marginal = field.sum(axis=axis, dtype=np.float64)
        edges = np.r_[0., np.cumsum(marginal)]
        positions = []
        for target in (.05*edges[-1], .95*edges[-1]):
            k = int(np.searchsorted(edges, target, side="left")) - 1
            positions.append(spacing * (k + (target-edges[k])/marginal[k]))
        widths.append(positions[1]-positions[0])
    return widths


@lru_cache(maxsize=4)
def disk_areas(shape, spacing, centre):
    """Exact areas of intersection with increasing disks, for constant-density cells."""
    y, x = np.indices((shape[0]+1, shape[1]+1))*spacing
    x -= centre[0]
    y -= centre[1]
    signs = np.sign(x)*np.sign(y)
    radii = np.arange(int(np.ceil(np.hypot(x,y).max()/(spacing/32)))+1)*(spacing/32)
    areas = np.zeros((len(radii), *shape))
    for i, r in enumerate(radii[1:], 1):
        a, b = np.minimum(np.abs(x), r), np.minimum(np.abs(y), r)
        # Below u the rectangle top lies inside the circle. Beyond u integrate the arc.
        u = np.minimum(a, np.sqrt(np.maximum(r*r-b*b, 0.)))
        def integral(q):
            return .5*(q*np.sqrt(np.maximum(r*r-q*q, 0.)) + r*r*np.arcsin(q/r))
        primitive = signs*(b*u + integral(a)-integral(u))
        areas[i] = np.clip(np.diff(np.diff(primitive, axis=0), axis=1), 0., spacing**2)
    return radii, areas.reshape(len(radii), -1)


def shape_metrics(density, spacing, centre, mass, supply):
    if mass < .01*supply:
        return dict.fromkeys(("x90_mm", "y90_mm", "r50_mm", "r90_mm", "r95_mm",
                              "axis_variance_contrast", "centroid_dx_mm", "centroid_dy_mm"))
    wx, wy = central_widths(density, spacing)
    radii, areas = disk_areas(density.shape, spacing, tuple(centre))
    cumulative = np.maximum.accumulate(areas @ density.ravel())
    r50, r90, r95 = np.interp(np.array([.50, .90, .95])*mass, cumulative, radii)
    variances, offsets = [], []
    for axis in (0, 1):
        marginal = density.sum(axis=axis)
        x = spacing*(np.arange(len(marginal))+.5)
        mean = np.average(x, weights=marginal)
        offsets.append(mean-centre[axis])
        variances.append(np.average((x-mean)**2, weights=marginal) + spacing**2/12)
    vx, vy = variances
    return dict(x90_mm=wx, y90_mm=wy, r50_mm=r50, r90_mm=r90, r95_mm=r95,
                axis_variance_contrast=(vx-vy)/(vx+vy), centroid_dx_mm=offsets[0], centroid_dy_mm=offsets[1])


def measure(raw, factor, spacing, dose, rgb=None):
    fields = {key: area_average(raw[key], factor) for key in FIELDS}
    area = spacing**2
    obs = {}
    for field in FIELDS:
        density = fields[field]
        mass = density.sum(dtype=np.float64)*area
        obs[field+"_ug"] = mass
        if field in SHAPES:
            supply = dose["water_ug"] if field.endswith("water") else dose["pigment_ug"]["ultramarine"]
            obs.update({field+"_"+key: value for key, value in
                        shape_metrics(density, spacing, dose["center_mm"], mass, supply).items()})
    for level in WET_LEVELS:
        label = f"wet_area_{level:g}"
        obs[label+"_mm2"] = np.count_nonzero(fields["surface_water"] >= level)*area
        obs[label+"_native_mm2"] = np.count_nonzero(raw["surface_water"] >= level)*area/factor**2
    if rgb is None:
        load = fields["surface_pigment"] + fields["pore_pigment"] + fields["deposited"]
        rgb = render_srgb({"ultramarine": load})
    return Frame(fields, obs, rgb)


def trajectory(job):
    scene, scale, subdivision, source = job
    dose, = scene["actions"]
    spacing = scene["spacing_mm"]
    spec = {**scene, "spacing_mm": spacing/scale, "step_s": scene["step_s"]/subdivision}
    if source == "fixed-cells":
        # Start all fine cells inside a given observation cell with identical densities.
        base = Painting(scene)
        base.advance_to(dose["time_s"])
        def extend(field):
            return np.repeat(np.repeat(field, scale, axis=0), scale, axis=1)
        water = extend(base.sheet.surface_water)
        pigment = extend(base.sheet.surface_pigment[0])
        spec["actions"] = []
    painting = Painting(spec)
    frames = {}
    for t in scene["observations_s"]:
        painting.advance_to(t)
        if source == "fixed-cells" and t == dose["time_s"]:
            painting.apply(water, {"ultramarine": pigment})
        sheet = painting.sheet
        raw = {name: getattr(sheet, name) if name.endswith("water") else getattr(sheet, name)[0] for name in FIELDS}
        frame = measure(raw, scale, spacing, dose)
        balance = sheet.balance()
        frame.observables.update(water_residual_ug=balance["water_error_ug"],
                                 pigment_residual_ug=balance["pigment_error_ug"][0])
        frames[t] = frame
    return (source, scale, subdivision), frames


def differences(a, b, area):
    result = {name+"_l1_ug": np.abs(a.fields[name]-b.fields[name]).sum()*area for name in FIELDS}
    result["rgb_rmse_levels"] = np.sqrt(np.square(a.rgb.astype(float)-b.rgb).mean())
    for key, value in a.observables.items():
        if key not in b.observables or key.endswith("residual_ug") or key.endswith("_native_mm2"):
            continue
        other = b.observables[key]
        result[key+"_absdiff"] = None if value is None or other is None else abs(value-other)
    return result


def load_candidate(path, scene, bundle, *, include_shape=True):
    metadata = json.loads((path/"pilot-run.json").read_text())
    manifest = json.loads((path/"run.json").read_text())
    controls = json.loads((path/"evaluation.json").read_text())["controls"]
    bundle_hash = hashlib.sha256(json.dumps(bundle, sort_keys=True, allow_nan=False).encode()).hexdigest()
    if (manifest["scene"] != scene or metadata["input_bundle_sha256"] != bundle_hash
            or manifest["paints"] != ["ultramarine"]):
        raise ValueError(f"Candidate input differs from the study: {path}")
    shape = bundle["spec"]["ny"], bundle["spec"]["nx"]
    spacing = scene["spacing_mm"]
    times = scene["observations_s"]
    frames = {}
    for t, row, check in zip(times, manifest["observations"], controls["checkpoints"], strict=True):
        with np.load(path/(row["frame"]+".npz"), allow_pickle=False) as archive:
            if (t != row["time_s"] or t != check["time_s"] or t != archive["time_s"] or archive["spacing_mm"] != spacing
                    or archive["paints"].tolist() != manifest["paints"]
                    or any(archive[k].shape != (1, *shape) for k in FIELDS if not k.endswith("water"))):
                raise ValueError(f"Unexpected candidate observation at {t} s")
            raw = {name: archive[name] if name.endswith("water") else archive[name][0] for name in FIELDS}
            if any(f.shape != shape or not np.isfinite(f).all() or (f < 0.).any() for f in raw.values()):
                raise ValueError(f"Invalid candidate field at {t} s")
            with Image.open(path/(row["frame"]+".png")) as image:
                if image.mode != "RGB" or image.size != shape[::-1]:
                    raise ValueError(f"Invalid candidate image at {t} s")
                rgb = np.array(image)
                frames[t] = measure(raw, 1, spacing, scene["actions"][0], rgb) if include_shape else Frame(raw, {}, rgb)
            obs = frames[t].observables
            obs.update(water_residual_ug=check["water_residual_ug"],
                       pigment_residual_ug=check["pigment_residual_ug"]["ultramarine"],
                       water_limit_ug=check["water_residual_limit_ug"],
                       pigment_limit_ug=check["pigment_residual_limit_ug"]["ultramarine"],
                       control_pass=not check["errors"])
    return frames, {k: metadata[k] for k in ("candidate", "input_bundle_sha256", "source_sha256")}


def write_rows(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def shrinking(last_time, last_space, previous_time, previous_space):
    # Avoid inferring a tight neighbourhood from a zero or weakly contracting last increment.
    return 0 < last_time <= (2/3)*previous_time and 0 < last_space <= (2/3)*previous_space


def pairwise_order(changes, scores, candidates):
    """Screen the observed ranking across the finest four references, per observable."""
    last = {(r["source"], r["cells_per_axis_factor"], r["time_subdivisions"], r["time_s"], r["changed"]): r
            for r in changes}
    errors = {(r["source"], r["cells_per_axis_factor"], r["time_subdivisions"], r["time_s"], r["candidate"]): r
              for r in scores}
    h0, h = SCALES[-2:]
    d0, d = SUBDIVISIONS[-2:]
    for a, b in combinations(sorted(candidates), 2):
        for source in SOURCES:
            for t in candidates[a]:
                if t <= 1.:
                    continue
                for metric in ORDER_METRICS:
                    def change(hh, dd, axis):
                        return last[source, hh, dd, t, axis][metric]
                    values = [(errors[source, hh, dd, t, a][metric], errors[source, hh, dd, t, b][metric])
                              for hh in (h0,h) for dd in (d0,d)]
                    dt, dx = change(h, d, "time"), change(h, d, "space")
                    old_dt, old_dx = change(h, d0, "time"), change(h0, d, "space")
                    lower = None
                    if any(x is None for pair in values for x in pair) or None in (dt, dx, old_dt, old_dx):
                        status = "insufficient mass"
                    else:
                        gaps = np.array([v-u for u,v in values])
                        if not all(candidates[name][t].observables["control_pass"] for name in (a,b)):
                            status = "failed controls"
                        elif np.all(gaps == 0):
                            status = "same error"
                        elif not (np.all(gaps > 0) or np.all(gaps < 0)):
                            status = "ordering changes"
                        elif not shrinking(dt,dx,old_dt,old_dx) or abs(gaps[-1]) <= 2*(dt+dx):
                            status = "refinement sensitive"
                        else:
                            status = "separated on tested grids"
                            lower = a if gaps[-1] > 0 else b
                    yield dict(source=source, time_s=t, metric=metric, first=a, second=b,
                               first_error=values[-1][0], second_error=values[-1][1],
                               last_time_change=dt, last_space_change=dx,
                               previous_time_change=old_dt, previous_space_change=old_dx,
                               status=status, lower_error=lower)


def wrong_physics_probes(scene, runs, area):
    h0, h = SCALES[-2:]
    d0, d = SUBDIVISIONS[-2:]
    paper = scene["paper"]
    for parameter, value in [("crossgrain_ratio", 1.), ("surface_diffusivity_mm2_s", 1.1*paper["surface_diffusivity_mm2_s"])]:
        perturbed = {**scene, "paper": {**paper, parameter: value}}
        _, frames = trajectory((perturbed, h, d, "fixed-cells"))
        for t, probe in frames.items():
            if t <= 1.:
                continue
            def ref(hh, dd):
                return runs["fixed-cells", hh, dd][t]
            closest = [differences(probe, ref(hh, dd), area) for hh in (h0,h) for dd in (d0,d)]
            time_change = differences(ref(h,d), ref(h,d0), area)
            space_change = differences(ref(h,d), ref(h0,d), area)
            older_time = differences(ref(h,d0), ref(h,d0//2), area)
            older_space = differences(ref(h0,d), ref(h0//2,d), area)
            for metric in ORDER_METRICS:
                deltas = [row[metric] for row in (time_change, space_change, older_time, older_space)]
                distance = [row[metric] for row in closest]
                margin = None
                if None in deltas or None in distance:
                    status = "insufficient mass"
                elif not shrinking(*deltas):
                    status = "refinement sensitive"
                else:
                    margin = 2*sum(deltas[:2])
                    status = "detected" if min(distance) > margin else "inside numerical spread"
                yield dict(parameter=parameter, original=paper[parameter], perturbed=value, time_s=t, metric=metric,
                           error_at_finest=distance[-1], min_error_on_four_references=min(distance) if None not in distance else None,
                           screening_margin=margin, status=status, water_residual_ug=probe.observables["water_residual_ug"],
                           pigment_residual_ug=probe.observables["pigment_residual_ug"])


def study(directory, candidate_dirs, *, shifted=False, jobs=1):
    scene, bundle = prepare("finite-drop", shifted=shifted)
    candidates = {}
    provenance = []
    for path in candidate_dirs:
        frames, meta = load_candidate(path, scene, bundle)
        if meta["candidate"] in candidates:
            raise ValueError("Each candidate name must be unique")
        candidates[meta["candidate"]] = frames
        provenance.append(meta)
    tasks = [(scene, h, d, source) for source in SOURCES for h in SCALES for d in SUBDIVISIONS
             if source == "native-disk" or h > 1]
    if jobs == 1:
        runs = dict(map(trajectory, tasks))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            runs = dict(pool.map(trajectory, tasks))
    for d in SUBDIVISIONS:
        runs["fixed-cells", 1, d] = runs["native-disk", 1, d]
    area = scene["spacing_mm"]**2
    probes = list(wrong_physics_probes(scene, runs, area))
    history, changes, scores = [], [], []
    for (source, h, d), frames in sorted(runs.items()):
        for t, frame in frames.items():
            key = dict(source=source, cells_per_axis_factor=h, time_subdivisions=d, time_s=t)
            history.append({**key, **frame.observables})
            neighbours = []
            if d > 1:
                neighbours.append(("time", (source, h, d//2)))
            if h > 1:
                neighbours.append(("space", (source, h//2, d)))
            if source == "native-disk" and h > 1:
                neighbours.append(("source", ("fixed-cells", h, d)))
            for kind, neighbour in neighbours:
                changes.append({**key, "changed": kind, **differences(frame, runs[neighbour][t], area)})
            for name, candidate in candidates.items():
                scores.append({**key, "candidate": name, **differences(candidate[t], frame, area)})
    directory.mkdir(parents=True, exist_ok=False)
    write_rows(directory/"observables.csv", history)
    write_rows(directory/"refinement.csv", changes)
    write_rows(directory/"negative-controls.csv", probes)
    if scores:
        write_rows(directory/"candidate-errors.csv", scores)
        write_rows(directory/"candidate-observables.csv", [dict(candidate=name, time_s=t, **frame.observables)
                   for name, frames in candidates.items() for t, frame in frames.items()])
        if len(candidates) > 1:
            write_rows(directory/"ordering.csv", list(pairwise_order(changes, scores, candidates)))
    metadata = {"scene": scene, "candidates": provenance, "source_modes": list(SOURCES),
                "space_factors": SCALES, "time_subdivisions": SUBDIVISIONS,
                "width_minimum_fraction_of_supply": .01, "wet_levels_ug_mm2": WET_LEVELS}
    (directory/"study.json").write_text(json.dumps(metadata, indent=2, allow_nan=False)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--candidate-run", type=Path, action="append", default=[],
                        help="Finite-drop v1 export directory with pilot-run.json")
    parser.add_argument("--shifted", action="store_true", help="Use the displaced drop and perturbed doses")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.jobs < 1 or args.directory.exists():
        parser.error("Supply a positive worker count and a fresh output directory")
    study(args.directory, args.candidate_run, shifted=args.shifted, jobs=args.jobs)


if __name__ == "__main__":
    main()
