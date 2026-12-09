# SPDX-License-Identifier: MPL-2.0
"""Draw the comparison from the frozen wash replay and digitised photograph measurements."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    fig, (wet, rim, valley) = plt.subplots(1, 3, figsize=(13, 4.25), layout="constrained")
    stages = ("I", "II", "III")
    rows = read("stains.json")["panels"]
    for stage_index, stage in enumerate(stages):
        for timing, offset, marker in (("early", -.10, "o"), ("late", .10, "s")):
            row = next(r for r in rows if (r["stage"], r["deposition_stage"]) == (stage, timing))
            values = [r["equivalent_diameter_mm"] for r in row["thresholds"]]
            wet.errorbar(stage_index+offset, values[1],
                         yerr=[[values[1]-min(values)], [max(values)-values[1]]],
                         color="#267368", fmt=marker, markersize=5, capsize=2,
                         label=f"Photo, {timing}" if stage_index == 0 else None)
            if row["thresholds"][1]["touched_edges"]:
                wet.annotate("", xy=(stage_index+offset, values[1]+4),
                             xytext=(stage_index+offset, values[1]+.5),
                             arrowprops={"arrowstyle":"->", "color":"#267368", "lw":.9})
    rows = [r for r in read("wet.json")["runs"] if r["spacing_mm"] == .625 and r["advancing"]]
    sizes = []
    for geom, share in (("grid", 1.), ("islands", .5), ("internal", 0.)):
        sizes.append(next(r["diameter_mm"][1] for r in rows if (r["geometry"], r["surface_share"]) == (geom, share)))
    wet.plot(range(3), sizes, color="#b24930", marker="D", ls="--", label="Advancing film")
    wet.set(xticks=range(3), xticklabels=["I\nPooled", "II\nCavities", "III\nInternal"],
            ylabel="Area-equivalent diameter (mm)", ylim=(0, 68), title="Stain size on prewetted paper")
    wet.legend(loc="lower left")
    observations = read("../appearance/observations.json")["profile"]
    radius = [r["relative_radius"] for r in observations]
    signal = [r["radial_intensity"] for r in observations]
    rim.plot(radius[::2], signal[::2], "o", color="#263238", markersize=4, label="Photo, fit")
    rim.plot(radius[1::2], signal[1::2], "o", markerfacecolor="white", markeredgecolor="#263238",
             markersize=5, label="Photo, reserved")
    results = read("rim.json")["refinement"]
    for h, dt, color in ((.05, 2.5, "#b24930"), (.025, 1.25, "#6967a3")):
        row = next(r for r in results if r["spacing_mm"] == h and r["dt_s"] == dt and r["rate_per_s"])
        rim.plot(radius, row["prediction"], color=color, label=f"Capture band, {h:.3f} mm")
    rim.set(xlabel="Radius / stain radius", ylabel="Radial camera signal", title="Dry half-stock pink rim")
    rim.legend(loc="upper left")
    grain = [r for r in read("granulation.json")["controls"] if r["spacing_mm"] == .0625]
    x = np.arange(len(grain))
    for index, (color, marker, name) in enumerate((("#226f66", "o", "Slow, filtered"),
                                                   ("#226f66", "^", "Slow, full passage"),
                                                   ("#ac4e32", "o", "Fast, filtered"),
                                                   ("#ac4e32", "^", "Fast, full passage"))):
        values = [r["rows"][index]["valley_fraction"] for r in grain]
        valley.plot(x, values, marker=marker, color=color, ls="--" if marker == "^" else "-", label=name)
    valley.set(xticks=x, xticklabels=[f'{r["target_rms_um"]:g}' for r in grain],
               xlabel="Paper RMS relief (µm)", ylabel="Dry pigment in lowest quarter",
               ylim=(.22, .75), title="Pigment capture and pore passage")
    valley.legend(loc="upper left")
    for ax in (wet, rim, valley):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
        ax.title.set_fontsize(12)
        ax.legend(fontsize=8, frameon=False)
    fig.savefig(HERE/"wash-comparison.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
