#!/usr/bin/env python3
"""const-change-cost: entry point of the module's diagnosis in one project. Its checks look for settings that
the module takes and that do not do what they say, and for facts of the project that the module's rules meet.
Its scenarios give a small task to a session of Claude Code in a copy of the project and judge what it did.

It hands the module's checks and scenarios, held by its package, to the shared runner. The project's checkout
is only read, and nothing of it is run there: what has to run, runs in a copy in a scratch folder outside the
project. The checks call no model. Only --run does, with the person's own credential, behind a fence that
macOS alone has.

Modes:    each takes one more word, PROJECT, a folder of the project; by default it is the current one:
          --checks [--keep | --keep-in FOLDER]
                               look at how the module is set up; prints each check, what this run could not
                               see there, and one closing line with three counts: the checks that ran, that
                               could not, and that had nothing to look at;
          --copy FOLDER        make a copy of the project in FOLDER, new or empty, to try an edit there; it
                               stays after the run;
          --scenarios [--model NAME] [--keep | --keep-in FOLDER]
                               say which scenarios the project can show, which it cannot and why,
                               and what a run of each costs;
          --run KEY --credential FILE [--model NAME] [--no-reader] [--keep | --keep-in FOLDER]
                               one run of one scenario with the real model; prints the verdict and what a
                               person must know to read it. FILE holds one line, the person's credential. This
                               entry never opens it: a small shell script checks it and hands it on;
          --report [--page] --keep-in FOLDER
                               tell the result of a diagnosis from the data files of FOLDER; with --page,
                               write it as a page there too;
          --forget --keep-in FOLDER
                               remove from FOLDER the data files, the answers and the pages of a diagnosis,
                               and FOLDER itself where it is then empty;
          --model NAME         with --scenarios or --run, names the model that a scenario's session runs on;
                               without it the variable ANTHROPIC_MODEL names one;
          --no-reader          with --run, asks no second model what the session's messages say: the person
                               reads them;
          --keep               with --checks, --scenarios or --run, writes what the form tells into a data
                               file too, in a new folder outside the project, which stays;
          --keep-in FOLDER     with the same three, writes the data file in FOLDER, made where it is missing;
                               with --report and --forget, names the folder of the data files. The page is
                               written there too. FOLDER stands outside the project;
          --scratch FOLDER     with any mode, the folder to work in, outside the project, made where it is
                               missing and left empty; by default one of its own in the system's temporary
                               folder, removed at the end.
Reads:    from constitution.yaml this module's block, as written; the project's git settings, its refs and
          history; the module's two logs and its file of counts in the clone's git common directory, and the
          data folder they record; Claude Code's settings, the user's among them. In copies of the project
          it runs the module's own start hook and reports, and one commit and one merge of its own, to see
          whether the commit log takes them.
Exit:     0 the run was made, whatever it saw; 1 it could not be made. Advisory, never red.
Output:   the report on stdout, a configuration failure (BROKEN) on stderr. Every print is also appended to
          the output log under the directory the environment variable CLAUDE_PLUGIN_DATA names, else nowhere.
          The dial log_dir is not followed: its folder lies in the checkout.

This file stays parseable by any Python 3, as the gate's entry does.
"""

import os
import sys

FLOOR = (3, 12)
REQUIRES = "2.17.0"  # the release of the Python package constitution-layer-kit this file needs

# Percent formatting on purpose: this file must parse on any Python 3, and f-strings do not.
TOO_OLD = (
    "BROKEN: const-change-cost needs Python %d.%d or newer, found %d.%d — fix: install a current"
    " Python 3 (https://www.python.org/downloads/) and put it first on PATH\n"
    "BROKEN: the checks could not run — none was made\n"
)

if sys.version_info < FLOOR:
    sys.stderr.write(TOO_OLD % (FLOOR + tuple(sys.version_info[:2])))  # noqa: UP031
    sys.exit(1)

GUIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INSTALL.md")
NO_SHARED_CODE = (
    "BROKEN: const-change-cost needs the Python package constitution-layer-kit %s or a later %s.x release,"
    " and python3 cannot import it — fix: install it for python3 as %s says\n"
    "BROKEN: the checks could not run — none was made\n"
)

try:
    from constitution_layer_kit import cli  # noqa: E402  (after the floor check)
except ImportError:
    shown = GUIDE.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    sys.stderr.write(NO_SHARED_CODE % (REQUIRES, REQUIRES.partition(".")[0], shown))  # noqa: UP031
    sys.exit(1)

failure = cli.version_failure("const-change-cost", REQUIRES, GUIDE, "")
if failure is not None:
    sys.stderr.write(failure + "\n" + NO_SHARED_CODE.partition("\n")[2])
    sys.exit(1)

from change_cost_gate import start  # noqa: E402
from constitution_layer_kit.diagnose import entry  # noqa: E402

if __name__ == "__main__":
    sys.exit(entry.run(sys.argv[1:], start.DIAGNOSE, start.load_checks, start.load_scenarios))
