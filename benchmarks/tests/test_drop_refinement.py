# SPDX-License-Identifier: MPL-2.0
from math import pi, sqrt

import numpy as np
import pytest

from benchmarks.tools.refinement import area_average
from benchmarks.webgpu.drop_refinement import FIELDS, differences, disk_areas, measure, shrinking, trajectory
from benchmarks.webgpu.oracle import prepare


def test_restriction_conserves_each_species_and_cell_orientation():
    raw = np.arange(48.).reshape(2, 4, 6)
    observed = area_average(raw, 2)
    np.testing.assert_array_equal(observed[0], [[3.5, 5.5, 7.5], [15.5, 17.5, 19.5]])
    np.testing.assert_allclose(4*observed.sum(axis=(1,2)), raw.sum(axis=(1,2)))
    with pytest.raises(ValueError):
        area_average(raw, 4)


def test_radial_integration_and_in_cell_moments_have_physical_coordinates():
    n = 8
    dose = {"center_mm": [4., 4.], "water_ug": 64., "pigment_ug": {"ultramarine": 1.}}
    radii, areas = disk_areas((n,n), 1., (4.,4.))
    inside = radii <= 4.
    np.testing.assert_allclose(areas[inside].sum(axis=1), pi*radii[inside]**2, atol=1.e-12)
    fields = {name: np.zeros((n,n)) for name in FIELDS}
    fields["surface_water"][:] = 1.
    m = measure(fields, 1, 1., dose).observables
    assert m["surface_water_x90_mm"] == pytest.approx(7.2)
    assert m["surface_water_r50_mm"] == pytest.approx(sqrt(32/pi), abs=.0001)
    assert m["surface_water_axis_variance_contrast"] == pytest.approx(0.)
    assert m["surface_water_centroid_dx_mm"] == pytest.approx(0.)
    assert m["deposited_r95_mm"] is None


def test_subcell_sources_and_pore_deposit_can_differ_under_equal_rgb():
    scene, _ = prepare("finite-drop", until=1.)
    _, base = trajectory((scene, 1, 1, "native-disk"))
    _, fixed = trajectory((scene, 2, 1, "fixed-cells"))
    _, native = trajectory((scene, 2, 1, "native-disk"))
    np.testing.assert_array_equal(base[1].fields["surface_water"], fixed[1].fields["surface_water"])
    assert differences(native[1], fixed[1], .16)["surface_water_l1_ug"] > 0.
    fields = fixed[1].fields.copy()
    fields["deposited"] = fields["surface_pigment"].copy()
    fields["surface_pigment"] = np.zeros_like(fields["deposited"])
    a = measure(fields, 1, .4, scene["actions"][0])
    fields["pore_deposit"] = fields["deposited"].copy()
    b = measure(fields, 1, .4, scene["actions"][0])
    error = differences(a, b, .16)
    assert error["pore_deposit_l1_ug"] == pytest.approx(3.8)
    assert error["rgb_rmse_levels"] == 0.


def test_screen_requires_resolved_nonzero_space_and_time_increments():
    assert shrinking(.1,.2,.2,.4)
    assert not shrinking(.1,0.,.2,.4)
    assert not shrinking(.19,.2,.2,.4)
