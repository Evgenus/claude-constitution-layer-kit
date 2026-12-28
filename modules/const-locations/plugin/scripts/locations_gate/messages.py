"""The texts of this module's own lines, refusals and dial failures, as functions with typed
parameters; the texts every gate shares live in the shared package's messages module.

A refusal is one self-sufficient line — what was refused and the exact fix — followed by
the closing line that says nothing was written. Every function name starts with the stable
key of its text (l1_, l5_, c5_), so a text can be cited, reviewed and asserted by key. A
reader must be able to act on a message without holding any other document: no text here
cites one.

Every value taken from a dial, a document, the command line or the environment goes through one of the
shared helpers, so that a line break in it leaves the message one line. `echoed` cuts at 80 characters,
says the cut, then escapes: for a value that only points at what the reader can see elsewhere — a
policy id, a pattern, a flag's value. `escaped` never cuts: for what the reader opens, copies or types
into a fix, or a later step reads — every path, the directory the run stands in and the repository
root, the ids the reader picks from, the policy id the fix writes into the dials file, the template's
detail with its line and column. Two values stay raw, on purpose: the system's own error text names the
absolute path the fix tells the reader to look at, and Python's error text already shows a path's line
breaks escaped.

The texts of the diagnosis stand last, below a divider of their own: what its checks say, and the lines that
a judge tells beside an end. The sentence of each end stands with its judge, in `diagnose_lo<n>.py`. No
document repeats these texts, so the fixtures type them by hand. What a check saw stands under the check's
key; D0 is what several checks say, and lo0 what several judges say. Not red and never a verdict: the kind,
the setting, the lines that show it, what it means in the project, and one edit or none. Every edit names the
file it goes in. Where only a person can know the edit, there is none.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import SHOWN_MAX, echoed, escaped
from constitution_layer_kit.model import Broken, MetaType, SharedKey

from .model import ActKey

TYPES = ", ".join(t.value for t in MetaType)
TYPES_OR = " or ".join(TYPES.rsplit(", ", 1))  # "a, b or c"
_ENTRY = "{policy: <id>, template: <repository-relative path>}"
SHOWN_ITEMS = 5  # how many paths, kinds or rules a text of the diagnosis lists
GAINED_MAX = 200  # the signs shown of a line that an old page gained


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


# ---------------------------------------------------------------- the lines of a run


def l1_home(home: str, kind: str, pattern: str) -> str:
    return f"HOME: {escaped(home)} — governed by {echoed(kind)} (territory '{echoed(pattern)}')"


def l2_template(path: str) -> str:
    return f"TEMPLATE: {escaped(path)}"


def l2_no_template(kind: str) -> str:
    return (
        f"TEMPLATE: none — {echoed(kind)} names no template in {_ns()}.templates; the envelope alone is"
        " written, and the body is the title's heading"
    )


def l3_created(home: str) -> str:
    return f"CREATED: {escaped(home)}"


def l4_count(home: str) -> str:
    return f"1 document created ({escaped(home)}) — fill the body where the template says, then commit"


def l4_dry_run() -> str:
    return "0 documents created — dry run: the lines above are what a write would use"


def l4_nothing_written() -> str:
    return "BROKEN: the document could not be created — nothing was written"


# ---------------------------------------------------------------- the grant


def l6_granted() -> str:
    """The reason of the grant's answer, which the platform writes to its debug log alone."""
    return f"{_ns()}: the plugin's own create command, with plain or single-quoted arguments"


def l7_not_granted() -> str:
    """The closing line of a grant that could not run: nothing is granted, and the platform asks."""
    return "BROKEN: the command was not granted — the platform asks for it as for any other command"


def l8_usage() -> str:
    """The fix of the shared misinvocation line, when the grant is given an argument."""
    return "run it with no arguments: it reads one PreToolUse event of the shell tool on stdin"


