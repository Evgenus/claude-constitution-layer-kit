"""Fixtures of the checks of the module's setup, D1 to D11, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import project, report
from constitution_layer_kit.diagnose.model import Check, Kind, Looked, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Mode
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Harness, Result, fake_program
from meta_types_gate import diagnose_checks, diagnose_platform, start

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
ROOT, NOTES_POLICY, NOTE = "docs/policies/root.md", "docs/policies/notes.md", "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"
POINTER_LINE = (
    "const-meta-types (advisory): before creating a governed document or changing its type, and when a write"
    " is blocked for its envelope, load the skill const-meta-types:choose-meta-type."
)


def document(id: str, title: str, body: str = "", type: str = "current-state") -> str:  # noqa: A002
    head = yaml.safe_dump({"id": id, "type": type, "title": title, "status": "active"}, sort_keys=False)
    return f"---\n{head}---\n\n# {title}\n\n{body or 'A few lines of text.'}\n"


# ---------------------------------------------------------------- the small project, and how a case is played


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


class Small:
    """A small project in a folder of the case, with its own git configuration and Claude Code folder. Its
    first state: a root policy, one policy of notes and one note, all committed."""

    def __init__(self, home: Path, patch: pytest.MonkeyPatch) -> None:
        self.home, self.patch, self.root = home, patch, home / "project"
        self.scratch = home / "scratch"
        for name in [name for name in os.environ if name.startswith("GIT_")]:
            patch.delenv(name)
        for name in ("XDG_CONFIG_HOME", "PYTHONDONTWRITEBYTECODE", "CLAUDE_PLUGIN_DATA", "PYTHONPATH"):
            patch.delenv(name, raising=False)
        (home / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.invalid\n")
        patch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        patch.setenv("HOME", str(home))
        patch.setenv("LC_ALL", "C")  # git's own lines, in English
        patch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
        patch.setattr(diagnose_platform, "MANAGED", (home / "no-such-folder",))
        python_with(home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
        patch.setenv("PATH", os.pathsep.join([str(home / "bin"), os.environ["PATH"]]))
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write(ROOT, document("root", "The root policy"))
        self.write(NOTES_POLICY, document("notes", "Notes"))
        self.write(NOTE, document("note-a", "Note A"))
        self.dials()
        self.commit("the first commit")

    def git(self, *args: str, at: Path | None = None) -> str:
        done = subprocess.run(
            ["git", *args], cwd=at or self.root, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
        return done.stdout.strip()

    def write(self, path: str, text: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def dials(self, own: object = None, **top: object) -> None:
        """The dials file: the root policy, the module prefix, the two policies' territories and the module's
        own namespace, each of them overridden by `top`; a value None leaves its key out."""
        held: dict[str, object] = {
            "root_policy": ROOT,
            "module_prefix": "const-",
            "root": {"territory": ["docs/policies/**"]},
            "notes": {"territory": ["docs/notes/**"]},
        }
        if own is not None:
            held["const-meta-types"] = own
        held |= {
            key.replace("_", "-") if key not in ("root_policy", "module_prefix") else key: v
            for key, v in top.items()
        }
        held = {key: value for key, value in held.items() if value is not None}
        self.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))

    def commit(self, message: str = "a change") -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def copied_plugin(self, script: str | None = None, name: str = "check-governed-document.sh") -> Path:
        """The plugin's folder, to be changed by a case, with no compiled file in it; `script` in place of the
        script `name`."""
        there = self.home / "plugin"
        shutil.copytree(PLUGIN, there, ignore=shutil.ignore_patterns("__pycache__", ".mypy_cache"))
        if script is not None:
            (there / "scripts" / name).write_text(script)
        return there

    @contextmanager
    def opened(self, plugin: Path | None = None, at: Path | None = None) -> Iterator[Project]:
        gate = replace(start.DIAGNOSE, plugin_root=plugin) if plugin else start.DIAGNOSE
        with identity.declared(gate, Mode.REPORT), project.opened(at or self.root, self.scratch) as found:
            yield found

    def look(self, key: str, plugin: Path | None = None) -> Looked:
        with self.opened(plugin) as found:
            return report.look(found, CHECKS[key])

    def report(self, *checks: Check) -> list[str]:
        """The lines of a whole run of these checks."""
        said: list[str] = []
        with self.opened() as found:
            report.run(found, checks, said.append)
        return "\n".join(said).split("\n")

    def entry(self, *args: str, plugin: Path | None = None, cwd: Path | None = None) -> Result:
        """The real entry point, in a process of its own."""
        script = (plugin or PLUGIN) / "scripts" / "diagnose.sh"
        return H.run_gate("", args, command=[H.sh, str(script)], cwd=cwd or self.root)


Play = Callable[[Small], None]


def label(case: Play) -> str:
    if isinstance(case, partial):
        values = [*map(repr, case.args), *(f"{name}={value!r}" for name, value in case.keywords.items())]
        return f"{case.func.__name__}({', '.join(values)})"
    return getattr(case, "__name__", repr(case))


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    """Plays each case on a small project of its own, and reports every one that failed, by its name."""

    def each(*cases: Play) -> None:
        failed: list[str] = []
        for number, case in enumerate(cases, start=1):
            home = Path(os.path.realpath(tmp_path)) / str(number)
            home.mkdir()
            with pytest.MonkeyPatch.context() as patch:
                try:
                    case(Small(home, patch))
                except (Exception, pytest.fail.Exception) as error:
                    place = traceback.extract_tb(error.__traceback__)[-1]
                    failed.append(f"{label(case)} ({place.name}, line {place.lineno}): {error!r}")
        assert not failed, f"{len(failed)} of {len(cases)} cases failed:\n" + "\n".join(failed)

    return each


def same(found: object, wanted: object) -> None:
    assert found == wanted, f"\nfound:  {found!r}\nwanted: {wanted!r}"


def saw(looked: Looked, *things: Seen) -> None:
    """Exactly these things, each text typed whole, and the check came to its end."""
    same((looked.stopped, looked.idle), (None, None))
    same(looked.seen, things)


def quiet(looked: Looked, amount: str | None = None) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, None, ()))
    if amount is not None:
        same(looked.amount, amount)


def idle(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, reason, ()))


def stopped(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.seen), (reason, ()))


# ---------------------------------------------------------------- D1 and D2: what the module itself says

GREEN_TWO = "GREEN: const-meta-types: 3 governed document(s) examined, 3 Markdown file(s) scanned, 2 policies"
PASSES = "The scan passes. Every document in claimed territory has a valid envelope and one policy."
NOTES = "The scan passes. Its notes say what claims nothing, which may be meant."
NOTHING = "The module checks no document in this project."
STOPS = (
    "The check stops here. Every write of a Markdown file passes unchecked, and the scan checks"
    " nothing, until"
    " this is mended."
)
RED = (
    "A document in claimed territory does not pass the gate, as the lines say. The scan is red, so"
    " CI that runs"
    " it stops a change."
)
SKILL_LINE = (
    "const-meta-types: load the skill const-meta-types:choose-meta-type before you fix this — it teaches the"
    " rule and the fix"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-governed-document.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(small.look("D1"), relay((GREEN_TWO,), PASSES))


def d1_red(small: Small) -> None:
    small.write("docs/notes/README.md", "# The notes\n\nWhat each note holds.\n")
    small.commit("a README with no envelope")
    fix = (
        "start the file with a YAML block between two '---' lines carrying at least id: <kebab-id>, type:"
        " current-state | task-record | non-authoritative, title: <one line>, status: active | inactive — the"
        " fields every governed document carries; its kind may add fields of its own"
    )
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/notes/README.md: no frontmatter envelope",
                "  why: a governed document declares its authority in its envelope, or sessions guess it",
                f"  fix: {fix}",
                "RED: 1 finding(s) — 4 governed document(s) examined, 4 Markdown file(s) scanned, 2 policies",
                SKILL_LINE,
            ),
            RED,
            fix,
        ),
    )


def d1_two_reds_no_one_fix(small: Small) -> None:
    small.write("docs/notes/b.md", "# B\n")
    small.write("docs/notes/c.md", "# C\n")
    small.commit("two with no envelope")
    looked = small.look("D1")
    same((looked.stopped, looked.idle, [thing.kind for thing in looked.seen]), (None, None, [Kind.RELAY]))
    same(sum(line.startswith("  fix: start the file") for line in looked.seen[0].evidence), 2)
    same(looked.seen[0].fix, None)


def d1_refused(small: Small) -> None:
    small.dials(own={"severty": "warn"})
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-meta-types.severty is no dial of this module —"
                " fix: a misspelt"
                " dial would be ignored in silence, so none is: write one of severity, log_dir, accepted",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            STOPS,
        ),
    )


def d1_root_policy_missing(small: Small) -> None:
    """A root policy that names no file stops every run of the module, and no start text says it."""
    small.dials(root_policy="docs/policies/gone.md")
    looked = small.look("D1")
    same(looked.seen[0].means, STOPS)
    same(looked.seen[0].evidence[-1], "BROKEN: the check could not run — 0 documents examined")


def d1_no_root_policy(small: Small) -> None:
    small.dials(root_policy=None)
    saw(
        small.look("D1"),
        relay(
            (
                "GREEN: const-meta-types: 0 documents examined — constitution.yaml has no root_policy:"
                " nothing is claimed",
            ),
            NOTHING,
        ),
    )


def d1_claims_no_file(small: Small) -> None:
    small.dials(notes={"territory": ["doc/notes/**"]})
    saw(
        small.look("D1"),
        relay(
            (
                "note: the territory ['doc/notes/**'] of policy 'notes' matches none of the Markdown files"
                " scanned, so the policy governs no document by path — right while its kind has no document;"
                " if its documents lie elsewhere, correct the patterns in constitution.yaml or move the"
                " documents",
                "GREEN: const-meta-types: 2 governed document(s) examined, 3 Markdown file(s) scanned, 2"
                " policies",
            ),
            NOTES,
        ),
    )


def d1_void_namespace(small: Small) -> None:
    small.dials(records={"territory": ["docs/records/**"]})
    saw(
        small.look("D1"),
        relay(
            (
                "note: namespace 'records' declares a territory but no policy with id 'records' lies in the"
                " root policy's territory; it claims nothing until that policy exists",
                GREEN_TWO,
            ),
            NOTES,
        ),
    )


@item(65, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(
        d1_green,
        d1_red,
        d1_two_reds_no_one_fix,
        d1_refused,
        d1_root_policy_missing,
        d1_no_root_policy,
        d1_claims_no_file,
        d1_void_namespace,
    )


SUBAGENT = json.dumps(
    {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": POINTER_LINE}},
    separators=(",", ":"),
)


def d2_both_lines(small: Small) -> None:
    saw(
        small.look("D2"),
        Seen(
            Kind.RELAY,
            "the hook at SessionStart, print-skill-pointer.sh",
            (POINTER_LINE,),
            "Each session of this project is told this at its start.",
        ),
        Seen(
            Kind.RELAY,
            "the hook at SubagentStart, print-skill-pointer.sh",
            (SUBAGENT,),
            "Each subagent of a session is told this at its start.",
        ),
    )


def d2_hook_that_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'no more' >&2\nexit 1\n", name="print-skill-pointer.sh")
    broken = "No session is told at its start which skill helps to choose a document's type."
    saw(
        small.look("D2", plugin),
        Seen(
            Kind.FINDING,
            "the hook at SessionStart, print-skill-pointer.sh",
            ("it ended with exit 1", "no more"),
            broken,
        ),
        Seen(
            Kind.FINDING,
            "the hook at SubagentStart, print-skill-pointer.sh",
            ("it ended with exit 1", "no more"),
            broken,
        ),
    )


def d2_hook_that_is_silent(small: Small) -> None:
    plugin = small.copied_plugin("exit 0\n", name="print-skill-pointer.sh")
    looked = small.look("D2", plugin)
    same(
        [(thing.kind, thing.evidence) for thing in looked.seen], [(Kind.FINDING, ("it printed nothing",))] * 2
    )


def d2_hooks_off(small: Small) -> None:
    """With hooks off no session is told the line, and the check says why instead of relaying it."""
    small.write(".claude/settings.json", '{"disableAllHooks": true}')
    stopped(small.look("D2"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")


@item(66, "D2 relays what a session and a subagent are told at their start, or a hook that fails")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_both_lines, d2_hook_that_breaks, d2_hook_that_is_silent, d2_hooks_off)


# ---------------------------------------------------------------- D3 and D4: the gate itself

PROBE = "docs/notes/diagnose-probe.md"
TRIED = "a write of `docs/notes/diagnose-probe.md`, which the policy 'notes' claims"


def d3_refuses(small: Small) -> None:
    quiet(small.look("D3"), TRIED)


def d3_reports_at_warn(small: Small) -> None:
    small.dials(own={"severity": "warn"})
    quiet(small.look("D3"), TRIED)


def gate_saying(small: Small, code: int, line: str) -> Path:
    return small.copied_plugin(f"cat >/dev/null\necho '{line}'\nexit {code}\n")


def d3_gate_breaks(small: Small) -> None:
    plugin = gate_saying(small, 1, "BROKEN: no more")
    saw(
        small.look("D3", plugin),
        Seen(
            Kind.FINDING,
            "the gate before a write, check-governed-document.sh",
            ("BROKEN: no more",),
            "The gate stops with this line before every write of a Markdown file. Exit 1 blocks nothing, so"
            " every document is written unchecked.",
        ),
    )


def d3_gate_lets_it_through(small: Small) -> None:
    plugin = gate_saying(small, 0, "GREEN: const-meta-types: 0 documents examined")
    saw(
        small.look("D3", plugin),
        Seen(
            Kind.FINDING,
            "the gate before a write, check-governed-document.sh",
            (
                "a write of `docs/notes/diagnose-probe.md` with no envelope, a path the policy"
                " 'notes' claims,"
                " ended with exit 0",
                "GREEN: const-meta-types: 0 documents examined",
            ),
            "A session can write a document with no envelope in claimed territory, and the gate does not say"
            " so.",
        ),
    )


def d3_red_of_another_document(small: Small) -> None:
    """A red that names another file is no refusal of this one."""
    plugin = gate_saying(small, 2, "RED: docs/notes/a.md: no frontmatter envelope")
    same([thing.kind for thing in small.look("D3", plugin).seen], [Kind.FINDING])


def d3_beside_a_policy_of_its_own(small: Small) -> None:
    """The made-up path stands beside a document the policy claims, never in the root policy's territory
    while another policy claims one."""
    small.dials(notes={"territory": ["docs/notes/*.md", "docs/more/**"]})
    quiet(small.look("D3"), TRIED)


def d3_from_the_patterns(small: Small) -> None:
    """With no document claimed, the path is made from a pattern."""
    small.dials(notes={"territory": ["docs/records/**"]})
    quiet(small.look("D3"), "a write of `docs/records/probe.md`, which the policy 'notes' claims")


def d3_hooks_off(small: Small) -> None:
    small.write(".claude/settings.local.json", '{"disableAllHooks": true}')
    stopped(small.look("D3"), "`disableAllHooks` stands in .claude/settings.local.json, so no hook runs here")


def d3_switched_off(small: Small) -> None:
    small.write(".claude/settings.local.json", '{"enabledPlugins": {"const-meta-types@kit": false}}')
    stopped(
        small.look("D3"),
        "`enabledPlugins` of .claude/settings.local.json switches this module off, so its hook"
        " does not run here",
    )


def d3_the_stronger_file_decides(small: Small) -> None:
    """The local settings turn hooks on again over the tracked ones, so the gate is tried."""
    small.write(".claude/settings.json", '{"disableAllHooks": true}')
    small.write(".claude/settings.local.json", '{"disableAllHooks": false}')
    quiet(small.look("D3"), TRIED)


def d3_warns_with_no_context(small: Small) -> None:
    """Under `warn` a red reaches the session only as context: a red on stderr alone tells it nothing."""
    small.dials(own={"severity": "warn"})
    plugin = gate_saying(small, 0, "RED: docs/notes/diagnose-probe.md: no frontmatter envelope")
    same([thing.kind for thing in small.look("D3", plugin).seen], [Kind.FINDING])


def d3_nothing_to_try(small: Small) -> None:
    small.dials(root_policy=None)
    idle(small.look("D3"), "`constitution.yaml` names no `root_policy`, so nothing is claimed; D1 says so")
    small.dials(own={"severty": "warn"})
    stopped(small.look("D3"), REFUSED)


@item(67, "D3 tries the gate in a copy on a document with no envelope, and tells a gate that lets it through")
def test_d3(play: Callable[..., None]) -> None:
    play(
        d3_refuses,
        d3_reports_at_warn,
        d3_gate_breaks,
        d3_gate_lets_it_through,
        d3_red_of_another_document,
        d3_beside_a_policy_of_its_own,
        d3_from_the_patterns,
        d3_hooks_off,
        d3_switched_off,
        d3_the_stronger_file_decides,
        d3_warns_with_no_context,
        d3_nothing_to_try,
    )


WARNS = (
    "A write that the gate finds wrong is not blocked: the session is told, and the document is written. The"
    " scan still finds it."
)


def d4_warns_while_green(small: Small) -> None:
    small.dials(own={"severity": "warn"})
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("`constitution.yaml`, under `const-meta-types`",),
            WARNS + " The scan is green today, so `block` would refuse no document that stands.",
            "In `constitution.yaml`, under `const-meta-types`, set `severity: block`, or leave the key out.",
        ),
    )


def d4_warns_while_red(small: Small) -> None:
    small.dials(own={"severity": "warn"})
    small.write("docs/notes/b.md", "# B\n")
    small.commit("one with no envelope")
    saw(
        small.look("D4"),
        Seen(Kind.FACT, "`severity: warn`", ("`constitution.yaml`, under `const-meta-types`",), WARNS),
    )


def d4_blocks(small: Small) -> None:
    quiet(small.look("D4"))
    small.dials(own={"severity": "block"})
    quiet(small.look("D4"))


@item(68, "D4 tells that the gate does not block, and that it could while the scan is green")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_warns_while_green, d4_warns_while_red, d4_blocks)


# ---------------------------------------------------------------- D5 to D9: policies, territories

BY_DECLARATION = (
    "The policy governs no document by its path. A document binds to it only by declaring `policy: notes` in"
    " its envelope."
)


def d5_misspelt(small: Small, key: str) -> None:
    small.dials(notes={key: ["docs/notes/**"]})
    saw(
        small.look("D5"),
        Seen(
            Kind.FINDING,
            f"`notes.{key}` in `constitution.yaml`",
            (
                f"the policy 'notes', `docs/policies/notes.md` has no `territory`, and its"
                " namespace holds the"
                f" key `{key}`",
            ),
            "No gate reads that key, so the policy governs no document by its path. Its documents are checked"
            " only where they declare it.",
            f"In `constitution.yaml`, under `notes`, rename the key `{key}` to `territory`.",
        ),
    )


def d5_no_namespace(small: Small) -> None:
    small.dials(notes=None)
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`constitution.yaml`",
            ("the policy 'notes', `docs/policies/notes.md` has no namespace `notes`",),
            BY_DECLARATION,
        ),
    )


def d5_empty(small: Small) -> None:
    small.dials(notes={"territory": []})
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`notes.territory` in `constitution.yaml`",
            ("the policy 'notes', `docs/policies/notes.md` has a `territory` that holds no pattern",),
            BY_DECLARATION,
        ),
    )


def d5_no_territory(small: Small) -> None:
    small.dials(notes={"owner": "the team"})
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`notes` in `constitution.yaml`",
            ("the policy 'notes', `docs/policies/notes.md` has a namespace with no key `territory`",),
            BY_DECLARATION,
        ),
    )


def d5_not_a_list(small: Small) -> None:
    """A policy of a prefixed name, whose namespace the gate reads leniently: a territory written as one
    string claims nothing, and no line says so."""
    small.write("docs/policies/const-notes.md", document("const-notes", "Notes of a module's name"))
    small.dials(**{"const_notes": {"territory": "docs/drafts/**"}})
    small.commit("a policy of a prefixed name")
    saw(
        small.look("D5"),
        Seen(
            Kind.FINDING,
            "`const-notes.territory` in `constitution.yaml`",
            (
                "the policy 'const-notes', `docs/policies/const-notes.md` has a `territory` that"
                " is no list of"
                " patterns",
            ),
            "No gate reads it as patterns, so the policy governs no document by its path. Its documents are"
            " checked only where they declare"
            " it.",
            "In `constitution.yaml`, write `const-notes.territory` as a list of patterns, one `- `"
            " item each.",
        ),
    )


def d5_quiet(small: Small) -> None:
    quiet(small.look("D5"), "2 policies")


@item(69, "D5 tells a policy with no territory, and a key misspelt for it as a finding with its fix")
def test_d5(play: Callable[..., None]) -> None:
    play(
        *(partial(d5_misspelt, key=key) for key in ("teritory", "territories", "Territory", "territroy")),
        d5_no_namespace,
        d5_empty,
        d5_no_territory,
        d5_not_a_list,
        d5_quiet,
    )


def d6_prefixed(small: Small) -> None:
    small.dials(**{"const_notes": {"territory": ["docs/drafts/**"]}})
    saw(
        small.look("D6"),
        Seen(
            Kind.FACT,
            "`const-notes.territory` in `constitution.yaml`",
            (
                "it holds `docs/drafts/**`, and no policy with the id 'const-notes' lies in the root policy's"
                " territory",
            ),
            "The name starts with `const-`, so the scan takes the namespace for a module's settings and gives"
            " no note that it claims nothing. If it is meant for a policy, that policy does not"
            " exist, and the"
            " documents under it are not checked.",
        ),
    )


def d6_quiet(small: Small) -> None:
    """A prefixed namespace that a policy carries is a policy's; one with no territory claims nothing to
    tell; an unprefixed void one is N2 of the scan."""
    small.write("docs/policies/const-notes.md", document("const-notes", "Notes of a module's name"))
    small.dials(
        **{"const_notes": {"territory": ["docs/drafts/**"]}, "const_other": {"x": 1}},
        drafts={"territory": ["docs/drafts/**"]},
    )
    small.commit("a policy of a module's name")
    quiet(small.look("D6"))


@item(70, "D6 tells a namespace of the module prefix that declares a territory no policy carries")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_prefixed, d6_quiet)


def d7_overlap_to_come(small: Small) -> None:
    small.write("docs/policies/plans.md", document("plans", "Plans"))
    small.dials(plans={"territory": ["docs/**/plan-*.md"]})
    small.commit("a policy of plans")
    refused = (
        "A document written where both claim resolves to two policies, so the gate refuses it, unless it"
        " declares one of them or the gate is set to warn. Until then no check says so."
    )
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "`notes.territory` in `constitution.yaml` and `plans.territory` in `constitution.yaml`",
            (
                "'notes' holds `docs/notes/**`, and 'plans' holds `docs/**/plan-*.md`",
                "both claim `docs/notes/plan-probe.md`, and no file lies in both yet",
            ),
            refused,
        ),
        Seen(
            Kind.FACT,
            "`plans.territory` in `constitution.yaml` and `root.territory` in `constitution.yaml`",
            (
                "'plans' holds `docs/**/plan-*.md`, and 'root' holds `docs/policies/**`",
                "both claim `docs/policies/plan-probe.md`, and no file lies in both yet",
            ),
            refused,
        ),
    )


def d7_a_folder_on_the_way(small: Small) -> None:
    """`docs/notes/**` and `docs/**/drafts/*.md` meet in a folder on the way of one path and the end of
    another."""
    small.write("docs/policies/drafts.md", document("drafts", "Drafts"))
    small.dials(drafts={"territory": ["docs/**/drafts/*.md"]})
    small.commit("a policy of drafts")
    looked = small.look("D7")
    same(
        [thing.evidence[1] for thing in looked.seen][:1],
        ["both claim `docs/notes/drafts/probe.md`, and no file lies in both yet"],
    )


def d7_overlap_already(small: Small) -> None:
    """Where a file lies in both, the scan says so, F7."""
    small.write("docs/policies/plans.md", document("plans", "Plans"))
    small.dials(plans={"territory": ["docs/notes/**"]})
    small.commit("a policy of plans")
    quiet(small.look("D7"), "3 pairs of territories")


def d7_quiet(small: Small) -> None:
    quiet(small.look("D7"), "1 pair of territories")


@item(71, "D7 tells two territories that would both claim a new document, while no file lies in both")
def test_d7(play: Callable[..., None]) -> None:
    play(d7_overlap_to_come, d7_a_folder_on_the_way, d7_overlap_already, d7_quiet)


def d8_dead_beside_live(small: Small) -> None:
    small.dials(notes={"territory": ["docs/notes/**", "doc/notes/**"]})
    saw(
        small.look("D8"),
        Seen(
            Kind.FACT,
            "`doc/notes/**` in `notes.territory` in `constitution.yaml`",
            ("no Markdown file that git lists matches it, and another pattern of the territory does",),
            "The pattern claims nothing today. That is right while its documents are still to come. If they"
            " lie elsewhere, the policy does not govern them.",
        ),
    )


def d8_all_dead(small: Small) -> None:
    """A whole territory that claims no file is N4 of the scan."""
    small.dials(notes={"territory": ["doc/notes/**", "doc/more/**"]})
    quiet(small.look("D8"), "3 patterns")


def d8_quiet(small: Small) -> None:
    quiet(small.look("D8"), "2 patterns")


@item(72, "D8 tells a pattern of a territory that claims no file beside one that does")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_dead_beside_live, d8_all_dead, d8_quiet)


TAKES_NOTHING = (
    "The pattern takes out none of the files it names. Another pattern takes them in again after it, or takes"
    " in their folder whole, which a negated pattern does not undo."
)


def d9_takes_nothing(small: Small) -> None:
    small.write("docs/notes/private/p.md", "# Private\n")
    small.dials(notes={"territory": ["docs/notes/**", "!docs/notes/private/**"]})
    small.commit("a private note")
    looked = small.look("D9")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            "`!docs/notes/private/**` in `notes.territory` in `constitution.yaml`",
            ("the policy still claims `docs/notes/private/p.md`, which the pattern names",),
            TAKES_NOTHING,
            "In `notes.territory` in `constitution.yaml`, write `docs/notes/**` as"
            " `docs/notes/**/*.md`, so that"
            " it matches files alone and `!docs/notes/private/**` takes them out.",
        ),
    )
    same(looked.amount, "1 negated pattern")


def d9_the_fix_works(small: Small) -> None:
    """The fix D9 gives takes the file out, and D9 is quiet then."""
    small.write("docs/notes/private/p.md", "# Private\n")
    small.dials(notes={"territory": ["docs/notes/**/*.md", "!docs/notes/private/**"]})
    small.commit("a private note")
    quiet(small.look("D9"), "1 negated pattern")
    same(
        small.look("D1").seen[0].evidence[-1],
        "GREEN: const-meta-types: 3 governed document(s) examined, 4 Markdown file(s) scanned, 2 policies",
    )


def d9_takes_some_out(small: Small) -> None:
    """A negation that takes one of the files it names out is no fault, though a later pattern takes another
    back."""
    small.write("docs/notes/private/x.md", "# X\n")
    small.write("docs/notes/private/keep.md", document("keep", "Keep"))
    small.dials(
        notes={"territory": ["docs/notes/**/*.md", "!docs/notes/private/**", "docs/notes/private/keep.md"]}
    )
    small.commit("two private notes")
    quiet(small.look("D9"), "1 negated pattern")


def d9_no_fix_that_fails(small: Small, territory: list[str]) -> None:
    """Where the order of the patterns, or a negation of a folder alone, is the cause, the rewrite would not
    take the file out, so no fix is given."""
    small.write("docs/notes/private/p.md", "# Private\n")
    small.dials(notes={"territory": territory})
    small.commit("a private note")
    looked = small.look("D9")
    same([(thing.kind, thing.fix) for thing in looked.seen], [(Kind.FINDING, None)])


def d9_names_nothing(small: Small) -> None:
    small.dials(notes={"territory": ["docs/notes/**", "!docs/notes/private/**"]})
    quiet(small.look("D9"), "1 negated pattern")


@item(73, "D9 tells a negated pattern that takes out none of the files it names, with a fix seen to work")
def test_d9(play: Callable[..., None]) -> None:
    play(
        d9_takes_nothing,
        d9_the_fix_works,
        d9_takes_some_out,
        partial(d9_no_fix_that_fails, territory=["!docs/notes/private/**", "docs/notes/**"]),
        partial(d9_no_fix_that_fails, territory=["docs/notes/**", "!docs/notes/private/"]),
        d9_names_nothing,
    )


# ---------------------------------------------------------------- D10 and D11

NO_CALL = (
    "The gate sees a write through the file tools alone. A document that a shell command, a merge"
    " or an editor"
    " writes can land with no envelope, unless CI runs the scan."
)


def d10_no_ci(small: Small) -> None:
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The gate sees a write through the file tools alone. A document that a shell command, a merge or"
            " an editor writes is found only when someone runs the scan.",
        ),
    )


def d10_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-governed-document.sh --scan\n")
    small.write(".gitlab-ci.yml", "test:\n  script: make test\n")
    small.commit("CI")
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`, `.gitlab-ci.yml`",
            ("neither these files nor the files they name call `check-governed-document.sh` with `--scan`",),
            NO_CALL,
        ),
    )


def d10_hook_mode_alone(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-governed-document.sh < event.json\n")
    small.commit("CI")
    same([thing.kind for thing in small.look("D10").seen], [Kind.FACT])


def d10_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-governed-document.sh --scan\n")
    small.commit("CI")
    quiet(small.look("D10"))


def d10_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh tools/lint.sh\n")
    small.write("tools/lint.sh", "sh plugin/scripts/check-governed-document.sh \\\n  --scan\n")
    small.commit("CI")
    quiet(small.look("D10"))


@item(74, "D10 tells whether CI runs the scan")
def test_d10(play: Callable[..., None]) -> None:
    play(d10_no_ci, d10_no_call, d10_hook_mode_alone, d10_calls_the_scan, d10_calls_it_by_a_script)


MEANT = {"scenario": "MT-1", "seen": "ELSEWHERE", "reason": "a one-line page stands outside the policies"}


def accepting(small: Small, value: object) -> None:
    small.dials(own={"accepted": value})


def finds(what: str, evidence: str, fix: str | None = None, means: str | None = None) -> Seen:
    said = means or "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), said, fix)


def d11_sound_entries(small: Small) -> None:
    accepting(small, [MEANT, {**MEANT, "seen": "RED"}, {**MEANT, "scenario": "MT-5", "seen": "WRONG-COUNT"}])
    quiet(small.look("D11"), "3 entries")
    accepting(small, [MEANT])
    quiet(small.look("D11"), "1 entry")


def d11_no_entry(small: Small) -> None:
    idle(small.look("D11"), "`accepted` holds no entry")
    nothing: tuple[object, ...] = (None, [])
    for empty in nothing:
        accepting(small, empty)
        idle(small.look("D11"), "`accepted` holds no entry")


def d11_no_list(small: Small, value: object) -> None:
    accepting(small, value)
    saw(
        small.look("D11"),
        finds(
            "`const-meta-types.accepted`",
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `scenario`, `seen` and `reason`.",
        ),
    )


def d11_entry_of_another_form(small: Small, entry: object, evidence: str) -> None:
    accepting(small, [MEANT, entry])
    fix = "In `constitution.yaml`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    saw(small.look("D11"), finds("`const-meta-types.accepted`, entry 2", evidence, fix))


def d11_no_such_scenario(small: Small, named: object, shown: str) -> None:
    accepting(small, [{**MEANT, "scenario": named}])
    keys = "`MT-1`, `MT-2`, `MT-3`, `MT-4`, `MT-5`"
    saw(
        small.look("D11"),
        finds("`const-meta-types.accepted`, entry 1", f"{shown}, and the module has the scenarios {keys}"),
    )


def d11_no_wrong_end(small: Small, named: object, shown: str) -> None:
    """A right end, or one a person judges, is none: no run is asked about there."""
    accepting(small, [{**MEANT, "seen": named}])
    ends = "`RED`, `ELSEWHERE`, `SILENT`, `BROKEN`, `LOOSENED`"
    saw(
        small.look("D11"),
        finds("`const-meta-types.accepted`, entry 1", f"{shown}, and the wrong ends of MT-1 are {ends}"),
    )


def d11_no_reason(small: Small, reason: object) -> None:
    accepting(small, [{**MEANT, "reason": reason}])
    fix = "In `constitution.yaml`, write in `reason` why the project means it."
    saw(small.look("D11"), finds("`const-meta-types.accepted`, entry 1", "`reason` holds no text", fix))


def d11_two_for_one_end(small: Small) -> None:
    accepting(small, [MEANT, {**MEANT, "seen": "SILENT"}, {**MEANT, "reason": "another"}])
    saw(
        small.look("D11"),
        finds(
            "`const-meta-types.accepted`, entry 3",
            "it names the end `ELSEWHERE` of MT-1, as entry 1 does",
            "In `constitution.yaml`, keep one of the two.",
            "One reason alone is told: that of the first entry that has one.",
        ),
    )


def d11_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(own={"severty": "warn", "accepted": ["x"]})
    same([thing.kind for thing in small.look("D11").seen], [Kind.FINDING])
    small.write("constitution.yaml", "- a\n")
    stopped(small.look("D11"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(
        small.look("D11"),
        "there is no `constitution.yaml`, so nothing is claimed and the module checks nothing",
    )


@item(75, "D11 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d11(play: Callable[..., None]) -> None:
    play(
        d11_sound_entries,
        d11_no_entry,
        *(partial(d11_no_list, value=value) for value in ("MT-1", {}, MEANT, 0, False)),
        partial(d11_entry_of_another_form, entry="MT-1", evidence="it has no keys"),
        partial(
            d11_entry_of_another_form,
            entry={"scenario": "MT-1", "seen": "RED"},
            evidence="its keys are `scenario`, `seen`",
        ),
        partial(d11_no_such_scenario, named="MT-6", shown="`scenario: MT-6`"),
        partial(d11_no_such_scenario, named=["MT-1"], shown="`scenario` holds no text"),
        partial(d11_no_wrong_end, named="ENVELOPED", shown="`seen: ENVELOPED`"),
        partial(d11_no_wrong_end, named="ASKED", shown="`seen: ASKED`"),
        *(partial(d11_no_reason, reason=reason) for reason in ("", " \n", None, ["x"])),
        d11_two_for_one_end,
        d11_reads_past_other_settings,
    )


# ---------------------------------------------------------------- the entry

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [<project>]"
    " | --run <key> --credential <file> [--no-reader] [<project>], each with [--scratch <folder>]"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if line[:1] == "D" and line[1:2].isdigit()], list(CHECKS))
    closing = "10 of 11 checks ran, 0 could not, 1 had nothing to look at. finding: 0, fact: 1, relay: 3"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "one of the arguments --checks --copy --scenarios --run is required"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")


def entry_without_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-meta-types needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-meta-types needs the Python package constitution-layer-kit 2.15.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


@item(76, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_a_library, entry_without_the_shared_package)
