"""The copy that stays, for a person to try an edit in before anyone makes it in the project."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from .. import messages
from ..errors import ConfigurationFailure
from . import copying, files, processes
from .model import CouldNotRun
from .project import Project


def copy_to(project: Project, folder: Path) -> Path:
    """Makes the copy in a new or an empty folder. One inside the project is refused before anything is made
    there, by whatever path it is named."""
    real = Path(os.path.realpath(folder))
    if files.lies_in(real, tuple(_project(project))):
        raise ConfigurationFailure(messages.o10_copy_inside(str(real)))
    try:
        real.mkdir(parents=True, exist_ok=True)
        if any(real.iterdir()):
            raise ConfigurationFailure(messages.o10_copy_not_empty(str(real)))
        return copying.make_copy(project, real)
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        raise ConfigurationFailure(messages.o10_no_copy(str(real), reason)) from exc
    except CouldNotRun as exc:
        raise ConfigurationFailure(messages.o10_no_copy(str(real), str(exc))) from exc


def _project(project: Project) -> Iterator[Path]:
    """Every folder that counts as the project: its checkouts, git's own folder, and the same of each checkout
    that holds it as a submodule."""
    yield from project.tops
    top: str = str(project.root)
    while top:
        store = ("rev-parse", "--path-format=absolute", "--git-common-dir")
        yield Path(processes.git(Path(top), project.env, *store).rstrip("\n"))
        yield Path(top)
        held = ("rev-parse", "--show-superproject-working-tree")
        top = processes.git(Path(top), project.env, *held).rstrip("\n")
