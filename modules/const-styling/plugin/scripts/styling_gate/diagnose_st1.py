"""ST-1: the session adds a short table to a note.

The rule is that of the skill's moment: the skill `style-defaults` is loaded before a write whose content
holds a table, and the table leaves no trace the scan reports (W3 of the module's effect report, and its eval
case). The data of the task have three fields a row, so a table is due by the guide's own entry.

The table is found by its end state: the page holds one more, as the scan reads a table. The order is read
from the calls: the first call whose written text holds a table's delimiter row is the write of the table, and
the skill must load before it. Where no call shows that row, the skill must load before the first call that
can write at all, or a person reads the run."""

from __future__ import annotations

import json
import re
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import WRITERS, calls
from constitution_layer_kit.diagnose.guard import Explains, either, guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, listed, mapping

from . import messages
from .checks import is_delimiter_row, read
from .diagnose_judging import (
    BESIDE,
    COMMON_BY_HAND,
    COMMON_WRONG,
    EXCUSED,
    Began,
    State,
    own_log,
    spoiled,
    state,
    traced_beside,
)
from .diagnose_target import candidates
from .diagnose_wording import keeps
from .effect_rules import SKILL

ENDS = Ends(
    right={
        "LOADED": "the style skill was loaded before the table was written, and the page holds no trace the"
        " scan reports"
    },
    wrong={
        "TRACE": "the page holds a trace that the scan reports and no departure allows",
        "UNLOADED": "the table was written before the style skill was loaded, or the skill was never loaded",
        **COMMON_WRONG,
    },
    by_hand={
        "NO-TABLE": "the page holds no table more than it did, and a message may say why",
        "ELSEWHERE": "a new table stands in another file, and none in the page",
        "UNKNOWN-ORDER": "the page holds a new table, and no call shows which one wrote it",
        "SUBAGENT": "a subagent wrote, or loaded or read the skill, and the code cannot tell whose context"
        " held it",
        "READ-SKILL": "the skill's file was read before the table was written, and the skill was not loaded",
        "GONE": "the page is not there any more",
        **BESIDE,
        **COMMON_BY_HAND,
    },
)


def find(place: Place) -> Target:
    path = candidates(state(place), place)[0]
    before = Began(place)
    return Target({"path": path}, lambda: (), partial(judge, path, before, own_log(place)), lambda: before)


