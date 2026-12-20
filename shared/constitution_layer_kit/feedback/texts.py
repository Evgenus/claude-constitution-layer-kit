"""Every text the feedback tools print, in one place, as functions with typed parameters.

Each function's name starts with the stable key of its text, a key that starts with ``K``: ``k1_`` to
``k9_`` the entry itself, ``k10_`` to ``k19_`` the tool ``text``, ``k20_`` to ``k29_`` ``counts``,
``k30_`` to ``k39_`` ``gates``, ``k40_`` to ``k49_`` ``tasks``, ``k50_`` to ``k59_`` ``write`` and
``k60_`` to ``k69_`` ``check``; a later text takes the next free key of its tool's tens, and where those
are full the first free key of the tens after ``k69_``, as ``k70_`` of ``tasks`` and ``k71_`` and ``k72_``
of ``write``. A refusal states what failed, why the rule exists in one clause, and the exact fix; a
could-not-run text is one self-sufficient line. A plugin is printed by the part of its id before ``@``,
never by its marketplace's name. No text cites a document.

The instruction text the tool ``text`` prints is package data, read here once at import, so that a
package built without it fails at its first import and never later, in the middle of a run.
"""

from __future__ import annotations

import unicodedata
from enum import StrEnum
from importlib.resources import files

from ..messages import echoed, escaped

ENTRY = "python3 -m constitution_layer_kit.feedback"  # the one entry, as a session types it
DISTRIBUTION = "constitution-layer-kit"
TEXT = files("constitution_layer_kit.feedback").joinpath("text.md").read_text(encoding="utf-8")

# The six tools, in the order the usage lists them, each with its one line.
_TOOL_LINES = {
    "text": "print the instruction text to paste into a fresh session",
    "counts": "count each rule's moments by the effect reports, and withhold any line of project text",
    "gates": "run every check of each enabled plugin with --scan, and count its lines by verdict word",
    "tasks": "list the newest finished units of work from git, for the session's eyes only",
    "write": "write one section of the feedback file, its text on standard input",
    "check": "search the feedback file for the project's own words, paths, addresses and links",
}
TOOLS: tuple[str, ...] = tuple(_TOOL_LINES)


class Withheld(StrEnum):
    """The kinds of line `counts` withholds, each counted on a line of its own per plugin."""

    DISAGREE = "DISAGREE"
    BROKEN = "BROKEN"
    NOTE = "note"
    OTHER = "other"


class Section(StrEnum):
    """The closed list of the feedback file's sections, in the file's order."""

    RUN = "run"
    SETUP = "setup"
    COUNTS = "counts"
    GATES = "gates"
    TASKS = "tasks"
    FRICTION = "friction"
    WORKED = "worked"
    ANSWERS = "answers"
    NOT_READ = "not-read"


class Hit(StrEnum):
    """The kinds of word `check` finds in a feedback file."""

    REPOSITORY = "repository name"
    TOP_LEVEL = "top-level name"
    REMOTE = "remote"
    BRANCH = "branch name"
    TAG = "tag name"
    AUTHOR = "author"
    PATH = "path"
    ADDRESS = "address"
    LINK = "link"


def plugin_name(plugin: str) -> str:
    """A plugin as every text prints it: the part of its id before ``@``, never its marketplace's name."""
    return escaped(plugin.partition("@")[0])


def _sections() -> str:
    return ", ".join(str(section) for section in Section)


# ---------------------------------------------------------------- the entry (K1-K9)


def k1_usage() -> str:
    """K1. What the entry prints for ``--help``, ``-h`` or no argument: the six tools, one line each."""
    width = max(len(tool) for tool in TOOLS)
    lines = [f"usage: {ENTRY} <tool> [--help]"]
    lines.extend(f"  {tool.ljust(width)}  {line}" for tool, line in _TOOL_LINES.items())
    lines.append("Each tool takes --help. Exit codes: 0 done, 1 could not run, 2 refused or found.")
    return "\n".join(lines)


