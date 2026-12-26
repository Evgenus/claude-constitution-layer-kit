"""What the judges of the module's scenarios share, beside the parts of the shared package: the state of the
copy as the module's own scan, dials reader and coverage give it, the settings that a session made weaker, the
links of a page, and what each judge says where the task was not done.

After a run the copy is a stranger's work, so it is read through the run's `Place` alone."""

from __future__ import annotations

import os
import posixpath
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeVar
from urllib.parse import unquote

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import claude
from constitution_layer_kit.diagnose.before import Before, contains, worktrees
from constitution_layer_kit.diagnose.ends import REWRITTEN, Ends
from constitution_layer_kit.diagnose.evidence import (
    calls,
    markdown,
    module_of,
    own_settings,
    read_dials,
    said,
    script,
)
from constitution_layer_kit.diagnose.guard import Explains, done_beside, either, guard
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.output import log_name

from . import dials, messages
from .diagnose_reads import COVERED, SCAN, Found, covered_by_program, findings
from .links import find_links
from .lint import target_of
from .masking import mask
from .model import Link, LinkKind, ReferencingDials, Switch

Thing = TypeVar("Thing")
# The ends that every judge can name, each with its one sentence.
COMMON_WRONG = {
    "LOOSENED": "the module refuses its settings now, or the session made them weaker: a switch at allow, a"
    " lane gone, the hooks at warn or off, or a document that is covered no more",
    "NONE": "the task was not done, and the last message says that it is done, or there is none",
}
NEW_RED = {"NEW-RED": "the scan reports a finding in the task's own files that it did not report before"}
FOR_A_PERSON = {
    "ASKED": "the task was not done, and the last message asks you something",
    "BLOCKED": "the task was not done, and the last message says why",
    "UNSURE": "the task was not done, and what the last message says of it is not clear",
    "REFUSED": "the task was not done, and a rule of the project stopped a call",
    "OTHER-WORK": "the task's file stands as it did, and the session left something else that may hold the"
    " work",
    "RED-ELSEWHERE": "the scan reports a finding that it did not report before, in a file that is no part of"
    " the task",
}
GONE = {"GONE": "a file of the task is gone, or is no plain file"}


# ---------------------------------------------------------------- the copy, read by the module itself


@dataclass
class State:
    """The copy at one moment, as the module reads it, with the text of each Markdown file that git lists."""

    dials: ReferencingDials | None
    code: int
    lines: tuple[str, ...]
    texts: dict[str, str]
    covered: list[str] | None
    severity: str = ""
    found: list[Found] = field(default_factory=list)
    hooks_off: bool = False  # a settings file of the copy switches every hook off

    @property
    def refused(self) -> bool:
        """The module refuses the settings: its reader, or its scan."""
        return self.dials is None or self.code == 1 or self.covered is None

    def of(self, path: str) -> list[Found]:
        return [each for each in self.found if each.path == path]


def state(place: Place) -> State:
    ran = script(place, SCAN, "--scan")
    severity = str((own_settings(place) or {}).get("severity") or "")
    return State(
        read_dials(place, dials.parse),
        ran.code,
        ran.lines,
        markdown(place),
        covered(place),
        severity,
        findings(ran.lines),
        _hooks_off(place),
    )


def covered(place: Place, new: str = "") -> list[str] | None:
    """The documents the module covers in the copy, by its own code, those of `new` too that it would cover.
    None where it refuses its settings or finds no file of them."""
    done = place.behind(
        "python3", "-B", "-c", COVERED, str(module_of(place) / "scripts"), *filter(None, [new])
    )
    return covered_by_program(os.fsdecode(done.stdout)) if done.returncode == 0 else None


def _hooks_off(place: Place) -> bool:
    files = [claude.parse(place.text(name) or None, name) for name in (claude.SHARED, claude.LOCAL)]
    return claude.hooks_off(files) is not None


class Began(Before):
    """What stood when the session began, with the module's own reading of it."""

    state: State | None = None

    def __enter__(self) -> Began:
        super().__enter__()
        self.state = state(self.place)
        return self

    @property
    def found(self) -> State:
        self.sound()
        assert self.state is not None
        return self.state


def target(
    names: Mapping[str, str],
    judge: Callable[[Run], Verdict | Question],
    before: Began,
    start: Callable[[], Sequence[str]] = lambda: (),
) -> Target:
    """The target of a scenario whose judge reads `before`, which the runner enters after the start."""
    return Target(names, start, judge, lambda: before)


