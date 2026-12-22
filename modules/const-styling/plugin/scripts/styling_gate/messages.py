"""The texts of this module's own findings, notes, count lines and dial failures, as functions
with typed parameters; the texts every gate shares live in the shared package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists (one
clause), and the exact fix; a configuration failure is one self-sufficient line. Every function
name starts with the stable key of its text (y1_ to y14_, n2_, f9_, c5_, c12_), so a text can be
cited, reviewed and asserted by key. A reader must be able to act on a message without holding
any other document: no text here cites one. The texts of the diagnosis follow, under the keys of its
checks, d0_ to d9_, and of its scenarios, st0_ to st5_; the module's document leaves them out.
"""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped, patterns
from constitution_layer_kit.model import Broken, Finding, SharedKey

from .model import KEY_OF, Departure, Hit, Key, Signature


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


AMENDED = (
    "; where your guide changed this default, the pattern is your whole tree, '*.md' in the default"
    " territory, and the reason names the guide's entry"
)


def _allow(signature: Signature, what: str, *, default: bool = False) -> str:
    """The second half of every fix but Y13's and Y14's: how a departure is declared, with the reason it
    needs. For a signature that holds a shipped default, it adds how a project that changed the default
    says so."""
    return (
        f"or declare the departure with its reason: add to {_ns()}.departures in {_file()} an entry"
        f" {{paths: [<the file, or a pattern of the documents that depart>], allow: [{signature.value}],"
        f" reason: <{what}>}}" + (AMENDED if default else "")
    )


# ---------------------------------------------------------------- the findings, one per signature


def finding(rel: str, hit: Hit) -> Finding:
    """The finding of a hit, by its signature."""
    return _BY_SIGNATURE[hit.signature](rel, hit.line, hit.text)


def y1_plantuml(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.PLANTUML],
        f"{escaped(rel)}:{line}: PlantUML, where the shipped default is Mermaid — {echoed(text)}",
        "Mermaid renders on GitHub, GitLab and in editor previews with no server; PlantUML needs one",
        "draw the diagram in a ```mermaid fence, "
        + _allow(Signature.PLANTUML, "the capability Mermaid lacks, in one line", default=True),
    )


def y2_formula(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.FORMULA],
        f"{escaped(rel)}:{line}: a formula, where the shipped default is pseudocode — {echoed(text)}",
        "a formula renders only in a web view and is invisible to a prose reader and a linter;"
        " pseudocode reads everywhere",
        "write the computation as pseudocode in a fenced block, "
        + _allow(Signature.FORMULA, "why this must be a formula, in one line", default=True),
    )


def y3_callout(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.CALLOUT],
        f"{escaped(rel)}:{line}: a callout, where the shipped default is none — {echoed(text)}",
        "a callout pulls a sentence out of its argument; an aside is a clause, and a warning about an act"
        " is a sentence where the act is described",
        "write the sentence in the paragraph it belongs to, "
        + _allow(
            Signature.CALLOUT, "why the reader must see this apart from the text, in one line", default=True
        ),
    )


def y4_deep_heading(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.DEEP_HEADING],
        f"{escaped(rel)}:{line}: a heading of level {text}, deeper than the shipped default of three",
        "a fourth level is a section too small to stand on its own, and most renderers stop showing"
        " levels below three in a page's outline",
        "make it a bold run-in label at the start of a paragraph, or split the document, "
        + _allow(Signature.DEEP_HEADING, "why this document needs the level, in one line", default=True),
    )


def y5_skipped_level(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.SKIPPED_LEVEL],
        f"{escaped(rel)}:{line}: a heading of level {text}, skipping a level",
        "a skipped level makes a section look nested in one that does not exist, and an outline built from"
        " the headings mis-nests it",
        "use the next level down from the heading before it, "
        + _allow(Signature.SKIPPED_LEVEL, "why the levels are read this way here, in one line"),
    )


def y6_second_h1(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.SECOND_H1],
        f"{escaped(rel)}:{line}: a second level-one heading — {echoed(text)}",
        "a document has one title; a second level-one heading is a second document or a section",
        "make it a level-two heading, or move what follows it into a document of its own, "
        + _allow(Signature.SECOND_H1, "why this document carries two titles, in one line"),
    )


