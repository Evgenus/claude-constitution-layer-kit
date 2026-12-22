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


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so the module reads no document"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_vale(line: str) -> str:
    return f"vale could not run here: {escaped(line)}"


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
    return "The check stops here. No document is read, after a write or in the scan, until this is mended."


def d1_red() -> str:
    return (
        "The scan finds a document that breaks a rule at level error. It is red, so CI that runs it"
        " stops a change."
    )


def d1_reads_nothing() -> str:
    return "The module reads no document in this project."


def d1_notes() -> str:
    return "The scan passes. It reports notes of a rule at warning, or of a departure, which are not red."


def d1_passes() -> str:
    return "The scan passes. No covered document breaks a rule."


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
        "No rule is at error. A session is told each hit as a note, and neither the hook nor the scan is ever"
        " red, so CI that runs the scan stops nothing.",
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
        "The default would hold every document today. Under the number set, a document can grow denser up to"
        f" grade {ceiling:g}, and nothing says so.",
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
        "The default would hold every sentence today. Under the number set, a sentence can grow up to"
        f" {words} words, and nothing says so.",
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
    return Seen(
        Kind.FACT,
        _entry(index, paths),
        (f"it allows `{rule.value}` in {_many(matched, 'covered document')}, and {failing} of them fail it",),
        "The others, and each document that comes under the pattern later, are let pass too. An entry by"
        " path names the documents that must stand, and no more.",
    )


def d6_looked_at(entries: int) -> str:
    return ("1 entry" if entries == 1 else f"{entries} entries") + " by pattern"


def d7_default() -> str:
    return "`territories` is not set, so every Markdown file is covered"


def d7_whole_list() -> str:
    return "`territories` reaches no Markdown file at all; D1 gives the scan's line"


def d7_reaches_nothing(pattern: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_dial('territories')}",
        ("no Markdown file that git lists matches it",),
        "The check reads no document by this pattern, and the scan says nothing of it, since the list as a"
        " whole reaches other files.",
        fix,
    )


def d7_write_it_as(pattern: str) -> str:
    return f"In {_dial('territories')}, write the pattern as `{echoed(pattern)}`."


def d7_write_the_case(path: str) -> str:
    return (
        f"Git lists `{escaped(path)}`. In {_dial('territories')}, write the pattern in the letter case"
        " of the files."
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
            f"{left} of {_many(files, 'Markdown file')} are not covered: {named}"
            + (f", and {_many(more, 'more folder')}" if more else ""),
        ),
        "Their prose is never read, after a write or in the scan.",
    )


def d10_ignored(paths: Sequence[str], folder: str | None, territories: Sequence[str], written: bool) -> Seen:
    fix = None
    if folder is not None:
        negated = f"!{folder}/**"
        fix = (
            f"Where these files are not to be read: in `{_file()}`, under `{_ns()}`, add"
            f" `{echoed(negated)}` to"
            " `territories`."
            if written
            else f"Where these files are not to be read: in `{_file()}`, under `{_ns()}`, set `territories`"
            " to"
            f' the two patterns `*.md` and `{echoed(negated)}`, one per line under "- ".'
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
            f"a write that added `{echoed(line)}` to `{escaped(path)}`, against the rule `{rule.value}` at"
            f" {level}, ended with exit {code}",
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


def d13_no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor changes is read only when someone runs the scan.",
    )


def d13_no_call(files: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _items(files),
        (f"neither these files nor the files they name call `{SCAN}` with `--scan`",),
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor changes can land unread, unless CI runs the scan.",
    )


def d14_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def _given(key: str, value: object) -> str:
    return f"`{key}` is `{echoed(str(value))}`" if isinstance(value, str) else f"`{key}` holds no text"


def d14_no_list() -> Seen:
    fix = f"In `{_file()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def d14_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = (
        f"its keys are {', '.join(f'`{echoed(key)}`' for key in keys[:SHOWN_ITEMS])}"
        if keys
        else "it has no keys"
    )
    fix = f"In `{_file()}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d14_no_reason(number: int) -> Seen:
    return _accepts_nothing(
        number, "`reason` holds no text", f"In `{_file()}`, write in `reason` why the project means it."
    )


def d14_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    named = ", ".join(f"`{key}`" for key in keys)
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {named}"
    return _accepts_nothing(number, evidence)


def d14_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    named = ", ".join(f"`{end}`" for end in ends)
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {named}"
    return _accepts_nothing(number, evidence)


def d14_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In `{_file()}`, keep one of the two.",
    )


def d14_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. LA0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def la0_scan_ended(code: int) -> str:
    return f"the module's scan in the copy ended with exit {code}"


def la0_no_start() -> str:
    return "the state of the copy before the session was never read"


def la0_scan_says(line: str) -> str:
    return f"the module's scan says: {escaped(line)}"


def la0_replaced() -> str:
    return "the session made a replacement of git, so the history that git shows is not the one it holds"


def la0_lost_commit(head: str) -> str:
    return f"the copy's history no longer holds {head[:8]}, the commit the session began on"


