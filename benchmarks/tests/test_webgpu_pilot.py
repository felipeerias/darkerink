# SPDX-License-Identifier: MPL-2.0
"""CPU and synthetic controls for the browser pilot's input and evaluation path."""
import json

import numpy as np
import pytest

from benchmarks.webgpu.browser import CheckpointAudit
from benchmarks.webgpu.oracle import evaluate, export_run, prepare
from reference.painting import Painting


def packed_cpu(scene):
    """CPU snapshots at the candidate boundary, rounded to the promised storage type."""
    p = Painting(scene)
    for t in p.observations:
        p.advance_to(t)
        sheet = p.sheet
        packed = np.zeros((*sheet.shape, 8), dtype=np.float32)
        packed[..., 0] = sheet.surface_water
        packed[..., 1] = sheet.pore_water
        for j, field in enumerate((sheet.surface_pigment, sheet.pore_pigment, sheet.deposited, sheet.pore_deposit), 2):
            packed[..., j] = field[0]
        # Only the sheet integral of evaporation is observable in the v1 manifest.
        packed[..., 6] = sheet.evaporated_water_ug / (np.prod(sheet.shape)*p.spacing**2)
        if p.glazes:
            assert len(p.glazes) == 1
            packed[..., 7] = p.glazes[0][0]
        yield packed, p.image()


def test_scaled_shifted_drop_is_complete_and_uses_reference_footprint():
    scene, bundle = prepare("finite-drop", scale=2, shifted=True, until=1.01)
    assert bundle["times"] == [0., 1., 1.01]
    assert (bundle["spec"]["nx"], bundle["spec"]["ny"]) == (80, 60)
    json.dumps(bundle, allow_nan=False)
    action, = bundle["actions"]
    p = Painting(scene).advance_to(1.)
    for key, expected in (("water", p.sheet.surface_water), ("pigment", p.sheet.surface_pigment[0])):
        grid = np.zeros(p.sheet.shape)
        grid.flat[action["indices"]] = action[key]
        np.testing.assert_array_equal(grid, expected)
    assert p.sheet.supplied_water_ug == pytest.approx(135*.81)
    assert scene["actions"][0]["center_mm"] != [5.35, 7.15]


def test_export_preserves_sealed_coat_and_reports_f32_residuals(tmp_path):
    scene, _ = prepare("finite-drop")
    export_run(scene, packed_cpu(scene), tmp_path)
    result = evaluate(scene, "finite-drop", tmp_path)
    assert result["reference"]["kind"] == "frozen CPU checkpoints"
    assert result["controls"]["passed"]
    point = result["strict_cpu"]["checkpoints"][-1]
    assert len(result["strict_cpu"]["checkpoints"]) == 6
    assert "optical_layers[1].ultramarine" in point["fields"]
    assert point["rgb"]["max_levels"] == 0.
    assert point["fields"]["deposited.ultramarine"]["max_ug_mm2"] < 1.e-7


def test_displaced_source_fails_even_with_the_exact_same_sheet_totals(tmp_path):
    scene, _ = prepare("finite-drop", until=1.)
    frames = [(np.roll(state, 1, axis=1), rgb) for state, rgb in packed_cpu(scene)]
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, "finite-drop", tmp_path)
    assert not result["controls"]["passed"]
    last = result["controls"]["checkpoints"][-1]
    assert any("prescribed dose footprint" in err for err in last["errors"])
    assert abs(last["relative_water_residual"]) < 1e-6
    assert result["strict_cpu"]["checkpoints"][-1]["fields"]["surface_water"]["l1_ug"] > 10.


def test_uniform_flood_prefix_has_analytic_per_cell_control(tmp_path):
    scene, bundle = prepare("flooded-prefix")
    assert bundle["actions"] == [{"time": 0, "uniformWater": 18}]
    export_run(scene, packed_cpu(scene), tmp_path)
    result = evaluate(scene, "flooded-prefix", tmp_path)
    assert result["reference"]["kind"] == "frozen CPU checkpoints"
    assert result["controls"]["passed"]
    assert result["controls"]["checkpoints"][-1]["column_max_error_ug_mm2"] < 2.e-6