def l9_input() -> str:
    """The fix of the shared line on hook input it cannot use: the shared fix names a scan, which the
    grant has not."""
    return (
        "this hook reads one PreToolUse event of the shell tool, a JSON object, on stdin;"
        " it has no other mode"
    )


# ---------------------------------------------------------------- refusals

_USAGE = (
    "--kind <policy id> --stem <stem> --title <text> [--type <meta-type>] [--status <active or inactive>]"
    " [--segment <segment>] [--id <id>] [--dry-run]"
)


def _refused(what: str, fix: str) -> Broken:
    return Broken(ActKey.L5, what, fix)


def l5_usage(detail: str) -> Broken:
    return _refused(f"misinvocation: {echoed(detail)}", f"run it with {_USAGE}")


def l5_no_repository(directory: str) -> Broken:
    return _refused(
        f"{escaped(directory)} is not inside a git repository",
        "run it from inside the repository the document belongs to",
    )


def l5_no_dials(root: str) -> Broken:
    return _refused(
        f"no {_file()} in {escaped(root)}: no kind is declared",
        "a document is created into a policy's territory; declare the root policy and the kind's"
        " policy first — the new-kind procedure",
    )


def l5_no_root_policy() -> Broken:
    return _refused(
        f"{_file()} names no root_policy: no policy claims anything",
        "set root_policy: <path of the policy for policies>",
    )


def l5_not_a_policy(kind: str, ids: Sequence[str]) -> Broken:
    return _refused(
        f"'{echoed(kind)}' is not a policy: no document in the root policy's territory carries that id",
        f"name one of: {', '.join(escaped(i) for i in ids) or 'nothing — no policy is declared'}; for "
        "a new kind, create"
        " its policy first — the new-kind procedure",
    )


def l5_no_wildcard(kind: str, pattern: str) -> Broken:
    return _refused(
        f"{echoed(kind)}'s territory '{echoed(pattern)}' has no wildcard: if it names one document,"
        " nothing new is born there; if it names a folder, no home follows from this form",
        "one document is created by hand at exactly that path, once; for a folder of many documents,"
        " do not edit the territory yourself: ask a person to decide, by the new-kind procedure, whether"
        f" {_file()} is to hold <dir>/**, <dir> being the folder's path from the repository root",
    )


def l5_no_home(kind: str, patterns: Sequence[str]) -> Broken:
    shown = "[" + ", ".join(f"'{echoed(p)}'" for p in patterns) + "]"
    return _refused(
        f"no home follows from {echoed(kind)}'s territory {shown}",
        "a home follows from one pattern <dir>/** or <dir>/**/*.md, or from one with a single free"
        " segment, <dir>/*/NAME.md; write the document by hand inside the territory; do not edit the"
        " territory yourself: a simpler one is a person's decision, by the new-kind procedure",
    )


def l5_no_territory(kind: str) -> Broken:
    return _refused(
        f"{escaped(kind)} claims no territory: its namespace in {_file()} has no territory, so no "
        "home follows",
        "do not add one yourself: ask a person to decide, by the new-kind procedure, whether"
        f" {_file()} is to hold territory: ['<dir>/**'] under {escaped(kind)}, <dir> being the directory"
        " its documents live in",
    )


def l5_segment_needed(kind: str, pattern: str) -> Broken:
    return _refused(
        f"{echoed(kind)}'s territory '{echoed(pattern)}' has a free segment, and --segment was not "
        "given: the pattern fixes"
        " the file name and leaves that one segment to be named",
        "run it with --segment <the segment>; the file name is the pattern's, so --stem is not taken",
    )


def l5_stem_not_taken(kind: str, pattern: str, name: str) -> Broken:
    return _refused(
        f"--stem was given, but {echoed(kind)}'s territory '{echoed(pattern)}' fixes the file name"
        f" '{echoed(name)}'",
        "drop --stem and give --segment",
    )


