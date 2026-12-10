# SPDX-License-Identifier: MPL-2.0
"""Score the thermal replay on published IR and moisture observations; render the physical fields."""

import argparse
import json
from pathlib import Path

import numpy as np

from reference.paper.evaporation import AMBIENT_C, PaperEvaporation
from .thermal_print import GEOMETRY, MOISTURE, TRANSPORT, read_rows


def records(runs, law):
    return {(case["speed_mm_s"],case["frequency_hz"],row["time_s"]):row
            for case in runs if case["law"]==law for row in case["rows"]}


def summarize(runs, law):
    rows = records(runs,law)
    errors = {}
    local = PaperEvaporation(94.,77.,cooled=True)

    def add(group, prediction, measurement):
        errors.setdefault(group,[]).append(prediction-measurement)

    for obs in read_rows(GEOMETRY/"ir-cooling-history.csv"):
        v,f,t = obs["speed_mm_s"],obs["frequency_hz"],obs["time_s"]
        if (v,f,t) in rows:
            row = rows[v,f,t]
            add(f"cooling_{f:g}hz_k",row["maximum_cooling_k"],obs["maximum_cooling_k"])
            add(f"local_over_same_water_{f:g}hz_k",local.cooling_k(max(row["centreline_moisture"])/MOISTURE),
                obs["maximum_cooling_k"])
    for obs in read_rows(GEOMETRY/"ir-centerline-minima.csv"):
        key = obs["speed_mm_s"],obs["frequency_hz"],obs["time_s"]
        if key in rows:
            row = rows[key]
            candidates = np.array([obs["coldest_x_first_mm"],obs["coldest_x_last_mm"]])
            x = row["centreline_coldest_x_mm"]
            add("coldest_position_300hz_mm",x,candidates[np.argmin(abs(candidates-x))])
            # 24.45 °C is the baseline jointly implied by the two experimental
            # figures. Preserve the model's measured relative-to-ambient anomaly.
            add("nozzle_anomaly_300hz_k",row["nozzle_temperature_c"]-AMBIENT_C,obs["nozzle_temperature_c"]-24.45)
            add("absolute_nozzle_300hz_k",row["nozzle_temperature_c"],obs["nozzle_temperature_c"])
    for obs in read_rows(TRANSPORT/"venditti-dynamics-cooling.csv"):
        v,x = obs["speed_mm_s"],obs["x_downstream_mm"]
        if (v,1000.,30./v) in rows:
            row = rows[v,1000.,30./v]
            cooling = AMBIENT_C-np.interp(x,row["centreline_x_mm"],row["centreline_temp_c"])
            add("cooling_stations_1000hz_k",cooling,obs["cooling_k"])
            s = np.interp(x,row["centreline_x_mm"],row["centreline_moisture"])/MOISTURE
            add("local_over_same_water_stations_1000hz_k",local.cooling_k(s),obs["cooling_k"])
    for obs in read_rows(TRANSPORT/"venditti-dynamics-water.csv"):
        v = obs["speed_mm_s"]
        if (v,1000.,30./v) in rows and v in (.05,.2,1.):
            row = rows[v,1000.,30./v]
            add("reserved_width_mm",row["water_fwhm_mm"],obs["water_fwhm_mm"])
            add("reserved_centre_kg_kg",row["centre_moisture_kg_kg"],obs["centre_excess_kg_kg"])
    for obs in read_rows(GEOMETRY/"wet-ends.csv"):
        key = obs["speed_mm_s"],obs["frequency_hz"],obs["time_s"]
        if key not in rows:
            continue
        prediction = rows[key]["wet_end_mm"] or 0.
        if obs["figure"]=="3.6b":
            add("frequency_end_mm",prediction,obs["wet_end_mm"])
        else:
            add(f"timed_end_{key[1]:g}hz_mm",prediction,obs["wet_end_mm"])
    scores = {name:dict(n=len(e),rmse=np.sqrt(np.mean(np.square(e))),mean_error=np.mean(e)) for name,e in errors.items()}
    scores["max_water_balance_ug"] = max(abs(r["water_balance_ug"]) for r in rows.values())
    scores["max_heat_balance_j"] = max(abs(r["heat_balance_j"]) for r in rows.values())
    scores["max_edge_saturation"] = max(r["edge_saturation"] for r in rows.values())
    return scores


