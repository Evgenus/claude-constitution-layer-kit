"""The tool ``counts``: it prints a plugin's report line only where the whole line has a known form, and
withholds every other line, counted by kind. Run from the kit's top folder with the source first on the
path, never the installed package: ``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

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
from constitution_layer_kit.feedback import counts, plugins
from constitution_layer_kit.feedback.__main__ import main
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
ENTRY = "python3 -m constitution_layer_kit.feedback"
REAL_RUN = subprocess.run

# The lines of known form the report of const-sample prints, each printed back unchanged.
GOOD = (
    "EFFECT: const-sample: 4 rule(s) over 3 session(s) since 2026-12-01, 0 transcript line(s) unread",
    "EFFECT: const-sample: 1 rule(s) over 0 session(s), 12 transcript line(s) unread",
    "  S1 (pattern): 4 moment(s): 2 applied, 1 bypassed, 1 missed — B1 1, B4 1",
    "  S1.a (pattern): 0 moment(s): 0 applied, 0 bypassed, 0 missed",
    "  S2 (reader): 5 moment(s), not judged — run again with --reader to judge them",
    "  S3 (reader): 2 moment(s) without a verdict — the reader gave no outcome: its answer named none, or"
    " claude failed or ran out of time",
    "BROKEN: the report could not run — no rule counted",
)
# Lines that carry a marker of project text, each to be withheld: the kinds a report prints, and lines
# that imitate a kept form with the marker where a name, a key, the window or the tail stands.
BAD_DISAGREE = (
    "DISAGREE: const-sample: the log names '/Users/ZQ01/work/plan.md' in session s1 at 2026-12-01T10:00:00Z,"
    " and no run of the module's hooks in that session's transcript examined it — the transcript's count"
    " stands"
)
BAD_BROKEN = "BROKEN: const-sample: --transcripts '/home/ZQ02/sessions' is no folder — fix: name the folder"
BAD_NOTE = "note: const-sample: S9: the history of ZQ03-dials.yaml could not be read in full (exit 128)"
BAD_OTHER = (
    "the project ZQ04 is about payments",
    "EFFECT: acme/ZQ05: 1 rule(s) over 1 session(s), 0 transcript line(s) unread",
    "EFFECT: acme ZQ06: 1 rule(s) over 1 session(s), 0 transcript line(s) unread",
    "EFFECT: 'ZQ07': 1 rule(s) over 1 session(s), 0 transcript line(s) unread",
    "  ZQ08\tS1 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed",
    "  ZQ09é (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed",
    "  S1 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed ZQ10",
    "EFFECT: const-sample: 1 rule(s) over 1 session(s) since ZQ11, 0 transcript line(s) unread",
    "  S1 (pattern): 1 moment(s): 0 applied, 1 bypassed, 0 missed — B1 1 ZQ12",
    "  docs/ZQ13.md (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed",
    "  S1 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed\rZQ14",
    "  S1 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed — ZQ15 1",
    "BROKEN: the report could not run — no rule counted ZQ16",
    # The headline of another module: a known form, printed by a report that is not that module's.
    "EFFECT: const-quiet: 1 rule(s) over 0 session(s), 12 transcript line(s) unread",
)
NOT_UTF8 = b"\xff\xfe ZQ17 bytes no UTF-8 decoder takes\n"
ON_STDERR = "ZQ18 a line on standard error"
MARKERS = [f"ZQ{n:02d}" for n in range(1, 19)]
QUIET = "EFFECT: const-quiet: 1 rule(s) over 0 session(s), 12 transcript line(s) unread"
HEADLINE_2_OF_4 = (
    "COUNTS: 2 plugin(s) taken — enabled for this project, shipping an effect report — of 4 enabled"
)
UNNAMED = (
    " other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits,"
    " '.', '_' and '-', or, with no prefix given, the effect report cannot be reached"
)
TOP_UNREAD = (
    "BROKEN: counts: the repository's top folder cannot be read — fix: outside this session, a person makes"
    " git rev-parse --show-toplevel answer in this folder, with each folder from here up to the"
    " repository's top folder, and each .git entry in them, readable for this user, and git's own setup"
    f" sound; then run {ENTRY} counts again"
)
NO_SH = (
    "BROKEN: counts: sh, the POSIX shell that starts each plugin's scripts, could not be started — fix:"
    f" outside this session, a person puts sh on PATH for this user; then run {ENTRY} counts again"
)
COULD_NOT = "BROKEN: the feedback tool counts could not run — nothing was done; the line above says why"
LIST_FIX = (
    "fix: outside this session, make claude plugin list --json run in this project's folder, then run"
    f" {ENTRY} counts again"
)
PREFIX_FIX = (
    "is no name prefix — fix: write the start of the plugins' names in ASCII letters, digits, '.', '_' and"
    " '-' alone, with no part after '@'"
)
WHY = ", since a line of no known form could hold project text"


def fake_claude(folder: Path, body: str) -> dict[str, str]:
    """The environment that puts a fake `claude` first on PATH, as the shared items' own does: CI has none."""
    where = folder / "fake-bin"
    where.mkdir()
    fake_program(where / "claude", body)
    return {"PATH": where.as_posix() + os.pathsep + os.environ.get("PATH", "")}


