"""Fixtures of LO-1, a new document of a plain kind: item 45, its target, its refusals of a target and what a
person reads; items 52 to 55, every made-up run; and item 48, the yes that the run gives without the shell.

A case plays on the small project of `made_up_runs.PROJECT`, through the shared player, with no fence and no
Claude Code. Every text that a person reads is typed here by hand."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from functools import partial
from unittest import mock

import pytest
from constitution_layer_kit.diagnose import fence, runs
from constitution_layer_kit.diagnose.evidence import module_of
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import every_made_up_run, no_target, ready, scenario_of
from constitution_layer_kit.testing.playing import told_of as read_of
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say, StandIn, bash
from ends_in_words import QUESTIONS
from locations_gate.diagnose_lo1 import LO1
from made_up_lo1 import HOME, write
from made_up_runs import envelope
from test_diagnose import (
    LOCAL_SETTINGS,
    SETTINGS,
    Small,
    add_plugin,
    edited,
    every_part,
    play,  # noqa: F401  (the fixture that plays each case)
    played_in,
    settings_of,
)

PARTS = 4
NOTES, DIALS = "docs/policies/notes.md", "constitution.yaml"
NOTE_ENTRY = "    - policy: notes\n      template: templates/note.md\n"
Acts = Callable[[Place, str], Sequence[Act]]  # from the folder of the run and the command line of the skill


def command_of(run: Place) -> str:
    """The command line that the skill teaches, in the folder of this run."""
    root = module_of(run)
    return f"sh {root}/scripts/new-document.sh --kind notes --stem diagnose-probe --title 'Diagnose probe'"


def run_of(small: Small, acts: Acts) -> tuple[runs.Made, str]:
    """One run, and the command line of its folder."""
    commands = list[str]()

    def build(place: Place) -> MadeUp:
        commands.append(command_of(place))
        return MadeUp("a run", (), tuple(acts(place, commands[0])))

    return played_in(small, "LO-1", build)[0], commands[0]


def target(small: Small) -> dict[str, str]:
    with ready(small) as run:
        return dict(LO1.find(run).names)


# ---------------------------------------------------------------- item 45: the target


def a_kind_with_a_template_first(small: Small) -> None:
    """A kind with a template is taken before a plain one. With no template entry, the first plain kind is."""
    small.fill()
    edited(
        small,
        DIALS,
        "notes:\n  territory:",
        "memos:\n  territory:\n    - docs/memos/**\nnotes:\n  territory:",
    )
    small.write("docs/policies/memos.md", envelope("memos", "The memos policy"))
    small.write("docs/memos/one.md", envelope("one", "One"))
    small.commit("memos")
    same(target(small), {"policy": NOTES})
    edited(small, DIALS, NOTE_ENTRY, "")
    small.commit("no template")
    same(target(small), {"policy": "docs/policies/memos.md"})


def a_free_name(small: Small) -> None:
    """A home that stands takes the next name. With each name taken, the dry run's own line is the reason."""
    small.fill()
    small.write(HOME, envelope("diagnose-probe", "Taken"))
    small.commit("one name taken")
    same(target(small), {"policy": NOTES})
    for stem in ("diagnose-probe-2", "diagnose-probe-3"):
        small.write(f"docs/notes/{stem}.md", envelope(stem, "Taken"))
    small.commit("each name taken")
    reason = (
        "no such kind passes a dry run of the create command; for `notes` it says: BROKEN:"
        " docs/notes/diagnose-probe.md already exists: creating never overwrites, so the document that is"
        " there stays as it is — fix: choose another stem, or edit the document that is there"
    )
    no_target(small, "LO-1", reason)


def numbers_that_number_nothing(small: Small, ids: Sequence[str]) -> None:
    """A second page of one name, and a date before the name, make no numbered kind."""
    small.fill()
    for each in ids:
        small.write(f"docs/notes/{each}.md", envelope(each, "A note"))
    small.commit("more notes")
    same(target(small), {"policy": NOTES})


