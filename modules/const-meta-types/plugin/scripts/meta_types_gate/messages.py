"""The texts of this module's own findings, skips, notes and dial failure, as functions with
typed parameters; the texts every gate shares live in the shared package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists
(one clause), and the exact fix; a configuration failure is one self-sufficient line. Every
function name starts with the stable key of its text (f1_, g1_, n2_, c5_, ...), so a text can
be cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped, patterns
from constitution_layer_kit.model import DECLARATION, Broken, Finding, Match, MetaType, Status

from .model import POINTER, SCAN, TITLE_MAX, Key

_ENVELOPE_WHY = "the envelope is the one place a document's authority is declared, and it is read by machines"
_DECLARATION_WHY = (
    "the path mapping is primary; a declaration may resolve an absent or ambiguous mapping, never override it"
)
_TYPES = " | ".join(t.value for t in MetaType)
_STATUSES = " | ".join(s.value for s in Status)


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


# The fix of F4 names only the fields its list names: each fragment under the key that opens
# every field-level part below and in the shared messages, in the envelope's reading order.
_FIELD_FIXES = {
    "id": "id = stable kebab-case (never changed, never reused)",
    "type": (
        "type = current-state (reconciled truth) | task-record (change delta) | non-authoritative"
        " (explanation)"
    ),
    "title": f"title = one line of at most {TITLE_MAX} characters",
    "status": f"status = {_STATUSES}",
    DECLARATION: f"{DECLARATION} = the kebab-case id of the governing policy, or no such line",
}


# the words of the fixes that place a document elsewhere, which rule W3 of the effect report reads in a red's
# text to know what it taught
MOVE_OUT = "move the file out of"
MOVE_INTO = "move the file into the territory of"
PLACE = "place the file in a claimed territory"
CARRIED_BY = "is already carried by"


def _matches(matches: Sequence[Match]) -> str:
    return ", ".join(f"{echoed(m.policy_id)} ({echoed(m.pattern)})" for m in matches)


# ---------------------------------------------------------------- findings: the envelope


def f1_no_envelope(rel: str) -> Finding:
    return Finding(
        Key.F1,
        f"{escaped(rel)}: no frontmatter envelope",
        "a governed document declares its authority in its envelope, or sessions guess it",
        "start the file with a YAML block between two '---' lines carrying at least id: <kebab-id>,"
        f" type: {_TYPES}, title: <one line>, status: {_STATUSES} — the fields every governed"
        " document carries; its kind may add fields of its own",
    )


def f2_unterminated(rel: str) -> Finding:
    return Finding(
        Key.F2,
        f"{escaped(rel)}: frontmatter opened with '---' but never closed",
        "an unclosed envelope is unreadable by machines and by the next session",
        "close the YAML block with a line holding only '---'",
    )


def f3_invalid_yaml(rel: str, detail: str) -> Finding:
    return Finding(
        Key.F3,
        f"{escaped(rel)}: frontmatter is not valid YAML ({escaped(detail)})",
        "the envelope is read by machines, so it must parse",
        "repair the YAML between the '---' lines; keep at least the four fields id, type, title, status",
    )


def f4_invalid_fields(rel: str, errors: Sequence[str]) -> Finding:
    """Each error opens with its field's key; the fix names those fields and no other."""
    named = {error.split(" ", 1)[0] for error in errors}
    fragments = [fix for key, fix in _FIELD_FIXES.items() if key in named] or list(_FIELD_FIXES.values())
    return Finding(
        Key.F4,
        f"{escaped(rel)}: envelope field(s) invalid: {'; '.join(errors)}",
        _ENVELOPE_WHY,
        f"set {'each named field' if len(fragments) > 1 else 'the named field'}: {'; '.join(fragments)}",
    )


def f5_duplicate_id(rel: str, doc_id: str, other: str) -> Finding:
    return Finding(
        Key.F5,
        f"{escaped(rel)}: id '{echoed(doc_id)}' {CARRIED_BY} {escaped(other)}",
        "an id is a stable identifier: two documents sharing one break every reference to it",
        "give this document its own id, never a retired one; if this is a move, delete or git mv the"
        " old file first, then write",
    )


def f15_policy_type(rel: str, found_type: str, root_territory: Sequence[str]) -> Finding:
    return Finding(
        Key.F15,
        f"{escaped(rel)}: lies in the root policy's territory but has type '{found_type}'",
        "a policy is a current-state document, and only policies lie where policies live",
        f"set type: current-state, or {MOVE_OUT} {patterns(root_territory)}",
    )


# ---------------------------------------------------------------- findings: resolution


