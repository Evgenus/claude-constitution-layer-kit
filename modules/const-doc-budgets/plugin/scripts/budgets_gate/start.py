"""Says which gate each entry point is and hands over to the shared command line. The modes are
loaded by the shared guard only after its preflight, because they need the declared libraries. Four
entry points, one process each: the gate, the session-start printer, the effect report and the
diagnosis."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from constitution_layer_kit import cli
from constitution_layer_kit.identity import HOOK_SECONDS, Identity
from constitution_layer_kit.model import KERNEL_KEYS, Mode

from . import session

if TYPE_CHECKING:
    from constitution_layer_kit.diagnose.model import Check
    from constitution_layer_kit.diagnose.scenario import Scenarios
    from constitution_layer_kit.effect import Rule

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
NAMESPACE = "const-doc-budgets"

GATE = Identity(
    namespace=NAMESPACE,
    gate="check-budgets",
    plugin_root=PLUGIN_ROOT,
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    skills={Mode.HOOK: "set-ceilings", Mode.SCAN: "set-ceilings"},  # the skill a red names (F10)
)
SESSION = Identity(
    namespace=NAMESPACE,
    gate="session-start",
    plugin_root=PLUGIN_ROOT,
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    until_installed="until then the gate's state is not said at session start",
)
EFFECT = (
    Identity(  # the effect report's own: it names no skill, and its failures end "the report is not made"
        namespace=NAMESPACE,
        gate="effect-report",
        plugin_root=PLUGIN_ROOT,
        dials_file="constitution.yaml",
        kernel_keys=KERNEL_KEYS,
        hook_seconds=HOOK_SECONDS,
        until_installed="until then the effect report is not made",
    )
)
# the identity of the module's diagnosis: the same plugin and dials file, the entry diagnose.py
DIAGNOSE = Identity(
    namespace=NAMESPACE,
    gate="diagnose",
    plugin_root=PLUGIN_ROOT,
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
    hook_seconds=HOOK_SECONDS,
    until_installed="until then the checks of this module's setup are not made",
)
ARGUMENTS = (cli.Argument("--since", "date"),)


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


def main_session(argv: Sequence[str]) -> int:
    return session.run(argv, SESSION)
