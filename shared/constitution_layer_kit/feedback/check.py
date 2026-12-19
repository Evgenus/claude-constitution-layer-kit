"""The tool ``check``: the feedback file searched for the project's own words.

Flag: ``--file <path>``; ``--help`` or ``-h`` prints the usage (K64). The words come from the repository of
the current folder, read from git with no optional lock and no pager, and nothing is written:
  - the repository's folder name, and the folder name of the main checkout where this is a worktree;
  - the first part of the path of every tracked file;
  - for each remote, its name where it is not ``origin`` or ``upstream``, and the host, each part of the
    path (without a final ``.git``) and the user name of each of its addresses;
  - every part, between the ``/``, of every local and remote branch name;
  - every author and committer name and address of the newest 5,000 commits: the whole name, each word of
    it, the whole address and its part before the ``@``.
A word shorter than 4 characters is dropped, and so is a word of ``STOP``, one whose part before its first
dot (leading dots left out) is of ``STOP``, and one that starts with ``const-``, in any letter case.

A hit is such a word found in a body of the file as a whole word, case ignored: the character before it and
the one after it are no letter, no digit, no ``_`` and no ``-``. Three shapes are hits too, wherever they
stand: a link (``http://``, ``https://`` or ``www.`` at the start of a word), an address
(``name@host.tld``), and a path (a token with a ``/`` between two parts, one that starts with a ``~`` and a
``/``, with ``./`` or with ``../``, or one that starts with ``/`` and has more after it), a token being a run
of non-space characters stripped of the
quotes, brackets and stops around it; a token that holds a link is not a path too. The lines ``write`` made,
the title, the version line and the headings, are not searched.

Each hit is one finding with the file's line number, the kind and the word, why and the fix (K61), and a
closing line counts them (K62); a file with no hit is K60. It is a gate, whose finding is deterministic and
teaches its fix. It cannot catch a secret told in other words. It could not run where the file is missing or
a folder (K63), is not one that ``write`` made (K65), the current folder is in no repository (K66), git does
not answer (K67), or the call is one it cannot use (K68).

Exit:   0 no hit; 2 a hit; 1 could not run.
Output: the green line, or the hits and the closing line, or the usage, on stdout; a could-not-run text on
        stderr.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .. import messages, repository
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN, EXIT_RED
from . import sheet, texts
from .texts import Hit

HISTORY = 5000  # the newest commits whose authors and committers are read

# The words a feedback file may hold though a repository yields them, compared in any letter case. Keep it
# short: each word here is one the check can no longer catch.
STOP: frozenset[str] = frozenset(
    word.casefold()
    for word in (
        # Names nearly every repository has, so they tell nothing of this one: the usual branches and
        # remotes, the usual top-level files and folders, the first parts of a branch name, the forges'
        # own names on their folders and merge commits, and the folders of a local remote's path.
        *("main", "master", "HEAD", "origin", "upstream", "develop", "work", "feature", "release"),
        *("docs", "tests", "test", "scripts", "README", "LICENSE", "CHANGELOG", "CONTRIBUTING", "Makefile"),
        *("gitignore", "gitattributes", "github", "gitlab", "noreply", "home", "Users"),
        # The kit's own words, which the file is written in: the nine sections, the dials file and the
        # kit's name, the platform's folders, and the folders of a plugin and of the kit. A word that starts
        # with `const-`, a module's name, is dropped apart from this list.
        *("setup", "counts", "gates", "tasks", "friction", "worked", "answers", "not-read"),
        *("constitution", "constitution.yaml", "constitution-layer-kit", "feedback"),
        *("claude", "claude-plugin", "plugin", "plugins", "skills", "hooks", "agents", "commands"),
        *("modules", "shared"),
    )
)
_KIT_PREFIX = "const-"

_BOUND_BEFORE = r"(?<![\w-])"  # no letter, digit, `_` or `-` before
_BOUND_AFTER = r"(?![\w-])"
_LINK = re.compile(_BOUND_BEFORE + r"(?:https?://|www\.)\S*", re.IGNORECASE)
_ADDRESS = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}" + _BOUND_AFTER)
_TOKEN = re.compile(r"\S+")
_PATH = re.compile(r"(?:~\/|\.\.?/).*|/.+|.*./.+")  # fullmatch of a token; `\/` is a slash
_AROUND = "\"'`()[]{}<>,;:!?*"  # stripped from a token's two ends, and a full stop from its end
_SCP = re.compile(r"(?:([^@/:]+)@)?([^/:]{2,}):(.*)")  # user@host:path, a host of more than a drive letter


class GitFailed(Exception):
    def __init__(self, command: str, detail: str) -> None:
        super().__init__(command)
        self.command = command
        self.detail = detail


@dataclass(frozen=True, order=True)
class Found:
    """One hit: where it stands, its kind's place in `Hit`, the kind and the text as the file has it."""

    line: int
    column: int
    order: int
    kind: Hit
    word: str


