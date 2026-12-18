# SPDX-License-Identifier: MPL-2.0
"""Fixed sheet geometry, wetting layers and independent browser controls."""
import hashlib
import json

import numpy as np
from PIL import Image
import pytest

from benchmarks.tests.webgpu_frames import pack
from benchmarks.webgpu.oracle import PAPER_CASES, evaluate, export_run, prepare
from benchmarks.webgpu.pace.__main__ import VARIANTS, preview
from benchmarks.webgpu.pace.paper import heights, lighting
from benchmarks.webgpu.pace.quality import score
from benchmarks.webgpu.pace.scenes import CHECKS, scene, workload
from benchmarks.webgpu.pace.targets import reference_frames
from reference.painting import Painting


def test_one_physical_sheet_and_raking_light():
    z = heights(960)
    assert abs(z.mean()) < 1e-12 and z.std() == pytest.approx(.5)
    np.testing.assert_allclose(heights(480), z.reshape(320, 2, 480, 2).mean((1, 3)), atol=1.e-12)
    y, x = np.indices((7, 11))
    # Independent slopes include one-sided edge and corner differences.
    expected = (1.-3.*.01+1.4*.02)/np.sqrt(1.+.01**2+.02**2)
    np.testing.assert_allclose(lighting(x-2.*y, .1), expected)


def test_preview_matches_benchmark_paper_inputs():
    assets = preview([96], VARIANTS["parallel"])
    data = json.loads(assets["inputs.json"])
    assert data["stock"] == "coldpress" and data["prewet"] is None
    base = data["bundles"]["96"]["crossing"]
    surface = data["surfaces"]["96"]
    for layer in ("surface", "pore"):
        full = workload("crossing", 96, "coldpress", layer)
        assert full == {**base, "spec": {**base["spec"], "surface": surface}, "actions": [data["wetting"][layer]]}
    payload = assets[surface["url"]]
    assert hashlib.sha256(payload).hexdigest() == surface["sha256"]
    z, m = np.frombuffer(payload, dtype="<f4").reshape(64, 96, 2).transpose(2, 0, 1)
    flat, cold = (Painting(scene("crossing", 96, stock)) for stock in ("flat", "coldpress"))
    np.testing.assert_array_equal(z, cold.sheet.elevation_um.astype("f4"))
    left, right = m[:, :-1], m[:, 1:]
    np.testing.assert_allclose(2*left*right/(left+right), cold.sheet._paper_faces[0], rtol=3.e-7)
    for p in (flat, cold):
        p.advance_to(.5)
    assert flat.sheet.supplied_water_ug == cold.sheet.supplied_water_ug
    for name in ("surface_water", "pore_water", "surface_pigment"):
        assert not np.allclose(getattr(flat.sheet, name), getattr(cold.sheet, name))


def test_correct_image_cannot_hide_flat_flow(tmp_path):
    target = reference_frames("wash", 48, tmp_path, "coldpress", "surface")
    flat = scene("wash", 48, "flat", "surface")
    frames = []
    for tick, frame in enumerate(pack(flat), 1):
        if tick in CHECKS:
            fields, _, remaining, _ = frame
            with Image.open(target/f"{tick}.png") as image:
                frames.append((fields, np.array(image), remaining, None))
    result = score(target, frames, flat["spacing_mm"], tmp_path)
    assert not result["passed"]
    assert all(c["rgb_max"] == 0 for c in result["checkpoints"])
    assert "surface_pigment" in result["checkpoints"][-1]["errors"]


@pytest.mark.parametrize("case", PAPER_CASES)
def test_paper_checkpoints(case, tmp_path):
    example, bundle = prepare(case)
    surface = bundle["spec"].get("surface")
    frames = list(pack(example))
    export_run(example, frames, tmp_path, surface=surface)
    result = evaluate(example, case, tmp_path)
    assert result["controls"]["passed"], result["controls"]
    if surface is not None:
        assert max(abs(z) for z in surface[::2]) > 0
        with pytest.raises(ValueError, match="same paper"):
            export_run(example, frames, tmp_path)
        surface[::2] = [0.] * (len(surface)//2)
        export_run(example, frames, tmp_path, surface=surface)
        result = evaluate(example, case, tmp_path)
        assert not result["controls"]["passed"]
        assert any("Paper elevation" in e for e in result["controls"]["checkpoints"][0]["errors"])
    else:
        # Swap water stores without changing the total mass or the image.
        fields = frames[0][0]
        fields[..., [0, 1]] = fields[..., [1, 0]]
        export_run(example, frames, tmp_path)
        result = evaluate(example, case, tmp_path)
        errors = result["controls"]["checkpoints"][0]["errors"]
        assert all(f"Prewet footprint differs in the {layer} layer" in errors for layer in ("surface", "pore"))
