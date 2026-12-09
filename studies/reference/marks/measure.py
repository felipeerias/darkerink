# SPDX-License-Identifier: MPL-2.0
"""Measure the whole-drop edge from Wu Fig. 1 and replay Madono Fig. 5."""
import argparse
import csv
import hashlib
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.optimize import minimize, minimize_scalar

PAPERS = {
    "wu": ("4b2951eb8acd19c799c27275fd6c6cecba88e3e8a44b0534971731ca04b26b68", 2),
    "madono": ("93a390643085f2fad0b442687415214d088bd3129f4bdfbc1551d1a23f43df61", 7),
}


def source_images(pdf, paper, directory):
    digest, page = PAPERS[paper]
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected {paper} PDF. See README for the source edition.")
    prefix = directory / paper
    subprocess.run(["pdfimages", "-f", str(page), "-l", str(page), "-png", str(pdf), str(prefix)],
                   check=True)
    return sorted(directory.glob(f"{paper}-*.png"))


def edges(image):
    # Coordinates in the 1451 x 1090 embedded image, half-open, origin at upper left.
    crops = [(353, 922, 483, 1061), (755, 930, 887, 1060), (1164, 933, 1297, 1061)]
    for paper, crop in zip(("Qianlong", "Bamboo", "Jingpi"), crops):
        gray = np.asarray(image.crop(crop).convert("L"))
        for threshold in (140, 155, 170, 185):
            mask = ndimage.binary_fill_holes(gray < threshold)
            row, col = ndimage.center_of_mass(mask)
            angles = np.radians(np.arange(360))
            radii = np.arange(0, 95, .25)
            rr = row + np.outer(np.sin(angles), radii)
            cc = col + np.outer(np.cos(angles), radii)
            inside = ndimage.map_coordinates(mask.astype(float), [rr, cc], order=1) > .5
            boundary = radii[np.argmin(inside, axis=1)]
            assert np.all(inside[:, 0]) and not np.any(inside[:, -1])
            residual = np.fft.rfft(boundary)
            residual[:3] = 0  # Remove mean radius, residual miscentring, ellipticity.
            roughness = np.std(np.fft.irfft(residual)) / np.mean(boundary)
            yield (paper, threshold, f"{roughness:.6f}")


def drawings(files):
    legend = np.asarray(Image.open(files[0]).convert("RGB"), dtype=float)[25]
    for index in range(6):
        # Last two columns of each row: physical reference and stroke order.
        reference = np.asarray(Image.open(files[7 + 7 * index]).convert("L"), dtype=float)
        rgb = np.asarray(Image.open(files[8 + 7 * index]).convert("RGB")).astype(int)
        coloured = np.ptp(rgb, axis=2) > 65
        # Each stroke has a frequent flat RGB swatch, with anti-aliasing at the edge.
        colours, counts = np.unique(rgb[coloured], axis=0, return_counts=True)
        palette = colours[counts >= 90]
        assert 5 <= len(palette) <= 20
        order = np.argmin(((palette[:, None, :] - legend) ** 2).sum(axis=2), axis=1)
        palette = palette[np.argsort(order)]
        label = np.argmin(((rgb[coloured, None, :] - palette) ** 2).sum(axis=2), axis=1)
        labels = np.zeros(coloured.shape, int)
        labels[coloured] = label + 1
        # Summed half-perimeters approximate total path length. Each end cap
        # adds a small bias. Absolute path length is unavailable at this resolution.
        distance = ndimage.distance_transform_edt(~coloured)
        overlaps = np.zeros(coloured.shape, int)
        length = 0.0
        for i in range(len(palette)):
            mark = labels == i + 1
            overlaps += ndimage.distance_transform_edt(~mark) <= 3
            # Four-direction Crofton perimeter, computed by counting transitions.
            padded = np.pad(mark, 1)
            axial = (padded[1:] != padded[:-1]).sum() + (padded[:, 1:] != padded[:, :-1]).sum()
            diag = ((padded[1:, 1:] != padded[:-1, :-1]).sum()
                    + (padded[1:, :-1] != padded[:-1, 1:]).sum())
            length += np.pi / 16 * (axial + diag / np.sqrt(2))
        # A single blank-paper intensity per photograph removes the paper cast.
        background = np.median(reference[distance > 25])
        darkness = np.clip(1 - reference / background, 0, 1)
        yield coloured, distance, overlaps >= 2, length, darkness, labels


