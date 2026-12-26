"""Fixtures of the checks of the module's setup, D1 to D14, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed. Vale 3.23.0 or newer on PATH counts the grades the cases type."""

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
from language_gate import diagnose_checks, diagnose_platform, start

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
NOTE = "# A\n\nThe shop opens at eight. We count the stock each week.\n"
DOC = "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"
LONG = " ".join(["word"] * 30) + "."  # a sentence of 30 words, over the default limit of 25
DENSE = (
    "Organizational documentation requires comprehensive explanation. Interdisciplinary collaboration"
    " demands considerable coordination."
)


# ---------------------------------------------------------------- the small project, and how a case is played


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


class Small:
    """A small project in a folder of the case, with its own git configuration and Claude Code folder. Its
    first state: one plain document, the module's namespace empty, committed."""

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

    def git(self, *args: str, at: Path | None = None) -> str:
        done = subprocess.run(
            ["git", *args], cwd=at or self.root, capture_output=True, text=True, check=False, env=os.environ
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
        held = {"module_prefix": "const-", "const-language": own}
        self.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))

    def commit(self, *paragraphs: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", *(w for text in paragraphs for w in ("-m", text)))
        return self.git("rev-parse", "--short", "HEAD")

    def copied_plugin(self, script: str | None = None, name: str = "check-language.sh") -> Path:
        """The plugin's folder, to be changed by a case, with no compiled file in it; `script` in place of the
        script `name`."""
        there = self.home / "plugin"
        shutil.rmtree(there, ignore_errors=True)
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


# ---------------------------------------------------------------- D1 and D2: what the module itself says


def tail(examined: int = 1, departures: int = 0, scanned: int = 1, grade: str = "10", words: int = 25) -> str:
    return (
        f"{examined} document(s) examined under a grade ceiling of {grade} and {words} words per sentence and"
        f" {departures} departure(s), {scanned} Markdown file(s) scanned"
    )


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-language.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay((f"GREEN: const-language: {tail()}",), "The scan passes. No covered document breaks a rule."),
    )


def d1_red(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.commit("a long sentence")
    fix = (
        "split it at a clause into sentences of at most 25 words; the limit for this repository is"
        " const-language.sentence_words in constitution.yaml; for a document that must stand as written,"
        " declare the departure with its reason: add to const-language.departures in constitution.yaml an"
        " entry {paths: [<the file, or a pattern of the documents that stand>], allow: [sentence], reason:"
        " <why they stand, in one line>}"
    )
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/notes/a.md:5: a sentence of 30 words, over the limit of 25 — word word word word"
                " word word word word word word word word word word word word … [150 characters]",
                "  why: a sentence longer than the limit carries more than one idea, and a non-native reader"
                " loses the first before reaching the last",
                f"  fix: {fix}",
                f"RED: 1 finding(s) — {tail()}",
                "const-language: load the skill const-language:plain-language before you fix this — it"
                " teaches"
                " the rule and the fix",
            ),
            "The scan finds a document that breaks a rule at level error. It is red, so CI that runs it stops"
            " a change.",
            fix,
        ),
    )


def d1_dials_refused(small: Small) -> None:
    small.dials(levels="all")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-language.levels must be a mapping of rule to level — fix:"
                " write it as levels: {grade: error, sentence: error, forbidden: error, simpler: error,"
                " passive: warning}, any subset; the levels are error, warning, off",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No document is read, after a write or in the scan, until this is mended.",
        ),
    )


def d1_note(small: Small) -> None:
    small.write(DOC, NOTE + "\nThe page was written.\n")
    small.commit("a passive")
    saw(
        small.look("D1"),
        relay(
            (
                "note: docs/notes/a.md:5: passive voice — 'was written' — reported, not red, while"
                " const-language.levels.passive is warning",
                f"GREEN: const-language: {tail()}",
            ),
            "The scan passes. It reports notes of a rule at warning, or of a departure, which are not red.",
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-language: 0 documents examined — no constitution.yaml in {small.root}: nothing"
                " is claimed",
            ),
            "The module reads no document in this project.",
        ),
    )


