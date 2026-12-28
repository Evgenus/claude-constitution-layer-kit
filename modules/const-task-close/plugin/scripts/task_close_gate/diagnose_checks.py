"""The checks of the module's setup, D1 to D16: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module."""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence

import yaml
from constitution_layer_kit.diagnose import accepted, ci, claude
from constitution_layer_kit.diagnose.claude import SHARED, USERS, can_answer, plugin_can_answer
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.rules import fits
from constitution_layer_kit.envelope import load_yaml, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import STOP, MetaType, Severity, Status
from constitution_layer_kit.repository import is_markdown

from . import dials, history, messages
from .diagnose_reads import RELAYS, own, pairs
from .diagnose_scenarios import SCENARIOS
from .model import DEFAULT_KEY, DEFAULT_REMOTE, SCAN, Declaration, Pair

OWED = "none of its document(s)"  # in the red of a pair whose page did not change
EXAMINED = "pair(s) examined"  # in the scan's last line wherever it read a map
NO_COMMIT = f"{EXAMINED} over 0 commit(s)"  # there where it had no change to look at
LANDED = 12  # how many landed changes D9 looks back over, at most
FOLDERS = 8  # how many folders D6 names
PROBE = "diagnose-probe.tmp"
PLATFORM = claude.Reader("change D10 to D15", (STOP,))

# ---------------------------------------------------------------- the scan and the coverage map


def d1(project: Project) -> Iterator[Seen]:
    ran = project.script(SCAN, "--scan")
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    if ran.code == 1:
        means = messages.d1_stops()
    elif any(line.startswith("RED: ") and OWED in line for line in ran.lines):
        means = messages.d1_owes()
    elif ran.code == 2:
        means = messages.d1_wrong_line()
    elif messages.f9_scan_tail_empty() in ran.lines[-1]:
        means = messages.d1_map_off()
    elif EXAMINED not in ran.lines[-1]:
        means = messages.d1_does_nothing()
    elif NO_COMMIT in ran.lines[-1]:
        means = messages.d1_no_change()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def d2(project: Project) -> Counted:
    """Each pattern of `code`, and whether `working_files` reaches anything, which no other check looks at."""
    working = own(project).working_files
    if working and not project.match(working, project.tracked):
        yield messages.d2_no_working_files(working)
    for pair in pairs(project):
        for pattern in pair.code:
            hit = project.match([pattern], project.tracked)
            if pattern.startswith("!") or hit - set(pair.docs):
                continue
            if hit:
                yield messages.d2_own_page_alone(pattern, pair.name, sorted(hit))
            else:
                yield messages.d2_reaches_nothing(
                    pattern, pair, len(project.tracked), _closer(project, pattern)
                )
    return messages.d2_looked_at(sum(len(pair.code) for pair in pairs(project)))


def _closer(project: Project, pattern: str) -> str | None:
    """The pattern without a leading `./`, or in the case the files have, where that reaches a file."""
    plain = pattern.removeprefix("./")
    if plain != pattern and project.match([plain], project.tracked):
        return messages.d2_write_it_as(plain)
    lowered = {path.lower(): path for path in project.tracked}
    hit = sorted(project.match([plain.lower()], list(lowered)))
    return messages.d2_write_the_case(lowered[hit[0]]) if hit else None


def d3(project: Project) -> Counted:
    """A file that a `!` line names and that stays in the pair; then a `!` line with no work to do."""
    lines = [p for pair in pairs(project) for p in pair.code if p.startswith("!")]
    if not lines:
        raise NothingToLookAt(messages.d3_no_negation())
    for pair in pairs(project):
        reached = project.match(pair.code, project.tracked)
        stuck: dict[str, list[str]] = {}
        for place, pattern in enumerate(pair.code):
            if not pattern.startswith("!"):
                continue
            meant = project.match([pattern[1:]], project.tracked)
            works = project.match(pair.code[:place] + pair.code[place + 1 :], project.tracked) != reached
            upto = project.match(pair.code[: place + 1], project.tracked) if works else reached
            if meant & reached & upto:  # a later line may take a file in again on purpose
                stuck[pattern] = sorted(meant & reached & upto)
            elif not works:
                takes = [p for p in pair.code if not p.startswith("!")]
                twin = meant & project.match(takes, project.tracked)
                saw = messages.d3_same_work if twin else messages.d3_nothing_to_take
                yield saw(pattern, pair.name)
        if stuck:
            yield messages.d3_stays_in(stuck, pair.name, _list_that_works(project, pair.code))
    return messages.d3_looked_at(len(lines))


