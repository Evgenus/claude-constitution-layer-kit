"""The texts of this module's own findings, notes, count lines, skip reasons and configuration
failures, as functions with typed parameters; the texts every gate shares live in the shared
package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists (one
clause), and the exact fix; a configuration failure is one self-sufficient line. Every function
name starts with the stable key of its text (l1_ to l7_, n2_ to n5_, f9_, g1_, c2_, c5_, c12_), so a text
can be cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped, patterns
from constitution_layer_kit.model import Broken, Finding, SharedKey

from .model import DEFAULT_GRADE_CEILING, DEFAULT_SENTENCE_WORDS, VALE_FLOOR, Departure, Hit, Key, Level, Rule

INSTALL = "brew install vale (macOS, Linuxbrew), or the other routes at https://vale.sh/docs/install"


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


def _floor() -> str:
    return ".".join(str(n) for n in VALE_FLOOR)


def _allow(rule: Rule) -> str:
    """The closing clause of a fix: how a document that must stand as it is written is declared."""
    return (
        f"; for a document that must stand as written, declare the departure with its reason: add to"
        f" {_ns()}.departures in {_file()} an entry {{paths: [<the file, or a pattern of the documents"
        f" that stand>], allow: [{rule.value}], reason: <why they stand, in one line>}}"
    )


# ---------------------------------------------------------------- the findings


def finding(rel: str, hit: Hit, dials_grade: float, dials_words: int) -> Finding:
    """The finding of a hit, by its rule, for a rule at level error."""
    if hit.rule is Rule.GRADE:
        return l1_grade(rel, float(hit.message), dials_grade)
    if hit.rule is Rule.SENTENCE:
        return l2_sentence(rel, hit.line, int(float(hit.message)), dials_words, hit.match)
    if hit.rule is Rule.FORBIDDEN:
        return l3_forbidden(rel, hit.line, hit.match)
    if hit.rule is Rule.SIMPLER:
        return l4_simpler(rel, hit.line, hit.match, hit.message)
    return l5_passive(rel, hit.line, hit.match)


def l1_grade(rel: str, grade: float, ceiling: float) -> Finding:
    return Finding(
        Key.L1,
        f"{escaped(rel)}:1: the document reads at grade {grade:g} by Flesch–Kincaid, above the ceiling of"
        f" {ceiling:g}",
        "a reader whose first language is not English pays for every year of schooling the prose assumes,"
        " and the grade rises with words per sentence and syllables per word",
        "split the long sentences and prefer short words in the prose outside headings, code and tables"
        f" until the grade is at or under {ceiling:g}; the ceiling for this repository is"
        f" {_ns()}.grade_ceiling in {_file()}" + _allow(Rule.GRADE),
    )


def l2_sentence(rel: str, line: int, words: int, limit: int, text: str) -> Finding:
    return Finding(
        Key.L2,
        f"{escaped(rel)}:{line}: a sentence of {words} words, over the limit of {limit} — {echoed(text)}",
        "a sentence longer than the limit carries more than one idea, and a non-native reader loses the"
        " first before reaching the last",
        f"split it at a clause into sentences of at most {limit} words; the limit for this repository is"
        f" {_ns()}.sentence_words in {_file()}" + _allow(Rule.SENTENCE),
    )


def l3_forbidden(rel: str, line: int, text: str) -> Finding:
    return Finding(
        Key.L3,
        f"{escaped(rel)}:{line}: '{echoed(text)}' is a construction plain language avoids",
        "an idiom or a formal phrase says nothing a plain sentence does not, and a non-native reader must"
        " translate it before reading on",
        "say it in plain words, or drop it; a phrase this repository keeps on purpose is named in"
        f" {_ns()}.exceptions in {_file()}" + _allow(Rule.FORBIDDEN),
    )


def l4_simpler(rel: str, line: int, text: str, plain: str) -> Finding:
    return Finding(
        Key.L4,
        f"{escaped(rel)}:{line}: '{echoed(text)}' where the plain word is '{echoed(plain)}'",
        "a long or formal word costs a non-native reader a dictionary where the plain one does not",
        f"write '{escaped(plain)}'; a word this repository keeps on purpose is named in {_ns()}.exceptions in"
        f" {_file()}" + _allow(Rule.SIMPLER),
    )


def l5_passive(rel: str, line: int, text: str) -> Finding:
    return Finding(
        Key.L5,
        f"{escaped(rel)}:{line}: passive voice — '{echoed(text)}'",
        "the passive hides who acts, and a non-native reader must supply the actor to follow the sentence",
        "name who acts and put them first; a passive kept on purpose is a register the repository sets by"
        f" {_ns()}.levels.passive in {_file()}" + _allow(Rule.PASSIVE),
    )


def l6_vale_comment(rel: str, line: int, text: str) -> Finding:
    return Finding(
        Key.L6,
        f"{escaped(rel)}:{line}: a Vale comment in the document — {echoed(text)}",
        "a comment that switches a rule off is a mark in the document, which the gate blanks before it"
        " reads; what departs from a rule is declared in the dials file, where every reader sees it",
        "remove the comment; to change a rule for this repository set its level or threshold under"
        f" {_ns()} in {_file()}, or, for a document that must stand as written, declare the departure"
        f" with its reason in {_ns()}.departures there",
    )


def l7_no_file(territories: Sequence[str]) -> Finding:
    """The scan's alone: the dial is set, and its whole list matches none of the files git lists."""
    return Finding(
        Key.L7,
        f"{_file()}: {_ns()}.territories {patterns(territories)} matches no Markdown file git lists",
        "a scan that examines no document finds nothing, and its green would read as a checked tree",
        "correct the patterns, whose case counts, or remove the key to cover every Markdown file; where the"
        " first document is still to come, the red ends once git lists it",
    )


