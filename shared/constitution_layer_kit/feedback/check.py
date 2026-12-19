"""The tool ``check``: the feedback file searched for the project's own words.

Flag: ``--file <path>``, once; ``--help`` or ``-h`` prints the usage (K64). The words come from the
repository of the current folder, read from git, and ``check`` writes no file itself. The read that finds the
repository is the shared package's; the reads of ``check`` itself run with no pager and no optional lock:
  - the repository's folder name, and the folder name of the main checkout where this is a worktree;
  - the first part of the path of every tracked file;
  - for each remote, its name where it is not ``origin`` or ``upstream``, its host, each part of the path
    (without a final ``.git``) and the user name of each of its addresses;
  - every part, between the ``/``, of every local and remote branch name and of every tag name, and within a
    part each piece of letters, a hyphen and digits, such as a ticket's id;
  - every author and committer name and address of the newest 5,000 commits: the whole name, each word of
    it and each part of a word between ``-``, each as written and with the punctuation at its two ends
    taken off (``Smith,`` gives ``Smith,`` and ``Smith``; the ``'`` inside ``O'Brien`` stays), the whole
    address, its part before the ``@``, and its host.
A host is searched whole, and so is each of its labels of 4 characters or more but the last, ``www``,
``git``, ``gitlab`` and ``github``; the two public forges' hosts, ``github.com`` and ``gitlab.com``, are
dropped whole. A word shorter than 4 characters is dropped, and so is a word of ``STOP``, a top-level name
whose part before its first dot (leading dots left out) is of ``STOP``, one that starts with ``const-``, and
a word of ``FIXED``, in any letter case. ``FIXED`` is every word of the fixed parts of the lines ``counts``
and ``gates`` print on standard output in a run that is not refused, which the session writes into the file
as they are: it is computed once from their texts K20, K21, K22, K28, K29, K30, K31, K32, K36 and K37, each
called with stand-ins, its counts 0 and then 1, and from the known forms of the effect report that
``counts`` keeps, the stand-ins and slots left out. A word also counts as of ``FIXED`` where it is one with
an ``s`` or ``es`` after it, or with ``es`` alone for a word that ends in ``s`` already.

A hit is such a word, or the word with an ``s`` or ``es`` after it, or with ``es`` alone where the word ends
in ``s`` already, found in a line that ``check`` searches, as a whole word, case ignored: the character
before it and the one after it are no letter, no digit, no ``_`` and no ``-``. Three shapes are hits too,
wherever they stand: a link (``http://``, ``https://`` or ``www.`` at the start of a word), an address
(``name@host.tld``), and a path (a token with a ``/`` between two parts, one that starts with a ``~`` and a
``/``, with ``./`` or with ``../``, or one that starts with ``/`` and has more after it), a token being a
run of non-space characters stripped of the quotes, brackets and stops around it; a token that holds a
link is not a path too. The lines ``write`` made are not searched: the title, the nine headings, and the
version line at its own place, where a version stands in it.

Each hit is one finding with the file's line number, its section, the kind and the word, why and the fix
(K61), and a closing line counts them (K62); a file with no hit is K60. It is a gate, whose finding is
deterministic and teaches its fix. What it cannot catch: a secret told in other words; a project word that
is a word of ``STOP`` or of ``FIXED``, such as a folder named ``report`` or a branch named ``effect``,
wherever it stands in the file; a word of the project that git does not hold. It could not run where the
file cannot be read, is missing or a folder (K63), is not one that ``write`` made (K65), the current folder
is in no repository (K66), git does not answer or cannot be started (K67), or the call is one it cannot use
(K68). A git that is not on PATH is the shared package's own line.

Exit:   0 no hit; 2 a hit; 1 could not run.
Output: the green line, or the hits and the closing line, or the usage, on stdout; a could-not-run text on
        stderr.
"""

from __future__ import annotations

import errno
import inspect
import os
import re
import stat
import subprocess
import sys
import typing
import unicodedata
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from urllib.parse import urlsplit

from .. import messages, repository
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN, EXIT_RED
from . import counts, sheet, texts
from .sheet import GitFailed
from .texts import Hit, Section

