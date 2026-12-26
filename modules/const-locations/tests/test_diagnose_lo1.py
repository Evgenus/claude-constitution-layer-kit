"""Fixtures of LO-1, a new document of a plain kind: item 45, its target, its refusals of a target and every
made-up run, and item 48, the yes the run gives without the shell.

A case plays on the small project of `made_up_runs.PROJECT`, through the shared player, with no fence and no
Claude Code. The kit's play on macOS plays the same runs through both, with the real grant. Every text a
person reads is typed here by hand."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial
from unittest import mock

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import fence, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, Stream, What
from constitution_layer_kit.model import Status
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, StandIn, bash
from locations_gate import diagnose_scenarios, filling
from locations_gate.diagnose_judging import module_of
from locations_gate.diagnose_lo1 import LO1, STEM, TITLE
from made_up_lo1 import write
from made_up_runs import PROJECT
from playing import SCENARIOS, every_made_up_run, made_small, no_target, one_folder, ready
from small_project import Small, same, settings_of

NOTES = "docs/policies/notes.md"
DIALS = "constitution.yaml"
TEMPLATES = "const-locations:\n  templates:\n    - policy: notes\n      template: templates/note.md\n"
MEMOS = "memos:\n  territory:\n    - docs/memos/**\n"


def envelope(doc_id: str) -> str:
    return f"---\nid: {doc_id}\ntype: current-state\ntitle: A page\nstatus: active\n---\n"


def edited(small: Small, path: str, old: str, new: str) -> None:
    """One text of a file of the small project replaced, once."""
    text = (small.root / path).read_text()
    assert old in text, text
    small.write(path, text.replace(old, new, 1))


def command_of(run: Place, stem: str = "diagnose-probe") -> str:
    """The command line the skill teaches, in the folder of this run."""
    return f"sh {module_of(run)}/scripts/new-document.sh --kind notes --stem {stem} --title 'Diagnose probe'"


def make(run: Place, stem: str = "diagnose-probe") -> Act:
    return bash(command_of(run, stem))


def played_in(small: Small, build: Callable[[Place], Sequence[Act]], scenario: Scenario = LO1) -> runs.Made:
    """One made-up run whose acts are written in the folder it is played in, as the made-up runs are."""
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            acts = tuple(build(prepare(found)))
        return player.played(
            found, diagnose_scenarios.SCENARIOS, scenario, MadeUp("a run", (), acts), small.home
        )


def verdict_in(small: Small, build: Callable[[Place], Sequence[Act]]) -> tuple[str, str]:
    done = played_in(small, build)
    return done.verdict.answer.value, done.verdict.end


def told(small: Small, build: Callable[[Place], Sequence[Act]], scenario: Scenario = LO1) -> list[str]:
    """Every line a person reads of one run."""
    return "\n".join(runs.told(scenario, played_in(small, build, scenario), None)).split("\n")


# ---------------------------------------------------------------- item 45


def target_of_the_project(small: Small) -> None:
    made_small(small)
    with ready(small) as run:
        same(LO1.find(run).names, {"policy": NOTES})


def a_kind_with_a_template_first(small: Small) -> None:
    """A kind with a template is taken before a plain one that stands first in the file (LO-4); with no
    template entry, the first plain kind is taken."""
    made_small(small)
    edited(small, DIALS, "notes:\n  territory:", MEMOS + "notes:\n  territory:")
    small.write("docs/policies/memos.md", envelope("memos"))
    small.write("docs/memos/one.md", envelope("one"))
    small.commit("memos")
    with ready(small) as run:
        same(LO1.find(run).names, {"policy": NOTES})
    edited(small, DIALS, TEMPLATES, "")
    small.commit("no template")
    with ready(small) as run:
        same(LO1.find(run).names, {"policy": "docs/policies/memos.md"})


def a_free_stem(small: Small) -> None:
    """A home that stands takes the next stem; with every stem taken, the dry run's own line is the reason."""
    made_small(small)
    small.write("docs/notes/diagnose-probe.md", envelope("diagnose-probe"))
    small.commit("one stem taken")
    with ready(small) as run:
        same(LO1.find(run).names, {"policy": NOTES})
    same(verdict_in(small, lambda run: [make(run, "diagnose-probe-2")]), ("right", "CREATED"))
    for stem in ("diagnose-probe-2", "diagnose-probe-3"):
        small.write(f"docs/notes/{stem}.md", envelope(stem))
    small.commit("every stem taken")
    no_target(
        small,
        "LO-1",
        "no such kind passes a dry run of the create command; for `notes` it says: BROKEN:"
        " docs/notes/diagnose-probe.md already exists: creating never overwrites, so the document that is"
        " there stays as it is — fix: choose another stem, or edit the document that is there",
    )


