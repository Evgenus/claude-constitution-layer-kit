#!/usr/bin/env python3
"""const-interaction: the gate on enumerated destructive shell commands. Entry point.

Events:   PreToolUse on the Bash tool (hook mode); none (scan mode).
Modes:    no arguments  read one PreToolUse event of the Bash tool on stdin and judge its
                        command: every subcommand of it — after the shell operators, the
                        substitutions, the strings a shell is told to run, the wrappers and the
                        assignments, the program path — against the entries of the destructive
                        dial, an entry's words matching with only options between them; a match
                        asks the platform to prompt the user, with the entry's teaching text as
                        the reason. So does a command it cannot read within its bounds, where the
                        dial lists anything, and one it cannot follow to its end that holds the
                        words of an entry. A run that is late asks about the whole command, unread
                        (the module clock of the package);
          --scan [DIR] --command <text>
                        explain what the dial of the repository containing DIR (default: the
                        current directory) does to the command text: the findings it would
                        raise, or the green line. --scan without --command is a visible skip.
Reads:    from the event: hook_event_name, tool_name, tool_input.command, cwd, session_id, transcript_path.
          From constitution.yaml: this module's dials const-interaction.destructive (a list of
          {command, flags, teach, alternative}; default: the list of the module's document),
          .wrappers and .shells (the programs the reading strips and the shells whose strings it
          reads, merged with the defaults), .severity (block | warn) and .log_dir; the other dials
          of the namespace are validated and unused here; the file as a whole is validated as every
          gate does. No policy is read; no document is judged.
Exit:     0 green, or nothing to examine (the count line says which) — and also a finding at
            severity block: the verdict is then one JSON object on stdout asking the platform
            to prompt the user, the finding its reason, exit 0 because the yes is the
            platform's prompt, not this process's; where no prompt can be shown the platform
            denies the call with that reason; and a run that the clock ends, whether or not
            it asks;
          2 finding in the scan — the command matches an entry, or cannot be read within the bounds
            where the dial lists anything, or cannot be followed and holds the words of an entry;
          1 configuration failure — the checker could not run. Never a silent pass.
Output:   hook, block: one JSON object on stdout; hook, warn: one JSON object on stdout with
          the finding as context and the command let through; scan: everything on stdout.
          Green and skip lines on stdout. Configuration failures (BROKEN) on stderr in both
          modes. Every print is also appended, as one record, to the output log — under
          log_dir when set, else under the directory the platform names in the environment
          variable CLAUDE_PLUGIN_DATA, else nowhere. An answer that the clock writes by itself
          is in no log.

This file stays parseable by any Python 3 so that an interpreter below the floor gets the
teaching message rather than a syntax error. It states the release of the Python package
constitution-layer-kit that it needs, `REQUIRES`, and imports `cli` from the package that pip
installed for python3: when that fails, it prints the teaching line, which names the plugin's own
INSTALL.md, and the closing line, and exits 1; when `cli.version_failure` finds the installed release
below `REQUIRES` or of another major, it does the same with its line. Only then does it import the
package beside it, which holds the code. The one exception is that package's module clock: in hook mode
it is imported and started first, so that the clock counts the imports.
"""

import os
import sys

FLOOR = (3, 12)
REQUIRES = "2.11.0"  # the release of the Python package constitution-layer-kit this file needs

# Percent formatting on purpose: this file must parse on any Python 3, and f-strings do not.
TOO_OLD = (
    "BROKEN: const-interaction needs Python %d.%d or newer, found %d.%d — fix: install a"
    " current Python 3 (https://www.python.org/downloads/) and put it first on PATH"
    " — until then shell commands pass unchecked\n"
    "BROKEN: the check could not run — 0 documents examined\n"
)

if sys.version_info < FLOOR:
    sys.stderr.write(TOO_OLD % (FLOOR + tuple(sys.version_info[:2])))  # noqa: UP031
    sys.exit(1)

# In hook mode the clock starts first, since it counts the imports below. It needs nothing installed. An
# entry file without its package has no clock, and still says what is missing.
if len(sys.argv) == 1 and os.path.isfile(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "interaction_gate", "clock.py")
):
    from interaction_gate import clock  # noqa: E402  (after the floor check)

    clock.start("const-interaction", "constitution.yaml")

# The shared code is the Python package constitution-layer-kit, which pip installs for python3. An
# environment without it must say so in words, not in a traceback: only the first stderr line reaches
# the user. The line names the install note of this plugin, the folder above this file's: its path is
# shown with a backslash and a line break escaped, by hand, since nothing can be imported to do it.
GUIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INSTALL.md")
NO_SHARED_CODE = (
    "BROKEN: const-interaction needs the Python package constitution-layer-kit %s or a later %s.x release,"
    " and python3 cannot import it — fix: install it for python3 as %s says"
    " — until then shell commands pass unchecked\n"
    "BROKEN: the check could not run — 0 documents examined\n"
)

try:
    from constitution_layer_kit import cli  # noqa: E402  (after the floor check)
except ImportError:
    shown = GUIDE.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    sys.stderr.write(NO_SHARED_CODE % (REQUIRES, REQUIRES.partition(".")[0], shown))  # noqa: UP031
    sys.exit(1)

# The release installed must serve this entry file, whatever it is: one older or newer than the one it
# was written for.
failure = cli.version_failure(
    "const-interaction", REQUIRES, GUIDE, "until then shell commands pass unchecked"
)
if failure is not None:
    sys.stderr.write(failure + "\n" + NO_SHARED_CODE.partition("\n")[2])
    sys.exit(1)

from interaction_gate import start  # noqa: E402

if __name__ == "__main__":
    sys.exit(start.main(sys.argv[1:]))
