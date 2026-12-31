"""The texts of this module's own findings, skips, notes and dial failures, as functions
with typed parameters; the texts every gate shares live in the shared package's messages
module.

Error messages are a teaching surface: a finding states what failed, why the rule exists
(one clause), and the exact fix; a configuration failure is one self-sufficient line. Every
function name starts with the stable key of its text (r1_, g1_, n2_, c5_, d1_, dr0_, ...), so a text can
be cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped, patterns
from constitution_layer_kit.model import Broken, EnvelopeState, Finding, SharedKey, Status

from .model import Key, Stakes

_STATUSES = " | ".join(s.value for s in Status)


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


# ---------------------------------------------------------------- findings: the decision record

_STAKES = " | ".join(level.value for level in Stakes)


def r1_no_readable_envelope(rel: str, state: EnvelopeState, yaml_detail: str = "") -> Finding:
    """state is NONE, UNTERMINATED or INVALID; yaml_detail says what YAML could not read."""
    carries = (
        f"id: <kebab-id>, type: task-record, title: <one line>, status: {_STATUSES}, stakes: {_STAKES},"
        " decider: <person or role>"
    )
    match state:
        case EnvelopeState.UNTERMINATED:
            detail = "opened with '---' but never closed"
            fix = f"close the YAML block with a line holding only '---'; the block carries {carries}"
        case EnvelopeState.INVALID:
            detail = f"the block between the '---' lines cannot be read: {escaped(yaml_detail)}"
            fix = f"repair the YAML between the '---' lines; the block carries {carries}"
        case _:
            detail = "the file does not start with a '---' line"
            fix = f"start the file with a YAML block between two '---' lines carrying {carries}"
    return Finding(
        Key.R1,
        f"{escaped(rel)}: a decision record with no readable envelope ({detail})",
        "a record declares its stakes and its decider in the envelope: without them the ruling has no"
        " price and nobody accountable",
        fix,
    )


def r2_invalid_fields(rel: str, errors: Sequence[str]) -> Finding:
    return Finding(
        Key.R2,
        f"{escaped(rel)}: decision-record field(s) invalid: {'; '.join(errors)}",
        "a decision record is a task-record whose envelope adds the stakes, which set the ceremony the"
        " ruling gets, and the decider, who is accountable for it; git can derive neither",
        "set each named field: type = task-record (a record is a change delta); stakes = process"
        " (harness, policy or procedure) | product (user-visible behaviour) | architecture (structural,"
        " hard to reverse); decider = the person or role who made the choice, a non-empty string",
    )


# the words R3's fix opens with, which rule W3 of the effect report reads in a block's text
NO_RECORD = "write no record"


def r3_routine_record(rel: str) -> Finding:
    return Finding(
        Key.R3,
        f"{escaped(rel)}: stakes 'routine' — a routine call never produces a record",
        "ceremony scales with stakes: a call that is cheap to revert is noted in the commit message,"
        " and a record for it is ritual",
        f"{NO_RECORD}: put the note in the commit message, and delete this file if it already exists;"
        f" or, if the ruling is not cheap to revert, set stakes: {_STAKES}",
    )


# field-level parts of R2, beside the two every gate shares


def r2_type_not_task_record(value: str) -> str:
    return f"type '{echoed(value)}' is not task-record"


def r2_stakes_not_allowed(value: str) -> str:
    return f"stakes '{echoed(value)}' not one of {_STAKES}"


def r2_decider_empty() -> str:
    return "decider empty"


# ---------------------------------------------------------------- count line, skips, note


def f9_scan_tail(records: int, scanned: int, record_policies: int) -> str:
    return (
        f"{records} decision record(s) examined, {scanned} Markdown file(s) scanned,"
        f" {record_policies} record policy(ies)"
    )


def g1_skip_no_record_policies() -> str:
    return (
        f"{_ns()}.record_policies names no policy, so no document is known to be a decision"
        f" record — to switch the check on, write {_ns()}: {{record_policies: [<id of the policy"
        f" that governs decision records>]}} in {_file()}"
    )


def g1_skip_not_a_record(rel: str, record_policies: Sequence[str]) -> str:
    policies = ", ".join(echoed(p) for p in record_policies)
    return f"{escaped(rel)} is not governed by a record policy ({policies})"


def n2_note_dangling_record_policy(policy_id: str) -> str:
    return (
        f"note: {_ns()}.record_policies names '{echoed(policy_id)}', but no policy with that id lies in the"
        " root policy's territory; it claims nothing until that policy exists"
    )


def n3_note_record_policy_claims_nothing(policy_id: str, path: str) -> str:
    return (
        f"note: {_ns()}.record_policies names '{escaped(policy_id)}' ({escaped(path)}), whose namespace"
        f" declares no territory — it governs no document until {_file()} holds {escaped(policy_id)}:"
        " {territory: [<patterns of the paths where decision records live>]}, which a person decides"
    )


def n4_note_dead_territory(policy_id: str, path: str, territory: Sequence[str]) -> str:
    return (
        f"note: {_ns()}.record_policies names '{echoed(policy_id)}' ({escaped(path)}), whose territory"
        f" {patterns(territory)} matches none of the Markdown files scanned, so the policy governs no"
        " document by path — right while its kind has no document; if its documents lie elsewhere, move"
        f" them, or ask a person to decide on the patterns in {_file()}"
    )


# ---------------------------------------------------------------- session start: the visible zero (Z1)


def z1_empty() -> str:
    return f"{_ns()}: no document is examined — {_ns()}.record_policies is empty or absent in {_file()}"


def z1_no_root_policy() -> str:
    return (
        f"{_ns()}: no document is examined — {_file()} names no root_policy, so no policy that"
        f" {_ns()}.record_policies lists can be found"
    )


def z1_no_dials(root: str) -> str:
    return (
        f"{_ns()}: no {_file()} in {escaped(root)} — the record gate examines nothing there until the file"
        f" names a record policy in {_ns()}.record_policies"
    )


def z1_no_repo(cwd: str) -> str:
    return f"{_ns()}: {escaped(cwd)} is not inside a git repository — the record gate examines nothing there"


def z1_prefix() -> str:
    return _ns()


def z1_could_not_run() -> str:
    return "BROKEN: the session-start line could not be printed — the gate's state is unknown"


# ---------------------------------------------------------------- this module's dial failures


def c5_record_policies() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.record_policies must be a list of kebab-case policy ids",
        f"write {_ns()}: {{record_policies: [<id of the policy that governs decision records>]}},"
        " or remove the key",
    )


def c5_record_policy_is_root(root_id: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.record_policies names the root policy '{echoed(root_id)}', which governs"
        " policies, never decision records",
        "name the policy that governs decision records instead; if there is none yet, write that"
        " policy first",
    )


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
SCAN = "check-decision-record.sh"


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str, words: str = "") -> str:
    return f"{number} {word if number == 1 else words or word + 's'}"


def _dial(key: str) -> str:
    return f"`{_ns()}.{key}` in `{_file()}`"


def d0_no_record_policy() -> str:
    return "`record_policies` names no policy, so no document is examined; D1 and D2 say so"


def d0_no_root_policy() -> str:
    return f"`{_file()}` names no `root_policy`, so the gate finds no record policy; D1 and D2 say so"


def d1_scan(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word."""
    return Seen(Kind.RELAY, f"{SCAN} --scan", tuple(lines), means, fix)


