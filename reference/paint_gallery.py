# SPDX-License-Identifier: MPL-2.0
"""Regenerate the v1 flowering-branch figure and its film from the canonical steps."""
import argparse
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
SCENE = HERE/"scenes"/"flowering-branch.json"
INK = "#233534"
MUTED = "#53615c"
EXTENT = (0,72,48,0)
WATER = PowerNorm(.55, vmin=0., vmax=95., clip=True)


def run():
    painting = Painting(json.loads(SCENE.read_text()))
    # Sample completed physical steps; changing the movie sample list cannot
    # change a solver step, source, mass balance or final image.
    requested = np.unique(np.r_[np.linspace(0,20,30),np.linspace(20,699,14),
                                np.linspace(700,718,32),np.linspace(718,1299,12),
                                [1300,1302,1305], np.linspace(1308,2200,17)])
    frames = []
    cursor = 0
    def capture(p):
        nonlocal cursor
        t = p.sheet.time_s
        if cursor == len(requested) or t < requested[cursor]:
            return
        frames.append((t,p.image(),p.sheet.surface_water.copy(),p.sheet.pore_water.copy()))
        cursor = np.searchsorted(requested,t,side="right")
    capture(painting)
    painting.advance_to(2200., on_step=capture)
    return frames, painting.observe()


def stage(t):
    if t < 1:
        return "Prewet the paper"
    if t < 14:
        return "Brush in the leaves"
    if t < 20:
        return "Deposit carmin on damp paper"
    if t < 700:
        return "First wash dries"
    if t < 718:
        return "Overpaint the dry wash"
    if t < 1300:
        return "Ink and ochre dry"
    if t < 1305:
        return "Rewet the first flower"
    if t < 2200:
        return "Lift surface liquid and dry"
    return "Dry sheet"


def plate(ax, data, title, *, water=False, scale=False):
    kwargs = {"cmap":"Blues","norm":WATER} if water else {}
    im = ax.imshow(data, origin="upper", extent=EXTENT, interpolation="nearest", **kwargs)
    ax.set_title(title, loc="left", color=INK, size=11, pad=7)
    ax.set(xticks=[],yticks=[])
    for spine in ax.spines.values():
        spine.set_edgecolor("#ced5d0")
    if scale:
        ax.plot([56,66],[43,43],color=INK,lw=2)
        ax.text(61,41.5,"10 mm",ha="center",color=INK,fontsize=9)
    return im


def figure(frames, stats, path):
    snapshots = {t:(im,s,p) for t,im,s,p in frames}
    fig = plt.figure(figsize=(12,6.4))
    grid=fig.add_gridspec(2,3,width_ratios=(2.16,1,1),left=.045,right=.966,top=.82,bottom=.20,
                          wspace=.16,hspace=.58)
    fig.text(.045,.915,"Ink and watercolour on one sheet",weight="bold",size=23,color=INK)
    fig.text(.045,.86,"Flowering branch   ·   72 × 48 mm   ·   CPU reference v1",size=11,color=MUTED)
    final=snapshots[2200.][0]
    plate(fig.add_subplot(grid[:,0]), final,"Final dry mark  ·  2,200 s",scale=True)
    plate(fig.add_subplot(grid[0,1]),snapshots[20.][0],"Wet wash  ·  20 s")
    plate(fig.add_subplot(grid[0,2]),snapshots[718.][0],"Ink over dry wash  ·  718 s")
    water = plate(fig.add_subplot(grid[1,1]),snapshots[20.][1],"Surface water  ·  20 s",water=True)
    plate(fig.add_subplot(grid[1,2]),snapshots[20.][2],"Pore water  ·  20 s",water=True)
    cb=fig.colorbar(water,cax=fig.add_axes((.558,.157,.375,.013)),orientation="horizontal",ticks=[0,5,20,50,95])
    cb.set_label("Water loading (µg/mm²)",fontsize=9)
    cb.ax.tick_params(labelsize=8)
    fig.text(.045,.092,"The four colourants are carbon, permanent carmin, ultramarine and yellow ochre.",fontsize=10,color=INK)
    fig.text(.045,.053,f"The final rewet and lift removed {stats['lifted_water_ug']:.0f} µg of surface water. Wet colour panels show diffuse tone if dried in place.",fontsize=9,color=MUTED)
    fig.savefig(path,dpi=160)
    plt.close(fig)


def movie(frames,path):
    fig=plt.figure(figsize=(12,5.5))
    grid=fig.add_gridspec(1,3,width_ratios=(1.45,1,1),left=.045,right=.96,bottom=.25,top=.78,wspace=.12)
    fig.text(.045,.903,"Painting a flowering branch",size=22,color=INK,weight="bold")
    fig.text(.045,.844,"Finite brush loads   ·   two water layers   ·   four colourants",color=MUTED,fontsize=11)
    _,im,sw,pw=frames[0]
    views=[plate(fig.add_subplot(grid[0,0]),im,"Dry-equivalent colour",scale=True),
           plate(fig.add_subplot(grid[0,1]),sw,"Surface water",water=True),
           plate(fig.add_subplot(grid[0,2]),pw,"Pore water",water=True)]
    cb=fig.colorbar(views[1],cax=fig.add_axes((.51,.237,.40,.018)),orientation="horizontal",ticks=[0,5,20,50,95])
    cb.set_label("Water loading (µg/mm²)",fontsize=9)
    status=fig.text(.045,.134,"",size=14,color=INK,weight="bold")
    fig.text(.045,.053,"Physical time advances faster between painting operations. All panels are sampled at the same solver step.",fontsize=9,color=MUTED)
    writer=FFMpegWriter(fps=9,codec="libx264",extra_args=["-pix_fmt","yuv420p","-crf","18","-movflags","+faststart"])
    with writer.saving(fig,str(path),100):
        for t,im,sw,pw in frames:
            for view,data in zip(views,(im,sw,pw)):
                view.set_data(data)
            status.set_text(f"{t:,.1f} s     {stage(t)}")
            writer.grab_frame()
        for _ in range(7):
            writer.grab_frame()
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=HERE/"gallery")
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    frames,stats=run()
    figure(frames,stats,args.out/"painting-v1.png")
    movie(frames,args.out/"painting-v1.mp4")


if __name__=="__main__":
    main()
