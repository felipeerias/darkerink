# SPDX-License-Identifier: MPL-2.0
"""Audit the existing crossed strokes at equal RMS height and different lateral scales."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from reference.tooth_fluidity import PPM, REFERENCE_HEIGHT_UM, prepare, simulate
from .measure_arches_relief import remove_plane

FLOW = .25
SMOOTH_MM = .6


def correlation_length(z, dx):
    """First interpolated lag where axial autocovariance falls to 1/e of lag zero."""
    centred = z-z.mean()
    var = np.mean(centred**2)
    previous = 1.
    threshold = np.exp(-1.)
    for lag in range(1, z.shape[1]//2):
        value = np.mean(centred[:,:-lag]*centred[:,lag:])/var
        if value <= threshold:
            return (lag-1+(previous-threshold)/(previous-value))*dx
        previous = value
    raise ValueError('The patch does not resolve the correlation length')


def comparison_bed(z, ppm):
    # Change the horizontal scales, then restore the datum and sampled RMS height.
    broad = gaussian_filter(z.astype(float),SMOOTH_MM*ppm,mode='reflect')
    return (broad-broad.mean())*(np.std(z,dtype=float)/broad.std())+np.mean(z,dtype=float)


def run_case(case, *, trial):
    height, broader = case
    bed = trial.reference_relief
    if broader:
        bed = comparison_bed(bed,trial.ppm)
    rgb, stats = simulate((height,FLOW),trial=replace(trial,reference_relief=bed))
    return rgb, stats


def patch_statistics(bed, ppm):
    """Measure the local relief in patches sized like the strip in Duncan Fig. 2a."""
    rows, cols = round(.7*ppm), round(1.5*ppm)
    heights, slopes = [], []
    for y in range(0, bed.shape[0]-rows+1, rows):
        for x in range(0, bed.shape[1]-cols+1, cols):
            patch = remove_plane(bed[y:y+rows, x:x+cols])
            dy, dx = np.gradient(patch, 1000/ppm)
            heights.append(patch.std())
            slopes.append(np.sqrt(np.mean(dx**2+dy**2)))
    return np.percentile(heights,(10,50,90)), np.percentile(slopes,(10,50,90))


def figure(path, beds, rgb, ppm):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2,2,figsize=(10,4.8),gridspec_kw={'height_ratios':[1,1.25]},
                             sharex=True,sharey='row',layout='constrained')
    names = ('Original fibre relief','Broader relief, same RMS height')
    x = (np.arange(beds[0].shape[1])+.5)/ppm
    centre_row = round(24*ppm)
    for col,(name,bed,image) in enumerate(zip(names,beds,rgb)):
        ax = axes[0,col]
        ax.plot(x,bed[centre_row]-bed.mean(),color='#594c39',lw=1.3)
        ax.axhline(0,color='.8',lw=.65)
        ax.set_title(name,fontsize=13)
        ax.grid(axis='y',alpha=.16)
        axes[1,col].imshow(image[17*ppm:31*ppm,11*ppm:35*ppm],
                           interpolation='nearest',extent=(11,35,31,17))
        axes[1,col].set_xlabel('Position across sheet (mm)')
    axes[0,0].set_ylabel('Surface height (µm)')
    axes[1,0].set_ylabel('Position down sheet (mm)')
    axes[0,0].set_xlim(11,35)
    fig.suptitle(f'Equal-height paper relief under identical brush strokes  ·  '
                 f'{np.std(beds[0]):.2f} µm sampled RMS',fontsize=15)
    # The images have equal physical scales in x and y. Align each profile
    # with the visible image rectangle after Matplotlib fits that aspect ratio.
    fig.canvas.draw()
    fig.set_layout_engine(None)
    for profile, swatch in axes.T:
        top, bottom = profile.get_position(), swatch.get_position()
        profile.set_position([bottom.x0, top.y0, bottom.width, top.height])
    fig.savefig(path,dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figure',type=Path)
    parser.add_argument('--jobs',type=int,default=3)
    args = parser.parse_args()
    trial = prepare(PPM)
    cases = [(0.,False),(.5,False),(.5,True),(REFERENCE_HEIGHT_UM,False),(REFERENCE_HEIGHT_UM,True)]
    with ProcessPoolExecutor(max_workers=args.jobs) as workers:
        results = list(workers.map(partial(run_case,trial=trial),cases))
    flat = results[0][0].astype(float)
    roi = np.s_[round(22.5*PPM):round(25.5*PPM),14*PPM:18*PPM]
    original = trial.reference_relief.astype(float)
    broader = comparison_bed(original,PPM)
    for bed in (original,broader):
        sy,sx = np.gradient(bed/1000.,1/PPM)
        print(f'Sq {bed.std():.5f} µm, RMS slope {np.sqrt(np.mean(sx**2+sy**2)):.5f}, '
              f'x/y 1/e lag {correlation_length(bed,1/PPM):.3f}/{correlation_length(bed.T,1/PPM):.3f} mm')
        heights, slopes = patch_statistics(bed,PPM)
        print(f'Local 1.5 × 0.7 mm patches, 10th/50th/90th percentiles: '
              f'Sq {heights.round(3)} µm, RMS slope {slopes.round(5)}')
    for (height,broad),(rgb,stats) in zip(cases,results):
        # This second observable has no spatial high-pass filter. Use all three RGB channels.
        optical_rms = np.sqrt(np.mean((rgb[roi]-flat[roi])**2))
        print(f'{height:g} µm nominal, broader={broad}: sampled Sq {stats.tooth_sample_rms_um:.4f} µm, '
              f'fine blue {stats.fine_blue_variation_percent:.3f}%, '
              f'blue transverse RMS width {stats.blue_transverse_rms_mm:.4f} mm, '
              f'RGB RMS difference from level bed {optical_rms:.3f}/255')
    if args.figure:
        figure(args.figure,(original,broader),(results[-2][0],results[-1][0]),PPM)


if __name__=='__main__':
    main()