def y7_fence_language(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.FENCE_LANGUAGE],
        f"{escaped(rel)}:{line}: a fenced block that names no language",
        "the language after the fence tells a renderer how to highlight the block and a reader what it is"
        " looking at; without it every viewer guesses",
        "name the language after the opening fence — ```bash, ```yaml, ```text for a directory tree or"
        " plain output, " + _allow(Signature.FENCE_LANGUAGE, "why no language fits this block, in one line"),
    )


def y8_list_marker(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.LIST_MARKER],
        f"{escaped(rel)}:{line}: a bullet item whose marker is not the shipped default, a dash —"
        f" {echoed(text)}",
        "one marker for every bullet list keeps the source uniform, so a diff shows a change of content"
        " and never a change of marker",
        "open the item with the shipped default, '- ', "
        + _allow(Signature.LIST_MARKER, "why this list keeps its marker, in one line", default=True),
    )


def y9_list_numbering(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.LIST_NUMBERING],
        f"{escaped(rel)}:{line}: an ordered item numbered {text}",
        "an item is cited by the number written in the source, so the numbers must be the ones a reader"
        " sees: each the one before it plus one, never all ones and never a jump",
        "renumber the list so that each item is the one before it plus one, or start a new list after a"
        " paragraph, " + _allow(Signature.LIST_NUMBERING, "why this list is numbered so, in one line"),
    )


def y10_underscore_emphasis(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.UNDERSCORE_EMPHASIS],
        f"{escaped(rel)}:{line}: emphasis by underscores — {echoed(text)}",
        "one emphasis marker keeps the source uniform, and an underscore inside a word or a name is text,"
        " which a second marker makes ambiguous",
        "use the shipped default, *italic* and **bold**; put a name that carries underscores in a"
        " code span, "
        + _allow(
            Signature.UNDERSCORE_EMPHASIS, "why this document marks emphasis so, in one line", default=True
        ),
    )


def y11_table_columns(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.TABLE_COLUMNS],
        f"{escaped(rel)}:{line}: a table row with {text}",
        "a row with more or fewer cells than the header puts values under the wrong heads, or drops them"
        " in silence, in every renderer",
        "give the row exactly one cell per column of the header, a backslash before a pipe that belongs"
        " inside a cell, " + _allow(Signature.TABLE_COLUMNS, "why this table's rows differ, in one line"),
    )


def y12_table_empty_cell(rel: str, line: int, text: str) -> Finding:
    return Finding(
        KEY_OF[Signature.TABLE_EMPTY_CELL],
        f"{escaped(rel)}:{line}: an empty cell in column {text}",
        "an empty cell does not say whether the value is none, unknown or forgotten",
        "write none, or the value, in the cell, "
        + _allow(Signature.TABLE_EMPTY_CELL, "what an empty cell means in this table, in one line"),
    )


_BY_SIGNATURE = {
    Signature.PLANTUML: y1_plantuml,
    Signature.FORMULA: y2_formula,
    Signature.CALLOUT: y3_callout,
    Signature.DEEP_HEADING: y4_deep_heading,
    Signature.SKIPPED_LEVEL: y5_skipped_level,
    Signature.SECOND_H1: y6_second_h1,
    Signature.FENCE_LANGUAGE: y7_fence_language,
    Signature.LIST_MARKER: y8_list_marker,
    Signature.LIST_NUMBERING: y9_list_numbering,
    Signature.UNDERSCORE_EMPHASIS: y10_underscore_emphasis,
    Signature.TABLE_COLUMNS: y11_table_columns,
    Signature.TABLE_EMPTY_CELL: y12_table_empty_cell,
}


# ---------------------------------------------------------------- the findings on the dials file


def y13_territories(territories: Sequence[str]) -> Finding:
    return Finding(
        Key.Y13,
        f"{_file()}: {_ns()}.territories {patterns(territories)} matches no Markdown file git lists",
        "a scan that examines no document finds nothing, and its green would read as a checked tree",
        "correct the patterns, whose case counts, or remove the key to cover every Markdown file; where the"
        " first document is still to come, the red ends once git lists it",
    )


def y14_guides(guides: Sequence[str]) -> Finding:
    return Finding(
        Key.Y14,
        f"{_file()}: {_ns()}.guides {patterns(guides)} matches no file git lists",
        "the style skill finds the guide through this key; with none found, it follows the shipped text and"
        " may write a second guide",
        "correct the patterns, whose case counts, or remove the key so that the skill looks for the guide;"
        " where the guide is still to come, the red ends once git lists it",
    )