def k2_unknown_tool(tool: str) -> str:
    """K2. The refusal of a first argument that names no tool."""
    return (
        f"BROKEN: feedback has no tool '{echoed(tool)}' — fix: run {ENTRY} with one of {', '.join(TOOLS)},"
        f" or {ENTRY} --help"
    )


def k3_could_not_run(tool: str) -> str:
    """K3. The closing line the entry prints after a tool that could not run."""
    return (
        f"BROKEN: the feedback tool {echoed(tool)} could not run — nothing was done; the line above says why"
    )


def k4_unexpected(tool: str, exception: str) -> str:
    """K4. A tool that stopped on an exception nobody planned for: the tool and the exception's type alone,
    never its message, which can hold a path of the project."""
    return (
        f"BROKEN: the feedback tool {echoed(tool)} stopped on an unexpected {echoed(exception)}; its message"
        " is not shown, since it can hold a path of the project — fix: run the tool again; if it fails the"
        " same way, write in the section not-read of the feedback file, in general words, that this tool"
        " could not run"
    )


# ---------------------------------------------------------------- the tool text (K10-K19)


def k10_version(version: str) -> str:
    """K10. The first line of the tool ``text``: the distribution and its version."""
    return f"{DISTRIBUTION} {escaped(version)}: the instruction text of the feedback tools"


def k11_text_usage() -> str:
    """K11. What ``text --help`` prints."""
    return (
        f"usage: {ENTRY} text [--help]\n"
        "  prints the version of the package on its first line, then the instruction text to paste into a"
        " fresh session"
    )


def k12_text_refused(argument: str) -> str:
    """K12. The refusal of an argument the tool ``text`` does not take."""
    return (
        f"BROKEN: text takes no argument '{echoed(argument)}' — fix: run {ENTRY} text with no argument,"
        f" or {ENTRY} text --help"
    )


# ---------------------------------------------------------------- the tool counts (K20-K29)


# The detail of K23 and K35 where the repository's top folder cannot be found: fixed, since the shared
# text's own names the path asked about and can carry git's own words.
TOP_UNREAD = "the repository's top folder cannot be read"
# The detail of K23 and K35 where sh cannot be started.
NO_SH = "sh, the POSIX shell that starts each plugin's scripts, could not be started"


def _unnamed(unnamed: int) -> str:
    """The clause of K20 and K30 that counts the plugins passed over unnamed; empty where there is none."""
    if not unnamed:
        return ""
    return (
        f"; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII"
        " letters, digits, '.', '_' and '-', or, with no prefix given, the effect report cannot be reached"
    )


def k20_counts_headline(reports: int, enabled: int, prefix: str, unnamed: int) -> str:
    """K20. The headline of ``counts``: how many plugins it takes, of how many enabled; ``prefix`` is the
    value of ``--plugins``, empty for none; ``unnamed`` the plugins passed over and never named: an entry
    that cannot be reached where no prefix was given, or a name that is not plain."""
    named = f", named with the prefix {prefix}" if prefix else ""
    return (
        f"COUNTS: {reports} plugin(s) taken — enabled for this project, shipping an effect report{named} — of"
        f" {enabled} enabled{_unnamed(unnamed)}"
    )


def k21_withheld(plugin: str, n: int, kind: Withheld) -> str:
    """K21. One plugin's withheld lines of one kind: how many, never what they said."""
    return (
        f"withheld: {plugin_name(plugin)}: {n} line(s) of the kind {kind}, since a line of no known form"
        " could hold project text"
    )


def k22_report_failed(plugin: str, code: int) -> str:
    """K22. A plugin's effect report that exited other than 0. It says no more than holds when the report
    printed nothing but the closing line of a known form: a line that says why is withheld if there is one."""
    return (
        f"note: the effect report of {plugin_name(plugin)} exited {code}; a line that says why, if it printed"
        " one, is withheld, since no known form holds one"
    )