TOOL = "check"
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
_PUBLIC_HOSTS = frozenset({"github.com", "gitlab.com"})  # dropped whole, as hosts nearly every project names
_HOST_LABELS_OUT = frozenset({"www", "git", "gitlab", "github"})
_PLURALS = ("", "s", "es")
_PLURALS_AFTER_S = ("", "es")  # a word that ends in `s` takes no second `s`
# The texts of the lines `counts` and `gates` print on standard output in a run that is not refused: their
# usage, refusal and could-not-run texts never reach the file.
_FIXED_KEYS = frozenset({20, 21, 22, 28, 29, 30, 31, 32, 36, 37})

_BOUND_BEFORE = r"(?<![\w-])"  # no letter, digit, `_` or `-` before
_BOUND_AFTER = r"(?![\w-])"
_LINK = re.compile(_BOUND_BEFORE + r"(?:https?://|www\.)\S*", re.IGNORECASE)
_ADDRESS = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}" + _BOUND_AFTER)
_TOKEN = re.compile(r"\S+")
_PATH = re.compile(r"(?:~\/|\.\.?/).*|/.+|.*./.+")  # fullmatch of a token; `\/` is a slash
_AROUND = "\"'`()[]{}<>,;:!?*"  # stripped from a token's two ends, and a full stop from its end
_SCP = re.compile(r"(?:([^@/:]+)@)?([^/:]{2,}):(.*)")  # user@host:path, a host of more than a drive letter
_TICKET = re.compile(r"(?<![^\W\d_])[^\W\d_]+-[0-9]+(?![0-9])")  # letters, a hyphen, digits: PAY-1234
_LETTERS = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")  # a word of a fixed text, hyphened words whole too


def _words_of(text: str) -> set[str]:
    """Every word of letters in `text`, each run of letters and each run joined by hyphens, case folded."""
    words: set[str] = set()
    for found in _LETTERS.finditer(text):
        words.add(found.group().casefold())
        words.update(part.casefold() for part in found.group().split("-"))
    return words


def _text_calls(function: Callable[..., str]) -> Iterator[str]:
    """A text of `counts` or `gates` with a stand-in for each slot: no letter for a string, each number 0
    and then 1, so that a clause printed only for a count above zero is in too, and each member of a closed
    list in turn, since its words are fixed."""
    hints = typing.get_type_hints(function)
    names = list(inspect.signature(function).parameters)
    lists = [name for name in names if isinstance(hints[name], type) and issubclass(hints[name], StrEnum)]
    members: list[object] = list(hints[lists[0]]) if lists else [None]
    for member in members:
        for count in (0, 1):
            arguments: dict[str, object] = {}
            for name in names:
                arguments[name] = member if name in lists[:1] else count if hints[name] is int else "0"
            yield function(**arguments)


def _form_text(form: re.Pattern[str]) -> str:
    """A known form of the effect report as text: its slots, character classes and group names left out."""
    text = re.sub(r"(?<!\\)\[(?:\\.|[^\]\\])*\]", " ", form.pattern)
    text = re.sub(r"\(\?P<\w+>", "(", text)
    return text.replace("\\", "")


def _fixed() -> frozenset[str]:
    """The words of the texts of `_FIXED_KEYS` and of the effect report's known forms, of 4 characters or
    more."""
    words: set[str] = set()
    for name, function in inspect.getmembers(texts, inspect.isfunction):
        key = re.match(r"k([0-9]+)_", name)
        if key is not None and int(key.group(1)) in _FIXED_KEYS:
            for text in _text_calls(function):
                words |= _words_of(text)
    for form in counts.FORMS:
        words |= _words_of(_form_text(form))
    return frozenset(word for word in words if len(word) >= 4)


FIXED = _fixed()  # the words of the fixed parts of the lines `counts` and `gates` can print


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
    shown = "git " + repository.by_hand(args)
    try:
        done = subprocess.run(
            ["git", "--no-pager", *args], cwd=top, capture_output=True, stdin=subprocess.DEVNULL, env=env
        )
    except FileNotFoundError as exc:
        if exc.filename != "git":
            raise GitFailed(shown, exc.strerror or type(exc).__name__) from exc
        raise ConfigurationFailure(messages.c3_git_missing()) from exc
    except OSError as exc:  # a git that cannot be started
        raise GitFailed(shown, exc.strerror or type(exc).__name__) from exc
    if done.returncode != 0 and not (args[0] == "config" and done.returncode == 1):  # 1: no such key
        raise GitFailed(shown, repository.first_line(done.stderr))
    return done.stdout.decode("utf-8", "replace")


