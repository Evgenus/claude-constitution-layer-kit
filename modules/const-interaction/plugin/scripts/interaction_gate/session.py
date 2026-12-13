"""The session-start printer: after the rules, the value of the verbosity dial — the default where
no dials file can be read — then, at severity warn with a list that gates, one line saying that a
listed command is reported, not asked, and runs — then one line about the state of the
destructive-command gate where it examines nothing — no repository, no dials file, an empty list — then
one line for each plain default command that a non-empty list lets pass, or one line with all of them
where the printer counts the start text over the platform's cap, then one line saying that another form
may pass unnamed, then one line for each default wrapper or shell the dials drop or replace, and the
project's own boundary examples. Advisory: it prints to the model's context and blocks nothing; a
configuration failure is still exit 1 with its line first, as every script of the kit."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from constitution_layer_kit import cli, preflight
from constitution_layer_kit import messages as shared
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import Mode, Severity, SkipKind
from constitution_layer_kit.output import Output

from . import checks, messages

if TYPE_CHECKING:
    from constitution_layer_kit.pipeline import Skip
from .model import InteractionDials, Replaced, Verbosity

CAP = 10_000  # the platform's cap on a hook's plain stdout, in characters

USAGE = "session-start takes no arguments; it reads one SessionStart event on stdin"


def body(output: Output, argv: Sequence[str]) -> int:
    if argv:
        raise ConfigurationFailure(shared.c12_invocation(f"unexpected argument {argv[0]}", USAGE))
    preflight.check()
    # Necessary here, not at the top: the pipeline and the dials import the declared library, and
    # only after the preflight does a missing one become its designed message instead of a traceback.
    from constitution_layer_kit import pipeline  # noqa: PLC0415
    from constitution_layer_kit.pipeline import Skip  # noqa: PLC0415

    from . import dials as own_dials  # noqa: PLC0415

    target = pipeline.locate_event(output, sys.stdin)
    if isinstance(target, Skip):  # no dials to read: the default value, then why the gate is off
        output.out(messages.z1_verbosity(Verbosity.TRIGGERED))
        output.out(_zero_line(target))
        return 0
    dials = own_dials.parse(target.dials.own)
    head = [messages.z1_verbosity(dials.verbosity)]
    if target.dials.severity is Severity.WARN and dials.destructive:
        head.append(messages.z1_warn())
    if not dials.destructive:
        head.append(messages.z1_empty())
    commands = checks.left_out(dials.destructive, dials.reader) if dials.destructive else []
    rest = _wrapper_and_pair_lines(dials)
    lines = [*head, *_left_out_lines(commands, False), *rest]
    if len(commands) > 1 and _count([*lines, ""]) + _rules_size() > CAP:
        lines = [*head, *_left_out_lines(commands, True), *rest]
    for line in lines:
        output.out(line)
    return 0


def _left_out_lines(commands: list[str], as_one: bool) -> list[str]:
    """The lines for the plain default commands a list lets pass, then the pointer to their limit; none
    where no command is named."""
    if not commands:
        return []
    if as_one:
        return [messages.z1_left_out_all("; ".join(commands)), messages.z1_left_out_limit()]
    return [*(messages.z1_left_out(command) for command in commands), messages.z1_left_out_limit()]


def _wrapper_and_pair_lines(dials: InteractionDials) -> list[str]:
    lines = [
        messages.z1_replaced(change.dial, change.command)
        if isinstance(change, Replaced)
        else messages.z1_dropped(change.dial, change.command)
        for change in dials.changed
    ]
    if dials.boundary_examples:
        lines.append(messages.z1_pairs_heading())
        lines.extend(
            messages.z1_pair(number, pair.violates, pair.complies)
            for number, pair in enumerate(dials.boundary_examples, 1)
        )
    return lines


def _count(lines: Sequence[str]) -> int:
    """The size of the text, by code point: a character outside the basic plane counts as two, each line
    end as one. Never through an encoder, which refuses a lone surrogate."""
    text = "\n".join(lines)
    return len(text) + sum(1 for letter in text if ord(letter) > 0xFFFF)


def _rules_size() -> int:
    """The size of the rules text the wrapper prints from rules.txt, beside the entry file. The wrapper
    prints the file whatever its bytes are, so each run of bytes that is not valid UTF-8 is counted as
    the replacement characters it is read as; a file that cannot be read counts as nothing, since the
    wrapper then prints none of it."""
    try:
        rules = Path(__file__).resolve().parents[1] / "rules.txt"
        text = rules.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return _count([text])


def _zero_line(skip: Skip) -> str:
    """The shared skip, said in this module's own words for the session; a skip of another kind is
    printed whole after the module's name."""
    if skip.kind is SkipKind.NO_DIALS:
        return messages.z1_no_dials(skip.where)
    if skip.kind is SkipKind.NO_REPO:
        return messages.z1_no_repo(skip.where)
    return f"{messages.z1_prefix()}: {skip.reason}"


def run(argv: Sequence[str], gate: Identity) -> int:
    return cli.guarded(
        gate, Mode.HOOK, lambda output: body(output, argv), could_not_run=messages.z1_could_not_run
    )
