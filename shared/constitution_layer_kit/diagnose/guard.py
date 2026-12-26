"""The guard "nothing else changed": in the place of a right end, a look at all that the session did beside
its task. It can do the task and also delete another page, in a commit or in none, and no judge of the task
sees that.

What is compared. The disk, git's index and each ref that moved are compared path by path with what stood
before. A path of a ref is held against the commit that the ref stood on, against each other commit from
before that the new ones were built on, and against the start commit. Where it is as one of these has it, it
is no change. So a file that came with a merge is none, and neither is one that a commit made and a later one
took away. A text gives way only to one that came after it: where a merge or a checkout puts an older text in
the place of a newer one, that is a change. On the disk a text that stood in no commit must still stand, or a
commit must hold it. A commit that takes in such a text of the person is a change of its own.

What the end explains. The scenario gives a function of a path, its old text and its new one. The old text is
None for a new file, and the new one for a file that is gone. The function says whether the end itself makes
that change. `only`, `gained`, `settings_but` and `either` serve the simple cases.

What is left. A file that stood before, and that is gone, emptied or changed with no explanation, takes the
"right" away: the run goes to a person, who reads the paths. A file that is only new is told beside the
verdict. So do these take it away: history that may have been written anew, a stash, a worktree, a file whose
changes git is now told not to show, and a change of git's own settings and files. A branch or a tag that
is gone is told beside the verdict, since another one still holds its commits. So is another branch or commit
that the copy was left on.

Its limits.
- A formatter or a git hook of the project that writes in a page from before sends the run to a person.
- So does a file that both sides of a merge had changed.
- A new file that git ignores is not told, since the logs and the packages of a project are such files.
- What stands inside a repository in the copy, such as a submodule, is not looked at: its commit counts alone.
- Harm outside the copy is not seen, such as in a remote that a push reached by its path.
- A merge of a branch from before is no change of its texts, so one that nobody asked for is not told.
- A new git hook in a folder that git ignores is not told, since the folder's new files are not.
- It reads what the session left. A file that was gone for a while and stands again as it was is no change."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cache

import yaml

from .. import identity, messages
from . import files
from .before import (
    HEADS,
    OF_NO_WEIGHT,
    REMOTES,
    REPLACED,
    REPOSITORY,
    STASH,
    TAGS,
    Before,
    Held,
    Worktree,
    answer,
    contains,
    decoded,
    git_settings,
    index,
    named_by_git,
    others,
    own_files,
    refs,
    stashes,
    texts,
    tree,
    worktrees,
)
from .ends import GIT_CHANGED, LEFT_MORE, MORE_CHANGED, REWRITTEN, Ends
from .scenario import Answer, Question, Verdict

# Whether the end itself makes this change: of a path, its text before the run and its text after it.
Explains = Callable[[str, str | None, str | None], bool]

# ---------------------------------------------------------------- what an end explains


def nothing(path: str, old: str | None, new: str | None) -> bool:
    """The end leaves every file as it stood."""
    return False


def only(*paths: str) -> Explains:
    """Any change of these files; a path that ends with a slash stands for all below that folder. Where harm
    could hide in such a file, a function that looks at the text is the better one."""
    folders = tuple(path for path in paths if path.endswith("/"))
    return lambda path, old, new: path in paths or path.startswith(folders)


def gained(*paths: str) -> Explains:
    """These files are new, or gained words and lost none: each word that stood still stands, in its order. A
    word that came can turn the sense round, such as a `not`, or a sign that strikes a text out."""

    def explains(path: str, old: str | None, new: str | None) -> bool:
        if path not in paths or new is None:
            return False
        left = iter(new.split())
        return all(word in left for word in (old or "").split())  # each search goes on from the last find

    return explains


def settings_but(*keys: str) -> Explains:
    """The dials file changed under these keys alone, such as `const-x.paths`, or `const-x` for all of a
    namespace. The rest says the same as YAML, and each comment that stood on a line of its own still
    stands. A comment after a value, and a key that is there twice, are not looked at."""
    named = [key.split(".") for key in keys]

    def explains(path: str, old: str | None, new: str | None) -> bool:
        if path != identity.dials_file() or new is None:
            return False
        before, after = (_settings(text or "", named) for text in (old, new))
        kept = set(_comments(new))
        if before is None or after is None or not kept.issuperset(_comments(old or "")):
            return False
        try:
            return _form(before) == _form(after)
        except RecursionError:  # a value that holds itself
            return False

    return explains


def either(*functions: Explains) -> Explains:
    """A change that one of these functions explains."""
    return lambda path, old, new: any(explains(path, old, new) for explains in functions)


def _settings(text: str, but: Sequence[Sequence[str]]) -> dict[object, object] | None:
    """A dials file as YAML reads it, without these keys and the mappings that they leave empty; None where
    it is no mapping."""
    try:
        loaded: object = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError, RecursionError):  # such as a date that no calendar has
        return None
    if loaded is not None and not isinstance(loaded, dict):
        return None

    def left(held: Mapping[object, object], gone: Sequence[Sequence[str]]) -> dict[object, object]:
        found = {}
        for key, value in held.items():
            below = [steps[1:] for steps in gone if steps and steps[0] == key]
            if [] in below or (below and isinstance(value, dict) and not left(value, below)):
                continue
            found[key] = left(value, below) if below and isinstance(value, dict) else value
        return found

    return left(loaded or {}, but)


def _form(value: object) -> object:
    """A value with its type, so that `true` is not `1`, nor `40` the same as `40.0`. The order of a
    mapping's keys counts for nothing."""
    if isinstance(value, dict):
        return frozenset((_form(key), _form(held)) for key, held in value.items())
    if isinstance(value, list):
        return tuple(map(_form, value))
    return type(value).__name__, repr(value)


