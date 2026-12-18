# SPDX-License-Identifier: MPL-2.0
"""Paired frame cost changes. Require identical workloads and quality checks."""
import json

from .scenes import CHECKS


def index(records):
    rows = {}
    for r in records:
        key = r["case"], r["width"]
        if key in rows:
            raise ValueError("Use one variant per case and width in each comparison directory")
        controls = r["controls"]
        if (not controls["passed"] or [c["tick"] for c in controls["checkpoints"]] != list(CHECKS)
                or not all(c["passed"] for c in controls["checkpoints"])):
            raise ValueError(f"{key} failed the CPU checks")
        rows[key] = r
    return rows


def compare(before, after):
    old, new = index(before), index(after)
    if not old or old.keys() != new.keys():
        raise ValueError("Choose the same cases and widths in both runs")
    for key, a in old.items():
        b = new[key]
        for field in ("mode", "hz", "height", "input_sha256", "cpu_target", "adapter", "platform",
                      "chromium", "windowed", "ozone", "viewport", "scorer_sha256"):
            if a[field] != b[field]:
                raise ValueError(f"{key} differs in {field}")
        x, y = a["metrics"], b["metrics"]
        p, q = x["completion_ms"]["p95"], y["completion_ms"]["p95"]
        yield dict(case=key[0], width=key[1], mode=a["mode"], before_ms=p, after_ms=q,
                   change_percent=100*(q/p-1), before_fps=x["fps"], after_fps=y["fps"],
                   before_gaps=x["long_gaps"], after_gaps=y["long_gaps"],
                   repeats=[len(m["runs_fps"]) for m in (x, y)])


def report(paths, limit):
    results = list(compare(*(json.loads((p/"summary.json").read_text()) for p in paths)))
    print("case      width  mode      p95 completion (ms)      fps           long gaps   repeats")
    for r in results:
        print(f"{r['case']:<10}{r['width']:>5}  {r['mode']:<7} {r['before_ms']:6.2f} → {r['after_ms']:6.2f}"
              f" {r['change_percent']:+6.1f}%  {r['before_fps']:5.1f} → {r['after_fps']:5.1f}"
              f"   {r['before_gaps']:3} → {r['after_gaps']:3}   {r['repeats'][0]} / {r['repeats'][1]}")
    return int(limit is not None and any(r["change_percent"] > limit for r in results))
