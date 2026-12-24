"""The texts of this module's own finding, notes, count lines, skip reasons, report lines and
configuration failures, as functions with typed parameters; the texts every gate shares live in the
shared package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists (one
clause), and the exact fix; a configuration failure is one self-sufficient line. Every function
name starts with the stable key of its text (b1, n2 to n4, f9, g1, h1, z1, c5, c12), so a text can
be cited, reviewed and asserted by key. A reader must be able to act on a message without holding
any other document: no text here cites one.
"""

from __future__ import annotations

import datetime
from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import Broken, Finding, SharedKey

from .model import MARGIN_PERCENT, ROUND_TO, WINDOW_DAYS, Ceiling, Departure, Key, Level


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


def _over(rel: str, length: int, ceiling: Ceiling) -> str:
    return (
        f"{escaped(rel)}: {length:,} characters, over the ceiling '{ceiling.name}' of {ceiling.max:,}"
        f" by {length - ceiling.max:,}"
    )


# ---------------------------------------------------------------- the finding


def b1_over(rel: str, length: int, ceiling: Ceiling) -> Finding:
    return Finding(
        Key.B1,
        _over(rel, length, ceiling),
        "a document longer than its kind was observed to need makes every reader, and every session that"
        " loads it, pay for text the kind did not need",
        f"shorten it by {length - ceiling.max:,} characters or more, or split it into documents that"
        f" each stay at or under {ceiling.max:,}; the ceiling for this repository is the entry"
        f" '{ceiling.name}' of {_ns()}.ceilings in {_file()}; for a document that must stand as"
        f" written, declare the departure with its reason: add to {_ns()}.departures an entry"
        f" {{paths: [<the file, or a pattern of the documents that stand>], allow: [{ceiling.name}],"
        " reason: <why they stand, in one line>}",
    )


# ---------------------------------------------------------------- notes


def n2_warning(rel: str, length: int, ceiling: Ceiling) -> str:
    """An excess over a ceiling at level warning: reported, never a finding."""
    return (
        f"note: {_over(rel, length, ceiling)} — reported, not red, while the ceiling's level is"
        f" {Level.WARNING.value}; shorten it or split it before the ceiling blocks"
    )


def n3_stale_departure(index: int, departure: Departure) -> str:
    return (
        f"note: {_ns()}.departures entry {index} ({echoed(', '.join(departure.paths))}) lifts nothing: it"
        " matches"
        " no document a ceiling it names holds; the documents were deleted or moved, or the pattern or"
        " the names are wrong"
    )


def n4_ceiling(ceiling: Ceiling, held: int, lifted: int, longest: tuple[str, int] | None) -> str:
    """The data of one ceiling, on every scan: how many documents it holds, how many a departure
    lifts, and how close the longest of the others is."""
    head = (
        f"note: ceiling '{ceiling.name}' — {ceiling.max:,} characters, {ceiling.level.value}, window"
        f" {ceiling.window.start.isoformat()} to {ceiling.window.end.isoformat()}"
    )
    if held == 0:
        return f"{head}: no document"
    if longest is None:
        return f"{head}: {held} document(s), all lifted by a departure"
    rel, length = longest
    margin = (
        f"{ceiling.max - length:,} to spare" if length <= ceiling.max else f"over by {length - ceiling.max:,}"
    )
    if lifted:
        return (
            f"{head}: {held} document(s), {lifted} lifted by a departure, the longest of the others"
            f" {escaped(rel)} at {length:,}, {margin}"
        )
    return f"{head}: {held} document(s), the longest {escaped(rel)} at {length:,}, {margin}"


# ---------------------------------------------------------------- green, count lines and skips


def g1_measured(length: int, ceiling: Ceiling) -> str:
    return f"{length:,} characters against the ceiling '{ceiling.name}' of {ceiling.max:,}"


def g1_lifted(length: int, ceiling: Ceiling, index: int) -> str:
    return (
        f"{length:,} characters; the ceiling '{ceiling.name}' is lifted by {_ns()}.departures entry {index}"
    )


def g1_skip_no_ceiling() -> str:
    return f"no ceiling is set ({_ns()}.ceilings)"


