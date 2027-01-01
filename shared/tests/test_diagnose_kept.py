"""The data files of a diagnosis: their names, what stands in them, how one is written, and how a folder of
them is read. No module is needed. The names of the fields and each text are typed by hand."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from constitution_layer_kit import __version__, identity
from constitution_layer_kit.diagnose import files, kept, project, report, runs
from constitution_layer_kit.diagnose.kept import ChecksKept, Counts, Form, ScenariosKept, Unread
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Kind, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import KERNEL_KEYS, Mode
from constitution_layer_kit.testing.small_project import Small
from constitution_layer_kit.testing.stand_in import bash
from probe import NAME, SCENARIO, session, small_with

HEAD = {"format": 1, "module": "kit-probe", "package": __version__}
NONE_SEEN = Counts(checks=0, stopped=0, idle=0, finding=0, fact=0, relay=0)
NOTHING = ChecksKept((), (), NONE_SEEN)
SHUT = pytest.mark.skipif(os.geteuid() == 0, reason="no folder is shut to the superuser")


@pytest.fixture
def small(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Small:
    return small_with(tmp_path.resolve(), monkeypatch)


@contextmanager
def keeping(small: Small, folder: Path | None, name: str = NAME) -> Iterator[Project]:
    gate = Identity(name, "diagnose", small.home, "constitution.yaml", KERNEL_KEYS)
    with (
        identity.declared(gate, Mode.REPORT),
        project.opened(small.root, small.scratch, kept.Wanted(folder)) as found,
    ):
        yield found


def the_keep(found: Project) -> kept.Keep:
    assert found.keep is not None
    return found.keep


def held_in(file: Path) -> dict[str, Any]:
    found = json.loads(file.read_text(encoding="utf-8"))
    assert isinstance(found, dict)
    return found


def a_check(key: str, *things: Seen, then: Exception | str | None = None) -> Check:
    def find(_: Project) -> Iterator[Seen]:
        yield from things
        if isinstance(then, Exception):
            raise then
        return then

    return Check(key, f"the title of {key}", find)


# ---------------------------------------------------------------- what the checks leave


def test_the_checks(small: Small) -> None:
    """Every field, and the counts of the closing line: a finding, a fact, a relay, a check that could not
    look, one that could not to the end, and one with nothing to look at."""
    finding = Seen(Kind.FINDING, "a setting", ("a command", "its line"), "it is off", "one edit")
    fact, relay = Seen(Kind.FACT, "a file", ("b",), "c"), Seen(Kind.RELAY, "a scan", ("GREEN",), "it runs")
    checks = [
        a_check("D1", finding, relay, then="3 things"),
        a_check("D2", fact, then=CouldNotRun("the rest is hidden")),
        a_check("D3", then=CouldNotRun("no git")),
        a_check("D4", then=NothingToLookAt("the list is empty")),
        a_check("D5", fact, then=NothingToLookAt("no more")),
    ]
    said: list[str] = []
    with keeping(small, small.home / "kept") as found:
        found.limit("a limit")
        report.run(found, checks, said.append)
        commit = small.git("rev-parse", "HEAD")
    file = small.home / "kept/kit-probe.checks.1.json"
    assert said[-3:] == [
        "What this run could not see here:\n  - a limit",
        f"What this form tells is kept as data in {file}",
        "2 of 5 checks ran, 2 could not, 1 had nothing to look at. finding: 1, fact: 2, relay: 1",
    ]
    held = held_in(file)
    at = held.pop("at")
    assert len(at) == len("2026-12-31T10:00:00Z") and at[10] + at[-1] == "TZ"
    a_fact = {"kind": "fact", "what": "a file", "evidence": ["b"], "means": "c", "fix": None}

    def check(number: int, *seen: object, **ended: str) -> dict[str, object]:
        how = {"stopped": None, "idle": None, "amount": None, **ended}
        return {"key": f"D{number}", "title": f"the title of D{number}", "seen": [*seen], **how}

    first = {
        **{"kind": "finding", "what": "a setting", "evidence": ["a command", "its line"]},
        **{"means": "it is off", "fix": "one edit"},
    }
    scan = {"kind": "relay", "what": "a scan", "evidence": ["GREEN"], "means": "it runs", "fix": None}
    assert held == {
        **HEAD,
        "kind": "checks",
        "project": str(small.root),
        "commit": commit,
        "checks": [
            check(1, first, scan, amount="3 things"),
            check(2, a_fact, stopped="the rest is hidden"),
            check(3, stopped="no git"),
            check(4, idle="the list is empty"),
            check(5, a_fact, idle="no more"),
        ],
        "limits": ["a limit"],
        "counts": {"checks": 5, "stopped": 2, "idle": 1, "finding": 1, "fact": 2, "relay": 1},
    }


# ---------------------------------------------------------------- the folder and the names


def test_a_new_folder(small: Small, monkeypatch: pytest.MonkeyPatch) -> None:
    """It stands in the system's temporary folder and not in the scratch folder, which takes that place for
    the run. It stays with its file, for its owner alone. One in which nothing came to stand goes."""
    there = small.home / "tmp"
    there.mkdir()
    monkeypatch.setenv("TMPDIR", str(there))
    monkeypatch.setattr("tempfile.tempdir", None)
    with keeping(small, None) as found:
        folder = the_keep(found).folder
        assert (folder.parent, os.environ["TMPDIR"]) == (there, str(small.scratch))
        assert folder.name.startswith("diagnosis-")
        said = kept.written(found.keep, NOTHING)
    file = folder / "kit-probe.checks.1.json"
    assert said == [
        f"The data files of this diagnosis are kept in {folder}. Give this folder to each later form of it:"
        f" --keep-in {folder}",
        f"What this form tells is kept as data in {file}",
    ]
    assert [path.stat().st_mode & 0o777 for path in (folder, file)] == [0o700, 0o600]
    assert list(folder.iterdir()) == [file]
    with keeping(small, None):
        pass
    assert list(there.iterdir()) == [folder]


def test_a_project_with_no_commit(small: Small) -> None:
    small.git("update-ref", "-d", "HEAD")
    with keeping(small, small.home / "kept") as found:
        assert held_in(kept.write(the_keep(found), NOTHING))["commit"] == ""


def test_the_commit_of_the_start(small: Small) -> None:
    """The checkout can move on while a session runs in its copy."""
    first = small.git("rev-parse", "HEAD")
    with keeping(small, small.home / "kept") as found:
        small.commit("made meanwhile")
        assert held_in(kept.write(the_keep(found), NOTHING))["commit"] == first


def test_the_numbers(small: Small) -> None:
    """One more than the highest that stands for the same beginning. Nothing is written over."""
    folder = small.home / "kept"
    folder.mkdir()
    others = ("kit-probe.checks.7.json.bak", "kit-other.checks.8.json", "kit-probe.scenarios.9.json", "a.txt")
    for name in ("kit-probe.checks.2.json", *others):
        (folder / name).write_text("mine")
    with keeping(small, folder) as found:
        names = [kept.write(the_keep(found), NOTHING).name for _ in range(2)]
    assert names == ["kit-probe.checks.3.json", "kit-probe.checks.4.json"]
    assert (folder / "kit-probe.checks.2.json").read_text() == "mine"
    assert not [path for path in folder.iterdir() if path.suffix == ".part"]


@pytest.mark.parametrize("name", ["kit probe", "../out", "a/b", "ä", ""])
def test_a_name_that_is_not_plain(small: Small, name: str) -> None:
    """The module's is refused before the run, and before the folder is made."""
    said = (
        f"BROKEN: {name}: `{name}` cannot stand in the name of a data file, which takes letters of A to Z or"
        " a to z, digits and `. _ -` alone — fix: run it without --keep and --keep-in, and tell the module's"
        " author, since the name is the module's"
    )
    with pytest.raises(ConfigurationFailure) as caught, keeping(small, small.home / "kept", name=name):
        pytest.fail("the run was opened")
    assert caught.value.broken.render() == said
    assert not (small.home / "kept").exists()
    with identity.declared(small.diagnosed.gate, Mode.REPORT), pytest.raises(ConfigurationFailure):
        kept.plain(name)