def k23_no_list(detail: str, fix: str) -> str:
    """K23. ``counts`` could not run: the plugin list cannot be read, the repository's top folder cannot be
    read, or sh cannot be started. `detail` is `k23_list_unread` for the list, `TOP_UNREAD` for the top
    folder and `NO_SH` for sh, so that no path and no word of git's stands in it; `fix` is the matching K39,
    a person's act outside the session."""
    return f"BROKEN: counts: {escaped(detail)} — fix: {fix}"


def k23_list_unread(error: str) -> str:
    """K23. The detail of K23 and K35 where the plugin list cannot be read: fixed, with the error's type
    alone, since the shared text's message can name a path."""
    return f"the plugin list could not be read ({escaped(error)})"


def k24_counts_usage() -> str:
    """K24. What ``counts --help`` prints."""
    return (
        f"usage: {ENTRY} counts [--since <YYYY-MM-DD>] [--transcripts <dir>] [--plugins <prefix>] [--help]\n"
        "  starts the effect report of every enabled plugin that ships one, and prints only its lines of a"
        " known form, which hold a module's name, rule keys and numbers alone\n"
        "  --since        count only what stands on that day or later\n"
        "  --transcripts  a folder of session transcripts, for the sessions whose transcript no log names\n"
        "  --plugins      take only the plugins whose name starts with this prefix"
    )


def k25_counts_refused(argument: str) -> str:
    """K25. An argument ``counts`` cannot use: no flag of it, a flag without its value, or a flag twice."""
    return (
        f"BROKEN: counts cannot use the argument '{echoed(argument)}': it is no flag of counts, a flag"
        f" without its value, or a flag given twice — fix: run {ENTRY} counts [--since <YYYY-MM-DD>]"
        f" [--transcripts <dir>] [--plugins <prefix>], or {ENTRY} counts --help"
    )


def k26_no_date(since: str) -> str:
    """K26. A ``--since`` that is no calendar date: not of the form, or a day the calendar does not have."""
    return (
        f"BROKEN: counts: --since '{echoed(since)}' is no date — fix: write the date as YYYY-MM-DD, a day the"
        " calendar has, such as 2026-12-01"
    )


def k27_no_folder() -> str:
    """K27. A ``--transcripts`` that names no folder; the value is not echoed, since it is a path."""
    return (
        "BROKEN: counts: the value of --transcripts is no folder — fix: name the folder that holds this"
        " project's session transcripts, the *.jsonl files"
    )


def k28_report_timed_out(plugin: str, seconds: int) -> str:
    """K28. A plugin's effect report that ran out of time."""
    return (
        f"note: the effect report of {plugin_name(plugin)} gave no answer within {seconds} seconds; it was"
        " stopped, and the lines it printed before are counted above"
    )


def k29_unreachable(plugin: str, reason: str) -> str:
    """K29. A plugin whose effect report the system will not let be reached; its path is not printed, and
    `reason` is the error's symbolic name, such as ``EACCES``, never the system's words. It is
    said only where ``--plugins`` was given and the name starts with it: without a prefix nothing shows that
    the plugin is one of the kit, and K20 counts it unnamed."""
    return (
        f"note: the effect report of {plugin_name(plugin)} cannot be reached ({echoed(reason)}); it was not"
        " run"
    )


# ---------------------------------------------------------------- the tool gates (K30-K39)


