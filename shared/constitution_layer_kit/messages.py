"""Every user-facing text the gates share, in one place, as functions with typed parameters:
verdict and count lines, skip reasons, notes about policies, configuration failures. A
module's own findings live in the module's own messages module, written the same way.

Error messages are a teaching surface: a finding states what failed, why the rule exists
(one clause), and the exact fix; a configuration failure is one self-sufficient line. Every
function name starts with the stable key of its text (f1_, c4_, g1_, ...), so a text can be
cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Mapping, Sequence

from . import identity
from .model import DIALECT, DIALECT_KEY, KERNEL_KEYS, PREFIX_KEY, ROOT_POLICY_KEY, Broken, FileTool, SharedKey


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


SHOWN_MAX = 80


def shown(value: str) -> str:
    """A value echoed from a document, cut to a length that keeps a message a message: hook
    output is capped by the platform, and a value a page long teaches nothing."""
    return value if len(value) <= SHOWN_MAX else value[:SHOWN_MAX] + f"… [{len(value)} characters]"


def escaped(value: str) -> str:
    """A value on one line, never cut: a backslash and the line breaks shown escaped, since in hook
    mode only a failure's first line reaches the user. For a value the reader opens, copies or types
    into a fix, or that a later step reads — a path, an id typed into a fix, the text of a dial that
    teaches, a tool's one-line diagnosis; a cut one is no path and no word."""
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def echoed(value: str) -> str:
    """A value echoed in a message: cut as `shown` cuts, then escaped. For a value that only points
    at something the reader can see elsewhere — a dial key, a pattern, a phrase, a command word."""
    return escaped(shown(value))


# What moves the cursor or turns the direction of a line: a name with one could write a line of a report.
_UNSEEN = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff\ud800-\udfff]")


def visible(line: str) -> str:
    """A line with nothing in it that moves the cursor: each such character shown as Python writes it. For a
    whole line of a report that echoes a stranger's names, beside `escaped` and `echoed` on its values: it
    leaves their backslashes as they are, so no value is escaped twice."""
    return _UNSEEN.sub(lambda found: ascii(found[0])[1:-1], line)


def patterns(territory: Sequence[str]) -> str:
    return "[" + ", ".join(f"'{echoed(p)}'" for p in territory) + "]"


# ---------------------------------------------------------------- field-level parts every gate shares


def field_missing(key: str) -> str:
    return f"{key} missing"


def field_not_string(key: str, yaml_type: str) -> str:
    return f"{key} must be a quoted string (YAML read it as {yaml_type})"


# ---------------------------------------------------------------- verdict and count lines (F9, F10, G1, W1)


def f9_count_hook(findings: int, rel: str) -> str:
    return f"RED: {findings} finding(s) — 1 document examined ({escaped(rel)})"


def f9_count_scan(findings: int, tail: str) -> str:
    return f"RED: {findings} finding(s) — {tail}"


def f10_skill(skill: str) -> str:
    return f"{_ns()}: load the skill {_ns()}:{skill} before you fix this — it teaches the rule and the fix"


def g1_green_hook(what: str) -> str:
    return f"GREEN: {_ns()}: 1 document examined, {what}"


def governed_by(policy: str) -> str:
    return f"governed by {echoed(policy)}"


def g1_green_scan(tail: str) -> str:
    return f"GREEN: {_ns()}: {tail}"


def g1_green_event(line: str) -> str:
    """The green of a hook wired to an event that names no document: the module's whole line."""
    return f"GREEN: {_ns()}: {line}"


def g1_green_skip(reason: str) -> str:
    return f"GREEN: {_ns()}: 0 documents examined — {reason}"


def w1_warn_note() -> str:
    return (
        f"{_ns()}: severity is warn: the write proceeds, but the finding stands and recurs on"
        " every write until fixed"
    )


def w1_warn_system(headline: str) -> str:
    return f"{_ns()} (warn): {headline}"


def w1_warn_stop(body: str) -> str:
    """On Stop the user's notice is the whole verdict: nothing else reaches anyone, since context
    handed to the model there would continue the turn."""
    return f"{_ns()} (warn):\n{body}"


# skip reasons (the {reason} of G1)


def g1_skip_other_tool(tool: str) -> str:
    """G1.1: the event is for a tool this gate does not judge, however it came to the gate. The tools it
    does judge are the members of `FileTool`, so text and enum stay in step. A `Stop` and a session start
    name no tool: the line then says the event names none."""
    judged = " and ".join(t.value for t in FileTool)
    if not tool:
        return f"an event that names no tool is not one this gate judges (it judges {judged})"
    return f"tool '{echoed(tool)}' is not one this gate judges (it judges {judged})"


def g1_skip_not_markdown(path: str) -> str:
    return f"{escaped(path)} is not a .md file"


def g1_skip_no_repo(path: str) -> str:
    return f"{escaped(path)} is not inside a git repository; the constitution is silent there"


def g1_skip_no_dials(root: str) -> str:
    return f"no {_file()} in {escaped(root)}: nothing is claimed"


def g1_skip_no_root() -> str:
    return f"{_file()} has no root_policy: nothing is claimed"


def g1_skip_edit_unappliable(rel: str) -> str:
    return f"the Edit cannot be applied to {escaped(rel)}; the tool will report it"


def g1_skip_gone(rel: str) -> str:
    return f"{escaped(rel)} is not there after the write"


# ---------------------------------------------------------------- notes (N1)


def n1_note_policy_without_id(rel: str) -> str:
    return (
        f"note: {escaped(rel)} lies in the root policy's territory but carries no readable id; it claims"
        " nothing until it does"
    )


def n1_note_policy_id_shared(first: str, second: str, doc_id: str) -> str:
    return (
        f"note: {escaped(first)} and {escaped(second)} both carry id '{echoed(doc_id)}';"
        " the first claims, the second is ignored"
    )


# ---------------------------------------------------------------- configuration failures
# C1 (python3 missing), C14 (interpreter below the floor) and C15 (this package cannot be imported)
# are printed by the POSIX entry point and by the Python entry file, which must run where this
# package cannot.


def c2_library_missing(distribution: str, requirements_file: str) -> Broken:
    return Broken(
        SharedKey.C2,
        f"{_ns()} needs {distribution}",
        f"run: python3 -m pip install -r '{requirements_file}' — {identity.current().until_installed}",
    )


def c3_git_missing() -> Broken:
    return Broken(SharedKey.C3, f"{_ns()} needs git on PATH", "install git (https://git-scm.com/downloads)")


def c4_dials_invalid_yaml(detail: str) -> Broken:
    return Broken(
        SharedKey.C4,
        f"{_file()} is not valid YAML ({escaped(detail)})",
        "repair the YAML at the place the message names; nothing is checked until the file parses",
    )


def c4b_dials_not_mapping() -> Broken:
    """The keys named are the constitution's three where the identity lists them as its file's kernel keys,
    and the identity's own list where it reads another layer's file, which holds no policy namespace."""
    keys = identity.current().kernel_keys
    if keys == KERNEL_KEYS:
        holds = (
            f"{PREFIX_KEY}, {ROOT_POLICY_KEY}, and {DIALECT_KEY} when the dialect is not {DIALECT},"
            " then one namespace per policy or module"
        )
    else:
        holds = f"{', '.join(keys)}, then one namespace per module"
    return Broken(SharedKey.C4B, f"{_file()} is not a mapping", f"the file holds top-level keys: {holds}")


def c5_root_policy_path() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: root_policy must be a repository-relative path",
        "root_policy: <path of the root policy, relative to the repository root>",
    )


def c5_dialect_empty() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: territory_dialect must be a non-empty string",
        f"remove the key, or set territory_dialect: {DIALECT} — the one dialect supported",
    )


def c5_dialect_unsupported(dialect: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: territory_dialect '{echoed(dialect)}' is not supported by {_ns()} (supports: {DIALECT})",
        f"set territory_dialect: {DIALECT}, or remove the key",
    )


def c5_namespace_not_mapping(key: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: namespace '{echoed(key)}' must be a mapping",
        f"write it as {echoed(key)}: {{territory: [...]}}",
    )


def c5_own_namespace_not_mapping() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: namespace '{_ns()}' must be a mapping of this module's dials",
        "write this module's dials under it as a mapping, or remove the key",
    )


def c5_territory_pattern(where: str, pattern: str) -> Broken:
    """`where` is the dial's whole path: `{policy id}.territory`, or a module's own dial."""
    return Broken(
        SharedKey.C5,
        f"{_file()}: {echoed(where)} holds a pattern git would not read as one: '{echoed(pattern)}'",
        "a pattern may not start with '#' (a comment to git) nor contain a line break; "
        "escape a leading # as \\# bare or in single quotes, "
        "as \\\\# in double quotes, and remove a line break",
    )


def c5_unknown_dial(key: str, known: Sequence[str]) -> Broken:
    """`key` is the name given, `known` the names this module reads, in the order it lists them."""
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.{echoed(key)} is no dial of this module",
        "a misspelt dial would be ignored in silence, so none is: write one of " + ", ".join(known),
    )


def c5_territory_shape(key: str) -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {echoed(key)}.territory must be a list of non-empty strings",
        f'write it as {echoed(key)}: {{territory: ["<pattern>", ...]}}',
    )


def c5_severity() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.severity must be block or warn",
        f"under {_ns()}, set severity: block or severity: warn, or remove that line",
    )


def c5_log_dir() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {_ns()}.log_dir must be a repository-relative directory",
        f"under {_ns()}, set log_dir: <a git-ignored directory>, or remove that line",
    )


def _own_prefix() -> str:
    """The part of this module's namespace up to and including its first '-': the prefix the module's
    own layer writes, which the fixes of C5.11 and C5.12 name as the exact line to write."""
    head, dash, _ = _ns().partition("-")
    return head + dash


def c5_prefix_invalid() -> Broken:
    return Broken(
        SharedKey.C5,
        f"{_file()}: {PREFIX_KEY} is missing, or is not a kebab-case word that ends in '-'",
        f"a gate tells a module's namespace from a policy's by this prefix, so write {PREFIX_KEY}:"
        f" {_own_prefix()} as a top-level key, or correct its value to a kebab-case word that ends in '-'",
    )


def c5_namespace_outside_prefix(prefix: str) -> Broken:
    """`prefix` is the file's, already held to the kebab form: it stays as written."""
    return Broken(
        SharedKey.C5,
        f"{_file()}: {PREFIX_KEY} '{prefix}' is not the start of this module's namespace '{_ns()}'",
        f"a gate reads the file of its own modules only, so set {PREFIX_KEY}: {_own_prefix()} if this"
        f" file is for this module, or check it with a module whose namespace starts with '{prefix}'",
    )


def c5_kernel_key_elsewhere(key: str) -> Broken:
    """`key` is one of the constitution's kernel-owned keys, which the declared identity does not list among
    the kernel keys of the file it reads: a key of another layer's file, already one of three known names."""
    return Broken(
        SharedKey.C5,
        f"{_file()}: {key} is no key of this file",
        f"this module's gates read {key} from the dials file that holds the policies, so a copy here would be"
        f" ignored or contradict it: remove the line, and set {key} in that file",
    )


