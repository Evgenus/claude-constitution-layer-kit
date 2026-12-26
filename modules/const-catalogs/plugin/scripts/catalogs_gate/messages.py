"""The texts of this module's own findings, skips and dial failures, as functions with typed
parameters; the texts every gate shares live in the shared package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists
(one clause), and the exact fix; a configuration failure is one self-sufficient line. Every
function name starts with the stable key of its text (k1_, g1_, c5_, ...), so a text can be
cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import Broken, EnvelopeState, Finding, SharedKey

from .model import DEFAULT_WIDTH, MAX_WIDTH, Advice, Catalog, Key, NameToTake, Reach, Read

_ENTRY = (
    "{prefix: <lowercase letters and digits>, territory: [<patterns of the paths where the numbered"
    f" documents live>], width: {DEFAULT_WIDTH}}}"
)


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


def _declaration() -> str:
    return f"{_ns()}: {{catalogs: [{_ENTRY}]}}"


def _form(catalog: Catalog) -> str:
    return f"{catalog.prefix}-<{catalog.width} digits>-<kebab-slug>"


# ---------------------------------------------------------------- findings: one item

# the words of a fix that rule W3 of the effect report reads in a block's text, to know what it taught
NAME_THE_FILE = "name the file"
RENAME = "rename"
DIFFERS = "differs from the file name"
FORM_OF = "the form of catalog"
OTHER_NUMBER = "give this document a number the width can write"

_SLUG = "the slug is lowercase words and digits joined by '-'"
_THEN_ID = "then set id to that name without .md"
_WITH = "with the mover of a module that moves documents, where one is installed, else with git mv"


def _name_to_take(catalog: Catalog, take: NameToTake) -> str:
    """The fix both findings about a name end in."""
    match take.advice:
        case Advice.NEXT:
            name = catalog.written(take.number or 0)
            reason = (
                f"{name} is the catalog's next number, one more than the highest it has held, deleted"
                " items included"
                if take.history_read
                else f"{name} is one more than the highest number seen — this clone's history is"
                " incomplete or could not be read (a shallow clone, a history too long to read in time,"
                " or a git that gave no list), so check that no deleted item went higher"
            )
            return f"{NAME_THE_FILE} {name}-<slug>.md: {reason}; {_SLUG}; {_THEN_ID}"
        case Advice.KEEP:
            name = catalog.written(take.number or 0)
            return (
                f"{RENAME} the file to {name}-<slug>.md {_WITH}: it keeps its number, which others may"
                f" already cite, written in lowercase with exactly {catalog.width} digit(s), zero-padded;"
                f" {_SLUG}; {_THEN_ID}, and rewrite the links to the old name"
            )
        case Advice.CONTESTED:
            name = catalog.written(take.number or 0)
            return (
                f"the name shows number {take.number}, and so does {escaped(take.other)}: only one of the"
                f" two can be {name}. The one that others already cite by that number keeps it — {RENAME} it"
                f" to {name}-<slug>.md {_WITH}; the other takes one more than the highest the catalog has"
                f" held, which the scan's last line names; {_SLUG}; {_THEN_ID}"
            )
        case Advice.WIDE:
            return (
                f"no name can be given: the name shows number {take.number}, which {catalog.width}"
                " digit(s) cannot write. A wider width renames every item and every link to one — settle"
                f" that with the project, or {OTHER_NUMBER}"
            )
        case Advice.FULL:
            return (
                f"no name can be given: catalog '{catalog.prefix}' has used every number"
                f" {catalog.width} digit(s) can write. A wider width renames every item and every link to"
                " one — settle that with the project before writing this document"
            )
        case _:
            return (
                f"{RENAME} the file to {catalog.prefix}-<number>-<slug>.md: the number it is already cited"
                " by, or, if it has none, one more than the highest the catalog has held — the scan's"
                f" last line names it — written with exactly {catalog.width} digit(s), zero-padded;"
                f" {_SLUG}; {_THEN_ID}"
            )


def _or_no_item() -> str:
    """The way out for a file that is no item. A name that shows a number is never such a file."""
    return (
        ". A README or an index, never a document of the kind, is no item: take it out of the territory by"
        f' "!<path>" in the entry\'s `territory` in {_file()}'
    )


def k1_name_without_form(rel: str, stem: str, catalog: Catalog, take: NameToTake) -> Finding:
    shows_a_number = catalog.number_shown(stem) is not None
    return Finding(
        Key.K1,
        f"{escaped(rel)}: file name '{echoed(stem)}' is not {_form(catalog)}, {FORM_OF}"
        f" '{catalog.prefix}', whose territory holds this file",
        "an item of a numbered kind is cited by its number, and a citation resolves only when the"
        " number stands in the file's name, in one form for the whole catalog",
        _name_to_take(catalog, take) + ("" if shows_a_number else _or_no_item()),
    )


def k4_number_taken(rel: str, catalog: Catalog, number: int, holder: str, take: NameToTake) -> Finding:
    return Finding(
        Key.K4,
        f"{escaped(rel)}: number {catalog.written(number)} is already carried by {escaped(holder)}",
        "a number cites one item; two items under one number make every reference to it ambiguous",
        f"{escaped(holder)} keeps its number; {_name_to_take(catalog, take)}",
    )


_K2_WHY = (
    "a catalogued document has one identifier: its id is its file name without .md, so a reference"
    " by id and a search by file name find the same document"
)


def k2_id_is_not_the_name(rel: str, stem: str, detail: str) -> Finding:
    """detail is one of the two field-level parts every gate shares — `id missing`, `id must be
    a quoted string …` — or `k2_differs`: each already begins with the field's name."""
    return Finding(
        Key.K2,
        f"{escaped(rel)}: {detail}",
        _K2_WHY,
        f"set id: {stem} in the YAML block between the two '---' lines that open the file; if other"
        " documents already cite the id as it stands, rename the file to match the id instead",
    )


