"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and
gives the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their
own, `made_up_tc<n>.py`. `PROJECT` holds the files that a small project needs so that every scenario can
arise in it. What several scenarios ask of the project stands here alone."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_tc1
import made_up_tc3
import made_up_tc5
import made_up_tc6
import made_up_tc7
from constitution_layer_kit.testing.player import MadeUpRuns

PROJECT: Mapping[str, str] = {
    "constitution.yaml": "module_prefix: const-\nconst-task-close:\n  coverage: []\n",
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
    "TC-3": made_up_tc3.made_up_runs,
    "TC-5": made_up_tc5.made_up_runs,
    "TC-6": made_up_tc6.made_up_runs,
    "TC-7": made_up_tc7.made_up_runs,
}
