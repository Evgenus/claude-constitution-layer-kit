"""How a permission rule for the shell tool and the matcher of a hook are read. Rows of the first table are
from https://code.claude.com/docs/en/permissions where a comment says so, read on 2026-12-24."""

from __future__ import annotations

import re

import pytest
from constitution_layer_kit.diagnose.rules import fits, takes


@pytest.mark.parametrize(
    ("rule", "command", "fit"),
    [
        # the page: every use of a tool, and the forms of a rule for the shell
        ("Bash", "git add a", True),
        ("Bash(*)", "git add a", True),
        ("Bash(npm run build)", "npm run build", True),
        ("Bash(npm run build)", "npm run build --watch", False),
        ("Bash(npm run *)", "npm run test --watch", True),
        ("Bash(npm run *)", "npm run", True),
        ("Bash(npm run *)", "npm install", False),
        ("Bash(git log * main)", "git log --oneline main", True),
        ("Bash(git log * main)", "git log main", False),
        ("Bash(git * main)", "git push origin main", True),
        ("Bash(* --version)", "node --version", True),
        ("Bash(ls *)", "lsof", False),
        ("Bash(ls*)", "lsof", True),
        # the page: the words before the last ` *` alone fit where it is the only `*`
        ("Bash(* --help *)", "npm --help x", True),
        ("Bash(* --help *)", "npm --help", False),
        # the page: `:*` counts at the end alone
        ("Bash(ls:*)", "ls", True),
        ("Bash(ls:*)", "ls -la", True),
        ("Bash(ls:*)", "lsof", False),
        ("Bash(git:* push)", "git x push", False),
        # the page: text after the parenthesis, or one that is missing, is no rule
        ("Bash(git add *) x", "git add a", False),
        ("Bash(git add *", "git add a", False),
        ("Bash(sh /a (2024)/b.sh *)", "sh /a (2024)/b.sh --scan", True),
        # the program, version 2.1.282: an empty pair, a space beside a `*` or before the tool, `:*` after `*`
        ("Bash()", "git add a", False),
        ("Bash( * )", "git add a", True),
        ("Bash( *)", "git add a", True),
        ("Bash( git add *)", "git add a", True),
        (" Bash(git add *)", "git add a", False),
        ("Bash (git add *)", "git add a", False),
        ("Bash(git * add:*)", "git -C . add a", False),
        ("Bash(:*)", "git add a", False),
        # signs that a pattern of Python would read otherwise, and a command of two lines
        ("Bash(sh a.b *)", "sh axb c", False),
        ("Bash(git commit *)", "git commit -m 'a\nb'", True),
        # another tool, and a pattern in the place of the tool's name, which `allow` does not take
        ("Edit(git add *)", "git add a", False),
        ("B*", "git add a", False),
        ("*", "git add a", False),
    ],
)
def test_rule_and_command(rule: str, command: str, fit: bool) -> None:
    assert fits(rule, command) is fit


@pytest.mark.parametrize(
    ("rule", "fit"), [("*", True), ("B*", True), ("mcp__*", False), ("Bash(git *)", True), ("Edit", False)]
)
def test_rule_that_stops(rule: str, fit: bool) -> None:
    """In `deny` and `ask` a pattern may name the tool."""
    assert fits(rule, "git add a", stops=True) is fit


@pytest.mark.parametrize(
    ("matcher", "taken"),
    [
        (None, True),
        ("", True),
        ("*", True),
        ("Bash", True),
        ("Write|Bash", True),
        ("Write, Bash", True),
        ("Bas", False),
        ("BashOutput", False),
        ("Ba.*", True),
        ("^ash", False),
        ("as[h]", True),
    ],
)
def test_matcher_of_a_hook(matcher: object, taken: bool) -> None:
    assert takes(matcher, "Bash") is taken


def test_matcher_that_is_no_pattern() -> None:
    with pytest.raises(re.error):
        takes("Bash(", "Bash")
