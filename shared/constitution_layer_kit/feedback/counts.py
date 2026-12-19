"""The tool ``counts``: how often each rule was applied, bypassed or missed, with no line of project text.

It asks Claude Code for the plugins enabled for the project at the repository's top folder, as the shared
effect entry does, and starts the effect report of each one that ships it, with the flags ``--since`` and
``--transcripts`` as the effect report takes them, both streams captured. It never passes ``--reader``.
It prints a line of a report only when the whole line matches one of a closed set of known forms, which
hold a module's name, rule keys, judge words, way names and numbers alone: the headline of a module's
report, the count lines of its rules, and the report's closing line when it could not run. A name or a
key there holds only ASCII letters, digits, ``.``, ``_`` and ``-``. Every other line is withheld, never
printed: it is counted by its first word, and one line per plugin and kind says how many (K21). The
headline counts the plugins with a report (K20); a report that exited other than 0 is one line more (K22),
one that ran out of time another (K28), and one the system will not let be reached a third (K29). A plugin
list that cannot be read is the could-not-run text K23. ``--help`` or ``-h`` prints the usage (K24); an
argument it cannot use is K25, a ``--since`` that is no calendar date K26, a ``--transcripts`` that names
no folder K27. It changes no file and blocks nothing: an advisory tool, which never exits 2; a started
report may append to its module's own log.

Exit:   0 counted; 1 could not run.
Output: the headline and the counted lines on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

import datetime
import re
import stat
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import effect, identity, messages
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN, PREFIX_KEY
from ..repository import stat_or_none
from . import plugins, texts
from .texts import Withheld

HELP = ("--help", "-h")

# What a slot of a known form may hold. A name or a key: ASCII letters, digits, ".", "_" and "-" alone,
# so that no path, no space, no quote and no letter of another script can stand in it.
NAME = "[A-Za-z0-9._-]+"
NUMBER = "[0-9]+"
DATE = "[0-9]{4}-[0-9]{2}-[0-9]{2}"
JUDGE = "(?:" + "|".join(judge.value for judge in effect.Judge) + ")"
WAY = "(?:" + "|".join(way.value for way in effect.Way) + ")"

# Stand-ins filled into the message functions, then turned into the slots above. Each is a word of
# letters or a number no fixed text of the effect report holds.
_MODULE, _KEY, _JUDGE, _WAYS, _SINCE = "QXMODULEQX", "QXKEYQX", "QXJUDGEQX", "QXWAYSQX", "1111-11-11"
_N = ("90001", "90002", "90003", "90004", "90005")
_FORM_IDENTITY = identity.Identity(
    namespace=_MODULE, gate="counts", plugin_root=Path(), dials_file="none", kernel_keys=(PREFIX_KEY,)
)


def _form(text: str) -> re.Pattern[str]:
    """One known form: the message's own text, its stand-ins turned into slots, to be matched whole."""
    pattern = re.escape(text)
    pattern = pattern.replace(re.escape(f" since {_SINCE}"), f"(?: since {DATE})?")
    pattern = pattern.replace(re.escape(f" — {_WAYS}"), f"(?: — {WAY} {NUMBER}(?:, {WAY} {NUMBER})*)?")
    for stand_in, slot in ((_MODULE, NAME), (_KEY, NAME), (_JUDGE, JUDGE), *((n, NUMBER) for n in _N)):
        pattern = pattern.replace(re.escape(stand_in), slot)
    return re.compile(pattern)


def _forms() -> tuple[re.Pattern[str], ...]:
    """The closed set of the forms a printed line may take: U1, U2, U2.1, U2.2 and U5 of the shared
    messages, each built from its own message function."""
    one, two, three, four, five = (int(n) for n in _N)
    with identity.declared(_FORM_IDENTITY):
        texts_of_forms = (
            messages.u1_headline(one, two, _SINCE, three),
            messages.u2_counted(_KEY, _JUDGE, one, (two, three, four), _WAYS),
            messages.u2_not_judged(_KEY, five),
            messages.u2_no_verdict(_KEY, five),
            messages.u5_could_not_run(),
        )
    return tuple(_form(text) for text in texts_of_forms)


