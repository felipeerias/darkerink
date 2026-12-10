# SPDX-License-Identifier: MPL-2.0
"""Render the strip benchmark directly from the conservative model and its virtual scans."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
from matplotlib.colors import PowerNorm
from matplotlib.ticker import MaxNLocator
import numpy as np

from reference.cases.strips.ink_strip import (CONDITIONS, DEPTH, EXTINCTION, FROZEN_D, HEIGHT, IMMERSION,
                        METRICS, PITCH, RATIO, WIDTH, dry_scan, measurements, simulate)


OUT = Path(__file__).resolve().parent
TEAL = "#14786c"
OCHRE = "#a9571f"
INK = "#263136"
H = .25


def static(path, fields):
    fig = plt.figure(figsize=(11.4, 5.8), facecolor="white")
    layout = fig.add_gridspec(3, 3, left=.078, right=.96, top=.81, bottom=.14,
                              width_ratios=(1,1,1.45), wspace=.33, hspace=.83)
    fig.text(.056,.95,"Japanese ink strips after drying",fontsize=20,weight="bold",color=INK)
    fig.text(.056,.895,"60 s immersion  ·  same paper realisation and physical scale  ·  common-mobility model",color="#4a555a")
    fig.text(.056,.052,"Open diamonds mark the published mean dark rise. Error bars show one specimen standard deviation (five strips).",fontsize=9)
    labels = ("Stock","20× diluted")
    results = {}
    for i, (condition, d) in enumerate(fields.items()):
        scan, line = dry_scan(d, H)
        results[condition] = measurements(d,H,condition)
        ax = fig.add_subplot(layout[:,i])
        ext = (0., scan.shape[1]*PITCH, (line-scan.shape[0])*PITCH, line*PITCH)
        ax.imshow(scan, extent=ext, origin="upper", cmap="gray",vmin=0,vmax=255,interpolation="nearest")
        obs = CONDITIONS[condition][METRICS[0]]
        ax.errorbar(19.4,obs["mean"], yerr=obs["sd"],color=OCHRE,fmt="D",mfc="white",ms=5,capsize=3)
        ax.axhline(0,color=TEAL,ls="--",lw=.9)
        ax.set(xlim=(0,WIDTH),ylim=(-DEPTH,26),title=labels[i],xlabel="Width (mm)",xticks=(0,10,20))
        if i==0:
            ax.set_ylabel("Height above immersion line (mm)")
        else:
            ax.tick_params(labelleft=False)
    for j,(metric,title) in enumerate(zip(METRICS,("Maximum dark rise (mm)","Additional pale extent (mm)","Dark-edge box dimension"))):
        ax=fig.add_subplot(layout[j,2])
        means=[c[metric]["mean"] for c in CONDITIONS.values()]
        deviations=[c[metric]["sd"] for c in CONDITIONS.values()]
        ax.errorbar(means,[1.08,.08],xerr=deviations,fmt="D",color=OCHRE,mfc="white",capsize=3,ms=5,label="Measured")
        for y,(key,r) in zip((.92,-.08),results.items()):
            if r[metric] is not None:
                ax.scatter(r[metric],y,s=27,color=TEAL,label="Simulated" if key=="stock" else None)
        ax.set(yticks=(1,0),yticklabels=("Stock","Diluted"),ylim=(-.45,1.45))
        ax.set_title(title,fontsize=10,loc="left",weight="bold")
        ax.grid(axis="x",alpha=.16)
        ax.spines[["right","top","left"]].set_visible(False)
        if j==0:
            handles,labs=ax.get_legend_handles_labels()
            ax.legend(handles,labs,frameon=False,ncol=2,fontsize=8,loc="lower left",bbox_to_anchor=(0,1.26))
    fig.savefig(path,dpi=160)
    plt.close(fig)


def movie(path, frames, dry_by):
    frames=[row for row in frames if row[0] < dry_by]+[next(row for row in frames if row[0]>=dry_by)]
    fig=plt.figure(figsize=(11.2,5.8),dpi=112)
    grid=fig.add_gridspec(2,4,left=.068,right=.975,bottom=.22,top=.77,hspace=.43,
                          height_ratios=(1,.057),wspace=.25)
    fig.text(.056,.939,"From an ink bath to a dry strip",fontsize=20,weight="bold",color=INK)
    fig.text(.056,.885,"Stock ink  ·  14.5% solids by mass  ·  wire side  ·  model time advances faster during drying",fontsize=10)
    status=fig.text(.056,.092,"",fontsize=12,weight="bold",color=TEAL)
    fig.text(.056,.039,"Tone uses the dry-scan response to all solids present. Wet gloss and the drying clock have no matched measurements.",fontsize=9)
    titles=("Water","Mobile ink solids","Deposited ink solids","Tone if dried now")
    cmaps=("Blues","magma_r","cividis_r","gray")
    vmax=[max(np.max(r[i]) for r in frames) for i in (1,2,3)]+[255.]
    images=[]
    region=(0.,WIDTH,-DEPTH,HEIGHT-DEPTH)
    for j,(title,cmap,maximum) in enumerate(zip(titles,cmaps,vmax)):
        ax=fig.add_subplot(grid[0,j])
        norm=PowerNorm(.5 if j in (1,2) else 1.,vmin=0.,vmax=maximum)
        im=ax.imshow(np.zeros_like(frames[0][1]),origin="lower",extent=region,cmap=cmap,norm=norm,interpolation="nearest")
        images.append(im)
        ax.axhline(0,color="#4e8b80",lw=.8,ls="--")
        ax.set(ylim=(-5,25),xticks=(0,10,20),title=title,xlabel="Width (mm)")
        if not j:
            ax.set_ylabel("Height above immersion line (mm)")
        else:
            ax.tick_params(labelleft=False)
        cb=fig.colorbar(im,cax=fig.add_subplot(grid[1,j]),orientation="horizontal")
        cb.locator=MaxNLocator(nbins=4)
        cb.update_ticks()
        cb.set_label("Scanner level" if j==3 else "µg/mm²",fontsize=9)
        cb.ax.tick_params(labelsize=8)
    writer=FFMpegWriter(fps=10,codec="libx264",extra_args=["-pix_fmt","yuv420p","-crf","19","-movflags","+faststart"])
    # Fixed even pixel dimensions for H.264 and common browser players.
    with writer.saving(fig,str(path),100):
        for t,w,m,d in frames:
            for im,array in zip(images,(w,m,d,255.*np.exp(-EXTINCTION*(m+d)))):
                im.set_data(array)
            phase="Dry" if t>=dry_by else ("Immersion" if t<IMMERSION else "Withdrawn · drying")
            status.set_text(f"{phase}     {t:,.0f} s")
            writer.grab_frame()
        for _ in range(7):
            writer.grab_frame()
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=OUT)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    sheet,frames,dry_by=simulate(FROZEN_D["common"],h=H,frames=True)
    # The primary model has concentration-independent hydraulics and linear
    # solids exchange. A separate dilute run is used for its measured scan.
    dilute,_,_=simulate(FROZEN_D["common"],"diluted",h=H)
    np.testing.assert_allclose(dilute.deposited,sheet.deposited*(RATIO["diluted"]/RATIO["stock"]),atol=1.e-11)
    static(args.out/"japanese-strips.png", {"stock":sheet.deposited,"diluted":dilute.deposited})
    movie(args.out/"strip-immersion.mp4",frames,dry_by)


if __name__=="__main__":
    main()
