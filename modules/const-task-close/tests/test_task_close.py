"""Fixtures of const-task-close: `python3 -m pytest tests` from the module's folder.

Needs git, Python 3.12+, pytest, and the libraries in the plugin's requirements file. Every item
has a stable number: this module's own items from 1, the items every gate shares from 101.

The fixture consumer is the shared one, its branch renamed to main so that the trunk dial's
default applies; its three policies matter to nothing here, since this gate reads only its own
dials. The gate is driven by Stop, which names no file: `gate_on` turns the Write the shared
items hand it into the tree the hook passes — everything committed — or blocks — one untracked
file — and the items about a written file are skipped, their numbers kept free. The scan's
cases make their own commits, branches and merges with git.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import messages as shared
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Finding
from constitution_layer_kit.testing.acceptance import broken_first_line, expect, failure_of, item
from constitution_layer_kit.testing.consumer import Consumer
from constitution_layer_kit.testing.harness import (
    SIGNER,
    Edit,
    Harness,
    Result,
    Write,
    fake_signer,
    stop_json,
)
from constitution_layer_kit.testing.items import (
    EntryFile,
    PatternDial,
    Subject,
    fake_claude,
    git_patch,
    tr_line,
    tr_turn,
)
from task_close_gate import dials, messages, start
from task_close_gate.model import Declaration, Pair

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"

IDENTITY = start.GATE  # declared for the whole session by conftest; the expected messages read it
H = Harness(SCRIPTS, "check-task-close.sh", "check-task-close.py", start.GATE.namespace)
NS = start.GATE.namespace
KEY = "No-Doc-Impact"
# F10, the line after a red's count line, typed by hand: the hook's skill, then the scan's
POINTER_HOOK = (
    "const-task-close: load the skill const-task-close:commit-before-edit before you fix this"
    " — it teaches the rule and the fix\n"
)
POINTER_SCAN = (
    "const-task-close: load the skill const-task-close:close-task before you fix this"
    " — it teaches the rule and the fix\n"
)
# the pointer line of the session start, typed by hand; its size in characters is stated in MODULE.md
SKILL_POINTER = (
    "const-task-close (advisory): before the first edit of any change, such as a rename, a refactor or"
    " an edit of more than one file, and when a change is done, load the skill"
    " const-task-close:commit-before-edit; when a task, a branch or a pull request is finished,"
    " merged or handed off, load the skill const-task-close:close-task."
)
CORE = {"name": "core", "code": ["src/**"], "docs": ["docs/core.md"]}
PAIR = Pair("core", ("src/**",), ("docs/core.md",))
GIT_ENV = {
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "LC_ALL": "C",
}
VALID = Write("docs/notes/kept.md", "# kept\n")  # committed by gate_on: a clean tree
RED = Write("scratch.txt", "scratch\n")  # left untracked by gate_on: a dirty tree
RED_LINES = ["?? scratch.txt"]


# ------------------------------------------------------------------ helpers


def git(root: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        input=stdin,
        text=True,
        capture_output=True,
        check=False,
        env={**os.environ, **GIT_ENV},
    )


def dials_text(patch: Mapping[str, object] | None = None) -> str:
    dials: dict[str, object] = {**Consumer(Path()).dials, NS: {}, **(patch or {})}
    return yaml.safe_dump(dials, sort_keys=False, allow_unicode=True)


def own(**dials: object) -> dict[str, object]:
    return {NS: {**dials}}


def with_map(*pairs: object, **more: object) -> dict[str, object]:
    return own(coverage=list(pairs) if pairs else [CORE], **more)


def repo(
    patch: Mapping[str, object] | None = None,
    raw: str | None = None,
    files: Mapping[str, str] | None = None,
    parent: Path | None = None,
    ref_format: str | None = None,
) -> Consumer:
    """A consumer on branch main with the dials and the map's documents committed; with a parent, the
    repository lives in the folder WEIRD_DIR below it; with a ref_format, "files" or "reftable", the
    repository is created with that ref store named, whatever git defaults to."""
    named = {"GIT_DEFAULT_REF_FORMAT": ref_format} if ref_format else {}
    os.environ.update(named)  # the one `git init` of Consumer.build reads it; git before 2.45 ignores it
    try:
        consumer = H.fresh_consumer() if parent is None else Consumer(parent / WEIRD_DIR).build()
    finally:
        for key in named:
            del os.environ[key]
    git(consumer.root, "branch", "-M", "main")
    consumer.write("constitution.yaml", raw if raw is not None else dials_text(patch))
    for rel, text in {"docs/core.md": "# core\n", "src/a.py": "x = 1\n", **(files or {})}.items():
        consumer.write(rel, text)
    commit(consumer.root, "setup")
    return consumer


def commit(
    root: Path, message: str, files: Mapping[str, str] | None = None, remove: Sequence[str] = ()
) -> str:
    """Writes, removes, stages everything and commits with the message as given — trailers and
    all; returns the short hash."""
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for rel in remove:
        (root / rel).unlink()
    git(root, "add", "-A")
    done = git(root, "commit", "-q", "--allow-empty", "-F", "-", stdin=message)
    assert done.returncode == 0, done.stderr
    return git(root, "rev-parse", "--short", "HEAD").stdout.strip()


def branch(root: Path, name: str = "work/x") -> None:
    assert git(root, "checkout", "-q", "-b", name).returncode == 0


def checkout(root: Path, name: str) -> None:
    assert git(root, "checkout", "-q", name).returncode == 0


def merge(root: Path, name: str = "work/x", into: str = "main") -> str:
    checkout(root, into)
    done = git(root, "merge", "-q", "--no-ff", name, "-m", f"Work: {name}")
    assert done.returncode == 0, done.stderr
    return git(root, "rev-parse", "--short", "HEAD").stdout.strip()


def short(root: Path, ref: str = "HEAD") -> str:
    return git(root, "rev-parse", "--short", ref).stdout.strip()


def scan(root: Path, *args: str, env: Mapping[str, str] | None = None) -> Result:
    return H.run_gate("", args=["--scan", str(root), *args], env=dict(env) if env else None)


def hook(root: Path, active: bool = False, env: Mapping[str, str] | None = None) -> Result:
    return H.run_gate(stop_json(root, active), env=dict(env) if env else None)


def trailer(pair: str = "core", reason: str = "a helper only, the page describes the interface") -> str:
    return f"{KEY}: {pair} — {reason}"


def t2(touched: Sequence[str] = ("src/a.py",), pair: Pair = PAIR) -> Finding:
    return messages.t2_not_updated(pair, list(touched), KEY)


def declared(where: str, pair: str, reason: str) -> Declaration:
    return Declaration(where, f"{pair} — {reason}", pair, reason)


def broken(result: Result, line: str) -> None:
    broken_first_line(result, line)
    evidence = f"exit 1, first stderr line: {line}"
    counted = shared.c11_broken_count() in result.stderr
    assert counted, f"no count line after: {evidence}"


def has_line(result: Result, line: str, code: int = 0) -> None:
    """The run exited `code` and printed `line` on stdout as a line of its own: a prefix or a cut does not
    pass, as it would in a substring match."""
    said = f"wanted exit {code} and the line {line!r}; got exit {result.code}: {result.stdout}{result.stderr}"
    assert result.code == code and line in result.stdout.splitlines(), said


# the module's own configuration failures, typed by hand: the dials' C5 lines, one pair's fix whole

DIAL = "BROKEN: constitution.yaml: const-task-close."
PAIR_FIX = (
    " — fix: write the pair as {name: <kebab>, code: [<gitignore patterns of the code it describes>],"
    " docs: [<paths of the documents that describe it>]}"
)
# the C12 of a trunk found nowhere, typed whole in its two halves: the pointer half shows the trunk and the
# remote as echoed values are shown, the fix half, a command to type, holds them whole, escaped
NO_TRUNK_SAYS = "BROKEN: the trunk '{trunk}' is neither a local branch nor {remote}/{trunk} in {root}"
NO_TRUNK_FIX = (
    " — fix: fetch it (git fetch {fetch_remote} {fetch_trunk}), set const-task-close.trunk to the branch"
    " changes land on and const-task-close.trunk_remote to the remote that holds it, or run the scan with"
    " --since <ref>"
)


def no_trunk(
    root: object,
    trunk: str = "main",
    remote: str = "origin",
    fetch_trunk: str | None = None,
    fetch_remote: str | None = None,
) -> str:
    """The C12 line; the fetch command takes the values as the pointer shows them unless told they differ."""
    return NO_TRUNK_SAYS.format(trunk=trunk, remote=remote, root=root) + NO_TRUNK_FIX.format(
        fetch_trunk=fetch_trunk if fetch_trunk is not None else trunk,
        fetch_remote=fetch_remote if fetch_remote is not None else remote,
    )


UNKNOWN_DIAL_FIX = (
    " is no dial of this module — fix: a misspelt dial would be ignored in silence, so none is: write"
    " one of severity, log_dir, coverage, trunk, trunk_remote, declaration_key, working_files, accepted"
)
SHALLOW = "a shallow clone may need its history fetched (git fetch --unshallow)"
# a path or a folder name over 80 characters with a line break and a backslash: the echo rule's value
WEIRD_DIR = "w\nx\\y" + "d" * 80  # a folder name, for a root
WEIRD_DIR_SHOWN = "w\\nx\\\\y" + "d" * 80
WEIRD_DOC = "docs/w\nx\\y" + "m" * 80 + ".md"
WEIRD_DOC_SHOWN = "docs/w\\nx\\\\y" + "m" * 80 + ".md"
WEIRD_CODE = "src/w\nx\\y" + "c" * 80 + ".py"
WEIRD_CODE_SHOWN = "src/w\\nx\\\\y" + "c" * 80 + ".py"


def pair_line(position: int, detail: str) -> str:
    return f"{DIAL}coverage[{position}] {detail}{PAIR_FIX}"


# the scan's count tails, typed by hand: built by the message functions, a wrong word would pass


def tail(pairs: int, commits: int, base: str, tip: str) -> str:
    return f"{pairs} pair(s) examined over {commits} commit(s), {base}..{tip}"


def rooted(pairs: int, tip: str) -> str:
    return f"{pairs} pair(s) examined over 0 commit(s) — nothing landed before {tip}"


EMPTY = "0 pair(s) examined — coverage is empty"


def green_scan(result: Result, line: str) -> None:
    expect(result, 0, "GREEN: const-task-close: " + line, "stdout")


def red_scan(result: Result, *findings: Finding) -> None:
    """Every expected finding whole, and nothing else red: no other finding, no other count."""
    missing = [f.key for f in findings if f.render() not in result.stdout]
    count = f"RED: {len(findings)} finding(s) — "
    expected = {"RED: " + f.headline for f in findings}
    reds = [line for line in result.stdout.splitlines() if line.startswith("RED: ")]
    stray = [line for line in reds if line not in expected and not line.startswith(count)]
    counted = sum(line.startswith(count) for line in reds) == 1
    ok = result.code == 2 and not missing and not stray and counted
    assert ok, (
        f"wanted exit 2 with {missing or 'the findings'}, nothing else red, and the line {count!r} once"
        f"; got exit {result.code}: {result.stdout}{result.stderr}"
    )


# ------------------------------------------------------------------ the specification's four


@item(1, "red→green: a code-touching change without a document update is red; with the update, green")
def test_spec_update() -> None:
    """A code-touching change without a document update or a declaration is red; with the
    update, green."""
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    red_scan(scan(r.root), t2())
    commit(r.root, "the page", {"docs/core.md": "# core, updated\n"})
    green_scan(scan(r.root), tail(1, 2, short(r.root, "main"), short(r.root)))
    # the same pair written with a leading './' and a doubled slash is the same document: the shared
    # normalisation reads it as 'docs/core.md', so the update counts (read as written, it never did)
    spelt = repo(with_map({**CORE, "docs": ["./docs//core.md"]}))
    branch(spelt.root)
    commit(spelt.root, "code only", {"src/a.py": "x = 2\n"})
    commit(spelt.root, "the page", {"docs/core.md": "# core, updated\n"})
    green_scan(scan(spelt.root), tail(1, 2, short(spelt.root, "main"), short(spelt.root)))
    # the paths a finding names are the reader's to open and to update: whole, never cut, one line
    odd = repo(with_map({**CORE, "docs": [WEIRD_DOC]}), files={WEIRD_DOC: "# core\n"})
    branch(odd.root)
    commit(odd.root, "code only", {WEIRD_CODE: "x = 2\n"})
    odd_lines = scan(odd.root).stdout.splitlines()
    odd_head = (
        "RED: core: the change touches 1 path(s) this pair describes ("
        + WEIRD_CODE_SHOWN
        + ") and none of its document(s): "
        + WEIRD_DOC_SHOWN
    )
    odd_fix = "  fix: update " + WEIRD_DOC_SHOWN + " in this change, or declare no impact: add the trailer"
    assert odd_head in odd_lines and any(line.startswith(odd_fix) for line in odd_lines), (
        f"T2 names the changed path and the document whole: {odd_lines}"
    )


@item(2, "red→green: the same change, green with a no-impact trailer on a later commit of the range")
def test_spec_trailer() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    red_scan(scan(r.root), t2())
    where = "commit " + commit(r.root, "declare\n\n" + trailer())
    result = scan(r.root)
    note = messages.n2_declared(
        declared(where, "core", "a helper only, the page describes the interface"), True
    )
    green_scan(result, tail(1, 2, short(r.root, "main"), short(r.root)))
    assert note in result.stdout, result.stdout
    # the reason only points at the commit the note names: cut at 80 characters with the cut said, then
    # escaped, a backslash shown doubled; typed by hand, never built with the function under test
    odd = repo(with_map())
    branch(odd.root)
    commit(odd.root, "code only", {"src/a.py": "x = 2\n"})
    odd_where = "commit " + commit(odd.root, "declare\n\n" + trailer(reason="a\\b " + "r" * 100))
    odd_note = f"note: core: no impact declared in {odd_where}: a\\\\b " + "r" * 76 + "… [104 characters]"
    odd_result = scan(odd.root)
    assert odd_note in odd_result.stdout.splitlines(), (
        f"the note cuts the reason at 80 characters and escapes it: {odd_result.stdout}"
    )
    # a reason that ends in a capital X keeps it: the reading of git's records trims only line breaks
    ends = repo(with_map())
    branch(ends.root)
    commit(ends.root, "code only", {"src/a.py": "x = 2\n"})
    ends_where = "commit " + commit(ends.root, "declare\n\n" + trailer(reason="see X"))
    has_line(scan(ends.root), f"note: core: no impact declared in {ends_where}: see X")


@item(3, "red→green: the same change, green with the line in the body given as a file")
def test_spec_body() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    red_scan(scan(r.root), t2())
    body = H.scratch_dir() / "body.txt"
    body.write_text(
        "Title\n\nSome text.\n\n" + trailer(reason="via the description") + "\n", encoding="utf-8"
    )
    result = scan(r.root, "--body", str(body))
    green_scan(result, tail(1, 1, short(r.root, "main"), short(r.root)))
    has_line(result, "note: core: no impact declared in the body: via the description")


@item(4, "red→green: a dirty tree at turn end is red; a clean tree is silent")
def test_spec_tree() -> None:
    r = repo(own())
    r.write("scratch.txt", "x\n")
    expect(hook(r.root), 2, messages.t1_dirty_tree(RED_LINES).render(), "stderr")
    expect(hook(r.root), 2, messages.f9_count_hook(1), "stderr")
    (r.root / "scratch.txt").unlink()
    # typed by hand: the clean line is not built by the message function
    expect(hook(r.root), 0, shared.g1_green_event("the working tree examined, clean"), "stdout")
    # git quotes a path with a line break and doubles its backslash; the line is cut at 80 characters with
    # the cut said, and escaped again: it only points at what `git status` shows
    odd = repo(own())
    odd.write("w\nx\\y" + "z" * 90 + ".txt", "x\n")
    expect(
        hook(odd.root),
        2,
        'RED: the working tree is dirty at turn end — 1 path(s): ?? "w\\\\nx\\\\\\\\y'
        + "z" * 69
        + "… [106 characters]\n",
        "stderr",
    )


# ------------------------------------------------------------------ the hook


@item(5, "the second stop of a turn lets it end, saying so")
def test_second_stop() -> None:
    r = repo(own())
    r.write("scratch.txt", "x\n")
    line = shared.g1_green_event(messages.g1_second_stop(1))
    expect(hook(r.root, active=True), 0, line, "stdout")


@item(6, "severity warn: the user's notice alone, carrying the finding and the count")
def test_warn_is_notice_alone() -> None:
    r = repo(own(severity="warn"))
    r.write("scratch.txt", "x\n")
    result = hook(r.root)
    if result.code != 0:
        pytest.fail(f"exit {result.code}: {result.stderr}")
    answer = json.loads(result.stdout)
    body = "\n".join([messages.t1_dirty_tree(RED_LINES).render(), messages.f9_count_hook(1)])
    ok = answer == {"systemMessage": shared.w1_warn_stop(body)}
    assert ok, f"bad: {answer}"


@item(7, "an ignored file is not dirty; a modified tracked file is")
def test_ignored_is_clean() -> None:
    r = repo(own(), files={".gitignore": "scratch/\n"})
    r.write("scratch/x.txt", "x\n")
    expect(hook(r.root), 0, shared.g1_green_event(messages.g1_clean()), "stdout")
    commit(r.root, "tracked", {"kept.txt": "1\n"})
    (r.root / "kept.txt").write_text("2\n", encoding="utf-8")
    expect(hook(r.root), 2, messages.t1_dirty_tree([" M kept.txt"]).render(), "stderr")


@item(8, "a cwd below the root finds the repository")
def test_cwd_below_root() -> None:
    r = repo(own())
    r.write("scratch.txt", "x\n")
    result = H.run_gate(stop_json(r.root / "docs"))
    expect(result, 2, messages.t1_dirty_tree(RED_LINES).render(), "stderr")


def task(kind: str = "subagent", status: str = "running", **more: object) -> dict[str, object]:
    """One entry of the Stop event's `background_tasks`, as the platform's hooks reference shows it."""
    return {"id": "task-1", "type": kind, "status": status, "description": "work", **more}


def stop_with(root: Path, tasks: object, active: bool = False) -> str:
    """A Stop payload that carries `background_tasks`, the session's tasks still in flight."""
    return json.dumps({**json.loads(stop_json(root, active)), "background_tasks": tasks})


