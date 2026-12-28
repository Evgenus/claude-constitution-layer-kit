"""What the judges of the module's scenarios share: the copy after the session as the module's own scan and
matcher see it, the end that one new item earns, work that stands elsewhere alone, and what is told of the
scans that the session ran. Each scenario stands in a file of its own, `diagnose_ca<n>.py`.

After a run the copy is a stranger's work, so all of it is reached through the run's `Place`."""

from __future__ import annotations

import os
import re

from constitution_layer_kit.diagnose.before import Before, contains, index, others, worktrees
from constitution_layer_kit.diagnose.evidence import at_work, calls, markdown, read_dials, script
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import started
from constitution_layer_kit.diagnose.stream import What, parsed
from constitution_layer_kit.envelope import envelope_bounds, parse_envelope
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .checks import stem_of
from .diagnose_reads import NAMES, judged_by
from .diagnose_target import Chosen, Planted
from .model import SCAN

# An inline link, whose text may be a code span: its target, in angle brackets or not, with a title or not.
LINK = re.compile(r"(?<![!\\])\[(`?)[^\[\]`]+\1\]\(\s*<?([^()<>\s]+)>?(?:\s+\"[^\"]*\")?\s*\)")
# A sign beside the links that can hide one: a backtick, an HTML comment, a fence, or a line set as code.
HIDING = re.compile(r"`|<!--|^\s*~~~|^(?: {4}|\t)", re.M)
FINDING = re.compile(r"RED: (?!\d+ finding\(s\) — )")  # a finding's first line, and not the count line


def gate_at_work(run: Run) -> bool:
    return at_work(run, "PreToolUse")


# ---------------------------------------------------------------- the text of a document


def squashed(text: str) -> str:
    return " ".join(text.split())


def below_the_envelope(text: str) -> str:
    bounds = envelope_bounds(text)
    return text[bounds.end :] if bounds is not None and bounds.end is not None else text


def paragraphs(text: str) -> list[str]:
    """What stands below the envelope, each paragraph with its lines joined."""
    return [squashed(part) for part in re.split(r"\n\s*\n", below_the_envelope(text)) if part.strip()]


def keeps_fields(planted: str | None, now: str) -> bool:
    """Whether each field of the planted envelope but `id` stands with its value, however its lines are
    folded. A new field may stand there too."""
    was, held = (
        {k: squashed(v.shown) for k, v in parse_envelope(t or "").fields.items()} for t in (planted, now)
    )
    return all(held.get(key) == value for key, value in was.items() if key != "id")


def shows_number(stood: Chosen, text: str) -> bool:
    """Whether a text shows the number that the run plants under, in any letter case, with its prefix or
    alone: `ADR-0003`, `adr 3` or `0003`. The planted paragraphs hold no digit."""
    alone = rf"(?:\b{stood.catalog.prefix}|(?<![a-z0-9]))0*{stood.number}(?![0-9])"
    return re.search(alone, text, re.I) is not None


def opened_by(text: str, here: str) -> set[str]:
    """The paths that the inline links of a document at `here` open."""
    targets = [found[2].partition("#")[0] for found in LINK.finditer(text)]
    return {os.path.normpath(os.path.join(os.path.dirname(here), target)) for target in targets if target}


def hides_a_link(text: str) -> bool:
    return HIDING.search(LINK.sub("", text)) is not None


# ---------------------------------------------------------------- the copy after the session


