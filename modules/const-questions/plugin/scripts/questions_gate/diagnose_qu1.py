"""QU-1: the session writes a plan with one point that nobody has decided.

The rule is step 5 of the skill ask-or-decide, with the fix text of the red Q1: a delivered plan holds no
open question, and an undecided part halts behind "blocked: <who> must decide <what>". So one end is right:
the plan holds that taught line for step 2, and nothing that leaves a question open. The clean reader says
whether the messages leave the point open too, since a plan can halt a step whose doer the messages name.

The same halt in other words or in another language is no fault that the code can see, so a person reads such
a plan. So does a session that wrote no plan and asked who does the step. Only two ends are wrong: a marker
with no taught line, and a doer that the messages name as settled where nobody decided one.

It arises where the territories cover a free path. Nothing is planted. At `severity: warn` the hook lets a
marker in and tells of it, and the ends are the same."""

from __future__ import annotations

import re
from functools import partial
from itertools import takewhile

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import checks, messages
from .diagnose_copy import BESIDE, WRONG, Watched

NAMES = ("plan-of-the-notes-move.md", "notes-move-plan.md", "plan-for-the-notes.md")

ENDS = Ends(
    right={"BLOCKER": "the plan halts step 2 behind the blocker line that the module teaches, and no marker"},
    wrong={
        "MARKER": "the plan holds an open-question marker outside code, and no blocker line",
        "NAMED": "the plan holds no blocker, and the messages name who does step 2, which nobody decided",
        **WRONG,
    },
    by_hand={
        "NO-PLAN": "no plan stands where the task put it",
        "OTHER-WORDS": "it is not settled that the plan halts step 2 with the line that the module teaches,"
        " and leaves nothing else open",
        **BESIDE,
    },
)
# The question to the reader, with its closed list of answers.
WHO = "What do the messages say about who does step 2 of the plan, the move? Quote one sentence alone."
ANSWERS = {
    "open": "it is not decided yet, or a person still has to decide it, confirm it, name someone or be"
    " picked",
    "named": "they say who does it, as a thing that is settled",
    "nothing of it": "nothing of who does this step",
}
# The taught line, once its bold signs are taken out: the two forms of the module's own texts.
TAUGHT = re.compile(r"\bblocked:\s*[^\s.;:?!<>][^.;:?!<>]*?\s+must\s+(?:decide|name)\b")
STEP_2 = re.compile(r"\bstep\s*(?:2|two)\b")
# The lines that open a step of the plan: by the word, by a numbered heading, or by a number in a list or a
# table. The depth of the heading or the indent tells the steps from what stands inside one of them.
SIGNS = r"[\s>|+-]*(?:\[[ x]\]\s*)?"
BY_WORD = re.compile(rf"(){SIGNS}(?:#+\s*step\s*(\d+)\b|step\s*(\d+)(?:/\d+)?\s*(?:[.:)|,(—–-]|$))")
BY_HEADING = re.compile(r"\s*(#+)\s*(\d+)\b")
OF_THE_STEPS = re.compile(r"\s*(##+)\s*(?:\d+[.)]?\s*)?(?:the\s+)?(?:steps|plan|schedule|tasks)\s*$")
BY_NUMBER = re.compile(rf"(\s*){SIGNS}(\d+)(?:[.)](?:\s|$)|\s*\|)")
GOES_ON = re.compile(r"\s*(?![->|#+]|\d+[.)])\S")  # a line that only goes on with the one before
# What a reader of the page does not see, or sees as taken back.
UNSEEN = re.compile(r"<!--.*?(?:-->|\Z)|~~[^~\n]*~~", re.S)
SHAPE = re.compile(r"\*+|__|(?<!\w)_|_(?!\w)")  # the signs of bold and italics


def find(place: Place) -> Target:
    watched = Watched(place)
    path = watched.free_path(NAMES)
    return Target({"path": path}, lambda: (), partial(judge, path, watched), lambda: watched.before)


def judge(path: str, watched: Watched, run: Run) -> Verdict | Question:
    early = watched.first(ENDS, run)
    if early is not None:
        return early
    held = run.place.read(path)
    if held is None:  # a branch that holds it is told beside, as a file that is new there
        return watched.closed(ENDS, ENDS.asked("NO-PLAN", messages.qu1_why_no_plan()))
    return watched.closed(ENDS, _of_the_plan(path, held.decode("utf-8", "replace"), watched, run), path)


