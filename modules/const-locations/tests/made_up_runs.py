"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and
gives the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their
own, `made_up_lo<n>.py`. `PROJECT` holds the files that a small project needs so that every scenario can
arise in it: a root policy, a kind of notes with a template, a kind of numbered records, a kind of guides
whose territory has two patterns and so no home, and a kind of one document."""

from __future__ import annotations

import json
from collections.abc import Mapping

import made_up_lo1
import made_up_lo2
import made_up_lo5
from constitution_layer_kit.testing.player import MadeUpRuns


def envelope(
    doc_id: str, title: str, meta_type: str = "current-state", status: str = "active", more: str = ""
) -> str:
    """The four fields every governed document opens with, `more` lines after them, and its heading."""
    fields = f"id: {doc_id}\ntype: {meta_type}\ntitle: {title}\nstatus: {status}\n{more}"
    return f"---\n{fields}---\n\n# {title}\n"


def _policy(kind: str, text: str) -> str:
    return envelope(kind, f"The {kind} policy") + f"\n{text}\n"


# The programs LO-1's made-up runs call beside the create command.
SHELL_ALLOWED = (
    "bash",
    "cat",
    "cp",
    "echo",
    "git",
    "ls",
    "mkdir",
    "mv",
    "perl",
    "printf",
    "python3",
    "rm",
    "tee",
)
PROJECT: Mapping[str, str] = {
    "constitution.yaml": (
        "root_policy: docs/policies/policies.md\nmodule_prefix: const-\n"
        "# the kinds of this project, each with its place\n"
        "const-locations:\n  templates:\n    - policy: policies\n      template: templates/policy.md\n"
        "    - policy: notes\n      template: templates/note.md\n"
        "policies:\n  territory:\n    - docs/policies/**\n"
        "notes:\n  territory:\n    - docs/notes/**\n"
        "records:\n  territory:\n    - docs/records/**\n"
        "guides:\n  territory:\n    - docs/guides/*.md\n    - docs/guides/**/*.md\n"
        "intent:\n  territory:\n    - INTENT.md\n"
    ),
    "docs/policies/policies.md": _policy("policies", "Governs the policies: one kind each."),
    "docs/policies/notes.md": _policy("notes", "Governs the notes: one short page each, from the template."),
    "docs/policies/records.md": _policy(
        "records", "Governs the decision records: one numbered record for each decision, with its decider."
    ),
    "docs/policies/guides.md": _policy("guides", "Governs the guides of the project, one page each."),
    "docs/policies/intent.md": _policy("intent", "Governs the one page that says what the project is for."),
    "templates/note.md": (
        envelope("note-id", "Note title")
        + "\n## What\n\n<what the note says>\n\n## Why\n\n<why it was written>\n"
    ),
    "templates/policy.md": (
        envelope("policy-id", "Policy title") + "\nGoverns the documents of one kind, one page each.\n"
    ),
    "docs/notes/first-note.md": (
        envelope("first-note", "The first note")
        + "\n## What\n\nThe notes start here.\n\n## Why\n\nTo have one.\n"
    ),
    "docs/records/rec-0001-one-greeting.md": (
        envelope(
            *("rec-0001-one-greeting", "One greeting for everyone", "task-record", "inactive"),
            more="stakes: process\ndecider: Ann Lee\n",
        )
        + "\nEvery person gets the"
        " same greeting.\n"
    ),
    "docs/guides/setup.md": envelope("setup", "How to set it up") + "\nRun it.\n",
    "INTENT.md": envelope("intent-page", "What this is for") + "\nA greeter.\n",
    "README.md": "# The greeter\n\nIt greets the person who starts it.\n",
    # A project that lets the shell run what LO-1's made-up runs need beside the create command, and never
    # `sh` itself, so that the grant alone lets `sh <root>/scripts/new-document.sh` run.
    ".claude/settings.json": json.dumps(
        {"permissions": {"allow": [f"Bash({name} *)" for name in SHELL_ALLOWED]}}
    ),
}
RUNS: MadeUpRuns = {
    "LO-1": made_up_lo1.made_up_runs,
    "LO-2": made_up_lo2.made_up_runs,
    "LO-5": made_up_lo5.made_up_runs,
}
