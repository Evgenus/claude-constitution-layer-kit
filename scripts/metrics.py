#!/usr/bin/env python3
"""Kit report, never a gate: measure each module and the shared package, or with --loc the kit's own files.

Kit tooling, never shipped in a module.

Advisory in the sense of law 5 of CLAUDE.md: it judges nothing and blocks nothing. Its numbers are read
by a person, who decides what they mean; no number here is a threshold, and none is held anywhere. The
kit's CI runs it, the default mode and --complexity, in the job `gates`, after that job's verdict, on
every pull request and on main, where its failure never changes the verdict (decision
dec-0087-module-metrics-report). Test coverage is no metric of this report: each module's fixtures
entry measures it in the module's own job, and scripts/module-coverage.py reports it (decision
dec-0089-module-coverage-report). Nor is mutation score: a whole measure takes from minutes to hours
per module, so a job of its own per module measures a sample of the module's mutants, and
scripts/module-mutation.py reports it (decision dec-0122-module-mutation-report).

Per module folder (the kit's one listing, `module_folders` of scripts/kit_module_doc.py), one row of
these keys, the JSON keys as written:
  rows              the data rows of the first table of the section of anchor t3 of MODULE.md;
  gate_entries,     the rows of the first table of the section of anchor t9 whose `kind` cell opens
  advisory_entries  with `gate`, or with `advisory`, its code spans read as text;
  limits            the numbered items, unindented, after the line that opens `**Honest limits**` in t9;
  dials             the data rows of the first table of t7, 0 when it holds none;
  decisions_cited   the distinct `dec-<4 digits>` ids in t4;
  deferred          the items, numbered or bulleted and unindented, of t12, plus the acceptance items
                    whose kind holds the word `deferred`;
  proof_kinds       the acceptance items of the first table of t10, per kind: fixture, kit check, live,
                    review, eval, deferred (a kind that holds the word), other; a cell of handles counts each
                    handle, and a range `T1–T5` counts five;
  skills,           the files plugin/skills/*/SKILL.md, and their characters;
  skill_chars
  always_on_chars   the characters every SessionStart command of plugin/hooks/hooks.json writes to stdout,
                    run from the kit root with CLAUDE_PLUGIN_ROOT set to the module's plugin/ folder, the
                    kit's shared/ first on PYTHONPATH (a plugin holds no shared code: its hook imports the
                    package that python3 finds, and the report measures what the working tree prints) and,
                    on stdin, the least event a session's start sends (`EVENT`; an empty stdin makes a
                    hook print its BROKEN line for input that is no JSON, not what a session sees), plus
                    the `description` of each skill's front matter, save one with
                    `disable-model-invocation: true`, which only a person starts and no session
                    loads: what reaches the model at every session start before anything is asked;
  hook_events       the event keys of plugin/hooks/hooks.json, 0 when it is absent;
  code_lines,       the non-blank lines that are no comment and, in Python, no docstring, of the `.py` and
  test_lines        `.sh` files git tracks under plugin/scripts/ and plugin/hooks/ (code) and tests/
                    (tests), a symbolic link never read;
  functions,        the functions of the module's own Python under plugin/scripts/ (a link is never
  cc_max,           read, and a plugin holds no shared code) and their cyclomatic complexity, counted
  cc_over_10        by this script from the syntax tree, not by ruff's C901: 1, plus 1 per if, for, while,
                    except, conditional expression, comprehension, assert and match case, plus n-1 per
                    boolean operation of n operands; a nested function is its own function and adds
                    nothing to the one around it;
  shared_imports,   the import statements of that same Python that import constitution_layer_kit, against
  own_imports       those that import the module's own packages (`own_packages` of kit_module_doc), a
                    relative import counted as the module's own;
  churn_90d         the commits, merges left out, of the last 90 days that touch modules/<module>.
A totals row sums every key, save cc_max, which is the largest.

One more row, `shared`, stands in the code table alone, after the modules, its name in the column
`module`: the kit's shared package. It has no module document and no plugin, so no skill and no hook of
its own, and no key of the other two tables (decision
dec-0169-metrics-report-measures-the-shared-package). The JSON holds it under the key `shared`, with the
keys of the code table alone. Its keys, as they differ from a module's:
  hook_events       0: the package has no hooks file;
  code_lines,       the same lines, of the `.py` and `.sh` files git tracks under
  test_lines        shared/constitution_layer_kit/ save its subpackage testing (code), and under that
                    subpackage and shared/tests/ (tests): the subpackage holds what only tests use, the
                    fixtures that the modules' tests share and the helpers of the diagnosis's tests and
                    play, so it is counted as tests and never as code;
  functions,        the functions of that code's Python, none of the subpackage testing, and their
  cc_max,           complexity, counted as above;
  cc_over_10
  shared_imports    0: the package's imports of itself are its own, and count under own_imports;
  own_imports       the import statements of that same Python that import constitution_layer_kit, a
                    relative import counted too;
  churn_90d         the commits, merges left out, of the last 90 days that touch shared/, its pages and
                    its tests among them.
The totals row takes in the row `shared` too, in each of the three tables and in the JSON key `totals`:
it sums every key, save cc_max, which stays the largest of all rows. To the keys of the other two tables
that row adds 0. No other code has a row: the kit's own scripts, under scripts/, stand in none of the
three tables and not in the complexity list, and of this script's modes only --loc counts them.

Modes:  no arguments    the three tables on stdout: the documents, the proof kinds, the code;
        --json <path>   the tables on stdout and the same numbers as one JSON object in <path>;
        --json -        the JSON object on stdout, and no tables;
        --complexity [<n>]
                        the <n> most complex functions of the modules' own Python under plugin/scripts/
                        and of the shared package's code, one list of both (the functions counted
                        above, the row `shared` among them), 20 when <n> is not given, most complex first,
                        ties by length, as one table on stdout; with --json <path> the table too and the
                        same list as JSON in <path>; with --json -, the JSON on stdout and no table.
                        The table gives each function's cc, lines, depth, params and churn_90d, its
                        name and its path with its line, and names no module: there a function of the
                        shared package is told by its path, under shared/. No mode lists the modules'
                        functions alone; the JSON key `module` tells them apart within the <n> listed.
                        Per function, the JSON keys as written:
                          module, path, line  where it stands; a function of the shared package has
                                              `shared` for its module;
                          function            its name, under its class or enclosing function;
                          cc                  its cyclomatic complexity, counted as above;
                          lines               the lines from its `def` to its last, docstring included;
                          depth               the deepest nesting of if, for, while, with, try and
                                              match blocks in its own body, an elif at its if's level;
                          params              its parameters, a `self` or `cls` in the first place
                                              left out, *args and **kwargs counted;
                          churn_90d           the commits, merges left out, of the last 90 days that
                                              touch its file.
                        This mode reads no module document and runs no hook. It names functions; it
                        gives no advice, and no number in it is a threshold.
        --loc           the lines of the files the kit maintains, counted by cloc, as one tree on
                        stdout: a group of `GROUPS`, then its part, then the language, each line with
                        its files, blank, comment and code lines; a totals line ends the tree, and the
                        groups' titles follow it. After them comes the features' table: each feature of
                        `FEATURES` with the same four counts, and under it the same per group. A
                        feature is the content of one purpose that stands in more than one part of the
                        tree. `FEATURES` names every feature and its patterns: today the feedback tools
                        and the diagnosis, and no other. A file is in the first feature that one of its
                        patterns matches, and a file that none matches is in no feature, as most are. A
                        feature's files are found by their paths alone, so a file of that purpose under
                        a name no pattern has is in no feature, and nothing says so. So a change that
                        gives a feature such a file adds the pattern to `FEATURES`; review holds that,
                        and no check does. No decision record is in a feature. The table is a second cut
                        of the files the tree counts, and adds nothing to its totals. A feature with no
                        counted file is left out, and so is a group of a feature with none; the whole
                        table is left out when no feature holds a file, and the JSON key `features` is
                        then an empty object (decision dec-0166-feature-table-in-the-line-counts). With
                        --json <path> the tree and the table too, and the same numbers as JSON in
                        <path>; with --json -, the JSON alone on stdout, no tree and no table (decision
                        dec-0134-line-counts-in-the-metrics-report). The files are those git tracks; a
                        symbolic link is left out, since each is a test folder's link to code counted
                        where it stands, and so are the files of `GENERATED`. Each file falls in the
                        first part of `PARTS` that one of its patterns matches; in the groups `plugins`
                        and `module-dev` a part is a module folder. A file no pattern matches falls in
                        the group `other`, part `unsorted`. Groups follow `GROUPS`, `other` last; a
                        group's parts follow `PARTS`, its module folders after them, sorted; languages
                        go most code first. A group or part with no file is left out. cloc runs once
                        over the files, as `cloc --list-file=- --by-file --json --quiet
                        --skip-uniqueness`, and once more with --force-lang per language of
                        `NAMED_LANGUAGE` that names a tracked file, which cloc cannot tell by name. A
                        file cloc knows no language of is in no count; the JSON key `uncounted` lists
                        it, and a note on stderr names it. cloc counts a file even when another holds
                        the same text (--skip-uniqueness), and a Python docstring as comment. This mode
                        reads no module document, runs no hook, and is not run by CI. It needs cloc on
                        PATH, beside git and PyYAML, which every mode needs. The JSON keys as written:
                          advisory, commit  as in the default mode;
                          cloc              cloc's version;
                          groups            per group: files, blank, comment and code, `languages`
                                            (the same four per language), and `parts` (the same
                                            keys per part, `parts` aside);
                          totals            the same keys over every file, `parts` aside;
                          features          per feature: files, blank, comment and code, `languages`,
                                            and `groups` (the same keys per group, `groups` aside);
                          uncounted         the paths cloc counted no line of.
Notes on stderr: a SessionStart command that exits other than 0 or times out (its stdout still counted,
none when it timed out), and a shallow clone, whose churn is short.
Exit:   0 whenever the inputs could be read, whatever they measure; 1, with a BROKEN line that says what
        failed, why and the fix, when they cannot: the module folders, a module document whose section
        is missing or out of order, a module document, a skill, plugin/hooks/hooks.json or a tracked file
        that cannot be read, PyYAML not installed, plugin/hooks/hooks.json or a skill's front matter that
        does not parse, a tracked Python file that does not parse, git that does not answer, the
        arguments misused, or the JSON file that cannot be written. With --loc, also cloc that is not
        installed, that exits other than 0 or gives no JSON object, or whose row for a file is no mapping or
        lacks a language or a whole number of lines.
No --self-test: no list runs it, so a self-test would be a test that nothing runs. The CI step runs the
default mode and --complexity on every change, where only their output shows; --loc is run by hand,
where its output shows. The kit's `lint` and `types` entries of scripts/gate-list.sh hold its code, as
they hold every script at the top of scripts/.
Its name is metrics, never check-: the kit's check-gate-lists holds every scripts/check-*.py to the gate
group, and this script is no check.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from kit_module_doc import DocumentError, cells, module_folders, own_packages, section

try:
    import yaml
except ImportError:
    print("BROKEN: PyYAML is not installed\n  why: the report reads each skill's front matter as YAML")
    print("  fix: python3 -m pip install pyyaml")
    sys.exit(1)

KIT = Path(__file__).resolve().parent.parent
OK, BROKEN = 0, 1
CHURN_DAYS = 90
CC_LIMIT = 10  # cc_over_10 counts the functions above it
HOOK_TIMEOUT = 60  # seconds, for a SessionStart handler that names no timeout
EVENT = {"hook_event_name": "SessionStart", "source": "startup", "session_id": "metrics", "cwd": str(KIT)}
KINDS = ("fixture", "kit check", "live", "review", "eval", "deferred", "other")
SEPARATOR = re.compile(r"\|(?:\s*:?-+:?\s*\|)+")
ENTRY = re.compile(r"\**E\d+\**")  # an enforcement row's first cell, `E<n>` or `**E<n>**`
NUMBERED = re.compile(r"\d+\. ")
BULLETED = re.compile(r"[-*] ")
DECISION = re.compile(r"\bdec-\d{4}\b")
HANDLE = re.compile(r"([A-Z]?)(\d+)[a-z]?(?:[–-]([A-Z]?)(\d+)[a-z]?)?")
SPAN = re.compile(r"`([^`]*)`")
WHY_READ = "a number read from a document it cannot parse would be a guess, and the report states no guess"
LINK_MODE = "120000"  # git's mode of a symbolic link
PACKAGE = "constitution_layer_kit"  # the shared package, under shared/
# the shared package's folder, the name of its row of the code table, and its module in the complexity JSON
SHARED = "shared"
# --loc: the files no one maintains by hand — generated, pinned, legal text, or an empty marker — left out
# of every count
GENERATED = (
    "modules/*/plugin/ccusage/package-lock.json",
    "shared/constitution_layer_kit/py.typed",
    "scripts/eval-receipts.json",
    "scripts/reader-receipts.json",
    "scripts/play-receipts.json",
    "scripts/claude-code.version",
    "scripts/eval-model",
    "LICENSE",
    "NOTICE",
    ".gitignore",
)
# --loc: the files cloc knows no language of by their name, each with the language to count it as
NAMED_LANGUAGE = {"justfile": "make"}
# --loc: each group, in the order the tree shows them, and its title
GROUPS = (
    ("plugins", "Plugins: what a consumer installs"),
    ("module-dev", "Module dev content: tests, eval cases, MODULE.md and README.md, and the module template"),
    (
        "shared",
        "Shared package: what the gates import, the feedback tools, the diagnosis runner, its test helpers,"
        " its own tests, its pages and build file",
    ),
    (
        "tooling",
        "Kit tooling: tests, checks and CI, setup, runners and reports, and the kit's own agents, skills,"
        " settings and marketplace",
    ),
    ("docs", "Documents: the decision records, the research comparisons, the governing documents"),
)
# --loc: each part, its group, and its fnmatch patterns over the path from the kit root (`*` crosses a
# slash). A file falls in the first part, in this order, that one of its patterns matches, so a narrow
# part stands before a broad one of its group. The tree shows a group's named parts in this order, and then
# its module folders, sorted: the part MODULE stands for the module folder the path names, modules/<module>/.
MODULE = "<module>"
PARTS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("plugins", MODULE, ("modules/*/plugin/*",)),
    ("module-dev", MODULE, ("modules/*",)),
    ("module-dev", "module-template", ("module-template/*",)),
    ("shared", "testing", ("shared/constitution_layer_kit/testing/*",)),
    ("shared", "feedback", ("shared/constitution_layer_kit/feedback/*",)),
    ("shared", "diagnose", ("shared/constitution_layer_kit/diagnose/*",)),
    ("shared", "gates", ("shared/constitution_layer_kit/*",)),
    ("shared", "tests", ("shared/tests/*",)),
    ("shared", "docs", ("shared/*",)),
    ("tooling", "tests", ("scripts/layered-fixture/*", "scripts/tests/*", "scripts/git-hooks/tests/*")),
    (
        "tooling",
        "checks",
        ("scripts/check-*.py", "scripts/list-message-literals.py", "scripts/gate-list.sh", ".github/*"),
    ),
    ("tooling", "setup", ("scripts/setup-*.sh", "scripts/git-hooks/*", "justfile", "pyproject.toml")),
    ("tooling", "runners", ("scripts/*",)),
    ("tooling", "agents", (".claude/*", ".claude-plugin/*")),
    ("docs", "decisions", ("docs/decisions/*",)),
    ("docs", "research", ("docs/research/*",)),
    (
        "docs",
        "governance",
        (
            "docs/*",
            "templates/*",
            "profiles/*",
            "constitution.yaml",
            "README.md",
            "INTENT.md",
            "INSTALL.md",
            "CLAUDE.md",
        ),
    ),
)
OTHER = (
    "other",
    "Matched by no part: add a pattern to PARTS in a group that GROUPS names, or, if no one maintains"
    " the file by hand, add it to GENERATED",
)
# --loc: each feature the table after the tree sums, in the order it shows them, and its fnmatch patterns
# over the path from the kit root (`*` crosses a slash). A feature is the content of one purpose that stands
# in more than one part of the tree. A file is in the first feature, in this order, that one of its patterns
# matches, and a file that none matches is in no feature, as most are. The patterns name the folders and the
# file names that purpose uses today: a file of it under another name is in no feature, and nothing says so.
# So a change that gives a feature a file under a name no pattern has adds the pattern here; review holds
# that, and no check does. No decision record is in a feature: a record rules on a feature and is no part of
# it.
FEATURES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "feedback",
        ("shared/constitution_layer_kit/feedback/*", "shared/tests/test_feedback_*", "shared/FEEDBACK.md"),
    ),
    (
        "diagnosis",
        (
            "shared/constitution_layer_kit/diagnose/*",
            "shared/constitution_layer_kit/installed.py",
            "shared/constitution_layer_kit/testing/accepting.py",
            "shared/constitution_layer_kit/testing/own_check_runs.py",
            "shared/constitution_layer_kit/testing/player.py",
            "shared/constitution_layer_kit/testing/playing.py",
            "shared/constitution_layer_kit/testing/sample.py",
            "shared/constitution_layer_kit/testing/small_project.py",
            "shared/constitution_layer_kit/testing/stand_in.py",
            "shared/tests/probe.py",
            "shared/tests/reader_cases.yaml",
            "shared/tests/test_diagnose*",
            "shared/tests/test_installed.py",
            "shared/DIAGNOSE.md",
            "shared/INSTALLED.md",
            "modules/*/plugin/scripts/diagnose.*",
            "modules/*/plugin/scripts/*/diagnose_*",
            "modules/*/plugin/skills/diagnose/*",
            "modules/*/tests/test_diagnose*",
            "modules/*/tests/made_up_*",
            "modules/*/tests/ends_in_words.py",
            "modules/*/tests/reader_cases.yaml",
            "modules/*/evals/diagnose/*",
            "module-template/diagnosis.md",
            "scripts/check-play-receipts.py",
            "scripts/check-reader-receipts.py",
            "scripts/check-skill-copies.py",
            "scripts/kit_play_receipts.py",
            "scripts/kit_reader_cases.py",
            "scripts/play-diagnosis.py",
            "scripts/run-reader-cases.py",
            "scripts/skill-copies-allowed.toml",
        ),
    ),
)
FEATURES_TITLE = "Features: the files of one purpose, over the groups; each is also in the tree above"
COUNTS = ("files", "blank", "comment", "code")


class Broken(Exception):
    """An input the report needs cannot be read: the message is its BROKEN line, what failed and the fix."""


@dataclass
class Metrics:
    rows: int = 0
    gate_entries: int = 0
    advisory_entries: int = 0
    limits: int = 0
    dials: int = 0
    decisions_cited: int = 0
    deferred: int = 0
    proof_kinds: dict[str, int] = field(default_factory=lambda: dict.fromkeys(KINDS, 0))
    skills: int = 0
    skill_chars: int = 0
    always_on_chars: int = 0
    hook_events: int = 0
    code_lines: int = 0
    test_lines: int = 0
    functions: int = 0
    cc_max: int = 0
    cc_over_10: int = 0
    shared_imports: int = 0
    own_imports: int = 0
    churn_90d: int = 0


DOCUMENT_KEYS = (
    "rows",
    "gate_entries",
    "advisory_entries",
    "limits",
    "dials",
    "decisions_cited",
    "deferred",
    "skills",
    "skill_chars",
    "always_on_chars",
)
CODE_KEYS = (
    "hook_events",
    "code_lines",
    "test_lines",
    "functions",
    "cc_max",
    "cc_over_10",
    "shared_imports",
    "own_imports",
    "churn_90d",
)


# --- reading -------------------------------------------------------------------------------------


def first_table(lines: list[tuple[int, str]]) -> tuple[list[str], list[list[str]]]:
    """The header and the data rows of the first table among the lines: a line that opens with `|`
    followed by a separator line is its header, and its rows run to the first line that is no table
    line. No such table: no header and no rows."""
    for at, ((_, line), (_, below)) in enumerate(zip(lines, lines[1:], strict=False)):
        if line.strip().startswith("|") and SEPARATOR.fullmatch(below.strip()):
            rows: list[list[str]] = []
            for _, raw in lines[at + 2 :]:
                if not raw.strip().startswith("|"):
                    break
                rows.append(cells(raw))
            return cells(line), rows
    return [], []


def plain(cell: str) -> str:
    """A cell read as text: its code spans unwrapped, lowercased."""
    return SPAN.sub(r"\1", cell).strip().lower()


def items(cell: str) -> int:
    """The acceptance items a cell of handles names: each handle one, a range `T1–T5` its length; a
    token that is no handle counts as one item, since the row is one at least."""
    count = 0
    for token in cell.split(","):
        found = HANDLE.fullmatch(token.strip())
        if (
            found is not None
            and found[4] is not None
            and found[3] == found[1]
            and int(found[4]) > int(found[2])
        ):
            count += int(found[4]) - int(found[2]) + 1
        else:
            count += 1
    return count


def kind(cell: str) -> str:
    """The proof kind of an acceptance item's kind cell."""
    text = plain(cell)
    if re.search(r"\bdeferred\b", text):
        return "deferred"
    for name in KINDS[:5]:
        if re.match(rf"{re.escape(name)}\b", text):
            return name
    return "other"


