"""Replay three published figure comparisons. All errors use prediction minus observation."""
import json
from math import exp, log, sqrt
from pathlib import Path
from statistics import mean


def error_summary(errors):
    return {"bias": round(mean(errors), 5), "rmse": round(sqrt(mean(e*e for e in errors)), 5)}


def dilution_floor(light, dark):
    # Let z=exp(-k/4) so R(.25)-R(1)=(100-R(.25))*(z+z**2+z**3).
    low, high = 0.0, 1.0
    for _ in range(60):
        z = (low + high) / 2
        if (100-light)*(z + z*z + z**3) < light-dark:
            low = z
        else:
            high = z
    floor = (light - 100*z)/(1-z)
    return floor, -4*log(z)


def ink_tone(data):
    results = {}
    for name in sorted({item["ink"] for item in data["wada_dilution"]}):
        light, middle, dark = [item["single_pct"] for item in data["wada_dilution"]
                               if item["ink"] == name]
        floor, k = dilution_floor(light, dark)
        linear = light + (.70-.25)/(1-.25)*(dark-light)
        saturating = floor + (100-floor)*exp(-k*.70)
        results[name] = {"observed": middle, "linear_error_pct_points": round(linear-middle, 3),
                         "floor_error_pct_points": round(saturating-middle, 3)}
    rows = data["wada_overlap"]
    # Reduced effective optical thickness at the crossing. Least squares in log space.
    fitting = [rows[0], rows[-1]]
    power = sum(log(r["single_pct"]/100)*log(r["cross_pct"]/100) for r in fitting)
    power /= sum(log(r["single_pct"]/100)**2 for r in fitting)
    comparisons = []
    for row in rows[1:-1]:
        single, cross = row["single_pct"], row["cross_pct"]
        comparisons.append({"observed_change_pct_points": round(cross-single, 3),
                            "no_change_error": round(single-cross, 3),
                            "equal_coat_error": round(100*(single/100)**2-cross, 3),
                            "effective_coat_error": round(100*(single/100)**power-cross, 3)})
    transfer = {}
    for row in data["wada_identified"]:
        single, cross = row["single_table_pct"], row["cross_plot_pct"]
        transfer[row["ink"]] = {"observed_change": round(cross-single, 3),
                                "polyester_law_error": round(100*(single/100)**power-cross, 3),
                                "no_change_error": round(single-cross, 3)}
    # All sampled L* values are above the linear toe of the CIE function.
    series = data["wada_aoki_named_lightness"]
    blank = series[0]["paper_L_star"]
    light, middle, dark = [100*((r["L_star"]+16)/(blank+16))**3 for r in series]
    floor, k = dilution_floor(light, dark)
    predicted = {"linear": light+.6*(dark-light), "floor": floor+(100-floor)*exp(-k*.70)}
    scan_errors = {m:round((blank+16)*(y/100)**(1/3)-16-series[1]["L_star"], 3)
                   for m,y in predicted.items()}
    return {"dilution": results, "polyester_effective_exponent": round(power, 4),
            "overlap": comparisons, "Maobian_identified_25pct": transfer,
            "named_polyester_70pct_scanner_Lstar_errors": scan_errors}


def radial_density(radius, strength):
    # q = r² is uniform in area. Outward displacement Q=q+a*q*(1-q).
    # For a<1, dQ/dq stays positive and mass density at Q is dq/dQ.
    return 1/sqrt((1+strength)**2-4*strength*radius**2)


def drying(data):
    points = data["rim"]
    fit = [points[i] for i in (0, 2, 3)]
    constant = mean(r["thickness_ratio"] for r in fit)
    gain = sum(sqrt(r["relative_concentration"])*r["thickness_ratio"] for r in fit)
    gain /= sum(r["relative_concentration"] for r in fit)
    held = []
    for r in (points[1], points[4]):
        thickness = r["thickness_ratio"]
        held.append({"relative_concentration": r["relative_concentration"],
                     "observed_ratio": thickness, "half_bar": r["plotted_half_bar"],
                     "constant_error": round(constant-thickness, 5),
                     "wedge_error": round(gain*sqrt(r["relative_concentration"])-thickness, 5)})
    # Apply the same linear local mass-to-signal conversion to both models.
    # The observed area-integrated signal is supplied as a normalization.
    measured = [(row["relative_radius"], row["radial_intensity"]) for row in data["profile"]]
    integral_points = [(0, measured[0][1]), *measured, (1, 0)]
    mean_signal = sum((r1*r1-r0*r0)*(s0+s1)/2
                      for (r0, s0), (r1, s1) in zip(integral_points, integral_points[1:]))
    fit_profile = measured[::2]
    def loss(a):
        return sum((mean_signal*radial_density(r, a)-s)**2 for r, s in fit_profile)
    strength = min((i/1000 for i in range(1000)), key=loss)
    profile = {}
    for name, a in [("uniform", 0), ("outward", strength)]:
        errors = [mean_signal*radial_density(r, a)-s for r, s in measured[1::2]]
        profile[name] = error_summary(errors)
    profile["observed_peak_r"] = max(measured, key=lambda p:p[1])[0]
    profile["outward_predicted_peak_r"] = 1
    profile["outward_strength"] = strength
    profile["area_mean_signal"] = round(mean_signal, 5)
    profile["area_quadrature_mass"] = {}
    for n in (512, 2048):
        mass = mean(radial_density(sqrt((i+.5)/n), strength) for i in range(n))
        profile["area_quadrature_mass"][n] = round(mass, 10)
    # Independent numerical check against the analytical change of variables.
    assert abs(mass-1) < .001
    return {"held_rim": held, "wedge_gain": round(gain, 5), "profile": profile,
            "nominal_50uL_half_stock_mg": {"suspension": 50, "dry_added_material": .1875,
                                              "water_attributable_to_drop": 49.8125}}


def prewetted(data):
    rows = data["wet_growth"]
    series = {stage: [r["diameter_over_dry"] for r in rows if r["stage"]==stage]
              for stage in ("I", "II", "III")}
    errors = {"pooled": [], "surface_accessible": [], "half_area": []}
    for wet, true, internal in zip(series["I"], series["II"], series["III"]):
        errors["pooled"].append((wet+internal)/2 - true)
        errors["surface_accessible"].append(wet - true)
        errors["half_area"].append(sqrt((wet*wet+internal*internal)/2) - true)
    plateaus = {stage: [r["diameter_over_d0"] for r in data["equal_loading"] if r["stage"]==stage]
                for stage in ("I", "II", "III")}
    full, bulk = mean(plateaus["I"]), mean(plateaus["III"])
    equal_load = {}
    for name, diameter in [("pooled", (full+bulk)/2), ("surface_accessible", full),
                           ("half_area", sqrt((full*full+bulk*bulk)/2))]:
        equal_load[name] = {"prediction": round(diameter, 4),
                            "signed_errors": [round(diameter-mid, 4) for mid in plateaus["II"]]}
    return {"held_II_common_times": {name:error_summary(e) for name,e in errors.items()},
            "held_II_signed_errors": {name:[round(x,4) for x in e] for name,e in errors.items()},
            "equal_load_II": equal_load, "unknown_partition_diameter_interval":
                [round(bulk,4),round(full,4)]}


if __name__ == "__main__":
    observations = json.loads(Path(__file__).with_name("observations.json").read_text())
    print(json.dumps({"3": ink_tone(observations), "9": drying(observations),
                      "10": prewetted(observations)}, indent=2, ensure_ascii=False))