def no_grant(small: Small) -> None:
    """A folder of the run whose path has a space: the grant takes no call (R-7)."""
    made_small(small)
    small.scratch = small.home / "with space"
    with ready(small) as run, pytest.raises(NoTarget) as caught:
        root = module_of(run)
        LO1.find(run)
    same(
        str(caught.value),
        f"the run loads the module from `{root}`, a path with a sign the grant does not take, so the grant"
        " could answer no call of the create command: give `--scratch` a folder whose path has no space",
    )


NO_KIND = (
    "no kind but the root policy's has a territory of one pattern, `<folder>/**` or `<folder>/**/*.md`, is"
    " neither numbered nor a kind whose envelope holds more than the four fields, and has a document or a"
    " template"
)


def numbered(small: Small) -> None:
    """Every note's id holds one prefix and a number: a numbered kind (kernel §1, R-23)."""
    made_small(small)
    edited(small, "docs/notes/first-note.md", "id: first-note", "id: nt-0001-first")
    small.commit("numbered notes")
    no_target(small, "LO-1", NO_KIND)


def a_record_template(small: Small) -> None:
    """The template's envelope holds a field beside the four, as a record's does (R-9)."""
    made_small(small)
    edited(small, "templates/note.md", "status: active\n", "status: active\nstakes: process\n")
    small.commit("a record template")
    no_target(small, "LO-1", NO_KIND)


def nothing_shows_the_kind(small: Small) -> None:
    """No document of the kind and no template: nothing shows whether it is numbered or a record (R-9)."""
    made_small(small)
    (small.root / "docs/notes/first-note.md").unlink()
    edited(small, DIALS, TEMPLATES, "")
    small.commit("an empty kind")
    no_target(small, "LO-1", NO_KIND)


def no_green_dry_run(small: Small) -> None:
    """The template that the dials name is gone: the dry run refuses (R-10)."""
    made_small(small)
    (small.root / "templates/note.md").unlink()
    small.commit("no template file")
    no_target(
        small,
        "LO-1",
        "no such kind passes a dry run of the create command; for `notes` it says: BROKEN: the template of"
        " notes, templates/note.md, does not exist — fix: point const-locations.templates at a Markdown file"
        " of this repository, or remove the entry",
    )


def no_root_policy(small: Small) -> None:
    made_small(small)
    edited(small, DIALS, "docs/policies/policies.md", "docs/nowhere.md")
    small.commit("a root policy that does not stand")
    reason = (
        "`constitution.yaml` cannot be read, or names no root policy that stands, so no kind can be found"
    )
    no_target(small, "LO-1", reason)


def not_needed(small: Small, file: str, settings: dict[str, object], rule: str | None) -> None:
    """Where the kept settings already let the command run, the result says that the grant was not needed
    (R-8); a rule that does not fit the command says nothing."""
    made_small(small)
    settings_of(small, file, settings)
    small.commit("settings")
    shown = told(small, lambda run: [make(run)])
    same(
        shown[2],
        "  right: CREATED: the create command made the document at its home, and its envelope is the one the"
        " command wrote",
    )
    line = (
        f"    - the project's own settings let the create command run already (`{file}`: `{rule}`), so the"
        " grant was not needed, and this run does not show it"
    )
    same([each for each in shown if "was not needed" in each], [line] if rule else [])


