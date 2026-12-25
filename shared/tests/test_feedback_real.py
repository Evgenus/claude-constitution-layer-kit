"""The tools ``counts`` and ``gates`` against the kit's real modules, where the other tests use stand-in
plugins: what the modules print today must be what the tools know. Run from the kit's top folder with the
source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

The project is a scratch repository of one commit with one plain document. It has no dials file, since every
module's report and scan run without one. The `claude` on PATH is a stand-in that lists every module of this
tree as enabled for that project, and the modules' own scripts run as they stand in the tree.

Every expected line is typed by hand: an expectation built by a text's own function hides its defect."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
from constitution_layer_kit.feedback.__main__ import main
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
PLUGINS = {root.parent.name: root for root in sorted((SHARED.parent / "modules").glob("const-*/plugin"))}
CHECKS = {(name, check.name) for name, root in PLUGINS.items() for check in root.glob("scripts/check-*.sh")}
# What the caller's own session or a git hook may set: a module's log, a project folder, a repository.
CALLER_VARIABLES = (
    "CLAUDE_PLUGIN_DATA",
    "CLAUDE_PROJECT_DIR",
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_PREFIX",
)
# No automatic maintenance and no automatic garbage collection: git starts them in a detached process.
NO_MAINTENANCE = "[maintenance]\n\tauto = false\n[gc]\n\tauto = 0\n"
TAKEN = (
    f"{len(PLUGINS)} plugin(s) taken — enabled for this project, shipping an effect report, named with the"
    f" prefix const- — of {len(PLUGINS)} enabled"
)
SINCE = "2026-01-01"
HEADLINE = re.compile(
    rf"EFFECT: (\S+): ([0-9]+) rule\(s\) over 0 session\(s\) since {SINCE}, 0 transcript line\(s\) unread"
)
COUNT = re.compile(
    r"  \S+ \(pattern\): [0-9]+ moment\(s\): [0-9]+ applied, [0-9]+ bypassed, [0-9]+ missed(?: — .+)?"
    r"|  \S+ \(reader\): [0-9]+ moment\(s\), not judged — run again with --reader to judge them"
)
CHECK = re.compile(r"(\S+) (\S+): exit ([0-9]+); lines: RED [0-9]+, note [0-9]+, BROKEN [0-9]+, other [0-9]+")


def _git(top: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=top, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The scratch project, the current folder of the test, with every real module enabled for it. The
    children import this tree's shared package, under the interpreter the tests run on."""
    config = tmp_path / "git-config"
    config.write_text(NO_MAINTENANCE, encoding="utf-8")
    for name in CALLER_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("PYTHONPATH", str(SHARED))
    top = (tmp_path / "project").resolve()
    top.mkdir()
    _git(top, "init", "-q", "-b", "main")
    (top / "notes.md").write_text("# Notes\n\nOne plain note.\n", encoding="utf-8")
    _git(top, "add", "-A")
    _git(top, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "start")
    listed = [
        {"id": f"{name}@some-marketplace", "enabled": True, "installPath": str(root), "projectPath": str(top)}
        for name, root in PLUGINS.items()
    ]
    said = shlex.quote(json.dumps(listed))
    programs = tmp_path / "programs"
    programs.mkdir()
    fake_program(
        programs / "claude",
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {said}\n',
    )
    fake_program(programs / "python3", f'exec {shlex.quote(sys.executable)} "$@"\n')
    monkeypatch.setenv("PATH", f"{programs}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.chdir(top)
    return top


def test_counts_keeps_every_count_line_of_every_real_module(
    tmp_path: Path, project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The call has the three flags the instruction text asks for, with an empty folder of transcripts.
    Every module's headline is printed, and under it one count line for each rule the headline counts, so
    no count line of a real module is withheld. One line per module is withheld, of the kind `note`: the
    report's own line that it read no session, as is true of an empty folder.
    A line of the kind `other`, `BROKEN` or `DISAGREE`, a second note, a report that failed and one that ran
    out of time each print a line that is in no place here."""
    assert PLUGINS
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    flags = ["--plugins", "const-", "--since", SINCE, "--transcripts", str(transcripts)]
    assert main(["counts", *flags]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    first, *lines = printed.out.splitlines()
    assert first == f"COUNTS: {TAKEN}"
    for name in PLUGINS:
        headline = HEADLINE.fullmatch(lines.pop(0))
        assert headline is not None and headline[1] == name, printed.out
        rules = int(headline[2])
        counted, lines = lines[:rules], lines[rules:]
        assert len(counted) == rules, printed.out
        for line in counted:
            assert COUNT.fullmatch(line), f"{name}: {line}"
        assert lines.pop(0) == (
            f"withheld: {name}: 1 line(s) of the kind note, since a line of no known form could hold project"
            " text"
        )
    assert lines == []


def test_gates_starts_every_check_of_every_real_module(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Every `check-*.sh` of the modules is started and exits 0, with no line of the kinds `RED`, `note` and
    `BROKEN`. Two checks need a program that CI's job may lack: `check-language.sh` needs `vale`, and
    `check-references.sh` needs `lychee`. Exit 0 is due without them too: on a project with no dials file no
    scan reaches its program. Any other exit code is a check that `gates` started wrongly, or a broken one.
    """
    assert CHECKS
    assert main(["gates", "--plugins", "const-"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    first, *lines = printed.out.splitlines()
    # The whole headline: a check passed over, or a plugin, would add a clause to it.
    assert first == f"GATES: {len(CHECKS)} check(s) of {TAKEN}; each run with --scan, no finding is shown"
    found = [CHECK.fullmatch(line) for line in lines]
    assert all(found), printed.out  # one out of time, or a folder not read, has another form
    ended = [(match[1], match[2], match[3]) for match in found if match]
    assert sorted((plugin, check) for plugin, check, _ in ended) == sorted(CHECKS)
    assert {code for _, _, code in ended} == {"0"}, printed.out
    assert all("RED 0, note 0, BROKEN 0," in line for line in lines), printed.out
