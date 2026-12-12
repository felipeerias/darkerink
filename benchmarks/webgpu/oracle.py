# SPDX-License-Identifier: MPL-2.0
"""Input preparation, CPU-independent ledgers and evaluation for the flat-sheet GPU pilot."""
import json
from dataclasses import asdict
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image

from benchmarks.tools.bench import EXPECTED, digest, read_cases
from benchmarks.tools.compare import PIGMENTS, TOLERANCES, WATER, compare_runs
from reference.materials.parameters import Colourant, Paper
from reference.optics import reflectance
from reference.painting import replay, write_observations
from reference.transport.sources import disk_coverage

SOURCES = {"dry-idle": "dry-idle", "finite-drop": "finite-drop", "flooded-prefix": "flooded-sheet",
           "reserve-drop": "finite-drop"}


def _prefix(scene, until):
    if not np.isfinite(until) or until < 0 or until > scene["observations_s"][-1]:
        raise ValueError("End time must fall within the selected case")
    times = [t for t in scene["observations_s"] if t < until]
    return {**scene, "observations_s": [*times, until],
            "actions": [a for a in scene["actions"] if a["time_s"] <= until]}


def _shape(scene):
    return tuple(round(length / scene["spacing_mm"]) for length in reversed(scene["size_mm"]))


def _impulses(scene):
    ny, nx = _shape(scene)
    h = scene["spacing_mm"]
    colour = next(iter(scene["paints"]))
    for action in scene["actions"]:
        time = action["time_s"]
        if action["kind"] == "prewet" and action["layer"] == "surface" and "rect_mm" not in action:
            yield {"time": time, "uniformWater": action["water_ug_mm2"]}
            continue
        if action["kind"] != "drop" or set(action["pigment_ug"]) != {colour}:
            raise ValueError("Pilot supports uniform surface water and single-pigment drops")
        x, y = np.meshgrid((np.arange(nx) + .5) * h, (np.arange(ny) + .5) * h)
        cx, cy = action["center_mm"]
        weights = disk_coverage(x-cx, y-cy, action["radius_mm"], h)
        indices = np.flatnonzero(weights)
        unit = weights.flat[indices] / (h*h * weights.sum())
        yield {"time": time, "indices": indices.tolist(),
               "water": (action["water_ug"] * unit).tolist(),
               "pigment": (action["pigment_ug"][colour] * unit).tolist()}


def prepare(case: str, scale: int = 1, shifted: bool = False, until=None):
    """Resolve physical input geometry and calibration; no reference outputs enter the bundle."""
    if case not in SOURCES or type(scale) is not int or scale < 1:
        raise ValueError("Choose a supported pilot case and a positive integer grid scale")
    if shifted and case != "finite-drop":
        raise ValueError("The shifted-dose control applies only to finite-drop")
    source = SOURCES[case]
    _, cases = read_cases([source])
    scene = cases[source]
    scene["spacing_mm"] /= scale
    if shifted:
        # Perturb both subcell phases, as well as the independently prescribed mass.
        drop = scene["actions"][0]
        x, y = drop["center_mm"]
        drop["center_mm"] = [x + 1.17, y - .89]
        drop["water_ug"] *= .81
        drop["pigment_ug"] = {p: value * 1.13 for p, value in drop["pigment_ug"].items()}
    if case == "reserve-drop":
        # Reserved after the pilot and exchange work. Vary footprint as well as dose.
        scene["actions"][0].update(center_mm=[10.73, 4.62], radius_mm=1.29, water_ug=111.25,
                                   pigment_ug={"ultramarine": 2.95})
    if case == "flooded-prefix":
        scene = _prefix(scene, 1.)
    if until is not None:
        scene = _prefix(scene, until)
    ny, nx = _shape(scene)
    name = next(iter(scene["paints"]))
    k, s = reflectance._palette()[name]
    optics = {"k": k.tolist(), "s": s.tolist(), "backing": reflectance.paper_spectrum().tolist(),
              "weights": reflectance._colour_weights().tolist(), "scale": 1., "visibility": 1.}
    spec = {"nx": nx, "ny": ny, "spacing": scene["spacing_mm"], "step": scene["step_s"],
            "paper": asdict(Paper(**scene["paper"])), "colourant": asdict(Colourant(**scene["paints"][name]))}
    return scene, {"spec": spec, "times": scene["observations_s"], "actions": list(_impulses(scene)),
                   "optics": optics}