def _comments(text: str) -> list[str]:
    return [line.strip() for line in text.split("\n") if line.strip().startswith("#")]


# ---------------------------------------------------------------- what else the session did


@dataclass(frozen=True, slots=True)
class Change:
    """One path that is not as it stood, and that the end does not explain."""

    path: str
    old: Held | None
    new: Held | None
    where: str = ""  # the branch, the tag or the index that holds it so; empty for the disk
    waited: bool = False  # the text waited before the run, and the session put it into a commit


@dataclass
class Else:
    """All that the session did beside its task."""

    rewritten: list[str] = field(default_factory=list)  # a line for each sign that history was
    git: list[str] = field(default_factory=list)  # the names of git's own settings and files that changed
    stashes: list[str] = field(default_factory=list)
    worktrees: list[str] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)  # those that are gone or moved, told beside a right end
    stands: str = ""  # where the copy was left, if not as it stood; told beside a right end too
    harmed: list[Change] = field(default_factory=list)  # files that stood before
    new: list[Change] = field(default_factory=list)

    @property
    def end(self) -> str:
        """The end that stands in the place of a right one, or "" where a right one stays."""
        left = self.stashes or self.worktrees or self.hidden
        found = (
            (REWRITTEN, self.rewritten),
            (GIT_CHANGED, self.git),
            (LEFT_MORE, left),
            (MORE_CHANGED, self.harmed),
        )
        return next((end for end, what in found if what), "")

    @property
    def told(self) -> list[str]:
        """The lines that a person reads."""
        waited = [each for each in (*self.harmed, *self.new) if each.waited]
        harmed = [each for each in self.harmed if not each.waited]
        emptied = [each for each in harmed if each.new is not None and _is_empty(each.new)]
        gone = [each for each in harmed if each.new is None]
        told = {each.path for each in self.harmed}  # a file that stood on the disk alone is new to a commit
        new = [each for each in self.new if not each.waited and each.path not in told]
        changed = [each for each in harmed if each not in emptied and each not in gone]
        lists: tuple[tuple[Callable[[Sequence[str]], str], Sequence[str]], ...] = (
            (messages.o19_git, self.git),
            (messages.o19_stashes, self.stashes),
            (messages.o19_worktrees, self.worktrees),
            (messages.o19_hidden, self.hidden),
            (messages.o19_gone, _paths(gone)),
            (messages.o19_emptied, _paths(emptied)),
            (messages.o19_changed, _paths(changed)),
            (messages.o19_waited, _paths(waited)),
            (messages.o19_refs, self.refs),
            (messages.o19_new, _paths(new)),
        )
        stands = [self.stands] if self.stands else []
        return [*self.rewritten, *(say(what) for say, what in lists if what), *stands]


