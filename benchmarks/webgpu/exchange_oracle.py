# SPDX-License-Identifier: MPL-2.0
"""Cell-wise analytical checks for wet capture and the release of one dried coat."""
from math import ceil, exp, expm1, log, log1p
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.linalg import expm

from .browser import read_frames, replay_sources, run_browser
from .oracle import mass_limit, prepare


def expected_fractions(time, capture, release, rewet, dose_time=1.):
    """Surface and pore mobile, total and pore-origin bound, and surviving sealed fractions."""
    if rewet:
        # All the original water evaporates at 1 s. Clear water arrives at 2 s.
        if time == 0.:
            return 1., 0., 0., 0., 0.
        if time < 1.:
            raise ValueError("The rewetting solution starts from the fully dried first application")
        if time < 2.:
            return 0., 0., 1., 0., 0.
        elapsed = time-2.
        rate = capture+release
        mobile = release/rate * -expm1(-rate*elapsed) if rate else 0.
        bound = (capture+release*exp(-rate*elapsed))/rate if rate else 1.
        return mobile, 0., bound, 0., exp(-release*elapsed)
    if time < dose_time:
        return (0.,)*5
    elapsed = time-dose_time
    rate = capture+release
    bound = capture/rate * -expm1(-rate*elapsed) if rate else 0.
    mobile = (release+capture*exp(-rate*elapsed))/rate if rate else 1.
    return mobile, 0., bound, 0., 0.


def two_layer_fractions(time, capture, release):
    if time < 1.:
        return (0.,)*5
    if time == 1.:
        return 1., 0., 0., 0., 0.
    # A saturated pore and its overlying film each hold 1 µg/mm². In the first
    # exchange half the suspension leaves the surface and half of that is filtered.
    # Integrate the constant-rate ODE independently of the shader's probabilities.
    evolution = exchange_matrix(time-1., capture, release, .5)
    return (*(evolution @ [.5, .25, .25, 0.]), 0.)


def exchange_matrix(elapsed, capture, release, pore_share):
    generator = np.array([[-capture, 0., release*(1.-pore_share), 0.], [0., -capture, release*pore_share, 0.],
                          [capture, capture, -release, 0.], [0., capture, 0., -release]])
    return expm(elapsed*generator)


def score_fields(state, initial, fractions, area, dose, time, nominal_step):
    """Compare densities before summing to detect conservative but wrong partitions."""
    expected = [initial*fraction for fraction in fractions]
    errors = [np.abs(state[..., slot].astype(float)-target).sum()*area
              for slot,target in zip((2,3,4,5,7), expected, strict=True)]
    # Protect ordinary representable tails that fall below the absolute mass gate.
    tails = [error/(target.sum()*area) for error,target in zip(errors, expected, strict=True)
             if 1.e-20 < target.sum()*area < 1.e-5*dose]
    residual = dose-state[..., 2:5].sum(dtype=np.float64)*area
    limit = mass_limit(dose, time, nominal_step)
    forbidden_zero = all(not np.any(state[..., slot][target == 0.]) for slot,target in
                         zip((2,3,4,5,7), expected, strict=True))
    return dict(surface_l1_ug=errors[0], pore_l1_ug=errors[1], bound_l1_ug=errors[2],
                pore_bound_l1_ug=errors[3], sealed_l1_ug=errors[4], pigment_residual_ug=residual,
                max_tail_relative_l1=max(tails, default=0.), limit_ug=limit,
                passed=bool(max(tails, default=0.) <= .001 and forbidden_zero and np.isfinite(state).all() and (state >= 0).all() and
                     (state[..., 7] <= state[..., 4]).all() and (state[..., 5] <= state[..., 4]).all() and
                     max(*errors, abs(residual)) <= limit))


def _run_assay(browser, bundle, sources, work, software, windowed, expected_adapter, variant, ozone):
    if variant is not None:
        bundle["variant"] = variant
    timing = run_browser(browser, bundle, sources, work, software=software, windowed=windowed, timeout=120, ozone=ozone)
    if variant is not None and timing["variant"] != variant:
        raise RuntimeError("Configuration changed during analytical checks")
    if expected_adapter is not None and timing["adapter"] != expected_adapter:
        raise RuntimeError("Adapter changed during analytical checks")


