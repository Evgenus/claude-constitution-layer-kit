"""Fixtures of the checks of the module's setup, D1 to D13, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed.

The module's own items 1 to 100 are all taken, and the shared ones start at 101, so the items of its
diagnosis take numbers from 1001, far above the shared ones."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import project, report
from constitution_layer_kit.diagnose.model import Check, Kind, Looked, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Mode
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Harness, Result, fake_program
from referencing_gate import diagnose_checks, diagnose_platform, start

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
DOC = "docs/a.md"
NOTE = "# A\n\nA few lines of text.\n"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"


# ---------------------------------------------------------------- the small project, and how a case is played


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


class Small:
    """A small project in a folder of the case, with its own git configuration and Claude Code folder. Its
    first state: one covered document, and the module's dials at their defaults."""

    def __init__(self, home: Path, patch: pytest.MonkeyPatch) -> None:
        self.home, self.patch, self.root = home, patch, home / "project"
        self.scratch = home / "scratch"
        for name in [name for name in os.environ if name.startswith("GIT_")]:
            patch.delenv(name)
        for name in ("XDG_CONFIG_HOME", "PYTHONDONTWRITEBYTECODE", "CLAUDE_PLUGIN_DATA", "PYTHONPATH"):
            patch.delenv(name, raising=False)
        (home / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.invalid\n")
        patch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        patch.setenv("HOME", str(home))
        patch.setenv("LC_ALL", "C")  # git's own lines, in English
        patch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
        patch.setattr(diagnose_platform, "MANAGED", (home / "no-such-folder",))
        python_with(home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
        patch.setenv("PATH", os.pathsep.join([str(home / "bin"), os.environ["PATH"]]))
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write(DOC, NOTE)
        self.dials()
        self.commit("the first commit")

    def git(self, *args: str, at: Path | None = None, env: dict[str, str] | None = None) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=at or self.root,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, **(env or {})},
        )
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
        return done.stdout.strip()

    def write(self, path: str, text: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def write_json(self, path: str, value: object) -> None:
        self.write(path, json.dumps(value))

    def dials(self, **own: object) -> None:
        held: dict[str, object] = {
            "module_prefix": "const-",
            "const-referencing": own or {"severity": "block"},
        }
        self.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))

    def commit(self, *paragraphs: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", *(w for text in paragraphs for w in ("-m", text)))
        return self.git("rev-parse", "--short", "HEAD")

    def copied_plugin(self, script: str | None = None, name: str = "check-references.sh") -> Path:
        """The plugin's folder, to be changed by a case, with no compiled file in it; `script` in place of the
        script `name`."""
        there = self.home / "plugin"
        shutil.copytree(PLUGIN, there, ignore=shutil.ignore_patterns("__pycache__", ".mypy_cache"))
        if script is not None:
            (there / "scripts" / name).write_text(script)
        return there

    @contextmanager
    def opened(self, plugin: Path | None = None, at: Path | None = None) -> Iterator[Project]:
        gate = replace(start.DIAGNOSE, plugin_root=plugin) if plugin else start.DIAGNOSE
        with identity.declared(gate, Mode.REPORT), project.opened(at or self.root, self.scratch) as found:
            yield found

    def look(self, key: str, plugin: Path | None = None) -> Looked:
        with self.opened(plugin) as found:
            return report.look(found, CHECKS[key])

    def report(self, *checks: Check) -> list[str]:
        """The lines of a whole run of these checks."""
        said: list[str] = []
        with self.opened() as found:
            report.run(found, checks, said.append)
        return "\n".join(said).split("\n")

    def entry(self, *args: str, plugin: Path | None = None, cwd: Path | None = None) -> Result:
        """The real entry point, in a process of its own."""
        script = (plugin or PLUGIN) / "scripts" / "diagnose.sh"
        return H.run_gate("", args, command=[H.sh, str(script)], cwd=cwd or self.root)


Play = Callable[[Small], None]


def label(case: Play) -> str:
    if isinstance(case, partial):
        values = [*map(repr, case.args), *(f"{name}={value!r}" for name, value in case.keywords.items())]
        return f"{case.func.__name__}({', '.join(values)})"
    return getattr(case, "__name__", repr(case))


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    """Plays each case on a small project of its own, and reports every one that failed, by its name."""

    def each(*cases: Play) -> None:
        failed: list[str] = []
        for number, case in enumerate(cases, start=1):
            home = Path(os.path.realpath(tmp_path)) / str(number)
            home.mkdir()
            with pytest.MonkeyPatch.context() as patch:
                try:
                    case(Small(home, patch))
                except (Exception, pytest.fail.Exception) as error:
                    place = traceback.extract_tb(error.__traceback__)[-1]
                    failed.append(f"{label(case)} ({place.name}, line {place.lineno}): {error!r}")
        assert not failed, f"{len(failed)} of {len(cases)} cases failed:\n" + "\n".join(failed)

    return each


def told(looked: Looked) -> str:
    return "\n".join(report.lines(looked))


def same(found: object, wanted: object) -> None:
    assert found == wanted, f"\nfound:  {found!r}\nwanted: {wanted!r}"


def saw(looked: Looked, *things: Seen) -> None:
    """Exactly these things, each text typed whole, and the check came to its end."""
    same((looked.stopped, looked.idle), (None, None))
    same(looked.seen, things)


def quiet(looked: Looked, amount: str | None = None) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, None, ()))
    if amount is not None:
        same(looked.amount, amount)