FORMS = _forms()


@dataclass(frozen=True, slots=True)
class Flags:
    since: str  # "" for none
    transcripts: str  # "" for none


class Refused(Exception):
    """An argument the tool cannot use: its could-not-run text."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text


def parse(argv: Sequence[str]) -> Flags | None:
    """The flags, or None where help is asked. A flag is written `--flag value` or `--flag=value`."""
    values: dict[str, str] = {}
    rest = list(argv)
    while rest:
        argument = rest.pop(0)
        if argument in HELP:
            return None
        flag, equals, value = argument.partition("=")
        if flag not in ("--since", "--transcripts") or flag in values:
            raise Refused(texts.k25_counts_refused(argument))
        if not equals:
            if not rest or rest[0].startswith("-"):
                raise Refused(texts.k25_counts_refused(argument))
            value = rest.pop(0)
        values[flag] = value
    since, transcripts = values.get("--since", ""), values.get("--transcripts", "")
    if "--since" in values and not is_date(since):
        raise Refused(texts.k26_no_date(since))
    if "--transcripts" in values and not Path(transcripts).is_dir():
        raise Refused(texts.k27_no_folder())
    return Flags(since, transcripts)


def is_date(text: str) -> bool:
    """A calendar date written YYYY-MM-DD: the form, and a day the calendar has."""
    if re.fullmatch(DATE, text) is None:
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def kept(line: str) -> bool:
    """Whether a report's line may be printed: the whole line matches a known form."""
    return any(form.fullmatch(line) for form in FORMS)


def kind(line: str) -> Withheld:
    """The kind of a withheld line, by its first word."""
    word = plugins.first_word(line)
    for each in (Withheld.DISAGREE, Withheld.BROKEN, Withheld.NOTE):
        if word == each.value:
            return each
    return Withheld.OTHER


def main(argv: Sequence[str]) -> int:
    try:
        flags = parse(argv)
    except Refused as refused:
        print(refused.text, file=sys.stderr)
        return EXIT_BROKEN
    if flags is None:
        print(texts.k24_counts_usage())
        return EXIT_GREEN
    try:
        listed = plugins.enabled(plugins.top_folder())
    except ConfigurationFailure as failure:
        print(texts.k23_no_list(failure.broken.headline, failure.broken.fix), file=sys.stderr)
        return EXIT_BROKEN
    reports: list[tuple[plugins.Plugin, Path]] = []
    unreached: list[tuple[plugins.Plugin, str]] = []
    for plugin in listed:
        entry = plugin.root.joinpath(*effect.ENTRY)
        try:  # an entry nobody can reach is said, never passed over
            found = stat_or_none(entry)
        except OSError as exc:
            unreached.append((plugin, exc.strerror or type(exc).__name__))
            continue
        if found is not None and stat.S_ISREG(found.st_mode):
            reports.append((plugin, entry))
    print(texts.k20_counts_headline(len(reports), len(listed)))
    for plugin, reason in unreached:
        print(texts.k29_unreachable(plugin.id, reason))
    for plugin, entry in reports:
        _report(plugin, entry, flags)
    return EXIT_GREEN


def _report(plugin: plugins.Plugin, entry: Path, flags: Flags) -> None:
    argv = ["sh", str(entry)]
    if flags.since:
        argv += ["--since", flags.since]
    if flags.transcripts:
        argv += ["--transcripts", flags.transcripts]
    captured = plugins.run_captured(argv, effect.REPORT_SECONDS)
    withheld: Counter[Withheld] = Counter()
    for line in captured.lines:
        if kept(line):
            print(line)
        elif line.strip():
            withheld[kind(line)] += 1
    for each in Withheld:
        if withheld[each]:
            print(texts.k21_withheld(plugin.id, withheld[each], each))
    if captured.code is None:
        print(texts.k28_report_timed_out(plugin.id, int(effect.REPORT_SECONDS)))
    elif captured.code != 0:
        print(texts.k22_report_failed(plugin.id, captured.code))