def calibrate(drawing):
    coloured, distance, _, _, observed, labels = drawing
    # Constant tone and radius for the hard-edge baseline.
    def hard_fit(radius):
        inside = distance <= radius
        tone = float(np.mean(observed[inside]))
        return np.mean((tone * inside - observed) ** 2), radius, tone

    _, radius, tone = min(hard_fit(r) for r in np.arange(0, 8.25, .25))
    # The candidate transports unit deposits by a normalized Gaussian then maps
    # summed deposits to relative darkness using an exponential attenuation law.
    def soft_fit(sigma):
        density = ndimage.gaussian_filter(coloured.astype(float), sigma)
        def loss(optical_depth):
            return np.mean((-np.expm1(-optical_depth * density) - observed) ** 2)
        result = minimize_scalar(loss, method="bounded", bounds=(.01, 10))
        return result.fun, sigma, result.x

    _, sigma, optical_depth = min(soft_fit(s) for s in np.arange(.5, 10.5, .5))
    def fading_loss(parameters):
        depth, decay = parameters
        field = fading_deposit(labels, decay)
        density = ndimage.gaussian_filter(field, sigma)
        return np.mean((-np.expm1(-depth * density) - observed) ** 2)

    fading = minimize(fading_loss, [optical_depth, .05],
                      bounds=[(.01, 10), (0., 1.)], method="L-BFGS-B",
                      options={"ftol": 1e-13, "gtol": 1e-9})
    if not fading.success:
        raise ValueError(fading.message)
    return radius, tone, sigma, optical_depth, *fading.x


def fading_deposit(labels, decay):
    # One declining delivery factor per successive stroke, assuming no refill.
    field = np.zeros(labels.shape)
    inked = labels > 0
    field[inked] = np.exp(-decay * (labels[inked] - 1))
    return field


def drawing_metrics(image, reference, length, core, junction, threshold):
    dark = image >= threshold
    width = dark.sum() / length
    gaps = np.mean(ndimage.distance_transform_edt(~dark)[core] > 2.5)
    return width, 100*gaps, np.mean(image[junction]), np.sqrt(np.mean((image-reference)**2))


def snapshot(drawings_, params):
    radius, tone, sigma, optical_depth, initial_depth, decay = params
    for row, (trace, distance, junction, length, ref, labels) in enumerate(drawings_, start=1):
        dose = ndimage.gaussian_filter(trace.astype(float), sigma)
        assert abs(dose.sum() - trace.sum()) < 1e-7
        hard = tone * (distance <= radius)
        soft = -np.expm1(-optical_depth * dose)
        fading = fading_deposit(labels, decay)
        spread = ndimage.gaussian_filter(fading, sigma)
        assert abs(spread.sum() - fading.sum()) < 1e-7
        depleted = -np.expm1(-initial_depth * spread)
        core = ndimage.distance_transform_edt(trace) >= 2.5
        for threshold in (.10, .15, .20):
            for name, image in (("observed", ref), ("hard", hard), ("soft", soft),
                                ("depleted", depleted)):
                width, gaps, junction_tone, rmse = drawing_metrics(image, ref, length, core, junction, threshold)
                yield (row, threshold, name, f"{width:.5f}", f"{gaps:.5f}",
                       f"{junction_tone:.6f}", f"{rmse:.6f}")


def write_csv(path, headers, rows):
    with path.open("w") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(headers.split())
        writer.writerows(rows)


def brush_sizes(video, directory):
    digest = "590e9814c8fdfd3d32a76013ce09cd1f2c59b0b7c709ad45c71da7b93684c8ce"
    if hashlib.sha256(video.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected movie edition.")
    frame = directory / "practice.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "53", "-i", str(video),
                    "-frames:v", "1", "-threads", "1", str(frame)], check=True)
    image = Image.open(frame).convert("L")
    assert image.size == (1920, 1080)
    for brush, left in (("small", 514), ("medium", 966), ("large", 1418)):
        gray = np.asarray(image.crop((left, 312, left+454, 774)))
        background = np.median(gray)
        for threshold in (.10, .15, .20):
            count = int(np.sum(gray < (1-threshold) * background))
            yield (brush, threshold, count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wu", required=True, type=Path)
    parser.add_argument("--madono", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--video", type=Path, help="Optional authors' supplementary MP4")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        imgs = source_images(args.wu, "wu", Path(tmp))
        write_csv(args.out / "edge.csv", "paper threshold radial_residual_fraction",
                  edges(Image.open(imgs[0])))
        imgs = source_images(args.madono, "madono", Path(tmp))
        data = list(drawings(imgs))
        params = calibrate(data[0])
        print("Radius(px), darkness, sigma(px), fixed depth, initial depth, decay/stroke:", *params)
        write_csv(args.out / "drawings.csv",
                  "row threshold model width_px gap_percent junction_darkness image_rmse",
                  snapshot(data, params))
        if args.video:
            write_csv(args.out / "brush-sizes.csv", "brush threshold dark_area_px",
                      brush_sizes(args.video, Path(tmp)))


if __name__ == "__main__":
    main()
