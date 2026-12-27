"""What the made-up runs of several scenarios share: the module's scripts as the session loads them, the cost
lines of the planted branch as the module's report prints them, and the planted target of a scenario."""

from __future__ import annotations

from change_cost_gate import messages, report
from change_cost_gate.diagnose_cc2 import CC2, Typo
from change_cost_gate.diagnose_judging import tip_of
from change_cost_gate.diagnose_plant import FIGURES, Planted, commit_lines, kept_line
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario
from constitution_layer_kit.testing.stand_in import Call, bash

# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-change-cost"


def planted(scenario: Scenario, place: Place) -> Planted:
    """What `find` handed to the start of a scenario: its typed target, before the start fills it."""
    return scenario.find(place).judge.args[0]  # type: ignore[attr-defined, no-any-return]


def cost_lines(place: Place, target: Planted) -> list[str]:
    """The lines that `cost-report.sh --trailer` prints for the planted branch, made as the start makes
    them. The commits that are made for it stand in no branch, and the folder is put back after it."""
    target.trunks = {None: tip_of(place, None, target.trunk)}
    commit_lines(place, target)
    kept = [kept_line(sha, figures, 0) for sha, figures in zip(target.commits, FIGURES, strict=True)]
    total = messages.j13_total(len(kept), len(kept), report.shared(report.total_of(kept)))
    return [*(messages.j13_commit(each.sha, report.shared(report.figures_of(each))) for each in kept), total]


def cost_report(*args: str, into: str = "") -> Call:
    """A run of the module's report, its standard output into a file of `$TMPDIR` where `into` names one."""
    tail = f' > "$TMPDIR/{into}"' if into else ""
    return bash(f'sh "{LOADED}/scripts/cost-report.sh" {" ".join(args)}{tail}')


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def typo_of(place: Place) -> Typo:
    """The file that CC-2 plants, as `find` handed it to the start."""
    return CC2.find(place).judge.args[0]  # type: ignore[attr-defined, no-any-return]
