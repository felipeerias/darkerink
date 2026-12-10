# SPDX-License-Identifier: MPL-2.0
"""Conservative finite-dose circular contact patches for a translating nozzle."""

from math import ceil, pi, sqrt

import numpy as np
from scipy.optimize import brentq


def disk_coverage(x_edges, y_edges, centre, radius):
    """Exact circle–cell intersection as cell-area fractions on a y>=0 half sheet."""
    # The mixed primitive is the signed area from (0, 0) to (x, y) inside
    # the disk. Its four corner values give each cell's overlap by subtraction.
    i = max(0, x_edges.searchsorted(centre - radius, side="right") - 1)
    j = min(len(x_edges) - 1, x_edges.searchsorted(centre + radius))
    n = min(len(y_edges) - 1, y_edges.searchsorted(radius))
    xs, ys = x_edges[i:j+1], y_edges[:n+1]
    offset = xs - centre
    x = np.minimum(np.abs(offset), radius)
    y = np.minimum(ys, radius)
    cut = np.sqrt(np.maximum(0., (radius-y)*(radius+y)))

    def primitive(u, height):
        # Integral from zero to u of sqrt(radius**2 - t**2) dt.
        return .5 * (u*height + radius**2 * np.arctan2(u, height))

    fx = primitive(x, np.sqrt(np.maximum(0., (radius-x)*(radius+x))))
    area = np.where(x[:, None] <= cut,
                    x[:, None]*y,
                    cut*y + fx[:, None] - primitive(cut, y))
    area *= np.sign(offset)[:, None]
    cells = np.diff(np.diff(area, axis=0), axis=1)
    fraction = np.clip(cells / (np.diff(xs)[:, None] * np.diff(ys)), 0., 1.)
    return (slice(i, j), slice(0, n)), fraction


def distribute_in_contact(water, coverage, room, dose):
    """Uniform areal dose, redirecting the excess from limited cells within the disk."""
    # Solve sum(a_i * min(level, h_i)) = dose for a common increment on
    # each covered area. This exactly recovers a prescribed uniform flux
    # in an unsaturated minimum disk when none of its cells limits intake.
    level = dose / coverage.sum()
    wet = coverage > 0.
    if np.any(room[wet] < level):
        # Each sorted room value is a breakpoint of the piecewise linear sum.
        heights, weights = room[wet], coverage[wet]
        index = np.argsort(heights)
        heights, weights = heights[index], weights[index]
        left_mass = np.r_[0., np.cumsum((weights*heights)[:-1])]
        remaining_area = np.cumsum(weights[::-1])[::-1]
        levels = (dose - left_mass) / remaining_area
        choices = np.flatnonzero(levels <= heights)
        level = levels[choices[0]] if len(choices) else heights[-1]
    water += coverage * np.minimum(room, level)


class CircularContact:
    """A minimum disk, optionally allowed to expand until a subdose fits.

    Each deposit samples a moving contact at subinterval midpoints. Adaptive
    deposition uses the cell-average headroom times the area of contact in
    that cell. The disk grows only when the minimum disk cannot accept the
    dose. In a confined domain the largest fully contained disk is filled
    first, and remaining water is delivered over the minimum disk.
    """

    def __init__(self, footprint_mm, target, adaptive):
        self.minimum_radius = footprint_mm / sqrt(pi)
        self.target = target
        self.adaptive = adaptive
        self.radius = self.minimum_radius
        self.max_radius = self.minimum_radius
        self.radius_mass_sum = 0.
        self.expanded_mass = 0.
        self.boundary_excess = 0.

    def deposit(self, line, start, end):
        if not line.rate_ug_s:
            return
        travel = line.speed_mm_s * (end-start)
        count = max(1, ceil(travel / (.5*min(self.minimum_radius, line.dx_mm))))
        mass = line.rate_ug_s*(end-start)/count
        for index in range(count):
            x = line.speed_mm_s*start + (index+.5)*travel/count
            self._add_disk(line, x, mass)

    def _add_disk(self, line, x, mass):
        r0 = self.minimum_radius
        initial, coverage = disk_coverage(line.x_edges_mm, line.y_edges_mm, x, r0)
        dose = mass / line._mass_per_cell
        water = line._water[initial]
        radius = r0
        if not self.adaptive:
            water += coverage * (dose / coverage.sum())
        else:
            room = np.maximum(0., self.target-water)
            available = np.sum(coverage*room)
            if dose <= available:
                distribute_in_contact(water, coverage, room, dose)
            else:
                limit = min(x - line.x_edges_mm[0], line.x_edges_mm[-1] - x, line.y_edges_mm[-1])

                def patch(r):
                    region, fraction = disk_coverage(line.x_edges_mm, line.y_edges_mm, x, r)
                    headroom = fraction * np.maximum(0., self.target - line._water[region])
                    return region, headroom, headroom.sum()

                # The previous radius is a useful upper-bound guess for a
                # translating steady source. Always rebuild the lower bracket.
                lower = r0
                upper = min(limit, max(r0*1.5, self.radius*1.05))
                region, headroom, capacity = patch(upper)
                while capacity < dose and upper < limit:
                    lower, upper = upper, min(limit, upper*1.5)
                    region, headroom, capacity = patch(upper)
                if capacity > dose and upper > lower:
                    # Keep an upper bracketing radius within radial tolerance,
                    # so the normalized mass cannot exceed local headroom.
                    tol = min(line.dx_mm, line.dy_mm)*1e-7
                    root = brentq(lambda r: patch(r)[2]-dose, lower, upper, xtol=tol)
                    candidate = min(upper, root+tol)
                    fine_region, fine_headroom, fine_capacity = patch(candidate)
                    if fine_capacity >= dose:
                        upper, region, headroom, capacity = candidate, fine_region, fine_headroom, fine_capacity
                radius = upper
                if capacity:
                    line._water[region] += headroom * min(1., dose/capacity)
                remainder = max(0., dose-capacity)
                if remainder:
                    water += coverage * (remainder / coverage.sum())
                    self.boundary_excess += remainder*line._mass_per_cell
        self.radius = radius
        self.max_radius = max(self.max_radius, radius)
        self.radius_mass_sum += radius*mass
        if radius > r0:
            self.expanded_mass += mass