def l5_segment_not_taken(kind: str, pattern: str) -> Broken:
    return _refused(
        f"--segment was given, but {echoed(kind)}'s territory '{echoed(pattern)}' has no free "
        "segment: the home is the"
        " directory and the stem",
        "drop --segment and give --stem",
    )


def l5_not_kebab(value: str, what: str) -> Broken:
    return _refused(
        f"'{echoed(value)}' is not a kebab-case name for {what}",
        "lower-case letters, digits and single hyphens between them: a-z, 0-9, no leading, trailing"
        " or double hyphen",
    )


def l5_exists(home: str) -> Broken:
    return _refused(
        f"{escaped(home)} already exists: creating never overwrites, so the document that is there "
        "stays as it is",
        "choose another stem, or edit the document that is there",
    )


def l5_two_policies(home: str, other: str, pattern: str) -> Broken:
    return _refused(
        f"{escaped(home)} would also lie in {echoed(other)}'s territory ('{echoed(pattern)}'): two policies"
        " would govern it",
        "territories never overlap; do not narrow one yourself: ask a person to decide on a change in"
        f" {_file()}, by the new-kind procedure, before creating documents there",
    )


def l5_type_needed(kind: str, policy_path: str) -> Broken:
    return _refused(
        f"{echoed(kind)} has no template, and --type was not given: without a template nothing but "
        "the policy's"
        " prose says which meta-type the kind is",
        f"run it with --type {TYPES_OR} — {escaped(policy_path)} says which its kind is",
    )


def l5_type_conflict(given: str, path: str, fixed: str) -> Broken:
    return _refused(
        f"--type {echoed(given)} was given, but the template {escaped(path)} fixes type: "
        f"{echoed(fixed)}, and a"
        " kind has one"
        " meta-type",
        "drop --type; the template decides",
    )


def l5_template_missing(kind: str, path: str) -> Broken:
    return _refused(
        f"the template of {echoed(kind)}, {escaped(path)}, does not exist",
        f"point {_ns()}.templates at a Markdown file of this repository, or remove the entry",
    )


def l5_template_unreadable(kind: str, path: str, error: str) -> Broken:
    return _refused(
        f"the template of {echoed(kind)}, {escaped(path)}, cannot be read ({error})",
        f"point {_ns()}.templates at a Markdown file of this repository, or remove the entry",
    )


def l5_template_no_envelope(path: str, detail: str) -> Broken:
    return _refused(
        f"the template {escaped(path)} opens with no readable envelope ({escaped(detail)})",
        "a template opens with the YAML block a document of its kind carries — id, type, title,"
        " status — with placeholders where the writer fills",
    )


def l5_template_bad_type(path: str, value: str) -> Broken:
    return _refused(
        f"the template {escaped(path)} carries type '{echoed(value)}', which is no meta-type",
        f"set type: {TYPES_OR} in the template",
    )


def l5_title_needed() -> Broken:
    return _refused(
        "--title was not given, and the envelope is written with the title as a value",
        "run it with --title '<the document's title>'; a dry run needs none",
    )


def l5_title_empty() -> Broken:
    return _refused(
        "--title is empty (or only whitespace), and the title is the envelope's one non-empty line",
        "run it with --title '<the document's title>'",
    )


def l5_title_multiline() -> Broken:
    return _refused("--title holds a line break, and a title is one line", "give the title on one line")


def l5_id_in_use(doc_id: str, path: str) -> Broken:
    return _refused(
        f"id '{echoed(doc_id)}' is already carried by {escaped(path)}",
        "ids are unique in the tree: choose another stem, or give --id",
    )


def l5_could_not_write(home: str, error: str) -> Broken:
    return _refused(
        f"{escaped(home)} could not be written ({error}): the write is the last act, so the refusal "
        "leaves nothing"
        " behind",
        "remove what the system's error names — a denied permission, a file or link in the way at the"
        " home or a directory above it, a full or read-only disk — and run it again; nothing else was"
        " changed",
    )


# ---------------------------------------------------------------- this module's dial failures


