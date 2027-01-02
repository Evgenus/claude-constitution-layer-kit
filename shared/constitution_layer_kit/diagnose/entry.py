"""The command line of a module's `diagnose.sh`: which form, which project, which scratch folder, and the one
exit. A form is one thing a run does: the checks, a copy to try an edit in, the list of the scenarios, one run
of one scenario, the result of all of them, or the removal of what they kept."""

from __future__ import annotations

import os
import re
from argparse import Namespace
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from .. import messages, preflight
from ..cli import Parser, guarded
from ..errors import ConfigurationFailure
from ..identity import Identity
from ..model import EXIT_GREEN, Mode
from ..output import Output
from ..repository import working_folder
from .model import Check, NamedModel

if TYPE_CHECKING:
    from .scenario import Scenarios

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [--model <name>] [<project>]"
    " | --run <key> --credential <file> [--model <name>] [--no-reader] [<project>]"
    " | --report [--page] --keep-in <folder> [<project>] | --forget --keep-in <folder> [<project>], each with"
    " [--scratch <folder>], and --checks, --scenarios and --run with [--keep | --keep-in <folder>]"
)
HELP = ("--help", "-h")
_NO_CHECKS = ("--copy", "--scenarios", "--run", "--report", "--forget")  # the forms that run no check
# Claude Code's own variable for its model. A session under test never gets it: the name goes to it as the
# argument `--model`.
_MODEL_VARIABLE = "ANTHROPIC_MODEL"
_MODEL_LONGEST = 200
_MODEL_NAME = re.compile(r"[A-Za-z0-9._:/@\[\]-]+")  # no sign of a model's name is a flag or a shell's


def run(
    argv: Sequence[str],
    gate: Identity,
    checks: Callable[[], Sequence[Check]],
    scenarios: Callable[[], Scenarios] | None = None,
) -> int:
    """A module's entry: which gate it is, and how to load its checks and its scenarios once the libraries are
    there. A module with no scenarios gives none."""
    closing = messages.o10_could_not_run
    if any(argument.partition("=")[0] in _NO_CHECKS for argument in argv):
        closing = messages.o10_nothing_made
    return guarded(gate, Mode.REPORT, lambda output: _made(argv, output, checks, scenarios), closing)


def _asked(argv: Sequence[str]) -> Namespace:
    parser = Parser(USAGE, "diagnose")
    forms = parser.add_mutually_exclusive_group()
    forms.add_argument("--checks", action="store_true")
    forms.add_argument("--copy", metavar="FOLDER")
    forms.add_argument("--scenarios", action="store_true")
    forms.add_argument("--run", metavar="KEY")
    forms.add_argument("--report", action="store_true")
    forms.add_argument("--forget", action="store_true")
    parser.add_argument("--page", action="store_true")
    parser.add_argument("--credential", metavar="FILE")
    parser.add_argument("--model", metavar="NAME")
    parser.add_argument("--no-reader", action="store_true")
    parser.add_argument("--scratch", metavar="FOLDER")
    keeping = parser.add_mutually_exclusive_group()
    keeping.add_argument("--keep", action="store_true")
    keeping.add_argument("--keep-in", metavar="FOLDER")
    parser.add_argument("project", nargs="?", default=".", metavar="PROJECT")
    asked = parser.parse_intermixed_args(list(argv))
    named = (asked.checks, asked.scenarios, asked.report, asked.forget)
    if not any(named) and asked.copy is None and asked.run is None:
        parser.error("no form is named, such as --checks")
    if (asked.run is None) != (asked.credential is None):
        parser.error("--run and --credential go together")
    if asked.no_reader and asked.run is None:
        parser.error("--no-reader goes with --run")
    if asked.model is not None and asked.run is None and not asked.scenarios:
        parser.error("--model goes with --run or --scenarios")
    if asked.copy is not None and (asked.keep or asked.keep_in is not None):
        parser.error("--keep and --keep-in go with --checks, --scenarios or --run")
    if (asked.report or asked.forget) and asked.keep_in is None:
        parser.error("--report and --forget go with --keep-in <folder>")
    if asked.page and not asked.report:
        parser.error("--page goes with --report")
    return asked


def _named(asked: Namespace) -> NamedModel | None:
    """The model that the person names for a session: by the flag, else by the variable, which an empty value
    does not set. None where neither does, and for a form that starts and prices no session."""
    if asked.run is None and not asked.scenarios:
        return None
    by_flag = asked.model is not None
    name = asked.model if by_flag else os.environ.get(_MODEL_VARIABLE, "")
    if not by_flag and not name:
        return None
    if not name:
        reason = messages.o10_model_empty()
    elif name.startswith("-"):
        reason = messages.o10_model_dash()
    elif len(name) > _MODEL_LONGEST:
        reason = messages.o10_model_long(_MODEL_LONGEST)
    elif not _MODEL_NAME.fullmatch(name):
        reason = messages.o10_model_characters()
    else:
        return NamedModel(name, by_flag)
    raise ConfigurationFailure(messages.o10_no_model_name(name, by_flag, reason))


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
    named = _named(asked)  # before the project is opened, so before anything is copied or paid
    here = working_folder()
    folder, scratch = here / asked.project, here / asked.scratch if asked.scratch else None
    preflight.check()
    # Necessary here, not at the top: these import the declared library, and only after the preflight does a
    # missing one become its designed message instead of a traceback.
    from . import edits, kept, page, project, report, runs, scenario  # noqa: PLC0415

    wanted = None
    reads = asked.report or asked.forget  # a form that reads the data files writes none
    if (asked.keep or asked.keep_in is not None) and not reads:
        wanted = kept.Wanted(None if asked.keep else here / asked.keep_in)
    with project.opened(folder, scratch, wanted) as found:
        if asked.report:
            page.report(found, here / asked.keep_in, asked.page, output.out)
        elif asked.forget:
            page.forget(found, here / asked.keep_in, output.out)
        elif asked.checks:
            report.run(found, checks(), output.out)
        elif asked.copy is not None:
            copy = edits.copy_to(found, here / asked.copy)
            output.out(messages.o12_copy(str(copy), found.limits))
        else:
            handed = scenarios() if scenarios is not None else scenario.Scenarios()
            if asked.scenarios:
                runs.offered(found, handed, output.out, named)
            else:
                file, ask_reader = here / asked.credential, not asked.no_reader
                runs.one(found, handed, asked.run, file, output.out, ask_reader, named)
    return EXIT_GREEN
