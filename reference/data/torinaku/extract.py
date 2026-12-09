# SPDX-License-Identifier: MPL-2.0
"""Rebuild the poem's ordered stroke paths from the KanjiVG r20250816 archive."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import xml.etree.ElementTree as ET

KANA = "とりなくこゑすゆめさませみよあけわたるひんかしをそらいろはえておきつへにほふねむれゐぬもやのうち"
MIXED = "鳥啼く声す夢覚ませ見よ明け渡る東を空色栄えて沖つ辺に帆船群れゐぬ靄の中"
RELEASE = "r20250816"
SHA256 = "9dfd8ab58c82a4a2ad4c92480a4f80abf13042497c20af49ce081916193d950f"
KVG = "{http://kanjivg.tagaini.net}"


def strokes(archive, character):
    code = format(ord(character), "05x")
    filename = f"kanjivg-{RELEASE}/kanji/{code}.svg"
    with archive.extractfile(filename) as source:
        svg = ET.parse(source).getroot()
    group = svg.find(f".//*[@id='kvg:StrokePaths_{code}']")
    numbers = svg.find(f".//*[@id='kvg:StrokeNumbers_{code}']")
    if svg.get("viewBox") != "0 0 109 109" or group is None or numbers is None:
        raise ValueError(f"Unexpected SVG structure for {character}")
    if group.find(f".//*[@{KVG}element='{character}']") is None:
        raise ValueError(f"Character label missing in {filename}")
    if any("transform" in node.attrib for node in group.iter()):
        raise ValueError(f"Stroke coordinates need a transform in {filename}")

    result = []
    for index, path in enumerate(group.iterfind(".//{*}path"), 1):
        identifier = path.get("id")
        if identifier != f"kvg:{code}-s{index}":
            raise ValueError(f"Unexpected path order in {filename} at {identifier}")
        result.append({"id": identifier, "d": path.attrib["d"], "type": path.get(KVG + "type")})
    labels = [text.text for text in numbers.iterfind(".//{*}text")]
    if not result or labels != [str(i) for i in range(1, len(result) + 1)]:
        raise ValueError(f"Stroke numbers disagree with path order in {filename}")
    return result


def extract(archive_path, output):
    if hashlib.sha256(archive_path.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"Expected the KanjiVG {RELEASE} source archive with SHA-256 {SHA256}")
    with tarfile.open(archive_path, "r:gz") as archive:
        glyphs = {char: strokes(archive, char) for char in sorted(set(KANA + MIXED))}
    data = {
        "source": f"KanjiVG {RELEASE}, copyright (C) 2009/2010/2011 Ulrich Apel, https://kanjivg.tagaini.net/",
        "license": "CC-BY-SA-3.0, https://creativecommons.org/licenses/by-sa/3.0/",
        "viewBox": [0, 0, 109, 109],
        "characters": glyphs,
    }
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("strokes.json"))
    args = parser.parse_args()
    extract(args.archive, args.out)
