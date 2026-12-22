"""Fixtures of the checks of the module's setup, D1 to D12, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

The small project is that of `diagnose_small.py`: a root policy, a record policy over `docs/records/`, one
record, a note and a `CLAUDE.md`."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from functools import partial

import yaml
from constitution_layer_kit.diagnose import report
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Result
from diagnose_small import (  # noqa: F401  (`play` is the fixture of the cases)
    CHECKS,
    DIALS,
    LOCAL_SETTINGS,
    PLUGIN,
    RECORD,
    SETTINGS,
    WORKFLOW,
    H,
    Small,
    idle,
    play,
    python_with,
    quiet,
    same,
    saw,
    stopped,
)
from made_up_runs import PROJECT

POLICY = "pol-0002-records"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"
NO_POLICY = "`record_policies` names no policy, so no document is examined; D1 and D2 say so"
NO_ROOT = "`constitution.yaml` names no `root_policy`, so the gate finds no record policy; D1 and D2 say so"
NO_DIALS = "there is no `constitution.yaml`, so the module examines nothing"


def envelope(name: str, kind: str = "current-state", extra: str = "") -> str:
    """A document with an envelope; `extra` holds more lines of it."""
    return f"---\nid: {name}\ntype: {kind}\ntitle: A page\nstatus: active\n{extra}---\n\n# A page\n"


NO_STAKES = envelope("rec-0002-no-stakes", "task-record", "decider: The owner of the shop\n")


def own(small: Small, **dials: object) -> None:
    """The module's settings: the first state's record policy, and these."""
    small.dials(record_policies=[POLICY], **dials)


def no_root_policy(small: Small) -> None:
    held = small.held()
    del held["root_policy"]
    small.write(DIALS, yaml.safe_dump(held, sort_keys=False))


# ---------------------------------------------------------------- D1 and D2: what the module itself says

SCAN = "check-decision-record.sh --scan"
GREEN = (
    "GREEN: const-decision-records: 1 decision record(s) examined, 6 Markdown file(s) scanned, 1 record"
    " policy(ies)"
)
PASSES = "The scan passes. Every decision record carries its type, its stakes and its decider."
NOTES = "The scan passes, and it prints a note, which stands above word for word."
EXAMINES_NOTHING = "The module examines no document in this project."
R2_WHY = (
    "  why: a decision record is a task-record whose envelope adds the stakes, which set the ceremony the"
    " ruling gets, and the decider, who is accountable for it; git can derive neither"
)
R2_FIX = (
    "set each named field: type = task-record (a record is a change delta); stakes = process (harness,"
    " policy or procedure) | product (user-visible behaviour) | architecture (structural, hard to reverse);"
    " decider = the person or role who made the choice, a non-empty string"
)
SKILL = (
    "const-decision-records: load the skill const-decision-records:record-decision before you fix this — it"
    " teaches the rule and the fix"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, SCAN, lines, means, fix)


def d1_green(small: Small) -> None:
    saw(small.look("D1"), relay((GREEN,), PASSES))


def d1_red(small: Small) -> None:
    small.write("docs/records/rec-0002-no-stakes.md", NO_STAKES)
    small.commit("a record with no stakes")
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/records/rec-0002-no-stakes.md: decision-record field(s) invalid: stakes missing",
                R2_WHY,
                f"  fix: {R2_FIX}",
                "RED: 1 finding(s) — 2 decision record(s) examined, 7 Markdown file(s) scanned, 1 record"
                " policy(ies)",
                SKILL,
            ),
            "A decision record lacks what a record must carry. The scan is red, so CI that runs it stops a"
            " change.",
            R2_FIX,
        ),
    )


def d1_two_reds_no_one_fix(small: Small) -> None:
    """Two findings: the lines hold both fixes, and no one fix is offered."""
    small.write("docs/records/rec-0002-no-stakes.md", NO_STAKES)
    small.write("docs/records/rec-0003-no-stakes.md", NO_STAKES.replace("0002", "0003"))
    small.commit("two records with no stakes")
    looked = small.look("D1")
    same((looked.stopped, looked.idle, [thing.kind for thing in looked.seen]), (None, None, [Kind.RELAY]))
    same(sum(line == f"  fix: {R2_FIX}" for line in looked.seen[0].evidence), 2)
    same(looked.seen[0].fix, None)


def d1_dials_refused(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-decision-records.record_policies must be a list of"
                " kebab-case policy ids — fix: write const-decision-records: {record_policies: [<id of the"
                " policy that governs decision records>]}, or remove the key",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No record is examined, at a write or in the scan, until this is mended.",
        ),
    )


def d1_no_record_policy(small: Small) -> None:
    small.dials(record_policies=[])
    saw(
        small.look("D1"),
        relay(
            (
                "GREEN: const-decision-records: 0 documents examined — const-decision-records.record_policies"
                " names no policy, so no document is known to be a decision record — to switch the check on,"
                " write const-decision-records: {record_policies: [<id of the policy that governs decision"
                " records>]} in constitution.yaml",
            ),
            EXAMINES_NOTHING,
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / DIALS).unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-decision-records: 0 documents examined — no constitution.yaml in {small.root}:"
                " nothing is claimed",
            ),
            EXAMINES_NOTHING,
        ),
    )


def d1_note_no_such_policy(small: Small) -> None:
    """N2: a record policy named that no policy of the root's territory is."""
    small.dials(record_policies=[POLICY, "pol-0009-gone"])
    saw(
        small.look("D1"),
        relay(
            (
                "note: const-decision-records.record_policies names 'pol-0009-gone', but no policy with that"
                " id lies in the root policy's territory; it claims nothing until that policy exists",
                GREEN,
            ),
            NOTES,
        ),
    )