def _list_that_works(project: Project, code: tuple[str, ...]) -> str | None:
    """One list for the whole pair: `/*` for `/**`, and the `!` lines last. It is offered only where it is
    seen to take out what they name, and nothing else."""
    takes = [p for p in code if not p.startswith("!")]
    leaves = [p.removesuffix("**") if p.endswith("/**") else p for p in code if p.startswith("!")]
    better = [re.sub(r"/\*\*$", "/*", p) for p in takes] + leaves
    meant = project.match([p[1:] for p in code if p.startswith("!")], project.tracked)
    if project.match(better, project.tracked) != project.match(takes, project.tracked) - meant:
        return None
    return messages.d3_list_that_works(better)


def d4(project: Project) -> Iterator[Seen]:
    for pair in pairs(project):
        reached = project.match(pair.code, project.tracked)
        wanted = [p for p in pair.code if not p.startswith("!")]
        if reached - set(pair.docs) or (wanted and not project.match(wanted, project.tracked)):
            continue  # it has a code file, or no line of it reaches any file, which D2 says
        yield messages.d4_never_asks(pair.name, only_pages=bool(reached))


def d5(project: Project) -> Iterator[Seen]:
    for pair in pairs(project):
        odd: dict[str, list[str]] = defaultdict(list)
        for doc in pair.docs:
            text = _page(project, doc)
            why = None if text is None else _no_page_of_today(doc, text)  # None: the scan says it
            if why is not None:
                odd[why].append(doc)
        for why, docs in odd.items():
            yield messages.d5_other_page(pair.name, docs, why)


def _page(project: Project, path: str) -> str | None:
    """A page as it stands in the tree, or in HEAD where the tree lacks it: deleted, or not checked out."""
    text = project.text(path)
    if text is None and project.ask("rev-parse", "--verify", "--quiet", f"HEAD:{path}"):
        return project.git("cat-file", "blob", f"HEAD:{path}")
    return text


def _no_page_of_today(path: str, text: str) -> str | None:
    """Why a file of `docs` does not say that it is a page of how things are now, or None."""
    envelope = parse_envelope(text)
    kind, status = envelope.text("type"), envelope.text("status")
    if not is_markdown(path):
        return messages.d5_no_markdown()
    if kind is None:
        return messages.d5_no_type()
    if kind != MetaType.CURRENT_STATE:
        return messages.d5_other_type(kind)
    return messages.d5_inactive() if status == Status.INACTIVE else None


def d6(project: Project) -> Iterator[Seen]:
    described: set[str] = set()
    for pair in own(project).coverage:
        described |= project.match(pair.code, project.tracked) | set(pair.docs)
    folders = Counter(_folder(path) for path in project.tracked)
    left = Counter(_folder(path) for path in project.tracked if path not in described)
    if left:
        named = [(name, count, folders[name]) for name, count in left.most_common(FOLDERS)]
        more = len(left) - len(named)
        yield messages.d6_in_no_pair(left.total(), len(project.tracked), named, more)


def _folder(path: str) -> str:
    head, slash, _ = path.partition("/")
    return head if slash else ""


# ---------------------------------------------------------------- the trunk and the landed changes


def d7(project: Project) -> Iterator[Seen]:
    read = own(project)
    trunk, remote, remotes = read.trunk, read.trunk_remote, project.git("remote").splitlines()
    default = project.ask("symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD")
    default = default.removeprefix(f"{remote}/")
    places = (f"refs/heads/{trunk}", f"refs/remotes/{remote}/{trunk}")
    if remote not in remotes and (remotes or remote != DEFAULT_REMOTE):
        yield messages.d7_no_remote(remote, remotes, trunk)
    if not any(project.ask("rev-parse", "--verify", "--quiet", place) for place in places):
        yield messages.d7_no_branch(trunk, remote, default)
    elif default and default != trunk:
        yield messages.d7_other_default(trunk, remote, default)
    elif remote in remotes and not default:
        raise CouldNotRun(messages.d7_default_unknown(remote, trunk))


