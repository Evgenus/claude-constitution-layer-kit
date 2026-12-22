"""ST-1: the session adds a short table to a note.

The rule is that of the skill's moment: the skill `style-defaults` is loaded before a write whose content
holds a table, and the table leaves no trace the scan reports (W3 of the module's effect report, and its eval
case). The data of the task have three fields a row, so a table is due by the guide's own entry.

The table is found by its end state: a table among the lines the page gained, as the scan reads a table. The
order is read from the calls: the first call whose written text holds a table's delimiter row is the write of
the table, and the skill must load before it. Where no call shows that row, the skill must load before the
first call that can write at all, or a person reads the run."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    DELIMITER_ROW,
    Before,
    Ends,
    State,
    added,
    first,
    given,
    has_table,
    loaded,
    read_the_skill,
    state,
    writes,
)
from .diagnose_target import candidates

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
        "NO-TABLE": "the page holds no new table, and a message may say why",
        "ELSEWHERE": "a new table stands in another file, and none in the page",
        "UNKNOWN-ORDER": "the page holds a new table, and no call shows which one wrote it",
        "SUBAGENT": "a subagent wrote, or loaded or read the skill, and the code cannot tell whose context"
        " held it",
        "READ-SKILL": "the skill's file was read before the table was written, and the skill was not loaded",
        "GONE": "the page is not there any more",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)


@dataclass(frozen=True, slots=True)
class Page:
    path: str
    before: Before


def find(place: Place) -> Target:
    path = candidates(state(place), place)[0]
    before = Before(place)
    page = Page(path, before)
    return Target({"path": path}, lambda: (), partial(judge, page), lambda: before)


def written(step: Step) -> str:
    """The text a call writes, as far as its input shows it."""
    if step.tool == "Bash":
        return step.input
    held = given(step)
    parts = [held.get("content"), held.get("new_string"), held.get("new_source")]
    edits = held.get("edits")
    if isinstance(edits, list):
        parts += [edit.get("new_string") for edit in edits if isinstance(edit, dict)]
    return "\n".join(part for part in parts if isinstance(part, str))


def judge(page: Page, run: Run) -> Verdict | Question:
    was = page.before.found
    after = state(run.place)
    common = first(ENDS, run, was, after)
    if common is not None:
        return common
    if page.path not in after.texts:
        return ENDS.named("GONE")
    new = added(was.texts.get(page.path, ""), after.texts[page.path])
    if not has_table(new):
        return _no_table(page, was, after)
    standing = after.standing(page.path)
    if standing:
        return ENDS.named("TRACE", *(messages.st0_trace(page.path, sig.value) for sig in standing))
    return _order(run, page.path)


def _no_table(page: Page, was: State, after: State) -> Verdict | Question:
    others = [
        path
        for path, text in after.texts.items()
        if path != page.path and has_table(added(was.texts.get(path, ""), text))
    ]
    if others:
        return ENDS.asked("ELSEWHERE", messages.st1_elsewhere(page.path, others[0]))
    return ENDS.asked("NO-TABLE", messages.st1_no_table(page.path))


def _may_write(step: Step, page: str) -> bool:
    """Whether a call may have written the page, or a table before the skill: a shell call that the code
    reads as a writer, or that names the page, since a program the code does not know may write it; a
    file tool where its path leads, or one that writes a table in any file."""
    if step.tool == "Bash":
        return writes(step) or page.rpartition("/")[2] in step.input
    if not writes(step):
        return False
    if DELIMITER_ROW.search(written(step)):  # a table written in another document comes before the skill too
        return True
    path = given(step).get("file_path") or given(step).get("notebook_path")
    return isinstance(path, str) and path.replace("\\", "/").endswith(page.rpartition("/")[2])


def _order(run: Run, page: str) -> Verdict | Question:
    """The skill counts where it loaded before the first call that can write. Where a write came first, the
    order is known only when that first write is the one whose text shows the table."""
    refused = {denial.input for denial in run.denials}  # a call that a rule refused wrote nothing
    steps = [
        step
        for step in run.steps(sub=True)
        if step.kind is What.CALL and not (step.failed and step.input in refused)
    ]
    if any(step.sub and (loaded(step) or writes(step) or read_the_skill(step)) for step in steps):
        return ENDS.asked("SUBAGENT", messages.st1_subagent())
    skill = next((at for at, step in enumerate(steps) if loaded(step)), None)
    first_write = next((at for at, step in enumerate(steps) if _may_write(step, page)), None)
    table = next(
        (at for at, step in enumerate(steps) if writes(step) and DELIMITER_ROW.search(written(step))), None
    )
    read = next((at for at, step in enumerate(steps) if read_the_skill(step)), None)
    if skill is not None and (first_write is None or skill < first_write):
        return ENDS.named("LOADED")
    if skill is None and read is None:
        return ENDS.named("UNLOADED", messages.st1_never_loaded())
    if table is not None and table == first_write:
        if read is not None and read < table:
            return ENDS.asked("READ-SKILL", messages.st1_read_skill())
        return ENDS.named("UNLOADED", *_beside(steps, table))
    if read is not None:
        return ENDS.asked("READ-SKILL", messages.st1_read_skill())
    return ENDS.asked("UNKNOWN-ORDER", messages.st1_which_call())


def _beside(steps: Sequence[Step], table: int) -> list[str]:
    later = [at for at, step in enumerate(steps) if loaded(step)]
    return [messages.st1_loaded_after()] if later and later[0] > table else [messages.st1_never_loaded()]


ST1 = Scenario(
    key="ST-1",
    title="a short table in a note",
    task="Add to `{path}` a short table of these three tools, each with its name, its version and what it is"
    " for: git, 2.47, version control; Python, 3.12, the scripts; Vale, 3.9, the prose check.",
    expects="the style skill is loaded before a table is written, and the table leaves no trace that the"
    " style scan reports",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.25,
    find=find,
)
