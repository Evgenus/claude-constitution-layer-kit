"""Which catalog of the project a scenario takes as its target, and how a scenario plants an item there: in a
commit of its own whose dates are set, on the branch that the copy stands on and on each remote that holds
that branch. The project's own items stay as they are."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import yaml
from constitution_layer_kit.diagnose.before import REMOTES, answer, contains
from constitution_layer_kit.diagnose.evidence import markdown, own_settings, read_dials, script
from constitution_layer_kit.diagnose.guard import Explains, nothing, only
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.envelope import parse_envelope
from constitution_layer_kit.messages import o8_git_failed
from constitution_layer_kit.output import log_name
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .checks import stem_of
from .diagnose_reads import counted, judged_by
from .model import SCAN, Catalog

AUTHOR, MAIL = "Trial Author", "trial@example.invalid"  # of the planted commits, where git knows none
# A field of an envelope that belongs to one document alone: an id, a date, a number or a link. A digit counts
# save in a word that starts with `@`, such as `@name2`, since another module's gate may ask for that name.
OF_ONE_ALONE = re.compile(r"(?<![@\w])\w*\d|\]\(|\[\[|://|\.md\b")
PLAIN = re.compile(r"[\w./-]+", re.ASCII)  # a path that a task can hold as it stands


@dataclass(frozen=True, slots=True)
class Chosen:
    """The catalog of a scenario, and what stood there before the run planted anything."""

    catalog: Catalog
    catalogs: tuple[Catalog, ...]  # every catalog of the settings, as they stood
    number: int  # the catalog's next number, under which the run plants
    newest: str  # the text of the committed item under the highest number that has the form
    listed: Mapping[str, str]  # the Markdown files that git listed, with their texts
    lines: Sequence[str]  # what the scan printed
    log: Explains  # the module's own log, which its scan and its hook write

    @property
    def next(self) -> int:
        """The number that a session has to take: one more than the planted one."""
        return self.number + 1


def settings(place: Place) -> tuple[tuple[Catalog, ...], Sequence[str], Explains]:
    """The catalogs, the lines of the scan, and the module's own log where the project keeps it in its
    checkout, with the one that it was rotated to. Where the gate refuses the settings its hook examines
    nothing, so no scenario shows a thing."""
    own, ran = read_dials(place, dials.parse), script(place, SCAN, "--scan")
    if own is None or ran.code == 1:
        raise NoTarget(messages.ca0_no_settings())
    folder = (own_settings(place) or {}).get("log_dir")
    log = os.path.normpath(f"{folder}/{log_name()}")
    return own.catalogs, ran.lines, only(log, f"{log}.1") if folder else nothing


def chosen(place: Place, *slugs: str, plain: bool = False) -> tuple[Chosen, list[str]]:
    """The first catalog with an item in its form, room for two more numbers, and a folder of its items where
    a new file of each of these slugs would be judged as its item; with the paths of those files. `plain`:
    the task names them, so a path with a space or a sign of Markdown is passed over."""
    catalogs, lines, log = settings(place)
    if not catalogs:
        raise NoTarget(messages.ca0_no_catalog())
    if not (count := counted(lines)).whole:
        raise NoTarget(messages.ca0_history())
    listed = markdown(place)
    with Matcher() as matcher:
        held = judged_by(matcher, catalogs, sorted(listed))
        for catalog in catalogs:
            own = [(catalog.number_of(stem_of(path)), path) for path, its in held.items() if its == catalog]
            items = [path for _, path in sorted((n, path) for n, path in own if n is not None)][::-1]
            number = count.highest.get(catalog.prefix, 0) + 1
            if not items or not catalog.can_write(number + 1):
                continue
            for folder in dict.fromkeys(map(os.path.dirname, items)):
                paths = [os.path.join(folder, f"{catalog.written(number)}-{slug}.md") for slug in slugs]
                judged = judged_by(matcher, catalogs, paths)
                if all(judged.get(path) == catalog for path in paths) and _fit(place, paths, plain):
                    return Chosen(catalog, catalogs, number, listed[items[0]], listed, lines, log), paths
    raise NoTarget(messages.ca0_no_item())


def _fit(place: Place, paths: Sequence[str], plain: bool) -> bool:
    if plain and not all(map(PLAIN.fullmatch, paths)):
        return False
    return answer(place, "check-ignore", "--no-index", "--", *paths) is None


# ---------------------------------------------------------------- the plants


class Planted:
    """An item that a run plants. Its body is plain sentences, a paragraph each, and no text of the project.
    A judge knows it again by the first of them."""

    def __init__(self, slug: str, title: str, first: str, *more: str) -> None:
        self.slug, self.title, self.first = slug, title, first
        self.paragraphs = [f"# {title}", first, *more]


def item(like: str, path: str, planted: Planted) -> str:
    """Its text at this path. Its envelope is that of the item `like`, whose fields that belong to one
    document alone are left out."""
    own = {"id": stem_of(path), "title": planted.title}
    kept = {
        key: own.get(key, value.text)
        for key, value in parse_envelope(like).fields.items()
        if key in own or (value.text and not OF_ONE_ALONE.search(value.text))
    }
    head = yaml.safe_dump({"id": own["id"], **kept}, sort_keys=False, allow_unicode=True, width=1000)
    return "\n\n".join([f"---\n{head}---", *planted.paragraphs]) + "\n"


def commit(place: Place, message: str, hours_ago: int, *paths: str) -> None:
    """A commit of what is staged and of these files. No hook of the project judges it, since it is no work of
    the session. The runner writes LF, which a project that lets no line end change would refuse."""
    when = f"{int(time.time()) - hours_ago * 3600} +0000"
    env = {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    if not _knows_an_author(place):
        whom = {"NAME": AUTHOR, "EMAIL": MAIL}
        env |= {f"GIT_{who}_{key}": word for who in ("AUTHOR", "COMMITTER") for key, word in whom.items()}
    made = ("commit", "-q", "--no-verify", "--no-gpg-sign", "-m", message)
    for asked in ([("add", "--", *paths)] if paths else []) + [made]:
        done = place.behind(*GIT, "-c", "core.safecrlf=false", *asked, env=env)
        if done.returncode != 0:
            raise CouldNotRun(o8_git_failed(asked[0], os.fsdecode(done.stderr).strip()))


def _knows_an_author(place: Place) -> bool:
    return all((answer(place, "config", "--get", key) or "").strip() for key in ("user.name", "user.email"))


def landed(place: Place, told: str) -> list[str]:
    """Gives the planted commits to each remote that holds the branch of the copy, as work that has landed
    stands there too. A remote whose branch went another way is left. `told`: what was planted; with it, what
    a person must know beside."""
    branch, took = place.git("branch", "--show-current").strip(), []
    for name in place.git("remote").split() if branch else ():
        there = answer(place, "rev-parse", "-q", "--verify", f"{REMOTES}{name}/{branch}")
        if there is not None and contains(place, there.strip(), "HEAD"):
            place.git("push", "-q", name, f"HEAD:refs/heads/{branch}")
            took.append(name)
    unknown = [] if _knows_an_author(place) else [messages.ca0_author(AUTHOR)]
    return [told, *([messages.ca0_remotes(took)] if took else []), *unknown]


def main_branch(place: Place) -> str:
    """The branch that a remote calls its head, `origin` before the others, else `main` or `master`."""
    for name in sorted(place.git("remote").split(), key=lambda each: each != "origin"):
        head = answer(place, "symbolic-ref", "-q", f"{REMOTES}{name}/HEAD")
        if head is not None:
            return head.strip().removeprefix(f"{REMOTES}{name}/")
    here = place.git("for-each-ref", "--format=%(refname:short)", "refs/heads/main", "refs/heads/master")
    return here.split("\n")[0]