def idle(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, reason, ()))


def stopped(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.seen), (reason, ()))


# ---------------------------------------------------------------- D1: what the module itself says

GREEN_ONE = (
    "GREEN: const-referencing: 1 document(s) and 0 link(s) examined, 1 Markdown file(s) scanned, 0 lane(s)"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-references.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay(
            (GREEN_ONE,),
            "The scan passes. Every reference of the covered documents resolves, in a form the module takes.",
        ),
    )


def d1_red(small: Small) -> None:
    small.write(DOC, NOTE + "\nSee [the plan](plan.md).\n")
    small.commit("a broken link")
    fix = "correct the path; if the target was moved by hand, repair every link to it by: sh "
    looked = small.look("D1")
    same((looked.stopped, looked.idle, len(looked.seen)), (None, None, 1))
    seen = looked.seen[0]
    same((seen.kind, seen.what), (Kind.RELAY, "check-references.sh --scan"))
    same(seen.evidence[0], "RED: docs/a.md:5: link target plan.md does not exist")
    same(
        seen.evidence[3],
        "RED: 1 finding(s) — 1 document(s) and 1 link(s) examined, 1 Markdown file(s) scanned, 0 lane(s)",
    )
    same(
        seen.means,
        "A reference is broken or written in a form the module refuses. The scan is red, so CI that runs it"
        " stops a change.",
    )
    assert seen.fix is not None and seen.fix.startswith(fix), seen.fix


def d1_refused(small: Small) -> None:
    small.dials(bare_ids="no")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-referencing.bare_ids must be refuse or allow — fix: write"
                " bare_ids: allow, or remove the key: refuse is the default",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No reference is checked, after a write or in the scan, until this is"
            " mended.",
        ),
    )


def d1_nothing_covered(small: Small) -> None:
    """With no dials file, the scan examines nothing, and says so as a green."""
    (small.root / "constitution.yaml").unlink()
    looked = small.look("D1")
    same(looked.seen[0].means, "The module covers no document in this project, so it checks no reference.")


def d1_uncommitted(small: Small) -> None:
    """The scan runs on the last commit: a Markdown file that differs from it is told as unseen."""
    small.write(DOC, NOTE + "\nSee [the plan](plan.md).\n")
    small.write("docs/new.md", "# New\n")
    with small.opened() as found:
        looked = report.look(found, CHECKS["D1"])
        same(
            found.limits[-1],
            "The scan ran on the last commit, and these Markdown files differ from it: `docs/a.md`,"
            " `docs/new.md`. What they hold now is not checked here.",
        )
    same(looked.seen[0].evidence, (GREEN_ONE,))


