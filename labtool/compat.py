"""Run directly with the selected Python to probe it without starting Kit."""

import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

SUPPORTED = ("5.1", "6.1")


def detect():
    for name in ("isaacsim", "isaacsim-core", "isaacsim-app"):
        try:
            return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    # The standalone distribution need not have any pip metadata.
    kit = Path(sys.executable).resolve().parent.parent.parent
    for directory in [os.environ.get("ISAAC_PATH"), kit.parent if kit.name == "kit" else None]:
        if directory:
            file = Path(directory) / "VERSION"
            if file.is_file():
                value = file.read_text(encoding="utf8").strip()
                if re.match(r"^\d+\.\d+", value):
                    return value


def select(version, requested="auto"):
    if requested not in ("auto", *SUPPORTED):
        raise ValueError("LABTOOL_ISAAC_VERSION must be auto, 5.1 or 6.1")
    if not version:
        return None if requested == "auto" else requested
    match = re.match(r"^(\d+\.\d+)(?:\D|$)", str(version))
    if not match or match[1] not in SUPPORTED:
        raise ValueError(f"Unsupported Isaac Sim {version}. Expected 5.1 or 6.1.")
    if requested not in ("auto", match[1]):
        raise ValueError(f"Expected Isaac Sim {requested}, found {version}. Check LABTOOL_PYTHON.")
    return match[1]


def runtime_version(requested):
    try:
        from isaacsim.core.version import get_version

        version = get_version()[0] or detect()
    except (ImportError, OSError):
        version = detect()
    family = select(version, requested)
    if not family:
        raise RuntimeError("Cannot identify Isaac Sim. Set LABTOOL_ISAAC_VERSION=5.1 or 6.1.")
    return family, version


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                python=sys.version.split()[0],
                version=detect(),
                kit=importlib.util.find_spec("isaacsim") is not None,
                lab=importlib.util.find_spec("isaaclab") is not None,
            )
        )
    )
