# SPDX-License-Identifier: MPL-2.0
"""Dry, diffuse spectral reflectance and a D65 sRGB view of simulated paint loads."""
from collections.abc import Mapping, Sequence
from functools import lru_cache

import numpy as np

from reference.materials import TABLES

HERE = TABLES  # Historical location attribute used by calibration scripts.
WAVELENGTHS = np.arange(400., 701., 10.)
WATERCOLORS = ("lemon_yellow", "cadmium_yellow", "yellow_ochre", "cadmium_red",
               "permanent_carmin", "phthalo_green", "prussian_blue", "ultramarine", "ivory_black")
PAINTS = (*WATERCOLORS, "carbon")


def finite_layer(absorption, scattering, backing):
    """Reflectance of a finite two-flux layer, including repeated backing reflections.

    absorption and scattering are dimensionless optical depths. The caller
    supplies finite nonnegative depths and a reflectance in [0, 1].
    """
    k, s = np.broadcast_arrays(np.asarray(absorption, float), np.asarray(scattering, float))
    g = np.sqrt(k) * np.sqrt(k + 2 * s)
    t = np.divide(np.tanh(g), g, out=np.ones_like(g), where=g != 0)
    inv = 1 / (1 + (k + s) * t)
    # A pure scattering layer gives r = s/(1+s), tau = 1/(1+s).
    # Using exp(-g) also retains the Beer limit for optically deep layers.
    r = (s * t) * inv
    e = np.exp(-g)
    tau = (2 * e / (1 + e * e)) * inv
    denominator = 1 - r * backing
    returned = np.divide(backing * tau**2, denominator, out=np.zeros_like(denominator),
                         where=denominator > 0)
    return r + returned


@lru_cache(maxsize=1)
def _palette():
    table = np.genfromtxt(TABLES / "paint-depths.csv", delimiter=",", names=True, comments="#", skip_header=1)
    palette = {}
    for name in PAINTS:
        palette[name] = tuple(np.interp(WAVELENGTHS, table["nm"], table[f"{name}_{kind}"])
                              for kind in ("K", "S"))
    return palette


@lru_cache(maxsize=1)
def _colour_weights():
    # The weights file carries its own attribution and CC BY-SA 4.0 notice.
    return np.loadtxt(TABLES / "paint-d65-weights.csv", delimiter=",")[:, 1:]


def backing_curve(wavelength, offset, slope, violet, violet_centre, violet_width,
                  loss, loss_centre, loss_width):
    """Smooth backing approximation combining a visible slope and two violet bands."""
    positive = violet * np.exp(-.5 * ((wavelength - violet_centre) / violet_width)**2)
    negative = loss * np.exp(-.5 * ((wavelength - loss_centre) / loss_width)**2)
    return offset + slope * (wavelength - 550) / 100 + positive - negative


def paper_spectrum():
    """Return the project's smooth fit to the Hahnemühle swatch backing."""
    coefficients = np.loadtxt(TABLES / "paint-paper.csv", delimiter=",", ndmin=1)
    return backing_curve(WAVELENGTHS, *coefficients)


def dry_spectrum(loads_ug_mm2, *, substrate=None, mass_scale_ug_mm2=1.):
    """Render opaque-backed diffuse reflectance in 31 bands, 400 through 700 nm.

    A mapping of pigment names to areal load fields is one intimate mixture.
    A sequence of mappings denotes successive, optically distinct dry layers
    in bottom-to-top order. A scalar or a 31-band spectrum can specify the
    substrate. A spatial substrate field has shape (..., 31) or (..., 1).
    The nominal mass scale is the assumed areal loading at unit recipe fraction.
    """
    if not np.isscalar(mass_scale_ug_mm2) or not np.isfinite(mass_scale_ug_mm2) or mass_scale_ug_mm2 <= 0:
        raise ValueError("The mass scale must be a positive finite scalar in µg/mm²")
    backing = paper_spectrum() if substrate is None else np.asarray(substrate, dtype=float)
    if backing.ndim and backing.shape[-1] not in (1, len(WAVELENGTHS)):
        raise ValueError("Substrate needs one or 31 reflectance bands on its last axis")
    if not np.all(np.isfinite(backing)) or np.any((backing < 0) | (backing > 1)):
        raise ValueError("Substrate reflectance must be finite and in [0, 1]")
    backing = np.broadcast_to(backing, (*backing.shape[:-1], len(WAVELENGTHS)))
    layers = [loads_ug_mm2] if isinstance(loads_ug_mm2, Mapping) else loads_ug_mm2
    if not isinstance(layers, Sequence) or isinstance(layers, (str, bytes)):
        raise TypeError("Pass a paint-name mapping or a sequence of layers")
    for layer in layers:
        if not isinstance(layer, Mapping):
            raise TypeError("Each layer needs a paint-name mapping")
        absorption = 0.
        scattering = 0.
        for name, field in layer.items():
            if name not in PAINTS:
                raise ValueError(f"Unknown optical pigment {name!r}")
            amount = np.asarray(field, dtype=float)
            if not np.all(np.isfinite(amount)) or np.any(amount < 0):
                raise ValueError(f"Invalid areal loading for {name}")
            depth = (amount / mass_scale_ug_mm2)[..., np.newaxis]
            k, s = _palette()[name]
            absorption = absorption + depth * k
            scattering = scattering + depth * s
        if layer:
            backing = finite_layer(absorption, scattering, backing)
    return backing


def spectrum_srgb(reflectance):
    """Display a 31-band diffuse spectrum under D65 with the CIE 1931 2° observer."""
    spectra = np.asarray(reflectance, dtype=float)
    if spectra.ndim == 0 or spectra.shape[-1] != len(WAVELENGTHS):
        raise ValueError("Expected 31 bands on the last axis")
    if not np.all(np.isfinite(spectra)) or np.any((spectra < 0) | (spectra > 1 + 1e-12)):
        raise ValueError("Reflectance must be finite and in [0, 1]")
    # Normalised XYZ is relative to the perfect diffuser over the sampled
    # bands. Restore the standard sRGB D65 white before converting to RGB.
    xyz = (spectra @ _colour_weights()) * [0.9504559271, 1., 1.0890577508]
    xyz_to_rgb = np.array([[3.24096994, -1.53738318, -.49861076],
                           [-.96924364, 1.87596750, .04155506],
                           [.05563008, -.20397696, 1.05697151]])
    linear = np.clip(xyz @ xyz_to_rgb.T, 0, 1)
    encoded = np.where(linear <= .0031308, 12.92 * linear, 1.055 * linear**(1 / 2.4) - .055)
    return np.rint(255 * encoded).astype(np.uint8)


def render_srgb(loads_ug_mm2, *, substrate=None, mass_scale_ug_mm2=1.):
    """Return dry-equivalent sRGB pixels (uint8) for the supplied areal load maps."""
    return spectrum_srgb(dry_spectrum(loads_ug_mm2, substrate=substrate,
                                      mass_scale_ug_mm2=mass_scale_ug_mm2))
