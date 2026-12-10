# SPDX-License-Identifier: MPL-2.0
"""Plot observed geometry from two separate robot-painted turns."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from reference.cases.painting.brush_turn_benchmark import centre_trajectory, observations, read_rows, thin_deposit_edges


def plot(path):
    fig, (thick, thin) = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    x, y = observations()
    radius = np.mean([float(row["radius_mm"]) for row in read_rows("radii.csv")])
    sections = [row for row in read_rows("thin-sections.csv") if row["gray_threshold"] == "128"]
    x_thin = np.array([float(row["station_widths"]) for row in sections])
    edges = np.array([[float(row["upper_edge_widths"]), float(row["lower_edge_widths"])]
                      for row in sections])
    thin.vlines(x_thin, *edges.T, color="black", lw=4, alpha=.7, label="Painted range")
    thick.scatter(x, y, s=30, color="black", zorder=4, label="Traced centreline")
    for turning, label, colour, shift in ((False, "Flat root", "#b25120", -.08),
                                         (True, "Centroid", "#236e90", .08)):
        curve = centre_trajectory(turning, .0625, radius)
        thick.plot(*curve.T, color=colour, lw=2.2, label=label)
        bounds = thin_deposit_edges(turning, 32, x_thin)
        thin.vlines(x_thin + shift, *bounds.T, color=colour, lw=2.5, label=label)
    thick.set(title="10 mm setting · matched centre lag", xlabel="Right of incoming arm (mm)",
              ylabel="Below outgoing arm (mm)", xlim=(-6, 40), ylim=(14, -1), aspect="equal")
    thin.set(title="3 mm setting · native footprints", xlabel="Right of incoming arm (stroke widths)",
             ylabel="Below outgoing arm (stroke widths)", xlim=(.55, 6.45), ylim=(2.45, -.8))
    thin.legend(loc="lower center", bbox_to_anchor=(.5, -.29), ncol=3,
                frameon=False, fontsize=8, handlelength=1.3, columnspacing=1)
    thick.legend(frameon=False, fontsize=9)
    for axis in (thin, thick):
        axis.axhline(0, color=".62", lw=.8, ls=":")
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(__file__).with_name("brush-turns.png"))