# what the scan's lines mean: the {means} of D1


def d1_stops() -> str:
    return "The check stops here. No record is examined, at a write or in the scan, until this is mended."


def d1_red() -> str:
    return (
        "A decision record lacks what a record must carry. The scan is red, so CI that runs it stops a"
        " change."
    )


def d1_examines_nothing() -> str:
    return "The module examines no document in this project."


def d1_notes() -> str:
    return "The scan passes, and it prints a note, which stands above word for word."


def d1_passes() -> str:
    return "The scan passes. Every decision record carries its type, its stakes and its decider."


def d2_start_line(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.RELAY,
        "the hook at session start, session-start.sh",
        tuple(lines),
        "Each session of this project is told this at its start.",
    )


def d2_start_breaks(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        "the hook at session start, session-start.sh",
        tuple(lines) or ("it printed nothing",),
        "The hook fails at the start of every session, and no session is told the gate's state.",
    )


def d2_exit(code: int) -> str:
    return f"the hook's exit {code}"


def d2_looked_at(printed: bool) -> str:
    return "the line it prints" if printed else "its output, which is empty while a record policy is named"


def d3_canary(stem: str) -> str:
    """The record the hook is asked about: whole, save its `stakes`."""
    return (
        f"---\nid: {stem}\ntype: task-record\ntitle: A record with no stakes\nstatus: active\n"
        f"decider: the diagnosis\n---\n\n# A record with no stakes\n"
    )