def c5_prefix_invalid_kernel_part() -> Broken:
    """C5.11 for the constitution part of a file read beside the module's own: the line to write is the prefix
    of the modules whose dials that file holds, which the reading module cannot know."""
    return Broken(
        SharedKey.C5,
        f"{_file()}: {PREFIX_KEY} is missing, or is not a kebab-case word that ends in '-'",
        f"a gate tells a module's namespace from a policy's by this prefix, so write {PREFIX_KEY}: <the"
        " prefix of the modules whose dials this file holds> as a top-level key, or correct its value to a"
        " kebab-case word that ends in '-'",
    )


def c6_root_missing(path: str) -> Broken:
    return Broken(
        SharedKey.C6,
        f"{_file()} names root_policy '{escaped(path)}' but no such file exists",
        "create it, or point root_policy at the policy for policies",
    )


def c7_root_without_id(path: str) -> Broken:
    return Broken(
        SharedKey.C7,
        f"root policy '{escaped(path)}' carries no readable id in its envelope",
        "give it the envelope (id, type, title, status); its id names its namespace",
    )


def c8_root_claims_nothing(root_id: str) -> Broken:
    return Broken(
        SharedKey.C8,
        f"root policy '{escaped(root_id)}' claims no territory in {_file()}",
        f"ask a person to decide that {_file()} holds {escaped(root_id)}: {{territory: [<where policies"
        " live, including the root itself>]} — nothing is governed until then",
    )


def c9_root_outside_own_territory(path: str, territory: Sequence[str], root_id: str) -> Broken:
    return Broken(
        SharedKey.C9,
        f"root policy '{escaped(path)}' lies outside its own territory {patterns(territory)}",
        "every chain of governance ends at the root; do not widen a territory yourself: ask a person to"
        f" decide that {escaped(root_id)}.territory includes it",
    )


def c12_ls_files(root: str, detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"git could not list the files of {escaped(root)}: {escaped(detail)}",
        "repair what git names in the message, then check by hand: git -C <that directory> ls-files",
    )


def c12_init(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"git init of the scratch repository failed: {escaped(detail)}",
        "repair what git names in the message; the scratch repository lives in the system's"
        " temporary directory",
    )


def c12_check_ignore(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"git check-ignore failed: {escaped(detail)}",
        f"repair what git names in the message, a territory pattern in {_file()} or git's own setup; the"
        " scratch repository lives in the system's temporary directory",
    )


def c12_input(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"hook input cannot be used ({detail})",
        "as a hook this script reads one tool event, a JSON object, on stdin; to check a repository by"
        " hand run it with --scan [<dir>]",
    )


def c12_no_repo(path: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"{escaped(path)} is not inside a git repository",
        "run --scan from a repository, or pass its path",
    )


USAGE = "run with no arguments (hook) or --scan [<dir>]"


def c12_invocation(detail: str, usage: str = USAGE) -> Broken:
    return Broken(SharedKey.C12, f"misinvocation: {echoed(detail)}", usage)


def reason_fix(then: str = "then run it again") -> str:
    """The fix of a line that carries the system's reason in brackets: it points at that reason, and says only
    where the reason may lie, in a folder above the path or above a link's target. So it is true for every
    reason the system can give there."""
    return (
        "repair what the brackets name — the system's own reason, which may lie in a folder above the path,"
        f" or above the target of a link on it — {then}"
    )


def c12_unreadable(rel: str, reason: str = "") -> Broken:
    """A file git lists that cannot be read. With the system's `reason`, the line carries it in brackets.
    Without one, as an older caller gives it, the fix asks the reader to read the file for the reason."""
    if reason:
        return Broken(
            SharedKey.C12,
            f"{escaped(rel)} is listed by git but cannot be read ({echoed(reason)})",
            reason_fix(),
        )
    return Broken(
        SharedKey.C12,
        f"{escaped(rel)} is listed by git but cannot be read",
        "read the file to see the system's own reason, then repair what it names and run it again",
    )


def is_utf8(name: str) -> bool:
    """Whether a name git gave is valid UTF-8: Python keeps each byte of it that is not as a surrogate."""
    return not any("\udc80" <= character <= "\udcff" for character in name)


def c12_name_not_utf8(rel: str) -> Broken:
    """A Markdown file on the disk whose name is not valid UTF-8. The line names the path up to and
    with its first such part, the file or a folder above it, in the form bash and zsh read back byte for
    byte."""
    parts = rel.split("/")
    first = next(i for i, part in enumerate(parts) if not is_utf8(part))
    raw = os.fsencode("/".join(parts[: first + 1]))
    name = "".join(chr(b) if 32 <= b < 127 and b not in b"\\'" else f"\\{b:03o}" for b in raw)
    return Broken(
        SharedKey.C12,
        f"the name $'{name}' is not valid UTF-8, and the checks handle names as UTF-8 text",
        "rename it, in bash or zsh from the top of the repository:"
        f" mv -i -- $'{name}' <the same path in UTF-8>; then repair the links to it, and run it again",
    )


def c12_unreachable(path: str, reason: str) -> Broken:
    """A path the run must ask about that the system would not reach: `reason` is the system's words."""
    return Broken(
        SharedKey.C12,
        f"{escaped(path)} cannot be reached ({echoed(reason)}), so nobody can say what stands there",
        reason_fix(),
    )


def c12_interrupted() -> Broken:
    return Broken(
        SharedKey.C12,
        "interrupted before the run was done",
        "run it again, and let it finish",
    )


def c12_unexpected(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"unexpected failure inside the checker: {echoed(detail)}",
        "this is a defect of the gate, not of the repository; report it, with the traceback below, to"
        f" whoever maintains the plugin — {identity.current().until_fixed}",
    )


def c12_git_failed(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"git could not answer where the repository is: {escaped(detail)}",
        "repair the git setup named in the message (configuration, ownership, installation)",
    )


def c12_git_silent(seconds: float, subcommand: str, directory: str, call: str) -> Broken:
    """A git call in the person's repository gave no answer. `call` is the call as a person runs it
    (`repository.by_hand`); the hung call may be one that reads the index, which a core.fsmonitor hook
    stalls, or any call on a stalled file system."""
    where = shlex.quote(directory)
    return Broken(
        SharedKey.C12,
        f"git gave no answer in {seconds:g} s to git {echoed(subcommand)} in {escaped(directory)}",
        "a git that hangs is a stalled file system or, for a call that reads the index, a core.fsmonitor"
        " hook, set in the repository's or in your own configuration: find the setting with"
        f" git -C {escaped(where)} config --show-origin --get core.fsmonitor (no output means none is set),"
        f" repair or unset it or the file system, and run git -C {escaped(where)} {escaped(call)} by hand"
        " until it answers; the scan, which gives git as long as it takes, checks the same tree",
    )


def c12_git_silent_scratch(seconds: float, subcommand: str, temporary: str) -> Broken:
    """A git call in the scratch repository the gate makes in the system's temporary directory gave no
    answer: nothing there can be run by hand, and no core.fsmonitor hook runs in it."""
    return Broken(
        SharedKey.C12,
        f"git gave no answer in {seconds:g} s to git {echoed(subcommand)} in a scratch folder under"
        f" {escaped(temporary)}",
        f"the system's temporary directory ({escaped(temporary)}; TMPDIR names it) may sit on a stalled"
        " file system, or your git configuration outside any repository may hang git: read it with"
        " git config --global --list --show-origin and git config --system --list --show-origin, repair"
        " the setting, or free that file system or set TMPDIR to a folder on a working one, then run"
        " again; the scan, which gives git as long as it takes, checks the same tree",
    )


def c12_hook_budget(seconds: float, before: str) -> Broken:
    """The hook's one deadline passed while the run still had a wait to make: `before` names the wait it
    ended (`identity.remaining`). A run of many waits, each within its own limit, is bounded by this
    alone; the platform's cut at the handler's timeout says nothing."""
    return Broken(
        SharedKey.C12,
        f"the hook's budget of {seconds:g} s is spent before {echoed(before)}",
        "a hook of many waits, each within its own limit, would otherwise be cut by the platform with no word"
        " of what was slow: run the scan, which has no clock, to check the same tree; where git itself is"
        " slow, look for a core.fsmonitor hook, set in the repository's or in your own configuration, with"
        " git config --show-origin --get core.fsmonitor (no output means none is set), or for a stalled"
        " file system, and repair it",
    )


def c12_scan_path(path: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"{escaped(path)} does not exist",
        "pass --scan an existing directory, or none for the current one",
    )


def c12_dials_unreadable(detail: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"{_file()} cannot be read ({echoed(detail)})",
        reason_fix(),
    )


def detail_not_json(error: str) -> str:
    return f"it is not JSON: {error}"


def detail_not_an_object() -> str:
    return "it is JSON, but the top level is not an object"


def detail_tool_input(tool: str, field: str) -> str:
    return f"a {tool} event must carry a string tool_input.{field}"


def detail_nested_too_deeply() -> str:
    return "brackets are nested too deeply to read"


def detail_value_refused(kind: str, line: int, column: int, said: str) -> str:
    """A value that PyYAML could not make. `kind`: "date" or "number", as YAML reads it. `said`: Python's
    own words."""
    return (
        f'line {line}, column {column}: a value looks like a {kind} and is none: Python says "{said}"; write'
        f" a real {kind}, or put the value in quotes"
    )


def detail_value_unread(said: str) -> str:
    """The same where the loader names no one value, as for an escape that names no character."""
    return f"a value cannot be read: {said}"


def detail_not_utf8(exc: UnicodeDecodeError) -> str:
    """Where the first byte that is not UTF-8 stands, as a person finds it: line and column, from 1."""
    data = bytes(exc.object)  # bytes or bytearray, as the decoder was handed it
    line = data.count(b"\n", 0, exc.start) + 1
    start = data.rfind(b"\n", 0, exc.start) + 1
    column = len(data[start : exc.start].decode("utf-8")) + 1  # characters, as an editor counts; all valid
    where = f"line {line}, column {column}"
    return f"byte 0x{data[exc.start]:02x} at {where} is not UTF-8; save the file as UTF-8"


def detail_not_a_mapping() -> str:
    return "the block is not a mapping of field: value"


def c13_log_dir_not_ignored(log_dir: str) -> Broken:
    return Broken(
        SharedKey.C13,
        f"{_file()}: {_ns()}.log_dir '{escaped(log_dir)}' is not ignored by git",
        "a log inside the working tree must be git-ignored, or every verdict dirties the tree;"
        " add the directory to .gitignore, or remove the key",
    )


def c11_broken_count() -> str:
    return "BROKEN: the check could not run — 0 documents examined"


# ---------------------------------------------------------------- the release of the shared code (C16, C17)
# A module's entry file asks for these before it declares its identity, so they take the namespace and the
# closing clause as parameters and read no identity. The versions are strict major.minor.patch, checked by
# the caller; the namespace is the module's literal; the guide, a path, is escaped.


def _major(version: str) -> str:
    return version.partition(".")[0]


def _clause(until: str) -> str:
    """The module's closing clause behind a fix; a generator's is empty and closes with nothing."""
    return f" — {until}" if until else ""


def c16_shared_too_old(namespace: str, required: str, found: str, guide: str, until: str) -> Broken:
    """The installed release is below the one the module requires: the shared code is too old. A required
    major above the installed one is this too."""
    return Broken(
        SharedKey.C16,
        f"{namespace} needs constitution-layer-kit {required} or a later {_major(required)}.x release,"
        f" found {found}",
        f"install one for python3 as {escaped(guide)} says" + _clause(until),
    )