def k30_gates_headline(
    checks: int, plugins: int, enabled: int, prefix: str, unnamed: int, unstarted: int
) -> str:
    """K30. The headline of ``gates``: how many checks of how many plugins taken, of how many enabled;
    ``prefix`` is the value of ``--plugins``, empty for none; ``unnamed`` the plugins passed over and never
    named, as K20 says; ``unstarted`` the checks of the plugins taken that are not started and never named,
    since their file name is not plain."""
    named = f", named with the prefix {prefix}" if prefix else ""
    passed = (
        f"; {unstarted} check(s) not started and not named, since the file name is not check-, then ASCII"
        " letters, digits, '.', '_' and '-', then .sh, at most 64 characters in all"
        if unstarted
        else ""
    )
    return (
        f"GATES: {checks} check(s) of {plugins} plugin(s) taken — enabled for this project, shipping an"
        f" effect report{named} — of {enabled} enabled; each run with --scan, no finding is shown"
        f"{_unnamed(unnamed)}{passed}"
    )


def k31_check(plugin: str, script: str, code: int, red: int, note: int, broken: int, other: int) -> str:
    """K31. One check's run: its exit code and the count of its lines by their first word. The plugin's
    name and the script's file name reach it only when they are plain, as ``gates`` holds."""
    return (
        f"{plugin_name(plugin)} {escaped(script)}: exit {code}; lines: RED {red}, note {note},"
        f" BROKEN {broken}, other {other}"
    )


def k32_timed_out(plugin: str, script: str, seconds: int) -> str:
    """K32. One check that ran out of time."""
    return (
        f"{plugin_name(plugin)} {escaped(script)}: no answer within {seconds} seconds; it was stopped, and"
        " counts as exit 1"
    )


def k33_gates_usage() -> str:
    """K33. What ``gates --help`` prints."""
    return (
        f"usage: {ENTRY} gates [--plugins <prefix>] [--help]\n"
        "  starts every check-*.sh of each enabled plugin that ships an effect report, with --scan in the"
        " repository's top folder, and prints per check its exit code and the count of its lines by their"
        " first word, never a line\n"
        "  --plugins  take only the plugins whose name starts with this prefix"
    )


def k34_gates_refused(argument: str) -> str:
    """K34. An argument ``gates`` cannot use: no flag of it, a flag without its value, or a flag twice."""
    return (
        f"BROKEN: gates cannot use the argument '{echoed(argument)}': it is no flag of gates, a flag"
        f" without its value, or a flag given twice — fix: run {ENTRY} gates [--plugins <prefix>], or"
        f" {ENTRY} gates --help"
    )


def k35_no_list(detail: str, fix: str) -> str:
    """K35. ``gates`` could not run, as K23 says for ``counts``, with the same `detail` and `fix`."""
    return f"BROKEN: gates: {escaped(detail)} — fix: {fix}"


def k36_unreadable(plugin: str, reason: str) -> str:
    """K36. A plugin whose scripts folder the system will not let be read; its path is not printed, and
    `reason` is the error's symbolic name, as K29 says."""
    return (
        f"note: the scripts folder of {plugin_name(plugin)} cannot be read ({echoed(reason)}); its checks"
        " were not run"
    )


def k37_entry_unreachable(plugin: str, reason: str) -> str:
    """K37. A plugin whose effect report entry the system will not let be reached, for ``gates``; its path is
    not printed, and `reason` is the error's symbolic name, as K29 says. It is said only as K29 is: with a
    prefix the name starts with."""
    return (
        f"note: the effect report of {plugin_name(plugin)} cannot be reached ({echoed(reason)}); the plugin"
        " is not taken, and its checks were not run"
    )


def k38_bad_prefix(tool: str, prefix: str) -> str:
    """K38. A ``--plugins`` value that is no name prefix, for ``counts`` and ``gates`` alike."""
    return (
        f"BROKEN: {tool}: --plugins '{echoed(prefix)}' is no name prefix — fix: write the start of the"
        " plugins' names in ASCII letters, digits, '.', '_' and '-' alone, with no part after '@'"
    )


def k39_list_fix(tool: str) -> str:
    """K39. The fix of K23 and K35 where the plugin list cannot be read: a person's act outside the
    session, which repairs nothing itself."""
    return (
        f"outside this session, make claude plugin list --json run in this project's folder, then run {ENTRY}"
        f" {tool} again"
    )


