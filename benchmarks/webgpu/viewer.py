# SPDX-License-Identifier: MPL-2.0
"""Export a standalone browser inspector for completed WebGPU comparisons."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from benchmarks.tools.compare import PIGMENTS, WATER
from .oracle import _expected


def _frames(directory, scene):
    frames = []
    for i in range(len(scene["observations_s"])):
        path = directory/f"frame-{i:03d}"
        with Image.open(path.with_suffix(".png")) as image:
            rgb = b64encode(image.convert("RGB").tobytes()).decode()
        with np.load(path.with_suffix(".npz"), allow_pickle=False) as archive:
            names = archive["paints"].tolist()
            fields = {k: archive[k] for k in WATER}
            for paint in scene["paints"]:
                k = names.index(paint)
                for field in PIGMENTS:
                    fields[f"{paint} · {field}"] = archive[field][k]
                for j, layer in enumerate(archive["optical_layers"][:-1]):
                    fields[f"{paint} · sealed coat {j+1}"] = layer[k]
            frames.append(dict(rgb=rgb, fields=fields))
    return frames


def _scene(case, paths):
    scene = json.loads((paths[0]/"run.json").read_text())["scene"]
    with TemporaryDirectory() as tmp:
        _expected(scene, case, Path(tmp))
        runs = {"CPU v1": _frames(Path(tmp), scene)}
    for path in paths:
        if json.loads((path/"run.json").read_text())["scene"] != scene:
            raise ValueError(f"Different inputs in {case}")
        runs[path.parent.name] = _frames(path, scene)
    # All panels and times share one physical density scale per field.
    maxima = {}
    for frames in runs.values():
        for frame in frames:
            for name, field in frame["fields"].items():
                maxima[name] = max(maxima.get(name, 0.), float(field.max()))
                frame["fields"][name] = b64encode(field.astype("<f4").tobytes()).decode()
    return dict(runs=runs, times=scene["observations_s"], size=scene["size_mm"],
                spacing=scene["spacing_mm"], maxima=maxima)


def export_viewer(source, output):
    groups = {}
    for meta in sorted(source.glob("*/*/pilot-run.json")):
        groups.setdefault(meta.parent.name, []).append(meta.parent)
    if not groups:
        raise ValueError("Choose a WebGPU output directory containing candidate replays")
    scenes = {case: _scene(case, paths) for case, paths in groups.items()}
    template = Path(__file__).with_name("viewer.html").read_text()
    data = json.dumps(scenes, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    with output.open("x", encoding="utf-8") as f:
        f.write(template.replace("/* REPLAY_DATA */", data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export_viewer(args.source, args.output)