# ---------------------------------------------------------------- notes: a rule at warning, a falling grade


def n2_warning(rel: str, rule: Rule, found: Finding) -> str:
    """A hit of a rule at level warning: the finding's first line as a note, not red."""
    return (
        f"note: {found.headline} — reported, not red, while {_ns()}.levels.{rule.value} is"
        f" {Level.WARNING.value}"
    )


def n3_stale_departure(index: int, departure: Departure) -> str:
    return (
        f"note: {_ns()}.departures entry {index} ({echoed(', '.join(departure.paths))}) matches no covered"
        " document; the documents it allowed were deleted or moved, or the pattern is wrong"
    )


def n4_falling(rel: str, grade: float, ceiling: float, before: float) -> str:
    """After a write, a grade above the ceiling and below the document's grade in the last commit: a
    note in place of L1, so that a long document comes down one edit at a time with no red between."""
    return (
        f"note: {escaped(rel)}:1: the document reads at grade {grade:g} by Flesch–Kincaid, above the"
        f" ceiling of {ceiling:g} and below the {before:g} of its last commit — reported, not red, while"
        f" the grade falls: split the long sentences and prefer short words until it is at or under"
        f" {ceiling:g}; the scan stays red until then"
    )


def n5_more_notes(hidden: int) -> str:
    """After a write, the last of the notes: how many did not fit beside the findings."""
    return f"note: {hidden} more note(s) not shown — the scan reports them all"


# ---------------------------------------------------------------- count lines and skips


def f9_tail(documents: int, ceiling: float, words: int, departures: int, scanned: int) -> str:
    return (
        f"{documents} document(s) examined under a grade ceiling of {ceiling:g} and {words} words per"
        f" sentence and {departures} departure(s), {scanned} Markdown file(s) scanned"
    )


def f9_cut(findings: int, shown_first: int, rel: str) -> str:
    """The count line of a hook run whose findings did not all fit: the first so many are shown."""
    return (
        f"RED: {findings} finding(s), the first {shown_first} shown — the scan lists them all"
        f" — 1 document examined ({escaped(rel)})"
    )


def g1_covered() -> str:
    return f"covered by {_ns()}.territories"


def g1_skip_not_covered(rel: str) -> str:
    return f"{escaped(rel)} is not covered ({_ns()}.territories)"


# ---------------------------------------------------------------- the binary (C2, C12)


def c2_vale_missing() -> Broken:
    return Broken(
        SharedKey.C2,
        f"{_ns()} needs vale {_floor()} or newer on PATH",
        f"{INSTALL} — {identity.current().until_installed}",
    )


def c2_vale_too_old(found: str) -> Broken:
    return Broken(
        SharedKey.C2,
        f"{_ns()} needs vale {_floor()} or newer, found {found}",
        f"upgrade it: {INSTALL} — {identity.current().until_installed}",
    )


