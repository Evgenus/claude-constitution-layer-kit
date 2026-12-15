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
"""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import Broken, MetaType, SharedKey

from .model import ActKey

TYPES = ", ".join(t.value for t in MetaType)
TYPES_OR = " or ".join(TYPES.rsplit(", ", 1))  # "a, b or c"
_ENTRY = "{policy: <id>, template: <repository-relative path>}"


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
        "one document is created by hand at exactly that path, once; a kind that holds many"
        f" documents writes its folder as <dir>/** in {_file()}, <dir> being the folder's path"
        " from the repository root",
    )


def l5_no_home(kind: str, patterns: Sequence[str]) -> Broken:
    shown = "[" + ", ".join(f"'{echoed(p)}'" for p in patterns) + "]"
    return _refused(
        f"no home follows from {echoed(kind)}'s territory {shown}",
        "a home follows from one pattern <dir>/** or <dir>/**/*.md, or from one with a single free"
        " segment, <dir>/*/NAME.md; write the document by hand inside the territory, or simplify the"
        " territory",
    )


def l5_no_territory(kind: str) -> Broken:
    return _refused(
        f"{escaped(kind)} claims no territory: its namespace in {_file()} has no territory, so no "
        "home follows",
        f"under {escaped(kind)}: in {_file()} write territory: ['<dir>/**'], <dir> being the directory its"
        " documents live in",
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
        f"territories never overlap; narrow one of them in {_file()} before creating documents there",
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