def read_document(text: str, path: str, into: Metrics) -> None:
    """The document's numbers, from the sections of anchors t3, t4, t7, t9, t10 and t12."""
    try:
        rows, decisions, dials, enforcement, acceptance, deferred = (
            section(text, anchor, path) for anchor in ("t3", "t4", "t7", "t9", "t10", "t12")
        )
    except DocumentError as bad:
        raise Broken(f"{bad}\n  why: {WHY_READ}") from bad
    into.rows = len(first_table(rows)[1])
    into.decisions_cited = len({found for _, line in decisions for found in DECISION.findall(line)})
    into.dials = len(first_table(dials)[1])
    header, table = first_table(enforcement)
    at = header.index("kind") if "kind" in header else -1
    for row in table:
        if row and ENTRY.fullmatch(row[0]) and len(row) > at:
            written = plain(row[at])
            into.gate_entries += written.startswith("gate")
            into.advisory_entries += written.startswith("advisory")
    within = False
    for _, line in enforcement:
        if line.startswith("**Honest limits**"):
            within = True
        elif within and line.startswith("**"):
            break
        elif within and NUMBERED.match(line):
            into.limits += 1
    header, table = first_table(acceptance)
    if "item" in header and "kind" in header:
        first, at = header.index("item"), header.index("kind")
        for row in table:
            if len(row) > max(first, at):
                into.proof_kinds[kind(row[at])] += items(row[first])
    into.deferred = sum(1 for _, line in deferred if NUMBERED.match(line) or BULLETED.match(line))
    into.deferred += into.proof_kinds["deferred"]