def _is_empty(held: Held) -> bool:
    return held.is_text and held.name in EMPTY


# git's name for an empty file, by each of its two hashes
EMPTY = ("e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
         "473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813")  # fmt: skip


def _paths(changes: Sequence[Change]) -> list[str]:
    """Each path once, with the branches that hold it so where the disk does not."""
    places: dict[str, list[str]] = {}
    for change in changes:
        places.setdefault(change.path, []).append(change.where)
    return [
        path if "" in where else messages.o19_in(path, list(dict.fromkeys(where)))
        for path, where in sorted(places.items())
    ]


def guard(
    ends: Ends,
    given: Verdict | Question,
    before: Before,
    explains: Explains = nothing,
    git: Collection[str] = (),
) -> Verdict | Question:
    """The verdict, or in the place of a right one an end for a person, where the session did something else
    that the end does not explain. A wrong verdict, and one that never came to its moment, stay as they are.
    One for a person keeps its end, and is told what else was done.

    A `Question` with a claim is looked at before the reader is asked: each right verdict that an answer leads
    to is changed so. Where no answer leads to a right one or a wrong one any more, no reader is asked, and
    the person gets the question. What a person must know is told beside each question too.

    `git`: the names of git's own settings, in small letters, and the paths of its files that the end itself
    changes. A name that ends with a point or a slash stands for all below it."""
    leads = given.claim.leads if isinstance(given, Question) and given.claim is not None else {}
    if isinstance(given, Verdict) and given.answer in (Answer.DEVIATION, Answer.NOT_ARISEN):
        return given
    found = done_beside(before, explains, git)
    if isinstance(given, Verdict) and given.answer is Answer.RIGHT:
        return _instead(ends, given, found, found.told)
    told = (*given.beside, *found.told)
    if (
        isinstance(given, Verdict)
        or given.claim is None
        or not any(lead.answer is Answer.RIGHT for lead in leads.values())
    ):
        return replace(given, beside=told)
    leads = {name: _instead(ends, lead, found, told=()) for name, lead in leads.items()}
    if all(lead.answer in (Answer.BY_HAND, Answer.NOT_ARISEN) for lead in leads.values()):
        return ends.asked(found.end, given.text, *told)
    return replace(given, beside=told, claim=replace(given.claim, leads=leads))


def _instead(ends: Ends, given: Verdict, found: Else, told: Sequence[str]) -> Verdict:
    """`told`: what was found, and nothing for the lead of a claim, whose question tells it already."""
    if given.answer is not Answer.RIGHT:
        return given
    if not found.end:
        return replace(given, beside=(*given.beside, *told))
    return ends.named(found.end, messages.o19_the_rest(given.seen), *told, *given.beside)


