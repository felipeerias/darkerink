# SPDX-License-Identifier: MPL-2.0
"""Small real-device checks. Never use these observations for timing or qualification."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from .browser import replay_sources, run_browser
from .oracle import prepare
from .pace.paper import sheet_bytes
from .pace.scenes import workload


def main(argv):
    parser = argparse.ArgumentParser(prog="python3 -m benchmarks.webgpu smoke")
    parser.add_argument("--browser", default="chromium")
    parser.add_argument("--ozone", choices=("wayland", "x11", "xvfb"))
    parser.add_argument("--software", action="store_true")
    args = parser.parse_args(argv)
    files = replay_sources("sweeps") | replay_sources("unsplit")
    files["replay.js"] = Path(__file__).with_name("smoke.js").read_bytes()
    _, bundle = prepare("finite-drop")
    relief = workload("crossing", 96, "coldpress")
    files[relief["spec"]["surface"]["url"]] = sheet_bytes(96)
    bundle.update(repeat=1, software=args.software, example=workload("crossing", 96),
                  relief=relief, carbon=workload("ink", 96, prewet="pore"))
    root = Path("tmp")
    root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as work:
        report = run_browser(args.browser, bundle, files, Path(work), software=args.software,
                             windowed=bool(args.ozone), timeout=90, ozone=args.ozone, smoke=True)
    print(report["adapter"], *report["checks"], sep="\n")
    return 0 if report["checks"] else 1