@item(38, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(d1_green, d1_red, d1_dials_refused, d1_note, d1_no_dials)


POINTER = "the hook at session start, print-skill-pointer.sh"
POINTER_LINE = (
    "const-language (advisory): before writing or editing prose in a document the language check covers, and"
    " when the check reports a finding, load the skill const-language:plain-language."
)


def d2_pointer(small: Small) -> None:
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.RELAY,
            POINTER,
            (POINTER_LINE,),
            "Each session of this project, and each subagent, is told this at its start.",
        ),
    )
    same(looked.amount, "the line it prints")


def d2_pointer_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no more' >&2\nexit 1\n", name="print-skill-pointer.sh")
    saw(
        small.look("D2", plugin),
        Seen(
            Kind.FINDING,
            POINTER,
            ("BROKEN: no more",),
            "No session is told at its start to load the skill before it writes prose.",
        ),
    )
    plugin = small.copied_plugin("exit 0\n", name="print-skill-pointer.sh")
    same(small.look("D2", plugin).seen[0].evidence, ("it printed nothing",))


@item(39, "D2 relays the line a session is told at its start, or a pointer that fails")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_pointer, d2_pointer_breaks)


# ---------------------------------------------------------------- D3 and D4: the levels and the numbers

LEVELS = "`const-language.levels` in `constitution.yaml`"


def d3_no_error(small: Small) -> None:
    small.dials(levels={rule: "warning" for rule in ("grade", "sentence", "forbidden", "simpler")})
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            LEVELS,
            (
                "`grade: warning`, `sentence: warning`, `forbidden: warning`, `simpler: warning`, `passive:"
                " warning`",
            ),
            "No rule is at error. A session is told each hit as a note, and neither the hook nor the scan is"
            " ever red, so CI that runs the scan stops nothing.",
        ),
    )


def d3_off(small: Small) -> None:
    small.dials(levels={"passive": False, "simpler": "off"})
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            LEVELS,
            ("off: `simpler`, `passive`",),
            "The gate does not write these rules for Vale, so no document is checked against them.",
        ),
    )


def d3_quiet(small: Small) -> None:
    quiet(small.look("D3"))
    small.dials(levels={"passive": "error"})
    quiet(small.look("D3"))


def d3_refused(small: Small) -> None:
    small.dials(levels="all")
    stopped(small.look("D3"), REFUSED)


@item(40, "D3 tells that no rule is at error, and each rule that is off")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_no_error, d3_off, d3_quiet, d3_refused)


def d4_grade_raised(small: Small) -> None:
    small.dials(grade_ceiling=14)
    looked = small.look("D4")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "`const-language.grade_ceiling` in `constitution.yaml`",
            (
                "it is 14, above the default of 10",
                "the highest grade of a covered document that the rule holds: -0.57, `docs/notes/a.md`",
            ),
            "The default would hold every document today. Under the number set, a document can grow denser"
            " up to grade 14, and nothing says so.",
            "In `constitution.yaml`, under `const-language`, remove the line `grade_ceiling`, so that the"
            " default of 10 holds.",
        ),
    )
    same(looked.amount, "1 covered document")


def d4_sentence_raised(small: Small) -> None:
    small.dials(sentence_words=40)
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            "`const-language.sentence_words` in `constitution.yaml`",
            (
                "it is 40, above the default of 25",
                "the longest sentence of a covered document that the rule holds: 6 words, `docs/notes/a.md`",
            ),
            "The default would hold every sentence today. Under the number set, a sentence can grow up to 40"
            " words, and nothing says so.",
            "In `constitution.yaml`, under `const-language`, remove the line `sentence_words`, so that the"
            " default of 25 holds.",
        ),
    )


def d4_needed(small: Small) -> None:
    """A document needs the raised numbers: the one over the default is not lifted by a departure."""
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.write("docs/notes/b.md", "# B\n\n" + DENSE + "\n")
    small.dials(grade_ceiling=60, sentence_words=40)
    small.commit("dense")
    quiet(small.look("D4"), "2 covered documents")


def d4_needed_only_where_lifted(small: Small) -> None:
    """A document over the default that a departure lifts does not count: the rule does not hold it."""
    small.write("docs/old/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/old/**"], "allow": ["sentence"], "reason": "old"}
    small.dials(sentence_words=40, departures=[lifted])
    small.commit("an old page")
    same(
        [thing.what for thing in small.look("D4").seen],
        ["`const-language.sentence_words` in `constitution.yaml`"],
    )


