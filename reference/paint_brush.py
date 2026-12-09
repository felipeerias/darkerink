# SPDX-License-Identifier: MPL-2.0
"""Finite brush reservoir and a moving parabolic contact on a cell-centred sheet."""

from dataclasses import dataclass
from math import ceil, expm1, hypot, isfinite, pi, sqrt

import numpy as np

from .brush_movements import apply_movements


# Illustrative compliance length used by the reference paper-tooth scenes.
DRY_CONTACT_SCALE_UM = 20.


def footprint_mm(depth_mm):
    """Width, maximum lag of the flat root, and longitudinal drag, all in mm.

    Wang width and offset and the dimensioned Chen drag curve have separate
    fits. Coefficients are frozen at the non-reserved depths of the marks study.
    """
    if not isfinite(depth_mm) or not 0 <= depth_mm <= 15:
        raise ValueError("Contact depth must be between 0 and 15 mm")
    if depth_mm == 0:
        return 0., 0., 0.
    width = max(0., 1.1645319534289584 * depth_mm - .16524925217401618)
    offset = max(0., (-.023980101036731753 * depth_mm + .5861647975332814) * depth_mm - .09424608162762554)
    drag = 1.286284194528875 * depth_mm + .6663590968302217
    return width, offset, drag


def _path_knots(points):
    knots = np.asarray(points, dtype=float)
    if (knots.ndim != 2 or knots.shape[1] != 4 or len(knots) < 2 or
            not np.isfinite(knots).all() or knots[0, 0] < 0 or np.any(np.diff(knots[:, 0]) <= 0)):
        raise ValueError("Expected at least two finite (time, x, y, depth) rows with increasing nonnegative times")
    if np.any((knots[:, 3] < 0) | (knots[:, 3] > 15)):
        raise ValueError("Contact depth must be between 0 and 15 mm")
    # Midpoints on the same linear time-parametrised segment define exactly
    # the same path. Remove them so quadrature is invariant to redundant input.
    velocity = np.diff(knots[:, 1:], axis=0) / np.diff(knots[:, 0])[:, None]
    turns = ~np.isclose(velocity[1:], velocity[:-1], rtol=1.e-12, atol=1.e-12).all(axis=1)
    return knots[np.r_[True, turns, True]]


@dataclass
class _Contact:
    start: float
    end: float
    root: np.ndarray
    tail: np.ndarray
    width: float
    drag: float
    release_per_s: float
    extension: float


def _contacts(knots, spacing, transfer_length, dwell_speed, turning_contact=False):
    previous_anchor = None
    tail = np.array([-1., 0.])  # A stationary first touch uses the +x writing orientation.
    for start, end in zip(knots[:-1], knots[1:]):
        dt = end[0] - start[0]
        delta = end[1:3] - start[1:3]
        length = hypot(*delta)
        if start[3] == 0.:
            previous_anchor = None
            if end[3] == 0.:
                continue
        if length and previous_anchor is None:
            tail = -delta / length
        # A short spatial step tracks bends and load-dependent partial contact.
        # Limiting the dose increment also resolves gradual loss during a dwell.
        count = max(1, ceil(length / (.4 * spacing)), ceil(abs(end[3]-start[3]) / .25),
                    ceil((length + dwell_speed * dt) / (.025 * transfer_length)))
        for i in range(count):
            p = (i + .5) / count
            handle = start[1:3] + p * delta
            depth = start[3] + p * (end[3] - start[3])
            width, offset, drag = footprint_mm(depth)
            if width == 0.:
                previous_anchor = None
                continue
            # The existing Wang construction tracks the front edge. For a
            # changing outline we track its area centroid as a proxy for the
            # centre of force in Karimov et al. (2024), sections 2.2–2.3.
            reach = offset + .4*drag if turning_contact else offset
            if previous_anchor is None:
                if length:
                    tail = -delta / length
                lag = 0. if turning_contact else reach
            else:
                vector = previous_anchor - handle
                distance = hypot(*vector)
                if distance > 1.e-12:
                    tail = vector / distance
                lag = min(reach, distance)
            # Inside the taut radius, the anchor stays on the same paper point.
            previous_anchor = handle + lag * tail
            root = previous_anchor
            extension = 1.
            if turning_contact:
                extension = lag / reach
                slack = 1. - extension
                drag = slack*width + extension*drag
                # Area and longitudinal centroid of the two unit outlines:
                # circle (pi/4, 1/2), trailing parabola (2/3, 2/5).
                centroid = (slack*pi/8. + extension*4./15.) / (slack*pi/4. + extension*2./3.)
                root = previous_anchor - centroid*drag*tail
            release = (length / dt + dwell_speed) * (width / 6.) / transfer_length
            yield _Contact(start[0] + dt * i / count,
                           end[0] if i == count-1 else start[0] + dt * (i+1) / count,
                           root, tail, width, drag, release, extension)