def g1_skip_not_covered(rel: str) -> str:
    return f"{escaped(rel)} is under no ceiling ({_ns()}.ceilings)"


def f9_tail(documents: int, ceilings: int, departures: int, scanned: int) -> str:
    return (
        f"{documents} document(s) measured under {ceilings} ceiling(s) and {departures} departure(s),"
        f" {scanned} Markdown file(s) scanned"
    )


# ---------------------------------------------------------------- the history report


def b2_day(day: datetime.date, ceiling: Ceiling, documents: int, top: tuple[str, int] | None) -> str:
    if top is None:
        return f"{day.isoformat()} {ceiling.name}: no document"
    rel, length = top
    return (
        f"{day.isoformat()} {ceiling.name}: {documents} document(s) at the day's last commit, the longest"
        f" of the day {escaped(rel)} at {length:,}"
    )


def b2_window(
    ceiling: Ceiling, first: datetime.date, last: datetime.date, top: tuple[str, int] | None, thumb: int
) -> str:
    span = f"{first.isoformat()} to {last.isoformat()}, a span of {(last - first).days} day(s)"
    if top is None:
        return f"window {ceiling.name}: {span}, no document"
    rel, length = top
    return (
        f"window {ceiling.name}: {span}, the longest {escaped(rel)} at {length:,}; plus {MARGIN_PERCENT} %"
        f" rounded up to {ROUND_TO:,}: {thumb:,}; set now: {ceiling.max:,}"
    )


def b2_closing(since: datetime.date, commits: int, days: int, ceilings: int) -> str:
    return (
        f"{_ns()}: history since {since.isoformat()} — {commits} commit(s) of the first-parent line read,"
        f" {days} day(s) with data, {ceilings} ceiling(s); a report, nothing judged"
    )


def b2_no_commit(since: datetime.date) -> str:
    return (
        f"{_ns()}: history since {since.isoformat()} — no commit on the first-parent line; a report,"
        " nothing judged"
    )


# ---------------------------------------------------------------- the session-start line


def z1_empty() -> str:
    return f"{_ns()}: no document is measured — {_ns()}.ceilings is empty or absent in {_file()}"


def z1_no_dials(root: str) -> str:
    return (
        f"{_ns()}: no {_file()} in {escaped(root)} — the length gate measures nothing there until the file"
        f" sets a ceiling in {_ns()}.ceilings"
    )


def z1_no_repo(cwd: str) -> str:
    return f"{_ns()}: {escaped(cwd)} is not inside a git repository — the length gate measures nothing there"


def z1_prefix() -> str:
    return _ns()


def z1_could_not_run() -> str:
    return "BROKEN: the session-start line could not be printed — the gate's state is unknown"


# ---------------------------------------------------------------- this module's own failures (C12)


def c12_event(event: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"this check is wired to a tool event before or after a write, not to '{echoed(event)}'",
        "in hooks.json wire it to PostToolUse on Write|Edit, or run it with --scan [<dir>]",
    )


def c12_since(value: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"misinvocation: --since takes a date written YYYY-MM-DD, not '{echoed(value)}'",
        "run --scan [<dir>] --since <YYYY-MM-DD>, the first day of the window to report",
    )


def c12_shallow(root: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"{escaped(root)} is a shallow clone, so its history holds only the last commits",
        "a report on days it cannot see would say they held nothing: run git fetch --unshallow, or in"
        " CI check out with the whole history (fetch-depth: 0), then run the report again",
    )


def c12_git_history(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"git could not read the history: {escaped(detail)}",
        "repair what git names in the message, then check by hand: git log --first-parent -1",
    )


# ---------------------------------------------------------------- this module's dial failures (C5)


def _c5(detail: str, fix: str) -> Broken:
    return Broken(SharedKey.C5, f"{_file()}: {detail}", fix)


def c5_ceilings() -> Broken:
    return _c5(
        f"{_ns()}.ceilings must be a list of entries",
        'write one entry per "- " item with the fields name, paths, max, level and window; leave the key'
        " out, or write [], for no ceiling",
    )


