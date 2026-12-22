"""The checks of the module's setup, D1 to D11: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan and hooks already say is passed on first; a check of its own looks only at what they
leave unsaid: a policy with no territory, a namespace the scan takes for a module's, territories that would
overlap at the first document, one dead pattern beside a live one, and a negated pattern that takes nothing
out."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from itertools import combinations

from constitution_layer_kit.diagnose.model import Check, Counted, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.index import Index
from constitution_layer_kit.model import Policy, Severity

from . import diagnose_accepted, messages
from .diagnose_platform import hooks_run
from .diagnose_reads import (
    POINTER,
    SCAN,
    as_written,
    ci_files,
    claimed_by,
    index,
    namespace_as_written,
    probes,
    read_dials,
    scan_calls,
)
from .diagnose_scenarios import SCENARIOS

NO_DOCUMENT = " 0 documents examined"  # in the scan's green where nothing is claimed
NONE_GOVERNED = ": 0 governed document(s) examined"  # in its green where the territories claim no file
PROBE_TEXT = "A line written by the check of the module's setup, with no envelope.\n"
TERRITORY = "territory"

# ---------------------------------------------------------------- what the module itself says


def d1(project: Project) -> Iterator[Seen]:
    ran = project.script(SCAN, "--scan")
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    count = [line for line in ran.lines if line.startswith("GREEN: ")]
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif any(NO_DOCUMENT in line or NONE_GOVERNED in line for line in count):
        means = messages.d1_checks_nothing()
    elif any(line.startswith("note: ") for line in ran.lines):
        means = messages.d1_notes()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def d2(project: Project) -> Iterator[Seen]:
    """The pointer line at a session's start and at a subagent's start, as the hooks print it. Where hooks are
    off or the module is switched off, no session is told it, and the check says why."""
    hooks_run(project)
    for event, args in (("SessionStart", ()), ("SubagentStart", ("--subagent",))):
        given = {"hook_event_name": event, "cwd": str(project.copy), "session_id": "diagnose"}
        ran = project.script(POINTER, *args, stdin=json.dumps(given))
        if ran.code != 0 or not ran.lines:
            yield messages.d2_start_breaks(event, ran.code, ran.lines)
        else:
            yield messages.d2_start_line(event, ran.lines)


def d3(project: Project) -> Counted:
    """The gate in a copy, on a document with no envelope at a path that one policy claims and no file holds.
    It must refuse the write, or report it where `severity` is `warn`."""
    hooks_run(project)
    found = index(project)
    probe = _probe(project, found)
    if probe is None:
        raise NothingToLookAt(messages.d3_no_path())
    path, policy = probe
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(project.copy / path), "content": PROBE_TEXT},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    ran = project.script(SCAN, stdin=json.dumps(event))
    said = "\n".join(ran.lines)
    red = messages.d3_red_line(path)
    warns = read_dials(project).severity is Severity.WARN
    told = (ran.code == 0 and red in said and "additionalContext" in said) if warns else ran.code == 2
    if ran.code == 1:
        yield messages.d3_gate_breaks(ran.lines[0] if ran.lines else "")
    elif not told or red not in said:
        yield messages.d3_gate_is_silent(path, policy, ran.code, ran.lines[:1])
    return messages.d3_looked_at(path, policy)


def _probe(project: Project, found: Index) -> tuple[str, str] | None:
    """A path that exactly one policy claims and that no file holds: first beside a document the policy
    claims, then one made from its patterns. The root policy's territory comes last."""
    taken = set(found.paths)
    policies = sorted(found.policies.values(), key=lambda p: (p.id == found.root_id, p.id))
    for policy in policies:
        near = sorted(
            {os.path.join(os.path.dirname(rel), f"{messages.PROBE_NAME}.md") for rel in policy.claims}
        )
        made = [
            path for pattern in policy.territory if not pattern.startswith("!") for path in probes(pattern)
        ]
        for path in [*near, *made]:
            if path in taken:
                continue
            holders = [
                p.id for p in found.policies.values() if claimed_by(project.matcher, p.territory, [path])
            ]
            if holders == [policy.id]:
                return path, policy.id
    return None