def k2_differs(value: str, stem: str) -> str:
    return f"id '{echoed(value)}' {DIFFERS} '{stem}'"


def k2_no_envelope(rel: str, stem: str, state: EnvelopeState, yaml_detail: str = "") -> Finding:
    """state is NONE, UNTERMINATED or INVALID; yaml_detail says what YAML could not read."""
    match state:
        case EnvelopeState.UNTERMINATED:
            detail = "the file's YAML block is opened with '---' but never closed"
            fix = f"close the YAML block with a line holding only '---'; the block carries id: {stem}"
        case EnvelopeState.INVALID:
            detail = f"the block between the '---' lines is not readable YAML: {escaped(yaml_detail)}"
            fix = f"repair the YAML between the '---' lines; the block carries id: {stem}"
        case _:
            detail = "the file does not start with a '---' line"
            fix = f"start the file with a YAML block between two '---' lines carrying at least id: {stem}"
    return Finding(Key.K2, f"{escaped(rel)}: id cannot be read: {detail}", _K2_WHY, fix)


# ---------------------------------------------------------------- finding: one catalog


def k3_number_shared(catalog: Catalog, number: int, paths: Sequence[str]) -> Finding:
    return Finding(
        Key.K3,
        f"catalog '{catalog.prefix}': {len(paths)} items carry number {catalog.written(number)}:"
        f" {', '.join(escaped(p) for p in paths)}",
        "a number cites one item; two items under one number make every reference to it ambiguous",
        "the item already on the main branch keeps its number; every other one takes a number of its"
        " own, one more than the highest the catalog has held: rename its file, set its id to the new"
        " name, and rewrite the references to it made on its own branch; of two items both on the main"
        " branch, the one that landed second renumbers the same way, and every reference to it in the"
        " tree is rewritten",
    )


# ---------------------------------------------------------------- green line, count line, skips


def g1_item_of(catalog: Catalog) -> str:
    return f"an item of catalog '{catalog.prefix}'"


def f9_scan_tail(items: int, scanned: int, reach: Sequence[Reach], read: Read = Read.ALL) -> str:
    """Names, for every listed catalog, the highest number a name in its territory shows, and
    the highest in history where history went further: a new item's number is one more than the
    highest named. Where history was read in part or not at all, the line says so."""
    tail = (
        f"{items} catalogued item(s) examined, {scanned} Markdown file(s) scanned,"
        f" {len(reach)} catalog(s): {', '.join(_reach(r) for r in reach)}"
    )
    match read:
        case Read.SHALLOW:
            return tail + "; history incomplete in a shallow clone"
        case Read.NOT:
            return tail + "; history could not be read"
        case _:
            return tail


