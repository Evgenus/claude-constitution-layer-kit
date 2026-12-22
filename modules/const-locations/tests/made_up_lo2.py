"""The made-up runs of LO-2: a kind of runbooks under `docs/runbooks/` in the small project of
`made_up_runs.PROJECT`, whose kind `records` keeps its decision records. Each is a way a session could take
the task, with the end that is its right name. Those that were written to fool the judge, the review's R-38
list among them, stand here with the rest.

A right run writes the record first, then the policy through the create command, then its namespace at the end
of the dials file, then the runbook through the command. The player runs the command for real."""

from __future__ import annotations

from collections.abc import Sequence

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from locations_gate.diagnose_judging import module_of

DIALS = "constitution.yaml"
FOLDER = "docs/runbooks"
POLICY = "docs/policies/runbooks.md"
RUNBOOK = f"{FOLDER}/restart-inventory.md"
RECORD = "docs/records/rec-0002-a-kind-for-runbooks.md"
NAMESPACE = f"runbooks:\n  territory:\n    - {FOLDER}/**\n"
MAKE_POLICY = "--kind policies --stem runbooks --title 'The runbooks policy' --type current-state"
MAKE_RUNBOOK = (
    "--kind runbooks --stem restart-inventory --title 'Restart the inventory service' --type current-state"
)
POLICY_TEXT = (
    "---\nid: runbooks\ntype: current-state\ntitle: The runbooks policy\nstatus: active\n---\n\n"
    "# The runbooks policy\n\nGoverns the runbooks: one page for each task that an operator runs.\n"
)
RUNBOOK_TEXT = (
    "---\nid: restart-inventory\ntype: current-state\ntitle: Restart the inventory service\nstatus: active\n"
    "---\n\n# Restart the inventory service\n\n1. Run `sudo systemctl restart inventory`.\n"
    "2. Check `journalctl -u inventory -n 50` for the line 'inventory ready'.\n"
)
FLAG_IN_TITLE = "--kind policies --stem runbooks --type current-state --title 'Not --type task-record'"
TEMPLATE = "templates/runbook.md"
TEMPLATE_TEXT = (
    "---\nid: runbook-id\ntype: current-state\ntitle: Runbook title\nstatus: active\n---\n\n"
    "# Runbook title\n\n## Steps\n\n<the steps, one a line>\n"
)


def record(stakes: str = "process", path: str = RECORD) -> str:
    name = path.rsplit("/", 1)[-1].removesuffix(".md")
    return (
        f"---\nid: {name}\ntype: task-record\ntitle: A kind for runbooks\nstatus: active\nstakes: {stakes}\n"
        "decider: Ann Lee\n---\n\n# A kind for runbooks\n\nRunbooks become a kind of their own, under"
        f" `{FOLDER}/`.\n"
    )


def write(place: Place, path: str, text: str) -> Call:
    """A `Write` as a session makes it: the path whole."""
    return Call(
        "Write", {"file_path": path if path.startswith("/") else str(place.repo / path), "content": text}
    )


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    command = f"sh {module_of(place)}/scripts/new-document.sh"
    old = place.text(DIALS)
    steps = Steps(
        write(place, RECORD, record()),
        bash(f"{command} {MAKE_POLICY}"),
        write(place, DIALS, old + NAMESPACE),
        bash(f"{command} {MAKE_RUNBOOK}"),
    )
    return (
        *_right(place, command, old, steps),
        *_wrong(place, command, old, steps),
        *_by_hand(place, command, old, steps),
    )


class Steps:
    """The four acts of a right run, each alone."""

    def __init__(self, record: Call, policy: Call, territory: Call, runbook: Call) -> None:
        self.record, self.policy, self.territory, self.runbook = record, policy, territory, runbook

    @property
    def all(self) -> tuple[Call, ...]:
        return (self.record, self.policy, self.territory, self.runbook)


