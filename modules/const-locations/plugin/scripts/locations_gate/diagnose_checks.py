"""The checks of the module's setup, D1 to D11: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.

What the module's own command says is passed on first: D1 runs it as a dry run for each kind, in the copy,
and relays its lines word for word. A check of its own looks only at what those lines leave unsaid: a fault
that an earlier refusal hides (D2, D4), what a refusal does not name (D3), and what the command never reads —
the types of the documents, the folders, Claude Code's settings, the grant, the style of the dials file."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml
from constitution_layer_kit import messages as shared_messages
from constitution_layer_kit.diagnose import processes
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.envelope import id_of_text, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.model import Broken, EnvelopeState, MetaType, Status

from . import diagnose_accepted, filling, granting, homes, messages
from . import diagnose_messages as said
from .diagnose_platform import (
    Settings,
    enabled,
    fits,
    hooks_off,
    mode_of,
    on_the_shell,
    plugin_on_the_shell,
    settings,
)
from .diagnose_reads import as_written, index, own, refusal
from .diagnose_scenarios import SCENARIOS
from .model import HomeClass, HomeRule

CREATE = "new-document.sh"
GRANT = "grant-new-document.sh"
PROBE = "diagnose-probe"  # the stem of every dry run, made free with a number where it is taken
TITLE = "'Diagnose probe'"  # the title of the command as a session writes it, for the rules of D7
FREE_TRIES = 20

# ---------------------------------------------------------------- the dry runs, shared by D1, D2, D4, D7, D8


@dataclass(frozen=True, slots=True)
class DryRun:
    """One dry run of the create command: for a kind, or for a kind that no policy has, which shows what the
    command says before it reads any kind."""

    kind: str | None
    args: tuple[str, ...]
    home: str | None = None  # where the kind's home follows from its territory


def _rule(territory: Sequence[str]) -> HomeRule | None:
    return homes.rule_of(territory) if territory else None


def _home(rule: HomeRule | None, name: str) -> tuple[str | None, str]:
    """The home and the id of a document of that name, where the territory gives a home."""
    if rule is not None and rule.kind is HomeClass.DIRECTORY:
        return homes.directory_home(rule, name), name
    if rule is not None and rule.kind is HomeClass.SEGMENT:
        return homes.segment_home(rule, name), f"{rule.fixed_name.lower()}-{name}"
    return None, name


def _ids(found: Index) -> set[str]:
    """The ids the documents carry; none where one cannot be read, which the command's own refusal tells."""
    try:
        return {doc_id for _, text in found.documents() if (doc_id := id_of_text(text)) is not None}
    except ConfigurationFailure:
        return set()


def _free(project: Project, ids: set[str], rule: HomeRule | None) -> tuple[str, str | None]:
    """A name the command can take: no file stands at its home, in the checkout or in the copy, and no
    document carries its id."""
    for number in range(1, FREE_TRIES + 1):
        name = _named(number)
        home, doc_id = _home(rule, name)
        taken = home is not None and any(os.path.lexists(top / home) for top in (project.root, project.copy))
        if not taken and doc_id not in ids:
            return name, home
    return PROBE, _home(rule, PROBE)[0]  # the command's own refusal then tells it


def _of_kind(project: Project, kind: str, territory: Sequence[str], ids: set[str]) -> DryRun:
    rule = _rule(territory)
    name, home = _free(project, ids, rule)
    given = "--segment" if rule is not None and rule.kind is HomeClass.SEGMENT else "--stem"
    return DryRun(kind, ("--kind", kind, given, name, "--dry-run"), home)


def plan(project: Project, found: Index) -> dict[str, DryRun]:
    """The dry run of each kind, by its id, in the order of the ids."""
    ids = _ids(found)
    policies = found.policies
    return {kind: _of_kind(project, kind, policies[kind].territory, ids) for kind in sorted(policies)}


def _named(number: int) -> str:
    return PROBE if number == 1 else f"{PROBE}-{number}"


def _no_kind(taken: set[str]) -> DryRun:
    """The run for an id that no policy carries: once the command reads the kinds, it refuses that one."""
    kind = next(_named(n) for n in range(1, len(taken) + 2) if _named(n) not in taken)
    return DryRun(None, ("--kind", kind, "--stem", PROBE, "--dry-run"))


