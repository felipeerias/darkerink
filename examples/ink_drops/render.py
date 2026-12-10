# SPDX-License-Identifier: MPL-2.0
"""Render the Xuan finite-drop comparison and two-formulation rewetting replay."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.colors import AsinhNorm, LinearSegmentedColormap, ListedColormap
import numpy as np
from scipy import ndimage

from reference.cases.painting.ink_drops import PAPERS, SOOT_EDGE, rewet, run_drop


OUT = Path(__file__).resolve().parent
SOOT = LinearSegmentedColormap.from_list("soot", ["#fbf9f3", "#d4cec0", "#87877e", "#3c4240", "#121a1a"])
BLUE = LinearSegmentedColormap.from_list("sheet_water", ["#fbf9f3", "#c8dede", "#7db3be", "#377d91", "#194559"])
ACCENT = "#ae4b35"


def extent(shape, spacing):
    a = np.array(shape) * spacing / 2
    return (-a[1], a[1], -a[0], a[0])


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": "#343d3e", "text.color": "#202b2c",
                         "xtick.color": "#546264", "ytick.color": "#546264",
                         "axes.edgecolor": "#adb5b2", "figure.facecolor": "white"})


def finite_drops(path):
    results = [run_drop(p, "spreading_pool") for p in PAPERS]
    fig = plt.figure(figsize=(10, 6.3))
    grid = fig.add_gridspec(2, 3, left=.075, right=.88, bottom=.11, top=.84,
                            height_ratios=(3.4, 1.45), hspace=.66, wspace=.24)
    fig.text(.06, .96, "Finite ink drops on three Xuan papers", fontsize=19, weight="bold", va="top")
    fig.text(.06, .905, "50 µL per drop   ·   assumed soot concentration 10 µg/µL   ·   model dry times")
    upper = []
    norm = AsinhNorm(linear_width=.06, vmin=0., vmax=max(f.max() for f, _ in results))
    for j, ((field, row), paper) in enumerate(zip(results, PAPERS)):
        ax = fig.add_subplot(grid[0, j])
        upper.append(ax)
        box = extent(field.shape, .6)
        im = ax.imshow(field, origin="lower", extent=box, norm=norm, cmap=SOOT)
        ax.contour(field, [SOOT_EDGE], colors=[ACCENT], linewidths=.72, origin="lower", extent=box)
        ax.set(xlim=(-32,32), ylim=(-32,32), xticks=(-25,0,25), yticks=(-25,0,25), xlabel="x (mm)")
        if j == 0:
            ax.set_ylabel("y (mm)")
        ax.set_title(f"{paper.name}  ·  {row['dry_time_s']:.0f} s", size=11)
    cax = fig.add_axes([.91, upper[0].get_position().y0, .012, upper[0].get_position().height])
    bar = fig.colorbar(im, cax=cax)
    ticks = [v for v in (0, .05, .2, .5, 1., 2., 4.) if v <= norm.vmax]
    bar.set_ticks(ticks, labels=[f"{v:g}" for v in ticks])
    bar.set_label("Deposited soot (µg/mm²)")
    lower = grid[1, :].subgridspec(1,2,wspace=.35)
    for k, (key, obs, title) in enumerate([
            ("area_cm2", [p.area_cm2 for p in PAPERS], "Stain area (cm²)"),
            ("edge_percent", [p.edge_percent for p in PAPERS], "Radial irregularity (%)")]):
        ax = fig.add_subplot(lower[0,k])
        preds = [r[key] for _, r in results]
        for j, (a, b) in enumerate(zip(obs,preds)):
            ax.plot([a,b],[j,j],color="#b3b7b0",linewidth=1.5,zorder=1)
        ax.scatter(obs, range(3), marker="o", facecolor="white", edgecolor="#283b40",
                   s=43,label="Published",zorder=2)
        ax.scatter(preds, np.arange(3), marker="x", color=ACCENT, s=32,
                   label="Simulated",zorder=3)
        ax.set(yticks=range(3), yticklabels=[p.name for p in PAPERS], ylim=(2.4,-.4), xlabel=title)
        ax.grid(axis="x",linewidth=.45,alpha=.3)
        if k == 0:
            ax.legend(loc="lower left", bbox_to_anchor=(0,1.02), ncol=2, frameon=False,
                      borderaxespad=0, fontsize=8)
    fig.text(.06,.019,"Qianlong sets two coefficients. Bamboo and Jingpi are reserved. "
             "The rust contour marks the simulated visibility threshold.", fontsize=8)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def rewetting(path):
    times = np.arange(0,1201,20)
    series = [rewet(release_per_s=k, frame_times=times) for k in (.02, 0.)]
    fig, axes = plt.subplots(2, 2, figsize=(8., 6.0))
    fig.subplots_adjust(left=.075, right=.84, top=.82, bottom=.14, wspace=.18, hspace=.33)
    fig.text(.06,.965,"Clean water on a dry ink stroke",fontsize=19,weight="bold",va="top")
    fig.text(.06,.907,"4 µL assumed dose   ·   3 µg/mm² initial stroke   ·   model clock")
    clock = fig.text(.96,.96,"",ha="right",va="top",size=12,weight="bold")
    pictures = []
    outside_edges = []
    for j, (snaps, mark, _) in enumerate(series):
        box = extent(mark.shape, .3)
        for r in range(2):
            ax=axes[r,j]
            solid = r == 1
            pic=ax.imshow(snaps[0][r], origin="lower", extent=box, cmap=SOOT if solid else BLUE,
                          norm=AsinhNorm(linear_width=.025 if solid else 1., vmin=0.,
                                         vmax=3. if solid else snaps[0][0].max()))
            pictures.append((pic,j,r))
            if solid:
                edge = ax.imshow(np.zeros_like(mark), origin="lower", extent=box,
                                 cmap=ListedColormap(["none", "#318284"]), vmin=0., vmax=1.,
                                 interpolation="nearest", alpha=.85)
                outside_edges.append(edge)
            ax.contour(mark,[.05],origin="lower",extent=box,colors=[ACCENT],linewidths=.7)
            ax.set(xlim=(-13,13), ylim=(-12,15), xticks=(-10,0,10), yticks=(-10,0,10),
                   ylabel="y (mm)" if j==0 else "", xlabel="x (mm)" if solid else "")
            if r == 0:
                ax.set_title(["CM  ·  commercial ink","CG  ·  gelatin–chitosan ink"][j], size=11)
            if j == 1:
                pos=ax.get_position()
                cb=fig.colorbar(pic, cax=fig.add_axes([.87,pos.y0,.014,pos.height]))
                ticks = [0,.05,.25,1,3] if solid else [0,1,10,100,500]
                cb.set_ticks(ticks, labels=[f"{v:g}" for v in ticks])
                cb.set_label(["Water (µg/mm²)", "Total soot (µg/mm²)"][r])
    fig.text(.06,.027,"Rust outlines the old stroke. Teal marks soot above 0.025 µg/mm² beyond it. Experimental timing is unreported.",
             fontsize=8)
    # Include a clean pre-drop reference so the observer can distinguish the
    # initially deposited stroke from pigment redeposited beyond its boundary.
    writer = FFMpegWriter(fps=10, codec="libx264", extra_args=["-pix_fmt","yuv420p","-crf","19"])
    with writer.saving(fig, str(path), dpi=125):
        for index in [-1]*6 + list(range(len(times))) + [len(times)-1]*8:
            clock.set_text("Before drop" if index < 0 else f"{times[index]} s")
            for pic,j,r in pictures:
                snaps,mark,_ = series[j]
                value=(np.zeros_like(mark) if r==0 else mark) if index<0 else snaps[index][r]
                pic.set_data(value)
                if r == 1:
                    visible = value >= SOOT_EDGE
                    outside_edges[j].set_data(visible & ~ndimage.binary_erosion(visible) & (mark == 0.))
            writer.grab_frame()
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["drops","rewet","both"], nargs="?", default="both")
    parser.add_argument("--out", type=Path, default=OUT)
    args=parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    style()
    if args.case in ("drops","both"):
        finite_drops(args.out / "finite-drops.png")
    if args.case in ("rewet","both"):
        rewetting(args.out / "rewetting.mp4")