def d8(project: Project) -> Counted:
    """The newest commits come first. A right line ends the search for lines under another key: the older
    ones were mended since."""
    names, key, file = {p.name for p in pairs(project)}, own(project).declaration_key, project.gate.dials_file
    # `--no-textconv`: `-G` would start the program that `.gitattributes` names for the file
    since = project.ask("log", "-1", "--format=%H", "--no-textconv", "-Gdeclaration_key", "--", file)
    late = set(project.git("rev-list", f"{since}..HEAD" if since else "HEAD").split())
    under: list[Declaration] = []
    strays: dict[str, list[str]] = defaultdict(list)
    right = False
    for commit, used, said in _declarations(project):
        if used.lower() == key.lower():
            under.append(said)
            right = right or bool(said.pair in names and said.reason)
        elif not right and said.pair in names and said.reason and commit in late:
            strays[used].append(commit[:9])
    other = [said for said in under if said.pair not in names and not said.reason]
    if len(other) * 2 > len(under):
        yield messages.d8_no_declarations(key, len(other), len(under), other[0].where, key == DEFAULT_KEY)
    for used, commits in strays.items():
        yield messages.d8_other_key(key, used, commits)
    return messages.d8_looked_at(len(under), key)


def _declarations(project: Project) -> Iterator[tuple[str, str, Declaration]]:
    """Every trailer of the history read as a declaration, with its commit and its key. An empty one is passed
    over, as the gate does."""
    for line in project.git("log", "--format=%H%x00%(trailers:only,unfold,separator=%x00)").split("\n"):
        commit, *trailers = line.split("\0")
        for trailer in trailers:
            key, _, value = trailer.partition(":")
            if value.strip():
                yield commit, key, history.declaration(f"commit {commit[:9]}", value.strip())


def _scan_calls(project: Project) -> dict[str, list[str]]:
    """By the file that a shell runs first, or by the one that it starts."""
    first, started = (ci.calls(project, name, "--scan") for name in (SCAN, SCAN.replace(".sh", ".py")))
    return {path: first.get(path, []) + started.get(path, []) for path in {**first, **started}}


def d9(project: Project) -> Counted:
    commits, cut = _landed(project)
    in_description = any("--body" in line for lines in _scan_calls(project).values() for line in lines)
    for commit in commits:
        short, _, subject = project.in_copy("log", "-1", "--format=%h %s", commit).strip().partition(" ")
        ran = project.script(SCAN, "--scan", "--change", commit)
        if ran.code == 1:
            raise CouldNotRun(ran.lines[0])
        for line in ran.lines:
            if not line.startswith("RED: ") or " finding(s) — " in line:
                continue
            pair = next((p for p in pairs(project) if line.startswith(f"RED: {p.name}: the change ")), None)
            since = _since(project, commit, pair) if pair else []
            if in_description:
                since.append(messages.d9_in_description())
            docs = pair.docs if pair else ()
            yield messages.d9_landed_red(short, subject, line, commit != commits[0], since, docs)
    if cut is not None:
        raise CouldNotRun(messages.d9_history_ends(cut[:9]))
    return messages.d9_looked_at(len(commits))


def _since(project: Project, commit: str, pair: Pair) -> list[str]:
    """What may have settled a red change of a pair: a page changed just before it or later, or a later
    no-impact line."""
    copy, trunk = project.copy, _trunk(project)
    parent = history.first_parent(copy, commit)
    start = (history.first_parent(copy, parent) or parent) if parent else commit
    near = int(project.in_copy("rev-list", "--count", f"{start}..{trunk}", "--", *pair.docs))
    found = [messages.d9_page_changed(near)] if near else []
    later = history.trailers(copy, history.make_range(copy, commit, trunk), own(project).declaration_key)
    if any(said.pair == pair.name and said.reason for said in later):
        found.append(messages.d9_reason_given())
    return found


def _trunk(project: Project) -> str:
    read = own(project)
    found = history.fresher(project.copy, *history.trunk_tips(project.copy, read.trunk, read.trunk_remote))
    if found is None:
        raise CouldNotRun(messages.d9_no_trunk(read.trunk))
    return found


