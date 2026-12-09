# SPDX-License-Identifier: MPL-2.0
"""Plot the printed-line source comparison from three print_planar JSON runs."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt


def sweep(rows, kind, figure):
    relevant = [r for r in rows if r["kind"] == kind and r.get("figure") == figure]
    return sorted(relevant, key=lambda r: r["frequency_hz"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixed_disk", type=Path)
    parser.add_argument("adaptive_disk", type=Path)
    parser.add_argument("peak_matched_disk", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4), sharex=True)
    runs = [(args.fixed_disk, "Fixed disk", "#34415e", "-"),
            (args.adaptive_disk, "Expanding disk", "#c56a17", "--"),
            (args.peak_matched_disk, "Disk fitted to one peak", "#187a5e", "-.")]
    for i, (path, label, colour, style) in enumerate(runs):
        with path.open() as stream:
            rows = json.load(stream)["cases"]["1.0"]["observations"]
        for ax, kind, panel, measured, predicted in (
                (axes[0], "peak", "3.6a", "peak_excess_kg_kg", "predicted_peak_excess_kg_kg"),
                (axes[1], "wet_end", "3.6b", "wet_end_mm", "downstream_mm")):
            data = sweep(rows, kind, panel)
            frequencies = [r["frequency_hz"] for r in data]
            if frequencies != [30, 100, 300, 500, 1000]:
                raise ValueError(f"{path} must include the five frequencies at 0.05 mm/s")
            ax.plot(frequencies, [r[predicted] or 0. for r in data], style, color=colour, label=label)
            if i == 0:
                ax.scatter(frequencies, [r[measured] for r in data], color="white", edgecolor=".12",
                           zorder=5, label="Measured")
                if kind == "peak":
                    ax.scatter([100], [data[1][measured]], color=".12", zorder=6, label="Peak used for fit")
    base = Path(__file__).resolve().parent
    for ax, filename, column in [(axes[0], "moisture-peaks.csv", "peak_excess_kg_kg"),
                                 (axes[1], "author-simulation.csv", "author_simulated_wet_end_mm")]:
        with (base/filename).open() as stream:
            author = [r for r in csv.DictReader(stream) if r.get("series", "author_simulation") == "author_simulation"
                      and float(r["frequency_hz"]) >= 30]
        ax.plot([float(r["frequency_hz"]) for r in author], [float(r[column]) for r in author],
                color="#784493", linestyle=":", label="Published simulation")
    axes[0].set_ylabel("Maximum excess moisture (kg/kg)")
    axes[1].set_ylabel("Downstream wet end (mm)")
    axes[1].axhline(30., color=".65", linewidth=.75, zorder=0)
    axes[1].text(34, 30.7, "Print start", color=".42", fontsize=8)
    for ax in axes:
        ax.set(xscale="log", xlabel="Droplet frequency (Hz)", ylim=(0., None))
        ax.set_xticks([30, 100, 300, 500, 1000], labels=["30", "100", "300", "500", "1000"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=".92")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0., .14, 1., 1.))
    fig.savefig(args.output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
