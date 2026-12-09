# SPDX-License-Identifier: MPL-2.0
"""Finite water/soot doses on Xuan, and clean water applied to a dry ink stroke."""

import argparse
from dataclasses import dataclass
import json
from math import cos, pi, radians, sqrt, tan

import numpy as np
from scipy import ndimage

from .paper_ink import InkSheet


@dataclass(frozen=True)
class Xuan:
    name: str
    water_angle_deg: float
    overlaps_per_mm: int
    area_cm2: float
    edge_percent: float


# Wu et al. §§3.1, 3.2, 3.5; edge measurements in studies/reference/marks/edge.csv.
PAPERS = (
    Xuan("Qianlong", 36.8, 77, 24.5, 1.9112),
    Xuan("Bamboo", 50.1, 52, 22.7, 2.2950),
    Xuan("Jingpi", 60.6, 40, 19.6, 2.4911),
)
WATER_UG = 50_000.
SOOT_UG = 500.  # 10 µg/µL; common assumed concentration (Wu gives no assay).
CAPACITY = 65.   # Assumed shared excess-water capacity, µg/mm².
DROP_MODES = ("sheet", "stationary_pool", "spreading_pool")
SOOT_EDGE = .025  # µg/mm²; modelled visible deposit criterion, not a measured optical law.
SEED = 41
FIT_DIFFUSIVITY = .20
FIT_SIGMA = .35