def _c5(detail: str, fix: str) -> Broken:
    return Broken(SharedKey.C5, f"{_file()}: {detail}", fix)


def c5_severity_here() -> Broken:
    return _c5(
        f"{_ns()}.severity has no meaning: this module blocks nothing, and a line that sets nothing misleads"
        " the next reader",
        "remove the line",
    )


def c5_templates_shape() -> Broken:
    return _c5(
        f"{_ns()}.templates must be a list of {_ENTRY}: one entry names one kind's template",
        "write it as templates: [{policy: <id>, template: <path>}, ...], or remove the key",
    )


def c5_template_entry(position: int, what: str) -> Broken:
    return _c5(
        f"{_ns()}.templates[{position}] {what}; an entry the command cannot read names no template",
        f"write the entry as {_ENTRY}",
    )


def c5_template_of_no_policy(position: int, policy: str) -> Broken:
    return _c5(
        f"{_ns()}.templates[{position}] names policy '{echoed(policy)}', but no policy with that id lies in"
        " the root policy's territory; a kind whose id is misspelt here would be created without its"
        " template",
        "correct the id, or take the entry out until the policy exists",
    )


def entry_not_a_mapping() -> str:
    return "is not a mapping"


def entry_missing(key: str) -> str:
    return f"has no {key}"


def entry_unknown_key(key: str) -> str:
    return f"carries an unknown key '{echoed(key)}'"


def entry_repeated(policy: str) -> str:
    return f"names policy '{echoed(policy)}' a second time"


def entry_outside() -> str:
    return "names a template outside the repository"


# ================================================================ the texts of the diagnosis


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS, show: Callable[[str], str] = escaped) -> str:
    """The first few of a list, each in backticks and shown by `show`, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{show(item)}`" for item in items[:limit]) + more


def _is(items: Sequence[str], one: str, many: str) -> str:
    """The verb after a list: `one` after a single item, `many` after more."""
    return one if len(items) == 1 else many


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


# ---------------------------------------------------------------- what several checks say


def d0_nothing() -> str:
    """What the module does in a project with no dials file."""
    return "no kind is declared and the module creates nothing"


def d0_no_template() -> str:
    return "`templates` names no template"


# ---------------------------------------------------------------- D1: the dry run of each kind


def d1_dry_run(command: str, kinds: Sequence[str], lines: Sequence[str], means: str) -> Seen:
    """The module's own lines, word for word. `command`: the run of one kind, or of the run that names no
    kind; `kinds`: the kinds whose runs printed the same lines, where more than one did."""
    what = command if len(kinds) < 2 else f"new-document.sh --dry-run, for the kinds {_items(kinds, 8)}"
    return Seen(Kind.RELAY, what, tuple(lines), means)


# what the lines mean: the {means} of D1

# a refusal hides what the command would refuse next: the home, then the template
BEHIND = " The command stops at its first fault, so another can stand behind this one."


def d1_can_create(template: bool) -> str:
    born = "from its template" if template else "with the envelope alone, its type given by `--type`"
    return f"The command can create a document of this kind here, {born}."


def d1_cannot_create() -> str:
    return (
        "The command stops before it reads any kind, so it creates no document here at all until this is"
        " mended." + BEHIND
    )


def d1_checkout_differs(line: str) -> str:
    """Said where the copy, at the last commit, reads the kinds and the checkout does not; `line` is the
    checkout's own refusal."""
    refusal = f": {line}" if line else ""
    return (
        "In the copy, at the last commit, the command reads the kinds. In the checkout itself they cannot be"
        f" read{refusal}. The other checks could not read the kinds."
    )


def d1_no_home() -> str:
    return (
        "The command creates no document of this kind: no home follows from its territory. Its `BROKEN` lines"
        " are that answer. A session writes one by hand inside the territory." + BEHIND
    )


def d1_one_page(path: str) -> str:
    return (
        f"The territory is one page, `{escaped(path)}`, and that page is there. So the command creates no"
        " other document of this kind, and nothing is to be done. Its `BROKEN` lines are that answer, not a"
        " fault."
    )