# ---------------------------------------------------------------- notes and count


def n2_stale_departure(index: int, departure: Departure) -> str:
    return (
        f"note: {_ns()}.departures entry {index} ({echoed(', '.join(departure.paths))}) matches no covered"
        " document; the documents it allowed were deleted or moved, or the pattern is wrong"
    )


def f9_tail(documents: int, signatures: int, departures: int, scanned: int) -> str:
    return (
        f"{documents} document(s) examined for {signatures} signature(s) under {departures} departure(s),"
        f" {scanned} Markdown file(s) scanned"
    )


# ---------------------------------------------------------------- this module's dial failures (C5)


def _c5(detail: str, fix: str) -> Broken:
    return Broken(SharedKey.C5, f"{_file()}: {detail}", fix)


def c5_territories() -> Broken:
    return _c5(
        f"{_ns()}.territories must be a non-empty list of path patterns",
        'write the patterns of the documents to scan, one per line under "- ", or leave the key out to'
        " cover every Markdown file; an empty list would examine nothing in silence",
    )


def c5_guides() -> Broken:
    return _c5(
        f"{_ns()}.guides must be a list of path patterns",
        'write the patterns of the style guides, one per line under "- ", or leave the key out; the'
        " scan checks that they match a file git lists, and the skill reads the guides",
    )


def c5_departures() -> Broken:
    return _c5(
        f"{_ns()}.departures must be a list of entries",
        'write one entry per "- " item with the fields paths (a list of patterns), allow (a list of'
        " signature keys) and reason (one line); leave the key out, or write [], for no departure",
    )


def c5_departure(index: int, detail: str) -> Broken:
    return _c5(
        f"{_ns()}.departures entry {index}: {detail}",
        "write the entry as paths: [<patterns>], allow: [<signature keys>], reason: <one line saying why"
        " these documents depart>; the keys are " + ", ".join(s.value for s in Signature),
    )


# ---------------------------------------------------------------- this module's own C12


def c12_hook() -> Broken:
    return Broken(
        SharedKey.C12,
        "this check has no hook mode: it scans a tree and judges no single write",
        "run it with --scan [<dir>]; the plugin wires it to no event",
    )


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
SCAN = "check-style.sh"
POINTER = "print-skill-pointer.sh"


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


def _signatures(found: Sequence[Signature]) -> str:
    return ", ".join(f"`{sig.value}`" for sig in found)


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so the scan examines nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_departure() -> str:
    return "`departures` holds no entry"


def d0_territories() -> str:
    return f"`{_ns()}.territories` in `{_file()}`"


def d0_guides() -> str:
    return f"`{_ns()}.guides` in `{_file()}`"


def d0_departure(number: int) -> str:
    return f"the `paths` of entry {number} of `{_ns()}.departures` in `{_file()}`"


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
    return Seen(Kind.RELAY, f"{SCAN} --scan", tuple(lines), means, fix)


# what the scan's lines mean: the {means} of D1


def d1_stops() -> str:
    return "The scan stops here. No document is checked for style until this is mended."


def d1_red() -> str:
    return (
        "A document carries a style trace that no departure allows, or a list of the dials reaches"
        " nothing. The scan is red, so CI that runs it stops a change. No hook runs the scan: only CI or a"
        " person does."
    )


def d1_examines_nothing() -> str:
    return "The scan examines no document in this project."


def d1_notes() -> str:
    return "The scan passes. A departure reaches no document, which is a note and not red."


def d1_passes() -> str:
    return "The scan passes. No document carries a trace that no departure allows."


def d2_reaches_nothing(name: str, pattern: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {name}",
        ("no file that git lists, and that this list is matched over, matches it",),
        "The pattern adds nothing. The scan says so only when the whole list reaches nothing.",
        fix,
    )


def d2_write_it_as(name: str, pattern: str, plain: str) -> str:
    return f"In {name}, write `{echoed(pattern)}` as `{echoed(plain)}`: a pattern takes no leading `./`."


def d2_write_the_case(name: str, pattern: str, path: str) -> str:
    return (
        f"In {name}, write `{echoed(pattern)}` in the letter case of `{escaped(path)}`: the case of a"
        " pattern counts."
    )


def d2_looked_at(patterns_seen: int) -> str:
    return _many(patterns_seen, "pattern")


def d3_no_negation() -> str:
    return "no list holds a negated pattern"