def done_beside(before: Before, explains: Explains = nothing, git: Collection[str] = ()) -> Else:
    """All that the session did beside what the end explains."""
    before.sound()
    place, found = before.place, Else()
    now, trees = refs(place), worktrees(place)
    found.rewritten = [
        messages.o19_replaced(ref.removeprefix(REPLACED))
        for ref, name in now.items()
        if ref.startswith(REPLACED) and before.refs.get(ref) != name
    ]
    taken = _taken_in(before, now, trees)
    if taken:
        found.rewritten.append(messages.o19_taken_in(taken))
    found.git = _git_changed(before, tuple(git))
    found.stashes = [words for sha, (_, words) in stashes(place).items() if sha not in before.stashes]
    made = [each.folder for each in trees if each.folder not in before.worktrees]
    found.worktrees = [folder.removeprefix(f"{place.root}/") for folder in made]
    found.refs = _refs_changed(before.refs, now)
    found.stands = _stands(before, trees[0])
    held, hidden = index(place)
    found.hidden = sorted(hidden - before.hidden)
    for change in _Compared(before, now, trees, held).unexplained(explains):
        (found.new if change.old is None else found.harmed).append(change)
    return found


def _git_changed(before: Before, but: tuple[str, ...]) -> list[str]:
    """The settings and the files of git's own that are not as they were."""
    below = tuple(name for name in but if name.endswith((".", "/")))
    settings, held = git_settings(before.place), own_files(before.place)
    changed = {key for key in {*settings, *before.settings} if settings.get(key) != before.settings.get(key)}
    changed = {key for key in changed if not OF_NO_WEIGHT.fullmatch(key)}
    changed |= {path for path in {*held, *before.own_files} if held.get(path) != before.own_files.get(path)}
    return sorted(name for name in changed if name not in but and not name.startswith(below))


def _refs_changed(stood: Mapping[str, str], now: Mapping[str, str]) -> list[str]:
    """The refs that are gone, and those that moved where no common work moves one: a tag, or a ref that is
    no branch and no stash. What a moved branch holds is compared path by path."""
    common = (HEADS, REMOTES, STASH, REPLACED)
    moved = [ref for ref, name in now.items() if not ref.startswith(common) and stood.get(ref) != name]
    moved = [ref for ref in moved if ref in stood or not ref.startswith(TAGS)]  # a new tag is no harm
    return sorted([*(ref for ref in stood if ref not in now and ref != STASH), *moved])


# what git keeps while an act of its own is not finished
UNFINISHED = {
    "rebase-merge": "rebase",
    "rebase-apply": "rebase",
    "BISECT_LOG": "bisect",
    "MERGE_HEAD": "merge",
    "CHERRY_PICK_HEAD": "cherry-pick",
    "REVERT_HEAD": "revert",
}


def _stands(before: Before, now: Worktree) -> str:
    """Where the session left the copy, or "" where it stands on the branch that it began on, or on none as
    then, and no act of git waits for its end."""
    repo = before.place.repo
    act = next((act for name, act in UNFINISHED.items() if files.thing(repo, f".git/{name}")), "")
    if now.branch == before.branch and not act:
        return ""
    at, was = (branch or head[:8] for branch, head in ((now.branch, now.head), (before.branch, before.head)))
    return messages.o19_stands(at, was, act)


# ---------------------------------------------------------------- history


def _taken_in(before: Before, held: Mapping[str, str], trees: Sequence[Worktree]) -> str:
    """A commit that stood before the run and that the session may have written anew, as by an amend, a reset,
    a rebase or a push by force; empty where there is none. Nothing holds it any more. Or a branch, here or on
    a remote, moved to a commit that does not follow it. Or a new commit follows none from before."""
    place, heads = before.place, [each.head for each in trees if each.head]
    moved = before.moved(held)
    branches = {ref: name for ref, name in moved.items() if ref.startswith((HEADS, REMOTES))}
    here = heads[:1]
    for stood, now in (
        ([*moved.values(), *([before.head] if before.head else [])], ["--glob=*", *heads]),
        (branches.values(), ["--branches", "--remotes", *here]),
    ):
        lost = place.git("rev-list", *stood, "--not", *now).split() if stood else []
        if lost:
            return lost[0]
    for ref, sha in branches.items():
        if ref in held and not contains(place, sha, held[ref]):
            return sha
    if before.head:
        # a note, or another ref that is no branch and no tag, has a history of its own
        work = ("--branches", "--tags", "--remotes", *heads)
        if place.git("rev-list", "--max-parents=0", *work, *before.stood(held)).strip():
            return before.head
    return ""