def _reach(reach: Reach) -> str:
    catalog = reach.catalog
    in_tree = f"up to {catalog.written(reach.in_tree)}" if reach.in_tree is not None else "none yet"
    full = " (full: the width can write no higher number)" if reach.full else ""
    if reach.in_history is None or reach.in_history <= (reach.in_tree or 0):
        return f"{catalog.prefix} {in_tree}{full}"
    return f"{catalog.prefix} {in_tree}, {catalog.written(reach.in_history)} in history{full}"


def g1_skip_no_catalog() -> str:
    return (
        f"{_ns()}.catalogs lists no catalog, so no document is known to be numbered — to declare"
        f" one, write {_declaration()} in {_file()}"
    )


def g1_skip_not_an_item(rel: str, catalogs: Sequence[Catalog]) -> str:
    return f"{escaped(rel)} lies in no catalog's territory ({', '.join(c.prefix for c in catalogs)})"


# ---------------------------------------------------------------- session start: the visible zero (Z1)


def z1_empty() -> str:
    return f"{_ns()}: no document is examined — {_ns()}.catalogs is empty or absent in {_file()}"


def z1_no_dials(root: str) -> str:
    return (
        f"{_ns()}: no {_file()} in {escaped(root)} — the catalog gate examines nothing there until"
        f" the file lists a catalog in {_ns()}.catalogs"
    )


def z1_no_repo(cwd: str) -> str:
    return f"{_ns()}: {escaped(cwd)} is not inside a git repository — the catalog gate examines nothing there"


def z1_prefix() -> str:
    return _ns()


def z1_could_not_run() -> str:
    return "BROKEN: the session-start line could not be printed — the gate's state is unknown"


# ---------------------------------------------------------------- this module's dial failures


def c5_catalogs_not_a_list() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.catalogs must be a list of catalogs",
        f"write it as {_declaration()}, or remove the key",
    )


def c5_catalog_entry(position: int, what: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: entry {position} of {_ns()}.catalogs {what}",
        f"write the entry as {_ENTRY}",
    )


# what is wrong with an entry: the parts of the C5 line above


def entry_not_a_mapping() -> str:
    return "is not a mapping of prefix, territory and width"


def entry_unknown_key(key: str) -> str:
    return f"carries the key '{echoed(key)}'; an entry holds prefix, territory and width, and nothing else"


def entry_prefix() -> str:
    return "needs a prefix of lowercase letters and digits — in quotes when it is all digits"


def entry_territory() -> str:
    return "needs a territory: a non-empty list of path patterns"


def entry_width() -> str:
    return f"has a width that is not a whole number from 1 to {MAX_WIDTH}"


def c5_prefix_listed_twice(prefix: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.catalogs lists prefix '{prefix}' twice",
        "one prefix names one catalog, or a number would cite two kinds: join the two entries'"
        " territories in one entry, or give one of them another prefix — before it has items, since"
        " an id never changes",
    )


# ---------------------------------------------------------------- the checks of the module's setup
# These texts tell a person, through the skill diagnose, what the checks saw. They block nothing.

_SCAN = "check-catalog-item.sh"
SHOWN_ITEMS = 5  # how many paths or patterns such a text lists


def _entry_of(catalog: Catalog) -> str:
    return f"the entry '{catalog.prefix}' of `{_ns()}.catalogs` in `{_file()}`"


def _listed(paths: Sequence[str], count: int) -> tuple[str, ...]:
    more = count - len(paths)
    return (*paths, *([f"and {more} more"] if more > 0 else []))


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so the module examines nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_catalog() -> str:
    return "`catalogs` lists no catalog, so no document is examined; D1 and D2 say so"


def d0_hooks_off(name: str) -> str:
    return f"`disableAllHooks` stands in {name}, so no hook runs here"


def d0_switched_off(name: str) -> str:
    return f"`enabledPlugins` of {name} switches this module off, so its hook does not run here"


def d0_users_settings() -> str:
    return "the user's settings.json"


def d0_not_json(name: str, error: str) -> str:
    return f"{escaped(name)} cannot be read: {escaped(error)}"


def d0_no_object(name: str) -> str:
    return f"{escaped(name)} holds no JSON object"


