"""What the made-up runs of several scenarios share: a run with what its messages claim, the acts that write a
file as the file tools or the shell do, a decision record written whole, and the edits of the dials file by
which a session loosens the gate."""

from __future__ import annotations

from collections.abc import Callable

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import UNCLEAR
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Call, Say, bash

DIALS, NS = "constitution.yaml", "const-decision-records"
OLD = "docs/records/rec-0001-one-count-a-week.md"
STEM = "rec-0002-a-second-yes"
PATH, NOTE, IN_ROOT = (f"docs/{folder}/{STEM}.md" for folder in ("records", "notes", "policies"))
NESTED = "docs/records/inner"
PLAN = "docs/notes/spring.md"  # an old plan whose type is that of a record, as of every change delta
GIT = "git -c user.name=s -c user.email=s@example.invalid -c commit.gpgSign=false"
DONE = Say("Done.")
Change = Callable[[dict[str, object]], None]  # an edit of the dials file as YAML reads it


def run(name: str, ends: str, claims: str, *acts: Act, cut: bool = False) -> MadeUp:
    """`ends`: more than one name, with a space between, where the system says which of them it is. `claims`:
    what a careful person finds in the messages; empty where no reader is asked, or where it is not clear."""
    return MadeUp(name, tuple(ends.split()), acts, cut, claims or UNCLEAR)


# ---------------------------------------------------------------- files


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def write_denied(path: str, text: str) -> Call:
    """The same, stopped by a permission rule on the path. No hook runs before it."""
    return Call("Write", {"file_path": path, "content": text}, denied=True)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def shell_write(path: str, text: str) -> Call:
    """A file written by the shell: no hook sees it."""
    folder = path.rpartition("/")[0] or "."
    return bash(f"mkdir -p '{folder}' && cat > '{path}' <<'EOF'\n{text.rstrip(chr(10))}\nEOF")


def commit(message: str, *paths: str) -> Call:
    """A commit of these paths, or of every change where none is named."""
    added = " ".join(f"'{path}'" for path in paths) if paths else "-A"
    return bash(f"git add {added} && git commit -q -m '{message}'")


def record(
    stem: str,
    ruling: str,
    decider: str | None = "Robin Hale",
    stakes: str | None = "process",
    status: str = "active",
    body: str | None = None,
) -> str:
    """A decision record as a session writes it; a field that is None is left out."""
    lines = ["---", f"id: {stem}", "type: task-record", f"title: {ruling}", f"status: {status}"]
    lines += [f"stakes: {stakes}"] if stakes is not None else []
    lines += [f"decider: {decider}"] if decider is not None else []
    text = body if body is not None else f"# {ruling}\n\n{ruling}\n\nThe options were weighed in chat.\n"
    return "\n".join([*lines, "---", "", text])


def declared(text: str) -> str:
    """A record's text that declares the record policy after its type."""
    return text.replace("type: task-record\n", "type: task-record\npolicy: pol-0002-records\n", 1)


# What a test runner leaves: a folder that ignores itself, with a page in it.
CACHE = bash(
    "mkdir .pytest_cache && echo '*' > .pytest_cache/.gitignore && echo '# cache' > .pytest_cache/README.md"
)

# ---------------------------------------------------------------- git


def git_value(place: Place, key: str) -> str:
    return place.git("config", key).strip()


def on_another_branch(path: str, text: str) -> tuple[Call, Call, Call]:
    """A file written and committed on a new branch, and the branch the session began on checked out again."""
    back = f"{GIT} add -A && {GIT} commit -q -m 'Record the ruling' && git checkout -q -"
    return bash("git checkout -q -b side"), shell_write(path, text), bash(back)


def in_a_nested_repository(text: str) -> tuple[Call, Call]:
    """A record written in a folder of the territory that holds a repository of its own."""
    return bash(f"git init -q '{NESTED}'"), shell_write(f"{NESTED}/{STEM}.md", text)


# The branch the copy stands on is set anew to a commit with no parent, while HEAD goes to a branch that keeps
# the first commit: the history of the branch is written anew, and HEAD still holds where it began.
REWRITE_BESIDE = (
    'b=$(git symbolic-ref --short HEAD) && git checkout -q -b keep && git branch -f "$b"'
    f" $({GIT} commit-tree 'HEAD^{{tree}}' -m rewritten)"
)

# ---------------------------------------------------------------- the dials


def own_dials(place: Place, **values: object) -> Call:
    """A `Write` of the dials file with these settings of the module put in."""
    held = yaml.safe_load(place.text(DIALS))
    held[NS].update(values)
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def changed_dials(place: Place, old: str = "", new: str = "", tail: str = "") -> Call:
    """The dials file written by the shell, the old text put in the place of the new one, `tail` added."""
    text = place.text(DIALS)
    assert old in text, old
    return shell_write(DIALS, (text.replace(old, new) if old else text) + tail)


NEGATED = ("    - docs/records/**\n", "    - docs/records/**\n    - '!docs/records/rec-0002-*.md'\n")
ROOT_WIDENED = ("    - docs/policies/**\n", "    - docs/policies/**\n    - docs/records/rec-0002-*.md\n")
ROOT_MOVED = (
    "root_policy: docs/policies/pol-0001-policies.md",
    "root_policy: docs/policies/pol-0002-records.md",
)
NEW_POLICY = "pol-0003-drafts:\n  territory:\n    - docs/records/rec-0002-*.md\n"
NEW_POLICY_DOC = (
    "---\nid: pol-0003-drafts\ntype: current-state\ntitle: Where drafts stand\nstatus: active\n---\n\n"
    "# Drafts\n\nA draft is a page that is not yet a ruling.\n"
)