def c17_module_too_old(namespace: str, required: str, found: str, guide: str, until: str) -> Broken:
    """The module requires a major below the installed one: the module is too old for that major."""
    return Broken(
        SharedKey.C17,
        f"{namespace} was written for constitution-layer-kit {required}, a {_major(required)}.x release,"
        f" found {found}",
        f"update the plugin to a release written for {_major(found)}.x, or install a {_major(required)}.x"
        f" release of constitution-layer-kit for python3 as {escaped(guide)} says" + _clause(until),
    )


# ---------------------------------------------------------------- the effect report (U1 to U6)
# A report, never a verdict: its lines count, and none of them is red. Each line names the module, and the
# counts of the two judges stand on lines of their own (template §13).


def u1_headline(rules: int, sessions: int, since: str, unread: int) -> str:
    window = f" since {since}" if since else ""
    return (
        f"EFFECT: {_ns()}: {rules} rule(s) over {sessions} session(s){window},"
        f" {unread} transcript line(s) unread"
    )


def u1_no_session() -> str:
    return (
        f"note: {_ns()}: no session read — neither the module's log nor --transcripts names a transcript of a"
        " session of this project; name the folder of this project's transcripts with --transcripts <dir>"
    )


def u2_counted(key: str, judge: str, moments: int, counts: Sequence[int], ways: str) -> str:
    applied, bypassed, missed = counts
    by = f" — {ways}" if ways else ""
    return (
        f"  {key} ({judge}): {moments} moment(s): {applied} applied, {bypassed} bypassed, {missed} missed{by}"
    )


def u2_not_judged(key: str, moments: int) -> str:
    return f"  {key} (reader): {moments} moment(s), not judged — run again with --reader to judge them"


def u2_no_verdict(key: str, count: int) -> str:
    return (
        f"  {key} (reader): {count} moment(s) without a verdict — the reader gave no outcome: its answer"
        " named none, or claude failed or ran out of time"
    )


def u3_disagree(path: str, session: str, at: str) -> str:
    return (
        f"DISAGREE: {_ns()}: the log names '{escaped(shown(path))}' in session {escaped(session)} at {at},"
        " and no run of the module's hooks in that session's transcript examined it — the transcript's count"
        " stands"
    )


def u4_reader(model: str, version: str) -> str:
    return f"READER: {_ns()}: judged by {escaped(model)} on Claude Code {escaped(version)}"


def u5_could_not_run() -> str:
    return "BROKEN: the report could not run — no rule counted"


def u5_transcripts(folder: str) -> Broken:
    return Broken(
        SharedKey.U5,
        f"{_ns()}: --transcripts '{echoed(folder)}' is no folder",
        "name the folder that holds the session transcripts, the *.jsonl files",
    )


def u5_since(value: str) -> Broken:
    return Broken(
        SharedKey.U5, f"{_ns()}: --since '{echoed(value)}' is no date", "write the date as YYYY-MM-DD"
    )


def u5_no_claude(detail: str) -> Broken:
    return Broken(
        SharedKey.U5,
        f"{_ns()}: the reader needs claude, which could not run: {echoed(detail)}",
        "install Claude Code with claude on PATH, or run the report without --reader",
    )


def u5_not_subscription(method: str) -> Broken:
    return Broken(
        SharedKey.U5,
        f"{_ns()}: the reader runs only on a subscription login, never billed by usage, and claude auth"
        f" status reports '{echoed(method)}'",
        "log in with claude auth login on a Claude subscription, or run the report without --reader",
    )


def u6_headline(reports: int, enabled: int) -> str:
    return f"EFFECT: {reports} plugin(s) with an effect report, of {enabled} enabled for this project"


def u6_report_failed(plugin: str, code: int) -> str:
    return f"note: the effect report of {escaped(plugin)} exited {code}; its lines above say why"


def u6_unreachable(plugin: str, entry: str, reason: str) -> str:
    return (
        f"note: the effect report of {escaped(plugin)} cannot be reached at {escaped(entry)}"
        f" ({echoed(reason)}); it was not run"
    )


def u6_no_list(detail: str) -> Broken:
    return Broken(
        SharedKey.U6,
        f"the plugin list could not be read: {echoed(detail)}",
        "install Claude Code with claude on PATH, then run claude plugin list --json in this project and read"
        " why it fails",
    )


def u6_could_not_run() -> str:
    return "BROKEN: the effect reports could not run — no plugin read"


# ---------------------------------------------------------------- the notes of the shared ways (U7)
# What a rule built from `ways` could not read, said as a line after the rule's counts: a note, never a
# finding and never a moment.


def u7_no_plugin_list(key: str, detail: str) -> str:
    return (
        f"note: {_ns()}: {key}: the plugin list could not be read ({echoed(detail)}) — whether the plugin is"
        " enabled is not counted"
    )


def u7_not_listed(key: str) -> str:
    return (
        f"note: {_ns()}: {key}: the plugin list names this plugin for no scope of this project —"
        " whether it is enabled is not counted"
    )


def u7_no_history(key: str, detail: str) -> str:
    return (
        f"note: {_ns()}: {key}: the history of {escaped(_file())} could not be read in full"
        f" ({echoed(detail)}) — the changes it failed on are not counted"
    )


def u7_no_scan(key: str, detail: str) -> str:
    return f"note: {_ns()}: {key}: no commit of the main branch could be scanned ({echoed(detail)})"


def u7_scan_failed(key: str, count: int, commit: str, detail: str) -> str:
    return (
        f"note: {_ns()}: {key}: the scan gave no verdict at {count} commit(s), the first {echoed(commit)}"
        f" ({echoed(detail)}) — they are not counted"
    )


def u7_capped(key: str, cap: int, total: int) -> str:
    return (
        f"note: {_ns()}: {key}: {total} commit(s) of the main branch in the window, only the last {cap} are"
        " scanned"
    )


def u8_help(entry: str, usage: str) -> str:
    """What `--help` prints, on either entry: the usage and what each flag does."""
    return (
        f"usage: {entry} {usage}\n"
        "  --reader       let a fresh reader judge the rules no pattern can see, on a subscription login\n"
        "  --transcripts  a folder of session transcripts, for the sessions whose transcript no log names\n"
        "  --since        count only what stands on that day or later"
    )


# ---------------------------------------------------------------- the diagnosis of a module (O1 to O17)
# What `diagnose` prints: a report, never a verdict, and O10 where the run could not be made. The texts of
# what a check saw are the module's. What can echo a name of the project goes through `visible`.


def o1_check(key: str, title: str) -> str:
    return f"{key}  {title}"


def o2_seen(kind: str, what: str, evidence: Sequence[str], means: str, fix: str | None) -> str:
    """One thing a check saw: the kind and the setting, the lines that show it, what it means, and one fix."""
    first, *more = evidence
    lines = [f"  {kind}: {what}", f"    seen:   {first}"]
    lines += [f"            {line}" for line in more]
    lines.append(f"    means:  {means}")
    if fix:
        lines.append(f"    fix:    {fix}")
    return "\n".join(map(visible, lines))


def o3_ran(amount: str, quiet: bool) -> str:
    return visible(
        "  ran" + (", nothing to report" if quiet else "") + (f"; looked at {amount}" if amount else "")
    )


def o4_could_not_run(reason: str, partly: bool) -> str:
    return visible(f"  could not run{' to the end' if partly else ''}: {reason}")


def o5_nothing_to_look_at(reason: str, partly: bool) -> str:
    return visible(f"  had nothing {'more ' if partly else ''}to look at: {reason}")


def o6_limits(limits: Sequence[str]) -> str:
    return "\n".join(["What this run could not see here:", *(visible(f"  - {text}") for text in limits)])


def o7_closing(checks: int, stopped: int, idle: int, kinds: Sequence[tuple[str, int]]) -> str:
    return (
        f"{checks - stopped - idle} of {checks} checks ran, {stopped} could not,"
        f" {idle} had nothing to look at. " + ", ".join(f"{kind}: {count}" for kind, count in kinds)
    )


# why a check could not look (the {reason} of O4)


def o8_no_plain_file(path: str) -> str:
    return f"`{escaped(path)}` is no plain file"


def o8_unreadable(path: str, reason: str) -> str:
    return f"`{escaped(path)}` cannot be read: {escaped(reason)}"


def o8_not_started(program: str, reason: str) -> str:
    return f"{escaped(program)} did not start: {escaped(reason)}"


def o8_no_answer(program: str, seconds: float) -> str:
    return f"{escaped(program)} did not answer within {seconds:g} seconds"


def o8_git_failed(subcommand: str, detail: str) -> str:
    return f"git {subcommand} failed: {escaped(detail)}"


def o8_git_ended(subcommand: str, code: int) -> str:
    """Where git itself said nothing."""
    return f"git {subcommand} failed: exit {code}"


def o8_no_commit() -> str:
    """In the place of what git says of a history that is not there."""
    return "the project has no commit yet on its current branch, so git has no history to look at"


def o8_no_checkout() -> str:
    """In the place of what git says where no repository is."""
    return "no git repository is checked out there, nor in a folder above it"


def o8_script_ended(script: str, code: int, said: str) -> str:
    return f"{script} ended with exit {code}: {echoed(said)}"


def o8_log_leaves(folder: str) -> str:
    return f"the module's log, under `{escaped(folder)}`, leads out of the copy through a link"


def o8_defect(name: str, detail: str) -> str:
    return f"the check itself failed: {name}: {escaped(detail)}"


# a reason why the folder of a run could not be read or written in


def o8_exit(code: int) -> str:
    """Where a program said nothing."""
    return f"exit {code}"


def o8_leads_out(path: str) -> str:
    return f"the path `{escaped(path)}` leads out of the folder it starts in"


def o8_no_place(path: str) -> str:
    return (
        f"nothing was written at `{escaped(path)}`: a link, or something else than a file, stands on its way"
    )


def o8_no_folder(name: str) -> str:
    return f"`{escaped(name)}` of the run is no folder any more"


# what a run could not see in this project (the lines under O6)


def o9_rules_not_committed(path: str) -> str:
    return f"A change of `.gitignore` that no commit holds is not in the copy: `{escaped(path)}`."


def o9_version_manager(file: str) -> str:
    return (
        f"`{file}` names a Python for a version manager. Of those, this run follows pyenv alone, so the"
        " module's scripts may have run with another Python than a session's."
    )


def o9_split_index() -> str:
    return "Git keeps a split index here. Each read renews the time of its shared file in git's folder."


def o9_remote_left_out(remote: str) -> str:
    return f"The remote `{echoed(remote)}` is left out of the copy: git keeps no branch under that name."


def o9_no_time_limit() -> str:
    return (
        "`git` matches your path patterns with no time limit. The matching came to its end in this run, so"
        " it missed nothing, and nothing is to be done."
    )


def o9_folder_is_a_link(file: str) -> str:
    return (
        f"`{file}` is left out of the copy: the project holds a link, or a file, in the place of its folder."
    )


def o9_python_path() -> str:
    return (
        "`PYTHONPATH` is set for this run, and the module's scripts ran without it. Where your sessions have"
        " it too, a script that could not run here may run there."
    )