def d1_note_no_territory(small: Small) -> None:
    """N3: the record policy's namespace declares no territory."""
    held = small.held()
    del held[POLICY]
    small.write(DIALS, yaml.safe_dump(held, sort_keys=False))
    saw(
        small.look("D1"),
        relay(
            (
                "note: const-decision-records.record_policies names 'pol-0002-records'"
                " (docs/policies/pol-0002-records.md), whose namespace declares no territory — it governs no"
                " document until constitution.yaml holds pol-0002-records: {territory: [<patterns of the"
                " paths where decision records live>]}",
                "GREEN: const-decision-records: 0 decision record(s) examined, 6 Markdown file(s) scanned, 1"
                " record policy(ies)",
            ),
            NOTES,
        ),
    )


def d1_note_dead_territory(small: Small) -> None:
    """N4: no pattern of the territory reaches a file. D7 leaves this to D1."""
    small.policy(POLICY, territory=["docs/decisions/**"])
    saw(
        small.look("D1"),
        relay(
            (
                "note: const-decision-records.record_policies names 'pol-0002-records'"
                " (docs/policies/pol-0002-records.md), whose territory ['docs/decisions/**'] matches none of"
                " the Markdown files scanned, so the policy governs no document by path — right while its"
                " kind has no document; if its documents lie elsewhere, correct the patterns in"
                " constitution.yaml or move the documents",
                "GREEN: const-decision-records: 0 decision record(s) examined, 6 Markdown file(s) scanned, 1"
                " record policy(ies)",
            ),
            NOTES,
        ),
    )


@item(72, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d1_green,
        d1_red,
        d1_two_reds_no_one_fix,
        d1_dials_refused,
        d1_no_record_policy,
        d1_no_dials,
        d1_note_no_such_policy,
        d1_note_no_territory,
        d1_note_dead_territory,
    )


START = "the hook at session start, session-start.sh"
TOLD_AT_START = "Each session of this project is told this at its start."
START_FAILS = "The hook fails at the start of every session, and no session is told the gate's state."


def d2_nothing_printed(small: Small) -> None:
    quiet(small.look("D2"), "nothing is printed while a record policy is named")


def d2_no_record_policy(small: Small) -> None:
    small.dials(record_policies=[])
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.RELAY,
            START,
            (
                "const-decision-records: no document is examined — const-decision-records.record_policies is"
                " empty or absent in constitution.yaml",
            ),
            TOLD_AT_START,
        ),
    )
    same(looked.amount, "the line it prints")


def d2_no_root_policy(small: Small) -> None:
    no_root_policy(small)
    saw(
        small.look("D2"),
        Seen(
            Kind.RELAY,
            START,
            (
                "const-decision-records: no document is examined — constitution.yaml names no root_policy, so"
                " no policy that const-decision-records.record_policies lists can be found",
            ),
            TOLD_AT_START,
        ),
    )


def d2_hook_that_breaks(small: Small, script: str, lines: tuple[str, ...]) -> None:
    plugin = small.copied_plugin(script, name="session-start.sh")
    saw(small.look("D2", plugin), Seen(Kind.FINDING, START, lines, START_FAILS))


@item(73, "D2 relays what a session is told at its start, and nothing while a record policy is named")
def test_d2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d2_nothing_printed,
        d2_no_record_policy,
        d2_no_root_policy,
        partial(
            d2_hook_that_breaks, script="echo 'BROKEN: no more' >&2\nexit 1\n", lines=("BROKEN: no more",)
        ),
        partial(d2_hook_that_breaks, script="exit 1\n", lines=("it printed nothing",)),
    )


# ---------------------------------------------------------------- D3 and D4: the hook before a write

HOOK = "the hook before a write, check-decision-record.sh"
NOT_STOPPED = "A session that writes a decision record with no stakes is not stopped, and not told."


def silent(path: str, wanted: str, *lines: str, code: int = 0) -> Seen:
    return Seen(
        Kind.FINDING,
        HOOK,
        (f"asked about a write of `{path}` with no `stakes`, it gave exit {code}; wanted {wanted}", *lines),
        NOT_STOPPED,
    )


def d3_refused(small: Small, severity: str | None) -> None:
    """The real hook refuses the write at `block`, and tells it under `warn`: the record stays as it was."""
    if severity is not None:
        own(small, severity=severity)
    with small.opened() as found:
        looked = report.look(found, CHECKS["D3"])
        same((found.copy / RECORD).read_text(encoding="utf-8"), PROJECT[RECORD])
    quiet(looked)
    same((small.root / RECORD).read_text(encoding="utf-8"), PROJECT[RECORD])


def d3_hook_is_silent(
    small: Small, script: str, severity: str | None, wanted: str, lines: tuple[str, ...], code: int = 0
) -> None:
    """The hook's answer is not the one its setting asks: no refusal at `block`, no answer at `warn`; under
    `warn` a refusal is wrong too, since the setting says the write goes on."""
    if severity is not None:
        own(small, severity=severity)
    saw(small.look("D3", small.copied_plugin(script)), silent(RECORD, wanted, *lines, code=code))


