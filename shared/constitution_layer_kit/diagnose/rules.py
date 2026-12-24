"""How Claude Code reads a permission rule for its shell tool, and the matcher of a hook. Both are asked about
one call that is known, such as a command that a module teaches.

The forms are those of https://code.claude.com/docs/en/permissions and
https://code.claude.com/docs/en/hooks, read on 2026-12-24. The pages say nothing of an empty pair of
parentheses, of a space beside a `*` or before the tool, or of a `:*` after another `*`. There the rules were
given to Claude Code 2.1.282 on the same day, with a stand-in for the model, in `allow` and in `deny`. It
passes over `Bash()`, and takes `Bash( * )` for every command."""

from __future__ import annotations

import re

SHELL = "Bash"
_RULE = re.compile(r"([^()]+)(?:\((.*)\))?", re.DOTALL)  # it ends at its closing parenthesis, or is no rule
_NAMES = re.compile(r"[\w ,|-]+", re.ASCII)  # a matcher of these signs alone is a name or a list of names


def fits(rule: str, command: str, stops: bool = False) -> bool:
    """Whether a rule for the shell tool fits a command. The command is one simple call: no `&&`, no variable
    set before it and no wrapper such as `timeout`. A `*` is any text. A ` *` at the end also fits the command
    with nothing after it, where it is the only `*` of the rule. A `:*` at the end is the same for the words
    before it, taken as they stand, so another `*` there is no pattern. `stops`: the rule stands in `deny` or
    `ask`, where a pattern may stand in the place of the tool's name."""
    read = _RULE.fullmatch(rule)
    if read is None:
        return False
    tool, held = read.groups()
    if stops and held is None and "*" in tool:
        return _like(tool, SHELL)
    if tool != SHELL:
        return False
    if held is None:
        return True
    if held.endswith(":*"):
        first = held.removesuffix(":*")
        return bool(first) and (command == first or command.startswith(f"{first} "))
    if "*" not in held:
        return command == held
    words = held.strip()  # below, the words before a last ` *` fit as text, so no other `*` counts there
    return _like(words, command) or (words.endswith(" *") and command == words.removesuffix(" *"))


def _like(pattern: str, text: str) -> bool:
    return re.fullmatch(".*".join(map(re.escape, pattern.split("*"))), text, re.DOTALL) is not None


def takes(matcher: object, name: str) -> bool:
    """Whether a hook's matcher takes a name, such as that of a tool. None, an empty one and `*` take every
    name. One of plain names, such as `Write|Edit`, takes those names whole. Any other is a pattern that may
    stand anywhere in the name, so `Edit.*` takes `NotebookEdit` too. It raises `re.error` for one that Python
    cannot read as a pattern: the caller says what such a one means."""
    if not isinstance(matcher, str) or matcher.strip() in ("", "*"):
        return True
    if _NAMES.fullmatch(matcher):
        return name in [each.strip() for each in re.split(r"[|,]", matcher)]
    return re.search(matcher, name) is not None
