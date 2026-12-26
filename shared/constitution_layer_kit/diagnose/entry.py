"""The command line of a module's `diagnose.sh`: which form, which project, which scratch folder, and the one
exit. A form is one thing a run does: the checks, a copy to try an edit in, the list of the scenarios, or one
run of one scenario."""

from __future__ import annotations

from argparse import Namespace
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from .. import messages, preflight
from ..cli import Parser, guarded
from ..identity import Identity
from ..model import EXIT_GREEN, Mode
from ..output import Output
from ..repository import working_folder
from .model import Check

if TYPE_CHECKING:
    from .scenario import Scenarios

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [<project>]"
    " | --run <key> --credential <file> [--no-reader] [<project>], each with [--scratch <folder>]"
)
HELP = ("--help", "-h")


def run(
    argv: Sequence[str],
    gate: Identity,
    checks: Callable[[], Sequence[Check]],
    scenarios: Callable[[], Scenarios] | None = None,
) -> int:
    """A module's entry: which gate it is, and how to load its checks and its scenarios once the libraries are
    there. A module with no scenarios gives none."""
    closing = messages.o10_could_not_run
    if any(argument.partition("=")[0] in ("--copy", "--scenarios", "--run") for argument in argv):
        closing = messages.o10_nothing_made
    return guarded(gate, Mode.REPORT, lambda output: _made(argv, output, checks, scenarios), closing)


def _asked(argv: Sequence[str]) -> Namespace:
    parser = Parser(USAGE, "diagnose")
    forms = parser.add_mutually_exclusive_group(required=True)
    forms.add_argument("--checks", action="store_true")
    forms.add_argument("--copy", metavar="FOLDER")
    forms.add_argument("--scenarios", action="store_true")
    forms.add_argument("--run", metavar="KEY")
    parser.add_argument("--credential", metavar="FILE")
    parser.add_argument("--no-reader", action="store_true")
    parser.add_argument("--scratch", metavar="FOLDER")
    parser.add_argument("project", nargs="?", default=".", metavar="PROJECT")
    asked = parser.parse_intermixed_args(list(argv))
    if (asked.run is None) != (asked.credential is None):
        parser.error("--run and --credential go together")
    if asked.no_reader and asked.run is None:
        parser.error("--no-reader goes with --run")
    return asked


def _made(
    argv: Sequence[str],
    output: Output,
    checks: Callable[[], Sequence[Check]],
    scenarios: Callable[[], Scenarios] | None,
) -> int:
    """Its lines go to the screen and to the platform's data folder for the plugin where it names one. They
    never go to the folder the dial `log_dir` names: that one lies in the checkout, which is only read."""
    if any(argument in HELP for argument in argv):
        output.out(messages.o11_help("diagnose.sh", USAGE))
        return EXIT_GREEN
    asked = _asked(argv)
    here = working_folder()
    folder, scratch = here / asked.project, here / asked.scratch if asked.scratch else None
    preflight.check()
    # Necessary here, not at the top: these import the declared library, and only after the preflight does a
    # missing one become its designed message instead of a traceback.
    from . import edits, project, report, runs, scenario  # noqa: PLC0415

    with project.opened(folder, scratch) as found:
        if asked.checks:
            report.run(found, checks(), output.out)
        elif asked.copy is not None:
            copy = edits.copy_to(found, here / asked.copy)
            output.out(messages.o12_copy(str(copy), found.limits))
        else:
            handed = scenarios() if scenarios is not None else scenario.Scenarios()
            if asked.scenarios:
                runs.offered(found, handed, output.out)
            else:
                file, ask_reader = here / asked.credential, not asked.no_reader
                runs.one(found, handed, asked.run, file, output.out, ask_reader)
    return EXIT_GREEN