def coated_pores(browser, candidate, divisor, windowed, software, scale, sources, expected_adapter, variant, ozone):
    """Rewet an observed dry pore-origin deposit and follow its first exchange."""
    scene, bundle = prepare("finite-drop", scale=scale, until=2.5)
    spec = bundle["spec"]
    action = bundle["actions"][0]
    action.update(time=0., water=[2.]*len(action["indices"]))
    initial = np.zeros((spec["ny"], spec["nx"]))
    initial.flat[action["indices"]] = np.asarray(action["pigment"], dtype=np.float32)
    wet = initial > 0.
    spec["paper"].update(surface_diffusivity_mm2_s=0., pore_diffusivity_mm2_s=0., capacity_ug_mm2=1.,
                         infiltration_per_s=65536., evaporation_ug_mm2_s=1.)
    capture, release = .25, .75
    spec["colourant"].update(capture_per_s=capture, release_per_s=release, passage=.5)
    spec["step"] /= divisor
    interval = min(.25, spec["step"])
    bundle.update(candidate=candidate, repeat=1, software=software, times=[0., 4., 4.5, 4.5+interval])
    bundle["actions"].append(dict(time=4.5, uniformWater=5.))
    dose = scene["actions"][0]["pigment_ug"]["ultramarine"]
    with TemporaryDirectory() as directory:
        work = Path(directory)
        _run_assay(browser, bundle, sources, work, software, windowed, expected_adapter, variant, ozone)
        for time, (state, _) in zip(bundle["times"], read_frames(work, spec["nx"], spec["ny"], 4), strict=True):
            if time == 0.:
                fractions = (1., 0., 0., 0., 0.)
                film, pore = 2.*wet, 0.
            elif time == 4.:
                # This measurement conditions the rewet test on the preceding dry partition.
                dry_pore = np.divide(state[..., 5], initial, out=np.zeros_like(initial), where=wet)
                fractions = (0., 0., 1., dry_pore, 0.)
                film = pore = 0.
            elif time == 4.5:
                fractions = (0., 0., 1., dry_pore, 1.)
                film, pore = 5., 0.
            else:
                evolution = exchange_matrix(interval, capture, release, 1./5.)
                ms, mp, bound, bp = evolution[:, 2]
                fractions = (ms, mp, bound, bp+evolution[3, 3]*dry_pore, exp(-release*interval))
                film, pore = 4.-interval, 1.
            score = score_fields(state, initial, fractions, spec["spacing"]**2, dose, time, scene["step_s"])
            score["passed"] &= (np.allclose(state[..., 0], film, atol=2.e-6, rtol=0.) and
                                np.allclose(state[..., 1], pore, atol=2.e-6, rtol=0.))
            if time == 4.:
                score["passed"] &= bool(np.all((dry_pore[wet] > 0.) & (dry_pore[wet] < 1.)))
            yield dict(candidate=candidate, scale=scale, solver_step_divisor=divisor, mode="rewet pore deposit", time_s=time,
                       wet_steps=None, surface_rate_per_s=None, bound_rate_per_s=None, cast_residual_ug=None,
                       max_relative_cell_residual=None, **score)