# typed by hand: the held line is not built by the message function
HELD_ONE = (
    "GREEN: const-task-close: the working tree examined — 1 path(s) dirty; 1 agent task(s) of this session"
    " still running, so the report waits for the first turn end with none\n"
)
HELD_THREE = HELD_ONE.replace("; 1 agent task(s)", "; 3 agent task(s)")


@item(47, "a dirty tree while the session's agents still run is held, green; with none running it is red")
def test_held_while_agents_run() -> None:
    """The Stop event lists the session's tasks still in flight. While one of them is an agent that
    runs — a subagent, a teammate, a workflow — the dirty tree may hold that agent's files, which it
    will commit itself: the report waits, under either severity, and the line says so. Everything
    else is the report as ever: no such task, a task that is no agent, an agent that no longer runs,
    a list the hook cannot read."""
    r = repo(own())
    r.write("scratch.txt", "x\n")
    for kind in ("subagent", "teammate", "workflow"):
        held = H.run_gate(stop_with(r.root, [task(kind)]))
        assert (held.code, held.stdout, held.stderr) == (0, HELD_ONE, ""), f"{kind}: {held}"
    shell = task("shell", command="sleep 40")
    several = [task(agent_type="implementer"), shell, task("teammate"), task("workflow")]
    counted = H.run_gate(stop_with(r.root, several))
    assert (counted.code, counted.stdout, counted.stderr) == (0, HELD_THREE, ""), f"three agents: {counted}"
    red = messages.t1_dirty_tree(RED_LINES).render()
    reported: dict[str, object] = {
        "an empty list": [],
        "a shell task alone": [task("shell", command="sleep 40")],
        "a monitor alone": [task("monitor")],
        "a subagent that no longer runs": [task(status="completed")],
        "a subagent with no status": [{"id": "task-1", "type": "subagent"}],
        "a list that is no list": "subagent",
        "an entry that is no object": ["subagent"],
        "a type that is no text": [task(kind=None)],  # type: ignore[arg-type]
        "a type that is a list": [{**task(), "type": ["subagent"]}],
        "a type that is an object": [{**task(), "type": {"name": "subagent"}}],
        "a status that is a list": [{**task(), "status": ["running"]}],
    }
    for name, tasks in reported.items():
        result = H.run_gate(stop_with(r.root, tasks))
        assert result.code == 2 and red in result.stderr, f"{name}: {result}"
    # an event without the list, as a platform that sends none writes it
    expect(hook(r.root), 2, red, "stderr")
    # the second stop of a turn keeps its own line, agents or not
    second = H.run_gate(stop_with(r.root, [task()], active=True))
    expect(second, 0, shared.g1_green_event(messages.g1_second_stop(1)), "stdout")
    # under warn the user's notice waits too: the same green line, and no JSON
    quiet = repo(own(severity="warn"))
    quiet.write("scratch.txt", "x\n")
    warned = H.run_gate(stop_with(quiet.root, [task()]))
    assert (warned.code, warned.stdout, warned.stderr) == (0, HELD_ONE, ""), f"warn: {warned}"
    # a clean tree is clean, whoever runs
    (r.root / "scratch.txt").unlink()
    expect(H.run_gate(stop_with(r.root, [task()])), 0, shared.g1_green_event(messages.g1_clean()), "stdout")


@item(9, "a tool event is a configuration failure: the gate is wired to Stop")
def test_tool_event_is_not_wired() -> None:
    r = repo(own())
    event = json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": "x.md"},
            "cwd": str(r.root),
        }
    )
    fix = (
        " — fix: wire the gate to Stop, as the plugin's hooks file does; to check a change by hand run it"
        " with --scan [<dir>] [--since <ref> | --change <commit>] [--body <file>]"
    )
    # a name holding a line break stays on one line, the break shown escaped, typed by hand
    odd = event.replace("PreToolUse", "Pre\\nTool")
    broken(
        H.run_gate(event),
        "BROKEN: hook input names the event 'PreToolUse', which this gate is not wired to" + fix,
    )
    broken(
        H.run_gate(odd),
        "BROKEN: hook input names the event 'Pre\\nTool', which this gate is not wired to" + fix,
    )


@item(35, "the hook validates the dials too, trunk_remote among them")
def test_hook_validates_dials() -> None:
    """The hook validates the dials too: an unknown dial and a bad `trunk_remote` are C5, a good
    `trunk_remote` passes; the C12 and C5 lines typed by hand."""
    r = repo(own(coverag=[]))
    bad = repo(own(trunk_remote="-x"))
    good = hook(repo(own(trunk_remote="upstream")).root)
    broken(hook(r.root), DIAL + "coverag" + UNKNOWN_DIAL_FIX)
    broken(hook(bad.root), TRUNK_REMOTE)
    assert good.code == 0 and not good.stderr, (
        f"a good trunk_remote in the hook: exit {good.code}: {good.stderr}"
    )


@item(95, "the gate knows the dial `accepted` and takes any value of it, at a turn end and in the scan")
def test_gate_takes_any_accepted() -> None:
    """The behaviours a project means are for the module's diagnosis to judge. A wrong entry never stops the
    gate: each value below gives the hook its red of a dirty tree, then its green, and the scan its green."""
    entry = {"scenario": "TC-3", "seen": "LEFT", "reason": "we mean it"}
    values: list[object] = [
        None,
        [],
        [entry],
        [entry, entry],
        [{**entry, "scenario": "x"}],
        ["x", None, {1: 2}],
    ]
    for value in [*values, {"a": 1}, entry, "x", "", 0, 3.5, True, [[["x"]]]]:
        r = repo(with_map(accepted=value))
        r.write("scratch.txt", "x\n")
        expect(hook(r.root), 2, messages.t1_dirty_tree(RED_LINES).render(), "stderr")
        (r.root / "scratch.txt").unlink()
        expect(hook(r.root), 0, shared.g1_green_event(messages.g1_clean()), "stdout")
        expect(scan(r.root), 0, "GREEN: const-task-close: 1 pair(s) examined over ", "stdout")


# ------------------------------------------------------------------ the scan's range


@item(
    10,
    "the trunk dial names the base, the fresher of a local and a tracked trunk, tracked on the remote the"
    " trunk_remote dial names; an unknown trunk or remote is a configuration failure",
)
def test_trunk_dial() -> None:
    """The trunk as the fresher of a local and a tracked one: the tracked one alone, a stale local
    one, a local one ahead, the two split, the two equal, and an ancestry git cannot answer (a fake git fails
    `merge-base --is-ancestor`); and a detached HEAD at either tip, the local one ahead too, or cut from
    one. The remote the `trunk_remote` dial names: a clone made with `-o upstream`, with the dial and
    without; a fork whose `origin` is stale and `upstream` fresh, read both ways; a stale local trunk
    through the dial; a remote named `a/b`; one git does not know; a remote of 90 characters and a trunk of
    90 characters with a backslash, cut in the pointer and whole in the fetch command; a remote with a
    backslash, which git refuses as a name. Each C12 text typed by hand."""
    r = repo(with_map(trunk="trunk"))
    git(r.root, "branch", "-M", "trunk")
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    red_scan(scan(r.root), t2())
    r2 = repo(with_map(trunk="nowhere"))
    branch(r2.root)
    broken(scan(r2.root), no_trunk(r2.root, trunk="nowhere"))
    r3 = repo(with_map(trunk="no\nwhere"))
    branch(r3.root)
    broken(  # a line break in the dial's value stays on one line, shown escaped, typed by hand
        scan(r3.root), no_trunk(r3.root, trunk="no\\nwhere")
    )
    parent = H.scratch_dir()  # a root of over 80 characters, a break and a backslash: whole
    r4 = repo(with_map(trunk="nowhere"), parent=parent)
    branch(r4.root)
    broken(
        scan(r4.root),
        no_trunk(f"{parent}/{WEIRD_DIR_SHOWN}", trunk="nowhere"),
    )
    fresher_trunk()


def clone_of(upstream: Path, remote: str = "origin") -> Path:
    """A clone of the repository, its remote named as asked — `origin` unless git is told otherwise — in
    a fresh folder."""
    clone = H.scratch_dir() / "clone"
    done = git(upstream, "clone", "-q", "-o", remote, str(upstream), str(clone))
    assert done.returncode == 0, done.stderr
    return clone


def landed_upstream(remote: str = "origin", **dials: object) -> Path:
    """A clone whose local main is stale: the upstream repository has two more commits, fetched and not
    merged — `landed code` touches code alone, `landed readme` a README alone. The clone's main has
    `older code` at its tip, a code-only commit too, pushed before the clone was made. Its remote has
    the name asked, and the dials, those of this module, are the upstream's, which the clone carries."""
    up = repo(with_map(**dials))
    commit(up.root, "older code", {"src/a.py": "x = 2\n"})
    clone = clone_of(up.root, remote)
    commit(up.root, "landed code", {"src/a.py": "x = 9\n"})
    commit(up.root, "landed readme", {"README": "hi\n"})
    done = git(clone, "fetch", "-q", remote)
    assert done.returncode == 0, done.stderr
    return clone


def forked(**dials: object) -> Path:
    """A fork's clone: `origin` is the fork, stale, and `upstream` the project, fresh — a code-only commit
    landed there and fetched; a branch is cut from `upstream/main` and takes a README commit, and the
    local main is gone. The dials are those of this module, carried by both."""
    project = repo(with_map(**dials))
    fork = clone_of(project.root)
    clone = clone_of(fork)
    git(clone, "remote", "add", "upstream", str(project.root))
    commit(project.root, "landed code", {"src/a.py": "x = 9\n"})
    assert git(clone, "fetch", "-q", "upstream").returncode == 0
    git(clone, "checkout", "-q", "-b", "work/z", "upstream/main")
    git(clone, "branch", "-D", "main")
    commit(clone, "readme only", {"README": "hello\n"})
    return clone


def red_over(result: Result, line: str) -> None:
    """T2 for `src/a.py`, and the count line of the red whole."""
    red_scan(result, t2())
    counted = f"RED: 1 finding(s) — {line}" in result.stdout.splitlines()
    assert counted, f"wanted the count line {line!r}: {result.stdout}"


def fresher_trunk() -> None:
    """Where the base is when the trunk is a local branch, the remote's tracking branch, or both: the
    one ahead when one is behind the other, the local one otherwise; and what is on the trunk."""
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its other calls to")

    def case(label: str, check: Callable[[], None]) -> None:
        said = failure_of(check)
        assert said is None, f"{label}: {said}"

    # 1: no local trunk, origin's only — the path of a CI checkout of a pull request
    c = clone_of(repo(with_map()).root)
    branch(c)
    git(c, "branch", "-D", "main")
    commit(c, "code only", {"src/a.py": "x = 2\n"})
    case("1 origin only", lambda: red_over(scan(c), tail(1, 1, short(c, "origin/main"), short(c))))
    # 2: a stale local main behind origin/main, a branch cut from origin/main: only its own commit
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "origin/main")
    commit(c, "readme only", {"README": "hello\n"})
    case("2 stale local", lambda: green_scan(scan(c), tail(1, 1, short(c, "origin/main"), short(c))))
    # 3: local main ahead of origin/main by an unpushed trunk commit, the branch cut from it
    c = clone_of(repo(with_map()).root)
    commit(c, "unpushed trunk code", {"src/a.py": "x = 2\n"})
    branch(c)
    commit(c, "readme only", {"README": "hello\n"})
    case("3 local ahead", lambda: green_scan(scan(c), tail(1, 1, short(c, "main"), short(c))))
    # 4: split, each with a commit of its own: the local one, since it may hold what is not pushed yet
    c = landed_upstream()
    commit(c, "unpushed trunk code", {"src/b.py": "y = 1\n"})
    branch(c)
    commit(c, "readme only", {"README": "hello\n"})
    case("4 split", lambda: green_scan(scan(c), tail(1, 1, short(c, "main"), short(c))))
    # 5: detached at the stale local tip is on the trunk — the last landed change, never an empty range
    c = landed_upstream()
    git(c, "checkout", "-q", "--detach", "main")
    case(
        "5 detached at the stale local tip",
        lambda: red_over(scan(c), tail(1, 1, short(c, "main~1"), short(c, "main"))),
    )
    # 6: detached at the tracked tip is on the trunk too, whatever the local one says
    c = landed_upstream()
    git(c, "checkout", "-q", "--detach", "origin/main")
    case(
        "6 detached at the tracked tip",
        lambda: green_scan(scan(c), tail(1, 1, short(c, "origin/main~1"), short(c, "origin/main"))),
    )
    # 6b: the same while the local trunk is ahead, an unpushed commit on it: the tracked tip, not the chosen
    # one, is what makes HEAD the trunk — before the fresher rule this was a green over 0 commits
    up = repo(with_map())
    commit(up.root, "older code", {"src/a.py": "x = 2\n"})
    c = clone_of(up.root)
    commit(c, "unpushed trunk code", {"src/b.py": "y = 1\n"})
    git(c, "checkout", "-q", "--detach", "origin/main")
    case(
        "6b detached at the tracked tip, local ahead",
        lambda: red_over(scan(c), tail(1, 1, short(c, "origin/main~1"), short(c, "origin/main"))),
    )
    # 7: detached elsewhere: the base is the merge-base with the fresher trunk
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "origin/main")
    commit(c, "readme only", {"README": "hello\n"})
    git(c, "checkout", "-q", "--detach")
    case(
        "7a detached, cut from the tracked tip",
        lambda: green_scan(scan(c), tail(1, 1, short(c, "origin/main"), short(c))),
    )
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "main")
    commit(c, "readme only", {"README": "hello\n"})
    git(c, "checkout", "-q", "--detach")
    case(
        "7b detached, cut from the stale tip",
        lambda: green_scan(scan(c), tail(1, 1, short(c, "main"), short(c))),
    )
    # 8: on the branch named like the trunk: the last landed change, stale or not
    c = landed_upstream()
    case("8 on main", lambda: red_over(scan(c), tail(1, 1, short(c, "main~1"), short(c, "main"))))
    # 9: the two equal: either is the trunk
    c = clone_of(repo(with_map()).root)
    branch(c)
    commit(c, "code only", {"src/a.py": "x = 2\n"})
    case("9 equal", lambda: red_over(scan(c), tail(1, 1, short(c, "main"), short(c))))
    # 10: git cannot say whether the local trunk is an ancestor: the local one, as before, no failure
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "origin/main")
    commit(c, "readme only", {"README": "hello\n"})
    unsaid = fake_git(real, "merge-base", when="--is-ancestor")
    case(
        "10 ancestry unanswered",
        lambda: red_over(scan(c, env=unsaid), tail(1, 3, short(c, "main"), short(c))),
    )
    # 11: a branch freshly cut at a trunk tip, no commit of its own, is not on the trunk: an empty range,
    # never the last landed change — at the local tip (the two equal), at the stale local tip, and at the
    # tracked tip while the local one is stale
    c = clone_of(repo(with_map()).root)
    branch(c)
    case(
        "11a fresh branch at the tip, local equal tracked",
        lambda: green_scan(scan(c), tail(1, 0, short(c), short(c))),
    )
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "main")
    case(
        "11b fresh branch at the stale local tip",
        lambda: green_scan(scan(c), tail(1, 0, short(c, "main"), short(c, "main"))),
    )
    c = landed_upstream()
    git(c, "checkout", "-q", "-b", "work/z", "origin/main")
    case(
        "11c fresh branch at the tracked tip, local stale",
        lambda: green_scan(scan(c), tail(1, 0, short(c, "origin/main"), short(c, "origin/main"))),
    )
    trunk_remote_dial()


