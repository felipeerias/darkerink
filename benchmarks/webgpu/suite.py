# SPDX-License-Identifier: MPL-2.0
"""Summarise one matched set of candidate replays and its cross-case checks."""
import json


def compare_suite(out, candidates, name, workloads, paired_checks):
    results = {}
    adapter = None
    for candidate in candidates:
        directory = out/candidate
        cases = {}
        source = None
        for case in workloads:
            meta = json.loads((directory/case/"pilot-run.json").read_text())
            report = json.loads((directory/case/"evaluation.json").read_text())
            timing = meta["timing"]
            if adapter is not None and adapter != timing["adapter"]:
                raise ValueError("Adapter changed between replays")
            if source is not None and source != meta["source_sha256"]:
                raise ValueError("Build changed between replays")
            adapter = timing["adapter"]
            source = meta["source_sha256"]
            checks = report["controls"].get("checkpoints", [])
            cpu = report["strict_cpu"]["checkpoints"]
            cases[case] = dict(config=meta["config"], exclusions=meta["exclusions"],
                               controls=report["controls"]["passed"], quality=report["quality_status"],
                               strict_cpu=report["strict_cpu"]["passed"],
                               input_sha256=meta["input_bundle_sha256"], checkpoints=len(checks),
                               max_optics_levels=max((cp["optical_max_error_levels"] for cp in checks), default=None),
                               max_cpu_rgb_rmse=max((cp["rgb"]["rmse_levels"] for cp in cpu if "rgb" in cp), default=None),
                               median_ms=meta["warm_median_ms"], samples_ms=[r["completed_ms"] for r in timing["warm_samples"]],
                               buffer_bytes=timing["solver_buffer_bytes"]+timing["renderer_buffer_bytes"])
            if any("reservoir_max_error_ug" in cp for cp in checks):
                cases[case]["reservoir_max_error_ug"] = max(cp["reservoir_max_error_ug"] for cp in checks)
        pairs = paired_checks(directory)
        passed = pairs["passed"] and all(r["controls"] for r in cases.values())
        results[candidate] = dict(passed=passed, cases=cases, pairs=pairs, source_sha256=source)
        print(f"{candidate} {name} controls: {'PASS' if passed else 'FAIL'}", *pairs["errors"], flush=True)
    summary = dict(adapter=adapter, chromium=meta["chromium"], host=meta["host"], scale=meta["scale"],
                   solver_step_divisor=meta["solver_step_divisor"], candidates=results)
    (out/f"{name}.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    return all(r["passed"] for r in results.values())
