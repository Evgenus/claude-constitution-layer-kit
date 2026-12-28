"""The tool ``gates``: every check of each plugin it takes, started with --scan, shown by its exit code and
its counts of lines alone, never a line it printed. Run from the kit's top folder with the source first on
the path, never the installed package: ``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

Every expected line is typed by hand: an expectation built by a text's own function hides its defect."""

from __future__ import annotations

import errno
import json
import os
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest
from constitution_layer_kit.feedback.__main__ import main
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
ENTRY = "python3 -m constitution_layer_kit.feedback"
REAL_RUN = subprocess.run
MARKERS = [f"ZQ{n:02d}" for n in range(1, 14)]
TAKEN = "enabled for this project, shipping an effect report"
TAIL = "each run with --scan, no finding is shown"
ALPHA = "const-first check-alpha.sh: exit 0; lines: RED 0, note 0, BROKEN 0, other 2"
ZETA = "const-first check-zeta.sh: exit 2; lines: RED 2, note 1, BROKEN 0, other 3"
MID = "const-second check-mid.sh: exit 1; lines: RED 0, note 0, BROKEN 3, other 0"
OTHER = "zqother-x check-z.sh: exit 2; lines: RED 1, note 0, BROKEN 0, other 0"
UNNAMED = (
    " other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits,"
    " '.', '_' and '-', or, with no prefix given, the effect report cannot be reached"
)
UNSTARTED = (
    " check(s) not started and not named, since the file name is not check-, then ASCII letters, digits,"
    " '.', '_' and '-', then .sh, at most 64 characters in all"
)
TOP_UNREAD = (
    "BROKEN: gates: the repository's top folder cannot be read — fix: outside this session, a person makes"
    " git rev-parse --show-toplevel answer in this folder, with each folder from here up to the"
    " repository's top folder, and each .git entry in them, readable for this user, and git's own setup"
    f" sound; then run {ENTRY} gates again"
)
NO_SH = (
    "BROKEN: gates: sh, the POSIX shell that starts each plugin's scripts, could not be started — fix:"
    f" outside this session, a person puts sh on PATH for this user; then run {ENTRY} gates again"
)
COULD_NOT = "BROKEN: the feedback tool gates could not run — nothing was done; the line above says why"


def fake_claude(folder: Path, body: str) -> dict[str, str]:
    """The environment that puts a fake `claude` first on PATH, as the shared items' own does: CI has none."""
    where = folder / "fake-bin"
    where.mkdir()
    fake_program(where / "claude", body)
    return {"PATH": where.as_posix() + os.pathsep + os.environ.get("PATH", "")}


def _check(scripts: Path, name: str, lines: Sequence[str], code: int, log: Path) -> None:
    """A fake check: it logs its name, its arguments, its folder and its data directory, prints `lines`,
    the last one on standard error, and exits `code`."""
    scripts.mkdir(parents=True, exist_ok=True)
    said = scripts / f"{name}.said"
    said.write_text("".join(line + "\n" for line in lines[:-1]), encoding="utf-8")
    (scripts / name).write_text(
        f'printf "%s|%s|%s|%s\\n" {shlex.quote(name)} "$*" "$(pwd -P)" "$CLAUDE_PLUGIN_DATA"'
        f" >> {shlex.quote(str(log))}\n"
        f"cat {shlex.quote(str(said))}\n"
        f"printf '%s\\n' {shlex.quote(lines[-1])} >&2\n"
        f"exit {code}\n",
        encoding="utf-8",
    )


def _entry(root: Path) -> None:
    """The effect report's entry, which makes a plugin one the tools take; it is never started here."""
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "effect-report.sh").write_text("exit 9\n", encoding="utf-8")