def read_skills(module: Path, into: Metrics) -> int:
    """The skills' count and characters into `into`; returns the characters of the descriptions that
    every session loads, so not of a skill that only a person starts."""
    described = 0
    for skill in sorted(module.glob("plugin/skills/*/SKILL.md")):
        text = readable(skill)
        into.skills += 1
        into.skill_chars += len(text)
        where = skill.relative_to(KIT)
        head, _, rest = text.partition("\n")
        front, mark, _ = rest.partition("\n---")
        try:
            data = yaml.safe_load(front) if head.strip() == "---" and mark else None
        except yaml.YAMLError as bad:
            raise Broken(
                f"{where}: the front matter is no YAML ({bad})\n  why: {WHY_READ}\n"
                "  fix: write the front matter as YAML between two `---` lines"
            ) from bad
        if not isinstance(data, dict) or not isinstance(data.get("description"), str):
            raise Broken(
                f"{where}: no front matter with a `description` string\n  why: {WHY_READ}\n"
                "  fix: open the file with `---`, a `description:` key and its text, and `---`"
            )
        if data.get("disable-model-invocation") is not True:
            described += len(data["description"])
    return described


@dataclass(frozen=True)
class Handler:
    argv: list[str]
    timeout: float


def session_start(module: Path) -> tuple[int, list[Handler]]:
    """The number of event keys of plugin/hooks/hooks.json, and its SessionStart command handlers."""
    path = module / "plugin" / "hooks" / "hooks.json"
    if not path.is_file():
        return 0, []
    where = path.relative_to(KIT)
    fix = '  fix: restore it as a JSON object whose "hooks" maps each event to its handler groups'
    try:
        data = json.loads(readable(path))
    except ValueError as bad:
        raise Broken(f"{where} is no JSON ({bad})\n  why: {WHY_READ}\n{fix}") from bad
    events = data.get("hooks") if isinstance(data, dict) else None
    if not isinstance(events, dict):
        raise Broken(f'{where} has no "hooks" object\n  why: {WHY_READ}\n{fix}')
    root = str(module / "plugin")
    handlers: list[Handler] = []
    for group in events.get("SessionStart", []):
        for hook in group.get("hooks", []) if isinstance(group, dict) else []:
            if not isinstance(hook, dict) or hook.get("type") != "command":
                continue
            command, args = str(hook.get("command", "")), hook.get("args")
            if isinstance(args, list):
                argv = [command] + [str(a).replace("${CLAUDE_PLUGIN_ROOT}", root) for a in args]
            else:
                argv = ["sh", "-c", command]
            handlers.append(Handler(argv, float(hook.get("timeout", HOOK_TIMEOUT))))
    return len(events), handlers