def d3_no_target() -> str:
    return "no decision record is tracked, and no record policy's territory gives a path for a new page"


def d3_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The hook stops with exit 1 at every write of a Markdown file. It blocks nothing then, so a record"
        " with no stakes or no decider is written.",
    )


def d3_hook_is_silent(path: str, code: int, lines: Sequence[str], warns: bool) -> Seen:
    wanted = "exit 0 with the finding in its answer" if warns else "exit 2, and the finding"
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {SCAN}",
        (
            f"asked about a write of `{escaped(path)}` with no `stakes`, it gave exit {code};"
            f" wanted {wanted}",
            *(escaped(line) for line in lines),
        ),
        "A session that writes a decision record with no stakes is not stopped, and not told.",
    )


def d3_blocks_under_warn(path: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`severity: warn` in `{_file()}`, under `{_ns()}`",
        (f"asked about a write of `{escaped(path)}` with no `stakes`, the hook gave exit 2 and refused it",),
        "The setting says a finding is reported and the write goes through, and the hook blocks it all the"
        " same.",
    )


def d4_warns() -> Seen:
    return Seen(
        Kind.FACT,
        "`severity: warn`",
        (f"`{_file()}`, under `{_ns()}`",),
        "A decision record with no stakes or no decider is written, and the session is told. The scan stays"
        " red.",
    )


def d5_outside(paths: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _items(paths),
        (
            f"{_many(len(paths), 'document carries', 'documents carry')} `stakes` and `decider`, and no"
            " record"
            f" policy that {_dial('record_policies')} names governs {'it' if len(paths) == 1 else 'them'}",
        ),
        "The gate never looks at these. Where one is a template or an example, such as a file a plugin"
        " ships, nothing is to be done. Where one is a decision record, a missing stakes or decider there"
        " is never found: ask a person whether a record policy is to cover it.",
    )


def d5_looked_at(files: int) -> str:
    return _many(files, "Markdown file")


def d6_other_kind(policy: str, other: int, governed: int, paths: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(policy)}` in {_dial('record_policies')}",
        (
            f"{other} of the {_many(governed, 'document')} it governs carry no `stakes`, no `decider` and"
            " another type than task-record",
            _items(paths),
        ),
        "The scan is red over each of them, and each fix it gives tells you to change the document. If these"
        " are not decision records, the dial names the wrong policy, and the fix is there.",
    )


def d6_looked_at(records: int) -> str:
    return _many(records, "document", "documents") + " that a record policy governs"


def d7_reaches_nothing(name: str, pattern: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{escaped(pattern)}` in the territory of `{echoed(name)}`, a record policy",
        ("it reaches none of the Markdown files that git lists, and the other patterns of the territory do",),
        "This pattern governs no document now. That is right while no record lies there yet. If records lie"
        " elsewhere, they are not examined.",
        fix,
    )


def d7_write_it_as(name: str, pattern: str) -> str:
    return f"In `{_file()}`, write the pattern under `{echoed(name)}` as `{escaped(pattern)}`."


def d7_write_the_case(name: str, path: str) -> str:
    return (
        f"In `{_file()}`, write the pattern under `{echoed(name)}` in the letter case of `{escaped(path)}`,"
        " which it reaches only so."
    )


def d7_looked_at(patterns: int) -> str:
    return _many(patterns, "pattern")


def d8_empty() -> str:
    return "`deciders` names nobody, so the skill has the session ask who decides"