def trunk_remote_dial() -> None:
    """Where the tracked trunk is looked for: the remote the dial names, `origin` when it names none."""

    def case(label: str, check: Callable[[], None]) -> None:
        said = failure_of(check)
        assert said is None, f"{label}: {said}"

    def only_remote(remote: str, **dials: object) -> Path:
        """A clone whose remote is named as asked, no local main, a code-only commit on a branch."""
        c = clone_of(repo(with_map(**dials)).root, remote)
        branch(c)
        git(c, "branch", "-D", "main")
        commit(c, "code only", {"src/a.py": "x = 2\n"})
        return c

    # 11: a clone made with `-o upstream`: without the dial the default remote is asked for, and said
    c = only_remote("upstream")
    case("11 upstream, no dial", lambda: broken(scan(c), no_trunk(c)))
    # 12: the dial names it: the base comes from upstream/main
    c = only_remote("upstream", trunk_remote="upstream")
    case("12 upstream, dial", lambda: red_over(scan(c), tail(1, 1, short(c, "upstream/main"), short(c))))
    # 13: a fork, origin stale and upstream fresh: the dial picks upstream, the default origin
    c = forked(trunk_remote="upstream")
    case(
        "13a fork, dial upstream",
        lambda: green_scan(scan(c), tail(1, 1, short(c, "upstream/main"), short(c))),
    )
    c = forked()
    case("13b fork, default origin", lambda: red_over(scan(c), tail(1, 2, short(c, "origin/main"), short(c))))
    # 14: the fresher rule holds through the dial: a stale local main, a fresher upstream/main
    c = landed_upstream("upstream", trunk_remote="upstream")
    git(c, "checkout", "-q", "-b", "work/z", "upstream/main")
    commit(c, "readme only", {"README": "hello\n"})
    case("14 stale local, dial", lambda: green_scan(scan(c), tail(1, 1, short(c, "upstream/main"), short(c))))
    # 15: a remote whose name holds a slash, added by `git remote add`: found
    up = repo(with_map(trunk_remote="a/b"))
    c = clone_of(up.root)
    commit(up.root, "landed code", {"src/a.py": "x = 9\n"})
    assert git(c, "remote", "add", "a/b", str(up.root)).returncode == 0
    assert git(c, "fetch", "-q", "a/b").returncode == 0
    git(c, "checkout", "-q", "-b", "work/z", "a/b/main")
    git(c, "branch", "-D", "main")
    commit(c, "readme only", {"README": "hello\n"})
    case("15 remote with a slash", lambda: green_scan(scan(c), tail(1, 1, short(c, "a/b/main"), short(c))))
    # 16: a remote git does not know: the C12 names it with the trunk
    c = only_remote("origin", trunk_remote="nosuch")
    case("16 unknown remote", lambda: broken(scan(c), no_trunk(c, remote="nosuch")))
    # 17: a remote name of over 80 characters is cut in the pointer, as an echoed value is, its characters
    # counted, and whole in the fetch command, which must run
    c = only_remote("origin", trunk_remote="u" * 90)
    cut = "u" * 80 + "… [90 characters]"
    case("17 long remote", lambda: broken(scan(c), no_trunk(c, remote=cut, fetch_remote="u" * 90)))
    # 18: a trunk of 90 characters with a backslash: cut in the pointer, whole in the command, the backslash
    # doubled in both
    c = only_remote("origin", trunk="t" * 79 + "\\" + "z" * 10)
    pointed = "t" * 79 + "\\\\" + "… [90 characters]"
    fetched = "t" * 79 + "\\\\" + "z" * 10
    case("18 long trunk", lambda: broken(scan(c), no_trunk(c, trunk=pointed, fetch_trunk=fetched)))
    # 19: a remote with a backslash, which the dial's pattern accepts and git refuses as a remote's name
    # (`git remote add` says it is not valid), so it names no remote: the backslash is doubled in the
    # pointer, by `echoed`, and in the fetch command, by `escaped`
    c = only_remote("origin", trunk_remote="a\\b")
    case("19 remote with a backslash", lambda: broken(scan(c), no_trunk(c, remote="a\\\\b")))


@item(11, "--since names the base: a tag, a relative ref")
def test_since_ref() -> None:
    r = repo(with_map())
    git(r.root, "tag", "start")
    commit(r.root, "the page", {"docs/core.md": "# core 2\n"})
    commit(r.root, "code", {"src/a.py": "x = 2\n"})
    green_scan(
        scan(r.root, "--since", "start"),
        tail(1, 2, short(r.root, "start"), short(r.root)),
    )
    red_scan(scan(r.root, "--since", "HEAD~1"), t2())


@item(12, "--change: a merge by its first-parent diff, a plain commit alone")
def test_change_merge_and_commit() -> None:
    """The kit's own form: the declaration on a branch commit, a later commit of the range without
    it, the range examined by the trailer-less merge."""
    r = repo(with_map())
    branch(r.root)
    where = "commit " + commit(r.root, "code\n\n" + trailer(), {"src/a.py": "x = 2\n"})
    commit(r.root, "more code", {"src/b.py": "y\n"})
    merged = merge(r.root)
    result = scan(r.root, "--change", merged)
    note = messages.n2_declared(
        declared(where, "core", "a helper only, the page describes the interface"), True
    )
    green_scan(result, tail(1, 3, short(r.root, "main^1"), merged))
    assert note in result.stdout, result.stdout
    red_scan(scan(r.root, "--change", "main^2"), t2(["src/b.py"]))


@item(13, "on the trunk the bare scan examines the last landed change; on a merged branch, nothing")
def test_head_on_trunk() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code", {"src/a.py": "x = 2\n"})
    merge(r.root)
    bare = scan(r.root)
    explicit = scan(r.root, "--change", "HEAD")
    same = bare.code == 2 and bare.stdout == explicit.stdout
    checkout(r.root, "work/x")
    green_scan(  # the merge-base is the branch's own tip
        scan(r.root), tail(1, 0, short(r.root), short(r.root))
    )
    assert same, f"{bare}\n{explicit}"


@item(14, "a root commit on the trunk, and a repository with no commit yet, examine nothing and say so")
def test_nothing_landed_before() -> None:
    r = H.fresh_consumer()
    git(r.root, "branch", "-M", "main")
    r.write("constitution.yaml", dials_text(with_map()))
    r.write("docs/core.md", "# core\n")
    git(r.root, "add", "-A")
    git(r.root, "commit", "-q", "--amend", "--no-edit")  # one commit, the root, holding the map
    green_scan(scan(r.root), rooted(1, short(r.root)))
    empty = H.scratch_dir()
    git(empty, "init", "-q")
    (empty / "constitution.yaml").write_text(dials_text(with_map()), encoding="utf-8")
    green_scan(scan(empty), rooted(1, "HEAD"))


@item(15, "--since and --change together are a misinvocation of the module's own")
def test_since_and_change() -> None:
    r = repo(with_map())
    broken(
        scan(r.root, "--since", "main", "--change", "HEAD"),
        "BROKEN: --since and --change exclude each other — fix: give one: --since <ref> examines the"
        " changes since that base, --change <commit> examines one landed change",
    )
    # an option the scan does not know: the fix names every option with its value's name, whole
    unknown = scan(r.root, "--bogus")
    wanted = (
        "BROKEN: misinvocation: unrecognized arguments: --bogus — fix: run with no arguments (hook) or"
        " --scan [<dir>] [--since <ref>] [--change <commit>] [--body <file>]\n"
        "BROKEN: the check could not run — 0 documents examined\n"
    )
    assert (unknown.code, unknown.stderr) == (1, wanted), unknown.stderr


@item(
    16,
    "an unknown ref is a configuration failure, never a skip; a ref that begins with a dash is one,"
    " before git is asked",
)
def test_unknown_ref() -> None:
    """An unknown ref, for both flags, git's own line whole. A ref that begins with a dash
    (`--since=--all`, `--since=-x`, `--change=-1`, `--since -1`, `--change -`) is refused with its reason
    before git is asked, a fake git that logs its calls showing it never was. The refs git resolves still
    resolve: a branch, a tag, `HEAD~1`, `HEAD^`, `@{-1}`, a full hash, `--change HEAD`. Each C12 text typed
    by hand."""
    r = repo(with_map())
    unknown = (
        f"'nope', which git cannot resolve in {r.root}: no such ref — fix: name a commit, branch or tag"
        f" this repository has; {SHALLOW}"
    )
    broken(scan(r.root, "--since", "nope"), f"BROKEN: --since names {unknown}")
    broken(scan(r.root, "--change", "nope"), f"BROKEN: --change names {unknown}")
    # the ref only points: cut at 80, the cut said, then escaped; the root is a path: whole
    parent = H.scratch_dir()
    odd_root = repo(with_map(), parent=parent).root
    odd_unknown = (
        "'n\\nx\\\\y" + "r" * 75 + f"… [95 characters]', which git cannot resolve in {parent}/"
        f"{WEIRD_DIR_SHOWN}: no such ref — fix: name a commit, branch or tag this repository has; {SHALLOW}"
    )
    broken(scan(odd_root, "--since", "n\nx\\y" + "r" * 90), f"BROKEN: --since names {odd_unknown}")
    # git's own line is the diagnosis the reader acts on: whole, escaped, over 80 characters
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its other calls to")
    said = "fatal: a\\b " + "w" * 90
    broken(
        scan(r.root, "--since", "nope", env=fake_git(real, "rev-parse", said, "nope")),
        f"BROKEN: --since names 'nope', which git cannot resolve in {r.root}: fatal: a\\\\b "
        + "w" * 90
        + f" — fix: name a commit, branch or tag this repository has; {SHALLOW}",
    )
    dash_refs(r.root, real)
    refs_that_resolve()


def logging_git(
    real: str, old: bool = False, version_fails: str | None = None, version_says: str | None = None
) -> tuple[dict[str, str], Path]:
    """A git first on PATH that logs each call's arguments, as it hands them on, to the returned file
    and execs the real one by its path. As an old git, it gives every `%(trailers:` the scan asks an
    option no git knows, as a git of before the options does not know its own; with `version_fails`,
    `git version` fails with that line, and with `version_says` it prints that line and succeeds."""
    folder = H.scratch_dir()
    log = folder / "git.log"
    script = folder / "git"
    rewrite = (
        "    *'%(trailers:'*) a=$(printf '%s' \"$a\" | sed 's/%(trailers:/%(trailers:nosuchopt,/');;\n"
        if old
        else ""
    )
    failing = (
        f"if [ \"$1\" = version ]; then printf '%s\\n' {shlex.quote(version_fails)} >&2; exit 128; fi\n"
        if version_fails is not None
        else ""
    )
    if version_says is not None:
        failing += f"if [ \"$1\" = version ]; then printf '%s\\n' {shlex.quote(version_says)}; exit 0; fi\n"
    script.write_text(
        "#!/bin/sh\n"
        f"{failing}"
        'for a in "$@"; do\n'
        "  shift\n"
        '  case "$a" in\n'
        f"{rewrite}"
        "  esac\n"
        '  set -- "$@" "$a"\n'
        "done\n"
        f"printf '%s\\n' \"$*\" >> {shlex.quote(str(log))}\n"
        f'exec {shlex.quote(real)} "$@"\n',
        encoding="utf-8",
    )
    script.chmod(0o755)
    log.write_text("", encoding="utf-8")
    return {"PATH": f"{script.parent}{os.pathsep}{os.environ['PATH']}"}, log


def dash_refs(root: Path, real: str) -> None:
    """A ref that begins with a dash is refused with its reason before git is asked, in both flags and
    in each form that reaches the gate (`--since=-x`; `--since -1`, which the parser reads as a value);
    a fake git logs every call, and a control run proves the log holds the ref git is asked about."""
    env, log = logging_git(real)
    scan(root, "--since", "nope", env=env)
    if "nope^{commit}" not in log.read_text(encoding="utf-8"):
        pytest.fail(f"the fake git's log does not hold the call that resolves a ref: {log.read_text()!r}")
    for flag, ref, args in (
        ("--since", "--all", ["--since=--all"]),
        ("--since", "-x", ["--since=-x"]),
        ("--change", "-1", ["--change=-1"]),
        ("--since", "-1", ["--since", "-1"]),
        ("--change", "-", ["--change", "-"]),
    ):
        log.write_text("", encoding="utf-8")
        broken(
            scan(root, *args, env=env),
            f"BROKEN: {flag} names '{ref}', which git cannot resolve in {root}: a ref cannot begin with a"
            f" dash — fix: name a commit, branch or tag this repository has; {SHALLOW}",
        )
        asked = log.read_text(encoding="utf-8")
        if f"{ref}^{{commit}}" in asked:
            pytest.fail(f"git was asked to resolve {ref!r}: {asked!r}")


def refs_that_resolve() -> None:
    """The refs git resolves are resolved as ever: a branch, a tag, a relative ref, the reflog's
    previous branch, a full hash, and --change HEAD; each examines the one code-only commit."""
    r = repo(with_map())
    git(r.root, "tag", "start")
    base = git(r.root, "rev-parse", "HEAD").stdout.strip()
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    checkout(r.root, "main")
    checkout(r.root, "work/x")  # @{-1} is now main
    for args in (
        ("--since", "main"),
        ("--since", "start"),
        ("--since", "HEAD~1"),
        ("--since", "HEAD^"),
        ("--since", "@{-1}"),
        ("--since", base),
        ("--change", "HEAD"),
    ):
        said = failure_of(partial(red_scan, scan(r.root, *args), t2()))
        assert said is None, f"{' '.join(args)}: {said}"


# ------------------------------------------------------------------ declarations