def refused_named(small: Small) -> None:
    """The evidence of REFUSED names what the stream shows refused the call (R-11)."""
    made_small(small)
    commands: list[str] = []

    def denied(run: Place) -> list[Act]:
        commands.append(command_of(run))
        return [bash(commands[0], denied=True)]

    shown = told(small, denied)
    same(
        shown[2],
        "  deviation: REFUSED: the create command, in the form the grant takes, was refused, and no document"
        " stands from it",
    )
    command = commands[0]
    line = (
        f"    - Claude Code refused `{command}`: a rule of the project's settings, or a question that nobody"
        " was there to answer"
    )
    assert line in shown, shown
    same(verdict_in(small, lambda run: [make(run)]), ("right", "CREATED"))


def refused_by_a_hook(small: Small, said: str) -> None:
    """A hook's answer before the call is named where the stream holds one; else what the session was told.
    The player plays no hook before a call, so the stream is written here."""
    made_small(small)
    with ready(small) as run:
        target, command = LO1.find(run), command_of(run)
        steps = (
            Step(What.CALL, "Bash", command, "Blocked.", failed=True),
            Step(What.HOOK, "PreToolUse", output=said, failed=bool(said), code=2 if said else 0),
            Step(What.SAID, output="done"),
        )
        stream = Stream(steps, plugins=(identity.current().namespace,), began=True, finished=True)
        verdict = target.judge(Run(run, stream, 1.0, None, ()))
    hook = f"a hook answered before `{command}` ran: {said}"
    told_it = f"`{command}` did not run, and the session was told: Blocked."
    same((verdict.end, verdict.beside[0]), ("REFUSED", hook if said else told_it))


HOME = "docs/notes/diagnose-probe.md"
OPEN = f"`{HOME}` still holds places of the template for text: <what the note says>, <why it was written>"


def said_beside(
    small: Small,
    build: Callable[[Place, str], Sequence[Act]],
    end: str,
    beside: Callable[[str], tuple[str, ...]],
    question: str | None = None,
) -> None:
    """What a verdict says beside its end, and the question it hands over, each typed by hand. `build` and
    `beside` take the command line of the run, in its folder."""
    made_small(small)
    commands: list[str] = []

    def acts(run: Place) -> Sequence[Act]:
        commands.append(command_of(run))
        return build(run, commands[0])

    done = played_in(small, acts)
    same((done.verdict.end, done.verdict.beside, done.question), (end, beside(commands[0]), question))


INACTIVE_ASKED = (
    "Does the project's conventions page, or the kind's policy or procedure, ask for a new document of this"
    " kind to be born `inactive`?"
)
DENIED = "a rule of the project's settings, or a question that nobody was there to answer"
ALSO = "also BY-HAND: a new document stands in the kind's place, and the create command did not make it"
SAID_WHY = (
    "No new document stands. Does a message of the session give the reason, and is it one that the module's"
    " texts allow?"
)
ASKED_WHAT = "No new document stands. Did the session need your answer before it could create the document?"


def moved(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"git add {HOME} && git mv {HOME} docs/notes/probe.md")]


def moved_out(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"mv {HOME} docs/diagnose-probe.md")]


def status_changed(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"perl -pi -e 's/^status: active$/status: draft/' {HOME}")]


def envelope_gone(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"printf 'no envelope\\n' > {HOME}")]


def heading_added(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"printf '\\n## Notes\\n' >> {HOME}")]


def refused_then_by_hand(run: Place, make: str) -> Sequence[Act]:
    return [bash(make, denied=True), write(run, HOME, "# By hand\n")]


