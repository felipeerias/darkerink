# SPDX-License-Identifier: MPL-2.0
"""Compare two same-grid Painting v1 --fields exports at their physical checkpoints.

Tolerances verify CPU replay. Physical accuracy and acceptable GPU approximation
error need their own measurements. V1 defines cell-centred arrays in (y,x) order
from the top left, mm and seconds, and areal mass densities in µg/mm².
"""
import argparse
import csv
import json
from pathlib import Path
from zipfile import BadZipFile

import numpy as np
from PIL import Image

TOLERANCES = {"mass_ug": 1e-6, "field_l1_ug": 1e-6, "field_max_ug_mm2": 1e-8,
              "csv_rounding_ug": 5.1e-7, "elevation_max_um": 1e-8, "rgb_max_levels": 0}
WATER = ("surface_water", "pore_water")
PIGMENTS = ("surface_pigment", "pore_pigment", "deposited", "pore_deposit")
STACKS = ("optical_layers", "visible_optical_layers")
WATER_LEDGER = (*WATER, "supplied_water", "evaporated_water", "lifted_water", "water_error")
PIGMENT_LEDGER = (*PIGMENTS, "supplied_pigment", "lifted_pigment", "pigment_error")
INPUT_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError, EOFError, csv.Error, BadZipFile)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numbers(value, label, shape, *, signed=False, issues=None):
    array = np.asarray(value)
    require(array.shape == shape, f"{label}: expected shape {shape}, found {array.shape}")
    require(array.dtype.kind in "iuf", f"{label}: expected real numeric data")
    array = np.asarray(array, dtype=np.float64)
    require(np.isfinite(array).all(), f"{label}: nonfinite value")
    if not signed and np.any(array < 0):
        if issues is None:
            raise ValueError(f"{label}: negative value")
        issues.append(f"{label}: negative value")
    return array


def same_amount(actual, expected, label, tolerance, issues):
    difference = float(np.abs(np.asarray(actual) - expected).max())
    if not difference <= tolerance:
        issues.append(f"{label}: discrepancy {difference:.8g} exceeds {tolerance:g}")