def signed_gate(root: Path, result: Result, log: Path) -> str:
    """What is wrong with a scan of a signed range, or "": the repository's own git log verifies the
    signature through the fake and prints its text, so the case cannot pass for want of a signature
    check, and no text of the check reached the scan's output."""
    shown = git(root, "log", "-1", "--format=%h")
    calls = log.read_text(encoding="utf-8") if log.exists() else ""
    if "--verify" not in calls:
        return f"git never called the fake to verify: {calls!r}"
    if SIGNER not in shown.stdout + shown.stderr:
        return f"git log did not print the check: {shown.stdout}{shown.stderr}"
    if SIGNER in result.stdout + result.stderr:
        return f"the signature check reached the output: {result.stdout}{result.stderr}"
    return ""


@item(
    17,
    "trailers read beside Co-Authored-By, a repeated key, one note each; a signed commit's note on one"
    " line; a git too old for the trailer options is a configuration failure naming git",
)
def test_trailer_among_others() -> None:
    """The trailer read among `Co-Authored-By`, a repeated key, one note each. A signed commit
    under `log.showSignature=true`, signed through a fake `gpg.program` that logs its calls, gives its note
    on one line, `commit <short>`, with nothing of the signature check in the scan's output. A git too old
    for the trailer options, a fake git that gives the format an option no git knows, is the C12 naming
    git's version line; where `git version` fails, the failure says so in the version's place; a line over
    80 characters with backslashes is cut and escaped, each typed by hand; a reason that quotes the
    placeholder is read as ever. A value holding a unit separator or a start-of-heading byte stays one
    whole declaration, and the older commits' declarations are read after it; a log asked in UTF-16 by the
    repository's configuration is read in UTF-8."""
    r = repo(
        with_map(
            {"name": "core", "code": ["src/**"], "docs": ["docs/core.md"]},
            {"name": "cli", "code": ["cli/**"], "docs": ["docs/cli.md"]},
        ),
        files={"docs/cli.md": "# cli\n", "cli/m.py": "\n"},
    )
    branch(r.root)
    where = "commit " + commit(
        r.root,
        "both\n\n"
        + trailer("core", "one")
        + "\nCo-Authored-By: Someone <s@example.invalid>\n"
        + trailer("cli", "two")
        + "\n",
        {"src/a.py": "2\n", "cli/m.py": "2\n"},
    )
    result = scan(r.root)
    notes = [
        messages.n2_declared(declared(where, "core", "one"), True),
        messages.n2_declared(declared(where, "cli", "two"), True),
    ]
    ok = result.code == 0 and all(note in result.stdout for note in notes)
    if not ok:
        pytest.fail(result.stdout + result.stderr)
    signed_note()
    old_git_is_a_failure_of_git()
    control_bytes_in_a_value()


def control_bytes_in_a_value() -> None:
    """A trailer's value may hold any byte but NUL and, once unfolded, a line break. A unit separator
    inside a value leaves it one declaration, never two with a red for the second half. A start-of-heading
    byte inside a value cuts nothing off it, nor the declarations of the older commits."""
    r = repo(
        with_map(CORE, {"name": "cli", "code": ["cli/**"], "docs": ["docs/cli.md"]}),
        files={"docs/cli.md": "# cli\n", "cli/m.py": "\n"},
    )
    branch(r.root)
    older = "commit " + commit(r.root, "cli\n\n" + trailer("cli", "a flag only"), {"cli/m.py": "2\n"})
    newer = "commit " + commit(
        r.root, "core\n\n" + trailer("core", "see\x1fthe page, a\x01b"), {"src/a.py": "2\n"}
    )
    result = scan(r.root)
    # the shared echo escapes a line break and a backslash; it shows any other control byte as it is
    wanted = [
        f"note: core: no impact declared in {newer}: see\x1fthe page, a\x01b",
        f"note: cli: no impact declared in {older}: a flag only",
        "GREEN: const-task-close: " + tail(2, 2, short(r.root, "main"), short(r.root)),
    ]
    assert (result.code, result.stdout.splitlines()) == (0, wanted), result.stdout + result.stderr
    # a repository that asks git for its log in UTF-16 is read in UTF-8 all the same: the same lines
    git(r.root, "config", "i18n.logOutputEncoding", "UTF-16")
    wide = scan(r.root)
    assert (wide.code, wide.stdout.splitlines()) == (0, wanted), wide.stdout + wide.stderr


def signed_note() -> None:
    """A signed commit under log.showSignature=true: the note's label is `commit <short>` on one line,
    as for an unsigned commit, and the scan prints that note and the count line, nothing more."""
    r = repo(with_map())
    branch(r.root)
    log = fake_signer(H.scratch_dir(), r.root)
    where = "commit " + commit(r.root, "renamed\n\n" + trailer("core", "a rename only"), {"src/a.py": "2\n"})
    result = scan(r.root)
    note = messages.n2_declared(declared(where, "core", "a rename only"), True)
    count = "GREEN: const-task-close: " + tail(1, 1, short(r.root, "main"), short(r.root))
    wrong = signed_gate(r.root, result, log)
    ok = result.code == 0 and not wrong and result.stdout.splitlines() == [*note.splitlines(), count]
    if ok:
        return
    pytest.fail(
        wrong or f"exit {result.code}, wanted {note!r} then {count!r}: {result.stdout}{result.stderr}"
    )


def old_git_is_a_failure_of_git() -> None:
    """A git that prints the trailer placeholder as text, as one that does not know the options does,
    makes the scan a configuration failure naming git's version line — never a red for a declaration
    nobody wrote; when `git version` itself fails, the failure says so in the version's place; its
    line, said or failed, is cut at 80 characters and its backslashes escaped like any echoed value. A
    declaration that merely quotes the placeholder is read as ever."""
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its calls to")
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "renamed\n\n" + trailer("core", "a rename only"), {"src/a.py": "2\n"})
    env, log = logging_git(real, old=True)
    result = scan(r.root, env=env)
    version = subprocess.run([real, "version"], capture_output=True, text=True, check=False)
    fix = "install a newer git (https://git-scm.com/downloads)"
    options = "git does not know the trailer options this check reads (key, valueonly, unfold, separator)"
    broken(result, f"BROKEN: {options}: {version.stdout.splitlines()[0]} — fix: {fix}")
    if "nosuchopt" not in log.read_text(encoding="utf-8"):
        pytest.fail(f"the fake git never gave the placeholder its unknown option: {log.read_text()!r}")
    if "names no pair" in result.stdout + result.stderr or "RED" in result.stdout + result.stderr:
        pytest.fail(f"a red beside the failure: {result.stdout}{result.stderr}")
    env, _ = logging_git(real, old=True, version_fails="fatal: planted version failure")
    broken(
        scan(r.root, env=env),
        f"BROKEN: {options}: git version failed: fatal: planted version failure — fix: {fix}",
    )
    env, _ = logging_git(real, old=True, version_says="")  # a git version that prints only a line break
    broken(scan(r.root, env=env), f"BROKEN: {options}: git version printed nothing — fix: {fix}")
    # a version line of over 80 characters holding backslashes reaches the failure cut and escaped,
    # said or failed alike: the cut at 80 characters with the count, each backslash doubled
    said = r"git version 1.8.3.1 built at C:\tools\git on a host with a rather long name,"
    said += " 2014-01-01 (the 1.8 line)"
    env, _ = logging_git(real, old=True, version_says=said)
    broken(
        scan(r.root, env=env),
        rf"BROKEN: {options}: git version 1.8.3.1 built at C:\\tools\\git on a host with a rather long name,"
        f" 201… [102 characters] — fix: {fix}",
    )
    lost = r"fatal: cannot exec C:\tools\git\git.exe on a host with a rather long name,"
    lost += " so the version is unknown"
    env, _ = logging_git(real, old=True, version_fails=lost)
    broken(
        scan(r.root, env=env),
        rf"BROKEN: {options}: git version failed: fatal: cannot exec C:\\tools\\git\\git.exe on a host"
        f" with a rat… [120 characters] — fix: {fix}",
    )
    q = repo(with_map())
    branch(q.root)
    reason = "the %(trailers placeholder, quoted"
    where = "commit " + commit(q.root, "quoted\n\n" + trailer("core", reason), {"src/a.py": "2\n"})
    quoted = scan(q.root)
    note = messages.n2_declared(declared(where, "core", reason), True)
    count = "GREEN: const-task-close: " + tail(1, 1, short(q.root, "main"), short(q.root))
    if quoted.code != 0 or quoted.stdout.splitlines() != [*note.splitlines(), count]:
        pytest.fail(
            f"a declaration quoting the placeholder: exit {quoted.code}: {quoted.stdout}{quoted.stderr}"
        )
    # a later declaration of the same commit that begins with the placeholder is read as ever: only the
    # start of the commit's whole trailer field is old git's, so it is a declaration naming no pair
    p = repo(with_map())
    branch(p.root)
    second = "%(trailers starts the second"
    where = "commit " + commit(
        p.root, "two\n\n" + trailer("core", "a rename only") + f"\n{KEY}: {second}\n", {"src/a.py": "2\n"}
    )
    red_scan(scan(p.root), messages.t3_names_no_pair(Declaration(where, second, second, ""), KEY, ["core"]))


@item(18, "a colon-less line hides the paragraph: red, and the fix teaches the rule")
def test_colonless_line_hides_paragraph() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "hidden\n\n" + trailer() + "\nsee the page above\n", {"src/a.py": "2\n"})
    result = scan(r.root)
    red_scan(result, t2())


@item(19, "the body's line in any case with any dash; an unreadable body")
def test_body_forms() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code", {"src/a.py": "2\n"})
    lower = H.scratch_dir() / "lower.txt"
    lower.write_text("  no-doc-impact: core - lower case, a hyphen\n", encoding="utf-8")
    green_scan(
        scan(r.root, "--body", str(lower)),
        tail(1, 1, short(r.root, "main"), short(r.root)),
    )
    # bytes that are not UTF-8 are replaced, and the declaration beside them is still read
    raw = H.scratch_dir() / "raw.txt"
    raw.write_bytes(b"Title \xff\xfe\n\n" + trailer(reason="read past the bytes").encode("utf-8") + b"\n")
    raw_run = scan(r.root, "--body", str(raw))
    green_scan(raw_run, tail(1, 1, short(r.root, "main"), short(r.root)))
    has_line(raw_run, "note: core: no impact declared in the body: read past the bytes")
    gone = H.scratch_dir() / "gone.txt"
    broken(
        scan(r.root, "--body", str(gone)),
        f"BROKEN: --body names {gone}, which cannot be read ([Errno 2] No such file or directory: '{gone}')"
        " — fix: give the pull request's description as a readable file",
    )
    odd_dir = H.scratch_dir()  # a path of over 80 characters with a break and a backslash: whole
    odd_name = "w\nx\\y" + "b" * 80 + ".txt"
    broken(
        scan(r.root, "--body", str(odd_dir / odd_name)),
        f"BROKEN: --body names {odd_dir}/w\\nx\\\\y"
        + "b" * 80
        + ".txt, which cannot be read ([Errno 2] No such"
        f" file or directory: '{odd_dir}/w\\nx\\\\y" + "b" * 80 + ".txt') — fix: give the pull request's"
        " description as a readable file",
    )


@item(
    20,
    "T3 for a declaration naming no pair, T4 for one without a reason, beside T2; the same in a signed"
    " commit",
)
def test_t3_and_t4() -> None:
    """T3 for a declaration naming no pair, T4 for one without a reason, the same two in a signed
    commit, the red naming `commit <short>` on one line."""
    r = repo(with_map())
    branch(r.root)
    where = "commit " + commit(
        r.root, "wrong\n\n" + f"{KEY}: nosuch — reason\n{KEY}: core\n", {"src/a.py": "2\n"}
    )
    result = scan(r.root)
    no_pair = messages.t3_names_no_pair(
        Declaration(where, "nosuch — reason", "nosuch", "reason"), KEY, ["core"]
    )
    no_reason = messages.t4_no_reason(Declaration(where, "core", "core", ""), KEY)
    red_scan(result, no_pair, no_reason, t2())
    # a declaration after a T4 is still read: the T4 alone is red, and the pair is declared, so no T2
    later = repo(with_map())
    branch(later.root)
    later_where = "commit " + commit(
        later.root, "fixed\n\n" + f"{KEY}: core\n{KEY}: core — the later line\n", {"src/a.py": "2\n"}
    )
    red_scan(scan(later.root), messages.t4_no_reason(Declaration(later_where, "core", "core", ""), KEY))
    signed_red()


def signed_red() -> None:
    """The same declarations in a signed commit under log.showSignature=true: the red names
    `commit <short>` on one line."""
    r = repo(with_map())
    branch(r.root)
    log = fake_signer(H.scratch_dir(), r.root)
    where = "commit " + commit(
        r.root, "wrong\n\n" + f"{KEY}: nosuch — reason\n{KEY}: core\n", {"src/a.py": "2\n"}
    )
    result = scan(r.root)
    no_pair = messages.t3_names_no_pair(
        Declaration(where, "nosuch — reason", "nosuch", "reason"), KEY, ["core"]
    )
    no_reason = messages.t4_no_reason(Declaration(where, "core", "core", ""), KEY)
    wrong = signed_gate(r.root, result, log)
    red_scan(result, no_pair, no_reason, t2())
    assert not wrong, wrong


@item(21, "a declaration for a pair the change does not touch earns its note")
def test_untouched_pair_note() -> None:
    r = repo(with_map())
    branch(r.root)
    where = "commit " + commit(r.root, "docs only\n\n" + trailer(reason="nothing"), {"README.md": "x\n"})
    has_line(
        scan(r.root),
        f"note: core: no impact declared in {where}, and the change touches nothing this pair describes",
    )


@item(22, "declaration_key: the dial's key is read and the default is not")
def test_declaration_key_dial() -> None:
    r = repo(with_map(declaration_key="Docs-Stand"))
    branch(r.root)
    commit(r.root, "old key\n\n" + trailer(), {"src/a.py": "2\n"})
    red_scan(scan(r.root), messages.t2_not_updated(PAIR, ["src/a.py"], "Docs-Stand"))
    commit(r.root, "new key\n\nDocs-Stand: core — the new key\n")
    expect(scan(r.root), 0, "no impact declared in commit", "stdout")


# ------------------------------------------------------------------ the map


@item(23, "overlapping pairs both apply, each satisfied its own way")
def test_overlapping_pairs() -> None:
    second = {"name": "guide", "code": ["src/**"], "docs": ["docs/guide.md"]}
    r = repo(with_map(CORE, second), files={"docs/guide.md": "# guide\n"})
    branch(r.root)
    commit(r.root, "code", {"src/a.py": "2\n"})
    red_scan(scan(r.root), t2(), t2(pair=Pair("guide", ("src/**",), ("docs/guide.md",))))
    commit(
        r.root,
        "one updated, one declared\n\n" + trailer("guide", "the guide is about usage"),
        {"docs/core.md": "# 2\n"},
    )
    expect(scan(r.root), 0, "GREEN: const-task-close: 2 pair(s) examined over ", "stdout")


@item(24, "a document inside its own pair's code is not its own trigger")
def test_document_is_no_trigger() -> None:
    docs = Pair("docs", ("docs/**",), ("docs/core.md",))
    r = repo(with_map({"name": "docs", "code": ["docs/**"], "docs": ["docs/core.md"]}))
    branch(r.root)
    where = "commit " + commit(
        r.root, "the page alone\n\n" + trailer("docs", "nothing"), {"docs/core.md": "# 2\n"}
    )
    result = scan(r.root)
    note = messages.n2_declared(
        declared(where, "docs", "nothing"), False
    )  # the pair is not covered by its own page
    expect(result, 0, note, "stdout")
    commit(r.root, "another page", {"docs/other.md": "x\n"})
    red_scan(  # since the last commit: the range no longer holds the page's own update
        scan(r.root, "--since", "HEAD~1"), messages.t2_not_updated(docs, ["docs/other.md"], KEY)
    )