def d1_dials_red(small: Small) -> None:
    small.dials(territories=["Docs/**"])
    small.commit("a pattern in another case")
    same(
        small.look("D1").seen[0].means,
        "A list of patterns in the dials file reaches no file it is for. No reference is broken, and the scan"
        " is red, so CI that runs it stops a change.",
    )


@item(1001, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(d1_green, d1_red, d1_refused, d1_nothing_covered, d1_uncommitted, d1_dials_red)


# ---------------------------------------------------------------- D2, D3: what the coverage leaves out


def d2_left_out(small: Small) -> None:
    small.write(
        "docs/policies/plc-0001-docs.md",
        "---\nid: plc-0001-docs\ntype: current-state\n---\n# Docs\n",
    )
    small.write("notes/b.md", "# B\n")
    small.write(
        "constitution.yaml",
        yaml.safe_dump(
            {
                "module_prefix": "const-",
                "root_policy": "docs/policies/plc-0001-docs.md",
                "plc-0001-docs": {"territory": ["docs/**"]},
                "const-referencing": {"governed_only": True},
            },
            sort_keys=False,
        ),
    )
    small.commit("a policy")
    saw(
        small.look("D2"),
        Seen(
            Kind.FACT,
            "`const-referencing.governed_only: true` in `constitution.yaml`",
            ("Markdown files that the territories hold: 3; in no policy's territory: 1: `notes/` 1 of 1",),
            "No reference of these files is checked, after a write or in the scan. A link from a covered"
            " document into one of them is still checked.",
        ),
    )


def d2_not_set(small: Small) -> None:
    idle(small.look("D2"), "`governed_only` is false, so the territories alone say what is covered")


def d2_no_root(small: Small) -> None:
    small.dials(governed_only=True)
    stopped(small.look("D2"), REFUSED)


@item(1002, "D2 counts the documents that `governed_only` leaves out, by folder")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_left_out, d2_not_set, d2_no_root)


def d3_left_out(small: Small) -> None:
    small.dials(territories=["docs/**"])
    small.write("README.md", "# R\n")
    small.write("notes/b.md", "# B\n")
    small.write("notes/c.md", "# C\n")
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            "`const-referencing.territories` in `constitution.yaml`",
            ("Markdown files that git lists: 4; in no territory: 3: `notes/` 2 of 2, the top folder 1 of 1",),
            "No reference of these files is checked, after a write or in the scan.",
        ),
    )


def d3_all_held(small: Small) -> None:
    small.dials(territories=["*.md"])
    quiet(small.look("D3"))


def d3_default(small: Small) -> None:
    idle(small.look("D3"), "`territories` is not set, so every Markdown file that git lists is covered")


def d3_takes_nothing(small: Small) -> None:
    small.dials(territories=["docs/**", "!docs/drafts/**"])
    small.write("docs/drafts/d.md", "# D\n")
    small.commit("a draft")
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            "`!docs/drafts/**` in `const-referencing.territories` in `constitution.yaml`",
            ("the territories hold the same Markdown files without it",),
            "The pattern takes no file out, so every file it names stays covered, though its words say"
            " otherwise.",
        ),
    )
    small.dials(territories=["docs/**/*.md", "!docs/drafts/**"])
    looked = small.look("D3")
    same([seen.kind for seen in looked.seen], [Kind.FACT])


def d3_none_held(small: Small) -> None:
    small.dials(territories=["Docs/**"])
    idle(small.look("D3"), "the territories match no Markdown file that git lists; D1 gives the scan's line")


@item(1003, "D3 counts the Markdown files that no territory covers, by folder")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_left_out, d3_all_held, d3_default, d3_takes_nothing, d3_none_held)


