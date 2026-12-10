# SPDX-License-Identifier: MPL-2.0
"""Old replay instructions still reach the canonical implementations."""
from importlib import import_module
from pathlib import Path
import subprocess
import sys

import reference


def test_legacy_import_shares_module_state():
    assert import_module("reference.bench") is import_module("benchmarks.tools.bench")
    assert import_module("reference.koi_strokes") is import_module("examples.the_quiet_turn.score")


def test_legacy_bench_command_lists_canonical_scenes():
    output = subprocess.check_output([sys.executable, "-m", "reference.bench", "list"], text=True)
    assert "wet-cross-flat" in {line.split()[0] for line in output.splitlines()}


def test_legacy_scene_arguments_resolve_to_canonical_inputs():
    root = Path(reference.__file__).parent
    assert (root / "benchmarks/scenes/wet-cross-flat.json").samefile(
        root.parent / "benchmarks/scenes/wet-cross-flat.json")
    for case in ("flowering-branch", "paper-tooth"):
        assert (root / "scenes" / f"{case}.json").samefile(
            root.parent / "examples" / case.replace("-", "_") / f"{case}.json")


def test_painting_imports_only_model_code():
    script = """
import sys
from reference.painting import Painting
separate = ('examples', 'benchmarks', 'research', 'reference.cases')
assert not any(name == prefix or name.startswith(prefix + '.')
               for name in sys.modules for prefix in separate)
"""
    subprocess.run([sys.executable, "-c", script], check=True)
