"""Fixtures of const-change-cost: `python3 -m pytest tests` from the module's folder.

Needs git, Python 3.12+, pytest, the libraries in the plugin's requirements file, and Node with npm: the
items that count run the pinned ccusage, installed once per test session from the plugin's lockfile by
`npm ci --ignore-scripts` into a scratch folder. Without Node, npm or the network the session stops with the
install command and those items fail, never pass. Every item has a stable number: this module's own items
from 1, the items every gate shares from 101.

The transcripts are the comparison's synthetic fixture (res-0015, E3): a parent session `S1` with a
subagent and a workflow agent, and its fork `S2`, fixed ids, round counts, no personal data. Each test
builds its own clone: a git repository with the two logs and the file of counts written by hand, and a
copy of the transcripts.
The count is driven through its real entry, `count-costs.sh`, with a plugin data folder that holds the
installed ccusage and the same lockfile, so that nothing is installed during a test unless it is the point.
The independent count of the items about windows is made apart from ccusage, in this file, from the
fixture's own usage fields.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from bisect import bisect_left
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

import pytest
import yaml
from change_cost_gate import counter as counters
from change_cost_gate import counting, logs, messages, prices, report, setup, start, windows
from change_cost_gate import git as gitpart
from change_cost_gate import model as gate_model
from change_cost_gate.model import PIN, CommitLine, Counted, Key, NotCounted, Reason, Report, StartLine
from constitution_layer_kit import identity
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Finding, Mode
from constitution_layer_kit.output import Output
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import (
    SIGNER,
    Edit,
    Harness,
    Result,
    Write,
    fake_program,
    fake_signer,
)
from constitution_layer_kit.testing.items import EntryFile, Subject, fake_claude, tr_line

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
PLUGIN = SCRIPTS.parent
PINNED = PLUGIN / "ccusage"  # where the manifest and the lockfile of the pin stand, never the plugin root
FIXTURE = Path(__file__).resolve().parent / "fixture" / "projects" / "p"

IDENTITY = start.COUNT  # declared for the whole session by conftest; the expected messages read it
NS = IDENTITY.namespace
H = Harness(SCRIPTS, "count-costs.sh", "count-costs.py", NS)
HS = Harness(SCRIPTS, "session-start.sh", "session-start.py", NS)  # the start hook
HU = Harness(SCRIPTS, "setup-commit-log.sh", "setup-commit-log.py", NS)  # the setup a person runs
HR = Harness(SCRIPTS, "cost-report.sh", "cost-report.py", NS)  # the report a person runs
HE = Harness(SCRIPTS, "effect-report.sh", "effect-report.py", NS)  # the effect report

S1 = "11111111-1111-4111-8111-111111111111"
S2 = "22222222-2222-4222-8222-222222222222"
S3 = "33333333-3333-4333-8333-333333333333"
S4 = "44444444-4444-4444-8444-444444444444"
SONNET = "claude-sonnet-4-5-20250929"
OPUS = "claude-opus-4-5-20251101"
BASE = datetime(2026, 11, 1, 10, 0, 0, tzinfo=UTC)
CLAUSE = "until then no commit is counted"
CLOSING = "BROKEN: the count could not run — no commit was counted"
START_CLAUSE = "until then no session's start is logged, and its commits get no count"
START_CLOSING = "BROKEN: const-change-cost could not log this session's start — its commits will get no count"
SETUP_C2_CLAUSE = "until then no hook of the commit log is written"
SETUP_CLOSING = "BROKEN: the setup could not run — setup-commit-log.sh --check shows what stands"
REPORT_C2_CLAUSE = "until then no report or export is made"
EFFECT_C2_CLAUSE = "until then the effect report is not made"
REPORT_CLOSING = "BROKEN: the report could not run — nothing was shown or written"
EFFECT_CLOSING = "BROKEN: the report could not run — no rule counted"
HOOK_COMMIT = "hook.const-change-cost-commit"
HOOK_MERGE = "hook.const-change-cost-merge"
NPM_HINT = (
    "install Node.js, which brings npm (https://nodejs.org/en/download), and run: npm ci --ignore-scripts"
)
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "LC_ALL": "C"}
KEPT_KEYS = {
    "sha",
    "session",
    "input",
    "output",
    "cache_write",
    "cache_read",
    "total",
    "cost",
    "replies",
    "models",
    "compactions",
    "unpriced",
    "ccusage",
    "counted_ms",
}


# ------------------------------------------------------------------ time, records, and the independent count


def at(seconds: float) -> int:
    """Milliseconds since the epoch of 10:00:00 on 2026-11-01 UTC plus `seconds`, the fixture's own day."""
    return int(BASE.timestamp() * 1000) + round(seconds * 1000)


def stamp(seconds: float) -> str:
    moment = BASE + timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def line_of(record: Mapping[str, object]) -> str:
    return json.dumps(record, separators=(",", ":")) + "\n"


def user_record(session: str, seconds: float) -> str:
    return line_of(
        {
            "type": "user",
            "timestamp": stamp(seconds),
            "sessionId": session,
            "message": {"role": "user", "content": "x"},
        }
    )


USAGE_FIELDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def usage_sum(usage: object) -> int:
    if not isinstance(usage, dict):
        return 0
    return sum(usage.get(name, 0) for name in USAGE_FIELDS)


def apart(files: Sequence[Path], session: str, start_s: float, cuts_s: Sequence[float]) -> list[int]:
    """The tokens of each window, counted here from the fixture's usage fields, apart from ccusage: a reply is
    its message id and request id, the record with the larger total stands for it, its advisor iterations
    add, and it belongs to the window of its first record at or after the start. One more window holds what
    follows the last cut."""
    first: dict[tuple[str, str], float] = {}
    best: dict[tuple[str, str], int] = {}
    for path in files:
        for raw in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(raw)
            message = record.get("message")
            if not isinstance(message, dict) or "id" not in message or "usage" not in message:
                continue
            when = (datetime.fromisoformat(record["timestamp"]) - BASE).total_seconds()
            if when < start_s or record.get("sessionId") != session:
                continue
            key = (message["id"], record["requestId"])
            usage = message["usage"]
            total = usage_sum(usage) + sum(usage_sum(part) for part in usage.get("iterations", []))
            first[key] = min(first.get(key, when), when)
            best[key] = max(best.get(key, 0), total)
    held = [0] * (len(cuts_s) + 1)
    for key, when in first.items():
        held[bisect_left(list(cuts_s), when)] += best[key]
    return held


# ------------------------------------------------------------------ a clone with its logs and transcripts


def install_script(root: Path, version: str, body: str) -> None:
    """A fake ccusage package under `root`: its package.json and a launcher that runs `body`."""
    (root / "node_modules" / "ccusage").mkdir(parents=True)
    (root / "node_modules" / "ccusage" / "package.json").write_text(
        json.dumps({"name": "ccusage", "version": version}), encoding="utf-8"
    )
    (root / "node_modules" / ".bin").mkdir()
    fake_program(root / "node_modules" / ".bin" / "ccusage", body)


def stock(data: Path, version: str, body: str) -> None:
    """A data folder that holds a fake ccusage of `version` under `node_modules` and the plugin's lockfile, as
    a pass that installed it leaves it."""
    data.mkdir(parents=True, exist_ok=True)
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(PINNED / name, data / name)
    install_script(data, version, body)


FAKE_REPORT = (
    'case "$*" in\n'
    '  *"--id"*) echo \'{"entries":[{"model":"m","inputTokens":1,"outputTokens":2,'
    '"cacheCreationTokens":3,"cacheReadTokens":4}],"totalTokens":10,"totalCost":0.5}\' ;;\n'
    "  *) echo '{\"sessions\":[]}' ;;\n"
    "esac\n"
)


@dataclass
class Clone:
    """A git repository with its logs, a copy of the fixture's transcripts, a plugin data folder that holds
    the installed ccusage and a lockfile equal to the plugin's, and a folder for the system's temp files."""

    root: Path
    folder: Path  # the folder of the logs in git's common directory
    projects: Path  # `projects/p` of the fake configuration folder
    data: Path
    tmp: Path

    @classmethod
    def make(cls, parent: Path, installed: Path | None) -> Clone:
        parent.mkdir(parents=True, exist_ok=True)
        root = parent / "repo"
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True, env={**os.environ, **GIT_ENV})
        projects = parent / "claude" / "projects" / "p"
        shutil.copytree(FIXTURE, projects)
        data = parent / "data"
        data.mkdir()
        if installed is not None:
            for name in ("package.json", "package-lock.json"):
                shutil.copyfile(PINNED / name, data / name)
            os.symlink(installed / "node_modules", data / "node_modules")
        tmp = parent / "tmp"
        tmp.mkdir()
        real = Path(os.path.realpath(root))
        return cls(real, real / ".git" / "const-change-cost", projects, data, tmp)

    def transcript(self, session: str) -> Path:
        return self.projects / f"{session}.jsonl"

    def append_line(self, name: str, record: Mapping[str, object]) -> None:
        logs.append_line(self.folder / name, record)

    def start(self, session: str, seconds: float, source: str = "startup", path: Path | None = None) -> None:
        shown = path if path is not None else self.transcript(session)
        self.append_line(
            "starts.jsonl",
            {"session": session, "ms": at(seconds), "source": source, "transcript_path": str(shown)},
        )

    def commit(self, sha: str, seconds: float, session: str) -> None:
        self.append_line(
            "commits.jsonl", {"sha": sha, "ms": at(seconds), "session": session, "event": "commit"}
        )

    def append_record(self, session: str, seconds: float) -> None:
        with self.transcript(session).open("a", encoding="utf-8") as handle:
            handle.write(user_record(session, seconds))

    def environment(self, extra: Mapping[str, str] | None = None) -> dict[str, str]:
        return {
            "CLAUDE_PLUGIN_DATA": str(self.data),
            "TMPDIR": str(self.tmp),
            "CLAUDE_CODE_SESSION_ID": "",
            **GIT_ENV,
            **(extra or {}),
        }

    def count(
        self, *args: str, env: Mapping[str, str] | None = None, harness: Harness = H, cwd: Path | None = None
    ) -> Result:
        return harness.run_gate("", args=list(args), env=self.environment(env), cwd=cwd or self.root)

    def kept(self) -> list[dict[str, object]]:
        path = self.folder / "counts.jsonl"
        return (
            [json.loads(raw) for raw in path.read_text(encoding="utf-8").splitlines()]
            if path.exists()
            else []
        )


@pytest.fixture(scope="session")
def installed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The pinned ccusage, installed once per test session from the plugin's lockfile; a missing npm or a
    failed install fails the run with the install command, never skips what needs it."""
    folder = tmp_path_factory.mktemp("ccusage-installed")
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(PINNED / name, folder / name)
    npm = shutil.which("npm")
    if npm is None:
        pytest.fail(f"npm is not on PATH, and the items that count need the pinned ccusage — {NPM_HINT}")
    done = subprocess.run(
        [npm, "ci", "--ignore-scripts"], cwd=folder, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        pytest.fail(f"npm ci --ignore-scripts failed in the scratch folder: {done.stderr.strip()[:300]}")
    return folder


@pytest.fixture
def umask022() -> Iterator[None]:
    """The usual umask, so that a mode the module asks for is the mode it gets."""
    previous = os.umask(0o022)
    yield
    os.umask(previous)


@pytest.fixture
def clone(tmp_path: Path, installed: Path) -> Clone:
    return Clone.make(tmp_path, installed)


def bare_clone(tmp_path: Path) -> Clone:
    """A clone whose data folder holds nothing: for the items about finding and installing ccusage."""
    return Clone.make(tmp_path, None)


def ccusage_of(installed: Path) -> counters.Ccusage:
    return counters.Ccusage(counters.launcher_of(installed), PIN, PLUGIN)


def closing(result: Result) -> str:
    return result.stdout.splitlines()[-1]


def counted_line(counted: int, before: int, waiting: int, uncountable: int) -> str:
    return (
        f"COUNTED: {counted} commit(s) counted now, {before} counted before, {waiting} waiting for a later"
        f" record, {uncountable} that cannot be counted — cost-report.sh shows them"
    )


def totals(clone: Clone) -> list[int]:
    return [int(str(held["total"])) for held in clone.kept()]


def first_line(result: Result) -> str:
    return result.stderr.splitlines()[0] if result.stderr else ""


# ------------------------------------------------------------------ T5 to T11: the count


@item(5, "the known count at the pin: the parent session's four counts, total and list cost")
def test_known_count_at_the_pin(tmp_path: Path, installed: Path) -> None:
    """The fixture's parent session through the cutter and the pinned ccusage: 1,551 input, 186 output, 1,000
    cache write and 3,000 cache read, 5,737 in all, and the cost equal to the price page's by hand (res-0015,
    E3). The rates are the page's, per million tokens: Sonnet 4.5 $3 input, $15 output, $3.75 cache write and
    $0.30 cache read, Opus 4.5 $5 input and $25 output."""
    files = windows.transcripts_of(FIXTURE / f"{S1}.jsonl")
    found = windows.survey(files, S1, at(0))
    folders = windows.cut(files, S1, at(0), found, [at(60)], {0}, tmp_path)
    counted = counters.count(ccusage_of(installed), folders[0], S1)
    report = counted.report
    assert [sum(getattr(held, name) for held in report.entries) for name in ("input", "output")] == [
        1551,
        186,
    ]
    assert sum(held.cache_write for held in report.entries) == 1000
    assert sum(held.cache_read for held in report.entries) == 3000
    assert report.total_tokens == 5737
    by_hand = {SONNET: (3.0, 15.0, 3.75, 0.30), OPUS: (5.0, 25.0, 6.25, 0.50)}
    price = sum(
        (
            held.input * by_hand[held.model][0]
            + held.output * by_hand[held.model][1]
            + held.cache_write * by_hand[held.model][2]
            + held.cache_read * by_hand[held.model][3]
        )
        / 1_000_000
        for held in report.entries
    )
    assert round(report.total_cost, 6) == 0.012213 == round(price, 6)
    assert counted.unpriced == ()


@item(
    6,
    "windows: a commit's window runs from the previous commit, a reply counted once in its first record's"
    " window",
)
def test_windows(clone: Clone) -> None:
    """Commits of S1 at 10:00:05.500 and 10:00:10.500 give 2,360 and 3,375, the 2 tokens after them waiting
    for a third commit that a later record completes. The reply written twice across the first commit is in
    the first window, once. Each window equals a count made apart from ccusage in this file."""
    clone.start(S1, 0)
    clone.commit("b" * 40, 10.5, S1)  # logged out of the order of time: the windows follow the time
    clone.commit("a" * 40, 5.5, S1)
    clone.commit("c" * 40, 13, S1)
    clone.commit("d" * 40, 13.5, S1)  # a window with no record at all
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(2, 0, 2, 0)), done.stderr
    assert totals(clone) == [2360, 3375]
    files = [path for path in (FIXTURE / S1).rglob("*.jsonl")] + [FIXTURE / f"{S1}.jsonl"]
    assert apart(files, S1, 0, [5.5, 10.5, 13, 13.5]) == [2360, 3375, 2, 0, 0]
    clone.append_record(S1, 14)
    later = clone.count("--all")
    assert (later.code, closing(later)) == (0, counted_line(2, 2, 0, 0)), later.stderr
    assert totals(clone) == [2360, 3375, 2, 0]
    assert [held["cost"] for held in clone.kept()][3] == 0
    # what one line of a transcript says: a time with an offset or without one is read as UTC, a line with
    # no time or of another session is no record, and a reply is its message id and its request id
    assert windows.milliseconds("2026-01-01T02:00:00+02:00") == 1767225600000
    assert windows.milliseconds("2026-01-01T00:00:00") == 1767225600000
    assert windows.milliseconds("2026-01-01T00:00:00.250Z") == 1767225600250
    when = "2026-01-01T00:00:00Z"
    reply = {"timestamp": when, "sessionId": S1, "requestId": "r1", "message": {"id": "m1"}}
    assert windows.read_record(line_of(reply).encode(), S1) == windows.Record(
        1767225600000, ("m1", "r1"), False
    )
    unasked = {key: value for key, value in reply.items() if key != "requestId"}
    assert windows.read_record(line_of(unasked).encode(), S1) == windows.Record(
        1767225600000, ("m1", None), False
    )
    assert windows.read_record(line_of({**reply, "message": {"id": ""}}).encode(), S1) == windows.Record(
        1767225600000, None, False
    )
    assert windows.read_record(line_of({**reply, "sessionId": S2}).encode(), S1) is None
    assert windows.read_record(line_of({**reply, "sessionId": ""}).encode(), S1) is not None
    assert windows.read_record(line_of({"sessionId": S1, "message": {"id": "m1"}}).encode(), S1) is None
    assert windows.read_record(line_of({**reply, "type": "compact_boundary"}).encode(), S1) == windows.Record(
        1767225600000, ("m1", "r1"), True
    )
    # one message id under two request ids is two replies; a record with no message id is no reply
    folder = clone.tmp / "keys" / "projects" / "p"
    folder.mkdir(parents=True)
    keyed = folder / f"{S1}.jsonl"
    rows = []
    for seconds, message, request in (
        (16, "msg_same", "ra"),
        (24, "msg_same", "rb"),
        (12, "", "ra"),
        (20, "", "ra"),
    ):
        rows.append(
            line_of(
                {
                    "type": "assistant",
                    "timestamp": stamp(seconds),
                    "sessionId": S1,
                    "requestId": request,
                    "message": {"id": message},
                }
            )
        )
    keyed.write_text("".join(rows), encoding="utf-8")
    seen = windows.survey(windows.transcripts_of(keyed), S1, at(0))
    assert seen.first == {("msg_same", "ra"): at(16), ("msg_same", "rb"): at(24)}


@item(7, "a fork's two sessions: the fork cut at its start gives 8,430 and the parent 5,737, in either order")
def test_fork(tmp_path: Path, installed: Path) -> None:
    """The fork copies its parent's records with their ids and times. Cut at the fork's own start, 10:00:20,
    it gives its own two replies, 8,430; the parent gives 5,737; with the commits logged in either order, the
    same (res-0015, E4)."""
    results: list[dict[str, int]] = []
    for order in ((S1, S2), (S2, S1)):
        clone = Clone.make(tmp_path / "-".join(order[:1]), installed)
        clone.start(S1, 0)
        clone.start(S2, 20)
        clone.append_record(S1, 14)
        clone.append_record(S2, 30)
        for session in order:
            clone.commit(session[0] * 40, 13 if session == S1 else 25, session)
        done = clone.count("--all")
        assert (done.code, closing(done)) == (0, counted_line(2, 0, 0, 0)), done.stderr
        results.append({str(held["session"]): int(str(held["total"])) for held in clone.kept()})
    assert results[0] == results[1] == {S1: 5737, S2: 8430}


@item(8, "the earliest start owns: a start log with startup, resume and compact for one id cuts at the first")
def test_earliest_start(clone: Clone, tmp_path: Path, installed: Path) -> None:
    clone.start(S1, 11, "compact")
    clone.start(S1, 0, "startup")
    clone.start(S1, 8, "resume")
    clone.append_record(S1, 14)
    clone.commit("a" * 40, 13, S1)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    assert totals(clone) == [5737]
    # what stands before the earliest start is no part of the session: a compaction there is named in no
    # window, and a reply that began there does not move a later record of it into an earlier window
    cut = Clone.make(tmp_path / "cut", installed)
    with cut.transcript(S2).open("a", encoding="utf-8") as handle:
        handle.write(assistant_record(S2, 15, "msg_x", 100))
        handle.write(assistant_record(S2, 22.5, "msg_x", 110))
        handle.write(
            line_of(
                {"type": "system", "subtype": "compact_boundary", "timestamp": stamp(18), "sessionId": S2}
            )
        )
        handle.write(user_record(S2, 30))
    cut.start(S2, 20)
    cut.commit("a" * 40, 21.5, S2)
    cut.commit("b" * 40, 25, S2)
    again = cut.count("--all")
    assert (again.code, closing(again)) == (0, counted_line(2, 0, 0, 0)), again.stderr
    assert totals(cut) == [3660, 4880]
    assert [held["compactions"] for held in cut.kept()] == [0, 0]


def assistant_record(session: str, seconds: float, message: str, tokens: int) -> str:
    usage = {"input_tokens": tokens, "output_tokens": 0}
    body = {"id": message, "model": SONNET, "role": "assistant", "usage": usage}
    return line_of(
        {
            "type": "assistant",
            "timestamp": stamp(seconds),
            "sessionId": session,
            "requestId": "req_" + message,
            "message": body,
        }
    )


@item(9, "the copy: plain files, the agents' included, lines byte for byte; --config keeps the count")
def test_copy_and_config(tmp_path: Path, installed: Path) -> None:
    """The copy holds plain files in the layout under `projects/`, the subagent's and the workflow agent's
    included, each line as it stood. A `.ccusage/ccusage.json` in the working folder and a `ccusage.json` in
    the configuration folder that set the cost to 0 change a run without `--config` and leave the counter's
    (res-0015, E7)."""
    files = windows.transcripts_of(FIXTURE / f"{S1}.jsonl")
    found = windows.survey(files, S1, at(0))
    folders = windows.cut(files, S1, at(0), found, [at(60)], {0}, tmp_path)
    copied = sorted(path for path in folders[0].rglob("*") if path.is_file() or path.is_symlink())
    shown = [str(path.relative_to(folders[0])) for path in copied]
    assert sorted(shown) == sorted(
        [
            f"projects/p/{S1}.jsonl",
            f"projects/p/{S1}/subagents/agent-a1.jsonl",
            f"projects/p/{S1}/subagents/workflows/wf_1/agent-w1.jsonl",
        ]
    )
    assert not any(path.is_symlink() for path in copied)
    for path in copied:
        source = FIXTURE / path.relative_to(folders[0] / "projects" / "p")
        assert path.read_bytes() == source.read_bytes()
    # two files of one folder in the same window are both copied
    twin = tmp_path / "twin" / "projects" / "p"
    shutil.copytree(FIXTURE, twin)
    shutil.copyfile(twin / S1 / "subagents" / "agent-a1.jsonl", twin / S1 / "subagents" / "agent-a2.jsonl")
    twin_files = windows.transcripts_of(twin / f"{S1}.jsonl")
    twin_cut = windows.cut(
        twin_files, S1, at(0), windows.survey(twin_files, S1, at(0)), [at(60)], {0}, tmp_path / "twin-cut"
    )
    assert sorted(path.name for path in twin_cut[0].rglob("*.jsonl")) == sorted(
        [f"{S1}.jsonl", "agent-a1.jsonl", "agent-a2.jsonl", "agent-w1.jsonl"]
    )
    # what is no regular file is left out: a link to a .jsonl, a dangling link, a folder named .jsonl, and a
    # session's own transcript given as a link; the copy and the count stay as they were
    hostile = tmp_path / "hostile" / "projects" / "p"
    shutil.copytree(FIXTURE, hostile)
    own = hostile / S1
    outside = tmp_path / "outside-folder"
    outside.mkdir()
    shutil.copyfile(FIXTURE / f"{S2}.jsonl", outside / "other.jsonl")
    os.symlink(outside, own / "linkdir")  # a link to a folder is not walked
    os.symlink(hostile / f"{S2}.jsonl", own / "subagents" / "link.jsonl")
    os.symlink(hostile / "nowhere.jsonl", own / "dangling.jsonl")
    (own / "folder.jsonl").mkdir()
    plain_names = sorted(held.destination.name for held in files)
    assert (
        sorted(held.destination.name for held in windows.transcripts_of(hostile / f"{S1}.jsonl"))
        == plain_names
    )
    linked = tmp_path / "linked" / "projects" / "p"
    linked.mkdir(parents=True)
    os.symlink(FIXTURE / f"{S1}.jsonl", linked / f"{S1}.jsonl")
    assert windows.transcripts_of(linked / f"{S1}.jsonl") == []
    hostile_files = windows.transcripts_of(hostile / f"{S1}.jsonl")
    hostile_found = windows.survey(hostile_files, S1, at(0))
    hostile_cut = windows.cut(hostile_files, S1, at(0), hostile_found, [at(60)], {0}, tmp_path / "cut")
    assert sorted(p.name for p in hostile_cut[0].rglob("*.jsonl")) == plain_names
    assert counters.count(ccusage_of(installed), hostile_cut[0], S1).report.total_tokens == 5737
    plan = '{"claude":{"commands":{"session":{"mode":"display"}}}}'
    (folders[0] / ".ccusage").mkdir()
    (folders[0] / ".ccusage" / "ccusage.json").write_text(plan, encoding="utf-8")
    (folders[0] / "ccusage.json").write_text(plan, encoding="utf-8")
    plain = subprocess.run(
        [str(counters.launcher_of(installed)), "claude", "session", "--id", S1, "--json", "--offline"],
        cwd=folders[0],
        env={**os.environ, "CLAUDE_CONFIG_DIR": str(folders[0])},
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(plain.stdout)["totalCost"] == 0
    kept = counters.count(ccusage_of(installed), folders[0], S1)
    assert round(kept.report.total_cost, 6) == 0.012213
    assert kept.report.total_tokens == 5737


@item(10, "an unpriced model keeps its tokens, and the kept line names it")
def test_unpriced_model(clone: Clone) -> None:
    """A reply renamed to a model the table lacks: the tokens stay, the cost falls by that reply's price, and
    the kept line names the model (res-0015, E8)."""
    path = clone.transcript(S1)
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(raw)
        if record.get("message", {}).get("id") == "msg_a":
            record["message"]["model"] = "claude-imaginary-9"
        lines.append(line_of(record))
    path.write_text("".join(lines), encoding="utf-8")
    clone.start(S1, 0)
    clone.append_record(S1, 14)
    clone.commit("a" * 40, 13, S1)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    held = clone.kept()[0]
    assert (held["total"], held["unpriced"]) == (5737, ["claude-imaginary-9"])
    assert held["models"] == {SONNET: 4583, OPUS: 44, "claude-imaginary-9": 1110}
    assert round(float(str(held["cost"])), 6) == 0.008013


@item(11, "a compaction is named in the window it falls in and never counted")
def test_compaction(clone: Clone) -> None:
    boundary = {
        "type": "system",
        "subtype": "compact_boundary",
        "content": "Conversation compacted",
        "timestamp": stamp(8),
        "sessionId": S1,
    }
    with clone.transcript(S1).open("a", encoding="utf-8") as handle:
        handle.write(line_of(boundary))
    clone.start(S1, 0)
    clone.commit("a" * 40, 5.5, S1)
    clone.commit("b" * 40, 10.5, S1)
    clone.commit("c" * 40, 13, S1)
    clone.append_record(S1, 14)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(3, 0, 0, 0)), done.stderr
    assert [held["compactions"] for held in clone.kept()] == [0, 1, 0]
    assert totals(clone) == [2360, 3375, 2]
    # a compaction in the very millisecond of the start is the session's own; one marked by `type` is one too
    edge = [
        line_of({"type": "compact_boundary", "timestamp": stamp(3), "sessionId": S1}),
        line_of({"type": "system", "subtype": "compact_boundary", "timestamp": stamp(3), "sessionId": S2}),
    ]
    marked = clone.tmp / "marked" / "projects" / "p"
    marked.mkdir(parents=True)
    path = marked / f"{S1}.jsonl"
    path.write_text("".join(edge), encoding="utf-8")
    found = windows.survey(windows.transcripts_of(path), S1, at(3))
    assert found.compactions == [at(3)]
    assert found.newest_ms == at(3)


# ------------------------------------------------------------------ T12 to T14: completeness, the kept line


@item(
    12,
    "completeness and once: a commit with no later record waits; a second pass changes nothing; a killed"
    " count leaves no line",
)
def test_waits_and_once(tmp_path: Path, installed: Path) -> None:
    clone = Clone.make(tmp_path / "once", installed)
    clone.start(S1, 0)
    clone.commit("a" * 40, 13, S1)
    waiting = clone.count("--all")
    assert (waiting.code, closing(waiting)) == (0, counted_line(0, 0, 1, 0)), waiting.stderr
    assert clone.kept() == []
    # a record dated in the very millisecond of the commit is not dated after it
    clone.append_record(S1, 13)
    same = clone.count("--all")
    assert (same.code, closing(same)) == (0, counted_line(0, 0, 1, 0)), same.stderr
    assert clone.kept() == []
    clone.append_record(S1, 14)
    counted = clone.count("--all")
    assert (counted.code, closing(counted)) == (0, counted_line(1, 0, 0, 0)), counted.stderr
    before = (clone.folder / "counts.jsonl").read_bytes()
    again = clone.count("--all")
    assert (again.code, closing(again)) == (0, counted_line(0, 1, 0, 0)), again.stderr
    assert (clone.folder / "counts.jsonl").read_bytes() == before
    # a count killed inside ccusage leaves no line, and a later pass counts the window
    killed = Clone.make(tmp_path / "killed", installed)
    killed.start(S1, 0)
    killed.append_record(S1, 14)
    killed.commit("b" * 40, 13, S1)
    killer = tmp_path / "killer-data"
    stock(killer, PIN, "kill -9 $PPID\n")
    dead = killed.count("--all", env={"CLAUDE_PLUGIN_DATA": str(killer)})
    assert dead.code == -9, dead.stderr
    assert killed.kept() == []
    recovered = killed.count("--all")
    assert (recovered.code, closing(recovered)) == (0, counted_line(1, 0, 0, 0)), recovered.stderr
    assert totals(killed) == [5737]
    # a SHA the commit log holds twice, as a commit and as a merge, is the first line's and kept once
    twice = Clone.make(tmp_path / "twice", installed)
    twice.start(S1, 0)
    twice.append_record(S1, 14)
    twice.commit("d" * 40, 13, S1)
    twice.append_line("commits.jsonl", {"sha": "d" * 40, "ms": at(13.5), "session": S1, "event": "merge"})
    logged, _ = logs.read_commits(twice.folder)
    assert [line.event for line in counting.commits_of(logged)[S1]] == ["commit"]
    twice.commit("e" * 40, 13.7, S1)  # logged after the repeated SHA: it is still read
    both = twice.count("--all")
    assert (both.code, closing(both)) == (0, counted_line(2, 0, 0, 0)), both.stderr
    assert [held["sha"] for held in twice.kept()] == ["d" * 40, "e" * 40]


@item(
    13,
    "the kept line's fields, the ccusage version among them, no throwaway folder left, an unreadable log"
    " line named",
)
def test_kept_line_and_unreadable_lines(clone: Clone) -> None:
    clone.start(S1, 0)
    clone.append_record(S1, 14)
    clone.commit("a" * 40, 13, S1)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    held = clone.kept()[0]
    assert set(held) == KEPT_KEYS
    assert (held["sha"], held["session"], held["ccusage"]) == ("a" * 40, S1, "20.0.48")
    assert [held[name] for name in ("input", "output", "cache_write", "cache_read", "total", "replies")] == [
        1551,
        186,
        1000,
        3000,
        5737,
        8,
    ]
    assert held["models"] == {SONNET: 5693, OPUS: 44}
    assert (held["compactions"], held["unpriced"]) == (0, [])
    assert round(float(str(held["cost"])), 6) == 0.012213
    assert abs(int(str(held["counted_ms"])) - int(datetime.now(UTC).timestamp() * 1000)) < 120_000
    assert list(clone.tmp.iterdir()) == []
    # a window folder that cannot be removed whole does not end the pass: the counts stand, the exit is 0
    stuck = Clone.make(clone.root.parent / "stuck", None)
    stock(
        stuck.data, PIN, "/bin/mkdir -p locked && echo x > locked/f && /bin/chmod 555 locked\n" + FAKE_REPORT
    )
    stuck.start(S1, 0)
    stuck.append_record(S1, 14)
    stuck.commit("a" * 40, 13, S1)
    try:
        left = stuck.count("--all")
    finally:
        for folder in stuck.tmp.rglob("locked"):
            folder.chmod(0o755)
    assert (left.code, closing(left)) == (0, counted_line(1, 0, 0, 0)), left.stderr
    assert totals(stuck) == [10]
    # models that spent the same tokens are listed by name, whatever order ccusage gave them
    tied = counting.to_kept(
        CommitLine("t" * 40, 1, S1, "commit"),
        Counted(
            Report((gate_model.Entry("zeta", 1, 2, 3, 4), gate_model.Entry("alpha", 4, 3, 2, 1)), 20, 0.0), ()
        ),
        0,
        "20.0.48",
        1,
    )
    assert [(name.model, name.tokens) for name in tied.models] == [("alpha", 10), ("zeta", 10)]
    # lines that cannot be read, in the two logs and the file of counts, are left out with their note
    commit_ms = {"sha": "b" * 40, "ms": "13", "session": S1, "event": "commit"}
    whole = {**held, "sha": "c" * 40}
    texts = {
        "starts.jsonl": ["this is not JSON\n"],
        "commits.jsonl": ["[1, 2]\n", line_of(commit_ms)],
        "counts.jsonl": [
            '{"sha": "x"}\n',
            line_of({**whole, "cost": "x"}),
            line_of({**whole, "models": {"m": "1"}}),
            line_of({**whole, "models": [1]}),
            line_of({name: value for name, value in whole.items() if name != "unpriced"}),
            line_of({**whole, "unpriced": [1]}),
        ],
    }
    for name, lines in texts.items():
        with (clone.folder / name).open("a", encoding="utf-8") as handle:
            handle.writelines(lines)
    with (clone.folder / "starts.jsonl").open("ab") as handle:
        handle.write(b"\xff\n")  # bytes that are no text are read with replacements, and noted
    after = clone.count("--all")
    shown = f"note: a log line cannot be read and is left out: {clone.folder}"
    assert after.stdout.splitlines() == [
        f"{shown}/starts.jsonl line 2: it is not JSON",
        f"{shown}/starts.jsonl line 3: it is not JSON",
        f"{shown}/commits.jsonl line 2: it is not a JSON object",
        f"{shown}/commits.jsonl line 3: the field ms is missing or has the wrong type",
        f"{shown}/counts.jsonl line 2: the field session is missing or has the wrong type",
        f"{shown}/counts.jsonl line 3: the field cost is missing or has the wrong type",
        f"{shown}/counts.jsonl line 4: the field models is missing or has the wrong type",
        f"{shown}/counts.jsonl line 5: the field models is missing or has the wrong type",
        f"{shown}/counts.jsonl line 6: the field unpriced is missing or has the wrong type",
        f"{shown}/counts.jsonl line 7: the field unpriced is missing or has the wrong type",
        counted_line(0, 1, 0, 0),
    ]


@item(14, "the commits not counted, each named: no session, no start, no transcript, a window not complete")
def test_commits_not_counted(clone: Clone) -> None:
    """The reasons, as the model finds them and as the lines J11.1 to J11.5 are worded, typed by hand."""
    clone.start(S1, 0)
    clone.start(S4, 0, path=clone.projects / "gone.jsonl")
    clone.commit("1" * 40, 13, "")
    clone.commit("2" * 40, 13, S3)
    clone.commit("3" * 40, 13, S4)
    clone.commit("4" * 40, 13, S1)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(0, 0, 1, 3)), done.stderr
    starts, _ = logs.read_starts(clone.folder)
    commits, _ = logs.read_commits(clone.folder)
    tally = counting.Tally()
    for session, held in counting.commits_of(commits).items():
        own = [line for line in starts if line.session == session]
        counting.count_session(session, held, own, {}, None, clone.folder, tally)
    gone = str(clone.projects / "gone.jsonl")
    assert tally.not_counted == [
        NotCounted("1" * 40, Reason.NO_SESSION),
        NotCounted("2" * 40, Reason.NO_START, S3),
        NotCounted("3" * 40, Reason.NO_TRANSCRIPT, S4, gone),
        NotCounted("4" * 40, Reason.WAITING, S1),
    ]
    sha = "abcdef012345"
    assert [
        messages.j11_not_counted(NotCounted(sha + "6789", reason, S1, "/x/s.jsonl")) for reason in Reason
    ] == [
        f"{sha}: not counted — no line in the commit log: made before setup-commit-log.sh ran, by a tool that"
        " runs no git hook, or on a forge",
        f"{sha}: not counted — the commit log names no session: made outside Claude Code",
        f"{sha}: not counted — session {S1} has no start in the start log, or the commit was made before the"
        " session's first logged start: it started before the plugin was enabled, or in another folder",
        f"{sha}: not counted — its window may not be complete, or no pass has counted it yet; run"
        " count-costs.sh --all, which counts it or names what stops it",
        f"{sha}: not counted — no transcript of session {S1} stands at /x/s.jsonl: swept by Claude Code's"
        " cleanup, never kept, or moved: the session's next start or turn end in this clone logs its new"
        " place",
    ]


UNREACHED = (  # C12.16, typed by hand
    "BROKEN: {path} cannot be reached (Permission denied), so nobody can say what stands there — fix:"
    " repair what the brackets name — the system's own reason, which may lie in a folder above the path, or"
    " above the target of a link on it —"
    " then run it again"
)


def shut_while(folder: Path, mode: int, run: Callable[[], Result]) -> Result:
    """`run` with `folder` at `mode`, its mode set back whatever happens."""
    folder.chmod(mode)
    try:
        return run()
    finally:
        folder.chmod(0o755)


@item(34, "a path the count cannot reach is the shared C12.16, never a count that runs short or a skip")
def test_unreachable_paths(clone: Clone, tmp_path: Path) -> None:
    """A folder nobody may search, on every Python. Path.is_file and Path.is_dir raise there before 3.14 and
    return False from 3.14 on, where the start hook logged nothing and said nothing, a run by hand lost its
    data folder, and the count left out a transcript. A folder os.walk cannot list was passed over on every
    Python. The cases, each C12.16 and its entry's closing line, exit 1, nothing logged or kept:
    - the start hook in a folder nobody may search;
    - the start hook in a repository whose .git nobody may read, inside another clone, never logged there;
    - the same start with the hook's cwd given through a link to that repository;
    - the start hook in a folder that can be read and not searched;
    - a run by hand whose recorded data folder stands behind such a folder;
    - a resumed start's transcript behind it;
    - a .jsonl in the session's folder that can be listed and not searched;
    - the agents' folder that os.walk cannot list.
    The one case that is no failure: a .jsonl link in the agents' folder that leads behind such a folder is
    left out as a link, and the count goes on and counts the commit. As root a mode bit denies nothing, and
    these cases are not exercised."""
    if os.geteuid() == 0:
        return  # NOT EXERCISED: running as root, where a mode bit does not deny a search
    vault = tmp_path / "vault"
    inside = vault / "in"
    inside.mkdir(parents=True)
    # the start hook, in a folder nobody may search
    started = shut_while(vault, 0o000, lambda: start_hook(clone, payload(S1, inside)))
    assert (started.code, started.stdout, started.stderr.splitlines()) == (
        1,
        "",
        [UNREACHED.format(path=inside), START_CLOSING],
    ), started.stderr
    assert not (clone.folder / "starts.jsonl").exists(), "a start was logged"
    # a repository whose .git nobody can read, inside another: never the outer clone's log
    outer = tmp_path / "outer"
    inner_repo = outer / "inner"
    inner_repo.mkdir(parents=True)
    git_in(outer, "init", "-q")
    (outer / ".gitignore").write_text("inner/\n", encoding="utf-8")
    git_in(inner_repo, "init", "-q")
    started = shut_while(inner_repo / ".git", 0o000, lambda: start_hook(clone, payload(S1, inner_repo)))
    assert (started.code, started.stdout, started.stderr.splitlines()) == (
        1,
        "",
        [UNREACHED.format(path=inner_repo / ".git"), START_CLOSING],
    ), started.stderr
    assert not (outer / ".git" / "const-change-cost").exists(), "a start was logged in the outer clone"
    # the hook's cwd through a link into a folder below that shut repository: git's search is from the real
    # folder, so what git passed over is asked from there too
    os.symlink(inner_repo, outer / "into")
    started = shut_while(inner_repo / ".git", 0o000, lambda: start_hook(clone, payload(S1, outer / "into")))
    assert (started.code, started.stderr.splitlines()) == (
        1,
        [UNREACHED.format(path=Path(os.path.realpath(inner_repo)) / ".git"), START_CLOSING],
    ), started.stderr
    # a folder that can be read and not searched: it stands, and git cannot run in it
    half = tmp_path / "half"
    half.mkdir()
    started = shut_while(half, 0o600, lambda: start_hook(clone, payload(S1, half)))
    assert (started.code, started.stdout, started.stderr.splitlines()) == (
        1,
        "",
        [UNREACHED.format(path=half), START_CLOSING],
    ), started.stderr
    assert not (clone.folder / "starts.jsonl").exists(), "a start was logged"
    # a run by hand, whose recorded data folder stands behind it
    clone.start(S1, 0)
    clone.append_record(S1, 14)
    clone.commit("a" * 40, 13, S1)
    logs.record_plugin_data(clone.folder, str(inside))
    by_hand = shut_while(vault, 0o000, lambda: clone.count("--all", env={"CLAUDE_PLUGIN_DATA": ""}))
    count_failed(by_hand, inside, clone)
    # a resumed start whose transcript stands behind it: the first transcript alone would count short
    elsewhere = inside / f"{S1}.jsonl"
    elsewhere.write_text(user_record(S1, 20), encoding="utf-8")
    clone.start(S1, 1, source="resume", path=elsewhere)
    count_failed(shut_while(vault, 0o000, lambda: clone.count("--all")), elsewhere, clone)
    elsewhere.unlink()
    # a .jsonl in the session's folder, which can be listed and not searched
    own = clone.projects / S1
    (own / "extra.jsonl").write_text(user_record(S1, 21), encoding="utf-8")
    listed = shut_while(own, 0o444, lambda: clone.count("--all"))
    count_failed(listed, own / "extra.jsonl", clone)
    (own / "extra.jsonl").unlink()
    # the agents' folder, which os.walk cannot list
    agents = own / "subagents"
    count_failed(shut_while(agents, 0o000, lambda: clone.count("--all")), agents, clone)
    # a link is left out, as ccusage's own walk leaves it out, and is asked as a link first: one that leads
    # behind a folder nobody may search is passed over, never C12.16, and the count goes on
    hidden = tmp_path / "hidden"
    (hidden / "in").mkdir(parents=True)
    (hidden / "in" / "far.jsonl").write_text(user_record(S1, 22), encoding="utf-8")
    os.symlink(hidden / "in" / "far.jsonl", agents / "far.jsonl")
    linked = shut_while(hidden, 0o000, lambda: clone.count("--all"))
    assert linked.code == 0 and "cannot be reached" not in linked.stderr, linked.stderr
    assert closing(linked) == counted_line(1, 0, 0, 0), linked.stdout


def count_failed(result: Result, path: Path, clone: Clone) -> None:
    assert (result.code, result.stdout, result.stderr.splitlines()[:2]) == (
        1,
        "",
        [UNREACHED.format(path=path), messages.j4_not_counted()],
    ), result.stderr
    assert clone.kept() == [], "a count was kept"


# ------------------------------------------------------------------ T19, T20: where ccusage stands, the pin


@dataclass
class Rig:
    """A plugin copied to a folder with no ccusage, a clone with nothing installed, and a PATH of tools that
    the test chooses: `sh`, `dirname`, `git` and `python3` always, `node` and `npm` when it adds them."""

    clone: Clone
    root: Path
    harness: Harness
    bin: Path
    npm_log: Path

    @classmethod
    def make(cls, parent: Path, node: bool = True, npm: str | None = None) -> Rig:
        clone = bare_clone(parent / "clone")
        root = parent / "plugin"
        shutil.copytree(PLUGIN, root, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        folder = parent / "bin"
        folder.mkdir()
        for tool in ("sh", "dirname", "git"):
            found = shutil.which(tool)
            assert found, tool
            os.symlink(found, folder / tool)
        os.symlink(os.path.realpath(sys.executable), folder / "python3")
        if node:
            fake_program(folder / "node", "exit 0\n")
        log = parent / "npm.log"
        if npm is not None:
            fake_program(folder / "npm", npm)
        harness = Harness(root / "scripts", "count-costs.sh", "count-costs.py", NS)
        clone.start(S1, 0)
        clone.append_record(S1, 14)
        clone.commit("a" * 40, 13, S1)
        return cls(clone, root, harness, folder, log)

    def run(self, data: bool = True, env: Mapping[str, str] | None = None, by_hand: bool = False) -> Result:
        """A pass in a hook (the data folder named by its variable), or `by_hand`, as a person's shell runs
        it: the variable unset and the folder standing. With `data` false the folder is gone as well."""
        extra = {"PATH": str(self.bin), "NPM_LOG": str(self.npm_log), **(env or {})}
        if not data:
            self.clone.data.rmdir()
        if not data or by_hand:
            extra["CLAUDE_PLUGIN_DATA"] = ""
        return self.clone.count("--all", env=extra, harness=self.harness)


def fake_npm_of(version: str) -> str:
    """A fake npm that logs its call and leaves a ccusage of `version` in the folder it ran in."""
    return (
        'echo "$PWD $*" >> "$NPM_LOG"\n'
        "/bin/mkdir -p node_modules/ccusage node_modules/.bin\n"
        f'echo \'{{"version":"{version}"}}\' > node_modules/ccusage/package.json\n'
        '/bin/cp "$FAKE_CCUSAGE" node_modules/.bin/ccusage\n'
    )


FAKE_NPM = fake_npm_of("20.0.48")


@item(
    19,
    "ccusage in the data folder alone, installed there when the lockfile copy differs, the manifest and the"
    " lockfile read from the plugin's ccusage folder, under a lock held to the pass's last ccusage run;"
    " J5.3, J5.4 and J6.1 to J6.6, J6.16",
)
def test_finding_ccusage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ccusage found in the data folder alone. It is installed there by `npm ci --ignore-scripts` from
    the lockfile of `ccusage/` once when the lockfile copy differs, `node_modules` is gone or another
    version stands. It is not installed when all is as pinned (a fake npm logs its calls). A ccusage
    under the plugin root is not used. A run with no `CLAUDE_PLUGIN_DATA` finds the folder a hook
    recorded. A second process holding the install lock gives J5.4 after the wait, with no npm call
    and, though ccusage is already installed, no count. A lock let go after that process installed the
    pinned version runs no npm. A fake ccusage finds the lock held while it runs. J5.3 and J6.1 to J6.6
    and J6.16 are typed by hand. J6.3 is typed in its one form, J6.4 after an install, J6.5 in its two
    forms and J6.6 with `no answer in 60 s`."""
    fake = tmp_path / "fake-ccusage"
    fake_program(fake, FAKE_REPORT)
    # in the data folder with the plugin's lockfile copy: used, no npm call
    rig = Rig.make(tmp_path / "root", npm=FAKE_NPM)
    stock(rig.clone.data, PIN, FAKE_REPORT)
    done = rig.run()
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    assert not rig.npm_log.exists()
    assert totals(rig.clone) == [10]
    # a ccusage under the plugin root is not looked for: the data folder gets its own, installed by npm ci
    rig = Rig.make(tmp_path / "root-unused", npm=FAKE_NPM)
    install_script(rig.root, PIN, "echo 'the plugin root is no place for ccusage' >&2\nexit 9\n")
    unused = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    assert (unused.code, closing(unused)) == (0, counted_line(1, 0, 0, 0)), unused.stderr
    assert rig.npm_log.read_text(encoding="utf-8").splitlines() == [f"{rig.clone.data} ci --ignore-scripts"]
    # a lockfile copy that matches and another version installed: npm ci runs once and the pass counts
    rig = Rig.make(tmp_path / "old-version", npm=FAKE_NPM)
    stock(rig.clone.data, "20.0.47", "exit 9\n")
    again = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    assert (again.code, closing(again)) == (0, counted_line(1, 0, 0, 0)), again.stderr
    assert rig.npm_log.read_text(encoding="utf-8").splitlines() == [f"{rig.clone.data} ci --ignore-scripts"]
    # the right version and no lockfile copy, as a failed install leaves it: installed again
    rig = Rig.make(tmp_path / "leftover", npm=FAKE_NPM)
    stock(rig.clone.data, PIN, "exit 9\n")
    (rig.clone.data / "package-lock.json").unlink()
    left = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    assert left.code == 0 and left.stdout.splitlines() == [
        f"note: the pinned ccusage {PIN} was installed into {rig.clone.data}",
        counted_line(1, 0, 0, 0),
    ], left.stderr
    assert rig.npm_log.read_text(encoding="utf-8").splitlines() == [f"{rig.clone.data} ci --ignore-scripts"]
    # no ccusage anywhere, the data folder without a lockfile: installed there, once, by npm ci
    rig = Rig.make(tmp_path / "data", npm=FAKE_NPM)
    first = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    note = f"note: the pinned ccusage {PIN} was installed into {rig.clone.data}"
    assert first.code == 0 and first.stdout.splitlines() == [note, counted_line(1, 0, 0, 0)], first.stderr
    assert rig.npm_log.read_text(encoding="utf-8").splitlines() == [f"{rig.clone.data} ci --ignore-scripts"]
    assert (rig.clone.data / "package.json").read_bytes() == (PINNED / "package.json").read_bytes()
    npm_edges(tmp_path / "npm-edges", monkeypatch)
    # the lockfile copy is the plugin's now: a pass installs nothing more
    rig.clone.commit("b" * 40, 14.5, S1)
    rig.clone.append_record(S1, 16)
    second = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    assert (second.code, second.stdout.splitlines()) == (0, [counted_line(1, 1, 0, 0)]), second.stderr
    assert len(rig.npm_log.read_text(encoding="utf-8").splitlines()) == 1
    # a lockfile copy that differs: installed again
    (rig.clone.data / "package-lock.json").write_text("{}\n", encoding="utf-8")
    rig.clone.commit("c" * 40, 16.5, S1)  # a pass looks for ccusage only when it has a window to count
    rig.clone.append_record(S1, 18)
    third = rig.run(env={"FAKE_CCUSAGE": str(fake)})
    assert third.code == 0 and third.stdout.splitlines()[0] == note, third.stderr
    assert len(rig.npm_log.read_text(encoding="utf-8").splitlines()) == 2
    # a data folder whose parent folder does not stand yet is made, and ccusage is installed into it
    rig = Rig.make(tmp_path / "nested", npm=FAKE_NPM)
    nested = tmp_path / "nested-data" / "inner" / "data"
    made = rig.run(env={"FAKE_CCUSAGE": str(fake), "CLAUDE_PLUGIN_DATA": str(nested)})
    assert made.code == 0, made.stderr
    assert made.stdout.splitlines() == [
        f"note: the pinned ccusage {PIN} was installed into {nested}",
        counted_line(1, 0, 0, 0),
    ]
    assert by_hand(tmp_path / "by-hand", fake) == []
    install_busy(tmp_path / "busy", monkeypatch, fake)
    lock_held_while_ccusage_runs(tmp_path / "running", monkeypatch, fake)
    lock_not_made(tmp_path / "unwritable", monkeypatch)
    ccusage_silent(tmp_path / "silent", monkeypatch)
    assert ccusage_failures(tmp_path / "failures") == []