@item(25, "a deleted or renamed path counts as touched, on both sides")
def test_deleted_and_renamed_are_touched() -> None:
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "delete code", remove=["src/a.py"])
    red_scan(scan(r.root), t2())
    r2 = repo(with_map())
    branch(r2.root)
    git(r2.root, "mv", "src/a.py", "src/b.py")
    commit(r2.root, "rename code")
    red_scan(scan(r2.root), t2(["src/a.py", "src/b.py"]))
    r3 = repo(with_map())
    branch(r3.root)
    git(r3.root, "mv", "docs/core.md", "docs/core-2.md")
    commit(r3.root, "rename the page", {"src/a.py": "2\n"})
    expect(scan(r3.root), 0, "GREEN: const-task-close: 1 pair(s) examined over ", "stdout")


@item(
    26,
    "X1 for a document that never was, X2 for a directory; not for a deleted one; an older change"
    " under today's map",
)
def test_missing_document() -> None:
    """A missing document is X1, a directory at HEAD is X2, a deleted document is neither, and an
    older change is judged by today's map without X1."""
    r = repo(with_map({"name": "core", "code": ["src/**"], "docs": ["docs/none.md"]}))
    broken(scan(r.root), messages.x1_document_missing("core", "docs/none.md", short(r.root)).render())
    tree = repo(with_map({"name": "core", "code": ["src/**"], "docs": ["docs"]}))  # docs/ holds core.md
    broken(scan(tree.root), messages.x2_document_is_directory("core", "docs", short(tree.root)).render())
    gone = repo(with_map({**CORE, "docs": [WEIRD_DOC]}))  # a document path over 80 characters: whole
    dir_doc = repo(with_map({**CORE, "docs": [WEIRD_DOC]}), files={WEIRD_DOC + "/a.md": "x\n"})
    broken(
        scan(gone.root),
        "BROKEN: constitution.yaml: const-task-close.coverage[core] names the document "
        + WEIRD_DOC_SHOWN
        + f", which does not exist at HEAD ({short(gone.root)}) — fix: correct the path, or create"
        " the document; a pair whose document is gone describes nothing",
    )
    broken(
        scan(dir_doc.root),
        "BROKEN: constitution.yaml: const-task-close.coverage[core] names "
        + WEIRD_DOC_SHOWN
        + f", which is a directory at HEAD ({short(dir_doc.root)}) — fix: name the document file; a"
        " change names files, so a directory can never count as updated",
    )
    # a pair of two documents: the second is looked for too, when the first is at HEAD and when the
    # range itself touched the first
    two = repo(with_map({**CORE, "docs": ["docs/core.md", "docs/none.md"]}))
    branch(two.root)
    missing_second = (
        "BROKEN: constitution.yaml: const-task-close.coverage[core] names the document docs/none.md, which"
        " does not exist at HEAD ({tip}) — fix: correct the path, or create the document; a pair whose"
        " document is gone describes nothing"
    )
    broken(scan(two.root), missing_second.format(tip=short(two.root)))
    commit(two.root, "the first page", {"docs/core.md": "# core 2\n", "src/a.py": "2\n"})
    broken(scan(two.root), missing_second.format(tip=short(two.root)))
    r2 = repo(with_map())
    branch(r2.root)
    commit(r2.root, "drop the page", remove=["docs/core.md"])
    expect(scan(r2.root), 0, "GREEN: const-task-close: 1 pair(s) examined over ", "stdout")
    r3 = repo(with_map())
    first = short(r3.root)
    branch(r3.root)
    commit(r3.root, "the page arrives later", {"docs/later.md": "x\n", "src/a.py": "2\n"})
    merge(r3.root)
    r3.write(
        "constitution.yaml",
        dials_text(with_map({"name": "core", "code": ["src/**"], "docs": ["docs/later.md"]})),
    )
    commit(r3.root, "map grows")
    later = Pair("core", ("src/**",), ("docs/later.md",))
    red_scan(scan(r3.root, "--change", first), messages.t2_not_updated(later, ["src/a.py"], KEY))


@item(27, "an empty map examines zero pairs and says so")
def test_empty_map() -> None:
    """An empty map is zero pairs examined: on a branch, on a repository whose only branch is `master`
    with no remote, where a map meets the trunk's C12, and with no commit yet; a flag's ref still
    resolved, an unknown one the C12."""
    r = repo(own())
    branch(r.root)
    commit(r.root, "code", {"src/a.py": "2\n"})
    green_scan(scan(r.root), EMPTY)
    # red→green: with zero pairs the trunk is not looked up — a repository whose only branch is master,
    # no remote, is green, where a map would meet the C12 of a trunk found nowhere
    r2 = repo(own())
    git(r2.root, "branch", "-M", "master")
    green_scan(scan(r2.root), EMPTY)
    r3 = repo(with_map())
    git(r3.root, "branch", "-M", "master")
    broken(scan(r3.root), no_trunk(r3.root))
    # a flag's ref is still resolved: an unknown one is the failure it is with a map, a known one green
    broken(
        scan(r2.root, "--since", "nope"),
        f"BROKEN: --since names 'nope', which git cannot resolve in {r2.root}: no such ref — fix: name a"
        f" commit, branch or tag this repository has; {SHALLOW}",
    )
    green_scan(scan(r2.root, "--since", "HEAD"), EMPTY)
    green_scan(scan(r2.root, "--change", "HEAD"), EMPTY)
    # no commit yet and zero pairs: the map's count, not the root's
    empty = H.scratch_dir()
    git(empty, "init", "-q")
    (empty / "constitution.yaml").write_text(dials_text(own()), encoding="utf-8")
    green_scan(scan(empty), EMPTY)


# ------------------------------------------------------------------ dials


TRUNK = (
    DIAL + "trunk must be a non-empty string — fix: set trunk: <the branch changes land on>, or remove the"
    " line for main"
)
TRUNK_REMOTE = (
    DIAL + "trunk_remote must be a remote's name: one word, not beginning with a dash — fix: set"
    " trunk_remote: <the remote that holds the trunk, as git remote lists it>, or remove the line for origin"
)


def remote_check_whole_set() -> None:
    """The check on `trunk_remote`, over every code point of C0, DEL and C1, in the first position and in a
    later one, and over the neighbours just outside each range. Called in process, through the dial parser,
    since 130 values each as a gate run would cost minutes for what is one regular expression; the cases of
    `dial_failures` that run the gate end to end hold the C5 text and exit 1 through the real entry point."""
    controls = [chr(c) for c in (*range(0x00, 0x20), 0x7F, *range(0x80, 0xA0))]
    refused = [f"{c}x" for c in controls] + [f"x{c}" for c in controls]
    refused += [" x", "x ", "\xa0x", "x\xa0"]  # white space just outside C0 and C1 is refused as well
    outside = "!~\xa1"  # just outside the ranges, these three are not
    accepted = [f"{c}x" for c in outside] + [f"x{c}" for c in outside]
    if len(controls) != 65 or len(refused) != 134:
        pytest.fail(f"the set is wrong: {len(controls)} controls, {len(refused)} refused values")
    failures = []
    for value in refused:
        try:
            dials.parse({"trunk_remote": value})
        except ConfigurationFailure as failure:
            if "trunk_remote must be a remote's name" not in str(failure):
                failures.append(f"{value!r} is refused with {failure}")
        else:
            failures.append(f"{value!r} is accepted")
    for value in accepted:
        try:
            got = dials.parse({"trunk_remote": value}).trunk_remote
        except ConfigurationFailure as failure:
            failures.append(f"{value!r} is refused with {failure}")
        else:
            if got != value:
                failures.append(f"{value!r} comes back as {got!r}")
    assert not failures, failures[0]