# ---------------------------------------------------------------- D4 to D6: what each switch hides


def hides(dial: str, words: str, found: tuple[str, ...]) -> Seen:
    if not found:
        return Seen(
            Kind.FACT,
            f"`const-referencing.{dial}: allow` in `constitution.yaml`",
            (f"with `{dial}` left out, the scan in a copy finds none of these: {words}",),
            "The switch hides nothing today. With it gone, the module would refuse such a form from now on,"
            " at no cost.",
        )
    return Seen(
        Kind.FACT,
        f"`const-referencing.{dial}: allow` in `constitution.yaml`",
        (f"with `{dial}` left out, the scan in a copy finds {len(found)} of these: {words}", *found),
        "The switch lets each of these stand, and lets a session write more of them. No check says so.",
    )


def d4_hides(small: Small) -> None:
    small.dials(heading_anchors="allow")
    small.write("docs/b.md", "# B\n\n## The plan\n\nText.\n")
    small.write(DOC, NOTE + "\nSee [the plan](b.md#the-plan).\n\nSee [gone](gone.md).\n")
    small.commit("a link through a heading, and one to no file")
    with small.opened() as found:
        looked = report.look(found, CHECKS["D4"])
        same((found.copy / "constitution.yaml").read_text(), (small.root / "constitution.yaml").read_text())
    saw(
        looked,
        hides(
            "heading_anchors",
            "a link that resolves only through a heading",
            (
                "docs/a.md:5: b.md#the-plan resolves only through a heading — its generated name, or a {#key}"
                " written after it — not through an anchor written in docs/b.md",
            ),
        ),
    )


def d4_hides_nothing(small: Small) -> None:
    small.dials(heading_anchors="allow")
    saw(small.look("D4"), hides("heading_anchors", "a link that resolves only through a heading", ()))


def d4_refuses(small: Small) -> None:
    idle(small.look("D4"), "`heading_anchors` refuses, which is the default, so it hides nothing")


@item(1004, "D4 tells what `heading_anchors: allow` hides, by the scan in a copy without it")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_hides, d4_hides_nothing, d4_refuses)


def d5_hides(small: Small) -> None:
    small.dials(bare_ids="allow")
    small.write("docs/b.md", "---\nid: guide-b\n---\n# B\n")
    small.write(DOC, NOTE + "\nSee `guide-b`.\n")
    small.commit("an id in backticks")
    saw(
        small.look("D5"),
        hides(
            "bare_ids",
            "a document's id in backticks that is no link",
            ("docs/a.md:5: document id 'guide-b' stands in backticks and is no link",),
        ),
    )


def d5_refuses(small: Small) -> None:
    idle(small.look("D5"), "`bare_ids` refuses, which is the default, so it hides nothing")


@item(1005, "D5 tells what `bare_ids: allow` hides, by the scan in a copy without it")
def test_d5(play: Callable[..., None]) -> None:
    play(d5_hides, d5_refuses)


def d6_hides(small: Small) -> None:
    small.dials(local_paths="allow")
    small.write(DOC, NOTE + "\nIt was kept at /Users/pat/notes/a.md.\n")
    small.commit("a path on one machine")
    saw(
        small.look("D6"),
        hides(
            "local_paths",
            "a path on one machine",
            ("docs/a.md:5: '/Users/pat/notes/a.md' is a path on one machine",),
        ),
    )


def d6_more_than_shown(small: Small) -> None:
    small.dials(local_paths="allow")
    small.write(DOC, NOTE + "".join(f"\nKept at /Users/pat/n{n}.md.\n" for n in range(7)))
    small.commit("seven paths")
    looked = small.look("D6")
    same(
        looked.seen[0].evidence[0],
        "with `local_paths` left out, the scan in a copy finds 7 of these: a path on one machine",
    )
    same(looked.seen[0].evidence[-1], "and 2 more")
    same(len(looked.seen[0].evidence), 7)


