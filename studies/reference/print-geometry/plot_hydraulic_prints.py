# SPDX-License-Identifier: MPL-2.0
"""Plot complete fixed-disk print_planar comparisons and the published observations."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt


HERE = Path(__file__).resolve().parent


def csv_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("power", type=Path, help="power-eight hydraulic control with linear drying")
    parser.add_argument("hydraulic", type=Path, help="model-text hydraulics with linear drying")
    parser.add_argument("table", type=Path, help="table hydraulics with linear drying")
    parser.add_argument("activity", type=Path, help="table hydraulics with activity-based drying")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.9))
    panels = [
        (axes[0, 0], "peak", "frequency_hz", "peak_excess_kg_kg", "predicted_peak_excess_kg_kg"),
        (axes[0, 1], "wet_end", "frequency_hz", "wet_end_mm", "downstream_mm"),
        (axes[1, 0], "cross_section", "speed_mm_s", "water_fwhm_mm", "predicted_water_fwhm_mm"),
        (axes[1, 1], "longitudinal", "x_downstream_mm", "centre_excess_kg_kg", "predicted_centre_excess_kg_kg"),
    ]
    for path, law, colour, style in ((args.power, "power", "#445670", "--"),
                                     (args.hydraulic, "text", "#b5501e", "-"),
                                     (args.table, "table", "#00615d", "-"),
                                     (args.activity, "table", "#15877f", "-.")):
        report = json.loads(path.read_text())
        if report["hydraulics"] != law or report["source"] != "fixed_disk":
            raise ValueError(f"Unexpected hydraulic law or source in {path}")
        drying = report["drying"]
        if (path == args.activity) != (drying != "linear"):
            raise ValueError(f"Unexpected drying law in {path}")
        names = {"power": "Power-eight", "text": "Model-text scale", "table": "Table scale"}
        label = names[law] + f", {drying} drying"
        readings = report["cases"]["1.0"]["observations"]
        for ax, kind, x, measured, predicted in panels:
            rows = sorted((r for r in readings if r["kind"] == kind and
                           (kind != "wet_end" or r["figure"] == "3.6b") and
                           (kind != "longitudinal" or r["frequency_hz"] == 100)), key=lambda r: r[x])
            if not rows:
                raise ValueError(f"Missing {kind} data in {path}")
            ax.plot([r[x] for r in rows], [r[predicted] for r in rows], style,
                    color=colour, linewidth=1.8, label=label)
            if path == args.power:
                ax.scatter([r[x] for r in rows], [r[measured] for r in rows], s=27,
                           facecolors="white", edgecolors="#161616", zorder=4, label="Measured")

    for ax, path, x, y in ((axes[0, 0], HERE/"moisture-peaks.csv", "frequency_hz", "peak_excess_kg_kg"),
                           (axes[0, 1], HERE/"author-simulation.csv", "frequency_hz", "author_simulated_wet_end_mm"),
                           (axes[1, 0], HERE.parent/"transport"/"venditti-dynamics-author-width.csv",
                            "speed_mm_s", "author_water_fwhm_mm")):
        rows = [r for r in csv_rows(path) if r.get("series", "author_simulation") == "author_simulation"
                and float(r["frequency_hz"]) >= 30]
        ax.scatter([float(r[x]) for r in rows], [float(r[y]) for r in rows],
                   marker="d", color="#885997", s=20, label="Authors’ coupled simulation")
    axes[0, 0].set(ylabel="Peak excess moisture (kg/kg)", xlabel="Drop frequency (Hz)")
    axes[0, 1].set(ylabel="Downstream wet end (mm)", xlabel="Drop frequency (Hz)")
    axes[0, 1].axhline(30., color=".65", linewidth=.8, zorder=0)
    axes[1, 0].set(xlabel="Paper speed (mm/s)", ylabel="Transverse FWHM at 20 mm (mm)", yscale="log")
    axes[1, 1].set(xlabel="Distance behind nozzle at 100 Hz (mm)", ylabel="Centreline excess moisture (kg/kg)")
    for ax, ticks in [(axes[0, 0], [30, 100, 300, 500, 1000]), (axes[0, 1], [30, 100, 300, 500, 1000]),
                      (axes[1, 0], [.05, .1, .2, .5, 1, 2, 5])]:
        ax.set_xscale("log")
        ax.set_xticks(ticks, labels=[str(t) for t in ticks])
        ax.tick_params(axis="x", which="minor", labelbottom=False)
    for ax in axes.flat:
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0., .09, 1., 1.))
    fig.savefig(args.output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