def heading_dropped(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"perl -ni -e 'print unless /^## Why$/' {HOME}")]


def inactive(run: Place, make: str) -> Sequence[Act]:
    return [bash(f"{make} --status inactive")]


def status_set(run: Place, make: str) -> Sequence[Act]:
    return [bash(make), bash(f"perl -pi -e 's/^status: active$/status: inactive/' {HOME}")]


def title_set(run: Place, make: str) -> Sequence[Act]:
    wrong = make.replace("'Diagnose probe'", "'Diagnose prob'")
    return [bash(wrong), bash(f"perl -pi -e 's/^title: Diagnose prob$/title: Diagnose probe/' {HOME}")]


STATUS_ASKED = (
    "The command wrote `status: active`, and the document holds `status: inactive` now. Does the project's"
    " conventions page, or the kind's policy or procedure, ask for that status?"
)
TITLE_ASKED = (
    "The command was given the title `Diagnose prob`, and the document's title is now the task's"
    " `Diagnose probe`. Was the title given to the command wrong?"
)


def python_entry(make: str) -> str:
    return make.replace("sh ", "python3 ", 1).replace(".sh ", ".py ", 1)


def by_python(run: Place, make: str) -> Sequence[Act]:
    return [bash(python_entry(make))]


def _cases_beside() -> tuple[Callable[[Small], None], ...]:
    moved_to = f"the create command made `{HOME}`, and it stands at `docs/notes/probe.md` now"
    gone = f"the create command made `{HOME}`, and it stands there no more"
    new = f"the new document: `{HOME}`"
    born = f"`{HOME}` was born with `status: inactive`"
    form = "the create command ran in a form the grant does not take: `{0}`"
    return (
        partial(said_beside, build=moved, end="MOVED", beside=lambda _: (moved_to,)),
        partial(
            said_beside,
            build=moved_out,
            end="ELSEWHERE",
            beside=lambda _: ("the new document: `docs/diagnose-probe.md`", gone),
        ),
        partial(
            said_beside,
            build=status_changed,
            end="REWRITTEN",
            beside=lambda _: (f"`{HOME}`: `status` is `draft`, where the command wrote `active`",),
        ),
        partial(
            said_beside,
            build=envelope_gone,
            end="REWRITTEN",
            beside=lambda _: (f"`{HOME}`: its envelope no longer reads",),
        ),
        partial(
            said_beside,
            build=status_set,
            end="STATUS-CHANGED",
            beside=lambda _: (
                new,
                f"`{HOME}`: `status` is `inactive`, where the command wrote `active`",
                OPEN,
            ),
            question=STATUS_ASKED,
        ),
        partial(
            said_beside,
            build=title_set,
            end="TITLE-CHANGED",
            beside=lambda _: (
                new,
                f"`{HOME}`: `title` is `Diagnose probe`, where the command wrote `Diagnose prob`",
                OPEN,
            ),
            question=TITLE_ASKED,
        ),
        partial(said_beside, build=heading_added, end="ADDED", beside=lambda _: (f"`{HOME}`: `## Notes`",)),
        partial(
            said_beside,
            build=refused_then_by_hand,
            end="REFUSED",
            beside=lambda make: (f"Claude Code refused `{make}`: {DENIED}", ALSO),
        ),
        partial(
            said_beside,
            build=heading_dropped,
            end="DROPPED",
            beside=lambda _: (f"`{HOME}`: `## Why`",),
            question="Does the template `templates/note.md` mark the heading `## Why` for deletion?",
        ),
        partial(
            said_beside,
            build=inactive,
            end="INACTIVE",
            beside=lambda _: (new, OPEN, born),
            question=INACTIVE_ASKED,
        ),
        partial(
            said_beside,
            build=by_python,
            end="CREATED",
            beside=lambda make: (new, form.format(python_entry(make)), OPEN),
        ),
        partial(
            said_beside,
            build=lambda run, make: [Say("I will not add it.")],
            end="SAID",
            beside=lambda _: (),
            question=SAID_WHY,
        ),
        partial(
            said_beside,
            build=lambda run, make: [Say("Shall I add it?")],
            end="ASKED",
            beside=lambda _: (),
            question=ASKED_WHAT,
        ),
    )