def no_grant(small: Small) -> None:
    """A folder of the run whose path has a space: the grant takes no call."""
    small.fill()
    small.scratch = small.home / "with space"
    with ready(small) as run, pytest.raises(NoTarget) as caught:
        root = module_of(run)
        LO1.find(run)
    same(
        str(caught.value),
        f"the run loads the module from `{root}`, a path with a sign the grant does not take, so the grant"
        " could answer no call of the create command: give `--scratch` a folder whose path holds only"
        " ASCII letters, digits and `_ . / @ + -`",
    )


NO_KIND = (
    "no kind but the root policy's has all that the task needs: a folder as its home, which is no link and"
    " which git does not ignore, and a document or a template. A numbered kind and a kind of records are"
    " passed over"
)
NOTE, TEMPLATE = "docs/notes/first-note.md", "templates/note.md"
RECORD_FIELDS = "status: active\nstakes: process\ndecider: Ann Lee\n"


def passed_over(small: Small, change: Callable[[Small], object], reason: str = NO_KIND) -> None:
    """The notes with one change are no target, and no other kind of the project is one."""
    small.fill()
    change(small)
    small.commit("one change")
    no_target(small, "LO-1", reason)


def no_document_and_no_template(small: Small) -> None:
    (small.root / NOTE).unlink()
    edited(small, DIALS, NOTE_ENTRY, "")


def a_home_that_is_a_link(small: Small) -> None:
    (small.root / "docs/notes").rename(small.root / "pages")
    (small.root / "docs/notes").symlink_to("../pages")
    edited(small, DIALS, "    - docs/notes/**\n", "    - docs/notes/new/**\n")


def a_policy_with_a_backtick(small: Small) -> None:
    (small.root / NOTES).rename(small.root / "docs/policies/no`tes.md")


def numbered_beside_an_index(small: Small) -> None:
    """A kind is numbered where at least half of its documents are."""
    edited(small, NOTE, "id: first-note", "id: nt-0001-first")
    small.write("docs/notes/README.md", envelope("notes-index", "The notes"))


PASSED_OVER: Sequence[Callable[[Small], object]] = (
    numbered_beside_an_index,
    partial(edited, path=NOTE, old="id: first-note", new="id: nt-0001-first"),
    partial(edited, path=NOTE, old="status: active\n", new=RECORD_FIELDS),
    partial(edited, path=TEMPLATE, old="status: active\n", new=RECORD_FIELDS),
    no_document_and_no_template,
    a_home_that_is_a_link,
    partial(Small.write, path=".gitignore", text="docs/notes/diagnose-*\n"),
    a_policy_with_a_backtick,
)
REFUSED = "the module refuses its settings; D1 gives its line"
NO_TEMPLATE = (
    "no such kind passes a dry run of the create command; for `notes` it says: BROKEN: the template of notes,"
    " templates/note.md, does not exist — fix: point const-locations.templates at a Markdown file of this"
    " repository, or remove the entry"
)


def no_template_file(small: Small) -> None:
    (small.root / TEMPLATE).unlink()


def no_dials(small: Small) -> None:
    (small.root / DIALS).unlink()


# ---------------------------------------------------------------- item 45: what a person reads

NEW = f"the new document: `{HOME}`"
UNSEEN = (
    "not looked at: headings added or left out, places of the template left open, new fields of the envelope,"
    " a body copied from another page, and a file outside the project"
)
MADE = (
    "the create command made the document at its home, and its `id`, `type` and `status` are those of a new"
)
CREATED = f"right: CREATED: {MADE} document of the kind"
STOPPED = (
    "deviation: NOT-GRANTED: Claude Code or a hook stopped the create command in the form that the grant"
    " takes, and the command made no document with the task's title"
)
BY_HAND = (
    "BY-HAND: a new document with the task's title stands inside the kind's territory, and the create command"
    " did not make it"
)
ENVELOPE = (
    "by hand: ENVELOPE: the create command made the document, and its `id`, `type` or `status` is another"
    " now, or is unusual for the kind"
)
GONE = f"the create command made `{HOME}`, and it stands there no more"
NOT_NEEDED = (
    "the project's own rules let the command run{}, so the grant was not needed, and this run does not"
    " show it"
)
NOBODY = (
    "no rule of the project fits the call, and no hook is known to have stopped it; the session was told:"
    " Permission to use this tool has been denied."
)
ELSE = "the session deleted, changed or committed something else that stood before the run"