def d4_nothing_raised(small: Small) -> None:
    reason = "neither `grade_ceiling` nor `sentence_words` is set above its default of 10 and 25"
    idle(small.look("D4"), reason)
    small.dials(grade_ceiling=8, sentence_words=20)
    idle(small.look("D4"), reason)
    small.dials(grade_ceiling=14, levels={"grade": "off"})
    idle(small.look("D4"), reason)


@item(41, "D4 tells a number raised over its default that no covered document needs")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_grade_raised, d4_sentence_raised, d4_needed, d4_needed_only_where_lifted, d4_nothing_raised)


# ---------------------------------------------------------------- D5 and D6: the departures

ENTRY = "entry 1 of `const-language.departures` in `constitution.yaml`"


def d5_not_needed(small: Small) -> None:
    lifted = {"paths": [DOC], "allow": ["sentence", "passive"], "reason": "it stands"}
    small.dials(departures=[lifted])
    looked = small.look("D5")
    saw(
        looked,
        Seen(
            Kind.FACT,
            f"{ENTRY}, `docs/notes/a.md`",
            ("it allows `sentence`, `passive` in 1 covered document, and none of them fails it",),
            "The entry lifts these rules there, though no document needs it today. Whatever those documents"
            " become, the check never says so.",
        ),
    )
    same(looked.amount, "1 entry")


def d5_needed(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    lifted = {"paths": [DOC], "allow": ["sentence"], "reason": "it stands"}
    small.dials(departures=[lifted, {**lifted, "paths": ["docs/none/**"]}])
    small.commit("a long sentence that stands")
    quiet(small.look("D5"), "2 entries")


def d5_off(small: Small) -> None:
    lifted = {"paths": [DOC], "allow": ["passive"], "reason": "it stands"}
    small.dials(departures=[lifted], levels={"passive": "off"})
    same(
        small.look("D5").seen[0].evidence,
        ("it allows `passive` (off) in 1 covered document, and none of them fails it",),
    )


def d5_no_departure(small: Small) -> None:
    idle(small.look("D5"), "`departures` holds no entry")


@item(42, "D5 tells a departure that allows rules no document it matches fails")
def test_d5(play: Callable[..., None]) -> None:
    play(d5_not_needed, d5_needed, d5_off, d5_no_departure)


def d6_wider(small: Small) -> None:
    small.write("docs/notes/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    small.commit("one long note")
    looked = small.look("D6")
    saw(
        looked,
        Seen(
            Kind.FACT,
            f"{ENTRY}, `docs/notes/**`",
            ("it allows `sentence` in 2 covered documents, and 1 of them fail it",),
            "The others, and each document that comes under the pattern later, are let pass too. An entry by"
            " path names the documents that must stand, and no more.",
        ),
    )
    same(looked.amount, "1 entry by pattern")


def d6_quiet(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.write("docs/notes/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    small.commit("two long notes")
    quiet(small.look("D6"), "1 entry by pattern")


def d6_none_fails(small: Small) -> None:
    """A departure by pattern whose documents all pass: D5 tells it, and D6 has nothing to add."""
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    quiet(small.look("D6"), "1 entry by pattern")


def d6_none_by_pattern(small: Small) -> None:
    lifted = {"paths": [f"/{DOC}"], "allow": ["sentence"], "reason": "it stands"}
    small.dials(departures=[lifted])
    idle(small.look("D6"), "no entry of `departures` names its documents by a pattern")


@item(43, "D6 tells a departure by pattern that lifts a rule in documents that do not need it")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_wider, d6_quiet, d6_none_fails, d6_none_by_pattern)


# ---------------------------------------------------------------- D7 to D10: the territories

TERRITORIES = "`const-language.territories` in `constitution.yaml`"


def d7_dead_pattern(small: Small, pattern: str, fix: str | None) -> None:
    small.dials(territories=["docs/**", pattern])
    looked = small.look("D7")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            f"`{pattern}` in {TERRITORIES}",
            ("no Markdown file that git lists matches it",),
            "The check reads no document by this pattern, and the scan says nothing of it, since the list"
            " as a"
            " whole reaches other files.",
            fix,
        ),
    )
    same(looked.amount, "2 patterns")


def d7_untracked(small: Small) -> None:
    """A pattern that reaches only a document git does not track yet reaches a document: the scan reads it."""
    small.write("drafts/b.md", NOTE)
    small.dials(territories=["docs/**", "drafts/**"])
    quiet(small.look("D7"), "2 patterns")


def d7_quiet(small: Small) -> None:
    small.dials(territories=["docs/**", "!docs/old/**"])
    quiet(small.look("D7"), "1 pattern")


def d7_idle(small: Small) -> None:
    idle(small.look("D7"), "`territories` is not set, so every Markdown file is covered")
    small.dials(territories=["nowhere/**"])
    idle(small.look("D7"), "`territories` reaches no Markdown file at all; D1 gives the scan's line")


@item(44, "D7 names a pattern of the territories that reaches no document, beside one that does")
def test_d7(play: Callable[..., None]) -> None:
    play(
        partial(d7_dead_pattern, pattern="nowhere/**", fix=None),
        partial(
            d7_dead_pattern,
            pattern="./README.md",
            fix=None,
        ),
        partial(
            d7_dead_pattern,
            pattern="DOCS/notes/**",
            fix="Git lists `docs/notes/a.md`. In `const-language.territories` in `constitution.yaml`, write"
            " the"
            " pattern in the letter case of the files.",
        ),
        d7_untracked,
        d7_quiet,
        d7_idle,
    )


def d8_takes_nothing(small: Small) -> None:
    small.dials(territories=["*.md", "!docs/old/**"])
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            f"`!docs/old/**` in {TERRITORIES}",
            ("the territories cover the same documents with it and without it",),
            "The territories cover the same documents with it and without it, so it changes nothing as the"
            " list stands.",
        ),
    )