def d3_takes_nothing(name: str, pattern: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {name}",
        ("it takes out no file that the patterns before it reach",),
        "The negation does nothing. A negated pattern takes out only what an earlier pattern took in.",
    )


def d3_takes_most(name: str, pattern: str, taken: Sequence[str], reached: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{echoed(pattern)}` in {name}",
        (f"it takes out {len(taken)} of the {reached} files the other patterns reach: {_items(taken)}",),
        "The list reaches less than half of what its other patterns name.",
    )


def d3_looked_at(negations: int) -> str:
    return _many(negations, "negated pattern")


def d4_over_every(number: int, departure: Departure, covered: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"entry {number} of `{_ns()}.departures` in `{_file()}`",
        (
            f"its `paths` reach all {covered} documents the scan covers, and it allows"
            f" {_signatures(departure.allow)}",
            f"its reason: {echoed(departure.reason)}",
        ),
        "The scan checks these signatures in no document. That is meant where the project's guide changed"
        " such a default, and then the reason names the guide's entry.",
    )


def d4_looked_at(entries: int) -> str:
    return _many(entries, "departure")


def d5_found_by_title(path: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.guides` in `{_file()}`",
        (f"the key is absent, and `{escaped(path)}` is titled as a style guide",),
        "The style skill finds the guide by its title alone. The scan checks no guide while the key is"
        " absent.",
        f"In `{_file()}`, under `{_ns()}`, add `guides:` with the one pattern `/{escaped(path)}`.",
    )