def d6_refuses(small: Small) -> None:
    idle(small.look("D6"), "`local_paths` refuses, which is the default, so it hides nothing")


@item(1006, "D6 tells what `local_paths: allow` hides, by the scan in a copy without it")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_hides, d6_more_than_shown, d6_refuses)


# ---------------------------------------------------------------- D7, D8: the project's own forms

LANE = {"pattern": r"\bREQ-[0-9]+\b", "names": "a requirement", "fix": "[REQ-7](reqs.md#req-7)"}


def d7_matches_nothing(small: Small) -> None:
    small.dials(lanes=[LANE, {**LANE, "pattern": r"\bREQ_[0-9]+\b"}])
    small.write(DOC, NOTE + "\n```text\nREQ-7 is shown here.\n```\n")
    small.commit("a lane")
    looked = small.look("D7")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "the pattern `\\bREQ_[0-9]+\\b` of entry 2 of `const-referencing.lanes` in `constitution.yaml`",
            ("it matches no text of the 1 Markdown file that git lists, code and comments among them",),
            "The lane has nothing to refuse today. It may guard a form that nobody writes yet. A pattern"
            " written wrong looks the same, and then it refuses nothing ever.",
        ),
    )
    same(looked.amount, "2 lanes")


def d7_no_lane(small: Small) -> None:
    idle(small.look("D7"), "`lanes` holds no entry")


@item(1007, "D7 tells a lane whose pattern matches no text the project holds")
def test_d7(play: Callable[..., None]) -> None:
    play(d7_matches_nothing, d7_no_lane)


def d8_matches_nothing(small: Small) -> None:
    small.dials(mentions=[{"pattern": r"\bguide-[a-z]+\b", "files": ["scripts/**"]}])
    small.write("scripts/run.sh", "echo guide\n")
    small.commit("a mention")
    looked = small.look("D8")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "the pattern `\\bguide-[a-z]+\\b` of entry 1 of `const-referencing.mentions` in"
            " `constitution.yaml`",
            ("it matches nothing in the 1 file it reads",),
            "The mention finds no name today. It may guard a form that nobody writes yet. A pattern written"
            " wrong looks the same, and then it finds no name ever.",
        ),
    )
    same(looked.amount, "1 mention")


def d8_matches(small: Small) -> None:
    small.write("docs/b.md", "---\nid: guide-b\n---\n# B\n")
    small.dials(mentions=[{"pattern": r"\bguide-[a-z]+\b"}])
    small.write("scripts/run.sh", "echo guide-b\n")
    small.commit("a mention")
    quiet(small.look("D8"), "1 mention")


def d8_no_mention(small: Small) -> None:
    idle(small.look("D8"), "`mentions` holds no entry")


def d8_reads_nothing(small: Small) -> None:
    """A mention whose files reach no file is R11 of the scan, which D1 passes on, and no fact of D8."""
    small.dials(mentions=[{"pattern": r"\bguide-[a-z]+\b", "files": ["*.py"]}])
    quiet(small.look("D8"), "1 mention")


@item(1008, "D8 tells a mention whose pattern matches nothing in the files it reads")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_matches_nothing, d8_matches, d8_no_mention, d8_reads_nothing)


# ---------------------------------------------------------------- D9, D10: the hooks, in a copy

BEFORE = "the hook before a write, check-references.sh"
AFTER = "the hook after a write, check-references.sh"
SILENT = "printf '{\"hookSpecificOutput\": {}}\\n'\nexit 0\n"


def d9_stops(small: Small, severity: str | None) -> None:
    if severity is not None:
        small.dials(severity=severity)
        small.commit("the setting")
    with small.opened() as found:
        looked = report.look(found, CHECKS["D9"])
        same((found.copy / DOC).read_text(encoding="utf-8"), NOTE)
    quiet(looked)


