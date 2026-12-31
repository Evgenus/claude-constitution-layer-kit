"""The tool ``installed``: each enabled plugin that ships a diagnosis, by its name and its two paths. Run from
the kit's top folder with the source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

Every expected line is typed by hand: an expectation built by a text's own function hides its defect. A fake
`claude` first on PATH prints the plugin list, so no case needs a real one."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest
from constitution_layer_kit import installed
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
COMMAND = "python3 -m constitution_layer_kit.installed"
COULD_NOT = "BROKEN: the list of installed diagnoses could not be made — no module listed"
PASSED_OVER = (
    " other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits,"
    " '.', '_' and '-', or a file of the diagnosis cannot be reached"
)
BOTH = ("scripts/diagnose.sh", "skills/diagnose/SKILL.md")


class Project:
    """A project, the plugins a fake `claude` lists for it, and the log its entries would write if started."""

    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch, repository: bool = True) -> None:
        self.folder, self.patch = folder, monkeypatch
        self.top = (folder / "project").resolve()
        self.below = self.top / "below"
        self.below.mkdir(parents=True)
        if repository:
            subprocess.run(["git", "init", "-q", str(self.top)], check=True)
        self.started = folder / "started.log"
        self.listed: list[dict[str, object]] = []

    def plugin(self, name: str, files: Sequence[str] = BOTH, enabled: bool = True) -> Path:
        """One installed plugin that ships `files`; returns its root."""
        root = self.folder / "plugins" / str(len(self.listed))
        root.mkdir(parents=True)
        for file in files:
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"echo started >> {shlex.quote(str(self.started))}\n", encoding="utf-8")
        self.listed.append(
            {"id": f"{name}@m", "enabled": enabled, "installPath": str(root), "projectPath": str(self.top)}
        )
        return root

    def claude(self, body: str) -> None:
        """Puts a fake `claude` that runs `body` first on PATH."""
        where = self.folder / "fake-bin"
        where.mkdir()
        fake_program(where / "claude", body)
        self.patch.setenv("PATH", where.as_posix() + os.pathsep + os.environ.get("PATH", ""))

    def stand(self, where: Path) -> None:
        """Lists the plugins by the fake `claude`, and makes `where` the current folder."""
        said = shlex.quote(json.dumps(self.listed))
        self.claude(f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {said}\n')
        self.patch.chdir(where)


def test_each_plugin_that_ships_both_files_is_listed_with_its_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch)
    second, first = project.plugin("zq-second"), project.plugin("aq-first")  # listed out of order
    project.plugin("zq-no-entry", ["skills/diagnose/SKILL.md"])
    project.plugin("zq-no-skill", ["scripts/diagnose.sh"])
    hollow = project.plugin("zq-hollow", ["scripts/diagnose.sh"])
    (hollow / "skills" / "diagnose" / "SKILL.md").mkdir(parents=True)  # a folder is no skill file
    project.plugin("zq-switched-off", enabled=False)
    project.stand(project.below)
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    before = sorted(tmp_path.rglob("*"))
    assert installed.main([]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        "module: aq-first",
        f"  entry: {first}/scripts/diagnose.sh",
        f"  skill: {first}/skills/diagnose/SKILL.md",
        "module: zq-second",
        f"  entry: {second}/scripts/diagnose.sh",
        f"  skill: {second}/skills/diagnose/SKILL.md",
        "2 module(s) with a diagnosis, of 5 plugin(s) enabled for this project",
    ]
    assert not project.started.exists()  # no entry was started
    assert sorted(tmp_path.rglob("*")) == before  # and nothing was written, no log either


def test_a_plugin_whose_name_is_not_plain_is_counted_and_never_printed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch)
    plain = "a" * 64
    root = project.plugin(plain)
    for name in ("zq\x1b[31m", "zq\nmodule: zq", "zq b", "zq" + "a" * 63):
        project.plugin(name)
    project.stand(project.top)
    assert installed.main([]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        f"module: {plain}",
        f"  entry: {root}/scripts/diagnose.sh",
        f"  skill: {root}/skills/diagnose/SKILL.md",
        f"1 module(s) with a diagnosis, of 5 plugin(s) enabled for this project; 4{PASSED_OVER}",
    ]
    assert "zq" not in out


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
@pytest.mark.parametrize("shut", ["scripts", "skills"])
def test_a_plugin_whose_files_cannot_be_reached_is_counted(
    shut: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch)
    folder = project.plugin("zq-shut") / shut
    project.stand(project.top)
    folder.chmod(0)
    try:
        assert installed.main([]) == 0
    finally:
        folder.chmod(0o755)
    assert capsys.readouterr().out.splitlines() == [
        f"no module with a diagnosis, of 1 plugin(s) enabled for this project; 1{PASSED_OVER}"
    ]


def test_a_path_never_breaks_its_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch)
    root = project.plugin("zq-moved")
    odd = root.with_name("a\nmodule: b\x1b[31m")
    root.rename(odd)
    project.listed[0]["installPath"] = str(odd)
    project.stand(project.top)
    assert installed.main([]) == 0
    shown = f"{root.parent}/a\\nmodule: b\\x1b[31m"
    assert capsys.readouterr().out.splitlines() == [
        "module: zq-moved",
        f"  entry: {shown}/scripts/diagnose.sh",
        f"  skill: {shown}/skills/diagnose/SKILL.md",
        "1 module(s) with a diagnosis, of 1 plugin(s) enabled for this project",
    ]


def test_no_plugin_at_all_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch)
    project.stand(project.top)
    assert installed.main([]) == 0
    printed = capsys.readouterr()
    assert printed.out == "no module with a diagnosis, of 0 plugin(s) enabled for this project\n"
    assert printed.err == ""


def test_in_a_folder_of_no_repository_the_current_folder_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An install made in the folder of the run is that folder's; from a folder below it, it is not."""
    project = Project(tmp_path, monkeypatch, repository=False)
    root = project.plugin("zq-one")
    project.stand(project.top)
    assert installed.main([]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "module: zq-one",
        f"  entry: {root}/scripts/diagnose.sh",
        f"  skill: {root}/skills/diagnose/SKILL.md",
        "1 module(s) with a diagnosis, of 1 plugin(s) enabled for this project",
    ]
    monkeypatch.chdir(project.below)
    assert installed.main([]) == 0
    assert capsys.readouterr().out == "no module with a diagnosis, of 0 plugin(s) enabled for this project\n"