def d4(project: Project) -> Iterator[Seen]:
    if read_dials(project).severity is not Severity.WARN:
        return
    ran = project.script(SCAN, "--scan")
    yield messages.d4_warns(ran.code == 0)


# ---------------------------------------------------------------- the policies and their territories


def d5(project: Project) -> Counted:
    """A policy whose territory is empty governs no document by its path. Its namespace may be missing, or
    hold the key under a name that is nearly `territory`."""
    found = index(project)
    for policy in sorted(found.policies.values(), key=lambda p: p.id):
        if policy.territory:
            continue
        held = namespace_as_written(project, policy.id)
        near = (
            sorted(key for key in held if isinstance(key, str) and _near(key))
            if isinstance(held, dict)
            else []
        )
        if near:
            yield messages.d5_misspelt(policy.id, policy.path, near[0])
        elif isinstance(held, dict) and TERRITORY in held and held[TERRITORY] == []:
            yield messages.d5_empty(policy.id, policy.path)
        elif isinstance(held, dict) and TERRITORY in held:  # the gate reads no list of patterns there
            yield messages.d5_no_list(policy.id, policy.path)
        elif held is None:
            yield messages.d5_no_namespace(policy.id, policy.path)
        else:
            yield messages.d5_no_territory(policy.id, policy.path)
    return messages.d5_looked_at(len(found.policies))


def _near(key: str) -> bool:
    """A key that is not `territory` and reads as it: in another case, with one sign more or less, or two
    signs changed."""
    if key == TERRITORY:
        return False
    plain = key.lower().strip(" _-")
    return (
        plain in ("territories", "teritory", "territorry", "terrritory") or _distance(plain, TERRITORY) <= 2
    )


def _distance(one: str, other: str) -> int:
    """How many signs must be added, taken out or changed to make one word the other."""
    row = list(range(len(other) + 1))
    for i, sign in enumerate(one, 1):
        last, row[0] = row[0], i
        for j, against in enumerate(other, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (sign != against))
    return row[-1]


def d6(project: Project) -> Iterator[Seen]:
    """A namespace whose name starts with the module prefix, that declares a territory and that has no policy
    document behind it. The scan takes it for a module's and gives no note N2, so it claims nothing unseen."""
    found = index(project)
    held = read_dials(project)
    for name, namespace in sorted(held.namespaces.items()):
        if name.startswith(held.module_prefix) and namespace.territory and name not in found.policies:
            yield messages.d6_prefixed(name, list(namespace.territory), held.module_prefix)


def d7(project: Project) -> Counted:
    """Two territories that would both claim a document no file holds yet, tried on paths made up from their
    patterns: each pattern's own, and the folder of one with the name of another. Where a file lies in both,
    the scan is red with F7 already, and D1 says it."""
    found = index(project)
    policies = sorted(found.policies.values(), key=lambda p: p.id)
    pairs = 0
    for one, other in combinations(policies, 2):
        if not one.territory or not other.territory:
            continue
        pairs += 1
        if set(one.claims) & set(other.claims):
            continue
        alone = {
            path for p in (*one.territory, *other.territory) if not p.startswith("!") for path in probes(p)
        }
        # each folder on the way of one made-up path, with each end of another: a pattern of a folder and
        # one of names meet there, `<a>/**` and `<b>/**/<c>/*.md` at `<a>/<c>/<name>.md`
        made = sorted(
            {
                os.path.join(folder, end)
                for a in alone
                for b in alone
                for folder in _folders(a)
                for end in _ends(b)
            }
        )
        both = claimed_by(project.matcher, one.territory, made) & claimed_by(
            project.matcher, other.territory, made
        )
        if both:
            shortest = min(both, key=lambda path: (len(path), path))
            yield messages.d7_overlap(one.id, list(one.territory), other.id, list(other.territory), shortest)
    return messages.d7_looked_at(pairs)