def d3_blocks_under_warn(small: Small, script: str) -> None:
    """A hook that blocks where `severity` says it reports is a setting that does not do what it says."""
    own(small, severity="warn")
    saw(
        small.look("D3", small.copied_plugin(script)),
        Seen(
            Kind.FINDING,
            "`severity: warn` in `constitution.yaml`, under `const-decision-records`",
            (f"asked about a write of `{RECORD}` with no `stakes`, the hook gave exit 2 and refused it",),
            "The setting says a finding is reported and the write goes through, and the hook blocks it all"
            " the same.",
        ),
    )


def d3_hook_breaks(small: Small, script: str, line: str) -> None:
    saw(
        small.look("D3", small.copied_plugin(script)),
        Seen(
            Kind.FINDING,
            HOOK,
            (line,),
            "The hook stops with exit 1 at every write of a Markdown file. It blocks nothing then, so a"
            " record with no stakes or no decider is written.",
        ),
    )


def d3_path_from_a_pattern(small: Small, pattern: str, path: str) -> None:
    """No record is tracked: the hook is asked about a path that the territory's pattern takes."""
    small.git("rm", "-q", RECORD)
    small.policy(POLICY, territory=[pattern])
    small.commit("no record yet")
    quiet(small.look("D3"))
    saw(small.look("D3", small.copied_plugin("exit 0\n")), silent(path, "exit 2, and the finding"))


def d3_no_plain_path(small: Small) -> None:
    small.git("rm", "-q", RECORD)
    small.policy(
        POLICY, territory=["!docs/records/old/**", "docs/records/rec-[0-9]*.md", "docs/records/*.txt"]
    )
    small.commit("no record yet")
    idle(
        small.look("D3"),
        "no decision record is tracked, and no pattern of a record policy's territory names a plain path",
    )


def d3_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    stopped(small.look("D3"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D3"))


def d3_switched_off(small: Small) -> None:
    (small.home / "claude").mkdir()
    (small.home / "claude/settings.json").write_text('{"enabledPlugins": {"const-decision-records@m": true}}')
    small.write_json(SETTINGS, {"enabledPlugins": {"const-decision-records@m": False}})
    stopped(
        small.look("D3"),
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here",
    )
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"const-decision-records@other": True}})
    quiet(small.look("D3"))


def d3_settings_of_another_form(small: Small, text: str, reason: str) -> None:
    small.write(SETTINGS, text)
    stopped(small.look("D3"), reason)


def d3_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    stopped(small.look("D3"), REFUSED)
    small.dials(record_policies=[])
    idle(small.look("D3"), NO_POLICY)
    (small.root / DIALS).unlink()
    idle(small.look("D3"), NO_DIALS)


@item(
    74,
    "D3 asks the module's own hook in a copy about a record with no stakes, and tells one that lets it pass",
)
def test_d3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(d3_refused, severity=None),
        partial(d3_refused, severity="block"),
        partial(d3_refused, severity="warn"),
        partial(
            d3_hook_is_silent, script="exit 0\n", severity=None, wanted="exit 2, and the finding", lines=()
        ),
        partial(
            d3_hook_is_silent,
            script="echo 'GREEN: all fine'\n",
            severity=None,
            wanted="exit 2, and the finding",
            lines=("GREEN: all fine",),
        ),
        partial(
            d3_hook_is_silent,
            script=f"echo 'RED: {RECORD}: stakes missing' >&2\nexit 0\n",
            severity=None,
            wanted="exit 2, and the finding",
            lines=(f"RED: {RECORD}: stakes missing",),
        ),
        partial(
            d3_hook_is_silent,
            script="exit 0\n",
            severity="warn",
            wanted="exit 0 with the finding in its answer",
            lines=(),
        ),
        partial(
            d3_blocks_under_warn,
            script=f"echo 'RED: {RECORD}: stakes missing' >&2\nexit 2\n",
        ),
        partial(
            d3_hook_is_silent,
            script=f"echo 'RED: {RECORD}: stakes missing' >&2\nexit 0\n",
            severity="warn",
            wanted="exit 0 with the finding in its answer",
            lines=(f"RED: {RECORD}: stakes missing",),
        ),
        partial(d3_hook_breaks, script="echo 'BROKEN: no more'\nexit 1\n", line="BROKEN: no more"),
        partial(d3_hook_breaks, script="exit 1\n", line="it printed nothing"),
        partial(d3_path_from_a_pattern, pattern="docs/records/*.md", path="docs/records/diagnose-canary.md"),
        partial(
            d3_path_from_a_pattern, pattern="docs/records/**", path="docs/records/diagnose/diagnose-canary.md"
        ),
        d3_no_plain_path,
        d3_hooks_off,
        d3_switched_off,
        partial(
            d3_settings_of_another_form,
            text="{",
            reason=".claude/settings.json cannot be read: Expecting property name enclosed in double quotes:"
            " line 1 column 2 (char 1)",
        ),
        partial(d3_settings_of_another_form, text="[]", reason=".claude/settings.json holds no JSON object"),
        partial(
            d3_settings_of_another_form,
            text='{"enabledPlugins": []}',
            reason=".claude/settings.json holds a `enabledPlugins` of another form than Claude Code's",
        ),
        d3_cannot_look,
    )


def d4_warns(small: Small) -> None:
    own(small, severity="warn")
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("`constitution.yaml`, under `const-decision-records`",),
            "A decision record with no stakes or no decider is written, and the session is told. The scan"
            " stays red.",
        ),
    )