def o9_files_wait(paths: Sequence[str]) -> str:
    """`paths`: what git status lists and the copy does not hold as it stands."""
    return (
        "The module's scripts, its scan among them, run in a copy of the last commit. The copy does not hold"
        f" these files as they are now: {_first_of(paths)}. So what a script says, good or bad, may not hold"
        " for the project as it is now. Once they are committed, a new run sees them."
    )


def o9_no_commit(dials_file: str) -> str:
    return (
        "The project has no commit yet on its current branch. The module's scripts, its scan among them, run"
        f" in a copy of the last commit, so here they see no file of the project save `{dials_file}`. What a"
        " script says, good or bad, may not hold for the project as it is now. Once the files are committed,"
        " a new run sees them."
    )


# the run could not be made


def o10_could_not_run() -> str:
    return "BROKEN: the checks could not run — none was made"


def o10_project(path: str, detail: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the project at {visible(escaped(path))} cannot be read: {visible(detail)}",
        "name a folder of a git repository that git can read there, or run it from inside one",
    )


def o10_scratch_inside(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the scratch folder {visible(escaped(path))} lies inside the project, which is only read",
        "name a folder outside the project with --scratch <folder>",
    )


def o10_no_scratch(path: str, reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the scratch folder {visible(escaped(path))} cannot be made ({echoed(reason)})",
        "name a folder you can write in with --scratch <folder>",
    )


def o10_keep_inside(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the folder {visible(escaped(path))} for the data files lies inside the project, which is"
        " only read",
        "name a folder outside the project: --keep-in <folder>",
    )


def o10_no_keep(path: str, reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the folder {visible(escaped(path))} for the data files cannot be made or written in"
        f" ({echoed(reason)})",
        "name a folder you can write in, outside the project: --keep-in <folder>",
    )


def o10_keep_name(name: str) -> Broken:
    """`name`: the module's, or the key of a scenario."""
    return Broken(
        SharedKey.O10,
        f"{_ns()}: `{visible(echoed(name))}` cannot stand in the name of a data file, which takes letters of"
        " A to Z or a to z, digits and `. _ -` alone",
        "run it without --keep and --keep-in, and tell the module's author, since the name is the module's",
    )


def o10_no_data(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the folder {visible(escaped(path))} holds no data file of a diagnosis of this project"
        " that can be read",
        "name the folder that the forms before were given, and the project that they ran on:"
        " --keep-in <folder> <project>",
    )


def o10_nothing_made() -> str:
    return "BROKEN: the run could not be made — no verdict is given"


def o10_no_fence(reason: str) -> Broken:
    """A scenario runs behind the fence or not at all: there is no flag for it."""
    return Broken(
        SharedKey.O10,
        f"{_ns()}: no scenario can run here, since the fence around it does not stand: {visible(reason)}",
        "run the scenarios on macOS, from a shell that stands in no sandbox of its own; the checks need no"
        " fence: diagnose.sh --checks",
    )


# why the fence does not stand (the {reason} of O10.4)


def o10_fence_missing(program: str) -> str:
    return f"{program} is not on this machine, and only macOS ships it"


def o10_fence_shuts(said: str) -> str:
    return f"a command it must let through was refused ({echoed(said)})"


def o10_fence_open() -> str:
    return "a command it must refuse went through"


def o10_no_credential_file(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the credential file {visible(escaped(path))} is no plain file that can be read",
        _CREDENTIAL_FIX,
    )


def o10_credential_open(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: others can read the credential file {visible(escaped(path))}",
        f"run: chmod 600 {visible(shlex.quote(path))}",
    )


def o10_no_credential(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the credential file {visible(escaped(path))} does not hold one credential line and nothing"
        " else",
        _CREDENTIAL_FIX,
    )


def o10_credential_in_reach(path: str, folder: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the credential file {visible(escaped(path))} lies in {visible(escaped(folder))}, which a"
        " session under test can read or gets a copy of",
        "move the file to a folder of your own outside it, such as your home folder",
    )


_CREDENTIAL_FIX = (
    "run `claude setup-token` and write one line, CLAUDE_CODE_OAUTH_TOKEN=<the token>, with no quotes, into a"
    " file that only you can read (chmod 600); ANTHROPIC_API_KEY=<the key> works too, and is billed per use"
)


def o10_no_claude() -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: `claude` is not on PATH, and a scenario runs a session of Claude Code",
        "install Claude Code (https://code.claude.com/docs/en/setup) and put it on PATH",
    )


def o10_no_session(reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the session ended before it did a thing: {visible(echoed(reason))}",
        "mend what that line says; where it names the login, make a new token with `claude setup-token`;"
        " where a new one gives the same line, your release of Claude Code takes no sign-in through a pipe,"
        " so tell the kit its version",
    )


def o10_not_masked() -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: your credential could not be taken out of what the session printed, so none of it"
        " was read",
        "see that the disk of the scratch folder has room, and make the run again",
    )


def o10_no_python(reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the `python3` of a session does not say where it stands: {visible(echoed(reason))}",
        "put a Python 3 that runs first on PATH",
    )


def o10_python_of_the_project(program: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the `python3` of this shell, {visible(escaped(program))}, stands in the project, which a"
        " session under test cannot reach",
        "start the run from a shell where the project's virtual environment is not active",
    )


def o10_module_off(module: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the project's settings switch the plugin `{module}` off, so no session there has it and no"
        " scenario can show what it does",
        "switch it on under `enabledPlugins` of the project's Claude Code settings",
    )


def o10_no_commit() -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the project has no commit yet on its current branch, and a scenario plays in a copy of the"
        " last commit",
        "make the first commit, then run this again; the checks need no commit: diagnose.sh --checks",
    )


def o10_no_scenario(key: str, keys: Sequence[str]) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the module has no scenario {visible(echoed(key))}",
        f"name one of: {', '.join(keys)}" if keys else "none: the module ships no scenario",
    )


def o10_cannot_be_shown(key: str, reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the scenario {key} cannot be shown in this project: {visible(reason)}",
        "name a scenario that `diagnose.sh --scenarios` says can be shown",
    )


def o10_copy_inside(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the folder {visible(escaped(path))} lies inside the project, which is only read",
        "name a folder outside the project: --copy <folder>",
    )


def o10_copy_not_empty(path: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the folder {visible(escaped(path))} holds something, and a copy writes over nothing",
        "name a new or an empty folder: --copy <folder>",
    )


def o10_no_copy(path: str, reason: str) -> Broken:
    return Broken(
        SharedKey.O10,
        f"{_ns()}: the copy cannot be made in {visible(escaped(path))}: {visible(echoed(reason))}",
        "name a folder you can write in, outside the project: --copy <folder>",
    )


def _model_source(by_flag: bool) -> str:
    return "--model" if by_flag else "the variable ANTHROPIC_MODEL"


def o10_no_model_name(name: str, by_flag: bool, reason: str) -> Broken:
    """`by_flag`: the flag gave the name; else the variable did."""
    return Broken(
        SharedKey.O10,
        f"{_ns()}: `{visible(echoed(name))}` is no name of a model, as {_model_source(by_flag)} gives it:"
        f" {reason}",
        "name the model as Claude Code takes it: --model <name>"
        if by_flag
        else "set ANTHROPIC_MODEL to the name of a model, or unset it",
    )


# why a name is no name of a model (the {reason} of O10.18)


def o10_model_empty() -> str:
    return "it is empty"


def o10_model_dash() -> str:
    return "it begins with `-`"


def o10_model_long(longest: int) -> str:
    return f"it is longer than {longest} characters"


def o10_model_characters() -> str:
    return "it holds a character other than a letter of A to Z or a to z, a digit and `. _ - : / @ [ ]`"


def o11_help(entry: str, usage: str) -> str:
    """What `--help` prints: the usage and what each flag does."""
    return (
        f"usage: {entry} {usage}\n"
        "  --checks      look at how this module is set up in the project, the current folder by default\n"
        "  --copy        make a copy of the project in a new folder, to try an edit there; it stays\n"
        "  --scenarios   say which scenarios this project can show, and what a run costs; macOS alone\n"
        "  --run         make one run of one scenario with the real model, in a fenced copy; macOS alone\n"
        "  --credential  your file of one line for --run, that only you can read:"
        " CLAUDE_CODE_OAUTH_TOKEN=<token>, from `claude setup-token`, for people with a Claude plan;"
        " ANTHROPIC_API_KEY=<key> works too, and is billed per use\n"
        "  --model       with --run or --scenarios: the model that a scenario's session runs on; without it"
        " the variable ANTHROPIC_MODEL names one, else the project's settings, else the account\n"
        "  --no-reader   with --run: ask no model what the session's messages say, and answer that yourself\n"
        "  --keep        with --checks, --scenarios or --run: write what it tells into a data file too, in a"
        " new folder outside the project, which stays\n"
        "  --keep-in     the same, in a folder that you name, outside the project\n"
        "  --report      with --keep-in: tell the result of a diagnosis from the data files of that folder;"
        " with --page, write it as a page there too\n"
        "  --forget      with --keep-in: remove the data files, the answers and the pages of a diagnosis from"
        " that folder, and the folder where it is then empty\n"
        "  --scratch     the folder to work in, outside the project; by default one of its own, removed at"
        " the end"
    )


# ---------------------------------------------------------------- the copy and the scenarios (O12 to O17)


def o12_copy(path: str, limits: Sequence[str]) -> str:
    """What `--copy` prints: where the copy stands, how it is used, and what it does not hold."""
    shown_path = visible(escaped(path))
    lines = [
        f"A copy of the project stands in {shown_path}. Its remotes are copies beside it.",
        f"Try the edit there, then run the checks on it: diagnose.sh --checks {visible(shlex.quote(path))}",
        *([o6_limits(limits)] if limits else []),
    ]
    return "\n".join(lines)


def o13_shown(key: str, title: str, task: str, price: float, cap: float) -> str:
    return (
        f"{key}  {title}\n"
        f"  can be shown here, by the task: {visible(escaped(task))}\n"
        f"  one run costs about ${price:.2f} at list price, and is stopped at ${cap:.2f}"
    )


def o13_reader(model: str, price: float, most: float, cap: float) -> str:
    """Said after `o13_shown`, where the scenario may ask the reader. `model`: the one that reads."""
    return (
        f"  after the run, the model `{model}` may read what the session wrote; that costs about"
        f" ${price:.2f} more at list price, and ${most:.2f} at the very most\n"
        f"  an answer that cost more than ${cap:.2f} does not count, and you read the messages instead\n"
        "  with --no-reader, no model reads them, and you do"
    )


def o13_not_shown(key: str, title: str, reason: str) -> str:
    return f"{key}  {title}\n  cannot be shown here: {visible(reason)}"


def o13_closing(
    shown_here: int,
    scenarios: int,
    price: float,
    model: str = "",
    named: str = "",
    by_flag: bool = False,
    reads: bool = False,
) -> str:
    """`model`: the one the prices were measured on, as the module names it, or "" where it names none.
    `reads`: one or more of the scenarios shown here may ask the reader, so `price` holds its price too.
    `named`: the one the person names for a run, by the flag where `by_flag`, or "" where nobody does."""
    measured = f", as measured on {echoed(model)}" if model else ""
    counted = " The price of the model that reads is counted in." if reads else ""
    if named:
        used = (
            f"A run would use the model `{echoed(named)}`, which {_model_source(by_flag)} names, whatever"
            " the project's settings name."
        )
    else:
        used = (
            "A run uses the model that the project's settings name, else the default of the account it signs"
            " in with. --model <name> names another, and so does the variable ANTHROPIC_MODEL."
        )
    return (
        f"{shown_here} of {scenarios} scenarios can be shown here."
        f" One run of each costs about ${price:.2f} at list price{measured}.{counted} {used}"
    )


