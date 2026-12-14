"""Documents named outside Markdown: in a script, a configuration file, a comment. No link
checker follows such a name, so where a project declares how its ids look there, every match
must be the id of a covered document. Scan only: these files pass no Markdown hook."""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

from constitution_layer_kit import messages as shared
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Finding
from constitution_layer_kit.repository import first_line, git, is_markdown, listed_file
from constitution_layer_kit.territory import Matcher

from . import messages
from .model import Ids, Mention

_SNIFF = 8000  # bytes read to tell a binary file, as git does: one holding a NUL is none of ours


def other_files(root: Path) -> list[str]:
    """The files git lists that are no Markdown, no link and not binary, repository-relative."""
    result = git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root)
    if result.returncode != 0:
        raise ConfigurationFailure(shared.c12_ls_files(str(root), first_line(result.stderr)))
    paths = sorted({p for p in os.fsdecode(result.stdout).split("\0") if p and not is_markdown(p)})
    return [
        p
        for p in paths
        # a link first, never followed: os.path.islink answers on every interpreter, and is not read
        if not os.path.islink(root / p) and listed_file(root, p) and not _binary(root / p)
    ]


def dead_files(files: Sequence[str], mentions: Sequence[Mention], matcher: Matcher) -> list[Finding]:
    """A finding for each entry whose patterns match none of `files`, the files `other_files` gives, each
    entry judged alone; one with no patterns reads them all and is never dead."""
    return [
        messages.r11_mention_files(position, mention.files)
        for position, mention in enumerate(mentions, start=1)
        if mention.files and not matcher.match(mention.files, files)
    ]


def examine(
    root: Path, files: Sequence[str], mentions: Sequence[Mention], ids: Ids, matcher: Matcher
) -> tuple[list[Finding], int]:
    """The findings, and how many files were read for them."""
    found: list[Finding] = []
    read_at_all: set[str] = set()
    for mention in mentions:
        read = sorted(matcher.match(mention.files, files)) if mention.files else list(files)
        read_at_all.update(read)
        for rel in read:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
            # a line ends at "\n" alone, as `line_of` counts: a form feed or U+2028 stays inside its line
            for number, line in enumerate(text.split("\n"), start=1):
                found += [
                    messages.r8_unknown_mention(rel, number, m[0])
                    for m in mention.pattern.finditer(line)
                    if m[0] and not ids.owners_of(m[0])
                ]
    return found, len(read_at_all)


def _binary(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return b"\0" in handle.read(_SNIFF)
    except OSError:
        return True