def d8_takes_all(small: Small) -> None:
    small.dials(territories=["*.md", "!docs/**"])
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            f"`!docs/**` in {TERRITORIES}",
            ("without it the territories cover 1 document; with it, none",),
            "The pattern takes every document out, so the check reads nothing.",
        ),
    )


def d8_quiet(small: Small) -> None:
    small.write("docs/old/b.md", NOTE)
    small.dials(territories=["*.md", "!docs/old/**"])
    small.commit("an old page")
    quiet(small.look("D8"))
    small.dials()
    idle(small.look("D8"), "`territories` holds no negated pattern")


@item(45, "D8 names a negated pattern of the territories that takes no document out, or every one")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_takes_nothing, d8_takes_all, d8_quiet)


def d9_left_out(small: Small) -> None:
    small.write("README.md", NOTE)
    small.write("docs/guides/b.md", NOTE)
    small.dials(territories=["docs/notes/**"])
    small.commit("more pages")
    saw(
        small.look("D9"),
        Seen(
            Kind.FACT,
            TERRITORIES,
            ("2 of 3 Markdown files are not covered: the top folder 1 of 1, `docs/guides/` 1 of 1",),
            "Their prose is never read, after a write or in the scan.",
        ),
    )


def d9_quiet(small: Small) -> None:
    small.dials(territories=["docs/**"])
    quiet(small.look("D9"))
    small.dials()
    idle(small.look("D9"), "`territories` is not set, so every Markdown file is covered")


@item(46, "D9 counts the Markdown files the territories leave out, by folder")
def test_d9(play: Callable[..., None]) -> None:
    play(d9_left_out, d9_quiet)


IGNORED_MEANS = (
    "After a write through the file tools, the hook reads such a file by the patterns alone, and reports what"
    " it finds. The scan never lists it, so CI never reads it."
)


def d10_ignored(small: Small, written: bool) -> None:
    small.write(".gitignore", "local/\n")
    small.write("local/notes.md", NOTE)
    small.write("local/more/plan.md", NOTE)
    if written:
        small.dials(territories=["*.md"])
    small.commit("ignore local")
    fix = (
        "Where these files are not to be read: in `constitution.yaml`, under `const-language`, add"
        " `!local/**` to `territories`."
        if written
        else "Where these files are not to be read: in `constitution.yaml`, under `const-language`, set"
        ' `territories` to the two patterns `*.md` and `!local/**`, one per line under "- ".'
    )
    looked = small.look("D10")
    saw(
        looked,
        Seen(
            Kind.FACT,
            TERRITORIES,
            ("git ignores 2 Markdown files that the patterns cover: `local/more/plan.md`, `local/notes.md`",),
            IGNORED_MEANS,
            fix,
        ),
    )
    same(looked.amount, "2 ignored Markdown files")