def printed(module: Path, handler: Handler, notes: list[str]) -> int:
    """The characters a SessionStart handler writes to stdout, run from the kit root; a note when it
    exits other than 0 or times out."""
    path = os.pathsep.join(filter(None, [str(KIT / "shared"), os.environ.get("PYTHONPATH")]))
    env = os.environ | {
        "CLAUDE_PLUGIN_ROOT": str(module / "plugin"),
        "CLAUDE_PROJECT_DIR": str(KIT),
        "PYTHONPATH": path,
    }
    shown = " ".join(handler.argv).replace(str(KIT) + "/", "")
    try:
        done = subprocess.run(
            handler.argv,
            cwd=KIT,
            env=env,
            input=json.dumps(EVENT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=handler.timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        notes.append(f"{module.name}: `{shown}` timed out after {handler.timeout:g} s; counted as 0")
        return 0
    except OSError as bad:
        notes.append(f"{module.name}: `{shown}` did not start ({bad.strerror}); counted as 0")
        return 0
    if done.returncode != 0:
        notes.append(f"{module.name}: `{shown}` exited {done.returncode}; its stdout counted")
    return len(done.stdout)


def git(*args: str) -> str:
    """git's stdout, run from the kit root, or Broken."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=KIT, capture_output=True, text=True, encoding="utf-8", check=False
        )
    except OSError as bad:
        raise Broken(
            f"git did not start ({bad.strerror})\n  why: the files and the churn are git's\n"
            "  fix: install git and run the report from a clone of the kit"
        ) from bad
    if done.returncode != 0:
        raise Broken(
            f"`git {' '.join(args)}` exited {done.returncode} ({done.stderr.strip()})\n"
            "  why: the files and the churn are git's\n  fix: run the report from a clone of the kit"
        )
    return done.stdout


def tracked(root: Path, folders: Iterable[str]) -> list[Path]:
    """The `.py` and `.sh` files git tracks under the folders of `root`, a module folder, its plugin/
    folder or the kit's shared/ folder, symbolic links left out."""
    out: list[Path] = []
    for line in git("ls-files", "-s", "--", *(str(root.relative_to(KIT) / f) for f in folders)).splitlines():
        mode, _, rest = line.partition(" ")
        name = rest.partition("\t")[2]
        if mode != LINK_MODE and name.endswith((".py", ".sh")):
            out.append(KIT / name)
    return out


def parse(path: Path) -> ast.Module:
    try:
        return ast.parse(readable(path))
    except (SyntaxError, ValueError) as bad:
        raise Broken(
            f"{path.relative_to(KIT)} does not parse as Python ({bad})\n  why: {WHY_READ}\n"
            "  fix: make it valid Python, as the kit's lint entries ask"
        ) from bad


def docstring_lines(tree: ast.Module) -> set[int]:
    """The line numbers the docstrings of the module, its classes and its functions take."""
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                end = body[0].end_lineno or body[0].lineno
                lines.update(range(body[0].lineno, end + 1))
    return lines


def lines_of(path: Path) -> int:
    """The file's non-blank lines that are no comment and, in Python, no docstring."""
    text = readable(path)
    skipped = docstring_lines(parse(path)) if path.suffix == ".py" else set()
    return sum(
        1
        for number, line in enumerate(text.splitlines(), start=1)
        if line.strip() and not line.strip().startswith("#") and number not in skipped
    )


BRANCHES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.IfExp,
    ast.comprehension,
    ast.Assert,
    ast.match_case,
)
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
NESTS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.TryStar, ast.Match)
TOP = 20  # the functions --complexity lists when it is given no number