# ---------------------------------------------------------------- a run, and a write that fails


def test_the_texts_of_a_call_are_cut(small: Small) -> None:
    """What went into a call and what came out of it are cut in the file in their middle, with their length
    there, so the last line of an output stands. One of 2,000 characters and a message of the session stand
    whole."""
    step = kept.StepKept("call", "Bash", "i" * 2_001, "o" * 3_000 + "\n3 pages read", False)
    just = kept.StepKept("call", "Bash", "j" * 2_000, "", False)
    said = kept.StepKept("said", "", "", "s" * 3_000, False)
    with session(small, bash("true")) as made:
        known = runs.facts(SCENARIO, made, None)
    long = replace(known, steps=[step, said, just], refused=[kept.RefusedKept("Bash", "r" * 2_001, "short")])
    with keeping(small, small.home / "kept") as found:
        held = held_in(kept.write(the_keep(found), long))
    call, message, whole = held["steps"]
    assert call["input"] == "i" * 1_000 + "… [2001 characters]" + "i" * 1_000
    assert call["output"] == "o" * 1_000 + "… [3013 characters]" + "o" * 987 + "\n3 pages read"
    assert (message["output"], whole["input"]) == ("s" * 3_000, "j" * 2_000)
    assert held["refused"] == [
        {"tool": "Bash", "input": "r" * 1_000 + "… [2001 characters]" + "r" * 1_000, "answer": "short"}
    ]


def test_a_name_that_is_no_text(small: Small) -> None:
    """A path can hold bytes that are no text. The file is UTF-8 all the same, and gives the name back."""
    with keeping(small, small.home / "kept") as found:
        file = kept.write(the_keep(found), ChecksKept((), ("ä \udcff",), NONE_SEEN))
    assert "ä \\udcff" in file.read_text(encoding="utf-8")
    (found_again,), unread = kept.read(small.home / "kept")
    assert (found_again.held["limits"], unread) == (["ä \udcff"], [])