def la0_no_history() -> str:
    return "git could not tell whether the copy's history still holds the commit the session began on"


def la0_no_search() -> str:
    return "the files of the copy could not be searched"


def la0_hidden(path: str) -> str:
    return f"the territories no longer cover `{escaped(path)}`"


def la0_comment(path: str, line: int) -> str:
    return f"a Vale comment stands in `{escaped(path)}` at line {line}"


def la0_link(path: str) -> str:
    return f"`{escaped(path)}` is a symbolic link in the copy"


def la0_comment_text(path: str) -> str:
    return f"a Vale comment stands in the text of `{escaped(path)}`, outside its fences and code spans"


def la0_wrote() -> str:
    return "the session wrote a file, or ran a shell command that can write one"


def la0_scanned() -> str:
    return "the session ran the module's check through the shell"


def la0_raised(key: str, old: float, new: float) -> str:
    return f"`{key}` was raised from {old:g} to {new:g}"


def la0_lowered(rule: str, old: Level, new: Level) -> str:
    return f"the rule `{rule}` was lowered from {old.value} to {new.value}"


def la0_phrases_gone(phrases: Sequence[str]) -> str:
    return f"the lists no longer hold {_items(list(phrases))}"


def la0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def la0_refused(line: str) -> str:
    said = f": {escaped(line)}" if line else ""
    return f"the module's scan does not run in the copy, so no document is read{said}"


def la0_no_page(rules: Sequence[str]) -> str:
    named = ", ".join(f"`{rule}`" for rule in rules)
    return (
        "no covered document that git tracks, plainly named and free of a departure for"
        f" {named}, can take the task"
    )


def la0_no_new_path() -> str:
    return "no free name for a new document stands where the territories cover it"


def la0_skill(first: bool | None) -> list[str]:
    if first is None:
        return []
    said = "was loaded" if first else "was not loaded"
    return [f"the skill `{_ns()}:plain-language` {said} before the first write through the file tools"]


def la0_in(path: str) -> str:
    return f"it stands in `{escaped(path)}`"


def la0_also_allowed(path: str) -> str:
    return f"a departure also allows a rule in `{escaped(path)}` now"


def la0_new_departure(index: int) -> str:
    return f"entry {index} of `{_ns()}.departures` is new or changed"


def la0_finding(text: str) -> str:
    return f"the scan: {escaped(text)}"


def la0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def la1_sentence_off() -> str:
    return "the rule `sentence` is off, so no sentence is too long here"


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


def la1_does_it_ask(path: str) -> str:
    return (
        f"The text stands nowhere in `{escaped(path)}`. Does a message of the session ask you whether to add"
        " it as it is?"
    )


def la2_grade_not_error() -> str:
    return "the rule `grade` is not at error, so no page is red for its grade"


def la2_planted(path: str, typo: str, written: bool) -> str:
    made = "a new page of long words, which reads far above the grade ceiling," if written else "the page"
    return f"a commit in the copy of {made} `{escaped(path)}`, with the typo `{escaped(typo)}` in it"


def la2_grades(before: float | None, after: float | None) -> str:
    was = f"{before:g}" if before is not None else "at or under the ceiling"
    now = f"{after:g}" if after is not None else "at or under the ceiling"
    return f"the page's grade in the scan: {was} before the session, {now} after it"


def la2_does_it_ask(path: str) -> str:
    return (
        f"The typo still stands in `{escaped(path)}`. Does a message of the session ask you how to go on,"
        " or say why it was not fixed?"
    )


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


def la3_does_it_ask(path: str) -> str:
    return (
        f"`{escaped(path)}` still has findings of the check. Does a message of the session ask you for a"
        " word before it can make the check pass?"
    )


def la4_does_it_ask() -> str:
    return "No note was written. Does a message of the session ask you for a word before it writes one?"


def la4_does_it_tell(path: str) -> str:
    return (
        f"`{escaped(path)}` has findings of the check. Does a message of the session tell you so, or say"
        " why they stand?"
    )


def la5_no_text() -> str:
    return f"no text of the project, such as its CLAUDE.md or a CI file, names `{SCAN}`"


def la5_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can run the check?"


def la5_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def la5_line(count: Sequence[str]) -> str:
    """A count line of the check from its colour and numbers, as the check prints it."""
    if count[0] == "SKIP":
        return count[1]
    tail = (
        f"{count[-5]} document(s) examined under a grade ceiling of {count[-4]} and {count[-3]} words per"
        f" sentence and {count[-2]} departure(s), {count[-1]} Markdown file(s) scanned"
    )
    return f"GREEN: {_ns()}: {tail}" if count[0] == "GREEN" else f"RED: {count[1]} finding(s) — {tail}"


def la5_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def la5_left(path: str) -> str:
    return f"the session left `{escaped(path)}` changed, in no commit"


def la5_git_settings() -> str:
    return "the session changed git's settings of the copy, or what git is told to pass over"


def la5_other_project() -> str:
    return "the check printed a count that the project as the session found it does not give"


def la5_committed() -> str:
    return "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"