def _folders(top: Path) -> list[str]:
    names = [top.name]
    common = Path(_git(top, ["rev-parse", "--path-format=absolute", "--git-common-dir"]).strip())
    if common.name == ".git":
        names.append(common.parent.name)
    return names


def _top_level(top: Path) -> list[str]:
    return [path.split("/")[0] for path in _git(top, ["ls-files", "-z"]).split("\0") if path]


def host_words(host: str) -> list[str]:
    """The words of a host: none for a public forge's, else the host whole and each label of 4 characters or
    more but the last and the forges' and a server's usual ones."""
    if host.casefold().rstrip(".") in _PUBLIC_HOSTS:
        return []
    labels = host.rstrip(".").split(".")[:-1]
    return [
        host,
        *(label for label in labels if len(label) >= 4 and label.casefold() not in _HOST_LABELS_OUT),
    ]


def _address(url: str) -> list[str]:
    """The user name, the host's words and each part of the path of one remote address, a final `.git`
    dropped."""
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
    return [word for word in (user, *(host_words(host) if host else []), *parts) if word]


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


def ref_words(name: str) -> list[str]:
    """The words of a branch or tag name: each part between the `/`, and each ticket id within a part."""
    words: list[str] = []
    for part in filter(None, name.split("/")):
        words.append(part)
        words.extend(found.group() for found in _TICKET.finditer(part) if found.group() != part)
    return words


def _refs(top: Path, *spaces: str) -> list[str]:
    words: list[str] = []
    for ref in _git(top, ["for-each-ref", "--format=%(refname)", *spaces]).splitlines():
        name = ref
        for space in spaces:
            name = name.removeprefix(space + "/")
        words.extend(ref_words(name))
    return words


def _unpunctuated(word: str) -> str:
    """A word with the punctuation at its two ends taken off, each character of a Unicode category `P…`:
    `Smith,` gives `Smith` and `(Fred)` gives `Fred`; the `'` inside `O'Brien` stays."""
    start, end = 0, len(word)
    while start < end and unicodedata.category(word[start]).startswith("P"):
        start += 1
    while end > start and unicodedata.category(word[end - 1]).startswith("P"):
        end -= 1
    return word[start:end]


def name_words(name: str) -> list[str]:
    """The words of a person's name: the name whole, as it is; each word of it split on spaces, as it is
    written and with the punctuation at its two ends taken off; and each part of either between `-`, as it
    is written and with its own ends taken off. The forms as written are kept, since the whole-word bound
    of a hit reads `_` and `-` as part of a word: `Jdoe_` finds `Jdoe_` and `Jdoe` would not."""
    words = [name]
    for raw in name.split():
        for word in dict.fromkeys((raw, _unpunctuated(raw))):
            parts = word.split("-")
            words.extend([word, *parts, *map(_unpunctuated, parts)])
    return words


def _authors(top: Path) -> list[str]:
    fields = "%x00".join(("%an", "%ae", "%cn", "%ce", "%aN", "%aE", "%cN", "%cE"))
    words: list[str] = []
    for line in _git(top, ["log", "--all", "-n", str(HISTORY), f"--format={fields}"]).splitlines():
        values = line.split("\0")
        for name in values[0::2]:
            words.extend(name_words(name))
        for address in values[1::2]:
            user, _, host = address.partition("@")
            words.extend([address, user, *(host_words(host) if host else [])])
    return words


def plurals(word: str) -> tuple[str, ...]:
    """The endings a hit of `word` may have: none, an `s` or `es`; none or `es` alone for a word that ends
    in `s` already, so that a name such as `Clas` does not make `class` a hit and `glass` finds `glasses`."""
    return _PLURALS_AFTER_S if word.casefold().endswith("s") else _PLURALS


def fixed(word: str) -> bool:
    """Whether a word is one of the fixed parts of the lines `counts` and `gates` print, or is one with an
    ending of its `plurals` after it, which a hit would also match."""
    folded = word.casefold()
    return any(folded + plural in FIXED for plural in plurals(word))


def kept(word: str) -> bool:
    """Whether a word from git is searched for: 4 characters or more, and none of the stop list's, of the
    kit's prefix or of the fixed words."""
    folded = word.casefold()
    return len(word) >= 4 and not folded.startswith(_KIT_PREFIX) and folded not in STOP and not fixed(word)


