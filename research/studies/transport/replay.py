"""Replay three published transport comparisons. Run --details to print point errors."""
import argparse
import csv
from math import exp, log, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
from scipy.special import dawsn

DATA = Path(__file__).resolve().parent
VENDITTI_FIT_RATES = (6.75, 27, 108)  # µg/s at 0.2 mm/s
DEPOSITION_WIDTH_MM = 0.2


def read(name):
    with (DATA / name).open() as stream:
        return list(csv.DictReader(stream))


def score(observed, predicted):
    delta = np.asarray(predicted) - observed
    return f"{delta.mean():+.3f}, {np.sqrt(np.mean(delta**2)):.3f}"


def fit_scale(shape, observed):
    return float(np.dot(shape, observed) / np.dot(shape, shape))


def liu(details):
    table = np.array([[float(row[k]) for k in ("width_mm", "time_s", "height_mm", "mass_mg")]
                      for row in read("liu.csv")])
    width, time, height, mass = table.T
    fit = width == 5
    # Thickness in mm, density in mg/mm^3. Eq. 1 estimates liquid storage.
    thickness, density = 0.15, 1.0
    porosity = fit_scale(width[fit] * thickness * density * height[fit], mass[fit])
    storage = thickness * density * porosity

    def height_shape(t, damping):
        # Liu Eq. 14. Coefficient of sqrt(t) in absence of evaporation is A.
        if damping == 0:
            return np.sqrt(t)
        return dawsn(np.sqrt(damping * t)) / sqrt(damping)

    def training_loss(damping):
        shape = height_shape(time[fit], damping)
        return np.sum((fit_scale(shape, height[fit]) * shape - height[fit])**2)

    optimum = minimize_scalar(training_loss, bounds=(0, 0.01), method="bounded",
                              options={"xatol": 1e-13})
    print("1. Liu, signed mean and RMSE (mm, then mg)")
    print(f"effective porosity = {porosity:.3f}")
    for model, damping in (("Washburn", 0), ("evaporation", optimum.x)):
        scale = fit_scale(height_shape(time[fit], damping), height[fit])
        predicted = scale * height_shape(time, damping)
        stored_mg = width * storage * predicted
        print(f"{model} A={scale:.6f} mm/s^0.5 M={damping:.8f} 1/s")
        for w in (5, 2, 10):
            which = width == w
            print(f"  {w} mm: height {score(height[which], predicted[which])} | "
                  f"mass {score(mass[which], stored_mg[which])}")
            if details:
                for t, h, p, m, s in zip(time[which], height[which], predicted[which],
                                         mass[which], stored_mg[which]):
                    print(f"    {t:g} s: h {p:.2f} ({p-h:+.2f}) mm, m {s:.2f} ({s-m:+.2f}) mg")
        # Integrate the loss separately from the closed form storage. The balance
        # reports retained water. Supplied water and evaporation are model outputs.
        errors = []
        for w, t, retained in zip(width, time, stored_mg):
            supplied = w * storage * scale * sqrt(t)
            evaporated = w * storage * damping * quad(lambda s: scale * height_shape(s, damping), 0, t)[0]
            errors.append(abs(supplied - retained - evaporated))
        assert max(errors) < 1e-7 and 0 < porosity < 1 and optimum.success
        print(f"  maximum supply - storage - evaporation magnitude {max(errors):.2g} mg")
    no_loss_limit = height_shape(time, 1e-13)
    assert np.allclose(no_loss_limit, np.sqrt(time), rtol=1e-8)