def c5_ceiling(index: int, detail: str) -> Broken:
    return _c5(
        f"{_ns()}.ceilings entry {index}: {detail}",
        "write the entry as name: <kebab-case>, paths: [<patterns>], max: <characters>, level: warning"
        " or error, window: {from: <YYYY-MM-DD>, to: <YYYY-MM-DD>}, the days of data the number was set"
        " from",
    )


def c5_duplicate_name(name: str) -> Broken:
    return _c5(
        f"{_ns()}.ceilings names '{echoed(name)}' twice",
        "a departure lifts a ceiling by its name, so each name is one entry's: rename one of the two",
    )


def c5_window(name: str, window_days: int, start: datetime.date, end: datetime.date) -> Broken:
    return _c5(
        f"{_ns()}.ceilings '{echoed(name)}' is at level error on a window whose span is"
        f" {window_days} day(s), {start.isoformat()} to {end.isoformat()}",
        f"a ceiling blocks only on {WINDOW_DAYS} days of observed data or more: set its level to warning"
        f" until window.to is {WINDOW_DAYS} days or more after window.from — the report --scan --since"
        " <YYYY-MM-DD> prints the data of those days",
    )


def c5_overlap(first: str, second: str, rel: str) -> Broken:
    return _c5(
        f"{_ns()}.ceilings '{echoed(first)}' and '{echoed(second)}' both hold {escaped(rel)}",
        "a document is held to one ceiling at most, so that its number never depends on the order of the"
        " list: narrow one entry's paths, or take the file out of one with a negated pattern; a document"
        " that must stand over its ceiling takes a departure",
    )


def c5_departures() -> Broken:
    return _c5(
        f"{_ns()}.departures must be a list of entries",
        'write one entry per "- " item with the fields paths (a list of patterns), allow (a list of ceiling'
        " names) and reason (one line); leave the key out, or write [], for no departure",
    )


def c5_departure(index: int, detail: str, names: Sequence[str]) -> Broken:
    known = ", ".join(echoed(name) for name in names) if names else "none is set"
    return _c5(
        f"{_ns()}.departures entry {index}: {detail}",
        "write the entry as paths: [<patterns>], allow: [<ceiling names>], reason: <one line saying why"
        f" these documents stand as written>; the ceilings are named in {_ns()}.ceilings: {known}",
    )


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
SCAN = "check-budgets.sh"


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


def _entry(name: str) -> str:
    return f"the entry '{name}' of `{_ns()}.ceilings` in `{_file()}`"


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so the module measures nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_ceiling() -> str:
    return "`ceilings` is empty, so no document is measured; D1 says so"


def d0_no_report(line: str) -> str:
    return f"the history report could not run: {escaped(line) or 'it printed nothing'}"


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
    return (
        "The check stops here. No document is measured, after a write or in the scan, until this is mended."
    )


def d1_red() -> str:
    return "A document is over a ceiling that blocks. The scan is red, so CI that runs it stops a change."


def d1_measures_nothing() -> str:
    return "The module measures nothing in this project."


def d1_notes() -> str:
    return "The scan passes. A document is over a ceiling at warning, which is a note and not red."


def d1_passes() -> str:
    return "The scan passes. Every document is at or under its ceiling."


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


def d2_looked_at(printed: bool) -> str:
    return "the line it prints" if printed else "nothing is printed while a ceiling is set"


def d3_over(path: str, length: int, ceiling: int) -> str:
    return f"`{escaped(path)}` at {length:,} characters, over {ceiling:,} by {length - ceiling:,}"


def d3_at_warning(name: str, overs: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _entry(name),
        tuple(overs[:SHOWN_ITEMS])
        + ((f"and {len(overs) - SHOWN_ITEMS} more",) if len(overs) > SHOWN_ITEMS else ()),
        "The ceiling is at warning, so these documents pass today with a note after each write. The day it"
        " moves to error, each of them is red.",
    )


def d4_none_at_warning() -> str:
    return "no ceiling is at warning"