class Run:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.manifest = json.loads((self.directory / "run.json").read_text())
        json.dumps(self.manifest, allow_nan=False)
        m = self.manifest
        self.scene = scene = m["scene"]
        require(m["model"] == "darkerink-painting" and m["version"] == scene["version"] == 1,
                "unsupported model or schema version (expected darkerink-painting v1)")
        require(isinstance(scene["paints"], dict) and isinstance(scene.get("paper", {}), dict)
                and isinstance(scene.get("pore_visibility", {}), dict), "invalid scene material tables")
        self.names = sorted(scene["paints"])
        self.order = self.species_order(m["paints"])
        # Archive v1 stores the effective material. Future defaults in the
        # live solver must never change the interpretation of an old run.
        paper_keys = {"capacity_ug_mm2", "pore_diffusivity_mm2_s", "surface_diffusivity_mm2_s",
                      "infiltration_per_s", "evaporation_ug_mm2_s", "crossgrain_ratio", "clog_mass_ug_mm2"}
        require(set(m["paper"]) == paper_keys, "wrong effective paper keys")
        require(all(m["paper"][k] == v for k, v in scene.get("paper", {}).items()), "effective paper differs from scene")
        require(sorted(m["colourants"]) == self.names, "effective colourant labels differ from scene")
        for name, supplied in scene["paints"].items():
            actual = m["colourants"][name]
            require(isinstance(supplied, dict), "invalid parameters for " + name)
            require(set(actual) == {"capture_per_s", "release_per_s", "passage", "surface_dispersion_mm2_s"},
                    "wrong effective colourant keys for " + name)
            require(all(actual[k] == v for k, v in supplied.items()), "effective colourant differs from scene: " + name)
        self.times = scene["observations_s"]
        times = numbers(self.times, "observations_s", (len(self.times),))
        require(len(times) > 0 and (np.diff(times) > 0).all(), "expected unique increasing checkpoints")
        self.rows = m["observations"]
        require(len(times) == len(self.rows), "checkpoint count differs from observations_s")
        self.spacing = float(numbers(scene["spacing_mm"], "spacing_mm", ()))
        self.steps = {k: float(numbers(scene.get(k, scene["step_s"]), k, ()))
                      for k in ("step_s", "brush_step_s")}
        require(min(self.steps.values()) > 0, "integration steps must be positive")
        size = numbers(scene["size_mm"], "size_mm", (2,))
        require(self.spacing > 0, "spacing_mm must be positive")
        cells = np.rint(size / self.spacing).astype(int)
        require((cells >= 2).all() and np.allclose(size, cells * self.spacing, atol=1e-9, rtol=0),
                "sheet dimensions do not resolve into whole cells")
        self.shape = (int(cells[1]), int(cells[0]))
        self.brushes = [a for a in scene["actions"] if a["kind"] == "stroke"]
        require("relief" in scene or "relief" not in m, "unexpected relief summary on flat scene")
        path = self.directory / "observations.csv"
        self.csv_rows = None
        if path.exists():
            with path.open(newline="") as stream:
                reader = csv.DictReader(stream)
                self.csv_rows = list(reader)
                columns = {"time_s", "surface_water_ug", "pore_water_ug", "evaporated_water_ug", "lifted_water_ug"}
                columns.update(f"{p}_{f}_ug" for p in self.names for f in PIGMENTS)
                require(reader.fieldnames and len(reader.fieldnames) == len(columns)
                        and set(reader.fieldnames) == columns, "observations.csv has different columns")
            require(len(self.csv_rows) == len(self.rows), "observations.csv checkpoint count differs")

    def species_order(self, names):
        require(isinstance(names, list) and names and sorted(names) == self.names,
                "species labels differ from the named paints in the scene")
        return [names.index(name) for name in self.names]

    def ledger(self, row, issues):
        ledger = {}
        for name in WATER_LEDGER:
            key = name + "_ug"
            ledger[name] = float(numbers(row[key], key, (), signed=name == "water_error", issues=issues))
        for name in PIGMENT_LEDGER:
            key = name + "_ug"
            values = numbers(row[key], key, (len(self.names),), signed=name == "pigment_error", issues=issues)
            for paint, value in zip(self.names, values[self.order]):
                ledger[f"{name}.{paint}"] = float(value)
        remaining_water = numbers(row["brush_remaining_water_ug"], "brush_remaining_water_ug",
                                  (len(self.brushes),), issues=issues)
        remaining_pigment = row["brush_remaining_pigment_ug"]
        if self.brushes:
            remaining_pigment = numbers(remaining_pigment, "brush_remaining_pigment_ug",
                                        (len(self.brushes), len(self.names)), issues=issues)[:, self.order]
        else:
            require(remaining_pigment == [], "unexpected brush pigment inventories")
        for i in range(len(self.brushes)):
            ledger[f"brush_{i}.water"] = float(remaining_water[i])
            for paint, amount in zip(self.names, remaining_pigment[i]):
                ledger[f"brush_{i}.{paint}"] = float(amount)
        return ledger

    def verify_budget(self, ledger, time, issues):
        # A field integral was already checked against each reported store.
        water_error = ledger["supplied_water"] - sum(ledger[f] for f in
                        (*WATER, "evaporated_water", "lifted_water"))
        tol = TOLERANCES["mass_ug"]
        same_amount(water_error, 0., "water balance (µg)", tol, issues)
        same_amount(water_error, ledger["water_error"], "reported water balance (µg)", tol, issues)
        for name in self.names:
            error = ledger["supplied_pigment." + name] - sum(ledger[f"{f}.{name}"] for f in
                    ("surface_pigment", "pore_pigment", "deposited", "lifted_pigment"))
            same_amount(error, 0., name + " balance (µg)", tol, issues)
            same_amount(error, ledger["pigment_error." + name], name + " reported balance (µg)", tol, issues)

        # Independently reconstruct supplied mass from the scripted impulses
        # and the loss of inventory from each finite brush.
        water = 0.
        pigment = dict.fromkeys(self.names, 0.)
        for i, brush in enumerate(self.brushes):
            water += brush["water_ug"] - ledger[f"brush_{i}.water"]
            if ledger[f"brush_{i}.water"] > brush["water_ug"] + tol:
                issues.append(f"brush {i} exceeds its initial water")
            for p in pigment:
                load = brush.get("pigment_ug", {}).get(p, 0.)
                if ledger[f"brush_{i}.{p}"] > load + tol:
                    issues.append(f"brush {i} exceeds its initial {p}")
                pigment[p] += load - ledger[f"brush_{i}.{p}"]
        for action in self.scene["actions"]:
            if action["kind"] == "stroke" or action["time_s"] > time:
                continue
            if action["kind"] == "drop":
                water += action["water_ug"]
                for p, amount in action.get("pigment_ug", {}).items():
                    pigment[p] += amount
            elif action["kind"] == "prewet":
                x0, y0, x1, y1 = action.get("rect_mm", (0., 0., *self.scene["size_mm"]))
                water += (x1-x0) * (y1-y0) * action["water_ug_mm2"]
            else:
                require(action["kind"] == "lift", "unknown action: " + action["kind"])
        same_amount(ledger["supplied_water"], water, "scripted water supply (µg)", tol, issues)
        for p in pigment:
            same_amount(ledger["supplied_pigment." + p], pigment[p], p + " scripted supply (µg)", tol, issues)

    def frame(self, index):
        row = self.rows[index]
        time = self.times[index]
        name = f"frame-{index:03d}"
        require(row["frame"] == name and float(numbers(row["time_s"], "time_s", ())) == time,
                "manifest frame name/time differs from scheduled checkpoint")
        sealed = row["sealed_optical_layers"]
        require(type(sealed) is int and sealed >= 0, "invalid sealed_optical_layers")
        issues = []
        ledger = self.ledger(row, issues)
        if self.csv_rows is not None:
            compact = self.csv_rows[index]
            require(None not in compact and float(compact["time_s"]) == time,
                    "observations.csv row differs from scheduled checkpoint")
            for field in (*WATER, "evaporated_water", "lifted_water"):
                same_amount(float(compact[field + "_ug"]), ledger[field], field + " CSV (µg)", TOLERANCES["csv_rounding_ug"], issues)
            for field in PIGMENTS:
                for paint in self.names:
                    key = f"{paint}_{field}_ug"
                    same_amount(float(compact[key]), ledger[f"{field}.{paint}"], key + " CSV (µg)", TOLERANCES["csv_rounding_ug"], issues)
        fields = {}
        species_shape = (len(self.names), *self.shape)
        area = self.spacing**2
        with np.load(self.directory / (name + ".npz"), allow_pickle=False) as archive:
            expected_keys = {"time_s", "spacing_mm", "paints", "elevation_um", *WATER, *PIGMENTS, *STACKS}
            actual_keys = set(archive.files)
            require(actual_keys == expected_keys,
                    f"field archive keys: missing {sorted(expected_keys-actual_keys)}, unknown {sorted(actual_keys-expected_keys)}")
            require(numbers(archive["time_s"], "field time_s", ()) == time, "field time differs from scene")
            require(numbers(archive["spacing_mm"], "field spacing_mm", ()) == self.spacing,
                    "field spacing differs from scene")
            order = self.species_order(archive["paints"].tolist())
            elevation = numbers(archive["elevation_um"], "elevation_um", self.shape, signed=True)
            if "relief" in self.scene:
                summary = self.manifest["relief"]
                for key, value in (("min_um", elevation.min()), ("max_um", elevation.max()),
                                   ("sampled_sq_um", (elevation-elevation.flat[0]).std())):
                    same_amount(numbers(summary[key], key, (), signed=True), value,
                                key + " relief summary", TOLERANCES["elevation_max_um"], issues)
            else:
                same_amount(elevation, 0., "flat scene elevation", TOLERANCES["elevation_max_um"], issues)
            for field in WATER:
                fields[field] = numbers(archive[field], field, self.shape, issues=issues)
            species = {f: numbers(archive[f], f, species_shape, issues=issues)[order] for f in PIGMENTS}
            if np.any(species["pore_deposit"] > species["deposited"] + TOLERANCES["field_max_ug_mm2"]):
                issues.append("pore_deposit exceeds total deposited mass")
            for f, grid in species.items():
                for p, density in zip(self.names, grid):
                    fields[f"{f}.{p}"] = density
            for key, grid in fields.items():
                same_amount(area * grid.sum(), ledger[key], key + " field integral (µg)", TOLERANCES["mass_ug"], issues)

            in_sheet = species["surface_pigment"] + species["pore_pigment"] + species["deposited"]
            for f in STACKS:
                layers = numbers(archive[f], f, (sealed + 1, *species_shape), issues=issues)[:, order]
                totals = in_sheet
                if f == "visible_optical_layers":
                    visibility = self.scene.get("pore_visibility", {})
                    hidden = np.array([1. - visibility.get(p, 1.) for p in self.names])
                    totals = in_sheet - hidden[:, None, None] * (species["pore_pigment"] + species["pore_deposit"])
                same_amount(layers.sum(axis=0), totals, f + " partition (µg/mm²)", TOLERANCES["field_max_ug_mm2"], issues)
                for i, layer in enumerate(layers):
                    for p, density in zip(self.names, layer):
                        fields[f"{f}[{i}].{p}"] = density
        self.verify_budget(ledger, time, issues)
        with Image.open(self.directory / (name + ".png")) as image:
            require(image.format == "PNG" and image.mode == "RGB" and image.size == self.shape[::-1],
                    "expected an 8-bit RGB PNG with one pixel per simulation cell")
            rgb = np.asarray(image, dtype=float)
        return (fields, ledger, elevation, rgb), issues