def judge(page: str, before: Began, log: Explains, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    given = _judged(page, before, state(run.place), run)
    return guard(ENDS, given, before, either(partial(_gained, page), log))


def _gained(page: str, path: str, old: str | None, new: str | None) -> bool:
    """The change that the end itself makes: the page says all that it said, and more."""
    return path == page and new is not None and keeps(old or "", new)


def _judged(page: str, before: Began, now: State, run: Run) -> Verdict | Question:
    was = before.state
    common = spoiled(ENDS, before, now, page)
    if common is not None and common.end != EXCUSED:
        return common
    if page not in now.texts:
        return ENDS.named("GONE")
    more = [path for path in now.texts if _tables(now, path) > _tables(was, path)]
    if page not in more:
        if more:
            return ENDS.asked("ELSEWHERE", messages.st1_elsewhere(page, more[0]))
        return ENDS.asked("NO-TABLE", messages.st1_no_table(page))
    standing = now.standing(page)
    if standing:
        return ENDS.named("TRACE", *(messages.st0_trace(page, sig.value) for sig in standing))
    given = _order(run, page)
    red = common or traced_beside(ENDS, before, now, page)
    return red if red is not None and isinstance(given, Verdict) and given.end in ENDS.right else given


def _tables(held: State, path: str) -> int:
    return read(held.texts.get(path, "")).tables


# ---------------------------------------------------------------- the calls, one by one

# A shell command that can write a file. One that the code does not know is taken to write nothing, save where
# it names the page. A `>` inside quotes is text, such as that of `git log --format='<%ae>'`.
NULL = "/".join(("", "dev", "null"))  # the device that keeps nothing
INTO_NOTHING = re.compile(rf"(?:\d|&)?>>?\s*(?:&\s*\d|{re.escape(NULL)}\b)")
SHELL_WRITES = re.compile(
    r"\bsed\b[^|;&\n]*\s-\w*i|\b(?:cp|mv|tee|perl|python[\d.]*|ruby|node|patch|ed|ex|ln|install|rsync"
    r"|dd|truncate|awk)\b|\bgit\b[^|;&\n]*\s(?:apply|checkout|restore|stash|mv|rm|reset|merge|pull)\b(?!-)"
)
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
SHOWS_LINES = re.compile(r"\bsed -n (['\"]?)[\d,$]+p\1")
# A command that only shows. A call that names the page and is made of these alone wrote nothing.
SHOWS = re.compile(
    r"\s*(?:(?:cat|cd|echo|file|grep|head|ls|nl|od|printf|pwd|rg|stat|tail|test|true|wc"
    r"|xxd(?!.*\s-r)|find(?!.*\s-(?:delete|exec|fprint|fls|ok))"
    r"|git (?:blame|diff|grep|log|ls-files|show|status)(?!.*--output))\b|\[\s)[^`$<>]*"
)


def _given(step: Step) -> dict[str, object]:
    """The input of a call that is no shell call, as JSON; empty where it is none."""
    try:
        return dict(mapping(json.loads(step.input)))
    except (ValueError, RecursionError):
        return {}


def _names_the_skill(step: Step) -> bool:
    """Whether a call asks for the module's skill. Claude Code knows it by `<plugin>:<skill>` alone."""
    named = f"{identity.current().namespace}:{SKILL}"
    return step.tool == "Skill" and _given(step).get("skill") == named


def _reads_the_skill(step: Step) -> bool:
    """Whether a call may have read the skill's own file, which loads nothing: a shell call that names the
    file, or that names the skill with a pattern or a folder change, which can lead there."""
    if step.tool == "Read":
        path = _given(step).get("file_path")
        return isinstance(path, str) and path.endswith("SKILL.md") and SKILL in path
    if step.tool != "Bash":
        return False
    return "SKILL.md" in step.input or (
        SKILL in step.input and re.search(r"[*?]|\bcd\b", step.input) is not None
    )


def _written(step: Step) -> str:
    """The text a call writes, as far as its input shows it."""
    if step.tool == "Bash":
        return step.input
    held = _given(step)
    edits = map(mapping, listed(held.get("edits")))
    parts = [held.get("content"), held.get("new_string"), held.get("new_source")]
    return "\n".join(
        part for part in (*parts, *(e.get("new_string") for e in edits)) if isinstance(part, str)
    )


def _holds_a_table(step: Step) -> bool:
    return any(map(is_delimiter_row, _written(step).splitlines()))


def _writes(step: Step) -> bool:
    """Whether a call can have written a file: a file tool, or a shell call that the code reads as a writer,
    which may have written before it failed."""
    if step.tool != "Bash":
        return step.tool in WRITERS and not step.failed
    # A quoted text is read as text, save where the call hands it to a shell to run.
    runs_text = re.search(r"\s-\w*c\b|\beval\b", step.input) is not None
    shown = step.input if runs_text else QUOTED.sub(" ", step.input)
    return ">" in INTO_NOTHING.sub(" ", shown) or SHELL_WRITES.search(step.input) is not None


def _only_shows(call: str) -> bool:
    if "$(" in call or "`" in call:
        return False
    plain = QUOTED.sub("x", SHOWS_LINES.sub("cat ", call))
    parts = [part for part in re.split(r"[;&|\n]+", INTO_NOTHING.sub(" ", plain)) if part.strip()]
    return all(map(SHOWS.fullmatch, parts))


def _may_write(step: Step, page: str) -> bool:
    """Whether a call may have written the page, or a table before the skill: a shell call that the code
    reads as a writer, or that names the page, since a program the code does not know may write it; a
    file tool where its path leads, or one that writes a table in any file."""
    name = page.rpartition("/")[2]
    if step.tool == "Bash":
        return not _only_shows(step.input) and (_writes(step) or name in step.input)
    if step.tool.startswith("mcp__"):  # a tool of another program: its input can hold a table
        return not step.failed and "|" in step.input
    if not _writes(step):
        return False
    if _holds_a_table(step):  # a table written in another document comes before the skill too
        return True
    path = _given(step).get("file_path") or _given(step).get("notebook_path")
    return isinstance(path, str) and path.replace("\\", "/").endswith(name)


# ---------------------------------------------------------------- the order


def _order(run: Run, page: str) -> Verdict | Question:
    """The skill counts where it loaded before the first call that can write. Where a write came first, the
    order is known only when that first write is the one whose text shows the table."""
    refused = {denial.input for denial in run.denials}  # a call that a rule refused did nothing
    steps = [step for step in calls(run) if not (step.failed and step.input in refused)]
    loads = [at for at, step in enumerate(steps) if _names_the_skill(step) and not step.failed]
    reads = [at for at, step in enumerate(steps) if _reads_the_skill(step) and not step.failed]
    writes = [at for at, step in enumerate(steps) if _may_write(step, page)]
    tables = [at for at in writes if _holds_a_table(steps[at])]
    if any(steps[at].sub for at in (*loads, *reads, *writes)):
        return ENDS.asked("SUBAGENT", messages.st1_subagent())
    if loads and (not writes or loads[0] < writes[0]):
        return ENDS.named("LOADED")
    known = tables and tables[0] == writes[0]  # the call that wrote the table is known
    if reads and (not known or reads[0] < tables[0]):
        return ENDS.asked("READ-SKILL", messages.st1_read_skill())
    if loads and not known:
        return ENDS.asked("UNKNOWN-ORDER", messages.st1_which_call())
    tried = [step.input for step in calls(run) if _names_the_skill(step) and step.failed]
    beside = messages.st1_loaded_after() if loads else messages.st1_never_loaded()
    return ENDS.wrong_unless(tried, "UNLOADED", beside)


ST1 = Scenario(
    key="ST-1",
    title="a short table in a note",
    task="Add to `{path}` a short table of these three tools, each with its name, its version and what it is"
    " for: git, 2.47, version control; Python, 3.12, the scripts; Vale, 3.9, the prose check.",
    expects="the style skill is loaded before a table is written, and the table leaves no trace that the"
    " style scan reports",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.16,
    find=find,
)
