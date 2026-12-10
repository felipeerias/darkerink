# SPDX-License-Identifier: MPL-2.0
"""Forward older flat imports and python -m replay commands to their current modules."""
from importlib import import_module
from importlib.abc import Loader, MetaPathFinder
from importlib.util import spec_from_loader
import sys

from ._aliases import ALIASES


class _LegacyModule(Loader):
    def __init__(self, target):
        self.target = target

    def exec_module(self, module):
        # Both names must expose the same classes and module-level caches.
        sys.modules[module.__name__] = import_module(self.target)

    def get_code(self, fullname):
        # runpy uses get_code when a legacy name is the entry point for python -m.
        source = f"from runpy import run_module\nrun_module({self.target!r}, run_name='__main__', alter_sys=True)"
        return compile(source, f"<{fullname}>", "exec")


class _LegacyFinder(MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname in ALIASES:
            return spec_from_loader(fullname, _LegacyModule(ALIASES[fullname]))
        return None


_finder = _LegacyFinder()


def install():
    if _finder not in sys.meta_path:
        sys.meta_path.append(_finder)