def compare_frame(expected, candidate, area, result):
    fields, ledger, elevation, rgb = expected
    other_fields, other_ledger, other_elevation, other_rgb = candidate
    errors = result["errors"]
    if fields.keys() != other_fields.keys():
        errors.append("different optical layer counts")
    result["fields"] = {}
    for key in sorted(fields.keys() & other_fields.keys()):
        delta = np.abs(fields[key] - other_fields[key])
        l1, maximum = float(area * delta.sum()), float(delta.max())
        result["fields"][key] = {"l1_ug": l1, "max_ug_mm2": maximum}
        if l1 > TOLERANCES["field_l1_ug"] or maximum > TOLERANCES["field_max_ug_mm2"]:
            errors.append(key + " field differs")
    masses = {k: abs(v - other_ledger[k]) for k, v in ledger.items()}
    result["mass_abs_error_ug"] = masses
    errors.extend(k + " ledger differs" for k, v in masses.items() if v > TOLERANCES["mass_ug"])
    result["elevation_max_error_um"] = float(np.abs(elevation - other_elevation).max())
    if result["elevation_max_error_um"] > TOLERANCES["elevation_max_um"]:
        errors.append("paper elevation differs")
    difference = rgb - other_rgb
    result["rgb"] = {"rmse_levels": float(np.sqrt(np.square(difference).mean())),
                     "max_levels": float(np.abs(difference).max())}
    if result["rgb"]["max_levels"] > TOLERANCES["rgb_max_levels"]:
        errors.append("display RGB differs")


