#!/usr/bin/env python3
"""const-task-close: entry point of the checks of the module's setup in one project: settings that the module
takes and that do not do what they say, and facts of the project that the module's rules meet.

It hands the module's checks, held by its package, to the shared runner, which opens the project, runs each
check and prints what it saw. No model is called. The project's checkout is only read, and nothing of it is
run: the module's own scripts run in a copy, in a scratch folder outside the project.

Modes:    --checks [PROJECT]   look at the project that holds the folder PROJECT, the current folder by
                               default; prints each check, what this run could not see there, and one closing
                               line with three counts: the checks that ran, that could not, and that had
                               nothing to look at;
          --scratch FOLDER     the one folder to write in, made where it is missing and left empty; by
                               default one of its own in the system's temporary folder, removed at the end.
Reads:    from constitution.yaml this module's dials, severity and log_dir too; the project's git settings,
          history and tracked files; Claude Code's settings and plugin records, the user's among them.
Exit:     0 the checks ran, whatever they saw; 1 the run could not be made. Advisory, never red.
Output:   the report on stdout, a configuration failure (BROKEN) on stderr. Every print is also appended to
          the output log under the directory the environment variable CLAUDE_PLUGIN_DATA names, else nowhere.
          The dial log_dir is not followed: its folder lies in the checkout.

This file stays parseable by any Python 3, as the gate's entry does.
"""

import os
import sys

FLOOR = (3, 12)
REQUIRES = "2.9.0"  # the release of the Python package constitution-layer-kit this file needs

# Percent formatting on purpose: this file must parse on any Python 3, and f-strings do not.
TOO_OLD = (
    "BROKEN: const-task-close needs Python %d.%d or newer, found %d.%d — fix: install a current"
    " Python 3 (https://www.python.org/downloads/) and put it first on PATH\n"
    "BROKEN: the checks could not run — none was made\n"
)

if sys.version_info < FLOOR:
    sys.stderr.write(TOO_OLD % (FLOOR + tuple(sys.version_info[:2])))  # noqa: UP031
    sys.exit(1)

GUIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INSTALL.md")
NO_SHARED_CODE = (
    "BROKEN: const-task-close needs the Python package constitution-layer-kit %s or a later %s.x release,"
    " and python3 cannot import it — fix: install it for python3 as %s says\n"
    "BROKEN: the checks could not run — none was made\n"
)

try:
    from constitution_layer_kit import cli  # noqa: E402  (after the floor check)
except ImportError:
    shown = GUIDE.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    sys.stderr.write(NO_SHARED_CODE % (REQUIRES, REQUIRES.partition(".")[0], shown))  # noqa: UP031
    sys.exit(1)

failure = cli.version_failure("const-task-close", REQUIRES, GUIDE, "")
if failure is not None:
    sys.stderr.write(failure + "\n" + NO_SHARED_CODE.partition("\n")[2])
    sys.exit(1)

from constitution_layer_kit.diagnose import entry  # noqa: E402
from task_close_gate import start  # noqa: E402

if __name__ == "__main__":
    sys.exit(entry.run(sys.argv[1:], start.DIAGNOSE, start.load_checks))