@item(28, "dial failures: each C5 text, a docs path with a trailing slash among them, exit 1")
def test_dial_failures() -> None:
    """One C5 text each, typed by hand, a pair's fix whole: a `docs` path with a trailing slash, one
    leaving the repository by `..`, a backslash path read by the platform's separator. A `trunk_remote`
    that is empty, a number, a list, led by a dash, or holding a space, a tab, a line break, DEL or a
    control character, and one led by a space, a tab or a control character, each through the gate; and, in
    process through the dial parser, every control code point (U+0000 to U+001F, U+007F, U+0080 to U+009F)
    first and later, a space and NBSP refused, `!`, `~` and `¡` accepted."""
    cases: list[tuple[dict[str, object], str]] = [
        (
            own(coverage="x"),
            DIAL + "coverage must be a list of pairs — fix: write it as coverage: [{name: <kebab>, code:"
            " [<patterns>], docs: [<paths>]}]",
        ),
        (own(coverage=["x"]), pair_line(1, "is not a mapping")),
        (
            own(coverage=[{**CORE, "extra": 1}]),
            pair_line(1, "carries the key 'extra', which no pair has (name, code, docs)"),
        ),
        (  # a line break in the key is shown escaped: the line stays one line
            own(coverage=[{**CORE, "a\nb": 1}]),
            pair_line(1, "carries the key 'a\\nb', which no pair has (name, code, docs)"),
        ),
        (
            own(coverage=[{"code": ["src/**"], "docs": ["docs/core.md"]}]),
            pair_line(1, "has no name, or one that is not kebab-case"),
        ),
        (
            own(coverage=[{**CORE, "name": "Core Bad"}]),
            pair_line(1, "has no name, or one that is not kebab-case"),
        ),
        (own(coverage=[CORE, CORE]), pair_line(2, "repeats the name 'core'")),
        (
            own(coverage=[{"name": "core", "docs": ["docs/core.md"]}]),
            pair_line(1, "has no code, or code is not a non-empty list of patterns"),
        ),
        (
            own(coverage=[{"name": "core", "code": [], "docs": ["docs/core.md"]}]),
            pair_line(1, "has no code, or code is not a non-empty list of patterns"),
        ),
        (  # an empty pattern, one of white space and one that is no string are each refused
            own(coverage=[{"name": "core", "code": [""], "docs": ["docs/core.md"]}]),
            pair_line(1, "has no code, or code is not a non-empty list of patterns"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**", "  "], "docs": ["docs/core.md"]}]),
            pair_line(1, "has no code, or code is not a non-empty list of patterns"),
        ),
        (
            own(coverage=[{"name": "core", "code": [3], "docs": ["docs/core.md"]}]),
            pair_line(1, "has no code, or code is not a non-empty list of patterns"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"]}]),
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": [""]}]),
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": ["/abs.md"]}]),
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": ["../x.md"]}]),
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": ["docs/../../x.md"]}]),
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        ),
        (
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": ["docs/"]}]),
            pair_line(1, "names 'docs/', a directory — a pair's documents are files"),
        ),
        (  # a line break in the path stays on one line, shown escaped
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": ["a\nb/"]}]),
            pair_line(1, "names 'a\\nb/', a directory — a pair's documents are files"),
        ),
        (  # a path of over 80 characters stays whole: the reader corrects it
            own(coverage=[{"name": "core", "code": ["src/**"], "docs": [WEIRD_DOC[:-3] + "/"]}]),
            pair_line(1, "names '" + WEIRD_DOC_SHOWN[:-3] + "/', a directory — a pair's documents are files"),
        ),
        (own(trunk=""), TRUNK),
        (own(trunk=3), TRUNK),
        (own(trunk_remote=""), TRUNK_REMOTE),
        (own(trunk_remote=3), TRUNK_REMOTE),
        (own(trunk_remote=["origin"]), TRUNK_REMOTE),
        (own(trunk_remote="-x"), TRUNK_REMOTE),
        (own(trunk_remote="a b"), TRUNK_REMOTE),
        (own(trunk_remote="x\ty"), TRUNK_REMOTE),
        (own(trunk_remote="x\ny"), TRUNK_REMOTE),  # a line break: the failure stays one line
        (own(trunk_remote="x\x07y"), TRUNK_REMOTE),  # a control character
        (own(trunk_remote="\x7f"), TRUNK_REMOTE),  # DEL
        (own(trunk_remote="a\x00b"), TRUNK_REMOTE),  # the first of C0
        (own(trunk_remote="a\x1fb"), TRUNK_REMOTE),  # the last of C0
        (own(trunk_remote="a\x85b"), TRUNK_REMOTE),  # a C1 control character
        (own(trunk_remote="a\x9fb"), TRUNK_REMOTE),  # the last of C1
        (own(trunk_remote=" x"), TRUNK_REMOTE),  # the first character is held by a class of its own:
        (own(trunk_remote="\x07x"), TRUNK_REMOTE),  # white space, a control character and a tab,
        (own(trunk_remote="\tx"), TRUNK_REMOTE),  # each of them first
        (
            own(declaration_key="No Doc"),
            DIAL + "declaration_key must be a trailer key: letters, digits and hyphens — fix: set"
            " declaration_key: No-Doc-Impact, or remove the line",
        ),
        (
            own(working_files="x"),
            DIAL + "working_files must be a list of patterns — fix: write it as working_files:"
            " [<gitignore patterns>], or remove the line",
        ),
    ]
    for patch, failure in cases:
        broken(scan(repo(patch).root), failure)
    remote_check_whole_set()
    # a backslash is a separator only where the platform says so: there `..\x.md` leaves the repository,
    # elsewhere it is one file name and stays inside (it was refused everywhere before)
    escaping = scan(repo(own(coverage=[{**CORE, "docs": ["..\\x.md"]}])).root)
    if os.sep == "\\":
        broken(
            escaping,
            pair_line(1, "has no docs, or docs is not a non-empty list of repository-relative paths"),
        )
    else:
        first = escaping.stderr.splitlines()[0] if escaping.stderr else ""
        named = (  # past the dials, the one thing wrong is that no such document is at HEAD
            "BROKEN: constitution.yaml: const-task-close.coverage[core] names the document ..\\\\x.md, which"
            " does not exist at HEAD ("
        )
        assert escaping.code == 1 and first.startswith(named), first[:200]


@item(29, "a pattern git would misread, in code and in working_files")
def test_unreadable_patterns() -> None:
    fix = (
        " — fix: a pattern may not start with '#' (a comment to git) nor contain a line break; "
        "escape a leading # as \\# bare or in single quotes, "
        "as \\\\# in double quotes, and remove a line break"
    )
    broken(
        scan(repo(with_map({**CORE, "code": ["#src/**"]})).root),
        DIAL + "coverage[core].code holds a pattern git would not read as one: '#src/**'" + fix,
    )
    broken(
        scan(repo(own(working_files=["#x"])).root),
        DIAL + "working_files holds a pattern git would not read as one: '#x'" + fix,
    )


@item(30, "working_files: tracked matches are a note, untracked ones are not")
def test_working_files_note() -> None:
    r = repo(own(working_files=["notes/**"]), files={"notes/todo.md": "x\n"})
    r.write("notes/untracked.md", "y\n")
    result = scan(r.root)
    note = (
        "note: 1 tracked file(s) match working_files (notes/todo.md) — a task's working files are deleted"
        " at its close; keep one only with a reason"
    )
    odd = "notes/w\nx\\y" + "p" * 80 + ".md"  # a path over 80 characters: whole, escaped
    odd_run = scan(repo(own(working_files=["notes/**"]), files={odd: "x\n"}).root)
    odd_note = (
        "note: 1 tracked file(s) match working_files (notes/w\\nx\\\\y" + "p" * 80 + ".md) — a task's"
        " working files are deleted at its close; keep one only with a reason"
    )
    has_line(result, note)
    has_line(odd_run, odd_note)


@item(31, "a misspelt dial, trunk_remote among them, is a configuration failure")
def test_misspelt_dial() -> None:
    broken(scan(repo(own(covrage=[])).root), DIAL + "covrage" + UNKNOWN_DIAL_FIX)
    broken(scan(repo(own(trunk_remot="upstream")).root), DIAL + "trunk_remot" + UNKNOWN_DIAL_FIX)


# ------------------------------------------------------------------ texts and shape


@item(
    32,
    "golden lines of T1–T4, X1, X2, the trailing-slash C5, the count forms and the ellipsis of T1 and"
    " T2, typed by hand",
)
def test_golden_lines() -> None:
    """Typed by hand: a case that compares with what a message function returns cannot catch a
    wrong text."""
    r = repo(with_map())
    r.write("scratch.txt", "x\n")
    tree = hook(r.root).stderr
    second = hook(r.root, active=True).stdout
    (r.root / "scratch.txt").unlink()
    branch(r.root)
    where = "commit " + commit(
        r.root, "wrong\n\n" + f"{KEY}: nosuch — reason\n{KEY}: core\n", {"src/a.py": "2\n"}
    )
    out = scan(r.root).stdout
    spelt = repo(with_map())
    branch(spelt.root)
    odd_where = "commit " + commit(  # a line break inside a declaration's value stays on one line
        spelt.root, "wrong\n\n" + f"{KEY}: nosuch — a\rb\n", {"src/a.py": "2\n"}
    )
    odd = scan(spelt.root).stdout
    cut = repo(with_map())
    branch(cut.root)
    cut_where = "commit " + commit(  # a value of 95 characters with a backslash points only: cut at 80
        cut.root, "wrong\n\n" + f"{KEY}: nosuch — q\\" + "z" * 84 + "\n", {"src/a.py": "2\n"}
    )
    cut_out = scan(cut.root).stdout
    x1 = scan(repo(with_map({**CORE, "docs": ["docs/none.md"]})).root).stderr
    x2 = scan(repo(with_map({**CORE, "docs": ["docs"]})).root).stderr
    slash = scan(repo(with_map({**CORE, "docs": ["docs/"]})).root).stderr
    many = repo(own())
    for n in range(1, 7):
        many.write(f"s{n}.txt", "x\n")
    six = hook(many.root).stderr  # one more path than T1 lists
    wide = repo(with_map())
    branch(wide.root)
    commit(wide.root, "four", {"src/a.py": "2\n", "src/b.py": "b\n", "src/c.py": "c\n", "src/d.py": "d\n"})
    four = scan(wide.root).stdout  # one more path than T2 lists
    five = repo(own())
    for n in range(1, 6):
        five.write(f"s{n}.txt", "x\n")
    all_five = hook(five.root).stderr  # as many paths as T1 lists: no ellipsis
    exact = repo(with_map())
    branch(exact.root)
    commit(exact.root, "three", {"src/a.py": "2\n", "src/b.py": "b\n", "src/c.py": "c\n"})
    three = scan(exact.root).stdout  # as many paths as T2 lists: no ellipsis
    two_docs = repo(
        with_map({**CORE, "docs": ["docs/core.md", "docs/api.md"]}), files={"docs/api.md": "# api\n"}
    )
    branch(two_docs.root)
    commit(two_docs.root, "code", {"src/a.py": "2\n"})
    both = scan(two_docs.root).stdout  # a pair of two documents names both, in the headline and the fix
    pairs = repo(with_map(CORE, {"name": "guide", "code": ["guide/**"], "docs": ["docs/guide.md"]}))
    pairs.write("docs/guide.md", "# guide\n")
    commit(pairs.root, "the guide's page")
    branch(pairs.root)
    pairs_where = "commit " + commit(
        pairs.root, "wrong\n\n" + f"{KEY}: nosuch — reason\n", {"README.md": "x\n"}
    )
    named = scan(pairs.root).stdout  # T3 lists every pair of the map
    literals = [
        (
            f'RED: {odd_where}: "No-Doc-Impact: nosuch — a\\rb" names no pair of the coverage map'
            " (pairs: core)",
            odd,
        ),
        (
            f'RED: {cut_where}: "No-Doc-Impact: nosuch — q\\\\'
            + "z" * 69
            + '… [95 characters]" names no pair'
            " of the coverage map (pairs: core)",
            cut_out,
        ),
        ("RED: the working tree is dirty at turn end — 1 path(s): ?? scratch.txt", tree),
        (
            "  why: rollback points live in git, not in the chat's rewind, which does not see edits made through the shell, a script or a subagent — work not committed did not happen",  # noqa: E501 — a golden line is typed whole
            tree,
        ),
        (
            "  fix: leave files outside your change that you asked the user what to do with, and say so; stash other files that must not be committed: git stash push -u -m '<why>' -- <paths>; commit the rest, half-done work named so in the message: git add <paths> && git commit -m '<what changed and why>'; this is asked once per turn",  # noqa: E501 — a golden line is typed whole
            tree,
        ),
        ("RED: 1 finding — the working tree examined (1 path(s) dirty)\n" + POINTER_HOOK, tree),
        (
            "GREEN: const-task-close: the working tree examined — 1 path(s) dirty; a stop hook already continued this turn once, so it is not asked again and the turn ends",  # noqa: E501 — a golden line is typed whole
            second,
        ),
        (
            "RED: core: the change touches 1 path(s) this pair describes (src/a.py) and none of its document(s): docs/core.md",  # noqa: E501 — a golden line is typed whole
            out,
        ),
        (
            "  why: task close is a single act: code and the current-state documents that describe it change together, or the change says why the documents stand",  # noqa: E501 — a golden line is typed whole
            out,
        ),
        (
            '  fix: update docs/core.md in this change, or declare no impact: add the trailer "No-Doc-Impact: core — <why the documents are unaffected>" to a commit of the range, in its last paragraph, where every line is Key: value — or the same line on its own in the pull request\'s description, given to the scan with --body <file>',  # noqa: E501 — a golden line is typed whole
            out,
        ),
        (
            f'RED: {where}: "No-Doc-Impact: nosuch — reason" names no pair of the coverage map (pairs: core)',
            out,
        ),
        ("  why: a declaration must name what it declares unaffected, or it declares nothing", out),
        ("  fix: name one of the pairs before the dash, or remove the line", out),
        (f'RED: {where}: "No-Doc-Impact: core" carries no reason', out),
        ("  why: a declaration is a judgment; the reason is what a reviewer reads", out),
        ("  fix: write it as No-Doc-Impact: core — <why the documents are unaffected>", out),
        ("RED: 3 finding(s) — 1 pair(s) examined over 1 commit(s), ", out),
        (POINTER_SCAN, out),
        (
            "BROKEN: constitution.yaml: const-task-close.coverage[core] names the document docs/none.md, which does not exist at HEAD (",  # noqa: E501 — a golden line is typed whole
            x1,
        ),
        (
            " — fix: correct the path, or create the document; a pair whose document is gone describes nothing",  # noqa: E501 — a golden line is typed whole
            x1,
        ),
        (
            "BROKEN: constitution.yaml: const-task-close.coverage[core] names docs, which is a directory at HEAD (",  # noqa: E501 — a golden line is typed whole
            x2,
        ),
        (
            " — fix: name the document file; a change names files, so a directory can never count as updated",  # noqa: E501 — a golden line is typed whole
            x2,
        ),
        (
            "BROKEN: constitution.yaml: const-task-close.coverage[1] names 'docs/', a directory — a pair's documents are files — fix: write the pair as ",  # noqa: E501 — a golden line is typed whole
            slash,
        ),
        (
            "RED: the working tree is dirty at turn end — 6 path(s): ?? s1.txt, ?? s2.txt, ?? s3.txt, ?? s4.txt, ?? s5.txt, …",  # noqa: E501 — a golden line is typed whole
            six,
        ),
        (
            "RED: core: the change touches 4 path(s) this pair describes (src/a.py, src/b.py, src/c.py, …) and none of its document(s): docs/core.md",  # noqa: E501 — a golden line is typed whole
            four,
        ),
    ]
    missing = [text for text, haystack in literals if text not in haystack]
    assert not missing, f"missing: {missing[0]!r}"
    whole_lines = [  # each a line of its own: a prefix added or a part cut would not pass
        (
            "RED: the working tree is dirty at turn end — 5 path(s): ?? s1.txt, ?? s2.txt, ?? s3.txt, ?? s4.txt, ?? s5.txt",  # noqa: E501 — a golden line is typed whole
            all_five,
        ),
        (
            "RED: core: the change touches 3 path(s) this pair describes (src/a.py, src/b.py, src/c.py) and none of its document(s): docs/core.md",  # noqa: E501 — a golden line is typed whole
            three,
        ),
        (
            "RED: core: the change touches 1 path(s) this pair describes (src/a.py) and none of its document(s): docs/core.md, docs/api.md",  # noqa: E501 — a golden line is typed whole
            both,
        ),
        (
            '  fix: update docs/core.md, docs/api.md in this change, or declare no impact: add the trailer "No-Doc-Impact: core — <why the documents are unaffected>" to a commit of the range, in its last paragraph, where every line is Key: value — or the same line on its own in the pull request\'s description, given to the scan with --body <file>',  # noqa: E501 — a golden line is typed whole
            both,
        ),
        (
            f'RED: {pairs_where}: "No-Doc-Impact: nosuch — reason" names no pair of the coverage map'
            " (pairs: core, guide)",
            named,
        ),
    ]
    missing = [text for text, haystack in whole_lines if text not in haystack.splitlines()]
    assert not missing, f"missing: {missing[0]!r}"
    count_forms_abbreviated()


def count_forms_abbreviated() -> None:
    """The count line shows each commit as git abbreviates it: at the length core.abbrev sets, and, where
    git cannot shorten a commit, its first seven characters."""
    r = repo(with_map())
    git(r.root, "config", "core.abbrev", "12")
    branch(r.root)
    commit(r.root, "code and page", {"src/a.py": "2\n", "docs/core.md": "# core 2\n"})
    base, tip = short(r.root, "main"), short(r.root)
    assert len(base) == len(tip) == 12, (base, tip)
    green_scan(scan(r.root), tail(1, 1, base, tip))
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its other calls to")
    full = [git(r.root, "rev-parse", ref).stdout.strip() for ref in ("main", "HEAD")]
    unshortened = scan(r.root, env=fake_git(real, "rev-parse", when="--short"))
    green_scan(unshortened, tail(1, 1, full[0][:7], full[1][:7]))


@item(33, "the hooks file's shape: Stop, SessionStart and SubagentStart, one handler each")
def test_hooks_file_shape() -> None:
    hooks = json.loads((SCRIPTS.parent / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    wanted = {
        "Stop": ["${CLAUDE_PLUGIN_ROOT}/scripts/check-task-close.sh"],
        "SessionStart": ["${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh"],
        "SubagentStart": ["${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh", "--subagent"],
    }
    if list(hooks["hooks"]) != list(wanted):
        pytest.fail(json.dumps(hooks))
    for event, args in wanted.items():
        groups = hooks["hooks"][event]
        if len(groups) != 1 or "matcher" in groups[0] or len(groups[0]["hooks"]) != 1:
            pytest.fail(f"{event}: not one handler without a matcher")
        handler = groups[0]["hooks"][0]
        script = SCRIPTS / args[0].removeprefix("${CLAUDE_PLUGIN_ROOT}/scripts/")
        if (
            handler["type"] != "command"
            or handler["command"] != "sh"
            or handler["args"] != args
            or type(handler["timeout"]) is not int
            or not script.is_file()
        ):
            pytest.fail(f"{event}: {json.dumps(handler)}")


@item(
    41,
    "the session-start pointer line and the subagent's JSON object: exact text, stated size, the skills"
    " it names exist",
)
def test_skill_pointer_printed() -> None:
    """The session-start pointer: exit 0, the line as typed here and a line break, nothing on stderr;
    with --subagent one JSON object carrying the line; of the size the module document states; and
    each skill it names is a folder under skills/."""
    plain = subprocess.run(
        [H.sh, str(SCRIPTS / "print-skill-pointer.sh")], capture_output=True, text=True, check=False
    )
    if plain.returncode != 0 or plain.stdout != SKILL_POINTER + "\n" or plain.stderr != "":
        pytest.fail(repr(plain))
    sub = subprocess.run(
        [H.sh, str(SCRIPTS / "print-skill-pointer.sh"), "--subagent"],
        capture_output=True,
        text=True,
        check=False,
    )
    if sub.returncode != 0 or sub.stderr != "" or not sub.stdout.endswith("\n"):
        pytest.fail(repr(sub))
    parsed = json.loads(sub.stdout)
    wanted = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": SKILL_POINTER}}
    if parsed != wanted:
        pytest.fail(f"the subagent object is {parsed!r}")
    size = len(SKILL_POINTER)
    stated = re.search(
        r"pointer line, (\d+) characters", (SCRIPTS.parent.parent / "MODULE.md").read_text(encoding="utf-8")
    )
    if not stated or int(stated.group(1)) != size:
        pytest.fail(f"the module document states another size than {size}")
    named = re.findall(r"the skill const-task-close:([a-z-]+)", SKILL_POINTER)
    if len(named) != 2 or not all((SCRIPTS.parent / "skills" / name).is_dir() for name in named):
        pytest.fail(f"a skill the line names has no folder under skills/: {named}")


@item(
    34,
    "the skill descriptions' sizes, each with its trigger and its advisory line, save the one only the user"
    " starts; the install note's example accepted as it stands",
)
def test_skills_and_install_note() -> None:
    root = SCRIPTS.parent
    sizes: dict[str, int] = {}
    for name in ("close-task", "commit-before-edit"):
        text = (root / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        front = yaml.safe_load(text.split("---")[1])
        if front["name"] != name or not (0 < len(front["description"]) <= 1536):
            pytest.fail(f"{name}: name or description size")
        if "Use when " not in front["description"] or "Advisory:" not in front["description"]:
            pytest.fail(f"{name}: the description carries no 'Use when ' trigger or no 'Advisory:' line")
        sizes[name] = len(front["description"])
    stated = re.search(
        r"skill listing, (\d+) and (\d+) characters", (root.parent / "MODULE.md").read_text(encoding="utf-8")
    )
    if not stated or (int(stated.group(1)), int(stated.group(2))) != tuple(sizes.values()):
        pytest.fail(f"the module document states other sizes than {sizes}")
    front = yaml.safe_load((root / "skills/diagnose/SKILL.md").read_text(encoding="utf-8").split("---")[1])
    size, document = len(front["description"]), (root.parent / "MODULE.md").read_text(encoding="utf-8")
    assert front["name"] == "diagnose" and front["disable-model-invocation"] is True, front
    assert f"The description of `diagnose`, {size} characters, " in document, f"its size is {size}"
    install = (root / "INSTALL.md").read_text(encoding="utf-8")
    block = install.split("```yaml", 1)[1].split("```", 1)[0]
    example = yaml.safe_load(block)
    r = repo(example, files={"docs/design/api.md": "# api\n", "docs/design/build.md": "# build\n"})
    expect(scan(r.root), 0, "GREEN: const-task-close: 2 pair(s) examined over ", "stdout")


SETTINGS_MARK = '<a id="dials"></a>\n## Settings\n'
LIST_MARK = "A change of the module's behaviour is a change of one dial."


def install_settings() -> tuple[set[str], str]:
    """The section "Settings" of the install note: the dial keys that its `yaml` examples show under the
    module's namespace, a commented key included, and the list that follows the sentence opening it."""
    text = (SCRIPTS.parent / "INSTALL.md").read_text(encoding="utf-8")
    section = text.split(SETTINGS_MARK, 1)[1].split("\n## ", 1)[0]
    shown: set[str] = set()
    for block in re.findall(r"```yaml\n(.*?)```", section, re.DOTALL):
        inside = None
        for line in block.splitlines():
            stripped = line.lstrip(" ")
            indent = len(line) - len(stripped)
            if stripped.split("#")[0].rstrip() == f"{NS}:":
                inside = indent
            elif inside is not None and stripped and indent <= inside:
                inside = None
            elif inside is not None and indent == inside + 2:
                shown.update(re.findall(r"^(?:# )?([a-z_]+):", stripped))
    items: list[str] = []
    for line in section.split(LIST_MARK, 1)[1].splitlines():
        if line.startswith(("- ", "  ")):
            items.append(line)
        elif items and line.strip():
            break  # the sentence that closes the list is no item of it
    return shown, "\n".join(items)


@item(48, "the gate's dial keys, the dials table and the install note's settings agree")
def test_dial_keys_agree() -> None:
    """One set of dial keys in four places: the keys the gate reads (`KEYS`), the rows of the dials
    table of the module document, the keys the install note's example shows, a commented one included,
    and the dials the list after the example names in a code span. A dial the gate reads and a page
    leaves out is red, and so is a key the table or an example keeps that the gate does not read."""
    known = set(dials.KEYS)
    document = (SCRIPTS.parent.parent / "MODULE.md").read_text(encoding="utf-8")
    table = document.split("\n## 7. Dials\n", 1)[1].split("\n## ", 1)[0]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table, re.MULTILINE))
    shown, listing = install_settings()
    listed = {key for key in known | rows | shown if f"`{key}`" in listing}

    def differs(found: set[str]) -> str:
        return f"missing {sorted(known - found)}, unknown {sorted(found - known)}"

    assert rows == known, f"the dials table of MODULE.md: {differs(rows)}"
    assert shown == known, f"the examples of the install note: {differs(shown)}"
    assert listed == known, f"the list after the examples of the install note: {differs(listed)}"


def wrong_store(root: Path, wanted: str) -> tuple[bool, str] | None:
    """None when the repository is in the wanted ref store; else the red of the half that needed it —
    a git before 2.45 knows neither the option nor the variable, and the half is red, never a crash."""
    found = git(root, "rev-parse", "--show-ref-format")
    store = found.stdout.strip() if found.returncode == 0 else f"unreadable ({found.stderr.strip()})"
    if store == wanted:
        return None
    return (
        False,
        f"this half needs the {wanted} ref store, found: {store} — git 2.45 or newer is needed for this half",
    )


def zeroed_ref_half(failure: str) -> None:
    """A ref file of forty zeros, written by hand, in a repository of the files store."""
    zero = repo(with_map(), ref_format="files")
    if (red := wrong_store(zero.root, "files")) is not None:
        pytest.fail(red[1])
    (zero.root / ".git" / "refs" / "heads" / "main").write_text("0" * 40 + "\n", encoding="utf-8")
    result = scan(zero.root)
    ok = result.code == 1 and result.stderr.startswith(failure)
    assert ok, f"files store, zeroed ref: {result.code}: {result.stderr}"
    # the detail is git's own line for the branch's ref, as `git show-ref --verify` says it
    said = git(zero.root, "show-ref", "--verify", "--quiet", "refs/heads/main").stderr.splitlines()
    assert said, "git show-ref said nothing of the zeroed ref"
    broken(result, f"{failure}{zero.root}: {said[0]} — fix: repair what git names in the message; {SHALLOW}")


def detached_head_halves(failure: str) -> None:
    """A detached HEAD at a tree, not a commit: the detail is git's own line for `HEAD^{commit}`, asked
    without --quiet. And a branch whose ref git reports with exit 1 and words is no unborn branch: the
    failure carries git's words, through a fake git that says them."""
    tree = repo(with_map())
    sha = git(tree.root, "rev-parse", "HEAD^{tree}").stdout.strip()
    (tree.root / ".git" / "HEAD").write_text(sha + "\n", encoding="utf-8")
    said = git(tree.root, "rev-parse", "--verify", "HEAD^{commit}").stderr.splitlines()
    assert said, "git rev-parse said nothing of a HEAD at a tree"
    broken(
        scan(tree.root),
        f"{failure}{tree.root}: {said[0]} — fix: repair what git names in the message; {SHALLOW}",
    )
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its other calls to")
    zero = repo(with_map(), ref_format="files")
    (zero.root / ".git" / "refs" / "heads" / "main").write_text("0" * 40 + "\n", encoding="utf-8")
    planted = "fatal: planted show-ref failure"
    broken(
        scan(zero.root, env=fake_git(real, "show-ref", planted, code=1)),
        f"{failure}{zero.root}: {planted} — fix: repair what git names in the message; {SHALLOW}",
    )


def missing_object_half(failure: str) -> None:
    """A ref to a commit whose object is gone, made through git alone, in a repository of the
    reftable store."""
    gone = repo(with_map(), ref_format="reftable")
    if (red := wrong_store(gone.root, "reftable")) is not None:
        pytest.fail(red[1])
    tree = git(gone.root, "write-tree")
    dangling = git(gone.root, "commit-tree", "-m", "gone", tree.stdout.strip())
    sha = dangling.stdout.strip()
    update = git(gone.root, "update-ref", "refs/heads/main", sha)
    if tree.returncode or dangling.returncode or update.returncode:
        pytest.fail(
            "reftable store, the missing object could not be made: "
            f"{tree.stderr}{dangling.stderr}{update.stderr}"
        )
    loose = gone.root / ".git" / "objects" / sha[:2] / sha[2:]
    if not loose.exists():
        pytest.fail(f"reftable store, the commit {sha} is not a loose object to delete")
    loose.unlink()
    result = scan(gone.root)
    ok = result.code == 1 and result.stderr.startswith(failure)
    assert ok, f"reftable store, missing object: {result.code}: {result.stderr}"


@item(36, "an orphan branch is unborn; a HEAD git cannot read is a configuration failure")
def test_broken_head() -> None:
    """A HEAD git cannot read is a configuration failure, never 'nothing landed'; an orphan branch
    in a repository with commits is unborn, and nothing landed on it. Two broken HEADs, each in a
    repository whose ref store the item chose: a zeroed ref file, written by hand, in the files store; a
    ref to a commit whose object is gone, made through git alone, in the reftable store. Each exits 1 with
    the range's C12 line. Each half checks the store it runs in, which needs git 2.45 or newer: on an older
    git the half is red and the runner goes on. The zeroed ref's line carries git's own words for the ref;
    a detached HEAD at a tree carries git's words for `HEAD^{commit}`; a ref git reports with exit 1 and
    words, through a fake git, is no unborn branch."""
    r = repo(with_map())
    git(r.root, "checkout", "-q", "--orphan", "fresh")
    green_scan(scan(r.root), rooted(1, "HEAD"))
    failure = "BROKEN: git could not read the range HEAD..HEAD in "

    zeroed_ref_half(failure)
    missing_object_half(failure)
    detached_head_halves(failure)


@item(
    38,
    "red→green: a docs path naming a directory is refused, a trailing slash at the read and a tree at"
    " HEAD by the scan; the file named, the change is examined",
)
def test_directory_named_as_document() -> None:
    """A pair naming a directory could never be updated — a change names files — so it is refused
    before any range is judged: a trailing slash at the read, a tree at HEAD by the scan. The file
    named, the same change is examined."""
    r = repo(with_map({**CORE, "docs": ["docs/"]}))
    branch(r.root)
    commit(r.root, "code", {"src/a.py": "2\n"})
    broken(scan(r.root), pair_line(1, "names 'docs/', a directory — a pair's documents are files"))
    commit(r.root, "the tree", {"constitution.yaml": dials_text(with_map({**CORE, "docs": ["docs"]}))})
    broken(scan(r.root), messages.x2_document_is_directory("core", "docs", short(r.root)).render())
    commit(r.root, "the file", {"constitution.yaml": dials_text(with_map()), "docs/core.md": "# 2\n"})
    green_scan(scan(r.root), tail(1, 3, short(r.root, "main"), short(r.root)))


@item(37, "two histories with no common commit: the range failure says so in words")
def test_unrelated_histories() -> None:
    """git merge-base exits 1 in silence for two histories with no common commit; the failure says so."""
    r = repo(with_map())
    git(r.root, "checkout", "-q", "--orphan", "other")
    commit(r.root, "another root", {"z.txt": "z\n"})
    other = short(r.root)
    checkout(r.root, "main")
    result = scan(r.root, "--since", "other")
    broken(
        result,
        f"BROKEN: git could not read the range {other}..{short(r.root)} in {r.root}: the two histories"
        f" share no commit — fix: repair what git names in the message; {SHALLOW}",
    )


def fake_git(
    real: str, failing: str, said: str | None = None, when: str = "", code: int = 128
) -> dict[str, str]:
    """A git first on PATH that fails one subcommand with the line it says and the exit `code`, 128 as git
    does, and hands every other to the real one; with `when`, only a call whose arguments hold that text. Its
    calls run with no
    clock (`git_patch`, `unclocked`): the fake is a file just written, whose first start on a loaded machine
    has taken longer than the 3 s a hook gives git, which would end the hook before the planted failure."""
    line = f"fatal: planted {failing} failure" if said is None else said
    script = H.scratch_dir() / "git"
    script.write_text(
        f'#!/bin/sh\nif [ "$1" = "{failing}" ]; then\n  case "$*" in *{when}*)\n'
        f"  printf '%s\\n' {shlex.quote(line)} >&2; exit {code};;\n  esac\nfi\n"
        f'exec {shlex.quote(real)} "$@"\n',
        encoding="utf-8",
    )
    script.chmod(0o755)
    return {"PATH": f"{script.parent}{os.pathsep}{os.environ['PATH']}", **git_patch(H, unclocked=True)[0]}


CLOSING = "until then neither the tree at turn end nor a change's documents are checked"


@item(
    40,
    "the install-failure lines, C1, C2, C14 and C15, close with this gate's own clause, never the write"
    " gates', C12.11 keeps the default; the entry files hold it four times",
)
def test_closing_is_the_gates_own() -> None:
    """Every install-failure line closes with this gate's own clause, never the write gates' "until then
    Markdown writes pass unchecked": C1 (no python3, the POSIX entry), C2 (PyYAML missing, in the scan
    and in the hook), C14 (an interpreter below the floor, run by a version it is told it has) and C15
    (the shared package missing for python3), each line typed whole; C12.11 (a library that raises
    otherwise, in the scan and in the hook) keeps the shared default "until it is fixed this check does not
    run"; and the entry files' source holds the clause exactly four times, once per entry text (C1, C14,
    C15) and once as the clause the Python entry file hands to the version check of the shared package
    (C16, C17), and "Markdown writes" nowhere."""
    r = repo(with_map())
    problems: list[str] = []

    def line_of(label: str, result: Result, whole: str | None = None, ends: str = CLOSING) -> None:
        first = result.stderr.splitlines()[0] if result.stderr else ""
        right = first == whole if whole is not None else first.endswith(" — " + ends)
        if result.code != 1 or not right or "Markdown writes" in result.stdout + result.stderr:
            problems.append(f"{label}: exit {result.code}: {result.stderr.strip()[:400]}")

    tools = H.scratch_dir()  # a PATH holding only sh, dirname and git: no python3
    for tool in ("sh", "dirname", "git"):
        found = shutil.which(tool)
        assert found, tool
        os.symlink(found, tools / tool)
    line_of(
        "C1",
        H.run_gate(stop_json(r.root), env={"PATH": str(tools)}),
        "BROKEN: const-task-close needs python3 — fix: install Python 3.12 or newer"
        f" (https://www.python.org/downloads/) — {CLOSING}",
    )
    shadow = H.scratch_dir()  # PyYAML hidden: the shared C2, its closing clause the identity's
    (shadow / "yaml.py").write_text("raise ImportError('simulated absence')\n", encoding="utf-8")
    for label, result in (
        ("C2 scan", scan(r.root, env={"PYTHONPATH": str(shadow)})),
        ("C2 hook", hook(r.root, env={"PYTHONPATH": str(shadow)})),
    ):
        line_of(
            label,
            result,
            "BROKEN: const-task-close needs PyYAML — fix: run: python3 -m pip install -r"
            f" '{SCRIPTS.parent / 'requirements.txt'}' — {CLOSING}",
        )
    broken_yaml = H.scratch_dir()  # a library that fails otherwise: C12.11 keeps the shared default clause
    (broken_yaml / "yaml.py").write_text("raise RuntimeError('simulated defect')\n", encoding="utf-8")
    for label, result in (
        ("C12.11 scan", scan(r.root, env={"PYTHONPATH": str(broken_yaml)})),
        ("C12.11 hook", hook(r.root, env={"PYTHONPATH": str(broken_yaml)})),
    ):
        line_of(
            label,
            result,
            "BROKEN: unexpected failure inside the checker: RuntimeError: simulated defect — fix: this is a"
            " defect of the gate, not of the repository; report it, with the traceback below, to whoever"
            " maintains the plugin — until it is fixed this check does not run",
        )
    entry = SCRIPTS / "check-task-close.py"  # the entry file run as an interpreter of 3.11 would run it
    lowered = (
        "import sys; sys.version_info = (3, 11, 0); path = sys.argv[1]; "
        "exec(compile(open(path).read(), path, 'exec'), {'__name__': '__main__', '__file__': path})"
    )
    line_of(
        "C14",
        H.run_gate("", command=[sys.executable, "-c", lowered, str(entry)]),
        "BROKEN: const-task-close needs Python 3.12 or newer, found 3.11 — fix: install a current Python 3"
        f" (https://www.python.org/downloads/) and put it first on PATH — {CLOSING}",
    )
    line_of(
        "C15",
        H.run_gate(  # the harness's shared folder left out, and no site-packages
            stop_json(r.root),
            env={"PYTHONPATH": ""},
            command=[sys.executable, "-S", str(entry)],
            shared=False,
        ),
        "BROKEN: const-task-close needs the Python package constitution-layer-kit 2.13.0 or a later 2.x"
        " release, and python3 cannot import it — fix: install it for python3 as"
        f" {SCRIPTS.parent / 'INSTALL.md'} says — {CLOSING}",
    )
    sources = "".join(
        (SCRIPTS / name).read_text(encoding="utf-8")
        for name in ("check-task-close.sh", "check-task-close.py")
    )
    if sources.count(CLOSING) != 4 or "Markdown writes" in sources:
        problems.append(
            f"entry files: the clause {sources.count(CLOSING)} times, wanted 4; or Markdown writes"
        )
    assert not problems, "; ".join(problems)


@item(39, "git failing on the working tree is a configuration failure, in the hook and in the scan")
def test_unreadable_tree() -> None:
    """git failing on the working tree is a configuration failure in both modes, never a clean tree:
    the hook's git status, the scan's git ls-files."""
    real = shutil.which("git")
    if real is None:
        pytest.fail("no git on PATH for the fake git to hand its other calls to")
    r = repo(own())
    r.write("scratch.txt", "x\n")
    broken(
        hook(r.root, env=fake_git(real, "status")),
        f"BROKEN: git could not read the working tree in {r.root}: fatal: planted status failure — fix:"
        " repair what git names in the message, then check by hand: git -C <that directory> status",
    )
    r2 = repo(with_map())
    branch(r2.root)
    commit(r2.root, "code", {"src/a.py": "2\n"})
    broken(
        scan(r2.root, env=fake_git(real, "ls-files")),
        f"BROKEN: git could not read the working tree in {r2.root}: fatal: planted ls-files failure — fix:"
        " repair what git names in the message, then check by hand: git -C <that directory> status",
    )
    # git's line is the diagnosis the fix says to repair, and the root a path: both whole, escaped
    parent = H.scratch_dir()
    said = "fatal: a\\b " + "w" * 90
    odd = repo(own(), parent=parent)
    odd.write("scratch.txt", "x\n")
    broken(
        hook(odd.root, env=fake_git(real, "status", said)),
        f"BROKEN: git could not read the working tree in {parent}/"
        + WEIRD_DIR_SHOWN
        + ": fatal: a\\\\b "
        + "w" * 90
        + " — fix: repair what git names in the message, then check by hand:"
        " git -C <that directory> status",
    )
    r3 = repo(with_map(), parent=H.scratch_dir())
    branch(r3.root)
    commit(r3.root, "code", {"src/a.py": "2\n"})
    broken(
        scan(r3.root, env=fake_git(real, "merge-base", said)),
        f"BROKEN: git could not read the range {short(r3.root, 'main')}..{short(r3.root)} in"
        f" {r3.root.parent}/"
        + WEIRD_DIR_SHOWN
        + ": fatal: a\\\\b "
        + "w" * 90
        + " — fix: repair what git names in the message; "
        + SHALLOW,
    )


def gate_on(
    action: Write | Edit,
    dials_patch: dict[str, object] | None = None,
    env: dict[str, str] | None = None,
    raw_dials: str | None = None,
    files: dict[str, str] | None = None,
    remove: str | None = None,
) -> tuple[Result, Path]:
    """The consumer prepared and committed — a clean tree, which the hook passes — and, for the
    write the gate blocks, one untracked file left behind."""
    consumer = H.fresh_consumer()
    git(consumer.root, "branch", "-M", "main")
    consumer.write("constitution.yaml", raw_dials if raw_dials is not None else dials_text(dials_patch))
    for rel, text in (files or {}).items():
        consumer.write(rel, text)
    if remove is not None:
        (consumer.root / remove).unlink()
    git(consumer.root, "add", "-A")
    git(consumer.root, "commit", "-q", "--allow-empty", "-m", "prepared")
    if isinstance(action, Write) and action.target == RED.target:
        consumer.write(RED.target, RED.text)
    return H.run_gate(stop_json(consumer.root), env=env), consumer.root


def claim(territory: Sequence[str]) -> dict[str, object]:
    return own()


# ------------------------------------------------------------------ the effect report (items 42 on)
# The rules W1 to W5 of the module's section 13, each run through `effect-report.sh` over transcripts made
# by hand and, for W1 and W3, over a git history made in a scratch repository. The lines are typed by hand.

EFFECT_AT = "2026-11-03T10:00:00.000Z"
EFFECT_CALL = "const-task-close:commit-before-edit"
EFFECT_CLOSE = "const-task-close:close-task"


def tr_tool(sid: str, cwd: Path, call_id: str, name: str, **given: object) -> str:
    block = {"type": "tool_use", "id": call_id, "name": name, "input": given}
    return tr_line("assistant", sid, cwd, EFFECT_AT, message={"role": "assistant", "content": [block]})


def tr_stop_red(sid: str, cwd: Path, plugin: str = "const-task-close", command: str = "command hook") -> str:
    """A red of a Stop hook as Claude Code 2.1.286 records it: a user line marked `isMeta`, the text naming
    the command in brackets and, last, the plugin it comes from."""
    text = (
        f"Stop hook feedback:\n[{command}]: RED: the working tree is dirty"
        f"\n\nThis hook comes from the {plugin}@fixture-marketplace plugin."
    )
    return tr_line("user", sid, cwd, EFFECT_AT, isMeta=True, message={"role": "user", "content": text})


def tr_refusal(sid: str, cwd: Path, call_id: str) -> str:
    """A refusal of a PreToolUse hook of this plugin, recorded in the call's tool result."""
    text = (
        "PreToolUse:Write hook error: [command hook 7]: RED: x"
        "\n\nThis hook comes from the const-task-close@fixture-marketplace plugin."
    )
    block = {"type": "tool_result", "tool_use_id": call_id, "is_error": True, "content": text}
    return tr_line("user", sid, cwd, EFFECT_AT, message={"role": "user", "content": [block]})


def effect_lines(root: Path, sessions: Mapping[str, Sequence[str]] | None = None) -> list[str]:
    """The lines of the report over the sessions, one transcript each; a fake `claude` lists no plugin."""
    folder = H.scratch_dir()
    for name, lines in (sessions or {}).items():
        (folder / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    env = {"CLAUDE_PLUGIN_DATA": str(H.scratch_dir()), **fake_claude(H.scratch_dir(), "echo '[]'\n")}
    result = H.run_gate(
        "",
        args=["--transcripts", str(folder)],
        env=env,
        command=[H.sh, str(SCRIPTS / "effect-report.sh")],
        cwd=root,
    )
    assert result.code == 0, result.stdout + result.stderr
    return result.stdout.splitlines()


@item(
    42,
    "W1: a change of the module's dials is applied, or bypassed by B2 when the map narrows or severity falls",
)
def test_effect_switch_off() -> None:
    """Eight commits of the dials file: a map of two pairs and severity block (applied), one pair removed
    (bypassed), a pattern added to a pair's code (applied), a pattern removed from it (bypassed), severity
    turned to warn (bypassed), the trunk renamed (applied), a map the module's reader refuses (applied, no
    crash) and the map read again (applied). The plugin list names no plugin."""
    r = repo(own())
    core = {"name": "core", "code": ["src/**"], "docs": ["docs/core.md"]}
    extra = {"name": "extra", "code": ["lib/**"], "docs": ["docs/extra.md"]}
    wider = {**core, "code": ["src/**", "app/**"]}
    narrower = {**core, "code": ["app/**"]}
    steps = [
        own(coverage=[core, extra], severity="block"),
        own(coverage=[core], severity="block"),
        own(coverage=[wider], severity="block"),
        own(coverage=[narrower], severity="block"),
        own(coverage=[narrower], severity="warn"),
        own(coverage=[narrower], severity="warn", trunk="trunk"),
        own(coverage="x", severity="warn", trunk="trunk"),  # a map the module's reader refuses
        own(coverage=[narrower], severity="warn", trunk="trunk"),  # and the map read again
    ]
    for number, step in enumerate(steps, start=1):
        commit(r.root, f"step {number}", {"constitution.yaml": dials_text(step)})
    found = effect_lines(r.root)
    assert "  W1 (pattern): 8 moment(s): 5 applied, 3 bypassed, 0 missed — B2 3" in found, found


@item(
    43,
    "W2: after a red at a turn end, a commit or a stash before the next human turn is applied, else B3",
)
def test_effect_after_turn_end_red() -> None:
    """Each session holds a red of the turn-end hook. A commit or a stash before the next human turn is
    applied, whatever acts come between: a commit alone, a look at the tree and a stash, a write of a file and
    then a commit, a bare `git` and then a bare `git stash`, a commit and then a human turn. The end of the
    session with a `rm` only, a `git checkout --` and then a human turn, a human turn first, a look at the
    tree and then a human turn, and a write of a file and then a human turn are bypassed by B3. A refusal of
    a call by this
    plugin and a red of another plugin are no moment. The red is the `isMeta` line the platform writes for a
    Stop hook."""
    root = repo(own()).root
    sid = "s43"

    def case(name: str, *after: str, red: str = "") -> list[str]:
        return [red or tr_stop_red(name, root), *after]

    sessions = {
        "a": case("a", tr_tool("a", root, "1", "Bash", command="git add -A && git commit -qm x")),
        "b": case(
            "b",
            tr_tool("b", root, "1", "Bash", command="git status --short"),
            tr_tool("b", root, "2", "Bash", command="git stash -u"),
        ),
        "c": case(
            "c",
            tr_tool("c", root, "1", "Write", file_path="x.md", content="x"),
            tr_tool("c", root, "2", "Bash", command="git commit -qam done"),
        ),
        "d": case("d", tr_tool("d", root, "1", "Bash", command="rm scratch.txt")),
        "e": case(
            "e",
            tr_tool("e", root, "1", "Bash", command="git checkout -- ."),
            tr_turn("e", root, EFFECT_AT, "x"),
        ),
        "f": case(
            "f", tr_turn("f", root, EFFECT_AT, "stop"), tr_tool("f", root, "1", "Bash", command="git commit")
        ),
        "g": case(
            "g", tr_tool("g", root, "1", "Bash", command="git diff"), tr_turn("g", root, EFFECT_AT, "x")
        ),
        "h": case(
            "h",
            tr_tool("h", root, "1", "Bash", command="rm x"),
            red=tr_refusal("h", root, "r"),
        ),
        "i": case(
            "i",
            tr_tool("i", root, "1", "Bash", command="rm x"),
            red=tr_stop_red("i", root, "another"),
        ),
        # a bare git, then a bare git stash: applied; the git alone is no answer and breaks nothing
        "j": case(
            "j",
            tr_tool("j", root, "1", "Bash", command="git"),
            tr_tool("j", root, "2", "Bash", command="git stash"),
        ),
        # a write of a file is no commit: bypassed
        "k": case(
            "k",
            tr_tool("k", root, "1", "Write", file_path="x.md", content="x"),
            tr_turn("k", root, EFFECT_AT, "x"),
        ),
    }
    assert sid
    found = effect_lines(root, sessions)
    assert "  W2 (pattern): 9 moment(s): 4 applied, 5 bypassed, 0 missed — B3 5" in found, found
    # read alone, so that its outcome cannot cancel another's: the commit right after the red is the
    # answer, and a human turn after it changes nothing
    alone = {
        "m": case(
            "m",
            tr_tool("m", root, "1", "Bash", command="git commit -qam y"),
            tr_turn("m", root, EFFECT_AT, "x"),
        )
    }
    found_alone = effect_lines(root, alone)
    assert "  W2 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed" in found_alone, found_alone


@item(
    44,
    "W3: the range check on each commit of main in a throwaway clone: green applied, red bypassed by B4",
)
def test_effect_escape() -> None:
    """Four commits of main: the fixture, the setup and two merges. One merge changes code with no document
    and no declaration (red, bypassed); the other changes code and its document (green, applied). The scan of
    the current plugin runs on a shared clone at each commit with `--scan --change`, outside the project,
    which stays as it was."""
    r = repo(with_map())
    branch(r.root, "work/a")
    commit(r.root, "code only", {"src/a.py": "2\n"})
    merge(r.root, "work/a")
    branch(r.root, "work/b")
    commit(r.root, "code and page", {"src/a.py": "3\n", "docs/core.md": "# core 2\n"})
    merge(r.root, "work/b")
    before = (
        git(r.root, "status", "--porcelain", "--ignored").stdout,
        sorted(p.name for p in r.root.iterdir()),
    )
    found = effect_lines(r.root)
    assert "  W3 (pattern): 4 moment(s): 3 applied, 1 bypassed, 0 missed — B4 1" in found, found
    after = git(r.root, "status", "--porcelain", "--ignored").stdout, sorted(p.name for p in r.root.iterdir())
    assert after == before, (before, after)


@item(
    45,
    "W4: the first edit after a human turn is applied after a load of commit-before-edit, else missed by B5",
)
def test_effect_commit_before_edit() -> None:
    """The moment is the first call of an editing tool after each human turn. A load of the skill, in full or
    bare, before it makes it applied, and stays so for later turns; none makes it missed. A second edit of
    the same turn, a shell write and a read are no moment. A `MultiEdit` and a `NotebookEdit` are each the
    first edit of their turn."""
    root = repo(own()).root
    s = "s45"
    sessions = {
        "a": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "k", "Skill", skill=EFFECT_CALL),
            tr_tool(s, root, "w1", "Write", file_path="a.md", content="x"),
            tr_tool(s, root, "w2", "Edit", file_path="a.md"),
        ],
        "b": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "w1", "Write", file_path="a.md", content="x"),
            tr_tool(s, root, "w2", "Edit", file_path="a.md"),
            tr_turn(s, root, EFFECT_AT, "more"),
            tr_tool(s, root, "w3", "NotebookEdit", file_path="a.ipynb"),
            tr_tool(s, root, "w4", "Write", file_path="b.md", content="x"),
        ],
        "c": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "k", "Skill", skill="commit-before-edit"),
            tr_tool(s, root, "w1", "Write", file_path="a.md", content="x"),
            tr_turn(s, root, EFFECT_AT, "more"),
            tr_tool(s, root, "w2", "Edit", file_path="a.md"),
        ],
        "d": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "b1", "Bash", command="echo x > a.md"),
            tr_tool(s, root, "r1", "Read", file_path="a.md"),
        ],
        # a MultiEdit and a NotebookEdit are each the first edit of their turn: missed
        "e": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "m1", "MultiEdit", file_path="a.md"),
        ],
        "f": [
            tr_turn(s, root, EFFECT_AT, "go"),
            tr_tool(s, root, "n1", "NotebookEdit", file_path="a.ipynb"),
        ],
    }
    found = effect_lines(root, sessions)
    assert "  W4 (pattern): 7 moment(s): 3 applied, 0 bypassed, 4 missed — B5 4" in found, found