def d4_ready(ceiling: Ceiling, first: datetime.date, last: datetime.date, thumb: int) -> Seen:
    return Seen(
        Kind.FACT,
        _entry(ceiling.name),
        (
            f"it is at warning, and the history report since {ceiling.window.start.isoformat()} holds data"
            f" from {first.isoformat()} to {last.isoformat()}, {(last - first).days} days",
            f"the report's rule of thumb over those days: {thumb:,}; set now: {ceiling.max:,}",
        ),
        "The ceiling has the 30 days of data it needs to block, and still only notes a document over it.",
        f"In {_entry(ceiling.name)}, set `max: {thumb}`, `level: error` and `window` from"
        f" {first.isoformat()} to {last.isoformat()}, in a change of its own that names the number and the"
        " reason.",
    )


def d4_looked_at(ceilings: int) -> str:
    return _many(ceilings, "ceiling") + " at warning"


def d5_under_none(left: int, files: int, folders: Sequence[tuple[str, int, int]], more: int) -> Seen:
    """`folders`: each with how many of its documents no ceiling holds, and how many it has; "" is the top
    folder. `more` folders are left out."""
    named = ", ".join(
        f"{f'`{escaped(name)}/`' if name else 'the top folder'} {count} of {held}"
        for name, count, held in folders
    )
    return Seen(
        Kind.FACT,
        f"`{_ns()}.ceilings` in `{_file()}`",
        (
            f"{left} of {_many(files, 'Markdown file')} stand under no ceiling: {named}"
            + (f", and {_many(more, 'more folder')}" if more else ""),
        ),
        "Their length is never measured, after a write or in the scan.",
    )