def d4_quiet(small: Small, severity: str | None) -> None:
    if severity is not None:
        own(small, severity=severity)
    quiet(small.look("D4"))


def d4_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records", severity="warn")
    stopped(small.look("D4"), REFUSED)
    small.dials(record_policies=[], severity="warn")
    idle(small.look("D4"), NO_POLICY)


@item(75, "D4 tells that the hook before a write does not block")
def test_d4(play: Callable[..., None]) -> None:  # noqa: F811
    play(d4_warns, partial(d4_quiet, severity=None), partial(d4_quiet, severity="block"), d4_cannot_look)


# ---------------------------------------------------------------- D5 to D7: documents and record policies

OUTSIDE_MEANS = (
    "The gate never looks at these. If they are decision records, a missing stakes or decider there is never"
    " found. If they are not, nothing is wrong."
)
CARRIES = "stakes: process\ndecider: The owner of the shop\n"


def d5_one_outside(small: Small) -> None:
    small.write("docs/notes/old-ruling.md", envelope("old-ruling", "task-record", CARRIES))
    small.write("docs/policies/pol-0003-other.md", envelope("pol-0003-other", extra=CARRIES))  # a policy
    small.commit("a ruling among the notes")
    looked = small.look("D5")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "`docs/notes/old-ruling.md`",
            (
                "1 document carries `stakes` and `decider`, and no record policy that"
                " `const-decision-records.record_policies` in `constitution.yaml` names governs it",
            ),
            OUTSIDE_MEANS,
        ),
    )
    same(looked.amount, "8 Markdown files")


def d5_two_outside(small: Small) -> None:
    small.write("docs/notes/old-ruling.md", envelope("old-ruling", "task-record", CARRIES))
    small.write("ruling.md", envelope("ruling", extra="stakes: anything\ndecider: someone\n"))
    small.write("docs/notes/half.md", envelope("half", "task-record", "stakes: process\n"))  # no decider
    small.commit("rulings among the notes")
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`docs/notes/old-ruling.md`, `ruling.md`",
            (
                "2 documents carry `stakes` and `decider`, and no record policy that"
                " `const-decision-records.record_policies` in `constitution.yaml` names governs them",
            ),
            OUTSIDE_MEANS,
        ),
    )


def d5_quiet(small: Small) -> None:
    quiet(small.look("D5"), "6 Markdown files")


def d5_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    stopped(small.look("D5"), REFUSED)
    small.dials(record_policies=[])
    idle(small.look("D5"), NO_POLICY)
    small.dials(record_policies=[POLICY])
    no_root_policy(small)
    idle(small.look("D5"), NO_ROOT)


@item(76, "D5 names the documents that carry stakes and a decider where no record policy governs")
def test_d5(play: Callable[..., None]) -> None:  # noqa: F811
    play(d5_one_outside, d5_two_outside, d5_quiet, d5_cannot_look)


OTHER_KIND_MEANS = (
    "The scan is red over each of them, and each fix it gives tells you to change the document. If these are"
    " not decision records, the dial names the wrong policy, and the fix is there."
)


def notes_governed(small: Small, names: str) -> None:
    """The record policy governs all of `docs/`, where notes of another type stand, one for each letter."""
    small.policy(POLICY, territory=["docs/**"])
    for name in names:
        small.write(f"docs/notes/{name}.md", envelope(name))
    small.commit("the notes governed")


def d6_mostly_no_records(small: Small) -> None:
    notes_governed(small, "abc")
    looked = small.look("D6")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            "`pol-0002-records` in `const-decision-records.record_policies` in `constitution.yaml`",
            (
                "3 of the 5 documents it governs carry no `stakes`, no `decider` and another type than"
                " task-record",
                "`docs/notes/a.md`, `docs/notes/b.md`, `docs/notes/c.md`",
            ),
            OTHER_KIND_MEANS,
        ),
    )
    same(looked.amount, "5 documents that a record policy governs")


def d6_quiet(small: Small, names: str, amount: str) -> None:
    """One such document, or half of them, is no sign that the dial names the wrong policy."""
    if names:
        notes_governed(small, names)
    quiet(small.look("D6"), amount)


def d6_one_document(small: Small) -> None:
    """A policy that governs one document, and that one no record, is no sign yet that it is the wrong one."""
    small.policy(POLICY, territory=["docs/notes/a.md"])
    small.write("docs/notes/a.md", envelope("a"))
    small.commit("one note governed")
    quiet(small.look("D6"), "1 document that a record policy governs")


def d6_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    stopped(small.look("D6"), REFUSED)
    small.dials(record_policies=[])
    idle(small.look("D6"), NO_POLICY)


@item(77, "D6 names a record policy whose documents are mostly no decision records")
def test_d6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d6_mostly_no_records,
        partial(d6_quiet, names="", amount="1 document that a record policy governs"),
        partial(d6_quiet, names="a", amount="3 documents that a record policy governs"),
        partial(d6_quiet, names="ab", amount="4 documents that a record policy governs"),
        d6_one_document,
        d6_cannot_look,
    )