def analytical_runs(browser, candidate, divisor, windowed, software, scale=1, only=None, expected_adapter=None,
                    *, variant=None, ozone=None):
    sources = replay_sources(candidate)
    for name, capture, release, rewet in [
            ("capture", .045, 0., False), ("capture off", 0., 0., False),
            ("rapid capture", 4., 0., False), ("permanent fast capture", 13.01, 0., False),
            ("fast release slow capture", .05, 6., False), ("rewet release", 0., .25, True),
            ("rewet rapid release", 0., 6., True), ("partly wet release", .05, 6., False),
            ("rewet capture and release", .25, .25, True), ("rewet permanent", .25, 0., True),
            ("two layers equal rates", .25, .25, False),
            ("two layers adjacent rates", .25, float(np.nextafter(np.float32(.25), np.float32(1))), False)]:
        if only is not None and only != name:
            continue
        scene, bundle = prepare("finite-drop", scale=scale, until=2.5)
        spec = bundle["spec"]
        dose = bundle["actions"][0]
        initial = np.zeros((spec["ny"], spec["nx"]))
        initial.flat[dose["indices"]] = np.asarray(dose["pigment"], dtype=np.float32)
        two_layers = name.startswith("two layers")
        paper = spec["paper"]
        paper.update(surface_diffusivity_mm2_s=0., pore_diffusivity_mm2_s=0.,
                     infiltration_per_s=0., evaporation_ug_mm2_s=1. if rewet else 0.)
        spec["colourant"].update(capture_per_s=capture, release_per_s=release)
        effective_release = release
        if name in ("fast release slow capture", "partly wet release"):
            saturation = .25 if name == "partly wet release" else 1.
            dose.update(time=0., water=[saturation*paper["capacity_ug_mm2"]]*len(dose["indices"]))
            bundle["times"] = [0., 2.5]
            effective_release *= saturation
        if two_layers:
            paper.update(capacity_ug_mm2=1., infiltration_per_s=65536.)
            spec["colourant"]["passage"] = .5
            dose["water"] = [2.]*len(dose["indices"])
        if rewet:
            # Exactly representable water depths and binary observation intervals.
            # The fresh water stays above capacity through the endpoint, fixing release.
            dose.update(time=0., water=[.5]*len(dose["indices"]))
            bundle["actions"].append(dict(time=2., uniformWater=paper["capacity_ug_mm2"]+2.))
            bundle["times"] = [0., 1., 1.5, 2., 2.5, 3.]
        spec["step"] /= divisor
        water = np.zeros_like(initial)
        water.flat[dose["indices"]] = np.asarray(dose["water"], dtype=np.float32)
        bundle.update(candidate=candidate, repeat=1, software=software)
        with TemporaryDirectory() as directory:
            work = Path(directory)
            _run_assay(browser, bundle, sources, work, software, windowed, expected_adapter, variant, ozone)
            for t, (state, _) in zip(bundle["times"], read_frames(work, spec["nx"], spec["ny"], len(bundle["times"])), strict=True):
                mass = scene["actions"][0]["pigment_ug"]["ultramarine"] if t >= dose["time"] else 0.
                fractions = (two_layer_fractions(t, capture, release) if two_layers else
                             expected_fractions(t, capture, effective_release, rewet, dose["time"]))
                area = spec["spacing"]**2
                score = score_fields(state, initial, fractions, area, mass, t, scene["step_s"])
                rate_s = rate_b = cast_residual = max_cell_residual = n = None
                if two_layers and t > 1.:
                    wet = initial > 0.
                    score["passed"] &= np.array_equal(state[..., 0], wet) and np.array_equal(state[..., 1], wet)
                if rewet:
                    if t == 0.:
                        film = water
                    elif t < 2.:
                        film = np.zeros_like(initial)
                    else:
                        film = np.full_like(initial, paper["capacity_ug_mm2"]+2.-(t-2.))
                    # The dry checkpoint must actually be dry and the new film wet
                    # enough for release to remain at the prescribed saturated rate.
                    film_tolerance = np.spacing(np.float32(film.max())) * max(1, ceil(t/spec["step"]))
                    score["passed"] &= (not np.any(state[..., 1]) and
                                        np.all(np.abs(state[..., 0].astype(float)-film) <= film_tolerance) and
                                        (t >= 2. or t == 0. or not np.any(state[..., 0])) and
                                        (t < 2. or np.all(state[..., 0] >= paper["capacity_ug_mm2"])))
                if not rewet and not two_layers:
                    score["passed"] &= (np.array_equal(state[..., 0], water if t >= dose["time"] else np.zeros_like(water))
                                        and not np.any(state[..., (1, 6)]))
                if name == "capture" and t > 1.:
                    supplied = initial.sum()*area
                    surface = state[..., 2].sum(dtype=np.float64)*area
                    deposited = state[..., 4].sum(dtype=np.float64)*area
                    cast_residual = supplied-state[..., 2:5].sum(dtype=np.float64)*area
                    wet = initial > 0.
                    max_cell_residual = np.max(np.abs(state[..., 2:5].sum(axis=-1, dtype=float)[wet] / initial[wet]-1.))
                    rate_s = -log(surface/supplied)/(t-1.) if surface > 0 else None
                    rate_b = -log1p(-deposited/supplied)/(t-1.) if deposited < supplied else None
                    n = ceil((t-1.)/spec["step"])
                    # Absolute reservoir accuracy on this 3.8 µg calibration dose.
                    score["passed"] &= score["bound_l1_ug"] <= 1.5e-6
                    if divisor == 1:
                        score["passed"] &= max(score["surface_l1_ug"], score["bound_l1_ug"]) <= 7.e-7
                yield dict(candidate=candidate, scale=scale, solver_step_divisor=divisor, mode=name, time_s=t,
                           wet_steps=n, surface_rate_per_s=rate_s, bound_rate_per_s=rate_b,
                           cast_residual_ug=cast_residual, max_relative_cell_residual=max_cell_residual, **score)
    if only in (None, "rewet pore deposit"):
        yield from coated_pores(browser, candidate, divisor, windowed, software, scale, sources, expected_adapter, variant, ozone)
