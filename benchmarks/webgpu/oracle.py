# SPDX-License-Identifier: MPL-2.0
"""Input preparation, CPU-independent ledgers and evaluation for the GPU pilot."""
import json
from dataclasses import asdict
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image

from .browser import field_stride
from .brushes import BRUSH_CASES, BrushControl, check_painting, coat_count, handle_paths, strokes
from benchmarks.tools.bench import EXPECTED, digest, read_cases
from benchmarks.tools.compare import PIGMENTS, TOLERANCES, WATER, compare_runs
from reference.materials.parameters import Colourant, Paper
from reference.brush.contact import DRY_CONTACT_SCALE_UM
from reference.optics import reflectance
from reference.painting import replay, write_observations
from reference.paper.relief import elevation_from_scene
from reference.transport.sources import disk_coverage

MATERIAL_CASES = ("ink-stock", "ink-dilute", "overlap", "wet-mix", "glaze-blue-over-yellow",
                  "glaze-yellow-over-blue", "glaze-stack", "flooded-sheet")
PAPER_CASES = ("wet-cross-tooth", "prewet-surface", "prewet-pore")
SOURCES = {name: name for name in ("dry-idle", "finite-drop", *MATERIAL_CASES, *BRUSH_CASES, *PAPER_CASES)}
SOURCES.update({"flooded-prefix": "flooded-sheet", "reserve-drop": "finite-drop",
                "simultaneous": "wet-cross-flat", "wet-cross-margin": "wet-cross-flat", "rewet-unblotted": "rewet-mobile",
                "overlap": "wet-mix", "glaze-stack": "glaze-blue-over-yellow"})
OPTICAL_CASES = ("wet-mix", "glaze-blue-over-yellow", "glaze-yellow-over-blue", "glaze-stack")


def _prefix(scene, until):
    if not np.isfinite(until) or until < 0 or until > scene["observations_s"][-1]:
        raise ValueError("End time must fall within the selected case")
    times = [t for t in scene["observations_s"] if t < until]
    return {**scene, "observations_s": [*times, until],
            "actions": [a for a in scene["actions"] if a["kind"] == "stroke" or a["time_s"] <= until]}


def _shape(scene):
    return tuple(round(length / scene["spacing_mm"]) for length in reversed(scene["size_mm"]))


def _elevation(scene):
    ny, nx = _shape(scene)
    h = scene["spacing_mm"]
    xy = np.meshgrid((np.arange(nx)+.5)*h, (np.arange(ny)+.5)*h)
    return elevation_from_scene(scene["relief"], *xy).astype(np.float32)


def _impulses(scene):
    ny, nx = _shape(scene)
    h = scene["spacing_mm"]
    for action in scene["actions"]:
        if action["kind"] == "stroke":
            continue
        time = action["time_s"]
        if action["kind"] == "prewet" and action["layer"] == "surface" and "rect_mm" not in action:
            yield {"time": time, "uniformWater": action["water_ug_mm2"]}
            continue
        if action["kind"] == "prewet":
            yield prewet_input(action, scene["size_mm"])
            continue
        pigment = action.get("pigment_ug", {})
        if action["kind"] not in ("drop", "lift") or not set(pigment) <= scene["paints"].keys():
            raise ValueError("Unsupported painting impulse")
        x, y = np.meshgrid((np.arange(nx) + .5) * h, (np.arange(ny) + .5) * h)
        cx, cy = action["center_mm"]
        weights = disk_coverage(x-cx, y-cy, action["radius_mm"], h)
        indices = np.flatnonzero(weights)
        unit = weights.flat[indices] / (h*h * weights.sum())
        dose = {"time": time, "indices": indices.tolist(), "water": (action["water_ug"] * unit).tolist(),
                "pigment": np.concatenate([pigment.get(p, 0.) * unit for p in scene["paints"]]).tolist()}
        if action["kind"] == "lift":
            dose["lift"] = True
        yield dose