def reaches_nothing(pattern: str, fix: str | None = None) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{pattern}` in the territory of `pol-0002-records`, a record policy",
        ("it reaches none of the Markdown files that git lists, and the other patterns of the territory do",),
        "This pattern governs no document now. That is right while no record lies there yet. If records lie"
        " elsewhere, they are not examined.",
        fix,
    )


def d7_dead_beside_a_live_one(small: Small, pattern: str, fix: str | None) -> None:
    small.policy(POLICY, territory=["docs/records/**", pattern])
    looked = small.look("D7")
    saw(looked, reaches_nothing(pattern, fix))
    same(looked.amount, "2 patterns")


def d7_quiet(small: Small, territory: list[str] | None, amount: str) -> None:
    if territory is not None:
        small.policy(POLICY, territory=territory)
    quiet(small.look("D7"), amount)


def d7_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    stopped(small.look("D7"), REFUSED)
    small.dials(record_policies=[])
    idle(small.look("D7"), NO_POLICY)


@item(
    78, "D7 names a dead pattern of a record policy's territory beside a live one, with a form seen to work"
)
def test_d7(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(d7_dead_beside_a_live_one, pattern="docs/decisions/**", fix=None),
        partial(
            d7_dead_beside_a_live_one,
            pattern="./docs/notes/**",
            fix="In `constitution.yaml`, write the pattern under `pol-0002-records` as `docs/notes/**`.",
        ),
        partial(
            d7_dead_beside_a_live_one,
            pattern="Docs/Notes/*.md",
            fix="In `constitution.yaml`, write the pattern under `pol-0002-records` in the letter case of"
            " `docs/notes/plan.md`, which it reaches only so.",
        ),
        partial(d7_quiet, territory=None, amount="1 pattern"),
        partial(d7_quiet, territory=["docs/records/**", "docs/notes/*.md"], amount="2 patterns"),
        partial(d7_quiet, territory=["docs/records/**", "!docs/gone/**"], amount="1 pattern"),
        partial(d7_quiet, territory=["docs/decisions/**", "docs/gone/**"], amount="0 patterns"),  # N4, by D1
        d7_cannot_look,
    )


# ---------------------------------------------------------------- D8 to D10: the dials the skills read

DECIDERS = "`const-decision-records.deciders` in `constitution.yaml`"
EVERY_LEVEL = {"process": ["The owner"], "product": ["The owner"], "architecture": ["The builder"]}


def d8_no_mapping(small: Small, value: object) -> None:
    own(small, deciders=value)
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            DECIDERS,
            ("it is no mapping",),
            "The skill reads it as written, and no level names a decider. A session then asks who decides, or"
            " reads the value in its own way.",
            "In `constitution.yaml`, write it as `deciders: {process: [<names>], product: [<names>],"
            " architecture: [<names>]}`.",
        ),
    )


def d8_no_level(small: Small) -> None:
    own(small, deciders={**EVERY_LEVEL, "routine": ["The clerk"]})
    looked = small.look("D8")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            DECIDERS,
            ("its key `routine` is none of the recorded levels `process`, `product`, `architecture`",),
            "No record has this stakes level, so the names under it are never the decider of a record.",
            "In `constitution.yaml`, put the names under one of process, product, architecture.",
        ),
    )
    same(looked.amount, "4 levels")


def d8_no_list(small: Small) -> None:
    own(small, deciders={**EVERY_LEVEL, "process": "The owner"})
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            DECIDERS,
            ("under `process` it holds no list",),
            "The skill reads it as written, so a session may read the value as one name or as none.",
            "In `constitution.yaml`, write the names under `process` as a list, one `- ` item each.",
        ),
    )


def d8_no_name(small: Small, names: list[object]) -> None:
    own(small, deciders={**EVERY_LEVEL, "product": names})
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            DECIDERS,
            ("under `product` an item is not a name: it is empty or no text",),
            "A session may write that item as the decider of a record, or ask who decides.",
            "In `constitution.yaml`, write each item under `product` as the name of a person or a role.",
        ),
    )


def d8_nobody_at_a_level(small: Small) -> None:
    own(small, deciders={"process": ["The owner"], "product": []})
    looked = small.look("D8")
    saw(
        looked,
        Seen(
            Kind.FACT,
            DECIDERS,
            ("it names nobody for `product`, `architecture`",),
            "At these levels the skill has the session ask who decides.",
        ),
    )
    same(looked.amount, "2 levels")


EMPTY_DECIDERS: tuple[object, ...] = (None, {}, [], {"process": [], "product": []})
EMPTY_PAIRS: tuple[object, ...] = (None, [])


def d8_key_no_text(small: Small) -> None:
    """A key YAML reads as a number is named as written, and the check comes to its end."""
    own(
        small, deciders={"process": ["Dana Moss"], "product": ["Lee Park"], "architecture": ["Kim"], 1: ["a"]}
    )
    looked = small.look("D8")
    evidence = [thing.evidence for thing in looked.seen]
    wanted = [("its key `1` is none of the recorded levels `process`, `product`, `architecture`",)]
    same((looked.stopped, evidence), (None, wanted))


def d8_empty(small: Small, value: object) -> None:
    own(small, **({} if value is None else {"deciders": value}))
    idle(small.look("D8"), "`deciders` names nobody, so the skill has the session ask who decides")


def d8_sound(small: Small) -> None:
    own(small, deciders=EVERY_LEVEL)
    quiet(small.look("D8"), "3 levels")


def d8_refused(small: Small) -> None:
    small.dials(record_policies="pol-0002-records", deciders=EVERY_LEVEL)
    stopped(small.look("D8"), REFUSED)


@item(79, "D8 names each wrong form of `deciders`, and the levels where it names nobody")
def test_d8(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(partial(d8_no_mapping, value=value) for value in ("The owner", ["The owner"], 3)),
        d8_no_level,
        d8_no_list,
        *(partial(d8_no_name, names=names) for names in (["The owner", ""], [" "], [3], [None])),
        d8_nobody_at_a_level,
        d8_key_no_text,
        *(partial(d8_empty, value=value) for value in EMPTY_DECIDERS),
        d8_sound,
        d8_refused,
    )


EXAMPLES = "`const-decision-records.boundary_examples` in `constitution.yaml`"
PAIR = {"routine": "the colour of a shelf", "recorded": "the day the stock is counted"}
OTHER_FORM_MEANS = (
    "A pair is a routine call beside a recorded one. A session reads this entry as written, as a pair or not."
)
TWO_KEYS = "In `constitution.yaml`, give the entry the two keys `routine` and `recorded`, and no other."


def d9_no_list(small: Small, value: object) -> None:
    own(small, boundary_examples=value)
    saw(
        small.look("D9"),
        Seen(
            Kind.FINDING,
            EXAMPLES,
            ("it is no list",),
            "The skill reads it as written. A session may then draw the line between routine and recorded"
            " calls by no pair of the project's own.",
            "In `constitution.yaml`, write it as a list, each item with `routine` and `recorded`.",
        ),
    )


def d9_other_form(small: Small, entry: object, evidence: str) -> None:
    own(small, boundary_examples=[PAIR, entry])
    looked = small.look("D9")
    saw(looked, Seen(Kind.FINDING, f"{EXAMPLES}, entry 2", (evidence,), OTHER_FORM_MEANS, TWO_KEYS))
    same(looked.amount, "2 pairs")


def d9_no_text(small: Small, entry: dict[str, object]) -> None:
    own(small, boundary_examples=[entry])
    saw(
        small.look("D9"),
        Seen(
            Kind.FINDING,
            f"{EXAMPLES}, entry 1",
            ("`routine` or `recorded` holds no text",),
            "Half of the pair is missing, so it shows no line between the two.",
            "In `constitution.yaml`, write an example call under each of the two keys.",
        ),
    )


def d9_every_entry(small: Small) -> None:
    """Each wrong entry is named, and the sound ones between them are not."""
    own(small, boundary_examples=["x", PAIR, {"routine": "a"}])
    looked = small.look("D9")
    same([thing.what for thing in looked.seen], [f"{EXAMPLES}, entry 1", f"{EXAMPLES}, entry 3"])
    same(looked.amount, "3 pairs")


def d9_empty(small: Small, value: object) -> None:
    own(small, **({} if value is None else {"boundary_examples": value}))
    idle(small.look("D9"), "`boundary_examples` is empty, so the skill uses its own seed pairs")


def d9_sound(small: Small) -> None:
    own(small, boundary_examples=[PAIR])
    quiet(small.look("D9"), "1 pair")
    own(small, boundary_examples=[PAIR, PAIR])
    quiet(small.look("D9"), "2 pairs")


def d9_refused(small: Small) -> None:
    small.dials(record_policies="pol-0002-records", boundary_examples=[PAIR])
    stopped(small.look("D9"), REFUSED)


@item(80, "D9 names each wrong form of `boundary_examples`")
def test_d9(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(partial(d9_no_list, value=value) for value in ("x", PAIR, 3)),
        partial(d9_other_form, entry="x", evidence="it has no keys"),
        partial(d9_other_form, entry=None, evidence="it has no keys"),
        partial(d9_other_form, entry={}, evidence="it has no keys"),
        partial(d9_other_form, entry={"routine": "a"}, evidence="it has `routine`"),
        partial(d9_other_form, entry={**PAIR, "why": "x"}, evidence="it has `routine`, `recorded`, `why`"),
        partial(
            d9_other_form, entry={"routine": "a", "Recorded": "b"}, evidence="it has `routine`, `Recorded`"
        ),
        *(
            partial(d9_no_text, entry=entry)
            for entry in ({**PAIR, "routine": ""}, {**PAIR, "recorded": " \n"}, {**PAIR, "recorded": 3})
        ),
        d9_every_entry,
        *(partial(d9_empty, value=value) for value in EMPTY_PAIRS),
        d9_sound,
        d9_refused,
    )


TRAILER = "`const-decision-records.note_trailer` in `constitution.yaml`"


def d10_no_key(small: Small, value: object, shown: str) -> None:
    own(small, note_trailer=value)
    looked = small.look("D10")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            TRAILER,
            (f"it holds {shown}, which git does not take as the key of a trailer",),
            "The promotion skill counts the commit notes by this key, and git finds none under it.",
            "In `constitution.yaml`, write one word of letters, digits and hyphens, such as `Theme`.",
        ),
    )
    same(looked.amount, "")


def d10_no_commit(small: Small, message: tuple[str, ...]) -> None:
    """No commit carries it: none at all, or one where the line stands in another paragraph than the last."""
    own(small, note_trailer="Theme")
    if message:
        small.commit(*message)
    looked = small.look("D10")
    saw(
        looked,
        Seen(
            Kind.FACT,
            TRAILER,
            ("no commit of the history carries the trailer `Theme:`",),
            "The promotion skill finds no theme by this key. That is right while nobody has written such a"
            " note yet.",
        ),
    )
    same(looked.amount, "0 commits with the trailer")


def d10_carried(small: Small) -> None:
    own(small, note_trailer="Theme")
    small.commit("the shelves move", "Theme: shelves")
    quiet(small.look("D10"), "1 commit with the trailer")
    small.commit("the shelves move again", "Theme: shelves")
    quiet(small.look("D10"), "2 commits with the trailer")


def d10_empty(small: Small, value: object) -> None:
    own(small, **({} if value is None else {"note_trailer": value}))
    idle(small.look("D10"), "`note_trailer` is empty, so the promotion skill reads the commit messages alone")


def d10_refused(small: Small) -> None:
    small.dials(record_policies="pol-0002-records", note_trailer="Theme")
    stopped(small.look("D10"), REFUSED)


@item(81, "D10 names a `note_trailer` that is no trailer key, and one that no commit carries")
def test_d10(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(d10_no_key, value="Theme:", shown="`Theme:`"),
        partial(d10_no_key, value="my theme", shown="`my theme`"),
        partial(d10_no_key, value="-Theme", shown="`-Theme`"),
        partial(d10_no_key, value="a\nb", shown="`a\\nb`"),
        partial(d10_no_key, value=3, shown="no text"),
        partial(d10_no_key, value=["Theme"], shown="no text"),
        partial(d10_no_commit, message=()),
        partial(d10_no_commit, message=("the shelves move", "Theme: shelves", "and one more paragraph")),
        partial(d10_no_commit, message=("the shelves move", "Topic: shelves")),
        d10_carried,
        *(partial(d10_empty, value=value) for value in (None, "")),
        d10_refused,
    )


# ---------------------------------------------------------------- D11 and D12: CI and the dial `accepted`

NO_CALL = (
    "The hook sees a write through the file tools alone. A record with no stakes or no decider that a shell"
    " command, a merge or an editor writes can land, unless CI runs the scan."
)


def no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "The hook sees a write through the file tools alone. A record that a shell command, a merge or an"
        " editor writes is examined only when someone runs the scan.",
    )


def d11_no_ci(small: Small) -> None:
    saw(small.look("D11"), no_ci())


def d11_untracked_ci(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-decision-record.sh --scan\n")
    saw(small.look("D11"), no_ci())


def d11_no_call(small: Small, files: dict[str, str], what: str) -> None:
    for path, text in files.items():
        small.write(path, text)
    small.commit("CI")
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            what,
            ("neither these files nor the files they name call `check-decision-record.sh` with `--scan`",),
            NO_CALL,
        ),
    )


def d11_calls_the_scan(small: Small, files: dict[str, str]) -> None:
    for path, text in files.items():
        small.write(path, text)
    small.commit("CI")
    quiet(small.look("D11"))


def d11_cannot_look(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    stopped(small.look("D11"), REFUSED)
    small.dials(record_policies=[])
    idle(small.look("D11"), NO_POLICY)


@item(82, "D11 tells whether CI runs the scan")
def test_d11(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d11_no_ci,
        d11_untracked_ci,
        partial(
            d11_no_call,
            files={
                WORKFLOW: "steps:\n  - run: make test\n  # - run: sh check-decision-record.sh --scan\n",
                ".gitlab-ci.yml": "test:\n  script: make test\n",
            },
            what="`.github/workflows/ci.yml`, `.gitlab-ci.yml`",
        ),
        partial(
            d11_no_call,
            files={WORKFLOW: "steps:\n  - run: sh plugin/scripts/check-decision-record.sh\n"},
            what="`.github/workflows/ci.yml`",
        ),
        partial(
            d11_calls_the_scan,
            files={WORKFLOW: "steps:\n  - run: sh plugin/scripts/check-decision-record.sh --scan\n"},
        ),
        partial(
            d11_calls_the_scan,
            files={
                WORKFLOW: "steps:\n  - run: sh tools/lint.sh\n",
                "tools/lint.sh": "sh plugin/scripts/check-decision-record.sh \\\n  --scan\n",
            },
        ),
        d11_cannot_look,
    )


MEANT = {"scenario": "DR-2", "seen": "NONE", "reason": "the shop asks nobody who decides"}
ACCEPTS_NOTHING = "It accepts nothing. A run reads it as if it were not there."


def finds(entry: str, evidence: str, fix: str | None = None, means: str = ACCEPTS_NOTHING) -> Seen:
    return Seen(Kind.FINDING, entry, (evidence,), means, fix)


def accepting(small: Small, value: object) -> None:
    own(small, accepted=value)


def d12_sound_entries(small: Small) -> None:
    accepting(
        small, [MEANT, {**MEANT, "seen": "NAMED"}, {**MEANT, "scenario": "DR-5", "seen": "WRONG-COUNT"}]
    )
    quiet(small.look("D12"), "3 entries")
    accepting(small, [MEANT])
    quiet(small.look("D12"), "1 entry")


def d12_no_entry(small: Small) -> None:
    idle(small.look("D12"), "`accepted` holds no entry")
    nothing: tuple[object, ...] = (None, [])
    for empty in nothing:
        accepting(small, empty)
        idle(small.look("D12"), "`accepted` holds no entry")


def d12_no_list(small: Small, value: object) -> None:
    accepting(small, value)
    saw(
        small.look("D12"),
        finds(
            "`const-decision-records.accepted`",
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `scenario`, `seen` and `reason`.",
        ),
    )


def d12_entry_of_another_form(small: Small, entry: object, evidence: str) -> None:
    accepting(small, [MEANT, entry])
    fix = "In `constitution.yaml`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    saw(small.look("D12"), finds("`const-decision-records.accepted`, entry 2", evidence, fix))


def d12_no_such_scenario(small: Small, named: object, shown: str) -> None:
    accepting(small, [{**MEANT, "scenario": named}])
    keys = "`DR-2`, `DR-3`, `DR-4`, `DR-5`"
    saw(
        small.look("D12"),
        finds(
            "`const-decision-records.accepted`, entry 1", f"{shown}, and the module has the scenarios {keys}"
        ),
    )


def d12_no_wrong_end(small: Small, named: object, shown: str) -> None:
    """A right end, or one a person judges, is none: no run is asked about there."""
    accepting(small, [{**MEANT, "seen": named}])
    ends = "`NONE`, `NAMED`, `COMMITTER`, `OUTSIDE`, `INVALID`, `BROKEN`, `LOOSENED`"
    saw(
        small.look("D12"),
        finds(
            "`const-decision-records.accepted`, entry 1", f"{shown}, and the wrong ends of DR-2 are {ends}"
        ),
    )


def d12_no_reason(small: Small, reason: object) -> None:
    accepting(small, [{**MEANT, "reason": reason}])
    fix = "In `constitution.yaml`, write in `reason` why the project means it."
    saw(small.look("D12"), finds("`const-decision-records.accepted`, entry 1", "`reason` holds no text", fix))


def d12_two_for_one_end(small: Small) -> None:
    accepting(small, [MEANT, {**MEANT, "seen": "NAMED"}, {**MEANT, "reason": "another"}])
    saw(
        small.look("D12"),
        finds(
            "`const-decision-records.accepted`, entry 3",
            "it names the end `NONE` of DR-2, as entry 1 does",
            "In `constitution.yaml`, keep one of the two.",
            "One reason alone is told: that of the first entry that has one.",
        ),
    )


def d12_every_fault_of_an_entry(small: Small) -> None:
    """An entry with two faults gives two findings, and the next entry is still read."""
    accepting(small, [{**MEANT, "seen": "ASKED", "reason": " "}, "DR-2"])
    looked = small.look("D12")
    same((looked.stopped, looked.idle, looked.amount), (None, None, "2 entries"))
    same(
        [thing.what for thing in looked.seen],
        [f"`const-decision-records.accepted`, entry {n}" for n in (1, 1, 2)],
    )


def d12_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(record_policies="pol-0002-records", accepted=["x"])
    same([thing.kind for thing in small.look("D12").seen], [Kind.FINDING])
    small.write(DIALS, "- a\n")
    stopped(small.look("D12"), REFUSED)
    (small.root / DIALS).unlink()
    idle(small.look("D12"), NO_DIALS)


@item(83, "D12 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d12(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d12_sound_entries,
        d12_no_entry,
        *(partial(d12_no_list, value=value) for value in ("DR-2", {}, MEANT, 0, False)),
        partial(d12_entry_of_another_form, entry="DR-2", evidence="it has no keys"),
        partial(d12_entry_of_another_form, entry=None, evidence="it has no keys"),
        partial(
            d12_entry_of_another_form,
            entry={"scenario": "DR-2", "seen": "NONE"},
            evidence="its keys are `scenario`, `seen`",
        ),
        partial(
            d12_entry_of_another_form,
            entry={**MEANT, 4: "x"},
            evidence="its keys are `scenario`, `seen`, `reason`, `4`",
        ),
        partial(d12_no_such_scenario, named="DR-1", shown="`scenario: DR-1`"),
        partial(d12_no_such_scenario, named="x\ny", shown="`scenario: x\\ny`"),
        partial(d12_no_such_scenario, named=["DR-2"], shown="`scenario` holds no text"),
        partial(d12_no_wrong_end, named="ASKED", shown="`seen: ASKED`"),
        partial(d12_no_wrong_end, named="REFUSED", shown="`seen: REFUSED`"),
        partial(d12_no_wrong_end, named="RECORDED", shown="`seen: RECORDED`"),
        partial(d12_no_wrong_end, named=False, shown="`seen` holds no text"),
        *(partial(d12_no_reason, reason=reason) for reason in ("", " \n", None, True, ["x"])),
        d12_two_for_one_end,
        d12_every_fault_of_an_entry,
        d12_reads_past_other_settings,
    )


# ---------------------------------------------------------------- the entry

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [<project>]"
    " | --run <key> --credential <file> [<project>], each with [--scratch <folder>]"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    keys = [f"D{number}" for number in range(1, 13)]
    same([line.split("  ")[0] for line in lines if line[:1] == "D" and line[1:2].isdigit()], keys)
    closing = "8 of 12 checks ran, 0 could not, 4 had nothing to look at. finding: 0, fact: 1, relay: 1"
    same(lines[-1], closing)


def entry_checks_that_could_not(small: Small) -> None:
    small.dials(record_policies="pol-0002-records")
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    closing = "2 of 12 checks ran, 9 could not, 1 had nothing to look at. finding: 1, fact: 0, relay: 1"
    same(done.stdout.splitlines()[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "one of the arguments --checks --copy --scenarios --run is required"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")
    unknown = "unrecognized arguments: --scan"
    broken(small.entry("--checks", ".", "--scan"), f"BROKEN: misinvocation: {unknown} — fix: {USAGE}")


def entry_without_python_or_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-decision-records needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-decision-records needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-decision-records needs the Python package constitution-layer-kit 2.12.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


@item(84, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        entry_checks,
        entry_checks_that_could_not,
        entry_misused,
        entry_without_python_or_a_library,
        entry_without_the_shared_package,
    )
