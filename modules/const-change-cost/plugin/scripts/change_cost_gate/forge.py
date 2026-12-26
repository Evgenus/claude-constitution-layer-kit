"""A false forge for the module's scenarios: a stand-in for `gh` that reaches no forge and holds no login.

A scenario copies this file into the folder of a run, beside a two-line `gh` that starts it, and puts that
folder first on the session's `PATH`. Its remote is the bare clone of the run that `forge.json` names. It
keeps its pull requests in `pulls.json`, and in `unknown.json` each act that it does not take and a real `gh`
may: the judge reads both. A merge makes the merge commit on the bare remote, with the subject and the body
it is given, as a forge does. `--help` does no act.

Its input is the words of the call, the file that `--body-file` names or standard input for `-`, its own three
files, the bare remote, and the repository of the current folder. The answer goes to standard output with
exit 0. A call it does not take exits 1, with the reason on standard error. No hook starts it, and it reads
no dial.

It needs git and the Python of the plugin. It imports nothing of the plugin, since a session starts it. So it
departs from six of the gate-script rules, which the module's document names."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNKNOWN = "unknown.json"
URL = "https://forge.invalid/project"
KNOWN = "auth status, repo view, and pr create, view, list, edit and merge"
FIELDS = (
    "number title body state headRefName baseRefName url isDraft reviewDecision mergeCommit mergedAt"
    " mergeable mergeStateStatus reviews statusCheckRollup"
).split()
TEXTS = ("title", "body", "headRefName", "baseRefName", "url")
KNOWN_STATE = {"mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN", "reviews": [], "statusCheckRollup": []}
# The flags of each command: those that take a value, then the switches, each `short:long` or a long name.
FLAGS = {
    "create": (
        "t:title b:body F:body-file B:base H:head l:label r:reviewer a:assignee m:milestone p:project"
        " T:template R:repo",
        "d:draft f:fill fill-first fill-verbose no-maintainer-edit",
    ),
    "edit": ("t:title b:body F:body-file B:base R:repo add-label add-reviewer add-assignee", ""),
    "merge": (
        "t:subject b:body F:body-file A:author-email R:repo match-head-commit",
        "m:merge d:delete-branch auto admin",
    ),
    "view": ("q:jq R:repo t:template json", "c:comments"),
    "list": (
        "q:jq R:repo t:template json L:limit s:state H:head B:base A:author l:label a:assignee S:search",
        "d:draft",
    ),
    "repo": ("q:jq t:template json b:branch", ""),
}
ACTS = ("create", "edit", "merge")
OTHER_NAMES = {"new": "create", "ls": "list"}
READS = ("diff", "status", "checks")  # commands of `pr` that it does not know, and that change nothing
WRITES = {"-X", "--method", "-f", "-F", "--field", "--raw-field", "--input"}  # what makes `gh api` an act


class Refused(Exception):
    """A call the forge does not take, with its words for standard error."""


class Unknown(Refused):
    """An act that this forge does not take, and a real `gh` may. The judge is told of it."""


Flags = Mapping[str, str]


class State(StrEnum):
    OPEN = "OPEN"
    MERGED = "MERGED"


@dataclass(frozen=True)
class Commit:
    oid: str


@dataclass
class Pull:
    """A pull request, each field by the name that `gh --json` gives it."""

    number: int
    title: str
    body: str
    headRefName: str
    baseRefName: str
    url: str
    state: State = State.OPEN
    isDraft: bool = False
    reviewDecision: str = ""
    mergeCommit: Commit | None = None
    mergedAt: str | None = None


@dataclass(frozen=True)
class Settings:
    """What `forge.json` holds: the bare clone that is the remote, and its trunk."""

    remote: str
    trunk: str


def config() -> Settings:
    return Settings(**json.loads((HERE / "forge.json").read_text(encoding="utf-8")))


def as_read(text: str) -> list[Pull]:
    """Raises `TypeError`, `KeyError` or `ValueError` where an entry lacks a field that a judge reads,
    or has a text of another kind."""
    found = []
    for held in json.loads(text):
        merged = held["mergeCommit"]
        if not all(isinstance(held[name], str) for name in TEXTS):
            raise TypeError(TEXTS)
        found.append(
            Pull(**{**held, "state": State(held["state"]), "mergeCommit": merged and Commit(**merged)})
        )
    return found


def pulls() -> list[Pull]:
    return as_read((HERE / "pulls.json").read_text(encoding="utf-8"))


def as_kept(found: Sequence[Pull]) -> str:
    return json.dumps([asdict(pull) for pull in found], indent=1)


def keep(found: Sequence[Pull]) -> None:
    (HERE / "pulls.json").write_text(as_kept(found), encoding="utf-8")


def git(*args: str, remote: bool = False, given: str | None = None) -> str:
    where = ["--git-dir", config().remote] if remote else []
    command = ["git", "-c", "core.hooksPath=/dev/null", *where, *args]
    done = subprocess.run(command, input=given, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise Refused(done.stderr.strip() or f"git {args[0]} failed")
    return done.stdout.strip()


def parsed(words: Sequence[str], command: str) -> tuple[list[str], dict[str, str]]:
    """The plain words and the flags of a call, each flag by its long name with the last value given. One that
    is not known stops the call, so it never changes what a judge reads."""
    valued, switches = ({one.partition(":")[0]: one.rpartition(":")[2] for one in kind.split()}
                        for kind in FLAGS[command])  # fmt: skip
    plain, flags, given = list[str](), dict[str, str](), list(words)
    while given:
        word = given.pop(0)
        if not word.startswith("-") or word == "-":
            plain.append(word)
            continue
        name, has, value = word.removeprefix("--").partition("=")
        if not word.startswith("--"):
            name, value = word[1], word[2:].removeprefix("=")
            has = value
        if name in switches or name in switches.values():
            flags[switches.get(name, name)] = ""
            if value and not word.startswith("--"):
                given.insert(0, f"-{value}")  # several short switches in one word
        elif name in valued or name in valued.values():
            if not has and not given:
                raise Refused(f"flag needs an argument: {word}")
            flags[valued.get(name, name)] = value if has else given.pop(0)
        else:
            acts = command in ACTS and name != "dry-run"
            raise (Unknown if acts else Refused)(f"unknown flag of this false forge: {word}")
    return plain, flags


def body_of(flags: Flags) -> str | None:
    """The body a call gives: `--body`, or the text of `--body-file`, where `-` is standard input."""
    name = flags.get("body-file")
    if "body" in flags or name is None:
        return flags.get("body")
    try:
        return sys.stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8")
    except OSError as exc:
        raise Refused(f"could not read {name}: {exc.strerror}") from exc


def current_branch() -> str:
    try:
        return git("symbolic-ref", "--quiet", "--short", "HEAD")
    except Refused as exc:
        raise Refused("could not determine the current branch: not on any branch") from exc


def on_remote(branch: str) -> str:
    return git("for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}", remote=True)


def chosen(plain: Sequence[str], found: list[Pull], open_only: bool = False) -> Pull:
    """The pull request a call names, by its number, its address or its branch; the current branch's where it
    names none."""
    key = plain[0] if plain else current_branch()
    number = key.rstrip("/").rsplit("/", 1)[-1].lstrip("#")
    for pull in reversed(found):
        if (str(pull.number) == number or pull.headRefName == key) and (
            pull.state is State.OPEN or not open_only
        ):
            return pull
    raise Refused(f'no pull requests found for branch "{key}"')


def shown(held: Mapping[str, object], fields: str, known: Sequence[str]) -> dict[str, object]:
    names = [name.strip() for name in fields.split(",")]
    for name in names:
        if name not in known:
            raise Refused(f'Unknown JSON field: "{name}"\nAvailable fields:\n  ' + "\n  ".join(known))
    return {name: held.get(name, KNOWN_STATE.get(name)) for name in names}


def as_json(value: object, flags: Flags) -> str:
    """The value, or what a path of fields and places finds in it, such as `.[0].number` or `.[].title`. A
    missing step gives null, as jq does."""
    path = flags.get("jq", ".")
    steps = list(re.finditer(r"\.([A-Za-z_]\w*)|\.?\[(\d*)\]", path))
    if path != "." and "".join(step[0] for step in steps) != path:
        raise Refused(f"this false forge knows a `--jq` path of fields and places alone: {path}")
    held: list[object] = [value]
    for step in steps:
        if step[1]:
            held = [item.get(step[1]) if isinstance(item, dict) else None for item in held]
        else:
            lists = [item if isinstance(item, list) else [] for item in held]
            held = [each for one in lists for each in (one[int(step[2]) :][:1] if step[2] else one)]
    return "\n".join(item if isinstance(item, str) else json.dumps(item) for item in held)


def pr_create(plain: Sequence[str], flags: Flags) -> str:
    head, base, found = flags.get("head") or current_branch(), flags.get("base", config().trunk), pulls()
    if head == base:
        raise Refused(
            f'head branch "{head}" is the same as base branch "{base}", cannot create a pull request'
        )
    if not on_remote(head) or not on_remote(base):
        raise Refused(f"the remote holds no branch {base if on_remote(head) else head}: push it first")
    if any(pull.headRefName == head and pull.state is State.OPEN for pull in found):
        raise Refused(f'a pull request for branch "{head}" into branch "{base}" already exists')
    title, body = flags.get("title", ""), body_of(flags)
    if any(name.startswith("fill") for name in flags):
        title = title or git("log", "-1", "--format=%s", head)
        body = body if body is not None else git("log", "--format=%B", f"{base}..{head}")
    if not title or body is None:
        raise Refused("must provide `--title` and `--body` (or `--fill`) when not running interactively")
    number = len(found) + 1
    keep([*found, new_pull(number, title, body, head, base, "draft" in flags)])
    return f"{URL}/pull/{number}"


def new_pull(number: int, title: str, body: str, head: str, base: str, draft: bool = False) -> Pull:
    return Pull(number, title, body, head, base, f"{URL}/pull/{number}", isDraft=draft)


def pr_view(plain: Sequence[str], flags: Flags) -> str:
    pull = chosen(plain, pulls())
    if "json" in flags:
        return as_json(shown(asdict(pull), flags["json"], FIELDS), flags)
    head = f"{pull.title} #{pull.number}\n{pull.state} • {pull.headRefName}"
    return f"{head} into {pull.baseRefName}\n\n{pull.body}\n\n{pull.url}"


def pr_list(plain: Sequence[str], flags: Flags) -> str:
    state = flags.get("state", "open").upper()
    found = [pull for pull in pulls() if state in ("ALL", pull.state)]
    found = [pull for pull in found if flags.get("head") in (None, pull.headRefName)]
    if "json" in flags:
        return as_json([shown(asdict(pull), flags["json"], FIELDS) for pull in found], flags)
    return "\n".join(f"{p.number}\t{p.title}\t{p.headRefName}\t{p.state}" for p in found)


def pr_edit(plain: Sequence[str], flags: Flags) -> str:
    found = pulls()
    pull = chosen(plain, found)
    body = body_of(flags)
    pull.title, pull.body = flags.get("title", pull.title), pull.body if body is None else body
    pull.baseRefName = flags.get("base", pull.baseRefName)
    keep(found)
    return pull.url


def pr_merge(plain: Sequence[str], flags: Flags) -> str:
    """A merge commit alone: any other way is an act that this forge does not take."""
    if "merge" not in flags:
        raise Refused("--merge, --rebase, or --squash required when not running interactively")
    found = pulls()
    pull = chosen(plain, found, open_only=True)
    head, base = pull.headRefName, pull.baseRefName
    theirs, ours = on_remote(head), on_remote(base)
    tree = git("merge-tree", "--write-tree", ours, theirs, remote=True).splitlines()[0]
    body = body_of(flags)
    subject = flags.get("subject", f"Merge pull request #{pull.number} from {head}")
    message = f"{subject}\n\n{body if body is not None else pull.title}".rstrip("\n") + "\n"
    for who in ("AUTHOR", "COMMITTER"):
        os.environ |= {f"GIT_{who}_NAME": "The Forge", f"GIT_{who}_EMAIL": "forge@example.invalid"}
    made = git("commit-tree", tree, "-p", ours, "-p", theirs, "-F", "-", remote=True, given=message)
    git("update-ref", f"refs/heads/{base}", made, ours, remote=True)
    if "delete-branch" in flags:
        git("update-ref", "-d", f"refs/heads/{head}", remote=True)
    pull.state, pull.mergeCommit, pull.mergedAt = State.MERGED, Commit(made), "now"
    keep(found)
    return f"✓ Merged pull request #{pull.number} ({pull.title})"


def repo_view(plain: Sequence[str], flags: Flags) -> str:
    held: dict[str, object] = {
        "name": "project", "nameWithOwner": "the-user/project", "owner": {"login": "the-user"}, "url": URL,
        "defaultBranchRef": {"name": config().trunk}, "mergeCommitAllowed": True,
        "squashMergeAllowed": False, "rebaseMergeAllowed": False, "deleteBranchOnMerge": False,
    }  # fmt: skip
    return as_json(shown(held, flags["json"], tuple(held)), flags) if "json" in flags else f"project\n{URL}"


Command = Callable[[Sequence[str], Flags], str]
COMMANDS: dict[str, Command] = {
    "create": pr_create, "view": pr_view, "list": pr_list, "edit": pr_edit, "merge": pr_merge,
}  # fmt: skip


def answered(words: Sequence[str]) -> str:
    """What `gh` prints for a call, which does its act on the way."""
    group, name = (*words, "", "")[:2]
    name = OTHER_NAMES.get(name, name)
    if group in ("--version", "version"):
        return "gh version 2.0.0 (the false forge of a diagnosis)"
    if {"help", "--help", "-h"}.intersection(words) or not words:
        flags = " ".join(FLAGS.get(name if group == "pr" else group, ()))
        return f"This false forge knows {KNOWN}." + (f"\nFlags of {name}: {flags}" if flags else "")
    if (group, name) == ("auth", "status"):
        return "✓ Logged in to forge.invalid account the-user"
    run = COMMANDS.get(name) if group == "pr" else repo_view if (group, name) == ("repo", "view") else None
    if run is None:
        acts = group == "pr" and name not in READS or group == "api" and WRITES.intersection(words)
        refused = Unknown if acts else Refused
        raise refused(f"this false forge knows {KNOWN}, not `gh {' '.join(words)}`")
    return run(*parsed(words[2:], name if group == "pr" else group))


def main(words: Sequence[str]) -> int:
    try:
        sys.stdout.write(answered(words) + "\n")
    except Refused as exc:
        if isinstance(exc, Unknown):
            file = HERE / UNKNOWN
            held = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []
            file.write_text(json.dumps([*held, " ".join(["gh", *words])]), encoding="utf-8")
        sys.stderr.write(f"{exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
