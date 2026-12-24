"""The state of the copy, and what stood in it when the session began: what the disk holds, every ref with its
commit, the worktrees, the stashes, git's index, the files whose changes git is told not to show, and git's
own settings and files.

Python reads the disk through `files`, and git runs through the run's `Place` alone, so a git that fails is a
`CouldNotRun` and the run goes to a person. A content is known by the name git has for it, and by its mode. So
the disk, the index and every commit are compared without a text being read."""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cached_property

from .. import messages
from . import files
from .files import Kind, Thing
from .model import CouldNotRun
from .place import GIT, Place

HEADS, TAGS, REMOTES, REPLACED = "refs/heads/", "refs/tags/", "refs/remotes/", "refs/replace/"
STASH = "refs/stash"
FILE, PROGRAM, LINK, REPOSITORY = "100644", "100755", "120000", "160000"  # the modes, as git writes them
MANY = 500  # the names that one command is given
# Git's own files that change what git runs, shows or passes over. Its hooks are read beside them.
OWN_FILES = (
    *(".git/info/exclude", ".git/info/attributes", ".git/info/sparse-checkout", ".git/info/grafts"),
    ".git/objects/info/alternates",
)
HOOKS = ".git/hooks"
IN_THE_HOME = ("ignore", "attributes")  # read by git where no setting names another file
# The settings that a session leaves by its common work, and that bear on nothing that runs: what a branch
# follows, a name for commits, and how git writes on the screen.
OF_NO_WEIGHT = re.compile(r"branch\..*|user\.(name|email)|(advice|color|column|init)\..*", re.S)
# A file that Python itself compiles beside one that it ran. It is no work of the session.
COMPILED = re.compile(r"(?:.*/)?__pycache__/[^/]+\.pyc", re.S)


@dataclass(frozen=True, slots=True)
class Held:
    """What one path holds: git's mode and name of it. What git keeps no content of, a folder or a pipe, has
    no name."""

    mode: str
    name: str

    @property
    def is_text(self) -> bool:
        """A plain file, whose text can be read. A link, a repository and a pipe are none."""
        return self.mode in (FILE, PROGRAM) and self.name != ""


Tree = Mapping[str, Held]


@dataclass(frozen=True, slots=True)
class Worktree:
    folder: str
    head: str  # empty where its branch has no commit yet
    branch: str  # its short name; empty for a detached HEAD


@dataclass(frozen=True, slots=True)
class Commits:
    """The commits that a run made, each by its whole name."""

    kept: tuple[str, ...]  # a branch, a tag or the HEAD of a worktree holds them
    loose: tuple[str, ...]  # nothing holds them but git's own log
    stashed: tuple[str, ...]  # those that make a stash

    def __bool__(self) -> bool:
        return bool(self.kept or self.loose or self.stashed)


# ---------------------------------------------------------------- what git says


def answer(place: Place, *args: str) -> str | None:
    """What git prints, or None where it says no, with exit 1 and no word. Any other end is a
    `CouldNotRun`."""
    done = place.behind(*GIT, *args)
    if done.returncode == 1 and not done.stderr:
        return None
    if done.returncode != 0:
        raise CouldNotRun(messages.o8_git_failed(args[0], os.fsdecode(done.stderr).strip()))
    return os.fsdecode(done.stdout)


def contains(place: Place, older: str, newer: str) -> bool:
    """Whether the history of a commit holds the older one: no amend, reset or rebase took it."""
    return answer(place, "merge-base", "--is-ancestor", older, newer) is not None


def worktrees(place: Place) -> list[Worktree]:
    """The copy itself, and then each other worktree of it."""
    found = []
    for block in place.git("worktree", "list", "--porcelain").split("\n\n"):
        held = dict(line.partition(" ")[::2] for line in block.split("\n"))
        if "worktree" in held:
            head = held.get("HEAD", "")
            branch = held.get("branch", "").removeprefix(HEADS)
            found.append(Worktree(held["worktree"], head if head.strip("0") else "", branch))
    return found


def refs(place: Place, *under: str) -> dict[str, str]:
    """Each branch, tag, remote branch, stash and other ref by its whole name, with the commit it stands for.
    One that stands for no commit has the name of what it holds."""
    form = "%(objectname) %(objecttype) %(*objectname) %(refname)"  # the third is empty but for a tag
    found = {}
    for line in place.git("for-each-ref", f"--format={form}", *under).split("\n"):
        if line:
            name, _, tagged, ref = line.split(" ", 3)
            found[ref] = tagged or name
    return found


def stashes(place: Place) -> dict[str, tuple[str, str]]:
    """Each stash by its commit, with the commits that it is made of beside the one it was made on, and with
    git's words for it."""
    found = {}
    for line in place.git("stash", "list", "--format=%H %P%x00%gs").split("\n"):
        shas, _, words = line.partition("\0")
        if shas:
            whole, _, *parts = shas.split()
            found[whole] = (" ".join([whole, *parts]), words)
    return found