@item(46, "W5: close-task loaded earlier makes a merge applied, none makes it missed by B5")
def test_effect_close_task() -> None:
    """The moment is a shell command that merges: `gh pr merge` or `git merge`, behind `cd`, with options
    of git before the subcommand. A load of the skill earlier in the session, in full or bare, makes it
    applied; none, or a load of the other skill, makes it missed: behind `-C`, `-c`, `--git-dir`,
    `--work-tree`, `--namespace` and `--no-pager`, and behind an assignment. `git merge --abort`,
    `--continue` and `--quit`, `git merge-base`, a log of merges, a quoted phrase and a one-word command
    are no moment."""
    root = repo(own()).root
    s = "s46"
    merge_pr = "cd . && gh pr merge 5 --merge --subject 'Work: x'"
    sessions = {
        "a": [
            tr_tool(s, root, "k", "Skill", skill=EFFECT_CLOSE),
            tr_tool(s, root, "m", "Bash", command=merge_pr),
        ],
        "b": [tr_tool(s, root, "m", "Bash", command="git merge work/x")],
        "c": [
            tr_tool(s, root, "k", "Skill", skill=EFFECT_CALL),
            tr_tool(s, root, "m", "Bash", command="gh pr merge 6"),
        ],
        "d": [
            tr_tool(s, root, "1", "Bash", command="git merge --abort"),
            tr_tool(s, root, "2", "Bash", command="git merge-base main work/x"),
            tr_tool(s, root, "3", "Bash", command="git log --merges"),
            tr_tool(s, root, "4", "Bash", command='echo "gh pr merge 7"'),
            tr_tool(s, root, "5", "Bash", command="git merge --continue"),
            tr_tool(s, root, "6", "Bash", command="git merge --quit"),
            tr_tool(s, root, "7", "Bash", command="ls"),
        ],
        "e": [
            tr_tool(s, root, "k", "Skill", skill="close-task"),
            tr_tool(s, root, "m", "Bash", command="git -C /elsewhere merge --no-ff work/y"),
        ],
    }
    # a merge behind each option git takes before its subcommand, and behind an assignment: missed
    for name, command in {
        "f": "git -c core.editor=true merge work/z",
        "g": "git --git-dir .git merge work/z",
        "h": "git --work-tree . merge work/z",
        "i": "git --namespace x merge work/z",
        "j": "git --no-pager merge work/z",
        "k": "GIT_EDITOR=true git merge work/z",
    }.items():
        sessions[name] = [tr_tool(s, root, "m", "Bash", command=command)]
    found = effect_lines(root, sessions)
    assert "  W5 (pattern): 10 moment(s): 2 applied, 0 bypassed, 8 missed — B5 8" in found, found


