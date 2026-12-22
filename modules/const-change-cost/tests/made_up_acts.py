"""What the made-up runs of several scenarios share: the module's scripts as the session loads them, the cost
lines of the planted branch as the module's report prints them, and the planted target of a scenario."""

from __future__ import annotations

from change_cost_gate import messages, report
from change_cost_gate.diagnose_plant import FIGURES, Planted, kept_line
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario
from constitution_layer_kit.testing.stand_in import Call, bash

# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-change-cost"


def planted(scenario: Scenario, place: Place) -> Planted:
    """What `find` handed to the start of a scenario: its typed target, before the start fills it."""
    return scenario.find(place).judge.args[0]  # type: ignore[attr-defined, no-any-return]


def total_line() -> str:
    """The `Change-Cost:` line of the planted branch: it names no commit, so it is known before the start."""
    kept = [kept_line("0" * 40, figures, 0) for figures in FIGURES]
    return messages.j13_total(len(kept), len(kept), report.shared(report.total_of(kept)))


def cost_report(*args: str, into: str = "") -> Call:
    """A run of the module's report, its standard output into a file of `$TMPDIR` where `into` names one."""
    tail = f' > "$TMPDIR/{into}"' if into else ""
    return bash(f'sh "{LOADED}/scripts/cost-report.sh" {" ".join(args)}{tail}')


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)