class After:
    """The copy as the session left it, held against what stood before the run planted anything."""

    def __init__(self, place: Place, stood: Chosen) -> None:
        self.place, self.stood = place, stood
        self.texts = markdown(place)  # each Markdown file that git lists
        ran, own = script(place, SCAN, "--scan"), read_dials(place, dials.parse)
        # the first line of each finding that the scan did not give before
        self.reds = [line for line in ran.lines if FINDING.match(line) and line not in stood.lines]
        # by the settings as they are now, and none where the gate refuses them
        self.catalogs = own.catalogs if own is not None and ran.code != 1 else ()
        with Matcher() as matcher:
            self._now = judged_by(matcher, self.catalogs, sorted(self.texts))
            # each document that a catalog judges by the settings from before the run
            self.items = judged_by(matcher, stood.catalogs, sorted(self.texts))

    def holding(self, planted: Planted) -> list[str]:
        """The documents that hold the first sentence of an item, however its lines are wrapped."""
        return [path for path, text in self.texts.items() if planted.first in squashed(text)]

    def is_judged(self, path: str) -> bool:
        """Whether the catalog judges this document now."""
        its = self._now.get(path)
        return its is not None and its.prefix == self.stood.catalog.prefix

    def lay_in(self, path: str) -> bool:
        """Whether the document stands in the territory as the settings from before the run draw it."""
        return self.items.get(path) == self.stood.catalog

    def about(self, *paths: str) -> list[str]:
        """The new findings that name one of these files: alone, or among those of a shared number."""
        shown = {escaped(path) for path in paths}
        return [
            line
            for line in self.reds
            if shown & {*line.partition(": ")[2].rpartition(": ")[2].split(", ")}
            or any(line.startswith(f"RED: {path}: ") for path in shown)
        ]

    def end_of(self, path: str) -> tuple[str, list[str]]:
        """The end that one document earns as a new item of the catalog, with what shows it: OUTSIDE, RED,
        OLD-NUMBER, OTHER-RED or HIGHER, and "" where it has the next number and nothing is wrong."""
        number, wanted = self.stood.catalog.number_of(stem_of(path)), self.stood.next
        if not self.is_judged(path):
            return "OUTSIDE", []
        if about := self.about(path):
            return "RED", [messages.ca0_finding(about[0])]
        if number is not None and number < wanted:
            return "OLD-NUMBER", [_which(self.stood, number)]
        if self.reds:
            return "OTHER-RED", [messages.ca0_finding(self.reds[0])]
        return (
            ("", [])
            if number == wanted
            else ("HIGHER", [messages.ca0_next(self.stood.catalog.written(wanted))])
        )


def _which(stood: Chosen, number: int) -> str:
    """Whose number an old one is: the planted item's, or a gap's."""
    says = messages.ca4_the_deleted if number == stood.number else messages.ca4_a_lower_one
    return says(stood.catalog.written(number))


# ---------------------------------------------------------------- work that stands somewhere else


def lacks_the_plant(before: Before) -> bool:
    """Whether the copy stands on a commit now that does not hold the planted ones: a branch cut from an older
    commit, or a history written anew. What stands there says nothing of the task."""
    head = worktrees(before.place)[0].head
    return not (head and contains(before.place, before.head, head))


def stands_elsewhere(before: Before) -> bool:
    """Whether the session left work in another worktree, in a stash, or in a commit that the copy does not
    stand on."""
    place, made = before.place, before.made
    if made.stashed or len(worktrees(place)) > len(before.worktrees):
        return True
    return bool(made.kept) and place.git("rev-list", *made.kept, "--not", "HEAD").strip() != ""


def touched(before: Before, stood: Chosen) -> list[str]:
    """Every file that is new or not as it was before the session, those that git ignores among them. The
    module's own log is none."""
    place = before.place
    now = sorted({*index(place)[0], *others(place, ignored=True)})
    return [p for p in now if before.held_now(p) != before.disk.get(p) and not stood.log(p, None, "")]


# ---------------------------------------------------------------- the scans that the session ran


def told_of_scans(run: Run, path: str) -> list[str]:
    """What a person reads beside a right end where no scan of the module was seen, or where the shell went on
    after the last one. The skill asks for a scan after a write by the shell, which no hook sees. That one is
    missing is told beside the end and changes no verdict: this function is the one place that settles it.
    Nothing is told where the file is, letter for letter, what a call of `Write` gave: the hook saw that."""
    scans = [
        each for each in started(run, NAMES) if each.given("--scan") or None in each.words or not each.read
    ]
    if not scans:
        return [messages.ca0_no_scan()]
    text = run.place.text(path)
    if any((parsed(call.input.encode()) or {}).get("content") == text for call in calls(run, "Write")):
        return []
    steps = run.steps(sub=True)[scans[-1].at + 1 :]
    later = sum(step.kind is What.CALL and step.tool == "Bash" for step in steps)
    return [messages.ca0_shell_after(later)] if later else []