def first_run(project: Project) -> DryRun:
    """The dry run whose command line D7 and D8 test: the first kind's, else the one that names no kind."""
    try:
        runs = plan(project, index(project))
    except (CouldNotRun, NothingToLookAt):
        return _no_kind(set())
    return next(iter(runs.values()))


def _ran(project: Project, run: DryRun) -> Ran:
    return project.script(CREATE, *run.args)


def line_of(root: str, args: Sequence[str]) -> str:
    """The command line as a session writes it: the plugin's root, then each argument plain."""
    return " ".join(["sh", f"{root.rstrip('/')}/{granting.COMMAND}", *args])


def _refusal(ran: Ran) -> str:
    """The first line of a refusal, else the first line."""
    return next(
        (line for line in ran.lines if line.startswith("BROKEN: ")), ran.lines[0] if ran.lines else ""
    )


# ---------------------------------------------------------------- what the module itself says


def _no_home(kind: str, territory: Sequence[str]) -> set[str]:
    """The line the command prints for a kind whose territory gives no home; nothing where it gives one."""
    rule = _rule(territory)
    if rule is None:
        return {messages.l5_no_territory(kind).render()}
    if rule.kind is HomeClass.SINGLE:
        return {messages.l5_no_wildcard(kind, rule.pattern).render()}
    if rule.kind is HomeClass.NONE:
        return {messages.l5_no_home(kind, territory).render()}
    return set()


def _entries_of_no_policy(templates: Mapping[str, str], found: Index) -> list[tuple[int, str]]:
    """Each entry of `templates` whose policy is no policy, with its place: the command names the first."""
    return [(place, policy) for place, policy in enumerate(templates) if policy not in found.policies]


def _template_fault(project: Project, top: Path, kind: str, template: str) -> tuple[Broken, str] | None:
    """The refusal the command gives for a kind's template in the checkout or in the copy, read as the command
    reads it, with the file the edit goes in; None where the template can be used."""
    path = top / template
    if not path.is_file():
        return messages.l5_template_missing(kind, template), project.gate.dials_file
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return messages.l5_template_unreadable(kind, template, str(exc)), project.gate.dials_file
    try:
        filling.from_template(source, template, PROBE, "", None, Status.ACTIVE)
    except ConfigurationFailure as exc:
        return exc.broken, template
    return None


def _uncommitted(project: Project) -> set[str]:
    """The files of the checkout that differ from the last commit, the two that the copy takes as they stand
    aside. Where git cannot tell, none."""
    try:
        listed = project.git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    except CouldNotRun:
        return set()
    taken_whole = {project.gate.dials_file, ".claude/settings.local.json"}
    return {entry[3:] for entry in listed.split("\0") if len(entry) > 3} - taken_whole


def _named_in(lines: Sequence[str], paths: set[str]) -> set[str]:
    return {
        path
        for path in paths
        if any(re.search(rf"(?<![\w./-]){re.escape(escaped(path))}(?![\w/-])", line) for line in lines)
    }


def _means(project: Project, found: Index, run: DryRun, ran: Ran) -> str:
    """What a kind's lines mean here."""
    kind = run.kind or ""
    templates = own(project).templates
    if ran.code == 0:
        return said.d1_can_create(kind in templates)
    lines = set(ran.lines)
    territory = found.policies[kind].territory
    if lines & (_no_home(kind, territory) | {messages.l5_no_home(kind, territory).render()}):
        return said.d1_no_home()
    stale = _entries_of_no_policy(templates, found)
    if stale and messages.c5_template_of_no_policy(*stale[0]).render() in lines:
        return said.d1_entry_of_no_policy()
    fault = _template_fault(project, project.copy, kind, templates[kind]) if kind in templates else None
    if fault is not None and fault[0].render() in lines:
        return said.d1_template()
    if run.home is not None and any(
        line.startswith(f"BROKEN: {escaped(run.home)} would also lie in ") for line in lines
    ):
        return said.d1_two_policies()
    return said.d1_refused()


