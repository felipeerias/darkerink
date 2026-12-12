# SPDX-License-Identifier: MPL-2.0
"""Exercise the browser brush protocol and evaluator on independent CPU trajectories."""
import json

import numpy as np
import pytest

from benchmarks.tests.webgpu_frames import pack
from benchmarks.webgpu.browser import field_stride, read_frames
from benchmarks.webgpu.brushes import BRUSH_CASES, paired_checks
from benchmarks.webgpu.oracle import evaluate, export_run, prepare


def test_motion_input_keeps_future_knots_and_omits_contact_and_doses():
    scene, bundle = prepare("brush-turn-edge", until=2.35)
    assert bundle["actions"] == []
    path, = bundle["strokes"]
    assert set(path) == {"points", "water", "pigment", "transfer", "dwell", "turning", "stops"}
    assert path["points"][-1] == scene["actions"][0]["points"][-1]
    assert path["stops"][-1] == 6.4
    assert len(path["points"]) > len(scene["actions"][0]["points"])
    assert bundle["times"] == [0., .8, 2.3, 2.35]
    assert bundle["brushStep"] == .125
    assert bundle["strokes"] == prepare("brush-turn-edge")[1]["strokes"]


@pytest.mark.parametrize("case", BRUSH_CASES)
def test_painting_frames_and_accounting(case, tmp_path):
    scene, bundle = prepare(case)
    json.dumps(bundle, allow_nan=False)
    export_run(scene, pack(scene), tmp_path)
    result = evaluate(scene, case, tmp_path)
    assert result["controls"]["passed"], result["controls"]
    assert result["quality_status"] == ("passed" if case == "brush-deposit-only" else "unresolved")
    assert all(cp["rgb"]["max_levels"] == 0 for cp in result["strict_cpu"]["checkpoints"])


def test_misplaced_mark_and_wrong_remaining_load_are_detected(tmp_path):
    scene, _ = prepare("brush-deposit-only")
    frames = list(pack(scene))
    fields, rgb, remaining, _ = frames[2]
    frames[2] = np.roll(fields, 1, axis=1), np.roll(rgb, 1, axis=1), remaining, None
    frames[4][2][0, 0] -= .5
    export_run(scene, frames, tmp_path)
    checks = evaluate(scene, "brush-deposit-only", tmp_path)["controls"]["checkpoints"]
    assert abs(checks[2]["water_residual_ug"]) < checks[2]["water_residual_limit_ug"]
    assert checks[2]["errors"] == ["Cumulative brush footprint differs from contact quadrature"]
    assert any("reservoir" in issue for issue in checks[4]["errors"])


def test_no_blot_and_displaced_blot_fail(tmp_path):
    for case in BRUSH_CASES:
        scene, _ = prepare(case)
        export_run(scene, pack(scene), tmp_path/case)
    assert paired_checks(tmp_path)["passed"]
    path = tmp_path/"rewet-mobile"/"lifted-005.npy"
    lifted = np.load(path)
    np.save(path, np.roll(lifted, 1, axis=-1))
    assert not paired_checks(tmp_path)["passed"]
    scene, _ = prepare("rewet-mobile")
    missed = list(pack(prepare("rewet-unblotted")[0]))
    frames = []
    for state, rgb in missed:
        fields = np.zeros((*state.shape[:2], field_stride(1, 4)), dtype=np.float32)
        fields[..., :8] = state
        frames.append((fields, rgb, np.empty((0, 2)), np.zeros_like(lifted)))
    export_run(scene, frames, tmp_path/"missed")
    result = evaluate(scene, "rewet-mobile", tmp_path/"missed")
    assert any("partial blot" in issue for issue in result["controls"]["checkpoints"][5]["errors"])


def test_extended_frame_layout_on_odd_grid(tmp_path):
    ny, nx, n = 3, 5, 2
    fields = np.arange(nx*ny*field_stride(n, 4), dtype="<f4").reshape(ny, nx, -1)
    rgba = np.arange(nx*ny*4, dtype=np.uint8).reshape(ny, nx, 4)
    lifted = np.arange((n+1)*nx*ny, dtype="<f4").reshape(n+1, ny, nx)
    brushes = np.arange(2*(n+1), dtype="<f8").reshape(2, n+1)
    (tmp_path/"frame-0.bin").write_bytes(b"".join(a.tobytes() for a in (fields, rgba, lifted, brushes)))
    actual, = read_frames(tmp_path, nx, ny, 1, n, coats=4, brushes=2, lifting=True)
    for got, expected in zip(actual, (fields, rgba[:, :, :3], brushes, lifted), strict=True):
        np.testing.assert_array_equal(got, expected)
