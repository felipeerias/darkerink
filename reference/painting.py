# SPDX-License-Identifier: MPL-2.0
"""Version 1 CPU painting reference. Coordinates are mm, time s, and masses µg."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict
import csv
import json
from numbers import Real
from pathlib import Path

import numpy as np
from PIL import Image

from reference.transport.sources import disk_coverage
from reference.brush.contact import BrushStroke, DRY_CONTACT_SCALE_UM
from reference.optics.reflectance import PAINTS, render_srgb
from reference.materials.parameters import Colourant, Paper
from reference.transport.sheet import PaintSheet
from reference.paper.relief import elevation_from_scene

VERSION = 1


def positive(value, label, *, zero=False):
    if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(value) or value < 0 or (not zero and value == 0):
        raise ValueError(f"Invalid {label}: {value!r}")
    return float(value)


def check_keys(options, allowed):
    unknown = set(options) - set(allowed)
    if unknown:
        raise ValueError(f"Unrecognised scene fields: {sorted(unknown)}")


def formation_field(x, y, seed):
    """Continuous deterministic formation field shared by grid refinements."""
    rng = np.random.default_rng(seed)
    field = np.zeros_like(x)
    for wavelength in (.9, 1.6, 2.7, 4.8, 8.):
        angle, phase = rng.uniform(0., 2*np.pi, 2)
        phase_map = 2*np.pi*(x*np.cos(angle) + y*np.sin(angle))/wavelength
        field += np.cos(phase_map + phase)
    return field / np.sqrt(2.5)


class Painting:
    """A scripted sheet with conservative finite brush sources and local dry glaze history.

    An observation at an impulse time includes the newly applied dose. Timed brush
    transfer and paper evolution integrate over the interval ending at that time.
    Array index [i,j] is centred at (j+.5,i+.5)*spacing in a top-left page frame.
    """
    def __init__(self, scene):
        self.scene = deepcopy(scene)
        check_keys(scene, ("version", "title", "size_mm", "spacing_mm", "step_s", "brush_step_s",
                           "paper", "formation", "relief", "dry_contact_scale_um", "paints",
                           "optical_scale_ug_mm2", "substrate_reflectance","pore_visibility",
                           "actions", "observations_s"))
        if scene["version"] != VERSION:
            raise ValueError(f"Unsupported painting version {scene['version']!r}")
        self.spacing = positive(scene["spacing_mm"], "spacing")
        self.step_s = positive(scene["step_s"], "step")
        self.brush_step_s = positive(scene.get("brush_step_s", self.step_s), "brush step")
        self.optical_scale = positive(scene.get("optical_scale_ug_mm2", 1.), "optical mass scale")
        self.substrate = scene.get("substrate_reflectance")
        if self.substrate is not None:
            self.substrate = np.asarray(self.substrate, dtype=float)
            if (self.substrate.shape not in ((), (31,)) or not np.isfinite(self.substrate).all()
                    or np.any((self.substrate < 0) | (self.substrate > 1))):
                raise ValueError("Substrate reflectance must be a fraction or 31 wavelength samples in [0,1]")
        width, height = (positive(v, "sheet size") for v in scene["size_mm"])
        nx, ny = round(width/self.spacing), round(height/self.spacing)
        if min(nx, ny) < 2 or not np.allclose((nx*self.spacing, ny*self.spacing), (width,height), atol=1.e-9, rtol=0):
            raise ValueError("Sheet dimensions must resolve into whole cells")
        self.x, self.y = np.meshgrid((np.arange(nx)+.5)*self.spacing, (np.arange(ny)+.5)*self.spacing)
        paints = scene["paints"]
        if not paints or set(paints)-set(PAINTS):
            raise ValueError(f"Select paints from {sorted(PAINTS)}")
        self.names = tuple(paints)
        visibility = scene.get("pore_visibility", {})
        check_keys(visibility, self.names)
        self.visibility = np.array([positive(visibility.get(n, 1.), "pore visibility", zero=True)
                                    for n in self.names])[:,None,None]
        if np.any(self.visibility > 1.):
            raise ValueError("Pore visibility must be in [0,1]")
        self.depth_weighted = bool(np.any(self.visibility < 1.))
        formation = scene.get("formation", {})
        check_keys(formation, ("seed", "sigma"))
        sigma = positive(formation.get("sigma", 0.), "formation amplitude", zero=True)
        field = formation_field(self.x, self.y, formation.get("seed", 0))
        mobility = np.exp(sigma*field - .5*sigma**2)
        elevation = elevation_from_scene(scene["relief"], self.x, self.y) if "relief" in scene else 0.
        self.sheet = PaintSheet((ny,nx), spacing_mm=self.spacing, paper=Paper(**scene.get("paper", {})),
                                colourants=tuple(Colourant(**paints[name]) for name in self.names),
                                mobility=mobility, elevation_um=elevation)
        self.dry_contact_scale_um = positive(scene.get("dry_contact_scale_um", DRY_CONTACT_SCALE_UM),
                                             "dry-brush contact scale")
        # Fine-contact variation is distinct from relief under the moving tuft.
        self.contact = .5 + .5*np.tanh(field)
        self.glazes = []
        self._pore_glazes = []
        self.brushes = []
        self.impulses = defaultdict(list)
        self.observations = tuple(positive(t, "observation time", zero=True) for t in scene["observations_s"])
        if not self.observations or sorted(set(self.observations)) != list(self.observations):
            raise ValueError("Provide unique, increasing observation times")
        boundaries = set(self.observations)
        for action in scene["actions"]:
            if action["kind"] == "stroke":
                check_keys(action, ("kind","points","water_ug","pigment_ug","transfer_length_mm",
                                    "dwell_speed_mm_s","full_water_ug","dry_contact","movements","turning_contact"))
                options = {key:action[key] for key in ("transfer_length_mm","dwell_speed_mm_s","full_water_ug",
                                                        "movements","turning_contact") if key in action}
                if action.get("dry_contact"):
                    options.update(paper_contact=self.contact, elevation_um=elevation,
                                   dry_contact_scale_um=self.dry_contact_scale_um)
                brush = BrushStroke((ny,nx), self.spacing, action["points"], water_ug=action["water_ug"],
                                    pigment_ug=self._pigments(action), **options)
                self.brushes.append(brush)
                path = brush.handle_points if action.get("movements") else action["points"]
                boundaries.update(point[0] for point in path)
            else:
                time = positive(action["time_s"], "action time", zero=True)
                self.impulses[time].append(self._dose(action, width, height))
                boundaries.add(time)
        if min(boundaries)<0 or max(boundaries)>self.observations[-1]:
            raise ValueError("Actions must lie between zero and the last observation")
        self.boundaries = sorted(boundaries)
        self._apply_impulses(0.)

    def _pigments(self, action):
        masses = action.get("pigment_ug", {})
        check_keys(masses, self.names)
        return np.array([positive(masses.get(name, 0.), "paint mass", zero=True) for name in self.names])

    def _dose(self, action, width, height):
        if action["kind"] in ("drop","lift"):
            keys = ("kind","time_s","center_mm","radius_mm","water_ug")
            check_keys(action, (*keys,"pigment_ug") if action["kind"] == "drop" else keys)
            cx, cy = action["center_mm"]
            weights = disk_coverage(self.x-cx, self.y-cy, action["radius_mm"], self.spacing)
            unit_mass = weights / (self.spacing**2 * weights.sum())
            water = positive(action["water_ug"], "drop water") * unit_mass
            if action["kind"] == "lift":
                return ("lift", water, None)
            return ("surface", water, self._pigments(action)[:,None,None]*unit_mass)
        if action["kind"] == "prewet":
            check_keys(action, ("kind","time_s","rect_mm","water_ug_mm2","layer"))
            x0,y0,x1,y1 = action.get("rect_mm", (0.,0.,width,height))
            if not 0 <= x0 < x1 <= width or not 0 <= y0 < y1 <= height:
                raise ValueError("Prewet rectangle must be inside the sheet")
            if action["layer"] not in ("pore","surface"):
                raise ValueError("Prewet layer must be pore or surface")
            h = self.spacing
            # Exact overlap of each cell with the rectangle, including subcell edges.
            fx = np.maximum(0., np.minimum(self.x+h/2,x1)-np.maximum(self.x-h/2,x0))/h
            fy = np.maximum(0., np.minimum(self.y+h/2,y1)-np.maximum(self.y-h/2,y0))/h
            return (action["layer"], positive(action["water_ug_mm2"], "prewet loading")*fx*fy, 0.)
        raise ValueError(f"Unsupported action {action['kind']!r}")

    def _wet(self):
        return (self.sheet.surface_water > 0) | (self.sheet.pore_water > 0)

    def _seal(self, cells, previous_deposit, previous_pore=None):
        # Preserve locally dried colour underneath an incoming wet coat. Stratify
        # only resolvable deposits; all trace mass remains in the active mixture.
        if not cells.any():
            return
        active = previous_deposit.copy()
        highest = np.zeros(cells.shape, dtype=int)
        for index, layer in enumerate(self.glazes, 1):
            active -= layer
            highest[np.any(layer > 0, axis=0)] = index
        active = np.maximum(active, 0.)
        cells &= active.sum(axis=0) > 1.e-10
        if not cells.any():
            return
        if self.depth_weighted:
            pore = previous_pore.copy()
            for layer in self._pore_glazes:
                pore -= layer
            pore = np.clip(pore, 0., active)
        for index in np.unique(highest[cells]):
            if index == len(self.glazes):
                self.glazes.append(np.zeros_like(active))
                if self.depth_weighted:
                    self._pore_glazes.append(np.zeros_like(active))
            group = cells & (highest == index)
            self.glazes[index][:,group] += active[:,group]
            if self.depth_weighted:
                self._pore_glazes[index][:,group] += pore[:,group]

    def _add(self, layer, water, pigments):
        wet = self._wet()
        self.sheet.add(layer=layer, water=water, pigment=pigments)
        self._seal(~wet & self._wet(), self.sheet.deposited, self.sheet.pore_deposit if self.depth_weighted else None)

    def _apply_impulses(self, time):
        for layer, water, pigments in self.impulses.get(time, ()):
            if layer == "lift":
                self.sheet.lift(water)
            elif layer == "pore":
                available = np.maximum(0., self.sheet.paper.capacity_ug_mm2 - self.sheet.pore_water)
                absorbed = np.minimum(available, water)
                self._add("pore", absorbed, pigments)
                self._add("surface", water - absorbed, 0.)
            else:
                self._add(layer, water, pigments)

    def apply(self, water_ug_mm2, pigments_ug_mm2, *, layer="surface"):
        """Apply prescribed cell loads at the current time, keyed by paint name."""
        check_keys(pigments_ug_mm2, self.names)
        masses = np.stack([np.broadcast_to(pigments_ug_mm2.get(name, 0.), self.sheet.shape) for name in self.names])
        self._add(layer, water_ug_mm2, masses)

    def advance_to(self, target_s, *, on_step=None):
        """Advance to a physical time. An optional observer sees completed steps without changing them."""
        target = positive(target_s, "target time", zero=True)
        if target < self.sheet.time_s:
            raise ValueError("Painting time cannot run backwards")
        while self.sheet.time_s < target:
            start = self.sheet.time_s
            index = bisect_right(self.boundaries, start)
            end = min(target, self.boundaries[index]) if index<len(self.boundaries) else target
            brushes = [b for b in self.brushes if b.start_s <= start < b.end_s]
            dt = min(end-start, self.step_s, self.brush_step_s if brushes else self.step_s)
            stop = end if dt == end-start else start+dt
            if stop == start:
                raise ValueError("Time step is smaller than local floating point precision")
            for brush in brushes:
                water, pigment = brush.advance_to(stop)
                self._add("surface", water, pigment)
            wet = self._wet()
            before = self.sheet.deposited.copy() if np.any(~wet & np.any(self.sheet.deposited>1.e-10,axis=0)) else None
            # A front can wet and dry the same cell inside one step. Consecutive
            # steps with such transient wetting constitute one wet episode.
            previously_exposed = self.sheet.wet_before_evaporation.copy() if before is not None else None
            before_pore = self.sheet.pore_deposit.copy() if before is not None and self.depth_weighted else None
            self.sheet.step(stop-start)
            if before is not None:
                self._seal(~wet & ~previously_exposed & self.sheet.wet_before_evaporation, before, before_pore)
            for layer in (*self.glazes,*self._pore_glazes):
                layer *= self.sheet.deposit_survival
            # Store the scheduled boundary exactly after the transport step.
            self.sheet.time_s = stop
            self._apply_impulses(stop)
            if on_step is not None:
                on_step(self)
        return self

    def optical_layers(self, *, visible=False):
        """Return bottom-to-top species masses; optionally apply the depth visibility model."""
        sheet = self.sheet
        layers = self.glazes
        active = sheet.deposited.copy()
        mobile = sheet.surface_pigment + sheet.pore_pigment
        if visible and self.depth_weighted:
            hidden = 1.-self.visibility
            active -= hidden*sheet.pore_deposit
            mobile = sheet.surface_pigment + self.visibility*sheet.pore_pigment
            layers = [total-hidden*pore for total,pore in zip(self.glazes,self._pore_glazes)]
        for layer in layers:
            active -= layer
        return [*layers, np.maximum(active,0.) + mobile]

    def image(self):
        layers = [dict(zip(self.names, layer)) for layer in self.optical_layers(visible=True)]
        return render_srgb(layers, substrate=self.substrate, mass_scale_ug_mm2=self.optical_scale)

    def observe(self):
        sheet = self.sheet
        area = self.spacing**2
        def mass(field):
            return (field.sum(axis=(-2,-1))*area).tolist()
        return {"time_s":sheet.time_s, "surface_water_ug":mass(sheet.surface_water),
                "pore_water_ug":mass(sheet.pore_water), "evaporated_water_ug":float(sheet.evaporated_water_ug),
                "supplied_water_ug":float(sheet.supplied_water_ug), "surface_pigment_ug":mass(sheet.surface_pigment),
                "pore_pigment_ug":mass(sheet.pore_pigment), "deposited_ug":mass(sheet.deposited),
                "pore_deposit_ug":mass(sheet.pore_deposit),
                "supplied_pigment_ug":sheet.supplied_pigment_ug.tolist(), "water_error_ug":float(sheet.balance()["water_error_ug"]),
                "lifted_water_ug":float(sheet.lifted_water_ug), "lifted_pigment_ug":sheet.lifted_pigment_ug.tolist(),
                "pigment_error_ug":sheet.balance()["pigment_error_ug"].tolist(),
                "brush_remaining_water_ug":[float(b.remaining_water_ug) for b in self.brushes],
                "brush_remaining_pigment_ug":[b.remaining_pigment_ug.tolist() for b in self.brushes],
                "sealed_optical_layers":len(self.glazes)}

    def save_fields(self, path):
        sheet = self.sheet
        np.savez_compressed(path, time_s=sheet.time_s, spacing_mm=self.spacing, paints=self.names,
                            elevation_um=sheet.elevation_um,
                            surface_water=sheet.surface_water, pore_water=sheet.pore_water,
                            surface_pigment=sheet.surface_pigment, pore_pigment=sheet.pore_pigment,
                            deposited=sheet.deposited, pore_deposit=sheet.pore_deposit,
                            optical_layers=np.stack(self.optical_layers()),
                            visible_optical_layers=np.stack(self.optical_layers(visible=True)))


def write_observations(rows, paints, path):
    """Portable reference checkpoints in physical units, rounded to one picogram."""
    water = ("surface_water_ug", "pore_water_ug", "evaporated_water_ug", "lifted_water_ug")
    solids = ("surface_pigment_ug", "pore_pigment_ug", "deposited_ug", "pore_deposit_ug")
    with Path(path).open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["time_s", *water, *(f"{name}_{key}" for name in paints for key in solids)])
        for row in rows:
            values = [row[key] for key in water]
            values.extend(row[key][i] for i in range(len(paints)) for key in solids)
            writer.writerow([row["time_s"], *(f"{v:.6f}" for v in values)])


def replay(scene, out, *, save_fields=False):
    painting = Painting(scene)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for index, time in enumerate(painting.observations):
        painting.advance_to(time)
        name = f"frame-{index:03d}"
        Image.fromarray(painting.image()).save(out/(name+".png"))
        if save_fields:
            painting.save_fields(out/(name+".npz"))
        rows.append({"frame":name, **painting.observe()})
    report = {"model":"darkerink-painting", "version":VERSION, "paints":painting.names,
              "colourants":{name:asdict(c) for name,c in zip(painting.names,painting.sheet.colourants)},
              "scene":scene, "paper":asdict(painting.sheet.paper), "observations":rows}
    if "relief" in scene:
        height = painting.sheet.elevation_um
        report["relief"] = {"min_um":float(height.min()), "max_um":float(height.max()),
                            "sampled_sq_um":float(np.std(height-height.flat[0])),
                            "dry_contact_scale_um":painting.dry_contact_scale_um}
    (out/"run.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    write_observations(rows, painting.names, out/"observations.csv")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fields", action="store_true", help="write physical arrays and optical layers at each observation")
    args = parser.parse_args()
    replay(json.loads(args.scene.read_text()), args.out, save_fields=args.fields)


if __name__ == "__main__":
    main()