def figure(runs, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    tables = {law:records(runs,law) for law in ("text","table")}
    case = (.2,1000.,150.)
    field = tables["text"][case]["field"]
    fig, axes = plt.subplots(2,3,figsize=(14.1,7.35),layout="constrained")
    fig.suptitle("Water and temperature on the moving NF print",fontweight="semibold",fontsize=18)
    x = np.asarray(field["x_edges_mm"])
    yp = np.asarray(field["y_edges_mm"])
    y = np.r_[-yp[:0:-1],yp]
    for ax,name,units,cmap,label in ((axes[0,0],"added_moisture","kg/kg","Blues","Water above ambient"),
                                    (axes[0,1],"temperature_c","°C","inferno","Sheet temperature")):
        a = np.asarray(field[name])
        painted = np.c_[a[:,::-1],a].T
        image = ax.pcolormesh(x,y,painted,cmap=cmap,shading="flat",rasterized=True)
        ax.plot(0.,0.,marker="+",color="black" if name=="added_moisture" else "white",ms=9,mew=1.1)
        ax.set(xlim=(-3.,34.),ylim=(-8,8),aspect="equal",xlabel="Downstream distance (mm)",
               ylabel="Across sheet (mm)",title=label+" · text scale\n1000 Hz, 0.2 mm/s, 150 s")
        fig.colorbar(image,ax=ax,orientation="horizontal",fraction=.09,pad=.15,label=units,shrink=.77)

    shades = {"text":"#096d72","table":"#aa5721"}
    p = axes[1,0]; q = axes[1,1]
    for law,table in tables.items():
        row = table[case]
        p.plot(row["centreline_x_mm"],row["centreline_moisture"],color=shades[law],lw=2,label=law.capitalize()+" scale")
        q.plot(row["centreline_x_mm"],AMBIENT_C-np.asarray(row["centreline_temp_c"]),color=shades[law],lw=2)
    water = read_rows(TRANSPORT/"venditti-dynamics-profile.csv")
    temp = [r for r in read_rows(TRANSPORT/"venditti-dynamics-cooling.csv") if r["speed_mm_s"]==.2]
    for ax,data,key in ((p,water,"centre_excess_kg_kg"),(q,temp,"cooling_k")):
        ax.scatter([r["x_downstream_mm"] for r in data],[r[key] for r in data],s=31,facecolor="white",
                   edgecolor="#293139",linewidth=1.5,zorder=5)
        ax.set(xlim=(-1.5,32.),xlabel="Downstream distance (mm)")
    p.set(ylabel="Added moisture (kg/kg)",title="Centreline moisture · 150 s")
    q.set(ylabel="Cooling (K)",title="Centreline cooling · 150 s")
    p.legend(handles=[*p.get_legend_handles_labels()[0],Line2D([],[],color="#293139",marker="o",linestyle="",
                           markerfacecolor="white",label="Measured")],fontsize=9,loc="upper right")

    history = [r for r in read_rows(GEOMETRY/"ir-cooling-history.csv") if r["frequency_hz"]==500.]
    minima = read_rows(GEOMETRY/"ir-centerline-minima.csv")
    h,z = axes[0,2],axes[1,2]
    for law,table in tables.items():
        for ax,data,freq,key in ((h,history,500.,"maximum_cooling_k"),(z,minima,300.,"centreline_coldest_x_mm")):
            t = [r["time_s"] for r in data]
            ax.plot(t,[table[.05,freq,time][key] for time in t],color=shades[law],lw=2,marker=".",ms=4)
    h.scatter([r["time_s"] for r in history],[r["maximum_cooling_k"] for r in history],s=31,
              facecolor="white",edgecolor="#293139",linewidth=1.5,zorder=5)
    for r in minima:
        positions = sorted({r["coldest_x_first_mm"],r["coldest_x_last_mm"]})
        z.scatter([r["time_s"]]*len(positions),positions,s=31,facecolor="white",edgecolor="#293139",linewidth=1.5,zorder=5)
    h.set(title="Maximum cooling · 500 Hz, 0.05 mm/s",ylabel="Cooling (K)")
    z.set(title="Coldest centreline position · 300 Hz, 0.05 mm/s",ylabel="Downstream distance (mm)")
    for ax in (h,z):
        ax.set(xscale="log",xlabel="Printing time (s)")
    for ax in (p,q,h,z):
        ax.grid(color="#d9dce0",linewidth=.7,alpha=.7)
        ax.spines[["right","top"]].set_visible(False)
    path.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(path,dpi=148,bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs",type=Path)
    parser.add_argument("--figure",type=Path)
    parser.add_argument("--refinement",type=Path,action="append",default=[],
                        help="use this independently refined run at matching observation times")
    args = parser.parse_args()
    runs = json.loads(args.runs.read_text())
    for refinement in args.refinement:
        runs.extend(json.loads(refinement.read_text()))
    if args.figure:
        figure(runs,args.figure)
    print(json.dumps({law:summarize(runs,law) for law in sorted({r["law"] for r in runs})},indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