def coordinates(span_mm, spacing):
    if not (np.isfinite(spacing) and spacing > 0 and np.isfinite(span_mm) and span_mm > 0):
        raise ValueError("Domain span and grid spacing must be finite and positive")
    n = 2 * int(np.ceil(span_mm / (2 * spacing))) + 1
    centres = (np.arange(n) - n // 2) * spacing
    return np.meshgrid(centres, centres)


def disk_coverage(x, y, radius, spacing):
    """Cell averages of a circular source using 8×8 subpixels."""
    if not (np.isfinite(radius) and radius > 0 and np.isfinite(spacing) and spacing > 0):
        raise ValueError("Disk radius and grid spacing must be finite and positive")
    if x.shape != y.shape or x.ndim != 2 or not x.size:
        raise ValueError("Expected matching nonempty two-dimensional coordinate grids")
    room = np.min([-x.min(), x.max(), -y.min(), y.max()]) + spacing / 2
    if not np.isfinite(room) or radius > room:
        raise ValueError("Domain is too small to contain the complete source disk")
    offsets = ((np.arange(8) + .5) / 8 - .5) * spacing
    out = np.zeros_like(x)
    for ox in offsets:
        for oy in offsets:
            out += (x + ox)**2 + (y + oy)**2 <= radius**2
    if not out.any():
        raise ValueError("Source disk has no quadrature samples; use finer grid spacing")
    return out / 64


def drop_load(x, y, paper, mode, spacing):
    if mode == "sheet":
        # Common capacity, minimal filled disk. Adjust at its edge so that all
        # water fits in the paper at t=0 even on a discrete mesh.
        r = sqrt(WATER_UG / (pi * CAPACITY))
        # Over a regular mesh, expanding by half a subpixel diagonal includes
        # every subpixel intersecting the original disk. Three h/32 increments
        # exceed that distance for 8×8 quadrature.
        for _ in range(4):
            weights = disk_coverage(x, y, r, spacing)
            if weights.sum() * spacing**2 * CAPACITY >= WATER_UG:
                break
            r += spacing / 32
        else:
            raise ValueError("Sampled disk has insufficient pore capacity for the water dose")
    elif mode in ("stationary_pool", "spreading_pool"):
        if not 0 < paper.water_angle_deg < 180:
            raise ValueError("A finite spherical cap requires a contact angle between 0 and 180 degrees")
        tangent = tan(radians(paper.water_angle_deg) / 2)
        r = (6 * 50 / (pi * tangent * (3 + tangent**2)))**(1 / 3)
        weights = disk_coverage(x, y, r, spacing)
    else:
        raise ValueError(f"Unknown drop treatment {mode!r}")
    return weights * (WATER_UG / (weights.sum() * spacing**2))


def conductivity_field(x, y, paper, sigma, seed):
    """Continuous shared random field, sampled in mm; paired across papers and grids."""
    if sigma == 0:
        return 1.
    rng = np.random.default_rng(seed)
    directions = rng.uniform(0, 2 * pi, 40)
    wavelengths = rng.uniform(3., 12., 40)
    phases = rng.uniform(0, 2 * pi, 40)
    field = np.zeros_like(x)
    for direction, wavelength, phase in zip(directions, wavelengths, phases):
        along = x * np.cos(direction) + y * np.sin(direction)
        field += np.cos(2 * pi * along / wavelength + phase)
    field = (field - field.mean()) / field.std()
    # Independent-channel averaging is a hypothesis; overlap counts are from SEM.
    factor = np.exp(field * sigma * sqrt(PAPERS[0].overlaps_per_mm / paper.overlaps_per_mm))
    return factor / factor.mean()


def stain_shape(field, spacing, level=SOOT_EDGE):
    mask = ndimage.binary_fill_holes(field >= level)
    if not mask.any():
        return 0., 0.
    if np.any(mask[[0, -1], :]) or np.any(mask[:, [0, -1]]):
        raise ValueError("Stain meets the outer boundary")
    row, col = ndimage.center_of_mass(mask)
    angles = np.radians(np.arange(360))
    radii = np.arange(0, np.hypot(*mask.shape), .25)
    rr = row + np.outer(np.sin(angles), radii)
    cc = col + np.outer(np.cos(angles), radii)
    inside = ndimage.map_coordinates(mask.astype(float), [rr, cc], order=1) > .5
    if not np.all(inside[:, 0]):
        raise ValueError("Expected a single stain enclosing its centroid")
    boundary = radii[np.argmin(inside, axis=1)]
    harmonics = np.fft.rfft(boundary)
    harmonics[:3] = 0
    edge_percent = 100 * np.std(np.fft.irfft(harmonics)) / boundary.mean()
    return np.count_nonzero(mask) * spacing**2 / 100, edge_percent


def dry(sheet, dt, spacing, deadline=6000):
    peak_boundary = 0.
    while np.any(sheet.water > 1.e-10):
        if sheet.time_s >= deadline:
            raise RuntimeError("Droplet still wet at the selected simulation deadline")
        sheet.step(min(dt, deadline - sheet.time_s))
        peak_boundary = max(peak_boundary, sheet.water[[0, -1], :].max(),
                            sheet.water[:, [0, -1]].max())
    return float(sheet.water.sum() * spacing**2), float(peak_boundary)


def run_drop(paper, mode, *, spacing=.6, diffusivity=FIT_DIFFUSIVITY, sigma=FIT_SIGMA, seed=SEED, dt=5.,
             span_mm=80.):
    x, y = coordinates(span_mm, spacing)
    water = drop_load(x, y, paper, mode, spacing)
    ratio = cos(radians(paper.water_angle_deg)) / cos(radians(PAPERS[0].water_angle_deg))
    sheet = InkSheet(shape=x.shape, spacing_mm=spacing, capacity_ug_mm2=CAPACITY,
                     diffusivity_mm2_s=diffusivity * ratio,
                     surface_diffusivity_mm2_s=2. if mode == "spreading_pool" else 0.,
                     mobility=conductivity_field(x, y, paper, sigma, seed),
                     evaporation_ug_mm2_s=.04, capture_per_s=.00025, release_per_s=0.)
    sheet.add(water=water, mobile=water * (SOOT_UG / WATER_UG))
    remaining, peak_boundary = dry(sheet, dt, spacing)
    area, roughness = stain_shape(sheet.deposited, spacing)
    return sheet.deposited.copy(), {
        "paper": paper.name, "mode": mode, "area_cm2": area,
        "error_cm2": area - paper.area_cm2, "edge_percent": roughness,
        "edge_error_pp": roughness - paper.edge_percent, "dry_time_s": sheet.time_s,
        "peak_boundary_water_ug_mm2": peak_boundary,
        "water_remaining_ug": remaining, **sheet.balance(),
    }


def rewet(*, release_per_s, frame_times, spacing=.3, water_ug=4000., dt=2.):
    frame_times = np.asarray(frame_times, dtype=float)
    if (frame_times.ndim != 1 or not len(frame_times) or not np.all(np.isfinite(frame_times))
            or frame_times[0] < 0 or np.any(np.diff(frame_times) < 0)):
        raise ValueError("Expected a nonempty sequence of increasing, finite, nonnegative frame times")
    x, y = coordinates(36., spacing)
    # Capsule-shaped dry reference stroke, with a water drop at its upper tip.
    distance = np.hypot(x, y - np.clip(y, -6., 1.5))
    mark = 3. * np.clip((1.1 + spacing / 2 - distance) / spacing, 0, 1)
    support = mark > 0
    added = disk_coverage(x, y - 2., 1.4, spacing)
    added *= water_ug / (added.sum() * spacing**2)
    sheet = InkSheet(shape=x.shape, spacing_mm=spacing, capacity_ug_mm2=CAPACITY,
                     diffusivity_mm2_s=.15, surface_diffusivity_mm2_s=.6, mobility=1.,
                     evaporation_ug_mm2_s=.06, capture_per_s=.002, release_per_s=release_per_s)
    sheet.add(deposited=mark)
    initial = float(mark.sum() * spacing**2)
    snapshots = []
    peak_boundary = 0.
    sheet.add(water=added)
    for end in frame_times:
        while end - sheet.time_s > 1.e-9:
            sheet.step(min(dt, end - sheet.time_s))
            peak_boundary = max(peak_boundary, sheet.water[[0, -1], :].max(),
                                sheet.water[:, [0, -1]].max())
        colour = sheet.mobile + sheet.deposited
        snapshots.append((sheet.water.copy(), colour.copy()))
    outside = float(np.sum(colour[~support]) * spacing**2)
    wet_halo = max(np.count_nonzero((w > 1.) & ~support) for w, _ in snapshots) * spacing**2
    return snapshots, mark, {
        "release_per_s": release_per_s, "time_s": sheet.time_s, "outside_ug": outside,
        "outside_fraction": outside / initial, "visible_outside_mm2":
            np.count_nonzero((colour >= SOOT_EDGE) & ~support) * spacing**2,
        "maximum_water_halo_mm2_at_samples": wet_halo,
        "peak_boundary_water_ug_mm2": peak_boundary,
        "remaining_water_ug": float(sheet.water.sum() * spacing**2), **sheet.balance(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spacing", type=float, default=.6)
    parser.add_argument("--diffusivity", type=float, default=FIT_DIFFUSIVITY)
    parser.add_argument("--sigma", type=float, default=FIT_SIGMA)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--dt", type=float, default=5.)
    parser.add_argument("--mode", choices=DROP_MODES, default="spreading_pool")
    parser.add_argument("--paper", choices=[p.name for p in PAPERS], default="Qianlong")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--suite", action="store_true", help="run the nine drop and two rewet comparisons")
    action.add_argument("--calibrate", action="store_true", help="repeat the Qianlong-only local grid comparison")
    args = parser.parse_args()
    options = dict(spacing=args.spacing, diffusivity=args.diffusivity,
                   sigma=args.sigma, seed=args.seed, dt=args.dt)
    if args.suite:
        drops = [run_drop(p, mode, **options)[1] for p in PAPERS for mode in DROP_MODES]
        rewets = {ink: rewet(release_per_s=k, frame_times=np.arange(0, 1201, 20))[2]
                  for ink, k in (("CM", .02), ("CG", 0.))}
        print(json.dumps({"drops": drops, "rewetting": rewets}, indent=2))
    elif args.calibrate:
        scores = []
        for diffusivity in (.19, .20, .21):
            for sigma in (.30, .35, .40):
                chosen = dict(options, diffusivity=diffusivity, sigma=sigma)
                _, row = run_drop(PAPERS[0], "spreading_pool", **chosen)
                score = (row["error_cm2"] / .5)**2 + (row["edge_error_pp"] / .2)**2
                scores.append(dict(diffusivity=diffusivity, sigma=sigma, loss=score, **row))
        print(json.dumps(sorted(scores, key=lambda s: s["loss"]), indent=2))
    else:
        _, row = run_drop(next(p for p in PAPERS if p.name == args.paper), args.mode, **options)
        print(json.dumps(row, indent=2))