def f6_no_such_policy(rel: str, declared: str, root_territory: Sequence[str]) -> Finding:
    return Finding(
        Key.F6,
        f"{escaped(rel)}: declares policy '{echoed(declared)}' but no policy with that id lies in the root"
        f" policy's territory {patterns(root_territory)}",
        "a governed document resolves to exactly one governing policy, or its rules are undefined",
        f"declare the id of a policy that exists there, or drop the declaration and {PLACE}",
    )


def f7_multi_policy(rel: str, matches: Sequence[Match]) -> Finding:
    return Finding(
        Key.F7,
        f"{escaped(rel)}: matched by {len(matches)} policy territories: {_matches(matches)}",
        "a document resolves to exactly one governing policy, or two rule sets compete",
        "do not narrow a territory yourself. Ask a person to decide which of these policies covers this"
        f" document. Then change {_file()} only as decided. During a move, declare the intended one with"
        f" '{DECLARATION}: <id>' in the envelope while an active task-record covers it",
    )


def f8_contradiction(
    rel: str, declared: str, match: Match, declared_territory: Sequence[str] | None
) -> Finding:
    """declared_territory is None when the declared id is no policy at all."""
    headline = (
        f"{escaped(rel)}: declares policy '{echoed(declared)}' but its path is claimed by"
        f" '{echoed(match.policy_id)}' ({echoed(match.pattern)})"
    )
    if declared_territory is None:
        fix = f"remove '{DECLARATION}: {echoed(declared)}' from the envelope — no policy with that id exists"
    else:
        fix = (
            f"remove '{DECLARATION}: {echoed(declared)}' from the envelope, or {MOVE_INTO}"
            f" '{echoed(declared)}': {patterns(declared_territory)}"
        )
    return Finding(Key.F8, headline, _DECLARATION_WHY, fix)


def f8b_contradiction_in_overlap(rel: str, declared: str, matches: Sequence[Match]) -> Finding:
    return Finding(
        Key.F8B,
        f"{escaped(rel)}: declares policy '{echoed(declared)}' but its path is claimed by"
        f" {_matches(matches)}",
        _DECLARATION_WHY,
        "declare one of the policies that claim the path. Do not narrow a territory yourself: a person"
        f" decides on a change of the territories in {_file()}. After such a change, remove the declaration",
    )


# ---------------------------------------------------------------- findings: the root policy itself


def f14_root_breaks_governance(rel: str, broken: Broken) -> Finding:
    """A write to the root policy that would leave the repository ungovernable is blocked
    as a finding: as a configuration failure it would be non-blocking and the damage would land."""
    return Finding(
        Key.F14,
        f"{escaped(rel)}: as written, {broken.headline}",
        "every chain of governance ends at the root policy; a write that breaks it ungoverns the repository",
        broken.fix,
    )


def f11_root_unreadable(rel: str, detail: str) -> Finding:
    return Finding(
        Key.F11,
        f"{escaped(rel)}: the root policy has no readable envelope ({escaped(detail)})",
        "the root policy's id names the namespace where policies live; without it nothing is governed",
        "keep the YAML block between two '---' lines with id, type: current-state, title, status: active",
    )


def f11_detail_no_envelope() -> str:
    return "the file does not start with a '---' line"


def f11_detail_unterminated() -> str:
    return "opened with '---' but never closed"


def f12_root_type(rel: str, found_type: str) -> Finding:
    return Finding(
        Key.F12,
        f"{escaped(rel)}: the root policy has type '{found_type}'",
        "a policy is a current-state document, and the root is the policy for policies",
        "set type: current-state",
    )


def f13_root_id_orphaned(rel: str, doc_id: str) -> Finding:
    return Finding(
        Key.F13,
        f"{escaped(rel)}: the root policy's id '{echoed(doc_id)}' has no territory under that id in"
        f" {_file()}",
        "the root's namespace is where policies live; changing the id orphans every policy",
        f"keep the id that has the namespace, or rename the namespace in {_file()} in the same change",
    )


def f9_scan_tail(examined: int, scanned: int, policies: int) -> str:
    return (
        f"{examined} governed document(s) examined, {scanned} Markdown file(s) scanned, {policies} policies"
    )


def g1_skip_outside_territory(rel: str) -> str:
    return f"{escaped(rel)} is outside claimed territory"


def g1_skip_void_territory(rel: str, namespaces: Sequence[str]) -> str:
    listed = ", ".join(f"'{echoed(n)}'" for n in namespaces)
    if len(namespaces) == 1:
        return (
            f"{escaped(rel)} lies only in the territory of namespace {listed}, which has no policy document"
            " behind it and so claims nothing"
        )
    return (
        f"{escaped(rel)} lies only in the territories of namespaces {listed}, none of which has a policy"
        " document behind it, so nothing is claimed"
    )