def test_generated_oracle_for_off_clock_prefix_and_missing_frame(tmp_path):
    scene, _ = prepare("finite-drop", shifted=True, until=1.25)
    frames = list(packed_cpu(scene))
    export_run(scene, frames, tmp_path)
    assert evaluate(scene, "finite-drop", tmp_path)["reference"]["kind"] == "same-grid CPU replay"
    with pytest.raises(ValueError):
        export_run(scene, frames[:-1], tmp_path/"incomplete")
    assert not (tmp_path/"incomplete"/"run.json").exists()


@pytest.mark.parametrize("slot,bad", [(0, float("nan")), (1, -1.), (5, 1.), (7, 1.)])
def test_invalid_packed_inventory_is_rejected(tmp_path, slot, bad):
    scene, _ = prepare("dry-idle", until=0.)
    state, rgb = next(packed_cpu(scene))
    state[0, 0, slot] = bad
    with pytest.raises(ValueError, match="inventory|deposit subset"):
        export_run(scene, [(state, rgb)], tmp_path)


def test_mass_screen_uses_the_actual_fields_even_when_reported_residual_is_zero(tmp_path):
    scene, _ = prepare("finite-drop", until=2.5)
    export_run(scene, packed_cpu(scene), tmp_path)
    path = tmp_path/"frame-002.npz"
    with np.load(path) as archive:
        fields = dict(archive)
    fields["surface_water"] *= .5
    np.savez_compressed(path, **fields)
    manifest = json.loads((tmp_path/"run.json").read_text())
    manifest["observations"][-1]["water_error_ug"] = 0.
    (tmp_path/"run.json").write_text(json.dumps(manifest))
    result = evaluate(scene, "finite-drop", tmp_path)
    assert not result["controls"]["passed"]
    last = result["controls"]["checkpoints"][-1]
    assert last["water_residual_ug"] > 50.
    assert any("Water conservation" in s for s in last["errors"])


def test_time_refinement_is_a_separate_same_grid_diagnostic(tmp_path):
    scene, _ = prepare("finite-drop", until=2.5)
    export_run(scene, packed_cpu(scene), tmp_path)
    result = evaluate(scene, "finite-drop", tmp_path, refine_time=2)
    nominal = result["strict_cpu"]["checkpoints"][-1]
    diag = result["time_refined_cpu"]
    refined = diag["checkpoints"][-1]
    assert result["controls"]["passed"]
    assert diag["step_s"] == scene["step_s"]/2 and diag["brush_step_s"] == scene["brush_step_s"]/2
    assert refined["time_s"] == nominal["time_s"] == 2.5
    assert nominal["fields"]["surface_water"]["l1_ug"] < 1.e-5
    assert refined["fields"]["surface_water"]["l1_ug"] == pytest.approx(9.30441, abs=1.e-5)
    assert refined["rgb"]["rmse_levels"] == pytest.approx(4.90694, abs=1.e-5)


def test_frozen_drop_fails_evolution_even_with_an_exact_ledger(tmp_path):
    scene, _ = prepare("finite-drop", until=2.5)
    frames = list(packed_cpu(scene))
    frames[-1] = frames[-2]
    export_run(scene, frames, tmp_path)
    control = evaluate(scene, "finite-drop", tmp_path)["controls"]["checkpoints"][-1]
    assert abs(control["relative_water_residual"]) < 1e-6
    assert control["water_outside_initial_footprint_ug"] == control["pore_uptake_ug"] == 0.
    assert any("spread beyond" in s for s in control["errors"])
    assert any("pore uptake" in s for s in control["errors"])