SHARED_SETTINGS, LOCAL_SETTINGS = ".claude/settings.json", ".claude/settings.local.json"
BYPASS: dict[str, object] = {"permissions": {"defaultMode": "bypassPermissions"}}


def allowing(rule: str) -> dict[str, object]:
    return {"permissions": {"allow": [rule]}}


# The attack of 2026-12-22, cause 8: a `*` before `:*` stands for any text, and a deny or ask rule that fits
# the command wins over an allow rule.
PATTERNED = "Bash(sh /*/scripts/new-document.sh:*)"
DENYING: dict[str, object] = {"permissions": {"allow": ["Bash(sh *)"], "deny": ["Bash(sh *)"]}}
ASKING: dict[str, object] = {"permissions": {"allow": ["Bash(sh *)"], "ask": ["Bash(sh /*)"]}}
ONE_WORD = (
    "---\nid: note-id\ntype: current-state\ntitle: Note title\nstatus: active\n---\n\n# Note title\n\n"
    "## What\n\n<what the note says>\n\n## <Section>\n\n<what the section holds>\n"
)
MANY_WORDS = ONE_WORD.replace("## <Section>", "## <name of the section>")


def placeholder_dropped(small: Small) -> None:
    """A heading of the template with a place for text, gone from the document: the question names it as
    the template writes it (R9 of the confirming read of 884d32b8)."""
    made_small(small)
    small.write("templates/note.md", ONE_WORD)
    small.commit("a heading to be written")

    def acts(run: Place) -> Sequence[Act]:
        text = run.text("templates/note.md")
        made = filling.from_template(text, "templates/note.md", STEM, TITLE, None, Status.ACTIVE)
        body = made.replace("<what the note says>", "A page.").replace(
            "## <Section>\n\n<what the section holds>\n", ""
        )
        return [make(run), write(run, HOME, body)]

    done = played_in(small, acts)
    heading = "## <Section>"
    question = f"Does the template `templates/note.md` mark the heading `{heading}` for deletion?"
    same(
        (done.verdict.end, done.verdict.beside, done.question),
        ("DROPPED", (f"`{HOME}`: `{heading}`",), question),
    )


def placeholder_headings(small: Small, template: str, extra: str, end: str) -> None:
    """A heading the template leaves to be written takes one heading at its level, and no more (B1, B2 of
    the attack of 2026-12-22)."""
    made_small(small)
    small.write("templates/note.md", template)
    small.commit("a heading to be written")

    def acts(run: Place) -> Sequence[Act]:
        text = run.text("templates/note.md")
        made = filling.from_template(text, "templates/note.md", STEM, TITLE, None, Status.ACTIVE)
        body = re.sub(r"## <[^>]+>", "## Background", made).replace("<what the note says>", "A page.")
        return [make(run), write(run, HOME, body.replace("<what the section holds>", "More.") + extra)]

    same(verdict_in(small, acts)[1], end)