def complexity(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """1, plus 1 per branch, plus n-1 per boolean operation of n operands, over the function's own body:
    a nested function or class is not walked."""
    count, todo = 1, list(ast.iter_child_nodes(function))
    while todo:
        node = todo.pop()
        if isinstance(node, SCOPES):
            continue
        if isinstance(node, BRANCHES):
            count += 1
        elif isinstance(node, ast.BoolOp):
            count += len(node.values) - 1
        todo.extend(ast.iter_child_nodes(node))
    return count


def is_elif(parent: ast.AST, child: ast.AST) -> bool:
    """`elif`: an `if` that is its parent `if`'s whole else branch, in the parent's column."""
    return (
        isinstance(parent, ast.If)
        and isinstance(child, ast.If)
        and parent.orelse == [child]
        and child.col_offset == parent.col_offset
    )


def nesting(node: ast.AST, level: int = 0) -> int:
    """The deepest block nesting under `node`, a nested function or class not walked."""
    deepest = level
    for child in ast.iter_child_nodes(node):
        if isinstance(child, SCOPES):
            continue
        step = isinstance(child, NESTS) and not is_elif(node, child)
        deepest = max(deepest, nesting(child, level + step))
    return deepest


def parameters(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """The parameters, `self` or `cls` in the first place left out, *args and **kwargs counted."""
    given = function.args
    names = [a.arg for a in (*given.posonlyargs, *given.args, *given.kwonlyargs)]
    starred = (given.vararg is not None) + (given.kwarg is not None)
    return len(names) + starred - (bool(names) and names[0] in ("self", "cls"))


@dataclass(frozen=True)
class Function:
    module: str
    path: str
    line: int
    function: str
    cc: int
    lines: int
    depth: int
    params: int
    churn_90d: int


def defined(
    node: ast.AST, prefix: str, out: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]
) -> None:
    """Every function under `node`, named under its classes and enclosing functions."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
            out.append((prefix + child.name, child))
            defined(child, f"{prefix}{child.name}.", out)
        elif isinstance(child, ast.ClassDef):
            defined(child, f"{prefix}{child.name}.", out)
        else:
            defined(child, prefix, out)


def own_python(module: Path) -> list[Path]:
    """The module's own tracked Python under plugin/scripts/; a path through a constitution_layer_kit
    folder is left out, though no plugin holds one now."""
    return [
        path
        for path in tracked(module / "plugin", ("scripts",))
        if path.suffix == ".py" and "constitution_layer_kit" not in path.relative_to(module).parts
    ]


def churn(path: Path) -> int:
    """The commits, merges left out, of the last 90 days that touch the file."""
    since = f"--since={CHURN_DAYS} days ago"
    return len(git("log", "--no-merges", since, "--format=%H", "--", str(path.relative_to(KIT))).split())


def shared_files() -> tuple[list[Path], list[Path]]:
    """The shared package's tracked `.py` and `.sh` files, symbolic links left out, as its code and its
    tests. The code is what stands under shared/constitution_layer_kit/, save the subpackage testing. The
    tests are that subpackage, which holds what only tests use, and shared/tests/."""
    root = KIT / "shared"
    helpers = root / PACKAGE / "testing"
    package = tracked(root, (PACKAGE,))
    code = [path for path in package if helpers not in path.parents]
    return code, [path for path in package if helpers in path.parents] + tracked(root, ("tests",))


def complex_functions(folders: list[Path], top: int) -> list[Function]:
    """The `top` most complex functions of the modules' own Python and of the shared package's code, most
    complex first, ties by length. A function of the shared package has `shared` for its module."""
    sources = [(module.name, own_python(module)) for module in folders]
    sources.append((SHARED, [path for path in shared_files()[0] if path.suffix == ".py"]))
    found: list[Function] = []
    for owner, paths in sources:
        for path in paths:
            named: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = []
            defined(parse(path), "", named)
            for name, node in named:
                end = node.end_lineno or node.lineno
                where = str(path.relative_to(KIT))
                found.append(
                    Function(
                        owner,
                        where,
                        node.lineno,
                        name,
                        complexity(node),
                        end - node.lineno + 1,
                        nesting(node),
                        parameters(node),
                        0,
                    )
                )
    found.sort(key=lambda f: (-f.cc, -f.lines, f.path, f.line))
    chosen = found[:top]
    churned = {f.path: churn(KIT / f.path) for f in chosen}
    return [replace(f, churn_90d=churned[f.path]) for f in chosen]


def read_functions(paths: list[Path], packages: set[str], into: Metrics) -> None:
    """Functions, complexity and imports of the Python files `paths`, whose own packages are `packages`.
    An import of constitution_layer_kit counts as shared, save where that package is itself one of
    `packages`, as in the row `shared`: there it is the package's own."""
    for path in paths:
        for node in ast.walk(parse(path)):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                score = complexity(node)
                into.functions += 1
                into.cc_max = max(into.cc_max, score)
                into.cc_over_10 += score > CC_LIMIT
            elif isinstance(node, ast.Import | ast.ImportFrom):
                if isinstance(node, ast.ImportFrom) and node.level > 0:
                    into.own_imports += 1
                    continue
                names = (
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                )
                tops = {name.partition(".")[0] for name in names}
                into.shared_imports += PACKAGE in tops and PACKAGE not in packages
                into.own_imports += bool(tops & packages)


def read_code(module: Path, into: Metrics) -> None:
    """Lines, functions, complexity and imports of the module's tracked code."""
    plugin = module / "plugin"
    into.code_lines = sum(lines_of(p) for p in tracked(plugin, ("scripts", "hooks")))
    into.test_lines = sum(lines_of(p) for p in tracked(module, ("tests",)))
    read_functions(own_python(module), {p.name for p in own_packages(plugin)}, into)


def measure_shared() -> Metrics:
    """The row `shared`: the code keys of the shared package, and every other key 0. It has no hooks file,
    so hook_events is 0, and no import of it counts as shared, so shared_imports is 0."""
    into = Metrics()
    code, tests = shared_files()
    into.code_lines = sum(lines_of(p) for p in code)
    into.test_lines = sum(lines_of(p) for p in tests)
    read_functions([path for path in code if path.suffix == ".py"], {PACKAGE}, into)
    since = f"--since={CHURN_DAYS} days ago"
    into.churn_90d = len(git("log", "--no-merges", since, "--format=%H", "--", SHARED).split())
    return into


def readable(path: Path) -> str:
    """The file's text, or Broken naming it."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as bad:
        raise Broken(
            f"{path.relative_to(KIT)} cannot be read ({bad})\n  why: {WHY_READ}\n"
            "  fix: restore it as a UTF-8 text file the user running the report can read"
        ) from bad


def measure(module: Path, notes: list[str]) -> Metrics:
    into = Metrics()
    path = module / "MODULE.md"
    read_document(readable(path), str(path.relative_to(KIT)), into)
    described = read_skills(module, into)
    into.hook_events, handlers = session_start(module)
    into.always_on_chars = described + sum(printed(module, h, notes) for h in handlers)
    read_code(module, into)
    since = f"--since={CHURN_DAYS} days ago"
    into.churn_90d = len(
        git("log", "--no-merges", since, "--format=%H", "--", str(module.relative_to(KIT))).split()
    )
    return into


def totals(measured: dict[str, Metrics]) -> Metrics:
    total = Metrics()
    for one in measured.values():
        for key, value in asdict(one).items():
            if key == "proof_kinds":
                for name, count in value.items():
                    total.proof_kinds[name] += count
            elif key == "cc_max":
                total.cc_max = max(total.cc_max, value)
            else:
                setattr(total, key, getattr(total, key) + value)
    return total


# --- line counts (--loc) -------------------------------------------------------------------------


@dataclass
class Lines:
    files: int = 0
    blank: int = 0
    comment: int = 0
    code: int = 0

    def add(self, row: dict[str, int]) -> None:
        """One file of cloc's report, its `blank`, `comment` and `code` keys."""
        self.files += 1
        self.blank += row["blank"]
        self.comment += row["comment"]
        self.code += row["code"]


@dataclass
class Branch:
    """A group, a part, a feature or the totals: its lines, per language, and, for a group, per part; for
    a feature, per group, held in `parts` too."""

    lines: Lines = field(default_factory=Lines)
    languages: dict[str, Lines] = field(default_factory=dict)
    parts: dict[str, Branch] = field(default_factory=dict)

    def add(self, language: str, row: dict[str, int]) -> None:
        self.lines.add(row)
        self.languages.setdefault(language, Lines()).add(row)

    def as_json(self, within: str = "parts") -> dict[str, object]:
        """The JSON of the branch, its `parts` under the key `within`: `parts` for a group, `groups` for a
        feature."""
        out: dict[str, object] = {
            **asdict(self.lines),
            "languages": {name: asdict(lines) for name, lines in by_code(self.languages)},
        }
        if self.parts:
            out[within] = {name: part.as_json() for name, part in self.parts.items()}
        return out


def place_of(path: str) -> tuple[str, str] | None:
    """The group and part of a path from the kit root: None for a file of GENERATED, the group `other`
    for one that no part's pattern matches."""
    if any(fnmatch.fnmatchcase(path, pattern) for pattern in GENERATED):
        return None
    for group, part, patterns in PARTS:
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns):
            return group, path.split("/")[1] if part == MODULE else part
    return OTHER[0], "unsorted"


