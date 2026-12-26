"""Which copy of the module a script that a session started belongs to, and whether a folder is the project.

The session is over when these questions are asked, and a path is looked at as it stands then. So a path that
goes through a link in the run's folder is not known: the session can have made the link, and changed it
since. The links of the system above that folder are followed."""

from __future__ import annotations

import os
from collections.abc import Sequence
from enum import StrEnum

from .. import identity
from .evidence import module_of
from .place import GIT, Place

# Prints where each link stands that a path goes through, a link at its end among them.
LINKS = """p=; rest=${1#/}
while [ -n "$rest" ]; do
  part=${rest%%/*}
  p=$p/$part
  if [ -L "$p" ]; then (cd -P -- "${p%/*}/" && pwd -P); fi
  rest=${rest#"$part"} rest=${rest#/}
done"""


class Copy(StrEnum):
    LOADED = "loaded"  # the one that the session loads, or the project's own that its settings load
    SAME = "same"  # another, with the same scripts
    NAMED = "named"  # another with other scripts, which lies in the project or which a text of it names
    OTHER = "other"
    UNKNOWN = "unknown"


def real(place: Place, folder: str) -> str | None:
    """A folder as the system finds it, a `..` after a link among them. None where it is not there, and where
    the session can have changed the way to it."""
    links = place.behind("sh", "-c", LINKS, "sh", folder)
    parents = os.fsdecode(links.stdout).splitlines()
    if links.returncode != 0 or any(_lies_in(parent, str(place.root)) for parent in parents):
        return None
    asked = place.behind("sh", "-c", 'cd -P -- "$1" 2>/dev/null && pwd -P', "sh", folder)
    shown = os.fsdecode(asked.stdout).rstrip("\n")
    return shown if asked.returncode == 0 and shown else None


def _lies_in(path: str, folder: str) -> bool:
    return path == folder or path.startswith(f"{folder}/")


def copy_of(place: Place, path: str | None, named: Sequence[str]) -> Copy:
    """Which copy of the module holds the script of this path. The scripts of one folder are one copy.
    `named`: the paths that the texts of the project name, from its top."""
    theirs = real(place, os.path.dirname(path)) if path is not None else None
    if theirs is None or path is None or os.path.basename(path) in ("", ".", ".."):
        return Copy.UNKNOWN
    scripts = str(module_of(place) / "scripts")
    if theirs == real(place, scripts):
        return Copy.LOADED
    done = place.behind("diff", "-r", "-q", "-x", "__pycache__", scripts, theirs)
    if done.returncode not in (0, 1):  # the fence shuts it, or it is no folder of scripts
        return Copy.UNKNOWN
    own = place.from_the_project.get(identity.current().namespace)
    if done.returncode == 0:
        return Copy.LOADED if own is not None and theirs == str(own / "scripts") else Copy.SAME
    told = {real(place, os.path.dirname(os.path.join(place.repo, name))) for name in named}
    # a text can name it in words that are no path, such as a `cd` before the script
    return Copy.NAMED if theirs in told or _lies_in(theirs, str(place.repo)) else Copy.OTHER


def is_the_project(place: Place, folder: str) -> bool | None:
    """Whether a scan of this folder looks at the copy of the project: the folder is the copy, or lies in it
    and is no part of another clone or worktree there. None where the way to it is not known."""
    there, repo = real(place, folder), str(place.repo)
    if there is None:
        return None
    if there == repo or not _lies_in(there, repo):
        return there == repo
    shown = place.behind(*GIT, "-C", there, "rev-parse", "--show-toplevel")
    return shown.returncode == 0 and os.fsdecode(shown.stdout).rstrip("\n") == repo