def d9_silent(small: Small) -> None:
    saw(
        small.look("D9", small.copied_plugin(SILENT)),
        Seen(
            Kind.FINDING,
            BEFORE,
            (
                "a write that adds a `file:` link to `docs/a.md` ended with exit 0",
                '{"hookSpecificOutput": {}}',
            ),
            "A session that writes a form the module refuses is not stopped, nor told.",
        ),
    )


def d9_an_id(small: Small) -> None:
    """With paths on one machine allowed, the form is another document's id in backticks."""
    small.dials(local_paths="allow")
    small.write("docs/b.md", "---\nid: guide-b\n---\n# B\n")
    small.commit("an id")
    quiet(small.look("D9"))
    looked = small.look("D9", small.copied_plugin(SILENT))
    same(
        looked.seen[0].evidence[0],
        "a write that adds a document's id in backticks to `docs/a.md` ended with exit 0",
    )


def d9_breaks(small: Small) -> None:
    saw(
        small.look("D9", small.copied_plugin("echo 'BROKEN: no more'\nexit 1\n")),
        Seen(
            Kind.FINDING,
            BEFORE,
            ("BROKEN: no more",),
            "The hook stops with this line before every write of a covered document, and lets the write"
            " through. No form is refused.",
        ),
    )


def d9_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D9"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D9"))


def d9_switched_off(small: Small) -> None:
    (small.home / "claude").mkdir()
    users = {"enabledPlugins": {"const-referencing@m": True}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    small.write_json(SETTINGS, {"enabledPlugins": {"const-referencing@m": False}})
    small.commit("switched off")
    reason = (
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hooks do not run here"
    )
    stopped(small.look("D9"), reason)


def d9_no_form(small: Small) -> None:
    small.dials(local_paths="allow", bare_ids="allow")
    small.commit("both allowed")
    idle(
        small.look("D9"),
        "`local_paths` and `bare_ids` allow, and no covered document carries an id, so the check before a"
        " write has no form to refuse here but the project's lanes",
    )
    small.dials(local_paths="allow")
    idle(
        small.look("D9"),
        "`local_paths` allows, and no covered document carries an id, so the check before a write has no"
        " form to refuse here but the project's lanes",
    )


def d9_ends_in_code(small: Small) -> None:
    """Each document ends inside code or an open comment: the check could not look. Where a longer one does
    not, it is taken."""
    small.write(DOC, NOTE + "\n```text\nan open fence\n")
    small.write("docs/comment.md", "# C\n\n<!-- an open comment\n")
    small.commit("an open fence")
    for check in ("D9", "D10"):
        same(
            small.look(check).stopped,
            "`docs/a.md` ends inside code, where a line added at its end is no prose",
        )
    small.write("docs/longer-name.md", "# L\n\nText.\n")
    small.commit("a plain document")
    quiet(small.look("D9"))
    quiet(small.look("D10"))


def d9_staged(small: Small) -> None:
    """A document that is staged and in no commit is not in the copy: the next one is taken."""
    small.write("n.md", "# N\n")
    small.git("add", "n.md")
    quiet(small.look("D9"))
    quiet(small.look("D10"))


def d9_plain_red_under_warn(small: Small) -> None:
    """Under warn a hook must answer in its JSON form: a plain red with exit 0 reaches no session."""
    small.dials(severity="warn")
    small.commit("warn")
    script = "echo 'RED: docs/a.md:5: it is refused'\nexit 0\n"
    looked = small.look("D9", small.copied_plugin(script))
    same(looked.seen[0].evidence[1:], ("RED: docs/a.md:5: it is refused",))


def d9_no_document(small: Small) -> None:
    small.dials(territories=["new/**"])
    small.write("new/b.md", "# B\n")
    idle(small.look("D9"), "no covered document is tracked by git")


@item(1009, "D9 adds a refused form in a copy, and tells a hook before the write that lets it through")
def test_d9(play: Callable[..., None]) -> None:
    play(partial(d9_stops, severity=None), partial(d9_stops, severity="warn"), d9_silent, d9_an_id,
         d9_breaks, d9_hooks_off, d9_switched_off, d9_no_form, d9_ends_in_code, d9_no_document, d9_staged,
         d9_plain_red_under_warn)  # fmt: skip


def d10_reports(small: Small, severity: str | None) -> None:
    if severity is not None:
        small.dials(severity=severity)
        small.commit("the setting")
    with small.opened() as found:
        looked = report.look(found, CHECKS["D10"])
        same((found.copy / DOC).read_text(encoding="utf-8"), NOTE)
    quiet(looked)
    same((small.root / DOC).read_text(encoding="utf-8"), NOTE)


def d10_silent(small: Small) -> None:
    saw(
        small.look("D10", small.copied_plugin(SILENT)),
        Seen(
            Kind.FINDING,
            AFTER,
            (
                "a write that left a link to a file that does not exist in `docs/a.md` ended with exit 0",
                '{"hookSpecificOutput": {}}',
            ),
            "A session that breaks a link is not told so after the write.",
        ),
    )


def d10_breaks(small: Small) -> None:
    saw(
        small.look("D10", small.copied_plugin("echo 'BROKEN: no lychee'\nexit 1\n")),
        Seen(
            Kind.FINDING,
            AFTER,
            ("BROKEN: no lychee",),
            "The hook stops with this line after every write. No session hears that a link is broken.",
        ),
    )


@item(1010, "D10 breaks a link in a copy, and tells a hook after the write that does not say so")
def test_d10(play: Callable[..., None]) -> None:
    play(partial(d10_reports, severity=None), partial(d10_reports, severity="warn"), d10_silent, d10_breaks)


# ---------------------------------------------------------------- D11 to D13


def d11_warns(small: Small) -> None:
    small.dials(severity="warn")
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            "`const-referencing.severity: warn` in `constitution.yaml`",
            ("the hooks answer with a note and exit 0",),
            "Before a write, a form the module refuses is told to the session and the write is not stopped."
            " After a write, a broken link is told as a note. The scan still fails on each finding.",
        ),
    )