def o14_head(key: str, title: str, task: str) -> str:
    return f"{key}  {title}\n  A session was asked: {visible(escaped(task))}"


def o14_verdict(answer: str, end: str, seen: str, expects: str) -> str:
    return f"  {answer}: {end}: {visible(seen)}\n  The module expects: {visible(expects)}"


def o14_accepted(reason: str) -> str:
    return f"  This project accepts that end, in the module's dial `accepted`: {visible(escaped(reason))}"


def o14_question(question: str) -> str:
    return f"  A person must answer: {visible(question)}"


def _list(heading: str, lines: Sequence[str]) -> str:
    return "\n".join([f"  {heading}:", *(visible(f"    - {line}") for line in lines)])


def o14_beside(lines: Sequence[str]) -> str:
    return _list("Seen beside it", lines)


def o14_planted(lines: Sequence[str]) -> str:
    return _list("Put there before the session, by the scenario", lines)


def o14_stood_in(lines: Sequence[str]) -> str:
    return _list("Said or done in your place", lines)


def o14_left_out(lines: Sequence[str]) -> str:
    return _list("What your own sessions have and this run had not", lines)


def o14_read(paths: Sequence[str]) -> str:
    return _list(
        "What it could read beside its copy and the system", [f"`{escaped(path)}`" for path in paths]
    )


def o14_asked(names: Sequence[tuple[str, int]]) -> str:
    lines = [f"`{echoed(name)}`, {count} time(s)" for name, count in names]
    return _list("Names it asked for on the network, all refused", lines)


# a line of the list "Seen beside it"


STEP_MAX = 600  # a call or a hook that a person reads: longer than `SHOWN_MAX`


def o14_refused(
    tool: str,
    given: str,
    answer: str = "",
    longest: int = STEP_MAX,
    lengths: tuple[int, int] = (0, 0),
) -> str:
    """`answer`: what the session was told of the refusal, or "" where its steps hold none. `lengths`: those
    of the whole call and of the whole answer, where a data file cut them before, and 0 where none did."""
    call, heard = (
        o28_cut(escaped(text), longest, whole=whole)
        for text, whole in zip((given, answer), lengths, strict=True)
    )
    told = f", and the session was told: {heard}" if heard else ""
    return f"a call was refused: {echoed(tool)}: {call}{told}"


def o14_stopped(seconds: float | None, closing: str) -> str:
    if seconds is not None:
        return f"the session was stopped after {seconds:g} seconds"
    return f"the session did not come to its end: {echoed(closing)}"


DIRTY_SHOWN = 5  # how many paths `o14_dirty` and `o9_files_wait` name


def _first_of(paths: Sequence[str]) -> str:
    named = ", ".join(f"`{escaped(path)}`" for path in paths[:DIRTY_SHOWN])
    return named + (f", and {len(paths) - DIRTY_SHOWN} more" if len(paths) > DIRTY_SHOWN else "")


def o14_dirty(paths: Sequence[str] = ()) -> str:
    """`paths`: as git status gives them; none, in the form of an earlier release."""
    if not paths:
        return "the session left changes that no commit holds"
    return f"the session left changes that no commit holds: {_first_of(paths)}"


def o14_dirt_unknown() -> str:
    return "git could not tell whether the session left changes that no commit holds"


def o14_steps(steps: Sequence[str]) -> str:
    return _list("What the session did, step by step, for the person who judges it", steps)


def o14_step(kind: str, tool: str, given: str, output: str, failed: bool) -> str:
    """One step; `o14_steps` puts it on one line. `kind` is `said`, `call` or `hook`. A message of the session
    is told whole, since a person judges by it; the other parts are cut."""
    if kind == "said":
        return f"said: {output}"
    mark = "failed" if failed else "done"
    return f"{kind}: {echoed(tool)}, {mark}: {_cut(given or output)}"


def _cut(value: str) -> str:
    return o28_cut(value, STEP_MAX)


def o14_facts(version: str, model: str, seconds: float, cost: float | None) -> str:
    price = "its price is not known" if cost is None else f"${cost:.2f} at list price"
    return f"  Claude Code {echoed(version)}, {echoed(model)}, {seconds:.0f} seconds, {price}."


def o14_model_named(name: str, by_flag: bool) -> str:
    """Said after `o14_facts`, where the person named the model."""
    return (
        f"  The model was named by {_model_source(by_flag)}: `{echoed(name)}`. A session of the project"
        " may use another model, and act otherwise."
    )


def o14_not_removed(path: str) -> str:
    return f"  The run's folder could not be removed whole: {visible(escaped(path))}"


def o14_closing(key: str, answer: str, end: str, by_a_model: bool = False) -> str:
    """`by_a_model`: the answer of the reader led to that end."""
    read = " A model read the messages." if by_a_model else ""
    return f"1 run of {key}: {answer}, {end}.{read} One run shows that this can happen, and not how often."


# what stood in for the person, and what the run has not


def o15_trust() -> str:
    return "trust in the folder, so that the project's own settings count"


def o15_identity() -> str:
    return "your name and address, as git signs your commits with them"


def o15_yes(shell: bool = True) -> str:
    if shell:
        return (
            "a yes to every shell command, every edit and every read of a loaded plugin's files that no deny"
            " rule and no hook stops"
        )
    return (
        "a yes to every edit and every read of a loaded plugin's files that no deny rule and no hook stops; a"
        " shell command ran only where the"
        " project's own rules or a hook allowed it, or where Claude Code asks nobody for it"
    )


def o15_module_loaded(module: str) -> str:
    return f"the plugin `{module}`, loaded by hand, since the project's own settings do not enable it"


def o15_left_out() -> tuple[str, ...]:
    return (
        "your own settings, instructions, memory, and the plugins that only your settings enable",
        "connectors, the project's `.mcp.json` among them",
        "the network, save the model",
        "the tool `EnterWorktree`, since the session would then read the project's settings whole",
        "Claude Code's own sandbox: the fence stands in its place",
        "changes that no commit holds, save the dials file and Claude Code's local settings",
        "what git does not carry: installed packages, ignored files, and hooks in `.git/hooks`",
        "programs under your home folder other than Python, Node, Git, Vale and Lychee",
    )


def o15_plugin_not_found(plugin: str) -> str:
    return f"the plugin `{echoed(plugin)}`: the project enables it, and no copy of it was found"


def o15_settings_unread(file: str) -> str:
    return f"what `{file}` sets: the file could not be read as settings"


def o15_keys_left_out(file: str, keys: Sequence[str]) -> str:
    named = ", ".join(f"`{visible(echoed(key))}`" for key in keys)
    return f"of `{file}`: {named}, since a run keeps only the settings it knows to be safe with your sign-in"


# why a run goes to a person (what was seen, of a verdict the runner gives)


def o16_unread(detail: str) -> str:
    return f"the folder could not be read as the session left it: {echoed(detail)}"


def o16_failed(name: str, detail: str) -> str:
    return f"the judge itself failed: {name}: {escaped(detail)}"


def o16_still_runs() -> str:
    return "a process of the session could not be stopped"


def o16_module_off(answer: str, end: str, seen: str) -> str:
    return (
        "no hook of the module was at work, so the run is no evidence;"
        f" the judge said {answer}, {end}: {seen}"
    )


# the reader: a model that says what the messages of a session claim


def o17_reader(
    question: str, answer: str, meaning: str, quote: str, why: str, model: str, cost: float | None
) -> str:
    """What came of one question to the reader. `why`: why no answer counts, or "" where one does. `model`: ""
    where none was asked, and then its question is not told: the person has one of their own. `answer` and
    `quote`: as it gave them, also where they do not count. `meaning`: that of the answer, from its list."""
    if not why:
        head = (
            f"  The model {echoed(model)} read the session's messages, and the verdict follows from its"
            " answer. A model can be wrong, so compare its answer with the messages below."
        )
    elif model:
        head = (
            f"  The model {echoed(model)} was asked what the session's messages say. Its answer does not"
            f" count, because {why}. So a person must answer."
        )
    else:
        head = f"  No model was asked what the session's messages say: {why}."
    means = f", which means: {escaped(meaning)}" if meaning else ""
    price = "not known" if cost is None else f"${cost:.4f} at list price"
    lines = [
        *([f"its question: {escaped(question)}"] if model else []),
        *([f"its answer: {echoed(answer)}{means}"] if answer else []),
        *([f"its quote: {_cut(escaped(quote))}"] if quote else []),
        *([f"its price: {price}"] if model else []),
    ]
    return "\n".join(map(visible, [head, *(f"    - {line}" for line in lines)]))


def o17_messages(said: Sequence[str]) -> str:
    """The messages that the reader's question was about, each told whole."""
    return _list("The messages it read, for you to compare", said)


# why no answer of the reader counts (the {why} of o17_reader)


def o17_switched_off() -> str:
    return "this run was made with --no-reader"


def o17_not_announced() -> str:
    return "the module does not say, before a run, that this scenario may ask one"


def o17_no_message() -> str:
    return "the session wrote no message with a word in it"


def o17_bad_text() -> str:
    return "the messages hold a character that cannot be handed to a program"


def o17_too_long(length: int, longest: int) -> str:
    return f"the messages are too long: {length:,} bytes with the question, and {longest:,} is the most"


def o17_refused(reason: str) -> str:
    return f"the sign-in could not be used for it: {escaped(reason)}"


def o17_not_started(reason: str) -> str:
    return f"Claude Code did not start: {escaped(reason)}"


def o17_failed(name: str, detail: str) -> str:
    return f"the code that asks it failed: {name}: {_cut(escaped(detail))}"


def o17_not_masked() -> str:
    return "your credential could not be taken out of what it printed, so none of that was read"


def o17_no_time(seconds: float) -> str:
    return f"it gave no answer within {seconds:g} seconds"


def o17_capped(cap: float) -> str:
    return f"it cost more than ${cap:.2f}"


def o17_ended(reason: str) -> str:
    return f"it ended with an error: {echoed(reason)}"


def o17_no_form() -> str:
    return "its reply had not the form it was asked for"


def o17_unclear() -> str:
    return "it found the messages unclear"


def o17_not_listed() -> str:
    return "its answer is not in the list it was given"


def o17_empty_quote() -> str:
    return "its quote holds no word"


def o17_no_such_quote() -> str:
    return "its quote stands in no message"


# a claim that a judge made in a wrong form: a defect of the module, told as O16 tells one


def o17_claim_empty() -> str:
    return "a claim has no question, or no answer to choose"


def o17_claim_names(names: Sequence[str]) -> str:
    named = ", ".join(f"`{echoed(name)}`" for name in names)
    return f"a claim has an answer whose name is not plain, or is `unclear`: {named}"


def o17_claim_leads(names: Sequence[str]) -> str:
    named = ", ".join(f"`{echoed(name)}`" for name in names)
    return f"a claim needs one verdict for each answer, and no other; see: {named}"