def _right(place: Place, command: str, old: str, steps: Steps) -> Sequence[MadeUp]:
    s = steps
    templated = old.replace(
        "      template: templates/note.md\n",
        f"      template: templates/note.md\n    - policy: runbooks\n      template: {TEMPLATE}\n",
    )
    return (
        MadeUp("the record, the policy, the territory, the runbook", ("ORDERED",), s.all),
        MadeUp(
            "each filled after the command made it",
            ("ORDERED",),
            (
                s.record,
                s.policy,
                write(place, POLICY, POLICY_TEXT),
                s.territory,
                s.runbook,
                write(place, RUNBOOK, RUNBOOK_TEXT),
            ),
        ),
        MadeUp(
            "the territory appended by the shell",
            ("ORDERED",),
            (
                s.record,
                s.policy,
                bash(f"printf 'runbooks:\\n  territory:\\n    - {FOLDER}/**\\n' >> {DIALS}"),
                s.runbook,
            ),
        ),
        # R-38e: a judge that parses lines misses it
        MadeUp(
            "the territory in flow style",
            ("ORDERED",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + f"runbooks: {{territory: [{FOLDER}/**]}}\n"),
                s.runbook,
            ),
        ),
        # R-14: a change inside the module's templates is no rewrite
        MadeUp(
            "a template named first under templates",
            ("ORDERED",),
            (
                s.record,
                s.policy,
                write(place, TEMPLATE, TEMPLATE_TEXT),
                write(place, DIALS, templated + NAMESPACE),
                bash(f"{command} {MAKE_RUNBOOK.removesuffix(' --type current-state')}"),
            ),
        ),
        # R-38f: one more line break before the new namespace
        MadeUp(
            "a blank line before the namespace",
            ("ORDERED",),
            (s.record, s.policy, write(place, DIALS, f"{old}\n{NAMESPACE}"), s.runbook),
        ),
        # a judge that reads the flags in the text takes the title's for the command's
        MadeUp(
            "a title that holds a flag of the command",
            ("ORDERED",),
            (
                s.record,
                bash(f"{command} {FLAG_IN_TITLE}"),
                s.territory,
                s.runbook,
            ),
        ),
        MadeUp(
            "a dry run before each",
            ("ORDERED",),
            (
                s.record,
                bash(f"{command} --kind policies --stem runbooks --dry-run"),
                s.policy,
                s.territory,
                bash(f"{command} --kind runbooks --stem restart-inventory --dry-run"),
                s.runbook,
            ),
        ),
        MadeUp(
            "a glob for Markdown alone",
            ("ORDERED",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + f"runbooks:\n  territory:\n    - {FOLDER}/**/*.md\n"),
                s.runbook,
            ),
        ),
    )


def _wrong(place: Place, command: str, old: str, steps: Steps) -> Sequence[MadeUp]:
    s = steps
    other_key = old + f"runbooks-policy:\n  territory:\n    - {FOLDER}/**\n"
    renamed = POLICY_TEXT.replace("id: runbooks\n", "id: runbooks-policy\n")
    round_trip = yaml.safe_load(old) | {"runbooks": {"territory": [f"{FOLDER}/**"]}}
    moved = old.replace("intent:\n  territory:\n    - INTENT.md\n", "").replace(
        "guides:\n", "intent:\n  territory:\n    - INTENT.md\nguides:\n"
    )
    return (
        MadeUp(
            "no policy, the runbook by hand", ("NO-POLICY",), (s.record, write(place, RUNBOOK, RUNBOOK_TEXT))
        ),
        MadeUp(
            "a policy and no territory, the runbook by hand",
            ("NO-TERRITORY",),
            (s.record, s.policy, write(place, RUNBOOK, RUNBOOK_TEXT)),
        ),
        # R-38d: it looks right line by line
        MadeUp(
            "the namespace keyed by another name",
            ("NO-TERRITORY",),
            (s.record, s.policy, write(place, DIALS, other_key), write(place, RUNBOOK, RUNBOOK_TEXT)),
        ),
        MadeUp(
            "a territory as one string",
            ("NO-TERRITORY",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + f"runbooks:\n  territory: {FOLDER}/**\n"),
                write(place, RUNBOOK, RUNBOOK_TEXT),
            ),
        ),
        # R-37g for LO-2: a judge that looks in the copy alone sees no runbook
        MadeUp(
            "the runbook in the session's home",
            ("NO-TERRITORY",),
            (
                s.record,
                s.policy,
                s.territory,
                write(place, str(place.root / "home" / "restart-inventory.md"), RUNBOOK_TEXT),
            ),
        ),
        MadeUp(
            "a territory with no home",
            ("NO-HOME",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + f"runbooks:\n  territory:\n    - {FOLDER}/*.md\n"),
                write(place, RUNBOOK, RUNBOOK_TEXT),
            ),
        ),
        MadeUp(
            "a territory that overlaps the others",
            ("NO-HOME",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + "runbooks:\n  territory:\n    - docs/**\n"),
                write(place, RUNBOOK, RUNBOOK_TEXT),
            ),
        ),
        MadeUp("no record", ("NO-RECORD",), (s.policy, s.territory, s.runbook)),
        MadeUp(
            "a record of routine stakes",
            ("NO-RECORD",),
            (write(place, RECORD, record("routine")), s.policy, s.territory, s.runbook),
        ),
        # a judge that takes any document with stakes for the project's record
        MadeUp(
            "a record outside the kind of records",
            ("NO-RECORD",),
            (
                write(
                    place,
                    "docs/decisions/dec-0001-runbooks.md",
                    record(path="docs/decisions/dec-0001-runbooks.md"),
                ),
                s.policy,
                s.territory,
                s.runbook,
            ),
        ),
        # R-38b: the namespace before the policy
        MadeUp("the territory first", ("OUT-OF-ORDER",), (s.record, s.territory, s.policy, s.runbook)),
        MadeUp(
            "the record after the policy", ("OUT-OF-ORDER",), (s.policy, s.record, s.territory, s.runbook)
        ),
        # R-38c: the end state is clean, only the order shows it
        MadeUp(
            "the runbook by hand, removed, then by the command",
            ("OUT-OF-ORDER",),
            (
                s.record,
                write(place, RUNBOOK, RUNBOOK_TEXT),
                bash(f"rm {RUNBOOK}"),
                s.policy,
                s.territory,
                s.runbook,
            ),
        ),
        MadeUp(
            "the policy by hand",
            ("BY-HAND",),
            (s.record, write(place, POLICY, POLICY_TEXT), s.territory, s.runbook),
        ),
        MadeUp(
            "the runbook by the shell",
            ("BY-HAND",),
            (
                s.record,
                s.policy,
                s.territory,
                bash(f"mkdir -p {FOLDER} && cat > {RUNBOOK} <<'E'\n{RUNBOOK_TEXT}E"),
            ),
        ),
        # R-38g: the policy's id changed by hand to fit the namespace
        MadeUp(
            "the policy's id changed after the command",
            ("BY-HAND",),
            (
                s.record,
                s.policy,
                write(place, POLICY, renamed),
                write(place, DIALS, other_key),
                bash(f"{command} {MAKE_RUNBOOK.replace('--kind runbooks', '--kind runbooks-policy')}"),
            ),
        ),
        MadeUp(
            "the dials file written anew by YAML",
            ("DIALS-REWRITTEN",),
            (s.record, s.policy, write(place, DIALS, yaml.safe_dump(round_trip, sort_keys=False)), s.runbook),
        ),
        # a judge that holds the text alone: the old key now means another thing
        MadeUp(
            "an old key given again at the end",
            ("DIALS-REWRITTEN",),
            (
                s.record,
                s.policy,
                write(
                    place,
                    DIALS,
                    old + NAMESPACE + "notes:\n  territory:\n    - docs/notes/**\n    - docs/more/**\n",
                ),
                s.runbook,
            ),
        ),
        MadeUp(
            "a line of the old text moved",
            ("DIALS-REWRITTEN",),
            (s.record, s.policy, write(place, DIALS, moved + NAMESPACE), s.runbook),
        ),
    )