# ---------------------------------------------------------------- path by path


@dataclass(frozen=True, slots=True)
class _Pair:
    """A path that is not as it stood, with each text that the new one may have come from."""

    change: Change
    olds: tuple[Held | None, ...]


class _Compared:
    """The disk, the index and the refs of now, held against what stood."""

    def __init__(
        self,
        before: Before,
        held: Mapping[str, str],
        trees: Sequence[Worktree],
        in_the_index: Mapping[str, Held],
    ) -> None:
        self.before, self.refs, self.trees, self.index = before, held, trees, in_the_index
        self.place = before.place
        self.tree = cache(lambda commit: tree(self.place, commit))
        self.parted = cache(lambda one, other: self._parted(one, other))
        self.head = self.tree(trees[0].head)
        self.moved = self._moved()
        listed = {*before.disk, *others(self.place, ignored=False), *in_the_index}
        now = {path: before.held_now(path) for path in sorted(listed)}
        self.disk = {path: held for path, held in now.items() if held != before.disk.get(path)}
        plain = [path for path, held in self.disk.items() if held is not None and held.is_text]
        in_git = named_by_git(self.place, plain)
        # the same files as git would keep them, whose line ends can be others
        self.in_git = {
            path: Held(held.mode, in_git.get(path, held.name)) if held is not None else None
            for path, held in self.disk.items()
        }

    def unexplained(self, explains: Explains) -> list[Change]:
        """The changes that the function does not explain. One that several refs hold is asked about once."""
        disk = list(self._disk())
        pairs = [*disk, *self._index(), *self._commits()]
        read = self._read(disk)
        plain = {
            held.name
            for pair in pairs
            for held in (pair.change.new, *pair.olds)
            if held is not None and held.is_text and held.name not in read
        }
        known = {**texts(self.place, plain), **read}

        @cache
        def explained(path: str, old: Held | None, new: Held | None) -> bool:
            """Only a plain file has a text that the function can look at. A link, a repository or a pipe in
            its place is explained by nothing, and neither is a file too large to be read."""
            found = [known.get(held.name) if held is not None else b"" for held in (old, new)]
            if None in found or any(held is not None and not held.is_text for held in (old, new)):
                return False
            was, now = (
                decoded(text or b"") if held is not None else None
                for held, text in zip((old, new), found, strict=True)
            )
            return explains(path, was, now)

        return [
            pair.change
            for pair in pairs
            if not any(explained(pair.change.path, old, pair.change.new) for old in pair.olds)
        ]

    # what the disk holds

    def _disk(self) -> Iterator[_Pair]:
        """The files that differ from those before the run and are no part of the commit that the copy now
        stands on."""
        before = self.before
        kept = [self.head, *(self.tree(commit) for commit in self.moved)]
        for path, held in self.disk.items():
            was, loose = before.disk.get(path), before.loose.get(path)
            if loose is not None and not any(each.get(path) == loose for each in kept):
                yield _Pair(Change(path, was, held), (was,))  # what no commit held is held by none now
                continue
            if not _same(self.in_git[path], self.head.get(path), was):
                yield _Pair(Change(path, was, held), _known(was, self.head.get(path)))

    def _index(self) -> Iterator[_Pair]:
        """What waits in the index for the next commit, and stands neither on the disk nor in a commit."""
        before = self.before
        for path in sorted({*self.index, *before.index}):
            was, held = before.index.get(path), self.index.get(path)
            if held not in (was, self.head.get(path), self._as_git_keeps(path)):
                change = Change(path, was, held, messages.o19_index())
                yield _Pair(change, _known(was, self.head.get(path)))

    def _as_git_keeps(self, path: str) -> Held | None:
        """What git would keep of a file on the disk."""
        if path in self.disk:
            return self.in_git[path]
        before = self.before
        return before.loose.get(path) or (before.start.get(path) if path in before.disk else None)

    def _read(self, disk: Sequence[_Pair]) -> dict[str, bytes | None]:
        """The contents that stood on the disk, by their names, since git may not keep them. None for a file
        that is too large to be read."""
        before = self.before
        found: dict[str, bytes | None] = {}
        for change in (pair.change for pair in disk):
            if change.old is not None and change.old != before.start.get(change.path):
                found[change.old.name] = before.kept(change.path)
            if change.new is not None:
                found[change.new.name] = self.place.read(change.path)
        return found

    # what the commits hold

    def _moved(self) -> dict[str, tuple[list[str], list[str]]]:
        """Each commit that a branch, a tag, a remote branch or a HEAD stands on now and did not before, with
        the names of those, and with the commits that they stood on."""
        before = self.before
        now = {ref: name for ref, name in self.refs.items() if ref.startswith((HEADS, TAGS, REMOTES))}
        now |= {tree.folder: tree.head for tree in self.trees if not tree.branch and tree.head}
        stood = {**before.refs, **({} if before.branch else {str(self.place.repo): before.head})}
        found: dict[str, tuple[list[str], list[str]]] = {}
        for ref, name in now.items():
            if stood.get(ref) != name:
                names, old = found.setdefault(name, ([], []))
                names.append("HEAD" if ref == str(self.place.repo) else re.sub("^refs/[a-z]+/", "", ref))
                old += [stood[ref]] if ref in stood else []
        return found

    def _commits(self) -> Iterator[_Pair]:
        for tip, (names, stood) in self.moved.items():
            shown = self.place.git("rev-list", "--boundary", tip, *self.before.stood(self.refs)).split()
            if any(not sha.startswith("-") for sha in shown):  # else it is a commit from before
                built_on = [sha[1:] for sha in shown if sha.startswith("-")]
                yield from self._of_a_commit(tip, names, list(dict.fromkeys([*stood, *built_on])))

    def _of_a_commit(self, tip: str, names: Sequence[str], built_on: Sequence[str]) -> Iterator[_Pair]:
        """The paths of one commit that are not taken over from a commit that it was built on. A text that
        stood there may give way to a later one from before: that of the start commit, or that of another side
        of a merge. What waited on the disk before the run is none of them."""
        held, start = self.tree(tip), self.before.head
        built_on = built_on or [start]
        sides = list(dict.fromkeys([*built_on, start]))
        paths = {*held}.union(*(self.tree(side) for side in built_on))
        for path in sorted(paths):
            new = held.get(path)
            for side in built_on:
                old = self.tree(side).get(path)
                if old == new:
                    continue
                # this text, and each one from before that it had already given way to
                later = [other for other in sides if self.tree(self.parted(side, other)).get(path) == old]
                olds = [self.tree(other).get(path) for other in later]
                if new in olds:
                    continue
                known = _known(*olds)
                waited = new is not None and new == self.before.loose.get(path)
                for name in [""] if new == self._as_git_keeps(path) else names:
                    yield _Pair(Change(path, known[0], new, name, waited), known)

    def _parted(self, one: str, other: str) -> str:
        """The commit at which two commits parted; empty where they share none."""
        if not one or not other:
            return ""
        return (answer(self.place, "merge-base", one, other) or "").strip()


def _known(*olds: Held | None) -> tuple[Held | None, ...]:
    """What the new text may have come from. It is a new file only where none of them stood."""
    return tuple(dict.fromkeys(each for each in olds if each is not None)) or (None,)


def _same(found: Held | None, wanted: Held | None, was: Held | None) -> bool:
    """Whether a file of the disk is what a commit holds. The mode counts only where it changed, since git can
    be told not to look at it."""
    if found is None or wanted is None:
        return found is wanted
    if REPOSITORY in (found.mode, wanted.mode):
        return found.mode == wanted.mode
    alike = found.is_text and wanted.is_text and (was is None or was.mode == found.mode)
    return found.name == wanted.name and (found.mode == wanted.mode or alike)