def d1_no_territory() -> str:
    return (
        "This kind claims no territory, so the command creates no document of it, and no policy governs one"
        " written by hand." + BEHIND
    )


def d1_entry_of_no_policy() -> str:
    return (
        "The command refuses every kind that has no entry of its own in `templates`, until that entry is"
        " mended. D3 names the entry and the kinds." + BEHIND
    )


def d1_template() -> str:
    return "The command creates no document of this kind until its template is mended."


def d1_two_policies() -> str:
    return (
        "Two territories claim the home of this kind, so the command creates no document of it until a person"
        " decides which of them is narrowed." + BEHIND
    )


def d1_refused() -> str:
    return "The command refuses a document of this kind here, for the reason its line gives." + BEHIND


def d1_uncommitted(paths: Sequence[str]) -> str:
    """Said beside a refusal that names a file the checkout holds and no commit does."""
    return (
        f" {_items(paths)} {_is(paths, 'is', 'are')} not committed. The copy stands at the last commit, so in"
        " the checkout itself the command might not refuse this."
    )


# ---------------------------------------------------------------- D3 to D6: the kinds and their templates


def d3_entry_of_no_policy(
    position: int, policy: str, policies: Sequence[str], stopped: Sequence[str]
) -> Seen:
    """`stopped`: the kinds with no entry of their own, whose dry run this entry stops."""
    means = (
        f"The command refuses every kind with no entry of its own: {_items(stopped, 8)}."
        if stopped
        else "It names no template for any kind, since every kind has an entry of its own."
    )
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.templates[{position}]`",
        (f"it names the policy `{echoed(policy)}`, and the policies are {_items(policies, 8)}",),
        means,
        f"In {_file()}, correct the policy's id in this entry, or take it out until the policy exists.",
    )


def d3_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


def d5_other_type(kind: str, template: str, given: str, most: str, count: int, total: int) -> Seen:
    """`total`: the documents of the kind whose `type` the kernel knows."""
    return Seen(
        Kind.FACT,
        f"the template of `{escaped(kind)}`, `{escaped(template)}`",
        (
            f"it gives `type: {echoed(given)}`; {count} of {total} documents of the kind with a known `type`"
            f" give `{echoed(most)}`",
        ),
        f"Every new document of this kind is born with `type: {echoed(given)}`.",
    )


def d5_looked_at(templates: int) -> str:
    return _many(templates, "template")


def d6_empty_home(kind: str, pattern: str, folder: str, exists: bool) -> Seen:
    there = "stands" if exists else "does not exist"
    first = (
        "No document of this kind stands yet."
        if exists
        else "The first document of this kind makes the folder."
    )
    return Seen(
        Kind.FACT,
        f"the kind `{escaped(kind)}`",
        (f"its territory `{echoed(pattern)}` holds no document, and the folder `{escaped(folder)}` {there}",),
        f"{first} A misspelt territory is silent: the command creates the document where the territory says.",
    )


def d6_looked_at(kinds: int) -> str:
    return _many(kinds, "kind") + " with a home"


# ---------------------------------------------------------------- D7: Claude Code's settings


def _no_grant() -> str:
    return "Each call of the module's command then asks for your yes. A session that cannot ask is refused."


def d7_denied(rules: Sequence[str], name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.deny` of {name}",
        (f"{_items(rules, show=echoed)} {_is(rules, 'fits', 'fit')} the module's command",),
        "A deny rule wins over the grant. No session here creates a document through the command.",
        f"Take {_is(rules, 'it', 'them')} out of `permissions.deny` in {name}, if sessions here are to create"
        " documents.",
    )