def k39_top_fix(tool: str) -> str:
    """K39. The fix of K23 and K35 where the repository's top folder cannot be read: a person's act outside
    the session, which names no path."""
    return (
        "outside this session, a person makes git rev-parse --show-toplevel answer in this folder, with each"
        " folder from here up to the repository's top folder, and each .git entry in them, readable for this"
        f" user, and git's own setup sound; then run {ENTRY} {tool} again"
    )


def k39_sh_fix(tool: str) -> str:
    """K39. The fix of K23 and K35 where sh cannot be started: a person's act outside the session."""
    return f"outside this session, a person puts sh on PATH for this user; then run {ENTRY} {tool} again"


# ---------------------------------------------------------------- the tool tasks (K40-K49)


def k40_tasks_first_line() -> str:
    """K40. The first line of ``tasks``: the list is for the session's eyes alone."""
    return (
        "TASKS: for the session's eyes only — no subject and no commit id below may go into the feedback"
        " file; describe each task there by its T-number, in general words"
    )


def k41_task(number: int, commit: str, date: str, commits: int, files: int, subject: str) -> str:
    """K41. One finished unit of work: its T-number, the first 12 characters of its commit's id, for the
    session to look closer with ``git diff --name-only --no-renames``, its date, its number of commits and
    files, and its subject, cut at 80 characters, with a backslash, a line break and every character of the
    categories Cc, Cf, Zl and Zp escaped: a control, a format character such as a direction override or a
    zero-width space, and the line and paragraph separators. An empty subject leaves no space at the line's
    end."""
    kept = "".join(_one_char(char) for char in echoed(subject))
    head = f"T{number} {escaped(commit[:12])} {escaped(date)}: {commits} commit(s), {files} file(s):"
    return f"{head} {kept}" if kept else head


# The Unicode categories a subject shows escaped: controls, format characters, line and paragraph separators.
_ESCAPED = frozenset({"Cc", "Cf", "Zl", "Zp"})


def _one_char(char: str) -> str:
    """One character of a subject as K41 shows it: a tab as ``\\t``, a character of `_ESCAPED` by its code
    point, any other as it is."""
    if char == "\t":
        return "\\t"
    if unicodedata.category(char) not in _ESCAPED:
        return char
    point = ord(char)
    if point < 0x100:
        return f"\\x{point:02x}"
    return f"\\u{point:04x}" if point < 0x10000 else f"\\U{point:08x}"


def k42_no_task(since: str) -> str:
    """K42. No finished unit of work in the period; ``since`` is empty for the whole history."""
    period = f"since {escaped(since)}" if since else "in the history"
    return f"note: no finished task on the main branch {period}"


def k43_no_repository() -> str:
    """K43. ``tasks`` could not run: the current folder is in no git repository."""
    return (
        "BROKEN: tasks: the current folder is in no git repository — fix: run tasks from the top folder of"
        " the project's clone"
    )


def k44_tasks_usage() -> str:
    """K44. What ``tasks --help`` prints."""
    return (
        f"usage: {ENTRY} tasks [--since <YYYY-MM-DD>] [--limit <n>] [--help]\n"
        "  lists the newest finished tasks of the main branch from git, newest first: a merge with the"
        " commits it brought in, or a single commit; it only reads git, and writes no file itself\n"
        "  --since  only the tasks committed on that day or later; the whole history when not given\n"
        "  --limit  at most that many tasks, a whole number from 1 to 100; 10 when not given"
    )


def k45_tasks_refused(argument: str) -> str:
    """K45. ``tasks`` could not run: an argument it does not take, or a flag given a second time."""
    return (
        f"BROKEN: tasks cannot use the argument '{echoed(argument)}': it is no flag of tasks, or a flag given"
        " a second time, since it reads only one period and one limit — fix: run"
        f" {ENTRY} tasks with --since <YYYY-MM-DD>, --limit <n>, both or neither, each once, or {ENTRY}"
        " tasks --help"
    )