def _contact_weights(contact, shape, spacing, paper_contact, relief, fill):
    # Sample equal areas of a parabolic footprint with extent u from the flat
    # root to the tip. A cross-section has width W sqrt(1-u). The inverse
    # area CDF maps uniformly spaced samples to u = 1 - (1-q)^(2/3).
    nu = max(4, ceil(4 * contact.drag / spacing))
    # Symmetric pairs give each half exactly equal weight, including an
    # edge that lies directly on the brush's longitudinal symmetry line.
    nv = max(4, 2 * ceil(2 * contact.width / spacing))
    u = 1 - (1 - (np.arange(nu) + .5) / nu) ** (2./3.)
    along = contact.drag * u[:, None]
    strip_width = contact.width * np.sqrt(1-u)
    sample_weights = None
    if contact.extension < 1.:
        # Interpolate the transverse sections of the round upright and taut
        # prints. Reweight the parabolic sample strips by their new areas
        # before clipping against the page. The total on-sheet dose still
        # follows the same supply law. Normalise the widest section to W.
        taut, slack = contact.extension, 1. - contact.extension
        strip_scale = taut + slack*2.*np.sqrt(u)
        widest_sqrt_u = 4.*slack / (sqrt(taut*taut + 32.*slack*slack) + taut)
        widest = sqrt(1. - widest_sqrt_u**2) * (taut + slack*2.*widest_sqrt_u)
        strip_width *= strip_scale / widest
        sample_weights = np.broadcast_to((strip_scale / strip_scale.mean())[:, None], (nu, nv))
    across = strip_width[:, None] * ((np.arange(nv) + .5) / nv - .5)
    x = contact.root[0] + contact.tail[0] * along - contact.tail[1] * across
    y = contact.root[1] + contact.tail[1] * along + contact.tail[0] * across
    inside = (x >= 0) & (y >= 0) & (x < shape[1]*spacing) & (y < shape[0]*spacing)
    if not np.any(inside):
        return None
    cols = np.floor(x[inside] / spacing).astype(int)
    rows = np.floor(y[inside] / spacing).astype(int)
    y0, y1 = rows.min(), rows.max()+1
    x0, x1 = cols.min(), cols.max()+1
    region = np.s_[y0:y1, x0:x1]
    locations = (rows-y0) * (x1-x0) + cols-x0
    weights = np.bincount(locations, weights=None if sample_weights is None else sample_weights[inside],
                          minlength=(y1-y0)*(x1-x0)).reshape(y1-y0, x1-x0) / (nu*nv)
    if paper_contact is not None or relief is not None:
        # The tuft follows the mean support height under its moving footprint.
        # A shallow hollow reduces the wetted share of the contact continuously.
        offset = 0. if paper_contact is None else paper_contact[region] - .5
        if relief is not None:
            heights = relief[region]
            support = np.sum(weights*heights) / weights.sum()
            offset = offset + (heights - support)
        if fill > 0.:
            # At neutral height, the wet share equals the remaining fill. Its
            # sensitivity to relief increases as the liquid supply runs down.
            weights *= np.clip(fill*fill + (1.-fill)*offset, 0., fill) / fill
        else:
            weights.fill(0.)
    return region, weights


