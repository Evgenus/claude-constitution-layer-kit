"""The command line of a module's `diagnose.sh`: which project, which scratch folder, and the one exit."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .. import messages, preflight
from ..cli import Parser, guarded
from ..identity import Identity
from ..model import EXIT_GREEN, Mode
from ..output import Output
from ..repository import working_folder
from .model import Check

USAGE = "--checks [<project>] [--scratch <folder>]"
HELP = ("--help", "-h")


def run(argv: Sequence[str], gate: Identity, checks: Callable[[], Sequence[Check]]) -> int:
    """A module's entry: which gate it is, and how to load its checks once the libraries are there."""
    return guarded(
        gate, Mode.REPORT, lambda output: _checks(argv, output, checks), messages.o10_could_not_run
    )


def _checks(argv: Sequence[str], output: Output, checks: Callable[[], Sequence[Check]]) -> int:
    """Its lines go to the screen and to the platform's data folder for the plugin, never to the folder the
    dial `log_dir` names: that one lies in the checkout, which is only read."""
    if any(argument in HELP for argument in argv):
        output.out(messages.o11_help("diagnose.sh", USAGE))
        return EXIT_GREEN
    parser = Parser(USAGE, "diagnose")
    parser.add_argument("--checks", nargs="?", const=".", required=True, metavar="PROJECT")
    parser.add_argument("--scratch", default=None, metavar="FOLDER")
    asked = parser.parse_args(list(argv))
    here = working_folder()
    folder, scratch = here / asked.checks, here / asked.scratch if asked.scratch else None
    preflight.check()
    # Necessary here, not at the top: these import the declared library, and only after the preflight does a
    # missing one become its designed message instead of a traceback.
    from . import project, report  # noqa: PLC0415

    with project.opened(folder, scratch) as found:
        report.run(found, checks(), output.out)
    return EXIT_GREEN
