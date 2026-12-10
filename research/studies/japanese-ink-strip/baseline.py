# SPDX-License-Identifier: MPL-2.0
"""Replay a homogeneous capillary front against the two dry strip conditions."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from measure import CONDITIONS, STUDY, measure_strip


def sharp_front_scan(rise_mm, protocol, pitch_mm):
    """Rasterise a level front by pixel centres, with the dry end at the top."""
    height = round(protocol["strip_length_mm"] / pitch_mm)
    width = round(protocol["strip_width_mm"] / pitch_mm)
    baseline_y = height - round(protocol["immersion_depth_mm"] / pitch_mm)
    distance_mm = (baseline_y - np.arange(height) - 0.5) * pitch_mm
    image = np.full((height, width), 255, dtype=np.uint8)
    image[distance_mm <= rise_mm, :] = 0
    return image, baseline_y


def replay(save_scan=None):
    protocol = STUDY["protocol"]
    pitch_mm = STUDY["image_method"]["reported_pixel_pitch_mm"]
    duration_s = protocol["immersion_time_s"]
    stock_rise_mm = CONDITIONS["stock"]["max_rise_at_a_mm"]["mean"]

    # Fit the effective coefficient of h² = Kt to the one declared endpoint.
    # Both preparations then use exactly the same K and the same optical rule.
    coefficient_mm2_s = stock_rise_mm**2 / duration_s
    rise_mm = math.sqrt(coefficient_mm2_s * duration_s)
    image, baseline_y = sharp_front_scan(rise_mm, protocol, pitch_mm)
    report = {
        "model": "homogeneous Lucas-Washburn front with an opaque deposit",
        "model_doi": "10.1103/PhysRev.17.273",
        "study_doi": STUDY["study"]["doi"],
        "fit_to": "stock.max_rise_at_a_mm.mean",
        "coefficient_mm2_s": coefficient_mm2_s,
        "immersion_time_s": duration_s,
        "continuous_rise_mm": rise_mm,
        "rise_by_immersion_duration": [
            {"time_s": t, "continuous_rise_mm": math.sqrt(coefficient_mm2_s * t)}
            for t in protocol["tested_immersion_times_s"]
        ],
        "pixel_pitch_mm": pitch_mm,
        "baseline_y": baseline_y,
        "conditions": {},
    }
    for name, observed in CONDITIONS.items():
        measured = measure_strip(image, baseline_y, name)
        comparison = {}
        for metric in ("max_rise_at_a_mm", "max_rise_b_minus_a_mm", "front_box_dimension_at_a"):
            predicted = measured[metric]
            if predicted is None:
                raise ValueError(f"simulated {name} strip has no measurable {metric}")
            comparison[metric] = {
                "used_for_fit": name == "stock" and metric == "max_rise_at_a_mm",
                "observed_mean": observed[metric]["mean"],
                "observed_sd": observed[metric]["sd"],
                "predicted": predicted,
                "prediction_minus_observation": predicted - observed[metric]["mean"],
            }
        report["conditions"][name] = comparison
    if save_scan is not None:
        Image.fromarray(image).save(save_scan, format="PNG")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-scan", type=Path, metavar="PNG",
                        help="also save the simulated scan used for both conditions")
    args = parser.parse_args()
    try:
        print(json.dumps(replay(args.save_scan), indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