@item(
    32,
    "a pass with nothing to count looks for no ccusage: no npm call, no install, no J5.3, no J6, exit 0",
)
def test_no_lookup_without_a_window(tmp_path: Path) -> None:
    """ccusage is asked for at the first complete window not yet counted. A clone with no commit logged, and
    one whose only commit waits for a later record, have none: with no ccusage anywhere and no node on PATH,
    the pass says its closing line and nothing else."""
    for label, waiting in (("empty", False), ("waiting", True)):
        rig = Rig.make(tmp_path / label, node=False, npm=FAKE_NPM)
        (rig.clone.folder / "commits.jsonl").unlink()
        if waiting:
            rig.clone.commit("b" * 40, 20, S1)  # no record of the session is dated after it
        done = rig.run()
        wanted = counted_line(0, 0, 1 if waiting else 0, 0)
        assert (done.code, done.stdout.splitlines(), done.stderr) == (0, [wanted], ""), label
        assert not rig.npm_log.exists(), label
        assert not (rig.clone.data / "node_modules").exists(), label


@item(
    20,
    "the pin: package.json and the lockfile, in the plugin's ccusage folder and not at its root, name ccusage"
    " 20.0.48 exactly, every package an https address and a hash, none a script",
)
def test_the_pin() -> None:
    for name in ("package.json", "package-lock.json"):  # at the plugin root the platform would install them
        assert not (PLUGIN / name).exists(), name
    manifest = json.loads((PINNED / "package.json").read_text(encoding="utf-8"))
    assert manifest["dependencies"] == {"ccusage": "20.0.48"}
    lock = json.loads((PINNED / "package-lock.json").read_text(encoding="utf-8"))
    assert lock["lockfileVersion"] == 3
    packages = {name: held for name, held in lock["packages"].items() if name}
    assert packages["node_modules/ccusage"]["version"] == "20.0.48"
    platforms = sorted(name for name in packages if name.startswith("node_modules/@ccusage/ccusage-"))
    assert [name.rpartition("ccusage-")[2] for name in platforms] == [
        "darwin-arm64",
        "darwin-x64",
        "linux-arm64",
        "linux-x64",
        "win32-arm64",
        "win32-x64",
    ]
    for name, held in packages.items():
        assert held["version"] == "20.0.48", name
        assert held["resolved"].startswith("https://registry.npmjs.org/"), name
        assert held["integrity"].startswith("sha512-"), name
        assert "hasInstallScript" not in held and "scripts" not in held, name
    assert json.loads((PLUGIN / "ccusage.json").read_text(encoding="utf-8")) == {}
    assert (PLUGIN / "requirements.txt").read_text(encoding="utf-8") == "PyYAML>=6.0\n"


# ------------------------------------------------------------------ T19 and T23: the configuration failures


def broken_line(what: str, fix: str) -> str:
    return f"BROKEN: {what} — fix: {fix} — {CLAUSE}"


