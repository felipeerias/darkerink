# SPDX-License-Identifier: MPL-2.0
"""Compare completed GPU wet-prefix timings to fixed-grid CPU time refinement."""
import argparse
import json
from pathlib import Path
from statistics import median

from benchmarks.webgpu.drop_refinement import FIELDS, Frame, differences, load_candidate, write_rows
from benchmarks.webgpu.oracle import prepare
from reference.painting import Painting


def cpu_frame(scene, subdivisions):
    painting = Painting({**scene, "step_s": scene["step_s"]/subdivisions})
    for time in scene["observations_s"]:
        painting.advance_to(time)
    fields = {key: getattr(painting.sheet, key) if key.endswith("water") else getattr(painting.sheet, key)[0]
              for key in FIELDS}
    return Frame(fields, {}, painting.image())


def compare_runs(paths, output):
    builds = {}
    samples = []
    sensitivity = []
    references = {}
    for path in paths:
        meta = json.loads((path/"pilot-run.json").read_text())
        grid, shifted = meta["scale"], meta["shifted"]
        case = grid, shifted
        if meta["case"] != "finite-drop" or meta["physical_end_s"] != 2.5:
            raise ValueError("Timing requires a finite-drop run ending at the first wet observation, 2.5 s")
        if case not in references:
            scene, bundle = prepare("finite-drop", scale=grid, shifted=shifted, until=2.5)
            area = scene["spacing_mm"]**2
            frames = [cpu_frame(scene, factor) for factor in (64, 128, 256)]
            for factor, old, new in zip((128, 256), frames, frames[1:]):
                sensitivity.append(dict(scale=grid, shifted=shifted, time_subdivisions=factor,
                                        **differences(old, new, area)))
            references[case] = scene, bundle, area, frames[-1]
        scene, bundle, area, reference = references[case]
        seen, _ = load_candidate(path, scene, bundle, include_shape=False)
        last = seen[2.5]
        timing = meta["timing"]
        name = meta["candidate"]
        build = dict(source_sha256=meta["source_sha256"], chromium=meta["chromium"], host=meta["host"],
                     adapter=timing["adapter"], windowed=meta["windowed"], software_requested=meta["software_requested"])
        if name in builds and builds[name] != build:
            raise ValueError(f"Multiple builds or device environments for {name}")
        if any(any(other[k] != build[k] for k in build if k != "source_sha256") for other in builds.values()):
            raise ValueError("Candidate runs were made in different device environments")
        builds[name] = build
        times = [s["completed_ms"] for s in timing["warm_samples"]]
        controls = last.observables
        samples.append(dict(scale=grid, shifted=shifted, candidate=name, solver_divisor=meta["solver_step_divisor"],
                            input_sha256=meta["input_bundle_sha256"], controls_pass=all(r.observables["control_pass"] for r in seen.values()),
                            water_residual_ug=controls["water_residual_ug"], pigment_residual_ug=controls["pigment_residual_ug"],
                            water_limit_ug=controls["water_limit_ug"], pigment_limit_ug=controls["pigment_limit_ug"],
                            solver_buffer_bytes=timing["solver_buffer_bytes"], median_ms=round(median(times),3),
                            samples_ms=" ".join(f"{v:.3f}" for v in times), **differences(last, reference, area)))
    output.mkdir(parents=True, exist_ok=False)
    write_rows(output/"gpu.csv", sorted(samples, key=lambda r: (r["shifted"],r["scale"],r["candidate"],r["solver_divisor"])))
    write_rows(output/"cpu-time-sensitivity.csv", sorted(sensitivity, key=lambda r: (r["shifted"],r["scale"],r["time_subdivisions"])))
    (output/"builds.json").write_text(json.dumps(builds, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("run", type=Path, nargs="+", help="Finite-drop GPU export directory ending at 2.5 s")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output directory")
    compare_runs(args.run, args.output)