def _project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    """A project with six enabled plugins: one with two checks and files that are no check, one with one
    check, one with no scripts folder, one with a check and no effect report's entry, one with a check and
    an effect report's entry that is a folder, and one of another prefix with a check. Returns the project,
    the checks' log and the plugins' folder."""
    top = tmp_path / "project"
    top.mkdir()
    REAL_RUN(["git", "init", "-q", str(top)], check=True)
    top = top.resolve()
    (top / "below").mkdir()
    log, folder = tmp_path / "checks.log", tmp_path / "plugins"
    first, second, bare = folder / "first", folder / "second", folder / "bare"
    noentry, hollow, other = folder / "noentry", folder / "hollow", folder / "other"
    bare.mkdir(parents=True)
    zeta = [
        "RED: docs/ZQ01.md: the envelope names no type",
        "  why: ZQ02 a governed document says what it is",
        "RED docs/ZQ03.md",
        "",
        "note: ZQ04 two files were skipped",
        "  fix: ZQ05",
        "count: 9 file(s) checked ZQ06",
    ]
    _check(first / "scripts", "check-zeta.sh", zeta, 2, log)
    _check(first / "scripts", "check-alpha.sh", ["all clean ZQ07", "GREEN ZQ08"], 0, log)
    _entry(first)
    (first / "scripts" / "check-folder.sh").mkdir()
    _check(
        second / "scripts",
        "check-mid.sh",
        ["BROKEN: ZQ09 the dials file", "  BROKEN ZQ10", "BROKEN ZQ11"],
        1,
        log,
    )
    _entry(second)
    _check(noentry / "scripts", "check-never.sh", ["RED: ZQ12 a scan nobody showed to be read-only"], 2, log)
    _check(hollow / "scripts", "check-hollow.sh", ["RED: ZQ12 an entry that is a folder"], 2, log)
    (hollow / "scripts" / "effect-report.sh").mkdir()
    _check(other / "scripts", "check-z.sh", ["RED: ZQ13 another prefix"], 2, log)
    _entry(other)
    roots = [
        ("const-first@m", first),
        ("const-second@m", second),
        ("const-bare@m", bare),
        ("const-noentry@m", noentry),
        ("const-hollow@m", hollow),
        ("zqother-x@m", other),
    ]
    listed = [{"id": i, "enabled": True, "installPath": str(r), "projectPath": str(top)} for i, r in roots]
    body = (
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {shlex.quote(json.dumps(listed))}\n'
    )
    monkeypatch.setenv("PATH", fake_claude(tmp_path, body)["PATH"])
    monkeypatch.chdir(top / "below")
    return top, log, folder


def _names(log: Path) -> list[str]:
    return [line.split("|")[0] for line in log.read_text(encoding="utf-8").splitlines()]