def kasetsirikul(details):
    observations = {}
    for row in read("kasetsirikul.csv"):
        # Main graph native pixels. Time is on the nominal clock grid.
        t = round(((float(row["marker_x_px"]) - 36) * 40 / (504.5 - 36)) * 2) / 2
        h = (339 - float(row["marker_y_px"])) / 8
        observations.setdefault(row["condition"], []).append((t, h))

    supplied = np.array(observations["supplied"])
    t, h = supplied[supplied[:, 0] > 0].T
    power, log_scale = np.polyfit(np.log(t), np.log(h), 1)
    t0 = 7
    v0 = power * exp(log_scale) * t0**(power - 1)
    withdrawn = np.array(observations["withdrawn"])
    h0 = withdrawn[withdrawn[:, 0] == t0, 1].item()
    times, observed = withdrawn[withdrawn[:, 0] > t0].T
    print("\n2. Kasetsirikul, conditional advance after removal")
    print(f"supplied fit L={exp(log_scale):.4f} t^{power:.4f}, local speed {v0:.3f} mm/s")
    print(f"withdrawn starts at {h0:.2f} mm at {t0} s; last observed additional "
          f"distance {observed[-1] - h0:.2f} mm at t={times[-1]:g} s")
    for saturation in (1.0, 0.9, 0.8, 0.7):
        limit = h0 * (1 / saturation - 1)
        if limit == 0:
            predicted = np.repeat(h0, len(times))
        else:
            # Initial supplied-case velocity and a finite recoverable volume.
            predicted = h0 + limit * (-np.expm1(-v0 / limit * (times - t0)))
        # A mobile pool releases exactly the liquid needed to populate each new
        # section to saturation s. Normalised cross-section and initial saturation.
        core_storage = saturation * h0
        new_storage = saturation * (predicted - h0)
        remaining_mobile = (1 - saturation) * h0 - new_storage
        error = np.max(abs((core_storage + new_storage + remaining_mobile) / h0 - 1))
        assert np.min(remaining_mobile) >= -1e-12 and error < 1e-12
        print(f"  s={saturation:g} mean, RMSE {score(observed, predicted)} mm;"
              f" last advance {predicted[-1] - h0:.2f} mm, "
              f"last error {predicted[-1] - observed[-1]:+.2f} mm; water residual {error:.1g}")
        if details:
            for time, h, p in zip(times, observed, predicted):
                print(f"    {time:g} s: front {p:.2f} ({p-h:+.2f}) mm")


def venditti_measurements():
    rows = read("venditti.csv")
    dose = np.array([float(r["dose_ug_s"]) for r in rows])

    def width_from_y(key):
        # Calibrated logarithmic y axis. The 0.1 and 10 mm ticks span 382 px.
        return np.array([10**((439 - float(row[key])) / 191 - 1) for row in rows])

    return dose, width_from_y("wet_y_px"), width_from_y("dye_y_px")


def fit_venditti_widths(dose, observed_wet, observed_dye):
    """Fit the wet-width power law and dye advance ratio on Fig. 3f only."""
    train = np.isin(dose, VENDITTI_FIT_RATES)
    exponent, log_k = np.polyfit(np.log(dose[train]), np.log(observed_wet[train]), 1)
    coefficient = np.exp(log_k)
    wet = coefficient * dose**exponent
    initial = DEPOSITION_WIDTH_MM
    # Fit one equilibrium retardation factor as a uniform front-speed ratio.
    inverse_r = fit_scale(wet[train] - initial, observed_dye[train] - initial)
    assert 0 < inverse_r < 1
    return coefficient, exponent, inverse_r


def venditti(details):
    dose, observed_wet, observed_dye = venditti_measurements()
    coefficient, exponent, inverse_r = fit_venditti_widths(dose, observed_wet, observed_dye)
    train = np.isin(dose, VENDITTI_FIT_RATES)
    initial = DEPOSITION_WIDTH_MM
    wet = coefficient * dose**exponent
    print("\n4. Venditti, held-out wet and dye widths")
    print(f"W={coefficient:.4f} q^{exponent:.4f}; R={1/inverse_r:.3f}")
    for model, ratio in (("tracer", 1.0), ("partition", inverse_r)):
        dye = initial + (wet - initial) * ratio
        print(f"  {model} wet mean, RMSE {score(observed_wet[~train], wet[~train])};"
              f" dye mean, RMSE {score(observed_dye[~train], dye[~train])} mm")
        if details:
            for q, w, h, c, d in zip(dose, wet, observed_wet, dye, observed_dye):
                print(f"    {q:g} ug/s: wet {w:.3f} ({w-h:+.3f}), dye {c:.3f} ({c-d:+.3f}) mm")
        # Uniform transverse integrals per mm of written line in the idealised
        # comparison. c0 is a mass fraction, speed has units mm/s.
        total = dose / 0.2
        solute = total * 0.00025
        water = total - solute
        water_areal = water / wet
        mobile_areal = solute * ratio / dye
        bound_areal = solute * (1 - ratio) / dye
        water_residual = np.max(abs(water_areal * wet - water))
        dye_residual = np.max(abs((mobile_areal + bound_areal) * dye - solute))
        assert water_residual < 1e-9 and dye_residual < 1e-12
        print(f"  max residual water {water_residual:.2g}, dye {dye_residual:.2g} ug/mm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    liu(args.details)
    kasetsirikul(args.details)
    venditti(args.details)


if __name__ == "__main__":
    main()