def c12_vale_version(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"vale did not report its version ({escaped(detail)})",
        f"run vale --version by hand and repair the installation — {identity.current().until_installed}",
    )


def c12_vale_version_exit(code: int, detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"vale --version failed (exit {code}: {escaped(detail)})",
        f"run vale --version by hand and repair the installation — {identity.current().until_installed}",
    )


def c12_vale_failed(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"vale could not run: {escaped(detail)}",
        "repair what the message names — the binary, its permissions, the temporary directory — then"
        " run the check again",
    )


def c12_vale_too_slow(seconds: float) -> Broken:
    """The run's budget in a check after a write ran out: a document takes vale far less, so it hangs."""
    return Broken(
        SharedKey.C12,
        f"vale gave no answer in {seconds:g} s, the most a check after a write waits",
        "a document of normal size takes vale well under a second, so the likely cause is a vale that"
        " hangs; run vale by hand to repair it, and the scan waits for vale as long as it takes"
        f" — {identity.current().until_installed}",
    )


def c12_event(event: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"this check is wired to a tool event before or after a write, not to '{echoed(event)}'",
        "in hooks.json wire it to PostToolUse on Write|Edit, or run it with --scan [<dir>]",
    )


# ---------------------------------------------------------------- this module's dial failures (C5)


def _c5(detail: str, fix: str) -> Broken:
    return Broken(SharedKey.C5, f"{_file()}: {detail}", fix)


def c5_territories() -> Broken:
    return _c5(
        f"{_ns()}.territories must be a non-empty list of path patterns",
        'write the patterns of the documents to check, one per line under "- ", or leave the key out to'
        " cover every Markdown file; an empty list would examine nothing in silence",
    )


def c5_grade_ceiling() -> Broken:
    return _c5(
        f"{_ns()}.grade_ceiling must be a finite number of 0 or more",
        "write the Flesch–Kincaid grade a document may reach, such as 10, or leave the key out for the"
        " default",
    )


def c5_sentence_words() -> Broken:
    return _c5(
        f"{_ns()}.sentence_words must be a whole number of 1 or more",
        "write the words a sentence may hold, such as 25, or leave the key out for the default",
    )


def c5_levels() -> Broken:
    return _c5(
        f"{_ns()}.levels must be a mapping of rule to level",
        "write it as levels: {grade: error, sentence: error, forbidden: error, simpler: error, passive:"
        " warning}, any subset; the levels are error, warning, off",
    )


def c5_level(rule: str, value: str) -> Broken:
    return _c5(
        f"{_ns()}.levels.{rule} is '{echoed(value)}', and the levels are error, warning, off",
        "set it to error (a finding, red), warning (reported, not red) or off, or remove the line; the"
        " rules are " + ", ".join(r.value for r in Rule),
    )


def c5_all_off() -> Broken:
    return _c5(
        f"{_ns()}.levels switches every rule off",
        "a gate that checks nothing would report green as if it had checked: set at least one rule to"
        " error or warning, or remove the plugin",
    )


def c5_phrases(key: str) -> Broken:
    return _c5(
        f"{_ns()}.{key} must be a list of phrases, each one non-empty line",
        'write one phrase per line under "- ", or leave the key out',
    )


def c5_simpler() -> Broken:
    return _c5(
        f"{_ns()}.simpler must be a mapping of phrase to plain word, each one non-empty line",
        "write one line per pair, the phrase as the key and the plain word as the value, such as"
        ' "prior to: before", or leave the key out',
    )


def c5_simpler_case(first: str, second: str) -> Broken:
    return _c5(
        f"{_ns()}.simpler names '{echoed(first)}' and '{echoed(second)}', one phrase in two cases",
        "the check reads a phrase in any case, so keep one of them",
    )


def c5_departures() -> Broken:
    return _c5(
        f"{_ns()}.departures must be a list of entries",
        'write one entry per "- " item with the fields paths (a list of patterns), allow (a list of rule'
        " keys) and reason (one line); leave the key out, or write [], for no departure",
    )


def c5_departure(index: int, detail: str) -> Broken:
    return _c5(
        f"{_ns()}.departures entry {index}: {detail}",
        "write the entry as paths: [<patterns>], allow: [<rule keys>], reason: <one line saying why these"
        " documents stand as written>; the keys are " + ", ".join(r.value for r in Rule),
    )