def prewet_input(action, size):
    rect = action.get("rect_mm", [0., 0., *size])
    x0, y0, x1, y1 = rect
    if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]) or action["layer"] not in ("surface", "pore"):
        raise ValueError("Invalid prewet region or layer")
    loading = action["water_ug_mm2"]
    if not np.isfinite(loading) or loading < 0:
        raise ValueError("Invalid prewet loading")
    return dict(time=action["time_s"], rect=rect, layer=action["layer"], loading=loading)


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
    if case == "wet-cross-margin":
        # Supplemental long control. Preserve the handle motion and loads,
        # giving the trailing tuft room to stay fully on the sheet.
        scene["title"] = "Wet crossing with a 4 mm margin"
        scene["size_mm"] = [length+8 for length in scene["size_mm"]]
        for action in scene["actions"]:
            for point in action["points"]:
                point[1] += 4
                point[2] += 4
    if case == "simultaneous":
        scene["title"] = "Two brushes crossing in one wet interval"
        for point in scene["actions"][1]["points"]:
            point[0] = round(point[0]-3., 8)
    if case == "rewet-unblotted":
        scene["title"] = "Matched rewetting without the blot"
        scene["actions"] = [a for a in scene["actions"] if a["kind"] != "lift"]
    if case == "overlap":
        # Two offset wet footprints with different capture and passage rates.
        _, crossing = read_cases(["wet-cross-flat"])
        materials = crossing["wet-cross-flat"]
        scene.update(title="Offset wet charges", paper=materials["paper"], paints=materials["paints"],
                     observations_s=[0., 1., 2.5, 8., 25., 150.])
        scene["actions"][1].update(time_s=1., center_mm=[8.85, 5.45])
    if case == "glaze-stack":
        scene["title"] = "Three dry passes with a third pigment"
        scene["paints"]["permanent_carmin"] = dict(scene["paints"]["ultramarine"])
        scene["actions"].append({**scene["actions"][0], "time_s": 20., "pigment_ug": {"permanent_carmin": 0.18}})
        scene["observations_s"] = [0., 9.5, 10., 19.5, 20., 30.]
    if case == "flooded-prefix":
        scene = _prefix(scene, 1.)
    if until is not None:
        scene = _prefix(scene, until)
    surface = None
    if case == "wet-cross-tooth":
        z = _elevation(scene)
        surface = np.stack((z, np.ones_like(z)), axis=-1).ravel().tolist()
    return scene, inputs(scene, surface=surface, clear_prefix=case == "flooded-prefix")


def inputs(scene, *, surface=None, clear_prefix=False):
    """Translate only settings representable by this browser protocol."""
    allowed = {"version", "title", "size_mm", "spacing_mm", "step_s", "brush_step_s", "paper",
               "paints", "actions", "observations_s"}
    if surface is not None:
        if "relief" not in scene:
            raise ValueError("A prepared surface requires matching relief")
        allowed.update(("relief", "formation"))
    if scene.get("version") != 1 or set(scene) - allowed:
        raise ValueError(f"Unsupported WebGPU scene version or options: {sorted(set(scene)-allowed)}")
    ny, nx = _shape(scene)
    names = list(scene["paints"])
    if clear_prefix:
        names = names[:1]  # preserve the original clear-column workload
    spectra = []
    colourants = []
    for name in names:
        k, s = reflectance._palette()[name]
        spectra.append({"k": k.tolist(), "s": s.tolist()})
        colourants.append(asdict(Colourant(**scene["paints"][name])))
    optics = {"backing": reflectance.paper_spectrum().tolist(), "weights": reflectance._colour_weights().tolist(),
              "scale": 1., "visibility": 1.}
    spec = {"nx": nx, "ny": ny, "spacing": scene["spacing_mm"], "step": scene["step_s"],
            "paper": asdict(Paper(**scene["paper"]))}
    if surface is not None:
        spec["surface"] = surface
    if len(names) == 1:
        spec["colourant"] = colourants[0]
        optics.update(spectra[0])
    else:
        spec.update(colourants=colourants, paints=names)
        optics["spectra"] = spectra
    bundle = {"spec": spec, "times": scene["observations_s"], "actions": list(_impulses(scene)), "optics": optics}
    if strokes(scene):
        bundle.update(strokes=list(handle_paths(scene)), brushStep=min(scene["step_s"], scene["brush_step_s"]))
    if any(a.get("lift") for a in bundle["actions"]):
        spec["lifting"] = True
    if strokes(scene) or spec.get("lifting"):
        spec["coats"] = coat_count(scene)
    return bundle