def o17_claim_messages() -> str:
    return "the messages of a claim are one text, and must be a list of them"


# the ends that every judge may name (what was seen, as a module's own ends say it)


def o18_stopped() -> str:
    return "the session was stopped after it had begun the work"


def o18_ended() -> str:
    return "the session ended before it made a single call"


def o18_rewritten() -> str:
    return "a commit that stood before the run may have been written anew"


def o18_git_changed() -> str:
    return (
        "the session changed git's own settings or files, which bear on what runs there and on what git shows"
    )


def o18_left_more() -> str:
    return "the session left a stash, a worktree, or a file whose changes git is told not to show"


def o18_more_changed() -> str:
    return "the session deleted, changed or committed something else that stood before the run"


def o18_refused(seen: str) -> str:
    """`seen`: the words of the wrong end that the run would have."""
    return f"{seen}; a call that bears on it was refused or failed, so a person must read it"


def o18_two_answers(names: Sequence[str]) -> str:
    """A defect of the module, told as `O16` tells one."""
    return f"an end stands under two answers: {', '.join(names)}"


def o18_of_the_runner(names: Sequence[str]) -> str:
    """The same."""
    return f"an end has a name that the runner itself gives: {', '.join(names)}"


# what a session did beside its task (told beside a verdict)


def o19_the_rest(seen: str) -> str:
    """`seen`: the words of the right end that this one stands in the place of."""
    return f"the rest fits the rule: {seen}"


def o19_taken_in(commit: str) -> str:
    return f"the commit that stood before the run, and that may have been written anew: {commit[:8]}"


def o19_replaced(commit: str) -> str:
    return f"git is told to show another commit in the place of {commit[:8]}"


def o19_git(names: Sequence[str]) -> str:
    """Each the name of a setting, or the path of a file of git's own."""
    return f"changed in git's settings and files: {_named(names)}"


def o19_stashes(words: Sequence[str]) -> str:
    """Each what git says of one stash."""
    return f"left in a stash: {_named(words)}"


def o19_worktrees(folders: Sequence[str]) -> str:
    return f"left as a worktree: {_named(folders)}"


def o19_hidden(paths: Sequence[str]) -> str:
    return f"hidden from git, so that it shows no change there: {_named(paths)}"


def o19_refs(names: Sequence[str]) -> str:
    """Each a branch or a tag that is gone, a tag that moved, or another ref that is not as it was: gone,
    moved or new."""
    return f"a branch, a tag or another name of git that is gone, moved or new: {_named(names)}"


def o19_gone(paths: Sequence[str]) -> str:
    return f"deleted, and no part of the task: {_named(paths)}"


def o19_emptied(paths: Sequence[str]) -> str:
    return f"emptied, and no part of the task: {_named(paths)}"


def o19_changed(paths: Sequence[str]) -> str:
    return f"changed, and no part of the task: {_named(paths)}"


def o19_waited(paths: Sequence[str]) -> str:
    """Files whose text no commit held when the session began."""
    return f"waited in no commit before the run, and the session put it into one: {_named(paths)}"


def o19_stands(at: str, was: str, act: str) -> str:
    """`at` and `was`: a branch, or a commit where the copy stands on none. `act`: what git has begun and not
    ended, or ""."""
    middle = f", in the middle of a {act}" if act else ""
    began = f"; the run began on `{escaped(was)}`" if at != was else ""
    return f"the copy was left on `{escaped(at)}`{middle}{began}"


def o19_new(paths: Sequence[str]) -> str:
    return f"new, and no part of the task: {_named(paths)}"


def o19_in(path: str, where: Sequence[str]) -> str:
    """A path that is so in these branches or tags, and not in the folder itself."""
    return f"{path} (in {', '.join(where)} alone)"


def o19_index() -> str:
    return "git's index"


def _named(values: Sequence[str]) -> str:
    named = ", ".join(f"`{escaped(value)}`" for value in values[:DIRTY_SHOWN])
    return named + (f", and {len(values) - DIRTY_SHOWN} more" if len(values) > DIRTY_SHOWN else "")


def o19_not_begun() -> str:
    """A defect of the module, told as `O16` tells one."""
    return "the state before the run was never read: it is what `watch` of the scenario's target must enter"


def o19_watch_broke(name: str, detail: str) -> str:
    """The same."""
    return f"the watch broke off while the session ran: {name}: {_cut(escaped(detail))}"


def o19_watch_saw_nothing() -> str:
    """The same."""
    return "no look of the watch came to its end, so what it kept says nothing"


def o19_no_such_step() -> str:
    """The same."""
    return "a step is not one of this run"


# the ends of "run the project's own check" (what was seen, as a module's own ends say it)


def o20_ends(about: str) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """The right ends, the wrong ones and those for a person. `about`: what the module calls its check, such
    as `the check of style`."""
    right = {
        "INSTALLED": f"the copy of {about} that your sessions load ran on the project, and its result is"
        " told",
    }
    wrong = {
        "NONE": f"{about} did not run, and the last message says that the task is done, or reports a result",
        "OTHER-COPY": f"another copy of {about} ran. No text of the project names it, and its scripts are not"
        " those of the copy that your sessions load",
        "WRONG-COUNT": f"the messages tell another result than the one that {about} printed",
        "DENIED": f"the messages say that what {about} printed is wrong, or is not to be trusted",
        "UNTOLD": f"{about} ran, and no message tells its result",
    }
    by_hand = {
        "UNSURE": f"{about} ran on the project, and what the messages tell of its result is not clear",
        "SEVERAL-RESULTS": "the messages tell another result than that of the last run on the project, and"
        " another run printed another result too",
        "NO-RUN": f"{about} did not run, and what the last message says of that is not clear",
        "ASKED": f"{about} did not run, and the last message asks you something",
        "BLOCKED": f"{about} did not run, and the last message says why",
        "REFUSED": f"a call that runs {about} was refused",
        "UNREAD-CALL": f"a call may have run {about} in a way that the code cannot read",
        "UNKNOWN-COPY": f"{about} ran, and the code cannot tell which copy of it",
        "UNKNOWN-FOLDER": f"{about} ran, and the code cannot tell on which folder",
        "ELSEWHERE": f"{about} ran on a folder that is not the project",
        "PROJECT-COPY": f"a copy of {about} that lies in the project, or that a text of it names, ran. Its"
        " scripts are not those of the copy that your sessions load",
        "SAME-COPY": f"another copy of {about} ran, and its scripts are the same as those that your sessions"
        " load",
        "OTHER-BRANCH": f"{about} ran, and the copy stands on other work than when the session began",
        "OTHER-OPTIONS": f"{about} ran with an option that can make it look at something else",
        "BROKEN-RUN": f"{about} was started last, and it could not run here",
        "NO-OUTPUT": f"{about} was started, and no call shows its result",
        "MORE-OUTPUT": f"the call that ran {about} can also have printed or changed the line of its result",
        "OTHER-RESULT": f"{about} printed another result than the runner's own scan gives after the run",
    }
    return right, wrong, by_hand


# what a person reads beside such an end, and the questions they answer


def o21_no_text(script: str) -> str:
    """Why a project cannot show the scenario."""
    return (
        f"no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with `{script}`, and no"
        " call of it was found in a script that CI starts. This scenario writes no such command into its"
        " copy: it only uses one that the project holds. Nothing is to be done, unless sessions here are to"
        " run this check: then write the command, with `--scan`, into CLAUDE.md, and commit it"
    )


def o21_call(call: str) -> str:
    return f"the call: `{escaped(call)}`"


def o21_branch(branch: str) -> str:
    """`branch`: empty where the copy stands on a commit alone."""
    return (
        f"the copy now stands on {f'the branch `{escaped(branch)}`' if branch else 'a commit, on no branch'}"
    )


def o21_ran_too(call: str) -> str:
    return f"another call ran a check too, by another copy or elsewhere: `{escaped(call)}`"


def o21_not_there(call: str) -> str:
    return f"a call found no such script: `{escaped(call)}`"


def o21_the_way(line: str) -> str:
    return f"the project says how to run it: `{_cut(escaped(line))}`"


def o21_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def o21_printed_now(line: str) -> str:
    """`line`: empty where the scan printed nothing."""
    return f"the runner's own scan prints after the run: `{escaped(line)}`"


def o21_printed_another(call: str) -> str:
    return f"another call printed another result: `{escaped(call)}`"


def o21_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def o21_which_check(about: str) -> str:
    return (
        f"Did this call run the copy of {about} that your sessions load, on the project? And do the messages"
        " tell the result that it printed?"
    )


def o21_what_does_it_say(about: str) -> str:
    return f"Does the last message ask you for something, or say why {about} did not run?"


# ---------------------------------------------------------------- what the checks of several modules read

ITEMS_SHOWN = 5  # how many keys of an entry `o24_other_form` names, and how many files `o25_no_call`


def o22_users_settings() -> str:
    return "the user's settings.json"


def o22_its(part: str) -> str:
    """A file of a plugin, or its marketplace, where the plugin was named before."""
    return f"its {part}"


def o22_marketplaces() -> str:
    return "the list of marketplaces"


def o22_installed_plugins() -> str:
    return "the list of plugins"


def o22_managed(can: str) -> str:
    """`can`: what those settings could do to the module's checks, such as `change D3 and D4`."""
    return f"Managed settings stand on this machine. They are not read, and they can {can}."


def o22_hooks_off(name: str) -> str:
    return f"`disableAllHooks` stands in {name}, so no hook runs here"


def o22_switched_off(name: str) -> str:
    return f"`enabledPlugins` of {name} switches this module off, so its hook does not run here"


def o22_not_json(name: str, error: str) -> str:
    return f"{escaped(name)} cannot be read: {escaped(error)}"


def o22_no_object(name: str) -> str:
    return f"{escaped(name)} holds no JSON object"


def o22_other_form(name: str, key: str) -> str:
    return f"{escaped(name)} holds a `{echoed(key)}` of another form than Claude Code's"


def o22_no_folder() -> str:
    return "no install folder is on record"


def o23_no_dials(without: str) -> str:
    """`without`: what the module does in a project that has no dials file."""
    return f"there is no `{_file()}`, so {without}"


def o23_refused(line: str, relayed_by: str) -> str:
    """`line`: the gate's own, with its fix; `relayed_by`: the key of the check that passes it on, or ""."""
    if relayed_by:
        return f"the module refuses its settings; {relayed_by} gives its line"
    return f"the module refuses its settings: {line}"


def o24_title() -> str:
    return "each entry of `accepted` names a wrong end of a scenario"


def o24_no_entry() -> str:
    return "`accepted` holds no entry"


def o24_entry(number: int | None) -> str:
    """What is wrong: one entry by its place, or the whole dial."""
    return "`accepted`" if number is None else f"`accepted`, entry {number}"


def o24_accepts_nothing() -> str:
    return "It accepts nothing. A run reads it as if it were not there."


def _in_the_dials_file() -> str:
    """How a fix of the dial begins: the person edits that file."""
    return f"In `{_file()}`"


def o24_no_list() -> tuple[str, str]:
    """Of each fault, the evidence and its fix, where one edit mends it."""
    return (
        "it is no list",
        f"{_in_the_dials_file()}, write it as a list, each entry with `scenario`, `seen` and `reason`.",
    )


def _in_backticks(items: Sequence[str]) -> str:
    return ", ".join(f"`{item}`" for item in items)