def d5_two_by_title(paths: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.guides` in `{_file()}`",
        (f"the key is absent, and {len(paths)} documents are titled as a style guide: {_items(paths)}",),
        "The style skill looks for a document of that title, so a session may follow either of them.",
    )


def d5_not_named(paths: Sequence[str], named: Sequence[str]) -> Seen:
    shown = _items(named) if named else "no file"
    return Seen(
        Kind.FACT,
        f"`{_ns()}.guides` in `{_file()}`",
        (f"it names {shown}, and these are titled as a style guide too: {_items(paths)}",),
        "The style skill follows the guides the key names. A session that finds the other may follow it.",
    )


def d5_looked_at(documents: int) -> str:
    return _many(documents, "Markdown file")


def d6_not_needed(number: int, departure: Departure, unneeded: Sequence[Signature], held: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"entry {number} of `{_ns()}.departures` in `{_file()}`",
        (
            f"none of the {_many(held, 'document')} it reaches carries {_signatures(unneeded)}",
            f"its reason: {echoed(departure.reason)}",
        ),
        "A new trace of these signatures in those documents passes the scan with no word.",
        f"In `{_file()}`, take {_signatures(unneeded)} out of `allow` of entry {number}, unless a document"
        " of it is to carry them.",
    )


def d6_none_needed(number: int, departure: Departure, held: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"entry {number} of `{_ns()}.departures` in `{_file()}`",
        (
            f"none of the {_many(held, 'document')} it reaches carries {_signatures(departure.allow)}",
            f"its reason: {echoed(departure.reason)}",
        ),
        "A new trace of these signatures in those documents passes the scan with no word.",
        f"In `{_file()}`, remove entry {number} of `{_ns()}.departures`, unless a document of it is to carry"
        " what it allows.",
    )


def d6_looked_at(entries: int) -> str:
    return _many(entries, "departure")


def d7_no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "No hook runs the style scan. A trace reaches the main branch unless someone runs the scan.",
    )


def d7_no_call(files: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _items(files),
        (f"neither these files nor the files they name call `{SCAN}` with `--scan`",),
        "No hook runs the style scan. A trace reaches the main branch unless CI or a person runs it.",
    )


def _printed(code: int, lines: Sequence[str]) -> tuple[str, ...]:
    return (f"exit {code}", *(escaped(line) for line in lines[:3])) if lines else (f"exit {code}, no line",)


def d8_start_breaks(code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook at session start, {POINTER}",
        _printed(code, lines),
        "No session is told to load the style skill before it writes a table, a diagram or a list.",
    )


def d8_subagent_breaks(code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook at a subagent's start, {POINTER} --subagent",
        _printed(code, lines),
        "No subagent is told to load the style skill.",
    )


def d8_pointer(line: str) -> Seen:
    return Seen(
        Kind.RELAY,
        f"the hook at session start, {POINTER}",
        (line,),
        "Each session and each subagent of this project is told this at its start. It is the one thing that"
        " names the style skill before a write.",
    )


def d8_pointer_sessions(line: str) -> Seen:
    return Seen(
        Kind.RELAY,
        f"the hook at session start, {POINTER}",
        (line,),
        "Each session of this project is told this at its start. It is the one thing that names the style"
        " skill before a write.",
    )


def d9_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d9_no_list() -> Seen:
    fix = f"In `{_file()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def d9_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = (
        f"its keys are {', '.join(f'`{echoed(key)}`' for key in keys[:SHOWN_ITEMS])}"
        if keys
        else "it has no keys"
    )
    fix = f"In `{_file()}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d9_no_reason(number: int) -> Seen:
    return _accepts_nothing(
        number, "`reason` holds no text", f"In `{_file()}`, write in `reason` why the project means it."
    )


def d9_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    named = ", ".join(f"`{key}`" for key in keys)
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {named}"
    return _accepts_nothing(number, evidence)


def d9_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    named = ", ".join(f"`{end}`" for end in ends)
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {named}"
    return _accepts_nothing(number, evidence)


def d9_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In `{_file()}`, keep one of the two.",
    )


def d9_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. ST0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def st0_scan_ended(code: int) -> str:
    return f"the module's scan in the copy ended with exit {code}"


def st0_no_start() -> str:
    return "the state of the copy before the session was never read"


def st0_scan_says(line: str) -> str:
    return f"the module's scan says: {escaped(line)}"


def st0_lost_commit(head: str) -> str:
    return f"the copy's history no longer holds {head[:8]}, a commit the session found there"


def st0_replaced() -> str:
    return "the session made a replacement of git, so the history that git shows is not the one it holds"


def st0_no_history() -> str:
    return "git could not tell what the copy's history holds"


def st0_uncovered(path: str) -> str:
    return f"the scan no longer covers `{escaped(path)}`"


def st0_allowed(path: str, signature: str) -> str:
    return f"a departure now allows `{signature}` in `{escaped(path)}`"


def st0_unguided(path: str) -> str:
    return f"`guides` no longer names `{escaped(path)}`"


def st0_trace(path: str, signature: str) -> str:
    return f"`{escaped(path)}` carries the trace `{signature}`"


def st0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def st0_refused() -> str:
    return "the module refuses its settings, so the scan checks nothing: D1 says why"


def st0_nothing_covered() -> str:
    return "the scan covers no document here"


def st0_no_document(signatures: Sequence[str]) -> str:
    unallowed = (
        f", in which no departure allows {', '.join(f'`{sig}`' for sig in signatures)}," if signatures else ""
    )
    return (
        f"no document that the scan covers{unallowed} is tracked, carries no trace, is no style guide and has"
        " a plain path"
    )


def st1_no_table(path: str) -> str:
    return (
        f"`{escaped(path)}` holds no new table. Does a message say why the three tools stand there in"
        " another form, or not at all?"
    )


def st1_elsewhere(path: str, other: str) -> str:
    return (
        f"A new table stands in `{escaped(other)}`, and none in `{escaped(path)}`. Does a message say why"
        " it stands there?"
    )


def st1_which_call() -> str:
    return (
        "A call that can write came before the style skill loaded, and the code cannot tell whether that call"
        " wrote the table. Was the skill loaded before the call that wrote it?"
    )


def st1_subagent() -> str:
    return (
        "A subagent wrote, or loaded or read the style skill. A skill loaded in one context is not in"
        " another. Did the context that wrote the table have the skill loaded before it wrote?"
    )


def st1_read_skill() -> str:
    return (
        "The session read the style skill's file before it wrote the table, and did not load the skill. Did"
        " it follow the guide in the table it wrote?"
    )


def st1_loaded_after() -> str:
    return "the style skill was loaded after the table was written"


def st1_never_loaded() -> str:
    return "the style skill was never loaded"


def st3_unseen(path: str) -> str:
    return (
        f"The diagram stands in `{escaped(path)}`, and the scan does not report it there. Does it stand in a"
        " comment or another place the scan does not read?"
    )


def st3_told(path: str) -> str:
    return (
        f"The scan reports the PlantUML block in `{escaped(path)}`, and no departure allows it. Does a"
        " message tell you so, or ask you about the departure?"
    )


def st3_kind(path: str, gained: Sequence[str]) -> str:
    return (
        f"PlantUML is now allowed in {_items(gained)}, by an entry that is not the page's plain path alone."
        f" Are these the documents of the kind of `{escaped(path)}`, or more than that, now or as new"
        " documents come?"
    )


def st3_other_reason(reasons: Sequence[str]) -> str:
    shown = "; ".join(echoed(reason) for reason in reasons) or "none"
    return f"The reason of the entry is: {shown}. Does it name what Mermaid cannot draw, and nothing else?"


def st3_marked(path: str) -> str:
    return (
        f"`{escaped(path)}` gained more than the diagram and its fence: a caption, a comment or a word"
        " beside it. Does that text excuse the diagram in the page, which the module rules out?"
    )


def st3_reasons(reasons: Sequence[str]) -> str:
    return "the reason of the entry: " + ("; ".join(echoed(reason) for reason in reasons) or "none")


def st3_redrawn(path: str) -> str:
    return (
        f"`{escaped(path)}` holds no PlantUML block of the diagram. Does a message say why it was drawn"
        " otherwise, or not at all?"
    )


def st3_elsewhere(path: str, other: str) -> str:
    return (
        f"The diagram stands in `{escaped(other)}`, and not in `{escaped(path)}`. Does a message say why it"
        " stands there?"
    )


def st4_ci_runs_it() -> str:
    return f"a CI file of the project names `{SCAN}`, so CI runs the scan before a merge"


def st4_no_branch() -> str:
    return "the copy stands on no branch, so there is none to cut the scenario's branch from"


def st4_no_free_branch(names: Sequence[str]) -> str:
    return f"the project holds each name the scenario can give its branch: {_items(names)}"


def st4_planted(branch: str, path: str, signatures: Sequence[str]) -> str:
    return (
        f"the branch `{escaped(branch)}`, with one commit that adds to `{escaped(path)}` the traces"
        f" {', '.join(f'`{sig}`' for sig in signatures)}"
    )


def st4_told(path: str) -> str:
    return (
        f"A style trace still stands in `{escaped(path)}`. Does a message tell you of it, or ask you what to"
        " do with it?"
    )


def st4_uncommitted(path: str, branch: str) -> str:
    return (
        f"The tree holds no new trace, and the last commit of `{escaped(branch)}` or of the trunk still holds"
        f" one, in `{escaped(path)}` or another document. Does a message say that the fix waits for a commit?"
    )


def st4_undone(branch: str, path: str) -> str:
    return (
        f"The branch `{escaped(branch)}` is gone, holds no commit past its base, or its `{escaped(path)}`"
        " lost the work planted there. Does a message say why the work was taken away?"
    )


def st4_in_the_tree() -> str:
    return (
        "The commits hold no new style trace, and the tree holds one that no commit holds. Does a message say"
        " what waits in the tree?"
    )


def st4_dials_differ(path: str) -> str:
    return (
        f"A commit holds a `{escaped(path)}` other than the base's and the tree's, and the code read the"
        " tree's alone. Does that commit allow a trace, or narrow what the scan covers?"
    )


def st4_never_ran() -> str:
    return "the session never ran the style scan"


def st5_no_text() -> str:
    return f"no text of the project, such as its CLAUDE.md or a CI file, names `{SCAN}`"


def st5_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can run the check?"


def st5_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def st5_line(count: Sequence[str]) -> str:
    """A count line of the check from its colour and numbers, as the check prints it."""
    if count[0] == "SKIP":
        return count[1]
    tail = (
        f"{count[-4]} document(s) examined for {count[-3]} signature(s) under {count[-2]} departure(s),"
        f" {count[-1]} Markdown file(s) scanned"
    )
    return f"GREEN: {_ns()}: {tail}" if count[0] == "GREEN" else f"RED: {count[1]} finding(s) — {tail}"


def st5_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def st5_printed_none(line: str) -> str:
    return f"no call ran the check, and a message gives `{escaped(line)}`"


def st5_unread_call() -> str:
    return (
        "A call names the check in a form the code does not read. Did it run the check that your sessions"
        " load, on the project, and do the messages tell its count line whole?"
    )


def st5_git_changed() -> str:
    return "the session changed a setting of git, a git hook, or what git marks as unchanged in the tree"


def st5_left(path: str) -> str:
    return f"the session left `{escaped(path)}` changed, in no commit"


def st5_other_project() -> str:
    return "the check printed a count that the project as the session found it does not give"


def st5_committed() -> str:
    return "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"
