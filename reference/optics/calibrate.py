# SPDX-License-Identifier: MPL-2.0
"""Fit the compact dry palette and score the shipped renderer against the swatches."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.optimize import least_squares

from reference.materials import TABLES
from research import STUDIES
from research.studies.spectra.replay import SHA256, colour_weights, scores
from reference.optics import reflectance as optics


def fit_watercolors(fractions, spectra, paper):
    knots = np.arange(0, len(optics.WAVELENGTHS), 2)
    single = np.count_nonzero(fractions, axis=1) == 1
    bands = []
    for paints in fractions.T:
        rows = single & (paints > 0)
        loading = paints[rows]
        k, s = [], []
        for i in knots:
            target = spectra[rows, i]
            def residual(coeffs):
                return optics.finite_layer(loading * coeffs[0], loading * coeffs[1], paper[i]) - target
            fit = least_squares(residual, (2., 1.), bounds=(0., 500.), ftol=1e-11, gtol=1e-11, xtol=1e-11)
            if not fit.success:
                raise ValueError(f"Fit did not converge at wavelength {optics.WAVELENGTHS[i]}")
            k.append(fit.x[0])
            s.append(fit.x[1])
        bands.extend((k, s))
    return knots, bands


def fit_backing(paper):
    wavelength = optics.WAVELENGTHS
    initial = (.89, .002, .11, 438, 20, .30, 395, 17)
    fitted = least_squares(lambda c: optics.backing_curve(wavelength, *c) - paper, initial,
                           bounds=((.7, -.05, 0, 400, 2, .05, 370, 3),
                                   (1., .05, .4, 480, 70, .95, 420, 35)), max_nfev=10000)
    if not fitted.success:
        raise ValueError("Backing fit did not converge")
    return fitted.x


def fit_ink():
    measurements = STUDIES / "appearance" / "observations.json"
    rows = json.loads(measurements.read_text())["wada_aoki_named_lightness"]
    levels = np.array([row["stock_fraction"] for row in rows])
    observed = np.array([row["L_star"] for row in rows])
    paper_y = ((rows[0]["paper_L_star"] + 16) / 116)**3
    def lightness(ks):
        reflectance = optics.finite_layer(ks[0] * levels, ks[1] * levels, paper_y)
        return 116 * np.cbrt(reflectance) - 16
    fit = least_squares(lambda ks: (lightness(ks) - observed)[[0, -1]], (1., .1), bounds=(0., 100.))
    return fit.x, float(lightness(fit.x)[1] - observed[1])


def write_tables(directory, params, coefficients, weights):
    names = ["nm", *(f"{p}_{kind}" for p in optics.PAINTS for kind in ("K", "S"))]
    np.savetxt(directory / "paint-depths.csv", params, fmt="%.10g", delimiter=",", comments="",
               header="# SPDX-License-Identifier: MPL-2.0. Fitted optical depths at unit recipe fraction.\n"
                      + ",".join(names))
    np.savetxt(directory / "paint-paper.csv", coefficients[None, :], fmt="%.12g", delimiter=",",
               header="SPDX-License-Identifier: MPL-2.0. Backing curve parameters (see paint_optics.py).")
    np.savetxt(directory / "paint-d65-weights.csv", np.column_stack((optics.WAVELENGTHS, weights)),
               fmt="%.12g", delimiter=",", header=
               "SPDX-License-Identifier: CC-BY-SA-4.0\n"
               "Adapted by darkerink from CIE 2019, International Commission on Illumination, Vienna.\n"
               "CIE 1931 standard colorimetric observer (2 degrees), doi.org/10.25039/CIE.DS.xvudnb9b\n"
               "CIE standard illuminant D65, doi.org/10.25039/CIE.DS.hjfjmt59\n"
               "Sampled every 10 nm, multiplied, and normalised per XYZ component.\n"
               "https://creativecommons.org/licenses/by-sa/4.0/\n"
               "nm,x_weight,y_weight,z_weight")


def replay(swatches, observer, d65, regenerate=False):
    for key, path in (("swatches", swatches), ("observer", observer), ("d65", d65)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[key]:
            raise ValueError(f"Unexpected {key} source file")
    with ZipFile(swatches) as archive:
        def read(name):
            with archive.open(name) as stream:
                return np.loadtxt(stream)
        paper = read("watercolorfineartpaper.txt")
        measured = read("watercolorspectra.txt")
        fractions = read("watercolormixtureportions.txt")[:, 1:]
    weights = colour_weights(observer, d65)
    knots, bands = fit_watercolors(fractions, measured, paper)
    ink_ks, held_ink_error = fit_ink()
    bands.extend(np.full(len(knots), ks) for ks in ink_ks)
    params = np.column_stack([optics.WAVELENGTHS[knots], *bands])
    coefficients = fit_backing(paper)
    if regenerate:
        write_tables(TABLES, params, coefficients, weights)
        optics._palette.cache_clear()
        optics._colour_weights.cache_clear()
    # Always evaluate the tables loaded by the shipping renderer. Check that a
    # fresh calibration produces their parameters within optimisation tolerance.
    shipped = np.loadtxt(TABLES / "paint-depths.csv", skiprows=2, delimiter=",")
    np.testing.assert_allclose(shipped, params, atol=1e-5, rtol=3e-5)
    np.testing.assert_allclose(optics._colour_weights(), weights, atol=1e-12)
    np.testing.assert_allclose(optics.paper_spectrum(), optics.backing_curve(optics.WAVELENGTHS, *coefficients),
                               atol=5e-7)
    loads = dict(zip(optics.WATERCOLORS, fractions.T))
    prediction = optics.dry_spectrum(loads)
    count = np.count_nonzero(fractions, axis=1)
    groups = {"single_paint_fit": count == 1, "reserved_mixtures": count > 1}
    groups.update({f"{i}_paints": count == i for i in (2, 3, 4)})
    return {"paper_spectral_rmse": float(np.sqrt(np.mean((optics.paper_spectrum() - paper)**2))),
            "carbon_70pct_Lstar_signed_error": held_ink_error,
            "scores": {group: scores(prediction[mask], measured[mask], weights)
                       for group, mask in groups.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("swatches", "observer", "d65"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--regenerate", action="store_true", help="write the three shipped coefficient tables")
    print(json.dumps(replay(**vars(parser.parse_args())), indent=2))