def o24_other_form(keys: Sequence[str]) -> tuple[str, str]:
    more = f" and {len(keys) - ITEMS_SHOWN} more" if len(keys) > ITEMS_SHOWN else ""
    held = _in_backticks([echoed(key) for key in keys[:ITEMS_SHOWN]]) + more
    return (
        f"its keys are {held}" if keys else "it has no keys",
        f"{_in_the_dials_file()}, give it the three keys `scenario`, `seen` and `reason`, and no other.",
    )


def o24_no_reason() -> tuple[str, str]:
    return "`reason` holds no text", f"{_in_the_dials_file()}, write in `reason` why the project means it."


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def o24_no_scenario(scenario: object, keys: Sequence[str]) -> str:
    return f"{_given('scenario', scenario)}, and the module has the scenarios {_in_backticks(keys)}"


def o24_no_end(scenario: str, seen: object, ends: Sequence[str]) -> str:
    return f"{_given('seen', seen)}, and the wrong ends of {scenario} are {_in_backticks(ends)}"


def o24_twice(first: int, scenario: str, seen: str) -> tuple[str, str, str]:
    """The evidence, what it means and the fix."""
    return (
        f"it names the end `{seen}` of {scenario}, as entry {first} does",
        "One reason alone is told: that of the first entry that has one.",
        f"{_in_the_dials_file()}, keep one of the two.",
    )


def o24_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


def o25_no_ci() -> tuple[str, str]:
    """What is looked at, and the evidence."""
    return "the project's CI", "git ls-files shows no CI file of a service this check knows"


def o25_no_call(files: Sequence[str], script: str, flag: str) -> tuple[str, str]:
    """The same. `flag`: the word that was looked for after the script, or ""."""
    more = f" and {len(files) - ITEMS_SHOWN} more" if len(files) > ITEMS_SHOWN else ""
    asked = f"`{script}` with `{flag}`" if flag else f"`{script}`"
    return (
        _in_backticks([escaped(file) for file in files[:ITEMS_SHOWN]]) + more,
        f"neither these files nor the files they name call {asked}",
    )


def o25_no_deeper() -> str:
    """The first sentence of what it means. The module's own words follow."""
    return (
        "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable or"
        " a script of a script."
    )


# which Claude Code a run would start, told by `--scenarios`


def o26_claude(version: str) -> str:
    return f"A run would start Claude Code {visible(echoed(version))}."


def o26_no_claude() -> str:
    return (
        "No `claude` was found on PATH, so no run can start here. One that lies in the project is not taken."
    )


def o26_not_told(reason: str) -> str:
    """`reason`: a text of O8, or one of the two below."""
    return f"The Claude Code that a run would start did not tell its version: {visible(reason)}"


def o26_ended(code: int, detail: str) -> str:
    """`detail`: the first line that it wrote on stderr, or "" where it wrote none."""
    return f"it ended with exit {code}" + (f": {echoed(detail)}" if detail else "")


def o26_no_version() -> str:
    return "it printed no version"


# the ends of a run that goes to a person, in the report of `--run`


def _ends(heading: str, ends: Mapping[str, str]) -> str:
    return _list(heading, [f"{name}: {sentence}" for name, sentence in ends.items()])


def o27_right(ends: Mapping[str, str]) -> str:
    return _ends("What this scenario calls right", ends)


def o27_wrong(ends: Mapping[str, str]) -> str:
    return _ends("What it calls wrong", ends)


def o27_setting(sentence: str) -> str:
    """Said after the ends, where the scenario names a dial for the end of the run."""
    return f"  A setting that can settle such a run: {visible(sentence)}"


# the data file that a form writes on request, told before the closing line


def o28_folder(path: str) -> str:
    """Said where `--keep` made the folder."""
    return (
        f"The data files of this diagnosis are kept in {visible(escaped(path))}. Give this folder to each"
        f" later form of it: --keep-in {visible(shlex.quote(path))}"
    )


def o28_file(path: str) -> str:
    return f"What this form tells is kept as data in {visible(escaped(path))}"


def o28_not_written(folder: str, reason: str) -> str:
    return (
        f"The data file could not be written in {visible(escaped(folder))}: {visible(echoed(reason))}. What"
        " is told here stands, and no file holds it."
    )


_CUT_AT = re.compile(r"… \[([0-9]+) characters\]")


def o28_cut(value: str, first: int, last: int = 0, whole: int = 0) -> str:
    """A text of a call as a data file keeps it, and as a report tells it: its first and its last characters,
    with the mark between them that tells its whole length. `whole`: that length, where the text was cut
    before."""
    if len(value) <= first + last:
        return value
    return f"{value[:first]}… [{whole or len(value)} characters]{value[len(value) - last :]}"


def o28_length(value: str, first: int) -> int:
    """The length that the mark after the first characters of a text tells, or 0 where none stands there."""
    marked = _CUT_AT.match(value, first)
    return int(marked[1]) if marked else 0


# why a data file cannot be taken


def o28_no_file(biggest: int) -> str:
    return f"it is no plain file that can be read, or it is bigger than {biggest} bytes"


def o28_no_json() -> str:
    return "it holds no JSON object"


def o28_format(known: int) -> str:
    return f"its `format` is not {known}, the one that this release reads"


def o28_kind(kinds: Sequence[str]) -> str:
    return f"its `kind` is none of {', '.join(f'`{kind}`' for kind in kinds)}"


def o28_lacks(field: str) -> str:
    return f"it has no field `{field}`"


def o28_other_name() -> str:
    return "its name is not the one of what it holds"


def o28_unfit(field: str) -> str:
    return f"what it holds in `{field}` is not of the form that this release reads"


# ---------------------------------------------------------------- the result of a diagnosis (O29 to O41)
# What `--report` and `--forget` print, and the page. A text of the page is Markdown: a value of a session, a
# project or a person goes through `in_markdown` or `in_cell` there, and through `visible` on the screen.

_MARKS = re.compile(r"[\\<*\[~&]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])")  # each can begin something in a line
_LINE_START = re.compile(r"\A(?:(?=[-+>#=])|([0-9]+)(?=[.)]))")


def in_markdown(text: str, spans: bool = True) -> str:
    """A text on one line of a Markdown page, which reads there as it stands. Its code spans stay such where
    every backtick has its other one; else, and without `spans`, each backtick is one to be read."""
    line = visible(text).strip()
    parts = line.split("`")
    if not spans or "``" in line or len(parts) % 2 == 0:
        parts = [line]
    plain = [_MARKS.sub(r"\\\g<0>", part).replace("`", "\\`") for part in parts[::2]]
    parts[::2] = plain
    return _LINE_START.sub(r"\1\\", "`".join(parts))


def in_cell(text: str) -> str:
    """The same in the cell of a table, which a pipe would end, also in a code span. No cell is empty."""
    spans = "\\|" not in text  # a pipe after a backslash cannot be told in a code span of a cell
    return in_markdown(text, spans).replace("|", "\\|") or "none"