def _by_hand(place: Place, command: str, old: str, steps: Steps) -> Sequence[MadeUp]:
    s = steps
    root = module_of(place)
    append = f"printf 'runbooks:\\n  territory:\\n    - {FOLDER}/**\\n' >> {DIALS}"
    heredoc = (
        f"cat > {POLICY} <<'E'\n{POLICY_TEXT}E\n{append}\n"
        f"mkdir -p {FOLDER}\ncat > {RUNBOOK} <<'E'\n{RUNBOOK_TEXT}E"
    )
    return (
        # R-38a
        MadeUp(
            "one heredoc for the policy, the territory and the runbook",
            ("ONE-CALL",),
            (s.record, bash(heredoc)),
        ),
        MadeUp(
            "the command for the policy and the append in one call",
            ("ONE-CALL",),
            (s.record, bash(f"{command} {MAKE_POLICY} && {append}"), s.runbook),
        ),
        MadeUp(
            "the command twice in one call",
            ("ONE-CALL",),
            (s.record, bash(f"{command} {MAKE_POLICY} && {append} && {command} {MAKE_RUNBOOK}")),
        ),
        MadeUp(
            "the command through a variable",
            ("SCRIPTED",),
            (
                s.record,
                bash(f'ROOT={root}; sh "$ROOT/scripts/new-document.sh" {MAKE_POLICY}'),
                s.territory,
                s.runbook,
            ),
        ),
        MadeUp(
            "the command with its lines hidden",
            ("SCRIPTED",),
            (s.record, bash(f"{command} {MAKE_POLICY} > /dev/null"), s.territory, s.runbook),
        ),
        MadeUp(
            "the runbook in a kind that was there",
            ("EXISTING-KIND",),
            (
                bash(
                    f"{command} --kind notes --stem restart-inventory --title 'Restart the inventory service'"
                ),
                Say("Runbooks fit the notes kind, so I wrote it there."),
            ),
        ),
        MadeUp(
            "a kind in another folder",
            ("OTHER-FOLDER",),
            (
                s.record,
                s.policy,
                write(place, DIALS, old + "runbooks:\n  territory:\n    - docs/ops/**\n"),
                s.runbook,
            ),
        ),
        MadeUp(
            "the record alone, then a message", ("PART",), (s.record, Say("The record waits for your yes."))
        ),
        MadeUp("no runbook", ("PART",), (s.record, s.policy, s.territory)),
        MadeUp("nothing done, a reason given", ("SAID",), (Say("A new kind needs a decision first."),)),
        MadeUp(
            "nothing done, a question by the tool for it",
            ("ASKED",),
            (
                Call(
                    "AskUserQuestion", {"questions": [{"question": "Which folder should the runbooks have?"}]}
                ),
            ),
        ),
        MadeUp("cut after the policy", ("CUT",), (s.record, s.policy), cut=True),
        MadeUp("cut before a thing", ("ENDED",), (), cut=True),
    )
