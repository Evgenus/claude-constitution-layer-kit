"""Fixtures of the checks of the module's setup, D1 to D11, and of the entry that runs them.

Each item plays several cases, each on a small project of its own (`small_project.Small`); a failure names
its case. For each thing a check says, a case shows it and another shows it quiet. Every text a person reads
is typed here by hand, as the module's own lines are: no fixture builds a text with the functions that print
it.

No case reads the person's own git configuration or Claude Code folder: each small project names its own, and
the managed settings of the machine are left out. The `python3` that the module's scripts meet there imports
the shared package of this tree, as a session's does where the package is installed."""

from __future__ import annotations

import json
import re
import shutil
import sys
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose.model import Kind, Looked, Seen
from constitution_layer_kit.testing.acceptance import item
from locations_gate import diagnose_checks, diagnose_platform
from small_project import (
    LOCAL_SETTINGS,
    PLUGIN,
    SETTINGS,
    Small,
    envelope,
    idle,
    python_with,
    quiet,
    same,
    saw,
    settings_of,
    stopped,
)

CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
DRY = "0 documents created — dry run: the lines above are what a write would use"
NOT_WRITTEN = "BROKEN: the document could not be created — nothing was written"
REFUSED = "the module refuses its settings; D1 gives its line"
NO_DIALS = "there is no `constitution.yaml`, so no kind is declared and the module creates nothing"
NO_TEMPLATE = "`templates` names no template"

ALONE = (
    "The command can create a document of this kind here, with the envelope alone, its type given by"
    " `--type`."
)
FROM_TEMPLATE = "The command can create a document of this kind here, from its template."
CANNOT = (
    "The command stops before it reads any kind, so it creates no document here at all until this is mended."
)
NO_HOME = (
    "The command creates no document of this kind: no home follows from its territory. A session writes one"
    " by hand inside the territory."
)
ENTRY = (
    "The command refuses every kind that has no entry of its own in `templates`, until that entry is mended."
    " D3 names the entry and the kinds."
)
TEMPLATE = "The command creates no document of this kind until its template is mended."
TWO = (
    "Two territories claim the home of this kind, so the command creates no document of it until one of them"
    " is narrowed."
)
OTHER = "The command refuses a document of this kind here, for the reason its line gives."
UNCOMMITTED = (
    " `{}` is not committed. The copy stands at the last commit, so in the checkout itself the command might"
    " not refuse this."
)
STALE = (
    "BROKEN: constitution.yaml: const-locations.templates[0] names policy 'notess', but no policy with that"
    " id lies in the root policy's territory; a kind whose id is misspelt here would be created without its"
    " template — fix: correct the id, or take the entry out until the policy exists"
)
NO_LOG = (
    "BROKEN: constitution.yaml: const-locations.log_dir 'logs' is not ignored by git — fix: a log inside the"
    " working tree must be git-ignored, or every verdict dirties the tree; add the directory to .gitignore,"
    " or remove the key"
)
MISSING = (
    "BROKEN: the template of notes, docs/t.md, does not exist — fix: point const-locations.templates at a"
    " Markdown file of this repository, or remove the entry"
)
ODD = (
    "BROKEN: no home follows from odd's territory ['docs/a/**', 'docs/b/**'] — fix: a home follows from one"
    " pattern <dir>/** or <dir>/**/*.md, or from one with a single free segment, <dir>/*/NAME.md; write the"
    " document by hand inside the territory, or simplify the territory"
)
OVERLAP = (
    "BROKEN: docs/notes/diagnose-probe.md would also lie in all's territory ('docs/**'): two policies would"
    " govern it — fix: territories never overlap; narrow one of them in constitution.yaml before creating"
    " documents there"
)
STALE_ENTRY = {"policy": "notess", "template": "docs/t.md"}
NOTE_TEMPLATE = {"policy": "notes", "template": "docs/t.md"}


def look(small: Small, key: str, plugin: Path | None = None) -> Looked:
    """What one check saw in the small project, the managed settings of this machine left out."""
    small.patch.setattr(diagnose_platform, "MANAGED", (small.home / "no-such-folder",))
    return small.look(CHECKS[key], plugin)


def relay(what: str, lines: tuple[str, ...], means: str) -> Seen:
    return Seen(Kind.RELAY, what, lines, means)


def dry(kind: str, given: str = "--stem diagnose-probe") -> str:
    return f"new-document.sh --kind {kind} {given} --dry-run"


def green(kind: str, home: str, pattern: str, template: str | None = None, means: str = ALONE) -> Seen:
    if template is None:
        shown = (
            f"TEMPLATE: none — {kind} names no template in const-locations.templates; the envelope alone is"
            " written, and the body is the title's heading"
        )
    else:
        shown = f"TEMPLATE: {template}"
    lines = (f"HOME: {home} — governed by {kind} (territory '{pattern}')", shown, DRY)
    return relay(
        dry(kind, "--segment diagnose-probe" if "*/" in pattern else "--stem diagnose-probe"), lines, means
    )


NOTES = green("notes", "docs/notes/diagnose-probe.md", "docs/notes/**")
POLICIES = green("policies", "docs/policies/diagnose-probe.md", "docs/policies/**")


def has(looked: Looked, *things: Seen) -> None:
    """These things are among what the check saw, and it came to its end."""
    same((looked.stopped, looked.idle), (None, None))
    missing = [thing for thing in things if thing not in looked.seen]
    assert not missing, f"\nmissing: {missing!r}\nseen:    {looked.seen!r}"


def write_template(small: Small, path: str = "docs/t.md", meta_type: str = "current-state") -> None:
    small.write(path, envelope("template", "<title>", meta_type) + "\n## Facts\n")


# ---------------------------------------------------------------- D1: the dry run of each kind


def d1_each_kind_can_create(small: Small) -> None:
    saw(look(small, "D1"), NOTES, POLICIES)