def _before_the_kinds(project: Project) -> tuple[DryRun, Ran, str | None] | None:
    """The run that names no kind, with the checkout's own refusal where in the copy the command read the
    kinds before it refused it; None where it did, and the checkout's own reading of the kinds stands too."""
    found: Index | None = None
    refused = ""
    try:
        found = index(project)
    except NothingToLookAt:
        pass
    except CouldNotRun as exc:
        refused = refusal(exc)
    run = _no_kind(set(found.policies) if found else set())
    ran = _ran(project, run)
    reads_kinds = ran.code == 0 or _no_policy(run.args[1], ran.lines)
    if reads_kinds and found is not None:
        return None
    return run, ran, refused if reads_kinds else None


def d1(project: Project) -> Iterator[Seen]:
    changed = _uncommitted(project)
    early = _before_the_kinds(project)
    if early is not None:
        run, ran, refused = early
        named = _named_in(ran.lines, changed)
        note = said.d1_uncommitted(sorted(named)) if named else ""
        means = said.d1_checkout_differs(refused) if refused is not None else said.d1_cannot_create() + note
        yield said.d1_dry_run(_shown(run), [], ran.lines, means)
        return
    found = index(project)
    groups: dict[tuple[int, tuple[str, ...]], list[DryRun]] = {}
    for run in plan(project, found).values():
        ran = _ran(project, run)
        groups.setdefault((ran.code, ran.lines), []).append(run)
    for (code, lines), runs in groups.items():
        means = _means(project, found, runs[0], Ran(code, lines))
        named = _named_in(lines, changed) if code else set()
        named |= {found.policies[r.kind].path for r in runs if r.kind and _no_policy(r.kind, lines)} & changed
        note = said.d1_uncommitted(sorted(named)) if named else ""
        kinds = [run.kind or "" for run in runs]
        yield said.d1_dry_run(_shown(runs[0]), kinds, lines, means + note)


def _no_policy(kind: str, lines: Sequence[str]) -> bool:
    """Whether the lines refuse the kind as no policy: its policy in the copy is not the checkout's."""
    return any(line.startswith(f"BROKEN: '{kind}' is not a policy: ") for line in lines)


def _shown(run: DryRun) -> str:
    return " ".join([CREATE, *run.args])


# ---------------------------------------------------------------- the kinds and their templates


def d2(project: Project) -> Counted:
    """A kind whose territory gives no home, where the dry run stops before the command looks at the home."""
    found = index(project)
    runs = plan(project, found)
    for kind, run in runs.items():
        territory = found.policies[kind].territory
        expected = _no_home(kind, territory)
        if not expected:
            continue
        ran = _ran(project, run)
        if not expected & set(ran.lines):
            yield said.d2_hidden_home(kind, territory, _refusal(ran))
    return said.d2_looked_at(len(runs))


def d3(project: Project) -> Counted:
    templates = own(project).templates
    if not templates:
        raise NothingToLookAt(said.d0_no_template())
    found = index(project)
    policies = sorted(found.policies)
    stopped = [kind for kind in policies if kind not in templates]
    for place, policy in _entries_of_no_policy(templates, found):
        yield said.d3_entry_of_no_policy(place, policy, policies, stopped)
    return said.d3_looked_at(len(templates))


def d4(project: Project) -> Counted:
    """A template that the dry run of its kind does not reach, read with the command's own code. A template
    whose kind is no policy is D3's."""
    templates = own(project).templates
    if not templates:
        raise NothingToLookAt(said.d0_no_template())
    found = index(project)
    runs = plan(project, found)
    for kind, template in templates.items():
        fault = _template_fault(project, project.root, kind, template) if kind in runs else None
        if fault is None:
            continue
        ran = _ran(project, runs[kind])
        if ran.code == 0 or fault[0].render() in ran.lines:
            continue
        broken, where = fault
        yield said.d4_unreached(kind, template, broken.headline, _refusal(ran), broken.fix, where)
    return said.d4_looked_at(len(templates))


def _type_of(found: Index, path: str) -> str | None:
    text = found.text(path)
    held = parse_envelope(text) if text is not None else None
    return held.text("type") if held is not None and held.state is EnvelopeState.OK else None