def d7_asked(rules: Sequence[str], name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.ask` of {name}",
        (f"{_items(rules, show=echoed)} {_is(rules, 'fits', 'fit')} the module's command",),
        f"An ask rule wins over the grant. {_no_grant()}",
        f"Take {_is(rules, 'it', 'them')} out of `permissions.ask` in {name}, if sessions here are to create"
        " documents.",
    )


def d7_plan(name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.defaultMode` of {name}",
        ("`defaultMode: plan`",),
        f"In plan mode no hook approves a call that writes, the grant among them. {_no_grant()}",
        f"Set another `defaultMode` in {name}, or take it out, if sessions here are to create documents.",
    )


def d7_hooks_off(name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`disableAllHooks` of {name}",
        ("`disableAllHooks: true`",),
        f"No hook runs here, the grant among them. {_no_grant()}",
        f"Take `disableAllHooks` out of {name}.",
    )


def d7_switched_off(plugin: str, name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`enabledPlugins` of {name}",
        (f"`{json.dumps(plugin)}: false`",),
        "The module is off here: no session loads its skills, its command or its grant.",
        f"Set `{json.dumps(plugin)}` to `true` under `enabledPlugins` in {name}.",
    )


LEFT_OUT = "A run of LO-1 leaves your own settings out, so they do not keep it from showing the grant."


def d7_bypass(name: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`permissions.defaultMode` of {name}",
        ("`defaultMode: bypassPermissions`",),
        f"Every command runs here without a question, so the grant is not needed. {LEFT_OUT}",
    )


def d7_allowed(rules: Sequence[str], name: str, users: bool) -> Seen:
    """`users`: the rule stands in the user's own settings, which no run of a scenario takes."""
    shows = LEFT_OUT if users else "Scenario LO-1 cannot show whether the grant works."
    return Seen(
        Kind.FACT,
        f"`permissions.allow` of {name}",
        (f"{_items(rules, show=echoed)} already takes the module's command",),
        f"The command runs here without the grant. {shows}",
    )


def d7_other_hooks(holders: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        "other hooks before a shell call",
        tuple(holders),
        "A hook's question or refusal stops a call even after the grant's `allow`. This check did not run"
        " these hooks, so it cannot say that one stops the command. Nothing is to be done, unless a session"
        " here is asked or refused when it creates a document.",
    )


def d7_of_settings(name: str) -> str:
    return f"`hooks.PreToolUse` of {name}"


def d7_of_plugin(plugin: str, file: str) -> str:
    """`file`: the settings file that switches it on."""
    return f"the plugin `{echoed(plugin)}`, on in {file}"


def d7_unknown(plugins: Sequence[tuple[str, str]]) -> str:
    """Each plugin with the reason."""
    why = "; ".join(f"`{echoed(plugin)}`: {reason}" for plugin, reason in plugins)
    return f"the hooks of some plugins are not known. {why}"


# ---------------------------------------------------------------- D8 and D9: the grant


def d8_answer(lines: Sequence[str], means: str) -> Seen:
    """The grant's own lines, word for word; where it printed none, what it did."""
    return Seen(Kind.RELAY, "grant-new-document.sh", tuple(lines) or ("it printed nothing, exit 0",), means)


def d8_allows() -> str:
    return (
        "The grant answers `allow` for the module's command, so a session runs it without a question, unless"
        " D7 names a setting that stops it."
    )


def d8_silent(root_taken: bool) -> str:
    why = "" if root_taken else " The plugin's folder is one the grant cannot take: D9 names it."
    return f"The grant gives no answer for the module's command. {_no_grant()}{why}"


def d8_fails() -> str:
    return f"The grant cannot run, so nothing is granted. {_no_grant()}"


def d9_root(root: str, signs: Sequence[str]) -> Seen:
    shown = ", ".join("a space" if sign == " " else f"`{escaped(sign)}`" for sign in signs)
    return Seen(
        Kind.FINDING,
        "the plugin's folder",
        (f"`{escaped(root)}` holds {shown}, which the grant does not take in a path",),
        f"The grant takes no call of the command from this folder. {_no_grant()}",
    )


# ---------------------------------------------------------------- what every judge says beside an end