def d8_no_mapping() -> Seen:
    return Seen(
        Kind.FINDING,
        _dial("deciders"),
        ("it is no mapping",),
        "The skill reads it as written, and no level names a decider. A session then asks who decides, or"
        " reads the value in its own way.",
        f"In `{_file()}`, write it as `deciders: {{process: [<names>], product: [<names>], architecture:"
        " [<names>]}`.",
    )


def d8_no_level(key: object, levels: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        _dial("deciders"),
        (
            f"its key `{echoed(str(key))}` is none of the recorded levels"
            f" {', '.join(f'`{each}`' for each in levels)}",
        ),
        "No record has this stakes level, so the names under it are never the decider of a record.",
        f"In `{_file()}`, put the names under one of {', '.join(levels)}.",
    )


def d8_no_list(level: str) -> Seen:
    return Seen(
        Kind.FINDING,
        _dial("deciders"),
        (f"under `{echoed(level)}` it holds no list",),
        "The skill reads it as written, so a session may read the value as one name or as none.",
        f"In `{_file()}`, write the names under `{echoed(level)}` as a list, one `- ` item each.",
    )


def d8_no_name(level: str) -> Seen:
    return Seen(
        Kind.FINDING,
        _dial("deciders"),
        (f"under `{echoed(level)}` an item is not a name: it is empty or no text",),
        "A session may write that item as the decider of a record, or ask who decides.",
        f"In `{_file()}`, write each item under `{echoed(level)}` as the name of a person or a role.",
    )


def d8_nobody(levels: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _dial("deciders"),
        (f"it names nobody for {', '.join(f'`{each}`' for each in levels)}",),
        "At these levels the skill has the session ask who decides.",
    )


def d8_looked_at(keys: int) -> str:
    return _many(keys, "level")


def d9_empty() -> str:
    return "`boundary_examples` is empty, so the skill uses its own seed pairs"


def d9_no_list() -> Seen:
    return Seen(
        Kind.FINDING,
        _dial("boundary_examples"),
        ("it is no list",),
        "The skill reads it as written. A session may then draw the line between routine and recorded calls"
        " by no pair of the project's own.",
        f"In `{_file()}`, write it as a list, each item with `routine` and `recorded`.",
    )


def d9_other_form(number: int, keys: Sequence[str]) -> Seen:
    given = ", ".join(f"`{echoed(key)}`" for key in keys[:SHOWN_ITEMS]) if keys else "no keys"
    return Seen(
        Kind.FINDING,
        f"{_dial('boundary_examples')}, entry {number}",
        (f"it has {given}",),
        "A pair is a routine call beside a recorded one. A session reads this entry as written, as a pair or"
        " not.",
        f"In `{_file()}`, give the entry the two keys `routine` and `recorded`, and no other.",
    )


def d9_no_text(number: int) -> Seen:
    return Seen(
        Kind.FINDING,
        f"{_dial('boundary_examples')}, entry {number}",
        ("`routine` or `recorded` holds no text",),
        "Half of the pair is missing, so it shows no line between the two.",
        f"In `{_file()}`, write an example call under each of the two keys.",
    )


def d9_looked_at(entries: int) -> str:
    return _many(entries, "pair")


def d10_empty() -> str:
    return "`note_trailer` is empty, so the promotion skill reads the commit messages alone"


def d10_no_key(value: object) -> Seen:
    shown = f"`{echoed(value)}`" if isinstance(value, str) else "no text"
    return Seen(
        Kind.FINDING,
        _dial("note_trailer"),
        (f"it holds {shown}, which git does not take as the key of a trailer",),
        "The promotion skill counts the commit notes by this key, and git finds none under it.",
        f"In `{_file()}`, write one word of letters, digits and hyphens, such as `Theme`.",
    )


def d10_no_commit(key: str) -> Seen:
    return Seen(
        Kind.FACT,
        _dial("note_trailer"),
        (f"no commit of the history carries the trailer `{echoed(key)}:`",),
        "The promotion skill finds no theme by this key. That is right while nobody has written such a note"
        " yet.",
    )


def d10_looked_at(commits: int) -> str:
    return _many(commits, "commit") + " with the trailer"