def _landed(project: Project) -> tuple[list[str], str | None]:
    """The last landed changes, as far back as the map and the key were those of today: an older change was
    never judged by them. The scan looks at no change without a commit before it, and is green there. So the
    first commit is left out, and the one a shallow clone begins with is handed over apart."""
    today = (pairs(project), own(project).declaration_key)
    found: list[str] = []
    listed = project.in_copy("rev-list", "--first-parent", "-n", str(LANDED), _trunk(project)).split()
    for commit in listed:
        if _map_at(project, commit) != today:
            break
        if commit == listed[-1] and history.first_parent(project.copy, commit) is None:
            head = project.in_copy("cat-file", "commit", commit).partition("\n\n")[0]
            if "\nparent " in head:  # the commit names a parent that git does not hold
                return found, commit
            if not found:
                raise NothingToLookAt(messages.d9_first_commit())
            return found, None
        found.append(commit)
    if not found:
        raise NothingToLookAt(messages.d9_map_is_new())
    return found, None


def _map_at(project: Project, commit: str) -> tuple[tuple[Pair, ...], str] | None:
    try:
        held = load_yaml(project.in_copy("show", f"{commit}:{project.gate.dials_file}"))
        mine = held.get(project.gate.namespace) if isinstance(held, dict) else None
        read = dials.parse(mine if isinstance(mine, dict) else {})
    except (CouldNotRun, ConfigurationFailure, yaml.YAMLError, RecursionError):
        return None
    return read.coverage, read.declaration_key


# ---------------------------------------------------------------- the end of a turn


def d10(project: Project) -> Counted:
    """`git status` starts no filter and looks into no submodule here: both can start a program of the
    project. So a file under a filter is not compared, and a change inside a submodule is not seen."""
    PLATFORM.hooks_run(project)
    warns = _warns(project)
    ask = ("--porcelain", "-z", "--no-renames", "--untracked-files=all", "--ignore-submodules=dirty")
    listed = [(entry[:2], entry[3:]) for entry in project.git("status", *ask).split("\0") if entry]
    committed = int(project.ask("log", "-1", "--format=%ct") or 0)
    changed = [path for state, path in listed if state == " M"]
    fields = project.git("check-attr", "-z", "--stdin", "filter", stdin="\0".join(changed)).split("\0")
    unknown = [p for p, value in zip(fields[::3], fields[2::3], strict=False) if value != "unspecified"]
    old: list[str] = []
    new: list[str] = []
    for state, path in listed:
        place = project.root / path
        stood = state == "??" and os.path.lexists(place) and place.lstat().st_mtime < committed
        if path not in unknown:
            (old if stood else new).append(path)
    if old:
        yield messages.d10_old_files(old, warns)
    if new:
        yield messages.d10_open_work(new, warns)
    if unknown:
        raise CouldNotRun(messages.d10_under_a_filter(unknown))
    return messages.d10_looked_at(submodules=".gitmodules" in project.tracked)


def _warns(project: Project) -> bool:
    own(project)
    return project.dials is not None and project.dials.severity is Severity.WARN


def _turn_ends(project: Project) -> Ran:
    """The module's hook at the end of a turn, in the copy."""
    event = {
        "hook_event_name": STOP,
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
        "stop_hook_active": False,
        "background_tasks": [],
    }
    return project.script(SCAN, stdin=json.dumps(event))


def d11(project: Project) -> Iterator[Seen]:
    PLATFORM.hooks_run(project)
    clean = _turn_ends(project)
    if clean.code == 1:
        yield messages.d11_hook_breaks(clean.lines[0])
        return
    warns = _warns(project)
    if project.in_copy("status", "--porcelain").strip() or clean.code != 0:
        raise CouldNotRun(messages.d11_copy_not_clean())
    try:
        with (project.copy / PROBE).open("x", encoding="utf-8") as probe:  # never through a link
            probe.write("probe\n")
    except FileExistsError as exc:
        raise CouldNotRun(messages.d11_probe_taken(PROBE)) from exc
    try:
        if not project.in_copy("status", "--porcelain", "--untracked-files=all").strip():
            raise CouldNotRun(messages.d11_probe_ignored())
        dirty = _turn_ends(project)
    finally:
        (project.copy / PROBE).unlink()
    told = dirty.code == 0 and "systemMessage" in " ".join(dirty.lines) if warns else dirty.code == 2
    if not told:
        yield messages.d11_hook_is_silent(dirty.code, dirty.lines[0] if dirty.lines else "")


def d12(project: Project) -> Iterator[Seen]:
    PLATFORM.hooks_run(project)
    if _warns(project):
        yield messages.d12_warns()


# ---------------------------------------------------------------- the project's other settings

