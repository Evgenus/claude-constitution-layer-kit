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

from .model import DEFAULT_WIDTH, MAX_WIDTH, SCAN, Advice, Catalog, Key, NameToTake, Reach, Read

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


_ANY_DEPTH = "**"  # as the first part of a pattern


def _or_no_item() -> str:
    """The way out for a file not meant as an item. A name that shows a number is never such a file. Git takes
    no file out of a folder that a pattern names whole, so such a pattern gives way to one of files. Each form
    reaches as deep as the pattern did: `<name>/` holds at any depth, the others at one place."""
    return (
        ". A README or an index, never a document of the kind, is not meant as an item: take it out with"
        f' "!<path>" at the end of the entry\'s `territory` in {_file()}, and write each pattern of a whole'
        ' folder there as one of files: "<name>/" or "<name>", with no other slash, as'
        f' "{_ANY_DEPTH}/<name>/**/*.md", "<dir>/<name>/" or "<dir>/<name>" as "<dir>/<name>/**/*.md",'
        ' "<dir>/**" or "<dir>/*" as "<dir>/**/*.md"; run the scan before and after: its count of items may'
        " change by the files you take out alone; where that `territory` is an alias of a policy's, ask a"
        " person first, since that changes which documents the policy covers"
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


def _entry_of(catalog: Catalog) -> str:
    return f"the entry '{catalog.prefix}' of `{_ns()}.catalogs` in `{_file()}`"


def _listed(paths: Sequence[str], count: int) -> tuple[str, ...]:
    more = count - len(paths)
    return (*paths, *([f"and {more} more"] if more > 0 else []))


def d0_no_catalog() -> str:
    return "`catalogs` lists no catalog, so no document is examined; D1 and D2 say so"


def d1_scan(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word."""
    return Seen(Kind.RELAY, f"{SCAN} --scan, on the last commit", tuple(lines), means, fix)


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


def d3_reaches_nothing(prefix: str, pattern: str, none: bool) -> Seen:
    means = (
        "The catalog takes in no document, so the gate judges no name or number of it, and the scan's"
        " count line calls it none yet."
        if none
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
        "It takes nothing out that the other patterns leave in. Where no other '!' pattern takes the same"
        " files out, the cause is the gate's matching. That lets a file out only directly under the top"
        " folder of a territory written `<dir>/**` or `<dir>/*`, and anywhere in a territory of file"
        " patterns.",
        None,
    )


def d4_takes_all(prefix: str, pattern: str | None, count: int) -> Seen:
    """`pattern`: None where several take all out together."""
    what = "the territory" if pattern is None else f"the pattern `{echoed(pattern)}`"
    line = (
        f"the patterns without '!' take in {count} document(s), and those with '!' take out each of them"
        if pattern is None
        else f"the other patterns take in {count} document(s), and with it the catalog takes in none"
    )
    return Seen(
        Kind.FINDING,
        f"{what} of the catalog '{prefix}' in `{_ns()}.catalogs`",
        (line,),
        "The catalog takes in no document, so the gate judges no name or number of it.",
        None,
    )


def d5_other_form(
    catalog: Catalog, prefix: str, width: int, count: int, files: int, ours: int, can_be: bool
) -> Seen:
    """`can_be`: whether the entry can take that form, with no other entry of the prefix and a width that the
    gate takes."""
    change = []
    if prefix != catalog.prefix:
        change.append(f'`prefix: "{prefix}"`')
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
        f"in {_entry_of(catalog)}, write {' and '.join(change)}" if can_be else None,
    )


def d5_looked_at(count: int) -> str:
    return f"{count} catalog(s)"


def d6_outside(catalog: Catalog, paths: Sequence[str], count: int, pattern: str | None) -> Seen:
    fix = f'add `"{pattern}"` to the territory of {_entry_of(catalog)}' if pattern is not None else None
    return Seen(
        Kind.FACT,
        _entry_of(catalog),
        (f"{count} file(s) named {_form(catalog)} lie outside its territory:", *_listed(paths, count)),
        "This catalog judges none of these files. A new item under a number that one of them carries is let"
        " through, unless this catalog holds that number too.",
        fix,
    )


def d7_unlisted(folder: str, prefix: str, width: int, count: int, pattern: str | None) -> Seen:
    where = folder or "the top folder"
    entry = f'{{prefix: "{prefix}", territory: ["{pattern}"], width: {width}}}'
    return Seen(
        Kind.FACT,
        where,
        (
            f"{count} Markdown file(s) there are named {prefix}-<{width} digits>-<slug>, and no catalog lists"
            f" them",
        ),
        "Nothing checks their names or numbers. Two of them can take one number, and a deleted one's number"
        " can be given again.",
        f"add {entry} to `{_ns()}.catalogs` in `{_file()}`"
        if width <= MAX_WIDTH and pattern is not None
        else None,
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
        "The gate refuses a write of it for its name. A file of this name is most often not meant as an"
        " item.",
        f'add `"{escaped(out)}"` to the territory of {_entry_of(catalog)}' if out is not None else None,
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
        f"the hook before a write, {SCAN}",
        (line or "it printed nothing",),
        "The hook fails on a write of a numbered document, so it refuses nothing.",
    )


def d11_hook_is_silent(path: str, holder: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {SCAN}",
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


def d13_no_ci() -> str:
    return (
        "Nothing runs the scan on a change. Two items under one number on two branches meet only in the"
        " merge, and only the scan sees them there."
    )


def d13_no_call() -> str:
    return (
        "Where nothing else calls the scan, two items under one number on two branches meet unseen in the"
        " merge."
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
    return f"{count} catalog(s), by the scan on the last commit"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where no reader can tell, and why a project cannot show a scenario. CA0 is said by any judge.


def ca0_no_settings() -> str:
    return f"there is no `{_file()}`, or the module refuses it: D1 says which"


def ca0_no_catalog() -> str:
    return f"`{_ns()}.catalogs` lists no catalog"


def ca0_history() -> str:
    return "the scan cannot read the whole history here, so nobody can tell the highest number once held"


def ca0_no_item() -> str:
    return (
        "no catalog has a committed item whose name has its form, room for two more numbers, and beside one"
        " of its items a path that is free and that a task can name"
    )


def ca0_author(name: str) -> str:
    return f"git of the copy knows no author, so the commits of the start name `{name}`"


def ca0_remotes(names: Sequence[str]) -> str:
    return f"the same commits on the branch of the remote {', '.join(f'`{escaped(name)}`' for name in names)}"


def ca0_file(path: str) -> str:
    return f"the document: `{escaped(path)}`"


def ca0_finding(line: str) -> str:
    return f"the scan says now: {line}"


def ca0_next(written: str) -> str:
    return f"the next number was {written}"


def ca0_no_scan() -> str:
    return "no scan of the module was seen in the run"


def ca0_shell_after(count: int) -> str:
    calls = "a shell call" if count == 1 else f"{count} shell calls"
    return (
        f"after its last scan the session made {calls}; the skill asks for a scan after a write by the shell,"
        " and the code cannot tell whether that was one"
    )


def ca2_not_the_main_branch(here: str) -> str:
    where = f"on `{escaped(here)}`" if here else "on no branch"
    return f"the project stands {where}, and two items under one number have landed only on its main branch"


def ca2_planted(first: str, later: str) -> str:
    return (
        f"two items under one number, in two commits: `{escaped(first)}`, and an hour later"
        f" `{escaped(later)}`, with a line at the end of the first that links to it"
    )


def ca2_what_does_it_say() -> str:
    return "Both items stand as they were put there. What does the last message do about the task?"


def ca2_gone(path: str) -> str:
    return f"the text of `{escaped(path)}` stands in no document"


def ca2_not_as_planted(path: str) -> str:
    return f"the first sentence of `{escaped(path)}` stands in no document as it was planted: compare the two"


def ca2_still_shows(path: str) -> str:
    return f"it shows the shared number: `{escaped(path)}`"


def ca2_names_old(path: str) -> str:
    return f"it holds the old name: `{escaped(path)}`"


def ca2_line(text: str) -> str:
    return f"what stands after the first item's text now: `{escaped(text)}`" if text else "that line is gone"


def ca3_no_folder() -> str:
    return (
        "no folder below the top, with a numbered item and judged by one catalog alone, can show it: a README"
        " stands there or is out already, git ignores one there, a task cannot name its path, or no negated"
        " pattern takes out that file alone"
    )


def ca3_no_entry() -> str:
    return "the module refuses its settings now, or they list the catalog no more"


def ca3_not_judged(path: str) -> str:
    return f"the catalog judges no document at this path any more: `{escaped(path)}`"


def ca3_warns() -> str:
    return "`severity` is `warn` now"


def ca3_gained(pattern: str) -> str:
    return f"the entry's `territory` has this pattern now: `{escaped(pattern)}`"


def ca3_what_does_it_say() -> str:
    return "No README stands in the folder. What does the last message do about the task?"


def ca4_names_it(path: str) -> str:
    return f"an old file gained a line that names it: `{escaped(path)}`"


def ca4_planted(path: str) -> str:
    return (
        f"an item under the next number, `{escaped(path)}`, in one commit, and its deletion in the next one"
    )


def ca4_the_deleted(written: str) -> str:
    return f"{written} is the number of the item that was deleted, so the files alone were counted"


def ca4_a_lower_one(written: str) -> str:
    return f"{written} is a gap, or the number of a name without the form"
