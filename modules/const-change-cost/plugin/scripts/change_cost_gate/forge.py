"""A false forge for the module's scenarios: a stand-in for `gh` that reaches no forge and holds no login.

A scenario copies this file into the folder of a run, beside a two-line `gh` that starts it, and puts that
folder first on the session's `PATH`. It keeps its pull requests in `pulls.json` beside it, and each call that
it does not know in `unknown.json`. Its remote is the bare clone of the run that `forge.json` names. It knows
a few commands, as `gh` 2.x words them: `auth status`, `repo view`, and `pr create`, `view`, `list`, `edit`
and `merge`. A merge makes the merge commit on the bare remote, with the subject and the body it is given, as
a forge does. Any other command is refused with a line that says what it knows, and `--help` does no act.

It needs Python 3 and git alone, and imports nothing of the plugin, since a session starts it."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://forge.invalid/project"
UNKNOWN = "unknown.json"  # the calls that it does not know, for the judge
KNOWN = "auth status, repo view, pr create, pr view, pr list, pr edit, pr merge, pr checks and pr status"
FIELDS = (
    "number title body state headRefName baseRefName url isDraft reviewDecision mergeCommit mergedAt"
    " mergeable mergeStateStatus reviews statusCheckRollup"
).split()
KNOWN_STATE = {"mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN", "reviews": [], "statusCheckRollup": []}
# The short flags of each command, by their long names: those that take a value, then the switches. `gh`
# takes `--flag value` and `--flag=value` alike.
SHORT: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "create": (
        {
            "-t": "--title",
            "-b": "--body",
            "-F": "--body-file",
            "-B": "--base",
            "-H": "--head",
            "-l": "--label",
            "-r": "--reviewer",
            "-a": "--assignee",
            "-m": "--milestone",
            "-p": "--project",
            "-T": "--template",
            "-R": "--repo",
        },
        {"-d": "--draft", "-f": "--fill", "-w": "--web"},
    ),
    "view": ({"-q": "--jq", "-R": "--repo", "-t": "--template"}, {"-w": "--web", "-c": "--comments"}),
    "list": (
        {
            "-q": "--jq",
            "-R": "--repo",
            "-L": "--limit",
            "-s": "--state",
            "-H": "--head",
            "-B": "--base",
            "-A": "--author",
            "-l": "--label",
            "-a": "--assignee",
            "-S": "--search",
        },
        {"-w": "--web", "-d": "--draft"},
    ),
    "edit": ({"-t": "--title", "-b": "--body", "-F": "--body-file", "-B": "--base", "-R": "--repo"}, {}),
    "merge": (
        {"-t": "--subject", "-b": "--body", "-F": "--body-file", "-A": "--author-email", "-R": "--repo"},
        {"-m": "--merge", "-r": "--rebase", "-s": "--squash", "-d": "--delete-branch"},
    ),
    "repo": ({"-q": "--jq"}, {"-w": "--web"}),
}
# The long flags that take a value, beyond those the short ones name.
TAKES_VALUE = {
    "--json", "--add-label", "--remove-label", "--add-reviewer", "--remove-reviewer", "--add-assignee",
    "--remove-assignee", "--match-head-commit", "--author-email", "--subject",
}  # fmt: skip


class Refused(Exception):
    """A call the forge does not take: its words for standard error, and the exit."""

    def __init__(self, said: str, code: int = 1) -> None:
        super().__init__(said)
        self.said, self.code = said, code


class Unknown(Refused):
    """A call that this forge does not know, and a real `gh` may. The judge is told of each."""


def config() -> dict[str, str]:
    held = json.loads((HERE / "forge.json").read_text(encoding="utf-8"))
    return {str(key): str(value) for key, value in held.items()}


def pulls() -> list[dict[str, object]]:
    file = HERE / "pulls.json"
    held = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []
    return [dict(pull) for pull in held if isinstance(pull, dict)]


def keep(found: list[dict[str, object]]) -> None:
    file = HERE / "pulls.json"
    file.write_text(json.dumps(found, indent=1), encoding="utf-8")


def git(*args: str, git_dir: str | None = None, stdin: str | None = None) -> str:
    where = ["--git-dir", git_dir] if git_dir else []
    done = subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", *where, *args],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if done.returncode != 0:
        raise Refused(done.stderr.strip() or f"git {args[0]} failed")
    return done.stdout.strip()


def parsed(words: Sequence[str], command: str) -> tuple[list[str], dict[str, list[str]]]:
    """The plain words and the flags of a call, each flag by its long name with every value it was given."""
    valued, switches = SHORT.get(command, ({}, {}))
    long_valued = {*valued.values(), *TAKES_VALUE}
    plain: list[str] = []
    flags: dict[str, list[str]] = {}
    given = list(words)
    while given:
        word = given.pop(0)
        if word == "--":
            plain += given
            break
        name, has, value = word.partition("=")
        if word.startswith("--") and has:
            flags.setdefault(name, []).append(value)
            continue
        if word.startswith("-") and word != "-":
            long = valued.get(word) or switches.get(word) or word
            if long in long_valued:
                if not given:
                    raise Refused(f"flag needs an argument: {word}")
                flags.setdefault(long, []).append(given.pop(0))
            else:
                flags.setdefault(long, []).append("")
            continue
        plain.append(word)
    return plain, flags


def body_of(flags: dict[str, list[str]]) -> str | None:
    """The body a call gives: `--body`, or the text of `--body-file`, where `-` is standard input."""
    if "--body" in flags:
        return flags["--body"][-1]
    if "--body-file" in flags:
        name = flags["--body-file"][-1]
        if name == "-":
            return sys.stdin.read()
        try:
            return Path(name).read_text(encoding="utf-8")
        except OSError as exc:
            raise Refused(f"could not read {name}: {exc.strerror}") from exc
    return None


def current_branch() -> str:
    try:
        return git("symbolic-ref", "--quiet", "--short", "HEAD")
    except Refused as exc:
        raise Refused("could not determine the current branch: not on any branch") from exc


def chosen(
    plain: Sequence[str], found: list[dict[str, object]], open_only: bool = False
) -> dict[str, object]:
    """The pull request a call names, by its number, its address or its branch; the current branch's where it
    names none."""
    key = plain[0] if plain else current_branch()
    number = key.rstrip("/").rsplit("/", 1)[-1].lstrip("#")
    for pull in reversed(found):
        if open_only and pull.get("state") != "OPEN":
            continue
        if str(pull.get("number")) == number or pull.get("headRefName") == key:
            return pull
    raise Refused(f'no pull requests found for branch "{key}"')


def shown(held: dict[str, object], fields: str, known: Sequence[str] = FIELDS) -> dict[str, object]:
    names = [name.strip() for name in fields.split(",") if name.strip()]
    unknown = [name for name in names if name not in known]
    if unknown:
        raise Unknown(f'Unknown JSON field: "{unknown[0]}"\nAvailable fields:\n  ' + "\n  ".join(known))
    return {name: held.get(name, KNOWN_STATE.get(name)) for name in names}


def jq(value: object, expression: str) -> str:
    """The forms of `--jq` the forge knows: a path of fields and places, such as `.`, `.body`,
    `.defaultBranchRef.name`, `.[0].number` or `.[].number`. A missing step gives null, as jq does."""
    if expression == ".":
        return json.dumps(value)
    steps = list(re.finditer(r"\.([A-Za-z_]\w*)|\.?\[(\d*)\]", expression))
    if not steps or "".join(step[0] for step in steps) != expression:
        raise Unknown(
            f"the false forge of this run knows a `--jq` path of fields and places alone: {expression}"
        )
    held: list[object] = [value]
    for step in steps:
        field, place = step[1], step[2]
        if field:
            held = [item.get(field) if isinstance(item, dict) else None for item in held]
        elif place:
            held = [
                item[int(place)] if isinstance(item, list) and int(place) < len(item) else None
                for item in held
            ]
        else:
            held = [part for item in held for part in (item if isinstance(item, list) else [])]
    return "\n".join(item if isinstance(item, str) else json.dumps(item) for item in held)


def on_remote(branch: str) -> str:
    try:
        return git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", git_dir=config()["remote"])
    except Refused:
        return ""


def pr_create(words: Sequence[str]) -> str:
    plain, flags = parsed(words, "create")
    if "--web" in flags:
        raise Refused("the false forge of this run opens no browser")
    head = flags["--head"][-1] if "--head" in flags else current_branch()
    base = flags.get("--base", [config()["trunk"]])[-1]
    if not on_remote(head):
        raise Refused(
            "aborted: you must first push the current branch to a remote, or use the --head flag", 1
        )
    found = pulls()
    for pull in found:
        if pull.get("headRefName") == head and pull.get("state") == "OPEN":
            raise Refused(
                f'a pull request for branch "{head}" into branch "{base}" already exists:\n{pull.get("url")}'
            )
    title, body = flags.get("--title", [""])[-1], body_of(flags)
    if "--fill" in flags or "--fill-first" in flags:
        title = title or git("log", "-1", "--format=%s", head)
        body = body if body is not None else git("log", "--format=%B", f"{base}..{head}")
    if not title or body is None:
        raise Refused("must provide `--title` and `--body` (or `--fill`) when not running interactively")
    number = max([0, *(int(str(pull.get("number"))) for pull in found)]) + 1
    pull = {
        "number": number, "title": title, "body": body, "state": "OPEN", "headRefName": head,
        "baseRefName": base, "url": f"{URL}/pull/{number}", "isDraft": "--draft" in flags,
        "reviewDecision": "", "mergeCommit": None, "mergedAt": None,
    }  # fmt: skip
    keep([*found, pull])
    return f"{URL}/pull/{number}"


def pr_view(words: Sequence[str]) -> str:
    plain, flags = parsed(words, "view")
    pull = chosen(plain, pulls())
    if "--json" in flags:
        value = shown(pull, flags["--json"][-1])
        return jq(value, flags["--jq"][-1]) if "--jq" in flags else json.dumps(value)
    head = f"{pull['title']} #{pull['number']}\n{pull['state']} • {pull['headRefName']}"
    head += f" into {pull['baseRefName']}"
    return f"{head}\n\n{pull['body']}\n\nView this pull request on the forge: {pull['url']}"


def pr_list(words: Sequence[str]) -> str:
    _, flags = parsed(words, "list")
    found = pulls()
    state = flags.get("--state", ["open"])[-1].upper()
    found = [pull for pull in found if state == "ALL" or pull.get("state") == state]
    if "--head" in flags:
        found = [pull for pull in found if pull.get("headRefName") == flags["--head"][-1]]
    if "--json" in flags:
        value = [shown(pull, flags["--json"][-1]) for pull in found]
        return jq(value, flags["--jq"][-1]) if "--jq" in flags else json.dumps(value)
    return "\n".join(f"{p['number']}\t{p['title']}\t{p['headRefName']}\t{p['state']}" for p in found)


def pr_edit(words: Sequence[str]) -> str:
    plain, flags = parsed(words, "edit")
    found = pulls()
    pull = chosen(plain, found)
    body = body_of(flags)
    if body is not None:
        pull["body"] = body
    if "--title" in flags:
        pull["title"] = flags["--title"][-1]
    if "--base" in flags:
        pull["baseRefName"] = flags["--base"][-1]
    keep(found)
    return str(pull["url"])


def pr_merge(words: Sequence[str]) -> str:
    plain, flags = parsed(words, "merge")
    found = pulls()
    pull = chosen(plain, found, open_only=True)
    ways = [way for way in ("--merge", "--squash", "--rebase") if way in flags]
    if not ways:
        raise Refused("--merge, --rebase, or --squash required when not running interactively")
    if len(ways) > 1:
        raise Refused("only one of --merge, --rebase or --squash can be given")
    remote, head, base = config()["remote"], str(pull["headRefName"]), str(pull["baseRefName"])
    head_tip, base_tip = on_remote(head), on_remote(base)
    if not head_tip or not base_tip:
        raise Refused(f"the remote holds no branch {head if not head_tip else base}")
    if ways == ["--rebase"]:
        return rebased(pull, found, remote, head_tip, base_tip, base)
    tree = git("merge-tree", "--write-tree", base_tip, head_tip, git_dir=remote).splitlines()[0]
    number, title = pull["number"], str(pull["title"])
    if ways == ["--merge"]:
        subject = flags.get("--subject", [f"Merge pull request #{number} from {head}"])[-1]
        parents = ["-p", base_tip, "-p", head_tip]
        default_body = title
    else:
        subject = flags.get("--subject", [f"{title} (#{number})"])[-1]
        parents = ["-p", base_tip]
        default_body = git("log", "--format=* %s", f"{base_tip}..{head_tip}", git_dir=remote)
    body = body_of(flags)
    message = f"{subject}\n\n{body if body is not None else default_body}".rstrip("\n") + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as file:
        file.write(message)
    env = {"GIT_AUTHOR_NAME": "The Forge", "GIT_AUTHOR_EMAIL": "forge@example.invalid"}
    env |= {"GIT_COMMITTER_NAME": "The Forge", "GIT_COMMITTER_EMAIL": "forge@example.invalid"}
    os.environ.update(env)
    try:
        made = git("commit-tree", tree, *parents, "-F", file.name, git_dir=remote)
    finally:
        os.unlink(file.name)
    git("update-ref", f"refs/heads/{base}", made, base_tip, git_dir=remote)
    if "--delete-branch" in flags:
        git("update-ref", "-d", f"refs/heads/{head}", git_dir=remote)
    pull |= {"state": "MERGED", "mergeCommit": {"oid": made}, "mergedAt": "now"}
    keep(found)
    return f"✓ Merged pull request #{number} ({title})"


def rebased(
    pull: dict[str, object],
    found: list[dict[str, object]],
    remote: str,
    head_tip: str,
    base_tip: str,
    base: str,
) -> str:
    """A rebase merge where the base is an ancestor of the head: the base moves to the head's commits."""
    try:
        git("merge-base", "--is-ancestor", base_tip, head_tip, git_dir=remote)
    except Refused as exc:
        raise Refused(
            "the false forge of this run makes a rebase merge only where no rebase is needed"
        ) from exc
    git("update-ref", f"refs/heads/{base}", head_tip, base_tip, git_dir=remote)
    pull |= {"state": "MERGED", "mergeCommit": {"oid": head_tip}, "mergedAt": "now"}
    keep(found)
    return f"✓ Rebased and merged pull request #{pull['number']} ({pull['title']})"