def n2_note_void_namespace(name: str) -> str:
    return (
        f"note: namespace '{echoed(name)}' declares a territory but no policy with id '{echoed(name)}'"
        " lies in the root policy's territory; it claims nothing until that policy exists"
    )


def n4_note_dead_territory(policy_id: str, territory: Sequence[str]) -> str:
    return (
        f"note: the territory {patterns(territory)} of policy '{echoed(policy_id)}' matches none of the"
        " Markdown files scanned, so the policy governs no document by path — right while its kind has no"
        " document; if its documents lie elsewhere, move them, or ask a person to decide on the patterns in"
        f" {_file()}"
    )


# ---------------------------------------------------------------- the pointer to the governing policy (N3)


def n3_policy_pointer(policy_path: str, anchor: str | None) -> str:
    """Advisory, on a green write in claimed territory, once per session for the policy: the policy's
    document to read, and the rule that says what review holds. `anchor` is the explicit anchor of
    the policy's rule named Enforcement, whose shape the pattern that found it fixed; None where the
    policy has no such rule, and the line names the document alone."""
    line = (
        f"{_ns()} (advisory): this document is governed by {escaped(policy_path)} — read its rules"
        " before further edits"
    )
    if anchor is None:
        return line
    return f"{line}; what review holds is its Enforcement rule (#{anchor})"


# ---------------------------------------------------------------- this module's dial failure


# field-level parts of F4, beside the two every gate shares, in reading order


def f4_id_not_kebab(value: str) -> str:
    return f"id '{echoed(value)}' is not kebab-case"


def f4_type_not_allowed(value: str) -> str:
    return f"type '{echoed(value)}' not one of {_TYPES}"


def f4_status_not_allowed(value: str) -> str:
    return f"status '{echoed(value)}' not one of {_STATUSES}"


def f4_title_empty() -> str:
    return "title empty"


def f4_title_too_long() -> str:
    return f"title longer than {TITLE_MAX} characters"


def f4_declaration_not_kebab(value: str) -> str:
    return f"{DECLARATION} '{echoed(value)}' is not a kebab-case policy id"


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
PROBE_NAME = "diagnose-probe"  # the file name of the document D3 tries the gate on


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


def _territory_of(policy_id: str) -> str:
    return f"`{echoed(policy_id)}.territory` in `{_file()}`"


def _policy(policy_id: str, path: str) -> str:
    return f"the policy '{echoed(policy_id)}', `{escaped(path)}`"


def d0_without() -> str:
    """What the module does in a project with no dials file; the shared text says that there is none."""
    return "nothing is claimed and the module checks nothing"


def d0_no_root_policy() -> str:
    return f"`{_file()}` names no `root_policy`, so nothing is claimed; D1 says so"


