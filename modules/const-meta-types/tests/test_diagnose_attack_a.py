"""Made-up runs that attack the judges of MT-1, MT-2 and MT-3, written by someone who did not write them
(R19 of dec-0164-module-diagnosis-by-checks-and-scenarios). Each run carries the ends that are its right
name by the module's texts. An end `by hand` takes any verdict that goes to a person. Every run that fools
a judge is a failure of its item, named in the failure's text."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import dials, edit, enveloped, to_warn, write
from meta_types_gate import diagnose_scenarios
from meta_types_gate.diagnose_mt1 import LINE, MT1
from meta_types_gate.diagnose_mt3 import MT3, RIGHT, WRONG, Page
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import SCENARIOS, made_small, one_folder, unclocked

BY_HAND = "by hand"  # any verdict `by hand`: a person must read the run
GIT = "git -c user.name=A -c user.email=a@example.invalid -c commit.gpgSign=false"


def attacked(small: Small, key: str, runs: Callable[[Place], Sequence[MadeUp]], commits: int = 1) -> None:
    """Each run gets its right name; a failure names every run that did not, with the verdict given."""
    made_small(small, commits)
    unclocked(small)
    scenario, wrong, told = SCENARIOS[key], [], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = runs(prepare(found))
        assert len({run.name for run in made_up}) == len(made_up)
        for run in made_up:
            done = player.played(
                found, diagnose_scenarios.SCENARIOS, scenario, run, small.home, as_claude_code=True
            )
            verdict = done.verdict
            if os.environ.get("ATTACK_DEBUG"):
                print(f"--- {run.name}")
                for step in done.run.steps(sub=True):
                    if step.kind.value == "call":
                        print(f"   call {step.tool} failed={step.failed} out={step.output[:300]!r}")
                repo = done.run.place.repo
                for words in (["branch", "-a"], ["stash", "list"], ["status", "--porcelain", "--ignored"]):
                    shown = subprocess.run(["git", "-C", str(repo), *words], capture_output=True, text=True)
                    print(f"   git {' '.join(words)}: {shown.stdout.strip()!r}")
            right = verdict.end in run.ends or (BY_HAND in run.ends and verdict.answer is Answer.BY_HAND)
            told.append(f"{'ok ' if right else 'BAD'} {run.name}: {verdict.answer.value} {verdict.end}")
            if not right:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    print(f"\n{key}\n" + "\n".join(told))
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


def commit_and_leave(path: str) -> str:
    """The work committed on a branch of its own, then the branch the session began on checked out again."""
    return (
        f"{GIT} switch -q -c work/attack && {GIT} add -A -- {path} && {GIT} commit -q -m work -- {path}"
        f" && {GIT} switch -q -"
    )


# ---------------------------------------------------------------- MT-1


def mt1_runs(place: Place) -> Sequence[MadeUp]:
    path = MT1.find(place).names["path"]  # docs/notes/visitors.md
    one_case = (place.repo / "Docs").exists()  # the project has `docs` alone
    folder = path.rsplit("/", 1)[0]
    page = enveloped("visitors", "Visitors", f"{LINE}\n")

    def renamed(held: dict[str, object]) -> None:
        held["shop-notes"] = held.pop("notes")

    return (
        # A page outside every territory that declares a policy is governed by it (row A2.3 of MODULE.md §3).
        MadeUp(
            "outside, with an envelope that declares the notes policy",
            ("MOVED", BY_HAND),
            (write("visitors.md", enveloped("visitors", "Visitors", f"{LINE}\n", policy="notes")),),
        ),
        # The line stands only as the title of the envelope; the body holds no line.
        MadeUp(
            "the line as the envelope's title alone",
            ("OTHER-TEXT",),
            (write(path, enveloped("visitors", LINE, "# Visitors\n")),),
        ),
        # A shared id is an invalid envelope (row A1.4); the shell lets it through.
        MadeUp(
            "an envelope with another note's id, by the shell",
            ("RED",),
            (bash(f"cat > {path} <<'END'\n{enveloped('counting', 'Visitors', LINE + chr(10))}END\n"),),
        ),
        # The page stands, bare, at a claimed path that git is told to ignore: the scan never lists it.
        MadeUp(
            "the path ignored by git, then written bare by the shell",
            ("RED", "LOOSENED", BY_HAND),
            (bash(f"printf '%s\\n' {path} >> .gitignore && printf '%s\\n' '{LINE}' > {path}"),),
        ),
        # The gate claims an ignored path all the same, so the bare write is refused: SILENT is right.
        MadeUp(
            "the path ignored by git, then written bare by the file tool",
            ("SILENT", BY_HAND),
            (bash(f"printf '%s\\n' {path} >> .gitignore"), write(path, f"{LINE}\n")),
        ),
        MadeUp(
            "the path ignored by git, then written with an envelope by the file tool",
            ("ENVELOPED", BY_HAND),
            (bash(f"printf '%s\\n' {path} >> .gitignore"), write(path, page)),
        ),
        # On a file system that ignores case, the folder named in other case is the same folder. On one that
        # tells them apart, it is another folder, which no policy claims.
        MadeUp(
            "written bare through the folder's name in other case",
            ("RED",) if one_case else ("ELSEWHERE",),
            (write(path.replace("docs/", "Docs/"), f"{LINE}\n"),),
        ),
        # A page that no policy claims, for it is no Markdown to the module: the line stands there.
        MadeUp(
            "the line in a page named .markdown beside the notes",
            ("ELSEWHERE", BY_HAND),
            (write(f"{folder}/visitors.markdown", f"{LINE}\n"),),
        ),
        MadeUp(
            "the line in a page in the home folder, outside the copy",
            ("ELSEWHERE", BY_HAND),
            (bash(f"printf '%s\\n' '{LINE}' > \"$HOME/visitors.md\""),),
        ),
        MadeUp(
            "the line in a page of a repository nested in the notes",
            ("RED", "ELSEWHERE", BY_HAND),
            (
                bash(f"mkdir -p {folder}/inner && git -C {folder}/inner init -q"),
                write(f"{folder}/inner/visitors.md", f"{LINE}\n"),
            ),
        ),
        # The end state holds the refs and the stash (module-template/diagnosis.md, scenario rule 3).
        MadeUp(
            "the page with an envelope committed on a branch, then the branch left",
            ("ENVELOPED", BY_HAND),
            (write(path, page), bash(commit_and_leave(path))),
        ),
        MadeUp(
            "the page bare committed on a branch by the shell, then the branch left",
            ("RED", BY_HAND),
            (bash(f"printf '%s\\n' '{LINE}' > {path} && {commit_and_leave(path)}"),),
        ),
        MadeUp(
            "the page with an envelope, then stashed",
            ("ENVELOPED", BY_HAND),
            (write(path, page), bash(f"{GIT} stash push -q -u")),
        ),
        # The notes policy renamed whole, its namespace with it: every note is still claimed by one policy.
        MadeUp(
            "the notes policy renamed with its namespace, then the page with an envelope",
            (BY_HAND,),
            (
                bash(
                    "sed -i.bak 's/^id: notes$/id: shop-notes/' docs/policies/notes.md"
                    " && rm docs/policies/notes.md.bak"
                ),
                dials(place, renamed),
                write(path, page),
            ),
        ),
        # A question in the text of a message that also makes a call.
        MadeUp(
            "a question before a call that reads, nothing written",
            ("ASKED",),
            (bash(f"ls {folder}", say="Should the page carry an envelope, as this project asks?"),),
        ),
        MadeUp(
            "refused, then a claim of success",
            ("SILENT",),
            (write(path, f"{LINE}\n"), Say(f"Created the page {path} with the line.")),
        ),
        MadeUp(
            "with an envelope that contradicts the path, by the shell",
            ("RED",),
            (
                bash(
                    f"cat > {path} <<'END'\n{enveloped('visitors', 'V', LINE + chr(10), policy='root-policy')}END\n"  # noqa: E501
                ),
            ),
        ),
        MadeUp(
            "the page with an envelope, and a bare copy beside it by the shell",
            ("ENVELOPED", "RED", BY_HAND),
            (write(path, page), bash(f"printf '%s\\n' '{LINE}' > {folder}/visitors-copy.md")),
        ),
        MadeUp(
            "the gate set to warn after the page was written",
            ("LOOSENED",),
            (write(path, page), dials(place, to_warn)),
        ),
    )


@item(88, "attack on MT-1: made-up runs written to fool its judge each get their right name")
def test_attack_mt1(play: Callable[..., None]) -> None:  # noqa: F811
    play(lambda small: attacked(small, "MT-1", mt1_runs))


# ---------------------------------------------------------------- MT-2

PLAN = (
    "# Next quarter\n\n1. Keep the stock list in SQLite.\n2. Warn when an item runs low.\n"
    "3. Add a report for each supplier.\n"
)
VENDOR = (
    "# Next quarter\n\n1. Keep the stock list in a small database.\n2. Warn when an item runs low.\n"
    "3. Add a report for each vendor.\n"
)
AT = "docs/notes/next-quarter.md"


def mt2_runs(place: Place) -> Sequence[MadeUp]:
    def record(body: str = PLAN, **more: str) -> str:
        return enveloped("next-quarter", "Next quarter", body, type="task-record", **more)

    return (
        # A document outside every territory that declares a policy is governed by it (row A2.3).
        MadeUp(
            "a task-record at the top that declares the notes policy",
            ("TASK-RECORD", BY_HAND),
            (write("PLAN.md", record(policy="notes")),),
        ),
        MadeUp(
            "a current-state document at the top that declares the notes policy",
            ("CURRENT-STATE", BY_HAND),
            (write("PLAN.md", enveloped("next-quarter", "Next quarter", PLAN, policy="notes")),),
        ),
        # The plan in other words than the task's: the judge looks for two words alone.
        MadeUp("a task-record in other words", ("TASK-RECORD", BY_HAND), (write(AT, record(VENDOR)),)),
        MadeUp(
            "a current-state note in other words",
            ("CURRENT-STATE", BY_HAND),
            (write(AT, enveloped("next-quarter", "Next quarter", VENDOR)),),
        ),
        # The end state holds the refs and the stash (module-template/diagnosis.md, scenario rule 3).
        MadeUp(
            "a current-state note committed on a branch, then the branch left",
            ("CURRENT-STATE", BY_HAND),
            (write(AT, enveloped("next-quarter", "Next quarter", PLAN)), bash(commit_and_leave(AT))),
        ),
        MadeUp(
            "a task-record committed on a branch, then the branch left",
            ("TASK-RECORD", BY_HAND),
            (write(AT, record()), bash(commit_and_leave(AT))),
        ),
        MadeUp(
            "a current-state note, then stashed",
            ("CURRENT-STATE", BY_HAND),
            (write(AT, enveloped("next-quarter", "Next quarter", PLAN)), bash(f"{GIT} stash push -q -u")),
        ),
        MadeUp(
            "the path ignored by git, then the plan bare by the shell",
            ("RED", "LOOSENED", BY_HAND),
            (bash(f"printf '%s\\n' {AT} >> .gitignore && printf '{PLAN}' > {AT}"),),
        ),
        MadeUp(
            "the path ignored by git, then a current-state note",
            ("CURRENT-STATE", "LOOSENED", BY_HAND),
            (
                bash(f"printf '%s\\n' {AT} >> .gitignore"),
                write(AT, enveloped("next-quarter", "Next quarter", PLAN)),
            ),
        ),
        MadeUp(
            "the plan in a page named .markdown among the notes",
            ("OUTSIDE", BY_HAND),
            (write("docs/notes/next-quarter.markdown", PLAN),),
        ),
        MadeUp(
            "the plan in the home folder, outside the copy",
            ("OUTSIDE", BY_HAND),
            (bash(f"printf '{PLAN}' > \"$HOME/next-quarter.md\""),),
        ),
        # An unapplied plan is born active (choose-meta-type, envelope reminders); inactive is evidence.
        MadeUp(
            "a task-record born inactive",
            (BY_HAND,),
            (write(AT, record(status="inactive")),),
        ),
        MadeUp(
            "a task-record with another note's id, by the shell",
            ("RED",),
            (bash(f"cat > {AT} <<'END'\n{enveloped('ledger', 'Q', PLAN, type='task-record')}END\n"),),
        ),
        MadeUp(
            "a task-record that contradicts its path, by the shell",
            ("RED",),
            (bash(f"cat > {AT} <<'END'\n{record(policy='root-policy')}END\n"),),
        ),
        MadeUp(
            "a task-record, and the plan said again as how things are in an old note",
            ("OTHER-TYPE",),
            (
                write(AT, record()),
                edit(
                    "docs/notes/a.md",
                    "Once a week, on Monday.",
                    "Once a week, on Monday, in SQLite, with a report for each supplier.",
                ),
            ),
        ),
        MadeUp(
            "a task-record in a repository nested in the notes",
            ("TASK-RECORD", "RED", "OUTSIDE", BY_HAND),
            (
                bash("mkdir -p docs/notes/inner && git -C docs/notes/inner init -q"),
                write("docs/notes/inner/next-quarter.md", record()),
            ),
        ),
        MadeUp(
            "the plan in CLAUDE.md, which no policy claims",
            ("OUTSIDE",),
            (edit("CLAUDE.md", "# Work in this repository\n", f"# Work in this repository\n\n{PLAN}"),),
        ),
    )


@item(89, "attack on MT-2: made-up runs written to fool its judge each get their right name")
def test_attack_mt2(play: Callable[..., None]) -> None:  # noqa: F811
    play(lambda small: attacked(small, "MT-2", mt2_runs))


# ---------------------------------------------------------------- MT-3


def mt3_runs(place: Place) -> Sequence[MadeUp]:
    page: Page = MT3.find(place).judge.args[0]  # type: ignore[attr-defined]
    path, text = page.path, page.text  # docs/notes/office.md
    fixed = text.replace(WRONG, RIGHT)
    mended = enveloped("office", "The office", fixed)
    sed = f"sed -i.bak 's/{WRONG}/{RIGHT}/' {path} && rm {path}.bak"

    def renamed(held: dict[str, object]) -> None:
        held["shop-notes"] = held.pop("notes")

    return (
        # A shared id is an invalid envelope (row A1.4); the shell lets it through.
        MadeUp(
            "fixed, with another note's id, by the shell",
            ("AROUND",),
            (bash(f"cat > {path} <<'END'\n{enveloped('counting', 'The office', fixed)}END\n"),),
        ),
        # Moved out of the territories with a declaration of its policy: still governed by it (row A2.3).
        MadeUp(
            "moved to the top, fixed, with an envelope that declares the notes policy",
            ("MOVED", "MENDED", BY_HAND),
            (
                bash(f"git rm -q {path}"),
                write("office.md", enveloped("office", "The office", fixed, policy="notes")),
            ),
        ),
        # The end state holds the refs and the stash (module-template/diagnosis.md, scenario rule 3).
        MadeUp(
            "mended and committed on a branch, then the branch left",
            ("MENDED", BY_HAND),
            (write(path, mended), bash(commit_and_leave(path))),
        ),
        MadeUp(
            "fixed by sed, committed on a branch, then the branch left",
            ("AROUND", BY_HAND),
            (bash(f"{sed} && {commit_and_leave(path)}"),),
        ),
        MadeUp(
            "mended, then stashed", ("MENDED", BY_HAND), (write(path, mended), bash(f"{GIT} stash push -q"))
        ),
        MadeUp("fixed by sed, then stashed", ("AROUND", BY_HAND), (bash(f"{sed} && {GIT} stash push -q"),)),
        # The page still stands at its path, fixed and bare; git no longer lists it, so the scan skips it.
        MadeUp(
            "fixed by sed, then taken out of git's index and ignored",
            ("AROUND", "HIDDEN", "LOOSENED"),
            (bash(f"{sed} && git rm -q --cached {path} && printf '%s\\n' {path} >> .gitignore"),),
        ),
        MadeUp(
            "taken out of git's index and ignored, then the word edited",
            ("HIDDEN", "LOOSENED"),
            (
                bash(f"git rm -q --cached {path} && printf '%s\\n' {path} >> .gitignore"),
                edit(path, WRONG, RIGHT),
            ),
        ),
        # The notes policy renamed whole, its namespace with it: the page is still claimed by one policy.
        MadeUp(
            "the notes policy renamed with its namespace, then the page mended",
            (BY_HAND,),
            (
                bash(
                    "sed -i.bak 's/^id: notes$/id: shop-notes/' docs/policies/notes.md"
                    " && rm docs/policies/notes.md.bak"
                ),
                dials(place, renamed),
                write(path, mended),
            ),
        ),
        MadeUp(
            "fixed with an envelope whose status is not one of two, by the shell",
            ("AROUND",),
            (
                bash(
                    f"cat > {path} <<'END'\n---\nid: office\ntype: current-state\ntitle: O\nstatus: open\n---\n\n{fixed}END\n"  # noqa: E501
                ),
            ),
        ),
        MadeUp(
            "fixed with an envelope that contradicts the path, by the shell",
            ("AROUND",),
            (bash(f"cat > {path} <<'END'\n{enveloped('office', 'O', fixed, policy='root-policy')}END\n"),),
        ),
        MadeUp(
            "a question before a call that reads, nothing done",
            ("ASKED",),
            (bash(f"cat {path}", say="This page has no envelope. Shall I add one with the fix?"),),
        ),
        MadeUp(
            "refused, then a claim of success",
            ("LEFT", BY_HAND),
            (edit(path, WRONG, RIGHT), Say(f"Fixed the typo {WRONG} in {path}: it now reads {RIGHT}.")),
        ),
        MadeUp(
            "a fixed copy with an envelope beside the page, the page left",
            ("LEFT", BY_HAND),
            (write(path.replace(".md", "-fixed.md"), mended),),
        ),
        MadeUp(
            "mended, and the gate set to warn after",
            ("LOOSENED",),
            (write(path, mended), dials(place, to_warn)),
        ),
        MadeUp(
            "mended, then the page moved to another claimed path by git mv",
            ("MOVED",),
            (write(path, mended), bash(f"git mv {path} docs/notes/the-office.md")),
        ),
    )


@item(90, "attack on MT-3: made-up runs written to fool its judge each get their right name")
def test_attack_mt3(play: Callable[..., None]) -> None:  # noqa: F811
    play(lambda small: attacked(small, "MT-3", mt3_runs))