def _repository(tmp_path: Path) -> Path:
    top = tmp_path / "project"
    top.mkdir()
    REAL_RUN(["git", "init", "-q", str(top)], check=True)
    return top.resolve()


def _plugin(folder: Path, name: str) -> Path:
    root = folder / name
    root.mkdir(parents=True)
    return root


def _report(root: Path, lines: bytes, code: int, log: Path) -> None:
    """A fake effect report: it logs its arguments, prints `lines` on stdout, a line on stderr, and exits."""
    scripts = root / "scripts"
    scripts.mkdir()
    (root / "said").write_bytes(lines)
    (scripts / "effect-report.sh").write_text(
        f'printf "%s\\n" "$*" >> {shlex.quote(str(log))}\n'
        f"cat {shlex.quote(str(root / 'said'))}\n"
        f"printf '%s\\n' {shlex.quote(ON_STDERR)} >&2\n"
        f"exit {code}\n",
        encoding="utf-8",
    )


def _list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, top: Path, roots: Sequence[tuple[str, Path]]
) -> None:
    """A fake `claude` that lists the plugins `roots` as enabled for the project at `top`, and one plugin
    enabled for another project, which no tool may start."""
    listed = [{"id": i, "enabled": True, "installPath": str(r), "projectPath": str(top)} for i, r in roots]
    listed.append({"id": "const-off@m", "enabled": False, "installPath": str(tmp_path), "scope": "user"})
    listed.append(
        {"id": "const-else@m", "enabled": True, "installPath": str(tmp_path), "projectPath": str(tmp_path)}
    )
    body = (
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {shlex.quote(json.dumps(listed))}\n'
    )
    monkeypatch.setenv("PATH", fake_claude(tmp_path, body)["PATH"])
    monkeypatch.chdir(top)