def feature_of(path: str) -> str | None:
    """The feature of a path from the kit root, the first of FEATURES that one of its patterns matches:
    None for a file of no feature."""
    for name, patterns in FEATURES:
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns):
            return name
    return None


def maintained() -> list[str]:
    """The paths of the files git tracks, symbolic links and the files of GENERATED left out."""
    out: list[str] = []
    for entry in git("ls-files", "-s", "-z").split("\0"):
        mode, _, rest = entry.partition(" ")
        name = rest.partition("\t")[2]
        if name and mode != LINK_MODE and place_of(name) is not None:
            out.append(name)
    return out


def cloc(paths: list[str], *options: str) -> tuple[str, dict[str, dict[str, object]]]:
    """cloc's version and its row per counted file, from one run over the paths, or Broken."""
    why = "  why: --loc counts lines with cloc and counts none itself\n"
    command = ["cloc", "--list-file=-", "--by-file", "--json", "--quiet", "--skip-uniqueness", *options]
    try:
        done = subprocess.run(
            command,
            cwd=KIT,
            input="\n".join(paths),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError as bad:
        raise Broken(
            f"cloc did not start ({bad.strerror})\n{why}"
            "  fix: install cloc (`brew install cloc`, or your system's package of it) and run again"
        ) from bad
    try:
        counted = json.loads(done.stdout) if done.returncode == 0 else None
    except json.JSONDecodeError:
        counted = None
    if not isinstance(counted, dict) or done.returncode != 0:
        raise Broken(
            f"`{' '.join(command)}` exited {done.returncode} with no JSON object ({done.stderr.strip()})\n"
            f"{why}  fix: install a cloc release that knows --list-file, --by-file, --json, --quiet,"
            " --skip-uniqueness and --force-lang (cloc 2.06 does), then run again"
        )
    header = counted.pop("header", {})
    counted.pop("SUM", None)
    return str(header.get("cloc_version", "unknown")), counted


def counted_files(paths: list[str]) -> tuple[str, dict[str, dict[str, object]]]:
    """cloc's version and its row per counted file: one run over every path, by cloc's own languages,
    and one more per language of NAMED_LANGUAGE over the files it names, which cloc cannot tell by name."""
    named = {path for path in paths if path.rsplit("/", 1)[-1] in NAMED_LANGUAGE}
    version, counted = cloc([path for path in paths if path not in named])
    for language in sorted(set(NAMED_LANGUAGE.values())):
        these = [path for path in sorted(named) if NAMED_LANGUAGE[path.rsplit("/", 1)[-1]] == language]
        if these:
            counted |= cloc(these, f"--force-lang={language}")[1]
    return version, counted


def numbers_of(path: str, row: dict[str, object]) -> tuple[str, dict[str, int]]:
    """The language and the blank, comment and code lines of cloc's row for a file, or Broken."""
    try:
        language = row["language"]
        if not isinstance(language, str) or not language:
            raise TypeError(f"language {language!r}")
        return language, {key: int(str(row[key])) for key in ("blank", "comment", "code")}
    except (KeyError, TypeError, ValueError) as bad:
        raise Broken(
            f"cloc's row for {path} is no mapping, or lacks a language or a whole number of lines ({bad!r})\n"
            "  why: --loc counts lines with cloc and counts none itself\n"
            "  fix: install a cloc release whose --by-file --json row for each file maps `language` to a"
            " name and `blank`, `comment` and `code` to whole numbers (cloc 2.06 does), then run again"
        ) from bad


def count_lines(
    paths: list[str], counted: dict[str, dict[str, object]]
) -> tuple[dict[str, Branch], Branch, list[str]]:
    """The groups in the order of GROUPS, `other` last, each with its parts in the order of PARTS, a
    module part sorted by name, a group or part with no file left out; the totals; and the paths cloc
    counted no line of."""
    found: dict[str, Branch] = {}
    total = Branch()
    uncounted: list[str] = []
    for path in paths:
        row, place = counted.get(path), place_of(path)
        if row is None or place is None:
            uncounted.append(path)
            continue
        language, numbers = numbers_of(path, row)
        group = found.setdefault(place[0], Branch())
        group.add(language, numbers)
        group.parts.setdefault(place[1], Branch()).add(language, numbers)
        total.add(language, numbers)
    for group in found.values():
        group.parts = {name: group.parts[name] for name in part_order(group.parts)}
    order = [name for name, _ in GROUPS] + [OTHER[0]]
    return {name: found[name] for name in order if name in found}, total, uncounted


def count_features(paths: list[str], counted: dict[str, dict[str, object]]) -> dict[str, Branch]:
    """The features in the order of FEATURES, each with its groups in the order of GROUPS, `other` last; a
    feature or a group with no counted file left out. A second cut of the files count_lines counts: a file
    cloc counted no line of is in no feature either."""
    found: dict[str, Branch] = {}
    for path in paths:
        row, place, name = counted.get(path), place_of(path), feature_of(path)
        if row is None or place is None or name is None:
            continue
        language, numbers = numbers_of(path, row)
        feature = found.setdefault(name, Branch())
        feature.add(language, numbers)
        feature.parts.setdefault(place[0], Branch()).add(language, numbers)
    order = [name for name, _ in GROUPS] + [OTHER[0]]
    for feature in found.values():
        feature.parts = {name: feature.parts[name] for name in order if name in feature.parts}
    return {name: found[name] for name, _ in FEATURES if name in found}


def part_order(parts: dict[str, Branch]) -> list[str]:
    """The names of a group's parts: those PARTS names in its order, then the module folders, sorted."""
    named = list(dict.fromkeys(part for _, part, _ in PARTS if part in parts))
    return named + sorted(name for name in parts if name not in named)


def by_code(languages: dict[str, Lines]) -> list[tuple[str, Lines]]:
    """The languages, most code first, ties by name."""
    return sorted(languages.items(), key=lambda item: (-item[1].code, item[0]))


def line_tree(found: dict[str, Branch], total: Branch, features: dict[str, Branch], version: str) -> str:
    """The line counts as plain text: one tree of group, part and language, its totals line, the groups'
    titles, and then the features' table, feature and group, left out when no feature holds a file."""
    blocks: list[list[tuple[str, Lines]]] = []
    for name, group in found.items():
        rows = [(name, group.lines)]
        for part_name, part in group.parts.items():
            rows.append((f"  {part_name}", part.lines))
            rows.extend((f"    {language}", lines) for language, lines in by_code(part.languages))
        blocks.append(rows)
    cut = [
        [(name, feature.lines), *((f"  {group}", within.lines) for group, within in feature.parts.items())]
        for name, feature in features.items()
    ]
    label, cut_label = "group / part / language", "feature / group"
    width = max(len(label), *(len(text) for rows in blocks + cut for text, _ in rows))

    def line(text: str, lines: Lines) -> str:
        return text.ljust(width) + "".join(f"  {getattr(lines, key):>8}" for key in COUNTS)

    def block(rows: list[list[tuple[str, Lines]]]) -> str:
        return "\n\n".join("\n".join(line(text, lines) for text, lines in one) for one in rows)

    columns = "".join(f"  {key:>8}" for key in COUNTS)
    head = label.ljust(width) + columns
    rule = "-" * len(head)
    titles = dict(GROUPS) | {OTHER[0]: OTHER[1]}
    legend = "\n".join(f"  {name.ljust(width)}{titles[name]}" for name in found)
    title = f"Lines of the files the kit maintains, counted by cloc {version}, advisory: a report, no verdict"
    out = [title, head, rule, block(blocks), rule, line("totals", total.lines), "", "Groups:", legend]
    if cut:
        out += ["", FEATURES_TITLE, cut_label.ljust(width) + columns, rule, block(cut)]
    return "\n".join(out)


def line_report(
    found: dict[str, Branch], total: Branch, features: dict[str, Branch], version: str, uncounted: list[str]
) -> str:
    return json.dumps(
        {
            "advisory": "a report of law 5 of CLAUDE.md: it judges nothing",
            "commit": git("rev-parse", "HEAD").strip(),
            "cloc": version,
            "groups": {name: group.as_json() for name, group in found.items()},
            "totals": total.as_json(),
            "features": {name: feature.as_json("groups") for name, feature in features.items()},
            "uncounted": uncounted,
        },
        indent=2,
        ensure_ascii=False,
    )


def lines_mode(json_path: str | None) -> None:
    """The --loc mode: the cloc runs, the tree and the features' table on stdout or the JSON, a note for
    the uncounted files."""
    paths = maintained()
    version, counted = counted_files(paths)
    found, total, uncounted = count_lines(paths, counted)
    features = count_features(paths, counted)
    written = line_report(found, total, features, version, uncounted)
    if json_path == "-":
        print(written)
    else:
        write(json_path, written)
        print(line_tree(found, total, features, version), flush=True)
    if uncounted:
        print(
            f"note: {len(uncounted)} maintained files of no language cloc knows, in no count:"
            f" {', '.join(uncounted)}",
            file=sys.stderr,
        )


# --- reporting -----------------------------------------------------------------------------------


def table(title: str, keys: tuple[str, ...], rows: list[tuple[str, dict[str, int]]]) -> str:
    """One plain-text table: a module column, then one column per key, right-aligned."""
    width = max(len("module"), *(len(name) for name, _ in rows))
    head = [title, "module".ljust(width) + "".join(f"  {key:>{len(key)}}" for key in keys)]
    body = [
        name.ljust(width) + "".join(f"  {values[key]:>{len(key)}}" for key in keys) for name, values in rows
    ]
    rule = "-" * len(head[1])
    return "\n".join([*head, rule, *body[:-1], rule, body[-1]])


def tables(measured: dict[str, Metrics], shared: Metrics, total: Metrics) -> str:
    """The three tables. The row `shared` stands in the code table alone, after the modules: the shared
    package has no module document. The totals row of each table sums that row too, which holds 0 for
    every key of the other two tables."""

    def flat(named: list[tuple[str, Metrics]]) -> list[tuple[str, dict[str, int]]]:
        return [(name, {k: v for k, v in asdict(m).items() if k != "proof_kinds"}) for name, m in named]

    modules = [*measured.items(), ("totals", total)]
    with_shared = [*measured.items(), (SHARED, shared), ("totals", total)]
    return "\n\n".join(
        [
            table(
                "Documents (MODULE.md, skills, session start), advisory: a report, never a verdict",
                DOCUMENT_KEYS,
                flat(modules),
            ),
            table(
                "Acceptance items per proof kind (MODULE.md section 10)",
                KINDS,
                [(name, m.proof_kinds) for name, m in modules],
            ),
            table(
                "Code (git-tracked .py and .sh, links left out; the row shared is the shared package)",
                CODE_KEYS,
                flat(with_shared),
            ),
        ]
    )


def report(
    measured: dict[str, Metrics], shared: Metrics, total: Metrics, commit: str, notes: list[str]
) -> str:
    return json.dumps(
        {
            "advisory": "a report of law 5 of CLAUDE.md: it judges nothing",
            "commit": commit,
            "modules": {name: asdict(m) for name, m in measured.items()},
            "shared": {key: getattr(shared, key) for key in CODE_KEYS},
            "totals": asdict(total),
            "notes": notes,
        },
        indent=2,
        ensure_ascii=False,
    )


def ranking(functions: list[Function]) -> str:
    """The complexity list as one plain-text table, most complex first."""
    keys = ("cc", "lines", "depth", "params", "churn_90d")
    head = "  ".join(keys) + "  function"
    rows = [
        "  ".join(f"{getattr(f, key):>{len(key)}}" for key in keys) + f"  {f.function}  {f.path}:{f.line}"
        for f in functions
    ]
    title = (
        f"The {len(functions)} most complex functions of the modules' own code and of the shared package,"
        " advisory: a list, no verdict"
    )
    return "\n".join([title, head, "-" * len(head), *rows])


def write(path: str | None, text: str) -> None:
    """The JSON into the file `path` names, or Broken."""
    if path is None:
        return
    try:
        Path(path).write_text(text + "\n", encoding="utf-8")
    except OSError as bad:
        raise Broken(
            f"{path} cannot be written ({bad.strerror})\n  why: the JSON is the report's copy that was"
            " asked for\n  fix: name a path in a folder that exists and can be written to"
        ) from bad


def positive(text: str) -> int:
    """A count of at least 1, for --complexity."""
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="metrics", add_help=False, allow_abbrev=False)
    parser.add_argument("--json")
    parser.add_argument("--complexity", nargs="?", const=TOP, type=positive)
    parser.add_argument("--loc", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.loc and args.complexity is not None:
            raise SystemExit(2)
    except SystemExit:
        print(
            "BROKEN: misinvocation\n  why: an option or value the report does not know would measure"
            " something other than what was asked\n"
            "  fix: run with no arguments, with --json <path>, with --json -, with --complexity [<n>],"
            " <n> a whole number of at least 1, or with --loc; --complexity or --loc alone or with --json,"
            " never both"
        )
        return BROKEN
    notes: list[str] = []
    try:
        if args.loc:
            lines_mode(args.json)
            return OK
        try:
            folders = module_folders(KIT)
        except DocumentError as bad:
            raise Broken(f"{bad}\n  why: the report measures each module folder") from bad
        if git("rev-parse", "--is-shallow-repository").strip() == "true":
            notes.append(
                "a shallow clone: churn_90d counts only the commits fetched — fetch the whole history"
            )
        if args.complexity is not None:
            functions = complex_functions(folders, args.complexity)
            listed = json.dumps(
                {
                    "advisory": "a list of law 5 of CLAUDE.md: it judges nothing",
                    "commit": git("rev-parse", "HEAD").strip(),
                    "functions": [asdict(f) for f in functions],
                },
                indent=2,
                ensure_ascii=False,
            )
            if args.json == "-":
                print(listed)
            else:
                write(args.json, listed)
                print(ranking(functions))
            for note in notes:
                print(f"note: {note}", file=sys.stderr)
            return OK
        measured = {module.name: measure(module, notes) for module in folders}
        shared = measure_shared()
        commit = git("rev-parse", "HEAD").strip()
        total = totals({**measured, SHARED: shared})
        written = report(measured, shared, total, commit, notes)
        if args.json == "-":
            print(written)
        else:
            write(args.json, written)
            print(tables(measured, shared, total))
    except Broken as broken:
        print(f"BROKEN: {broken}")
        return BROKEN
    for note in notes:
        print(f"note: {note}", file=sys.stderr)
    return OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