# A command the module teaches, and the rule its install note gives for it.
TAUGHT = {
    "git add -- a": "Bash(git add *)",
    "git commit -m a": "Bash(git commit *)",
    "git stash push -u -m a -- a": "Bash(git stash push *)",
    "git reset -q -- a": "Bash(git reset -q -- *)",
}
CLAUDE_IN_CI = re.compile(
    r"\bclaude(?:-code)?(?:@\S+)?\s(?:.*\s)?(?:-p|--print)\b|anthropics/claude-code-action"
)
MAY_ALREADY = re.compile(r"(?<!dis)allowed-?_?tools|permission-mode|skip-permissions", re.IGNORECASE)


def d13(project: Project) -> Iterator[Seen]:
    """A session in CI has the tracked settings file alone; one here has the user's and the local one too."""
    read = PLATFORM.settings(project)
    held = {one.name: one.permissions for one in read}
    scan = f'Bash(sh "{project.scripts / SCAN}" *)'
    taught = {**TAUGHT, f'sh "{project.scripts / SCAN}" --scan': scan}
    mode, _ = claude.mode_of(read) or ("", "")
    here = [messages.d13_mode(mode)] if mode == "dontAsk" else []
    here += [messages.d13_denies_unasked()] if held[USERS].denies_unasked else []
    files = ci.ci_files(project)
    alone = [p for p, text in files.items() if CLAUDE_IN_CI.search(text) and not MAY_ALREADY.search(text)]
    for name, rules in held.items():
        if refused := _that_fit(rules.deny, taught):
            yield messages.d13_denied(refused, name)
        if asked := _that_fit(rules.ask, taught):
            yield messages.d13_asked(asked, name, bool(here or (alone and name == SHARED)))
    shared = held[SHARED].allow if SHARED in project.tracked else ()
    allowed = shared if alone else [rule for rules in held.values() for rule in rules.allow]
    missing = [rule for command, rule in taught.items() if not any(fits(r, command) for r in allowed)]
    if alone and not missing:
        yield messages.d13_needs_trust(SHARED, alone)
    if not missing or (mode == "bypassPermissions" and not alone):
        return
    cannot_ask = [*([messages.d13_ci(alone)] if alone else []), *here]
    wanted = list(taught.values()) if alone else missing  # there the rules of the file do not count either
    yield messages.d13_no_rule(
        len(missing), len(taught), wanted, cannot_ask, SHARED if alone else "", scan in wanted, list(held)
    )


def _that_fit(rules: Sequence[str], taught: dict[str, str]) -> list[str]:
    """The rules of `deny` or `ask` that fit a command the module teaches."""
    return sorted({rule for rule in rules if any(fits(rule, command, stops=True) for command in taught)})


# What D14 looks for in a CI file, as it is written there.
WHOLE_HISTORY = re.compile(r"fetch-depth: *['\"]?0\b|--unshallow")
DEPTH = re.compile(r"fetch-depth: *(?:\$\{\{.*?\}\}|['\"]?[\w.-]+['\"]?)")
DROPS_A_RED = re.compile(r"\|\| *(?:true\b|:|exit 0\b)")
GOES_ON = re.compile(r"continue-on-error: *['\"]?true\b['\"]?", re.IGNORECASE)


def _by_form(texts: Mapping[str, str], form: re.Pattern[str]) -> list[tuple[list[str], list[str]]]:
    """The forms of a setting as files write them, each set of forms with the files that hold it."""
    found: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for path, text in texts.items():
        found[tuple(dict.fromkeys(form.findall(text)))].append(path)
    return [(list(forms), files) for forms, files in found.items()]


def _runs(node: object, names: Sequence[str], seen: set[int]) -> bool:
    """Whether a part of a CI file names one of these in a text that may be a command."""
    if isinstance(node, str):
        return any(name in node for name in names)
    if not isinstance(node, dict | list) or id(node) in seen:  # an alias may stand in itself
        return False
    seen.add(id(node))
    below = node if isinstance(node, list) else [v for k, v in node.items() if str(k) not in ci.NO_COMMAND]
    return any(_runs(each, names, seen) for each in below)