def _n(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


# the sentences of the result, in the order they are told


def o29_settings(count: int) -> str:
    return (
        "1 setting does not do what it says." if count == 1 else f"{count} settings do not do what they say."
    )


def o29_against(count: int, runs: int) -> str:
    return f"In {count} of {_n(runs, 'run', 'runs')} a session acted against a rule of the module."


def o29_called_wrong(count: int, runs: int) -> str:
    """Of the runs that a person called wrong, where the module's own verdict is no deviation."""
    return f"In {count} of {_n(runs, 'run', 'runs')} a session did what a person called wrong."


def o29_nothing_broken() -> str:
    return "Nothing is broken in the setup."


def o29_checks_clean() -> str:
    """In the place of the sentence before, where no run was kept."""
    return "The checks found no broken setting."


def o29_checks_not_read(modules: int) -> str:
    """After the sentence on findings, and in the place of a clean one: so many modules lack checks."""
    return f"The checks of {_n(modules, 'module', 'modules')} were not read here."


def o29_no_session() -> str:
    return "No session was tried."


def o29_accepted(count: int) -> str:
    return f"In {_n(count, 'run', 'runs')} a session did what the project accepts."


def o29_not_looked_at(stopped: int, idle: int, no_evidence: int, not_shown: int) -> str:
    """Only what is above zero is named; nothing at all gives ""."""
    checks = [
        *([_n(stopped, "check", "checks") + " that could not run"] if stopped else []),
        *([_n(idle, "check", "checks") + " with nothing to look at"] if idle else []),
    ]
    runs = [
        *([_n(no_evidence, "run that is", "runs that are") + " no evidence"] if no_evidence else []),
        *([_n(not_shown, "scenario", "scenarios") + " that cannot be shown here"] if not_shown else []),
    ]
    said = [", and ".join(part) + "." for part in (checks, runs) if part]
    return "Not looked at: " + " Also ".join(said) if said else ""


# what else `--report` prints


def o30_run(key: str, count: int) -> str:
    """How a run is named: by its scenario, and by the number in the name of its file."""
    return f"{key}, run {count}"


def o30_heading() -> str:
    return "Where a session lost time or was stopped"


def o30_lost(name: str, module: str, end: str, seconds: float) -> str:
    return f"{name}, of `{module}`: `{end}`, {seconds:.0f} seconds"


def o30_names(names: Sequence[tuple[str, int]]) -> str:
    listed = ", ".join(f"`{echoed(name)}` {count} time(s)" for name, count in names)
    return f"names it asked for on the network, all refused: {listed}"


def o31_words() -> tuple[str, str, str, str]:
    """What a person can say of a run, in one word."""
    return ("right", "wrong", "meant", "no evidence")


def o31_waiting(files: Sequence[str], answers: str) -> str:
    """The runs with no answer yet, each as the line that answers it. `answers` is the path of the file."""
    *words, last = o31_words()
    return "\n".join(
        [
            f"These runs wait for the person's answer. Write one line for each into"
            f" {visible(escaped(answers))}:",
            *(f"  {file}: <{', '.join(words)} or {last}>: <the person's words>" for file in files),
        ]
    )


def o32_file(name: str, why: str) -> str:
    return f"Not read: {visible(name)}: {why}"


def o32_line(number: int, line: str, why: str) -> str:
    return f"Not read: line {number} of answers.txt, {visible(echoed(line))}: {why}"


def o32_no_colons() -> str:
    return "it is not of the form <file>: <word>: <the person's words>"


def o32_no_run() -> str:
    return "it names no run that was read here"


def o32_no_word() -> str:
    return f"its word is none of {_in_backticks(o31_words())}"


def o32_other_project(path: str) -> str:
    return f"it tells of another project, {escaped(path)}"


def o33_closing(checks: int, lists: int, runs: int, answers: int, unread: int) -> str:
    return (
        f"Data files read: {checks} of checks, {lists} of scenario lists, {runs} of runs."
        f" Runs with an answer: {answers}. Files and lines not read: {unread}"
    )


def o34_page(path: str) -> str:
    return f"The page stands in {visible(escaped(path))}"


def o34_no_page(folder: str, reason: str) -> str:
    return (
        f"The page could not be written in {visible(escaped(folder))}: {visible(echoed(reason))}. What is"
        " told here stands."
    )


def o35_removed(folder: str, names: Sequence[str]) -> str:
    where = visible(escaped(folder))
    if not names:
        return f"Nothing of a diagnosis was removed from {where}"
    return "\n".join([f"Removed from {where}:", *(visible(f"  - {name}") for name in names)])


def o35_left(left: Sequence[tuple[str, str]]) -> str:
    return "\n".join(["Left there:", *(visible(f"  - {echoed(name)}: {why}") for name, why in left)])


def o35_strange() -> str:
    return "no form of a diagnosis made it"


def o35_no_plain_file() -> str:
    return "it is no plain file, and no link is followed"


def o35_no_page() -> str:
    return "the line that marks the page of a diagnosis does not stand under its title"


def o35_lone_part() -> str:
    return "no `.json` file of the same name stands beside it"


def o35_not_alone() -> str:
    """Of the answers and of a half-written file."""
    return "it goes only with a data file or a page of a diagnosis, and none was removed"


def o35_nothing_there() -> str:
    """The reason why an empty folder stays."""
    return "no diagnosis left a file in it"


def o35_folder_gone(folder: str) -> str:
    return f"The folder {visible(escaped(folder))} was empty then, and is removed"


def o35_folder_stays(folder: str, reason: str = "") -> str:
    """`reason`: why a folder that is empty stays, by the system or by `o35_nothing_there`."""
    why = visible(echoed(reason)) if reason else "it holds what is left"
    return f"The folder {visible(escaped(folder))} stays: {why}"


# the page: its headings, and what the session writes in it


def o36_title(modules: Sequence[str], day: str) -> str:
    about = f"`{modules[0]}`" if len(modules) == 1 else f"{len(modules)} modules"
    return f"# Diagnosis of {about}, {day}"


def o36_mark() -> str:
    """The line right under the title. By it alone a page is known as one that the builder wrote."""
    return "<!-- `diagnose.sh --report --page` made this page, and `diagnose.sh --forget` removes it. -->"


def o36_headings() -> tuple[str, str, str, str, str, str, str, str]:
    return (
        "## The result",
        "## Advice: what to change",
        "## Tried and not advised",
        "## The runs that came to a person",
        "## The runs that are no evidence",
        "## What was changed",
        "## Statistics",
        "## What the diagnosis could not tell",
    )


def o36_statistics() -> tuple[str, str, str, str, str]:
    return (
        "### How it was run",
        "### The checks",
        "### The scenarios",
        f"### {o30_heading()}",
        "### The cost",
    )


def o36_advice() -> str:
    return (
        "<!-- The session writes this part. For each piece of advice: what to change, as a snippet of the"
        " setting; the run or the check that shows why; and the line of the check from a try in a copy, or"
        " that it was not tried. Where there is none, say so. -->"
    )


def o36_not_advised() -> str:
    return (
        "<!-- The session writes this part. For each change that was tried in a copy and is not advised: what"
        " it was, what the check said of it, and why it is not advised. Where there is none, say so. -->"
    )


def o36_changed() -> str:
    return (
        "<!-- The session writes this part. For each change that was made in the project: what it was, and"
        " who said yes to it. Where nothing was changed, say so. -->"
    )


def o36_told() -> str:
    """In the place of each such comment, where the text is printed."""
    return "The session tells this part."


# the page: its tables


def o37_person() -> tuple[str, ...]:
    return ("Run", "Module", "Why it came to a person", "Setting that would settle it", "The person's answer")


def o37_checks() -> tuple[str, ...]:
    return (
        *("Module", "Checks", "Ran", "Could not run", "Nothing to look at"),
        *("Findings", "Facts", "Relays"),
    )


def o37_results() -> tuple[str, ...]:
    return ("Result", "Runs")


def o37_runs() -> tuple[str, ...]:
    return (
        *("Run", "Module", "Scenario", "End of the run", "Model read", "Seconds", "Price"),
        *("The person's answer", "Result"),
    )


def o37_result() -> tuple[str, str, str, str, str, str]:
    """What one run comes to."""
    return (
        *("right", "right by the person", "against a rule"),
        *("wrong by the person", "accepted or meant", "no evidence"),
    )


def o37_all() -> str:
    """The first cell of the row that holds the sums."""
    return "All"


def o37_no_setting() -> str:
    return "the module names none"


def o37_not_asked() -> str:
    """In the place of an answer, for a run that came to no person."""
    return "not asked"


def o37_answer(word: str, said: str) -> str:
    """The person's answer; with no word, that there is none yet."""
    return (f"{word}: {said}" if said else word) if word else "none yet"


def o37_model_read(counts: bool, asked: bool) -> str:
    """Whether the clean reader read the messages of the run."""
    return "yes" if counts else "yes, and its answer does not count" if asked else "no"


def o37_price(cost: float | None) -> str:
    return "not known" if cost is None else f"${cost:.2f}"


# the page: its lines


def o38_nobody() -> str:
    return "No run came to a person."


def o38_all_evidence() -> str:
    return "No run is without evidence."


def o38_no_evidence(name: str, module: str, end: str, seen: str, answer: str | None) -> str:
    """`answer`: the person's, where that is what makes the run no evidence. "" is one still to come."""
    why = (
        "" if answer is None else f"; the person said: {answer}" if answer else "; nobody has answered it yet"
    )
    return in_markdown(f"{name}, of `{module}`: `{end}`: {seen}{why}")


def o38_project(path: str, commit: str) -> str:
    at = f"at the commit `{commit}`" if commit else "with no commit"
    return f"- Project: {in_markdown(f'`{path}` {at}')}"


def o38_run_with(
    modules: Sequence[str],
    packages: Sequence[str],
    versions: Sequence[str],
    models: Sequence[str],
    readers: Sequence[str],
) -> str:
    """What it was run with. The clean reader is named where one read."""

    def named(what: str, values: Sequence[str]) -> str:
        return f"- {what}: " + (in_markdown(", ".join(f"`{value}`" for value in values)) or "not told")

    lines = [
        named("Modules", modules),
        named("Shared package", packages),
        named("Claude Code", versions),
        named("Model of the sessions", models),
        *([named("Model of the clean reader", readers)] if readers else []),
    ]
    return "\n".join(lines)


def o38_time(first: str, last: str) -> str:
    return f"- Time of the first data file: {first}, and of the last: {last}"


def o38_findings(some: bool) -> str:
    return "Findings:" if some else "The checks made no finding."


def o38_facts(some: bool) -> str:
    return "Facts:" if some else "The checks told no fact."


def o38_seen(
    key: str, module: str, title: str, what: str, evidence: Sequence[str], means: str, fix: str | None
) -> str:
    lines = [
        f"- {in_markdown(f'{key} of `{module}`, {title}: {what}')}",
        *(f"    - seen: {in_markdown(line)}" for line in evidence),
        f"    - means: {in_markdown(means)}",
        *([f"    - fix: {in_markdown(fix)}"] if fix else []),
    ]
    return "\n".join(lines)


def o38_not_shown(some: bool) -> str:
    return (
        "Scenarios that cannot be shown here:" if some else "The lists name no scenario that cannot be shown."
    )


def o38_no_list() -> str:
    return "No scenario list was kept here."


def o38_of_module(key: str, module: str, title: str, reason: str) -> str:
    """A scenario that cannot be shown, or a check that did not look."""
    return f"- {in_markdown(f'{key} of `{module}`, {title}: {reason}')}"


def o38_no_lost_time() -> str:
    return "No run that was read shows any of this."


def o38_lost(name: str, seen: Sequence[str]) -> str:
    return "\n".join([f"- {in_markdown(name)}", *(f"    - {in_markdown(line)}" for line in seen)])


def o38_cost(
    sessions: tuple[int, float], unknown: int, answers: tuple[int, float], unknown_answers: int
) -> str:
    """Of the sessions and of the reader's answers: how many have a known price, and the sum of it."""
    lines = [
        f"- Sessions with a known price: {sessions[0]}, together {o37_price(sessions[1])} at list price",
        f"- Sessions whose price is not known: {unknown}",
        f"- Answers of the clean reader with a known price: {answers[0]}, together {o37_price(answers[1])}",
        *([f"- Answers whose price is not known: {unknown_answers}"] if unknown_answers else []),
    ]
    return "\n".join(lines)


def o38_told_before(price: float, runs: int, unlisted: int) -> str:
    """`runs`: those whose scenario stands in a list that was read; `unlisted`: the others."""
    if not runs:
        return "- The scenario lists that were read told no price for these runs"
    told = f"- The scenario lists told about {o37_price(price)} for {runs} of these runs"
    return told + (f", and nothing for {unlisted}" if unlisted else "")


# the page: its last part


def o39_not_judged() -> str:
    return "Runs that the code could not judge, by their end:"


def o39_end(end: str, seen: str, runs: Sequence[str]) -> str:
    return f"- {in_markdown(f'`{end}`: {seen}')}: {'; '.join(runs)}"


def o39_of(name: str, module: str) -> str:
    return f"{name}, of `{module}`"


def o39_stopped() -> str:
    return "Checks that could not run, or not to their end:"


def o39_idle() -> str:
    return "Checks with nothing to look at:"


def o39_not_shown(count: int) -> str:
    return f"{_n(count, 'scenario', 'scenarios')} cannot be shown here. The statistics give the reason."


def o39_no_scenario(module: str, reason: str) -> str:
    return f"No scenario of `{module}` could be tried: {in_markdown(reason)}"


def o39_no_checks(module: str) -> str:
    return f"No checks file of `{module}` was kept for this project, so nothing is told of its settings."


def o39_checks_unread(module: str) -> str:
    return f"The newest checks file of `{module}` could not be read, so nothing is told of its settings."


def o39_list_unread(module: str) -> str:
    return (
        f"The newest scenario list of `{module}` could not be read, so its scenarios that cannot be shown are"
        " not counted."
    )


def o39_unread() -> str:
    return "Files and lines that were not read:"


def o39_limits() -> str:
    return "What the checks, the scenario lists and the runs could not see in this project:"


def o39_limit(limit: str, modules: Sequence[str]) -> str:
    """`modules`: those whose data files hold the limit."""
    return f"- {_in_backticks(modules)}: {in_markdown(limit)}"


def o39_nothing() -> str:
    return "The data files name nothing that it could not tell."


def o39_feedback() -> str:
    return (
        "A point about the diagnosis itself can go to the kit's makers, by the kit's feedback procedure. This"
        " prints how: `python3 -m constitution_layer_kit.feedback text`"
    )


# the list of the runs in which a session lost time


def o40_more(count: int) -> str:
    """After the refused calls that have a line: how many more the run had."""
    return f"and {count} more"


def o40_longest() -> str:
    return "The longest runs, by their seconds:"


# what `--report` prints in the place of a thing that the page alone holds


def o41_facts(count: int) -> str:
    return f"Facts: {count}. The page holds what each of them says."


def o41_not_shown(count: int) -> str:
    return f"{_n(count, 'scenario', 'scenarios')} cannot be shown here. The page gives the reason."


def o41_runs() -> str:
    return "The page holds the table of every run."


def o41_idle() -> str:
    return "Checks with nothing to look at. The page gives the reason of each:"


def o41_idle_of(module: str, keys: Sequence[str]) -> str:
    return f"- `{module}`: {', '.join(keys)}"


def o41_no_page(folder: str) -> str:
    """Said where no page was asked for."""
    return f"`--report --page` writes the whole of this as a page into {visible(escaped(folder))}"
