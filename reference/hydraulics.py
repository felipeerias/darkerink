# SPDX-License-Identifier: MPL-2.0
"""Analytical and measured-curve Kirchhoff potentials for water transport."""

import numpy as np
from scipy.special import exprel


class VanGenuchtenMualem:
    """Integral of relative permeability over dimensionless suction.

    For effective saturation S and dimensionless suction h = |p| / p_scale,
    S(h) = (1 + h**n)**(-m), with m = 1 - 1/n. The returned potential
    increases from zero as the paper wets. WaterStrip supplies the dimensional
    prefactor k_sat * p_scale / (viscosity * accessible pore fraction).
    """

    def __init__(self, *, n, connectivity, nodes=4097):
        if not np.isfinite(n) or n <= 1 or not np.isfinite(connectivity) or connectivity < 0:
            raise ValueError("Expected van Genuchten n > 1 and nonnegative pore connectivity")
        if isinstance(nodes, bool) or not isinstance(nodes, int) or nodes < 3:
            raise ValueError("Expected at least three lookup nodes")
        m = 1 - 1 / n
        # Map h in [0, infinity) onto t in [0, 1]. Integrating in suction
        # avoids differentiating the singular pressure curve at full saturation.
        t = np.linspace(0., 1., nodes)
        h = t[1:-1] / (1 - t[1:-1])
        log_hn = n * np.log(h)
        s = np.exp(-m * np.logaddexp(0., log_hn))
        # 1 - (h**n / (1 + h**n))**m, retaining precision in dry cells.
        mobile = -np.expm1(-m * np.logaddexp(0., -log_hn))
        integrand = np.r_[1., s**connectivity * mobile**2 / (1 - t[1:-1])**2, 0.]
        # Integrate from the dry end to retain tiny positive dry-end potentials.
        areas = .5 * (integrand[1:] + integrand[:-1]) * np.diff(t)
        self._saturation = np.r_[0., s[::-1], 1.]
        self._potential = np.r_[0., np.cumsum(areas[::-1])]

    def __call__(self, saturation):
        return np.interp(saturation, self._saturation, self._potential)


class CurvePotential:
    """Exact integral of log-linear permeability times piecewise-linear suction drop."""

    def __init__(self, pressure_s, suction_kpa, permeability_s, permeability_m2):
        pressure_s, suction_kpa, permeability_s, permeability_m2 = (
            np.asarray(values, dtype=float) for values in
            (pressure_s, suction_kpa, permeability_s, permeability_m2))
        for s, values in ((pressure_s, suction_kpa), (permeability_s, permeability_m2)):
            if (s.ndim != 1 or s.size < 2 or s.shape != values.shape
                    or not np.all(np.isfinite(s)) or not np.all(np.isfinite(values))
                    or s[0] != 0 or s[-1] != 1 or np.any(np.diff(s) <= 0)):
                raise ValueError("Expected a finite curve with increasing saturation from 0 to 1")
        if np.any(np.diff(suction_kpa) > 0) or np.any(permeability_m2 <= 0):
            raise ValueError("Expected decreasing suction and positive permeability")

        # Across each merged interval dP/dS is constant and k(S) is exponential.
        self._s = np.union1d(pressure_s, permeability_s)
        self._width = np.diff(self._s)
        pressure_drop = -np.diff(np.interp(self._s, pressure_s, suction_kpa))
        log_k = np.interp(self._s, permeability_s, np.log(permeability_m2))
        self._log_ratio = np.diff(log_k)
        self._area_factor = pressure_drop * np.exp(log_k[:-1])
        self._area = np.r_[0., np.cumsum(self._area_factor * exprel(self._log_ratio))]
        self.integral_kpa_m2 = float(self._area[-1])
        if self.integral_kpa_m2 <= 0:
            raise ValueError("Expected a positive integrated transport potential")

    def __call__(self, saturation):
        # Normalize the Kirchhoff potential so the dimensional scale in Paper
        # is precisely the integral from dry to saturated, in mm²/s.
        s = np.clip(saturation, 0., 1.)
        i = np.clip(np.searchsorted(self._s, s, side="right") - 1, 0, len(self._width) - 1)
        f = (s - self._s[i]) / self._width[i]
        partial = self._area_factor[i] * f * exprel(f * self._log_ratio[i])
        return (self._area[i] + partial) / self.integral_kpa_m2

    def tabulate(self, nodes):
        # Include all slope changes even when they fall between lookup nodes.
        s = np.union1d(np.linspace(0., 1., nodes), self._s)
        phi = self(s)
        return lambda values: np.interp(values, s, phi)