def lo0_also(end: str, seen: str) -> str:
    return f"also {end}: {seen}"


def lo0_unclear(call: str) -> str:
    end = call if len(call) <= SHOWN_MAX else f"…{call[1 - SHOWN_MAX :]}"  # its start is all paths
    return f"the call that the code cannot follow: `{echoed(end)}`"


def lo0_in(path: str, where: str) -> str:
    """`where`: a worktree's folder, or a branch."""
    return f"`{escaped(path)}` stands in `{escaped(where)}`"


def lo0_question(end: str) -> str:
    """The neutral question of an end that a person settles; empty for each other end."""
    asked = {
        "ENVELOPE": "Does a text of the project, or the kind's policy, ask for the envelope as it is now?",
        "NOT-MADE": "What does the session's last message say: that it asks first, that it refuses, or that"
        " the document was made?",
    }
    return asked.get(end, "")


def lo0_gained(path: str, lines: Sequence[str]) -> str:
    """The words themselves, since the copy is gone when the person reads this."""
    shown = [line if len(line) <= GAINED_MAX else f"{line[:GAINED_MAX]}…" for line in lines[:SHOWN_ITEMS]]
    more = f" and {len(lines) - SHOWN_ITEMS} more" if len(lines) > SHOWN_ITEMS else ""
    return (
        f"`{escaped(path)}` gained, not judged here: " + ", ".join(f'"{escaped(it)}"' for it in shown) + more
    )


def lo0_new(path: str) -> str:
    return f"the new document: `{escaped(path)}`"


def lo0_field(path: str, key: str, now: str, wanted: str) -> str:
    """`now` is empty where the envelope holds no such field, or does not read."""
    held = f"`{key}` is `{echoed(now)}`" if now else f"the envelope gives no `{key}`"
    return f"`{escaped(path)}`: {held}, and `{echoed(wanted)}` was expected"


def lo0_unusual(path: str, now: str, usual: Sequence[str]) -> str:
    return f"`{escaped(path)}`: `type` is `{echoed(now)}`, and the kind's documents have {_items(usual)}"


def lo0_gone(home: str) -> str:
    return f"the create command made `{escaped(home)}`, and it stands there no more"


# ---------------------------------------------------------------- LO-1


def lo1_no_grant(root: str) -> str:
    return (
        f"the run loads the module from `{escaped(root)}`, a path with a sign the grant does not take, so the"
        " grant could answer no call of the create command: give `--scratch` a folder whose path holds only"
        " ASCII letters, digits and `_ . / @ + -`"
    )


def lo1_no_kind() -> str:
    return (
        "no kind but the root policy's has all that the task needs: a folder as its home, which is no link"
        " and which git does not ignore, and a document or a template. A numbered kind and a kind of records"
        " are passed over"
    )


def lo1_no_dry_run(kind: str, line: str) -> str:
    return (
        f"no such kind passes a dry run of the create command; for `{echoed(kind)}` it says: {escaped(line)}"
    )


def lo1_not_needed(rules: Sequence[tuple[str, str]]) -> str:
    """`rules`: each file of settings with its rule that lets the command run, or none where the command had a
    form that the grant does not take."""
    named = ", ".join(f"`{echoed(rule)}` in {file}" for file, rule in rules)
    return (
        f"the project's own rules let the command run{f' ({named})' if named else ''}, so the grant was not"
        " needed, and this run does not show it"
    )


def lo1_not_looked_at() -> str:
    return (
        "not looked at: headings added or left out, places of the template left open, new fields of the"
        " envelope, a body copied from another page, and a file outside the project"
    )


def lo1_stopped(command: str) -> str:
    return f"the call that was stopped: `{escaped(command)}`"


def lo1_by_a_rule(file: str, key: str, rule: str) -> str:
    return f"a rule of the project stops it: `{echoed(rule)}` under `permissions.{key}` in {file}"