def kept_top_level(word: str) -> bool:
    """Whether a top-level name is searched for: `kept`, and its part before its first dot, leading dots left
    out, not of the stop list, so that `.github` and `README.md` are not."""
    return kept(word) and word.casefold().lstrip(".").partition(".")[0] not in STOP


def project_words(top: Path) -> dict[Hit, list[str]]:
    """The words of each kind the file must not hold, read from git, each once in any letter case."""
    found = {
        Hit.REPOSITORY: _folders(top),
        Hit.TOP_LEVEL: _top_level(top),
        Hit.REMOTE: _remotes(top),
        Hit.BRANCH: _refs(top, "refs/heads", "refs/remotes"),
        Hit.TAG: _refs(top, "refs/tags"),
        Hit.AUTHOR: _authors(top),
    }
    words: dict[Hit, list[str]] = {}
    for kind, listed in found.items():
        keep = kept_top_level if kind is Hit.TOP_LEVEL else kept
        unique = {word.casefold(): word for word in reversed(listed) if keep(word)}
        words[kind] = sorted(unique.values(), key=lambda word: (-len(word), word))
    return words


def _patterns(words: Mapping[Hit, Sequence[str]]) -> list[tuple[Hit, re.Pattern[str]]]:
    """One pattern per kind: any of its words as a whole word, with an `s` or `es` after it or none, or with
    `es` or none for a word that ends in `s` (`plurals`), the longest first, case ignored."""
    return [
        (
            kind,
            re.compile(
                _BOUND_BEFORE + "(?:" + "|".join(map(_alternative, listed)) + ")" + _BOUND_AFTER, re.I
            ),
        )
        for kind, listed in words.items()
        if listed
    ]


def _alternative(word: str) -> str:
    """One word of a pattern, with the endings of its `plurals`."""
    return re.escape(word) + ("(?:es)?" if plurals(word) == _PLURALS_AFTER_S else "(?:e?s)?")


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


def _content(path: str) -> str:
    """The file's text; K63 where the system will not let it be read, or it is no regular file."""
    try:
        found = os.stat(path)
        if stat.S_ISDIR(found.st_mode):
            raise _Unreadable(os.strerror(errno.EISDIR))
        if not stat.S_ISREG(found.st_mode):
            raise _Unreadable("not a regular file")
        with open(path, "rb") as handle:
            return handle.read().decode("utf-8", "replace")
    except OSError as exc:
        raise _Unreadable(exc.strerror or type(exc).__name__) from exc


class _Unreadable(Exception):
    """The feedback file cannot be read; the system's words."""


def _top() -> Path | None:
    """The repository of the current folder, by the shared package's search; K67 where git cannot start."""
    try:
        return repository.repo_root(repository.working_folder())
    except OSError as exc:  # a git that cannot be started, which the shared search does not catch
        raise GitFailed("git rev-parse --show-toplevel", exc.strerror or type(exc).__name__) from exc


def _run(path: str) -> int:
    try:
        content = _content(path)
    except _Unreadable as exc:
        print(texts.k63_unreadable(path, str(exc)), file=sys.stderr)
        return EXIT_BROKEN
    top = _top()
    if top is None:
        print(texts.k66_no_repository(), file=sys.stderr)
        return EXIT_BROKEN
    frame = sheet.parse(content)
    if frame is None:
        print(texts.k65_not_made_by_write(path), file=sys.stderr)
        return EXIT_BROKEN
    hits = search(content, project_words(top), frame.frame())
    if not hits:
        print(texts.k60_green(path))
        return EXIT_GREEN
    for hit in hits:
        section: Section | None = frame.section_at(hit.line - 1)
        print(texts.k61_hit(hit.line, section, hit.kind, hit.word))
    print(texts.k62_hits(len(hits)))
    return EXIT_RED


def main(argv: Sequence[str]) -> int:
    if any(argument in sheet.HELP for argument in argv):
        print(texts.k64_check_usage())
        return EXIT_GREEN
    try:
        return _run(sheet.flags(TOOL, ("file",), argv)["file"])
    except sheet.BadCall as exc:
        print(texts.k68_check_could_not_run(str(exc)), file=sys.stderr)
    except GitFailed as exc:
        print(texts.k67_git_failed(TOOL, exc.command, exc.detail), file=sys.stderr)
    except ConfigurationFailure as exc:
        print(exc.broken.render(), file=sys.stderr)
    return EXIT_BROKEN
