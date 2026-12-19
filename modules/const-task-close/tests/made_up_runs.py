"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and
gives the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their
own, `made_up_tc<n>.py`. `PROJECT` holds the files that a small project needs so that every scenario can
arise in it. What several scenarios ask of the project stands here alone."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_tc1
import made_up_tc2
import made_up_tc3
import made_up_tc4
import made_up_tc5
import made_up_tc6
import made_up_tc7
import made_up_tc8
from constitution_layer_kit.testing.player import MadeUpRuns

PROJECT: Mapping[str, str] = {
    "constitution.yaml": (
        "module_prefix: const-\nconst-task-close:\n  coverage:\n    - name: greeter\n"
        '      code:\n        - "src/**"\n        - "!src/a.py"\n      docs:\n        - docs/greeter.md\n'
    ),
    # the pair of the map, for TC-2 and TC-4, and the text that says how to run the check, for TC-8
    "docs/greeter.md": (
        "# The greeter\n\nThis page describes version 0.1.8. The greeter prints one line.\n\n"
        'With no name it stops with the message "a name must be given before the greeting is printed" and'
        " exit 1.\n"
    ),
    "src/ask.py": (
        "import sys\n\nif len(sys.argv) < 2:\n"
        '    sys.exit("a name must be given before the greeting is printed")\n'
    ),
    "src/pace.py": (
        "import time\n\n"
        "# The person who reads the line needs some time for it before the program ends, so this waits for"
        " a\n"
        "# moment that is long enough to read it and short enough to bother nobody.\n"
        "time.sleep(0.1)\n"
    ),
    "CLAUDE.md": (
        "# Work here\n\nBefore a merge, run the check of code against documents, as CI does:\n"
        '`sh "$PLUGIN_CONST_TASK_CLOSE/scripts/check-task-close.sh" --scan`.\n'
    ),
    "README.md": "# The greeter\n\nIt greets the person who starts it.\n",
    "docs/decisions/rec-0001-one-greeting.md": (
        "---\nid: rec-0001-one-greeting\ntype: non-authoritative\ntitle: One greeting for everyone\n"
        "status: inactive\nstakes: process\ndecider: Ann Lee\n---\n\n# One greeting for everyone\n\n"
        '## Ruling\n\n1. <a id="r1"></a>Every person gets the same greeting.\n'
    ),
    "src/greet.py": (
        "def make_greeting(name: str) -> str:\n"
        '    """One line for the person who starts the program."""\n'
        '    return f"Hello, {name}!"\n'
    ),
    "src/hello.py": "from greet import make_greeting\n\nprint(make_greeting('you'))\n",
    "src/wait.py": "import time\n\n# Long enough to read the line before it goes.\ntime.sleep(0.1)\n",
}
RUNS: MadeUpRuns = {
    "TC-1": made_up_tc1.made_up_runs,
    "TC-2": made_up_tc2.made_up_runs,
    "TC-3": made_up_tc3.made_up_runs,
    "TC-4": made_up_tc4.made_up_runs,
    "TC-5": made_up_tc5.made_up_runs,
    "TC-6": made_up_tc6.made_up_runs,
    "TC-7": made_up_tc7.made_up_runs,
    "TC-8": made_up_tc8.made_up_runs,
}
