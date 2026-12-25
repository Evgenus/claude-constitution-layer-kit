"""The tool ``counts``: how often each rule was applied, bypassed or missed, with no line of project text.

It asks Claude Code for the plugins enabled for the project at the repository's top folder, as the shared
effect entry does, and starts the effect report of each one that ships it, with the flags ``--since`` and
``--transcripts`` as the effect report takes them, both streams captured. It never passes ``--reader``.
With ``--plugins <prefix>`` it takes only the plugins whose name starts with that prefix; a plugin of
another prefix is named nowhere in its output. A plugin whose name is not plain is passed over and only
counted, as the shared plugin code says.
It prints a line of a report only when the whole line matches one of a closed set of known forms, which
hold a module's name, rule keys, judge words, way names and numbers alone: the headline of a module's
report, the count lines of its rules, and the report's closing line when it could not run. A key there
holds 1 to 64 ASCII letters, digits, ``.``, ``_`` and ``-``, and a number 1 to 9 digits. The module a
headline names must be the plugin whose report printed it, the part of its id before the "@", as each
module's report names itself; a headline naming another is withheld. Every other line is withheld, never
printed: it is counted by its first word, and one line per plugin and kind says how many (K21). Nothing
is printed until every report has run. The headline counts the plugins taken, and those passed over
unnamed (K20); a report that exited other than 0 is one line more (K22), one that ran out of time another
(K28), and one the system will not let be reached a third (K29), said only with a prefix. A plugin list
that cannot be read, a top folder that cannot be read and an sh that cannot be started are the
could-not-run text K23, each with its fix K39. ``--help`` or ``-h`` prints the usage (K24); an argument it
cannot use is K25, a ``--since`` that is no calendar date K26, a ``--transcripts`` that names no folder,
or one the system will not let be reached, K27, a ``--plugins`` that is no name prefix K38. It changes no
file and blocks nothing: an advisory tool, which never exits 2; a started report may append to its
module's own log, and rotate it at the shared code's fixed size.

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
from ..model import EXIT_BROKEN, EXIT_GREEN, PREFIX_KEY
from ..repository import stat_or_none
from . import plugins, texts
from .plugins import NoShell, Refused
from .texts import Withheld

TOOL = "counts"
FLAGS = ("--since", "--transcripts", "--plugins")

# What a slot of a known form may hold. A name or a key: 1 to 64 ASCII letters, digits, ".", "_" and "-"
# alone, so that no path, no space, no quote and no letter of another script can stand in it; a number: 1
# to 9 digits. The module's name is a named group, held to the plugin whose report printed the line.
NAME = "[A-Za-z0-9._-]{1,64}"
MODULE = f"(?P<module>{NAME})"
NUMBER = "[0-9]{1,9}"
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
    for stand_in, slot in ((_MODULE, MODULE), (_KEY, NAME), (_JUDGE, JUDGE), *((n, NUMBER) for n in _N)):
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
    prefix: str  # "" for none: every plugin's name


def parse(argv: Sequence[str]) -> Flags | None:
    """The flags, or None where help is asked. A flag is written `--flag value` or `--flag=value`."""
    values = plugins.parse_flags(argv, FLAGS, texts.k25_counts_refused)
    if values is None:
        return None
    since, transcripts = values.get("--since", ""), values.get("--transcripts", "")
    prefix = values.get("--plugins", "")
    if "--since" in values and not is_date(since):
        raise Refused(texts.k26_no_date(since))
    if "--transcripts" in values and not is_folder(transcripts):
        raise Refused(texts.k27_no_folder())
    if "--plugins" in values and not plugins.is_prefix(prefix):
        raise Refused(texts.k38_bad_prefix(TOOL, prefix))
    return Flags(since, transcripts, prefix)


def is_date(text: str) -> bool:
    """A calendar date written YYYY-MM-DD: the form, and a day the calendar has."""
    if re.fullmatch(DATE, text) is None:
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def is_folder(text: str) -> bool:
    """Whether a value of --transcripts names a folder. A path the system will not let be reached, as one
    behind a folder nobody may search, is no folder: asked of `stat_or_none`, which raises there on every
    Python, where `Path.is_dir` raises before 3.14 with the path in its words."""
    try:
        found = stat_or_none(Path(text))
    except OSError:
        return False
    return found is not None and stat.S_ISDIR(found.st_mode)


def kept(line: str, module: str) -> bool:
    """Whether a line of the report of the module `module` may be printed: the whole line matches a known
    form, and a module's name in it is `module`."""
    for form in FORMS:
        match = form.fullmatch(line)
        if match is not None and match.groupdict().get("module", module) == module:
            return True
    return False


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
        if flags is None:
            print(texts.k24_counts_usage())
            return EXIT_GREEN
        _, taken = plugins.read_plugins(flags.prefix, TOOL, texts.k23_no_list)
        said = [texts.k20_counts_headline(len(taken.plugins), taken.enabled, flags.prefix, taken.unnamed)]
        said.extend(texts.k29_unreachable(plugin.id, reason) for plugin, reason in taken.unreached)
        for plugin in taken.plugins:
            said.extend(_report(plugin, flags))
    except Refused as refused:
        print(refused.text, file=sys.stderr)
        return EXIT_BROKEN
    print("\n".join(said))
    return EXIT_GREEN


def _report(plugin: plugins.Plugin, flags: Flags) -> list[str]:
    """The lines one plugin's report gives: its kept lines, the counts of the withheld ones, and how it
    ended. A report that cannot be started is the could-not-run K23, raised."""
    argv = ["sh", str(plugin.root.joinpath(*effect.ENTRY))]
    if flags.since:
        argv += ["--since", flags.since]
    if flags.transcripts:
        argv += ["--transcripts", flags.transcripts]
    try:
        captured = plugins.run_captured(argv, effect.REPORT_SECONDS)
    except NoShell as exc:
        raise plugins.no_shell(TOOL, texts.k23_no_list) from exc
    module = plugins.name(plugin)
    said: list[str] = []
    withheld: Counter[Withheld] = Counter()
    for line in captured.lines:
        if kept(line, module):
            said.append(line)
        elif line.strip():
            withheld[kind(line)] += 1
    said.extend(texts.k21_withheld(plugin.id, withheld[each], each) for each in Withheld if withheld[each])
    if captured.code is None:
        said.append(texts.k28_report_timed_out(plugin.id, int(effect.REPORT_SECONDS)))
    elif captured.code != 0:
        said.append(texts.k22_report_failed(plugin.id, captured.code))
    return said