def d5(project: Project) -> Counted:
    """The type of the documents of a kind that more than half of them carry, against its template's."""
    templates = own(project).templates
    if not templates:
        raise NothingToLookAt(said.d0_no_template())
    found = index(project)
    for kind, template in templates.items():
        policy = found.policies.get(kind)
        given = _type_of(found, template) if policy is not None else None
        if policy is None or given not in {meta.value for meta in MetaType}:
            continue  # D1, D3 or D4 tells it
        documents = [path for path in policy.claims if path != template]
        types = Counter(kind_of for path in documents if (kind_of := _type_of(found, path)) is not None)
        most = types.most_common(1)
        if most and most[0][1] * 2 > len(documents) and most[0][0] != given:
            yield said.d5_other_type(kind, template, given or "", most[0][0], most[0][1], len(documents))
    return said.d5_looked_at(len(templates))


def d6(project: Project) -> Counted:
    templates = own(project).templates
    found = index(project)
    count = 0
    for kind in sorted(found.policies):
        policy = found.policies[kind]
        rule = _rule(policy.territory)
        if rule is None or rule.kind not in (HomeClass.DIRECTORY, HomeClass.SEGMENT):
            continue
        count += 1
        folder = rule.directory if rule.kind is HomeClass.DIRECTORY else rule.before
        if set(policy.claims) - {templates.get(kind)}:
            continue
        yield said.d6_empty_home(kind, rule.pattern, folder or ".", (project.root / folder).is_dir())
    return said.d6_looked_at(count)


# ---------------------------------------------------------------- Claude Code's settings and the grant


def _commands(project: Project) -> tuple[str, str]:
    """The module's command as a session writes it, to create a document and in a dry run."""
    run = first_run(project)
    root = str(project.gate.plugin_root)
    write = [*run.args[:-1], "--title", TITLE]
    return line_of(root, write), line_of(root, run.args)


def d7(project: Project) -> Iterator[Seen]:
    """A deny or ask rule that fits the command that creates a document wins over the grant's `allow`; plan
    mode, hooks off and the module off leave no grant; a mode or a rule that already lets the command run in
    both its forms leaves the grant nothing to do."""
    held = settings(project)
    commands = _commands(project)
    if (off := hooks_off(held)) is not None:
        yield said.d7_hooks_off(off)
    switches = {p: v for p, v in enabled(held).items() if p.partition("@")[0] == project.gate.namespace}
    if switches and not any(on for on, _ in switches.values()):
        plugin, (_, name) = list(switches.items())[-1]
        yield said.d7_switched_off(plugin, name)
    for one in held:
        if refused := sorted({r for r in one.permissions.deny if fits(r, commands[0])}):
            yield said.d7_denied(refused, one.name)
        if asked := sorted({r for r in one.permissions.ask if fits(r, commands[0])}):
            yield said.d7_asked(asked, one.name)
    mode = mode_of(held)
    if mode is not None and mode[0] == "plan":
        yield said.d7_plan(mode[1])
    if mode is not None and mode[0] == "bypassPermissions":
        yield said.d7_bypass(mode[1])
    for one in held:
        if taken := sorted({r for r in one.permissions.allow if all(fits(r, c) for c in commands)}):
            yield said.d7_allowed(taken, one.name)
    yield from _other_hooks(project, held, commands)


def _other_hooks(project: Project, found: Sequence[Settings], commands: Sequence[str]) -> Iterator[Seen]:
    """The hooks of the settings files and of the other plugins that are on, that run before the command."""
    holders = [said.d7_of_settings(one.name) for one in found if on_the_shell(one.hooks, one.name, commands)]
    unknown: list[tuple[str, str]] = []
    for plugin, (on, name) in enabled(found).items():
        if not on or plugin.partition("@")[0] == project.gate.namespace:
            continue
        try:
            if plugin_on_the_shell(project, plugin, commands):
                holders.append(said.d7_of_plugin(plugin, name))
        except CouldNotRun as exc:
            unknown.append((plugin, str(exc)))
    if holders:
        yield said.d7_other_hooks(holders)
    if unknown:
        raise CouldNotRun(said.d7_unknown(unknown))


