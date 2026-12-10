# SPDX-License-Identifier: MPL-2.0
"""Transfer the Fig. 3f FSS width calibration to the speed sweep in Fig. 4f."""
import numpy as np

from replay import (DEPOSITION_WIDTH_MM, fit_venditti_widths, read,
                    venditti_measurements)


def main():
    rates, wet_widths, dye_widths = venditti_measurements()
    coefficient, exponent, advance_ratio = fit_venditti_widths(rates, wet_widths, dye_widths)
    rate_sweep_speed = 0.2  # mm/s in Fig. 3
    fixed_rate = 27.0  # µg/s in Fig. 4
    capacity_ug_mm = 94 * DEPOSITION_WIDTH_MM  # 94 g/m² = 94 µg/mm²
    errors = []
    print("FSS widths in mm. Signed errors are prediction minus observation.")
    print("speed  load   Fig.4 wet/dye   predicted wet/dye   passive/retarded dye error"
          "   given wet: retarded error   comparison")
    for row in read("venditti-speed.csv"):
        speed = float(row["speed_mm_s"])
        wet, dye = float(row["wet_width_mm"]), float(row["dye_width_mm"])
        linear_load = fixed_rate / speed
        equivalent_rate = linear_load * rate_sweep_speed
        predicted_wet = coefficient * equivalent_rate**exponent
        predicted_dye = DEPOSITION_WIDTH_MM + advance_ratio * (predicted_wet - DEPOSITION_WIDTH_MM)
        given_wet = DEPOSITION_WIDTH_MM + advance_ratio * (wet - DEPOSITION_WIDTH_MM)
        if speed == rate_sweep_speed:
            role = "shared operating point"
        elif linear_load < capacity_ug_mm:
            role = "extrapolation below penetration limit"
        elif equivalent_rate < min(rates) or equivalent_rate > max(rates):
            role = "extrapolation"
        else:
            role = "same load, different speed" if equivalent_rate in rates else "interpolation"
            errors.append([predicted_wet - wet, predicted_wet - dye, predicted_dye - dye,
                           wet - dye, given_wet - dye])
        print(f"{speed:5.2f} {linear_load:5.1f}    {wet:.3f}/{dye:.3f}         "
              f"{predicted_wet:.3f}/{predicted_dye:.3f}          {predicted_wet-dye:+.3f}/"
              f"{predicted_dye-dye:+.3f}                  {given_wet-dye:+.3f}       {role}")
        same_load = np.flatnonzero(np.isclose(rates, equivalent_rate, rtol=0., atol=1e-9))
        if len(same_load) and speed != rate_sweep_speed:
            j = same_load.item()
            print(f"      Direct equal-load difference, Fig. 4 minus Fig. 3: "
                  f"wet {wet-wet_widths[j]:+.3f} mm, dye {dye-dye_widths[j]:+.3f} mm")
    rmse = np.sqrt(np.mean(np.square(errors), axis=0))
    print(f"Inside the calibration range, excluding the shared setting, n={len(errors)}: "
          f"wet RMSE {rmse[0]:.3f} mm; dye RMSE {rmse[1]:.3f} mm for passive "
          f"and {rmse[2]:.3f} mm for retarded.")
    print(f"With observed wet widths, dye RMSE {rmse[3]:.3f} mm for passive and "
          f"{rmse[4]:.3f} mm for retarded.")


if __name__ == "__main__":
    main()