class BrushStroke:
    """Drive one piecewise-linear handle path with finite initial water and pigments.

    Input rows contain (seconds, x mm, y mm, depth mm). Cell [i,j] spans
    [j*h,(j+1)*h) by [i*h,(i+1)*h). The return from advance_to is the dose
    since the last call, in µg/mm² of water and each named-by-index pigment.
    Truncated footprints only transfer through contact inside the sheet.
    Supply elevation_um to resolve partial wet contact on a physical surface.
    paper_contact optionally adds a fine contact rank (0 to 1, neutral at .5).
    turning_contact blends from a round upright print to the measured dragged
    footprint as the tuft takes up slack. movements scores optional timed gestures.
    """
    def __init__(self, shape, spacing_mm, points, *, water_ug, pigment_ug,
                 transfer_length_mm=25., dwell_speed_mm_s=1., full_water_ug=None,
                 paper_contact=None, elevation_um=None, dry_contact_scale_um=DRY_CONTACT_SCALE_UM,
                 turning_contact=False, movements=()):
        if len(shape) != 2 or any(not isinstance(n, (int, np.integer)) or n < 1 for n in shape):
            raise ValueError("Expected a nonempty 2-D sheet shape")
        self.shape = tuple(shape)
        if not isfinite(spacing_mm) or spacing_mm <= 0:
            raise ValueError("Spacing must be finite and positive")
        if not isfinite(transfer_length_mm) or transfer_length_mm <= 0:
            raise ValueError("Transfer length must be finite and positive")
        if not isfinite(dwell_speed_mm_s) or dwell_speed_mm_s < 0:
            raise ValueError("Dwell speed must be finite and nonnegative")
        if not isfinite(water_ug) or water_ug < 0.:
            raise ValueError("Initial water must be finite and nonnegative")
        pigments = np.asarray(pigment_ug, dtype=float)
        if pigments.ndim != 1 or not np.isfinite(pigments).all() or np.any(pigments < 0):
            raise ValueError("Expected a nonnegative finite vector of initial pigment masses")
        if water_ug == 0. and np.any(pigments):
            raise ValueError("The brush requires water to deliver pigment")
        full = full_water_ug
        if full is None:
            full = water_ug if water_ug > 0. else 1.
        if not isfinite(full) or full <= 0 or full < water_ug:
            raise ValueError("Full water capacity must be positive and cover the initial load")
        self._paper_contact = None
        if paper_contact is not None:
            field = np.asarray(paper_contact, dtype=float)
            if field.shape != self.shape or not np.isfinite(field).all() or np.any((field < 0) | (field > 1)):
                raise ValueError("Contact heights must match the sheet and lie in [0,1]")
            self._paper_contact = field.copy()
        if not isfinite(dry_contact_scale_um) or dry_contact_scale_um <= 0.:
            raise ValueError("Dry-brush compliance scale must be positive and finite")
        self._relief = None
        if elevation_um is not None:
            if np.iscomplexobj(elevation_um):
                raise ValueError("Brush elevation must be real")
            height = np.asarray(elevation_um, dtype=float)
            if height.shape not in ((), self.shape) or not np.isfinite(height).all():
                raise ValueError("Brush elevation must be finite and scalar or sheet-sized")
            # Remove the arbitrary height datum before taking local averages.
            relative = (height - height.flat[0]) / dry_contact_scale_um
            self._relief = np.broadcast_to(relative, self.shape)
        self.spacing_mm = spacing_mm
        self._initial_water = float(water_ug)
        self._initial_pigment = pigments.copy()
        self._initial_fill = water_ug / full
        self._fraction = 1.
        self.time_s = 0.
        if not isinstance(turning_contact, (bool, np.bool_)):
            raise ValueError("turning_contact must be boolean")
        knots = _path_knots(points)
        executed = apply_movements(knots, movements)
        if executed is not knots:
            # Equivalent explicit and gesture-authored paths use the same quadrature.
            knots = _path_knots(executed)
        self.handle_points = knots.copy()
        self.handle_points.setflags(write=False)
        self.start_s, self.end_s = knots[0, 0], knots[-1, 0]
        self._contacts = iter(_contacts(knots, spacing_mm, transfer_length_mm, dwell_speed_mm_s,
                                        turning_contact))
        self._current = next(self._contacts, None)
        self._active = None
        self._weighted = False
        self._last_contact = None

    @property
    def contact_footprint(self):
        """Last integrated contact at the current time, or None in air.

        Returns the leading edge (x,y in mm), trailing unit direction, width
        and longitudinal extent in mm. The rear edge is root + drag * direction.
        In a circular upright print the direction is arbitrary. Each contact
        samples one quadrature interval of the same sweep that deposits paint.
        """
        c = self._last_contact
        if c is None or self.time_s > c.end or self.time_s >= self.end_s:
            return None
        return c.root.copy(), c.tail.copy(), c.width, c.drag

    @property
    def remaining_water_ug(self):
        return self._initial_water * self._fraction

    @property
    def remaining_pigment_ug(self):
        return self._initial_pigment * self._fraction

    def advance_to(self, time_s):
        """Integrate the finite brush between successive absolute physical times."""
        if not isfinite(time_s) or time_s < self.time_s:
            raise ValueError("Brush time must be finite and nondecreasing")
        fraction_map = np.zeros(self.shape)
        while self._current is not None and self._current.start < time_s:
            contact = self._current
            duration = min(time_s, contact.end) - max(self.time_s, contact.start)
            if duration > 0.:
                self._last_contact = contact
            if not self._weighted:
                self._active = _contact_weights(contact, self.shape, self.spacing_mm,
                                                self._paper_contact, self._relief,
                                                self._initial_fill * self._fraction)
                self._weighted = True
            if self._active is not None and duration > 0:
                region, weights = self._active
                coverage = weights.sum()
                if coverage > 0:
                    loss = self._fraction * -expm1(-contact.release_per_s * duration * coverage)
                    fraction_map[region] += (loss / coverage) * weights
                    self._fraction -= loss
            if time_s < contact.end:
                break
            self._current = next(self._contacts, None)
            self._weighted = False
        self.time_s = time_s
        fraction_map /= self.spacing_mm**2
        return self._initial_water * fraction_map, self._initial_pigment[:, None, None] * fraction_map
