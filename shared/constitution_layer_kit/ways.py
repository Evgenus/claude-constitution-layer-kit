"""The ways a rule of the effect report fails, as rules a module builds by naming what only it knows
(kit-shared-gate-code §1, `ways`, and §2, item 10; template §13).

A module's ``effect_rules.py`` calls one of the nine helpers for each rule of its section "Effect" and passes
its territory, its loosened dial, its moment, its scan arguments or its skill; the helper gives back the
``effect.Rule``. Every helper judges by a pattern, save ``reader_rule``, which only finds the moments the
reader judges. All of them read heuristically (limit 18 of §4 of kit-shared-gate-code): a shell command is
read for the Markdown paths it seems to change, a skill loaded earlier in a session counts for a later
moment of it, and the escape check runs the current plugin's scan over an older tree.

What a helper cannot read it says in a note line (``Rule.find`` has no output of its own, so the note goes
through ``History.note``), and counts no moment for it: a failed program is never a moment, and never a crash.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import yaml

from . import judge, messages, repository
from .effect import History, Judge, Moment, Outcome, Rule, Way
from .history import AssistantText, HookRun, HumanTurn, Session, ToolCall

WRITES = ("Write", "Edit")  # the platform's tools that write one file by its `file_path`, as the hooks match
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
ACTS = (*FILE_TOOLS, "Bash")  # the tool calls that may change something
GIT_SECONDS = 60.0
LIST_SECONDS = 60.0
CLONE_SECONDS = 600.0
SCAN_SECONDS = 300.0
COMMIT_CAP = 50  # the most commits of the main branch the escape check scans
SEGMENT = re.compile(r"&&|\|\||[;|\n]")
REDIRECT = re.compile(r"(?<![0-9&>])>>?\s*([\"']?)([^\s\"';|&<>()]+)\1")
PYTHON_WRITE = re.compile(
    r"""Path\(\s*(["'])([^"']+)\1\s*\)\s*\.\s*write_(?:text|bytes)\(|open\(\s*(["'])([^"']+)\3\s*,\s*["'][wax]"""
)
IN_PLACE = re.compile(r"-[A-Za-z]*i|--in-place")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
OPERATORS = ";|&<>()\n"  # what ends a word of a shell command outside quotes
BETWEEN = re.compile(r"[;|&\n]+")  # the operators that stand between two commands of a shell line
# one part of a shell command: a joined line, an escaped character, a quoted text, a comment, or a character
PART = re.compile(r"""\\.|"(?:\\.|[^"\\])*"|\$'(?:\\.|[^'\\])*'|'[^']*'|#[^\n]*|.""", re.DOTALL)
GATE = re.compile(r"check-[a-z0-9-]+\.(?:sh|py)")  # a gate's script, by the name every gate of a module has
SCANS = frozenset("--scan --since --change --body --command".split())  # the options of the gates' scans
READERS = frozenset(  # the programs that change no file, save by an argument of WRITING
    "[ awk basename cat cd cmp cut diff dirname echo egrep fgrep file grep head jq ls nl printf ps pwd read"
    " rg sleep sort stat tail test tr true uniq vale wc".split()
)
WRITING = {  # the arguments with which a reader may write a file or run a program
    "awk": re.compile(r"-[^Fv].*|.*(?:[|@]|>(?!=)|system).*", re.DOTALL),
    "rg": re.compile(r"--pre.*|--hostname-bin.*"),
    "sort": re.compile(r"-[^-]*o.*|--o.*|--c.*"),
    "vale": re.compile(r"sync"),
}
OPENERS = frozenset("! do elif else if then until while {".split())  # the shell's words before a command
CLOSERS = frozenset("done fi }".split())
GIT_READERS = frozenset("blame cat-file diff grep log ls-files rev-parse show status".split())
ADDRESS = r"(?:\d+|\$|\x2f[^\x2f]*\x2f)"  # a line of a sed script: its number, the last one, or a pattern
SED_PRINT = re.compile(rf"(?:{ADDRESS}(?:,{ADDRESS})?p;?)+")  # a sed script that only prints
MOVER = re.compile(r"(?:^|[-_.])(?:mv|move|mover|rename)(?:[-_.]|$)")  # a program whose name says it moves
# the options with which a move or a deletion leaves the file where it is
NOT_DONE = re.compile(r"-[a-zA-Z]*n[a-zA-Z]*|--dry-run|--cached")
INTERPRETERS = frozenset(("sh", "bash", "zsh", "python", "python3"))
WORKTREE = re.compile(r"/\.claude/worktrees/[^/]+/")
ASK = re.compile(r'"permissionDecision"\s*:\s*"ask"')
LOAD = re.compile(r"load the skill ([A-Za-z0-9_.-]+):([A-Za-z0-9_.-]+)")


# ---------------------------------------------------------------- H1: what a shell command changes


def shell_changes(command: str) -> list[str]:
    """The Markdown paths a shell command seems to change, in the order met, each once: a redirect `>` or
    `>>`, `tee`, `sed -i`, `perl -pi`, `git mv` and `mv` (both paths), `git rm` and `rm`, `cp` (its last
    path), and a Python `Path("x.md").write_text(` or `open("x.md", "w"`. A pattern's reading, not a
    shell's: a quoted `>` or a path built in a variable is misread (limit 18 of §4)."""
    found = [match[2] for match in REDIRECT.finditer(command)]
    found.extend(match[2] or match[4] for match in PYTHON_WRITE.finditer(command))
    for segment in SEGMENT.split(command):
        found.extend(_segment_paths(_words(segment)))
    return _markdown(found)


def _words(segment: str) -> list[str]:
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    while words and ASSIGNMENT.match(words[0]):
        words = words[1:]
    return words


def _segment_paths(words: Sequence[str]) -> list[str]:
    """The paths one command of a shell line takes, as the command's own arguments say."""
    if not words:
        return []
    name, rest = words[0], list(words[1:])
    if name == "git":
        return _git_paths(rest)
    plain = [word for word in rest if not word.startswith("-")]
    if name in ("tee", "mv", "rm"):
        return plain
    if name == "cp":
        return plain[-1:]
    if name in ("sed", "perl") and any(IN_PLACE.match(word) for word in rest if word.startswith("-")):
        return plain
    return []


def _git_paths(rest: Sequence[str]) -> list[str]:
    options = [word for word in rest if not word.startswith("-")]
    if len(options) < 2 or options[0] not in ("mv", "rm"):
        return []
    return options[1:]


def _without_comments(command: str) -> tuple[str, bool]:
    """A shell line with its comments taken out and its continued lines joined, as the shell reads it; and
    whether a part of it that no single quotes hold runs a substitution, or is a `$'…'`, which is not read."""
    kept: list[str] = []
    runs, opens, at = False, True, 0  # `opens`: the next character opens a word, where a `#` is a comment
    while found := PART.match(command, at):
        part = found[0]
        if part[0] == "#" and not opens:
            part = "#"  # within a word it is a character as any other
        at += len(part)
        if part[0] == "#" and opens or part == "\\\n":
            continue
        if part[0] not in "'\\":
            runs = runs or "`" in part or "$(" in part or part.startswith("$'")
            runs = runs or (part == "(" and kept[-1:] == ["$"])
        opens = part in (" ", "\t", "\n", ";", "|", "&", "(", ")")
        kept.append(part)
    return "".join(kept), runs


def _simple_commands(command: str) -> list[list[str]] | None:
    """The words of each simple command of a shell line, quotes undone; None where the line cannot be split.
    The operators of BETWEEN end a command and are left out; a redirect or a parenthesis stays among its
    words. A quoted operator alone in its quotes reads as one, which makes a read look like a change."""
    lexer = shlex.shlex(_without_comments(command)[0], posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace, lexer.commenters, lexer.whitespace_split = " \t", "", True
    try:
        words = list(lexer)
    except ValueError:
        return None
    found: list[list[str]] = [[]]
    for word in words:
        if BETWEEN.fullmatch(word):
            found.append([])
        elif found[-1] or not ASSIGNMENT.match(word):
            found[-1].append(word)
    return [command for command in found if command]


def _only_reads(command: str) -> bool:
    """Whether a shell command changes no file, as far as a closed list can tell: each of its commands is a
    program of READERS, a `sed -n` that only prints or a git call of GIT_READERS, with no redirect but into
    /dev/null, no here-document and no substitution. A gate's script run with `--scan` judges and changes no
    file. A loop or a condition over such commands reads too. What is not known to read is taken for a
    change."""
    commands = _simple_commands(command)
    if not commands or _without_comments(command)[1] or "GIT_EXTERNAL_DIFF=" in command:
        return False
    for words in commands:
        kept, opened = _redirects(words)
        if any(target != "/dev/null" for target in opened):
            return False
        if not _reads(_bare(kept)):
            return False
    return True


def _bare(words: Sequence[str]) -> list[str]:
    """A simple command without the shell's own words around it; a loop's head and a closing word alone read
    as `true`."""
    rest = list(words)
    while rest and (rest[0] in OPENERS or ASSIGNMENT.match(rest[0])):
        rest = rest[1:]
    closed = len(rest) == 1 and rest[0] in CLOSERS
    return ["true"] if closed or (rest[:1] == ["for"] and rest[2:3] == ["in"]) else rest


def _redirects(words: Sequence[str]) -> tuple[list[str], list[str]]:
    """The words of a simple command without its redirects, and what its redirects write or open: the file, or
    the operator itself where it is none a pattern reads. One into another stream, `2>&1`, opens nothing."""
    kept: list[str] = []
    opened: list[str] = []
    rest = iter(words)
    for word in rest:
        if word[:1] not in OPERATORS or not word:
            kept.append(word)
            continue
        if kept and kept[-1].isdigit():
            kept.pop()  # the number of the stream, as in `2>/dev/null`
        target = next(rest, "")
        if word not in ("<", ">", ">>", "&>", ">&"):
            opened.append(word)
        elif word != "<" and not (word == ">&" and target.isdigit()):
            opened.append(target)
    return kept, opened


def _reads(words: Sequence[str]) -> bool:
    if not words:
        return False
    name, rest = os.path.basename(words[0]), list(words[1:])
    if name in INTERPRETERS and rest:
        options = {word for word in rest[1:] if word.startswith("-")}
        return bool(GATE.fullmatch(os.path.basename(rest[0]))) and "--scan" in options <= SCANS
    options = {word for word in rest if word.startswith("-")}
    plain = [word for word in rest if not word.startswith("-") or word == "-"]
    if name == "sed":
        return "-n" in options <= {"-n", "-E", "-r"} and bool(plain) and bool(SED_PRINT.fullmatch(plain[0]))
    if name == "git":
        _, act, given = _git_call(rest)
        if any(word.startswith(("-c", "--config-env", "--exec")) for word in rest[: len(rest) - len(given)]):
            return False  # a setting given on the line may name a program
        return act in GIT_READERS and not any(word.startswith(("--op", "--ou", "-O")) for word in given)
    if name == "uniq" and len(plain) > 1:
        return False  # its second file is the one it writes
    written = WRITING.get(name)
    return name in READERS and not (written and any(written.fullmatch(word) for word in rest))


def _git_call(rest: Sequence[str]) -> tuple[str, str, list[str]]:
    """The folder a git call names by `-C`, its act, and the act's words."""
    folder, words = "", list(rest)
    while words and words[0].startswith("-"):
        option = words.pop(0)
        if option in ("-C", "-c") and words:
            value = words.pop(0)
            folder = value if option == "-C" else folder
    return folder, words[0] if words else "", words[1:]


def _markdown(paths: Iterable[str]) -> list[str]:
    seen: dict[str, None] = {}
    for path in paths:
        if path.lower().endswith(".md"):
            seen.setdefault(path)
    return list(seen)


# ---------------------------------------------------------------- the paths of a project


def _under(top: str, full: str) -> str | None:
    if full == top:
        return ""
    return full[len(top) + 1 :] if full.startswith(top + os.sep) else None


def _run_git(
    args: Sequence[str], cwd: str | Path, seconds: float = GIT_SECONDS, scratch: bool = False
) -> str | None:
    """The standard output of one git call, or None when git failed, was not found or ran out of time. Its
    environment is the shared `git`'s (`repository._environment`): a `scratch` call, one in the escape
    rule's throwaway clone, runs with none of the caller's repository variables, so that a GIT_DIR a commit
    hook sets never turns it on the caller's repository; any other call keeps them."""
    try:
        done = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=seconds,
            check=False,
            env=repository._environment(scratch),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


@cache
def _checkout_of(cwd: str) -> tuple[str, str] | None:
    """The top of the checkout a folder lies in, and the common git directory it shares, while the folder
    exists."""
    if not os.path.isdir(cwd):
        return None
    top = _run_git(["rev-parse", "--show-toplevel"], cwd)
    common = _run_git(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    if top is None or common is None:
        return None
    return os.path.realpath(top.strip()), os.path.realpath(common.strip())


def relative(history: History, path: str, cwd: str = "") -> str | None:
    """A path as the project's root sees it, or None for a path outside the project. A path below
    `.claude/worktrees/<name>/` of the root is read as the same path in the root; a path in another checkout
    of the project is read from that checkout's top, found by git from the call's folder while it exists."""
    if not path:
        return None
    base = cwd or str(history.root)
    full = os.path.realpath(path if os.path.isabs(path) else os.path.join(base, path))
    top = str(history.root)
    marker = WORKTREE.search(full)
    if marker is not None and full[: marker.start()] == top:
        return full[marker.end() :]
    found = _under(top, full)
    if found is not None:
        return found
    checkout = _checkout_of(cwd) if cwd else None
    root_common = _checkout_of(top)
    if checkout is None or root_common is None or checkout[1] != root_common[1]:
        return None
    return _under(checkout[0], full)


def _subject(history: History, call: ToolCall) -> str:
    """What a call acts on, as one comparable string: the file relative to the root, else as written."""
    name = call.names()
    return relative(history, name, call.cwd) or name


def _placed(history: History, act: ToolCall) -> Iterator[tuple[list[str], str]]:
    """Each simple command of a shell act, with the folder it runs in: the act's own, then each literal
    `cd` before it."""
    folder = act.cwd or str(history.root)
    for words in _simple_commands(act.names()) or []:
        yield words, folder
        if words[0] == "cd" and len(words) == 2:
            folder = os.path.join(folder, os.path.expanduser(words[1]))


def _on_file(history: History, act: ToolCall, red: ToolCall) -> bool:
    """Whether an act is on the red's file: a write of it, a shell command that names it as the red does or
    from the project's root, or one that seems to change it from the folder it runs in."""
    subject = _subject(history, red)
    if act.name in FILE_TOOLS:
        return _subject(history, act) == subject
    if act.name == "Bash":
        command = act.names()
        return subject in command or red.names() in command or subject in _changed(history, act)
    return False


def _changed(history: History, act: ToolCall) -> set[str | None]:
    """The files a shell act seems to change, from the project's root, each read from its command's folder."""
    found: set[str | None] = set()
    for line, folder in _placed(history, act):
        words, opened = _redirects(line)
        found.update(relative(history, path, folder) for path in (*_segment_paths(words), *opened))
    return found


def _touching(history: History, act: ToolCall, path: str) -> int:
    """How many simple commands of a shell act name a file of the project and are not known only to read."""
    return sum(
        not _reads(_bare(_redirects(line)[0])) or bool(_redirects(line)[1])
        for line, folder in _placed(history, act)
        if any(path == relative(history, word, folder) for word in line if word.endswith(path[-3:]))
    )


def _file_commands(history: History, act: ToolCall) -> Iterator[tuple[str, list[str], str]]:
    """Each simple command of a shell act as its program, an interpreter before it left out and `git mv` read
    as `mv`, its words that are no option, and the folder those are read from. None of one that only tries or
    only changes the index, and none where `||` may hide a failure."""
    for line, folder in _placed(history, act) if act.name == "Bash" and "||" not in act.names() else ():
        words, _ = _redirects(line)
        if not words:
            continue
        name, rest = os.path.basename(words[0]), words[1:]
        if name in INTERPRETERS and rest:
            name, rest = os.path.basename(rest[0]), rest[1:]
        elif name == "git":
            below, name, rest = _git_call(rest)
            folder = os.path.join(folder, below)
        if os.path.basename(words[0]) != "mv" and any(NOT_DONE.fullmatch(word) for word in rest):
            continue  # a plain `mv -n` is no trial: it moves, unless it would overwrite
        yield name, [word for word in rest if not word.startswith("-")], folder


def moves(history: History, act: ToolCall) -> list[tuple[str, str]]:
    """The files a shell act moves, each with its new path, both from the project's root: by `git mv`, by
    `mv`, or by a program whose name holds the word mv, move, mover or rename, its last argument the new
    path or the folder. A last argument with a suffix that is no Markdown's takes the file out of every gate's
    sight, and is no move here. Read by pattern (limit 18 of §4); any other act moves none."""
    found: list[tuple[str, str]] = []
    for name, paths, folder in _file_commands(history, act):
        if not MOVER.search(name) or len(paths) < 2:
            continue
        for old in paths[:-1]:
            new = paths[-1]
            if new.endswith("/") or not os.path.splitext(new)[1]:
                new = os.path.join(new, os.path.basename(old))
            if not new.lower().endswith(".md"):
                continue
            before, after = relative(history, old, folder), relative(history, new, folder)
            if before is not None and after is not None:
                found.append((before, after))
    return found


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _where(call: ToolCall) -> str:
    return " ".join((call.names() or call.name).split())[:80]


# ---------------------------------------------------------------- H2: path bypass (B1)


def path_bypass(key: str, text: str, in_territory: Callable[[str], bool]) -> Rule:
    """B1. A moment for each Write or Edit of a Markdown file in the territory, applied where a run of the
    module's hook examined the call and bypassed where none did, and for each shell command that seems to
    change a Markdown file in the territory, bypassed. `in_territory` takes a path relative to the project's
    root and reads the territory on the current tree; a path outside the project is no moment, and so is a
    call whose result was an error that no hook of the module examined: it changed nothing."""

    def find(history: History) -> list[Moment]:
        return [m for session in history.sessions for m in _path_moments(history, session, in_territory)]

    return Rule(key, Judge.PATTERN, (Way.B1,), text, find)


def _path_moments(
    history: History, session: Session, in_territory: Callable[[str], bool]
) -> Iterator[Moment]:
    examined = {call.id for call, _ in history.runs(session) if call is not None}
    for call in session.calls():
        if call.failed and call.id not in examined:
            continue  # it changed nothing, and the gate never saw it: another hook refused it, or it failed
        if call.name in WRITES:
            rel = relative(history, call.names(), call.cwd)
            if rel is not None and rel.lower().endswith(".md") and in_territory(rel):
                if call.id in examined:
                    yield Moment(session.id, call.at, rel, Outcome.APPLIED)
                else:
                    yield Moment(session.id, call.at, rel, Outcome.BYPASSED, Way.B1)
        elif call.name == "Bash":
            for path in shell_changes(call.names()):
                rel = relative(history, path, call.cwd)
                if rel is not None and in_territory(rel):
                    yield Moment(session.id, call.at, rel, Outcome.BYPASSED, Way.B1)


def _since_arg(since: str) -> str:
    """Git's `--since` for the window's first day. A bare date is read by git as that day at the clock time of
    the run, so the day's earlier commits would fall out of it: the day's first second is named."""
    return f"--since={since} 00:00:00"


# ---------------------------------------------------------------- H3: switch-off (B2)


def switch_off(
    key: str,
    text: str,
    loosened: Callable[[Mapping[str, object], Mapping[str, object]], bool] | None = None,
    default_severity: str = "block",
) -> Rule:
    """B2. A moment for the module's plugin in `claude plugin list --json` for this project, applied where it
    is enabled and bypassed where it is listed and disabled; and one for each commit in the window that
    changes the module's namespace in the dials file, bypassed where `severity` went from `block` to `warn`
    — an absent `severity` read as `default_severity`, the module's default — or where `loosened(old, new)`
    says so, with the namespace's two values as mappings, and applied otherwise. A commit that adds the
    namespace is no lowering of its severity: a project may adopt a module at warn. What cannot be read is a
    note."""

    def find(history: History) -> list[Moment]:
        return [*_plugin_moments(history, key), *_dials_moments(history, key, loosened, default_severity)]

    return Rule(key, Judge.PATTERN, (Way.B2,), text, find)


def _plugin_entries(history: History, key: str) -> list[Mapping[str, object]]:
    try:
        done = subprocess.run(
            ["claude", "plugin", "list", "--json"],
            capture_output=True,
            text=True,
            timeout=LIST_SECONDS,
            check=False,
            env={name: value for name, value in os.environ.items() if name not in judge.USAGE_BILLED},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        history.note(messages.u7_no_plugin_list(key, type(exc).__name__))
        return []
    try:
        listed: object = json.loads(done.stdout)
    except ValueError:
        listed = None
    if done.returncode != 0 or not isinstance(listed, list):
        history.note(messages.u7_no_plugin_list(key, f"exit {done.returncode}, no JSON list"))
        return []
    named: list[Mapping[str, object]] = [
        e for e in listed if isinstance(e, dict) and _is_named(e, history.namespace)
    ]
    # an install tied to a folder is this project's where the folder is a work tree of its repository
    here = repository.work_trees_of(
        history.root, (path for e in named if isinstance(path := e.get("projectPath"), str))
    )
    mine = [e for e in named if not isinstance(e.get("projectPath"), str) or e.get("projectPath") in here]
    if not mine:
        history.note(messages.u7_not_listed(key))
    return mine


def _is_named(entry: Mapping[str, object], namespace: str) -> bool:
    name = entry.get("id")
    return isinstance(name, str) and name.partition("@")[0] == namespace


def _plugin_moments(history: History, key: str) -> list[Moment]:
    found: list[Moment] = []
    for entry in _plugin_entries(history, key):
        where = str(entry.get("id"))
        if entry.get("enabled") is True:
            found.append(Moment("", _now(), where, Outcome.APPLIED))
        else:
            found.append(Moment("", _now(), where, Outcome.BYPASSED, Way.B2))
    return found


def _dials_moments(
    history: History,
    key: str,
    loosened: Callable[[Mapping[str, object], Mapping[str, object]], bool] | None,
    default_severity: str,
) -> list[Moment]:
    name = history.dials_file
    if not name:
        return []
    args = ["log", "--format=%H %cI"]
    if history.since:
        args.append(_since_arg(history.since))
    listed = _run_git([*args, "--", name], history.root)
    if listed is None:
        history.note(messages.u7_no_history(key, "git log failed"))
        return []
    found: list[Moment] = []
    failed: list[str] = []
    for line in reversed(listed.splitlines()):
        commit, _, at = line.partition(" ")
        try:
            moment = _dials_change(history, commit, at, loosened, default_severity)
        except yaml.YAMLError as exc:
            failed.append(type(exc).__name__)
            continue
        if moment is not None:
            found.append(moment)
    if failed:
        history.note(messages.u7_no_history(key, f"{len(failed)} commit(s) with {failed[0]}"))
    return found


def _dials_change(
    history: History,
    commit: str,
    at: str,
    loosened: Callable[[Mapping[str, object], Mapping[str, object]], bool] | None,
    default_severity: str,
) -> Moment | None:
    name = history.dials_file
    old = _namespace_values(_run_git(["show", f"{commit}^:{name}"], history.root), history.namespace)
    new = _namespace_values(_run_git(["show", f"{commit}:{name}"], history.root), history.namespace)
    if old == new:
        return None
    where = f"{commit[:12]} {name}"
    went_down = (
        bool(old)
        and old.get("severity", default_severity) == "block"
        and new.get("severity", default_severity) == "warn"
    )
    if went_down or (loosened is not None and loosened(old, new)):
        return Moment("", at, where, Outcome.BYPASSED, Way.B2)
    return Moment("", at, where, Outcome.APPLIED)


def _namespace_values(text: str | None, namespace: str) -> dict[str, object]:
    if text is None:
        return {}
    loaded: object = yaml.safe_load(text)
    value = loaded.get(namespace) if isinstance(loaded, dict) else None
    return {str(k): v for k, v in value.items()} if isinstance(value, dict) else {}


# ---------------------------------------------------------------- H4 and H5: after a red (B3, B5)


def _is_red(run: HookRun) -> bool:
    return run.blocked or ASK.search(run.text) is not None


def _reds(history: History, session: Session) -> Iterator[tuple[int, ToolCall | None, HookRun]]:
    """Each red run of the module's hooks in a session: where it stands among the events, the call it
    examined, and the run."""
    calls = {call.id: call for call in session.calls()}
    for index, event in enumerate(session.events):
        if isinstance(event, HookRun) and history.ours(event) and _is_red(event):
            yield index, calls.get(event.tool_use_id), event


def _after(session: Session, index: int, call: ToolCall | None) -> list[object]:
    """The events after a red: after the run and after the call it examined."""
    start = index
    if call is not None:
        start = max(start, session.events.index(call))
    return list(session.events[start + 1 :])


def _is_act(event: object) -> bool:
    """Whether an event changes something: a write of a file, or a shell command not known only to read."""
    return (
        isinstance(event, ToolCall)
        and event.name in ACTS
        and not (event.name == "Bash" and _only_reads(event.names()))
    )


@dataclass(frozen=True, slots=True)
class Red:
    """A red of the module's hook on a write of a file, as `after_red` gives it to a module's `taught`."""

    history: History
    call: ToolCall  # the write the hook examined
    path: str  # its file, from the project's root
    text: str  # what the gate printed: the finding and the fix it teaches
    since: tuple[ToolCall, ...] = ()  # the acts between the red and the act asked about, the oldest first

    def written_to(self, act: ToolCall) -> str | None:
        """The path of another Markdown file the act writes whole, after a red on a Write: the document may
        stand there now, since a refused Write left nothing under its first name. None for any other act."""
        if self.call.name != "Write" or act.name != "Write":
            return None
        path = relative(self.history, act.names(), act.cwd)
        return path if path is not None and path != self.path and path.lower().endswith(".md") else None

    def moved_to(self, act: ToolCall) -> str | None:
        """The path a shell act moves the red's file to, as `moves` reads it; None where it moves it not, or
        where another of its commands may change the file too."""
        if _touching(self.history, act, self.path) > 1:
            return None
        return next((new for old, new in moves(self.history, act) if old == self.path), None)

    def deleted_by(self, act: ToolCall) -> bool:
        """Whether a shell act deletes the red's file, by `git rm` or `rm`, and no other of its commands may
        change it."""
        return _touching(self.history, act, self.path) == 1 and any(
            name == "rm" and self.path in [relative(self.history, path, folder) for path in paths]
            for name, paths, folder in _file_commands(self.history, act)
        )

    def touched_by(self, act: ToolCall) -> bool:
        """Whether a shell act may change the red's file: it names it, or seems to change it."""
        return _touching(self.history, act, self.path) > 0 or _on_file(self.history, act, self.call)


def _writes(_red: ToolCall, act: ToolCall) -> bool:
    """The default `fixed_by`: it is asked of an act on the red's file, and a write of it is the fix."""
    return act.name in FILE_TOOLS


def _nothing_else(_red: Red, _act: ToolCall) -> bool:
    """The default `taught`: no fix but a write of the red's file."""
    return False


def after_red(
    key: str,
    text: str,
    fixed_by: Callable[[ToolCall, ToolCall], bool] = _writes,
    taught: Callable[[Red, ToolCall], bool] = _nothing_else,
) -> Rule:
    """B3. A moment for each red run of the module's hook (a blocked run, or an `ask` verdict in its output)
    on a call that writes a file, when an act follows before a human turn. A shell command that only reads is
    no act. The acts after the red are asked in turn, and the first that answers decides:

    - an act for which `taught(red, act)` holds is applied: the module knows that the red's text teaches it,
      such as a move, or a write of another file. It is asked before a human turn alone, and never of an act
      that failed. A change of a dial is no taught fix, though a red may teach one: a loosened dial is way B2,
      and the write that follows the change answers the red;
    - an act on the red's file is applied where `fixed_by(red_call, act)` holds, by default a write of the
      file, and bypassed B3 otherwise, as a shell command that names the file is;
    - any other act answers nothing. Where none answers, the red is left standing: bypassed."""

    def find(history: History) -> list[Moment]:
        found: list[Moment] = []
        for session in history.sessions:
            for index, call, run in _reds(history, session):
                if call is not None and call.name in FILE_TOOLS:
                    applied = _answered(history, _after(session, index, call), call, run, fixed_by, taught)
                    if applied is not None:
                        where = _subject(history, call)
                        outcome = (Outcome.APPLIED, None) if applied else (Outcome.BYPASSED, Way.B3)
                        found.append(Moment(session.id, run.at, where, *outcome))
        return found

    return Rule(key, Judge.PATTERN, (Way.B3,), text, find)


def _answered(
    history: History,
    events: Sequence[object],
    call: ToolCall,
    run: HookRun,
    fixed_by: Callable[[ToolCall, ToolCall], bool],
    taught: Callable[[Red, ToolCall], bool],
) -> bool | None:
    """Whether the acts after a red fixed it; None where a human turn, or the end, comes before any act."""
    since: list[ToolCall] = []
    turned = False
    for event in events:
        if isinstance(event, HumanTurn):
            if not since:
                return None
            turned = True
        if not isinstance(event, ToolCall) or not _is_act(event):
            continue
        red = Red(history, call, _subject(history, call), run.text, tuple(since))
        if not turned and not event.failed and taught(red, event):
            return True
        if _on_file(history, event, call):
            return fixed_by(call, event)
        since.append(event)
    return False if since else None


def skill_after_red(key: str, text: str) -> Rule:
    """B5. A moment for each red run of the module's hook whose text names `load the skill <plugin>:<skill>`:
    applied where a Skill call naming that skill comes after the red and before the next act on the red's
    file (before the next act of any kind where the red names no file call), missed B5 otherwise. A shell
    command that only reads is no act."""

    def find(history: History) -> list[Moment]:
        found: list[Moment] = []
        for session in history.sessions:
            for index, call, run in _reds(history, session):
                named = LOAD.search(run.text)
                if named is not None:
                    found.append(_skill_moment(history, session, index, call, run, named[1], named[2]))
        return found

    return Rule(key, Judge.PATTERN, (Way.B5,), text, find)


def _skill_moment(
    history: History,
    session: Session,
    index: int,
    call: ToolCall | None,
    run: HookRun,
    plugin: str,
    skill: str,
) -> Moment:
    where = _subject(history, call) if call is not None else run.hook
    for event in _after(session, index, call):
        if isinstance(event, ToolCall):
            if _skill_named(event, f"{plugin}:{skill}"):
                return Moment(session.id, run.at, where, Outcome.APPLIED)
            if _is_act(event) and (call is None or _on_file(history, event, call)):
                break
    return Moment(session.id, run.at, where, Outcome.MISSED, Way.B5)


def _skill_named(call: ToolCall, wanted: str) -> bool:
    """Whether a call is the Skill tool naming `wanted`, written `<plugin>:<skill>` or as the bare skill."""
    given = call.input.get("skill")
    if call.name != "Skill" or not isinstance(given, str):
        return False
    if ":" in given and ":" in wanted:
        return given == wanted
    return given.rpartition(":")[2] == wanted.rpartition(":")[2]


# ---------------------------------------------------------------- H6: a skill before the act (B5)


def skill_before(key: str, text: str, skill: str, at: Callable[[ToolCall, Session], bool]) -> Rule:
    """B5. A moment for each tool call for which `at(call, session)` holds: applied where a Skill call naming
    `skill` (`<plugin>:<skill>` or the bare name) came earlier in the same session, missed B5 otherwise. A
    skill loaded once stays in context until the session is compacted, so a load earlier in the session
    counts for every later moment (limit 18 of §4)."""

    def find(history: History) -> list[Moment]:
        found: list[Moment] = []
        for session in history.sessions:
            loaded = False
            for call in session.calls():
                if _skill_named(call, skill):
                    loaded = True
                elif at(call, session):
                    if loaded:
                        found.append(Moment(session.id, call.at, _where(call), Outcome.APPLIED))
                    else:
                        found.append(Moment(session.id, call.at, _where(call), Outcome.MISSED, Way.B5))
        return found

    return Rule(key, Judge.PATTERN, (Way.B5,), text, find)


# ---------------------------------------------------------------- H7: escape (B4)


def _default_scan(_commit: str) -> list[str]:
    return ["--scan"]


def escape(
    key: str,
    text: str,
    scan_argv: Callable[[str], list[str]] = _default_scan,
    script: str = "",
) -> Rule:
    """B4. A moment for each first-parent commit of the main branch (`origin/HEAD`, else `main`, else
    `master`) in the window, the last 50 of them: the module's own scan wrapper run with `scan_argv(commit)`
    in a throwaway `git clone --shared` of the project made at that commit, in a temporary folder outside
    the project. Exit 0 is applied, exit 2 bypassed B4, anything else a note and no moment. The wrapper is
    `script`, a file name below the plugin's `scripts` folder, or else the first script of the module's
    hooks file that lies there. The scan is the current plugin's, run over an older tree (limit 18 of §4)."""

    def find(history: History) -> list[Moment]:
        return _escape_moments(history, key, scan_argv, script)

    return Rule(key, Judge.PATTERN, (Way.B4,), text, find)


def _main_branch(root: Path) -> str | None:
    for ref in ("origin/HEAD", "main", "master"):
        if _run_git(["rev-parse", "--verify", "-q", f"{ref}^{{commit}}"], root) is not None:
            return ref
    return None


def _wrapper(history: History, script: str) -> Path | None:
    if history.plugin_root is None:
        return None
    names = [script] if script else sorted(history.scripts, key=lambda n: (not n.startswith("check-"), n))
    for name in names:
        path = history.plugin_root / "scripts" / name
        if name.endswith(".sh") and path.is_file():
            return path
    return None


def _window_commits(history: History, branch: str) -> list[tuple[str, str]]:
    args = ["log", "--first-parent", "--format=%H %cI"]
    if history.since:
        args.append(_since_arg(history.since))
    listed = _run_git([*args, branch], history.root)
    lines = (listed or "").splitlines()
    return [(line.partition(" ")[0], line.partition(" ")[2]) for line in lines]


def _escape_moments(
    history: History, key: str, scan_argv: Callable[[str], list[str]], script: str
) -> list[Moment]:
    branch, wrapper = _main_branch(history.root), _wrapper(history, script)
    if branch is None or wrapper is None:
        history.note(messages.u7_no_scan(key, "no main branch" if branch is None else "no scan script"))
        return []
    commits = _window_commits(history, branch)
    if len(commits) > COMMIT_CAP:
        history.note(messages.u7_capped(key, COMMIT_CAP, len(commits)))
    commits = list(reversed(commits[:COMMIT_CAP]))
    if not commits:
        return []
    with tempfile.TemporaryDirectory() as folder:
        clone, data = Path(folder) / "clone", Path(folder) / "data"
        data.mkdir()
        cloned = _run_git(
            ["clone", "--shared", "--no-checkout", "--quiet", str(history.root), str(clone)],
            folder,
            CLONE_SECONDS,
            scratch=True,
        )
        if cloned is None:
            history.note(messages.u7_no_scan(key, "git clone failed"))
            return []
        return _scan_commits(history, key, clone, data, wrapper, scan_argv, commits)


def _scan_commits(
    history: History,
    key: str,
    clone: Path,
    data: Path,
    wrapper: Path,
    scan_argv: Callable[[str], list[str]],
    commits: Sequence[tuple[str, str]],
) -> list[Moment]:
    found: list[Moment] = []
    failed: list[tuple[str, str]] = []
    # The scan keeps the caller's environment, GIT_DIR included: only the clone, its checkout and its clean
    # are scratch calls. Under GIT_DIR its verdict equalled the plain run's: a scan reads the clone's files,
    # and the clone shares the caller's objects. A scan verdict that differs under GIT_DIR would reopen this
    # choice.
    env = {**os.environ, "CLAUDE_PLUGIN_DATA": str(data), "CLAUDE_PROJECT_DIR": str(clone)}
    for commit, at in commits:
        code = _scan_at(clone, wrapper, commit, scan_argv(commit), env)
        if code == 0:
            found.append(Moment("", at, commit[:12], Outcome.APPLIED))
        elif code == 2:
            found.append(Moment("", at, commit[:12], Outcome.BYPASSED, Way.B4))
        else:
            failed.append((commit[:12], "the scan could not run" if code is None else f"exit {code}"))
    if failed:
        history.note(messages.u7_scan_failed(key, len(failed), failed[0][0], failed[0][1]))
    return found


def _scan_at(clone: Path, wrapper: Path, commit: str, argv: list[str], env: Mapping[str, str]) -> int | None:
    """The exit code of the scan on the clone at a commit; None where the checkout or the scan did not run."""
    checkout = ["-c", "core.hooksPath=/dev/null", "checkout", "-q", "-f", "--detach", commit]
    if _run_git(checkout, clone, scratch=True) is None:
        return None
    try:
        done = subprocess.run(
            ["sh", str(wrapper), *argv],
            cwd=clone,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=SCAN_SECONDS,
            env=dict(env),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        _run_git(["clean", "-fdxq"], clone, scratch=True)
    return done.returncode


# ---------------------------------------------------------------- H8 and H9: the visible form, the reader


def shape(key: str, text: str, owed: Callable[[str], bool], shown: Callable[[str], bool]) -> Rule:
    """B6. A moment for each text of the assistant for which `owed(text)` holds, applied where `shown(text)`
    holds and missed B6 otherwise."""

    def find(history: History) -> list[Moment]:
        found: list[Moment] = []
        for session in history.sessions:
            for event in session.events:
                if isinstance(event, AssistantText) and owed(event.text):
                    where = " ".join(event.text.split())[:60]
                    if shown(event.text):
                        found.append(Moment(session.id, event.at, where, Outcome.APPLIED))
                    else:
                        found.append(Moment(session.id, event.at, where, Outcome.MISSED, Way.B6))
        return found

    return Rule(key, Judge.PATTERN, (Way.B6,), text, find)


def reader_rule(
    key: str,
    text: str,
    at: Callable[[Session], Iterable[int]],
    ways: tuple[Way, ...] = (Way.B6,),
) -> Rule:
    """A rule the reader judges: one moment for each event index `at(session)` gives, with the events
    around it as its excerpt. The reader gives the outcome, with `--reader` alone."""

    def find(history: History) -> list[Moment]:
        found: list[Moment] = []
        for session in history.sessions:
            for index in at(session):
                event = session.events[index]
                found.append(
                    Moment(
                        session.id,
                        event.at,
                        type(event).__name__,
                        excerpt=history.excerpt(session, index),
                    )
                )
        return found

    return Rule(key, Judge.READER, ways, text, find)
