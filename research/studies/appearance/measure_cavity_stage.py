# SPDX-License-Identifier: MPL-2.0
"""Read the 12 stage markers in González-Gutiérrez et al., arXiv v1, Fig. 7d."""

import argparse
import subprocess
import tempfile
from pathlib import Path
from statistics import median

from PIL import Image


# Approximate centres on the four curves, in their vertical order at the plot's left edge.
# Coordinates refer to the embedded 1500 × 1099 pixel image, with origin at top left.
MARKERS = {
    "I": [(1215, 755), (1172, 803), (993, 785), (936, 795)],
    "II": [(1300, 770), (1250, 817), (1036, 800), (1008, 817)],
    "III": [(1365, 784), (1317, 832), (1072, 808), (1079, 832)],
}


def marker_colour(stage, rgb):
    r, g, b = rgb
    if stage == "I":  # Magenta plus
        return min(r, b) > 195 and g < 60
    if stage == "II":  # Olive asterisk
        return 80 <= r <= 180 and 80 <= g <= 180 and abs(r - g) < 28 and b < 50
    return r > 190 and 45 < g < 175 and b < 80  # Orange cross


def read_marks(image):
    for stage, centres in MARKERS.items():
        for curve, (cx, cy) in zip(("navy", "teal", "blue", "black"), centres):
            pixels = [(x, y) for x in range(cx - 11, cx + 12) for y in range(cy - 11, cy + 12)
                      if marker_colour(stage, image.getpixel((x, y)))]
            if len(pixels) < 90:
                raise ValueError(f"Missing {stage} marker on {curve} curve")
            x, y = (median(axis) for axis in zip(*pixels))
            # Labelled horizontal ticks span 800–2000 s. Vertical ticks at .7 and .4.
            time_s = 800 + (x - 881) * 1200 / 572
            water_per_paper = 0.7 - (y - 609) * 0.3 / 328
            yield stage, curve, time_s, water_per_paper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(["pdfimages", "-f", "27", "-l", "27", "-png", str(args.pdf),
                        str(Path(work) / "fig7")], check=True)
        with Image.open(Path(work) / "fig7-000.png") as image:
            if image.size != (1500, 1099):
                raise ValueError(f"Unexpected Figure 7 dimensions {image.size}")
            print("stage,curve,time_s,water_mass_per_paper_mass")
            for stage, curve, time_s, ratio in read_marks(image.convert("RGB")):
                print(f"{stage},{curve},{time_s:.0f},{ratio:.3f}")


if __name__ == "__main__":
    main()