def test_gates_prints_each_check_by_its_counts_and_no_line_of_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log, _ = _project(tmp_path, monkeypatch)
    assert main(["gates"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        f"GATES: 4 check(s) of 3 plugin(s) taken — {TAKEN} — of 6 enabled; {TAIL}",
        ALPHA,
        ZETA,
        MID,
        OTHER,
    ]
    for marker in MARKERS:
        assert marker not in printed.out, marker
    assert "hollow" not in printed.out  # the plugin whose entry is a folder: never taken, its check never run
    runs = [line.split("|") for line in log.read_text(encoding="utf-8").splitlines()]
    assert [(name, argv, where) for name, argv, where, _ in runs] == [
        ("check-alpha.sh", "--scan", str(top)),
        ("check-zeta.sh", "--scan", str(top)),
        ("check-mid.sh", "--scan", str(top)),
        ("check-z.sh", "--scan", str(top)),
    ]
    data = [Path(folder) for *_, folder in runs]
    assert len(set(data)) == 4
    for folder in data:
        assert folder.is_absolute(), folder
        assert not folder.exists(), folder  # made for the run and removed after it
        assert top not in folder.resolve().parents


def test_with_a_prefix_a_plugin_of_another_is_never_started_nor_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, log, _ = _project(tmp_path, monkeypatch)
    assert main(["gates", "--plugins=const-"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        f"GATES: 3 check(s) of 2 plugin(s) taken — {TAKEN}, named with the prefix const- — of 6 enabled;"
        f" {TAIL}",
        ALPHA,
        ZETA,
        MID,
    ]
    for word in ("zq", "ZQ"):
        assert word not in printed.out
    assert _names(log) == ["check-alpha.sh", "check-zeta.sh", "check-mid.sh"]


def test_a_check_that_runs_out_of_time_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _project(tmp_path, monkeypatch)
    seen: list[float] = []

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":
            seen.append(float(str(kwargs["timeout"])))
            raise subprocess.TimeoutExpired(argv, 300.0, output=b"RED: ZQ01 cut\n")
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["gates"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        f"GATES: 4 check(s) of 3 plugin(s) taken — {TAKEN} — of 6 enabled; {TAIL}",
        "const-first check-alpha.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
        "const-first check-zeta.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
        "const-second check-mid.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
        "zqother-x check-z.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
    ]
    assert seen == [300.0, 300.0, 300.0, 300.0]
    assert "ZQ01" not in out


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
@pytest.mark.parametrize(
    ("mode", "argv", "said"),
    [
        # without a prefix, nothing shows that a plugin whose entry cannot be reached is one of the kit:
        # it is counted, never named
        (
            0,
            [],
            [f"GATES: 3 check(s) of 2 plugin(s) taken — {TAKEN} — of 6 enabled; {TAIL}; 1{UNNAMED}"],
        ),
        # with one, the prefix shows it is one asked for
        (
            0,
            ["--plugins", "const-"],
            [
                f"GATES: 2 check(s) of 1 plugin(s) taken — {TAKEN}, named with the prefix const- — of 6"
                f" enabled; {TAIL}",
                "note: the effect report of const-second cannot be reached (EACCES); the plugin is not taken,"
                " and its checks were not run",
            ],
        ),
        (
            0o111,
            [],
            [
                f"GATES: 3 check(s) of 3 plugin(s) taken — {TAKEN} — of 6 enabled; {TAIL}",
                "note: the scripts folder of const-second cannot be read (EACCES); its checks were not run",
            ],
        ),
    ],
)
def test_a_scripts_folder_nobody_can_read_is_said_never_passed_over(
    mode: int,
    argv: list[str],
    said: list[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, log, folder = _project(tmp_path, monkeypatch)
    shut = folder / "second" / "scripts"
    shut.chmod(mode)
    try:
        assert main(["gates", *argv]) == 0
    finally:
        shut.chmod(0o755)
    other = [] if argv else [OTHER]
    assert capsys.readouterr().out.splitlines() == [*said, ALPHA, ZETA, *other]
    assert _names(log) == ["check-alpha.sh", "check-zeta.sh"] + (["check-z.sh"] if other else [])


NAME_64 = "const-" + "a" * 58
BAD_NAMES = (
    "const-zq\x1b[31m",  # an escape character
    "const-zq\tb",  # a tab
    "const-zq\u2028b",  # a line separator
    "const-zq b",  # a space
    "const-zq" + "a" * 292,  # 300 characters
    NAME_64 + "z",  # 65 characters
)


def test_a_plugin_whose_name_is_not_plain_is_never_started_nor_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top = tmp_path / "project"
    top.mkdir()
    REAL_RUN(["git", "init", "-q", str(top)], check=True)
    log, folder = tmp_path / "checks.log", tmp_path / "plugins"
    roots: list[tuple[str, Path]] = []
    for n, name in enumerate((NAME_64, *BAD_NAMES)):
        _check(folder / f"p{n}" / "scripts", f"check-p{n}.sh", ["fine"], 0, log)
        _entry(folder / f"p{n}")
        roots.append((f"{name}@m", folder / f"p{n}"))
    listed = [{"id": i, "enabled": True, "installPath": str(r), "projectPath": str(top)} for i, r in roots]
    body = (
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {shlex.quote(json.dumps(listed))}\n'
    )
    monkeypatch.setenv("PATH", fake_claude(tmp_path, body)["PATH"])
    monkeypatch.chdir(top)
    assert main(["gates"]) == 0
    printed = capsys.readouterr()
    assert printed.out.splitlines() == [
        f"GATES: 1 check(s) of 1 plugin(s) taken — {TAKEN} — of 7 enabled; {TAIL}; 6{UNNAMED}",
        f"{NAME_64} check-p0.sh: exit 0; lines: RED 0, note 0, BROKEN 0, other 1",
    ]
    assert "zq" not in printed.out
    assert _names(log) == ["check-p0.sh"]


CHECK_64 = "check-" + "a" * 55 + ".sh"
BAD_CHECKS = (
    "check-zq\x1b[31m.sh",  # an escape character
    "check-zq\tb.sh",  # a tab
    "check-zq\u2028b.sh",  # a line separator
    "check-zq b.sh",  # a space
    # 200 characters: a file name of 300 is more than the file systems in use take, 255 bytes
    "check-zq" + "a" * 189 + ".sh",
    "check-" + "a" * 56 + ".sh",  # 65 characters
)


def test_a_check_whose_file_name_is_not_plain_is_never_started_nor_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, log, folder = _project(tmp_path, monkeypatch)
    for name in (CHECK_64, *BAD_CHECKS):
        _check(folder / "second" / "scripts", name, ["fine"], 0, log)
    assert main(["gates", "--plugins", "const-"]) == 0
    printed = capsys.readouterr()
    assert printed.out.splitlines() == [
        f"GATES: 4 check(s) of 2 plugin(s) taken — {TAKEN}, named with the prefix const- — of 6 enabled;"
        f" {TAIL}; 6{UNSTARTED}",
        ALPHA,
        ZETA,
        f"const-second {CHECK_64}: exit 0; lines: RED 0, note 0, BROKEN 0, other 1",
        MID,
    ]
    assert "zq" not in printed.out
    assert _names(log) == ["check-alpha.sh", "check-zeta.sh", CHECK_64, "check-mid.sh"]


@pytest.mark.skipif(
    os.geteuid() == 0, reason="root reads a .git of mode 0, so the case cannot be made for it"
)
def test_a_top_folder_that_cannot_be_read_names_no_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log, _ = _project(tmp_path, monkeypatch)
    below = top / "zqhidden"
    (below / ".git").mkdir(parents=True)
    (below / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    monkeypatch.chdir(below)
    (below / ".git").chmod(0)
    try:
        code = main(["gates"])
    finally:
        (below / ".git").chmod(0o755)
    printed = capsys.readouterr()
    assert (code, printed.out) == (1, "")
    assert printed.err.splitlines() == [TOP_UNREAD, COULD_NOT]
    assert "zqhidden" not in printed.out + printed.err
    assert str(tmp_path) not in printed.out + printed.err
    assert not log.exists()


def test_a_missing_sh_is_a_could_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _project(tmp_path, monkeypatch)

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":  # what the system raises where no sh stands on PATH
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), "sh")
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["gates"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [NO_SH, COULD_NOT]


def test_a_plugin_list_that_cannot_be_read_is_a_could_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PATH", fake_claude(tmp_path, "printf 'not json\\n'\n")["PATH"])
    monkeypatch.chdir(tmp_path)
    assert main(["gates"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == (
        "BROKEN: gates: the plugin list could not be read (JSONDecodeError) — fix: outside this session,"
        f" make claude plugin list --json run in this project's folder, then run {ENTRY} gates again\n"
        "BROKEN: the feedback tool gates could not run — nothing was done; the line above says why\n"
    )


def _refused(argument: str) -> str:
    return (
        f"BROKEN: gates cannot use the argument '{argument}': it is no flag of gates, a flag without its"
        f" value, or a flag given twice — fix: run {ENTRY} gates [--plugins <prefix>], or {ENTRY} gates"
        " --help"
    )


PREFIX_FIX = (
    "is no name prefix — fix: write the start of the plugins' names in ASCII letters, digits, '.', '_' and"
    " '-' alone, with no part after '@'"
)


@pytest.mark.parametrize(
    ("argv", "first"),
    [
        (["--scan"], _refused("--scan")),
        (["x", "--help"], _refused("x")),
        (["--plugins"], _refused("--plugins")),
        (["--plugins", "--help"], _refused("--plugins")),
        (["--plugins=a", "--plugins=b"], _refused("--plugins=b")),
        (["--plugins", "a/b"], f"BROKEN: gates: --plugins 'a/b' {PREFIX_FIX}"),
        (["--plugins", "a\tb"], f"BROKEN: gates: --plugins 'a\tb' {PREFIX_FIX}"),
        (["--plugins=x@m"], f"BROKEN: gates: --plugins 'x@m' {PREFIX_FIX}"),
    ],
)
def test_an_argument_gates_cannot_use_is_a_could_not_run_never_exit_2(
    argv: list[str],
    first: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["gates", *argv]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        first,
        "BROKEN: the feedback tool gates could not run — nothing was done; the line above says why",
    ]


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--plugins", "const-", "-h"]])
def test_gates_help(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["gates", *argv]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"usage: {ENTRY} gates [--plugins <prefix>] [--help]",
        "  starts every check-*.sh of each enabled plugin that ships an effect report, with --scan in the"
        " repository's top folder, and prints per check its exit code and the count of its lines by their"
        " first word, never a line",
        "  --plugins  take only the plugins whose name starts with this prefix",
    ]


def test_gates_runs_through_the_entry_as_a_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    top, _, _ = _project(tmp_path, monkeypatch)
    done = REAL_RUN(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "gates"],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(SHARED)},
        cwd=top,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[1:] == [ALPHA, ZETA, MID, OTHER]
    for marker in MARKERS:
        assert marker not in done.stdout + done.stderr, marker


@pytest.mark.parametrize("hooked", [False, True], ids=["plain", "under GIT_DIR"])
@pytest.mark.parametrize(("stands", "installed"), [("tree", "main"), ("main", "tree")])
def test_a_plugin_installed_for_another_work_tree_of_the_repository_is_taken(
    stands: str,
    installed: str,
    hooked: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The plugin list ties a project-scope install to the folder it was made in, and a linked work tree of
    the project is the project. `gates` takes a plugin installed for the main checkout when run in a linked
    work tree, and one installed for the linked work tree when run in the main checkout. It starts the check
    in the top folder of the work tree it runs in. A plugin installed for another repository is not taken,
    and its check is never started, also where GIT_DIR names this repository, as git sets it for a commit
    hook."""
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    places = {"main": tmp_path / "project", "other": tmp_path / "other", "tree": tmp_path / "tree"}
    for name in ("main", "other"):
        places[name].mkdir()
        REAL_RUN(["git", "init", "-q", str(places[name])], check=True, env=env)
    author = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    REAL_RUN(
        ["git", *author, "commit", "-q", "--allow-empty", "-m", "first"],
        cwd=places["main"],
        check=True,
        env=env,
    )
    REAL_RUN(
        ["git", "worktree", "add", "-q", "-b", "side", str(places["tree"])],
        cwd=places["main"],
        check=True,
        env=env,
    )
    log, folder = tmp_path / "checks.log", tmp_path / "plugins"
    here, elsewhere = folder / "here", folder / "elsewhere"
    _check(here / "scripts", "check-here.sh", ["GREEN: all clean"], 0, log)
    _entry(here)
    _check(elsewhere / "scripts", "check-else.sh", ["RED: ZQ14 another repository"], 2, log)
    _entry(elsewhere)
    listed = [
        {
            "id": "const-here@m",
            "enabled": True,
            "installPath": str(here),
            "projectPath": str(places[installed]),
        },
        {
            "id": "const-else@m",
            "enabled": True,
            "installPath": str(elsewhere),
            "projectPath": str(places["other"]),
        },
    ]
    body = (
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {shlex.quote(json.dumps(listed))}\n'
    )
    monkeypatch.setenv("PATH", fake_claude(tmp_path, body)["PATH"])
    monkeypatch.chdir(places[stands])
    if hooked:
        asked = REAL_RUN(
            ["git", "rev-parse", "--absolute-git-dir"], capture_output=True, text=True, check=True
        )
        monkeypatch.setenv("GIT_DIR", asked.stdout.strip())
    assert main(["gates"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines()[0] == (
        "GATES: 1 check(s) of 1 plugin(s) taken — enabled for this project, shipping an effect report — of 1"
        " enabled; each run with --scan, no finding is shown"
    )
    started = log.read_text(encoding="utf-8").splitlines()
    top = str(places[stands].resolve())
    assert [entry.split("|")[:3] for entry in started] == [["check-here.sh", "--scan", top]]