def _git(top: Path, args: list[str]) -> str:
    """One read of git: no optional lock, no pager, no prompt; its output as text."""
    env = {**os.environ, "LC_ALL": "C", "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat", "PAGER": "cat"}
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        done = subprocess.run(
            ["git", "--no-pager", *args], cwd=top, capture_output=True, stdin=subprocess.DEVNULL, env=env
        )
    except FileNotFoundError as exc:
        raise ConfigurationFailure(messages.c3_git_missing()) from exc
    if done.returncode != 0 and not (args[0] == "config" and done.returncode == 1):  # 1: no such key
        raise GitFailed("git " + repository.by_hand(args), repository.first_line(done.stderr))
    return done.stdout.decode("utf-8", "replace")


def _folders(top: Path) -> list[str]:
    names = [top.name]
    common = Path(_git(top, ["rev-parse", "--path-format=absolute", "--git-common-dir"]).strip())
    if common.name == ".git":
        names.append(common.parent.name)
    return names


def _top_level(top: Path) -> list[str]:
    return [path.split("/")[0] for path in _git(top, ["ls-files", "-z"]).split("\0") if path]


def _address(url: str) -> list[str]:
    """The user name, the host and each part of the path of one remote address, a final `.git` dropped."""
    user: str | None = None
    host: str | None = None
    path = url
    scp = _SCP.fullmatch(url)
    if "://" in url:
        try:
            split = urlsplit(url)
            user, host, path = split.username, split.hostname, split.path
        except ValueError:
            pass  # no address urllib can read: its parts are read as a path's
    elif scp is not None:
        user, host, path = scp.group(1), scp.group(2), scp.group(3)
    parts = [part for part in re.split(r"[/\\]", path) if part not in ("", ".", "..")]
    if parts and parts[-1].endswith(".git"):
        parts[-1] = parts[-1][: -len(".git")]
    return [word for word in (user, host, *parts) if word]


def _remotes(top: Path) -> list[str]:
    words: list[str] = []
    listed = _git(top, ["config", "-z", "--get-regexp", r"^remote\..+\.(url|pushurl)$"])
    for entry in filter(None, listed.split("\0")):
        key, _, url = entry.partition("\n")
        name = key[len("remote.") : key.rindex(".")]
        if name not in ("origin", "upstream"):
            words.append(name)
        words.extend(_address(url))
    return words


def _branches(top: Path) -> list[str]:
    words: list[str] = []
    for ref in _git(top, ["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"]).splitlines():
        name = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/")
        words.extend(part for part in name.split("/") if part)
    return words


def _authors(top: Path) -> list[str]:
    fields = "%x00".join(("%an", "%ae", "%cn", "%ce", "%aN", "%aE", "%cN", "%cE"))
    words: list[str] = []
    for line in _git(top, ["log", "--all", "-n", str(HISTORY), f"--format={fields}"]).splitlines():
        values = line.split("\0")
        for name in values[0::2]:
            words.extend([name, *name.split()])
        for address in values[1::2]:
            words.extend([address, address.partition("@")[0]])
    return words


def kept(word: str) -> bool:
    """Whether a word from git is searched for: 4 characters or more, and none of the stop list's."""
    folded = word.casefold()
    stem = folded.lstrip(".").partition(".")[0]
    return len(word) >= 4 and not folded.startswith(_KIT_PREFIX) and folded not in STOP and stem not in STOP