def _folders(path: str) -> list[str]:
    """Each folder on the way to a path, the top one first: the top, then each folder down to the file's."""
    parts = path.split("/")[:-1]
    return ["/".join(parts[:end]) for end in range(len(parts) + 1)]


def _ends(path: str) -> list[str]:
    """Each end of a path: the file's name, then that name with each folder above it, up to the whole path."""
    parts = path.split("/")
    return ["/".join(parts[start:]) for start in range(len(parts))]


def d8(project: Project) -> Counted:
    """One pattern of a territory that claims no file, beside one that does. A whole territory that claims
    none is N4 of the scan, which D1 passes on."""
    found = index(project)
    count = 0
    for policy in sorted(found.policies.values(), key=lambda p: p.id):
        taking = [pattern for pattern in policy.territory if not pattern.startswith("!")]
        count += len(taking)
        if len(taking) < 2 or not policy.claims:
            continue
        for pattern in taking:
            if not claimed_by(project.matcher, [pattern], found.paths):
                yield messages.d8_dead(policy.id, pattern)
    return messages.d8_looked_at(count)


def d9(project: Project) -> Counted:
    """A negated pattern that names files the territory claims, and takes none of them out: the territory
    claims the same of them with the pattern and without it. A fix is given only where the matcher shows that
    it takes them out."""
    found = index(project)
    count = 0
    for policy in sorted(found.policies.values(), key=lambda p: p.id):
        for at, pattern in enumerate(policy.territory):
            if not pattern.startswith("!"):
                continue
            count += 1
            named = sorted(claimed_by(project.matcher, [pattern[1:]], found.paths))
            kept = sorted(set(named) & set(policy.claims))
            if not kept:
                continue
            without = [*policy.territory[:at], *policy.territory[at + 1 :]]
            if claimed_by(project.matcher, without, named) == set(kept):
                fix = _files_alone(project, policy, kept)
                yield messages.d9_takes_nothing(policy.id, pattern, kept, fix)
    return messages.d9_looked_at(count)


def _files_alone(project: Project, policy: Policy, kept: list[str]) -> tuple[str, str] | None:
    """The pattern that claims the files, and the same written so that it matches files alone, where it takes
    in a folder whole: `<folder>/**` becomes `<folder>/**/*.md`. It is given only where the matcher shows that
    the territory so written claims none of those files."""
    deciding = policy.claims.get(kept[0], "")
    if not deciding.endswith("/**"):
        return None
    files = f"{deciding}/*.md"
    written = [files if pattern == deciding else pattern for pattern in policy.territory]
    return (deciding, files) if not claimed_by(project.matcher, written, kept) else None


# ---------------------------------------------------------------- what runs the scan where no hook does


def d10(project: Project) -> Iterator[Seen]:
    """Read as text: a file that names the scan is taken to run it."""
    ci = ci_files(project)
    if not ci:
        yield messages.d10_no_ci()
    elif not scan_calls(project):
        yield messages.d10_no_call(sorted(ci))


def d11(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.d11_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return messages.d11_looked_at(len(value)) if isinstance(value, list) else ""


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "what a session and a subagent are told at their start", d2),
    Check("D3", "the gate refuses a document with no envelope", d3),
    Check("D4", "whether the gate blocks", d4),
    Check("D5", "each policy has a territory", d5),
    Check("D6", "each namespace of the module prefix with a territory has a policy", d6),
    Check("D7", "no two territories would claim one new document", d7),
    Check("D8", "each pattern of a territory claims a document", d8),
    Check("D9", "each negated pattern takes a document out", d9),
    Check("D10", "CI runs the scan", d10),
    Check("D11", "each entry of `accepted` names a wrong end of a scenario", d11),
)
