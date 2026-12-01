"""Load pinned CC BY-NC 4.0 engines without shadowing this skill's CLI modules.

Integration of lieflat-less-ai-tone by shiujan; see THIRD_PARTY_NOTICES.md.
"""

from functools import lru_cache
import importlib.util
from pathlib import Path
import sys

VENDOR = Path(__file__).resolve().parents[1] / "third_party" / "lieflat-less-ai-tone"


def load_module(name):
    spec = importlib.util.spec_from_file_location(f"_engineering_lieflat_{name}", VENDOR / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=1)
def detector():
    return load_module("detect")


@lru_cache(maxsize=1)
def reporter():
    # Upstream report.py imports the unqualified module name "detect" and adds
    # its directory to sys.path. Limit both effects to its import operation.
    old_path = sys.path[:]
    previous = sys.modules.get("detect")
    try:
        sys.modules["detect"] = detector()
        return load_module("report")
    finally:
        sys.path[:] = old_path
        if previous is None:
            sys.modules.pop("detect", None)
        else:
            sys.modules["detect"] = previous
