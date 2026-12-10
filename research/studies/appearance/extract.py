"""Recover selected figure readings from three primary PDFs with Poppler and Pillow."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import tempfile

from PIL import Image


def blue_y(image, x, top, bottom):
    # The blue line shares some pixels with the entropy trace in Fig. 4.
    ys = []
    for xx in range(round(x) - 1, round(x) + 2):
        for y in range(top, bottom):
            red, green, blue = image.getpixel((xx, y))
            if blue > 150 and blue - max(red, green) > 80:
                ys.append(y)
    if not ys:
        raise ValueError(f"No blue curve at x={x}")
    return statistics.median(ys)


def extract(wada, watercolor, followup):
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        for pdf, first, last, prefix in [(wada, 6, 7, "w"), (watercolor, 23, 26, "g")]:
            subprocess.run(["pdfimages", "-png", "-f", str(first), "-l", str(last),
                            str(pdf), str(base / prefix)], check=True)

        def figure(name, size):
            with Image.open(base / (name + ".png")) as source:
                if source.size != size:
                    raise ValueError(f"{name} has dimensions {source.size}, expected {size}")
                return source.convert("RGB")

        # Native-image pixel centres, origin at upper left. Wada's ink labels
        # are absent from Fig. 5 and its paper labels are absent from Fig. 6.
        figure("w-001", (436, 224))
        figure("w-002", (230, 167))
        inks = {"寶笏": [53, 94, 115], "大器": [91, 104, 112], "賢者": [90, 27, 100]}
        dilution = [
            {"ink": ink, "stock_fraction": c, "single_pct": round((138-y)*30/132, 3)}
            for ink, ys in inks.items() for c, y in zip((.25, .7, 1), ys)
        ]
        polyester = [(153, 116.5), (190.5, 111), (336, 43), (360.5, 22.5)]
        overlap = [{"single_pct": round((181.5-y)*40/174.5, 3),
                    "cross_pct": round((x-44)*40/379, 3)} for x, y in polyester]
        # Fig. 3 + Table 4 identify two dilute Maobian samples. For each,
        # exactly one hollow square in Fig. 5 matches the table's y reading.
        identified = []
        for ink, single, x, y in [("寶笏", 23.74, 215, 78), ("五百", 33.57, 319, 35.5)]:
            figure_single = (181.5-y)*40/174.5
            assert abs(single-figure_single) < .4
            identified.append({"ink": ink, "paper": "毛辺", "stock_fraction": .25,
                               "single_table_pct": single, "cross_plot_pct": round((x-44)*40/379, 3)})

        # 2009 follow-up, vector Fig. 4 at 144 dpi. Filled triangles in the
        # three 五百 columns (x=516,561,606); Table 3 gives blank L*.
        subprocess.run(["pdftoppm", "-f", "4", "-l", "4", "-r", "144", "-png",
                        "-singlefile", str(followup), str(base / "f")], check=True)
        followup_page = figure("f", (1191, 1684))
        scan = []
        for c, x, y in [(.25, 516, 662), (.7, 561, 786), (1, 606, 815)]:
            if min(followup_page.getpixel((x, y))) > 170:
                raise ValueError("Unexpected marker location in Wada and Aoki Fig. 4")
            scan.append({"ink": "五百", "paper": "polyester", "stock_fraction": c,
                         "L_star": round((982-y)*80/396, 3), "paper_L_star": 96.25})

        fig3 = figure("g-000", (2268, 841))
        # Upward magenta triangles in 3f. Read midpoint of the capped bar.
        # Omit the lowest group where marks from several pigments overlap.
        rim_marks = [(1843, 633, 654), (1908, 576, 608), (1969, 562, 594),
                     (2021, 503, 565), (2064, 425, 446)]
        rim = [{"relative_concentration": round(10**(-2 + (x-1659)/238), 4),
                "thickness_ratio": round((718-(high+low)/2)/913.33, 5),
                "plotted_half_bar": round((low-high)/2/913.33, 5)}
               for x, high, low in rim_marks]
        radii = [.02, .10, .20, .30, .40, .50, .60, .70, .75, .80, .85,
                 .88, .90, .92, .94, .96, .98, .995]
        profile = []
        for radius in radii:
            y = blue_y(fig3, 212 + radius*502, 411, 705)
            profile.append({"relative_radius": radius, "radial_intensity": round((703-y)/762.5, 5)})

        fig4 = figure("g-002", (1890, 1137))
        # x at t=0, x pixels per unit t/tc, y at labelled right-hand tick,
        # corresponding diameter, pixels per diameter unit, trace search box.
        axes = {"I": (873, 555, 290.5, 5, 16.5, 87, 305),
                "II": (889.5, 127.5, 674, 5, 15.4, 449, 675),
                "III": (884, 101.4, 1051.5, 4, 46.2, 839, 1054)}
        times = [.03, .06, .12, .18, .24, .36, .48, .58]
        growth = []
        for stage, (x0, dx, y0, d0, dy, top, bottom) in axes.items():
            for time in times:
                y = blue_y(fig4, x0+time*dx, top, bottom)
                growth.append({"stage": stage, "time_over_tc": time,
                               "diameter_over_dry": round(d0+(y0-y)/dy, 4)})

        figure("g-006", (3000, 2439))
        # Colloidal, red circles, Fig. 6b. Stage only is labelled on x.
        # Second II series (black squares) is not keyed, so excluded.
        endpoint_marks = [(2153, None), (2066, 20), (1931, 48), (1838, 52),
                          (1635, 50), (1572, 38)]
        endpoints = [{"stage": stage, "position": position,
                      "diameter_over_d0": round((2201-y)/47.7, 3),
                      "plotted_half_bar": round(bar/47.7, 3) if bar else None}
                     for (y, bar), stage, position in
                     zip(endpoint_marks, ("III", "III", "II", "II", "I", "I"),
                         ("left", "right")*3)]
    return {"wada_dilution": dilution, "wada_overlap": overlap, "wada_identified": identified,
            "wada_aoki_named_lightness": scan, "rim": rim,
            "profile": profile, "wet_growth": growth, "equal_loading": endpoints}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wada_pdf", type=Path)
    parser.add_argument("watercolor_pdf", type=Path)
    parser.add_argument("wada_aoki_pdf", type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.wada_pdf, args.watercolor_pdf, args.wada_aoki_pdf),
                     ensure_ascii=False, indent=2))