def _scan_goes_on(text: str, names: Sequence[str]) -> bool:
    """Whether a step or a job that runs the scan holds `continue-on-error: true`. It is the part of the file
    that holds the key, and its text names the scan's script or the file that calls it. A file that YAML
    cannot read holds none."""
    try:
        parts, seen = [load_yaml(text)], set[int]()
    except yaml.YAMLError:
        return False
    while parts:
        part = parts.pop()
        if not isinstance(part, dict | list) or id(part) in seen:
            continue
        seen.add(id(part))
        if isinstance(part, dict) and str(part.get("continue-on-error")).lower() == "true":
            if _runs(part, names, set()):
                return True
        parts += part if isinstance(part, list) else part.values()
    return False


def d14(project: Project) -> Iterator[Seen]:
    """Read as text. It does not tell the jobs of one workflow apart, and knows the history's depth on GitHub
    alone."""
    held, calls = ci.ci_files(project), _scan_calls(project)
    if not calls:
        yield from ci.uncalled(project, SCAN, "--scan", messages.d14_no_ci(), messages.d14_no_call())
        return
    named = [re.sub(r"/action\.ya?ml$", "", path) for path in calls]  # a workflow names an action's folder
    carry = [p for p, text in held.items() if p in calls or any(name in text for name in named)]
    if any(not p.startswith(".github/") or held[p].count("runs-on:") > 1 for p in carry):
        project.limit(messages.d14_github_alone())
    project.limit(messages.d14_reads_text())
    workflows = {p: held[p] for p in carry if p.startswith(".github/workflows/")}
    short = {p: text for p, text in workflows.items() if not WHOLE_HISTORY.search(text)}
    for depths, files in _by_form(short, DEPTH):
        yield messages.d14_short_history(files, depths)
    called = {path: "\n".join(lines) for path, lines in calls.items()}
    if not any("--since" in text or "--change" in text for text in called.values()):
        yield messages.d14_no_base(list(calls), own(project).trunk)
    for forms, files in _by_form(called, DROPS_A_RED):
        if forms:
            yield messages.d14_cannot_stop(files, forms)
    names = (SCAN, SCAN.replace(".sh", ".py"), *named)
    goes_on = {p: held[p] for p in carry if _scan_goes_on(held[p], names)}
    for forms, files in _by_form(goes_on, GOES_ON):
        if forms:
            yield messages.d14_goes_on(files, forms)


def d15(project: Project) -> Iterator[Seen]:
    """Hooks that managed settings, a skill or an agent file declare are not read."""
    held = PLATFORM.hooks_run(project)
    declared = re.compile(r"\.claude/(agents/[^/]+|skills/.+/SKILL)\.md")
    files = ci.texts(project, [path for path in project.tracked if declared.fullmatch(path)])
    if any(re.search(r"(?m)^hooks:", text) for text in files.values()):
        project.limit(messages.d15_declared_elsewhere())
    found = [messages.d15_of_settings(one.name) for one in held if can_answer(one.hooks, one.name, STOP)]
    unknown: list[tuple[str, str]] = []
    for plugin, (on, where) in claude.enabled(held).items():
        if not on or plugin.partition("@")[0] == project.gate.namespace:
            continue
        try:
            holds, listed = plugin_can_answer(project, plugin, STOP)
        except CouldNotRun as exc:
            unknown.append((plugin, str(exc)))
            continue
        if holds:
            found.append(messages.d15_of_plugin(plugin, listed, where))
    if found:
        yield messages.d15_other_hooks(found)
    if unknown:
        raise CouldNotRun(messages.d15_unknown(unknown))


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "each pattern of `code` reaches a file", d2),
    Check("D3", "each `!` pattern takes a file out", d3),
    Check("D4", "each pair has a code file besides its own pages", d4),
    Check("D5", "each page of `docs` says how things are now", d5),
    Check("D6", "which files no pair describes", d6),
    Check("D7", "git knows the branch and the remote that the settings name", d7),
    Check("D8", "the no-impact lines in history use the key of the settings", d8),
    Check("D9", "the last landed changes pass the scan", d9),
    Check("D10", "the tree is clean before a session starts", d10),
    Check("D11", "the turn-end hook runs, and reports a new file", d11),
    Check("D12", "whether the turn-end hook asks the session", d12),
    Check("D13", "the permission rules let a session do what the module asks", d13),
    Check("D14", "CI runs the scan", d14),
    Check("D15", "no other hook can take the first turn end", d15),
    accepted.check("D16", SCENARIOS.scenarios, RELAYS),
)
