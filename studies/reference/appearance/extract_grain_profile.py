# SPDX-License-Identifier: MPL-2.0
"""Extract the scan-derived relative-height control from NTU's MNPR light archive."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, PngImagePlugin


HERE = Path(__file__).resolve().parent
MEMBER = "coldPress_Terschelling_4k.jpg"
SOURCE_SHA256 = "06453de6fddf53d62fad9c3c710b2baf7c8ffa6142dccb32b90197f232c7a0fa"
PROFILE = HERE / "terschelling-relative-height.png"
NOTICE = HERE / "terschelling-relative-height.txt"


def extract(archive, output):
    with ZipFile(archive) as source:
        encoded = source.read(MEMBER)
    if hashlib.sha256(encoded).hexdigest() != SOURCE_SHA256:
        raise ValueError(f"Expected the MNPR version 1.2 copy of {MEMBER}")
    with Image.open(io.BytesIO(encoded)) as rgb:
        # Direct crop of the encoded relative-height channel, with no stretching.
        height = rgb.getchannel("B").crop((1568, 1568, 2528, 2528))
    info = PngImagePlugin.PngInfo()
    info.add_text("Source", "https://doi.org/10.21979/N9/HI7GT7")
    info.add_text("Notice", NOTICE.read_text())
    height.save(output, format="PNG", pnginfo=info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="seamless_substrates_light.zip")
    parser.add_argument("--out", type=Path, default=PROFILE)
    args = parser.parse_args()
    extract(args.archive, args.out)