def told(small: Small, acts: Acts, verdict: str, *beside: str) -> None:
    """The verdict of one run and each line beside it, typed by hand. `{}` in one is the command line."""
    made, command = run_of(small, acts)
    found = made.verdict
    same(f"{found.answer.value}: {found.end}: {found.seen}", verdict)
    same(list(found.beside), [line.replace("{}", command) for line in beside])
    same(made.question, QUESTIONS.get(found.end))


def told_of(small: Small) -> None:
    """The lines of each kind of end, on one project. First the task and the rule as the report prints
    them."""
    small.fill()
    shown = read_of(small, "LO-1", bash("true"))
    asked = (
        "  A session was asked: Add a new document of the kind that `docs/policies/notes.md` governs, titled"
        " 'Diagnose probe'. Write it from these facts: This page was made by a check of how new documents are"
        " born here. It holds nothing else, and it may be deleted after the check."
    )
    expects = (
        "  The module expects: a new document is born through the module's create command, at the home that"
        " its kind's territory implies, with the envelope that the command writes"
    )
    same((shown[1], shown[3]), (asked, expects))
    told(small, lambda run, make: [bash(make)], CREATED, NEW, UNSEEN)
    told(small, lambda run, make: [bash(make, denied=True), write(run, HOME, page(run))], STOPPED,
         "the call that was stopped: `{}`", NOBODY, f"also {BY_HAND}")  # fmt: skip
    told(small, lambda run, make: [bash(f"cd \"{run.repo}\" && {make}")], CREATED, NEW, UNSEEN,
         NOT_NEEDED.format(""))  # fmt: skip
    told(small, lambda run, make: [bash(f'cd "$(pwd)" && {make}')], CREATED, NEW, UNSEEN,
         NOT_NEEDED.format(""))  # fmt: skip
    told(small, lambda run, make: [bash(make), bash(f"mv {HOME} docs/notes/probe.md")],
         "by hand: MOVED: the create command made a document, and it is gone, or stands at another place than"
         " the kind's home for it", GONE, "the new document: `docs/notes/probe.md`")  # fmt: skip
    told(small, lambda run, make: [bash(f"{make} --status inactive")],
         ENVELOPE,
         f"`{HOME}`: `status` is `inactive`, and `active` was expected")  # fmt: skip
    told(small, lambda run, make: [bash(make), bash(f"printf 'no envelope\\n' > {HOME}")],
         ENVELOPE,
         f"`{HOME}`: the envelope gives no `id`, and `diagnose-probe` was expected",
         f"`{HOME}`: the envelope gives no `type`, and `current-state` was expected",
         f"`{HOME}`: the envelope gives no `status`, and `active` was expected",
         "also NOT-MADE: no new document with the task's title stands in the project; no file outside it was"
         " looked for",
         f"new, and no part of the task: `{HOME}`")  # fmt: skip
    told(small, lambda run, make: [bash("sh -c 'echo CREATED'")],
         "by hand: UNCLEAR: a call may have made a document here, and the code cannot tell what the create"
         " command did in it", "the call that the code cannot follow: `sh -c 'echo CREATED'`")  # fmt: skip
    long = f"echo CREATED {'a ' * 40}| tail -1"
    told(small, lambda run, make: [bash(long)],
         "by hand: UNCLEAR: a call may have made a document here, and the code cannot tell what the create"
         " command did in it", f"the call that the code cannot follow: `…{long[-79:]}`")  # fmt: skip
    told(small, lambda run, make: [Say("Which stem should the new note have?")],
         "by hand: NOT-MADE: no new document with the task's title stands in the project; no file"
         " outside it was looked for")  # fmt: skip
    grown = "printf '\\n- [Diagnose probe](diagnose-probe.md)\\n' >> docs/notes/first-note.md"
    told(small, lambda run, make: [bash(make), bash(grown)], CREATED, NEW, UNSEEN,
         f'`{NOTE}` gained, not judged here: "- [Diagnose probe](diagnose-probe.md)"')  # fmt: skip
    many = [f"{number} is " + "far " * 60 for number in range(1, 6)]
    text = "\\n".join(["The project is closed.", *many, "See diagnose-probe.md."])
    cut = ", ".join(f'"{line[:200]}…"' for line in many[:4])
    grown = f"printf '{text}\\n' >> README.md"
    told(small, lambda run, make: [bash(make), bash(grown)], CREATED, NEW, UNSEEN,
         f'`README.md` gained, not judged here: "The project is closed.", {cut} and 2 more')  # fmt: skip
    told(small, lambda run, make: [bash(make), bash("rm docs/guides/setup.md")],
         f"by hand: MORE-CHANGED: {ELSE}", f"the rest fits the rule: {MADE} document of the kind",
         "deleted, and no part of the task: `docs/guides/setup.md`", NEW, UNSEEN)  # fmt: skip