@item(21, "the lock: two passes at once count each commit once; a lock held past 120 s gives J5.2")
def test_lock(clone: Clone, monkeypatch: pytest.MonkeyPatch, umask022: None) -> None:
    clone.start(S1, 0)
    clone.append_record(S1, 14)
    for index, seconds in enumerate((5.5, 10.5, 13)):
        clone.commit(str(index) * 40, seconds, S1)
    passes = [
        subprocess.Popen(
            [H.sh, str(H.wrapper), "--all"],
            cwd=clone.root,
            env=H.environment(clone.environment()),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    outputs = [(held.communicate(), held.returncode) for held in passes]
    assert [code for _, code in outputs] == [0, 0], outputs
    assert sorted(str(held["sha"]) for held in clone.kept()) == ["0" * 40, "1" * 40, "2" * 40]
    closings = sorted(out.splitlines()[-1] for (out, _), _ in outputs)
    assert closings == [counted_line(0, 3, 0, 0), counted_line(3, 0, 0, 0)]
    # the logs, the file of counts and the lock are made readable by all and writable by their owner
    for name in ("starts.jsonl", "commits.jsonl", "counts.jsonl", "counts.lock"):
        assert (clone.folder / name).stat().st_mode & 0o777 == 0o644, name
    # a pass that waits for the lock sleeps 0.05 s at a time, not in a spin and not for longer
    naps: list[float] = []
    real_nap = time.sleep

    def nap(seconds: float) -> None:
        naps.append(seconds)
        real_nap(seconds)

    monkeypatch.setattr(time, "sleep", nap)
    blocker = os.open(clone.tmp / "wait.lock", os.O_RDWR | os.O_CREAT)
    fcntl.flock(blocker, fcntl.LOCK_EX)
    try:
        with logs.locked(clone.tmp, 0.2, "wait.lock") as got:
            assert not got
    finally:
        os.close(blocker)
    assert naps and set(naps) == {0.05}
    # a lock another count keeps past its seconds: the pass counts nothing and says so
    held_clone = Clone.make(clone.root.parent / "held", clone.data)
    held_clone.start(S1, 0)
    held_clone.append_record(S1, 14)
    held_clone.commit("a" * 40, 13, S1)
    held_clone.folder.mkdir(exist_ok=True)
    sitecustomize = held_clone.tmp / "sitecustomize.py"
    sitecustomize.write_text(
        "import time\nreal = time.monotonic\ntime.monotonic = lambda: real() * 1000.0\n", encoding="utf-8"
    )
    descriptor = os.open(held_clone.folder / "counts.lock", os.O_RDWR | os.O_CREAT)
    fcntl.flock(descriptor, fcntl.LOCK_EX)
    try:
        done = held_clone.count("--all", env={"PYTHONPATH": str(held_clone.tmp)})
    finally:
        os.close(descriptor)
    assert done.code == 0, done.stderr
    assert done.stdout.splitlines() == [
        "note: another count kept the lock on the file of counts for 120 s — this pass counts nothing, and"
        " the"
        " next pass counts what is left",
        counted_line(0, 0, 1, 0),
    ]
    assert held_clone.kept() == []


@item(
    22,
    "--session counts only the session CLAUDE_CODE_SESSION_ID names, else the hook event's session_id, J6.8"
    " without either; --all covers every session",
)
def test_session_and_all(clone: Clone) -> None:
    clone.start(S1, 0)
    clone.start(S2, 20)
    clone.append_record(S1, 14)
    clone.append_record(S2, 30)
    clone.commit("a" * 40, 13, S1)
    clone.commit("b" * 40, 25, S2)
    lacking = clone.count("--session")
    assert lacking.code == 1 and lacking.stdout == ""
    assert lacking.stderr.splitlines() == [
        "BROKEN: --session needs CLAUDE_CODE_SESSION_ID, which Claude Code sets in its hooks and its shell"
        " tool, or a hook event's session_id on stdin — fix: run it in a Claude Code session, or run"
        f" count-costs.sh --all — {CLAUSE}",
        CLOSING,
    ]
    own = clone.count("--session", env={"CLAUDE_CODE_SESSION_ID": S2})
    assert (own.code, closing(own)) == (0, counted_line(1, 0, 0, 0)), own.stderr
    assert [held["session"] for held in clone.kept()] == [S2]
    # no variable, as a caller that runs the hook outside Claude Code has it: the event on stdin names S1
    event = json.dumps(stop_event(clone, str(clone.transcript(S1))))
    hooked = H.run_gate(event, args=["--session"], env=clone.environment(None), cwd=clone.root)
    assert (hooked.code, closing(hooked)) == (0, counted_line(1, 0, 0, 0)), hooked.stderr
    assert sorted(str(held["session"]) for held in clone.kept()) == [S1, S2]
    everything = clone.count("--all")
    assert (everything.code, closing(everything)) == (0, counted_line(0, 2, 0, 0)), everything.stderr
    assert sorted(str(held["session"]) for held in clone.kept()) == [S1, S2]
    # D4: the records of a --session run carry the session, and the transcript where an event names it; those
    # of --all name none
    said = [
        json.loads(raw)
        for raw in (clone.data / "const-change-cost.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [(held["session"], held["transcript"]) for held in said if held["text"].startswith("COUNTED")] == [
        (S2, ""),
        (S1, str(clone.transcript(S1))),
        ("", ""),
    ]
    # no session is made up where there is none: an event on stdin that is no JSON, a closed standard
    # input, and a variable that is unset and not only empty
    garbled = H.run_gate("not json", args=["--session"], env=clone.environment(None), cwd=clone.root)
    assert garbled.code == 1 and garbled.stdout == ""
    assert garbled.stderr.splitlines() == lacking.stderr.splitlines()
    plain = H.environment(clone.environment(None), True)
    plain.pop("CLAUDE_CODE_SESSION_ID", None)
    for stdin in (subprocess.DEVNULL, None):
        shut = subprocess.run(
            [H.sh, str(H.wrapper), "--session"],
            stdin=stdin,
            capture_output=True,
            text=True,
            env=plain,
            cwd=clone.root,
            check=False,
            preexec_fn=(lambda: os.close(0)) if stdin is None else None,
        )
        assert shut.returncode == 1 and shut.stdout == "", stdin
        assert shut.stderr.splitlines() == lacking.stderr.splitlines(), stdin


@item(
    23, "the exit-code split of the count: 0 with its closing line, 1 with its line first on stderr, never 2"
)
def test_exit_codes(tmp_path: Path, clone: Clone) -> None:
    clone.start(S1, 0)
    assert clone.count("--all").code == 0
    outside = tmp_path / "outside"
    outside.mkdir()
    not_git = clone.count("--all", cwd=outside, env={"GIT_CEILING_DIRECTORIES": str(tmp_path)})
    assert not_git.code == 1 and not_git.stdout == ""
    assert not_git.stderr.splitlines() == [
        broken_line(
            f"{outside} is not inside a git repository", "run it inside the clone whose commits it counts"
        ),
        CLOSING,
    ]
    for args, detail in (
        ((), "one of the arguments --all --session is required"),
        (("--all", "--session"), "argument --session: not allowed with argument --all"),
        (("--bogus",), "one of the arguments --all --session is required"),
        (("--al",), "one of the arguments --all --session is required"),
        (("--sess",), "one of the arguments --all --session is required"),
        (("--all", "x"), "unrecognized arguments: x"),
    ):
        misuse = clone.count(*args)
        assert misuse.code == 1, args
        assert misuse.stderr.splitlines() == [
            broken_line(f"misinvocation: {detail}", "run it as count-costs.sh --all | --session"),
            CLOSING,
        ], args
    # the throwaway folder cannot be made
    clone.append_record(S1, 14)
    clone.commit("a" * 40, 13, S1)
    sitecustomize = clone.tmp / "sitecustomize.py"
    sitecustomize.write_text(
        "import tempfile\n\n\ndef refuse(*args, **kwargs):\n    raise PermissionError(13, 'Permission"
        " denied')\n\n\n"
        "tempfile.mkdtemp = refuse\n",
        encoding="utf-8",
    )
    refused = clone.count("--all", env={"PYTHONPATH": str(clone.tmp)})
    assert refused.code == 1 and refused.stdout == ""
    assert refused.stderr.splitlines() == [
        f"BROKEN: the throwaway folder for session {S1} could not be made: [Errno 13] Permission denied —"
        " fix:"
        f" free or repair the system's temporary directory, which TMPDIR names, then count again — {CLAUSE}",
        CLOSING,
    ]
    assert clone.kept() == []
    exit_codes_of_start_and_setup(tmp_path, clone)
    exit_codes_of_report(tmp_path / "report-codes")
    exit_codes_of_effect(tmp_path / "effect-codes")


def exit_codes_of_start_and_setup(tmp_path: Path, clone: Clone) -> None:
    """The start hook's and the setup's parts of the exit-code split: 0 with their lines, 1 with the line
    first on stderr and their own closing line, never 2; J6.7, J6.11 and J6.15 typed by hand."""
    logged_before = len(log_lines(clone, "starts.jsonl"))
    fix_input = (
        "as a hook this script reads one tool event, a JSON object, on stdin; to check a repository by hand"
        " run it with --scan [<dir>]"
    )
    for stdin, detail in (
        ("{", "it is not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)"),
        ("[]", "it is JSON, but the top level is not an object"),
        (
            '{"session_id": "x", "transcript_path": "/t", "cwd": "/"}',
            "a SessionStart event must carry a string source",
        ),
    ):
        bad = start_hook(clone, stdin)
        assert bad.code == 1 and bad.stdout == "", stdin
        assert bad.stderr.splitlines() == [
            f"BROKEN: hook input cannot be used ({detail}) — fix: {fix_input}",
            START_CLOSING,
        ], stdin
    misuse = HS.run_gate(payload(S1, clone.root), args=["x"], env=clone.environment(), cwd=clone.root)
    assert misuse.code == 1 and misuse.stdout == ""
    assert misuse.stderr.splitlines() == [
        "BROKEN: misinvocation: unexpected argument x — fix: run it as session-start.sh with no argument and"
        f" one SessionStart event on its standard input — {START_CLAUSE}",
        START_CLOSING,
    ]
    assert len(log_lines(clone, "starts.jsonl")) == logged_before, "a start that cannot be read logs nothing"
    outside = tmp_path / "outside-setup"
    outside.mkdir()
    for flags in ((), ("--check",), ("--remove",)):
        nowhere = clone.count(*flags, harness=HU, cwd=outside, env={"GIT_CEILING_DIRECTORIES": str(tmp_path)})
        assert nowhere.code == 1 and nowhere.stdout == "", flags
        assert nowhere.stderr.splitlines() == [
            f"BROKEN: {outside} is not inside a git repository — fix: run it inside the clone whose commits"
            " it counts",
            SETUP_CLOSING,
        ], flags
    for args, detail in (
        (("--bogus",), "unrecognized arguments: --bogus"),
        (("--remove", "--check"), "argument --check: not allowed with argument --remove"),
        (("x",), "unrecognized arguments: x"),
        (("--rem",), "unrecognized arguments: --rem"),
        (("--che",), "unrecognized arguments: --che"),
        (("--help",), "unrecognized arguments: --help"),
    ):
        wrong = setup_run(clone, *args)
        assert wrong.code == 1 and wrong.stdout == "", args
        assert wrong.stderr.splitlines() == [
            f"BROKEN: misinvocation: {detail} — fix: run it as setup-commit-log.sh [--remove | --check]",
            SETUP_CLOSING,
        ], args
    git_dir = clone.root / ".git"
    git_dir.chmod(0o555)  # git cannot lock the configuration file
    try:
        locked = setup_run(clone)
    finally:
        git_dir.chmod(0o755)
    assert locked.code == 1 and locked.stdout == ""
    first, closing_line = locked.stderr.splitlines()
    assert closing_line == SETUP_CLOSING
    assert first.startswith(
        f"BROKEN: git could not write {HOOK_COMMIT}.command into {git_dir}/config: error: could not lock"
    )
    assert first.endswith(
        " — fix: repair what git names, such as the file's rights, then run setup-commit-log.sh --check"
    )
    assert HOOK_COMMIT not in git_in(clone.root, "config", "--local", "--list", session=None)
    git_dir.chmod(0o555)
    try:
        stuck = setup_run(clone, "--remove")
    finally:
        git_dir.chmod(0o755)
    assert stuck.code == 1 and stuck.stdout == ""
    first, closing_line = stuck.stderr.splitlines()
    assert closing_line == SETUP_CLOSING
    assert first.startswith(
        f"BROKEN: git could not write {HOOK_COMMIT} into {git_dir}/config: error: could not lock config file"
    )
    assert first.endswith(
        " — fix: repair what git names, such as the file's rights, then run setup-commit-log.sh --check"
    )


def exit_codes_of_report(parent: Path) -> None:
    """The report's part of the exit-code split: 0 with its head line, 1 with the line first on stderr and the
    report's closing line, never 2; J6.7, J6.11, J6.12 and J6.14 typed by hand."""
    clone, shas = report_rig(parent / "rig")
    assert run_report(clone).code == 0
    outside = parent / "outside"
    outside.mkdir()
    for args in ((), ("base..HEAD",), ("--trailer", "base..HEAD")):
        nowhere = clone.count(*args, harness=HR, cwd=outside, env={"GIT_CEILING_DIRECTORIES": str(parent)})
        assert nowhere.code == 1 and nowhere.stdout == "", args
        assert nowhere.stderr.splitlines() == [
            f"BROKEN: {outside} is not inside a git repository — fix: run it inside the clone whose commits"
            " it counts",
            REPORT_CLOSING,
        ], args
    usage = "cost-report.sh [<range>] | --trailer <range> | --pr <range> | --notes <range>"
    for args, detail in (
        (("--bogus",), "unrecognized arguments: --bogus"),
        (("--trailer",), "argument --trailer: expected one argument"),
        (("--trailer", "a..b", "--pr", "c..d"), "argument --pr: not allowed with argument --trailer"),
        (("a..b", "c..d"), "unrecognized arguments: c..d"),
        (("--pr", "a..b", "c"), "unexpected argument c"),
        (("--trail", "a..b"), "unrecognized arguments: --trail"),
        (("--p", "a..b"), "unrecognized arguments: --p"),
        (("--n", "a..b"), "unrecognized arguments: --n"),
        (("--help",), "unrecognized arguments: --help"),
        (("-h",), "unrecognized arguments: -h"),
    ):
        misuse = run_report(clone, *args)
        assert misuse.code == 1 and misuse.stdout == "", args
        assert misuse.stderr.splitlines() == [
            f"BROKEN: misinvocation: {detail} — fix: run it as {usage}",
            REPORT_CLOSING,
        ], args
    inside = clone.root / "sub"
    inside.mkdir()
    deep = clone.count("nowhere..HEAD", harness=HR, cwd=inside)
    assert deep.code == 1 and f"cannot read the range nowhere..HEAD in {clone.root}: fatal: " in deep.stderr
    for flag in ("", "--trailer", "--pr", "--notes"):
        args = (flag, "nowhere..HEAD") if flag else ("nowhere..HEAD",)
        unreadable = run_report(clone, *args)
        assert unreadable.code == 1 and unreadable.stdout == "", args
        first, closing_line = unreadable.stderr.splitlines()
        assert closing_line == REPORT_CLOSING
        assert first.startswith(f"BROKEN: git cannot read the range nowhere..HEAD in {clone.root}: fatal: ")
        assert first.endswith(
            " — fix: name commits this clone has, such as main..HEAD; a shallow clone may need git fetch"
            " --unshallow"
        )
    # the output log names the mode of each run: a report only reads, --pr and --notes change something
    log = clone.data / "const-change-cost.jsonl"
    for forms, mode in (
        ((), "report"),
        (("--trailer", "nowhere..HEAD"), "report"),
        (("--pr", "nowhere..HEAD"), "act"),
        (("--pr=nowhere..HEAD",), "act"),
        (("--notes", "nowhere..HEAD"), "act"),
        (("--notes=nowhere..HEAD",), "act"),
    ):
        seen = len(log.read_text(encoding="utf-8").splitlines())
        run_report(clone, *(forms or ("nowhere..HEAD",)))
        added = [json.loads(raw) for raw in log.read_text(encoding="utf-8").splitlines()[seen:]]
        assert added and {held["mode"] for held in added} == {mode}, (forms, added)
    (clone.root / ".git" / "refs" / "notes").write_text("a file where git wants a folder\n", encoding="utf-8")
    refused = run_report(clone, "--notes", "base..HEAD", env=AUTHOR)
    assert refused.code == 1 and refused.stdout == ""
    first, closing_line = refused.stderr.splitlines()
    assert closing_line == REPORT_CLOSING
    assert first.startswith(f"BROKEN: git could not write the note on {short(shas, 'counted')}: ")
    assert first.endswith(
        " — fix: repair what git names, then run cost-report.sh --notes again; the notes already written"
        " stand"
    )


@dataclass(frozen=True)
class Entry:
    """One entry of the module under test: its harness, the arguments and input of a plain run, the clause its
    C1, C14 and C15 close with (none, since the kit's check reads every entry here as a generator's) and its
    closing line."""

    harness: Harness
    script: str
    args: tuple[str, ...]
    stdin: str
    clause: str
    closing: str
    c2_clause: str  # the identity's clause, which closes the shared C2 alone for a generator
    requires: str = "2.15.0"  # the release of the shared package the entry file states

    def tail(self) -> str:
        return f" — {self.clause}" if self.clause else ""


def entries(clone: Clone) -> list[Entry]:
    return [
        Entry(H, "count-costs.py", ("--all",), "", "", CLOSING, CLAUSE),
        Entry(HS, "session-start.py", (), payload(S1, clone.root), "", START_CLOSING, START_CLAUSE),
        Entry(HU, "setup-commit-log.py", (), "", "", SETUP_CLOSING, SETUP_C2_CLAUSE),
        Entry(HR, "cost-report.py", (), "", "", REPORT_CLOSING, REPORT_C2_CLAUSE),
        Entry(HE, "effect-report.py", (), "", "", EFFECT_CLOSING, EFFECT_C2_CLAUSE),
    ]


@item(
    25, "each entry's install-failure lines, C1, C2, C14 and C15, close with its own clause, then its J line"
)
def test_install_failures(tmp_path: Path, clone: Clone) -> None:
    clone.start(S1, 0)
    tools = tmp_path / "tools"  # a PATH holding only sh, dirname and git: no python3
    tools.mkdir()
    for tool in ("sh", "dirname", "git"):
        found = shutil.which(tool)
        assert found, tool
        os.symlink(found, tools / tool)
    shadow = tmp_path / "shadow"  # PyYAML hidden: the shared C2, its clause this entry's
    shadow.mkdir()
    (shadow / "yaml.py").write_text("raise ImportError('simulated absence')\n", encoding="utf-8")
    lowered = (
        "import sys; sys.version_info = (3, 11, 0); path = sys.argv[1]; "
        "exec(compile(open(path).read(), path, 'exec'), {'__name__': '__main__', '__file__': path})"
    )
    for entry in entries(clone):
        env = clone.environment()
        no_python = entry.harness.run_gate(
            entry.stdin, args=list(entry.args), env={**env, "PATH": str(tools)}, cwd=clone.root
        )
        assert no_python.code == 1, entry.script
        assert no_python.stderr.splitlines() == [
            "BROKEN: const-change-cost needs python3 — fix: install Python 3.12 or newer"
            f" (https://www.python.org/downloads/){entry.tail()}",
            entry.closing,
        ], entry.script
        no_yaml = entry.harness.run_gate(
            entry.stdin, args=list(entry.args), env={**env, "PYTHONPATH": str(shadow)}, cwd=clone.root
        )
        assert no_yaml.code == 1, entry.script
        assert no_yaml.stderr.splitlines() == [
            "BROKEN: const-change-cost needs PyYAML — fix: run: python3 -m pip install -r"
            f" '{PLUGIN}/requirements.txt' — {entry.c2_clause}",
            entry.closing,
        ], entry.script
        path = SCRIPTS / entry.script  # the entry file run as an interpreter of 3.11 would run it
        old = entry.harness.run_gate(
            entry.stdin, command=[sys.executable, "-c", lowered, str(path)], env=env, cwd=clone.root
        )
        assert old.code == 1, entry.script
        assert old.stderr.splitlines() == [
            "BROKEN: const-change-cost needs Python 3.12 or newer, found 3.11 — fix: install a current"
            f" Python 3 (https://www.python.org/downloads/) and put it first on PATH{entry.tail()}",
            entry.closing,
        ], entry.script
        no_package = entry.harness.run_gate(  # the harness's shared folder left out, and no site-packages
            entry.stdin,
            args=list(entry.args),
            env={**env, "PYTHONPATH": ""},
            command=[sys.executable, "-S", str(path)],
            shared=False,
            cwd=clone.root,
        )
        assert no_package.code == 1, entry.script
        assert no_package.stderr.splitlines() == [
            f"BROKEN: const-change-cost needs the Python package constitution-layer-kit {entry.requires} or a"
            " later 2.x release,"
            f" and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says"
            f"{entry.tail()}",
            entry.closing,
        ], entry.script


# ------------------------------------------------------------------ T1 to T4, T24: start hook, setup

AUTHOR = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.invalid",
}
J1_HEAD = (
    "const-change-cost (advisory): this clone logs no commit, so none of its commits is counted — git's"
    " configuration lacks "
)
J1_ONE_HEAD = (
    "const-change-cost (advisory): this clone may leave commits unlogged, so they may get no count — git's"
    " configuration lacks "
)
J1_TAIL = (
    ". Load the skill const-change-cost:share-costs, tell the person, and run sh"
    ' "{root}/scripts/setup-commit-log.sh" only when they ask.'
)


J1_WRONG_HEAD = (
    "const-change-cost (advisory): this clone may leave commits unlogged, so they may get no count — git's"
    " configuration sets "
)
J1_WRONG_MIDDLE = " otherwise than setup-commit-log.sh does"
J19_WRONG_TAIL = (
    " otherwise than setup-commit-log.sh does, so a commit may go unlogged — run setup-commit-log.sh, and"
    " where this line still comes after that, take the key out of the place it names"
)


def remove_note(key: str, file: str | None) -> str:
    """The note of `--remove` for a key that git still reads from `file`, or from the environment."""
    if file is None:
        return (
            f"note: {key} is still set by a variable of this shell's environment, such as GIT_CONFIG_COUNT,"
            " and git reads it there — unset that variable"
        )
    return (
        f"note: {key} is still set in {file}, which --remove does not edit, and git reads it there — to take"
        " it out for every repository that reads that file, run"
        f' git config --file "{file}" --remove-section {key}'
    )


STANDS = "CHECK: both hooks of the commit log stand in git's configuration"


def wrong_check(*keys: tuple[str, str | Path]) -> str:
    """J19 for keys set otherwise than the setup sets them."""
    return "CHECK: git's configuration sets " + wrong_keys(*keys) + J19_WRONG_TAIL


def wrong_keys(*keys: tuple[str, str | Path]) -> str:
    """The `{keys}` of the lines for a key set otherwise than the setup sets it: each key with its file."""
    return " and ".join(f"{key} in {where}" for key, where in keys)


def payload(session: str, cwd: Path, source: str = "startup", transcript: str = "/t/s.jsonl") -> str:
    """A real SessionStart event, as Claude Code writes it to a hook's standard input."""
    return json.dumps(
        {
            "session_id": session,
            "transcript_path": transcript,
            "cwd": str(cwd),
            "hook_event_name": "SessionStart",
            "source": source,
        }
    )


def git_in(
    cwd: Path,
    *args: str,
    session: str | None = S1,
    check: bool = True,
    extra: Mapping[str, str] | None = None,
) -> str:
    """The real git, in `cwd`, as a session would run it: the variable of the session named, or unset."""
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_SESSION_ID"}
    env.update({**GIT_ENV, **AUTHOR, **(extra or {})})
    if session is not None:
        env["CLAUDE_CODE_SESSION_ID"] = session
    done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if check:
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr.strip()}"
    return done.stdout.strip()


def start_hook(clone: Clone, stdin: str, cwd: Path | None = None) -> Result:
    return HS.run_gate(stdin, env=clone.environment(), cwd=cwd or clone.root)


def setup_run(clone: Clone, *args: str, cwd: Path | None = None) -> Result:
    return clone.count(*args, harness=HU, cwd=cwd)


def local_config(root: Path) -> list[str]:
    return git_in(root, "config", "--local", "--list", session=None).splitlines()


def own_command(key: str) -> str:
    """The command the setup writes for the hook `key`."""
    return setup.command(setup.EVENT_OF[key][1])


def set_hook(root: Path, key: str, event: str) -> None:
    git_in(root, "config", "--local", f"{key}.command", own_command(key), session=None)
    git_in(root, "config", "--local", f"{key}.event", event, session=None)


def log_lines(clone: Clone, name: str) -> list[dict[str, object]]:
    path = clone.folder / name
    return [json.loads(raw) for raw in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


@item(1, "the start record: one compact JSON line in the common directory, from the checkout and a worktree")
def test_start_record(tmp_path: Path, clone: Clone) -> None:
    git_in(clone.root, "commit", "--allow-empty", "-q", "-m", "a")
    worktree = tmp_path / "wt"
    git_in(clone.root, "worktree", "add", "-q", str(worktree), "-b", "other")
    before = int(datetime.now(UTC).timestamp() * 1000)
    main = start_hook(clone, payload(S1, clone.root, "startup", "/t/one.jsonl"))
    linked = start_hook(clone, payload(S2, worktree, "resume", "/t/two.jsonl"), cwd=worktree)
    after = int(datetime.now(UTC).timestamp() * 1000)
    for done in (main, linked):
        assert (done.code, done.stdout.count("\n")) == (0, 1), done.stderr  # the start line J1 alone
    raw = (clone.folder / "starts.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(raw) == 2
    for text, session, source, transcript in (
        (raw[0], S1, "startup", "/t/one.jsonl"),
        (raw[1], S2, "resume", "/t/two.jsonl"),
    ):
        record = json.loads(text)
        assert list(record) == ["session", "ms", "source", "transcript_path"]
        assert (record["session"], record["source"], record["transcript_path"]) == (
            session,
            source,
            transcript,
        )
        assert isinstance(record["ms"], int) and before <= record["ms"] <= after
        assert text == json.dumps(record, separators=(",", ":"))  # compact
    assert not (worktree / ".git").is_dir() and not (worktree / "const-change-cost").exists()
    # D3: the hook records the plugin's data folder, which a run by hand has no variable for
    assert (clone.folder / "plugin-data").read_text(encoding="utf-8") == str(clone.data)
    # D4: each record of the output log names the session and its transcript, as rule 12 asks
    kept = [json.loads(raw) for raw in (clone.data / "const-change-cost.jsonl").read_text().splitlines()]
    assert [(held["mode"], held["session"], held["transcript"]) for held in kept] == [
        ("hook", S1, "/t/one.jsonl"),
        ("hook", S2, "/t/two.jsonl"),
    ]
    # a name that is not ASCII is written as it is, not as an escape
    start_hook(clone, payload(S3, clone.root, "startup", "/t/caf\u00e9.jsonl"))
    last = (clone.folder / "starts.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    assert last.endswith(',"source":"startup","transcript_path":"/t/caf\u00e9.jsonl"}'), last
    # D3: a hook run with another data folder replaces the one it recorded
    moved = clone.tmp / "moved-data"
    HS.run_gate(
        payload(S3, clone.root), env=clone.environment({"CLAUDE_PLUGIN_DATA": str(moved)}), cwd=clone.root
    )
    assert (clone.folder / "plugin-data").read_text(encoding="utf-8") == str(moved)


@item(2, "J1 with both hooks and with one missing; nothing printed when both stand or outside a repository")
def test_start_line(tmp_path: Path, clone: Clone) -> None:
    root = str(PLUGIN)
    both = start_hook(clone, payload(S1, clone.root))
    assert both.code == 0 and both.stderr == ""
    assert both.stdout.splitlines() == [
        J1_HEAD + f"{HOOK_COMMIT} and {HOOK_MERGE}" + J1_TAIL.format(root=root)
    ]
    set_hook(clone.root, HOOK_COMMIT, "post-commit")
    only_merge_missing = start_hook(clone, payload(S1, clone.root))
    assert only_merge_missing.stdout.splitlines() == [J1_ONE_HEAD + HOOK_MERGE + J1_TAIL.format(root=root)]
    git_in(clone.root, "config", "--local", "--remove-section", HOOK_COMMIT, session=None)
    set_hook(clone.root, HOOK_MERGE, "post-merge")
    only_commit_missing = start_hook(clone, payload(S1, clone.root))
    assert only_commit_missing.stdout.splitlines() == [J1_ONE_HEAD + HOOK_COMMIT + J1_TAIL.format(root=root)]
    set_hook(clone.root, HOOK_COMMIT, "post-merge")  # a hook on the wrong event is no hook of the log
    wrong_event = start_hook(clone, payload(S1, clone.root))
    config = clone.root / ".git" / "config"
    assert wrong_event.stdout.splitlines() == [
        J1_WRONG_HEAD
        + wrong_keys((f"{HOOK_COMMIT}.event", str(config)))
        + J1_WRONG_MIDDLE
        + J1_TAIL.format(root=root)
    ]
    set_hook(clone.root, HOOK_COMMIT, "post-commit")
    git_in(clone.root, "config", "--local", "--unset-all", f"{HOOK_COMMIT}.event", session=None)
    git_in(clone.root, "config", "--local", "--add", f"{HOOK_COMMIT}.event", "post-merge", session=None)
    git_in(clone.root, "config", "--local", "--add", f"{HOOK_COMMIT}.event", "post-commit", session=None)
    standing = start_hook(clone, payload(S1, clone.root))  # both stand, one on two events
    assert (standing.code, standing.stdout, standing.stderr) == (0, "", "")
    # a command that logs nothing is no hook of the log, in the clone's file or over a right global one
    for key in (HOOK_COMMIT, HOOK_MERGE):
        git_in(clone.root, "config", "--local", f"{key}.command", "true", session=None)
    both_true = start_hook(clone, payload(S1, clone.root))
    assert both_true.stdout.splitlines() == [
        J1_WRONG_HEAD
        + wrong_keys((f"{HOOK_COMMIT}.command", str(config)), (f"{HOOK_MERGE}.command", str(config)))
        + J1_WRONG_MIDDLE
        + J1_TAIL.format(root=root)
    ]
    right = tmp_path / "global-config"
    for key, event in ((HOOK_COMMIT, "post-commit"), (HOOK_MERGE, "post-merge")):
        git_in(clone.root, "config", "--file", str(right), f"{key}.command", own_command(key), session=None)
        git_in(clone.root, "config", "--file", str(right), f"{key}.event", event, session=None)
    over_global = HS.run_gate(
        payload(S1, clone.root), env=clone.environment({"GIT_CONFIG_GLOBAL": str(right)}), cwd=clone.root
    )
    assert over_global.stdout == both_true.stdout, "the clone's own `true` is the last command: git runs it"
    git_in(clone.root, "config", "--local", "--remove-section", HOOK_MERGE, session=None)
    one_of_each = start_hook(clone, payload(S1, clone.root))  # a hook missing and one wrong are two lines
    assert one_of_each.stdout.splitlines() == [
        J1_ONE_HEAD + HOOK_MERGE + J1_TAIL.format(root=root),
        J1_WRONG_HEAD
        + wrong_keys((f"{HOOK_COMMIT}.command", str(config)))
        + J1_WRONG_MIDDLE
        + J1_TAIL.format(root=root),
    ]
    git_in(clone.root, "config", "--local", "--remove-section", HOOK_COMMIT, session=None)
    for key in (HOOK_COMMIT, HOOK_MERGE):
        set_hook(clone.root, key, setup.EVENT_OF[key][0])
    assert start_hook(clone, payload(S1, clone.root)).stdout == ""
    assert len(log_lines(clone, "starts.jsonl")) == 9  # every start is logged, the line or not
    outside = tmp_path / "outside"
    outside.mkdir()
    env = {"GIT_CEILING_DIRECTORIES": str(tmp_path)}
    nowhere = HS.run_gate(payload(S1, outside), env=clone.environment(env), cwd=outside)
    assert (nowhere.code, nowhere.stdout, nowhere.stderr) == (0, "", "")
    assert list(outside.iterdir()) == []
    assert len(log_lines(clone, "starts.jsonl")) == 9


@item(
    3, "the setup: J17 with both hooks and nothing else written; J19 both ways; J18 keeping the logs; old git"
)
def test_setup(tmp_path: Path, clone: Clone, monkeypatch: pytest.MonkeyPatch) -> None:
    git_edges(tmp_path, clone, monkeypatch)
    config = clone.root / ".git" / "config"
    before = local_config(clone.root)
    checked = setup_run(clone, "--check")
    assert (checked.code, checked.stdout.splitlines(), checked.stderr) == (
        0,
        [
            f"CHECK: git's configuration lacks {HOOK_COMMIT} and {HOOK_MERGE}"
            " — setup-commit-log.sh writes them"
        ],
        "",
    )
    done = setup_run(clone)
    assert (done.code, done.stderr) == (0, "")
    assert done.stdout.splitlines() == [
        f"SET: {HOOK_COMMIT} on post-commit and {HOOK_MERGE} on post-merge written into {config}"
        " — each commit git runs them for is logged from now on"
    ]
    after = local_config(clone.root)
    added = [line for line in after if line not in before]
    assert sorted(line.split("=", 1)[0] for line in added) == [
        f"{HOOK_COMMIT}.command",
        f"{HOOK_COMMIT}.event",
        f"{HOOK_MERGE}.command",
        f"{HOOK_MERGE}.event",
    ]
    assert [line for line in before if line not in after] == [], "nothing that stood was changed"
    assert f"{HOOK_COMMIT}.event=post-commit" in after and f"{HOOK_MERGE}.event=post-merge" in after
    for key in (HOOK_COMMIT, HOOK_MERGE):
        value = git_in(clone.root, "config", "--local", "--get", f"{key}.command", session=None)
        assert value.startswith("python3 -c '") and value.endswith("'") and "\n" not in value
    again = setup_run(clone)  # a second run writes the same, and adds nothing
    assert again.code == 0 and sorted(local_config(clone.root)) == sorted(after)
    both = setup_run(clone, "--check")
    assert (both.code, both.stdout.splitlines()) == (
        0,
        ["CHECK: both hooks of the commit log stand in git's configuration"],
    )
    git_in(clone.root, "config", "--local", "--remove-section", HOOK_MERGE, session=None)
    one = setup_run(clone, "--check")
    assert (one.code, one.stdout.splitlines()) == (
        0,
        [f"CHECK: git's configuration lacks {HOOK_MERGE} — setup-commit-log.sh writes them"],
    )
    setup_run(clone)
    # a hook with its event and no command, or an empty command, does not stand
    lacks = [f"CHECK: git's configuration lacks {HOOK_COMMIT} — setup-commit-log.sh writes them"]
    git_in(clone.root, "config", "--local", "--unset", f"{HOOK_COMMIT}.command", session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == lacks
    git_in(clone.root, "config", "--local", f"{HOOK_COMMIT}.command", " ", session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == [
        wrong_check((f"{HOOK_COMMIT}.command", config))
    ]
    # a command of bytes that are no UTF-8, or one that logs nothing, is no hook of the log
    git_in(clone.root, "config", "--local", f"{HOOK_COMMIT}.command", "caf\udcff", session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == [
        wrong_check((f"{HOOK_COMMIT}.command", config))
    ]
    setup_run(clone)
    for key in (HOOK_COMMIT, HOOK_MERGE):
        git_in(clone.root, "config", "--local", f"{key}.command", "true", session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == [
        wrong_check((f"{HOOK_COMMIT}.command", config), (f"{HOOK_MERGE}.command", config))
    ]
    # the clone's own command is the last, so it wins over a right one in the global file
    right = tmp_path / "global-config"
    for key, event in ((HOOK_COMMIT, "post-commit"), (HOOK_MERGE, "post-merge")):
        git_in(clone.root, "config", "--file", str(right), f"{key}.command", own_command(key), session=None)
        git_in(clone.root, "config", "--file", str(right), f"{key}.event", event, session=None)
    over = clone.count("--check", harness=HU, env={"GIT_CONFIG_GLOBAL": str(right)})
    assert over.stdout.splitlines() == [
        wrong_check((f"{HOOK_COMMIT}.command", config), (f"{HOOK_MERGE}.command", config))
    ]
    setup_run(clone)
    assert setup_run(clone, "--check").stdout.splitlines() == [STANDS]
    # a lost quote and a line break after `-c` cannot be run; a lone backslash cannot be split; a carriage
    # return is a blank to Python and no blank to the shell; another program on PATH logs nothing
    own = own_command(HOOK_COMMIT)
    for broken in (
        own.replace("python3", "true", 1),
        own[:-1],
        own.replace(" -c ", " -c\n", 1),
        own.replace(" -c ", " -c\r", 1),
        own + " \\",
        "python3 -c '" + own.split("'")[1] + "'\n",
    ):
        git_in(clone.root, "config", "--local", f"{HOOK_COMMIT}.command", broken, session=None)
        assert setup_run(clone, "--check").stdout.splitlines() == [
            wrong_check((f"{HOOK_COMMIT}.command", config))
        ], repr(broken)
    # a full path for python3 is the setup's command; a path that is gone is not
    python = shutil.which("python3")
    assert python
    git_in(
        clone.root,
        "config",
        "--local",
        f"{HOOK_COMMIT}.command",
        own.replace("python3", python, 1),
        session=None,
    )
    assert setup_run(clone, "--check").stdout.splitlines() == [STANDS]
    gone = own.replace("python3", str(tmp_path / "gone" / "python3"), 1)
    git_in(clone.root, "config", "--local", f"{HOOK_COMMIT}.command", gone, session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == [
        wrong_check((f"{HOOK_COMMIT}.command", config))
    ]
    setup_run(clone)
    # the event is compared exactly; an empty one in an included file clears those before it, and the line
    # names that file
    git_in(
        clone.root, "config", "--local", "--replace-all", f"{HOOK_MERGE}.event", " post-merge", session=None
    )
    assert setup_run(clone, "--check").stdout.splitlines() == [wrong_check((f"{HOOK_MERGE}.event", config))]
    setup_run(clone)
    included = tmp_path / "caf\u00e9" / "included"
    included.parent.mkdir()
    git_in(clone.root, "config", "--file", str(included), f"{HOOK_COMMIT}.event", "", session=None)
    git_in(clone.root, "config", "--local", "include.path", str(included), session=None)
    sub = clone.root / "below"
    sub.mkdir()
    cleared = setup_run(clone, "--check", cwd=sub)
    assert cleared.stdout.splitlines() == [wrong_check((f"{HOOK_COMMIT}.event", str(included)))]
    git_in(clone.root, "config", "--local", "--unset", "include.path", session=None)
    # a command set by the environment is no file's
    shown = clone.count(
        "--check",
        harness=HU,
        env={
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"{HOOK_MERGE}.command",
            "GIT_CONFIG_VALUE_0": "true",
        },
    )
    assert shown.stdout.splitlines() == [wrong_check((f"{HOOK_MERGE}.command", "the environment"))]
    # a key missing and a key wrong are two lines
    git_in(clone.root, "config", "--local", "--remove-section", HOOK_MERGE, session=None)
    git_in(clone.root, "config", "--local", f"{HOOK_COMMIT}.command", "true", session=None)
    assert setup_run(clone, "--check").stdout.splitlines() == [
        f"CHECK: git's configuration lacks {HOOK_MERGE} — setup-commit-log.sh writes them",
        wrong_check((f"{HOOK_COMMIT}.command", config)),
    ]
    setup_run(clone)
    clone.start(S1, 0)  # a log the removal must keep
    clone.commit("a" * 40, 1, S1)
    removed = setup_run(clone, "--remove")
    assert (removed.code, removed.stderr) == (0, "")
    assert removed.stdout.splitlines() == [
        f"REMOVED: {HOOK_COMMIT} and {HOOK_MERGE} removed from {config} — the logs and the counts stay in"
        f" {clone.folder}"
    ]
    assert local_config(clone.root) == before
    assert len(log_lines(clone, "starts.jsonl")) == 1 and len(log_lines(clone, "commits.jsonl")) == 1
    assert setup_run(clone, "--remove").code == 0  # nothing to remove is done
    # a key that another file or the environment still sets is named, once for each hook and file
    removed_line = removed.stdout.splitlines()
    other = tmp_path / "global-hooks"
    for key, event in ((HOOK_COMMIT, "post-commit"), (HOOK_MERGE, "post-merge")):
        git_in(clone.root, "config", "--file", str(other), f"{key}.command", own_command(key), session=None)
        git_in(clone.root, "config", "--file", str(other), f"{key}.event", event, session=None)
    setup_run(clone)
    in_global = clone.count("--remove", harness=HU, env={"GIT_CONFIG_GLOBAL": str(other)})
    assert (in_global.code, in_global.stderr) == (0, "")
    assert in_global.stdout.splitlines() == [
        removed_line[0],
        remove_note(HOOK_COMMIT, str(other)),
        remove_note(HOOK_MERGE, str(other)),
    ]
    # a path git gives relative to the top folder is given whole, also from a folder below
    included = clone.root / "caf\u00e9-hooks"
    git_in(clone.root, "config", "--file", str(included), f"{HOOK_MERGE}.event", "post-merge", session=None)
    git_in(clone.root, "config", "--local", "include.path", "../caf\u00e9-hooks", session=None)
    sub = clone.root / "below"
    sub.mkdir(exist_ok=True)
    in_included = setup_run(clone, "--remove", cwd=sub)
    assert in_included.stdout.splitlines() == [
        removed_line[0],
        remove_note(HOOK_MERGE, os.path.join(str(clone.root), ".git/../caf\u00e9-hooks")),
    ]
    git_in(clone.root, "config", "--local", "--unset", "include.path", session=None)
    from_environment = clone.count(
        "--remove",
        harness=HU,
        env={
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"{HOOK_MERGE}.event",
            "GIT_CONFIG_VALUE_0": "post-merge",
        },
    )
    assert from_environment.stdout.splitlines() == [removed_line[0], remove_note(HOOK_MERGE, None)]
    assert setup_run(clone, "--remove").stdout.splitlines() == removed_line  # nothing left: J18 alone
    # a git older than 2.54 is refused, and nothing is written
    real = shutil.which("git")
    assert real
    fake = tmp_path / "fakegit"
    fake.mkdir()
    fake_program(
        fake / "git",
        f'[ "$1" = "--version" ] && {{ echo "git version 2.53.1"; exit 0; }}\nexec {real} "$@"\n',
    )
    old = clone.count(harness=HU, env={"PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"})
    assert old.code == 1 and old.stdout == ""
    assert old.stderr.splitlines() == [
        "BROKEN: const-change-cost needs git 2.54 or newer, which runs hooks set in its configuration, and"
        " found 2.53.1 — fix: install a newer git (https://git-scm.com/downloads), then run"
        " setup-commit-log.sh again",
        SETUP_CLOSING,
    ]
    assert local_config(clone.root) == before
    # the eval scaffold sets the setup's own commands, so that the check has nothing to name there
    seeded = tmp_path / "seeded"
    seeded.mkdir()
    env = {**os.environ, **GIT_ENV, **AUTHOR}
    scaffold = SCRIPTS.parent.parent / "evals" / "share-costs" / "scaffold.sh"
    subprocess.run(["sh", str(scaffold)], cwd=seeded, env=env, check=True, capture_output=True)
    for key in (HOOK_COMMIT, HOOK_MERGE):
        assert git_in(seeded, "config", "--local", "--get", f"{key}.command", session=None) == own_command(
            key
        )


@item(
    4,
    "the commit log by a real git: commit, amend, cherry-pick, rebase, a merge's commit and merge --no-ff"
    " once each; a fast-forward not; no variable an empty session; a worktree into the same file",
)
def test_commit_log(tmp_path: Path, clone: Clone) -> None:
    root = clone.root
    assert setup_run(clone).code == 0
    seen = {"count": 0}

    def logged(label: str, *, wanted: int, session: str = S1, event: str = "commit") -> None:
        lines = log_lines(clone, "commits.jsonl")
        assert len(lines) == seen["count"] + wanted, f"{label}: {lines[seen['count'] :]}"
        for line in lines[seen["count"] :]:
            assert list(line) == ["sha", "ms", "session", "event"], label
            assert line["session"] == session and line["event"] == event, f"{label}: {line}"
            assert line["sha"] == git_in(root, "rev-parse", "HEAD", session=None), label
        seen["count"] = len(lines)

    started = int(datetime.now(UTC).timestamp() * 1000)
    git_in(root, "branch", "-M", "main", check=False)
    git_in(root, "commit", "--allow-empty", "-q", "-m", "a")
    logged("commit", wanted=1)
    git_in(root, "commit", "--amend", "--allow-empty", "-q", "-m", "a2")
    logged("amend", wanted=1)
    git_in(root, "checkout", "-q", "-b", "side")
    (root / "f").write_text("x\n", encoding="utf-8")
    git_in(root, "add", "f")
    git_in(root, "commit", "-q", "-m", "b")
    logged("a commit on a branch", wanted=1)
    git_in(root, "checkout", "-q", "main")
    git_in(root, "commit", "--allow-empty", "-q", "-m", "m1")
    logged("a commit on main", wanted=1)
    git_in(root, "cherry-pick", "side")
    logged("cherry-pick", wanted=1)
    git_in(root, "checkout", "-q", "-b", "replay", "side")
    (root / "h").write_text("y\n", encoding="utf-8")
    git_in(root, "add", "h")
    git_in(root, "commit", "-q", "-m", "replayed")
    logged("a commit to replay", wanted=1)
    git_in(root, "rebase", "-q", "main")
    logged("rebase", wanted=1)
    git_in(root, "checkout", "-q", "main")
    # a merge that stops on a conflict and is concluded by a commit
    for branch, text in (("one", "1\n"), ("two", "2\n")):
        git_in(root, "checkout", "-q", "-b", branch, "main")
        (root / "g").write_text(text, encoding="utf-8")
        git_in(root, "add", "g")
        git_in(root, "commit", "-q", "-m", branch)
        logged(f"commit {branch}", wanted=1)
    git_in(root, "merge", "one", check=False)  # stops on the conflict, makes no commit
    assert git_in(root, "ls-files", "--unmerged", session=None) != ""
    logged("a merge that stops on a conflict", wanted=0)
    (root / "g").write_text("both\n", encoding="utf-8")
    git_in(root, "add", "g")
    git_in(root, "commit", "-q", "--no-edit")
    logged("the commit that concludes a merge", wanted=1)
    git_in(root, "checkout", "-q", "main")
    git_in(root, "checkout", "-q", "-b", "n1")
    git_in(root, "commit", "--allow-empty", "-q", "-m", "n1")
    logged("a commit to merge", wanted=1)
    git_in(root, "checkout", "-q", "main")
    git_in(root, "commit", "--allow-empty", "-q", "-m", "m2")
    logged("a commit on main again", wanted=1)
    # a squash merge fires post-merge with no new commit; the commit that concludes it is logged as a commit
    git_in(root, "checkout", "-q", "-b", "sq")
    (root / "s").write_text("squashed\n", encoding="utf-8")
    git_in(root, "add", "s")
    git_in(root, "commit", "-q", "-m", "sq1")
    logged("a commit to squash", wanted=1)
    git_in(root, "checkout", "-q", "main")
    git_in(root, "merge", "--squash", "-q", "sq")
    assert git_in(root, "diff", "--cached", "--name-only", session=None) == "s"
    logged("merge --squash", wanted=0)
    git_in(root, "commit", "-q", "-m", "squashed")
    logged("the commit that concludes a squash merge", wanted=1)
    git_in(root, "merge", "--no-ff", "-q", "-m", "merged", "n1")
    logged("merge --no-ff", wanted=1, event="merge")
    # a fast-forward fires post-merge and makes no commit
    git_in(root, "checkout", "-q", "-b", "ahead")
    git_in(root, "commit", "--allow-empty", "-q", "-m", "ahead")
    logged("a commit before a fast-forward", wanted=1)
    git_in(root, "checkout", "-q", "main")
    git_in(root, "merge", "--ff-only", "-q", "ahead")
    logged("merge --ff-only", wanted=0)
    upstream = tmp_path / "upstream"
    git_in(tmp_path, "clone", "-q", str(root), str(upstream))
    git_in(upstream, "commit", "--allow-empty", "-q", "-m", "upstream", session=None)
    git_in(root, "pull", "-q", "--ff-only", str(upstream), "main")
    logged("pull --ff-only", wanted=0)
    # a fast-forward onto a branch whose tip is a merge commit: HEAD has a second parent, so only the
    # reflog's word "Fast-forward" keeps it out of the log
    far = tmp_path / "far"
    git_in(tmp_path, "clone", "-q", str(root), str(far))
    for base, name in ((root, "mb"), (far, "fb")):
        who = S1 if base == root else None
        git_in(base, "checkout", "-q", "-b", name, "main", session=who)
        git_in(base, "commit", "--allow-empty", "-q", "-m", f"{name}1", session=who)
        git_in(base, "checkout", "-q", "-b", f"{name}2", "main", session=who)
        git_in(base, "commit", "--allow-empty", "-q", "-m", f"{name}2", session=who)
        git_in(base, "checkout", "-q", name, session=who)
        git_in(base, "merge", "--no-ff", "-q", "-m", f"{name} merged", f"{name}2", session=who)
    assert len(log_lines(clone, "commits.jsonl")) == seen["count"] + 3  # two commits and the merge, logged
    seen["count"] += 3
    git_in(root, "checkout", "-q", "main")
    old_main = git_in(root, "rev-parse", "main", session=None)
    git_in(root, "merge", "--ff-only", "-q", "mb")
    assert git_in(root, "rev-parse", "HEAD^2", session=None)  # the tip is a merge commit
    logged("merge --ff-only onto a merge commit", wanted=0)
    git_in(far, "checkout", "-q", "main", session=None)
    git_in(far, "merge", "--ff-only", "-q", "fb", session=None)
    git_in(root, "checkout", "-q", "-b", "behind", old_main)
    git_in(root, "pull", "-q", "--ff-only", str(far), "fb")
    assert git_in(root, "rev-parse", "HEAD^2", session=None)
    logged("pull --ff-only onto a merge commit", wanted=0)
    git_in(root, "checkout", "-q", "main")
    # no variable: the commit is logged, with an empty session
    git_in(root, "commit", "--allow-empty", "-q", "-m", "by hand", session=None)
    logged("no variable", wanted=1, session="")
    # a linked worktree logs into the clone's own file
    worktree = tmp_path / "wt"
    git_in(root, "worktree", "add", "-q", str(worktree), "-b", "wtb")
    git_in(worktree, "commit", "--allow-empty", "-q", "-m", "in the worktree", session=S2)
    lines = log_lines(clone, "commits.jsonl")
    assert len(lines) == seen["count"] + 1
    assert lines[-1]["session"] == S2 and lines[-1]["sha"] == git_in(worktree, "rev-parse", "HEAD")
    assert not (worktree / ".git").is_dir() and not (worktree / "const-change-cost").exists()
    stamps = [int(str(line["ms"])) for line in lines]
    assert stamps == sorted(stamps) and started <= stamps[0] <= stamps[-1] <= int(
        datetime.now(UTC).timestamp() * 1000
    )


@item(
    24,
    "the hooks file: five handlers in exec form, integer timeouts, async on two, no matcher, no other event",
)
def test_hooks_file() -> None:
    text = (PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8")
    hooks = json.loads(text)
    start_handler = {
        "type": "command",
        "command": "sh",
        "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/session-start.sh"],
        "timeout": 30,
    }
    count_all = {
        "type": "command",
        "command": "sh",
        "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/count-costs.sh", "--all"],
        "async": True,
        "timeout": 600,
    }
    count_session = {
        "type": "command",
        "command": "sh",
        "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/count-costs.sh", "--session"],
        "async": True,
        "timeout": 600,
    }
    script = "${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh"
    pointer = {"type": "command", "command": "sh", "args": [script], "timeout": 5}
    pointer_subagent = pointer | {"args": [script, "--subagent"]}
    assert hooks == {
        "hooks": {
            "SessionStart": [{"hooks": [start_handler, count_all, pointer]}],
            "Stop": [{"hooks": [count_session]}],
            "SubagentStart": [{"hooks": [pointer_subagent]}],
        }
    }
    handlers = [h for groups in hooks["hooks"].values() for group in groups for h in group["hooks"]]
    assert len(handlers) == 5 and "matcher" not in text
    for handler in handlers:
        assert type(handler["timeout"]) is int and handler["command"] == "sh"
        assert (PLUGIN / handler["args"][0].replace("${CLAUDE_PLUGIN_ROOT}/", "")).is_file()
    assert [h for h in handlers if h.get("async")] == [count_all, count_session]


SKILL_FILE = PLUGIN / "skills" / "share-costs" / "SKILL.md"
SKILL_ORDER = "Load this skill first, before "
SKILL_ADVISORY = "Advisory: it shapes what is shared and when; no gate holds it,"


@item(
    26,
    "the always-on texts, shipped and read as written: the skill's description at 742 characters, opening"
    " with its order and closing with its advisory line, J1 and its line for a key set otherwise at the"
    " sizes the document states",
)
def test_always_on_texts() -> None:
    text = SKILL_FILE.read_text(encoding="utf-8")
    parts = text.split("---\n", 2)
    assert parts[0] == "" and len(parts) == 3, "the skill opens with its front matter"
    front = yaml.safe_load(parts[1])
    assert sorted(front) == ["description", "name"], "no when_to_use and no other key"
    assert front["name"] == "share-costs"
    description = front["description"]
    assert len(description) == 742
    assert description.startswith(
        SKILL_ORDER + "a pull request is opened or merged, or a work branch is merged into the main branch"
        " with git merge, in a clone where "
    )
    assert " — every time, whether or not the cost seems wanted. It shares what each commit cost: " in (
        description
    )
    assert description.index("Use when asked what a branch or a commit cost") < description.index("Advisory:")
    assert description.endswith("every figure.") and SKILL_ADVISORY in description
    assert description.count("Advisory:") == 1
    for command in ("cost-report.sh --pr", "cost-report.sh --trailer"):
        assert command in description
    # The text names the commands by their plugin paths and references nothing in the kit.
    for command in ("cost-report.sh", "count-costs.sh", "setup-commit-log.sh"):
        assert f'"${{CLAUDE_PLUGIN_ROOT}}/scripts/{command}"' in parts[2], command
        assert (SCRIPTS / command).is_file(), command
    for kit_word in ("MODULE.md", "dec-0", "res-0", "requirements.md", "docs/", "rollout"):
        assert kit_word not in text, kit_word
    # J1 has the sizes the document states, with the hooks' names and without the placeholder
    fixed = J1_HEAD + J1_TAIL.format(root="")
    both = messages.j1_start_line([HOOK_COMMIT, HOOK_MERGE], "{root}")
    assert len(both.replace("{root}", "")) == 307
    assert len(messages.j1_start_line([HOOK_COMMIT], "").replace("{root}", "")) == 277
    assert len(messages.j1_start_line([HOOK_MERGE], "").replace("{root}", "")) == 276
    # the line for a key set otherwise, the keys' names apart from the files' paths
    commands = [(f"{HOOK_COMMIT}.command", ""), (f"{HOOK_MERGE}.command", "")]
    assert len(messages.j1_wrong_line(commands, "")) == 373
    events = [(f"{HOOK_COMMIT}.event", ""), (f"{HOOK_MERGE}.event", "")]
    assert len(messages.j1_wrong_line(commands + events, "")) == 460
    one_hook = [(f"{HOOK_COMMIT}.command", ""), (f"{HOOK_COMMIT}.event", "")]
    assert len(messages.j1_wrong_line(one_hook, "")) == 372
    assert len(messages.j1_start_line([HOOK_MERGE], "")) + len(messages.j1_wrong_line(one_hook, "")) == 648
    assert "share-costs" in J1_TAIL and fixed.count("share-costs") == 1


@item(
    31,
    "a commit whose session has no logged start, or made before it, gets no count, even where another"
    " session's transcript holds its records",
)
def test_no_start_is_made_up(clone: Clone, tmp_path: Path, installed: Path) -> None:
    """S3 committed, but its start was never logged. Its records stand inside the parent's transcript, as a
    fork's copies do. No start is made up from them: the commit is never counted. Nor is a commit counted
    that its session made before the session's first logged start: its window holds no record, and a count
    of 0 tokens would be a made-up count."""
    with clone.transcript(S1).open("a", encoding="utf-8") as handle:
        handle.write(user_record(S3, 6))
        handle.write(user_record(S3, 14))
    clone.start(S1, 0)
    clone.commit("a" * 40, 13, S3)
    done = clone.count("--all")
    assert (done.code, done.stdout.splitlines()) == (0, [counted_line(0, 0, 0, 1)]), (
        done.stderr
    )  # no J11 line
    assert clone.kept() == []
    commits, _ = logs.read_commits(clone.folder)
    starts, _ = logs.read_starts(clone.folder)
    tally = counting.Tally()
    counting.count_session(
        S3, commits, [line for line in starts if line.session == S3], {}, None, clone.folder, tally
    )
    assert tally.not_counted == [NotCounted("a" * 40, Reason.NO_START, S3)]
    # D1: S1's commit at 3 s precedes its first logged start, at 5 s: named J11.3, never kept as 0 tokens;
    # the commit after the start is counted from the start on
    early = Clone.make(tmp_path / "early", installed)
    early.start(S1, 5)
    early.commit("e" * 40, 3, S1)
    early.commit("f" * 40, 13, S1)
    early.append_record(S1, 14)
    done = early.count("--all")
    assert (done.code, done.stdout.splitlines()) == (0, [counted_line(1, 0, 0, 1)]), (
        done.stderr
    )  # no J11 line
    files = [path for path in (FIXTURE / S1).rglob("*.jsonl")] + [FIXTURE / f"{S1}.jsonl"]
    after_the_start = apart(files, S1, 5, [3, 13])[1]
    assert after_the_start > 0
    assert [(held["sha"], held["total"]) for held in early.kept()] == [("f" * 40, after_the_start)]
    commits, _ = logs.read_commits(early.folder)
    starts, _ = logs.read_starts(early.folder)
    tally = counting.Tally()
    counting.count_session(S1, commits, starts, {}, None, early.folder, tally)
    assert tally.not_counted == [
        NotCounted("e" * 40, Reason.NO_START, S1),
        NotCounted("f" * 40, Reason.WAITING, S1),
    ]
    # a commit in the very millisecond of the first start is not before it: it waits, it is not "no start"
    equal = Clone.make(tmp_path / "equal", installed)
    equal.start(S1, 5)
    equal.commit("g" * 40, 5, S1)
    commits, _ = logs.read_commits(equal.folder)
    starts, _ = logs.read_starts(equal.folder)
    tally = counting.Tally()
    counting.count_session(S1, commits, starts, {}, None, equal.folder, tally)
    assert tally.not_counted == [NotCounted("g" * 40, Reason.WAITING, S1)]
    assert report.reason_of("g" * 40, {line.sha: line for line in commits}, {S1: starts}) == NotCounted(
        "g" * 40, Reason.WAITING, S1
    )
    commits, _ = logs.read_commits(early.folder)
    starts, _ = logs.read_starts(early.folder)
    # the report names it the same way
    commit_of = {line.sha: line for line in commits}
    assert report.reason_of("e" * 40, commit_of, {S1: starts}) == NotCounted("e" * 40, Reason.NO_START, S1)
    assert report.reason_of("f" * 40, commit_of, {S1: starts}).reason is Reason.WAITING


@item(
    33,
    "a SessionStart event with no transcript_path exits 0 and logs the start with an empty path; the count's"
    " stdout is the J3 line alone, and the report names the commit as having no transcript",
)
def test_start_without_a_transcript_path(clone: Clone) -> None:
    """A SessionStart event may leave the field out; the shared reader takes it as optional."""
    bare = json.dumps(
        {"session_id": S1, "cwd": str(clone.root), "hook_event_name": "SessionStart", "source": "startup"}
    )
    done = start_hook(clone, bare)
    assert (done.code, done.stderr) == (0, ""), done.stderr
    records = log_lines(clone, "starts.jsonl")
    assert [(held["session"], held["transcript_path"]) for held in records] == [(S1, "")]
    not_text = json.dumps({**json.loads(bare), "transcript_path": 7})
    assert start_hook(clone, not_text).code == 0  # a field that is no string is read as absent too
    assert [held["transcript_path"] for held in log_lines(clone, "starts.jsonl")] == ["", ""]
    # the event's own cwd names the clone, whatever folder the hook runs in; a cwd that is no text is
    # left out and the folder of the run is used
    elsewhere = start_hook(clone, payload(S2, clone.root), cwd=clone.tmp)
    assert (elsewhere.code, elsewhere.stderr) == (0, ""), elsewhere.stderr
    numeric = start_hook(clone, json.dumps({**json.loads(bare), "session_id": S3, "cwd": 7}))
    assert (numeric.code, numeric.stderr) == (0, ""), numeric.stderr
    assert [held["session"] for held in log_lines(clone, "starts.jsonl")] == [S1, S1, S2, S3]
    later = int(str(records[0]["ms"])) + 1000
    clone.append_line("commits.jsonl", {"sha": "a" * 40, "ms": later, "session": S1, "event": "commit"})
    counted = clone.count("--all")  # Path("") would be the current folder: the path is skipped instead
    assert (counted.code, counted.stdout.splitlines()) == (0, [counted_line(0, 0, 0, 1)]), counted.stderr
    commits, _ = logs.read_commits(clone.folder)
    starts, _ = logs.read_starts(clone.folder)
    tally = counting.Tally()
    own_starts = [line for line in starts if line.session == S1]
    counting.count_session(S1, commits, own_starts, {}, None, clone.folder, tally)
    assert tally.not_counted == [NotCounted("a" * 40, Reason.NO_TRANSCRIPT, S1, "")]
    commit_of = {line.sha: line for line in commits}
    assert report.reason_of("a" * 40, commit_of, {S1: own_starts}) == NotCounted(
        "a" * 40, Reason.NO_TRANSCRIPT, S1, ""
    )
    # the printed lines: the count's closing line holds the commit among those that cannot be counted, and the
    # count prints no J11 line; the report prints J11.5 in its form for a start event that carried no path
    git_in(clone.root, "commit", "--allow-empty", "-q", "-m", "one", session=None)
    git_in(clone.root, "commit", "--allow-empty", "-q", "-m", "two", session=None)
    sha = git_in(clone.root, "rev-parse", "HEAD", session=None)
    clone.append_line("commits.jsonl", {"sha": sha, "ms": later, "session": S1, "event": "commit"})
    shown = run_report(clone, "HEAD~1..HEAD")
    assert shown.code == 0 and shown.stderr == "", shown.stderr
    assert shown.stdout.splitlines() == [
        f"CHANGE-COST: 1 commit(s) of HEAD~1..HEAD, 0 counted, 1 not counted — {LIST_PRICE}",
        f"{sha[:12]}: not counted — no transcript of session {S1} can be read: its start event carried no"
        " transcript path",
        "total, 0 counted commit(s): input 0, output 0, cache write 0, cache read 0, total 0 tokens; $0.00 at"
        " list price; 0 replies; models: none; compactions: 0; unpriced: none",
    ]
    # a later line of the session has a path, and nothing stands there: both reports give the reason of a
    # logged path, with the earliest one, not that of a start without one
    for ms, path in ((later + 2, "/gone/late.jsonl"), (later + 1, "/gone/early.jsonl")):
        clone.append_line(
            "starts.jsonl", {"session": S1, "ms": ms, "source": "stop", "transcript_path": path}
        )
    shown = run_report(clone, "HEAD~1..HEAD")
    assert shown.stdout.splitlines()[1] == (
        f"{sha[:12]}: not counted — no transcript of session {S1} stands at /gone/early.jsonl: swept by"
        " Claude Code's cleanup, never kept, or moved: the session's next start or turn end in this clone"
        " logs its new place"
    )
    block = report.block_of(report.select(Said(), clone.root, "HEAD~1..HEAD")).splitlines()
    assert block[-2] == (
        f"- {sha[:12]}: not counted — no transcript of its session was found: swept by Claude Code's cleanup,"
        " never kept, or moved"
    )


def turn_end(clone: Clone, event: object, env: Mapping[str, str] | None = None, session: str = S1) -> Result:
    """The `Stop` hook's command as Claude Code runs it: the session in the variable, the event on stdin."""
    stdin = event if isinstance(event, str) else json.dumps(event)
    given = clone.environment({"CLAUDE_CODE_SESSION_ID": session, **(env or {})})
    return H.run_gate(stdin, args=["--session"], env=given, cwd=clone.root)


def stop_event(clone: Clone, transcript: object, session: str = S1) -> dict[str, object]:
    return {
        "session_id": session,
        "transcript_path": transcript,
        "cwd": str(clone.root),
        "hook_event_name": "Stop",
        "stop_hook_active": False,
    }


def one_commit(parent: Path, installed: Path) -> Clone:
    """S1 with a logged start, one commit whose window is complete, and one compaction in that window."""
    clone = Clone.make(parent, installed)
    with clone.transcript(S1).open("a", encoding="utf-8") as handle:
        handle.write(
            line_of({"type": "system", "subtype": "compact_boundary", "timestamp": stamp(8), "sessionId": S1})
        )
        handle.write(user_record(S1, 14))
    clone.start(S1, 0)
    clone.commit("a" * 40, 13, S1)
    return clone


def logged_places(clone: Clone) -> list[tuple[object, object, object]]:
    return [
        (held["session"], held["source"], held["transcript_path"])
        for held in log_lines(clone, "starts.jsonl")
    ]


@item(
    36,
    "a transcript that moved: the turn's end logs its new place once, and the commit gets its whole count; no"
    " line for a known path, an empty one, another session's event or a session with no logged start",
)
def test_moved_transcript(tmp_path: Path, installed: Path) -> None:
    """The transcript and the agents' files under the folder named after the session may move together or
    apart, and an old copy may stay. Each form gives the known 5,737 tokens and one compaction."""

    def moved(clone: Clone, how: str) -> Path:
        old, new = clone.projects, clone.projects.parent / "q"
        new.mkdir()
        if how in ("all moved", "the transcript alone"):
            (old / f"{S1}.jsonl").rename(new / f"{S1}.jsonl")
        else:
            shutil.copyfile(old / f"{S1}.jsonl", new / f"{S1}.jsonl")
        if how in ("all moved", "an old copy left"):
            (old / S1).rename(new / S1)
        if how == "an old copy left":  # it ends before the commit, as a copy that stopped growing
            lines = (old / f"{S1}.jsonl").read_text(encoding="utf-8").splitlines(keepends=True)
            (old / f"{S1}.jsonl").write_text("".join(lines[:2]), encoding="utf-8")
        if how == "two whole copies":
            shutil.copytree(old / S1, new / S1)
        return new / f"{S1}.jsonl"

    got: dict[str, object] = {}
    wanted: dict[str, object] = {}
    for number, how in enumerate(
        ("all moved", "the transcript alone", "an old copy left", "two whole copies")
    ):
        clone = one_commit(tmp_path / f"move{number}", installed)
        first, place = clone.transcript(S1), moved(clone, how)
        before = int(time.time() * 1000)
        done = turn_end(clone, stop_event(clone, str(place)))
        after = int(time.time() * 1000)
        assert done.code == 0, done.stderr
        again = turn_end(clone, stop_event(clone, str(place)))  # the next turn's end adds nothing
        assert again.code == 0, again.stderr
        got[how] = ([(held["total"], held["compactions"]) for held in clone.kept()], logged_places(clone))
        wanted[how] = ([(5737, 1)], [(S1, "startup", str(first)), (S1, "stop", str(place))])
        for line in log_lines(clone, "starts.jsonl")[1:]:
            assert list(line) == ["session", "ms", "source", "transcript_path"]
            assert before <= int(str(line["ms"])) <= after
    assert got == wanted
    # both places logged by a start, as a resume after the move logs the second: still one compaction
    clone = one_commit(tmp_path / "both", installed)
    place = moved(clone, "two whole copies")
    clone.start(S1, 1, "resume", place)
    done = turn_end(clone, stop_event(clone, str(place)))
    assert [(held["total"], held["compactions"]) for held in clone.kept()] == [(5737, 1)], done.stderr
    assert [held[1] for held in logged_places(clone)] == ["startup", "resume"]
    # the clock went back after the start: the added line is never dated before it, or it would be the
    # session's start, and the parent's reply that this fork copied in would be counted as its own
    clone = Clone.make(tmp_path / "clock", installed)
    ahead = time.time() - BASE.timestamp() + 3600  # an hour after now, in the fixture's seconds
    copied = assistant_record(S3, ahead - 1800, "msg_parent", 5000)
    own_work = assistant_record(S3, ahead + 1, "msg_own", 7)
    place = clone.transcript(S3)
    place.write_text(copied + own_work + user_record(S3, ahead + 9), encoding="utf-8")
    clone.start(S3, ahead, "fork", clone.tmp / "gone" / f"{S3}.jsonl")
    clone.commit("a" * 40, ahead + 5, S3)
    done = turn_end(clone, stop_event(clone, str(place), S3), session=S3)
    assert (done.code, totals(clone)) == (0, [7]), done.stderr
    assert [held["ms"] for held in log_lines(clone, "starts.jsonl")] == [at(ahead)] * 2
    # a start log that cannot be written, or a path that cannot be encoded, costs the line and not the count
    clone = one_commit(tmp_path / "unwritable", installed)
    places = logged_places(clone)
    place = moved(clone, "two whole copies")
    (clone.folder / "starts.jsonl").chmod(0o444)
    done = turn_end(clone, stop_event(clone, str(place)))
    assert (done.code, done.stderr, totals(clone)) == (0, "", [5737])
    said = start_hook(clone, payload(S1, clone.root, "resume", str(place)))  # the start hook reports the log
    assert said.code == 1 and "PermissionError" in first_line(said), said.stderr
    assert said.stderr.splitlines()[1] == START_CLOSING
    assert logged_places(clone) == places
    clone = one_commit(tmp_path / "unencoded", installed)
    places = logged_places(clone)
    done = turn_end(clone, stop_event(clone, "/t/\ud800.jsonl"))
    assert (done.code, done.stderr, totals(clone), logged_places(clone)) == (0, "", [5737], places), done
    # a caller that has neither variable: the event names the session and the place
    clone = one_commit(tmp_path / "bare", installed)
    (clone.folder / "plugin-data").write_text(str(clone.data), encoding="utf-8")
    place = moved(clone, "all moved")
    done = turn_end(clone, stop_event(clone, str(place)), {"CLAUDE_PLUGIN_DATA": ""}, session="")
    assert (done.code, totals(clone), len(logged_places(clone))) == (0, [5737], 2), done.stderr
    # events that add no line, and the count goes on
    clone = one_commit(tmp_path / "same", installed)
    places = logged_places(clone)
    other = clone.transcript(S2)
    for label, event in (
        ("a known path", stop_event(clone, str(clone.transcript(S1)))),
        ("an empty path", stop_event(clone, "")),
        ("a path that is no string", stop_event(clone, 7)),
        ("another session's event", stop_event(clone, str(other), S2)),
        ("an event of no session", {"transcript_path": str(other)}),
        ("no JSON", "not json"),
        ("JSON nested too deep to read", "[" * 200_000),
    ):
        done = turn_end(clone, event)
        assert (done.code, logged_places(clone), totals(clone)) == (0, places, [5737]), label + done.stderr
    # another session's event stamps no record of the output log with its transcript
    stamped = (clone.data / "const-change-cost.jsonl").read_text(encoding="utf-8").splitlines()
    assert {(held["session"], held["transcript"]) for held in map(json.loads, stamped)} == {
        (S1, str(clone.transcript(S1))),
        (S1, ""),
    }
    # no start is made up: a session with no logged start gets no line and no count
    clone = Clone.make(tmp_path / "nostart", installed)
    clone.append_record(S1, 14)
    clone.start(S2, 20)
    clone.commit("a" * 40, 13, S1)
    done = turn_end(clone, stop_event(clone, str(clone.transcript(S1))))
    assert (done.code, closing(done)) == (0, counted_line(0, 0, 0, 1)), done.stderr
    assert [held[0] for held in logged_places(clone)] == [S2]
    # the place is logged even by a pass that cannot take the lock, so a later pass finds the transcript
    clone = one_commit(tmp_path / "locked", installed)
    place = moved(clone, "all moved")
    (clone.tmp / "sitecustomize.py").write_text(
        "import time\nreal = time.monotonic\ntime.monotonic = lambda: real() * 1000.0\n", encoding="utf-8"
    )
    descriptor = os.open(clone.folder / "counts.lock", os.O_RDWR | os.O_CREAT)
    fcntl.flock(descriptor, fcntl.LOCK_EX)
    try:
        done = turn_end(clone, stop_event(clone, str(place)), {"PYTHONPATH": str(clone.tmp)})
    finally:
        os.close(descriptor)
    assert (done.code, closing(done)) == (0, counted_line(0, 0, 1, 0)), done.stderr
    assert logged_places(clone)[1:] == [(S1, "stop", str(place))]
    later = clone.count("--all")
    assert (later.code, totals(clone)) == (0, [5737]), later.stderr
    # a run by hand in a session's shell has no data folder: it does not wait for a standard input left open
    by_hand = H.environment(clone.environment({"CLAUDE_CODE_SESSION_ID": S1}))
    del by_hand["CLAUDE_PLUGIN_DATA"]
    with subprocess.Popen(
        [H.sh, str(H.wrapper), "--session"],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=by_hand,
        cwd=clone.root,
    ) as held:
        try:
            assert held.wait(timeout=60) == 0
        finally:
            held.kill()


# The pointer to the module's skill, typed by hand: printed at session start and as the context a
# subagent starts with.
POINTER = (
    "const-change-cost (advisory): before a pull request is opened or merged, or a work branch is merged into"
    " the main branch with git merge, load the skill const-change-cost:share-costs."
)


@item(
    37,
    "the skill pointer: the line as typed, its SubagentStart form, its size stated, its moment the skill's",
)
def test_skill_pointer_printed() -> None:
    """The pointer line: exit 0, the line as typed here and a line break, nothing on stderr; with
    --subagent one JSON object whose hookSpecificOutput is exactly the SubagentStart event name and the
    line. The line's size is the one the module document and the install note state. The skill it names
    is a folder under skills/, and its moment stands word for word in the skill's description."""
    script = str(SCRIPTS / "print-skill-pointer.sh")
    plain = subprocess.run([H.sh, script], capture_output=True, text=True, encoding="utf-8", check=False)
    assert (plain.returncode, plain.stdout, plain.stderr) == (0, POINTER + "\n", "")
    sub = subprocess.run(
        [H.sh, script, "--subagent"], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert (sub.returncode, sub.stderr, sub.stdout.count("\n")) == (0, "", 1)
    expected = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": POINTER}}
    assert json.loads(sub.stdout) == expected
    document = (PLUGIN.parent / "MODULE.md").read_text(encoding="utf-8")
    assert f"The pointer line, {len(POINTER)} characters," in document and f"`{POINTER}`" in document
    assert f"{len(POINTER)} characters each time" in (PLUGIN / "INSTALL.md").read_text(encoding="utf-8")
    named = re.search(r"before (.*), load the skill const-change-cost:([a-z0-9-]+)\.$", POINTER)
    assert named is not None and (PLUGIN / "skills" / named.group(2) / "SKILL.md").is_file()
    description = yaml.safe_load(SKILL_FILE.read_text(encoding="utf-8").split("---\n", 2)[1])["description"]
    assert f"before {named.group(1)}, in a clone" in description


# ------------------------------------------------------------------ T15 to T18: the report and its exports

NOT_COUNTED = {
    "nolog": "no line in the commit log: made before setup-commit-log.sh ran, by a tool that runs no git"
    " hook, or on a forge",
    "nosession": "the commit log names no session: made outside Claude Code",
    "nostart": f"session {S3} has no start in the start log, or the commit was made before the session's"
    " first logged start: it started before the plugin was enabled, or in another folder",
    "notranscript": f"no transcript of session {S4} stands at {{gone}}: swept by Claude Code's cleanup,"
    " never kept, or moved: the session's next start or turn end in this clone logs its new place",
    "waiting": "its window may not be complete, or no pass has counted it yet; run count-costs.sh --all,"
    " which counts it or names what stops it",
}
IN_BLOCK = {  # the block's own words: its reasons name no session and no path
    **NOT_COUNTED,
    "nostart": "its session has no start in the start log, or the commit was made before the session's"
    " first logged start: it started before the plugin was enabled, or in another folder",
    "notranscript": "no transcript of its session was found: swept by Claude Code's cleanup, never kept, or"
    " moved",
}
F1 = (
    "input 1,000, output 200, cache write 300, cache read 4,500, total 6,000 tokens; $0.01 at list price;"
    f" 3 replies; models: {SONNET} 5,000, {OPUS} 1,000; compactions: 0; unpriced: none"
)
F3 = (
    "input 123,456, output 2,000, cache write 0, cache read 0, total 125,456 tokens; at least $0.40 at list"
    " price; 2 replies; models: claude-imaginary-9 125,456; compactions: 1; unpriced: claude-imaginary-9"
)
FT = (
    "input 124,456, output 2,200, cache write 300, cache read 4,500, total 131,456 tokens; at least $0.42 at"
    f" list price; 5 replies; models: claude-imaginary-9 125,456, {SONNET} 5,000, {OPUS} 1,000;"
    " compactions: 1; unpriced: claude-imaginary-9"
)
LIST_PRICE = "tokens counted by ccusage 20.0.48, cost at list price"


def kept_line(sha: str, session: str, figures: Mapping[str, object]) -> dict[str, object]:
    return {"sha": sha, "session": session, **figures, "ccusage": PIN, "counted_ms": at(20)}


COUNTS_OF_ONE: dict[str, object] = {
    "input": 1000,
    "output": 200,
    "cache_write": 300,
    "cache_read": 4500,
    "total": 6000,
    "cost": 0.012213,
    "replies": 3,
    "models": {SONNET: 5000, OPUS: 1000},
    "compactions": 0,
    "unpriced": [],
}
COUNTS_OF_THREE: dict[str, object] = {
    "input": 123456,
    "output": 2000,
    "cache_write": 0,
    "cache_read": 0,
    "total": 125456,
    "cost": 0.404,
    "replies": 2,
    "models": {"claude-imaginary-9": 125456},
    "compactions": 1,
    "unpriced": ["claude-imaginary-9"],
}


def report_rig(parent: Path) -> tuple[Clone, dict[str, str]]:
    """A clone of eight real commits: a base, two counted by hand-written kept lines, and one for each reason
    a commit has none. The report reads the file of counts, so nothing is counted here and no ccusage runs."""
    clone = bare_clone(parent)
    shas: dict[str, str] = {}
    for name in ("base", "counted", "nolog", "unpriced", "nosession", "nostart", "notranscript", "waiting"):
        git_in(clone.root, "commit", "--allow-empty", "-m", name, session=None)
        shas[name] = git_in(clone.root, "rev-parse", "HEAD", session=None)
    git_in(clone.root, "tag", "base", shas["base"], session=None)
    clone.start(S1, 0)
    clone.start(S4, 0, path=clone.projects / "gone.jsonl")
    for name, session in (
        ("counted", S1),
        ("unpriced", S1),
        ("nosession", ""),
        ("nostart", S3),
        ("notranscript", S4),
        ("waiting", S1),
    ):
        clone.commit(shas[name], 13, session)
    clone.append_line("counts.jsonl", kept_line(shas["counted"], S1, COUNTS_OF_ONE))
    clone.append_line("counts.jsonl", kept_line(shas["unpriced"], S1, COUNTS_OF_THREE))
    return clone, shas


def short(shas: Mapping[str, str], name: str) -> str:
    return shas[name][:12]


def reason_lines(clone: Clone, shas: Mapping[str, str], names: Sequence[str]) -> list[str]:
    gone = str(clone.projects / "gone.jsonl")
    return [
        f"{short(shas, name)}: not counted — {NOT_COUNTED[name].replace('{gone}', gone)}" for name in names
    ]


# model names, each with what the trailers, the block and the notes show for it
SHOWN_NAMES = {
    "/home/made-up/client/one.gguf": "one.gguf",
    "/srv/other/one.gguf": "one.gguf",
    "models/client/two.gguf": "two.gguf",
    "~/client/three.gguf": "three.gguf",
    "../client/four.gguf": "four.gguf",
    "file:///home/made-up/five.gguf": "five.gguf",
    "C:\\made-up\\client\\six.gguf": "six.gguf",
    "/srv/client/seven//": "seven",
    "C:\\made-up\\client\\ten\\": "ten",
    "openrouter/made-up/eight": "eight",
    "nine:7b": "nine:7b",
    "/": "/",
}


def named_rig(parent: Path) -> tuple[Clone, str, str, str]:
    """A clone of one counted commit whose models are the names of `SHOWN_NAMES`: its first 12 characters, its
    figures with the whole names, as the plain report shows them, and with the shared ones."""
    clone = bare_clone(parent)
    for name in ("base", "one"):
        git_in(clone.root, "commit", "--allow-empty", "-m", name, session=None)
    sha = git_in(clone.root, "rev-parse", "HEAD", session=None)
    names = list(SHOWN_NAMES)
    counts = {**COUNTS_OF_ONE, "models": dict.fromkeys(names, 100), "unpriced": names}
    clone.append_line("counts.jsonl", kept_line(sha, S1, counts))

    def figures(shown: Sequence[str]) -> str:
        return (
            "input 1,000, output 200, cache write 300, cache read 4,500, total 6,000 tokens; at least $0.01"
            f" at list price; 3 replies; models: {', '.join(f'{name} 100' for name in shown)}; compactions:"
            f" 0; unpriced: {', '.join(shown)}"
        )

    whole = [name.replace("\\", "\\\\") for name in names]
    return clone, sha[:12], figures(whole), figures(list(SHOWN_NAMES.values()))


UNCOUNTED = ("nolog", "nosession", "nostart", "notranscript", "waiting")


def run_report(
    clone: Clone, *args: str, path: Path | None = None, env: Mapping[str, str] | None = None
) -> Result:
    extra = {"PATH": str(path)} if path is not None else {}
    return clone.count(*args, harness=HR, env={**extra, **(env or {})})


@item(15, "the report with no range and with one: J9, J10 and J12, the list price named")
def test_report(tmp_path: Path) -> None:
    clone, shas = report_rig(tmp_path)
    one, three = short(shas, "counted"), short(shas, "unpriced")
    everything = run_report(clone)
    assert everything.code == 0 and everything.stderr == "", everything.stderr
    assert everything.stdout.splitlines() == [
        f"CHANGE-COST: 2 commit(s) counted in this clone — {LIST_PRICE}",
        f"{one}: {F1}",
        f"{three}: {F3}",
    ]
    ranged = run_report(clone, "base..HEAD")
    assert ranged.code == 0 and ranged.stderr == "", ranged.stderr
    assert ranged.stdout.splitlines() == [
        f"CHANGE-COST: 7 commit(s) of base..HEAD, 2 counted, 5 not counted — {LIST_PRICE}",
        f"{one}: {F1}",
        *reason_lines(clone, shas, ["nolog"]),
        f"{three}: {F3}",
        *reason_lines(clone, shas, UNCOUNTED[1:]),
        f"total, 2 counted commit(s): {FT}",
    ]
    only = run_report(clone, f"{shas['base']}..{shas['counted']}")
    assert only.stdout.splitlines() == [
        f"CHANGE-COST: 1 commit(s) of {shas['base']}..{shas['counted']}, 1 counted, 0 not counted —"
        f" {LIST_PRICE}",
        f"{one}: {F1}",
        f"total, 1 counted commit(s): "
        "input 1,000, output 200, cache write 300, cache read 4,500, total 6,000 tokens; $0.01 at list price;"
        f" 3 replies; models: {SONNET} 5,000, {OPUS} 1,000; compactions: 0; unpriced: none",
    ]
    nothing = run_report(clone, f"{shas['counted']}..{shas['counted']}")
    assert nothing.stdout.splitlines() == [
        f"CHANGE-COST: 0 commit(s) of {shas['counted']}..{shas['counted']}, 0 counted, 0 not counted —"
        f" {LIST_PRICE}",
        "total, 0 counted commit(s): input 0, output 0, cache write 0, cache read 0, total 0 tokens; $0.00 at"
        " list price; 0 replies; models: none; compactions: 0; unpriced: none",
    ]
    mixed_report(tmp_path / "mixed-rig")
    named, sha, whole, _ = named_rig(tmp_path / "named")
    assert run_report(named).stdout.splitlines()[1:] == [f"{sha}: {whole}"]
    with (clone.folder / "counts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("{\n")
    unreadable = run_report(clone)
    assert unreadable.code == 0 and unreadable.stdout == everything.stdout
    assert unreadable.stderr.splitlines() == [
        f"note: a log line cannot be read and is left out: {clone.folder}/counts.jsonl line 3: it is not JSON"
    ]
    # with a range, the notes of all three logs come out on stderr, the counts first
    for name in ("commits.jsonl", "starts.jsonl"):
        with (clone.folder / name).open("a", encoding="utf-8") as handle:
            handle.write("this is not JSON\n")
    noted = run_report(clone, "base..HEAD")
    assert noted.code == 0
    shown = f"note: a log line cannot be read and is left out: {clone.folder}"
    assert noted.stderr.splitlines() == [
        f"{shown}/counts.jsonl line 3: it is not JSON",
        f"{shown}/commits.jsonl line 7: it is not JSON",
        f"{shown}/starts.jsonl line 3: it is not JSON",
    ]


def mixed_report(tmp_path: Path) -> None:
    """Counts made by two ccusage versions, models that spent the same, two unpriced models and a model
    name with a bar: the head line, the order of the names, the list of unpriced names and the table row."""
    clone = bare_clone(tmp_path / "mixed")
    shas = []
    git_in(clone.root, "commit", "--allow-empty", "-m", "base", session=None)
    git_in(clone.root, "tag", "base", session=None)
    for name in ("one", "two"):
        git_in(clone.root, "commit", "--allow-empty", "-m", name, session=None)
        shas.append(git_in(clone.root, "rev-parse", "HEAD", session=None))
    tied: dict[str, object] = {
        **COUNTS_OF_ONE,
        "input": 150,
        "output": 50,
        "cache_write": 0,
        "cache_read": 0,
        "total": 200,
        "replies": 2,
        "models": {"zeta": 100, "alpha|x": 100},
        "unpriced": ["zeta", "alpha|x"],
    }
    clone.append_line("counts.jsonl", {**kept_line(shas[0], S1, tied), "ccusage": "20.0.48"})
    clone.append_line("counts.jsonl", {**kept_line(shas[1], S1, tied), "ccusage": "20.0.47"})
    each = (
        "input 150, output 50, cache write 0, cache read 0, total 200 tokens; at least $0.01 at list price;"
        " 2 replies; models: zeta 100, alpha|x 100; compactions: 0; unpriced: zeta, alpha|x"
    )
    plain = run_report(clone)
    assert plain.stdout.splitlines() == [
        "CHANGE-COST: 2 commit(s) counted in this clone — tokens counted by ccusage 20.0.47, 20.0.48, cost at"
        " list price",
        f"{shas[0][:12]}: {each}",
        f"{shas[1][:12]}: {each}",
    ], plain.stderr
    piped = run_report(clone, "--pr", "base..HEAD", path=tool_folder(tmp_path / "mixed-tools"))
    assert piped.stdout.splitlines() == [
        "<!-- const-change-cost -->",
        "**Change cost** — tokens counted by ccusage 20.0.47, 20.0.48, cost at list price",
        "",
        "| commit | input | output | cache write | cache read | total | cost | replies | models |"
        " compactions | unpriced |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        f"| `{shas[0][:12]}` | 150 | 50 | 0 | 0 | 200 | at least $0.01 | 2 | zeta 100, alpha\\|x 100 | 0 |"
        " zeta, alpha\\|x |",
        f"| `{shas[1][:12]}` | 150 | 50 | 0 | 0 | 200 | at least $0.01 | 2 | zeta 100, alpha\\|x 100 | 0 |"
        " zeta, alpha\\|x |",
        "| total, 2 of 2 | 300 | 100 | 0 | 0 | 400 | at least $0.02 | 4 | alpha\\|x 200, zeta 200 | 0 |"
        " alpha\\|x, zeta |",
        "<!-- /const-change-cost -->",
    ], piped.stderr
    assert piped.stderr.splitlines() == [
        "note: gh is not on PATH — the block above is printed for a person to paste"
    ]


def trailer_lines(shas: Mapping[str, str]) -> list[str]:
    return [
        f"Change-Cost-Commit: {short(shas, 'counted')} {F1}",
        f"Change-Cost-Commit: {short(shas, 'unpriced')} {F3}",
        f"Change-Cost: 2 of 7 commit(s) counted; {FT}",
    ]


@item(16, "--trailer: J13 in the range's order with the total; git interpret-trailers reads every line")
def test_trailer(tmp_path: Path) -> None:
    clone, shas = report_rig(tmp_path)
    done = run_report(clone, "--trailer", "base..HEAD")
    assert done.code == 0 and done.stderr == "", done.stderr
    assert done.stdout.splitlines() == trailer_lines(shas)
    parsed = subprocess.run(
        ["git", "interpret-trailers", "--parse"],
        input=f"Merge branch 'work'\n\n{done.stdout}",
        cwd=clone.root,
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, **GIT_ENV},
    )
    assert parsed.stdout.splitlines() == trailer_lines(shas)
    half = run_report(clone, "--trailer", f"{shas['base']}..{shas['nolog']}")
    assert half.stdout.splitlines() == [
        f"Change-Cost-Commit: {short(shas, 'counted')} {F1}",
        "Change-Cost: 1 of 2 commit(s) counted; "
        "input 1,000, output 200, cache write 300, cache read 4,500, total 6,000 tokens; $0.01 at list price;"
        f" 3 replies; models: {SONNET} 5,000, {OPUS} 1,000; compactions: 0; unpriced: none",
    ]
    named, sha, _, cut = named_rig(tmp_path / "named")
    trailers = run_report(named, "--trailer", "HEAD~1..HEAD").stdout.splitlines()
    assert trailers[0] == f"Change-Cost-Commit: {sha} {cut}"
    total = trailers[1].partition("; models: ")[2]  # the total sorts by the whole name
    assert sorted(re.findall(r"(\S+) 100", total)) == sorted(SHOWN_NAMES.values())
    assert sorted(total.partition("unpriced: ")[2].split(", ")) == sorted(SHOWN_NAMES.values())


def merge_form(command: str = "git merge ") -> str:
    """The command of the one fenced block of the skill that holds `command`, as the skill writes it."""
    text = SKILL_FILE.read_text(encoding="utf-8")
    blocks: list[str] = re.findall(r"^ *```bash\n(.*?)^ *```$", text, re.S | re.M)
    forms = [block.strip() for block in blocks if command in block]
    assert len(forms) == 1, f"one fenced block of the skill holds `{command.strip()}`"
    return forms[0]


@item(
    35,
    "the skill's merge form, run as written with two other trailers, one with an apostrophe, under merge.log:"
    " git reads every trailer, the cost lines too",
)
def test_merge_form(tmp_path: Path) -> None:
    clone, shas = report_rig(tmp_path)
    branch = git_in(clone.root, "branch", "--show-current", session=None)
    git_in(clone.root, "switch", "-q", "-c", "target", "base", session=None)
    git_in(clone.root, "config", "merge.log", "true", session=None)  # git then adds a list of commits
    others = [
        "Reviewed-by: Pat O'Brien <pat@example.invalid>",
        "Co-Authored-By: A Model <noreply@example.invalid>",
    ]
    message = tmp_path / "message"
    message.write_text("Work: x\n\n" + "\n".join(others) + "\n", encoding="utf-8")
    form = merge_form()
    for name, value in (
        ("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)),
        ("<base>..<branch>", f"base..{branch}"),
        ("<branch>", branch),
        ("<file>", str(message)),
    ):
        form = form.replace(name, value)
    env = HR.environment({**GIT_ENV, **AUTHOR, **clone.environment()})  # the tree's shared code on PYTHONPATH
    done = subprocess.run(
        ["sh", "-c", form], cwd=clone.root, env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    read = git_in(clone.root, "log", "-1", "--format=%(trailers:only)", session=None)
    assert read.splitlines() == [*others, *trailer_lines(shas)]


@item(
    38,
    "the skill's form for gh pr merge, run as written with a fake gh: the strategy, the subject and the"
    " message file as flags, and git reads every trailer of the subject, an empty line and the file",
)
def test_gh_merge_form(tmp_path: Path) -> None:
    """The one fenced block of the skill that holds `gh pr merge`, filled in and run with a fake `gh` that
    logs its arguments and keeps the body file it is given. The arguments are the number, `--merge`, the
    subject and the message file, nothing else. The message `gh` makes is the subject, an empty line and
    that file: git reads from it the one other trailer and every cost line."""
    clone, shas = report_rig(tmp_path / "rig")
    branch = git_in(clone.root, "branch", "--show-current", session=None)
    other = "Reviewed-by: Pat O'Brien <pat@example.invalid>"
    message = tmp_path / "message"
    message.write_text(other + "\n", encoding="utf-8")
    log, body = tmp_path / "gh-arguments", tmp_path / "gh-body"
    fake = (
        'printf \'%s\\n\' "$@" > "$GH_LOG"\n'
        "while [ $# -gt 0 ]; do\n"
        '  case $1 in --body-file) /bin/cat "$2" > "$GH_BODY"; shift ;; esac\n'
        "  shift\n"
        "done\n"
    )
    tools = tool_folder(tmp_path / "tools", fake)
    form = merge_form("gh pr merge ")
    for name, value in (
        ("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)),
        ("<base>..<branch>", f"base..{branch}"),
        ("<number>", "7"),
        ("<subject>", "Work: x"),
        ("<file>", str(message)),
    ):
        form = form.replace(name, value)
    fakes = {"PATH": str(tools), "GH_LOG": str(log), "GH_BODY": str(body)}
    env = HR.environment({**GIT_ENV, **AUTHOR, **clone.environment(), **fakes})
    done = subprocess.run(
        [str(tools / "sh"), "-c", form], cwd=clone.root, env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert log.read_text(encoding="utf-8").splitlines() == [
        "pr",
        "merge",
        "7",
        "--merge",
        "--subject",
        "Work: x",
        "--body-file",
        str(message),
    ]
    sent = "Work: x\n\n" + body.read_text(encoding="utf-8")
    parsed = subprocess.run(
        ["git", "interpret-trailers", "--parse"],
        input=sent,
        env=HR.environment(GIT_ENV),
        capture_output=True,
        text=True,
        check=True,
    )
    assert parsed.stdout.splitlines() == [other, *trailer_lines(shas)]


FAKE_GH = (
    'echo "$*" >> "$GH_LOG"\n'
    'case "$1 $2" in\n'
    '  "pr view")\n'
    '    if [ -n "$GH_VIEW_FAIL" ]; then echo "$GH_VIEW_FAIL" >&2; exit 1; fi\n'
    '    if [ -n "$GH_NO_PR" ]; then echo "no pull requests found for branch" >&2; exit 1; fi\n'
    '    /bin/cat "$GH_VIEW" ;;\n'
    '  "pr edit")\n'
    '    /bin/cat > "$GH_BODY"\n'
    '    if [ -n "$GH_FAIL" ]; then echo "$GH_FAIL" >&2; exit 1; fi ;;\n'
    "esac\n"
)


def tool_folder(parent: Path, gh: str | None = None) -> Path:
    """A PATH of `sh`, `dirname`, `git` and `python3`, and a fake `gh` when the test gives one."""
    folder = parent / "bin"
    folder.mkdir(parents=True)
    for tool in ("sh", "dirname", "git"):
        found = shutil.which(tool)
        assert found, tool
        os.symlink(found, folder / tool)
    os.symlink(os.path.realpath(sys.executable), folder / "python3")
    if gh is not None:
        fake_program(folder / "gh", gh)
    return folder


def block_of_the_rig(shas: Mapping[str, str], upto: str | None = None) -> list[str]:
    one, three = short(shas, "counted"), short(shas, "unpriced")
    if upto == "nolog":
        return [
            "<!-- const-change-cost -->",
            f"**Change cost** — {LIST_PRICE}",
            "",
            "| commit | input | output | cache write | cache read | total | cost | replies | models |"
            " compactions | unpriced |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
            f"| `{one}` | 1,000 | 200 | 300 | 4,500 | 6,000 | $0.01 | 3 | {SONNET} 5,000, {OPUS} 1,000 | 0 |"
            " none |",
            f"| total, 1 of 2 | 1,000 | 200 | 300 | 4,500 | 6,000 | $0.01 | 3 | {SONNET} 5,000, {OPUS}"
            " 1,000 | 0 | none |",
            "",
            f"- {short(shas, 'nolog')}: not counted — {IN_BLOCK['nolog']}",
            "<!-- /const-change-cost -->",
        ]
    return [
        "<!-- const-change-cost -->",
        f"**Change cost** — {LIST_PRICE}",
        "",
        "| commit | input | output | cache write | cache read | total | cost | replies | models |"
        " compactions | unpriced |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        f"| `{one}` | 1,000 | 200 | 300 | 4,500 | 6,000 | $0.01 | 3 | {SONNET} 5,000, {OPUS} 1,000 | 0 |"
        " none |",
        f"| `{three}` | 123,456 | 2,000 | 0 | 0 | 125,456 | at least $0.40 | 2 | claude-imaginary-9"
        " 125,456 | 1 | claude-imaginary-9 |",
        f"| total, 2 of 7 | 124,456 | 2,200 | 300 | 4,500 | 131,456 | at least $0.42 | 5 | claude-imaginary-9"
        f" 125,456, {SONNET} 5,000, {OPUS} 1,000 | 1 | claude-imaginary-9 |",
        "",
        *(f"- {short(shas, name)}: not counted — {IN_BLOCK[name]}" for name in UNCOUNTED),
        "<!-- /const-change-cost -->",
    ]


@item(
    17,
    "--pr: no gh prints the block and J15.2; a fake gh gets it between its markers, J15.1, a rerun replaces"
    " it; a gh answer with no number is J15.3; a failing gh is J6.13; no block names a session or a path",
)
def test_pr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`--pr`: with no `gh`, the block J14 alone on standard output and J15.2 on standard error, as
    J15.3 and J15.4 are. For each reason, with a logged path and with none, the block holds it and no
    part of a session id or a path. With a fake `gh`, the block written between its markers and J15.1,
    a second run replacing it and keeping the rest. The pull request is that of the range's head,
    whether or not that branch is checked out. A `gh` that finds none is J15.4, and one that fails is
    J15.3 with its first line. One that answers JSON with no number is J15.3 with the detail `its
    answer is no pull request with a number`. A failing edit is J6.13. No answer in time is J15.3 for
    the view and J6.13 for the edit. Both have `no answer in 30 s` typed by hand. A model whose name is a
    path stands in the block by the last part of it."""
    clone, shas = report_rig(tmp_path / "rig")
    block = block_of_the_rig(shas)
    head = git_in(
        clone.root, "rev-parse", "--abbrev-ref", "HEAD", session=None
    )  # the branch `base..HEAD` ends at
    j15_2 = "note: gh is not on PATH — the block above is printed for a person to paste"
    j15_4 = f"note: gh found no pull request of {head} — the block above is printed for a person to paste"
    # no gh on PATH: the block is printed, nothing is changed
    without = run_report(clone, "--pr", "base..HEAD", path=tool_folder(tmp_path / "none"))
    assert without.code == 0 and without.stdout.splitlines() == block, without.stderr
    assert without.stderr.splitlines() == [j15_2]  # a file made of the standard output holds no note
    # a gh that finds no pull request: asked once, nothing written
    log, body, view = tmp_path / "gh.log", tmp_path / "body.txt", tmp_path / "view.json"
    env = {"GH_LOG": str(log), "GH_BODY": str(body), "GH_VIEW": str(view)}
    view.write_text(json.dumps({"number": 7, "body": "Description.\n"}), encoding="utf-8")
    tools = tool_folder(tmp_path / "fake", FAKE_GH)
    absent = run_report(clone, "--pr", "base..HEAD", path=tools, env={**env, "GH_NO_PR": "1"})
    assert absent.code == 0 and absent.stdout.splitlines() == block, absent.stderr
    assert absent.stderr.splitlines() == [j15_4]
    assert log.read_text(encoding="utf-8").splitlines() == [f"pr view {head} --json number,body"]
    assert not body.exists()
    # a gh that fails for another cause is told from one that finds no pull request, with its first line
    log.unlink()
    broken = run_report(clone, "--pr", "base..HEAD", path=tools, env={**env, "GH_VIEW_FAIL": "HTTP 401: Bad"})
    assert broken.code == 0 and broken.stdout.splitlines() == block, broken.stderr
    assert broken.stderr.splitlines() == [
        f"note: gh failed when asked for the pull request of {head}: HTTP 401: Bad — the block above is"
        " printed for a person to paste",
    ]
    assert not body.exists()
    # a gh that answers JSON with no number: J15.3 with the detail of that answer, nothing written
    log.unlink()
    view.write_text(json.dumps({"body": "Description.\n"}), encoding="utf-8")
    numberless = run_report(clone, "--pr", "base..HEAD", path=tools, env=env)
    assert numberless.code == 0 and numberless.stdout.splitlines() == block, numberless.stderr
    assert numberless.stderr.splitlines() == [
        f"note: gh failed when asked for the pull request of {head}: its answer is no pull request with a"
        " number — the block above is printed for a person to paste",
    ]
    assert not body.exists()
    view.write_text(json.dumps({"number": 7, "body": "Description.\n"}), encoding="utf-8")
    # the pull request is that of the range's head, not of the branch checked out
    log.unlink()
    git_in(clone.root, "branch", "elsewhere", shas["nolog"], session=None)
    other = run_report(clone, "--pr", "base..elsewhere", path=tools, env=env)
    assert other.code == 0, other.stderr
    assert log.read_text(encoding="utf-8").splitlines() == [
        "pr view elsewhere --json number,body",
        "pr edit 7 --body-file -",
    ]
    # a gh that finds the pull request: the block is added after the description
    log.unlink()
    written = run_report(clone, "--pr", "base..HEAD", path=tools, env=env)
    assert written.code == 0 and written.stderr == "", written.stderr
    assert written.stdout.splitlines() == [
        "PR: the block was written into the description of pull request #7 through gh"
    ]
    assert log.read_text(encoding="utf-8").splitlines() == [
        f"pr view {head} --json number,body",
        "pr edit 7 --body-file -",
    ]
    first = "Description.\n\n" + "\n".join(block) + "\n"
    assert body.read_text(encoding="utf-8") == first
    # a rerun replaces the block between its markers and keeps the rest of the description
    view.write_text(json.dumps({"number": 7, "body": first + "\nFooter.\n"}), encoding="utf-8")
    again = run_report(clone, "--pr", f"{shas['base']}..{shas['nolog']}", path=tools, env=env)
    assert again.code == 0, again.stderr
    assert body.read_text(encoding="utf-8") == (
        "Description.\n\n" + "\n".join(block_of_the_rig(shas, "nolog")) + "\n\nFooter.\n"
    )
    assert body.read_text(encoding="utf-8").count("<!-- const-change-cost -->") == 1
    # a gh that fails to write: the block is printed above J6.13, and exit 1
    failed = run_report(
        clone, "--pr", "base..HEAD", path=tools, env={**env, "GH_FAIL": "HTTP 401: Bad credentials"}
    )
    assert failed.code == 1 and failed.stdout.splitlines() == block
    assert failed.stderr.splitlines() == [
        "BROKEN: gh could not write the description of pull request #7: HTTP 401: Bad credentials — fix:"
        " repair what gh names, such as its login, or paste the block printed above into the description",
        REPORT_CLOSING,
    ]
    # the description as it stands: its last letters are kept, an empty or null one gets the block alone,
    # and of two blocks only the first is replaced
    joined = "\n".join(block)
    for text, wanted in (
        ("Description X", f"Description X\n\n{joined}\n"),
        ("", f"{joined}\n"),
        (None, f"{joined}\n"),
    ):
        view.write_text(json.dumps({"number": 7, "body": text}), encoding="utf-8")
        assert run_report(clone, "--pr", "base..HEAD", path=tools, env=env).code == 0
        assert body.read_text(encoding="utf-8") == wanted, text
    earlier = "\n".join(block_of_the_rig(shas, "nolog"))
    view.write_text(
        json.dumps({"number": 7, "body": f"A\n\n{earlier}\n\nB\n\n{earlier}\n"}), encoding="utf-8"
    )
    assert run_report(clone, "--pr", "base..HEAD", path=tools, env=env).code == 0
    assert body.read_text(encoding="utf-8") == f"A\n\n{joined}\n\nB\n\n{earlier}\n"
    view.write_text(json.dumps({"number": 7, "body": "Description.\n"}), encoding="utf-8")
    # the branch asked of gh: a range with three dots or an empty end names its head, a single revision is
    # taken as it is, and a detached HEAD is "HEAD" while a head spelled "@" stays as it is spelled
    for range_text in ("base...HEAD", "base..", "HEAD"):
        log.unlink()
        assert run_report(clone, "--pr", range_text, path=tools, env=env).code == 0, range_text
        assert log.read_text(encoding="utf-8").splitlines()[0] == f"pr view {head} --json number,body", (
            range_text
        )
    git_in(clone.root, "checkout", "-q", "--detach", session=None)
    for range_text, named in (("base..HEAD", "HEAD"), ("base..@", "@")):
        log.unlink()
        assert run_report(clone, "--pr", range_text, path=tools, env=env).code == 0, range_text
        assert log.read_text(encoding="utf-8").splitlines()[0] == f"pr view {named} --json number,body", (
            range_text
        )
    git_in(clone.root, "checkout", "-q", head, session=None)
    # a gh that cannot be started, one that fails with nothing to say, and one that cannot write
    garbage = tool_folder(tmp_path / "garbage")
    (garbage / "gh").write_bytes(b"\x00\x01 not a program\n")
    (garbage / "gh").chmod(0o755)
    unstartable = run_report(clone, "--pr", "base..HEAD", path=garbage, env=env)
    assert unstartable.code == 0 and unstartable.stdout.splitlines() == block, unstartable.stderr
    assert unstartable.stderr.splitlines() == [
        f"note: gh failed when asked for the pull request of {head}: [Errno 8] Exec format error: 'gh' — the"
        " block above is printed for a person to paste",
    ]
    silent_view = tool_folder(tmp_path / "silent-view", 'echo "$*" >> "$GH_LOG"\nexit 1\n')
    quiet = run_report(clone, "--pr", "base..HEAD", path=silent_view, env=env)
    assert quiet.code == 0 and quiet.stdout.splitlines() == block, quiet.stderr
    assert quiet.stderr.splitlines() == [
        f"note: gh failed when asked for the pull request of {head}: no message — the block above is printed"
        " for a person to paste",
    ]
    silent_edit = tool_folder(
        tmp_path / "silent-edit",
        'case "$1 $2" in\n  "pr view") /bin/cat "$GH_VIEW" ;;\n'
        '  "pr edit") /bin/cat > /dev/null; exit 1 ;;\nesac\n',
    )
    mute = run_report(clone, "--pr", "base..HEAD", path=silent_edit, env=env)
    assert mute.code == 1 and mute.stdout.splitlines() == block
    assert mute.stderr.splitlines() == [
        "BROKEN: gh could not write the description of pull request #7: no message — fix: repair what gh"
        " names, such as its login, or paste the block printed above into the description",
        REPORT_CLOSING,
    ]
    gh_silent(clone, tmp_path, monkeypatch)
    no_leak()
    paths, sha, _, cut = named_rig(tmp_path / "named")
    printed = run_report(paths, "--pr", "HEAD~1..HEAD", path=tool_folder(tmp_path / "named-tools"))
    rows = [line.split(" | ") for line in printed.stdout.splitlines() if line.startswith("| ")][1:]
    models, unpriced = re.findall(r"models: (.*); compactions: 0; unpriced: (.*)", cut)[0]
    assert rows[0][0] == f"| `{sha}`" and rows[0][8] == models and rows[0][10] == f"{unpriced} |"
    assert "client" not in printed.stdout and "made-up" not in printed.stdout, printed.stdout


def no_leak() -> None:
    """The block of a commit not counted, for each reason, with a logged path and with none: it holds the
    reason, typed by hand, and no part of the session's id or of the path. The fields are listed, so that a
    new one is looked at here for what the block would make public."""
    assert [field.name for field in fields(NotCounted)] == ["sha", "reason", "session", "path"]
    session = "5e55a001-5e55-4b02-8c03-5e55a0000004"
    path = f"/made-up-person/projects/-work-made-up-client/{session}.jsonl"
    words = {
        Reason.NO_LOG: IN_BLOCK["nolog"],
        Reason.NO_SESSION: IN_BLOCK["nosession"],
        Reason.NO_START: IN_BLOCK["nostart"],
        Reason.WAITING: IN_BLOCK["waiting"],
        Reason.NO_TRANSCRIPT: IN_BLOCK["notranscript"],
    }
    pathless = {
        **words,
        Reason.NO_TRANSCRIPT: "no transcript of its session was found: the session's first logged start"
        " carried no transcript path",
    }
    for reason in Reason:
        for logged, wanted in ((path, words[reason]), ("", pathless[reason])):
            held = NotCounted("f" * 40, reason, session, logged)
            block = report.block_of(report.Selection("base..HEAD", [held]))
            assert f"- ffffffffffff: not counted — {wanted}" in block.splitlines(), reason
            for part in (*session.split("-"), *Path(path).parts[1:], ".jsonl"):
                assert part not in block, (reason, part)


class Said(Output):
    """An output that keeps what is printed, for a call made in this process."""

    def __init__(self) -> None:
        super().__init__(Mode.ACT)
        self.lines: list[tuple[str, str]] = []

    def out(self, text: str) -> None:
        self.lines.append(("out", text))

    def err(self, text: str) -> None:
        self.lines.append(("err", text))


def gh_silent(clone: Clone, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A gh that gives no answer in time, for the view and for the edit: cut after 0.3 s here, and the lines
    name the 30 s that the module allows, as hand-typed texts."""
    monkeypatch.setattr(report, "GH_SECONDS", 0.3)
    head = git_in(clone.root, "rev-parse", "--abbrev-ref", "HEAD", session=None)
    slow = tool_folder(tmp_path / "slow-view", "exec /bin/sleep 5\n")
    monkeypatch.setenv("PATH", str(slow))
    said = Said()
    assert report.run_pr(said, clone.root, "base..HEAD") == 0
    assert [stream for stream, _ in said.lines] == ["out", "err"]
    assert said.lines[-1] == (
        "err",
        f"note: gh failed when asked for the pull request of {head}: no answer in 30 s — the block above is"
        " printed for a person to paste",
    )
    edit = (  # answers the view at once and sleeps on the edit
        'case "$1 $2" in\n'
        '  "pr view") echo \'{"number": 7, "body": ""}\' ;;\n'
        "  *) exec /bin/sleep 5 ;;\n"
        "esac\n"
    )
    monkeypatch.setenv("PATH", str(tool_folder(tmp_path / "slow-edit", edit)))
    said = Said()
    with identity.declared(start.REPORT, Mode.ACT), pytest.raises(ConfigurationFailure) as caught:
        report.run_pr(said, clone.root, "base..HEAD")
    assert caught.value.broken.render() == (
        "BROKEN: gh could not write the description of pull request #7: no answer in 30 s — fix: repair what"
        " gh names, such as its login, or paste the block printed above into the description"
    )
    assert said.lines[0][0] == "out" and said.lines[0][1].startswith("<!-- const-change-cost -->")


@item(18, "--notes: one note per counted commit under refs/notes/change-cost, the same figures, J16, no push")
def test_notes(tmp_path: Path) -> None:
    clone, shas = report_rig(tmp_path / "rig")
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env={**os.environ, **GIT_ENV})
    git_in(clone.root, "remote", "add", "origin", str(bare), session=None)
    git_in(clone.root, "config", "push.default", "matching", session=None)
    done = run_report(clone, "--notes", "base..HEAD", env=AUTHOR)
    assert done.code == 0 and done.stderr == "", done.stderr
    assert done.stdout.splitlines() == [
        "NOTES: 2 note(s) written under refs/notes/change-cost — nothing is pushed; push them with git push"
        " <remote> refs/notes/change-cost"
    ]
    ref = "refs/notes/change-cost"
    noted = git_in(clone.root, "notes", "--ref", ref, "list", session=None).splitlines()
    assert sorted(line.split()[1] for line in noted) == sorted([shas["counted"], shas["unpriced"]])
    assert git_in(clone.root, "notes", "--ref", ref, "show", shas["counted"], session=None) == (
        f"{short(shas, 'counted')}: {F1}"
    )
    assert git_in(clone.root, "notes", "--ref", ref, "show", shas["unpriced"], session=None) == (
        f"{short(shas, 'unpriced')}: {F3}"
    )
    # run again: the notes are replaced, not doubled
    again = run_report(clone, "--notes", "base..HEAD", env=AUTHOR)
    assert again.code == 0 and again.stdout == done.stdout
    assert len(git_in(clone.root, "notes", "--ref", ref, "list", session=None).splitlines()) == 2
    # nothing reached the bare remote, whose refs stay empty
    assert git_in(clone.root, "ls-remote", "origin", session=None) == ""
    refs = subprocess.run(
        ["git", "--git-dir", str(bare), "for-each-ref"], capture_output=True, text=True, check=True
    )
    assert refs.stdout == ""
    named, sha, _, cut = named_rig(tmp_path / "named")
    assert run_report(named, "--notes", "HEAD~1..HEAD", env=AUTHOR).code == 0
    assert git_in(named.root, "notes", "--ref", ref, "show", "HEAD", session=None) == f"{sha}: {cut}"


# ------------------------------------------------------------------ T19, T23: failures typed by hand


def no_data_folder() -> str:
    """J6.3 where the run has no data folder to install into: the variable unset, and no recorded folder
    stands. It is the only form of J6.3, and its fix names no npm call in the plugin root."""
    return broken_line(
        "const-change-cost needs ccusage 20.0.48, which its package-lock.json pins and the count installs"
        " into the plugin's data folder; it found no data folder, since CLAUDE_PLUGIN_DATA is not set here"
        " and the clone records none that stands",
        "start a Claude Code session in this project and run count-costs.sh --all again, which then finds"
        " the folder the session records",
    )


def ccusage_silent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """J6.6 where ccusage gives no answer in time: the run is cut after 0.3 s here, and the line names the
    60 s that the module allows, as a hand-typed text."""
    monkeypatch.setattr(counters, "CCUSAGE_SECONDS", 0.3)
    root = tmp_path / "slow"
    install_script(root, PIN, "exec /bin/sleep 5\n")
    window = tmp_path / "window"
    window.mkdir()
    launcher = counters.launcher_of(root)
    with pytest.raises(ConfigurationFailure) as caught:
        counters.count(counters.Ccusage(launcher, PIN, PLUGIN), window, S1)
    assert caught.value.broken.render() == broken_line(
        f"ccusage gave no count for session {S1}: no answer in 60 s",
        "this is a defect of the count or of the installed ccusage, not of the repository; run"
        f" {launcher} --version and report both to whoever maintains the plugin",
    )


HOLDER = (
    "import fcntl, os, shutil, sys, time\n"
    "fd = os.open(sys.argv[1] + '/install.lock', os.O_RDWR | os.O_CREAT, 0o644)\n"
    "fcntl.flock(fd, fcntl.LOCK_EX)\n"
    "print('held', flush=True)\n"
    "if sys.argv[3] == 'wait':\n"
    "    sys.stdin.readline()\n"
    "else:\n"
    "    time.sleep(float(sys.argv[3]))\n"
    "    shutil.copytree(sys.argv[2], sys.argv[1], dirs_exist_ok=True, symlinks=True)\n"
)


def hold_install_lock(data: Path, stocked: Path, how: str) -> subprocess.Popen[str]:
    """A second PROCESS that holds the install lock of `data`: until its stdin closes (`wait`), or for `how`
    seconds, after which it installs what is in `stocked` into `data` and lets go."""
    data.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(data), str(stocked), how],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert holder.stdout is not None and holder.stdout.readline().strip() == "held"
    return holder


def let_go(holder: subprocess.Popen[str]) -> None:
    """Ends the holder process and closes its pipes, so that the run leaves no open file behind."""
    for pipe in (holder.stdin, holder.stdout):
        if pipe is not None:
            pipe.close()
    holder.wait(timeout=20)


def pass_in_process(rig: Rig, monkeypatch: pytest.MonkeyPatch, fake: Path) -> Said:
    """One count pass in this process, over the rig's clone, with the rig's fake node and npm on PATH."""
    for name, value in (
        ("PATH", str(rig.bin)),
        ("NPM_LOG", str(rig.npm_log)),
        ("FAKE_CCUSAGE", str(fake)),
        ("CLAUDE_PLUGIN_DATA", str(rig.clone.data)),
        ("TMPDIR", str(rig.clone.tmp)),
    ):
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(rig.clone.root)
    said = Said()
    with identity.declared(start.COUNT, Mode.ACT):
        assert counting.run(said, counting.Scope(None), rig.clone.root) == 0
    return said


def install_busy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Path) -> None:
    """The data folder is shared by every project, so a pass holds the install lock of the folder from its
    first window to count to its last ccusage run, under the lock of the file of counts. While a second
    process holds it, the pass waits (0.3 s here, 240 s in the module) and then counts nothing: J5.4, exit 0,
    the windows waiting for a later pass, no npm call. A lock that the other process lets go after it
    installed the pinned version leads to no npm call, since the pass asks again under the lock."""
    monkeypatch.setattr(counters, "INSTALL_LOCK_SECONDS", 0.3)
    stocked = tmp_path / "stocked"
    stock(stocked, PIN, FAKE_REPORT)
    rig = Rig.make(tmp_path / "busy", npm=FAKE_NPM)
    holder = hold_install_lock(rig.clone.data, stocked, "wait")
    try:
        said = pass_in_process(rig, monkeypatch, fake)
    finally:
        let_go(holder)
    assert [text for _, text in said.lines] == [
        f"note: another pass kept the lock on the folder {rig.clone.data} for 240 s while it installed or ran"
        " ccusage — this pass counts nothing, and the next pass counts what is left",
        counted_line(0, 0, 1, 0),
    ]
    assert not rig.npm_log.exists() and not (rig.clone.data / "node_modules").exists()
    assert rig.clone.kept() == []
    # the lock covers the runs, not the install alone: a data folder that is already stocked with the pinned
    # version gives J5.4 and no kept line while a second process holds the lock
    stocked_rig = Rig.make(tmp_path / "stocked-busy", npm=FAKE_NPM)
    stock(stocked_rig.clone.data, PIN, FAKE_REPORT)
    holder = hold_install_lock(stocked_rig.clone.data, stocked, "wait")
    try:
        quiet = pass_in_process(stocked_rig, monkeypatch, fake)
    finally:
        let_go(holder)
    assert [text for _, text in quiet.lines] == [
        f"note: another pass kept the lock on the folder {stocked_rig.clone.data} for 240 s while it"
        " installed or ran ccusage — this pass counts nothing, and the next pass counts what is left",
        counted_line(0, 0, 1, 0),
    ]
    assert stocked_rig.clone.kept() == [] and not stocked_rig.npm_log.exists()
    monkeypatch.setattr(counters, "INSTALL_LOCK_SECONDS", 30.0)
    other = Rig.make(tmp_path / "released", npm=FAKE_NPM)
    holder = hold_install_lock(other.clone.data, stocked, "0.6")
    try:
        counted = pass_in_process(other, monkeypatch, fake)
    finally:
        let_go(holder)
    assert [text for _, text in counted.lines] == [counted_line(1, 0, 0, 0)]
    assert not other.npm_log.exists(), "the pass asks again under the lock and finds the pinned version"
    assert totals(other.clone) == [10]


def lock_held_while_ccusage_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Path) -> None:
    """A fake ccusage that tries to take the install lock of the data folder and fails loudly if it gets
    it: the pass holds the lock while ccusage runs, not only while npm does."""
    rig = Rig.make(tmp_path / "held-while-running", npm=FAKE_NPM)
    check = (
        'python3 -c "import fcntl, os, sys\n'
        "fd = os.open(sys.argv[1], os.O_RDWR)\n"
        "try:\n"
        "    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
        "except BlockingIOError:\n"
        "    sys.exit(0)\n"
        "sys.stderr.write('the install lock was free while ccusage ran')\n"
        f'sys.exit(9)" "{rig.clone.data}/install.lock" || exit 9\n'
    )
    stock(rig.clone.data, PIN, check + FAKE_REPORT)
    said = pass_in_process(rig, monkeypatch, fake)
    assert [text for _, text in said.lines] == [counted_line(1, 0, 0, 0)]
    assert totals(rig.clone) == [10]


def lock_not_made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A data folder that holds a good install but whose lock file cannot be opened is J6.16, with what
    failed and the fix, never an unexpected failure. A folder stands where the lock file should, which no
    user can open as a file, a superuser included, so the case is made on every machine; the fake `node`
    of its own folder stands first on PATH, so the case needs no real one."""
    data = tmp_path / "data"
    stock(data, PIN, FAKE_REPORT)
    (data / "install.lock").mkdir()
    (tmp_path / "bin").mkdir()
    fake_program(tmp_path / "bin" / "node", "exit 0\n")
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    with identity.declared(start.COUNT, Mode.ACT), pytest.raises(ConfigurationFailure) as caught:
        counters.locate(PLUGIN, data, Said(), ExitStack())
    assert caught.value.broken.render() == broken_line(
        f"const-change-cost could not take the lock of the folder {data}, which every ccusage run of the"
        " count holds: Is a directory",
        "make that folder and its install.lock writable by this user, or delete the folder so that a session"
        " makes it again",
    )


def by_hand(tmp_path: Path, fake: Path) -> list[str]:
    """D3: a run by hand has no CLAUDE_PLUGIN_DATA. The folder a hook recorded stands in for it, so the
    ccusage that the hook's pass installed is found; and a lockfile copy that matches with its node_modules
    gone is installed again."""
    failures: list[str] = []
    rig = Rig.make(tmp_path, npm=FAKE_NPM)
    env = {"FAKE_CCUSAGE": str(fake)}
    hooked = rig.run(env=env)  # in a hook: the variable names the folder, ccusage is installed there
    if hooked.code != 0 or rig.clone.folder.joinpath("plugin-data").read_text("utf-8") != str(rig.clone.data):
        failures.append(f"the hook's pass did not record the data folder: {hooked.stderr.strip()[:300]}")
    rig.clone.commit("b" * 40, 14.5, S1)
    rig.clone.append_record(S1, 16)
    by_shell = rig.run(env=env, by_hand=True)
    if (by_shell.code, by_shell.stdout.splitlines()) != (0, [counted_line(1, 1, 0, 0)]):
        failures.append(f"a run by hand: exit {by_shell.code}: {by_shell.stderr.strip()[:300]}")
    if len(rig.npm_log.read_text(encoding="utf-8").splitlines()) != 1:
        failures.append("a run by hand installed again though the data folder held ccusage")
    # the lockfile copy matches, its node_modules is gone: npm ci runs again
    shutil.rmtree(rig.clone.data / "node_modules")
    rig.clone.commit("c" * 40, 16.5, S1)
    rig.clone.append_record(S1, 18)
    again = rig.run(env=env, by_hand=True)
    note = f"note: the pinned ccusage {PIN} was installed into {rig.clone.data}"
    if again.code != 0 or again.stdout.splitlines() != [note, counted_line(1, 2, 0, 0)]:
        failures.append(f"node_modules gone: exit {again.code}: {again.stderr.strip()[:300]}")
    if len(rig.npm_log.read_text(encoding="utf-8").splitlines()) != 2:
        failures.append("node_modules gone: npm ci did not run again")
    # the recorded folder is gone too, and no variable names one: J6.3 says so and gives a fix for a shell
    shutil.rmtree(rig.clone.data)
    rig.clone.commit("d" * 40, 18.5, S1)
    rig.clone.append_record(S1, 20)
    lost = rig.run(env=env, by_hand=True)
    if lost.code != 1 or lost.stderr.splitlines() != [no_data_folder(), CLOSING]:
        failures.append(f"no data folder: exit {lost.code}: {lost.stderr.strip()[:500]}")
    return failures


def npm_edges(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An npm that does not answer in time and one that cannot be started: J6.5, the manifest copied in and no
    lockfile copy left, so that the install is tried again."""
    original_path, original_seconds = os.environ["PATH"], gate_model.NPM_SECONDS
    monkeypatch.setattr(counters, "NPM_SECONDS", 0.5)
    for name, body, detail in (
        ("slow", "exec /bin/sleep 30\n", "no answer in 120 s"),
        ("unstartable", None, "[Errno 8] Exec format error: 'npm'"),
    ):
        tools = tmp_path / name / "bin"
        tools.mkdir(parents=True)
        data = tmp_path / name / "data"
        if body is not None:
            fake_program(tools / "npm", body)
        else:
            (tools / "npm").write_bytes(b"\x00\x01 not a program\n")
            (tools / "npm").chmod(0o755)
        # no other npm stands on this PATH: a file that cannot run would be skipped for the next one found
        monkeypatch.setenv("PATH", str(tools))
        with identity.declared(start.COUNT, Mode.ACT), pytest.raises(ConfigurationFailure) as caught:
            counters.install(PLUGIN, data)
        assert caught.value.broken.render() == (
            f"BROKEN: npm could not install the pinned ccusage into {data}: {detail} — fix: repair what npm"
            " names — the network, the registry, the folder's rights — then start a session again — until"
            f" then no commit is counted"
        ), name
        assert not (data / "package-lock.json").exists()
        assert (data / "package.json").read_bytes() == (PINNED / "package.json").read_bytes()
    monkeypatch.setenv("PATH", original_path)
    monkeypatch.setattr(counters, "NPM_SECONDS", original_seconds)


def ccusage_answers(tmp_path: Path) -> list[str]:
    """What the module makes of ccusage's answers, each detail typed by hand, and how it asks."""
    failures: list[str] = []

    def detail(call: Callable[[], object]) -> str:
        with pytest.raises(counters.NotAReport) as caught:
            call()
        return caught.value.detail

    whole = '"inputTokens":1,"outputTokens":2,"cacheCreationTokens":3,"cacheReadTokens":4'
    totals_of = '"totalTokens":10,"totalCost":0.5'
    for text, said in (
        ("not json", "it is not JSON"),
        ("[]", "it is no object"),
        ('{"entries":1}', "it has no entries list"),
        ('{"entries":[],"totalCost":0.5}', "it has no totalTokens"),
        ('{"entries":[],"totalTokens":"10","totalCost":0.5}', "it has no totalTokens"),
        ('{"entries":[],"totalTokens":true,"totalCost":0.5}', "it has no totalTokens"),
        ('{"entries":[],"totalTokens":10}', "it has no totalCost"),
        ('{"entries":[],"totalTokens":10,"totalCost":"0.5"}', "it has no totalCost"),
        ('{"entries":[],"totalTokens":10,"totalCost":true}', "it has no totalCost"),
        (f'{{"entries":[7],{totals_of}}}', "an entry is no object"),
        (f'{{"entries":[{{{whole}}}],{totals_of}}}', "an entry lacks its model"),
        (
            f'{{"entries":[{{"model":"m","inputTokens":"1","outputTokens":2,"cacheCreationTokens":3,'
            f'"cacheReadTokens":4}}],{totals_of}}}',
            "an entry lacks the whole number inputTokens",
        ),
        (
            f'{{"entries":[{{"model":"m","inputTokens":1,"outputTokens":2.5,"cacheCreationTokens":3,'
            f'"cacheReadTokens":4}}],{totals_of}}}',
            "an entry lacks the whole number outputTokens",
        ),
        (
            f'{{"entries":[{{"model":"m","inputTokens":1,"outputTokens":2,"cacheCreationTokens":3,'
            f'"cacheReadTokens":null}}],{totals_of}}}',
            "an entry lacks the whole number cacheReadTokens",
        ),
    ):
        got = detail(partial(counters.parse_report, text))
        if got != said:
            failures.append(f"{text}: {got}")
    if counters.parse_report("null") != Report((), 0, 0.0):
        failures.append("a null report is not an empty one")
    for text, said in (("not json", "it is not JSON"), ('{"a":1}', "it has no sessions list")):
        got = detail(partial(counters.parse_unpriced, text))
        if got != said:
            failures.append(f"unpriced {text}: {got}")
    if counters.parse_unpriced("null") != ():
        failures.append("a null answer names no unpriced model")
    # bytes that are no UTF-8 are read with replacements; the run is asked with the plugin's own config
    log = tmp_path / "args.log"
    tmp_path.mkdir(parents=True)
    fake = tmp_path / "ccusage"
    fake_program(fake, f'echo "$@" >> {log}\nprintf \'{{"x":"\\377"}}\'\n')
    counter = counters.Ccusage(fake, PIN, PLUGIN)
    with identity.declared(start.COUNT, Mode.ACT):
        said_text = counters._run(counter, tmp_path, ["--id", S1], S1)
    if said_text != '{"x":"\ufffd"}':
        failures.append(f"output with a byte that is no UTF-8: {said_text!r}")
    if log.read_text(encoding="utf-8").splitlines() != [
        f"claude session --id {S1} --json --offline --config {PLUGIN}/ccusage.json"
    ]:
        failures.append(f"the arguments of the run: {log.read_text(encoding='utf-8')!r}")
    return failures


def ccusage_failures(tmp_path: Path) -> list[str]:
    """J6.1 to J6.6 of the count, each typed by hand: the failures of finding, installing and running"
    " ccusage."""
    failures: list[str] = []

    def check(label: str, result: Result, first: str) -> None:
        if result.code != 1 or result.stderr.splitlines() != [first, CLOSING] or result.stdout != "":
            failures.append(f"{label}: exit {result.code}: {result.stderr.strip()[:500]} {result.stdout!r}")

    rig = Rig.make(tmp_path / "no-node", node=False, npm=FAKE_NPM)
    check(
        "J6.1",
        rig.run(),
        broken_line(
            "const-change-cost needs node on PATH, which runs ccusage",
            "install Node.js (https://nodejs.org/en/download)",
        ),
    )
    rig = Rig.make(tmp_path / "no-npm")
    data = rig.clone.data
    check(
        "J6.2",
        rig.run(),
        broken_line(
            f"const-change-cost needs npm on PATH to install the pinned ccusage into {data}",
            "install Node.js, which brings npm (https://nodejs.org/en/download), then start a session again",
        ),
    )
    rig = Rig.make(tmp_path / "none")
    check("J6.3", rig.run(data=False), no_data_folder())
    rig = Rig.make(tmp_path / "none-known", npm="exit 0\n")  # an npm that succeeds and installs nothing
    check(
        "npm left no ccusage",
        rig.run(),
        broken_line(
            f"npm could not install the pinned ccusage into {rig.clone.data}: it finished and left no"
            " ccusage 20.0.48 in the folder",
            "the plugin's ccusage/package-lock.json is broken; reinstall the plugin",
        ),
    )
    other = tmp_path / "other-ccusage"
    other.parent.mkdir(parents=True, exist_ok=True)
    fake_program(other, FAKE_REPORT)
    rig = Rig.make(tmp_path / "other", npm=fake_npm_of("20.0.47"))  # an install that still leaves another one
    stock(rig.clone.data, "20.0.47", FAKE_REPORT)
    check(
        "J6.4",
        rig.run(env={"FAKE_CCUSAGE": str(other)}),
        broken_line(
            f"const-change-cost needs ccusage 20.0.48 and found 20.0.47 under {rig.clone.data}, after"
            " installing from the plugin's ccusage/package-lock.json",
            "that lockfile is broken; reinstall the plugin",
        ),
    )
    assert len(rig.npm_log.read_text(encoding="utf-8").splitlines()) == 1, "J6.4 follows one install"
    rig = Rig.make(tmp_path / "npm-fails", npm='echo "npm error network down" >&2\nexit 1\n')
    check(
        "J6.5",
        rig.run(),
        broken_line(
            f"npm could not install the pinned ccusage into {rig.clone.data}: npm error network down",
            "repair what npm names — the network, the registry, the folder's rights — then start a session"
            " again",
        ),
    )
    assert not (rig.clone.data / "package-lock.json").exists(), "a failed install keeps no lockfile copy"
    where = "this is a defect of the count or of the installed ccusage, not of the repository; run"
    for label, body, what in (
        ("J6.6 exit", 'echo "boom" >&2\nexit 3\n', "exit 3: boom"),
        ("J6.6 output", "echo 'not json'\n", "output that is no session report: it is not JSON"),
        (
            "J6.6 shape",
            "echo '{\"entries\": 1}'\n",
            "output that is no session report: it has no entries list",
        ),
    ):
        rig = Rig.make(tmp_path / label.replace(" ", "-"))
        stock(rig.clone.data, PIN, body)
        launcher = rig.clone.data / "node_modules" / ".bin" / "ccusage"
        check(
            label,
            rig.run(),
            broken_line(
                f"ccusage gave no count for session {S1}: {what}",
                f"{where} {launcher} --version and report both to whoever maintains the plugin",
            ),
        )
    assert messages.j6_5_npm_failed("/d", messages.detail_npm_silent()).render() == (
        "BROKEN: npm could not install the pinned ccusage into /d: no answer in 120 s — fix: repair what"
        " npm names"
        f" — the network, the registry, the folder's rights — then start a session again — {CLAUSE}"
    )
    assert messages.detail_ccusage_silent() == "no answer in 60 s"
    failures += ccusage_answers(tmp_path / "answers")
    assert CommitLine("a", 1, "s", "commit") == logs.parse_commit(
        {"sha": "a", "ms": 1, "session": "s", "event": "commit"}
    )
    assert StartLine("s", 1, "startup", "/t") == logs.parse_start(
        {"session": "s", "ms": 1, "source": "startup", "transcript_path": "/t"}
    )
    return failures


# ------------------------------------------------------------------ git's answers that are odd


def git_saying(parent: Path, body: str) -> Path:
    """A folder with a `git` that runs `body` first; what `body` leaves undecided is the real git's."""
    real = shutil.which("git")
    assert real
    parent.mkdir(parents=True)
    fake_program(parent / "git", f'{body}\nexec {real} "$@"\n')
    return parent


def git_edges(tmp_path: Path, clone: Clone, monkeypatch: pytest.MonkeyPatch) -> None:
    """The module's git calls against a git that answers oddly: bytes that are no UTF-8, no message on
    stderr, a version that is no version. The lines are typed by hand."""
    root = clone.root
    git_in(root, "commit", "--allow-empty", "-q", "-m", "a")
    config = root / ".git" / "config"
    original = os.environ["PATH"]
    count = 0

    def with_git(body: str) -> None:
        nonlocal count
        count += 1
        fake = git_saying(tmp_path / "git-edges" / str(count), body)
        monkeypatch.setenv("PATH", f"{fake}{os.pathsep}{original}")

    def broken(action: Callable[[], object]) -> str:
        with identity.declared(start.COUNT, Mode.ACT), pytest.raises(ConfigurationFailure) as caught:
            action()
        return caught.value.broken.render()

    def answer(action: Callable[[], object]) -> object:
        with identity.declared(start.COUNT, Mode.ACT):
            return action()

    until = " — until then no commit is counted"
    where = "BROKEN: git could not answer where the repository is: "
    where_fix = " — fix: repair the git setup named in the message (configuration, ownership, installation)"
    with_git('[ "$1" = rev-parse ] && { printf "fatal: caf\\377\\n" >&2; exit 128; }')
    assert broken(lambda: gitpart.common_or_none(root)) == where + "fatal: caf\ufffd" + where_fix
    with_git('[ "$1" = rev-parse ] && exit 128')
    assert broken(lambda: gitpart.common_or_none(root)) == where + "no message" + where_fix
    with_git('[ "$1" = rev-parse ] && { printf "caf\\377\\n"; exit 0; }')
    assert answer(lambda: gitpart.common_or_none(root)) == Path(os.path.realpath(root / "caf\ufffd"))
    bad_range = f"BROKEN: git cannot read the range a..b in {root}: "
    range_fix = (
        " — fix: name commits this clone has, such as main..HEAD; a shallow clone may need git fetch"
        " --unshallow"
    )
    with_git('[ "$1" = rev-list ] && { printf "caf\\377\\n" >&2; exit 128; }')
    assert (
        broken(lambda: gitpart.range_commits(root, root, "a..b"))
        == bad_range + "caf\ufffd" + range_fix + until
    )
    with_git('[ "$1" = rev-list ] && exit 128')
    assert (
        broken(lambda: gitpart.range_commits(root, root, "a..b"))
        == bad_range + "no message" + range_fix + until
    )
    cannot = f"BROKEN: git could not write %s into {config}: %s"
    write_fix = (
        " — fix: repair what git names, such as the file's rights, then run setup-commit-log.sh --check"
    )
    with_git('[ "$1" = config ] && exit 1')
    assert broken(lambda: gitpart.set_config(root, root / ".git", "k.x", ["v"])) == (
        cannot % ("k.x", "no message") + write_fix + until
    )
    assert broken(lambda: gitpart.remove_section(root, root / ".git", "k")) == (
        cannot % ("k", "no message") + write_fix + until
    )
    with_git('[ "$1" = config ] && { printf "caf\\377\\n" >&2; exit 1; }')
    assert broken(lambda: gitpart.remove_section(root, root / ".git", "k")) == (
        cannot % ("k", "caf\ufffd") + write_fix + until
    )
    assert broken(lambda: gitpart.set_config(root, root / ".git", "k.x", ["v"])) == (
        cannot % ("k.x", "caf\ufffd") + write_fix + until
    )
    # a git that names itself in no usual way is named by its own answer, or by "no answer"; 2.54.0 is the
    # first
    # that serves hooks set in the configuration
    for body, text, old in (
        ('[ "$1" = --version ] && { echo hello; exit 0; }', "hello", True),
        ('[ "$1" = --version ] && exit 0', "no answer", True),
        ('[ "$1" = --version ] && { echo "git version 2.53.9"; exit 0; }', "2.53.9", True),
        ('[ "$1" = --version ] && { echo "git version 2.54.0"; exit 0; }', "2.54.0", False),
    ):
        with_git(body)
        assert answer(lambda: gitpart.version_text(root)) == text
        assert answer(lambda: gitpart.is_old(root)) is old, text
    # the name of a branch is read with replacements; a head that is not a branch is its own name
    with_git('[ "$1" = rev-parse ] && [ "$2" = --abbrev-ref ] && { printf "caf\\377\\n"; exit 0; }')
    assert answer(lambda: gitpart.branch_of(root, "HEAD")) == "caf\ufffd"
    monkeypatch.setenv("PATH", original)
    git_in(root, "checkout", "-q", "-b", "topic", session=None)
    assert answer(lambda: gitpart.branch_of(root, "HEAD")) == "topic"
    git_in(root, "checkout", "-q", "--detach", session=None)
    assert answer(lambda: gitpart.branch_of(root, "@")) == "@"
    assert answer(lambda: gitpart.branch_of(root, "HEAD")) == "HEAD"
    git_in(root, "checkout", "-q", "-", session=None)


# ------------------------------------------------------------------ T27 to T30: the effect report
# The rules W1 to W4 of the module's section 13, each run through `effect-report.sh` over transcripts made by
# hand and, for W3, over a git history made in a scratch clone. The lines are typed by hand.

SHARE = "const-change-cost:share-costs"
OTHER_SKILL = "const-task-close:close-task"


def tr_call(session: str, cwd: Path, seconds: float | str, call_id: str, name: str, **given: object) -> str:
    """A tool call at `seconds` after the fixture's day start, or at the time text given whole."""
    block = {"type": "tool_use", "id": call_id, "name": name, "input": given}
    when = seconds if isinstance(seconds, str) else stamp(seconds)
    return tr_line("assistant", session, cwd, when, message={"role": "assistant", "content": [block]})


def tr_failed(session: str, cwd: Path, seconds: float, call_id: str) -> str:
    """The tool result of a call that failed, as Claude Code records an error."""
    block = {"type": "tool_result", "tool_use_id": call_id, "is_error": True, "content": "exit 1"}
    return tr_line("user", session, cwd, stamp(seconds), message={"role": "user", "content": [block]})


def effect_run(
    clone: Clone,
    sessions: Mapping[str, Sequence[str]] | None = None,
    claude: str = "echo '[]'\n",
    args: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
) -> Result:
    """The effect report over the sessions, one transcript each; a fake `claude` lists the plugins."""
    folder = clone.tmp / "sessions"
    folder.mkdir(exist_ok=True)
    for name, lines in (sessions or {}).items():
        (folder / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fake = fake_claude(HE.scratch_dir(), claude)
    return clone.count("--transcripts", str(folder), *args, harness=HE, env={**fake, **(env or {})})


def effect_lines(
    clone: Clone, sessions: Mapping[str, Sequence[str]] | None = None, claude: str = "echo '[]'\n"
) -> list[str]:
    result = effect_run(clone, sessions, claude)
    assert result.code == 0, result.stdout + result.stderr
    return result.stdout.splitlines()


def rule_line(key: str, applied: int, bypassed: int, missed: int, by: str = "") -> str:
    total = applied + bypassed + missed
    tail = f" — {by}" if by else ""
    return (
        f"  {key} (pattern): {total} moment(s): {applied} applied, {bypassed} bypassed, {missed} missed{tail}"
    )


@item(27, "W1: a git commit with a commit-log line of its session is applied, one with none missed by B6")
def test_effect_commit_logged(tmp_path: Path) -> None:
    """Each call of the session is a shell call that commits. Applied: a commit with a line of its session
    in the commit log from its time on. Missed: a commit with no line, a commit whose line is another
    session's or has no session, and the first of two commits that share one line, since a line belongs to
    the last call at or before it. No moment: a call that failed, `--dry-run`, `git status`, a quoted
    phrase and a commit of another session's transcript outside the project. Lines are typed by hand."""
    clone = bare_clone(tmp_path)
    root = clone.root
    s1, s2 = S1, S2
    clone.commit("a" * 40, 11, s1)  # the line of the first call
    clone.commit("b" * 40, 41, S3)  # another session's line, at the time of the call of s2
    clone.commit("c" * 40, 61, s1)  # one line for the two calls at 50 and 60
    clone.commit("d" * 40, 81, "")  # a commit made outside Claude Code
    sessions = {
        "one": [
            tr_call(s1, root, 10, "a", "Bash", command="git add -A && git commit -qm a"),
            tr_call(s1, root, 20, "b", "Bash", command="git -C . commit -qam b"),
            tr_call(s1, root, 30, "c", "Bash", command="git commit -m failed"),
            tr_failed(s1, root, 31, "c"),
            tr_call(s1, root, 32, "d", "Bash", command="git commit --dry-run"),
            tr_call(s1, root, 33, "e", "Bash", command="git status --short"),
            tr_call(s1, root, 34, "f", "Bash", command='echo "git commit"'),
            tr_call(s1, root, 50, "g", "Bash", command="git commit -qm first"),
            tr_call(s1, root, 60, "h", "Bash", command="git commit -qm second"),
            tr_call(s1, root, 80, "i", "Bash", command="git commit -qm unlogged-session"),
        ],
        "two": [tr_call(s2, root, 40, "a", "Bash", command="git commit -qm other")],
        "three": [
            tr_call("55555555-5555-4555-8555-555555555555", tmp_path, 12, "a", "Bash", command="git commit")
        ],
        # every call here has a line of its session half a second after it, so each commit is applied; a
        # call that is no commit makes no moment, and neither makes a tool that is not the shell
        "four": [
            tr_call(S4, root, 100, "a", "Bash", command="git -c user.name=x commit -qm a"),
            tr_call(S4, root, 101, "b", "Bash", command="git --git-dir .git commit -qm b"),
            tr_call(S4, root, 102, "c", "Bash", command="git --work-tree . commit -qm c"),
            tr_call(S4, root, 103, "d", "Bash", command="git --namespace n commit -qm d"),
            tr_call(S4, root, 104, "e", "Bash", command="git --no-pager commit -qm e"),
            tr_call(S4, root, 105, "f", "Bash", command="pwd"),
            tr_call(S4, root, 106, "g", "Bash", command="FOO=1 git commit -qm g"),
            tr_call(S4, root, 107, "h", "Bash", command="GIT_EDITOR=true git commit -qm h"),
            tr_call(S4, root, 108, "i", "Read", file_path="git commit"),
            # 12:01:50 at +02:00 is 10:01:50 UTC, 110 s after the day start
            tr_call(S4, root, "2026-11-01T12:01:50.000+02:00", "j", "Bash", command="git commit -qm j"),
        ],
    }
    for seconds in (100, 101, 102, 103, 104, 106, 107, 110):
        clone.commit(f"{seconds:040d}", seconds + 0.5, S4)
    found = effect_lines(clone, sessions)
    assert rule_line("W1", 10, 0, 4, "B6 4") in found, found
    with (clone.folder / "commits.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("this is not JSON\n")
    noted = effect_lines(clone, sessions)
    shown = f"note: a log line cannot be read and is left out: {clone.folder}"
    unreadable = f"{shown}/commits.jsonl line 13: it is not JSON"
    assert unreadable in noted, noted


@item(
    28,
    "W2: gh pr create, gh pr merge or git merge after a load of share-costs is applied, else missed by B5",
)
def test_effect_share_costs(tmp_path: Path) -> None:
    """The moment is a shell command that opens or merges: `gh pr create`, `gh pr merge` or `git merge`,
    behind `cd`, with options of git before the subcommand. A load of the skill earlier in the session, in
    full or bare, makes it applied; none, or a load of another module's skill, makes it missed.
    `git merge --abort`, `git merge-base`, a log of merges, `gh pr view` and a quoted phrase are no
    moment."""
    clone = bare_clone(tmp_path)
    root = clone.root
    s = "s28"
    sessions = {
        "a": [
            tr_call(s, root, 1, "k", "Skill", skill=SHARE),
            tr_call(s, root, 2, "m", "Bash", command="cd . && gh pr create --fill"),
            tr_call(s, root, 3, "n", "Bash", command="gh pr merge 5 --merge --subject 'Work: x'"),
        ],
        "b": [tr_call(s, root, 1, "m", "Bash", command="git merge work/x")],
        "c": [
            tr_call(s, root, 1, "k", "Skill", skill=OTHER_SKILL),
            tr_call(s, root, 2, "m", "Bash", command="gh pr create"),
        ],
        "d": [
            tr_call(s, root, 1, "1", "Bash", command="git merge --abort"),
            tr_call(s, root, 2, "2", "Bash", command="git merge-base main work/x"),
            tr_call(s, root, 3, "3", "Bash", command="git log --merges"),
            tr_call(s, root, 4, "4", "Bash", command='echo "gh pr merge 7"'),
            tr_call(s, root, 5, "5", "Bash", command="gh pr view 7"),
            tr_call(s, root, 6, "6", "Bash", command="git merge --continue"),
            tr_call(s, root, 7, "7", "Bash", command="git merge --quit"),
        ],
        "e": [
            tr_call(s, root, 1, "k", "Skill", skill="share-costs"),
            tr_call(s, root, 2, "m", "Bash", command="git -C /elsewhere merge --no-ff work/y"),
        ],
    }
    found = effect_lines(clone, sessions)
    assert rule_line("W2", 3, 0, 2, "B5 2") in found, found


def land(clone: Clone, name: str, message: str, counted: bool, onto: str = "main", date: str = "") -> str:
    """A branch of one commit merged into `onto` without a fast-forward, the merge committed at `date` when
    one is given; the kept line of the commit when `counted`. Returns the merge commit's SHA."""
    root = clone.root
    git_in(root, "checkout", "-q", "-b", name, onto, session=None)
    git_in(root, "commit", "--allow-empty", "-q", "-m", name, session=None)
    sha = git_in(root, "rev-parse", "HEAD", session=None)
    if counted:
        clone.append_line("counts.jsonl", kept_line(sha, S1, COUNTS_OF_ONE))
    git_in(root, "checkout", "-q", onto, session=None)
    dated = {"GIT_COMMITTER_DATE": date} if date else None
    git_in(root, "merge", "--no-ff", "-q", "-m", message, name, session=None, extra=dated)
    return git_in(root, "rev-parse", "HEAD", session=None)


@item(29, "W3: a merge of main that lands a counted commit is applied if git reads Change-Cost, else missed")
def test_effect_trailer_on_merge(tmp_path: Path) -> None:
    """Seven merges on main, each of one branch with one commit. Applied: a counted commit and the trailer
    `Change-Cost:` in the last paragraph. Missed: a counted commit and no trailer; one with only
    `Change-Cost-Commit:` trailers; two with the trailer in the first paragraph and a last paragraph
    without, which a test of the first paragraph in the place of the last would count applied. No moment:
    a merge that lands no counted commit, with or without the trailer. A counted commit committed on main
    itself is no merge. `--since` keeps the merges at or after its day. Four more merges, each in a clone
    of its own: the trailer with a `# Conflicts:` paragraph after it is applied; one beside a line of
    prose, one right under the subject, and a signed merge with none under `log.showSignature` are
    missed, as git reads them."""
    clone = bare_clone(tmp_path)
    root = clone.root
    git_in(root, "checkout", "-q", "-b", "main", session=None)
    git_in(root, "commit", "--allow-empty", "-q", "-m", "base", session=None)
    trailer = "Change-Cost: 1 of 1 commit(s) counted; 6,000 tokens"
    land(
        clone, "uncounted", "Work: uncounted", False
    )  # the oldest: the scan goes on past a merge with no count
    land(clone, "applied", f"Work: applied\n\nAccepted: x\n{trailer}", True)
    land(clone, "bare", "Work: bare", True)
    land(clone, "commit-only", "Work: commit-only\n\nChange-Cost-Commit: aaaaaaaaaaaa 6,000 tokens", True)
    land(clone, "first-paragraph", f"Work: first\n{trailer}\n\nA closing paragraph.", True)
    land(clone, "first-paragraph-too", f"Work: again\n{trailer}\n\nAnother closing paragraph.", True)
    land(clone, "uncounted-trailer", f"Work: uncounted\n\n{trailer}", False)
    git_in(root, "commit", "--allow-empty", "-q", "-m", "direct", session=None)
    clone.append_line(
        "counts.jsonl", kept_line(git_in(root, "rev-parse", "HEAD", session=None), S1, COUNTS_OF_ONE)
    )
    found = effect_lines(clone)
    assert rule_line("W3", 1, 0, 4, "B6 4") in found, found
    future = effect_run(clone, args=["--since", "2999-01-01"])
    assert future.code == 0 and rule_line("W3", 0, 0, 0) in future.stdout.splitlines(), future.stdout
    past = effect_run(clone, args=["--since", "2000-01-01"])
    assert rule_line("W3", 1, 0, 4, "B6 4") in past.stdout.splitlines(), past.stdout
    # a line of the file of counts that cannot be read is noted; a merge message that is not UTF-8 is read
    merged = land(clone, "latin", "Work: latin", True)
    raw = subprocess.run(
        ["git", "cat-file", "commit", merged], cwd=root, capture_output=True, check=True, env=os.environ
    ).stdout
    crafted = (
        raw.partition(b"\n\n")[0]
        + b"\n\nWork: caf\xe9\n\nChange-Cost: 1 of 1 commit(s) counted; 6,000 tokens\n"
    )
    made = subprocess.run(
        ["git", "hash-object", "-t", "commit", "-w", "--literally", "--stdin"],
        cwd=root,
        input=crafted,
        capture_output=True,
        check=True,
        env=os.environ,
    ).stdout.decode()
    git_in(root, "update-ref", "refs/heads/main", made.strip(), session=None)
    with (clone.folder / "counts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("this is not JSON\n")
    latin = effect_lines(clone)
    assert rule_line("W3", 2, 0, 4, "B6 4") in latin, latin
    unreadable = (
        f"note: a log line cannot be read and is left out: {clone.folder}/counts.jsonl line 8: it is not JSON"
    )
    assert unreadable in latin, latin
    # the main branch is the first of origin/HEAD, main and master that this clone has
    for index, (branch, via_origin) in enumerate((("trunk", True), ("master", False))):
        other = bare_clone(tmp_path / f"other-{index}")
        git_in(other.root, "checkout", "-q", "-b", branch, session=None)
        git_in(other.root, "commit", "--allow-empty", "-q", "-m", "base", session=None)
        if via_origin:
            git_in(
                other.root, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/heads/{branch}", session=None
            )
        land(other, "w", "Work: w", True, onto=branch, date="2020-01-01T12:00:00+00:00")
        got = effect_lines(other)
        assert rule_line("W3", 0, 0, 1, "B6 1") in got, (branch, got)
    # --since keeps a merge by the instant of its date: this one falls on the day before, under UTC
    edge = bare_clone(tmp_path / "edge")
    git_in(edge.root, "checkout", "-q", "-b", "main", session=None)
    git_in(edge.root, "commit", "--allow-empty", "-q", "-m", "base", session=None)
    land(edge, "w", "Work: w", True, date="2026-03-10T01:00:00+05:00")
    early = effect_run(edge, args=["--since", "2026-03-10"], env={"TZ": "UTC"})
    assert rule_line("W3", 0, 0, 0) in early.stdout.splitlines(), early.stdout
    # the trailer is the one git reads: each message has a clone of its own, since the cases cancel out
    shapes = (
        ("conflicts", f"Work: c\n\n{trailer}\n\n# Conflicts:\n#\tf", False, True),  # git skips `#` lines
        ("prose", f"Work: p\n\nA closing line.\n{trailer}", False, False),  # a line of prose: git reads none
        ("subject", f"Work: s\n{trailer}", False, False),  # right under the subject: git reads none
        ("signed", "Work: g", True, False),  # git prints the check of a signature before the formatted line
    )
    for name, message, signed, read in shapes:
        alone = bare_clone(tmp_path / f"alone-{name}")
        git_in(alone.root, "checkout", "-q", "-b", "main", session=None)
        git_in(alone.root, "commit", "--allow-empty", "-q", "-m", "base", session=None)
        if signed:
            (tmp_path / "signer").mkdir()
            fake_signer(tmp_path / "signer", alone.root)
        land(alone, "w", message, True)
        if signed:  # the case cannot pass for want of a check
            assert SIGNER in git_in(alone.root, "log", "-1", "--format=%h", session=None), name
        form = "--format=%(trailers:key=Change-Cost,valueonly)"
        kept = git_in(alone.root, "-c", "log.showSignature=false", "log", "-1", form)
        assert bool(kept) == read, (name, kept)
        expected = rule_line("W3", 1, 0, 0) if read else rule_line("W3", 0, 0, 1, "B6 1")
        assert expected in effect_lines(alone), name


@item(30, "W4: a fake claude listing the plugin enabled is applied, disabled bypassed by B2")
def test_effect_plugin_enabled(tmp_path: Path) -> None:
    """The plugin list names the plugin enabled: one applied moment; disabled: one bypassed by B2. A list that
    names another plugin only counts nothing and says so in a note. A commit that gives the module a
    namespace in the dials file is no moment, since no dial switches the module off."""
    clone = bare_clone(tmp_path)
    root = clone.root

    def listing(enabled: bool, name: str = "const-change-cost@kit") -> str:
        entry = {"id": name, "enabled": enabled, "installPath": str(root), "projectPath": str(root)}
        return f"echo '{json.dumps([entry])}'\n"

    git_in(root, "commit", "--allow-empty", "-q", "-m", "base", session=None)
    (root / "constitution.yaml").write_text(
        "module_prefix: const-\nconst-change-cost:\n  severity: warn\n", encoding="utf-8"
    )
    git_in(root, "add", "constitution.yaml", session=None)
    git_in(root, "commit", "-q", "-m", "a namespace for a module without dials", session=None)
    assert rule_line("W4", 1, 0, 0) in effect_lines(clone, claude=listing(True))
    assert rule_line("W4", 0, 1, 0, "B2 1") in effect_lines(clone, claude=listing(False))
    other = effect_run(clone, claude=listing(True, "const-other@kit"))
    assert other.code == 0
    assert rule_line("W4", 0, 0, 0) in other.stdout.splitlines()
    assert any(
        held.startswith("note: const-change-cost: W4: the plugin list names this plugin for no scope")
        for held in other.stdout.splitlines()
    ), other.stdout
    broken = effect_run(clone, claude="exit 3\n")
    assert broken.code == 0 and rule_line("W4", 0, 0, 0) in broken.stdout.splitlines()
    (root / "constitution.yaml").write_text("module_prefix: [const-\n", encoding="utf-8")
    git_in(root, "add", "constitution.yaml", session=None)
    git_in(root, "commit", "-q", "-m", "a dials file that is no YAML", session=None)
    (root / "constitution.yaml").write_text("module_prefix: const-\n", encoding="utf-8")
    git_in(root, "add", "constitution.yaml", session=None)
    git_in(root, "commit", "-q", "-m", "a dials file that parses again", session=None)
    garbled = effect_run(clone, claude=listing(True))
    assert garbled.code == 0 and rule_line("W4", 1, 0, 0) in garbled.stdout.splitlines()
    assert (
        "note: const-change-cost: W4: the history of constitution.yaml could not be read in full"
        " (2 commit(s) with ParserError) — the changes it failed on are not counted"
    ) in garbled.stdout.splitlines()


def exit_codes_of_effect(parent: Path) -> None:
    """The effect report's part of the exit-code split: 0 with its headline, 1 with the line first on stderr
    and the report's closing line, never 2; the shared J-free lines of a misuse, a bad date, a folder that
    is none and a place outside a repository typed by hand."""
    clone = bare_clone(parent)
    ran = effect_run(clone)
    assert ran.code == 0 and ran.stderr == "", ran.stderr
    assert ran.stdout.splitlines()[0] == (
        "EFFECT: const-change-cost: 4 rule(s) over 0 session(s), 0 transcript line(s) unread"
    )
    usage = "[--reader] [--transcripts <dir>] [--since <YYYY-MM-DD>]"
    outside = parent / "outside"
    outside.mkdir()
    nowhere = clone.count(harness=HE, cwd=outside, env={"GIT_CEILING_DIRECTORIES": str(parent)})
    assert nowhere.code == 1 and nowhere.stdout == ""
    assert nowhere.stderr.splitlines()[1] == EFFECT_CLOSING
    assert nowhere.stderr.splitlines()[0].startswith(f"BROKEN: {outside} is not inside a git repository"), (
        nowhere.stderr
    )
    for args, first in (
        (("--bogus",), f"BROKEN: misinvocation: unrecognized arguments: --bogus — fix: {usage}"),
        (("x",), f"BROKEN: misinvocation: unrecognized arguments: x — fix: {usage}"),
        (
            ("--since", "2026-13-01"),
            f"BROKEN: {NS}: --since '2026-13-01' is no date — fix: write the date as YYYY-MM-DD",
        ),
        (
            ("--transcripts", "no-such-folder"),
            f"BROKEN: {NS}: --transcripts 'no-such-folder' is no folder — fix: name the folder that holds"
            " the session transcripts, the *.jsonl files",
        ),
    ):
        refused = clone.count(*args, harness=HE)
        assert refused.code == 1 and refused.stdout == "", args
        assert refused.stderr.splitlines() == [first, EFFECT_CLOSING], args


# ------------------------------------------------------------------ the subject of the shared items

REFUSED_RUN = Write("red", "")  # the shared items hand these two Writes; their target says which run
COMPLETED_RUN = Write("valid", "")


def gate_on(
    action: Write | Edit,
    dials_patch: dict[str, object] | None = None,
    env: dict[str, str] | None = None,
    raw_dials: str | None = None,
    files: dict[str, str] | None = None,
    remove: str | None = None,
) -> tuple[Result, Path]:
    """The count in a fresh repository: `valid` is `--all`, which completes with nothing to count, and `red`
    is `--session` with no session in the environment, J6.8. The count goes on without a dials file it
    cannot read (item 64), so a dials patch or a raw dials file is no input of its own; the files and the
    removal are put into the repository."""
    consumer = H.fresh_consumer()
    for relative, text in (files or {}).items():
        consumer.write(relative, text)
    if remove is not None:
        (consumer.root / remove).unlink()
    arguments = ["--session"] if action.target == REFUSED_RUN.target else ["--all"]
    result = H.run_gate(
        "", args=arguments, env={"CLAUDE_CODE_SESSION_ID": "", **GIT_ENV, **(env or {})}, cwd=consumer.root
    )
    return result, consumer.root


def own(**dials: object) -> dict[str, object]:
    return {NS: dict(dials)}


def claim(territory: Sequence[str]) -> dict[str, object]:
    return {}


# The module's other entry files, beside the harness's, each with its clause and closing line typed by hand:
# the shared items about the interpreter's floor and the shared package run each.
ENTRY_FILES = (
    EntryFile("cost-report.py", "", "BROKEN: the report could not run — nothing was shown or written"),
    EntryFile("effect-report.py", "", "BROKEN: the report could not run — no rule counted"),
    EntryFile(
        "session-start.py",
        "",
        "BROKEN: const-change-cost could not log this session's start — its commits will get no count",
    ),
    EntryFile(
        "setup-commit-log.py",
        "",
        "BROKEN: the setup could not run — setup-commit-log.sh --check shows what stands",
    ),
    EntryFile("diagnose.py", "", "BROKEN: the checks could not run — none was made"),
)

SUBJECT = Subject(
    harness=H,
    gate_on=gate_on,
    own=own,
    valid=COMPLETED_RUN,
    red=REFUSED_RUN,
    red_finding=Finding(
        Key.J6_8,
        "--session needs CLAUDE_CODE_SESSION_ID, which Claude Code sets in its hooks and its shell tool, or a"
        " hook event's session_id on stdin",
        "",
        "",
    ),
    green=messages.j3_counted(0, 0, 0, 0),
    territory=[],
    claim=claim,
    resolves_policies=False,
    judges_envelopes=False,
    event_driven=False,
    closing=CLOSING,
    act_args=["--all"],
    effect="effect-report.sh",
    entries=ENTRY_FILES,
    effect_clause="until then the effect report is not made",  # its C2 clause, typed by hand
)


# ------------------------------------------------------------- T59 to T73: the price of a model ccusage lacks
#
# Every expected price is typed by hand from the public price page, in dollars per million tokens, as the page
# gives it on 2026-12-26.

PAGE = "https://platform.claude.com/docs/en/about-claude/pricing"
# input, output, cache write for an hour, cache read: dollars per million tokens
ON_THE_PAGE = {
    "claude-opus-5-6": (4.0, 20.0, 8.0, 0.20),
    "claude-sonnet-5-6": (2.0, 10.0, 4.0, 0.10),
    "claude-fable-5-2": (8.0, 40.0, 16.0, 0.20),
}
TOKENS = (1000, 200, 3000, 40000)  # of each reply below: input, output, cache write, cache read
A, B, C = "a" * 40, "b" * 40, "c" * 40
NEW = "claude-opus-9-1"  # a model no list names, of a family the shipped list holds
NEW_FAMILY = "claude-novel-1"  # a model of a family no list holds


def cost_at(rates: Sequence[float]) -> float:
    return sum(count * rate for count, rate in zip(TOKENS, rates, strict=True)) / 1_000_000


def reply(model: str, number: int, seconds: float, fast: bool = False) -> str:
    usage: dict[str, object] = {
        "input_tokens": TOKENS[0],
        "output_tokens": TOKENS[1],
        "cache_creation_input_tokens": TOKENS[2],
        "cache_read_input_tokens": TOKENS[3],
        "cache_creation": {"ephemeral_1h_input_tokens": TOKENS[2], "ephemeral_5m_input_tokens": 0},
    }
    if fast:
        usage["speed"] = "fast"
    return line_of(
        {
            "type": "assistant",
            "timestamp": stamp(seconds),
            "sessionId": S1,
            "requestId": f"req_{number}",
            "message": {"id": f"msg_{number}", "role": "assistant", "model": model, "usage": usage},
        }
    )


def session_of(clone: Clone, replies: Sequence[tuple[str, bool]], sha: str = A) -> None:
    """The session S1 with one commit, after one reply of each model given, each fast or not. The fixture's
    agents are taken out: their replies have a cost of their own."""
    shutil.rmtree(clone.projects / S1)
    clone.transcript(S1).write_text(
        "".join(reply(model, number, 1 + number, fast) for number, (model, fast) in enumerate(replies)),
        encoding="utf-8",
    )
    clone.append_record(S1, 60)
    clone.start(S1, 0)
    clone.commit(sha, 50, S1)


def one(clone: Clone, *models: str) -> dict[str, object]:
    """The kept line of a session that replied once with each of `models`."""
    session_of(clone, [(model, False) for model in models])
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    return clone.kept()[-1]


def dollars(line: Mapping[str, object]) -> float:
    return round(float(str(line["cost"])), 6)


def dials(clone: Clone, own: Mapping[str, object] | None) -> None:
    """The dials file with the module's block `own`, or with none."""
    block = {} if own is None else {NS: dict(own)}
    text = yaml.safe_dump({"module_prefix": "const-", **block}, sort_keys=False)
    (clone.root / "constitution.yaml").write_text(text, encoding="utf-8")


def typed_dials(clone: Clone, text: str) -> None:
    """The same with a block typed by hand, for the forms a dumper does not write."""
    (clone.root / "constitution.yaml").write_text("module_prefix: const-\n" + text, encoding="utf-8")


PRICE_KEYS = (
    "inputCostPerToken",
    "outputCostPerToken",
    "cacheCreationInputTokenCost",
    "cacheReadInputTokenCost",
)


def saved(model: str, rates: Sequence[float]) -> dict[str, object]:
    """The project's price of `model`, from the page's four numbers with the cache write of five minutes."""
    each = {key: round(rate / 1_000_000, 12) for key, rate in zip(PRICE_KEYS, rates, strict=True)}
    return {"pricing_overrides": {model: each}}


# the same block typed by hand, the price OWN of the model NEW
TYPED = """const-change-cost:
  pricing_overrides:
    claude-opus-9-1:
      inputCostPerToken: 0.000003
      outputCostPerToken: 0.0000110000
      cacheCreationInputTokenCost: 0.000005
      cacheReadInputTokenCost: 0.0000007000
"""
OWN = (3.0, 11.0, 5.0, 0.7)  # a price of the project's own, unlike every price of the page
OWN_HOUR = (3.0, 11.0, 6.0, 0.7)  # the same with the hour's cache write: ccusage takes twice the input price


@item(
    59,
    "a commit of each of the three models the table lacks has the price page's cost, and no model unpriced",
)
def test_shipped_prices(clone: Clone) -> None:
    session_of(clone, [(model, False) for model in ON_THE_PAGE])
    done = clone.count("--all")
    assert (done.code, done.stderr) == (0, ""), done.stderr
    line = clone.kept()[0]
    assert dollars(line) == round(sum(cost_at(rates) for rates in ON_THE_PAGE.values()), 6)
    assert (line["unpriced"], "estimated" in line) == ([], False)
    assert line["models"] == {model: sum(TOKENS) for model in ON_THE_PAGE}
    shown = run_report(clone).stdout.splitlines()[1]
    assert "at least" not in shown and "about" not in shown and shown.endswith("unpriced: none"), shown
    # each model alone, so that no error in one hides behind another
    for number, (model, rates) in enumerate(ON_THE_PAGE.items()):
        path = clone.tmp / f"alone-{number}" / "projects" / "p"
        path.mkdir(parents=True)
        (path / f"{S1}.jsonl").write_text(reply(model, 1, 1), encoding="utf-8")
        shipped = prices.Prices((), prices.shipped())
        counted = counters.count(ccusage_of(clone.data), path.parent.parent, S1, shipped)
        assert round(counted.report.total_cost, 6) == round(cost_at(rates), 6), model
        assert (counted.unpriced, counted.estimated) == ((), ())
    # every number of the shipped list, as the page gives it: input, output, the write of five minutes, the
    # read, all per million tokens, and how many times the price a fast reply costs
    listed = {
        held.model: [
            round(number * (1 if key == "fastMultiplier" else 1_000_000), 6) for key, number in held.fields
        ]
        for held in prices.shipped()
    }
    assert listed == {
        "claude-fable-5-2": [8, 40, 10, 0.2, 2],
        "claude-mythos-5-2": [8, 40, 10, 0.2, 2],
        "claude-opus-5-6": [4, 20, 5, 0.2, 2],
        "claude-sonnet-5-6": [2, 10, 2.5, 0.1],
        "claude-haiku-5-5": [0.1, 0.5, 0.125, 0.01],
    }
    # the shipped list names its page, and holds a model for each family it knows
    text = json.loads(prices.SHIPPED.read_text(encoding="utf-8"))
    assert text["source"] == PAGE
    families = [found.family for name in text["models"] if (found := prices.version_of(name)) is not None]
    assert set(families) == {"fable", "haiku", "mythos", "opus", "sonnet"}


@item(60, "a newer model of a known family is counted at the newest known one's price, said as an estimate")
def test_family_estimate(clone: Clone) -> None:
    line = one(clone, NEW)
    assert dollars(line) == round(cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)
    assert (line["unpriced"], line["estimated"]) == ([NEW], {NEW: "claude-opus-5-6"})
    shown = run_report(clone).stdout.splitlines()[1]
    assert "; about $0.04 at list price;" in shown, shown
    assert shown.endswith(f"unpriced: {NEW} at the price of claude-opus-5-6"), shown
    # a family nobody knows has no price: a lower bound, as before; beside an estimate it is both
    clone.commit(B, 70, S1)
    clone.transcript(S1).write_text(
        clone.transcript(S1).read_text(encoding="utf-8")
        + reply(NEW, 8, 65)
        + reply(NEW_FAMILY, 9, 66)
        + reply(NEW_FAMILY, 10, 72),
        encoding="utf-8",
    )
    clone.commit(C, 75, S1)
    clone.append_record(S1, 80)
    assert clone.count("--all").code == 0
    both, alone = clone.kept()[1:]
    assert (both["unpriced"], both["estimated"]) == ([NEW_FAMILY, NEW], {NEW: "claude-opus-5-6"})
    assert (alone["unpriced"], "estimated" in alone, dollars(alone)) == ([NEW_FAMILY], False, 0)
    lines = run_report(clone).stdout.splitlines()
    assert "; at least about $0.04 at list price;" in lines[2], lines[2]
    assert "; at least $0.00 at list price;" in lines[3], lines[3]
    assert lines[2].endswith(f"unpriced: {NEW_FAMILY}, {NEW} at the price of claude-opus-5-6"), lines[2]


@item(
    68, "the total, the trailers and the pull request's block name each estimate, by the last part of a name"
)
def test_estimates_shared(clone: Clone) -> None:
    git_in(clone.root, "commit", "--allow-empty", "-m", "base", session=None)
    git_in(clone.root, "tag", "base", session=None)
    figures: dict[str, object] = {**COUNTS_OF_ONE, "models": {f"some/{NEW}": 6000}, "cost": 1.5}
    for name, estimated in (("one", "claude-opus-5-6"), ("two", "claude-opus-5-7")):
        git_in(clone.root, "commit", "--allow-empty", "-m", name, session=None)
        sha = git_in(clone.root, "rev-parse", "HEAD", session=None)
        line = kept_line(sha, S1, {**figures, "unpriced": [f"some/{NEW}"]})
        clone.append_line("counts.jsonl", {**line, "estimated": {f"some/{NEW}": estimated}})
    total = run_report(clone, "base..HEAD").stdout.splitlines()[-1]
    each = [f"{NEW} at the price of claude-opus-5-{number}" for number in (6, 7)]
    assert "; about $3.00 at list price;" in total, total
    assert total.endswith(f"unpriced: some/{each[0]}, some/{each[1]}"), total
    trailers = run_report(clone, "--trailer", "base..HEAD").stdout.splitlines()
    assert ["; about $" in held for held in trailers] == [True] * 3, trailers
    assert [held.partition("unpriced: ")[2] for held in trailers] == [*each, ", ".join(each)]
    block = run_report(clone, "--pr", "base..HEAD", path=tool_folder(clone.tmp / "tools")).stdout.splitlines()
    rows = [held for held in block if held.startswith("| `") or held.startswith("| total")]
    assert [held.split(" | ")[6] for held in rows] == ["about $1.50", "about $1.50", "about $3.00"], rows
    assert [held.split(" | ")[-1].removesuffix(" |") for held in rows] == [*each, ", ".join(each)]


@item(
    61,
    "a model's family and version are read from its name in every form, and the newest of a family is taken",
)
def test_names_and_families() -> None:
    forms = {
        "claude-opus-5-7": ("opus", (5, 7)),
        "claude-opus-5-7[1m]": ("opus", (5, 7)),
        "claude-opus-5-7-20270131": ("opus", (5, 7)),
        "claude-opus-6-20270131": ("opus", (6, 0)),
        "claude-opus-6": ("opus", (6, 0)),
        "us.anthropic.claude-opus-5-7-v1:0": ("opus", (5, 7)),
        "anthropic/claude-sonnet-5-10": ("sonnet", (5, 10)),
        "claude-opus-5@20270131": ("opus", (5, 0)),
        "anthropic/claude-opus-5.7": ("opus", (5, 7)),
    }
    for name, (family, number) in forms.items():
        assert prices.version_of(name) == prices.Version(family, number), name
    for name in ("claude-3-5-sonnet-20241022", "gpt-9", "claude", "opus-5-7", ""):
        assert prices.version_of(name) is None, name

    def price(name: str) -> prices.Price:
        return prices.Price(name, (("inputCostPerToken", 1e-6),))

    listed = tuple(price(name) for name in ("claude-opus-5-9", "claude-opus-5-10", "claude-opus-5-2"))
    known = prices.Prices((), listed)
    assert known.of("claude-opus-5-11") == prices.Priced(price("claude-opus-5-10"), estimate=True)
    # the same version under a provider's name or with a date is the model itself, never an estimate
    assert known.of("us.anthropic.claude-opus-5-9-v1:0") == prices.Priced(price("claude-opus-5-9"), False)
    assert known.of("claude-sonnet-5-9") is None
    assert prices.Prices().of("claude-opus-5-9") is None
    # a name of no known form gets a price only where a list holds that very name
    assert prices.Prices((price("my-model"),)).of("my-model") == prices.Priced(price("my-model"), False)
    assert prices.Prices((price("my-model"),)).of("my-model-2") is None


@item(62, "a reply in fast mode gets the fast price, and one of an unpriced model is named, not passed over")
def test_fast_mode(clone: Clone) -> None:
    """ccusage marks a fast reply's model under the name with `-fast`, which no entry of its report carries.
    A line that took the names as they came showed a cost that was short with nothing said."""
    session_of(clone, [("claude-opus-5-6", True), (NEW_FAMILY, True)])
    assert clone.count("--all").code == 0
    line = clone.kept()[0]
    assert dollars(line) == round(2 * cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)
    assert (line["unpriced"], "estimated" in line) == ([NEW_FAMILY], False)
    # a name of no known form is looked up, and handed to ccusage, by its plain name
    mine = prices.Price("my-model", (("inputCostPerToken", 1e-6),))
    text = prices.configuration(["my-model-fast"], prices.Prices((mine,)))
    assert text is not None
    each = {"inputCostPerToken": 1e-6}
    assert json.loads(text) == {"defaults": {"pricingOverrides": {"my-model": each, "my-model-fast": each}}}


@item(
    63, "the project's price is taken before the shipped one, and never for a model ccusage's own table holds"
)
def test_project_prices(clone: Clone) -> None:
    dials(clone, saved(NEW, OWN))
    line = one(clone, NEW)
    assert (dollars(line), line["unpriced"]) == (round(cost_at(OWN_HOUR), 6), [])
    known = prices.Prices(prices.of_project(clone.root), prices.shipped())
    newer = known.of("claude-opus-9-2")  # the project's newer model is the newest known of its family
    assert newer is not None and (newer.price.model, newer.estimate) == (NEW, True)
    # over the shipped price of a model both lists name
    dials(clone, saved("claude-opus-5-6", OWN))
    both = prices.Prices(prices.of_project(clone.root), prices.shipped()).of("claude-opus-5-6")
    assert both is not None and dict(both.price.fields)["outputCostPerToken"] == 0.000011
    # and where the two lists write one model's name in two ways
    dials(clone, saved("us.anthropic.claude-opus-5-6-v1:0", OWN))
    other = prices.Prices(prices.of_project(clone.root), prices.shipped()).of("claude-opus-5-6")
    assert other is not None and other.estimate is False
    assert dict(other.price.fields)["outputCostPerToken"] == 0.000011
    # a model of ccusage's own table keeps the table's price beside a model that needs a list
    dials(clone, saved(SONNET, OWN))
    clone.commit(B, 70, S1)
    with clone.transcript(S1).open("a", encoding="utf-8") as handle:
        handle.write(reply(SONNET, 8, 65) + reply("claude-opus-5-6", 9, 66))
    clone.append_record(S1, 80)
    assert clone.count("--all").code == 0
    table = cost_at((3.0, 15.0, 6.0, 0.30))
    assert dollars(clone.kept()[1]) == round(table + cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)


FIX = (
    " — fix: write each model with its prices in dollars per single token, the number of the price page"
    f" ({PAGE}) divided by 1,000,000; the skill const-change-cost:share-costs shows the form"
)
WITHOUT = "BROKEN: the count ran without the project's own prices — its line COUNTED says what was counted"
KEYS = (
    "inputCostPerToken, outputCostPerToken, cacheCreationInputTokenCost, cacheReadInputTokenCost,"
    " fastMultiplier"
)


@item(
    64,
    "a price that cannot be read: J6.17 or the shared line, exit 1, and the commits are counted all the same",
)
def test_unreadable_prices(clone: Clone) -> None:
    block = "const-change-cost:\n  pricing_overrides:"
    good = TYPED
    cases = {
        f"{block} 5\n": "it holds no models",
        f"{block}\n    {NEW}: 5\n": f"{NEW} holds no keys",
        good + "      input: 4\n": f"{NEW} holds the key input, and a price takes {KEYS}",
        good.replace("      outputCostPerToken: 0.0000110000\n", ""): f"{NEW} lacks outputCostPerToken",
        good.replace("0.0000110000", "eleven"): f"outputCostPerToken of {NEW} is no number",
        good.replace("0.0000110000", "true"): f"outputCostPerToken of {NEW} is no number",
        good.replace("0.0000110000", ".nan"): f"outputCostPerToken of {NEW} is no number",
        good
        + "      fastMultiplier: 0\n": f"fastMultiplier of {NEW} says how many times the plain price a fast"
        " reply costs, 1 to 100",
        good
        + f"      fastMultiplier: 1{'0' * 400}\n": f"fastMultiplier of {NEW} says how many times the plain"
        " price a fast reply costs, 1 to 100",
        good.replace(
            "0.0000110000", "1" + "0" * 400
        ): f"outputCostPerToken of {NEW} is {'1'.ljust(80, '0')}… [401 characters], too"
        " large for one token: the price page gives dollars per million tokens",
        good.replace("0.0000110000", "-0.1"): f"outputCostPerToken of {NEW} is below zero",
        good.replace("0.0000110000", "11"): f"outputCostPerToken of {NEW} is 11, too large for one token: the"
        " price page gives dollars per million tokens",
    }
    for text, detail in cases.items():
        typed_dials(clone, text)
        with pytest.raises(ConfigurationFailure) as raised:
            prices.of_project(clone.root)
        head = f"BROKEN: const-change-cost.pricing_overrides in constitution.yaml cannot be read: {detail}"
        assert raised.value.broken.render() == head + FIX
    # a key of the block that nothing reads is the shared C5.10: a misspelt dial is never ignored in silence
    typed_dials(clone, good.replace("pricing_overrides", "pricing_override"))
    with pytest.raises(ConfigurationFailure) as misspelt:
        prices.of_project(clone.root)
    assert misspelt.value.broken.render() == (
        "BROKEN: constitution.yaml: const-change-cost.pricing_override is no dial of this module — fix: a"
        " misspelt dial would be ignored in silence, so none is: write one of pricing_overrides, accepted,"
        " severity, log_dir"
    )
    typed_dials(clone, text)
    # the pass counts without them, at the estimate, says so, and exits 1
    session_of(clone, [(NEW, False)])
    done = clone.count("--all")
    assert (done.code, closing(done)) == (1, counted_line(1, 0, 0, 0)), done.stderr
    assert done.stderr.splitlines() == [head + FIX, WITHOUT]
    assert clone.kept()[0]["estimated"] == {NEW: "claude-opus-5-6"}
    # a file that is no YAML is the shared line's, and the pass counts too
    (clone.root / "constitution.yaml").write_text("a: [\n", encoding="utf-8")
    broken = clone.count("--all")
    assert (broken.code, closing(broken)) == (1, counted_line(0, 1, 0, 0))
    assert broken.stderr.splitlines()[0].startswith("BROKEN: constitution.yaml"), broken.stderr
    assert broken.stderr.splitlines()[1] == WITHOUT
    # the forms a number may take: `4e-6`, which YAML 1.1 reads as text, a whole 0, and the fast multiplier
    typed_dials(
        clone,
        good.replace("0.0000110000", "11e-6").replace("0.0000007000", "0") + "      fastMultiplier: 2\n",
    )
    fields = dict(prices.of_project(clone.root)[0].fields)
    assert (fields["outputCostPerToken"], fields["cacheReadInputTokenCost"]) == (11e-6, 0)
    assert fields["fastMultiplier"] == 2
    for own in (None, {"severity": "warn"}):  # no block, and a block without the key
        dials(clone, own)
        assert prices.of_project(clone.root) == ()


@item(69, "a model with no price never takes that of a model whose name is a part of its own")
def test_names_in_part(clone: Clone) -> None:
    """ccusage matches a saved price by a part of the model's name, and then marks nothing as unpriced."""
    dials(clone, saved("my-llm", OWN))
    line = one(clone, "my-llm", "my-llm-large", "llm")
    assert (dollars(line), line["unpriced"]) == (round(cost_at(OWN_HOUR), 6), ["llm", "my-llm-large"])


def as_before(line: Mapping[str, object]) -> dict[str, object]:
    """A kept line as a release without prices of its own wrote it: the model unpriced, the cost 0."""
    old = {key: value for key, value in line.items() if key != "estimated"}
    models = line["models"]
    assert isinstance(models, dict)
    return {**old, "cost": 0, "unpriced": sorted(models)}


AGAIN = (
    "note: 1 commit(s) counted before were counted again: a model that had no official price has a better one"
    " now"
)


@item(
    65,
    "a kept count is made again only at a better price: with the same tokens, and never at a worse price",
)
def test_counted_again(clone: Clone) -> None:
    counts = clone.folder / "counts.jsonl"
    first = as_before(one(clone, NEW))
    counts.write_text(line_of(first), encoding="utf-8")
    # an earlier release's line, with no price: now the estimate
    done = clone.count("--all")
    assert done.stdout.splitlines() == [AGAIN, counted_line(0, 1, 0, 0)], done.stderr
    assert [line.get("estimated") for line in clone.kept()] == [None, {NEW: "claude-opus-5-6"}]
    # nothing better is known: nothing is made again
    before = counts.read_bytes()
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]
    assert counts.read_bytes() == before
    # the project saves the price: the last line stands for the commit, in the report too
    dials(clone, saved(NEW, OWN))
    assert clone.count("--session", env={"CLAUDE_CODE_SESSION_ID": S2}).stdout.splitlines()[0] != AGAIN
    own = clone.count("--session", env={"CLAUDE_CODE_SESSION_ID": S1})
    assert own.stdout.splitlines() == [AGAIN, counted_line(0, 1, 0, 0)], own.stderr
    last = clone.kept()[-1]
    assert (len(clone.kept()), last["unpriced"], dollars(last)) == (3, [], round(cost_at(OWN_HOUR), 6))
    assert {**last, "counted_ms": 0, "cost": 0} == {**first, "counted_ms": 0, "unpriced": []}
    shown = run_report(clone).stdout.splitlines()
    assert len(shown) == 2 and "; $0.05 at list price;" in shown[1], shown
    # with no ccusage to be had, a kept commit is no commit that waits
    for found in (None, lambda: None):
        tally = counting.Tally()
        old = {A: logs.parse_kept(first)}
        starts, commits = logs.read_starts(clone.folder)[0], logs.read_commits(clone.folder)[0]
        known = prices.Prices((), prices.shipped())
        counting.count_session(S1, commits, starts, old, found, clone.folder, tally, known)
        assert (tally.before, tally.not_counted, tally.again) == (1, [], 0)
    # another worktree without that price takes nothing back
    dials(clone, None)
    before = counts.read_bytes()
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]
    assert counts.read_bytes() == before


@item(
    70,
    "a session with no start line that can be read: its kept counts stay, and every other commit is counted",
)
def test_no_start_left(clone: Clone) -> None:
    old = as_before(one(clone, NEW))
    (clone.folder / "counts.jsonl").write_text(line_of(old), encoding="utf-8")
    (clone.folder / "starts.jsonl").write_text("torn\n", encoding="utf-8")
    clone.start(S2, 0)
    clone.commit(B, 13, S2)
    clone.append_record(S2, 60)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 1, 0, 0)), done.stderr
    assert [held["sha"] for held in clone.kept()] == [A, B] and clone.kept()[0] == old


@item(71, "a line of another ccusage version with an estimate is counted once more, and then not again")
def test_another_version(clone: Clone) -> None:
    line = {**one(clone, NEW), "ccusage": "20.0.47"}
    counts = clone.folder / "counts.jsonl"
    counts.write_text(line_of(line), encoding="utf-8")
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]  # no better: no J5.5
    assert [held["ccusage"] for held in clone.kept()] == ["20.0.47", "20.0.48"]
    before = counts.read_bytes()
    assert clone.count("--all").code == 0
    assert counts.read_bytes() == before
    # a line with an official price for each model is not asked again, whatever version counted it
    priced = {key: value for key, value in line.items() if key != "estimated"}
    counts.write_text(line_of({**priced, "unpriced": []}), encoding="utf-8")
    assert clone.count("--all").code == 0
    assert len(clone.kept()) == 1


@item(
    66,
    "a count that cannot be made again stays: other tokens settle it, a transcript that is gone leaves it",
)
def test_not_counted_again(clone: Clone) -> None:
    counts = clone.folder / "counts.jsonl"
    line = one(clone, NEW, "claude-opus-5-6")
    old = as_before(line)
    # the transcripts hold other replies now: the first figures stand, settled, and no pass tries again
    counts.write_text(line_of({**old, "replies": 3}), encoding="utf-8")
    done = clone.count("--all")
    assert done.stdout.splitlines() == [counted_line(0, 1, 0, 0)], done.stderr
    assert clone.kept()[-1] == {**old, "replies": 3, "settled": True}
    before = counts.read_bytes()
    assert clone.count("--all").code == 0
    assert counts.read_bytes() == before
    # better in one model and worse in the other, as in a worktree that lacks a price: not kept
    kept = logs.parse_kept({**old, "unpriced": [NEW]})
    worse = logs.parse_kept({**old, "estimated": {NEW: "x", "claude-opus-5-6": "x"}})
    assert not prices.improves(kept, worse)
    assert prices.improves(kept, logs.parse_kept({**old, "unpriced": [NEW], "estimated": {NEW: "x"}}))
    assert prices.improves(kept, kept) is None
    # the transcript is gone: the line stays, and the commit is not named as one without a count
    counts.write_text(line_of(old), encoding="utf-8")
    clone.transcript(S1).unlink()
    gone = clone.count("--all")
    assert (gone.code, gone.stdout.splitlines()) == (0, [counted_line(0, 1, 0, 0)]), gone.stderr
    assert clone.kept() == [old]
    # an estimate that is no text is a line that cannot be read
    counts.write_text(line_of({**old, "estimated": {NEW: 1}}), encoding="utf-8")
    noted = clone.count("--all").stdout.splitlines()[0]
    assert noted.endswith("counts.jsonl line 1: the field estimated is missing or has the wrong type"), noted


def j20(names: str) -> str:
    return (
        f"const-change-cost (advisory): commits of this clone used {names}, and the project knows no official"
        " price of it, so their cost is an estimate or falls short. Before you share a cost, load the skill"
        " const-change-cost:share-costs and do its step 7: read the price on the official page and save it in"
        " constitution.yaml."
    )


@item(67, "the start line J20 names each counted Claude model with no official price, until one is known")
def test_price_line(clone: Clone, monkeypatch: pytest.MonkeyPatch) -> None:
    def said() -> list[str]:
        done = start_hook(clone, payload(S1, clone.root))
        assert (done.code, done.stderr) == (0, ""), done.stderr
        return [line for line in done.stdout.splitlines() if "official price" in line]

    assert said() == []  # nothing counted yet
    figures = {
        "input": 1,
        "output": 0,
        "cache_write": 0,
        "cache_read": 0,
        "total": 1,
        "cost": 0,
        "replies": 1,
        "models": {},
        "compactions": 0,
    }

    def counted(sha: str, unpriced: list[str], **more: object) -> None:
        clone.append_line("counts.jsonl", {**kept_line(sha, S1, {**figures, "unpriced": unpriced}), **more})

    counted(A, ["a-local-model", "claude-opus-5-6"])  # no Claude model, and one whose price is shipped
    assert said() == []
    counted(B, [NEW], estimated={NEW: "claude-opus-5-6"})
    counted(C, [NEW_FAMILY])
    assert said() == [j20(f"{NEW_FAMILY}, {NEW}")]
    assert len(j20("")) == 309  # the size the module's document states
    dials(clone, saved(NEW, OWN))
    assert said() == [j20(NEW_FAMILY)]
    # a setting that cannot be read is said to the session, and the start is logged all the same
    dials(clone, saved(NEW, (3.0, 11_000_000.0, 5.0, 0.7)))
    logged = len(logs.read_starts(clone.folder)[0])
    assert start_hook(clone, payload(S1, clone.root)).stdout.splitlines()[-1] == (
        "const-change-cost (advisory): no commit is counted at the project's own prices —"
        " const-change-cost.pricing_overrides in constitution.yaml cannot be read: outputCostPerToken of"
        f" {NEW} is 11.0, too large for one token: the price page gives dollars per million tokens. Tell the"
        f" person before a cost is shared. The fix: {FIX.removeprefix(' — fix: ')}."
    )
    assert len(logs.read_starts(clone.folder)[0]) == logged + 1
    # counts nobody may read never turn a logged start into one said to be lost
    dials(clone, None)
    if os.geteuid() != 0:  # as root a mode bit denies nothing
        (clone.folder / "counts.jsonl").chmod(0)
        assert said() == []
        assert len(logs.read_starts(clone.folder)[0]) == logged + 2
        # beside prices that cannot be read, those are said all the same
        dials(clone, {"pricing_overrides": 5})
        both = start_hook(clone, payload(S1, clone.root))
        assert (both.code, both.stderr) == (0, "") and "cannot be read: it holds no models" in both.stdout
        dials(clone, None)
        (clone.folder / "counts.jsonl").chmod(0o644)
    # a git that gives no top folder leaves the project's list out, and the line comes all the same
    said_now: list[str] = []

    class Said(Output):
        def out(self, text: str) -> None:
            said_now.append(text)

    def no_answer(directory: Path) -> Path:
        raise ConfigurationFailure(messages.j6_7_no_repository(str(directory)))

    monkeypatch.setattr(prices, "repo_root", no_answer)
    start._say_prices(Said(Mode.HOOK), clone.root, clone.folder)
    assert said_now == [j20(f"{NEW_FAMILY}, {NEW}")]


SETTINGS_MARK = '<a id="dials"></a>\n## Settings\n'
LIST_MARK = "A change of the module's behaviour is a change of one dial."


def settings_section() -> str:
    text = (PLUGIN / "INSTALL.md").read_text(encoding="utf-8")
    return text.split(SETTINGS_MARK, 1)[1].split("\n## ", 1)[0]


def settings_examples() -> list[object]:
    return [yaml.safe_load(held) for held in re.findall(r"```yaml\n(.*?)```", settings_section(), re.DOTALL)]


@item(72, "the module's dial keys, the dials table and the install note's settings agree")
def test_dials_in_four_places() -> None:
    """One set of dial keys in four places: the keys the module reads beside the two of every namespace, the
    rows of the dials table of the module's document, the keys the install note's examples show, and the
    dials that the list after the examples names."""
    known = set(prices.OWN_DIALS)
    table = (PLUGIN.parent / "MODULE.md").read_text(encoding="utf-8").split("\n## 7. Dials\n", 1)[1]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table.split("\n## ", 1)[0], re.MULTILINE))
    shown = {key for held in settings_examples() if isinstance(held, dict) for key in held[NS]}
    listed = set(re.findall(r"Set `([a-z_]+)`", settings_section().split(LIST_MARK, 1)[1]))
    assert (rows, shown, listed) == (known, known, known)


@item(
    73, "each example of the install note's settings is a list of prices that the module accepts as it stands"
)
def test_settings_examples_accepted(clone: Clone) -> None:
    examples = settings_examples()
    assert len(examples) == 1
    typed_dials(clone, re.findall(r"```yaml\n(.*?)```", settings_section(), re.DOTALL)[0])
    held = prices.of_project(clone.root)
    assert [price.model for price in held] == ["claude-example-9-1"]
    assert dict(held[0].fields)["inputCostPerToken"] == 0.000004
    # the form the skill's own page shows is accepted too
    page = (PLUGIN / "skills" / "share-costs" / "missing-price.md").read_text(encoding="utf-8")
    typed_dials(clone, textwrap.dedent(re.findall(r"```yaml\n(.*?)```", page, re.DOTALL)[0]))
    assert prices.of_project(clone.root)[0].fields == held[0].fields[:-1]  # the page's shows no fast price


@item(74, "a pass in a folder with no work tree counts at the shipped prices, and exits 0")
def test_no_work_tree(clone: Clone) -> None:
    """Git gives no top folder inside `.git`, as in a bare repository with work trees beside it."""
    session_of(clone, [("claude-opus-5-6", False)])
    done = clone.count("--all", cwd=clone.root / ".git")
    assert (done.code, done.stderr, closing(done)) == (0, "", counted_line(1, 0, 0, 0))
    assert dollars(clone.kept()[0]) == round(cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)