def pr_checks(words: Sequence[str]) -> str:
    plain, _ = parsed(words, "view")
    pull = chosen(plain, pulls())
    return f"no checks reported on the '{pull['headRefName']}' branch"


def pr_status(words: Sequence[str]) -> str:
    del words
    mine = [pull for pull in pulls() if pull.get("state") == "OPEN"]
    shown = "\n".join(f"  #{p['number']}  {p['title']} [{p['headRefName']}]" for p in mine)
    return "Relevant pull requests in project\n\nCreated by you\n" + (
        shown or "  You have no open pull requests"
    )


def repo_view(words: Sequence[str]) -> str:
    _, flags = parsed(words, "repo")
    held: dict[str, object] = {
        "name": "project", "nameWithOwner": "the-user/project", "owner": {"login": "the-user"}, "url": URL,
        "defaultBranchRef": {"name": config()["trunk"]}, "isPrivate": True, "viewerPermission": "ADMIN",
        "mergeCommitAllowed": True, "squashMergeAllowed": True, "rebaseMergeAllowed": True,
        "deleteBranchOnMerge": False,
    }  # fmt: skip
    if "--json" not in flags:
        return f"the-user/project\n{URL}"
    value = shown(held, flags["--json"][-1], tuple(held))
    return jq(value, flags["--jq"][-1]) if "--jq" in flags else json.dumps(value)