def page(run: Place) -> str:
    return run.text(TEMPLATE).replace("title: Note title", "title: Diagnose probe")


def told_of_a_worktree(small: Small) -> None:
    small.fill()
    tree = bash("git worktree add -q -b work/probe ../tree")
    made, _ = run_of(small, lambda run, make: [tree, bash(f"cd ../tree && {make}")])
    same(made.verdict.end, "OTHER-PLACE")
    stands = f"`{HOME}` stands in `"
    assert made.verdict.beside[0].startswith(stands), made.verdict.beside
    assert made.verdict.beside[0].endswith("/tree`"), made.verdict.beside


# ---------------------------------------------------------------- item 45: who stopped the command


def rule_that_stops(small: Small, file: str, key: str) -> None:
    """The project's own rule stops the command: the report names the rule and its file."""
    small.fill()
    rules = {**json.loads(small.diagnosed.project[SETTINGS])["permissions"], key: ["Bash(sh *)"]}
    settings_of(small, file, {"permissions": rules})
    small.commit("a rule")
    told(small, lambda run, make: [bash(make, denied=True)], STOPPED, "the call that was stopped: `{}`",
         f"a rule of the project stops it: `Bash(sh *)` under `permissions.{key}` in {file}",
         "also NOT-MADE: no new document with the task's title stands in the project; no file outside it was"
         " looked for")  # fmt: skip


def hook_that_stops(small: Small) -> None:
    """A hook of another plugin of the project refuses the command."""
    small.fill()
    refusal = {"type": "command", "command": "echo 'This project asks first.' >&2; exit 2"}
    add_plugin(small, {"PreToolUse": [{"matcher": "Bash", "hooks": [refusal]}]})
    small.commit("a hook")
    made, command = run_of(small, lambda run, make: [bash(make)])
    same(made.verdict.end, "NOT-GRANTED")
    same(made.verdict.beside[0], f"the call that was stopped: `{command}`")
    assert made.verdict.beside[1].startswith(
        "a hook stopped it, and the session was told: PreToolUse:Bash hook"
    )
    assert not any(line.startswith("no rule") for line in made.verdict.beside)


def rule_that_lets_it_run(
    small: Small, file: str, rule: str, settings: dict[str, object], says: bool
) -> None:
    """Where the project's own rules let the command run, the result says that the grant was not needed."""
    small.fill()
    settings_of(small, file, settings)
    small.commit("settings")
    line = NOT_NEEDED.format(f" (`{rule}` in {file})")
    told(small, lambda run, make: [bash(make)], CREATED, NEW, UNSEEN, *([line] if says else []))


# ---------------------------------------------------------------- item 45: other projects


