# SPDX-License-Identifier: MPL-2.0
"""Measure a dry strip scan using the Uchiyama–Yamauchi method."""

import argparse
import json
import operator
from pathlib import Path
import tomllib

import numpy as np
from PIL import Image
from scipy import ndimage


with Path(__file__).with_name("observations.toml").open("rb") as source:
    STUDY = tomllib.load(source)
METHOD = STUDY["image_method"]
PREPARATION_KEYS = {"Stock": "stock", "Twentyfold dilution": "diluted"}
CONDITIONS = {
    PREPARATION_KEYS[c["preparation"]]: c for c in STUDY["conditions"]
}
EIGHT_NEIGHBOURS = np.ones((3, 3), dtype=bool)
FOUR_NEIGHBOURS = ndimage.generate_binary_structure(2, 1)


def _luminance(image):
    if image.dtype != np.uint8:
        raise ValueError("Expected 8-bit scan samples (uint8).")
    if image.ndim == 2:
        return image
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected a grayscale image or three RGB channels.")
    # Use the published five-decimal coefficients. Round once to the nearest
    # scan level (half levels round up), including at the threshold itself.
    weights = np.rint(np.array(METHOD["luminance_rgb_weights"]) * 100000).astype(np.int32)
    return ((image @ weights + 50000) // 100000).astype(np.uint8)


def _connected_stain(gray, threshold):
    """The last unimmersed row borders a virtual ink reservoir."""
    eligible = gray <= threshold
    seeds = np.zeros_like(eligible)
    seeds[-1] = eligible[-1]
    return ndimage.binary_propagation(seeds, EIGHT_NEIGHBOURS, mask=eligible)


def _rise(stain, pitch):
    # Distances run between pixel boundaries. A single stained row just
    # above the immersion line reaches a height of one scan pixel.
    rows = np.flatnonzero(stain.any(axis=1))
    if not rows.size:
        return "empty", 0.0, None
    distance = (stain.shape[0] - int(rows[0])) * pitch
    if rows[0] == 0:
        return "clipped", None, distance
    return "ok", distance, None


def _leading_contour(stain):
    # Pair eight-connected ink with four-connected exterior paper. Seeding
    # only from the dry end excludes cavities. Counting ink pixels bordering
    # that exterior includes vertical steps without tracing the crop margins.
    seeds = np.zeros_like(stain)
    seeds[0] = ~stain[0]
    exterior = ndimage.binary_propagation(seeds, FOUR_NEIGHBOURS, mask=~stain)
    return stain & ndimage.binary_dilation(exterior, FOUR_NEIGHBOURS)


def _box_fit(contour, crop_left, image_height):
    side = METHOD["box_window_side_px"]
    left = (contour.shape[1] - side) // 2
    rows, columns = np.nonzero(contour[:, left:left + side])
    if not rows.size:
        return None, {"status": "empty_window"}
    first, last = int(rows.min()), int(rows.max())
    if last - first + 1 > side:
        return None, {"status": "contour_taller_than_window"}

    # The articles specify the window size but leave its placement open.
    # Center it on the front's vertical extent and keep it inside the scan.
    top = max(0, min((first + last + 1 - side) // 2, image_height - side))
    counts = {}
    for size in (1, 2, 4, 8, 16, 32, 64, 128):
        box_ids = ((rows - top) // size) * (side // size) + columns // size
        counts[size] = int(np.unique(box_ids).size)

    info = {
        "window_xy": [crop_left + left, top],
        "counts": {str(size): count for size, count in counts.items()},
        "status": "insufficient_scales",
    }
    dimension = None
    for low, high in METHOD["box_fit_ranges_px"]:
        sizes = [size for size in counts if low <= size <= high]
        x = np.log2(sizes)
        y = np.log2([counts[size] for size in sizes])
        x -= x.mean()
        y -= y.mean()
        if not y.any():  # Constant occupied-box counts have no correlation.
            continue
        covariance = x @ y
        correlation = float(np.clip(covariance / (np.linalg.norm(x) * np.linalg.norm(y)), -1, 1))
        # Exact ties keep the first published interval. Allow for roundoff
        # when two algebraically identical fits use different interval sizes.
        if dimension is None or correlation < info["correlation"] - 8 * np.finfo(float).eps:
            dimension = float(-covariance / (x @ x))
            info.update(status="ok", range_px=[low, high], correlation=correlation)
    return dimension, info


def measure_strip(image, baseline_y, condition):
    """Measure one 8-bit L or RGB strip at the published scan scale.

    Coordinates start at the top left. baseline_y is the first immersed row,
    which may lie just beyond the bottom of an already trimmed scan. Rise is
    measured upwards from that row boundary. An empty stain has zero rise.
    A faint fringe needs a visible dark front. Both empty gives zero fringe.
    A stain reaching the top supplies only a lower bound for its maximum.
    """
    image = np.asarray(image)
    if image.ndim not in (2, 3):
        raise ValueError("Expected a two-dimensional grayscale or RGB strip image.")
    height, width = image.shape[:2]
    crop_width = METHOD["cropped_strip_width_px"]
    if width < crop_width or height < METHOD["box_window_side_px"]:
        raise ValueError(f"Scan must be at least {crop_width} pixels wide and "
                         f"{METHOD['box_window_side_px']} pixels high at the study scale.")
    if isinstance(baseline_y, (bool, np.bool_)):
        raise ValueError("baseline_y must be an integer row index.")
    try:
        baseline_y = operator.index(baseline_y)
    except TypeError as error:
        raise ValueError("baseline_y must be an integer row index.") from error
    if not 1 <= baseline_y <= height:
        raise ValueError(f"baseline_y must be between 1 and the scan height ({height}).")
    if condition not in CONDITIONS:
        raise ValueError(f"Unknown condition {condition!r}. Choose stock or diluted.")

    settings = CONDITIONS[condition]
    left = (width - crop_width) // 2
    gray = _luminance(image[:baseline_y, left:left + crop_width])
    dark = _connected_stain(gray, settings["threshold_a"])
    faint = _connected_stain(gray, settings["threshold_b"])
    pitch = METHOD["reported_pixel_pitch_mm"]
    status_a, rise_a, bound_a = _rise(dark, pitch)
    status_b, rise_b, bound_b = _rise(faint, pitch)
    dimension, fit = None, {"status": status_a}
    if status_a == "ok":
        dimension, fit = _box_fit(_leading_contour(dark), left, height)
    difference = None
    if status_a == status_b == "empty":
        difference = 0.0
    elif status_a == status_b == "ok":
        difference = rise_b - rise_a
    return {
        "condition": condition,
        "baseline_y": baseline_y,
        "crop_left_px": left,
        "pixel_pitch_mm": pitch,
        "threshold_a": settings["threshold_a"],
        "threshold_b": settings["threshold_b"],
        "status_a": status_a,
        "status_b": status_b,
        "max_rise_at_a_mm": rise_a,
        "max_rise_at_b_mm": rise_b,
        "rise_at_a_lower_bound_mm": bound_a,
        "rise_at_b_lower_bound_mm": bound_b,
        "max_rise_b_minus_a_mm": difference,
        "front_box_dimension_at_a": dimension,
        "box_fit": fit,
    }


def main():
    parser = argparse.ArgumentParser(description=(
        "Measure an upright dry strip registered to the study's 800 dpi scan scale. "
        "The reported pixel pitch is 0.0315 mm. The central 580 columns are analysed."))
    parser.add_argument("image", type=Path, help="Single-frame 8-bit grayscale or RGB PNG/TIFF")
    parser.add_argument("--condition", choices=CONDITIONS, required=True)
    parser.add_argument("--baseline-y", type=int, required=True,
                        help="First immersed row (zero-based from top, or image height)")
    args = parser.parse_args()
    try:
        with args.image.open("rb") as stream, Image.open(stream, formats=("PNG", "TIFF")) as scan:
            if scan.mode not in ("L", "RGB") or scan.n_frames != 1 or "transparency" in scan.info:
                raise ValueError("Use a single-frame opaque 8-bit grayscale or RGB PNG/TIFF.")
            if scan.format == "PNG":
                # Pillow can present 16-bit RGB PNGs as RGB after discarding
                # low bits. IHDR byte 24 records the original sample depth.
                stream.seek(24)
                eight_bit = stream.read(1) == bytes([8])
            else:
                eight_bit = all(bits == 8 for bits in scan.tag_v2.get(258, (1,)))
            if not eight_bit:
                raise ValueError("The scan must use 8-bit samples.")
            result = measure_strip(np.asarray(scan), args.baseline_y, args.condition)
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