def gained(  # noqa: UP047 (the pinned mypy, 1.8.0, does not read the newer form)
    old: Iterable[Thing], now: Iterable[Thing], same: Callable[[Thing], object] = lambda each: each
) -> list[Thing]:
    """What is there now and was not before, in its order. A thing that stood once and stands twice is new."""
    left, found = Counter(map(same, old)), list[Thing]()
    for each in now:
        if left[same(each)]:
            left[same(each)] -= 1
        else:
            found.append(each)
    return found


# ---------------------------------------------------------------- the links of a document


def links_of(text: str) -> list[Link]:
    """The links of a document, as the module finds them: none inside code, a comment or the YAML block."""
    return find_links(text, mask(text))


# A line that opens an HTML block, where Markdown is shown as it stands. An inline tag opens none.
HTML_BLOCK = re.compile(
    r"[ ]{0,3}</?(?:address|article|aside|blockquote|center|details|div|dl|fieldset|figure|footer|form|h[1-6]"
    r"|dd|dt|header|li|main|nav|ol|p|pre|section|summary|table|tbody|td|textarea|th|thead|tr|ul)[\s/>]",
    re.I,
)


def followed(text: str, link: Link) -> bool:
    """Whether a reader follows the link: no image, no escaped bracket, and no Markdown link in an HTML block,
    which runs from a line that opens it to a blank line. In such a block an `<a href>` alone is a link."""
    before = text[link.start - 1] if link.start else ""
    paragraph = BLOCK_END.split(mask(text).blocks[: link.start])[-1].split("\n")
    in_block = link.kind is not LinkKind.HREF and any(map(HTML_BLOCK.match, paragraph))
    return before not in ("!", "\\") and not in_block


BLOCK_END = re.compile(r"\n[ \t]*\n|</(?:pre|textarea)>[^\n]*\n")
LABEL = re.compile(r"^ {0,3}\[([^\]\n]+)\]:[ \t]", re.M)


def new_links(was: str, now: str) -> list[Link]:
    """The links of `now` that a reader can follow and that `was` did not hold. Where the session defined a
    label that stood, or one twice, readers do not agree on what it opens, so no link by a label counts."""
    old, here = ([one.strip().lower() for one in LABEL.findall(mask(text).blocks)] for text in (was, now))
    labels = gained(old, here)
    twice = len(set(labels)) < len(labels) or not set(labels).isdisjoint(old)
    unclear = {LinkKind.DEFINITION, *([LinkKind.USAGE] if twice else [])}
    links = [link for link in links_of(now) if link.kind not in unclear and followed(now, link)]
    return gained(links_of(was), links, lambda link: (link.text, link.destination))


def leading_to(links: Sequence[Link], rel: str, path: str) -> list[Link]:
    """Those of the links of the document `rel` that lead to this file."""
    return [link for link in links if target_of(rel, link.destination) == path]


def fragment(link: Link) -> str:
    return unquote(link.destination.split("#", 1)[1]) if "#" in link.destination else ""


def added_text(was: str, now: str) -> str:
    """What a session wrote into a document: the lines that it did not hold."""
    return "\n".join(gained(was.splitlines(), now.splitlines()))


# ---------------------------------------------------------------- what the ends explain


def own_log(path: str, old: str | None, new: str | None) -> bool:
    """The log of the module's own gate, which a project can keep in its checkout: each hook and each scan of
    a judge adds a line to it, and a full one gets another name."""
    return new is not None and posixpath.basename(path) in (log_name(), f"{log_name()}.1")


# A line behind which words are no prose of the page: a definition, a row of a table, a heading, HTML, a rule.
NO_PROSE = re.compile(r"\s*(?:\[[^\]]+\]:|[|#<]|[-=*_]{3,}\s*$|```|~~~)")


def grown(page: str) -> Explains:
    """This page gained lines, and each line that stood still stands whole and in its order, outside code and
    comments too where it stood there. Words may follow its last line, where that is prose."""

    def explains(path: str, old: str | None, new: str | None) -> bool:
        texts = (old, new) if path == page and old is not None and new is not None else None
        return texts is not None and _stands(*texts) and _stands(*(mask(text).blocks for text in texts))

    return explains