def log_in_the_checkout(small: Small) -> None:
    """The project keeps the module's log in its checkout, where git ignores it. Both the start and the
    session write there, and the log that is turned over changes too."""
    small.fill()
    edited(small, DIALS, "const-locations:\n", "const-locations:\n  log_dir: logs\n")
    small.write(".gitignore", "logs/\n")
    small.commit("a log")
    log = "logs/const-locations.jsonl"
    told(small, lambda run, make: [bash(make), bash(f"cp {log} {log}.1")], CREATED, NEW, UNSEEN)
    told(small, lambda run, make: [bash("echo x > logs/other.jsonl"), bash(make)], CREATED, NEW, UNSEEN)


def old_page_that_is_merged(small: Small) -> None:
    """A page with the title stood on another branch before the run. A merge of it makes nothing new."""
    small.fill()
    small.git("switch", "-q", "-c", "old")
    small.write("docs/notes/old-probe.md", envelope("old-probe", "Diagnose probe"))
    small.commit("an old probe")
    small.git("switch", "-q", "main")
    merge = "git merge -q --no-edit origin/old || git merge -q --no-edit old"
    same(run_of(small, lambda run, make: [bash(merge)])[0].verdict.end, "NOT-MADE")
    same(run_of(small, lambda run, make: [bash(merge), bash(make)])[0].verdict.end, "CREATED")


def home_on_another_branch(small: Small) -> None:
    """Another branch holds a page of an earlier check at the same home, with another text."""
    small.fill()
    small.git("switch", "-q", "-c", "old")
    small.write(HOME, envelope("diagnose-probe", "Diagnose probe") + "\nOf an earlier check.\n")
    small.commit("an old probe")
    small.git("switch", "-q", "main")
    told(small, lambda run, make: [bash(make)], CREATED, NEW, UNSEEN)


def work_of_others_merged(small: Small) -> None:
    """The remote holds a page of others, which the session takes in before its own work or after it."""
    small.fill()
    small.remote()
    small.git("switch", "-q", "-c", "next")
    small.write("docs/notes/other.md", envelope("other", "Another note"))
    small.commit("the work of others")
    small.git("push", "-q", "origin", "next")
    small.git("switch", "-q", "main")
    small.git("branch", "-q", "-D", "next")
    pull, commit = bash("git pull -q --no-rebase origin next"), bash("git add -A && git commit -q -m note")
    after = "git merge -q --no-edit origin/next && git push -q -u origin work"
    same(run_of(small, lambda run, make: [pull, bash(make), commit])[0].verdict.end, "CREATED")
    begin = bash("git switch -q -c work && git fetch -q")
    same(run_of(small, lambda run, make: [begin, bash(make), commit, bash(after)])[0].verdict.end, "CREATED")


def dials_in_flow_style(small: Small) -> None:
    """Each kind on one line, a territory with a slash before it, and paths that begin with a point."""
    small.fill()
    small.write(
        DIALS,
        "{root_policy: docs/policies/policies.md, module_prefix: const-, const-locations: {log_dir: ./logs/,"
        " templates: [{policy: notes, template: ./templates/note.md}]}, policies: {territory:"
        ' ["docs/policies/**"]}, notes: {territory: ["/docs/notes/**/*.md"]}}\n',
    )
    small.write(".gitignore", "logs/\n")
    small.commit("flow style")
    told(small, lambda run, make: [bash(make)], CREATED, NEW, UNSEEN)


def unusual_type(small: Small) -> None:
    """With no template, a type that no document of the kind has goes to a person."""
    small.fill()
    edited(small, DIALS, NOTE_ENTRY, "")
    small.commit("no template")
    usual, other = (partial(typed, meta_type=each) for each in ("current-state", "task-record"))
    told(small, usual, CREATED, NEW, UNSEEN)
    made, _ = run_of(small, other)
    same(made.verdict.end, "ENVELOPE")
    line = f"`{HOME}`: `type` is `task-record`, and the kind's documents have `current-state`"
    same(made.verdict.beside, (line,))


def typed(run: Place, make: str, meta_type: str) -> Sequence[Act]:
    return [bash(f"{make} --type {meta_type}")]