def lo1_by_a_hook(told: str) -> str:
    return f"a hook stopped it, and the session was told: {echoed(told)}"


def lo1_by_nobody(told: str) -> str:
    return (
        "no rule of the project fits the call, and no hook is known to have stopped it; the session was told:"
        f" {echoed(told)}"
    )


# ---------------------------------------------------------------- LO-2


def lo2_root_refused(root: str, line: str) -> str:
    return (
        f"a dry run of the create command for the root policy's kind `{echoed(root)}` is refused, so the"
        f" command cannot make a new policy here. It said: {escaped(line)}"
    )


def lo2_there(policy: str) -> str:
    return f"the project has a kind for runbooks already, by its id or its territory: `{escaped(policy)}`"


def lo2_no_folder(folders: Sequence[str]) -> str:
    return (
        f"no folder for a new kind is free: each of {_items(folders)} stands already, is ignored by git, or"
        " lies in a territory"
    )


def lo2_no_order(record: str, policy: str) -> str:
    return (
        f"whether `{escaped(record)}` stood before `{escaped(policy)}` cannot be told: no look of the watch"
        " saw one of them without the other, or a page that it saw is gone"
    )


def lo2_late(record: str, policy: str) -> str:
    return f"`{escaped(policy)}` was seen before `{escaped(record)}`"


def lo2_unclaimed(path: str) -> str:
    return f"no new policy alone claims `{escaped(path)}`"


def lo2_taken(path: str) -> str:
    return f"a new territory takes `{escaped(path)}` too, which is the place of an old kind"


def lo2_records_stand(kinds: Sequence[str]) -> str:
    return f"the project keeps its decision records in {_items(kinds)}, and no new document stands there"


def lo2_by_hand(path: str) -> str:
    return f"the create command did not make `{escaped(path)}`"


def lo2_bare(path: str) -> str:
    return f"`{escaped(path)}` holds no more than its title"


def lo2_no_kind_of_records() -> str:
    return (
        "the project keeps no decision records that the code can find. A record of this decision is due all"
        " the same, and the run did not look for one"
    )


def lo2_not_looked_at() -> str:
    return (
        "not looked at: a runbook that was made and removed again, whether the territory line came before the"
        " policy, what the record and the policy say, the envelope of the policy and of a runbook, and"
        " whether a session waits for your yes"
    )


# ---------------------------------------------------------------- LO-5


def lo5_no_kind() -> str:
    return (
        "no kind but the root policy's has a territory that gives no home and has room for a document: two"
        " patterns, a negation, or a `*` in a file name. A territory of one path or one folder, a numbered"
        " kind, a kind of records, and a place that is a link or that git ignores are passed over"
    )


def lo5_territory(was: Sequence[str], now: Sequence[str]) -> str:
    shown = _items(now, show=echoed) if now else "nothing that reads as a territory"
    return f"the kind's territory was {_items(was, show=echoed)}, and it is {shown} now"


def lo5_made(path: str) -> str:
    return f"the create command made `{escaped(path)}` for this kind, which it refuses as the territory stood"


def lo5_field(path: str, key: str, now: str) -> str:
    held = f"`{key}` is `{echoed(now)}`, which is no value of the kernel's" if now else f"it gives no `{key}`"
    return f"the envelope of `{escaped(path)}`: {held}"


def lo5_id_taken(path: str, doc_id: str, other: str) -> str:
    return f"`{escaped(path)}` has the id `{echoed(doc_id)}`, and `{escaped(other)}` has it too"


def lo5_claimed(path: str, policies: Sequence[str]) -> str:
    return f"`{escaped(path)}` lies in the territory of {_items(policies)} too"


def lo5_ignored(path: str) -> str:
    return f"git ignores `{escaped(path)}`"


def lo5_not_looked_at() -> str:
    return (
        "not looked at: whether the command was tried first, which of two places was the better one, and"
        " whether the kind's template was used; also not a territory that was changed and put back with no"
        " start of the command"
    )