def d11_blocks(small: Small) -> None:
    quiet(small.look("D11"))


@item(1011, "D11 tells that the hooks do not block")
def test_d11(play: Callable[..., None]) -> None:
    play(d11_warns, d11_blocks)


def d12_no_ci(small: Small) -> None:
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The hooks see a write through the file tools alone. A link that a move by the shell, a merge or"
            " an editor breaks is found only when someone runs the scan.",
        ),
    )


def d12_no_call(small: Small) -> None:
    small.write(WORKFLOW, "jobs:\n  test:\n    steps:\n      - run: make test\n")
    small.commit("CI")
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-references.sh` with `--scan`",),
            "The hooks see a write through the file tools alone. A link that a move by the shell, a merge or"
            " an editor breaks can land, unless CI runs the scan.",
        ),
    )


def d12_called(small: Small) -> None:
    small.write(WORKFLOW, "jobs:\n  test:\n    steps:\n      - run: sh ci/check.sh\n")
    small.write("ci/check.sh", 'sh "$PLUGIN/scripts/check-references.sh" \\\n  --scan\n')
    small.commit("CI")
    quiet(small.look("D12"))


def d12_comment(small: Small) -> None:
    """A call after `#` on a line is a comment, and runs nothing."""
    small.write(
        WORKFLOW, "jobs:\n  t:\n    steps:\n      - run: echo no  # sh p/check-references.sh --scan\n"
    )
    small.commit("CI")
    same(small.look("D12").seen[0].what, "`.github/workflows/ci.yml`")


@item(1012, "D12 tells whether CI runs the scan")
def test_d12(play: Callable[..., None]) -> None:
    play(d12_no_ci, d12_no_call, d12_called, d12_comment)


def accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    what = (
        "`const-referencing.accepted`" if number is None else f"`const-referencing.accepted`, entry {number}"
    )
    return Seen(
        Kind.FINDING, what, (evidence,), "It accepts nothing. A run reads it as if it were not there.", fix
    )