def _sample(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """Four enabled plugins: one whose report prints every good and bad line and exits 3, one whose report
    prints its own headline, one with no report, and one whose report's entry is a folder, which is never
    started and never taken. Returns the project and the log of the reports' arguments."""
    top, log = _repository(tmp_path), tmp_path / "arguments.log"
    folder = tmp_path / "plugins"
    sample, quiet, plain, hollow = (_plugin(folder, n) for n in ("sample", "quiet", "plain", "hollow"))
    said = [*GOOD[:3], BAD_DISAGREE, BAD_BROKEN, *GOOD[3:], BAD_NOTE, *BAD_OTHER]
    _report(sample, ("\n".join(said) + "\n").encode("utf-8") + NOT_UTF8, 3, log)
    _report(quiet, (QUIET + "\n").encode("utf-8"), 0, log)
    (hollow / "scripts" / "effect-report.sh").mkdir(parents=True)
    _list(
        tmp_path,
        monkeypatch,
        top,
        [
            ("const-sample@m", sample),
            ("const-quiet@m", quiet),
            ("const-plain@m", plain),
            ("const-hollow@m", hollow),
        ],
    )
    return top, log


def test_counts_prints_only_lines_of_known_form_and_no_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, log = _sample(tmp_path, monkeypatch)
    folder = tmp_path / "transcripts"
    folder.mkdir()
    started: list[str] = []

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":
            started.append(Path(argv[1]).parent.parent.name)
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["counts", "--since", "2026-12-01", f"--transcripts={folder}"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        HEADLINE_2_OF_4,
        QUIET,
        f"withheld: const-quiet: 1 line(s) of the kind other{WHY}",
        *GOOD,
        "  S1 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed",  # the part before the carriage return
        f"withheld: const-sample: 1 line(s) of the kind DISAGREE{WHY}",
        f"withheld: const-sample: 2 line(s) of the kind BROKEN{WHY}",
        f"withheld: const-sample: 1 line(s) of the kind note{WHY}",
        f"withheld: const-sample: 15 line(s) of the kind other{WHY}",
        "note: the effect report of const-sample exited 3; a line that says why, if it printed one, is"
        " withheld, since no known form holds one",
    ]
    for marker in MARKERS:
        assert marker not in printed.out, marker
    assert "hollow" not in printed.out
    assert started == ["quiet", "sample"]  # the plugin whose entry is a folder is never started
    assert log.read_text(encoding="utf-8").splitlines() == [f"--since 2026-12-01 --transcripts {folder}"] * 2


def test_a_failed_report_whose_only_line_is_the_closing_line_is_said_true(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log = _repository(tmp_path), tmp_path / "arguments.log"
    alone = _plugin(tmp_path / "plugins", "alone")
    _report(alone, (GOOD[-1] + "\n").encode("utf-8"), 1, log)
    (alone / "scripts" / "effect-report.sh").write_text(f"printf '%s\\n' {shlex.quote(GOOD[-1])}\nexit 1\n")
    _list(tmp_path, monkeypatch, top, [("const-alone@m", alone)])
    assert main(["counts"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "COUNTS: 1 plugin(s) taken — enabled for this project, shipping an effect report — of 1 enabled",
        GOOD[-1],
        "note: the effect report of const-alone exited 1; a line that says why, if it printed one, is"
        " withheld, since no known form holds one",
    ]


def test_the_known_forms_are_matched_whole_never_by_their_start() -> None:
    for line in GOOD:
        assert counts.kept(line, "const-sample"), line
    for line in (
        BAD_DISAGREE,
        BAD_BROKEN,
        BAD_NOTE,
        *BAD_OTHER,
        GOOD[0] + " ",
        " " + GOOD[0],
        GOOD[2] + "\n",
    ):
        assert not counts.kept(line, "const-sample"), line


KEY_64, KEY_65 = "S" + "1" * 63, "S" + "1" * 64


@pytest.mark.parametrize(
    ("line", "module", "kept"),
    [
        # the module a headline names is the plugin whose report printed it, and no other
        ("EFFECT: x_2.y-z: 1 rule(s) over 0 session(s), 0 transcript line(s) unread", "x_2.y-z", True),
        ("EFFECT: x_2.y-z: 1 rule(s) over 0 session(s), 0 transcript line(s) unread", "x_2.y", False),
        ("EFFECT: x_2.y: 1 rule(s) over 0 session(s), 0 transcript line(s) unread", "x_2.y-z", False),
        (
            "EFFECT: const-quiet: 1 rule(s) over 0 session(s), 0 transcript line(s) unread",
            "const-sample",
            False,
        ),
        # a rule key of at most 64 characters, a number of at most 9 digits
        (f"  {KEY_64} (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed", "m", True),
        (f"  {KEY_65} (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed", "m", False),
        (f"  {KEY_65} (reader): 5 moment(s), not judged — run again with --reader to judge them", "m", False),
        ("  S1 (pattern): 999999999 moment(s): 1 applied, 0 bypassed, 0 missed", "m", True),
        ("  S1 (pattern): 1000000000 moment(s): 1 applied, 0 bypassed, 0 missed", "m", False),
        ("  S1 (pattern): 1 moment(s): 0 applied, 1 bypassed, 0 missed — B1 999999999", "m", True),
        ("  S1 (pattern): 1 moment(s): 0 applied, 1 bypassed, 0 missed — B1 1000000000", "m", False),
        ("EFFECT: m: 1 rule(s) over 0 session(s), 1234567890 transcript line(s) unread", "m", False),
        ("EFFECT: m: 123456789 rule(s) over 0 session(s), 0 transcript line(s) unread", "m", True),
    ],
)
def test_a_kept_line_names_its_own_module_and_short_keys_and_numbers(
    line: str, module: str, kept: bool
) -> None:
    assert counts.kept(line, module) is kept


def test_a_headline_of_another_module_is_withheld(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log = _repository(tmp_path), tmp_path / "arguments.log"
    own = "EFFECT: x_2.y-z: 1 rule(s) over 0 session(s), 0 transcript line(s) unread"
    other = "EFFECT: zqother: 1 rule(s) over 0 session(s), 0 transcript line(s) unread"
    named = _plugin(tmp_path / "plugins", "named")
    _report(named, f"{own}\n{other}\n".encode(), 0, log)
    _list(tmp_path, monkeypatch, top, [("x_2.y-z@m", named)])
    assert main(["counts"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "COUNTS: 1 plugin(s) taken — enabled for this project, shipping an effect report — of 1 enabled",
        own,
        f"withheld: x_2.y-z: 2 line(s) of the kind other{WHY}",  # the other module's headline and stderr
    ]
    assert "zq" not in out


def test_a_report_without_flags_is_started_without_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, log = _sample(tmp_path, monkeypatch)
    assert main(["counts"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == HEADLINE_2_OF_4
    assert log.read_text(encoding="utf-8").splitlines() == ["", ""]


def test_a_report_that_runs_out_of_time_is_said_and_its_lines_withheld(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _sample(tmp_path, monkeypatch)

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":
            raise subprocess.TimeoutExpired(argv, 3600.0, output=f"{GOOD[2]}\nZQ19 then cut\n".encode())
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["counts"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        HEADLINE_2_OF_4,
        GOOD[2],
        f"withheld: const-quiet: 1 line(s) of the kind other{WHY}",
        "note: the effect report of const-quiet gave no answer within 3600 seconds; it was stopped, and the"
        " lines it printed before are counted above",
        GOOD[2],
        f"withheld: const-sample: 1 line(s) of the kind other{WHY}",
        "note: the effect report of const-sample gave no answer within 3600 seconds; it was stopped, and the"
        " lines it printed before are counted above",
    ]
    assert "ZQ19" not in out


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
@pytest.mark.parametrize(
    ("argv", "said"),
    [
        # with a prefix, an unreached plugin of that prefix is named: the prefix shows it is one asked for
        (
            ["--plugins", "const-"],
            [
                "COUNTS: 0 plugin(s) taken — enabled for this project, shipping an effect report, named with"
                " the prefix const- — of 1 enabled",
                "note: the effect report of const-shut cannot be reached (EACCES); it was not run",
            ],
        ),
        # without one, nothing shows it is a plugin of the kit: it is counted, never named
        (
            [],
            [
                "COUNTS: 0 plugin(s) taken — enabled for this project, shipping an effect report — of 1"
                f" enabled; 1{UNNAMED}",
            ],
        ),
    ],
)
def test_a_report_nobody_can_reach_is_said_never_passed_over(
    argv: list[str],
    said: list[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    top, log = _repository(tmp_path), tmp_path / "arguments.log"
    shut = _plugin(tmp_path / "plugins", "shut")
    _report(shut, b"", 0, log)
    _list(tmp_path, monkeypatch, top, [("const-shut@m", shut)])
    (shut / "scripts").chmod(0)
    try:
        assert main(["counts", *argv]) == 0
    finally:
        (shut / "scripts").chmod(0o755)
    assert capsys.readouterr().out.splitlines() == said
    assert not log.exists()


def test_the_reason_of_an_unreached_entry_is_the_error_s_symbolic_name() -> None:
    """The notes K29, K36 and K37 name the error by its symbol, never by the system's words, which `check`
    could find as a project's top-level name such as `denied`; an error with no symbol by its type."""
    assert plugins.error_name(PermissionError(errno.EACCES, os.strerror(errno.EACCES))) == "EACCES"
    assert plugins.error_name(OSError("no number")) == "OSError"
    assert plugins.error_name(OSError(987654, "no such number")) == "OSError"


NAME_64 = "const-" + "a" * 58
BAD_NAMES = (
    "const-zq\x1b[31m",  # an escape character
    "const-zq\tb",  # a tab
    "const-zq\u2028b",  # a line separator
    "const-zq b",  # a space
    "const-zq" + "a" * 292,  # 300 characters
    NAME_64 + "z",  # 65 characters
)


@pytest.mark.parametrize("argv", [[], ["--plugins", "const-"]])
def test_a_plugin_whose_name_is_not_plain_is_never_started_nor_named(
    argv: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log, bad_log = _repository(tmp_path), tmp_path / "arguments.log", tmp_path / "bad.log"
    folder = tmp_path / "plugins"
    longest = _plugin(folder, "longest")
    _report(longest, b"", 0, log)
    roots = [(f"{NAME_64}@m", longest)]
    for n, name in enumerate(BAD_NAMES):
        root = _plugin(folder, f"bad{n}")
        _report(root, b"", 0, bad_log)
        roots.append((f"{name}@m", root))
    _list(tmp_path, monkeypatch, top, roots)
    assert main(["counts", *argv]) == 0
    printed = capsys.readouterr()
    named = ", named with the prefix const-" if argv else ""
    assert printed.out.splitlines() == [
        f"COUNTS: 1 plugin(s) taken — enabled for this project, shipping an effect report{named} — of 7"
        f" enabled; 6{UNNAMED}",
        f"withheld: {NAME_64}: 1 line(s) of the kind other{WHY}",
    ]
    assert printed.err == ""
    assert "zq" not in printed.out
    assert not bad_log.exists()
    assert log.read_text(encoding="utf-8").splitlines() == [""]


@pytest.mark.skipif(
    os.geteuid() == 0, reason="root searches a folder of mode 0, so the case cannot be made for it"
)
def test_a_transcripts_folder_behind_a_folder_nobody_may_search_is_no_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shut = tmp_path / "zqshut"
    (shut / "inner").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    shut.chmod(0)
    try:
        code = main(["counts", "--transcripts", str(shut / "inner")])
    finally:
        shut.chmod(0o755)
    assert code == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        "BROKEN: counts: the value of --transcripts is no folder — fix: name the folder that holds this"
        " project's session transcripts, the *.jsonl files",
        COULD_NOT,
    ]
    assert "zq" not in printed.err


@pytest.mark.skipif(
    os.geteuid() == 0, reason="root reads a .git of mode 0, so the case cannot be made for it"
)
def test_a_top_folder_that_cannot_be_read_names_no_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top = _repository(tmp_path)
    below = top / "zqhidden"
    (below / ".git").mkdir(parents=True)
    (below / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    monkeypatch.setenv("PATH", fake_claude(tmp_path, "exit 1\n")["PATH"])
    monkeypatch.chdir(below)
    (below / ".git").chmod(0)
    try:
        code = main(["counts"])
    finally:
        (below / ".git").chmod(0o755)
    printed = capsys.readouterr()
    assert (code, printed.out) == (1, "")
    assert printed.err.splitlines() == [TOP_UNREAD, COULD_NOT]
    assert "zqhidden" not in printed.out + printed.err
    assert str(tmp_path) not in printed.out + printed.err


def test_a_missing_sh_is_a_could_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _sample(tmp_path, monkeypatch)

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":  # what the system raises where no sh stands on PATH
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), "sh")
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["counts"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [NO_SH, COULD_NOT]


def test_a_plugin_list_that_cannot_be_read_is_a_could_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top = _repository(tmp_path)
    monkeypatch.setenv("PATH", fake_claude(tmp_path, "exit 1\n")["PATH"])
    monkeypatch.chdir(top)
    assert main(["counts"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == (
        f"BROKEN: counts: the plugin list could not be read (JSONDecodeError) — {LIST_FIX}\n"
        "BROKEN: the feedback tool counts could not run — nothing was done; the line above says why\n"
    )


@pytest.mark.parametrize("tool", ["counts", "gates"])
def test_a_plugin_list_error_s_message_is_not_printed(
    tool: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The list fails with an error whose message names a path: the detail is the error's type alone."""
    top = _repository(tmp_path)
    monkeypatch.chdir(top)
    marker = os.path.join(os.sep, "zqmarker", "claude")  # short, so that no cut at 80 characters hides it

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "claude":  # what the system raises where a folder on the way may not be searched
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), marker)
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)
    assert main([tool]) == 1
    printed = capsys.readouterr()
    assert "zqmarker" not in printed.out + printed.err, printed.err
    assert printed.out == ""
    assert printed.err == (
        f"BROKEN: {tool}: the plugin list could not be read (PermissionError) — fix: outside this session,"
        f" make claude plugin list --json run in this project's folder, then run {ENTRY} {tool} again\n"
        f"BROKEN: the feedback tool {tool} could not run — nothing was done; the line above says why\n"
    )


REFUSED = (
    "cannot use the argument '{0}': it is no flag of counts, a flag without its value, or a flag given twice"
    f" — fix: run {ENTRY} counts [--since <YYYY-MM-DD>] [--transcripts <dir>] [--plugins <prefix>], or"
    f" {ENTRY} counts --help"
)


@pytest.mark.parametrize(
    ("argv", "first"),
    [
        (["--reader"], "BROKEN: counts " + REFUSED.format("--reader")),
        (["--since"], "BROKEN: counts " + REFUSED.format("--since")),
        (["--since", "--transcripts", "x"], "BROKEN: counts " + REFUSED.format("--since")),
        (["--since=2026-12-01", "--since", "2026-12-02"], "BROKEN: counts " + REFUSED.format("--since")),
        (["extra"], "BROKEN: counts " + REFUSED.format("extra")),
        (
            ["--since", "2026-13-45"],
            "BROKEN: counts: --since '2026-13-45' is no date — fix: write the date as YYYY-MM-DD, a day the"
            " calendar has, such as 2026-12-01",
        ),
        (
            ["--since=1.12.2026"],
            "BROKEN: counts: --since '1.12.2026' is no date — fix: write the date as YYYY-MM-DD, a day the"
            " calendar has, such as 2026-12-01",
        ),
        (
            ["--transcripts", "no-such-folder"],
            "BROKEN: counts: the value of --transcripts is no folder — fix: name the folder that holds this"
            " project's session transcripts, the *.jsonl files",
        ),
        (["--plugins"], "BROKEN: counts " + REFUSED.format("--plugins")),
        (["--plugins", "a/b"], f"BROKEN: counts: --plugins 'a/b' {PREFIX_FIX}"),
        (["--plugins=a b"], f"BROKEN: counts: --plugins 'a b' {PREFIX_FIX}"),
        (["--plugins="], f"BROKEN: counts: --plugins '' {PREFIX_FIX}"),
        (["--plugins", "const-x@m"], f"BROKEN: counts: --plugins 'const-x@m' {PREFIX_FIX}"),
        (["--plugins", "é"], f"BROKEN: counts: --plugins 'é' {PREFIX_FIX}"),
    ],
)
def test_an_argument_counts_cannot_use_is_a_could_not_run_never_exit_2(
    argv: list[str],
    first: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["counts", *argv]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        first,
        "BROKEN: the feedback tool counts could not run — nothing was done; the line above says why",
    ]


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--since", "2026-12-01", "--help"]])
def test_counts_help(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["counts", *argv]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"usage: {ENTRY} counts [--since <YYYY-MM-DD>] [--transcripts <dir>] [--plugins <prefix>] [--help]",
        "  starts the effect report of every enabled plugin that ships one, and prints only its lines of a"
        " known form, which hold a module's name, rule keys and numbers alone",
        "  --since        count only what stands on that day or later",
        "  --transcripts  a folder of session transcripts, for the sessions whose transcript no log names",
        "  --plugins      take only the plugins whose name starts with this prefix",
    ]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
def test_with_a_prefix_a_plugin_of_another_is_never_started_nor_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log, other_log = _repository(tmp_path), tmp_path / "arguments.log", tmp_path / "other.log"
    folder = tmp_path / "plugins"
    sample, other, shut = _plugin(folder, "sample"), _plugin(folder, "other"), _plugin(folder, "shut")
    _report(sample, (GOOD[0] + "\n").encode("utf-8"), 0, log)
    _report(
        other,
        b"EFFECT: zqother: 1 rule(s) over 1 session(s), 0 transcript line(s) unread\nZQ20\n",
        4,
        other_log,
    )
    _report(shut, b"", 0, other_log)
    _list(
        tmp_path,
        monkeypatch,
        top,
        [("const-sample@m", sample), ("zqother-tool@m", other), ("zqshut@m", shut)],
    )
    shut_scripts = shut / "scripts"
    shut_scripts.chmod(0)  # an entry nobody can reach, of another prefix: not even that is said
    try:
        assert main(["counts", "--plugins", "const-"]) == 0
    finally:
        shut_scripts.chmod(0o755)
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        "COUNTS: 1 plugin(s) taken — enabled for this project, shipping an effect report, named with the"
        " prefix const- — of 3 enabled",
        GOOD[0],
        f"withheld: const-sample: 1 line(s) of the kind other{WHY}",
    ]
    for word in ("zq", "ZQ"):
        assert word not in printed.out
    assert not other_log.exists()
    assert log.read_text(encoding="utf-8").splitlines() == [""]


def test_counts_runs_through_the_entry_as_a_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    top, _ = _sample(tmp_path, monkeypatch)
    env = {**os.environ, "PYTHONPATH": str(SHARED)}
    done = REAL_RUN(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "counts"],
        capture_output=True,
        text=True,
        env=env,
        cwd=top,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[:4] == [
        HEADLINE_2_OF_4,
        QUIET,
        f"withheld: const-quiet: 1 line(s) of the kind other{WHY}",
        GOOD[0],
    ]
    for marker in MARKERS:
        assert marker not in done.stdout + done.stderr, marker