def _scripted_supply(scene, time):
    water = 0.
    pigment = np.zeros(len(scene["paints"]))
    for action in scene["actions"]:
        if action["time_s"] > time:
            continue
        if action["kind"] == "prewet":
            water += np.prod(scene["size_mm"]) * action["water_ug_mm2"]
        else:
            water += action["water_ug"]
            pigment += [action["pigment_ug"].get(p, 0.) for p in scene["paints"]]
    return float(water), pigment


def export_run(scene, frames, out):
    """Encode packed float32 snapshots as v1. Host sums inventories in float64.

    Packed slots hold two water stores, two mobile and two deposited pigment stores,
    accumulated local evaporation, and the single possible sealed coat. Any additional
    species in the clear flooded prefix have zero prescribed and simulated inventory.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    shape = _shape(scene)
    area = scene["spacing_mm"]**2
    paints = list(scene["paints"])
    rows = []
    for i, (t, (packed, rgb)) in enumerate(zip(scene["observations_s"], frames, strict=True)):
        packed = np.asarray(packed)
        rgb = np.asarray(rgb)
        if packed.dtype != np.float32 or packed.shape != (*shape, 8):
            raise ValueError(f"Checkpoint {i} needs eight float32 fields on the observation grid")
        if not np.isfinite(packed).all() or np.any(packed < 0):
            raise ValueError(f"Checkpoint {i} contains negative or nonfinite inventory")
        if rgb.dtype != np.uint8 or rgb.shape != (*shape, 3):
            raise ValueError(f"Checkpoint {i} needs an RGB8 image on the observation grid")
        # Preserve the submitted inventory exactly; form optical sums at host precision.
        fields = {k: packed[..., index] for index, k in enumerate(WATER)}
        for index, key in enumerate(PIGMENTS, start=2):
            masses = np.zeros((len(paints), *shape), dtype=np.float32)
            masses[0] = packed[..., index]
            fields[key] = masses
        total = np.add(fields["surface_pigment"], fields["pore_pigment"], dtype=np.float64)
        total += fields["deposited"]
        sealed = np.zeros_like(total)
        sealed[0] = packed[..., 7]
        if np.any(sealed > fields["deposited"]) or np.any(fields["pore_deposit"] > fields["deposited"]):
            raise ValueError(f"Checkpoint {i} has a deposit subset larger than the deposit")
        layers = np.stack([sealed, total-sealed]) if sealed.any() else total[None, ...]
        name = f"frame-{i:03d}"
        np.savez_compressed(out/(name+".npz"), time_s=t, spacing_mm=scene["spacing_mm"],
                            paints=paints, elevation_um=np.zeros(shape, dtype=np.float32), **fields,
                            optical_layers=layers, visible_optical_layers=layers)
        Image.fromarray(rgb).save(out/(name+".png"))
        masses = {key: field.sum(axis=(-1, -2), dtype=np.float64) * area for key, field in fields.items()}
        evaporated = float(packed[..., 6].sum(dtype=np.float64) * area)
        water, pigment = _scripted_supply(scene, t)
        rows.append({"frame": name, "time_s": t, **{k+"_ug": v.tolist() for k, v in masses.items()},
                     "supplied_water_ug": water, "evaporated_water_ug": evaporated, "lifted_water_ug": 0.,
                     "water_error_ug": float(water - masses["surface_water"] - masses["pore_water"] - evaporated),
                     "supplied_pigment_ug": pigment.tolist(), "lifted_pigment_ug": [0.]*len(paints),
                     "pigment_error_ug": (pigment - masses["surface_pigment"] - masses["pore_pigment"]
                                          - masses["deposited"]).tolist(),
                     "brush_remaining_water_ug": [], "brush_remaining_pigment_ug": [],
                     "sealed_optical_layers": len(layers)-1})
    manifest = {"model": "darkerink-painting", "version": 1, "paints": paints, "scene": scene,
                "paper": asdict(Paper(**scene["paper"])),
                "colourants": {p: asdict(Colourant(**c)) for p, c in scene["paints"].items()},
                "observations": rows}
    write_observations(rows, paints, out/"observations.csv")
    (out/"run.json").write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n")


def _expected(scene, case, directory):
    source = SOURCES[case]
    manifest, cases = read_cases([source])
    original = cases[source]
    end = scene["observations_s"][-1]
    if end not in original["observations_s"] or scene != _prefix(original, end):
        replay(scene, directory, save_fields=True)
        return {"kind": "same-grid CPU replay", "scene": source}
    archive = EXPECTED / manifest["reference_archive"]
    if digest(archive) != manifest["archive_sha256"]:
        raise ValueError("CPU archive differs from its recorded checksum")
    with ZipFile(archive) as z:
        run = json.loads(z.read(f"{source}/run.json"))
        run["scene"] = scene
        run["observations"] = run["observations"][:len(scene["observations_s"])]
        for row in run["observations"]:
            for ext in ("png", "npz"):
                filename = f"{row['frame']}.{ext}"
                (directory/filename).write_bytes(z.read(f"{source}/{filename}"))
    (directory/"run.json").write_text(json.dumps(run))
    return {"kind": "frozen CPU checkpoints", "scene": source, "revision": manifest["model_revision"],
            "archive_sha256": manifest["archive_sha256"]}


def _optical_errors(load, paint, rendered, paper_rgb):
    """Compare RGB to the single-pigment optical solution on the submitted fields.

    Unit pore visibility and common pigment coefficients make the dry stack equivalent
    to one layer. Batch the 31-band calculation to bound memory on a refined sheet.
    """
    max_error = 0
    squared_error = 0.
    rows_per_batch = max(1, 4096 // load.shape[1])
    for start in range(0, len(load), rows_per_batch):
        batch = load[start:start+rows_per_batch]
        expected = np.broadcast_to(paper_rgb, (*batch.shape, 3)).copy()
        painted = batch > 0
        if painted.any():
            expected[painted] = reflectance.render_srgb({paint: batch[painted]})
        delta = expected.astype(np.int16) - rendered[start:start+len(batch)]
        max_error = max(max_error, int(np.abs(delta).max()))
        squared_error += np.square(delta, dtype=np.float64).sum()
    return max_error, float(np.sqrt(squared_error / rendered.size))


def mass_limit(supplied, time, nominal_step):
    relative = float(np.finfo(np.float32).eps) * max(1, ceil(time/nominal_step))
    return TOLERANCES["mass_ug"] + relative * supplied


def _controls(scene, case, directory):
    """Test source raster, blank response and uniform-column water against independent limits.

    A one-ULP input cast and a small f32 arithmetic envelope cover known input/column
    operations. The provisional ledger screen uses the v1 absolute mass floor plus
    one f32 relative epsilon of supply per nominal step elapsed. This explicit pilot
    screen flags inventory drift independently of spatial/appearance error. It is
    an engineering target, not a forward error bound for a particular solver.
    """
    ny, nx = _shape(scene)
    h = scene["spacing_mm"]
    rows = json.loads((directory/"run.json").read_text())["observations"]
    impulses = list(_impulses(scene))
    paper_rgb = reflectance.spectrum_srgb(reflectance.paper_spectrum()).astype(int)
    checks = []
    previous_evaporation = 0.
    for i, t in enumerate(scene["observations_s"]):
        name = f"frame-{i:03d}"
        row = rows[i]
        supplied, colour = _scripted_supply(scene, t)
        errors = []
        sample = {"time_s": t}
        with np.load(directory/(name+".npz"), allow_pickle=False) as frame:
            # Reconstruct budgets from candidate fields and the independent scripted source.
            # The v1 document exposes evaporation as a ledger, including no external supply.
            area = h*h
            water_stored = sum(frame[k].sum(dtype=np.float64) for k in WATER) * area
            order = [frame["paints"].tolist().index(p) for p in scene["paints"]]
            loads = np.add(frame["surface_pigment"], frame["pore_pigment"], dtype=np.float64)
            loads += frame["deposited"]
            solids = loads.sum(axis=(1, 2), dtype=np.float64)[order] * area
            water_error = float(supplied - water_stored - row["evaporated_water_ug"])
            pigment_error = colour - solids
            sample["water_residual_ug"] = water_error
            sample["pigment_residual_ug"] = dict(zip(scene["paints"], pigment_error.tolist(), strict=True))
            sample["relative_water_residual"] = water_error / supplied if supplied else None
            sample["relative_pigment_residual"] = {p: float(err/dose) if dose else None for p, err, dose in
                                                   zip(scene["paints"], pigment_error, colour, strict=True)}
            # The same physical duration receives the same allowance for both candidates.
            water_limit = mass_limit(supplied, t, scene["step_s"])
            pigment_limits = mass_limit(colour, t, scene["step_s"])
            sample["water_residual_limit_ug"] = water_limit
            sample["pigment_residual_limit_ug"] = dict(zip(scene["paints"], pigment_limits.tolist(), strict=True))
            if abs(water_error) > water_limit:
                errors.append("Water conservation residual exceeds pilot ledger screen")
            if np.any(np.abs(pigment_error) > pigment_limits):
                errors.append("Pigment conservation residual exceeds pilot ledger screen")
            if row["evaporated_water_ug"] < previous_evaporation:
                errors.append("Cumulative evaporated water decreased")
            previous_evaporation = row["evaporated_water_ug"]
            if not supplied:
                if any(np.any(frame[key]) for key in (*WATER, *PIGMENTS)) or row["evaporated_water_ug"] != 0.:
                    errors.append("Blank sheet has nonzero inventory")
            if SOURCES[case] == "finite-drop" and impulses and t == impulses[0]["time"]:
                action = impulses[0]
                for key, values in (("surface_water", action["water"]),
                                    ("surface_pigment", action["pigment"])):
                    expected = np.zeros(nx*ny, dtype=np.float32)
                    expected[action["indices"]] = values
                    diff = np.abs(frame[key].reshape(-1) - expected)
                    sample[key+"_dose_max_error_ug_mm2"] = float(diff.max())
                    if np.any(diff > np.spacing(expected)):
                        errors.append(key+" differs from the prescribed dose footprint")
                if any(np.any(frame[key]) for key in ("pore_water", "pore_pigment", "deposited")):
                    errors.append("The just-deposited drop already changed reservoir")
            if SOURCES[case] == "finite-drop" and t == 2.5:
                # At the first wet reference checkpoint the carrier has moved in three
                # independently observable ways. Require signs only, without assuming
                # how closely an alternative scheme follows the coarse CPU trajectory.
                outside = np.ones(ny*nx, dtype=bool)
                outside[impulses[0]["indices"]] = False
                pore = frame["pore_water"].astype(np.float64)
                wet = frame["surface_water"] + pore
                sample["water_outside_initial_footprint_ug"] = float(wet.ravel()[outside].sum() * area)
                sample["pore_uptake_ug"] = float(pore.sum() * area)
                sample["evaporated_water_ug"] = row["evaporated_water_ug"]
                if sample["water_outside_initial_footprint_ug"] <= 0.:
                    errors.append("Water has not spread beyond the initial drop footprint")
                if sample["pore_uptake_ug"] <= 0. or sample["evaporated_water_ug"] <= 0.:
                    errors.append("Wet drop shows no pore uptake or evaporation")
            if case == "flooded-prefix":
                # Flood remains above the pores everywhere throughout this one-second control.
                demand = scene["paper"]["evaporation_ug_mm2_s"] * t
                expected = impulses[0]["uniformWater"] - demand
                amount = frame["surface_water"].astype(np.float64) + frame["pore_water"]
                error = float(np.abs(amount-expected).max())
                sample["column_max_error_ug_mm2"] = error
                tolerance = float(8 * np.spacing(np.float32(impulses[0]["uniformWater"])))
                sample["column_tolerance_ug_mm2"] = tolerance
                if error > tolerance:
                    errors.append("Uniform water column violates the prescribed evaporative loss")
                if abs(row["evaporated_water_ug"] - nx*ny*h*h*demand) > nx*ny*h*h*tolerance:
                    errors.append("Evaporation ledger differs from uniform evaporative demand")
                # During this wet prefix P'=k*S*(1-P/C), where P and S are pore and
                # surface densities. The reference exchanges first and evaporates
                # second, whereas a substepped solver can interleave these operations.
                # S never exceeds W0, hence P <= k*t*W0. Lower-bound both positive
                # factors of the flux by their worst values over the entire interval.
                # These bounds also encompass a single monotone Euler exchange step.
                initial = impulses[0]["uniformWater"]
                rate_time = scene["paper"]["infiltration_per_s"] * t
                capacity = scene["paper"]["capacity_ug_mm2"]
                upper = min(initial, capacity, rate_time * initial)
                lower = rate_time * max(0., expected - upper) * max(0., 1. - upper/capacity)
                pore = frame["pore_water"]
                minimum, maximum = float(pore.min()), float(pore.max())
                sample["pore_density_bounds_ug_mm2"] = [lower, upper]
                sample["pore_density_observed_ug_mm2"] = [minimum, maximum]
                if minimum < lower - tolerance or maximum > upper + tolerance:
                    errors.append("Uniform pore uptake outside kinetic bounds")
        with Image.open(directory/(name+".png")) as image:
            rendered = np.asarray(image).astype(np.int16)
            if not np.any(colour) and np.any(rendered != paper_rgb):
                errors.append("Unpigmented sheet differs from the spectral paper colour")
            active = next(iter(scene["paints"]))
            max_error, rms = _optical_errors(loads[order[0]], active, rendered, paper_rgb)
            sample["optical_max_error_levels"] = max_error
            sample["optical_rmse_levels"] = rms
            sample["optical_tolerance_levels"] = 1
            if max_error > 1:
                errors.append("Rendered RGB disagrees with the exported pigment reservoirs")
        sample["errors"] = errors
        checks.append(sample)
    return {"passed": not any(c["errors"] for c in checks), "checkpoints": checks,
            "scope": "Source, wet evolution, spectral rendering, analytic uniform-water and provisional conservation controls; no transport quality budget."}


def evaluate(scene, case, directory, refine_time=1):
    """Score the nominal CPU trajectory and optionally a separate time-refined CPU run.

    Refinement keeps the input raster, observation grid and event clock fixed. A
    smaller CPU step does not establish a converged spatial or physical solution.
    """
    if type(refine_time) is not int or refine_time < 1:
        raise ValueError("Time refinement factor must be a positive integer")
    directory = Path(directory)
    with TemporaryDirectory(prefix="darkerink-gpu-oracle-") as work:
        ref = _expected(scene, case, Path(work))
        strict = compare_runs(Path(work), directory)
    if len(strict["checkpoints"]) != len(scene["observations_s"]) or any(c["schema_errors"] for c in strict["checkpoints"]):
        controls = {"passed": False, "errors": ["Could not read matching complete v1 observations"]}
    else:
        controls = _controls(scene, case, directory)
    result = {"reference": ref, "strict_cpu": strict, "controls": controls,
              "quality_status": "unresolved" if controls["passed"] else "failed"}
    if controls["passed"] and SOURCES[case] == "finite-drop":
        from .drop_quality import assess
        quality = assess(scene, directory)
        if quality is not None:
            result.update(quality=quality, quality_status=quality["status"])
    if refine_time > 1:
        refined = {**scene, "step_s": scene["step_s"]/refine_time,
                   "brush_step_s": scene.get("brush_step_s", scene["step_s"])/refine_time}
        with TemporaryDirectory(prefix="darkerink-gpu-refinement-") as work:
            replay(refined, Path(work), save_fields=True)
            comparison = compare_runs(Path(work), directory)
        result["time_refined_cpu"] = {"role": "fixed-grid temporal sensitivity", "factor": refine_time,
                                      "step_s": refined["step_s"], "brush_step_s": refined["brush_step_s"],
                                      "checkpoints": comparison["checkpoints"], "errors": comparison["errors"]}
    return result
