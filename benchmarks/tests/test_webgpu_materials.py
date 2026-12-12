# SPDX-License-Identifier: MPL-2.0
"""Exercise the browser checkpoint layout independently with the CPU solver."""
import json

import numpy as np
import pytest

from benchmarks.webgpu.browser import field_stride, read_frames
from benchmarks.webgpu.oracle import MATERIAL_CASES, evaluate, export_run, prepare
from reference.painting import Painting


def pack(scene):
    painting = Painting(scene)
    n = len(painting.names)
    for time in painting.observations:
        painting.advance_to(time)
        sheet = painting.sheet
        fields = np.zeros((*sheet.shape, field_stride(n)), dtype=np.float32)
        fields[..., 0] = sheet.surface_water
        fields[..., 1] = sheet.pore_water
        for k in range(n):
            fields[..., 2+4*k:6+4*k] = np.stack([sheet.surface_pigment[k], sheet.pore_pigment[k],
                                                  sheet.deposited[k], sheet.pore_deposit[k]], axis=-1)
        fields[..., 2+4*n] = sheet.evaporated_water_ug / (np.prod(sheet.shape)*painting.spacing**2)
        for j, coat in enumerate(painting.glazes):
            offset = 3+4*n+j*n
            fields[..., offset:offset+n] = coat.transpose(1, 2, 0)
        yield fields, painting.image()


@pytest.mark.parametrize("case", MATERIAL_CASES)
def test_material_contract(case, tmp_path):
    scene, bundle = prepare(case)
    json.dumps(bundle, allow_nan=False)
    n = len(scene["paints"])
    if n > 1:
        assert bundle["spec"]["paints"] == list(scene["paints"])
        assert len(bundle["optics"]["spectra"]) == n
    for action in bundle["actions"]:
        if "indices" in action:
            assert len(action["pigment"]) == len(action["indices"])*n
    export_run(scene, pack(scene), tmp_path)
    result = evaluate(scene, case, tmp_path)
    assert result["controls"]["passed"], result["controls"]
    assert all(cp["rgb"]["max_levels"] == 0 for cp in result["strict_cpu"]["checkpoints"])


def test_third_pass_readback_and_order(tmp_path):
    scene, _ = prepare("glaze-stack")
    frames = list(pack(scene))
    fields, rgb = frames[-1]
    height, width, _ = fields.shape
    rgba = np.pad(rgb, ((0, 0), (0, 0), (0, 1)))
    (tmp_path/"frame-0.bin").write_bytes(fields.tobytes()+rgba.tobytes())
    actual, image = next(read_frames(tmp_path, width, height, 1, pigments=3))
    np.testing.assert_array_equal(actual, fields)
    np.testing.assert_array_equal(image, rgb)
    # Reverse two sealed coats while preserving every reservoir and the total stack.
    fields[..., 15:18], fields[..., 18:21] = fields[..., 18:21].copy(), fields[..., 15:18].copy()
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, "glaze-stack", tmp_path)
    errors = result["controls"]["checkpoints"][-1]["errors"]
    assert any("layer order" in e for e in errors)
    assert any("Rendered RGB" in e for e in errors)


def test_species_swap_and_invalid_deposit_subset(tmp_path):
    scene, _ = prepare("wet-mix")
    frames = list(pack(scene))
    first = frames[0][0]
    first[..., [2, 6]] = first[..., [6, 2]]
    export_run(scene, frames, tmp_path)
    result = evaluate(scene, "wet-mix", tmp_path)
    assert "Pigment conservation residual exceeds pilot ledger screen" in result["controls"]["checkpoints"][0]["errors"]
    first[..., 11] = 1.
    with pytest.raises(ValueError, match="deposit subset"):
        export_run(scene, frames, tmp_path)