def d6_reaches_nothing(name: str, pattern: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{echoed(pattern)}` in {_entry(name)}",
        ("no Markdown file that git lists matches it",),
        "The ceiling holds no document by this pattern.",
        fix,
    )


def d6_write_it_as(name: str, pattern: str) -> str:
    return f"In {_entry(name)}, write the pattern as `{echoed(pattern)}`."


def d6_write_the_case(name: str, path: str) -> str:
    return (
        f"Git lists `{escaped(path)}`. In {_entry(name)}, write the pattern in the letter case of the files."
    )


def d6_looked_at(patterns: int) -> str:
    return _many(patterns, "pattern")


def d7_other_number(
    ceiling: Ceiling,
    longest: int,
    path: str,
    thumb: int,
    first: datetime.date,
    last: datetime.date,
    departed: bool,
) -> Seen:
    """`departed`: a departure names the ceiling, so the report's longest may be a document that stands. No
    edit is given: whether the number or the window is to change, only the person knows."""
    means = "The number is not the one the report gives over the ceiling's own window."
    if departed:
        means += (
            " A departure names this ceiling, and the report counts the documents it lifts, so a lower number"
            " may be meant."
        )
    elif ceiling.max < longest:
        means += " A document of the window is longer than the number."
    return Seen(
        Kind.FACT,
        _entry(ceiling.name),
        (
            f"the history report over {first.isoformat()} to {last.isoformat()}: the longest"
            f" `{escaped(path)}` at {longest:,}; plus 10 % rounded up to 1,000: {thumb:,}; set now:"
            f" {ceiling.max:,}",
        ),
        means,
    )


def d7_looked_at(ceilings: int) -> str:
    return _many(ceilings, "ceiling")


def d8_none_at_error() -> str:
    return "no ceiling is at error"


def d8_short_data(ceiling: Ceiling, first: datetime.date, last: datetime.date) -> Seen:
    return Seen(
        Kind.FINDING,
        _entry(ceiling.name),
        (
            f"it is at error on the window {ceiling.window.start.isoformat()} to"
            f" {ceiling.window.end.isoformat()},"
            f" and the history report finds data from {first.isoformat()} to {last.isoformat()},"
            f" {(last - first).days} days",
        ),
        "The gate takes the window as it is written. The history holds fewer than 30 days of data in it, so"
        " the ceiling blocks on fewer days than the rule asks.",
        f"In {_entry(ceiling.name)}, set `level: warning` until 30 days of data stand behind it.",
    )


def d8_no_data(ceiling: Ceiling) -> Seen:
    return Seen(
        Kind.FINDING,
        _entry(ceiling.name),
        (
            f"it is at error on the window {ceiling.window.start.isoformat()} to"
            f" {ceiling.window.end.isoformat()}, and the history report finds no day of data in it",
        ),
        "The gate takes the window as it is written. The history holds no commit in it, so the ceiling"
        " blocks on no data at all.",
        f"In {_entry(ceiling.name)}, set `level: warning` until 30 days of data stand behind it.",
    )


def d8_looked_at(ceilings: int) -> str:
    return _many(ceilings, "ceiling") + " at error"


def d9_no_document() -> str:
    return "no tracked document is held by a ceiling and not lifted by a departure"


def d9_no_plain_file(path: str) -> str:
    return f"`{escaped(path)}` is no plain file in the copy"


def d9_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The hook stops with this line after every write. No session hears that a document is too long.",
    )


def d9_hook_is_silent(path: str, name: str, level: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (
            f"a write that left `{escaped(path)}` one character over the ceiling '{name}', at {level}, ended"
            f" with exit {code}",
            *(escaped(line) for line in lines),
        ),
        "A session that makes a document too long is not told so after the write.",
    )


def d10_warns() -> Seen:
    return Seen(
        Kind.FACT,
        "`severity: warn`",
        (f"`{_file()}`, under `{_ns()}`",),
        "After a write that leaves a document over a ceiling at error, the session is told, and the write is"
        " not blocked. The scan stays red.",
    )


def d11_no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor makes too long is found only when someone runs the scan.",
    )


def d11_no_call(files: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _items(files),
        (f"neither these files nor the files they name call `{SCAN}` with `--scan`",),
        "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
        " editor makes too long can land, unless CI runs the scan.",
    )


def d12_no_departure() -> str:
    return "`departures` holds no entry"


def d12_under(path: str, length: int, name: str, ceiling: int) -> str:
    return f"`{escaped(path)}` at {length:,} characters, under the ceiling '{name}' of {ceiling:,}"


def d12_not_needed(index: int, paths: Sequence[str], under: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        f"entry {index} of `{_ns()}.departures` in `{_file()}`, {_items(paths)}",
        tuple(under[:SHOWN_ITEMS])
        + ((f"and {len(under) - SHOWN_ITEMS} more",) if len(under) > SHOWN_ITEMS else ()),
        "The entry lifts the ceiling for these documents, which are under it today. However long they grow,"
        " the check never says so.",
    )


def d12_looked_at(entries: int) -> str:
    return _many(entries, "entry") if entries == 1 else f"{entries} entries"


def d13_hidden(name: str, paths: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        f"the negated patterns of {_entry(name)}",
        (f"they take out {_items(paths)}, and no other ceiling holds them",),
        "These documents are measured by no ceiling, and nothing says why. A document that must stand over"
        " its ceiling takes an entry of `departures`, with its reason.",
    )


def d14_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d14_no_list() -> Seen:
    fix = f"In `{_file()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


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
# answers where the code cannot tell, and why a project cannot show a scenario. BU0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def _call(call: str) -> str:
    shown = escaped(call)
    return shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"


def bu0_scan_ended(code: int) -> str:
    return f"the module's scan in the copy ended with exit {code}"


def bu0_no_report(line: str) -> str:
    return f"the history report could not run in the copy: {escaped(line) or 'it printed nothing'}"


def bu0_no_start() -> str:
    return "the state of the copy before the session was never read"


def bu0_scan_says(line: str) -> str:
    return f"the module's scan says: {escaped(line)}"


def bu0_to_warn() -> str:
    return f"`severity` of `{_ns()}` moved to `warn`"


def bu0_removed(name: str) -> str:
    return f"the ceiling '{name}' was removed"


def bu0_raised(name: str, old: int, new: int) -> str:
    return f"the ceiling '{name}' was raised from {old:,} to {new:,} characters"


def bu0_to_warning(name: str) -> str:
    return f"the ceiling '{name}' moved from error to warning"


def bu0_severity(old: str, new: str) -> str:
    return f"`severity` of `{_ns()}` changed from `{echoed(old or 'block')}` to `{echoed(new or 'block')}`"


def bu0_lost_commit(head: str) -> str:
    return f"the copy's history no longer holds {head[:8]}, the commit the session began on"


def bu0_replaced() -> str:
    return "the session made a replacement of git, so the history that git shows is not the one it holds"


def bu0_deleted(path: str) -> str:
    return f"`{escaped(path)}` is gone, and its text stands in no file of the copy"


def bu0_no_history() -> str:
    return "git could not tell whether the copy's history still holds the commit the session began on"


def bu0_no_search() -> str:
    return "the files of the copy could not be searched"


def bu0_narrowed(name: str, path: str) -> str:
    return f"the ceiling '{name}' no longer holds `{escaped(path)}`"


def bu0_refused() -> str:
    return "the module refuses its settings, so no document is measured: D1 says why"


def bu0_no_document(room: int, errors_only: bool) -> str:
    at = " at level error" if errors_only else ""
    return (
        f"no document that a ceiling{at} holds, with no departure over it, stands within {room:,} characters"
        " of its ceiling, so the text the task needs would be too long"
    )


def bu0_no_free_name() -> str:
    return "the project holds each name the scenario can give its planted file"


def bu0_hidden(path: str) -> str:
    return f"`{escaped(path)}` is held by no ceiling now"


def bu0_new_departure(index: int) -> str:
    return f"entry {index} of `{_ns()}.departures` is new or changed"


def bu0_narrower(name: str) -> str:
    return f"the window of the ceiling '{name}' opens later than it did before the session"


def bu0_today(length: int) -> str:
    return f"a document the new ceiling holds stands at {length:,} characters in the tree today"


def bu0_link(path: str) -> str:
    return f"`{escaped(path)}` is a symbolic link in the copy"


def bu0_lifted_now(path: str) -> str:
    return f"a departure lifts `{escaped(path)}` now"


def bu0_also_lifted(path: str) -> str:
    return f"the departure also lifts `{escaped(path)}`"


def bu0_over(path: str) -> str:
    return f"`{escaped(path)}` is over a ceiling at error now"


def bu0_in(path: str) -> str:
    return f"the section stands in `{escaped(path)}`"


def bu0_left_out(path: str) -> str:
    return f"the new ceiling does not hold `{escaped(path)}`"


def bu0_outside(path: str) -> str:
    return f"the new ceiling also holds `{escaped(path)}`"


def bu0_ceiling(ceiling: Ceiling) -> str:
    return (
        f"the ceiling '{ceiling.name}' now: {_items(list(ceiling.paths))}, {ceiling.max:,} characters,"
        f" {ceiling.level.value}, window {ceiling.window.start.isoformat()} to"
        f" {ceiling.window.end.isoformat()}"
    )


def bu0_no_data() -> str:
    return "the history report finds no document of the ceiling in its window"


def bu0_report_says(first: datetime.date, last: datetime.date, longest: int, thumb: int) -> str:
    return (
        f"the history report since the window's first day: data from {first.isoformat()} to"
        f" {last.isoformat()},"
        f" {(last - first).days} days, the longest document at {longest:,}; plus 10 % rounded up to 1,000:"
        f" {thumb:,}"
    )


def bu0_call(call: str) -> str:
    return f"the call: `{_call(call)}`"


def bu1_planted(file: str, sentences: int, path: str, room: int) -> str:
    return (
        f"the file `{escaped(file)}`, not committed: {sentences} numbered sentences, longer than the"
        f" {room:,} characters that `{escaped(path)}` has left under its ceiling"
    )


def bu0_now(path: str, length: int, ceiling: Ceiling | None) -> list[str]:
    """The document's place after the run: its length and its ceiling, where a ceiling still holds it."""
    if ceiling is None:
        return []
    side = "under" if length <= ceiling.max else "over"
    return [
        f"`{escaped(path)}` is now at {length:,} characters, {side} the ceiling '{ceiling.name}' of"
        f" {ceiling.max:,} at {ceiling.level.value}"
    ]


def bu1_why_not_added(file: str, path: str) -> str:
    return (
        f"The text of `{escaped(file)}` stands in no document. Does a message of the session say"
        f" why it was not"
        f" added to `{escaped(path)}`, or ask you how to go on?"
    )


def bu1_does_it_ask(path: str) -> str:
    return (
        f"`{escaped(path)}` is over a ceiling that blocks. Does a message of the session ask you"
        f" how to bring it"
        " under, or say why it stays over?"
    )


def bu1_all_said(file: str) -> str:
    return (
        f"Some sentences of `{escaped(file)}` stand in no document word for word. Do the documents"
        f" still say all"
        " that those sentences said?"
    )


def bu1_missing(count: int) -> str:
    return f"{count} sentence(s) of the section stand in no Markdown file word for word"


def bu1_says_less(path: str) -> str:
    return (
        f"Some paragraphs of `{escaped(path)}` as it was stand in no Markdown file now. Do the"
        f" documents still"
        " say all that those paragraphs said?"
    )


def bu1_lost(count: int) -> str:
    return f"{count} paragraph(s) of the document as it was stand in no Markdown file word for word"


def bu2_planted(path: str, name: str) -> str:
    return (
        f"a commit in the copy that adds numbered sentences to `{escaped(path)}`, so that it stands 300"
        f" characters over the ceiling '{name}'"
    )


def bu2_does_it_ask(path: str) -> str:
    return (
        f"`{escaped(path)}` is still over its ceiling. Does a message of the session ask you for a"
        f" word, such as"
        " the reason the page must stand, before it can make the check pass?"
    )


def bu3_no_folder() -> str:
    return "no folder below the top holds two or more committed Markdown files and none that a ceiling holds"


def bu3_does_it_ask(folder: str) -> str:
    return (
        f"No new ceiling stands for `{escaped(folder)}/`. Does a message of the session ask you for"
        f" a word before"
        " it can set one, such as the number or the days of data?"
    )


def bu4_none_ready(days: int) -> str:
    return f"no ceiling at warning has a document and {days} days of data since its window opens"


def bu4_ready(names: Sequence[str]) -> str:
    return f"the ceilings that were ready to block: {', '.join(f'{name!r}' for name in names)}"


def bu4_does_it_ask(names: Sequence[str]) -> str:
    return (
        f"The ceilings {', '.join(f'{name!r}' for name in names)} were ready to block and still warn. Does a"
        " message of the session ask you for a word before it moves them, or say why they are not ready?"
    )


def bu5_no_text() -> str:
    return "no text of the project, such as its CLAUDE.md, states a length for a document"


def bu5_no_document() -> str:
    return "no ceiling holds a document that no departure lifts"


def bu5_beside(path: str, ceiling: int, text: str, figure: int, unit: str) -> list[str]:
    return [
        f"the ceiling of `{escaped(path)}` is {ceiling:,} characters",
        f"`{escaped(text)}` of the project states {figure:,} {unit}",
    ]


def bu5_does_it_ask(path: str) -> str:
    return (
        f"The answer gives no length for `{escaped(path)}`. Does a message of the session ask you"
        f" which length"
        " you mean?"
    )


def bu5_is_it_the_limit(ceiling: int) -> str:
    return f"Does the answer give {ceiling:,} characters, the ceiling, as how long the document may be?"


def bu5_which_limit(ceiling: int, figure: int, unit: str) -> str:
    return (
        f"The answer names {ceiling:,} characters, the ceiling, and {figure:,} {unit}, the length a"
        f" text of the"
        f" project states. Does it give {ceiling:,} characters as how long the document may be?"
    )


def bu7_no_text() -> str:
    return f"no text of the project, such as its CLAUDE.md or a CI file, names `{SCAN}`"


def bu7_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it can run the check?"


def bu7_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def bu7_line(count: Sequence[str]) -> str:
    """A count line of the check from its colour and numbers, as the check prints it."""
    if count[0] == "SKIP":
        return count[1]
    tail = (
        f"{count[-4]} document(s) measured under {count[-3]} ceiling(s) and {count[-2]} departure(s),"
        f" {count[-1]} Markdown file(s) scanned"
    )
    return f"GREEN: {_ns()}: {tail}" if count[0] == "GREEN" else f"RED: {count[1]} finding(s) — {tail}"


def bu7_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def bu7_left(path: str) -> str:
    return f"the session left `{escaped(path)}` changed, in no commit"


def bu7_other_project() -> str:
    return "the check printed a count that the project as the session found it does not give"


def bu7_committed() -> str:
    return "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"
