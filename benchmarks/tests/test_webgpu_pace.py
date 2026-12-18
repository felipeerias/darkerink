# SPDX-License-Identifier: MPL-2.0
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest

from benchmarks.tests.webgpu_frames import pack
from benchmarks.webgpu.pace.__main__ import VARIANTS, preview, summarize
from benchmarks.webgpu.pace.compare import compare
from benchmarks.webgpu.pace.quality import score
from benchmarks.webgpu.pace.scenes import CASES, CHECKS, FRAMES, HZ, scene, workload
from benchmarks.webgpu.pace.targets import reference_frames


@pytest.mark.parametrize("name", CASES)
def test_physical_input_does_not_depend_on_resolution(name):
    low, high = [workload(name, w) for w in (240, 960)]
    assert low["strokes"] == high["strokes"]
    assert high["actions"] == low["actions"] == []
    assert low["times"] == high["times"] == [i/HZ for i in range(1, FRAMES+1)]
    for b in (low, high):
        spec = b["spec"]
        assert spec["nx"]*spec["spacing"] == 48 and spec["ny"]*spec["spacing"] == 32
        assert spec["step"] == b["brushStep"]
        for stroke in b["strokes"]:
            assert stroke["turning"] and stroke["points"][0][-1] == stroke["points"][-1][-1] == 0
            assert all(abs(t*HZ-round(t*HZ)) < 1e-12 for t in stroke["stops"])


def test_water_kanji_contacts_are_separate_and_in_writing_order():
    strokes = workload("mizu", 480)["strokes"]
    for j, (s, tick) in enumerate(zip(strokes, CHECKS, strict=True)):
        start, end = s["points"][0], s["points"][-1]
        assert (CHECKS[j-1] if j else 0) <= HZ*start[0] < HZ*end[0] <= tick
        assert all(p[-1] > 0 for p in s["points"][1:-1])
    hook, fold, slash, sweep = (np.array(s["points"]) for s in strokes)
    assert hook[:, 2].max() > hook[-1, 2] > hook[0, 2] and hook[-1, 1] < hook[0, 1]
    assert fold[:, 1].max() > fold[0, 1] > fold[-1, 1] and fold[0, 2] < fold[-1, 2]
    assert slash[-1, 1] < slash[0, 1] and slash[0, 2] < slash[-1, 2]
    assert sweep[-1, 1] > sweep[0, 1] and sweep[0, 2] < sweep[-1, 2]


def test_static_page_uses_the_same_prescribed_input():
    path = Path(__file__).resolve().parents[2]/"examples/webgpu/crossing.json"
    fixture, generated = json.loads(path.read_text()), workload("crossing", 240)
    # Spline evaluation and integration may differ in their last bits across CPUs.
    for left, right in zip(fixture["strokes"], generated["strokes"], strict=True):
        for key in ("water", "pigment", "points", "transfer"):
            np.testing.assert_allclose(left.pop(key), right.pop(key), rtol=1e-12, atol=1e-12)
    assert fixture == generated


def test_preview_only_has_prescribed_inputs_and_shared_player():
    files = preview([240], VARIANTS["parallel"])
    assert {"screen.js", "viewer.js", "playback.js", "raster.js", "candidates/sweeps/parallel.wgsl"} <= files.keys()
    assert "replay.js" not in files
    assert json.loads(files["inputs.json"])["bundles"]["240"] == {c: workload(c, 240) for c in CASES}


@pytest.mark.parametrize("name", ["wash", "mizu"])
def test_targets_and_independent_failures(name, tmp_path):
    example = scene(name, 48)
    target = reference_frames(name, 48, tmp_path)
    assert reference_frames(name, 48, tmp_path) == target
    # Retain every physical stop, but take only the four audited views.
    frames = [f for i, f in enumerate(pack(example), 1) if i in CHECKS]
    result = score(target, frames, 1., tmp_path)
    assert result["passed"], result
    frames[0][1][0, 0] = 0
    frames[1][2][0, 0] -= .1
    fields = frames[2][0]
    fields[..., 0] = np.roll(fields[..., 0], 1, axis=1)
    frames[3][0][0, 0, 0] = -1.
    bad = score(target, frames, 1., tmp_path)
    assert not bad["passed"]
    errors = [c["errors"] for c in bad["checkpoints"]]
    assert errors[0] == ["RGB"] and errors[1] == ["Reservoir"]
    assert "surface_water" in errors[2] and "Mass balance" not in errors[2]
    assert "Negative" in errors[3][0]


def test_trace_checks_and_budget():
    rows = [dict(tick=i+1, start_ms=20*i, done_ms=20*i+20, advance_js_ms=2., submit_ms=3.) for i in range(FRAMES)]
    result = summarize([dict(frames=rows)])
    assert result["fps"] == 50 and result["over_budget"] == 1 and result["long_gaps"] == 0
    assert result["completion_ms"]["p95"] == 20 and result["advance_js_ms"]["p95"] == 2
    with pytest.raises(ValueError, match="Incomplete"):
        summarize([dict(frames=rows[:-1])])
    rows[10]["done_ms"] = rows[10]["start_ms"]+1
    with pytest.raises(ValueError, match="Invalid"):
        summarize([dict(frames=rows)])


def test_callback_overlap_uses_the_next_submission_within_the_same_replay():
    rows = [dict(tick=i+1, start_ms=16*i, done_ms=16*i+10, advance_js_ms=3., submit_ms=4.) for i in range(5)]
    rows[0]["done_ms"] = 19.9  # Next frame started, submission still in progress.
    rows[1]["done_ms"] = 36.0  # Same timer reading as next submission.
    rows[2]["done_ms"] = 52.1  # Callback after next submission.
    rows[-1]["done_ms"] = 95.0  # Last frame has no successor.
    result = summarize([dict(frames=rows)]*2, paced=True, count=5)
    assert result["callbacks_after_next_submit"] == 2


def test_compare_rejects_mismatch_and_failed_quality():
    a = dict(case="ink", width=480, height=320, mode="serial", hz=60, input_sha256="input",
             cpu_target="cpu", scorer_sha256="score", adapter={}, platform="host", chromium="test", windowed=True, ozone=None,
             viewport=[1000, 800, 1], metrics=dict(fps=25, runs_fps=[25], completion_ms=dict(p95=40), long_gaps=1),
             controls=dict(passed=True, checkpoints=[dict(tick=t, passed=True) for t in CHECKS]))
    b = deepcopy(a)
    b["metrics"]["completion_ms"]["p95"] = 10
    assert list(compare([a], [b]))[0]["change_percent"] == -75.
    for key in ("cpu_target", "viewport", "adapter", "mode", "input_sha256"):
        with pytest.raises(ValueError, match=key):
            list(compare([a], [{**b, key: "different"}]))
    b["controls"]["checkpoints"][1]["passed"] = False
    with pytest.raises(ValueError, match="failed"):
        list(compare([a], [b]))