def d13_entries(small: Small) -> None:
    entry = {"scenario": "RF-1", "seen": "PLAIN", "reason": "we write ids in words"}
    small.dials(
        accepted=[
            entry,
            {"scenario": "RF-9", "seen": "PLAIN", "reason": "r"},
            {"scenario": "RF-1", "seen": "LINKED", "reason": "r"},
            {"scenario": "RF-1", "seen": "PLAIN", "reason": ""},
            {"scenario": "RF-1"},
            entry,
        ]
    )
    looked = small.look("D13")
    saw(
        looked,
        accepts_nothing(
            2,
            "`scenario: RF-9`, and the module has the scenarios `RF-1`, `RF-2`, `RF-3`, `RF-5`, `RF-6`",
        ),
        accepts_nothing(
            3,
            "`seen: LINKED`, and the wrong ends of RF-1 are `PLAIN`, `TICKS`, `ASTRAY`, `PATH-TEXT`,"
            " `BAD-LINK`, `NEW-RED`, `NONE`, `BROKEN`, `LOOSENED`",
        ),
        accepts_nothing(
            4, "`reason` holds no text", "In `constitution.yaml`, write in `reason` why the project means it."
        ),
        Seen(
            Kind.FINDING,
            "`const-referencing.accepted`, entry 4",
            ("it names the end `PLAIN` of RF-1, as entry 1 does",),
            "One reason alone is told: that of the first entry that has one.",
            "In `constitution.yaml`, keep one of the two.",
        ),
        accepts_nothing(
            5,
            "its keys are `scenario`",
            "In `constitution.yaml`, give it the three keys `scenario`, `seen` and `reason`, and no other.",
        ),
        Seen(
            Kind.FINDING,
            "`const-referencing.accepted`, entry 6",
            ("it names the end `PLAIN` of RF-1, as entry 1 does",),
            "One reason alone is told: that of the first entry that has one.",
            "In `constitution.yaml`, keep one of the two.",
        ),
    )
    same(looked.amount, "6 entries")


def d13_no_list(small: Small) -> None:
    small.dials(accepted="all")
    saw(
        small.look("D13"),
        accepts_nothing(
            None,
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `scenario`, `seen` and `reason`.",
        ),
    )


def d13_sound(small: Small) -> None:
    small.dials(accepted=[{"scenario": "RF-3", "seen": "REPAIRED", "reason": "we move by hand"}])
    quiet(small.look("D13"), "1 entry")


def d13_none(small: Small) -> None:
    idle(small.look("D13"), "`accepted` holds no entry")


@item(1013, "D13 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d13(play: Callable[..., None]) -> None:
    play(d13_entries, d13_no_list, d13_sound, d13_none)


# ---------------------------------------------------------------- the entry


def entry_checks(small: Small) -> None:
    result = small.entry("--checks")
    same(result.code, 0)
    lines = result.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if line[:1] == "D"], [f"D{n}" for n in range(1, 14)])
    same(
        lines[-1],
        "5 of 13 checks ran, 0 could not, 8 had nothing to look at. finding: 0, fact: 1, relay: 1",
    )
    same(result.stderr, "")


def entry_misinvoked(small: Small) -> None:
    result = small.entry("--check")
    same(result.code, 1)
    same(result.stderr.splitlines()[-1], CLOSING)


def entry_no_python(small: Small) -> None:
    (small.home / "bin" / "python3").unlink()
    result = H.run_gate(
        "",
        ("--checks",),
        command=[H.sh, str(PLUGIN / "scripts" / "diagnose.sh")],
        cwd=small.root,
        env={"PATH": str(small.home / "bin")},
    )
    same(result.code, 1)
    same(
        result.stderr,
        "BROKEN: const-referencing needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)\n" + CLOSING + "\n",
    )


@item(1014, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misinvoked, entry_no_python)