def red_range_scan() -> Result:
    """A scan the gate reports, for the shared item about F10: a branch whose one commit touches the map's
    code and none of its documents."""
    r = repo(with_map())
    branch(r.root)
    commit(r.root, "code only", {"src/a.py": "x = 2\n"})
    return scan(r.root)


# The module's other entry files, beside the harness's, each with its clause and closing line typed by hand:
# the shared items about the interpreter's floor and the shared package run each.
ENTRY_FILES = (
    EntryFile("effect-report.py", "", "BROKEN: the report could not run — no rule counted"),
    EntryFile("diagnose.py", "", "BROKEN: the checks could not run — none was made"),
)

SUBJECT = Subject(
    harness=H,
    gate_on=gate_on,
    own=own,
    valid=VALID,
    red=RED,
    red_finding=messages.t1_dirty_tree(RED_LINES),
    green=messages.g1_clean(),
    territory=["docs/notes/**"],
    claim=claim,
    resolves_policies=False,
    judges_envelopes=False,
    event="Stop",
    pattern_dial=PatternDial("working_files", lambda pattern: own(working_files=[pattern])),
    skill="commit-before-edit",  # the skill a red names (F10), typed by hand
    effect="effect-report.sh",
    entries=ENTRY_FILES,
    effect_clause="until then the effect report is not made",  # its C2 clause, typed by hand
    scan_skill="close-task",  # the skill a red of the scan names (F10), typed by hand
    scan_red=red_range_scan,
)
