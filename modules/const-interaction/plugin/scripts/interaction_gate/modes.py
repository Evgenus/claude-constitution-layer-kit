"""The two modes of the shell gate. The hook judges the command of a Bash event; the scan
explains what the dial does to a command given on the command line."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import TextIO

from constitution_layer_kit import cli, pipeline
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import EXIT_GREEN, PRE_WRITE, SHELL, Finding, Severity
from constitution_layer_kit.output import Output
from constitution_layer_kit.pipeline import Skip

from . import checks, clock, messages, tokens, walk
from . import dials as own_dials
from .model import COMMAND_FLAG, InteractionDials, Subcommand


def hook_mode(output: Output, stdin: TextIO) -> int:
    """The verdict on the event's command, or the answer of a late run. The clock is stopped before a line is
    written, so there is one answer."""
    try:
        clock.take_over()
        try:
            say = _verdict(output, stdin)
        except Exception:  # the guard says what failed, and no ring cuts it short
            clock.stop()
            raise
        clock.stop()
    except clock.Late:
        clock.stop()
        output.out(clock.answer())
        return EXIT_GREEN
    return say()


def _standing(dials: InteractionDials, severity: Severity) -> clock.Standing:
    if not dials.destructive:
        return clock.Standing.EMPTY
    return clock.Standing.WARNS if severity is Severity.WARN else clock.Standing.GATED


def _verdict(output: Output, stdin: TextIO) -> Callable[[], int]:
    """The verdict, not yet written. The clock is told what the dials say, once they are read."""
    target = pipeline.locate_event(output, stdin)
    if isinstance(target, Skip):
        return partial(pipeline.skip, output, target.reason)
    dials = own_dials.parse(target.dials.own)  # validated at each read, in every mode
    clock.know(_standing(dials, target.dials.severity))
    if target.event_name != PRE_WRITE or target.tool_name != SHELL or target.command is None:
        raise ConfigurationFailure(messages.c12_event(target.event_name, target.tool_name))
    if not dials.destructive:
        return partial(pipeline.green_event, output, messages.g1_nothing_gated())
    subcommands, findings = _read(dials, target.command)
    if not findings:
        return partial(
            pipeline.green_event, output, messages.g1_command_passed(len(dials.destructive), len(subcommands))
        )
    return partial(
        pipeline.report_hook,
        output,
        findings,
        (),
        "",
        target.dials.severity,
        event_name=PRE_WRITE,
        count=messages.f9_count_command(len(findings), len(subcommands)),
        ask=True,
    )


def scan_mode(output: Output, start: Path) -> int:
    return scan_with(output, start, {COMMAND_FLAG: None})


def scan_with(output: Output, start: Path, values: cli.Values) -> int:
    target = pipeline.locate_scan(output, start)
    if isinstance(target, Skip):
        return pipeline.skip(output, target.reason)
    dials = own_dials.parse(target.dials.own)
    command = values.get(COMMAND_FLAG)
    if command is None:
        return pipeline.skip(output, messages.g1_skip_no_command())
    subcommands, findings = _read(dials, command)
    tail = messages.f9_command_tail(len(dials.destructive), len(subcommands))
    return pipeline.report_scan(output, findings, (), tail)


def _read(dials: InteractionDials, command: str) -> tuple[list[Subcommand], list[Finding]]:
    """The subcommands of the command and the findings on them; one finding on the whole command, and no
    subcommand, where it cannot be read within the bounds and the list gates anything. Where the first
    reading finds nothing, the second is asked. Where that one cannot follow the text to its end and the text
    holds the words of an entry, one finding on the whole command."""
    try:
        subcommands = tokens.split(command, dials.reader)
        hits = checks.match(dials.destructive, subcommands)
        if not hits:
            again, followed = walk.read(command, dials.reader)
            hits = checks.match(dials.destructive, again)
            if hits:
                subcommands = again
            elif not followed and checks.holds(dials.destructive, command):
                return subcommands, [messages.d4_not_followed(command)]
    except tokens.Unread:
        return [], [messages.d2_unread(command)] if dials.destructive else []
    return subcommands, [messages.d1_destructive(hit.entry, hit.subcommand, hit.matched) for hit in hits]