def test_pigmented_sheet_detects_inconsistent_render_independently_of_transport(tmp_path):
    scene, _ = prepare("finite-drop", until=2.5)
    frames = list(packed_cpu(scene))
    state, _ = frames[-1]
    frames[-1] = state, frames[0][1]
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, "finite-drop", tmp_path)
    assert not result["controls"]["passed"]
    last = result["controls"]["checkpoints"][-1]
    assert last["optical_max_error_levels"] > 1
    assert last["errors"] == ["Rendered RGB disagrees with the exported pigment reservoirs"]


def test_uniform_flood_rejects_negligible_uptake_at_constant_total_water(tmp_path):
    scene, _ = prepare("flooded-prefix")
    frames = list(packed_cpu(scene))
    state, _ = frames[-1]
    total = state[..., 0] + state[..., 1]
    state[..., 1] = 1.e-6
    state[..., 0] = total - state[..., 1]
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, "flooded-prefix", tmp_path)
    assert result["quality_status"] == "failed"
    last = result["controls"]["checkpoints"][-1]
    assert last["column_max_error_ug_mm2"] <= last["column_tolerance_ug_mm2"]
    assert 1. < last["pore_density_bounds_ug_mm2"][0] < last["pore_density_bounds_ug_mm2"][1]
    assert last["errors"] == ["Uniform pore uptake outside kinetic bounds"]


def test_uninterrupted_prefix_and_final_audits_are_required():
    audit = CheckpointAudit(6, repeat=2)
    for i in range(6):
        audit.record("frame", i, bytes([i]))
    for _ in range(3):  # one untimed warm-up and two final observations
        audit.record("audit", 5, bytes([5]))
    with pytest.raises(ValueError, match="Missing or extra"):
        audit.verify()
    with pytest.raises(ValueError, match="differs"):
        audit.record("audit", audit.prefix, b"changed")
    audit.record("audit", audit.prefix, bytes([audit.prefix]))
    audit.verify()


@pytest.mark.parametrize("case,shifted", [("finite-drop", False), ("finite-drop", True), ("reserve-drop", False)])
def test_drop_quality_rejects_translation_after_a_correct_dose(tmp_path, case, shifted):
    scene, _ = prepare(case, shifted=shifted)
    frames = list(packed_cpu({**scene, "step_s": scene["step_s"]/8}))
    export_run(scene, frames, tmp_path)
    assert evaluate(scene, case, tmp_path)["quality_status"] == "passed"
    # Translate just the first wet checkpoint, including its consistent RGB.
    # The dose footprint, ledger and final dry image all remain correct.
    frames[2] = tuple(np.roll(field, 1, axis=1) for field in frames[2])
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, case, tmp_path)
    assert result["controls"]["passed"]
    assert result["quality_status"] == "failed"
    first = result["quality"]["checkpoints"][0]
    assert first["metrics"]["surface_water_l1_ug"]["status"] == "failed"


def test_drop_quality_requires_both_refinements_and_a_matching_scene(tmp_path):
    from benchmarks.webgpu.drop_quality import assess, verdict
    scene, _ = prepare("finite-drop", until=2.5)
    assert assess(scene, tmp_path) is None
    assert verdict(["passed", "unresolved"]) == "unresolved"
    assert verdict(["failed", "unresolved"]) == "failed"


@pytest.mark.parametrize("parameter,value,metric", [
    ("surface_diffusivity_mm2_s", 1.21, "surface_water_l1_ug"),
    ("crossgrain_ratio", 1., "pore_water_axis_variance_contrast_absdiff"),
])
def test_drop_quality_rejects_conservative_wrong_physics(tmp_path, parameter, value, metric):
    scene, _ = prepare("finite-drop")
    changed = {**scene, "step_s": scene["step_s"]/8, "paper": {**scene["paper"], parameter: value}}
    export_run(scene, packed_cpu(changed), tmp_path)
    result = evaluate(scene, "finite-drop", tmp_path)
    assert result["controls"]["passed"]
    assert result["quality_status"] == "failed"
    wet = next(row for row in result["quality"]["checkpoints"] if row["time_s"] == 8.)
    assert wet["metrics"][metric]["status"] == "failed"
