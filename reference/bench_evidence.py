# SPDX-License-Identifier: MPL-2.0
"""Report physical comparisons, using published observations and identified CPU runs."""
import argparse
import csv
from importlib import import_module
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from studies.reference.spectra.replay import lab

from . import brush_turn_benchmark as turn
from . import ink_strip, paint_optics, paint_optics_calibrate, saturated_dye, wash_research
from .paint_washes import peak_width


HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent / "studies" / "reference"
WASH = STUDIES / "wash-refinement"


def one(rows, **keys):
    matching = [r for r in rows if all(r[k] == v for k, v in keys.items())]
    if len(matching) != 1:
        raise ValueError(f"Expected one evidence row for {keys}, found {len(matching)}")
    return matching[0]


def metric(name, unit, observed, predicted, *, lower_bound=False, **conditions):
    row = dict(observable=name, unit=unit, **conditions, observed=observed, predicted=predicted)
    if lower_bound:
        row["observation_kind"] = "lower_bound"
        row["minimum_shortfall"] = max(0., observed - predicted)
    else:
        row["signed_error"] = predicted - observed
    return row


def strip_evidence():
    with (STUDIES / "ink-dilution" / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    readings = []
    for condition in ("stock", "diluted"):
        group = [one(rows, trial="stock_mobility", spacing_mm="0.25", step_scale="1.0",
                     condition=condition, seed=str(seed)) for seed in ink_strip.SEEDS]
        obs = ink_strip.CONDITIONS[condition]
        dark = obs["max_rise_at_a_mm"]
        fringe = obs["max_rise_b_minus_a_mm"]
        for name, observed, sd in [("dark", dark["mean"], dark["sd"]),
                                   ("pale", dark["mean"] + fringe["mean"], None)]:
            predicted = np.mean([float(r[name + "_mm"]) for r in group])
            readings.append(metric(name + "_rise", "mm", observed, predicted, preparation=condition,
                                   observed_specimen_sd=sd,
                                   role="calibration_target" if (condition, name) == ("stock", "dark")
                                   else "excluded_from_fit"))
    return dict(id="japanese-ink-strip", mode="archived_cpu_predictions", readings=readings,
                matched_apex=strip_shape_evidence(),
                source="https://doi.org/10.2115/fiber.66.199", study="studies/reference/ink-dilution/README.md",
                replay="python3 -m reference.ink_dilution",
                split="Stock dark rise calibrated mobility on seed 0. Prediction averages seeds 0–4.",
                limits="Five physical strips per concentration. Pale-height SD requires unpublished covariance. "
                       "Dry thresholds observe neither solvent history nor retained carbon separately.")


def strip_shape_evidence():
    folder = STUDIES / "ink-dilution"
    observed = json.loads((folder / "front-observations.json").read_text())
    archive = json.loads((folder / "front-bounds.json").read_text())
    readings = []
    for trial, condition in [("stock_mobility", "stock"), ("stock_mobility", "diluted"),
                             ("fit_dilute_pale", "diluted")]:
        for contrast in (.25, .5, .75):
            obs = one(observed, condition=condition, contrast_fraction=contrast)
            apex = obs["max_rows"] * obs["pitch_mm"]
            upper = []
            for seed in ink_strip.SEEDS:
                r = one(archive, trial=trial, condition=condition, seed=seed, spacing_mm=.25, step_scale=1.,
                        contrast_fraction=contrast, vertical_scale="width")
                if not np.allclose([r["apex_mm"], r["plate_span_mm"]], [apex, obs["span_mm"]], atol=1.e-12, rtol=0):
                    raise ValueError("Matched-apex archive disagrees with the measured specimen geometry")
                if r["model_span_bounds_mm"] is not None:
                    low, high = r["model_span_bounds_mm"]
                    if not 0 <= low <= high:
                        raise ValueError("Invalid matched-apex span interval")
                    upper.append(high)
            readings.append(dict(trial=trial, preparation=condition, print_contrast_fraction=contrast,
                                 matched_apex_mm=apex, observed_span_mm=obs["span_mm"],
                                 simulated_seeds=len(ink_strip.SEEDS), seeds_reaching_apex=len(upper),
                                 maximum_model_upper_bound_mm=max(upper) if upper else None))
    return dict(readings=readings, study="studies/reference/ink-dilution/front-shape-and-transfer.md",
                replay="python3 -m studies.reference.ink-dilution.front_shape",
                observable="90th minus 10th percentile of connected column-front heights",
                limits="One printed specimen per preparation. Each seed may use any scalar monotone visibility "
                       "threshold matching the apex within one plate pixel. The reported maximum takes the "
                       "largest upper bound across matching seeds. A null maximum means none can reach that apex.")


def spread_evidence():
    panels = json.loads((WASH / "stains.json").read_text())["panels"]
    archived = json.loads((WASH / "wet.json").read_text())
    storage = json.loads((WASH / "storage.json").read_text())
    cutoffs = archived["cutoffs_ug_mm2"]
    if cutoffs.count(.025) != 1 or storage["cutoffs_ug_mm2"] != cutoffs:
        raise ValueError("Missing or duplicated wash pigment cutoff")
    readings = []
    transfer = []
    for stage, geometry, share in [("I", "grid", 1.), ("II", "islands", .5), ("III", "internal", 0.)]:
        model = one(archived["runs"], geometry=geometry, surface_share=share, advancing=True,
                    spacing_mm=.625, dt_s=2.5)
        if len(model["diameter_mm"]) != len(cutoffs):
            raise ValueError(f"Missing diameter at a pigment cutoff for stage {stage}")
        diameter = model["diameter_mm"][cutoffs.index(.025)]
        # Internally wet stage III has no open prewet paths to distinguish.
        stored = one(storage["transfer_and_refinement"], stage=stage, storage_um=storage["selected_depth_um"],
                     keep_wet_paths=stage != "III", spacing_mm=.625, step_s=2.5)
        if len(stored["diameter_mm"]) != len(cutoffs):
            raise ValueError(f"Missing storage diameter at a pigment cutoff for stage {stage}")
        for when in ("early", "late"):
            panel = one(panels, stage=stage, deposition_stage=when)
            obs = one(panel["thresholds"], chroma_above_background=8)
            readings.append(metric("equivalent_diameter", "mm", obs["equivalent_diameter_mm"], diameter,
                                   lower_bound=bool(obs["touched_edges"]), stage=stage, deposition=when))
            calibrated = stage == "III" and when == "early"
            if calibrated and storage["early_internal_target_mm"] != obs["equivalent_diameter_mm"]:
                raise ValueError("Archived storage fit used a different internal-wash target")
            transfer.append(metric("equivalent_diameter", "mm", obs["equivalent_diameter_mm"],
                                   stored["diameter_mm"][cutoffs.index(.025)],
                                   lower_bound=bool(obs["touched_edges"]), stage=stage, deposition=when,
                                   role="calibration_target" if calibrated else "excluded_from_fit"))
    return dict(id="fabriano-prewetted-spread", mode="archived_cpu_predictions", readings=readings,
                open_path_storage=dict(readings=transfer, fitted_storage_um=storage["selected_depth_um"],
                                       replay="python3 -m reference.wash_storage --out /tmp/darkerink-storage.json",
                                       study="studies/reference/wash-refinement/surface-storage-and-rim-geometry.md",
                                       split="Fit storage to early III at 0.9375 mm and 5 s; use the same depth "
                                             "at 0.625 mm and 2.5 s in all three stages. "
                                             "Open prewet paths are a separate mechanism control."),
                source="https://arxiv.org/pdf/1909.09098v1", study="studies/reference/wash-refinement/README.md",
                replay="python3 -m reference.wash_research wet --jobs 1 --output /tmp/darkerink-wet.json",
                split="Fig. 6a photographs excluded from the freely advancing film setup. "
                      "Stage II is the intermediate preparation.",
                limits="Early and late are times of drop placement during prewet-paper drying. "
                       "One predicted initial inventory per stage. Cropped photographs give lower bounds.")


def rim_evidence():
    archived = json.loads((WASH / "rim.json").read_text())
    best = min(archived["training_sweep"], key=lambda r: r["train_rmse"])
    model = one(archived["refinement"], width_mm=best["width_mm"], rate_per_s=best["rate_per_s"],
                spacing_mm=.025, dt_s=1.25, evaporation="edge")
    radius, measured, _ = wash_research.profile_observations()
    predicted = np.array(model["prediction"])
    if len(radius) != 18 or not np.all(np.diff(radius) > 0) or predicted.shape != measured.shape:
        raise ValueError("Fabriano profile stations differ from the archived fit")
    reserved = np.sqrt(np.mean((predicted[1::2] - measured[1::2])**2))
    if not np.isclose(reserved, model["reserved_rmse"], rtol=1.e-10, atol=1.e-12):
        raise ValueError("Archived rim predictions and measured evaluation radii disagree")
    readings = [metric("peak_radius", "fraction_of_stain_radius", radius[np.argmax(measured)], model["peak_at_r"]),
                metric("half_excess_width", "fraction_of_stain_radius", peak_width(radius, measured),
                       model["half_excess_width_r"])]
    plates = json.loads((WASH / "rim-geometry.json").read_text())["panels"]
    control = []
    for column in range(1, 8):
        panel = one(plates, column=column)
        sample = one(panel["measurements"], threshold=8)
        control.append(dict(column=column, observed_circular=sample["measured_circular"],
                            observed_edge_aligned=sample["measured_edge_aligned"],
                            thin_boundary_circular=sample["thin_circular"],
                            thin_boundary_edge_aligned=sample["thin_edge_aligned"]))
    return dict(id="fabriano-dry-rim", mode="archived_cpu_predictions", readings=readings,
                outline_control=dict(mode="archived_image_geometry_control", panels=control, contrast_threshold=8,
                                     unit="fraction_of_maximum_radius_circular_or_local_radius_edge_aligned",
                                     study="studies/reference/wash-refinement/surface-storage-and-rim-geometry.md",
                                     interpretation="One-pixel signal along each photographed contour, smoothed as "
                                         "for the measured profile. No simulated pigment. The seven panels have no "
                                         "unambiguous concentration mapping. Null widths lack a half-peak crossing."),
                reserved_intensity_rmse=reserved, intensity_unit="normalized_radial_intensity",
                source="https://arxiv.org/pdf/1909.09098v1", study="studies/reference/wash-refinement/README.md",
                replay="python3 -m reference.wash_research rim --jobs 1 --output /tmp/darkerink-rim.json",
                split="Even-indexed radial samples selected gain and trapping parameters. "
                      "The complementary nine radii supply the intensity check.",
                limits="Peak and width describe the entire same profile and overlap the fit. "
                       "The finite-band law is an isolated candidate with a mesh-sensitive peak.")


def brush_evidence():
    rows = turn.read_rows("centreline.csv")
    x, y = turn.observations()
    if [int(r["station"]) for r in rows if r["role"] == "score"] != list(range(2, 8)) or not np.all(np.diff(x) > 0):
        raise ValueError("Unexpected scored brush centreline stations")
    radii = turn.read_rows("radii.csv")
    if len(radii) != 2 or any(float(r["tcp_z_mm"]) != 10. for r in radii):
        raise ValueError("Expected the two independent 10 mm brush lag measurements")
    radius = np.mean([float(r["radius_mm"]) for r in radii])
    predicted = turn.at_stations(turn.centre_trajectory(True, .0625, radius), x)
    readings = [metric("distance_below_outgoing_arm", "mm", obs, pred, station_right_mm=at)
                for at, obs, pred in zip(x, y, predicted, strict=True)]
    return dict(id="karimov-brush-turn", mode="recomputed_cpu_predictions", readings=readings,
                rms_mm=turn.errors(predicted, y)[1], source="https://doi.org/10.3390/robotics13060094",
                study="studies/reference/brush-turns/README.md", replay="python3 -m reference.brush_turn_benchmark",
                split="Fig. 10 measures lag independently. Three Fig. 12 points register axes; six other "
                      "stations score the centroid model at 10 mm penetration.",
                limits="One measured canvas turn with a taut brush. Traced positions are correlated.")


def dye_evidence():
    data = saturated_dye.read_observations()
    if set(data) != {600, 1200, 1800, 2400, 3000, 3600}:
        raise ValueError("Expected six reported red-dye profile times")
    for time, levels in data.items():
        expected = {.2, .5} if time < 1800 else ({.5, .8} if time == 3600 else {.2, .5, .8})
        if set(levels) != expected:
            raise ValueError(f"Unexpected legible dye crossings at {time} seconds")
    velocity = saturated_dye.fit_velocity(data, saturated_dye.D_MM2_S)
    run = saturated_dye.comparison(data, velocity)
    readings = []
    for p in run["profiles"]:
        if p["time_s"] in saturated_dye.FIT_TIMES_S:
            continue
        readings.append(metric("midpoint_position", "mm", p["observed_crossings_mm"][.5],
                               p["predicted_crossings_mm"][.5], time_s=p["time_s"]))
        if p["observed_width_mm"] is not None:
            readings.append(metric("width_between_80_and_20_percent", "mm", p["observed_width_mm"],
                                   p["predicted_width_mm"], time_s=p["time_s"]))
    return dict(id="rath-saturated-dye", mode="recomputed_analytical_predictions", readings=readings,
                midpoint_rmse_mm=run["late"]["midpoint_rmse_mm"], fitted_drift_mm_s=velocity,
                source="https://doi.org/10.26434/chemrxiv.12696545.v1", study="reference/saturated-dye.md",
                replay="python3 -m reference.saturated_dye",
                split="First three midpoints fit the drift. Later times are reserved from that fit; the "
                      "published diffusivity uses the experiment.",
                limits="Optical dye crossings on presaturated nitrocellulose. The 20% crossing at 3600 s "
                       "is unreadable, so that width is omitted.")


def ink_lightness_evidence():
    rows = json.loads((STUDIES / "appearance" / "observations.json").read_text())["wada_aoki_named_lightness"]
    readings = []
    for fraction in (.25, .7, 1.):
        obs = one(rows, ink="五百", paper="polyester", stock_fraction=fraction)
        backing = ((obs["paper_L_star"] + 16) / 116)**3
        spectrum = paint_optics.dry_spectrum({"carbon": fraction}, substrate=backing)
        lightness = lab(spectrum[None, :], paint_optics._colour_weights())[0, 0]
        readings.append(metric("dry_lightness", "CIELAB_L_star", obs["L_star"], lightness, stock_fraction=fraction,
                               role="excluded_from_fit" if fraction == .7 else "calibration_target"))
    return dict(id="wada-aoki-ink-lightness", mode="recomputed_cpu_predictions", readings=readings,
                source="https://www.jstage.jst.go.jp/article/jasis/19/0/19_1/_pdf/-char/ja",
                study="reference/paint-optics.md", split="25% and 100% fit. 70% reserved.",
                limits="Ink designated 五百 on polyester. The unit loading is relative to the wet recipe.")


def mixture_evidence(spectral_inputs):
    if spectral_inputs is None:
        # Only the aggregate table from the original run is distributed. Check
        # its column order before interpreting the rounded model errors.
        table = [list(map(str.strip, line.strip("|").split("|")))
                 for line in (HERE / "paint-optics.md").read_text().splitlines() if line.startswith("|")]
        columns = ["Recipe set", "Swatches", "Spectral RMSE", "Mean signed L* error", "Mean ΔE76",
                   "90th percentile ΔE76"]
        if table.count(columns) != 1:
            raise ValueError("Archived optical score table has unexpected columns")
        data = [dict(zip(columns, row, strict=True)) for row in table if row[0] == "All reserved mixtures"]
        row = one(data, **{"Recipe set": "All reserved mixtures"})
        count = int(row["Swatches"])
        metrics = {"reflectance_rmse": float(row["Spectral RMSE"]), "mean_delta_e76": float(row["Mean ΔE76"]),
                   "p90_delta_e76": float(row["90th percentile ΔE76"])}
        mode = "archived_rounded_scores"
    else:
        result = paint_optics_calibrate.replay(*spectral_inputs)["scores"]["reserved_mixtures"]
        metrics = {k: result[k] for k in ("reflectance_rmse", "mean_delta_e76", "p90_delta_e76")}
        count = result["rows"]
        mode = "recomputed_from_local_raw_spectra"
    if count != 348:
        raise ValueError("Watercolour score requires the complete 348-mixture evaluation split")
    return dict(id="dry-watercolour-mixtures", mode=mode, swatches=count, scores=metrics,
                units=dict(reflectance_rmse="reflectance_fraction", mean_delta_e76="CIELAB_delta_E76",
                           p90_delta_e76="CIELAB_delta_E76"),
                source="https://www.azadehasadi.net/paintdatasets.html", study="reference/paint-optics.md",
                replay="python3 -m reference.paint_optics_calibrate SWATCHES_ZIP OBSERVER_CSV D65_CSV",
                split="49 single-paint swatches calibrated the palette. All 348 two-to-four-paint mixtures "
                      "were excluded from the fit.",
                limits="Original swatch measurements stay external. Scores concern dry relative recipes on "
                       "one paper. The conversion between recipe fraction and deposited mass is assumed.")


def glaze_control():
    folder = STUDIES / "optics-deformation"
    chart = json.loads((folder / "observations.json").read_text())["glazes"]
    paints = [r["paint"] for r in chart["same_paint_single_passes"]]
    pairs = [frozenset((r["first"], r["second"])) for r in chart["reversed_pairs"]]
    if len(set(paints)) != 6 or len(paints) != 6 or len(pairs) != 15 or (
            set(pairs) != {frozenset(pair) for pair in combinations(paints, 2)}):
        raise ValueError("Glaze control requires both passes of six paints and all 15 distinct pairs")
    estimator = import_module("studies.reference.optics-deformation.glaze_null")
    result = estimator.evaluate(chart, chart["bare_paper"]["median_rgb"])
    return dict(id="photographed-glaze-pass-strength", mode="recomputed_observational_control",
                source="https://myartaspirations.com/the-best-way-to-make-a-watercolor-glazing-chart/",
                study="studies/reference/optics-deformation/README.md",
                replay="python3 studies/reference/optics-deformation/glaze_null.py",
                unit="8_bit_RGB_levels", reversed_pairs=result["pairs"],
                observed_median_pair_rms=result["observed_median_pair_rms"],
                zero_difference_rmse=result["zero_difference_rmse"],
                pass_strength_difference_rmse=result["predicted_difference_rmse"],
                pairs_closer_than_zero=result["pairs_closer_than_zero"],
                split="Single-coat patches and the measured blank set the pass strengths. "
                      "The crossings supply comparison only.",
                limits="One chart with differing applications and shared paint species. The commutative "
                       "absorption control tests a photographic confound. It does not run the painting solver "
                       "or measure intrinsic order-dependent scattering.")


def evidence_report(spectral_inputs=None):
    return {"version": 1, "cases": [strip_evidence(), spread_evidence(), rim_evidence(), brush_evidence(), dye_evidence(),
                                    ink_lightness_evidence(), mixture_evidence(spectral_inputs), glaze_control()]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watercolour-inputs", nargs=3, type=Path, metavar=("SWATCHES_ZIP", "OBSERVER_CSV", "D65_CSV"),
                        help="recompute the mixture scores from local checksum-pinned originals")
    print(json.dumps(evidence_report(parser.parse_args().watercolour_inputs), indent=2, ensure_ascii=False,
                     allow_nan=False))
