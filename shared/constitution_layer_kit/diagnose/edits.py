"""The copy that stays, for a person to try an edit in before anyone makes it in the project."""

from __future__ import annotations

import os
from pathlib import Path

from .. import messages
from ..errors import ConfigurationFailure
from . import copying, files
from .model import CouldNotRun
from .project import Project


def copy_to(project: Project, folder: Path) -> Path:
    """Makes the copy in a new or an empty folder. One inside the project is refused before anything is made
    there, by whatever path it is named."""
    real = Path(os.path.realpath(folder))
    if files.lies_in(real, project.shut):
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
