"""The tool ``installed``: each enabled plugin that ships a diagnosis, by its name and its two paths. Run from
the kit's top folder with the source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

Every expected line is typed by hand: an expectation built by a text's own function hides its defect. The
project's settings and Claude Code's own folder are made up in a temporary folder, and a fake `claude` first
on PATH logs a start, so no case needs a real one and none may start one."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import threading
from collections.abc import Sequence
from pathlib import Path

import pytest
from constitution_layer_kit import installed
from constitution_layer_kit.diagnose import plugins
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
COMMAND = "python3 -m constitution_layer_kit.installed"
COULD_NOT = "BROKEN: the list of installed diagnoses could not be made — no module listed"
PASSED_OVER = (
    " other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits,"
    " '.', '_' and '-', or a file of the diagnosis cannot be reached"
)
BOTH = ("scripts/diagnose.sh", "skills/diagnose/SKILL.md")
SETTINGS, LOCAL = ".claude/settings.json", ".claude/settings.local.json"
RECORD = "claude/plugins/installed_plugins.json"  # Claude Code's own list, below the folder of the case
MARKETS = {
    "own": {"source": {"source": "file", "path": "./.claude-plugin/dev.json"}},
}


def closing(count: str, enabled: int) -> str:
    return f"{count} with a diagnosis, of {enabled} plugin(s) that this project's settings enable"


def lines_of(name: str, root: object) -> list[str]:
    return [
        f"module: {name}",
        f"  entry: {root}/scripts/diagnose.sh",
        f"  skill: {root}/skills/diagnose/SKILL.md",
    ]


def unread(file: str) -> list[str]:
    return [
        f"BROKEN: {file} cannot be read as a JSON object, and it says which plugins this project loads — fix:"
        f" repair that file, or the right to read it, then run {COMMAND} again",
        COULD_NOT,
    ]


class Project:
    """A project with a file marketplace of its own, the folder of Claude Code beside it, and a log that an
    entry or a `claude` would write if it were started."""

    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch, repository: bool = True) -> None:
        self.folder, self.patch = folder.resolve(), monkeypatch
        self.top = self.folder / "project"
        (self.top / "below").mkdir(parents=True)
        if repository:
            subprocess.run(["git", "init", "-q", str(self.top)], check=True)
        self.started = self.folder / "started.log"
        self.log = f"echo started >> {shlex.quote(str(self.started))}\n"
        self.switched: dict[str, object] = {}
        self.market: list[dict[str, object]] = []
        self.records: dict[str, object] = {}
        (self.folder / "fake-bin").mkdir()
        fake_program(self.folder / "fake-bin" / "claude", self.log)
        monkeypatch.setenv("PATH", f"{self.folder / 'fake-bin'}{os.pathsep}{os.environ.get('PATH', '')}")
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(self.folder / "claude"))

    def _made(self, root: Path, files: Sequence[str]) -> Path:
        """One plugin at `root` that ships `files`."""
        for file in files:
            self.write(root / file, self.log)
        self.write(root / ".claude-plugin/plugin.json", json.dumps({"name": "made-up"}))
        return root

    def own(self, name: str, files: Sequence[str] = BOTH, on: object = True) -> Path:
        """A plugin of the project's file marketplace; returns its folder in the project."""
        place = f"tools/{len(self.market)}"
        self.market.append({"name": name, "source": f"./{place}"})
        self.switched[f"{name}@own"] = on
        return self._made(self.top / place, files)

    def installed(self, name: str, project: Path, files: Sequence[str] = BOTH) -> Path:
        """A plugin of a marketplace elsewhere, installed for the folder `project`; returns its folder."""
        root = self._made(self.folder / "cache" / name, files)
        self.records[f"{name}@far"] = [
            {"scope": "project", "projectPath": str(project), "installPath": str(root)}
        ]
        self.switched[f"{name}@far"] = True
        return root

    @staticmethod
    def write(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def stand(self, where: Path) -> None:
        """Writes the settings, the marketplace and Claude Code's list; `where` is the current folder."""
        held = {"enabledPlugins": self.switched, "extraKnownMarketplaces": MARKETS}
        self.write(self.top / SETTINGS, json.dumps(held))
        self.write(self.top / ".claude-plugin/dev.json", json.dumps({"plugins": self.market}))
        self.write(self.folder / RECORD, json.dumps({"plugins": self.records}))
        self.patch.chdir(where)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Project:
    return Project(tmp_path, monkeypatch)


def said(capsys: pytest.CaptureFixture[str], code: int = 0) -> list[str]:
    """What a run prints, on standard output where it ends well and on standard error where it does not."""
    assert installed.main([]) == code
    printed = capsys.readouterr()
    shown, empty = (printed.out, printed.err) if code == 0 else (printed.err, printed.out)
    assert empty == ""
    return shown.splitlines()


def test_each_plugin_that_ships_both_files_is_listed_with_its_paths(
    project: Project, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    second, first = project.own("zq-second"), project.own("aq-first")  # enabled out of order
    third = project.installed("zq-third", project.top)
    project.own("zq-no-entry", ["skills/diagnose/SKILL.md"])
    project.own("zq-no-skill", ["scripts/diagnose.sh"])
    hollow = project.own("zq-hollow", ["scripts/diagnose.sh"])
    (hollow / "skills" / "diagnose" / "SKILL.md").mkdir(parents=True)  # a folder is no skill file
    project.own("zq-off", on=False)
    project.own("zq-off-here")
    project.write(project.top / LOCAL, json.dumps({"enabledPlugins": {"zq-off-here@own": False}}))
    project.stand(project.top / "below")
    data = project.folder / "data"
    data.mkdir()
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    before = sorted(project.folder.rglob("*"))
    assert said(capsys) == [
        *lines_of("aq-first", first),
        *lines_of("zq-second", second),
        *lines_of("zq-third", third),
        closing("3 module(s)", 6),
    ]
    assert not project.started.exists()  # neither an entry nor claude was started
    assert sorted(project.folder.rglob("*")) == before  # and nothing was written, no log either


def test_in_a_worktree_the_plugins_are_the_worktrees_own_and_the_main_checkouts_installs(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    """A file marketplace is read in the worktree itself; an install made in the main checkout is the
    project's there too."""
    project.own("zq-own")
    far = project.installed("zq-far", project.top)
    project.stand(project.top)
    tree = project.folder / "tree"
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null"]
    for call in (["add", "-A"], ["commit", "-qm", "all"], ["worktree", "add", "-q", str(tree)]):
        subprocess.run([*git, *call], cwd=project.top, check=True)
    project.patch.chdir(tree)
    assert said(capsys) == [
        *lines_of("zq-far", far),
        *lines_of("zq-own", tree / "tools/0"),
        closing("2 module(s)", 2),
    ]


def test_a_plugin_whose_name_is_not_plain_is_counted_and_never_printed(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = "a" * 64
    root = project.own(plain)
    for name in ("zq\x1b[31m", "zq\nmodule: zq", "zq b", "zq" + "a" * 63):
        project.own(name)
    project.switched["zq missing@own"] = True  # neither is one that stands nowhere
    project.stand(project.top)
    shown = said(capsys)
    assert shown == [*lines_of(plain, root), f"{closing('1 module(s)', 6)}; 5{PASSED_OVER}"]
    assert "zq" not in "".join(shown)


def test_an_enabled_plugin_that_stands_nowhere_is_told(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project.own("zq-here")
    project.installed("zq-elsewhere", project.folder / "another")  # installed for another project alone
    (project.own("zq-torn") / ".claude-plugin/plugin.json").write_text("{,}")  # a copy, and no manifest
    project.switched["aq-gone@own"] = True
    project.stand(project.top)
    tail = (
        "is not looked at: this project's settings enable it, and no copy of it with a manifest that can"
        " be read was found, in the project or in Claude Code's own list of installed plugins"
    )
    assert said(capsys) == [
        *lines_of("zq-here", root),
        f"note: aq-gone {tail}",
        f"note: zq-elsewhere {tail}",
        f"note: zq-torn {tail}",
        closing("1 module(s)", 4),
    ]


@pytest.mark.parametrize("file", BOTH)
@pytest.mark.parametrize(("target", "count"), [("file", 1), ("nothing", 0), ("folder", 0)])
def test_a_link_counts_as_what_it_leads_to(
    target: str, count: int, file: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project.own("zq-linked")
    (root / file).rename(root / "file")
    (root / "folder").mkdir()
    (root / file).symlink_to(root / target)
    project.stand(project.top)
    assert said(capsys) == (
        [*lines_of("zq-linked", root), closing("1 module(s)", 1)] if count else [closing("no module", 1)]
    )


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
@pytest.mark.parametrize("shut", ["scripts", "skills"])
def test_a_plugin_whose_files_cannot_be_reached_is_counted(
    shut: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = project.own("zq-shut") / shut
    project.stand(project.top)
    folder.chmod(0)
    try:
        shown = said(capsys)
    finally:
        folder.chmod(0o755)
    assert shown == [f"{closing('no module', 1)}; 1{PASSED_OVER}"]


def test_a_path_never_breaks_its_line(project: Project, capsys: pytest.CaptureFixture[str]) -> None:
    root = project.installed("zq-moved", project.top)
    odd = root.with_name("a\nmodule: b\x1b[31m")
    root.rename(odd)
    project.records["zq-moved@far"] = [{"scope": "user", "installPath": str(odd)}]
    project.stand(project.top)
    shown = f"{root.parent}/a\\nmodule: b\\x1b[31m"
    assert said(capsys) == [*lines_of("zq-moved", shown), closing("1 module(s)", 1)]


def test_no_plugin_at_all_is_said(project: Project, capsys: pytest.CaptureFixture[str]) -> None:
    project.patch.chdir(project.top)  # no settings and no list
    assert said(capsys) == [closing("no module", 0)]
    project.stand(project.top)  # both there, and empty
    assert said(capsys) == [closing("no module", 0)]


def test_in_a_folder_of_no_repository_the_current_folder_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project = Project(tmp_path, monkeypatch, repository=False)
    root = project.own("zq-one")
    project.stand(project.top)
    assert said(capsys) == [*lines_of("zq-one", root), closing("1 module(s)", 1)]
    monkeypatch.chdir(project.top / "below")
    assert said(capsys) == [closing("no module", 0)]


@pytest.mark.parametrize("text", ["{,}", "[]"])
@pytest.mark.parametrize("name", [SETTINGS, LOCAL, RECORD])
def test_a_file_that_cannot_be_read_is_a_could_not_run(
    name: str, text: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    project.installed("zq-far", project.top)
    project.stand(project.top)
    file = project.folder / RECORD if name == RECORD else project.top / name
    project.write(file, text)
    assert said(capsys, 1) == unread(str(file) if name == RECORD else name)


@pytest.mark.parametrize("name", [SETTINGS, LOCAL, RECORD])
def test_a_folder_in_the_place_of_such_a_file_is_a_could_not_run(
    name: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    project.installed("zq-far", project.top)
    project.stand(project.top)
    file = project.folder / RECORD if name == RECORD else project.top / name
    file.unlink(missing_ok=True)
    file.mkdir()
    assert said(capsys, 1) == unread(str(file) if name == RECORD else name)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
@pytest.mark.parametrize("quiet", [False, True], ids=["this Python", "an is_file that swallows errors"])
def test_settings_out_of_reach_are_a_could_not_run_and_told_to_a_run(
    quiet: bool, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    """From Python 3.14 on, `Path.is_file` calls a file absent where the system refuses to look; the second
    case gives this Python that `is_file`, so the behaviour is held whichever one runs."""
    project.own("zq-one")
    project.stand(project.top)
    if quiet:
        project.patch.setattr(Path, "is_file", lambda path, **_: os.path.isfile(path))
    shut = project.top / ".claude"
    shut.chmod(0)
    try:
        shown = said(capsys, 1)
        found = plugins.loaded(project.top, project.top, [project.top], project.folder / "claude")
    finally:
        shut.chmod(0o755)
    assert shown == unread(SETTINGS)
    assert found.missing == tuple(
        f"what `{name}` sets: the file could not be read as settings" for name in (SETTINGS, LOCAL)
    )


@pytest.mark.parametrize("name", [SETTINGS, LOCAL])
def test_a_pipe_in_the_place_of_a_settings_file_is_never_opened(
    name: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    project.stand(project.top)
    pipe = project.top / name
    pipe.unlink(missing_ok=True)
    os.mkfifo(pipe)

    def let_go() -> None:  # a tool that waits on the pipe is red after five seconds, not endless
        writer = os.open(pipe, os.O_RDWR)
        pipe.unlink()  # so a second read meets no pipe
        os.close(writer)

    ended = threading.Timer(5, let_go)
    ended.start()
    try:
        assert said(capsys, 1) == unread(name)
    finally:
        ended.cancel()


# no file system takes either: Python refuses them before it asks the system
IMPOSSIBLE = pytest.mark.parametrize("path", ["a\0b", "a\ud800b"], ids=["null character", "lone surrogate"])


def _with_impossible_paths(project: Project, path: str) -> None:
    """Three enabled plugins: of a marketplace file, of a marketplace folder and of an installed copy, each
    at a path that cannot be."""
    markets = {kind: {"source": {"source": kind, "path": path}} for kind in ("file", "directory")}
    held = dict.fromkeys(("zq-a@file", "zq-b@directory", "zq-c@far"), True)
    settings = {"enabledPlugins": held, "extraKnownMarketplaces": markets}
    install = {"scope": "user", "installPath": f"{project.folder}/{path}"}
    project.write(project.top / SETTINGS, json.dumps(settings))
    project.write(project.folder / RECORD, json.dumps({"plugins": {"zq-c@far": [install]}}))
    project.patch.chdir(project.top)


@IMPOSSIBLE
def test_a_plugin_at_a_path_that_cannot_be_is_told_as_not_found(
    path: str, project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    _with_impossible_paths(project, path)
    *notes, last = said(capsys)
    assert [note.partition(" is not looked at: ")[0] for note in notes] == [
        "note: zq-a",
        "note: zq-b",
        "note: zq-c",
    ]
    assert last == closing("no module", 3)


@IMPOSSIBLE
def test_a_run_is_told_of_a_plugin_at_a_path_that_cannot_be(path: str, project: Project) -> None:
    _with_impossible_paths(project, path)
    found = plugins.loaded(project.top, project.top, [project.top], project.folder / "claude")
    assert found.plugins == ()
    assert found.missing == tuple(
        f"the plugin `{key}`: the project enables it, and no copy of it was found"
        for key in ("zq-a@file", "zq-b@directory", "zq-c@far")
    )


def test_a_list_that_no_plugin_needs_may_be_broken(
    project: Project, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project.own("zq-one")
    project.stand(project.top)
    project.write(project.folder / RECORD, "{,}")
    assert said(capsys) == [*lines_of("zq-one", root), closing("1 module(s)", 1)]


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--all", "-h"]])
def test_help(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert installed.main(argv) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"usage: {COMMAND} [--help]",
        "  lists each plugin that this project's settings enable and that ships a diagnosis: its name, the"
        " path of its entry and the path of its skill file, one line each; a closing line counts them",
        "  it starts no entry and writes nothing; it reads the project's Claude Code settings and Claude"
        " Code's own list of installed plugins",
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


def test_it_runs_as_a_module(project: Project) -> None:
    project.own("zq-one")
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
    assert done.stdout.splitlines()[-1] == closing("1 module(s)", 1)


def test_the_tool_names_no_module_of_the_kit() -> None:
    """A module's name reaches the tool as data alone, so neither its texts nor its code hold one."""
    source = Path(installed.__file__).read_text(encoding="utf-8")
    modules = [folder.name for folder in (SHARED.parent / "modules").iterdir() if folder.is_dir()]
    assert modules
    assert [name for name in [*modules, "const-"] if name in source] == []
