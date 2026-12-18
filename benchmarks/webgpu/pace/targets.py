# SPDX-License-Identifier: MPL-2.0
"""Cache same-grid CPU targets locally. Never send them to the browser."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

import reference
from reference.optics.reflectance import paper_spectrum, render_srgb
from reference.painting import Painting
from .scenes import CHECKS, HZ, scene
from .paper import lighting

FIELDS = ("surface_water", "pore_water", "surface_pigment", "pore_pigment", "deposited", "pore_deposit")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def revision():
    root = Path(reference.__file__).resolve().parent
    files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(root.rglob("*")) if p.suffix in (".py", ".csv") and "tests" not in p.parts}
    return digest(files)


def reference_frames(name, width, cache, stock="flat", prewet=None):
    s = scene(name, width, stock, prewet)
    identity = digest([s, revision(), CHECKS, "pace-1" if stock == "flat" else "lit-relief-1"])
    directory = cache / f"{name}-{width}-{identity}"
    if directory.exists():
        return directory
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as work:
        out = Path(work)/"targets"
        out.mkdir()
        p = Painting(s)
        light = lighting(p.sheet.elevation_um, p.spacing) if "relief" in s else None
        spectrum = paper_spectrum()
        for frame in CHECKS:
            p.advance_to(frame/HZ)
            layers = np.stack(p.optical_layers())
            # Bound peak memory when evaluating the 31-band CPU optics.
            rgb = np.empty((*p.sheet.shape, 3), dtype=np.uint8)
            for y in range(0, len(rgb), 16):
                substrate = None if light is None else np.clip(light[y:y+16, :, None]*spectrum, 0., 1.)
                rgb[y:y+16] = render_srgb([dict(zip(p.names, coat[:, y:y+16])) for coat in layers],
                                          substrate=substrate)
            Image.fromarray(rgb).save(out/f"{frame}.png")
            np.savez_compressed(out/f"{frame}.npz", **{k: getattr(p.sheet, k) for k in FIELDS}, layers=layers)
            (out/f"{frame}.json").write_text(json.dumps(p.observe(), allow_nan=False))
        if not directory.exists():
            out.rename(directory)
    return directory