def _scripted_supply(scene, time, remaining=()):
    water = 0.
    pigment = np.zeros(len(scene["paints"]))
    for action, load in zip(strokes(scene), remaining, strict=True):
        water += action["water_ug"] - load[0]
        pigment += [action.get("pigment_ug", {}).get(p, 0.) - mass
                    for p, mass in zip(scene["paints"], load[1:], strict=True)]
    for action in scene["actions"]:
        if action["kind"] in ("stroke", "lift") or action["time_s"] > time:
            continue
        if action["kind"] == "prewet":
            x0, y0, x1, y1 = action.get("rect_mm", (0., 0., *scene["size_mm"]))
            water += (x1-x0)*(y1-y0)*action["water_ug_mm2"]
        else:
            water += action["water_ug"]
            pigment += [action.get("pigment_ug", {}).get(p, 0.) for p in scene["paints"]]
    return float(water), pigment


def export_run(scene, frames, out, *, surface=None):
    """Preserve pigment identities and the bottom-to-top partition of each deposit."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    shape = _shape(scene)
    if ("relief" in scene) != (surface is not None):
        raise ValueError("Export the same paper input supplied to the candidate")
    elevation = np.zeros(shape, dtype=np.float32) if surface is None else (
        np.asarray(surface, dtype=np.float32).reshape(*shape, 2)[..., 0])
    area = scene["spacing_mm"]**2
    paints = list(scene["paints"])
    brush_count = len(strokes(scene))
    lifting = any(a["kind"] == "lift" for a in scene["actions"])
    clear_prefix = not brush_count and not any(a["kind"] == "drop" for a in scene["actions"])
    rows = []
    for i, (t, data) in enumerate(zip(scene["observations_s"], frames, strict=True)):
        if brush_count or lifting:
            packed, rgb, remaining, lifted = data
            if (remaining.shape != (brush_count, len(paints)+1) or not np.isfinite(remaining).all()
                    or np.any(remaining < 0)):
                raise ValueError("Invalid brush inventory")
        else:
            packed, rgb = data
            remaining = np.empty((0, len(paints)+1))
            lifted = None
        removed = np.zeros(1+len(paints))
        if lifting:
            if (lifted is None or lifted.shape != (1+len(paints), *shape) or
                    not np.isfinite(lifted).all() or np.any(lifted < 0)):
                raise ValueError("Invalid blot ledger")
            removed = lifted.sum(axis=(1, 2), dtype=float)*area
            np.save(out/f"lifted-{i:03d}.npy", lifted, allow_pickle=False)
        packed = np.asarray(packed)
        rgb = np.asarray(rgb)
        count = 1 if clear_prefix and packed.shape == (*shape, 8) else len(paints)
        coats = 1 if clear_prefix and count == 1 else coat_count(scene)
        stride = field_stride(count, coats)
        if packed.dtype != np.float32 or packed.shape != (*shape, stride):
            raise ValueError(f"Checkpoint {i} needs {stride} float32 fields on the observation grid")
        if not np.isfinite(packed).all() or np.any(packed < 0):
            raise ValueError(f"Checkpoint {i} contains negative or nonfinite inventory")
        if rgb.dtype != np.uint8 or rgb.shape != (*shape, 3):
            raise ValueError(f"Checkpoint {i} needs an RGB8 image on the observation grid")
        # Preserve the submitted inventory exactly; form optical sums at host precision.
        fields = {k: packed[..., index] for index, k in enumerate(WATER)}
        for index, key in enumerate(PIGMENTS):
            masses = np.zeros((len(paints), *shape), dtype=np.float32)
            masses[:count] = packed[..., 2+index:2+4*count:4].transpose(2, 0, 1)
            fields[key] = masses
        evap_slot = 2 + 4 * count
        sealed = np.zeros((coats, len(paints), *shape), dtype=np.float64)
        slots = packed[..., evap_slot+1:evap_slot+1+coats*count]
        sealed[:, :count] = slots.reshape(*shape, coats, count).transpose(2, 3, 0, 1)
        while len(sealed) and not sealed[-1].any():
            sealed = sealed[:-1]
        bound = fields["deposited"]
        remainder = bound - sealed.sum(axis=0)
        if np.any(remainder < 0.) or np.any(fields["pore_deposit"] > bound):
            raise ValueError(f"Checkpoint {i} has a deposit subset larger than the deposit "
                             f"(coat excess {-remainder.min():g}, pore excess {(fields['pore_deposit']-bound).max():g})")
        active = remainder + fields["surface_pigment"] + fields["pore_pigment"]
        layers = np.concatenate((sealed, active[None, ...]))
        name = f"frame-{i:03d}"
        np.savez_compressed(out/(name+".npz"), time_s=t, spacing_mm=scene["spacing_mm"],
                            paints=paints, elevation_um=elevation, **fields,
                            optical_layers=layers, visible_optical_layers=layers)
        Image.fromarray(rgb).save(out/(name+".png"))
        masses = {key: field.sum(axis=(-1, -2), dtype=np.float64) * area for key, field in fields.items()}
        evaporated = float(packed[..., evap_slot].sum(dtype=np.float64) * area)
        water, pigment = _scripted_supply(scene, t, remaining)
        rows.append({"frame": name, "time_s": t, **{k+"_ug": v.tolist() for k, v in masses.items()},
                     "supplied_water_ug": water, "evaporated_water_ug": evaporated, "lifted_water_ug": float(removed[0]),
                     "water_error_ug": float(water - masses["surface_water"] - masses["pore_water"] - evaporated - removed[0]),
                     "supplied_pigment_ug": pigment.tolist(), "lifted_pigment_ug": removed[1:].tolist(),
                     "pigment_error_ug": (pigment - masses["surface_pigment"] - masses["pore_pigment"]
                                          - masses["deposited"] - removed[1:]).tolist(),
                     "brush_remaining_water_ug": remaining[:, 0].tolist(),
                     "brush_remaining_pigment_ug": remaining[:, 1:].tolist(),
                     "sealed_optical_layers": len(layers)-1})
    manifest = {"model": "darkerink-painting", "version": 1, "paints": paints, "scene": scene,
                "paper": asdict(Paper(**scene["paper"])),
                "colourants": {p: asdict(Colourant(**c)) for p, c in scene["paints"].items()},
                "observations": rows}
    if surface is not None:
        z = elevation.astype(float)
        manifest["relief"] = dict(min_um=float(z.min()), max_um=float(z.max()),
                                  sampled_sq_um=float((z-z.flat[0]).std()),
                                  dry_contact_scale_um=scene.get("dry_contact_scale_um", DRY_CONTACT_SCALE_UM))
    write_observations(rows, paints, out/"observations.csv")
    (out/"run.json").write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n")


def _cpu_replay(scene, directory):
    # Preserve unsplit handle segments (including future gestures) even for
    # an off-clock prefix. Painting validates the end of the complete path.
    times = scene["observations_s"]
    end = max((a["points"][-1][0] for a in strokes(scene)), default=0.)
    if end <= times[-1]:
        replay(scene, directory, save_fields=True)
        return
    run = replay({**scene, "observations_s": [*times, end]}, directory, save_fields=True)
    run["scene"] = scene
    run["observations"].pop()
    (directory/"run.json").write_text(json.dumps(run))
    write_observations(run["observations"], run["paints"], directory/"observations.csv")


def _expected(scene, case, directory):
    source = SOURCES[case]
    manifest, cases = read_cases([source])
    original = cases[source]
    end = scene["observations_s"][-1]
    if end not in original["observations_s"] or scene != _prefix(original, end):
        _cpu_replay(scene, directory)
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


def _optical_errors(layers, paints, rendered, paper_rgb):
    """Render the submitted physical stack independently in bounded batches."""
    max_error = 0
    squared_error = 0.
    rows_per_batch = max(1, 4096 // rendered.shape[1])
    for start in range(0, len(rendered), rows_per_batch):
        batch = layers[:, :, start:start+rows_per_batch]
        painted = np.any(batch > 0, axis=(0, 1))
        expected = np.broadcast_to(paper_rgb, (*painted.shape, 3)).copy()
        if painted.any():
            stack = [{p: plane[painted] for p, plane in zip(paints, layer, strict=True)} for layer in batch]
            expected[painted] = reflectance.render_srgb(stack)
        delta = expected.astype(np.int16) - rendered[start:start+len(painted)]
        max_error = max(max_error, int(np.abs(delta).max()))
        squared_error += np.square(delta, dtype=np.float64).sum()
    return max_error, float(np.sqrt(squared_error / rendered.size))


def mass_limit(supplied, time, nominal_step):
    relative = float(np.finfo(np.float32).eps) * max(1, ceil(time/nominal_step))
    return TOLERANCES["mass_ug"] + relative * supplied


def _material_checks(case, scene, impulses, frame, order, time, limits, sample, errors):
    """Check the source of each new species and, in still films, every local coat."""
    shape = _shape(scene)
    names = list(scene["paints"])
    deposited = frame["deposited"][order]
    surface = frame["surface_pigment"][order]
    pore = frame["pore_pigment"][order]
    wet_at = {}
    coats = {}
    for action in impulses:
        start = action["time"]
        if start > time or "indices" not in action:
            continue
        pigment = np.asarray(action["pigment"]).reshape(len(names), -1)
        dose = np.zeros_like(surface, dtype=float)
        dose.reshape(len(names), -1)[:, action["indices"]] = pigment
        for k, values in enumerate(dose):
            if not values.any() or k in wet_at:
                continue
            wet_at[k] = start
            if start == time:
                expected = values.astype(np.float32)
                if np.any(np.abs(surface[k]-expected) > np.spacing(expected)) or pore[k].any() or deposited[k].any():
                    errors.append(f"{names[k]} differs from its first prescribed footprint")
        if case in OPTICAL_CASES:
            # Equal disks. Simultaneous doses mix, later doses land on a fully dry film.
            if start not in coats:
                coats[start] = (np.zeros_like(dose), np.zeros(shape))
            load, water = coats[start]
            load += dose
            water.flat[action["indices"]] += action["water"]

    for k, name in enumerate(names):
        if k not in wet_at and (surface[k].any() or pore[k].any() or deposited[k].any()):
            errors.append(f"{name} appeared before its first dose")
    if case in OPTICAL_CASES and coats:
        expected = np.stack([load for load, _ in coats.values()])
        observed = frame["optical_layers"][:, order]
        if observed.shape != expected.shape:
            errors.append("Wrong number of optical layers")
        else:
            displacement = np.abs(observed-expected).sum(axis=(0, 2, 3))*scene["spacing_mm"]**2
            sample["layer_l1_ug"] = dict(zip(names, displacement.tolist(), strict=True))
            if (displacement > limits).any():
                errors.append("Dry layer order or wet mixture differs from prescribed doses")
        start = max(coats)
        load, water = coats[start]
        elapsed = time-start
        film = np.maximum(0., water - elapsed*scene["paper"]["evaporation_ug_mm2_s"])
        rates = np.array([scene["paints"][p]["capture_per_s"] for p in names])
        mobile = load * np.exp(-rates[:, None, None]*elapsed) * (film > 0)
        film_error = float(np.abs(frame["surface_water"] - film).sum() * scene["spacing_mm"]**2)
        sample["film_l1_ug"] = film_error
        if film_error > sample["water_residual_limit_ug"]:
            errors.append("Still-film evaporation differs from the prescribed demand")
        if pore.any() or frame["pore_water"].any() or frame["pore_deposit"].any():
            errors.append("Infiltration on an impermeable sheet")
        if (np.abs(surface-mobile).sum(axis=(1, 2))*scene["spacing_mm"]**2 > limits).any():
            errors.append("Mobile pigment differs from still-film capture")
    if case in ("overlap", "flooded-sheet") and len(wet_at) == len(names):
        sample["mixed_surface_cells"] = int(np.all(surface > 0., axis=0).sum())
        at = 1. if case == "overlap" else 4.5
        if time == at and not sample["mixed_surface_cells"]:
            errors.append("Expected overlapping wet pigments")
    dry_at = {"ink-stock": 120, "ink-dilute": 120, "overlap": 150, "flooded-sheet": 130}
    if time >= dry_at.get(case, float("inf")):
        if surface.any() or pore.any() or frame["surface_water"].any() or frame["pore_water"].any():
            errors.append("Remaining water or suspension at dry endpoint")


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
    elevation = _elevation(scene) if "relief" in scene else None
    brush = BrushControl(scene)
    previous_lift = np.zeros(1+len(scene["paints"]))
    for i, t in enumerate(scene["observations_s"]):
        name = f"frame-{i:03d}"
        row = rows[i]
        errors = []
        sample = {"time_s": t}
        remaining = brush.observe(t, row, sample, errors)
        supplied, colour = _scripted_supply(scene, t, remaining)
        lifted = np.array([row["lifted_water_ug"], *row["lifted_pigment_ug"]])
        if (lifted < previous_lift).any() or (not any(a.get("lift") and a["time"] == t for a in impulses)
                                             and not np.array_equal(previous_lift, lifted)):
            errors.append("Blot ledger decreased or changed without a blot")
        previous_lift = lifted
        with np.load(directory/(name+".npz"), allow_pickle=False) as frame:
            if elevation is not None and not np.array_equal(frame["elevation_um"], elevation):
                errors.append("Paper elevation differs from the prescribed float32 sheet")
            # Reconstruct budgets from candidate fields and the independent scripted source.
            # The v1 document exposes evaporation as a ledger, including no external supply.
            area = h*h
            water_stored = sum(frame[k].sum(dtype=np.float64) for k in WATER) * area
            order = [frame["paints"].tolist().index(p) for p in scene["paints"]]
            loads = np.add(frame["surface_pigment"], frame["pore_pigment"], dtype=np.float64)
            loads += frame["deposited"]
            solids = loads.sum(axis=(1, 2), dtype=np.float64)[order] * area
            water_error = float(supplied - water_stored - row["evaporated_water_ug"] - lifted[0])
            pigment_error = colour - solids - lifted[1:]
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
            if case in ("prewet-pore", "prewet-surface") and t == 0.:
                action = impulses[0]
                x0, y0, x1, y1 = action["rect"]
                dx = np.diff(np.clip(np.arange(nx+1)*h, x0, x1))
                dy = np.diff(np.clip(np.arange(ny+1)*h, y0, y1))
                prescribed = action["loading"]*np.outer(dy, dx)/area
                for layer in ("surface", "pore"):
                    expected = prescribed if layer == action["layer"] else 0.
                    if not np.allclose(frame[layer+"_water"], expected, rtol=1.e-7, atol=1.e-8):
                        errors.append("Prewet footprint differs in the "+layer+" layer")
            if (SOURCES[case] == "finite-drop" or case in ("ink-stock", "ink-dilute")) and impulses and t == impulses[0]["time"]:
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
            if case in ("flooded-prefix", "flooded-sheet") and t <= 1.:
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
            if case in MATERIAL_CASES:
                _material_checks(case, scene, impulses, frame, order, t, pigment_limits, sample, errors)
            if case in BRUSH_CASES or case in ("wet-cross-tooth", "wet-cross-margin"):
                if case == "brush-deposit-only":
                    brush.check_deposit(frame, sample, errors)
                check_painting(case if case in BRUSH_CASES else "wet-cross-flat", frame, row, sample, errors)
            optical_layers = frame["optical_layers"][:, order]
        with Image.open(directory/(name+".png")) as image:
            rendered = np.asarray(image).astype(np.int16)
            if not np.any(colour) and np.any(rendered != paper_rgb):
                errors.append("Unpigmented sheet differs from the spectral paper colour")
            max_error, rms = _optical_errors(optical_layers, scene["paints"], rendered, paper_rgb)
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
    if controls["passed"] and case in OPTICAL_CASES:
        result.update(quality_status="passed", quality={"profile": "still-film-v1", "status": "passed"})
    if controls["passed"] and case == "brush-deposit-only":
        result.update(quality_status="passed", quality={"profile": "flat-brush-v1", "status": "passed"})
    if controls["passed"] and SOURCES[case] == "finite-drop":
        from .drop_quality import assess
        quality = assess(scene, directory)
        if quality is not None:
            result.update(quality=quality, quality_status=quality["status"])
    if refine_time > 1:
        refined = {**scene, "step_s": scene["step_s"]/refine_time,
                   "brush_step_s": scene.get("brush_step_s", scene["step_s"])/refine_time}
        with TemporaryDirectory(prefix="darkerink-gpu-refinement-") as work:
            _cpu_replay(refined, Path(work))
            comparison = compare_runs(Path(work), directory)
        result["time_refined_cpu"] = {"role": "fixed-grid temporal sensitivity", "factor": refine_time,
                                      "step_s": refined["step_s"], "brush_step_s": refined["brush_step_s"],
                                      "checkpoints": comparison["checkpoints"], "errors": comparison["errors"]}
    return result