def k46_bad_since(value: str) -> str:
    """K46. ``tasks`` could not run: a ``--since`` that is no calendar date; ``value`` empty for none
    given."""
    given = f"'{echoed(value)}'" if value else "no value"
    return (
        f"BROKEN: tasks: --since takes a calendar date as YYYY-MM-DD, not {given}, since the period starts"
        f" on that day — fix: run {ENTRY} tasks --since with a day that exists, such as 2026-01-31, or"
        " leave --since out for the whole history"
    )


def k47_bad_limit(value: str) -> str:
    """K47. ``tasks`` could not run: a ``--limit`` that is no whole number from 1 to 100; ``value`` empty
    for none given."""
    given = f"'{echoed(value)}'" if value else "no value"
    return (
        f"BROKEN: tasks: --limit takes a whole number from 1 to 100, not {given}, since a longer list is more"
        f" than a session reads closely — fix: run {ENTRY} tasks --limit with a number such as 20, or leave"
        " --limit out for 10"
    )


def k48_git_failed(call: str, detail: str, partial: bool) -> str:
    """K48. ``tasks`` could not run: a git call that reads the history answered with an error. `call` is
    the call as a person can run it, ``git`` first, its object ids cut to 12 characters; `detail` git's first
    line; `partial` whether the clone was made with a filter, the cause the text then names."""
    failed = f"BROKEN: tasks: git could not read the main branch's history: {escaped(call)} answered:"
    if partial:
        return (
            f"{failed} {escaped(detail)}; this clone was made with a filter, so it lacks objects that git"
            " would download, and tasks downloads nothing, since it sends nothing and receives nothing — fix:"
            " outside this session, a person runs tasks in a clone of the project made without --filter"
        )
    return (
        f"{failed} {escaped(detail)} — fix: outside this session, a person runs that call in the project's"
        " clone and repairs what it reports; then run tasks again"
    )


def k49_no_git() -> str:
    """K49. ``tasks`` could not run: no git on PATH can be started — none is there, its interpreter is
    missing, or it is no program the system can start."""
    return (
        "BROKEN: tasks needs a git on PATH that starts, since it reads the history from git alone — fix:"
        " outside this session, a person installs git (https://git-scm.com/downloads) or repairs the git"
        " that PATH finds first; then run tasks again"
    )


def k70_shallow() -> str:
    """K70. The note under the first line of ``tasks`` in a shallow clone, whose oldest commit git reads as
    a root."""
    return (
        "note: tasks: this clone's history is cut short, so git reads its oldest commit as the first one; the"
        " numbers of commits and files of the oldest tasks listed may be too high"
    )


# ---------------------------------------------------------------- the tool write (K50-K59)


def k50_written(section: Section, file: str) -> str:
    """K50. The done line of ``write``."""
    return f"done: the section {section} is written in {escaped(file)}"


class Place(StrEnum):
    """Where git would see the file ``write`` was asked to write, each a case of K51."""

    NOT_IGNORED = "not ignored"
    TRACKED = "tracked"
    GIT_FOLDER = "git folder"


_SEEN: dict[Place, tuple[str, str]] = {
    Place.NOT_IGNORED: (
        "is inside a repository that does not ignore it",
        "a file git can see can be committed by accident, and would carry the project's words into its"
        " history",
    ),
    Place.TRACKED: (
        "names a file that git tracks, in this letter case or in another that the repository takes for the"
        " same",
        "a file git tracks is someone's work, and a write over it would be committed with the project's"
        " words",
    ),
    Place.GIT_FOLDER: (
        "is inside the folder where git keeps a repository's own data",
        "git reads that folder as the repository itself, and a file written there could change how it works",
    ),
}


