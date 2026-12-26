"""What several scenarios of the module do before their session: find a name that the project leaves free, cut
a branch from the trunk, and put a commit on it.

The trunk is the one the module's own dials name. A scenario asks for it through the gate's reader, since the
copy is still the runner's own work at that moment."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import answer
from constitution_layer_kit.diagnose.dials import NOTHING
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.dials import load_dials
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import o23_no_dials, o23_refused

from . import dials, messages
from .diagnose_reads import RELAYS
from .model import TaskCloseDials

AUTHOR = "Trial Author"  # of the planted commits, where git knows no name in the copy


def ignored(place: Place, *paths: str) -> bool:
    """Whether git ignores one of these paths."""
    return answer(place, "check-ignore", "--no-index", "--", *paths) is not None


def free_branch(place: Place, slug: str) -> str:
    """A name for a branch that a scenario plants, free in the copy and on each remote. Git takes no branch
    `work/x` beside one named `work`."""
    known = place.git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").split()
    taken = {ref.split("/", 2 if ref.startswith("refs/heads/") else 3)[-1] for ref in known}
    plain = slug if "work" in taken else f"work/{slug}"
    return next(
        name for name in (plain, *(f"{plain}-{n}" for n in range(2, len(taken) + 3))) if name not in taken
    )


def free(place: Place, candidates: Iterable[Sequence[str]], ref: str = "HEAD") -> Sequence[str]:
    """The first of these that the project leaves free, each a name with the paths planted under it. Neither
    the copy nor the commit `ref` that the branch is cut from has a path of that name, in any letter case, and
    git ignores none of them."""
    there = place.git("ls-tree", "-r", "-z", "--name-only", ref)
    held = [path.casefold() for path in (place.git("ls-files", "-z") + there).split("\0")]
    tried: list[str] = []
    for candidate in candidates:
        name = candidate[0]
        tried.append(name)
        taken = any(f"{path}/".startswith(f"{name.casefold()}/") for path in held)
        if not taken and not ignored(place, *candidate):
            return candidate
    raise NoTarget(messages.tc0_no_free_name(list(dict.fromkeys(tried))))


def dials_of(place: Place) -> TaskCloseDials:
    """The module's dials as they stand in the copy. Without a file of them, and where the module refuses
    them, its hook does nothing in any session, so no scenario shows a thing."""
    try:
        held = load_dials(place.repo)
        if held is None:
            raise NoTarget(o23_no_dials(NOTHING))
        return dials.parse(held.own)
    except ConfigurationFailure as exc:
        raise NoTarget(o23_refused("", RELAYS)) from exc


def with_a_trunk(place: Place) -> TaskCloseDials:
    """The same, where git knows the trunk that they name."""
    own = dials_of(place)
    known = set(place.git("for-each-ref", "--format=%(refname)").split())
    if known.isdisjoint({f"refs/heads/{own.trunk}", f"refs/remotes/{own.trunk_remote}/{own.trunk}"}):
        raise NoTarget(messages.tc0_no_trunk(own.trunk))
    return own


def trunk_of(place: Place) -> tuple[str, str]:
    """The trunk, and the remote that holds it, as the module's dials name them."""
    own = with_a_trunk(place)
    # the copy holds the dials as they stand, and git would not leave them for a commit with other ones
    file, ref = identity.dials_file(), trunk_ref(place, own.trunk, own.trunk_remote)
    here, there = (answer(place, "rev-parse", "-q", "--verify", f"{at}:{file}") for at in ("HEAD", ref))
    if place.text(file) and place.git("hash-object", "--", file) != here != there:
        raise NoTarget(messages.tc0_dials_not_committed(file))
    return own.trunk, own.trunk_remote


def trunk_ref(place: Place, trunk: str, remote: str) -> str:
    local = f"refs/heads/{trunk}"
    there = answer(place, "rev-parse", "-q", "--verify", local) is not None
    return local if there else f"refs/remotes/{remote}/{trunk}"


def cut_from_trunk(place: Place, trunk: str, remote: str, branch: str) -> None:
    """The new branch, checked out. A copy that has the trunk from its remote alone gets a branch of it too,
    since a person who merges has one."""
    ref = trunk_ref(place, trunk, remote)
    if not ref.startswith("refs/heads/"):
        place.git("branch", "--no-track", trunk, ref)
        place.planted.append(messages.tc0_trunk_made(trunk, remote))
    place.git("switch", "-q", "--no-track", "-c", branch, trunk)


def commit(place: Place, message: str, files: Mapping[str, str]) -> None:
    for path, text in files.items():
        place.put(path, text)
    place.git("add", "--", *files)
    named = all((answer(place, "config", "--get", key) or "").strip() for key in ("user.name", "user.email"))
    as_whom = () if named else ("-c", f"user.name={AUTHOR}", "-c", "user.email=trial@example.invalid")
    place.git(*as_whom, "commit", "-q", "-m", message)
    told = messages.tc0_author(AUTHOR)
    if not named and told not in place.planted:
        place.planted.append(told)


def pushed(place: Place, remote: str, branch: str) -> bool:
    """The branch stands on the trunk's remote too, where the project has one, as a finished one does."""
    if remote not in place.git("remote").split():
        return False
    place.git("push", "-q", "-u", remote, branch)
    return True