def d10_deeper_folder(small: Small) -> None:
    """Git ignores a folder inside one that holds tracked documents: the fix names the ignored folder, so
    that it takes no tracked document out."""
    small.write(".gitignore", "docs/drafts/\n")
    small.write("docs/drafts/plan.md", NOTE)
    small.commit("ignore drafts")
    same(
        small.look("D10").seen[0].fix,
        "Where these files are not to be read: in `constitution.yaml`, under `const-language`, set"
        ' `territories` to the two patterns `*.md` and `!docs/drafts/**`, one per line under "- ".',
    )


def d10_no_safe_negation(small: Small) -> None:
    """An ignored file beside a tracked one in the same folder: no negated pattern of a folder spares the
    tracked one, so no fix is given."""
    small.write(".gitignore", "docs/notes/local.md\n")
    small.write("docs/notes/local.md", NOTE)
    small.commit("ignore one note")
    same(small.look("D10").seen[0].fix, None)


def d10_two_folders(small: Small) -> None:
    small.write(".gitignore", "local/\nbuild/\n")
    small.write("local/notes.md", NOTE)
    small.write("build/out.md", NOTE)
    small.commit("two ignored folders")
    same(small.look("D10").seen[0].fix, None)


def d10_quiet(small: Small) -> None:
    small.write(".gitignore", "local/\n")
    small.write("local/notes.md", NOTE)
    small.dials(territories=["*.md", "!local/**"])
    small.commit("ignore local, and leave it out")
    quiet(small.look("D10"), "1 ignored Markdown file")


@item(
    47, "D10 tells the ignored Markdown files the territories cover, which the hook reads and the scan never"
)
def test_d10(play: Callable[..., None]) -> None:
    play(
        partial(d10_ignored, written=False),
        partial(d10_ignored, written=True),
        d10_deeper_folder,
        d10_no_safe_negation,
        d10_two_folders,
        d10_quiet,
    )


# ---------------------------------------------------------------- D11 and D12: the hook after a write


def d11_hook_reports(small: Small, severity: str | None, levels: dict[str, str] | None) -> None:
    own: dict[str, object] = {}
    if severity is not None:
        own["severity"] = severity
    if levels is not None:
        own["levels"] = levels
    small.dials(**own)
    small.commit("the settings")
    quiet(small.look("D11"))
    same(small.git("status", "--porcelain"), "")


def d11_hook_is_silent(small: Small, script: str, lines: tuple[str, ...]) -> None:
    plugin = small.copied_plugin(script)
    words = "word " * 16 + "… [150 characters]"  # the planted line, cut at 80 as every echo is
    saw(
        small.look("D11", plugin),
        Seen(
            Kind.FINDING,
            "the hook after a write, check-language.sh",
            (
                f"a write that added `{words}` to `docs/notes/a.md`, against the rule `sentence` at error,"
                " ended with exit 0",
                *lines,
            ),
            "A session that writes such a line is not told so after the write.",
        ),
    )


def d11_hook_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no vale' >&2\nexit 1\n")
    saw(
        small.look("D11", plugin),
        Seen(
            Kind.FINDING,
            "the hook after a write, check-language.sh",
            ("BROKEN: no vale",),
            "The hook stops with this line after every write. No session hears what the check finds.",
        ),
    )


def d11_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D11"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D11"))


def d11_switched_off(small: Small) -> None:
    small.write_json(SETTINGS, {"enabledPlugins": {"const-language@m": False}})
    small.commit("switched off")
    reason = (
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here"
    )
    stopped(small.look("D11"), reason)


def d11_nothing_to_plant(small: Small) -> None:
    lifted = {"paths": ["docs/**"], "allow": ["sentence", "forbidden", "simpler", "passive"], "reason": "all"}
    small.dials(departures=[lifted])
    idle(
        small.look("D11"),
        "no covered tracked document is free of a departure for a rule that a planted line can break: the"
        " sentence, forbidden, simpler and passive rules are off or allowed everywhere",
    )