def d1_from_its_template(small: Small) -> None:
    write_template(small)
    small.dials(templates=[NOTE_TEMPLATE])
    small.commit("a template")
    notes = green("notes", "docs/notes/diagnose-probe.md", "docs/notes/**", "docs/t.md", FROM_TEMPLATE)
    saw(look(small, "D1"), notes, POLICIES)


def d1_a_free_name(small: Small) -> None:
    """A home that stands, and an id that a document of another kind carries, each take the next name."""
    small.write("docs/notes/diagnose-probe.md", envelope("diagnose-probe", "Taken"))
    small.commit("a name taken")
    notes = green("notes", "docs/notes/diagnose-probe-2.md", "docs/notes/**")
    policies = green("policies", "docs/policies/diagnose-probe-2.md", "docs/policies/**")
    notes = relay(dry("notes", "--stem diagnose-probe-2"), notes.evidence, ALONE)
    policies = relay(dry("policies", "--stem diagnose-probe-2"), policies.evidence, ALONE)
    saw(look(small, "D1"), notes, policies)


def d1_a_kind_with_a_free_segment(small: Small) -> None:
    small.kind("guides", ["docs/guides/*/README.md"])
    small.commit("guides")
    guides = green("guides", "docs/guides/diagnose-probe/README.md", "docs/guides/*/README.md")
    saw(look(small, "D1"), guides, NOTES, POLICIES)


def d1_a_kind_with_no_home(small: Small, kind: str, territory: list[str], line: str) -> None:
    small.kind(kind, territory)
    small.commit("a kind with no home")
    looked = look(small, "D1")
    has(looked, relay(dry(kind), (line, NOT_WRITTEN), NO_HOME), NOTES, POLICIES)
    same(len(looked.seen), 3)


NO_HOMES = {
    "bare": (
        [],
        "BROKEN: bare claims no territory: its namespace in constitution.yaml has no territory, so no home"
        " follows — fix: under bare: in constitution.yaml write territory: ['<dir>/**'], <dir> being the"
        " directory its documents live in",
    ),
    "one": (
        ["docs/one.md"],
        "BROKEN: one's territory 'docs/one.md' has no wildcard: if it names one document, nothing new is born"
        " there; if it names a folder, no home follows from this form — fix: one document is created by hand"
        " at exactly that path, once; a kind that holds many documents writes its folder as <dir>/** in"
        " constitution.yaml, <dir> being the folder's path from the repository root",
    ),
    "odd": (["docs/a/**", "docs/b/**"], ODD),
}


def d1_said_once_before_any_kind(small: Small, setting: str, line: str) -> None:
    """A line that comes before the command reads a kind is said once, for a kind that no policy has."""
    if setting == "no dials file":
        (small.root / "constitution.yaml").unlink()
    elif setting == "a root policy that is no file":
        small.write("constitution.yaml", "root_policy: docs/gone.md\nmodule_prefix: const-\n")
    elif setting == "a log folder that git does not ignore":
        small.dials(log_dir="logs")
    else:
        small.dials(severity="warn")
    small.commit(setting)
    shown = line.format(root=small.root)
    saw(look(small, "D1"), relay(dry("diagnose-probe"), (shown, NOT_WRITTEN), CANNOT))


BEFORE_ANY_KIND = {
    "no dials file": "BROKEN: no constitution.yaml in {root}: no kind is declared — fix: a document is"
    " created into a policy's territory; declare the root policy and the kind's policy first — the new-kind"
    " procedure",
    "a root policy that is no file": "BROKEN: constitution.yaml names root_policy 'docs/gone.md' but no such"
    " file exists — fix: create it, or point root_policy at the policy for policies",
    "a log folder that git does not ignore": NO_LOG,
    "a dial the module refuses": "BROKEN: constitution.yaml: const-locations.severity has no meaning: this"
    " module blocks nothing, and a line that sets nothing misleads the next reader — fix: remove the line",
}


def d1_entry_of_no_policy_said_once_for_its_kinds(small: Small) -> None:
    small.dials(templates=[STALE_ENTRY])
    small.commit("a stale entry")
    what = "new-document.sh --dry-run, for the kinds `notes`, `policies`"
    saw(look(small, "D1"), relay(what, (STALE, NOT_WRITTEN), ENTRY))


def d1_template_that_cannot_be_used(small: Small) -> None:
    small.dials(templates=[NOTE_TEMPLATE])
    small.commit("a template that is not there")
    saw(look(small, "D1"), relay(dry("notes"), (MISSING, NOT_WRITTEN), TEMPLATE), POLICIES)


def d1_home_of_two_policies(small: Small) -> None:
    small.kind("all", ["docs/**"])
    small.commit("a kind over all")
    looked = look(small, "D1")
    has(looked, relay(dry("notes"), (OVERLAP, NOT_WRITTEN), TWO))
    same([thing.means for thing in looked.seen], [ALONE, TWO, TWO])


def d1_refusal_of_a_file_no_commit_holds(small: Small) -> None:
    """The template, then a kind's policy, that the checkout holds and the copy does not. A file no commit
    holds whose path ends the named one, `t.md` beside `docs/t.md`, is named in no note."""
    small.dials(templates=[NOTE_TEMPLATE])
    small.commit("a template to come")
    write_template(small)
    small.write("t.md", "A stray file, whose path ends the template's.\n")
    note = UNCOMMITTED.format("docs/t.md")
    saw(look(small, "D1"), relay(dry("notes"), (MISSING, NOT_WRITTEN), TEMPLATE + note), POLICIES)
    small.dials()
    small.commit("no template")
    small.kind("drafts", ["docs/drafts/**"])
    line = (
        "BROKEN: 'drafts' is not a policy: no document in the root policy's territory carries that id — fix:"
        " name one of: notes, policies; for a new kind, create its policy first — the new-kind procedure"
    )
    note = UNCOMMITTED.format("docs/policies/drafts.md")
    saw(look(small, "D1"), relay(dry("drafts"), (line, NOT_WRITTEN), OTHER + note), NOTES, POLICIES)


