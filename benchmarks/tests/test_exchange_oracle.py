# SPDX-License-Identifier: MPL-2.0
from math import exp

import numpy as np
import pytest

from benchmarks.webgpu.exchange_oracle import expected_fractions, score_fields, two_layer_fractions
from benchmarks.webgpu.oracle import prepare


def example_state():
    scene, bundle = prepare("finite-drop", until=2.5)
    spec = bundle["spec"]
    initial = np.zeros((spec["ny"], spec["nx"]))
    dose, = bundle["actions"]
    initial.flat[dose["indices"]] = np.asarray(dose["pigment"], dtype=np.float32)
    state = np.zeros((*initial.shape, 8), dtype=np.float32)
    area = spec["spacing"]**2
    return initial, state, area, scene["step_s"]


def test_honest_capture_and_mass_conserving_wrong_rate():
    initial, state, area, nominal = example_state()
    target = expected_fractions(2.5, .045, 0., False)
    assert 3.8*target[0] == pytest.approx(3.55196533834)
    assert 3.8*target[2] == pytest.approx(.24803466166)
    for actual_rate, passed in ((.045, True), (.045045, False)):
        mobile, _, bound, _, _ = expected_fractions(2.5, actual_rate, 0., False)
        state[..., 2], state[..., 4] = initial*mobile, initial*bound
        report = score_fields(state, initial, target, area, 3.8, 2.5, nominal)
        assert abs(report["pigment_residual_ug"]) < report["limit_ug"]
        assert report["passed"] is passed
        if not passed:
            assert report["bound_l1_ug"] > .0002


def test_illegal_pore_and_exterior_trace_fail_even_below_mass_floor():
    initial, state, area, nominal = example_state()
    target = expected_fractions(1., 0., 0., False)
    state[..., 2] = initial
    state[0, 0, 3] = 1.e-12
    score = score_fields(state, initial, target, area, 3.8, 1., nominal)
    assert abs(score["pigment_residual_ug"]) < score["limit_ug"]
    assert not score["passed"]
    state[0, 0, 3] = 0.
    y, x = np.unravel_index(initial.argmax(), initial.shape)
    state[y, x, 2] -= 1.e-5/area
    state[y, x, 3] = 1.e-5/area
    score = score_fields(state, initial, target, area, 3.8, 1., nominal)
    assert abs(score["pigment_residual_ug"]) < score["limit_ug"]
    assert not score["passed"]


def test_rewetting_can_preserve_total_pigment_and_still_lose_coat_history():
    initial, state, area, nominal = example_state()
    fractions = expected_fractions(3., .25, .25, True)
    assert fractions[0]+fractions[2] == pytest.approx(1.)
    assert fractions[4] == pytest.approx(exp(-.25))
    state[..., 2] = initial*fractions[0]
    state[..., 4] = initial*fractions[2]
    score = score_fields(state, initial, fractions, area, 3.8, 3., nominal)
    assert abs(score["pigment_residual_ug"]) < score["limit_ug"]
    assert not score["passed"]
    state[..., 7] = initial*fractions[4]
    assert score_fields(state, initial, fractions, area, 3.8, 3., nominal)["passed"]


def test_two_reservoir_solution_tracks_pore_binding_separately():
    # With zero release, all initially mobile material decays independently.
    mobile_s, mobile_p, bound, pore_bound, sealed = two_layer_fractions(2.5, .25, 0.)
    remaining = exp(-.25*1.5)
    assert (mobile_s, mobile_p) == pytest.approx((.5*remaining, .25*remaining))
    assert bound == pytest.approx(.25+.75*(1.-remaining))
    assert pore_bound == pytest.approx(.25*(1.-remaining))
    assert sealed == 0.


def test_zeroing_a_representable_tail_fails_even_if_total_and_absolute_gates_pass():
    initial, state, area, nominal = example_state()
    target = expected_fractions(2.5, 13.01, 0., False)
    state[..., 4] = initial
    lost = score_fields(state, initial, target, area, 3.8, 2.5, nominal)
    assert lost["surface_l1_ug"] < lost["limit_ug"]
    assert abs(lost["pigment_residual_ug"]) < lost["limit_ug"]
    assert lost["max_tail_relative_l1"] == pytest.approx(1.)
    assert not lost["passed"]
    state[..., 2], state[..., 4] = initial*target[0], initial*target[2]
    assert score_fields(state, initial, target, area, 3.8, 2.5, nominal)["passed"]