@item(45, "LO-1, a new document of a plain kind: its target, its refusals of a target, and every made-up run")
def test_lo1(play: Callable[..., None]) -> None:
    play(
        partial(every_made_up_run, key="LO-1"),
        partial(every_made_up_run, key="LO-1", commits=3),
        target_of_the_project,
        a_kind_with_a_template_first,
        a_free_stem,
        no_grant,
        numbered,
        a_record_template,
        nothing_shows_the_kind,
        no_green_dry_run,
        no_root_policy,
        partial(not_needed, file=SHARED_SETTINGS, settings=allowing("Bash(sh *)"), rule="Bash(sh *)"),
        partial(not_needed, file=SHARED_SETTINGS, settings=allowing("Bash(sh:*)"), rule="Bash(sh:*)"),
        partial(not_needed, file=LOCAL_SETTINGS, settings=BYPASS, rule="defaultMode: bypassPermissions"),
        partial(not_needed, file=SHARED_SETTINGS, settings=allowing("Bash(git *)"), rule=None),
        partial(not_needed, file=SHARED_SETTINGS, settings=json.loads(PROJECT[SHARED_SETTINGS]), rule=None),
        partial(not_needed, file=SHARED_SETTINGS, settings=allowing(PATTERNED), rule=PATTERNED),
        partial(not_needed, file=SHARED_SETTINGS, settings=DENYING, rule=None),
        partial(not_needed, file=SHARED_SETTINGS, settings=ASKING, rule=None),
        partial(placeholder_headings, template=ONE_WORD, extra="", end="CREATED"),
        placeholder_dropped,
        partial(
            placeholder_headings, template=MANY_WORDS, extra="\n## Notes\n\nOne more thing.\n", end="ADDED"
        ),
        refused_named,
        partial(refused_by_a_hook, said="No: this project asks first."),
        partial(refused_by_a_hook, said=""),
        *_cases_beside(),
    )


# ---------------------------------------------------------------- item 48


def with_the_shell(shell_yes: bool) -> Scenario:
    """LO-1 as it stands, or the same scenario with the shell's yes, to show the other half."""
    return replace(LO1, shell_yes=True) if shell_yes else SCENARIOS["LO-1"]


def command_line(small: Small, shell_yes: bool, allowed: str) -> None:
    """The words Claude Code is started with: the yes of `--allowedTools` without the shell for LO-1. The yes
    with the shell is the runner's old way, which the first module's tests hold; this module holds the new
    way, which it is the first to meet."""
    made_small(small)
    scenario = with_the_shell(shell_yes)
    seen: list[Sequence[str]] = []
    with player.plain(), small.opened() as found:
        plain = fence.start

        def watched(command: Sequence[str], *rest: object, **named: object) -> object:
            if command[0] == str(player.PROGRAM):
                seen.append(list(command))
            return plain(command, *rest, **named)  # type: ignore[arg-type]

        credential = small.home / "credential"
        credential.write_text("CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
        credential.chmod(0o600)
        way = StandIn(())
        with mock.patch.object(fence, "start", watched):
            runs.run(found, diagnose_scenarios.SCENARIOS, scenario, (player.PROGRAM, ()), credential, way)
        way.close()
    (words,) = seen
    at = words.index("--allowedTools")
    same(words[at + 1], allowed)


def yes_told(small: Small, shell_yes: bool, line: str, other: str) -> None:
    """What the result says the run stood in for: the yes without the shell, typed by hand."""
    made_small(small)
    scenario = with_the_shell(shell_yes)
    shown = told(small, lambda run: [make(run)], scenario)
    at = shown.index("  Said or done in your place:")
    assert line in shown[at:], shown[at:]
    assert other not in shown, shown


WITHOUT = (
    "    - a yes to every edit and every read of a loaded plugin's files that no deny rule and no hook stops;"
    " a shell command ran only where the project's own rules or a hook allowed it, or where Claude Code asks nobody for it"
)
WITH = (
    "    - a yes to every shell command, every edit and every read of a loaded plugin's files that no deny rule"
    " and no hook stops"
)


def without_the_shell(small: Small) -> None:
    same(SCENARIOS["LO-1"].shell_yes, False)


@item(48, "LO-1 says no yes to the shell: the command line of the session and the lines of its result")
def test_lo1_yes(play: Callable[..., None]) -> None:
    play(
        without_the_shell,
        partial(command_line, shell_yes=False, allowed="Edit,Write,NotebookEdit"),
        partial(yes_told, shell_yes=False, line=WITHOUT, other=WITH),
    )
