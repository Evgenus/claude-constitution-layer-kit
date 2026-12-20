"""The one entry of the feedback tools: ``python3 -m constitution_layer_kit.feedback <tool> [<flag> ...]``.

The first argument names the tool; the rest go to the tool's own ``main``. ``--help``, ``-h`` or no
argument prints the usage, which lists the six tools (K1), and exits 0. A first argument that names no tool
is refused (K2) with exit 1. After a tool that could not run, exit 1, the entry prints the closing line K3.
The exit code is the tool's: 0 done, 1 could not run, 2 refused or found, which only ``write`` and
``check`` give. The process exits only under the guard below, since the package check imports every
submodule.

For the length of the tool the entry sets ``GIT_NO_LAZY_FETCH=1`` and ``GIT_OPTIONAL_LOCKS=0`` in the
process's environment, each unless the caller set it, so that every git call and every child the tool starts
inherits both, and it removes what it set after. In a partial clone made with a filter a git call that only
reads downloads the objects it lacks over the network and writes them as packs, and with git 2.45 or later
the first variable makes git fail instead, as the second keeps a reading call from refreshing the index. An
older git ignores the first variable and still downloads.

The tool runs inside one identity scope of the entry's own, ``feedback``, since the shared texts it can meet,
a missing git among them, name the scope's identity. An exception the tool raises that is no ``SystemExit``
and no interrupt is K4, which names the tool and the exception's type and never its message, since a message
can hold a path of the project; then K3, and exit 1. No traceback is printed. An interrupt prints the shared
C12.15 and ends the process by the interrupt, as every entry of the package does.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path

from .. import cli, identity, messages
from ..model import EXIT_BROKEN, EXIT_GREEN, PREFIX_KEY
from . import check, counts, gates, show, tasks, texts, write

HELP = ("--help", "-h")

TOOLS: Mapping[str, Callable[[Sequence[str]], int]] = {
    "text": show.main,
    "counts": counts.main,
    "gates": gates.main,
    "tasks": tasks.main,
    "write": write.main,
    "check": check.main,
}

# What every git call of a tool runs with, unless the caller set its own value: no download of an object a
# partial clone lacks, and no optional lock.
GIT_SETTINGS = (("GIT_NO_LAZY_FETCH", "1"), ("GIT_OPTIONAL_LOCKS", "0"))

# The entry's own identity, for the shared texts a tool can meet. The feedback tools read no dials file; a
# scope asks for a name all the same.
IDENTITY = identity.Identity(
    namespace="feedback", gate="feedback", plugin_root=Path(), dials_file="none", kernel_keys=(PREFIX_KEY,)
)


@contextmanager
def git_settings() -> Iterator[None]:
    """Sets each of `GIT_SETTINGS` the caller did not set, for the length of the scope, and removes them
    again as it closes."""
    added = [name for name, _ in GIT_SETTINGS if name not in os.environ]
    for name, value in GIT_SETTINGS:
        os.environ.setdefault(name, value)
    try:
        yield
    finally:
        for name in added:
            os.environ.pop(name, None)


def run(name: str, tool: Callable[[Sequence[str]], int], argv: Sequence[str]) -> int:
    """The tool's exit code, run with the git settings and in the entry's scope; K4 and exit 1 where it
    raised an exception that is no SystemExit and no interrupt."""
    with git_settings(), identity.declared(IDENTITY):
        try:
            return tool(argv)
        except Exception as exc:  # the net under every planned failure: no traceback, no message
            print(texts.k4_unexpected(name, type(exc).__name__), file=sys.stderr)
            return EXIT_BROKEN


def main(argv: Sequence[str]) -> int:
    if not argv or argv[0] in HELP:
        print(texts.k1_usage())
        return EXIT_GREEN
    tool = TOOLS.get(argv[0])
    if tool is None:
        print(texts.k2_unknown_tool(argv[0]), file=sys.stderr)
        return EXIT_BROKEN
    try:
        code = run(argv[0], tool, argv[1:])
    except KeyboardInterrupt:
        print(messages.c12_interrupted().render(), file=sys.stderr)
        return cli.die_by_interrupt()
    if code == EXIT_BROKEN:
        print(texts.k3_could_not_run(argv[0]), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