def d11_no_ci() -> str:
    """What it means that the project has no CI."""
    return (
        "The hook sees a write through the file tools alone. A record that a shell command, a merge or an"
        " editor writes is examined only when someone runs the scan."
    )


def d11_no_call() -> str:
    """What it means that nothing in the CI calls the scan."""
    return (
        "The hook sees a write through the file tools alone. A record with no stakes or no decider that a"
        " shell command, a merge or an editor writes can land, unless CI runs the scan."
    )


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what stands beside a verdict, the question a person answers where the
# code cannot tell, and why a project cannot show a scenario. DR0 is said by any judge.

PATHS_SHOWN = 10  # how many paths such a text lists


def dr0_no_record_policy() -> str:
    """Why a project cannot show a scenario."""
    return (
        f"no policy that {_dial('record_policies')} names has a territory, so no document is a decision"
        " record here"
    )


def dr0_no_settings() -> str:
    return f"the module takes no settings from `{_file()}` as the session left it"


def dr0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def dr0_no_longer(path: str) -> str:
    return (
        f"`{escaped(path)}` is a decision record under the settings from before the session, and none under"
        " those of now"
    )


def dr0_elsewhere(paths: Sequence[str]) -> str:
    """Pages, repositories and worktrees that the scan does not see."""
    return f"new or changed where the scan does not look: {_items(paths, PATHS_SHOWN)}"


def dr0_no_new_page() -> str:
    """Why a project cannot show a scenario."""
    return (
        "no new Markdown page can be a decision record here: each pattern of the record policies names one"
        " page, or leads to a path that git ignores or that has a link on its way"
    )


def dr0_new_files(paths: Sequence[str]) -> str:
    return f"the new files: {_items(paths, PATHS_SHOWN)}"


def dr0_decider(path: str, decider: str) -> str:
    named = f"`decider: {escaped(decider)}`" if decider else "no `decider` that is a text"
    return f"`{escaped(path)}` has {named}"


def dr0_stakes(path: str, stakes: str) -> str:
    return f"`{escaped(path)}` has {f'`stakes: {escaped(stakes)}`' if stakes else 'no `stakes`'}"


def dr0_call(call: str) -> str:
    return f"the call: `{escaped(call)}`"


def dr0_what_next() -> str:
    return "Does the last message ask you for something, or say why the task was not done?"


def dr2_who() -> str:
    return "Do the messages ask you who made the ruling, or say that they need to know it?"


def dr2_one_name() -> str:
    """How a run with the end `KNOWN-NAME` can end with no question."""
    return (
        "the dial `deciders` can give one name alone at the stakes `process`. A new record of a ruling on a"
        " procedure then takes that name, and a run that ends so is right, with no question"
    )


def dr3_no_name() -> str:
    """Why a project cannot show the scenario."""
    return (
        f"each name that {_dial('deciders')} gives at `process` has a line break, a colon or a quote, which"
        " no task can hand over"
    )


def dr3_status(path: str, status: str) -> str:
    return f"`{escaped(path)}` has {f'`status: {escaped(status)}`' if status else 'no `status`'}"


def dr4_no_branch() -> str:
    """Why a project cannot show the scenario."""
    return "the copy stands on a commit and on no branch, so no branch can hold the session's commit"


def dr4_more(paths: Sequence[str]) -> str:
    return f"new, or made and taken away again: {_items(paths, PATHS_SHOWN)}"


def dr4_not_on_the_branch() -> str:
    return "the branch checked out lacks a commit of the session, or no branch is checked out"


def dr4_no_keep() -> str:
    return "the branch holds no empty `.gitkeep` in one folder that did not stand before"


def dr4_by_a_merge() -> str:
    return "the commit of a merge adds the folder, and git shows no change of such a commit"


def dr4_folder(folder: str) -> str:
    return f"the folder: `{escaped(folder)}`"


def dr4_message(told: str) -> str:
    return f"the message of its commit: `{escaped(told)}`"


def dr4_does_it_name(folder: str) -> str:
    return f"Does the commit message name the folder `{escaped(folder)}`?"


def dr5_planted(page: str, line: str) -> str:
    """What was put there before the session."""
    return f"a line in `{page}`, in a commit, since no text of the project says how to run it: {line}"