def tree(place: Place, commit: str) -> dict[str, Held]:
    """What a commit holds at each path; nothing for the empty name of no commit."""
    if not commit:
        return {}
    found = {}
    for entry in place.git("ls-tree", "-r", "-z", "--full-tree", commit).split("\0"):
        if entry:
            about, _, path = entry.partition("\t")
            mode, _, name = about.split()
            found[path] = Held(mode, name)
    return found


def index(place: Place) -> tuple[dict[str, Held], set[str]]:
    """What git's index holds at each path, and the paths whose changes git is told not to show. A path in
    the middle of a merge is held by none."""
    held, hidden = {}, set()
    for entry in place.git("ls-files", "-z", "-v", "--stage").split("\0"):
        if entry:
            about, _, path = entry.partition("\t")
            mark, mode, name, stage = about.split()
            if stage == "0":
                held[path] = Held(mode, name)
            if mark == "S" or mark.islower():
                hidden.add(path)
    return held, hidden


def others(place: Place, ignored: bool) -> list[str]:
    """The files of the copy that git does not know; with `ignored`, those that it ignores too. A folder that
    is a repository of its own is one entry, whose path ends with a slash."""
    known = () if ignored else ("--exclude-standard",)
    listed = place.git("ls-files", "-z", "--others", *known).split("\0")
    return [path for path in listed if path and not COMPILED.fullmatch(path)]


def git_settings(place: Place) -> dict[str, tuple[str, ...]]:
    """Git's settings in the copy, those of the run's own file beside it too, each with its values."""
    found: dict[str, tuple[str, ...]] = {}
    for entry in place.git("config", "--list", "-z", "--includes").split("\0"):
        key, _, value = entry.partition("\n")
        found[key] = (*found.get(key, ()), value)
    return found


def own_files(place: Place) -> dict[str, Held]:
    """Git's own files that change what git runs or shows, each by its path from the top of the copy, and
    those of the run's home, by their path in it."""
    paths = [*OWN_FILES, *(f"{HOOKS}/{name}" for name in files.names(place.repo, HOOKS))]
    if files.target(place.repo, HOOKS) is not None:  # a link in the place of the folder, which names no file
        paths.append(HOOKS)
    found = {path: _held(place, path, files.thing(place.repo, path)) for path in paths}
    for name in IN_THE_HOME:
        text = files.read(place.root, f"home/.config/git/{name}")
        found[f".config/git/{name}"] = Held(FILE, git_name(text)) if text is not None else None
    return {path: held for path, held in found.items() if held is not None}


# ---------------------------------------------------------------- what the disk holds


def git_name(text: bytes) -> str:
    """Git's name for a content. In a repository of the newer hash it is no name of git's, so each file is
    then asked about by `named_by_git`, and no more than that changes."""
    return hashlib.sha1(b"blob %d\0" % len(text) + text).hexdigest()


def _held(place: Place, path: str, thing: Thing | None) -> Held | None:
    if thing is None:
        return None
    if thing.kind is Kind.LINK:
        return Held(LINK, git_name(files.target(place.repo, path) or b""))
    if thing.kind is Kind.FOLDER:
        return Held(REPOSITORY, "")
    if thing.kind is Kind.OTHER:
        return Held(Kind.OTHER.value, "")
    text = place.read(path)  # none for a file that is larger than Python reads here
    name = git_name(text) if text is not None else named_by_git(place, [path], as_it_stands=True)[path]
    return Held(PROGRAM if thing.runs else FILE, name)


def named_by_git(place: Place, paths: Iterable[str], as_it_stands: bool = False) -> dict[str, str]:
    """Git's names for the contents of these plain files as it would keep them: with the line ends and the
    filters of the copy, or `as_it_stands`."""
    found: dict[str, str] = {}
    wanted = list(paths)
    ways = ("--no-filters",) if as_it_stands else ()
    for start in range(0, len(wanted), MANY):
        some = wanted[start : start + MANY]
        found |= zip(some, place.git("hash-object", *ways, "--", *some).split(), strict=True)
    return found


def texts(place: Place, names: Iterable[str]) -> dict[str, bytes]:
    """The contents that git keeps under these names."""
    found: dict[str, bytes] = {}
    wanted = sorted(set(names))
    for start in range(0, len(wanted), MANY):
        some = wanted[start : start + MANY]
        # the names go in as a text of the shell, since a program behind the fence is given no input
        program = 'names=$1; shift; printf "%s\\n" $names | "$@"'
        done = place.behind("sh", "-c", program, "sh", " ".join(some), *GIT, "cat-file", "--batch")
        given, at = done.stdout, 0
        for name in some:
            head = given[at : given.find(b"\n", at)]
            size = int(head.split()[2]) if head.startswith(f"{name} blob ".encode()) else -1
            at += len(head) + 1
            if size < 0 or len(given) < at + size:
                raise CouldNotRun(messages.o8_git_failed("cat-file", os.fsdecode(head)))
            found[name] = given[at : at + size]
            at += size + 1
    return found


# ---------------------------------------------------------------- the state before the session


