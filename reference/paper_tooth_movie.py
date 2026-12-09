# SPDX-License-Identifier: MPL-2.0
"""Render the same two brush paths on flat and toothed paper at common physical times."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.colors import PowerNorm
import numpy as np

from .painting import Painting

HERE = Path(__file__).resolve().parent
SCENE = HERE/"scenes"/"paper-tooth.json"


def snapshots(scene):
    painting = Painting(scene)
    # Both runs use the scene's normal integration steps. Record at common
    # completed steps without adding intermediate stops to the simulation.
    targets = np.unique(np.r_[np.linspace(0,3,25), np.linspace(3,6,8), np.linspace(6,9,25),
                               np.linspace(9,40,20), np.linspace(40,120,12), np.linspace(120,400,14)])
    result = {}
    cursor = 0
    def capture(p):
        nonlocal cursor
        t = p.sheet.time_s
        if cursor < len(targets) and t >= targets[cursor]:
            result[t] = (p.sheet.surface_water.copy(), p.image())
            cursor = int(np.searchsorted(targets,t,side="right"))
    capture(painting)
    painting.advance_to(scene["observations_s"][-1], on_step=capture)
    return result, painting.sheet.elevation_um


def render(path):
    scene = json.loads(SCENE.read_text())
    flat_scene = deepcopy(scene)
    flat_scene["relief"]["rms_um"] = 0.
    flat, _ = snapshots(flat_scene)
    textured, height = snapshots(scene)
    if flat.keys() != textured.keys():
        raise ArithmeticError("Flat and toothed film observations are out of sync")

    fig = plt.figure(figsize=(12,6.7))
    grid = fig.add_gridspec(2, 3, left=.04, right=.965, top=.80, bottom=.19, hspace=.24, wspace=.13)
    fig.text(.04,.93,"Two brush marks on flat and toothed paper",weight="bold",size=21,color="#213934")
    fig.text(.04,.875,"Ultramarine  ·  same brush paths and initial loads  ·  18 × 12 mm sheets",size=11,color="#52645c")
    extent = (0,18,12,0)
    def panel(position, title, data, **options):
        ax = fig.add_subplot(position)
        image = ax.imshow(data, extent=extent, interpolation="nearest", origin="upper", **options)
        ax.set(xticks=[], yticks=[])
        ax.set_title(title,loc="left",fontsize=11)
        for edge in ax.spines.values():
            edge.set_color("#aebbb7")
        return image

    limit = np.max(abs(height))
    bed = panel(grid[0,0], "Paper elevation",height,cmap="BrBG_r",vmin=-limit,vmax=limit)
    bed.axes.plot([13.5,16.5],[10.6,10.6],color="black",lw=2)
    bed.axes.text(15.,9.9,"3 mm",ha="center",fontsize=8)
    bedbar = fig.colorbar(bed, cax=fig.add_axes((.062,.467,.245,.012)),orientation="horizontal")
    bedbar.ax.tick_params(labelsize=7)
    bedbar.set_label("Elevation (µm)   ·   green indicates valleys",fontsize=8)
    water_norm = PowerNorm(.55,vmin=0,vmax=60,clip=True)
    images = []
    for col, values, caption in ((1,flat,"Flat"),(2,textured,"26 µm RMS tooth")):
        water = panel(grid[0,col],caption+"  ·  surface water",values[0.][0],cmap="Blues",norm=water_norm)
        tone = panel(grid[1,col],caption+"  ·  colour",values[0.][1])
        images.append((water,tone))
    waterbar = fig.colorbar(images[0][0], cax=fig.add_axes((.47,.129,.405,.012)),orientation="horizontal",
                            ticks=[0,5,15,30,60],extend="max")
    waterbar.ax.tick_params(labelsize=8)
    waterbar.set_label("Surface water (µg/mm², equivalent to µm of water)",fontsize=9)
    stamp = fig.text(.045,.325,"",size=16,color="#174e45",weight="bold")
    phase = fig.text(.045,.27,"",size=11,color="#213934")
    fig.text(.04,.036,"Upper stroke starts with a full brush. Lower stroke starts partly depleted. Colour shows the diffuse tone if dried in place.",fontsize=9)
    path.parent.mkdir(exist_ok=True,parents=True)
    writer = FFMpegWriter(fps=9,codec="libx264",extra_args=["-pix_fmt","yuv420p","-crf","18","-movflags","+faststart"])
    with writer.saving(fig,str(path),100):
        for t in flat:
            for (water,tone), values in zip(images,(flat,textured)):
                water.set_data(values[t][0])
                tone.set_data(values[t][1])
            stamp.set_text(f"{t:,.1f} s")
            phase.set_text("Full brush" if t<3 else "Water redistributes" if t<6
                           else "Partly depleted brush" if t<9 else "Dry sheet" if t==400 else "Drying")
            writer.grab_frame()
        for _ in range(7):
            writer.grab_frame()
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"gallery"/"paper-tooth.mp4")
    render(parser.parse_args().output)