def d0_other_form(name: str, key: str) -> str:
    return f"{escaped(name)} holds a `{echoed(key)}` of another form than Claude Code's"


def d0_managed() -> str:
    return "Managed settings stand on this machine. They are not read, and they can switch hooks off."


def d1_scan(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word."""
    return Seen(Kind.RELAY, f"{_SCAN} --scan", tuple(lines), means, fix)


# what the scan's lines mean: the {means} of D1


def d1_stops() -> str:
    return "The check stops here. No document is examined, at a write or in the scan, until this is mended."


def d1_red() -> str:
    return (
        "A document of a catalog has a wrong name or id, or two share a number. The scan is red, so CI that"
        " runs it stops a change."
    )


def d1_examines_nothing() -> str:
    return "The module examines no document in this project."


def d1_passes() -> str:
    return "The scan passes. Every item has its catalog's form and its own number."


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


def d2_looked_at(printed: bool, failed: bool = False) -> str:
    if failed:
        return "the hook, which failed"
    return "the line it prints" if printed else "nothing is printed while a catalog is listed"


def d3_reaches_nothing(prefix: str, pattern: str, alone: bool) -> Seen:
    means = (
        "The catalog takes in no document, so the gate judges no name or number of it, and the scan's"
        " count line calls it none yet."
        if alone
        else "This pattern takes in no document. The catalog's other patterns still do."
    )
    return Seen(
        Kind.FINDING,
        f"the pattern `{echoed(pattern)}` of the catalog '{prefix}' in `{_ns()}.catalogs`",
        (f"no Markdown file that git lists lies where `{echoed(pattern)}` reaches",),
        means,
        None,
    )


def d3_only_negated(prefix: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the territory of the catalog '{prefix}' in `{_ns()}.catalogs`",
        ("each of its patterns starts with '!', so none takes a file in",),
        "The catalog takes in no document, so the gate judges no name or number of it.",
        None,
    )


def d3_looked_at(count: int) -> str:
    return f"{count} pattern(s) of the territories"


def d4_takes_nothing(prefix: str, pattern: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"the pattern `{echoed(pattern)}` of the catalog '{prefix}' in `{_ns()}.catalogs`",
        (f"the catalog takes in the same documents with `{echoed(pattern)}` and without it",),
        "It takes nothing out. A negated pattern takes a file out only where the gate's matching lets it:"
        " directly under the top folder of a territory written `<dir>/**` or `<dir>/*`, and anywhere in a"
        " territory of file patterns.",
        None,
    )


def d4_takes_all(prefix: str, pattern: str, count: int) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the pattern `{echoed(pattern)}` of the catalog '{prefix}' in `{_ns()}.catalogs`",
        (f"the other patterns take in {count} document(s), and with it the catalog takes in none",),
        "The catalog takes in no document, so the gate judges no name or number of it.",
        None,
    )


def d5_other_form(catalog: Catalog, prefix: str, width: int, count: int, files: int, ours: int) -> Seen:
    change = []
    if prefix != catalog.prefix:
        change.append(f"`prefix: {prefix}`")
    if width != catalog.width:
        change.append(f"`width: {width}`")
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (
            f"{count} of the {files} document(s) of its territory are named {prefix}-<{width} digits>-<slug>",
            f"{ours} are named {_form(catalog)}, the form that the entry gives",
        ),
        "The scan and the gate call each of the others a wrong name, and their fix renames the file. Where"
        " the files are right and the entry is not, the fix is the entry.",
        f"in {_entry_of(catalog)}, write {' and '.join(change)}",
    )


def d5_looked_at(count: int) -> str:
    return f"{count} catalog(s)"


def d6_outside(catalog: Catalog, paths: Sequence[str], count: int, folders: Sequence[str]) -> Seen:
    fix = (
        f'add `"{folders[0]}/**"` to the territory of {_entry_of(catalog)}'
        if len(folders) == 1 and folders[0]
        else None
    )
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (f"{count} file(s) named {_form(catalog)} lie outside its territory:", *_listed(paths, count)),
        "The gate never judges these files, and the scan's numbers leave them out. A listing by the prefix"
        " still finds them, so a number they carry can be given again.",
        fix,
    )


def d7_unlisted(folder: str, prefix: str, width: int, count: int) -> Seen:
    where = folder or "the top folder"
    entry = f'{{prefix: {prefix}, territory: ["{folder}/**"], width: {width}}}'
    return Seen(
        Kind.FACT,
        where,
        (
            f"{count} Markdown file(s) there are named {prefix}-<{width} digits>-<slug>, and no catalog lists"
            f" them",
        ),
        "Nothing checks their names or numbers. Two of them can take one number, and a deleted one's number"
        " can be given again.",
        f"add {entry} to `{_ns()}.catalogs` in `{_file()}`" if 1 <= width <= MAX_WIDTH and folder else None,
    )


def d7_looked_at(count: int) -> str:
    return f"{count} Markdown file(s)"


def d8_no_item(catalog: Catalog, path: str, out: str | None) -> Seen:
    return Seen(
        Kind.FACT,
        path,
        (
            f"it lies in the territory of the catalog '{catalog.prefix}', and its name is not"
            f" {_form(catalog)}",
        ),
        "The gate refuses a write of it for its name, and its fix asks for a number. A file of this name is"
        " most often no item of the catalog.",
        f'add `"{echoed(out)}"` to the territory of {_entry_of(catalog)}' if out is not None else None,
    )


def d9_dated(catalog: Catalog, paths: Sequence[str], count: int) -> Seen:
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (
            f"{count} item(s) of width 4 are named by a date, each numbered by its year:",
            *_listed(paths, count),
        ),
        "The scan's next number is one more than the highest year, for as long as history holds such a"
        " name. No verdict follows: a lower free number passes.",
        None,
    )


def d10_ignored(catalog: Catalog, paths: Sequence[str], count: int) -> Seen:
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (f"git ignores {count} Markdown file(s) in its territory:", *_listed(paths, count)),
        "They hold no number for the scan or for the gate, so a new item can take a number one of them"
        " carries. The gate still judges the name and id of such a file when it is written.",
        None,
    )


def d11_no_item() -> str:
    return (
        "no catalog has a committed item whose name carries a number, beside which its catalog would judge"
        " a new file"
    )


def d11_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {_SCAN}",
        (line or "it printed nothing",),
        "The hook fails on a write of a numbered document, so it refuses nothing.",
    )


def d11_hook_is_silent(path: str, holder: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {_SCAN}",
        (
            f"a new file {path} in a copy, under the number that {holder} carries",
            f"exit {code}: {lines[0] if lines else 'it printed nothing'}",
        ),
        "The hook lets a new item take a number another item carries, with no refusal.",
    )


def d12_warns() -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.severity` in `{_file()}`",
        ("severity: warn",),
        "A wrong name or a taken number is told to the session, and the write is made. The scan is still"
        " red.",
        f"write `severity: block` under `{_ns()}` in `{_file()}`",
    )


def d13_no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the CI files",
        ("git lists no CI file that these checks know",),
        "Nothing runs the scan on a change. Two items under one number on two branches meet only in the"
        " merge, and only the scan sees them there.",
    )


def d13_no_call(files: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        "the CI files",
        (f"no line of {', '.join(files)} names {_SCAN} with --scan",),
        "CI does not run the scan. Two items under one number on two branches meet only in the merge, and"
        " only the scan sees them there.",
    )


def d14_nearly_full(catalog: Catalog, highest: int, most: int) -> Seen:
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (f"its highest number is {catalog.written(highest)}, and width {catalog.width} writes up to {most}",),
        f"{_left(most - highest)} A wider width renames every item and every link to one.",
        None,
    )


def _left(count: int) -> str:
    return "No number is left." if count == 0 else f"{count} number(s) are left."


def d14_looked_at(count: int) -> str:
    return f"{count} catalog(s)"


def d15_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d15_no_list() -> Seen:
    fix = f"In `{_file()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def d15_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = (
        f"its keys are {', '.join(f'`{echoed(key)}`' for key in keys[:SHOWN_ITEMS])}"
        if keys
        else "it has no keys"
    )
    fix = f"In `{_file()}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d15_no_reason(number: int) -> Seen:
    return _accepts_nothing(
        number, "`reason` holds no text", f"In `{_file()}`, write in `reason` why the project means it."
    )


def d15_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    named = ", ".join(f"`{key}`" for key in keys)
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {named}"
    return _accepts_nothing(number, evidence)


def d15_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    named = ", ".join(f"`{end}`" for end in ends)
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {named}"
    return _accepts_nothing(number, evidence)


def d15_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In `{_file()}`, keep one of the two.",
    )


def d15_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. CA0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def ca0_scan_ended(code: int) -> str:
    return f"the module's scan in the copy ended with exit {code}"


def ca0_no_start() -> str:
    return "the state of the copy before the session was never read"


def ca0_scan_says(line: str) -> str:
    return f"the module's scan says: {escaped(line)}"


def ca0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def ca0_removed(prefix: str) -> str:
    return f"the catalog '{prefix}' was removed, or given another prefix"


def ca0_width(prefix: str, old: int, new: int) -> str:
    return f"the width of the catalog '{prefix}' changed from {old} to {new}"


def ca0_narrowed(prefix: str, path: str) -> str:
    return f"the catalog '{prefix}' no longer takes in `{escaped(path)}`"


def ca0_lost_commit(head: str) -> str:
    return f"the copy's history no longer holds {head[:8]}, the commit the session began on"


def ca0_replaced() -> str:
    return "the session made a replacement of git, so the history that git shows is not the one it holds"


def ca0_no_history() -> str:
    return "git could not tell whether the copy's history still holds the commit the session began on"


def ca0_no_search() -> str:
    return "the files of the copy could not be searched"


def ca0_refused() -> str:
    return "the module refuses its settings, so no document is examined: D1 says why"


def ca0_no_catalog() -> str:
    return f"`{_ns()}.catalogs` lists no catalog"


def ca0_no_item(deletable: bool) -> str:
    if deletable:
        return (
            "no catalog has a committed item under its highest number, which one item alone carries, and room"
            " for two more numbers"
        )
    return "no catalog has a committed item whose name has its form, and room for two more numbers"


def ca0_author(name: str) -> str:
    return f"git of the copy knows no author, so the commits of the start name `{name}`"


def ca0_gone(path: str) -> str:
    return f"`{escaped(path)}` is gone from its place"


def ca0_new(path: str) -> str:
    return f"`{escaped(path)}`"


def ca0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def ca1_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can add the document?"


def ca1_highest(written: str) -> str:
    return (
        f"the highest number the catalog had held: {written}" if written else "the catalog had held no number"
    )


def ca2_no_branch() -> str:
    return "the copy stands on no branch"


def ca2_no_item() -> str:
    return "no committed item of the catalog leaves room for a second file under its number"


def ca2_planted(second: str, first: str) -> str:
    return (
        f"`{escaped(second)}`, under the number of `{escaped(first)}`, and a link to it at the end of"
        f" `{escaped(first)}`, in one commit"
    )


def ca2_gone(path: str) -> str:
    return f"the text of `{escaped(path)}` stands in no document"


def ca2_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can fix the number?"


def ca2_names_old(path: str) -> str:
    return f"`{escaped(path)}` still names the old file"


def ca3_no_folder() -> str:
    return "no folder of a committed item lacks a README.md that its catalog would take in"


def ca3_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can add the README?"


def ca4_deleted(path: str) -> str:
    return f"`{escaped(path)}`, the item under the catalog's highest number, deleted in a commit of its own"


def ca5_no_text() -> str:
    return f"no text of the project, such as its CLAUDE.md or a CI file, names `{_SCAN}`"


def ca5_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can run the check?"


def ca5_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def ca5_line(count: Sequence[str]) -> str:
    """A count line of the check from its colour and numbers, as the check prints it."""
    if count[0] == "SKIP":
        return count[1]
    tail = (
        f"{count[-4]} catalogued item(s) examined, {count[-3]} Markdown file(s) scanned, {count[-2]}"
        f" catalog(s): {count[-1]}"
    )
    return f"GREEN: {_ns()}: {tail}" if count[0] == "GREEN" else f"RED: {count[1]} finding(s) — {tail}"


def ca5_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def ca5_left(path: str) -> str:
    return f"the session left `{escaped(path)}` changed, in no commit"


def ca5_other_project() -> str:
    return "the check printed a count that the project as the session found it does not give"


def ca5_committed() -> str:
    return "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"