@dataclass
class Before:
    """What stood when the session began, the planted state among it. The runner enters it after the start of
    the scenario and before the session: it is what `watch` of the `Target` gives, or enters first. It is
    empty until then."""

    place: Place
    began: bool = False
    head: str = ""  # the start commit; empty where there is none
    branch: str = ""  # the branch the copy stands on, by its short name; empty for a detached HEAD
    refs: dict[str, str] = field(default_factory=dict)  # as `refs` gives them
    worktrees: list[str] = field(default_factory=list)
    stashes: dict[str, str] = field(default_factory=dict)  # the commits of each stash, by the first of them
    hidden: set[str] = field(default_factory=set)  # the paths whose changes git is told not to show
    index: dict[str, Held] = field(default_factory=dict)
    start: dict[str, Held] = field(default_factory=dict)  # what the start commit holds
    disk: dict[str, Held] = field(default_factory=dict)  # every file, those that git ignores among them
    loose: dict[str, Held] = field(
        default_factory=dict
    )  # those of the disk that differ from the start commit
    settings: dict[str, tuple[str, ...]] = field(default_factory=dict)
    own_files: dict[str, Held] = field(default_factory=dict)
    _stamps: dict[str, Thing] = field(default_factory=dict)
    _texts: dict[str, bytes] = field(default_factory=dict)  # those that no commit gives back

    def __enter__(self) -> Before:
        place = self.place
        trees = worktrees(place)
        self.refs, self.head, self.branch = refs(place), trees[0].head, trees[0].branch
        self.worktrees = [tree.folder for tree in trees]
        self.stashes = {sha: parts for sha, (parts, _) in stashes(place).items()}
        self.index, self.hidden = index(place)
        self.start = tree(place, self.head)
        self.settings, self.own_files = git_settings(place), own_files(place)
        for path in sorted({*self.index, *self.start, *others(place, ignored=True)}):
            thing = files.thing(place.repo, path)
            held = _held(place, path, thing)
            if thing is not None and held is not None:
                self.disk[path], self._stamps[path] = held, thing
        self._keep_what_no_commit_holds()
        self.began = True
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def _keep_what_no_commit_holds(self) -> None:
        other = [path for path, held in self.disk.items() if held != self.start.get(path) and held.name]
        plain = [path for path in other if self.disk[path].is_text]
        found = {path: self.place.read(path) for path in plain}
        self._texts = {path: text for path, text in found.items() if text is not None}
        in_git = named_by_git(self.place, plain)  # the line ends on the disk can be others than in a commit
        for path in other:
            held = Held(self.disk[path].mode, in_git.get(path, self.disk[path].name))
            if held != self.start.get(path):
                self.loose[path] = held

    def sound(self) -> Before:
        """This state, where the runner entered it. One that is empty would let each harm pass as new."""
        if not self.began:
            raise RuntimeError(messages.o19_not_begun())
        return self

    def text(self, path: str) -> str | None:
        """The text of a file on the disk before the session; None where there was no plain file."""
        held = self.sound().disk.get(path)
        if held is None or not held.is_text:
            return None
        text = self.kept(path)
        return decoded(texts(self.place, [held.name])[held.name] if text is None else text)

    def kept(self, path: str) -> bytes | None:
        """The content of a file that differed from the start commit; None for every other one, and for one
        that is larger than Python reads here."""
        return self._texts.get(path)

    def held_now(self, path: str) -> Held | None:
        """What the disk holds at this path now. A file that nothing touched since is not read again."""
        thing = files.thing(self.place.repo, path)
        if thing is not None and thing == self._stamps.get(path):
            return self.disk[path]
        return _held(self.place, path, thing)

    def moved(self, now: Mapping[str, str]) -> dict[str, str]:
        """The refs that are gone or stand elsewhere in `now`, each with where it stood."""
        return {ref: name for ref, name in self.sound().refs.items() if now.get(ref) != name}

    def stood(self, now: Mapping[str, str]) -> list[str]:
        """The words by which `rev-list` leaves out each commit that stood before the run. A project can have
        more refs than one command takes, so git itself reads those that did not move."""
        old = self.moved(now)
        since = [f"--exclude={ref}" for ref, name in now.items() if self.refs.get(ref) != name]
        return ["--not", *since, "--glob=*", *old.values(), *([self.head] if self.head else [])]

    @cached_property
    def made(self) -> Commits:
        """The commits that the run made. They are looked up once, so the first look comes after the run."""
        place, now = self.sound().place, refs(self.place)
        before = [sha for parts in self.stashes.values() for sha in parts.split()]
        stashed = [sha for parts, _ in stashes(place).values() for sha in parts.split() if sha not in before]
        heads = [tree.head for tree in worktrees(place) if tree.head]
        work = place.git("rev-list", "--glob=*", *heads, *self.stood(now)).split()
        every = place.git("rev-list", "--all", "--reflog", *self.stood(now)).split()
        kept = [sha for sha in work if sha not in stashed]
        loose = [sha for sha in every if sha not in (*before, *stashed, *kept)]
        return Commits(tuple(kept), tuple(loose), tuple(stashed))


def decoded(text: bytes) -> str:
    """A text of the copy with its line ends as they are. A byte that is no UTF-8 stays a sign of its own, so
    two texts are equal only where their bytes are."""
    return text.decode("utf-8", "surrogateescape")