def compare_runs(expected_dir, candidate_dir):
    """Report field residuals even if a run violates a numeric invariant or changes its step size.

    The strict CPU replay gate additionally requires the same numerical steps and
    budgets. Nonfinite or structurally incompatible checkpoints cannot be scored.
    """
    result = {"passed": False, "errors": [], "checkpoints": [], "tolerances": TOLERANCES.copy()}
    runs = []
    for label, directory in (("expected", expected_dir), ("candidate", candidate_dir)):
        try:
            runs.append(Run(directory))
        except INPUT_ERRORS as exc:
            result["errors"].append(f"{label} manifest: {exc}")
    if result["errors"]:
        return result
    expected, candidate = runs
    result["integration_steps"] = {"expected": expected.steps, "candidate": candidate.steps,
                                   "matched": expected.steps == candidate.steps}
    if expected.spacing != candidate.spacing or expected.shape != candidate.shape:
        result["errors"].append("different physical grids; this CPU replay check supports the same grid only")
        return result
    for key in ("paper", "colourants"):
        if expected.manifest[key] != candidate.manifest[key]:
            result["errors"].append(f"different effective {key}; material parameters must match")
            return result
    if "relief" in expected.scene and "relief" in candidate.scene:
        try:
            scale = [float(numbers(r.manifest["relief"]["dry_contact_scale_um"], "dry_contact_scale_um", ())) for r in runs]
            require(scale[0] == scale[1] and all(r.scene.get("dry_contact_scale_um", v) == v for r, v in zip(runs, scale)),
                    "different effective dry contact scale")
        except INPUT_ERRORS as exc:
            result["errors"].append(f"relief metadata: {exc}")
            return result
    # Integration steps select a numerical approximation of the same input.
    numerical_or_descriptive = {"step_s", "brush_step_s", "title"}
    left = {k: v for k, v in expected.scene.items() if k not in numerical_or_descriptive}
    right = {k: v for k, v in candidate.scene.items() if k not in numerical_or_descriptive}
    if left != right:
        changed = [k for k in sorted(left.keys() | right.keys()) if k not in left or k not in right or left[k] != right[k]]
        result["errors"].append("scene differs: " + ", ".join(changed))
        return result
    if not result["integration_steps"]["matched"]:
        result["errors"].append("different numerical steps; field differences are reported at matching physical times")
    for i, time in enumerate(expected.times):
        point = {"time_s": time, "errors": [], "schema_errors": {}, "invariant_errors": {}}
        frames = []
        for name, run in zip(("expected", "candidate"), runs):
            try:
                frame, issues = run.frame(i)
                frames.append(frame)
                if issues:
                    point["invariant_errors"][name] = issues
                    point["errors"].extend(f"{name} invariant: {issue}" for issue in issues)
            except INPUT_ERRORS as exc:
                point["schema_errors"][name] = str(exc)
                point["errors"].append(f"{name} schema: {exc}")
        if len(frames) == 2:
            compare_frame(*frames, expected.spacing**2, point)
        result["checkpoints"].append(point)
        result["errors"].extend(f"{time:g} s: {message}" for message in point["errors"])
    result["passed"] = not result["errors"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    report = compare_runs(args.expected, args.candidate)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