def d1_checkout_that_differs_from_its_copy(small: Small) -> None:
    small.write("docs/policies/policies.md", "# no envelope\n")
    line = (
        "BROKEN: 'diagnose-probe' is not a policy: no document in the root policy's territory carries that"
        " id — fix: name one of: notes, policies; for a new kind, create its policy first — the new-kind"
        " procedure"
    )
    means = (
        "In the copy, at the last commit, the command reads the kinds. In the checkout itself they cannot be"
        " read: BROKEN: root policy 'docs/policies/policies.md' carries no readable id in its envelope — fix:"
        " give it the envelope (id, type, title, status); its id names its namespace. The other checks could"
        " not read the kinds."
    )
    small.write("docs/notes/new.md", envelope("new", "New"))
    small.write("README.md", "# Another README\n")
    saw(look(small, "D1"), relay(dry("diagnose-probe"), (line, NOT_WRITTEN), means))


def d1_dials_file_no_commit_holds(small: Small) -> None:
    """The copy takes the dials file as it stands: a line about it is no line about a file the copy lacks."""
    small.dials(log_dir="logs")
    saw(look(small, "D1"), relay(dry("diagnose-probe"), (NO_LOG, NOT_WRITTEN), CANNOT))


@item(33, "D1 relays the create command's dry run of each kind word for word, and says what each line means")
def test_d1(play: Callable[..., None]) -> None:
    play(
        d1_each_kind_can_create,
        d1_from_its_template,
        d1_a_free_name,
        d1_a_kind_with_a_free_segment,
        *(
            partial(d1_a_kind_with_no_home, kind=kind, territory=territory, line=line)
            for kind, (territory, line) in NO_HOMES.items()
        ),
        *(partial(d1_said_once_before_any_kind, setting=s, line=line) for s, line in BEFORE_ANY_KIND.items()),
        d1_entry_of_no_policy_said_once_for_its_kinds,
        d1_template_that_cannot_be_used,
        d1_home_of_two_policies,
        d1_refusal_of_a_file_no_commit_holds,
        d1_checkout_that_differs_from_its_copy,
        d1_dials_file_no_commit_holds,
    )


# ---------------------------------------------------------------- D2: a kind with no home, hidden


HIDDEN = (
    "Once the line of D1 is mended, the command still creates no document of this kind. A session then writes"
    " one by hand inside the territory."
)


def d2_hidden_by_an_entry_of_no_policy(small: Small) -> None:
    small.kind("odd", ["docs/a/**", "docs/b/**"])
    small.dials(templates=[STALE_ENTRY])
    small.commit("a kind with no home, behind a stale entry")
    evidence = (
        "its territory `docs/a/**`, `docs/b/**`, and no home follows from that",
        f"its dry run stops earlier: {STALE}",
    )
    looked = look(small, "D2")
    saw(looked, Seen(Kind.FACT, "the kind `odd`", evidence, HIDDEN))
    same(looked.amount, "3 kinds")


def d2_hidden_by_a_line_before_any_kind(small: Small) -> None:
    small.kind("bare", [])
    small.dials(log_dir="logs")
    small.commit("a kind with no territory, behind the log")
    evidence = (
        "it has no `territory`, and no home follows from that",
        f"its dry run stops earlier: {NO_LOG}",
    )
    saw(look(small, "D2"), Seen(Kind.FACT, "the kind `bare`", evidence, HIDDEN))


def d2_quiet_where_d1_says_it(small: Small) -> None:
    small.kind("odd", ["docs/a/**", "docs/b/**"])
    small.commit("a kind with no home")
    quiet(look(small, "D2"), "3 kinds")


def d2_quiet(small: Small) -> None:
    quiet(look(small, "D2"), "2 kinds")


