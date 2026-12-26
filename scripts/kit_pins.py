"""Kit tooling, never shipped in a module: the versions of the Python packages that the kit's CI pins.

`.github/workflows/gates.yml` alone names those versions, each as `"<package>==<version>"`. A message that
names the version to install reads it there, so that no copy of it drifts. `pinned` is the one lookup. What a
missing pin means is the caller's to say, and there are three answers:

  `install_all`   the install command of several packages, for the message of a check that lacks them. A
                  package with no pin is named bare, so the command still installs it.
  `install_one`   the install command of one package that a report is written against. With no pin it is a
                  plain command that names the workflow.
  `tool` of `kit_code_health.py`   a missing pin is BROKEN, since another version of a tool finds other
                  things.

The self-tests of the checks run `install_all` and `tool` on the workflow as it is. No case runs
`install_one` or holds the words for a missing pin, and there is no runner here.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
WORKFLOW = Path(".github/workflows/gates.yml")


def pinned(package: str) -> str | None:
    """The version of `package` the workflow pins, or None where it pins none. A workflow that cannot be read
    is an OSError."""
    text = (KIT / WORKFLOW).read_text(encoding="utf-8")
    found = re.search(rf'"{re.escape(package)}==([^"\s]+)"', text)
    return found[1] if found else None


def pinned_or_none(package: str) -> str | None:
    """`pinned`, with a workflow that cannot be read taken as one that pins nothing."""
    try:
        return pinned(package)
    except OSError:
        return None


def install_all(*packages: str) -> str:
    """The install command of the packages, each at its pinned version, and bare where it has none."""
    wanted = [
        f'"{package}=={version}"' if (version := pinned_or_none(package)) else package for package in packages
    ]
    return f"{sys.executable} -m pip install {' '.join(wanted)}"


def install_one(package: str) -> str:
    """The install command of the package at its pinned version, or a plain command naming the workflow."""
    version = pinned_or_none(package)
    if version is None:
        return f"{sys.executable} -m pip install {package}, at the version {WORKFLOW.as_posix()} pins"
    return f'{sys.executable} -m pip install "{package}=={version}"'