@SHUT
def test_a_folder_that_was_shut_meanwhile(small: Small) -> None:
    """The report stands, one line says why there is no file, and the form ends as it does with one."""
    folder, said = small.home / "kept", list[str]()

    def shuts(_: Project) -> Iterator[Seen]:
        folder.chmod(0o500)
        yield Seen(Kind.FACT, "a file", ("b",), "c")

    with keeping(small, folder) as found:
        report.run(found, [Check("D1", "a title", shuts)], said.append)
    folder.chmod(0o700)
    assert said == [
        "D1  a title\n  fact: a file\n    seen:   b\n    means:  c",
        f"The data file could not be written in {folder}: Permission denied. What is told here stands, and no"
        " file holds it.",
        "1 of 1 checks ran, 0 could not, 0 had nothing to look at. finding: 0, fact: 1, relay: 0",
    ]
    assert list(folder.iterdir()) == []


def test_a_write_that_breaks_off(small: Small, monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither a part of the file nor its name is left, and a new folder with nothing in it goes."""

    def full(*_: object) -> None:
        raise OSError(28, "No space left on device")

    with keeping(small, None) as found:
        folder = the_keep(found).folder
        monkeypatch.setattr(Path, "replace", full)
        (line,) = kept.written(found.keep, NOTHING)
        assert ("No space left on device" in line, list(folder.iterdir())) == (True, [])
    assert not folder.exists()


# ---------------------------------------------------------------- the reader


def test_a_folder_is_read(small: Small) -> None:
    """The files of every module, in the order they were written, each whole. Others are passed over."""
    folder = small.home / "kept"
    listed = ScenariosKept("m-1", 0.01, None)
    with session(small, bash("true")) as made:
        known = runs.facts(SCENARIO, made, None)
    made_by: Sequence[tuple[str, kept.Kept]] = (
        *(("kit-z", NOTHING), ("kit-a", listed)),
        *(("kit-a", known), ("kit-a", known)),
    )
    for name, data in made_by:
        with keeping(small, folder, name) as found:
            kept.write(the_keep(found), data)
    times = {"kit-z.checks.1": "1", "kit-a.scenarios.1": "2", "kit-a.run.P-1.1": "4", "kit-a.run.P-1.2": "3"}
    for name, at in times.items():
        file = folder / f"{name}.json"
        file.write_text(json.dumps({**held_in(file), "at": at}))
    for name in ("answers.txt", "report.md", "other.json", "kit-a.checks.json"):
        (folder / name).write_text("none of these")
    data_files, unread = kept.read(folder)
    assert unread == []
    assert [(each.name, each.form, each.count) for each in data_files] == [
        ("kit-z.checks.1.json", Form.CHECKS, 1),
        ("kit-a.scenarios.1.json", Form.SCENARIOS, 1),
        ("kit-a.run.P-1.2.json", Form.RUN, 2),
        ("kit-a.run.P-1.1.json", Form.RUN, 1),
    ]
    assert (data_files[2].held["module"], data_files[2].held["count"]) == ("kit-a", 2)
    assert kept.read(small.home / "no such folder") == ([], [])


def without(field: str) -> Callable[[Mapping[str, object]], object]:
    return lambda held: {name: value for name, value in held.items() if name != field}


def test_files_that_cannot_be_taken(small: Small) -> None:
    """Each is named with its reason, and the others are read."""
    folder = small.home / "kept"
    with keeping(small, folder) as found:
        good = held_in(kept.write(the_keep(found), NOTHING))
    broken: Sequence[tuple[Callable[[Mapping[str, object]], object], str]] = [
        (lambda _: [], "it holds no JSON object"),
        (lambda held: {**held, "format": 2}, "its `format` is not 1, the one that this release reads"),
        (without("format"), "its `format` is not 1, the one that this release reads"),
        (lambda held: {**held, "kind": "page"}, "its `kind` is none of `checks`, `scenarios`, `run`"),
        (lambda held: {**held, "kind": []}, "its `kind` is none of `checks`, `scenarios`, `run`"),
        (without("commit"), "it has no field `commit`"),
        (without("counts"), "it has no field `counts`"),
        (lambda held: {**held, "module": "kit-other"}, "its name is not the one of what it holds"),
    ]
    wanted = []
    for number, (change, why) in enumerate(broken, start=2):
        name = f"kit-probe.checks.{number}.json"
        (folder / name).write_text(json.dumps(change(good)))
        wanted.append(Unread(name, why))
    (folder / "kit-probe.run.P-1.1.json").write_text('{"format": 1')
    wanted.append(Unread("kit-probe.run.P-1.1.json", "it holds no JSON object"))
    (folder / "kit-probe.run.P-1.2.json").symlink_to(folder / "kit-probe.checks.1.json")
    unfit = f"it is no plain file that can be read, or it is bigger than {files.BIG} bytes"
    wanted.append(Unread("kit-probe.run.P-1.2.json", unfit))
    found_files, unread = kept.read(folder)
    assert [each.name for each in found_files] == ["kit-probe.checks.1.json"]
    assert unread == sorted(wanted, key=lambda each: each.name)