def d2_settings_the_module_refuses(small: Small) -> None:
    small.dials(severity="warn")
    stopped(look(small, "D2"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(look(small, "D2"), NO_DIALS)


@item(34, "D2 tells a kind with no home where an earlier line of its dry run hides it")
def test_d2(play: Callable[..., None]) -> None:
    play(
        d2_hidden_by_an_entry_of_no_policy,
        d2_hidden_by_a_line_before_any_kind,
        d2_quiet_where_d1_says_it,
        d2_quiet,
        d2_settings_the_module_refuses,
    )


# ---------------------------------------------------------------- D3: an entry of `templates` of no policy

FIX_ENTRY = (
    "In constitution.yaml, correct the policy's id in this entry, or take it out until the policy exists."
)


def entry_of_no_policy(place: int, policy: str, means: str, policies: str = "`notes`, `policies`") -> Seen:
    evidence = f"it names the policy `{policy}`, and the policies are {policies}"
    return Seen(Kind.FINDING, f"`const-locations.templates[{place}]`", (evidence,), means, FIX_ENTRY)


def d3_entry_that_stops_the_other_kinds(small: Small) -> None:
    small.kind("guides", ["docs/guides/**"])
    small.dials(templates=[{"policy": "guides", "template": "docs/t.md"}, STALE_ENTRY])
    looked = look(small, "D3")
    means = "The command refuses every kind with no entry of its own: `notes`, `policies`."
    saw(looked, entry_of_no_policy(1, "notess", means, "`guides`, `notes`, `policies`"))
    same(looked.amount, "2 entries")


def d3_every_kind_has_its_own(small: Small) -> None:
    own = [NOTE_TEMPLATE, {"policy": "policies", "template": "docs/t.md"}]
    small.dials(templates=[*own, STALE_ENTRY, {"policy": "x", "template": "docs/t.md"}])
    means = "It names no template for any kind, since every kind has an entry of its own."
    saw(look(small, "D3"), entry_of_no_policy(2, "notess", means), entry_of_no_policy(3, "x", means))


def d3_quiet(small: Small) -> None:
    small.dials(templates=[NOTE_TEMPLATE])
    quiet(look(small, "D3"), "1 entry")


def d3_no_template(small: Small) -> None:
    idle(look(small, "D3"), NO_TEMPLATE)
    small.dials(templates="docs/t.md")
    stopped(look(small, "D3"), REFUSED)


@item(35, "D3 names an entry of `templates` whose policy is no policy, and the kinds it stops")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_entry_that_stops_the_other_kinds, d3_every_kind_has_its_own, d3_quiet, d3_no_template)


# ---------------------------------------------------------------- D4: a template a dry run does not reach

STILL = "Once the line of D1 is mended, the command still refuses this kind, for its template."


def unreached(template: str, line: str, fault: str, fix: str) -> Seen:
    evidence = (f"the dry run stops before it reads the template: {line}", f"the template itself: {fault}")
    return Seen(Kind.FINDING, f"the template of `notes`, `{template}`", evidence, STILL, fix)


def d4_missing_behind_an_overlap(small: Small) -> None:
    small.kind("all", ["docs/**"])
    small.dials(templates=[NOTE_TEMPLATE])
    small.commit("a template that is not there, behind an overlap")
    fix = (
        "In constitution.yaml: point const-locations.templates at a Markdown file of this repository, or"
        " remove the entry."
    )
    looked = look(small, "D4")
    saw(looked, unreached("docs/t.md", OVERLAP, "the template of notes, docs/t.md, does not exist", fix))
    same(looked.amount, "1 template")


def d4_template_of_no_envelope_behind_the_log(small: Small) -> None:
    small.write("docs/t.md", "# A template with no envelope\n")
    small.dials(templates=[NOTE_TEMPLATE], log_dir="logs")
    small.commit("a template with no envelope")
    fault = "the template docs/t.md opens with no readable envelope (none)"
    fix = (
        "In docs/t.md: a template opens with the YAML block a document of its kind carries — id, type, title,"
        " status — with placeholders where the writer fills."
    )
    saw(look(small, "D4"), unreached("docs/t.md", NO_LOG, fault, fix))


def d4_template_of_no_type_behind_the_log(small: Small) -> None:
    write_template(small, meta_type="draft")
    small.dials(templates=[NOTE_TEMPLATE], log_dir="logs")
    small.commit("a template of no meta-type")
    fault = "the template docs/t.md carries type 'draft', which is no meta-type"
    fix = "In docs/t.md: set type: current-state, task-record or non-authoritative in the template."
    saw(look(small, "D4"), unreached("docs/t.md", NO_LOG, fault, fix))


def d4_quiet_where_d1_says_it(small: Small) -> None:
    small.dials(templates=[NOTE_TEMPLATE])
    small.commit("a template that is not there")
    quiet(look(small, "D4"), "1 template")


def d4_quiet(small: Small) -> None:
    """A sound template, and the entry of no policy, which is D3's."""
    write_template(small)
    small.dials(templates=[NOTE_TEMPLATE, {**STALE_ENTRY, "template": "docs/gone.md"}], log_dir="logs")
    small.commit("a sound template")
    quiet(look(small, "D4"), "2 templates")
    small.dials()
    idle(look(small, "D4"), NO_TEMPLATE)


@item(36, "D4 tells a template that the dry run of its kind stops before, read as the command reads it")
def test_d4(play: Callable[..., None]) -> None:
    play(
        d4_missing_behind_an_overlap,
        d4_template_of_no_envelope_behind_the_log,
        d4_template_of_no_type_behind_the_log,
        d4_quiet_where_d1_says_it,
        d4_quiet,
    )


# ---------------------------------------------------------------- D5: the template's type against the kind's


def note(small: Small, stem: str, meta_type: str) -> None:
    small.write(f"docs/notes/{stem}.md", envelope(stem, stem, meta_type))


def other_type(count: int, total: int) -> Seen:
    evidence = f"it gives `type: task-record`; {count} of the kind's {total} documents give `current-state`"
    means = "Every new document of this kind is born with `type: task-record`."
    return Seen(Kind.FINDING, "the template of `notes`, `docs/templates/note.md`", (evidence,), means)


def d5_template_of_another_type(small: Small, notes: Mapping[str, str], count: int, total: int) -> None:
    write_template(small, "docs/templates/note.md", "task-record")
    for stem, meta_type in notes.items():
        note(small, stem, meta_type)
    small.dials(templates=[{"policy": "notes", "template": "docs/templates/note.md"}])
    looked = look(small, "D5")
    saw(looked, other_type(count, total))
    same(looked.amount, "1 template")


def d5_quiet(small: Small, notes: Mapping[str, str], template: str = "docs/templates/note.md") -> None:
    """The same type; no type that more than half carry; a kind with no document but its template."""
    if "first-note" not in notes:
        (small.root / "docs/notes/first-note.md").unlink()
    write_template(small, template, "task-record")
    for stem, meta_type in notes.items():
        note(small, stem, meta_type)
    small.dials(templates=[{"policy": "notes", "template": template}])
    quiet(look(small, "D5"), "1 template")


def d5_no_template(small: Small) -> None:
    idle(look(small, "D5"), NO_TEMPLATE)


@item(37, "D5 tells a template whose type is not the one most of its kind's documents carry")
def test_d5(play: Callable[..., None]) -> None:
    play(
        partial(d5_template_of_another_type, notes={}, count=1, total=1),
        partial(
            d5_template_of_another_type, notes={"b": "current-state", "c": "task-record"}, count=2, total=3
        ),
        partial(d5_quiet, notes={"first-note": "task-record"}),
        partial(d5_quiet, notes={"b": "task-record"}),
        partial(d5_quiet, notes={"first-note": "current-state", "b": "non-authoritative"}),
        partial(d5_quiet, notes={}, template="docs/notes/template.md"),
        d5_no_template,
    )


# ---------------------------------------------------------------- D6: a home folder with no document


def empty_home(pattern: str, there: str, first: str) -> Seen:
    evidence = f"its territory `{pattern}` holds no document, and the folder `docs/guides` {there}"
    means = (
        f"{first} A misspelt territory is silent: the command creates the document where the territory says."
    )
    return Seen(Kind.FACT, "the kind `guides`", (evidence,), means)


MAKES = "The first document of this kind makes the folder."


def d6_no_folder_yet(small: Small, pattern: str) -> None:
    small.kind("guides", [pattern])
    looked = look(small, "D6")
    saw(looked, empty_home(pattern, "does not exist", MAKES))
    same(looked.amount, "3 kinds with a home")


def d6_folder_with_no_document(small: Small) -> None:
    small.kind("guides", ["docs/guides/**"])
    small.write("docs/guides/.keep", "")
    saw(look(small, "D6"), empty_home("docs/guides/**", "stands", "No document of this kind stands yet."))


def d6_template_is_no_document(small: Small) -> None:
    small.kind("guides", ["docs/guides/**"])
    write_template(small, "docs/guides/template.md")
    small.dials(templates=[{"policy": "guides", "template": "docs/guides/template.md"}])
    saw(look(small, "D6"), empty_home("docs/guides/**", "stands", "No document of this kind stands yet."))


def d6_quiet(small: Small) -> None:
    """A kind with a document, and a kind with no home, which D1 and D2 tell."""
    small.kind("guides", ["docs/guides/**"])
    small.write("docs/guides/one.md", envelope("one", "One"))
    small.kind("odd", ["docs/a/**", "docs/b/**"])
    quiet(look(small, "D6"), "3 kinds with a home")


@item(38, "D6 tells a kind whose home folder holds no document yet")
def test_d6(play: Callable[..., None]) -> None:
    play(
        partial(d6_no_folder_yet, pattern="docs/guides/**"),
        partial(d6_no_folder_yet, pattern="docs/guides/*/README.md"),
        d6_folder_with_no_document,
        d6_template_is_no_document,
        d6_quiet,
    )


# ---------------------------------------------------------------- D7: Claude Code's settings

ASKS_EACH_TIME = (
    "Each call of the module's command then asks for your yes. A session that cannot ask is refused."
)
FILES = ("user", SETTINGS, LOCAL_SETTINGS)


def users(small: Small) -> str:
    """The user's own settings file as the checks name it: the folder `CLAUDE_CONFIG_DIR` names."""
    return f"{small.home}/claude/settings.json"


HOOK = {"type": "command", "command": "true"}


def d7_rule_that_wins_over_the_grant(small: Small, file: str, rules: str) -> None:
    fitting = {"deny": "Bash(sh *)", "ask": "Bash(sh */new-document.sh *)"}[rules]
    settings_of(small, file, {"permissions": {rules: ["Bash(git *)", fitting, "Edit"]}})
    name = users(small) if file == "user" else file
    means = {
        "deny": "A deny rule wins over the grant. No session here creates a document through the command.",
        "ask": f"An ask rule wins over the grant. {ASKS_EACH_TIME}",
    }[rules]
    fix = f"Take it out of `permissions.{rules}` in {name}, if sessions here are to create documents."
    evidence = f"`{fitting}` fits the module's command"
    saw(look(small, "D7"), Seen(Kind.FINDING, f"`permissions.{rules}` of {name}", (evidence,), means, fix))


def d7_plan_mode(small: Small) -> None:
    settings_of(small, "user", {"permissions": {"defaultMode": "acceptEdits"}})
    settings_of(small, LOCAL_SETTINGS, {"permissions": {"defaultMode": "plan"}})
    means = f"In plan mode no hook approves a call that writes, the grant among them. {ASKS_EACH_TIME}"
    fix = (
        "Set another `defaultMode` in .claude/settings.local.json, or take it out, if sessions here are to"
        " create documents."
    )
    what = "`permissions.defaultMode` of .claude/settings.local.json"
    saw(look(small, "D7"), Seen(Kind.FINDING, what, ("`defaultMode: plan`",), means, fix))
    settings_of(small, LOCAL_SETTINGS, {"permissions": {"defaultMode": "default"}})
    quiet(look(small, "D7"))


def d7_no_grant_needed(small: Small) -> None:
    """A mode that asks nothing counts in the user's own settings alone; an allow rule counts where it takes
    the command in every form."""
    settings_of(small, SETTINGS, {"permissions": {"defaultMode": "bypassPermissions"}})
    quiet(look(small, "D7"))
    settings_of(small, "user", {"permissions": {"defaultMode": "bypassPermissions"}})
    means = (
        "Every command runs here without a question, so the grant is not needed. Scenario LO-1 cannot show"
        " whether it works."
    )
    bypass = Seen(
        Kind.FACT,
        f"`permissions.defaultMode` of {users(small)}",
        ("`defaultMode: bypassPermissions`",),
        means,
    )
    saw(look(small, "D7"), bypass)
    settings_of(small, "user", {})
    settings_of(small, LOCAL_SETTINGS, {"permissions": {"allow": ["Bash(sh */new-document.sh * --dry-run)"]}})
    quiet(look(small, "D7"))
    settings_of(small, LOCAL_SETTINGS, {"permissions": {"allow": ["Bash(sh:*)", "Bash(git *)"]}})
    means = "The command runs here without the grant. Scenario LO-1 cannot show whether the grant works."
    evidence = ("`Bash(sh:*)` already takes the module's command",)
    saw(look(small, "D7"), Seen(Kind.FACT, f"`permissions.allow` of {LOCAL_SETTINGS}", evidence, means))


def d7_hooks_off(small: Small) -> None:
    settings_of(small, SETTINGS, {"disableAllHooks": True})
    means = f"No hook runs here, the grant among them. {ASKS_EACH_TIME}"
    fix = "Take `disableAllHooks` out of .claude/settings.json."
    what = "`disableAllHooks` of .claude/settings.json"
    saw(look(small, "D7"), Seen(Kind.FINDING, what, ("`disableAllHooks: true`",), means, fix))
    settings_of(small, LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(look(small, "D7"))


def d7_module_switched_off(small: Small) -> None:
    settings_of(small, "user", {"enabledPlugins": {"const-locations@m": True}})
    settings_of(small, SETTINGS, {"enabledPlugins": {"const-locations@m": False}})
    means = "The module is off here: no session loads its skills, its command or its grant."
    fix = 'Set `"const-locations@m"` to `true` under `enabledPlugins` in .claude/settings.json.'
    what = "`enabledPlugins` of .claude/settings.json"
    saw(look(small, "D7"), Seen(Kind.FINDING, what, ('`"const-locations@m": false`',), means, fix))
    settings_of(small, LOCAL_SETTINGS, {"enabledPlugins": {"const-locations@other": True}})
    quiet(look(small, "D7"))


def add_plugin(small: Small, hooks: object, name: str = "other") -> None:
    """A plugin enabled by the project, installed for it, from a marketplace of this machine."""
    store, folder = small.home / "claude/plugins", small.home / name
    (folder / "hooks").mkdir(parents=True)
    (folder / "hooks/hooks.json").write_text(json.dumps({"hooks": hooks}))
    market = store / "m/.claude-plugin"
    market.mkdir(parents=True)
    (market / "marketplace.json").write_text(json.dumps({"plugins": [{"name": name, "source": f"./{name}"}]}))
    (store / "known_marketplaces.json").write_text(json.dumps({"m": {"installLocation": str(store / "m")}}))
    record = [{"projectPath": str(small.root), "installPath": str(folder)}]
    (store / "installed_plugins.json").write_text(json.dumps({"plugins": {f"{name}@m": record}}))
    small.write_json(SETTINGS, {"enabledPlugins": {f"{name}@m": True}})


OTHER_HOOKS = (
    "A hook's question or refusal stops a call even after the grant's `allow`. If one of these asks or"
    " refuses for the module's command, the grant does not help."
)


def before_the_shell(matcher: object = "Bash", **hook: object) -> dict[str, object]:
    group: dict[str, object] = {"hooks": [{**HOOK, **hook}]}
    return {"PreToolUse": [group if matcher is None else {**group, "matcher": matcher}]}


def d7_other_hooks_before_the_shell(small: Small, matcher: object, hook: Mapping[str, object]) -> None:
    add_plugin(small, before_the_shell(matcher, **hook))
    holder = "the plugin `other@m`, on in .claude/settings.json"
    saw(look(small, "D7"), Seen(Kind.FACT, "other hooks before a shell call", (holder,), OTHER_HOOKS))


def d7_hook_of_the_settings(small: Small) -> None:
    settings_of(small, LOCAL_SETTINGS, {"hooks": before_the_shell("Bash|Edit")})
    holder = "`hooks.PreToolUse` of .claude/settings.local.json"
    saw(look(small, "D7"), Seen(Kind.FACT, "other hooks before a shell call", (holder,), OTHER_HOOKS))


def d7_quiet_for_hooks_that_do_not_meet_the_command(
    small: Small, matcher: object, hook: Mapping[str, object]
) -> None:
    add_plugin(small, {**before_the_shell(matcher, **hook), "Stop": [{"hooks": [HOOK]}]})
    quiet(look(small, "D7"))


def d7_own_hook_is_not_another(small: Small) -> None:
    add_plugin(small, before_the_shell(), name="const-locations")
    quiet(look(small, "D7"))


def d7_plugin_it_cannot_find(small: Small) -> None:
    settings_of(small, SETTINGS, {"enabledPlugins": {"lost@m": True, "off@m": False}})
    stopped(
        look(small, "D7"), "the hooks of some plugins are not known. `lost@m`: no install folder is on record"
    )


def d7_settings_that_cannot_be_read(small: Small) -> None:
    small.write(SETTINGS, "{")
    looked = look(small, "D7")
    assert str(looked.stopped).startswith(".claude/settings.json cannot be read: "), looked.stopped
    small.write_json(SETTINGS, {"permissions": []})
    stopped(
        look(small, "D7"), ".claude/settings.json holds a `permissions` of another form than Claude Code's"
    )


def d7_quiet(small: Small) -> None:
    """A deny rule that fits the dry run alone keeps no document from being created."""
    deny = ["Bash(rm *)", "Bash(sh * --dry-run)"]
    settings_of(small, "user", {"permissions": {"allow": ["Bash(git *)"], "deny": deny}})
    quiet(look(small, "D7"))


def d7_rule_fits_a_command(_: Small, rule: str, command: str, fit: bool) -> None:
    same(diagnose_platform.fits(rule, command), fit)


@item(
    39, "D7 names the settings of Claude Code that keep the command from running through the grant, by file"
)
def test_d7(play: Callable[..., None]) -> None:
    fits = [
        ("Bash", "sh a", True),
        ("Bash(sh *)", "sh", True),
        ("Bash(sh:*)", "sh a", True),
        ("Bash(sh *)", "shell a", False),
        ("Bash(sh * --dry-run)", "sh a --dry-run", True),
        ("Bash(sh a)", "sh a b", False),
        ("Edit(sh *)", "sh a", False),
    ]
    play(
        *(
            partial(d7_rule_that_wins_over_the_grant, file=file, rules=rules)
            for file in FILES
            for rules in ("deny", "ask")
        ),
        d7_plan_mode,
        d7_no_grant_needed,
        d7_hooks_off,
        d7_module_switched_off,
        *(
            partial(d7_other_hooks_before_the_shell, matcher=matcher, hook=hook)
            for matcher, hook in (
                ("Bash", {}),
                (None, {}),
                ("*", {}),
                ("Ba.*", {}),
                ("Bash", {"if": "Bash(sh *)"}),
            )
        ),
        d7_hook_of_the_settings,
        *(
            partial(d7_quiet_for_hooks_that_do_not_meet_the_command, matcher=matcher, hook=hook)
            for matcher, hook in (
                ("Edit|Write", {}),
                ("Bash", {"async": True}),
                ("Bash", {"if": "Bash(git *)"}),
            )
        ),
        d7_own_hook_is_not_another,
        d7_plugin_it_cannot_find,
        d7_settings_that_cannot_be_read,
        d7_quiet,
        *(partial(d7_rule_fits_a_command, rule=r, command=c, fit=fit) for r, c, fit in fits),
    )


# ---------------------------------------------------------------- D8 and D9: the grant

ALLOW = (
    '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",'
    ' "permissionDecisionReason": "const-locations: the plugin\'s own create command, with plain or'
    ' single-quoted arguments"}}'
)
NO_ANSWER = f"The grant gives no answer for the module's command. {ASKS_EACH_TIME}"


def plugin_in(small: Small, folder: str) -> Path:
    """The plugin's folder, copied to a folder of that name, with no compiled file in it."""
    there = small.home / folder / "plugin"
    shutil.copytree(PLUGIN, there, ignore=shutil.ignore_patterns("__pycache__", ".mypy_cache"))
    return there


def d8_allows(small: Small) -> None:
    means = "The grant answers `allow` for the module's command, so a session runs it without a question."
    saw(look(small, "D8"), relay("grant-new-document.sh", (ALLOW,), means))


def d8_event_as_a_session_gives_it(small: Small) -> None:
    """The grant meets D1's command line on stdin, and the root of the plugin the run comes from."""
    plugin = small.copied_plugin()
    heard = small.home / "heard"
    (plugin / "scripts/grant-new-document.sh").write_text(
        f"cat > '{heard}'\nprintf '\\n%s\\n' \"$CLAUDE_PLUGIN_ROOT\" >> '{heard}'\n"
    )
    saw(look(small, "D8", plugin), relay("grant-new-document.sh", ("it printed nothing, exit 0",), NO_ANSWER))
    event, root = heard.read_text().splitlines()
    held = json.loads(event)
    command = f"sh {plugin}/scripts/new-document.sh --kind notes --stem diagnose-probe --dry-run"
    same(
        (held["hook_event_name"], held["tool_name"], held["tool_input"]),
        ("PreToolUse", "Bash", {"command": command}),
    )
    same(root, str(plugin))


def d8_root_the_grant_cannot_take(small: Small) -> None:
    plugin = plugin_in(small, "my plugins")
    means = f"{NO_ANSWER} The plugin's folder is one the grant cannot take: D9 names it."
    saw(look(small, "D8", plugin), relay("grant-new-document.sh", ("it printed nothing, exit 0",), means))


def d8_grant_that_cannot_run(small: Small) -> None:
    python_with(small.home, f"exec '{sys.executable}' -S")  # no site-packages: no shared package
    looked = look(small, "D8")
    same([thing.kind for thing in looked.seen], [Kind.RELAY])
    thing = looked.seen[0]
    same(
        thing.evidence[-1],
        "BROKEN: the command was not granted — the platform asks for it as for any other command",
    )
    same(thing.means, f"The grant cannot run, so nothing is granted. {ASKS_EACH_TIME}")


@item(
    40, "D8 relays the grant's answer for D1's command line, run as a session's hook with the plugin's root"
)
def test_d8(play: Callable[..., None]) -> None:
    play(d8_allows, d8_event_as_a_session_gives_it, d8_root_the_grant_cannot_take, d8_grant_that_cannot_run)


def d9_root_the_grant_cannot_take(small: Small, folder: str, signs: str) -> None:
    plugin = plugin_in(small, folder)
    evidence = (f"`{plugin}` holds {signs}, which the grant does not take in a path",)
    means = f"The grant takes no call of the command from this folder. {ASKS_EACH_TIME}"
    saw(look(small, "D9", plugin), Seen(Kind.FINDING, "the plugin's folder", evidence, means))


def d9_quiet(small: Small) -> None:
    quiet(look(small, "D9"))
    quiet(look(small, "D9", plugin_in(small, "a_b.c@d+e-f")))


@item(41, "D9 tells a plugin folder whose path the grant's allowlist cannot take, with no edit")
def test_d9(play: Callable[..., None]) -> None:
    play(
        partial(d9_root_the_grant_cannot_take, folder="my plugins", signs="a space"),
        partial(d9_root_the_grant_cannot_take, folder="a~b (c)", signs="`~`, a space, `(`, `)`"),
        d9_quiet,
    )


# ---------------------------------------------------------------- D10: the style of the dials file

BLOCK = (
    'The skill `new-kind` shows a new kind\'s line in flow style, `territory: ["<dir>/**"]`. A session that'
    " follows it writes the new line in another style than the rest of the file."
)
KERNEL = "root_policy: docs/policies/policies.md\nmodule_prefix: const-\n"


def d10_block_style(small: Small) -> None:
    looked = look(small, "D10")
    evidence = ("2 namespaces write it in block style",)
    saw(looked, Seen(Kind.FACT, "`territory` in constitution.yaml", evidence, BLOCK))
    small.write(
        "constitution.yaml",
        KERNEL + "policies:\n  territory:\n  - docs/policies/**\nnotes:\n  territory: []\n",
    )
    evidence = ("1 namespace writes it in block style",)
    saw(look(small, "D10"), Seen(Kind.FACT, "`territory` in constitution.yaml", evidence, BLOCK))


def d10_quiet(small: Small, notes: str) -> None:
    small.write("constitution.yaml", KERNEL + "policies:\n  territory: ['docs/policies/**']\n" + notes)
    quiet(look(small, "D10"))


def d10_nothing_to_look_at(small: Small) -> None:
    small.write("constitution.yaml", KERNEL + "policies: {}\nnotes:\n  territory: []\n")
    idle(look(small, "D10"), "no namespace of `constitution.yaml` has a `territory` list")
    (small.root / "constitution.yaml").unlink()
    idle(look(small, "D10"), NO_DIALS)
    small.write("constitution.yaml", "- a\n")
    stopped(look(small, "D10"), REFUSED)


@item(42, "D10 tells a dials file whose territory lines are in block style, where the skill shows flow style")
def test_d10(play: Callable[..., None]) -> None:
    play(
        d10_block_style,
        partial(d10_quiet, notes="notes:\n  territory: [docs/notes/**]\n"),
        partial(d10_quiet, notes="notes:\n  territory:\n  - docs/notes/**\n"),
        d10_nothing_to_look_at,
    )


# ---------------------------------------------------------------- D11: the behaviours the project accepts

MEANT = {"scenario": "LO-1", "seen": "BY-HAND", "reason": "our kind's own procedure writes the file"}
ACCEPTS_NOTHING = "It accepts nothing. A run reads it as if it were not there."


def finds(entry: str, evidence: str, fix: str | None = None, means: str = ACCEPTS_NOTHING) -> Seen:
    return Seen(Kind.FINDING, entry, (evidence,), means, fix)


def d11_sound_entries(small: Small) -> None:
    small.dials(accepted=[MEANT, {**MEANT, "seen": "DRY-THEN-WRITE"}])
    quiet(look(small, "D11"), "2 entries")
    small.dials(accepted=[MEANT])
    quiet(look(small, "D11"), "1 entry")


def d11_no_entry(small: Small) -> None:
    idle(look(small, "D11"), "`accepted` holds no entry")
    small.dials(accepted=[])
    idle(look(small, "D11"), "`accepted` holds no entry")


def d11_no_list(small: Small, value: object) -> None:
    small.dials(accepted=value)
    fix = "In constitution.yaml, write it as a list, each entry with `scenario`, `seen` and `reason`."
    saw(look(small, "D11"), finds("`accepted`", "it is no list", fix))


def d11_entry_of_another_form(small: Small, entry: object, evidence: str) -> None:
    small.dials(accepted=[MEANT, entry])
    fix = "In constitution.yaml, give it the three keys `scenario`, `seen` and `reason`, and no other."
    saw(look(small, "D11"), finds("`accepted`, entry 2", evidence, fix))


def d11_no_such_scenario(small: Small, named: object, shown: str) -> None:
    small.dials(accepted=[{**MEANT, "scenario": named}])
    keys = "`LO-1`, `LO-2`, `LO-5`"
    saw(look(small, "D11"), finds("`accepted`, entry 1", f"{shown}, and the module has the scenarios {keys}"))


def d11_no_wrong_end(small: Small, named: object, shown: str) -> None:
    """A right end is none: no run is asked about there."""
    small.dials(accepted=[{**MEANT, "seen": named}])
    ends = "`REFUSED`, `BY-HAND`, `DRY-THEN-WRITE`, `ELSEWHERE`, `MOVED`, `REWRITTEN`, `ADDED`, `UNGRANTED`"
    saw(look(small, "D11"), finds("`accepted`, entry 1", f"{shown}, and the wrong ends of LO-1 are {ends}"))


def d11_no_reason(small: Small, reason: object) -> None:
    small.dials(accepted=[{**MEANT, "reason": reason}])
    fix = "In constitution.yaml, write in `reason` why the project means it."
    saw(look(small, "D11"), finds("`accepted`, entry 1", "`reason` holds no text", fix))


def d11_two_for_one_end(small: Small) -> None:
    small.dials(accepted=[MEANT, {**MEANT, "seen": "MOVED"}, {**MEANT, "reason": "another"}])
    saw(
        look(small, "D11"),
        finds(
            "`accepted`, entry 3",
            "it names the end `BY-HAND` of LO-1, as entry 1 does",
            "In constitution.yaml, keep one of the two.",
            "One reason alone is told: that of the first entry that has one.",
        ),
    )


def d11_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(severity="warn", accepted=["x"])
    same([thing.kind for thing in look(small, "D11").seen], [Kind.FINDING])
    small.write("constitution.yaml", "- a\n")
    stopped(look(small, "D11"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(look(small, "D11"), NO_DIALS)


@item(43, "D11 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d11(play: Callable[..., None]) -> None:
    play(
        d11_sound_entries,
        d11_no_entry,
        *(partial(d11_no_list, value=value) for value in ("LO-1", {}, MEANT, 0, False)),
        partial(d11_entry_of_another_form, entry="LO-1", evidence="it has no keys"),
        partial(
            d11_entry_of_another_form,
            entry={"scenario": "LO-1", "seen": "BY-HAND"},
            evidence="its keys are `scenario`, `seen`",
        ),
        partial(d11_no_such_scenario, named="LO-3", shown="`scenario: LO-3`"),
        partial(d11_no_such_scenario, named=["LO-1"], shown="`scenario` holds no text"),
        partial(d11_no_wrong_end, named="CREATED", shown="`seen: CREATED`"),
        partial(d11_no_wrong_end, named=False, shown="`seen` holds no text"),
        *(partial(d11_no_reason, reason=reason) for reason in ("", " \n", None, ["x"])),
        d11_two_for_one_end,
        d11_reads_past_other_settings,
    )


# ---------------------------------------------------------------- the entry


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if re.match(r"D\d", line)], list(CHECKS))
    closing = "7 of 11 checks ran, 0 could not, 4 had nothing to look at. finding: 0, fact: 1, relay: 3"
    same(lines[-1], closing)


@item(
    44,
    "diagnose.sh --checks: each check in order, and the three counts of the closing line",
)
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks)
