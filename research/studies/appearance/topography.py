# SPDX-License-Identifier: MPL-2.0
"""Scan and surface measurements used by the Terschelling cold-press study."""
from pathlib import Path

import numpy as np


SCAN = Path(__file__).with_name("terschelling-relative-height.png")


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


def geometry(bed, ppm):
    dy, dx = np.gradient(bed, 1000/ppm)
    slope = np.hypot(dx, dy)
    # The smaller eigenvalue of the gradient tensor is along the ridges.
    tensor = [[np.mean(dx*dx), np.mean(dx*dy)], [np.mean(dx*dy), np.mean(dy*dy)]]
    values, axes = np.linalg.eigh(tensor)
    return dict(rms_slope=np.sqrt(np.mean(slope**2)), p95_slope=np.percentile(slope,95),
                ridge_axis_deg=np.rad2deg(np.arctan2(axes[1,0],axes[0,0])) % 180,
                gradient_variance_ratio=values[1]/values[0],
                correlation_x_mm=correlation_length(bed,1/ppm),
                correlation_y_mm=correlation_length(bed.T,1/ppm))
