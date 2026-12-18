# SPDX-License-Identifier: MPL-2.0
"""Coverage of the browser kernels selected for the longer controls."""
import pytest

from benchmarks.webgpu.__main__ import configuration
from benchmarks.webgpu.oracle import prepare


def test_entire_accelerated_path_on_crossing_with_margins():
    name = "wet-cross-margin"
    scene, bundle = prepare(name)
    archived, _ = prepare("wet-cross-flat")
    assert scene["size_mm"] == [24, 20]
    assert scene["observations_s"] == archived["observations_s"]
    for a, b in zip(scene["actions"], archived["actions"], strict=True):
        assert a.pop("points") == [[t, x+4, y+4, d] for t, x, y, d in b.pop("points")]
        assert a == b
    config, exclusions = configuration("sweeps", name, bundle, True)
    assert config == dict(solver="sweeps", parallel=True, raster=True, sparse=True)
    assert not exclusions
    original, _ = configuration("sweeps", name, bundle, False)
    assert original == dict(solver="sweeps", parallel=False, raster=False, sparse=False)


@pytest.mark.parametrize("case,reason", [
    ("brush-turn-edge", "Clipped"), ("brush-deposit-only", "Clipped"), ("finite-drop", "No brush"),
    ("wet-cross-flat", "Clipped"), ("simultaneous", "Clipped"), ("wet-cross-tooth", "Clipped"),
    ("prewet-pore", "No brush"), ("rewet-mobile", "No brush"),
])
def test_brush_exclusions_preserve_parallel_transport(case, reason):
    _, bundle = prepare(case)
    config, exclusions = configuration("sweeps", case, bundle, True)
    assert config == dict(solver="sweeps", parallel=True, sparse=True, raster=False)
    assert reason in exclusions["raster"] and "parallel" not in exclusions


def test_palette_and_grid_limits_are_explicit():
    _, bundle = prepare("glaze-stack")
    config, exclusions = configuration("sweeps", "glaze-stack", bundle, True)
    assert config == dict(solver="sweeps", parallel=False, sparse=True, raster=False)
    assert set(exclusions) == {"parallel", "raster"}
    _, bundle = prepare("wet-cross-margin")
    bundle["spec"]["nx"] = 1025
    config, exclusions = configuration("sweeps", "wet-cross-margin", bundle, True)
    assert not config["parallel"] and config["raster"] and "parallel" in exclusions
    bundle["spec"]["surface"] = [0., 1.]
    with pytest.raises(ValueError, match="Relief exceeds"):
        configuration("sweeps", "wet-cross-tooth", bundle, True)


def test_unsplit_keeps_its_own_configuration():
    _, bundle = prepare("prewet-pore")
    assert configuration("unsplit", "prewet-pore", bundle, False) == (
        dict(solver="unsplit", parallel=False, sparse=False, raster=False), {})
    with pytest.raises(ValueError, match="require sweeps"):
        configuration("unsplit", "prewet-pore", bundle, True)
    _, relief = prepare("wet-cross-tooth")
    with pytest.raises(ValueError, match="require sweeps"):
        configuration("unsplit", "wet-cross-tooth", relief, False)


def test_analytical_replay_rejects_an_unexpected_solver_path(monkeypatch, tmp_path):
    from benchmarks.webgpu import exchange_oracle

    config, _ = configuration("sweeps", "finite-drop", prepare("finite-drop")[1], True)

    def run_browser(browser, bundle, sources, work, **options):
        assert options["ozone"] == "wayland"
        assert bundle["variant"] == config
        return {"variant": {**config, "parallel": False}}

    monkeypatch.setattr(exchange_oracle, "run_browser", run_browser)
    with pytest.raises(RuntimeError, match="Configuration changed"):
        exchange_oracle._run_assay("chromium", {}, {}, tmp_path, False, True, None, config, "wayland")
