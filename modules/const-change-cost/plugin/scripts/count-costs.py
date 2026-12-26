#!/usr/bin/env python3
"""const-change-cost: the count. Entry point.

Events:   SessionStart (async), Stop (async) — the hooks only start it; none of its own. A person runs it too.
Modes:    --all      count every complete window not yet counted, of every session in the clone's logs;
          --session  the same for the session CLAUDE_CODE_SESSION_ID names, and no other.
          Both run as an act: git and ccusage have no deadline here.
Reads:    with --session alone, the hook's event on stdin, where CLAUDE_PLUGIN_DATA is set or
          CLAUDE_CODE_SESSION_ID is not: its session_id, for a run without that variable, and its
          transcript_path; the two logs and the file of counts in the folder const-change-cost/ of the
          clone's git common directory (the start log, the commit log, the file of counts); the transcripts
          the start log names;
          from the environment CLAUDE_CODE_SESSION_ID for --session and CLAUDE_PLUGIN_DATA, where the
          pinned ccusage is installed; with CLAUDE_PLUGIN_DATA unset, as in a person's shell, the data
          folder that a hook recorded in the file plugin-data beside the logs.
          Where it is set, the count records it there; the dials file, for the project's prices, and
          the plugin's own list, model-prices.json.
Writes:   the file of counts; and, with --session, one start line, source `stop`, where the event is the
          counted session's and no start line of that session holds its transcript_path. A session with no
          start line gets none.
The count: per commit, the window from the session's previous commit, or its start, to the commit's time in
          milliseconds, cut from the session's own records dated at or after its earliest logged start, and
          counted by the pinned ccusage over a throwaway folder that holds that window alone. A window is
          complete once a record of the session is dated after the commit; an incomplete one waits. Each
          count is one line of the file of counts. It is made again only where a model of it had no official
          price: when a better one is known, and once when another ccusage is pinned. It is kept only
          with the same tokens and no worse price. A commit whose session
          has no logged start, or that was made before its first, gets no count. This file reads no token
          count of a transcript.
Exit:     0 done, nothing to do included, the closing line saying how many commits were counted, wait or
          cannot be counted; 1 a configuration failure — the count could not run, or it ran without the
          project's prices, since the dials file or the list in it cannot be read, and says so. Never 2: it has
          no finding.
          It blocks nothing and judges nothing: a hook that runs it is async, so a count that cannot run, exit
          1 with its line, stops no turn and no start; the commits it did not count wait for a later pass.
Output:   the closing line and the notes on stdout; BROKEN lines on stderr. Every print is also appended, as
          one record, to the output log, under CLAUDE_PLUGIN_DATA, else nowhere; with --session the record
          names the session, and the transcript its event names. The dials: `pricing_overrides`, a price
          for each model that ccusage's table lacks, in ccusage's own names and per single token.

This file stays parseable by any Python 3 so that an interpreter below the floor gets the
teaching message rather than a syntax error. It states the release of the Python package
constitution-layer-kit that it needs, `REQUIRES`, and imports `cli` from the package that pip
installed for python3: when that fails, it prints the teaching line, which names the plugin's own
INSTALL.md, and the closing line, and exits 1; when `cli.version_failure` finds the installed release
below `REQUIRES` or of another major, it does the same with its line. Only then does it import the
package beside it, which holds the code.
"""

import os
import sys

FLOOR = (3, 12)
REQUIRES = "2.15.0"  # the release of the Python package constitution-layer-kit this file needs

# Percent formatting on purpose: this file must parse on any Python 3, and f-strings do not.
TOO_OLD = (
    "BROKEN: const-change-cost needs Python %d.%d or newer, found %d.%d — fix: install a"
    " current Python 3 (https://www.python.org/downloads/) and put it first on PATH"
    "\n"
    "BROKEN: the count could not run — no commit was counted\n"
)

if sys.version_info < FLOOR:
    sys.stderr.write(TOO_OLD % (FLOOR + tuple(sys.version_info[:2])))  # noqa: UP031
    sys.exit(1)

# The shared code is the Python package constitution-layer-kit, which pip installs for python3. An
# environment without it must say so in words, not in a traceback: only the first stderr line reaches
# the user. The line names the install note of this plugin, the folder above this file's: its path is
# shown with a backslash and a line break escaped, by hand, since nothing can be imported to do it.
GUIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INSTALL.md")
NO_SHARED_CODE = (
    "BROKEN: const-change-cost needs the Python package constitution-layer-kit %s or a later %s.x release,"
    " and python3 cannot import it — fix: install it for python3 as %s says"
    "\n"
    "BROKEN: the count could not run — no commit was counted\n"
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
    "const-change-cost",
    REQUIRES,
    GUIDE,
    "",
)
if failure is not None:
    sys.stderr.write(failure + "\n" + NO_SHARED_CODE.partition("\n")[2])
    sys.exit(1)

from change_cost_gate import start  # noqa: E402

if __name__ == "__main__":
    sys.exit(start.count_main(sys.argv[1:]))
