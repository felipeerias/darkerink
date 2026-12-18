# SPDX-License-Identifier: MPL-2.0
import shutil

import numpy as np
import pytest

from benchmarks.webgpu.oracle import inputs
from benchmarks.webgpu.pace import targets
from benchmarks.webgpu.pace.scenes import scene


@pytest.mark.parametrize("key", ["substrate_reflectance", "pore_visibility", "optical_scale_ug_mm2",
                                 "formation", "relief", "unknown"])
def test_generic_bundle_refuses_unrepresented_options(key):
    with pytest.raises(ValueError, match=key):
        inputs({**scene("ink", 48), key: {}})


def test_target_depends_on_palette_order_and_light(tmp_path, monkeypatch):
    def render():
        return targets.reference_frames("crossing", 48, tmp_path, "coldpress")
    base = render()
    monkeypatch.setattr(targets, "lighting", lambda z, h: np.ones_like(z)*.9)
    darker = render()
    assert darker != base and (base/"144.png").read_bytes() != (darker/"144.png").read_bytes()

    def reversed_scene(*args):
        s = scene(*args)
        s["paints"] = dict(reversed(list(s["paints"].items())))
        return s

    monkeypatch.setattr(targets, "scene", reversed_scene)
    assert render() not in (base, darker)


def test_cache_publish_race_and_corrupt_entry(tmp_path):
    def render():
        return targets.reference_frames("ink", 48, tmp_path)
    first = render()
    second = shutil.copytree(first, tmp_path/"second")
    assert targets.publish(second, first, first.name.split("-")[-1]) == first
    (first/"30.png").write_bytes(b"partial")
    with pytest.raises(ValueError, match="corrupt"):
        render()

def test_scripted_pore_doses_and_wet_step_count():
    from reference.painting import Painting
    s = scene("crossing", 48, "flat", "pore")
    wet = dict(s["actions"][0], rect_mm=[0., 0., 48., 32.])
    s.update(actions=[dict(wet, water_ug_mm2=d) for d in (63., 7.)], observations_s=[0., .3, .4], step_s=.1)
    p = Painting(s)
    p.advance_to(0)
    np.testing.assert_array_equal(p.sheet.pore_water, 65.)
    np.testing.assert_array_equal(p.sheet.surface_water, 5.)
    p.advance_to(.3)
    trace = []
    p.advance_to(.4, on_step=lambda paint: trace.append(paint.sheet.time_s))
    assert trace == [.4]