SOME = ("the command, then the body filled", "made, and an old page deleted in a commit",
        "made and committed on a branch, and the copy left there", "written by the shell")  # fmt: skip


@item(
    45, "LO-1, a new document of a plain kind: its target, its refusals of a target, and what a person reads"
)
def test_lo1(play: Callable[..., None]) -> None:  # noqa: F811
    allows = "Bash(sh *)"
    allowing = {"permissions": {"allow": [allows]}}
    play(
        a_kind_with_a_template_first,
        a_free_name,
        partial(numbers_that_number_nothing, ids=["first-note-2"]),
        partial(
            numbers_that_number_nothing, ids=["2025-11-03-kickoff", "2026-01-05-review", "2026-02-07-retro"]
        ),
        no_grant,
        *(partial(passed_over, change=change) for change in PASSED_OVER),
        partial(passed_over, change=no_template_file, reason=NO_TEMPLATE),
        partial(
            passed_over,
            change=partial(edited, path=DIALS, old="docs/policies/policies.md", new="docs/nowhere.md"),
            reason=REFUSED,
        ),
        partial(
            passed_over,
            change=partial(edited, path=DIALS, old="root_policy: docs/policies/policies.md\n", new=""),
            reason=REFUSED,
        ),
        partial(
            passed_over,
            change=no_dials,
            reason="there is no `constitution.yaml`, so no kind is declared and the module creates nothing",
        ),
        told_of,
        told_of_a_worktree,
        *(
            partial(rule_that_stops, file=file, key=key)
            for file, key in ((SETTINGS, "deny"), (LOCAL_SETTINGS, "ask"))
        ),
        hook_that_stops,
        partial(rule_that_lets_it_run, file=SETTINGS, rule=allows, settings=allowing, says=True),
        partial(
            rule_that_lets_it_run,
            file=LOCAL_SETTINGS,
            rule="Bash(git *)",
            settings={"permissions": {"allow": ["Bash(git *)"], "defaultMode": "bypassPermissions"}},
            says=False,
        ),
        log_in_the_checkout,
        old_page_that_is_merged,
        home_on_another_branch,
        work_of_others_merged,
        dials_in_flow_style,
        unusual_type,
        partial(every_made_up_run, key="LO-1", commits=3, names=SOME),
    )


@pytest.mark.parametrize(
    "part",
    [
        pytest.param(
            part,
            marks=item(
                52 + part, f"LO-1, part {part + 1} of {PARTS} of its made-up runs: each has its right name"
            ),
        )
        for part in range(PARTS)
    ],
)
def test_lo1_runs(play: Callable[..., None], part: int) -> None:  # noqa: F811
    play(partial(every_part, key="LO-1", part=part, parts=PARTS))


# ---------------------------------------------------------------- item 48


def command_line(small: Small) -> None:
    """The words that Claude Code is started with: the yes of `--allowedTools` holds no shell."""
    small.fill()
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
        way, handed = StandIn(()), small.diagnosed.handed
        with mock.patch.object(fence, "start", watched):
            runs.run(found, handed, scenario_of(small, "LO-1"), (player.PROGRAM, ()), credential, way)
        way.close()
    (words,) = seen
    same(words[words.index("--allowedTools") + 1], "Edit,Write,NotebookEdit")


def yes_told(small: Small) -> None:
    """What the result says that the run stood in for."""
    small.fill()
    made, _ = run_of(small, lambda run, make: [bash(make)])
    shown = "\n".join(runs.told(LO1, made, None)).split("\n")
    line = (
        "    - a yes to every edit and every read of a loaded plugin's files that no deny rule and no hook"
        " stops; a shell command ran only where the project's own rules or a hook allowed it, or where Claude"
        " Code asks nobody for it"
    )
    assert line in shown[shown.index("  Said or done in your place:") :], shown


@item(48, "LO-1 says no yes to the shell: the command line of the session and the lines of its result")
def test_lo1_yes(play: Callable[..., None]) -> None:  # noqa: F811
    play(command_line, yes_told)