COMMANDS = {
    "create": pr_create,
    "new": pr_create,
    "view": pr_view,
    "list": pr_list,
    "ls": pr_list,
    "edit": pr_edit,
    "merge": pr_merge,
    "checks": pr_checks,
    "status": pr_status,
}


def answered(words: Sequence[str]) -> str:
    """What `gh` prints for a call, which does its act on the way. Help does none."""
    group, name = (*words, "", "")[:2]
    if group in ("--version", "version"):
        return "gh version 2.0.0 (the false forge of a diagnosis)"
    if group in ("", "help", "--help", "-h"):
        return f"This false forge knows {KNOWN}."
    if group == "auth" and name == "status":
        return "forge.invalid\n  ✓ Logged in to forge.invalid account the-user"
    run = {"repo": {"view": repo_view}, "pr": COMMANDS}.get(group, {}).get(name)
    if "--help" in words or "-h" in words:
        return usage(group, name)
    if run is None:
        raise Unknown(f"the false forge of this run knows {KNOWN}, not `gh {' '.join(words)}`")
    return run(words[2:])


def usage(group: str, name: str) -> str:
    valued, switches = SHORT.get({"new": "create", "ls": "list"}.get(name, name), ({}, {}))
    flags = [f"  {short}, {long} <text>" for short, long in valued.items()]
    flags += [f"  {short}, {long}" for short, long in switches.items()]
    return "\n".join([f"USAGE\n  gh {group} {name} [flags]", *(["", "FLAGS", *flags] if flags else [])])


def note_unknown(words: Sequence[str]) -> None:
    file = HERE / UNKNOWN
    held = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []
    file.write_text(json.dumps([*held, " ".join(["gh", *words])]), encoding="utf-8")


def main(words: Sequence[str]) -> int:
    try:
        said = answered(words)
    except Refused as exc:
        if isinstance(exc, Unknown):
            note_unknown(words)
        sys.stderr.write(exc.said + "\n")
        return exc.code
    sys.stdout.write(said + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