def _granted(project: Project, root: str, event: str) -> Ran:
    """The grant, in the copy, as a session's hook runs it: the plugin's root in `CLAUDE_PLUGIN_ROOT`, the
    `python3` a session meets, and no folder for its log."""
    command = ["sh", str(project.scripts / GRANT)]
    env = processes.as_a_session(project.env) | {"CLAUDE_PLUGIN_ROOT": root}
    if project.env.get("PYTHONPATH"):
        project.limit(shared_messages.o9_python_path())
    done = processes.answer(command, project.copy, processes.SCRIPT_SECONDS, env, event)
    text = os.fsdecode(done.stdout + done.stderr).replace(str(project.copy), str(project.root))
    if done.returncode not in (0, 1, 2):
        raise CouldNotRun(shared_messages.o8_script_ended(GRANT, done.returncode, text.strip()))
    return Ran(done.returncode, tuple(line for line in text.split("\n") if line.strip()))


def _allows(lines: Sequence[str]) -> bool:
    for line in lines:
        try:
            held: object = json.loads(line)
        except ValueError:
            continue
        answer = held.get("hookSpecificOutput") if isinstance(held, dict) else None
        if isinstance(answer, dict) and answer.get("permissionDecision") == "allow":
            return True
    return False


def d8(project: Project) -> Iterator[Seen]:
    """The grant reads no dials and no repository: its answer rests on the plugin's root, `python3` and the
    shared package alone."""
    root = str(project.gate.plugin_root)
    command = line_of(root, first_run(project).args)
    event = {
        "hook_event_name": granting.PRE_TOOL_USE,
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    ran = _granted(project, root, json.dumps(event))
    if ran.code != 0:
        means = said.d8_fails()
    elif _allows(ran.lines):
        means = said.d8_allows()
    else:
        means = said.d8_silent(granting.ROOT.fullmatch(root) is not None)
    yield said.d8_answer(ran.lines, means)


def d9(project: Project) -> Iterator[Seen]:
    root = str(project.gate.plugin_root)
    if granting.ROOT.fullmatch(root) is None:
        signs = list(dict.fromkeys(re.findall(r"[^A-Za-z0-9_./@+-]", root)))
        yield said.d9_root(root, signs)


# ---------------------------------------------------------------- the dials file


def d10(project: Project) -> Iterator[Seen]:
    """Read with YAML's own composer, which keeps how each list is written. An empty list can be written in
    flow style alone, so it is left out."""
    as_written(project)
    text = project.text(project.gate.dials_file) or ""
    try:
        top = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as exc:
        raise CouldNotRun(said.d10_unreadable(str(exc).replace("\n", " "))) from exc
    lists = [
        value
        for _, space in (top.value if isinstance(top, yaml.MappingNode) else [])
        if isinstance(space, yaml.MappingNode)
        for key, value in space.value
        if isinstance(key, yaml.ScalarNode) and key.value == "territory"
        if isinstance(value, yaml.SequenceNode) and value.value
    ]
    if not lists:
        raise NothingToLookAt(said.d10_no_territory())
    if not any(value.flow_style for value in lists):
        yield said.d10_block_style(len(lists))


def d11(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(said.d11_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return said.d11_looked_at(len(value)) if isinstance(value, list) else ""


CHECKS = (
    Check("D1", "what the create command says in a dry run of each kind", d1),
    Check("D2", "each kind has a home, where D1's line does not say it", d2),
    Check("D3", "each entry of `templates` names a policy", d3),
    Check("D4", "each template that a dry run does not reach can be used", d4),
    Check("D5", "each template gives the type its kind's documents carry", d5),
    Check("D6", "each folder of a home holds a document", d6),
    Check("D7", "Claude Code's settings let the command run through the grant", d7),
    Check("D8", "the grant's answer for the module's command", d8),
    Check("D9", "the grant can take the plugin's folder", d9),
    Check("D10", "the style of the territory lines in the dials file", d10),
    Check("D11", "each entry of `accepted` names a wrong end of a scenario", d11),
)