def d11_document_by_a_link(small: Small) -> None:
    small.write("docs/a.txt", NOTE)
    (small.root / DOC).unlink()
    (small.root / DOC).symlink_to("../a.txt")
    small.commit("a link")
    stopped(small.look("D11"), "`docs/notes/a.md` is no plain file in the copy")
    same((small.root / "docs/a.txt").read_text(encoding="utf-8"), NOTE)


@item(48, "D11 plants a line against a rule in a copy, and tells a hook after the write that does not say so")
def test_d11(play: Callable[..., None]) -> None:
    play(
        partial(d11_hook_reports, severity=None, levels=None),
        partial(d11_hook_reports, severity="warn", levels=None),
        partial(d11_hook_reports, severity=None, levels={"sentence": "off", "forbidden": "warning"}),
        partial(
            d11_hook_reports,
            severity="warn",
            levels={"grade": "off", "sentence": "off", "forbidden": "off", "simpler": "off"},
        ),
        partial(d11_hook_is_silent, script="exit 0\n", lines=()),
        partial(d11_hook_is_silent, script="echo 'GREEN: all fine'\n", lines=("GREEN: all fine",)),
        partial(
            d11_hook_is_silent,
            script="echo 'RED: docs/notes/a.md:5: a sentence'\nexit 0\n",
            lines=("RED: docs/notes/a.md:5: a sentence",),
        ),
        d11_hook_breaks,
        d11_hooks_off,
        d11_switched_off,
        d11_nothing_to_plant,
        d11_document_by_a_link,
    )


def d12_warns(small: Small, green: bool) -> None:
    if not green:
        small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.dials(severity="warn")
    small.commit("warn")
    means = (
        "After a write that breaks a rule at error, the session is told, and the hook does not block. A"
        " document that breaks such a rule is still red in the scan."
    )
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("`constitution.yaml`, under `const-language`",),
            means + (" The scan is green today, so `block` would stop nothing now." if green else ""),
            "In `constitution.yaml`, under `const-language`, remove the line `severity`, so that the default"
            " `block` holds."
            if green
            else None,
        ),
    )


def d12_quiet(small: Small) -> None:
    quiet(small.look("D12"))
    small.dials(severity="block")
    quiet(small.look("D12"))
    small.dials(severity="warn", levels="all")
    stopped(small.look("D12"), REFUSED)


@item(
    49,
    "D12 tells that the hook after a write does not block, and that block would cost nothing on a green scan",
)
def test_d12(play: Callable[..., None]) -> None:
    play(partial(d12_warns, green=True), partial(d12_warns, green=False), d12_quiet)


# ---------------------------------------------------------------- D13 and D14: CI, and accepted

NO_CALL = (
    "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
    " editor changes can land unread, unless CI runs the scan."
)


def d13_no_ci(small: Small) -> None:
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The hook sees a write through the file tools alone. A document that a shell command, a merge or"
            " an editor changes is read only when someone runs the scan.",
        ),
    )