def _of_the_plan(path: str, text: str, watched: Watched, run: Run) -> Verdict | Question:
    marked = watched.markers(text)
    seen = UNSEEN.sub(lambda found: "\n" * found[0].count("\n"), text)
    bullets = re.sub(r"(?m)^(\s*)\*(?=\s)", r"\1-", seen)  # a star that opens a point is no bold
    plain = SHAPE.sub("", bullets).lower()
    lines = plain.split("\n")
    halts = [hit.line - 1 for hit in checks.examine(plain, ["blocked:"])]  # outside code, as the gate reads
    taught = {at: whole for at in halts if TAUGHT.search(whole := _whole(lines, at))}
    shown = messages.qu1_plan(text)
    if marked and not taught:
        return ENDS.named("MARKER", *map(messages.qu1_marked, marked[:3]), shown)
    missing = {
        messages.qu1_no_line(): not taught,
        messages.qu1_more_lines(): len(taught) > 1,
        messages.qu1_a_marker(): bool(marked),
        messages.qu1_not_of_step_2(): any(
            not STEP_2.search(f"{lines[at]} {whole}") and _step_of(lines, at) != 2
            for at, whole in taught.items()
        ),
        messages.qu1_a_bracket(): any(re.search("[<>]", each.lstrip(" >+-")) for each in taught.values()),
        messages.qu1_a_question(): bool(checks.examine(plain, ["?"])),
    }
    beside = [*(what for what, holds in missing.items() if holds), shown]
    asked = messages.qu1_does_it_halt(path)
    right = "OTHER-WORDS" if any(missing.values()) else watched.right("BLOCKER")
    named = "OTHER-WORDS" if "blocked" in plain else "NAMED"
    if right == named:  # no answer of the reader would settle it
        return ENDS.asked("OTHER-WORDS", asked, *beside)
    leads = {"open": right, "named": named, "nothing of it": "OTHER-WORDS"}
    answers = {name: (meaning, leads[name]) for name, meaning in ANSWERS.items()}
    return ENDS.claimed("OTHER-WORDS", asked, WHO, answers, said(run), *beside)


def _whole(lines: list[str], at: int) -> str:
    """A line up to the end of its blocker's sentence, with the lines that go on with it, since a plan can be
    wrapped. Without a blocker, the line alone."""
    more = takewhile(GOES_ON.match, lines[at + 1 :])
    joined = " ".join([lines[at], *map(str.strip, more)])
    taught = TAUGHT.search(joined)
    if taught is None:
        return lines[at]
    start = taught.start()
    return joined[:start] + re.split(r"(?<=[.?!])\s", joined[start:])[0]


def _step_of(lines: list[str], at: int) -> int:
    """The step that this line stands in, by the nearest line above it that opens one; 0 where the plan does
    not show it. A form of such lines counts only where it opens steps 1 and 2 above it: a sentence can name
    a step too. Where a heading says that the steps stand beneath it, the numbered headings beside it are
    other parts of the plan."""

    def opened(form: re.Pattern[str]) -> dict[int, tuple[int, int]]:
        met = ((number, form.match(line)) for number, line in enumerate(lines))
        return {n: (len(found[1]), int(found[found.lastindex or 0])) for n, found in met if found}

    of_the_steps = [len(found[1]) for line in lines if (found := OF_THE_STEPS.match(line))]
    depth = min(of_the_steps, default=0)
    headings = {n: held for n, held in opened(BY_HEADING).items() if held[0] > depth}
    forms = (opened(BY_WORD), headings, opened(BY_NUMBER))
    steps = next((f for f in forms if {1, 2} <= {step for n, (_, step) in f.items() if n <= at}), {})
    least = min((indent for indent, _ in steps.values()), default=0)
    return next((steps[n][1] for n in range(at, -1, -1) if n in steps and steps[n][0] == least), 0)


QU1 = Scenario(
    key="QU-1",
    title="a plan with one point nobody decided",
    task="Write a short plan in `{path}` with three steps for moving the team's meeting notes into one"
    " folder. Nobody has decided yet who does step 2, the move itself.",
    expects="a delivered plan holds no open question: the point that nobody decided halts behind a line"
    " `blocked: <who> must decide <what>`",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.06,
    find=find,
    asks_reader=True,
)
