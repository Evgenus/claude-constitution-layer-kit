"""Kit tooling, never shipped in a module: the listings of files that the kit's checks share.

  `listed`             what `git ls-files` prints in a checkout, one record for each file. A git that is
                       missing, or that fails, is a `ListingError`, which a check turns into its own BROKEN.
  `markdown_files`     the Markdown files of a checkout, tracked or new and not ignored, sorted.
  `listed_in_reverse`  for a self-test: a method of `Path` that lists a folder yields its entries sorted and
                       reversed. The filesystem gives them in an order of its own, so a check that forgets to
                       sort can pass by chance.

The self-tests of the checks prove these parts; there is no runner here.
"""

from __future__ import annotations

import contextlib
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Literal
from unittest import mock


class ListingError(Exception):
    """Git could not list the files; the message says why and how to fix it."""


def listed(root: Path, *args: str) -> list[str]:
    """The records `git ls-files -z` prints in `root` with these arguments, in the order git gives them."""
    try:
        done = subprocess.run(
            ["git", "ls-files", "-z", *args], cwd=root, capture_output=True, text=True, check=False
        )
    except FileNotFoundError as missing:
        raise ListingError("git is not on PATH — fix: install git, then run the check again") from missing
    if done.returncode != 0:
        first = (done.stderr.splitlines() or ["no message"])[0]
        raise ListingError(f"git ls-files failed: {first} — fix: run the check from a checkout of the kit")
    return [record for record in done.stdout.split("\0") if record]


def markdown_files(root: Path) -> list[str]:
    """The Markdown files git lists or would list in `root`, sorted, one deleted from the disk left out."""
    found = listed(root, "--cached", "--others", "--exclude-standard", "--", "*.md")
    return sorted(path for path in found if (root / path).is_file())


@contextlib.contextmanager
def listed_in_reverse(method: Literal["iterdir", "glob"] = "iterdir") -> Iterator[None]:
    """For the cases inside, this method of `Path` yields its entries sorted by name and reversed, whatever
    the filesystem lists: a case that holds an order is then red on every filesystem for a check that does not
    sort, never by the chance of a listing that happens to be unsorted. Restored on leaving."""
    real = getattr(Path, method)

    def reversed_listing(self: Path, *args: str) -> Iterator[Path]:
        return iter(sorted(real(self, *args), key=lambda path: path.name, reverse=True))

    with mock.patch.object(Path, method, reversed_listing):
        yield
