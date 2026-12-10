# SPDX-License-Identifier: MPL-2.0
"""Predict multi-tube swatches from the measurements of single-tube dilutions."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.optimize import least_squares


SHA256 = {
    "swatches": "cda35e5ab968bb18a05127c1b9fb0b2bd3c4a4bb88d4bf4ae1e4b2bb5de07538",
    "observer": "fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1",
    "d65": "e76f210bffff3d552ef7113025da5f325d5dfec200dd4b878b1a2f3a507032cb",
}
WAVELENGTHS = np.arange(400, 701, 10)


def reflectance(absorption, scattering, paper):
    """Finite two-flux layer on the measured paper. Inputs include layer thickness."""
    attenuation = absorption + scattering
    g = np.sqrt(absorption * (absorption + 2 * scattering))
    t = np.divide(np.tanh(g), g, out=np.ones_like(g), where=g != 0)
    return (paper + t * (scattering - attenuation * paper)) / (
        1 + t * (attenuation - scattering * paper)
    )


def predict(tube_mass, spectra, paper, single):
    absorption = np.empty((tube_mass.shape[1], len(paper)))
    scattering = np.empty_like(absorption)
    linear = np.zeros_like(spectra)
    total = tube_mass.sum(axis=1)
    upper_bounds_hit = 0
    for tube, fractions in enumerate(tube_mass.T):
        rows = np.flatnonzero(single & (fractions > 0))
        rows = rows[np.argsort(fractions[rows])]
        concentrations = np.r_[0.0, fractions[rows]]
        for band, backing in enumerate(paper):
            observed = spectra[rows, band]
            calibrated = np.interp(total, concentrations, np.r_[backing, observed])
            linear[:, band] += fractions / total * calibrated

            # Two nonnegative optical depths per band and tube. Each fit has
            # five or six single-tube observations and never sees a mixture.
            def error(coefficients):
                k = coefficients[0] * fractions[rows]
                s = coefficients[1] * fractions[rows]
                return reflectance(k, s, backing) - observed

            fit = least_squares(error, (2., 1.), bounds=(0., 500.))
            if not fit.success:
                raise RuntimeError(f"Optical fit failed for tube {tube}, band {band}")
            absorption[tube, band], scattering[tube, band] = fit.x
            upper_bounds_hit += int(np.sum(fit.x > 499.9))
    return linear, reflectance(tube_mass @ absorption, tube_mass @ scattering, paper), upper_bounds_hit


def colour_weights(observer_path, d65_path):
    def measured_bands(path):
        data = np.loadtxt(path, delimiter=",")
        indices = np.searchsorted(data[:, 0], WAVELENGTHS)
        np.testing.assert_array_equal(data[indices, 0], WAVELENGTHS)
        return data[indices, 1:]

    weights = measured_bands(observer_path) * measured_bands(d65_path)
    return weights / weights.sum(axis=0)


def lab(spectra, weights):
    # Each XYZ component is already normalised by the truncated-grid white.
    xyz = spectra @ weights
    d = 6 / 29
    fx, fy, fz = np.where(xyz > d**3, np.cbrt(xyz), xyz / (3*d*d) + 4/29).T
    return np.column_stack((116*fy - 16, 500*(fx - fy), 200*(fy - fz)))


def scores(predicted, observed, weights):
    residual = predicted - observed
    delta_lab = lab(predicted, weights) - lab(observed, weights)
    delta_e = np.linalg.norm(delta_lab, axis=1)
    return {
        "rows": len(observed),
        "reflectance_rmse": float(np.sqrt(np.mean(residual**2))),
        "signed_mean_reflectance_error": float(residual.mean()),
        "signed_mean_Lstar_error": float(delta_lab[:, 0].mean()),
        "mean_delta_e76": float(delta_e.mean()),
        "p90_delta_e76": float(np.quantile(delta_e, .90)),
    }


def plot_errors(path, predicted_linear, predicted_km, observed, weights, tube_count):
    import matplotlib.pyplot as plt

    errors = [np.linalg.norm(lab(p, weights) - lab(observed, weights), axis=1)
              for p in (predicted_linear, predicted_km)]
    fig, (scatter, bias) = plt.subplots(1, 2, figsize=(9.2, 4.2), constrained_layout=True)
    for count, colour in ((2, "#227a80"), (3, "#a05d22"), (4, "#663d86")):
        select = tube_count == count
        scatter.scatter(errors[0][select], errors[1][select], s=12, alpha=.65,
                        color=colour, label=f"{count} tubes")
    maximum = np.ceil(max(e.max() for e in errors) / 5) * 5
    scatter.plot([0, maximum], [0, maximum], color=".55", lw=.8)
    scatter.set(xlim=(0, maximum), ylim=(0, maximum), aspect="equal",
                xlabel="Linear reflectance mix (ΔE76)", ylabel="Finite layer (ΔE76)",
                title="Colour error by mixture")
    scatter.legend(frameon=False, fontsize=8)
    for predicted, name, colour in ((predicted_linear, "Linear mix", "#a05d22"),
                                    (predicted_km, "Finite layer", "#227a80")):
        bias.plot(WAVELENGTHS, (predicted - observed).mean(axis=0), color=colour, label=name)
    bias.axhline(0, lw=.8, color=".5")
    bias.set(xlabel="Wavelength (nm)", ylabel="Mean predicted − measured reflectance",
             title="Signed error across 348 mixtures")
    bias.legend(frameon=False, fontsize=8)
    fig.savefig(path, dpi=145)
    plt.close(fig)


def replay(swatches, observer, d65, plot=None):
    for key, path in (("swatches", swatches), ("observer", observer), ("d65", d65)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[key]:
            raise ValueError(f"Unexpected {key} file, see the source links in README.md")
    with ZipFile(swatches) as archive:
        def read(name):
            with archive.open(name) as stream:
                return np.loadtxt(stream)
        paper = read("watercolorfineartpaper.txt")
        spectra = read("watercolorspectra.txt")
        fractions = read("watercolormixtureportions.txt")
    np.testing.assert_allclose(fractions.sum(axis=1), 1, atol=1e-6)
    tube_mass = fractions[:, 1:]
    tube_count = np.count_nonzero(tube_mass, axis=1)
    single = tube_count == 1
    weights = colour_weights(observer, d65)
    # Independent limits of the formula: bare paper and absorption alone
    # (light travels to the backing and back through the layer).
    depths = np.array([0., .2, 2.])
    np.testing.assert_allclose(reflectance(depths, 0., .8), .8*np.exp(-2*depths))
    np.testing.assert_allclose(lab(np.ones((1, 31)), weights), [[100, 0, 0]], atol=1e-10)
    linear, km, bound_hits = predict(tube_mass, spectra, paper, single)
    if plot is not None:
        plot_errors(plot, linear[~single], km[~single], spectra[~single], weights, tube_count[~single])
    report = {"fit_rows": int(single.sum()), "holdout_rows": int((~single).sum()),
              "km_coefficients_near_upper_bound": bound_hits, "scores": {}}
    for name, predicted in (("linear", linear), ("finite_km", km)):
        if not np.all((0 <= predicted) & (predicted <= 1)):
            raise ValueError("Predicted reflectance outside [0, 1]")
        groups = {"single_tube_calibration": single, "all_mixtures": ~single}
        groups.update({f"{n}_tube": tube_count == n for n in (2, 3, 4)})
        report["scores"][name] = {g: scores(predicted[m], spectra[m], weights)
                                  for g, m in groups.items()}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in SHA256:
        parser.add_argument(key, type=Path)
    parser.add_argument("--plot", type=Path, help="also save the mixture error figure (requires Matplotlib)")
    args = parser.parse_args()
    print(json.dumps(replay(**vars(args)), indent=2, allow_nan=False))