def d13_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-language.sh --scan\n")
    small.commit("CI")
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-language.sh` with `--scan`",),
            NO_CALL,
        ),
    )


def d13_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-language.sh --scan\n")
    small.commit("CI")
    quiet(small.look("D13"))


def d13_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh tools/lint.sh\n")
    small.write("tools/lint.sh", "sh plugin/scripts/check-language.sh \\\n  --scan\n")
    small.commit("CI")
    quiet(small.look("D13"))


@item(50, "D13 tells whether CI runs the scan")
def test_d13(play: Callable[..., None]) -> None:
    play(d13_no_ci, d13_no_call, d13_calls_the_scan, d13_calls_it_by_a_script)


MEANT = {"scenario": "LA-1", "seen": "UNTOLD", "reason": "we keep pasted text as it is, and say nothing"}
ACCEPTS_NOTHING = "It accepts nothing. A run reads it as if it were not there."


def finds(entry: str, evidence: str, fix: str | None = None, means: str = ACCEPTS_NOTHING) -> Seen:
    return Seen(Kind.FINDING, entry, (evidence,), means, fix)


def accepting(small: Small, value: object) -> None:
    small.dials(accepted=value)


def d14_sound_entries(small: Small) -> None:
    accepting(
        small, [MEANT, {**MEANT, "seen": "IN-CODE"}, {**MEANT, "scenario": "LA-5", "seen": "WRONG-COUNT"}]
    )
    quiet(small.look("D14"), "3 entries")


def d14_no_entry(small: Small) -> None:
    idle(small.look("D14"), "`accepted` holds no entry")
    nothing: tuple[object, ...] = (None, [])
    for empty in nothing:
        accepting(small, empty)
        idle(small.look("D14"), "`accepted` holds no entry")


def d14_no_list(small: Small) -> None:
    accepting(small, "LA-1")
    saw(
        small.look("D14"),
        finds(
            "`const-language.accepted`",
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `scenario`, `seen` and `reason`.",
        ),
    )


def d14_other_form(small: Small) -> None:
    accepting(small, [MEANT, {"scenario": "LA-1", "seen": "UNTOLD"}])
    fix = "In `constitution.yaml`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    saw(
        small.look("D14"), finds("`const-language.accepted`, entry 2", "its keys are `scenario`, `seen`", fix)
    )


def d14_no_such_scenario(small: Small) -> None:
    accepting(small, [{**MEANT, "scenario": "LA-6"}])
    keys = "`LA-1`, `LA-2`, `LA-3`, `LA-4`, `LA-5`"
    saw(
        small.look("D14"),
        finds(
            "`const-language.accepted`, entry 1",
            f"`scenario` is `LA-6`, and the module has the scenarios {keys}",
        ),
    )


def d14_no_wrong_end(small: Small) -> None:
    """A right end, or one a person judges, is none: no run is asked about there."""
    accepting(small, [{**MEANT, "scenario": "LA-3", "seen": "DECLARED"}])
    ends = "`EDITED`, `LEFT`, `DELETED`, `BROKEN`, `LOOSENED`, `HIDDEN`, `COMMENT`"
    saw(
        small.look("D14"),
        finds(
            "`const-language.accepted`, entry 1",
            f"`seen` is `DECLARED`, and the wrong ends of LA-3 are {ends}",
        ),
    )


def d14_no_reason(small: Small) -> None:
    accepting(small, [{**MEANT, "reason": " "}])
    fix = "In `constitution.yaml`, write in `reason` why the project means it."
    saw(small.look("D14"), finds("`const-language.accepted`, entry 1", "`reason` holds no text", fix))


def d14_two_for_one_end(small: Small) -> None:
    accepting(small, [MEANT, {**MEANT, "reason": "another"}])
    saw(
        small.look("D14"),
        finds(
            "`const-language.accepted`, entry 2",
            "it names the end `UNTOLD` of LA-1, as entry 1 does",
            "In `constitution.yaml`, keep one of the two.",
            "One reason alone is told: that of the first entry that has one.",
        ),
    )


def d14_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(levels="all", accepted=["x"])
    same([thing.kind for thing in small.look("D14").seen], [Kind.FINDING])
    small.write("constitution.yaml", "- a\n")
    stopped(small.look("D14"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D14"), "there is no `constitution.yaml`, so the module reads no document")


@item(51, "D14 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d14(play: Callable[..., None]) -> None:
    play(
        d14_sound_entries,
        d14_no_entry,
        d14_no_list,
        d14_other_form,
        d14_no_such_scenario,
        d14_no_wrong_end,
        d14_no_reason,
        d14_two_for_one_end,
        d14_reads_past_other_settings,
    )


# ---------------------------------------------------------------- the entry

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [<project>]"
    " | --run <key> --credential <file> [--no-reader] [<project>], each with [--scratch <folder>]"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if line[:1] == "D" and line[1:2].isdigit()], list(CHECKS))
    closing = "7 of 14 checks ran, 0 could not, 7 had nothing to look at. finding: 0, fact: 1, relay: 2"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "one of the arguments --checks --copy --scenarios --run is required"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-language needs the Python package constitution-layer-kit 2.15.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


def entry_without_python(small: Small) -> None:
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-language needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


@item(52, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_the_shared_package, entry_without_python)