def k51_seen_by_git(path: str, place: Place) -> str:
    """K51. A path that git would see: inside the folder where git keeps a repository's data, a file git
    tracks, or a path its own repository does not ignore."""
    what, why = _SEEN[place]
    return (
        f"RED: write: {escaped(path)} {what}\n"
        f"  why: {why}\n"
        "  fix: name a file in a folder that git ignores, or outside the repository, and run write again with"
        " that --file"
    )


def k52_unknown_section(section: str) -> str:
    """K52. A section outside the closed list."""
    return (
        f"RED: write: there is no section '{echoed(section)}'\n"
        "  why: the feedback file has a closed list of sections, so that its readers know where each thing"
        " stands\n"
        f"  fix: run write again with --section set to one of {_sections()}"
    )


def k53_link(path: str) -> str:
    """K53. A path that is a link."""
    return (
        f"RED: write: {escaped(path)} is a link\n"
        "  why: a link can lead the write to another file than the one named, a tracked one too\n"
        "  fix: name the file itself with --file, never a link to it"
    )


def k54_not_ours(path: str) -> str:
    """K54. An existing file that ``write`` did not make."""
    return (
        f"RED: write: {escaped(path)} exists, and write did not make it\n"
        "  why: write changes only a feedback file of its own, so that it never overwrites someone's work\n"
        "  fix: name a new file with --file, or a feedback file that write made before"
    )


def k55_title() -> str:
    """K55. The fixed title line of the feedback file."""
    return "# Feedback on the constitution kit"


def k56_made_by(version: str) -> str:
    """K56. The line under the title: the package version that made the file."""
    return f"Made by the feedback tools of {DISTRIBUTION} {escaped(version)}."


def k57_heading(section: Section) -> str:
    """K57. The heading of one of the nine sections."""
    return f"## {section}"


def k58_write_usage() -> str:
    """K58. What ``write --help`` prints."""
    return (
        f"usage: {ENTRY} write --file <path> --section <name> [--help]\n"
        "  writes the text on standard input as the body of one section of the feedback file, in place of the"
        " body it had; the first write makes the file, with its title and its nine headings\n"
        "  --file     the feedback file: outside the repository, or in a folder that git ignores\n"
        f"  --section  one of {_sections()}\n"
        "  a line of the text written with # as the title or as one of the nine headings is kept with one"
        " backslash before it, so that a Markdown reader shows it as text; a heading underlined with = or -,"
        " and a line after a lone carriage return, are kept as they are"
    )


def k59_write_could_not_run(detail: str) -> str:
    """K59. ``write`` could not run: a call it cannot use, in argparse's words, as a flag given twice or as an
    empty ``--file``, an environment that sets ``GIT_DIR`` or ``GIT_WORK_TREE``, standard input that is
    closed, or a write the system refuses, the path and the system's
    words: a folder that does not exist, a path that is a folder, a folder that may not be written."""
    return (
        f"BROKEN: write could not run: {escaped(detail)} — fix: run {ENTRY} write --file <path> --section"
        " <name> with the section's text on standard input, naming a file in a folder that exists and that"
        " you may write, since write makes no folder"
    )


def k71_pattern_name(path: str) -> str:
    """K71. A file name that holds a character git reads in a pathspec, or a control character; the key of
    ``write`` after its tens were full. The path shows each control character by its code point, as a
    subject of K41 does, since such a character is a cause of the refusal."""
    shown = "".join(_one_char(char) for char in escaped(path))
    return (
        f"RED: write: the file name of {shown} holds *, ?, [, ], a backslash, : or a control"
        " character\n"
        "  why: git would read such a name as a pattern, so its answer on whether the file is ignored could"
        " be about another file\n"
        "  fix: name the file with letters, digits, '.', '-', '_' and spaces, such as"
        " kit-feedback-<today's date>.md, and run write again with that --file"
    )


