"""Says which gate this is, which flags its scan takes, and hands over to the shared command
line. The modes are loaded by the shared guard only after its preflight, because they need
the declared libraries."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from constitution_layer_kit import cli
from constitution_layer_kit.identity import HOOK_SECONDS, Identity
from constitution_layer_kit.model import KERNEL_KEYS, Mode

if TYPE_CHECKING:
    from constitution_layer_kit.diagnose.model import Check
    from constitution_layer_kit.diagnose.scenario import Scenarios
    from constitution_layer_kit.effect import Rule

GATE = Identity(
    namespace="const-task-close",
    gate="check-task-close",
    plugin_root=Path(__file__).resolve().parents[2],
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    # what a failure to install leaves unchecked: the turn-end tree and a change's documents, not a write
    until_installed="until then neither the tree at turn end nor a change's documents are checked",
    # the skill a red names (F10): the turn-end tree's rule, then the range check's
    skills={Mode.HOOK: "commit-before-edit", Mode.SCAN: "close-task"},
)

# the effect report's own identity: the same plugin and dials file, the entry file effect-report.py
REPORT = Identity(
    namespace="const-task-close",
    gate="effect-report",
    plugin_root=Path(__file__).resolve().parents[2],
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    until_installed="until then the effect report is not made",
)

# the identity of the module's diagnosis: the same plugin and dials file, the entry diagnose.py
DIAGNOSE = Identity(
    namespace="const-task-close",
    gate="diagnose",
    plugin_root=Path(__file__).resolve().parents[2],
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    until_installed="until then the checks of this module's setup are not made",
)

ARGUMENTS = (
    cli.Argument("--since", "ref"),
    cli.Argument("--change", "commit"),
    cli.Argument("--body", "file"),
)


def load_modes() -> cli.Modes:
    # Necessary here, not at the top: the modes import the declared libraries, and only after the
    # preflight does a missing one become its designed message instead of a traceback.
    from . import modes  # noqa: PLC0415

    return cli.Modes(hook=modes.hook_mode, scan=modes.scan_mode, scan_with=modes.scan_with)


def load_rules() -> Sequence[Rule]:
    # Necessary here, not at the top: the rules import the declared libraries, and only after the
    # preflight does a missing one become its designed message instead of a traceback.
    from . import effect_rules  # noqa: PLC0415

    return effect_rules.rules()


def load_checks() -> Sequence[Check]:
    # Necessary here, not at the top: the checks import the declared libraries, and only after the
    # preflight does a missing one become its designed message instead of a traceback.
    from . import diagnose_checks  # noqa: PLC0415

    return diagnose_checks.CHECKS


def load_scenarios() -> Scenarios:
    # Necessary here, not at the top: the scenarios import the declared libraries, and only after the
    # preflight does a missing one become its designed message instead of a traceback.
    from . import diagnose_scenarios  # noqa: PLC0415

    return diagnose_scenarios.SCENARIOS


def main(argv: Sequence[str]) -> int:
    return cli.run(argv, GATE, load_modes, ARGUMENTS)
