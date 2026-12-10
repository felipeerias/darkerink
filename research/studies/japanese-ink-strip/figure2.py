# SPDX-License-Identifier: MPL-2.0
"""Estimate stain heights from the printed specimens in Figure 2 of R09.

Pass a local copy of the publisher PDF identified in observations.toml.
Poppler's pdfimages extracts its embedded black-ink separation into a temporary
directory. Measurements are in the printed raster's coordinates. The original
scanner luminance and fine contour detail cannot be recovered from this plate.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import tomllib

import numpy as np
from PIL import Image
from scipy import ndimage


# Zero-based half-open rectangles in the plate. Omit the antialiased bottom
# row of each panel. Table 3 gives individual dark-front heights for these
# two examples selected from the strips in Table 2.
PANELS = {
    "D_stock": ((1400, 0, 1825, 564), 6.4),
    "I_diluted": ((1402, 750, 1829, 1740), 21.2),
}


def measure_panel(panel, protocol):
    # Assume the panel shows the 20 mm strip width, the lower edge is the
    # immersed end, and the reproduction preserves the aspect ratio.
    height, width = panel.shape
    pitch = protocol["strip_width_mm"] / width
    margin = round(1 / pitch)
    panel = panel[:, margin:-margin]
    nominal_line = height - round(protocol["immersion_depth_mm"] / pitch)

    # The pencil line is a light horizontal trace in an otherwise dark area.
    # Locate the row with greatest mean brightness within 0.6 mm of nominal.
    radius = round(0.6 / pitch)
    start = nominal_line - radius
    row_means = panel[start : nominal_line + radius + 1].mean(axis=1)
    marked_line = start + int(row_means.argmax())

    # Sample about 1 mm of blank paper and 2 mm of immersed ink. Sweep the
    # interval between their median print levels to expose tonal sensitivity.
    paper = float(np.median(panel[:margin]))
    ink = float(np.median(panel[-2 * margin :]))
    estimates = []
    for fraction in (0.25, 0.5, 0.75):
        level = ink + fraction * (paper - ink)
        mask = panel[:marked_line] <= level
        seed = np.zeros_like(mask)
        seed[-1] = mask[-1]
        connected = ndimage.binary_propagation(seed, np.ones((3, 3)), mask=mask)
        front_y = int(np.flatnonzero(connected.any(axis=1))[0])
        estimates.append({
            "fraction_from_ink_to_paper": fraction,
            "print_level": level,
            "rise_from_mark_mm": round((marked_line - front_y) * pitch, 3),
            "rise_from_nominal_line_mm": round((nominal_line - front_y) * pitch, 3),
        })
    return {
        "width_based_mm_per_figure_pixel": pitch,
        "immersion_depth_based_mm_per_figure_pixel": (
            protocol["immersion_depth_mm"] / (height - marked_line)
        ),
        "marked_line_panel_row": marked_line,
        "nominal_line_panel_row": nominal_line,
        "estimates": estimates,
    }


def compare_figure(pdf, study):
    with pdf.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != study["study"]["pdf_sha256"]:
        raise ValueError("Panel coordinates require the publisher PDF listed in observations.toml.")
    with tempfile.TemporaryDirectory() as folder:
        prefix = Path(folder) / "figure"
        subprocess.run(
            ["pdfimages", "-f", "3", "-l", "3", "-j", str(pdf.resolve()), str(prefix)],
            check=True,
        )
        with Image.open(prefix.with_name("figure-000.jpg")) as plate:
            if plate.size != (2293, 1741) or plate.mode != "L":
                raise ValueError("Unexpected Figure 2 raster format.")
            results = {}
            for name, (bounds, published_rise) in PANELS.items():
                # The JPEG stores the amount of black separation (more is darker).
                panel = 255 - np.asarray(plate.crop(bounds))
                results[name] = measure_panel(panel, study["protocol"])
                results[name]["selected_specimen_table3_rise_at_a_mm"] = published_rise
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name("observations.toml").open("rb") as observations:
        study = tomllib.load(observations)
    try:
        print(json.dumps(compare_figure(args.pdf, study), indent=2, allow_nan=False))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