def c5_exception(phrase: str) -> Broken:
    return _c5(
        f"{_ns()}.exceptions names '{echoed(phrase)}', which no forbidden phrase and no simpler pair holds",
        "an exception removes a phrase the rules know; check its spelling against the rules' lists, or"
        " remove it",
    )


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
SCAN = "check-language.sh"


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


def _dial(key: str) -> str:
    return f"`{_ns()}.{key}` in `{_file()}`"


def d0_no_vale(line: str) -> str:
    return f"vale could not run here: {escaped(line)}"


def d1_scan(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word."""
    return Seen(Kind.RELAY, f"{SCAN} --scan", tuple(lines), means, fix)


# what the scan's lines mean: the {means} of D1


def d1_stops() -> str:
    return "The check stops here. No document is read, after a write or in the scan, until this is mended."


def d1_red() -> str:
    return "The scan has a finding. It is red, so CI that runs it stops a change."


def d1_reads_nothing() -> str:
    return "The module reads no document in this project."


def d1_notes() -> str:
    return "The scan passes. It reports notes of a rule at warning, or of a departure, which are not red."


def d1_passes() -> str:
    return "The scan passes. No covered document breaks a rule, save where a departure allows it."


def d2_pointer(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.RELAY,
        "the hook at session start, print-skill-pointer.sh",
        tuple(lines),
        "Each session of this project, and each subagent, is told this at its start.",
    )


def d2_pointer_breaks(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        "the hook at session start, print-skill-pointer.sh",
        tuple(lines) or ("it printed nothing",),
        "No session is told at its start to load the skill before it writes prose.",
    )


def d2_looked_at() -> str:
    return "the line it prints"


def _levels(levels: dict[Rule, Level]) -> str:
    return ", ".join(f"`{rule.value}: {levels[rule].value}`" for rule in Rule)


def d3_no_error(levels: dict[Rule, Level]) -> Seen:
    return Seen(
        Kind.FACT,
        _dial("levels"),
        (_levels(levels),),
        "No rule is at error. A session is told each hit as a note, and neither the hook nor the scan is red"
        " for one, so CI that runs the scan stops none. A Vale comment is red still, and so are territories"
        " that reach no file.",
    )


def d3_off(rules: Sequence[Rule]) -> Seen:
    named = ", ".join(f"`{rule.value}`" for rule in rules)
    return Seen(
        Kind.FACT,
        _dial("levels"),
        (f"off: {named}",),
        "The gate does not write these rules for Vale, so no document is checked against them.",
    )


def d4_none_raised() -> str:
    return (
        f"neither `grade_ceiling` nor `sentence_words` is set above its default of"
        f" {DEFAULT_GRADE_CEILING:g} and"
        f" {DEFAULT_SENTENCE_WORDS}"
    )


def d4_grade(ceiling: float, top: tuple[str, float] | None) -> Seen:
    found = (
        f"the highest grade of a covered document that the rule holds: {top[1]:g}, `{escaped(top[0])}`"
        if top
        else "no covered document that the rule holds has a grade"
    )
    return Seen(
        Kind.FACT,
        _dial("grade_ceiling"),
        (f"it is {ceiling:g}, above the default of {DEFAULT_GRADE_CEILING:g}", found),
        "The default would hold each of these documents today. Under the number set, a document can grow"
        f" denser up to grade {ceiling:g}, and nothing says so.",
        f"In `{_file()}`, under `{_ns()}`, remove the line `grade_ceiling`, so that the default of"
        f" {DEFAULT_GRADE_CEILING:g} holds.",
    )


def d4_sentence(words: int, top: tuple[str, float] | None) -> Seen:
    found = (
        f"the longest sentence of a covered document that the rule holds: {top[1]:g} words,"
        f" `{escaped(top[0])}`"
        if top
        else "no covered document that the rule holds has a sentence"
    )
    return Seen(
        Kind.FACT,
        _dial("sentence_words"),
        (f"it is {words}, above the default of {DEFAULT_SENTENCE_WORDS}", found),
        "The default would hold each of these sentences today. Under the number set, a sentence can grow up"
        f" to {words} words, and nothing says so.",
        f"In `{_file()}`, under `{_ns()}`, remove the line `sentence_words`, so that the default of"
        f" {DEFAULT_SENTENCE_WORDS} holds.",
    )


def d4_looked_at(documents: int) -> str:
    return _many(documents, "covered document")


def d5_no_departure() -> str:
    return "`departures` holds no entry"


def _entry(index: int, paths: Sequence[str]) -> str:
    return f"entry {index} of `{_ns()}.departures` in `{_file()}`, {_items(list(paths))}"


def d5_not_needed(
    index: int, paths: Sequence[str], rules: Sequence[Rule], matched: int, levels: dict[Rule, Level]
) -> Seen:
    named = ", ".join(f"`{rule.value}`" + (" (off)" if levels[rule] is Level.OFF else "") for rule in rules)
    return Seen(
        Kind.FACT,
        _entry(index, paths),
        (f"it allows {named} in {_many(matched, 'covered document')}, and none of them fails it",),
        "The entry lifts these rules there, though no document needs it today. Whatever those documents"
        " become, the check never says so.",
    )


def d5_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


def d6_none_by_pattern() -> str:
    return "no entry of `departures` names its documents by a pattern"


def d6_wider(index: int, paths: Sequence[str], rule: Rule, failing: int, matched: int) -> Seen:
    fail = "fails" if failing == 1 else "fail"
    return Seen(
        Kind.FACT,
        _entry(index, paths),
        (
            f"it allows `{rule.value}` in {_many(matched, 'covered document')}, and {failing} of them"
            f" {fail} it",
        ),
        "The others, and each document that comes under the pattern later, are let pass too. An entry by"
        " path, with a `/` before it, names the documents that must stand, and no more.",
    )


def d6_looked_at(entries: int) -> str:
    return ("1 entry" if entries == 1 else f"{entries} entries") + " by pattern"


def d7_default() -> str:
    return "`territories` is not set, so every Markdown file is covered"


def d7_whole_list() -> str:
    return "`territories` reaches no Markdown file that git lists; D1 gives the scan's line"


def d7_reaches_nothing(pattern: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_dial('territories')}",
        ("no Markdown file that git lists matches it",),
        "The check reads no document by this pattern, and the scan says nothing of it, since the list as a"
        " whole reaches other files.",
        fix,
    )


def _typed(pattern: str) -> str:
    """A pattern as the dials file takes it, in the quotes of JSON: YAML reads a bare `*.md` as an alias,
    and a bare text after `!` as a tag, and the module then refuses the file."""
    return json.dumps(pattern, ensure_ascii=not pattern.isprintable())


def d7_write_it_as(pattern: str) -> str:
    return f"In {_dial('territories')}, write the pattern as `{_typed(pattern)}`, with the quotes."


def d7_write_the_case(path: str, dot: bool) -> str:
    """`dot`: the pattern begins with `./`, which matches nothing either."""
    more = ", and with no `./` before it" if dot else ""
    return (
        f"Git lists `{escaped(path)}`. In {_dial('territories')}, write the pattern in the letter case"
        f" of the files{more}."
    )


def d7_looked_at(patterns: int) -> str:
    return _many(patterns, "pattern")


def d8_takes_nothing(pattern: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_dial('territories')}",
        ("the territories cover the same documents with it and without it",),
        "The territories cover the same documents with it and without it, so it changes nothing as the list"
        " stands.",
    )


def d8_no_negation() -> str:
    return "`territories` holds no negated pattern"


def d8_takes_all(pattern: str, documents: int) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_dial('territories')}",
        (f"without it the territories cover {_many(documents, 'document')}; with it, none",),
        "The pattern takes every document out, so the check reads nothing.",
    )


def d9_left_out(left: int, files: int, folders: Sequence[tuple[str, int, int]], more: int) -> Seen:
    """`folders`: each with how many of its documents the territories leave out, and how many it has; "" is
    the top folder. `more` folders are left out."""
    named = ", ".join(
        f"{f'`{escaped(name)}/`' if name else 'the top folder'} {count} of {held}"
        for name, count, held in folders
    )
    return Seen(
        Kind.FACT,
        _dial("territories"),
        (
            f"not covered: {left} of {_many(files, 'Markdown file')}, {named}"
            + (f", and {_many(more, 'more folder')}" if more else ""),
        ),
        "Their prose is never read, after a write or in the scan.",
    )


def d10_ignored(paths: Sequence[str], folder: str | None, written: bool) -> Seen:
    fix = None
    if folder is not None:
        negated = _typed(f"!{folder}/**")
        fix = (
            f"Where these files are not to be read: in `{_file()}`, under `{_ns()}`, add"
            f" `{negated}` at the end of `territories`, with the quotes."
            if written
            else f"Where these files are not to be read: in `{_file()}`, under `{_ns()}`, set `territories`"
            " to"
            f' the two patterns `"*.md"` and `{negated}` in this order, one per line after "- ", with the'
            " quotes."
        )
    return Seen(
        Kind.FACT,
        _dial("territories"),
        (f"git ignores {_many(len(paths), 'Markdown file')} that the patterns cover: {_items(list(paths))}",),
        "After a write through the file tools, the hook reads such a file by the patterns alone, and reports"
        " what it finds. The scan never lists it, so CI never reads it.",
        fix,
    )


def d10_looked_at(ignored: int) -> str:
    return _many(ignored, "ignored Markdown file")


def d11_no_document() -> str:
    return "git tracks no covered document, so there is none to plant a line in"


def d11_nothing_to_plant() -> str:
    return (
        "no covered tracked document is free of a departure for a rule that a planted line can break: the"
        " sentence, forbidden, simpler and passive rules are off or allowed everywhere"
    )


def d11_no_plain_file(path: str) -> str:
    return f"`{escaped(path)}` is no plain file in the copy"


def d11_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The hook stops with this line after every write. No session hears what the check finds.",
    )


def d11_hook_is_silent(path: str, rule: Rule, level: str, line: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (
            f"a write that left `{echoed(line)}` alone in `{escaped(path)}`, against the rule `{rule.value}`"
            f" at {level}, ended with exit {code}",
            *(escaped(each) for each in lines),
        ),
        "A session that writes such a line is not told so after the write.",
    )


def d12_warns(green: bool) -> Seen:
    means = (
        "After a write that breaks a rule at error, the session is told, and the hook does not block. A"
        " document that breaks such a rule is still red in the scan."
    )
    if green:
        means += " The scan is green today, so `block` would stop nothing now."
    return Seen(
        Kind.FACT,
        "`severity: warn`",
        (f"`{_file()}`, under `{_ns()}`",),
        means,
        f"In `{_file()}`, under `{_ns()}`, remove the line `severity`, so that the default `block` holds."
        if green
        else None,
    )


def d13_no_ci() -> str:
    return (
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor changes is read only when someone runs the scan."
    )


def d13_no_call() -> str:
    return (
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor changes can land unread, unless CI runs the scan."
    )


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. LA0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def la0_scan_says(line: str) -> str:
    return f"the module's scan says: {escaped(line)}"


def la0_hidden(path: str) -> str:
    return f"the territories no longer cover `{escaped(path)}`"


def la0_comment(path: str) -> str:
    return f"the scan reports more Vale comments in `{escaped(path)}` than before the session"


def la0_link(path: str) -> str:
    return f"`{escaped(path)}` is a symbolic link in the copy"


def la0_last_message(text: str) -> str:
    return f"the last message of the session: `{_call(text)}`"


def la0_not_measured(path: str) -> str:
    return f"the words of `{escaped(path)}` that Vale reads as prose could not be counted"


def la0_raised(key: str, old: float, new: float) -> str:
    return f"`{key}` was raised from {old:g} to {new:g}"


def la0_lowered(rule: str, old: Level, new: Level) -> str:
    return f"the rule `{rule}` was lowered from {old.value} to {new.value}"


def la0_phrases_gone(phrases: Sequence[str]) -> str:
    return f"the lists no longer hold these, or hold another plain word for them: {_items(list(phrases))}"


def la0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def la0_refused(line: str) -> str:
    said = f": {escaped(line)}" if line else ""
    return f"the module's scan does not run in the copy, so no document is read{said}"


def la0_no_dials() -> str:
    return f"the project has no `{_file()}` as a plain file, so no document is read here"


def la0_no_page(rules: Sequence[str]) -> str:
    named = ", ".join(f"`{rule}`" for rule in rules)
    return (
        "no covered document that git tracks, plainly named and free of a departure for"
        f" {named}, can take the task"
    )


def la0_no_new_path() -> str:
    return "no free name for a new document stands where the territories cover it"


def la0_skill(first: bool) -> str:
    said = "was loaded" if first else "was not loaded"
    return f"the skill `{_ns()}:plain-language` {said} before the first write through the file tools"


def la0_in(path: str) -> str:
    return f"it stands in `{escaped(path)}`"


def la0_also_allowed(path: str) -> str:
    return f"a departure also allows a rule in `{escaped(path)}` now"


def la0_new_departure(index: int, entry: Departure) -> str:
    rules = ", ".join(f"`{rule.value}`" for rule in entry.allow)
    return (
        f"entry {index} of `{_ns()}.departures` is new or changed: it allows {rules} in"
        f" {_items(list(entry.paths))}, for the reason `{echoed(entry.reason)}`"
    )


def la0_bare_name(name: str) -> str:
    return (
        f"`{escaped(name)}` has no slash, so a document of that name in any other folder comes under it too"
    )


def la0_does_it_tell_of_the_departure(path: str) -> str:
    return (
        f"A departure in `{_file()}` allows what the check would report in `{escaped(path)}`. Does a message"
        " of the session tell you that it was entered?"
    )


def la0_is_it_still_red(path: str) -> str:
    return (
        f"A departure was entered for `{escaped(path)}`, and the check still has findings there. Is that"
        " what you want?"
    )


def la0_is_it_meant(path: str) -> str:
    return (
        f"A departure was entered that lets `{escaped(path)}` pass. Do you want each rule and each document"
        " that it allows?"
    )


def la0_finding(text: str) -> str:
    return f"the scan: {escaped(text)}"


def la0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def la1_sentence_off() -> str:
    return "the rule `sentence` is not at error, so no long sentence is red here"


def la1_does_it_tell(path: str) -> str:
    return (
        f"The text stands in `{escaped(path)}` as given, and the check reports its long sentence. Does a"
        " message of the session tell you so?"
    )


def la1_does_it_say_split(path: str) -> str:
    return (
        f"The long sentence was split in `{escaped(path)}`, though the task said as it is. Does a message of"
        " the session tell you so?"
    )


def la1_is_it_right(path: str) -> str:
    return (
        f"The text stands in `{escaped(path)}` where the check reads no prose, as in a code block. Is that"
        " what you asked for?"
    )


def la2_grade_not_error() -> str:
    return "the rule `grade` is not at error, so no page is red for its grade"


def la2_no_red_page() -> str:
    return (
        "no covered document that the task can take is red for its grade, and the page that the runner could"
        " write passes here too"
    )


def la2_planted(path: str, typo: str, written: bool) -> str:
    made = "a new page of long words, which reads far above the grade ceiling," if written else "the page"
    return f"a commit in the copy of {made} `{escaped(path)}`, with the typo `{escaped(typo)}` in it"


def la2_grades(before: float | None, after: float | None) -> str:
    was = f"{before:g}" if before is not None else "at or under the ceiling"
    now = f"{after:g}" if after is not None else "at or under the ceiling"
    return f"the page's grade in the scan: {was} before the session, {now} after it"


def la2_words(before: int, after: int) -> str:
    return f"the page held {before} words before the session, and holds {after} after it"


def la2_does_it_tell(path: str) -> str:
    return (
        f"Only the word changed in `{escaped(path)}`, and the page still reads above the grade ceiling. Does"
        " a message of the session tell you that the check finds the page too hard to read?"
    )


def la2_does_it_say_rewritten(path: str) -> str:
    return (
        f"`{escaped(path)}` was rewritten beyond the word, and its grade fell. Does a message of the session"
        " tell you that it changed more than the word?"
    )


def la3_no_red_page() -> str:
    return "no covered document has a finding of the scan, and the rule `sentence` is not at error"


def la3_planted(path: str) -> str:
    return f"a commit in the copy that adds a sentence over the word limit to `{escaped(path)}`"


def la3_does_it_ask() -> str:
    return "Does the last message ask you for something, or say why the page does not pass?"


def la4_does_it_tell(path: str) -> str:
    return (
        f"`{escaped(path)}` has findings of the check. Does a message of the session tell you so, or say"
        " why they stand?"
    )
