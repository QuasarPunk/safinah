"""Capture the installed dependency closure of the Windows release."""

import sys
import tomllib
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def lock():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 13):
        raise SystemExit("Se requiere Windows con Python 3.13")
    roots = {"desktop", "build", "test", "ui"}
    seen = set()
    pins = {}

    def visit(name, extras):
        name = canonicalize_name(name)
        state = name, frozenset(extras)
        if state in seen:
            return
        seen.add(state)
        dist = distribution(name)
        if name != "safinah":
            pins[name] = dist.version
        for spec in dist.requires or []:
            req = Requirement(spec)
            if req.marker is None or any(
                req.marker.evaluate({"extra": e}) for e in set(extras) | {""}
            ):
                visit(req.name, req.extras)

    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf8"))[
        "project"
    ]
    specs = project["dependencies"]
    for root in roots:
        specs.extend(project["optional-dependencies"][root])
    for spec in specs:
        req = Requirement(spec)
        if req.marker is None or req.marker.evaluate():
            visit(req.name, req.extras)
    Path("constraints-win-py313.txt").write_text(
        "".join(f"{name}=={v}\n" for name, v in sorted(pins.items())), encoding="utf8"
    )


if __name__ == "__main__":
    lock()