@pytest.mark.parametrize(
    ("body", "detail"),
    [("echo nothing\n", "exit 0, no JSON list"), ("echo '[]'\nexit 3\n", "exit 3, no JSON list")],
)
def test_a_list_that_cannot_be_read_is_a_could_not_run(
    body: str,
    detail: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    project = Project(tmp_path, monkeypatch)
    project.claude(body)
    monkeypatch.chdir(project.top)
    assert installed.main([]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        f"BROKEN: the plugin list could not be read: {detail} — fix: install Claude Code with claude on PATH,"
        " then run claude plugin list --json in this project and read why it fails",
        COULD_NOT,
    ]


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--all", "-h"]])
def test_help(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert installed.main(argv) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"usage: {COMMAND} [--help]",
        "  lists each plugin that is enabled for this project and ships a diagnosis: its name, the path of"
        " its entry and the path of its skill file, one line each; a closing line counts them",
        "  it starts no entry and writes nothing; the plugins are those claude plugin list --json names",
    ]


@pytest.mark.parametrize("argv", [["--plugins", "zq"], ["zq"], [""]])
def test_any_other_argument_is_a_misinvocation(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert installed.main(argv) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        f"BROKEN: misinvocation: the list of installed diagnoses takes no argument '{argv[0]}' — fix: run"
        f" {COMMAND} with no argument, or {COMMAND} --help",
        COULD_NOT,
    ]


def test_it_runs_as_a_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = Project(tmp_path, monkeypatch)
    project.plugin("zq-one")
    project.stand(project.top)
    done = subprocess.run(
        [sys.executable, "-m", "constitution_layer_kit.installed"],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(SHARED)},
        timeout=120,
        check=False,
    )
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.splitlines()[0] == "module: zq-one"
    assert done.stdout.splitlines()[-1] == (
        "1 module(s) with a diagnosis, of 1 plugin(s) enabled for this project"
    )


def test_the_tool_names_no_module_of_the_kit() -> None:
    """A module's name reaches the tool as data alone, so neither its texts nor its code hold one."""
    source = Path(installed.__file__).read_text(encoding="utf-8")
    modules = [folder.name for folder in (SHARED.parent / "modules").iterdir() if folder.is_dir()]
    assert modules
    assert [name for name in [*modules, "const-"] if name in source] == []
