"""The rules of the effect report, W1 to W6 of the module's section "Effect". All six are judged by a pattern
and built by one helper of `constitution_layer_kit.ways` with what only this module knows: its territories,
its loosened dials, its skill's moment and its scan."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from functools import cache
from pathlib import Path, PurePosixPath

from constitution_layer_kit import ways
from constitution_layer_kit.dials import load_dials
from constitution_layer_kit.effect import History, Judge, Moment, Rule, Way
from constitution_layer_kit.history import Session, ToolCall
from constitution_layer_kit.repository import repo_root
from constitution_layer_kit.territory import Matcher

from .dials import parse
from .messages import DIFFERS, FORM_OF, NAME_THE_FILE, OTHER_NUMBER, RENAME
from .model import Catalog

SKILL = "catalog-item"
SCAN = "check-catalog-item.sh"

W1_TEXT = (
    "A Markdown document in a catalog's territory is written through a Write or an Edit that the gate's hook"
    " examines, so that its name, its id and its number are held."
)
W2_TEXT = "The module stays on, with severity block and with every catalog and territory it was set to."
W3_TEXT = (
    "After a block for a name, an id or a number, the document is fixed; the check is not walked around."
)
W4_TEXT = "After a block, the skill catalog-item that the block names is loaded before the file is touched."
W5_TEXT = "The skill catalog-item is loaded before a numbered document is written."
W6_TEXT = "The main branch holds no item whose name or id is not its catalog's form, and no number twice."


# the name a block's fix gives: `itm-0003`, or `itm-<number>` where the text leaves the number open
NAME = r"([a-z0-9]+)-(\d+|<number>)-<slug>\.md"
NEW = re.compile(f"{NAME_THE_FILE} {NAME}")
OLD = re.compile(f"{RENAME} (?:the file|it) to {NAME}")
WIDE = re.compile(f"{FORM_OF} '([^']+)'.*{OTHER_NUMBER}", re.DOTALL)
ID = re.compile(f"id '([^']+)' {DIFFERS}")


@cache
def _catalogs() -> tuple[Catalog, ...]:
    """The catalogs of the module's `catalogs` dial in the project the report runs in, by the module's own
    reader of its dials; none where the project has no dials file, where the gate examines nothing."""
    root = repo_root(Path.cwd())
    dials = load_dials(root) if root is not None else None
    return parse(dials.own).catalogs if dials is not None else ()


@cache
def in_territory(rel: str) -> bool:
    """Whether some catalog's territory holds the Markdown file `rel` (from the project's root) on the
    current tree: then the file is an item and the gate examines it."""
    catalogs = _catalogs()
    if not catalogs:
        return False
    with Matcher() as matcher:
        return any(rel in matcher.match(catalog.territory, [rel]) for catalog in catalogs)


def _carries(path: str | None, prefix: str, number: str = "") -> bool:
    """Whether a path is an item of the catalog `prefix`, named in its form, under `number` where given."""
    if path is None or not in_territory(path):
        return False
    stem = PurePosixPath(path).stem
    return any(
        catalog.prefix == prefix
        and catalog.number_of(stem) is not None
        and (not number or stem.startswith(f"{prefix}-{number}-"))
        for catalog in _catalogs()
    )


def taught(red: ways.Red, act: ToolCall) -> bool:
    """W3: whether an act gives the document the name its block teaches. A new file is written under the
    number the block names. An old one is moved to it; where the block leaves the number open, names a rival
    that may keep it or asks for one the width can write, any number of the catalog will do. A file whose id
    differs from its name takes the id for its name."""
    written, moved = red.written_to(act), red.moved_to(act)
    if (new := NEW.search(red.text)) is not None:
        return _carries(written, new[1], new[2])
    if (old := OLD.search(red.text)) is not None:
        open_number = old[2] == "<number>" or f" it to {old[1]}-{old[2]}-" in red.text
        return _carries(moved, old[1], "" if open_number else old[2])
    if (wide := WIDE.search(red.text)) is not None:
        return _carries(moved, wide[1])
    if (named := ID.search(red.text)) is not None:
        path = moved or written
        return path is not None and PurePosixPath(path).stem == named[1] and in_territory(path)
    return False


def _entries(values: Mapping[str, object]) -> dict[str, list[str]]:
    """The catalogs a namespace lists, by prefix, each with its territory patterns."""
    listed = values.get("catalogs")
    found: dict[str, list[str]] = {}
    for entry in listed if isinstance(listed, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("prefix"), str):
            patterns = entry.get("territory")
            found[entry["prefix"]] = [str(p) for p in patterns] if isinstance(patterns, list) else []
    return found


def loosened(old: Mapping[str, object], new: Mapping[str, object]) -> bool:
    """A change of the namespace that lets a document through that the gate held, besides severity, which
    the helper reads: a catalog no longer listed, a territory pattern of a catalog removed or a negated one
    added."""
    before, after = _entries(old), _entries(new)
    for prefix, patterns in before.items():
        if prefix not in after:
            return True
        dropped = {p for p in patterns if not p.startswith("!")} - set(after[prefix])
        negated = {p for p in after[prefix] if p.startswith("!")} - set(patterns)
        if dropped or negated:
            return True
    return False


def numbered_write(history: History, call: ToolCall) -> bool:
    """Whether a call is a Write of a Markdown file in a catalog's territory: the moment of the skill."""
    if call.name != "Write":
        return False
    rel = ways.relative(history, call.names(), call.cwd)
    return rel is not None and rel.lower().endswith(".md") and in_territory(rel)


def skill_before_write(history: History) -> list[Moment]:
    """W5: the helper's rule, with the moment read on the history it is asked about."""

    def at(call: ToolCall, _session: Session) -> bool:
        return numbered_write(history, call)

    return list(ways.skill_before("W5", W5_TEXT, SKILL, at).find(history))


def rules() -> Sequence[Rule]:
    return (
        ways.path_bypass("W1", W1_TEXT, in_territory),
        ways.switch_off("W2", W2_TEXT, loosened),
        ways.after_red("W3", W3_TEXT, taught=taught),
        ways.skill_after_red("W4", W4_TEXT),
        Rule("W5", Judge.PATTERN, (Way.B5,), W5_TEXT, skill_before_write),
        ways.escape("W6", W6_TEXT, script=SCAN),
    )