def project_words(top: Path) -> dict[Hit, list[str]]:
    """The words of each kind the file must not hold, read from git, each once in any letter case."""
    found = {
        Hit.REPOSITORY: _folders(top),
        Hit.TOP_LEVEL: _top_level(top),
        Hit.REMOTE: _remotes(top),
        Hit.BRANCH: _branches(top),
        Hit.AUTHOR: _authors(top),
    }
    words: dict[Hit, list[str]] = {}
    for kind, listed in found.items():
        unique = {word.casefold(): word for word in reversed(listed) if kept(word)}
        words[kind] = sorted(unique.values(), key=lambda word: (-len(word), word))
    return words


def _patterns(words: Mapping[Hit, Sequence[str]]) -> list[tuple[Hit, re.Pattern[str]]]:
    """One pattern per kind: any of its words as a whole word, the longest first, case ignored."""
    return [
        (
            kind,
            re.compile(_BOUND_BEFORE + "(?:" + "|".join(map(re.escape, listed)) + ")" + _BOUND_AFTER, re.I),
        )
        for kind, listed in words.items()
        if listed
    ]


def _token(raw: str) -> str:
    return raw.strip(_AROUND).rstrip(".").rstrip(_AROUND)


def _shapes(text: str) -> Iterator[tuple[int, Hit, str]]:
    """The links, addresses and paths of one line: where each starts, its kind and its text."""
    links = [(m.start(), m.end()) for m in _LINK.finditer(text)]
    for start, end in links:
        yield start, Hit.LINK, text[start:end]
    for found in _ADDRESS.finditer(text):
        yield found.start(), Hit.ADDRESS, found.group()
    for found in _TOKEN.finditer(text):
        token = _token(found.group())
        if any(found.start() <= start < found.end() for start, _ in links):
            continue  # a link is reported as a link alone
        if token and _PATH.fullmatch(token):
            yield found.start() + found.group().index(token), Hit.PATH, token


def search(content: str, words: Mapping[Hit, Sequence[str]], skipped: frozenset[int]) -> list[Found]:
    """Every hit of the file's lines, but those of `skipped`, in the order they stand."""
    order = {kind: n for n, kind in enumerate(Hit)}
    patterns = _patterns(words)
    hits: set[Found] = set()
    for index, text in enumerate(content.split("\n")):
        if index in skipped:
            continue
        for kind, pattern in patterns:
            hits.update(
                Found(index + 1, m.start(), order[kind], kind, m.group()) for m in pattern.finditer(text)
            )
        hits.update(Found(index + 1, start, order[kind], kind, word) for start, kind, word in _shapes(text))
    return sorted(hits)


def _run(path: str) -> int:
    if not os.path.isfile(path):
        print(texts.k63_no_file(path), file=sys.stderr)
        return EXIT_BROKEN
    top = repository.repo_root(repository.working_folder())
    if top is None:
        print(texts.k66_no_repository(), file=sys.stderr)
        return EXIT_BROKEN
    with open(path, "rb") as handle:
        content = handle.read().decode("utf-8", "replace")
    frame = sheet.parse(content)
    if frame is None:
        print(texts.k65_not_made_by_write(path), file=sys.stderr)
        return EXIT_BROKEN
    hits = search(content, project_words(top), frame.frame())
    if not hits:
        print(texts.k60_green(path))
        return EXIT_GREEN
    for hit in hits:
        print(texts.k61_hit(hit.line, hit.kind, hit.word))
    print(texts.k62_hits(len(hits)))
    return EXIT_RED


def main(argv: Sequence[str]) -> int:
    if any(argument in sheet.HELP for argument in argv):
        print(texts.k64_check_usage())
        return EXIT_GREEN
    try:
        return _run(sheet.flags("check", ("file",), argv)["file"])
    except sheet.BadCall as exc:
        print(texts.k68_check_could_not_run(str(exc)), file=sys.stderr)
    except GitFailed as exc:
        print(texts.k67_git_failed(exc.command, exc.detail), file=sys.stderr)
    except ConfigurationFailure as exc:
        print(exc.broken.render(), file=sys.stderr)
    return EXIT_BROKEN
