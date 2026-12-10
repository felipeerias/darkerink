# SPDX-License-Identifier: MPL-2.0
"""Exercise the shipped multi-scene baselines from the standard reference test run."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmarks.tools.bench import check, read_cases
from reference.painting import replay


class FrozenBenchTest(unittest.TestCase):
    def test_every_scene_matches_its_committed_fields_and_observations(self):
        manifest, cases = read_cases()
        with TemporaryDirectory() as temp:
            out = Path(temp)
            for name, scene in cases.items():
                replay(scene, out/name, save_fields=True)
            report = check(out, cases, manifest)
        for name, result in report['cases'].items():
            with self.subTest(scene=name):
                self.assertTrue(result['passed'], result['errors'])
                self.assertEqual([r['time_s'] for r in result['checkpoints']], cases[name]['observations_s'])