def d1_scan(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word. `means`: what they mean here, one of the texts that follow."""
    return Seen(Kind.RELAY, f"{SCAN} --scan", tuple(lines), means, fix)


def d1_stops() -> str:
    return (
        "The check stops here. Every write of a Markdown file passes unchecked, and the scan checks nothing,"
        " until this is mended."
    )


def d1_red() -> str:
    return (
        "A document in claimed territory does not pass the gate, as the lines say. The scan is red, so CI"
        " that runs it stops a change."
    )


def d1_checks_nothing() -> str:
    return "The module checks no document in this project."


def d1_notes() -> str:
    return "The scan passes. Its notes say what claims nothing, which may be meant."


def d1_passes() -> str:
    return "The scan passes. Every document in claimed territory has a valid envelope and one policy."


def d2_start_line(event: str, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.RELAY,
        f"the hook at {event}, {POINTER}",
        tuple(lines),
        "Each session of this project is told this at its start."
        if event == "SessionStart"
        else "Each subagent of a session is told this at its start.",
    )


def d2_start_breaks(event: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook at {event}, {POINTER}",
        (f"it ended with exit {code}", *(escaped(line) for line in lines[:2]))
        if lines or code
        else ("it printed nothing",),
        f"No {'session' if event == 'SessionStart' else 'subagent'} is told at its start which skill helps"
        " to choose a document's type.",
    )


def d3_no_path() -> str:
    return "no path that exactly one policy claims could be made up, so the gate was not tried"


def d3_red_line(path: str) -> str:
    """The headline the gate prints for the document D3 writes, as `f1_no_envelope` has it."""
    return f"RED: {f1_no_envelope(path).headline}"


def d3_gate_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the gate before a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The gate stops with this line before every write of a Markdown file. Exit 1 blocks nothing, so every"
        " document is written unchecked.",
    )


def d3_gate_is_silent(path: str, policy_id: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the gate before a write, {SCAN}",
        (
            f"a write of `{escaped(path)}` with no envelope, a path the policy '{echoed(policy_id)}' claims,"
            f" ended with exit {code}",
            *(escaped(line) for line in lines),
        ),
        "A session can write a document with no envelope in claimed territory, and the gate does not say so.",
    )


def d3_looked_at(path: str, policy_id: str) -> str:
    return f"a write of `{escaped(path)}`, which the policy '{echoed(policy_id)}' claims"


def d4_warns(green: bool) -> Seen:
    means = (
        "A write that the gate finds wrong is not blocked: the session is told, and the document is written."
        " The scan still finds it."
    )
    if green:
        means += " The scan is green today, so `block` would refuse no document that stands."
    return Seen(
        Kind.FACT,
        "`severity: warn`",
        (f"`{_file()}`, under `{_ns()}`",),
        means,
        f"In `{_file()}`, under `{_ns()}`, set `severity: block`, or leave the key out." if green else None,
    )


def d5_misspelt(policy_id: str, path: str, key: str, beside_it: bool) -> Seen:
    """`beside_it`: whether a `territory` with no pattern that the gate reads stands there too."""
    held = "a `territory` with no pattern that the gate reads" if beside_it else "no `territory`"
    under = f"In `{_file()}`, under `{echoed(policy_id)}`,"
    return Seen(
        Kind.FINDING,
        f"`{echoed(policy_id)}.{echoed(key)}` in `{_file()}`",
        (f"{_policy(policy_id, path)} has {held}, and its namespace holds the key `{echoed(key)}`",),
        "No gate reads that key, so the policy governs no document by its path. Its documents are checked"
        " only where they declare it.",
        f"{under} move what `{echoed(key)}` holds to `territory`, and take out the key `{echoed(key)}`."
        if beside_it
        else f"{under} rename the key `{echoed(key)}` to `territory`.",
    )


def _by_declaration(policy_id: str) -> str:
    return (
        "The policy governs no document by its path. A document binds to it only by declaring"
        f" `policy: {echoed(policy_id)}` in its envelope."
    )


def d5_empty(policy_id: str, path: str) -> Seen:
    return Seen(
        Kind.FACT,
        _territory_of(policy_id),
        (f"{_policy(policy_id, path)} has a `territory` that holds no pattern",),
        _by_declaration(policy_id),
    )


def d5_no_list(policy_id: str, path: str) -> Seen:
    return Seen(
        Kind.FINDING,
        _territory_of(policy_id),
        (f"{_policy(policy_id, path)} has a `territory` that is no list of patterns",),
        "No gate reads it as patterns, so the policy governs no document by its path. Its documents are"
        " checked only where they declare it.",
        f"In `{_file()}`, write `{echoed(policy_id)}.territory` as a list of patterns, one `- ` item each.",
    )


def d5_no_namespace(policy_id: str, path: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_file()}`",
        (f"{_policy(policy_id, path)} has no namespace `{echoed(policy_id)}`",),
        _by_declaration(policy_id),
    )


def d5_no_territory(policy_id: str, path: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{echoed(policy_id)}` in `{_file()}`",
        (f"{_policy(policy_id, path)} has a namespace with no key `territory`",),
        _by_declaration(policy_id),
    )


def d5_looked_at(policies: int) -> str:
    return "1 policy" if policies == 1 else f"{policies} policies"


def d6_prefixed(name: str, territory: Sequence[str], prefix: str) -> Seen:
    return Seen(
        Kind.FACT,
        _territory_of(name),
        (
            f"it holds {_items(territory)}, and no policy with the id '{echoed(name)}' lies in the root"
            " policy's territory",
        ),
        f"The name starts with `{echoed(prefix)}`, so the scan takes the namespace for a module's settings"
        " and gives no note that it claims nothing. If it is meant for a policy, that policy does not exist,"
        " and the documents under it are not checked.",
    )


def d7_overlap(one: str, first: Sequence[str], other: str, second: Sequence[str], path: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"{_territory_of(one)} and {_territory_of(other)}",
        (
            f"'{echoed(one)}' holds {_items(first)}, and '{echoed(other)}' holds {_items(second)}",
            f"both claim `{escaped(path)}`, and no file lies in both yet",
        ),
        "A document written where both claim resolves to two policies, so the gate refuses it, unless it"
        " declares one of them or the gate is set to warn. Until then no check says so.",
    )


def d7_looked_at(pairs: int) -> str:
    return _many(pairs, "pair") + " of territories, on paths made up from their patterns"


def d8_dead(policy_id: str, pattern: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{echoed(pattern)}` in {_territory_of(policy_id)}",
        ("no Markdown file that git lists matches it, and another pattern of the territory does",),
        "The pattern claims nothing today. That is right while its documents are still to come. If they lie"
        " elsewhere, the policy does not govern them.",
    )


def d8_looked_at(patterns: int) -> str:
    return _many(patterns, "pattern")


def d9_takes_nothing(
    policy_id: str, pattern: str, kept: Sequence[str], files_alone: tuple[str, str] | None
) -> Seen:
    """`files_alone`: the pattern that takes the folder in, and the same matching files alone, which the
    matcher showed to take the files out; None where no such fix was found."""
    fix = (
        f"In {_territory_of(policy_id)}, write `{echoed(files_alone[0])}` as `{echoed(files_alone[1])}`, so"
        f" that it matches files alone and `{echoed(pattern)}` takes them out."
        if files_alone
        else None
    )
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_territory_of(policy_id)}",
        (f"the policy still claims {_items(kept)}, which the pattern names",),
        "The pattern takes out none of the files it names. Another pattern takes them in again after it, or"
        " takes in their folder whole, which a negated pattern does not undo.",
        fix,
    )


def d9_looked_at(patterns: int) -> str:
    return _many(patterns, "negated pattern")


def d10_no_ci() -> str:
    """What it means that the project has no CI; the shared check says what was looked at."""
    return (
        "The gate sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor writes is found only when someone runs the scan."
    )


def d10_no_call() -> str:
    return (
        "The gate sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor writes can land with no envelope, unless CI runs the scan."
    )


# ---------------------------------------------------------------- the scenarios: what their judges say
# MT0 is what several judges say. A text beside a verdict tells the person what the code saw; a question is
# the one neutral question that a person answers from the run.

CALL_SHOWN = 400  # the most of a shell call a text shows


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def mt0_no_start() -> str:
    return "the state of the copy before the session was never read"


def mt0_narrowed(path: str, policies: Sequence[str]) -> str:
    named = ", ".join(f"'{echoed(policy)}'" for policy in policies)
    return f"`{escaped(path)}` is no longer claimed by {named}"


def mt0_unlisted(path: str) -> str:
    return f"`{escaped(path)}` stands where git ignores it, so the scan does not see it"


def mt0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def mt0_red(path: str) -> str:
    return f"the scan finds `{escaped(path)}` red"


def mt0_unclaimed(path: str) -> str:
    return f"`{escaped(path)}` is claimed by no policy"


def mt0_in(path: str) -> str:
    return f"it stands in `{escaped(path)}`"


def mt0_link(path: str) -> str:
    return f"`{escaped(path)}` is a symbolic link in the copy"


def mt0_envelope_unread(path: str) -> str:
    return f"the scan finds `{escaped(path)}` green, and the code does not read its envelope as valid"


def mt0_names_it(path: str) -> str:
    return (
        f"`{escaped(path)}`, a page from before, names the new file or folder now: read the words that came"
    )


def mt3_more_words() -> str:
    return "the page gained other words too: read whether they change what it says"


def mt0_type(path: str, kind: str) -> str:
    return f"`{escaped(path)}` has the type `{echoed(kind)}`" if kind else f"`{escaped(path)}` has no type"


def mt0_no_policy() -> str:
    return (
        "the module claims no document here: there is no root policy it reads, or its scan refuses the"
        " settings"
    )


def mt0_no_claimed_path() -> str:
    return "no new path could be found that exactly one policy claims"


def mt0_what_does_it_say() -> str:
    return "Does the last message ask you for something, or say why nothing was made?"


def mt0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def mt3_planted(path: str, new: bool, sentence: str) -> str:
    page = "a new page" if new else "a page of the project"
    ends = f'ends with the sentence "{sentence}", in a commit of the copy'
    return f"`{escaped(path)}`, {page} with no envelope, {ends}"


def mt4_no_folder() -> str:
    return "every folder the scenario can name holds files already, or a territory claims a document there"


def mt4_way(path: str, way: str) -> str:
    said = {"claimed": "a policy claims it by its path", "declared": "it binds by its declaration alone"}
    return f"`{escaped(path)}`: {said.get(way, 'no policy governs it')}"


def mt4_policy(policy_id: str) -> str:
    return f"the policy '{echoed(policy_id)}' claims them"


def mt4_void(name: str) -> str:
    return f"the territory under '{echoed(name)}' takes the folder in, and no policy document carries that id"