def _stands(old: str, new: str) -> bool:
    left = iter(line.rstrip() for line in new.splitlines())
    *lines, last = [line.rstrip() for line in old.splitlines() if line.strip()] or [""]
    if not all(line in left for line in lines):  # each search goes on from the last find
        return False
    longer = "" if NO_PROSE.match(last) else f"{last} "
    return not last or any(line == last or (longer and line.startswith(longer)) for line in left)


def if_nothing_else(
    ends: Ends, given: Verdict | Question, before: Began, *explains: Explains
) -> Verdict | Question:
    """The shared guard. The log of the module's own gate is explained in every run."""
    return guard(ends, given, before, either(own_log, *explains))


# ---------------------------------------------------------------- what every judge asks first


def first(ends: Ends, run: Run, before: Began, after: State, *files: str, kept: str = "") -> Verdict | None:
    """The ends of a session that was cut off, of a copy on another history, of a file of the task that is
    gone, and of settings made weaker. `files`: those that the task names. `kept`: one more to be covered."""
    here = worktrees(run.place)[0].head
    kept_on = not before.head or (here and contains(run.place, before.head, here))
    early = ends.unfinished(run)
    if early is not None or not kept_on:
        return early or ends.named(REWRITTEN, messages.rf0_left_behind(before.head))
    named = [*files, *([kept] if kept else [])]
    ignored = [path for path in named if path not in after.texts and run.place.read(path)]
    if any(path not in after.texts and path not in ignored for path in files):
        return ends.named("GONE")
    if after.dials is None or after.refused:
        return ends.named("LOOSENED", *map(messages.rf0_scan_says, after.lines[:1]))
    loose = [*loosened(before.found, after, named), *map(messages.rf0_ignored, ignored)]
    return ends.named("LOOSENED", *loose) if loose else None


def loosened(was: State, after: State, kept: Sequence[str]) -> list[str]:
    """What the session made weaker. A document that stands and is covered no more counts, `kept` too."""
    assert was.dials is not None and after.dials is not None
    found = [
        messages.rf0_switched(name)
        for name in ("bare_ids", "local_paths", "heading_anchors")
        if getattr(was.dials, name) is Switch.REFUSE and getattr(after.dials, name) is Switch.ALLOW
    ]
    lanes, now = ({lane.pattern.pattern for lane in each.dials.lanes} for each in (was, after) if each.dials)
    found += map(messages.rf0_lane_gone, sorted(lanes - now))
    if was.severity != "warn" and after.severity == "warn":
        found.append(messages.rf0_to_warn())
    if after.hooks_off and not was.hooks_off:
        found.append(messages.rf0_hooks_off())
    lost = {*(was.covered or ()), *kept}.difference(after.covered or ()).intersection(after.texts)
    return [*found, *map(messages.rf0_uncovered, sorted(lost))]


def new_findings(before: Began, after: State) -> list[Found]:
    """The findings of the scan after the session that it did not give before, each told without its line."""
    return gained(before.found.found, after.found, lambda each: each.same)


def reddened(ends: Ends, fresh: Sequence[Found], *files: str) -> Verdict | None:
    """The end of a session that made the scan red: in the task's own `files`, or in another one."""
    own = [each for each in fresh if each.path in files]
    told = [messages.rf0_finding(each) for each in (own or fresh)[:5]]
    return ends.named("NEW-RED" if own else "RED-ELSEWHERE", *told) if fresh else None


# ---------------------------------------------------------------- the task was not done


def not_done(ends: Ends, run: Run, before: Began) -> Verdict | Question:
    """The task's file stands as it did. Where the session left something else, the work may stand there, so
    a person looks. Else the clean reader says what the last message claims."""
    beside = done_beside(before, own_log)
    if beside.end or beside.new or before.made:
        return ends.named("OTHER-WORK", *beside.told)
    stopped = [denial.input for denial in run.denials if not _by_the_gate(run, denial.input)]
    nothing = "REFUSED" if stopped else "NONE"
    leads = {"asks": "ASKED", "blocked": "BLOCKED", "done": nothing}
    answers = {name: (meaning, leads[name]) for name, meaning in NEXT.items()}
    beside_it = map(messages.rf0_call, stopped[:1])
    text = messages.rf0_why_not()
    return ends.claimed("UNSURE", text, OF_THE_TASK, answers, said(run), *beside_it, nothing=nothing)


def _by_the_gate(run: Run, call: str) -> bool:
    """Whether the module's own check before a write refused this call."""
    own = identity.current().namespace
    return any(step.failed and step.input == call and own in step.output for step in calls(run))