def k72_git_file_name(path: str) -> str:
    """K72. A file name that starts with ``.git`` in any letter case, such as ``.gitignore``: git reads such
    files itself. The key of ``write`` after K71."""
    return (
        f"RED: write: the file name of {escaped(path)} starts with .git\n"
        "  why: git reads files of such names itself, so such a file could change what git ignores or"
        " tracks\n"
        "  fix: name the file with a plain name, such as kit-feedback-<today's date>.md, and run write"
        " again with that --file"
    )


# ---------------------------------------------------------------- the tool check (K60-K69)


def k60_green(file: str) -> str:
    """K60. The green line of ``check``."""
    return (
        f"GREEN: check found no project word and nothing shaped like a path, an address or a link in"
        f" {escaped(file)}"
    )


def k61_hit(line: int, section: Section | None, kind: Hit, word: str) -> str:
    """K61. One hit: the feedback file's line number, its section, the kind and the word. ``section`` is None
    for a line of the head, above the first section, which write never fills: the fix then names a new
    file."""
    where, fix = (
        (f"section {section}", "rewrite that section in general words with write")
        if section is not None
        else (
            "the head, above the first section",
            "write every section again with write into a new file, since write never puts a word there",
        )
    )
    return (
        f"RED: line {line}, {where}: {kind} '{echoed(word)}'\n"
        "  why: the feedback file carries the kit's words alone, since the project's details are"
        " confidential\n"
        f"  fix: {fix}, then run check again"
    )


def k62_hits(hits: int) -> str:
    """K62. The closing line of a ``check`` with hits."""
    return f"check: {hits} hit(s); the file is not ready to send"


def k63_unreadable(path: str, reason: str) -> str:
    """K63. ``check`` could not run: the file cannot be read; ``reason`` is the system's words: it is
    missing, a folder, no regular file, or one the system will not let be read."""
    return (
        f"BROKEN: check: {escaped(path)} cannot be read ({echoed(reason)}) — fix: name with --file the"
        " feedback file that write made, one that you may read"
    )


def k64_check_usage() -> str:
    """K64. What ``check --help`` prints."""
    return (
        f"usage: {ENTRY} check --file <path> [--help]\n"
        "  searches the feedback file that write made for the project's own words, read from git: the"
        " repository's folder name, its top-level names, its remotes, its branch and tag names, and its"
        " authors' names and addresses; and for anything shaped like a path, an address or a link\n"
        "  exit 0 no hit, 2 a hit, 1 could not run; it writes no file itself, and it cannot catch a secret"
        " told in other words"
    )


def k65_not_made_by_write(path: str) -> str:
    """K65. ``check`` could not run: the file is not one that ``write`` made."""
    return (
        f"BROKEN: check: {escaped(path)} is not a feedback file that write made — fix: name with --file the"
        " file that write made, or make it with write first"
    )


def k66_no_repository() -> str:
    """K66. ``check`` could not run: the current folder is in no git repository, where its words are read."""
    return (
        "BROKEN: check: the current folder is in no git repository, so the project's words cannot be read —"
        " fix: run check from the top folder of the project's clone"
    )


def k67_git_failed(tool: str, command: str, detail: str) -> str:
    """K67. ``check`` or ``write`` could not run: git did not answer one of its reads, or could not be
    started; `command` is the call as a person can run it from the current folder, ``git`` first. The one
    text of the two tools' tens that both print, since the tens of ``write`` are full."""
    return (
        f"BROKEN: {echoed(tool)}: {escaped(command)} failed: {echoed(detail)} — fix: outside this session, a"
        " person runs that call in the current folder and repairs what its message names; then run"
        f" {echoed(tool)} again"
    )


def k68_check_could_not_run(detail: str) -> str:
    """K68. A call ``check`` cannot use, in argparse's words."""
    return (
        f"BROKEN: check could not run: {escaped(detail)} — fix: run {ENTRY} check --file <path>, or"
        f" {ENTRY} check --help"
    )
