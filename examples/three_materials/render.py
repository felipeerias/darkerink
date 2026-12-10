# SPDX-License-Identifier: MPL-2.0
"""Play three finite brush strokes on identical copies of one toothed paper surface."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from reference.painting import Painting

HERE = Path(__file__).resolve().parent
END_S = 350.
FPS = 16
PANEL_PX_PER_MM = 24
SIZE_MM = (27,18)
CELL_MM = .125
# Colours use the reference spectral palette. The binding rates (1/s) and
# passage fractions are illustrative variations, as is the shared 0.5 pore visibility.
MATERIALS = {
    "carbon": ("Carbon ink", "#48464b", dict(capture_per_s=.45, release_per_s=.0004, passage=.17)),
    "ultramarine": ("Ultramarine", "#235cb1", dict(capture_per_s=.006, release_per_s=0., passage=.2)),
    "permanent_carmin": ("Permanent carmin", "#b54053", dict(capture_per_s=.022, release_per_s=.007, passage=.88)),
}
BRUSH_PATH = [[0, 5.5, 13.5, 0], [.5, 6.5, 12.65, 2.9], [1.4, 9.5, 8.3, 4.2],
              [2.3, 13.5, 6.5, 3.1], [3.15, 17.6, 8.3, 2.1], [3.7, 20.3, 8.7, 1.8],
              [4.4, 24, 5.9, 0]]
LIFT_S = BRUSH_PATH[-1][0]
EXIT_S = LIFT_S + .75
LIFT_CHECKPOINTS = np.linspace(LIFT_S, EXIT_S, 13).tolist()


def paper_heights():
    """Fixed cell-average elevations (µm) for all three copies of the paper."""
    rng = np.random.default_rng(22)
    ny,nx = (round(length/CELL_MM) for length in SIZE_MM[::-1])
    bed = np.zeros((ny,nx))
    # This specimen uses a local dry-paper Sq measurement as the vertical
    # scale. The lateral correlations and their weights are assumed.
    for sy_mm,sx_mm,weight in ((.14,.20,.72),(.27,.40,.58),(.63,.70,.38)):
        component = gaussian_filter(rng.standard_normal(bed.shape),
                                    (sy_mm/CELL_MM,sx_mm/CELL_MM), mode="reflect")
        bed += weight*(component-component.mean())/component.std()
    return (6.5*(bed-bed.mean())/bed.std()).tolist()


def scene(name):
    return {
        "version": 1, "size_mm": SIZE_MM, "spacing_mm": CELL_MM, "step_s": .5, "brush_step_s": .0625,
        "relief": {"elevation_um": paper_heights()},
        "paper": {"capacity_ug_mm2": 65, "surface_diffusivity_mm2_s": .49,
                  "pore_diffusivity_mm2_s": .075, "infiltration_per_s": .09, "evaporation_ug_mm2_s": .24},
        "paints": {name: MATERIALS[name][2]}, "pore_visibility": {name: .5}, "optical_scale_ug_mm2": 1.5,
        "actions": [{"kind": "stroke", "water_ug": 1900, "pigment_ug": {name: 47},
                     "transfer_length_mm": 17, "points": BRUSH_PATH}],
        "observations_s": [0, *LIFT_CHECKPOINTS, 8, 14, 24, 48, 96, 190, END_S],
    }


@dataclass
class Pose:
    toe: np.ndarray
    heading: np.ndarray
    depth: float
    lift: float
    footprint: tuple | None = None


def brush_pose(painting):
    t = painting.sheet.time_s
    if t >= EXIT_S:
        return None
    points = np.asarray(BRUSH_PATH)
    i = np.clip(np.searchsorted(points[:, 0], t, side="right")-1, 0, len(points)-2)
    segment = points[i+1] - points[i]
    _, x, y, depth = points[i] + np.clip((t-points[i,0])/segment[0], 0., 1.)*segment
    heading = segment[1:3] / np.linalg.norm(segment[1:3])
    footprint = painting.brushes[0].contact_footprint
    if footprint is not None and t < LIFT_S:
        root, trailing, _, drag = footprint
        return Pose(root + trailing*drag, -trailing, depth, 0., footprint)
    toe = np.array([x,y])
    if t > LIFT_S:
        progress = (t-LIFT_S)/(EXIT_S-LIFT_S)
        # The painter lifts from the last wet contact and carries the tuft
        # off the upper right corner. This airborne motion deposits no paint.
        rise = progress * (2.-progress)
        return Pose(toe + np.array([10.*progress, -13.*progress**1.4]), heading, 0., 7.*rise)
    return Pose(toe, heading, depth, 0.)


def approach(progress):
    """Airborne lead-in on the clean sheet before the experiment clock starts."""
    first, second = np.asarray(BRUSH_PATH[:2])
    heading = second[1:3]-first[1:3]
    heading /= np.linalg.norm(heading)
    remaining = 1.-progress*progress*(3.-2.*progress)
    toe = first[1:3] + remaining*np.array([17.,-22.])
    return Pose(toe,heading,0.,6.*remaining)


@dataclass
class Frame:
    time: float
    rgb: np.ndarray
    water: float
    supplied: float
    surface_bound: float
    pore_bound: float
    pose: Pose | None


def frames(name):
    painting = Painting(scene(name))
    # Sample only completed solver steps. Playback accelerates after brush lift.
    wanted = np.unique(np.r_[np.arange(0, LIFT_S, .0625), LIFT_CHECKPOINTS, np.arange(EXIT_S+.5, 15., .5),
                             np.arange(15., 40.), np.arange(40., 100., 2.), np.arange(100., END_S, 6.), END_S])
    result = []
    cursor = 0

    def capture(p):
        nonlocal cursor
        if cursor == len(wanted) or p.sheet.time_s < wanted[cursor]:
            return
        cursor = np.searchsorted(wanted, p.sheet.time_s, side="right")
        obs = p.observe()
        if abs(obs["water_error_ug"]) > 1.e-8 or abs(obs["pigment_error_ug"][0]) > 1.e-9:
            raise ArithmeticError(f"{name} mass imbalance at {p.sheet.time_s} s")
        supplied = obs["supplied_pigment_ug"][0]
        pore = obs["pore_deposit_ug"][0]
        surface = obs["deposited_ug"][0] - pore
        result.append(Frame(p.sheet.time_s, p.image(), obs["surface_water_ug"] + obs["pore_water_ug"],
                            supplied, surface, pore, brush_pose(p)))

    capture(painting)
    painting.advance_to(END_S, on_step=capture)
    last = result[-1]
    if last.time != END_S or last.water != 0. or not np.isclose(last.supplied, last.surface_bound + last.pore_bound):
        raise ArithmeticError(f"{name} has not fully dried at {END_S} s")
    return result


def render(path):
    samples = [frames(name) for name in MATERIALS]
    first = samples[0]
    for other in samples[1:]:
        if ([f.time for f in other] != [f.time for f in first] or
                not np.allclose([f.water for f in other], [f.water for f in first], rtol=0, atol=1.e-9) or
                not np.allclose([f.supplied for f in other], [f.supplied for f in first], rtol=0, atol=1.e-10)):
            raise ArithmeticError("The samplers differ in clock time, water on the sheet or pigment delivered")

    paper, ink, note = "#f8f7f2", "#252728", "#545957"
    bound, pore, mobile = "#3d5557", "#86aaa3", "#d9ddd8"
    fig = plt.figure(figsize=(16, 9), facecolor=paper)
    def label(x, y, message, **options):
        return fig.text(x, y, message, va="baseline", color=options.pop("color", ink), **options)

    label(.044, .890, "Three strokes, one gesture", size=36, family="DejaVu Serif")
    label(.045, .829, "Equal brush loads and the same path on three copies of one textured sheet.", size=15, color=note)
    timer = label(.955, .898, "", size=27, ha="right")
    phase = label(.955, .840, "", size=13, ha="right", color=note)
    fig.add_artist(plt.Line2D([.045, .955], [.783, .783], transform=fig.transFigure, lw=1., color="#ccd0c8"))

    width = .290
    panels = []
    for i, ((title, accent, _), data) in enumerate(zip(MATERIALS.values(), samples)):
        x = .045 + i * .310
        label(x, .721, title, size=20, weight="bold", color=accent)
        # 27 × 18 mm physical cells displayed with an equal-scale x and y axis.
        axis = fig.add_axes([x, .328, width, width * 16/9 * 18/27], frame_on=True)
        image = axis.imshow(data[0].rgb, interpolation="bilinear", origin="upper", extent=(0, SIZE_MM[0], SIZE_MM[1], 0))
        axis.set(xticks=[], yticks=[])
        for edge in axis.spines.values():
            edge.set_color("#d3d2cd")
            edge.set_linewidth(.7)
        if i == 0:
            axis.plot([1.5, 6.5], [2.5, 2.5], lw=1.5, color=ink)
            axis.text(4, 2.0, "5 mm", ha="center", fontsize=9, color=ink)
        # The background is also the unbound fraction of pigment already delivered.
        fig.add_artist(Rectangle((x, .260), width, .016, transform=fig.transFigure, color=mobile, lw=0))
        top_bar = Rectangle((x, .260), 0, .016, transform=fig.transFigure, color=bound, lw=0)
        pore_bar = Rectangle((x, .260), 0, .016, transform=fig.transFigure, color=pore, lw=0)
        fig.add_artist(top_bar)
        fig.add_artist(pore_bar)
        value = label(x, .216, "", size=13.2, color=ink)
        tint = tuple(bytes.fromhex(accent.lstrip("#")))
        panels.append((x, image, top_bar, pore_bar, value, tint))

    label(.045, .134, "Pigment on each sheet", size=13.2, weight="bold")
    for x, text, colour in ((.235, "Bound at surface", bound), (.411, "Bound in pores", pore), (.574, "Still mobile", mobile)):
        fig.add_artist(Rectangle((x, .135), .012, .017, transform=fig.transFigure, color=colour, lw=0))
        label(x + .019, .134, text, size=12.5)
    label(.045, .067, "Colour shows how the paint would look if dried in place. Binding and pore passage rates are illustrative.",
          size=12.5, color=note)
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = FFMpegWriter(fps=FPS, codec="libx264", extra_args=["-pix_fmt", "yuv420p", "-crf", "18",
                                                                   "-threads", "4", "-movflags", "+faststart"])
    try:
        with TemporaryDirectory(dir=path.parent) as work:
            encoded = Path(work)/path.name
            with writer.saving(fig, str(encoded), 120):
                count = draw_frames(samples, panels, timer, phase, width, writer)
            encoded.replace(path)
    finally:
        plt.close(fig)
    print(f"{count} frames at {FPS} fps, {END_S:g} s physical duration")
    for name, data in zip(MATERIALS, samples):
        at_lift = next(f for f in data if f.time == LIFT_S)
        bound_at_lift = (at_lift.surface_bound + at_lift.pore_bound)/at_lift.supplied
        last = data[-1]
        print(f"{name}: {bound_at_lift:.1%} bound at lift. At {END_S:g} s, "
              f"{last.supplied:.6f} µg delivered, {last.surface_bound:.6f} µg bound at surface, "
              f"{last.pore_bound:.6f} µg bound in pores, {last.water:.6f} µg water left")


def draw_frames(samples, panels, timer, phase, width, writer):
    from examples.shared.brush_view import show_brush

    groups = zip(*samples)
    opening = next(groups)
    sequence = [(opening, approach(i/12.), "Brush approaching") for i in range(12)]
    sequence.append((opening, opening[0].pose, "Touch down"))
    for group in groups:
        t = group[0].time
        if t < LIFT_S:
            stage = "Brush in motion"
        elif t < EXIT_S:
            stage = "Lifting the brush"
        elif group[0].water > 0.:
            stage = "Brush lifted   ·   drying"
        else:
            stage = "Dry paper"
        sequence.append((group, group[0].pose, stage))
    for group, pose, stage in sequence:
        t = group[0].time
        timer.set_text(f"{t:.1f} s")
        phase.set_text(stage)
        for frame, (x, image, top_bar, pore_bar, value, tint) in zip(group, panels):
            panel = np.asarray(Image.fromarray(frame.rgb).resize(tuple(length*PANEL_PX_PER_MM for length in SIZE_MM),
                                                                Image.Resampling.BILINEAR))
            if pose is not None:
                panel = show_brush(panel, PANEL_PX_PER_MM, pose.toe, pose.heading, pose.depth, pose.lift, tint,
                                   footprint=pose.footprint)
            image.set_data(panel)
            if frame.supplied:
                a = frame.surface_bound / frame.supplied
                b = frame.pore_bound / frame.supplied
                value.set_text(f"{a:.0%} at surface    ·    {b:.0%} in pores")
            else:
                a = b = 0.
                value.set_text("Awaiting first contact")
            top_bar.set_width(width*a)
            pore_bar.set_x(x + width*a)
            pore_bar.set_width(width*b)
        writer.grab_frame()
    for _ in range(FPS):
        writer.grab_frame()
    return len(sequence) + FPS


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "three-materials.mp4")
    render(parser.parse_args().output)
