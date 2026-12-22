"""The texts of this module's own findings, skips and dial failures, as functions with typed
parameters; the texts every gate shares live in the shared package's messages module.

Error messages are a teaching surface: a finding states what failed, why the rule exists
(one clause), and the exact fix; a configuration failure is one self-sufficient line. Every
function name starts with the stable key of its text (r1_, g1_, c5_, ...), so a text can be
cited, reviewed and asserted by key. A reader must be able to act on a message without
holding any other document: no text here cites one.
"""

from __future__ import annotations

import shlex
from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped, patterns, reason_fix
from constitution_layer_kit.model import Broken, Finding, SharedKey

from .model import ActKey, Key, ToolKey

_MENTION = "{pattern: <regular expression whose whole match is a document's id>}"
_LANE = "{pattern: <regular expression>, names: <what the form cites>, fix: <the link form to write>}"


def _ns() -> str:
    return identity.current().namespace


def _file() -> str:
    return identity.dials_file()


# ---------------------------------------------------------------- findings: the forms of a reference

_WHY_BARE = (
    "a bare handle resolves only inside its home document: elsewhere no reader can follow it, no"
    " check can test it, and a move cannot find it"
)


def r1_bare_form(rel: str, line: int, match: str, names: str, fix: str) -> Finding:
    """`names` and `fix` are the project's words, from its lane; the reason is never theirs."""
    return Finding(
        Key.R1,
        f"{escaped(rel)}:{line}: '{echoed(match)}' cites {echoed(names)} by a bare handle",
        _WHY_BARE,
        f"write it as a link: {escaped(fix)}",
    )


def r2_bare_id(rel: str, line: int, doc_id: str, owner: str, path_to_owner: str) -> Finding:
    return Finding(
        Key.R2,
        f"{escaped(rel)}:{line}: document id '{escaped(doc_id)}' stands in backticks and is no link",
        "an id names a document that can move: only a link lets a reader reach it and lets a move repair it",
        f"write [{escaped(doc_id)}]({escaped(path_to_owner)}) — the path from this document to"
        f" {escaped(owner)}",
    )


def r3_id_link_astray(
    rel: str, line: int, doc_id: str, target: str, owner: str, path_to_owner: str
) -> Finding:
    return Finding(
        Key.R3,
        f"{escaped(rel)}:{line}: the link's text is document id '{echoed(doc_id)}', and its target"
        f" {echoed(target)} is not that document ({escaped(owner)})",
        "a link that shows one document's id and opens another misleads every reader who trusts the text",
        f"point it at {escaped(path_to_owner)}; after a move, every such link is repaired at once by:"
        f" {mover_command('--ids')}",
    )


def r4_one_machine(rel: str, line: int, match: str) -> Finding:
    return Finding(
        Key.R4,
        f"{escaped(rel)}:{line}: '{echoed(match)}' is a path on one machine",
        "it resolves on the machine it was written on and nowhere else",
        "link a file of this repository by its relative path, or cite the public address the fact was"
        " verified at, or drop the reference",
    )


# ---------------------------------------------------------------- findings: the whole tree

_WHY_BROKEN = (
    "a reference that does not resolve fails the reader exactly when they need it, and nobody else sees it"
)


LINK_TARGET = "link target"  # R5's words before the file it misses, which rule W3 of the effect report reads


def r5_no_target(rel: str, line: int, destination: str) -> Finding:
    return Finding(
        Key.R5,
        f"{escaped(rel)}:{line}: {LINK_TARGET} {echoed(destination)} does not exist",
        _WHY_BROKEN,
        "correct the path; if the target was moved by hand, repair every link to it by:"
        f" {mover_command('--moved', '<old path>', '<new path>')}; if it was deleted, remove the link and"
        " state here what it was cited for",
    )


def r5_unresolved(rel: str, line: int, destination: str, words: str) -> Finding:
    """A break the link checker reports in words this module has no text of its own for."""
    return Finding(
        Key.R5,
        f"{escaped(rel)}:{line}: link target {echoed(destination)} does not resolve: {echoed(words)}",
        _WHY_BROKEN,
        "correct the link so that it names a file of this repository by its relative path",
    )


# the words of R6's fix that rule W3 of the effect report reads in a red's text to know what it taught
ADD_ANCHOR = 'or add <a id="'
BEFORE = "before the cited place in"


def r6_no_anchor(
    rel: str, line: int, destination: str, fragment: str, target: str, other_case: str | None
) -> Finding:
    hint = f" (it has '{escaped(other_case)}': an anchor's case counts)" if other_case is not None else ""
    fix = (
        f"cite '{escaped(other_case)}' as it is written"
        if other_case is not None
        else f'cite an anchor the target carries, {ADD_ANCHOR}{escaped(fragment)}"></a> on its own line'
        f" {BEFORE} {escaped(target)}"
    )
    return Finding(
        Key.R6,
        f"{escaped(rel)}:{line}: {echoed(destination)} has no anchor '{escaped(fragment)}'{hint}",
        _WHY_BROKEN,
        fix,
    )


def r7_heading_anchor(rel: str, line: int, destination: str, target: str) -> Finding:
    return Finding(
        Key.R7,
        f"{escaped(rel)}:{line}: {echoed(destination)} resolves only through a heading — its generated name,"
        f" or a {{#key}} written after it — not through an anchor written in {escaped(target)}",
        "a generated name changes when the heading is reworded, and every link through it breaks unseen",
        f'add <a id="<short fixed key>"></a> on its own line before that heading in {escaped(target)} and'
        f" cite the key; a repository whose links go through headings sets {_ns()}:"
        f" {{heading_anchors: allow}} in"
        f" {_file()} until they are converted",
    )


def r8_unknown_mention(rel: str, line: int, match: str) -> Finding:
    return Finding(
        Key.R8,
        f"{escaped(rel)}:{line}: '{echoed(match)}' names a document no covered document carries as its id",
        "outside Markdown no link checker follows a name, so it dangles unseen once the document is"
        " renamed or deleted",
        "correct the name, or drop the mention and state the rule in words",
    )


# ---------------------------------------------------------------- findings: a dial that reaches no file


def r9_territories(territories: Sequence[str]) -> Finding:
    return Finding(
        Key.R9,
        f"{_file()}: {_ns()}.territories {patterns(territories)} matches no Markdown file git lists",
        "a scan that examines no document checks no link, and its green would read as a checked tree",
        "correct the patterns, whose case counts, or remove the key, whose default is every Markdown file;"
        " where the first document is still to come, the red ends once git lists it",
    )


def r10_lane_home(position: int, home: Sequence[str]) -> Finding:
    return Finding(
        Key.R10,
        f"{_file()}: {_ns()}.lanes[{position}].home {patterns(home)} matches no Markdown file git lists",
        "a lane is silent at home; with a home that matches nothing, a bare form in a covered home document"
        " gets a wrong fix",
        "correct the patterns, whose case counts, before any bare handle of this lane is rewritten as a"
        " link, or remove home where no document keeps the form bare",
    )


def r11_mention_files(position: int, files: Sequence[str]) -> Finding:
    return Finding(
        Key.R11,
        f"{_file()}: {_ns()}.mentions[{position}].files {patterns(files)} matches no file the scan reads for"
        " mentions: one git lists that is no Markdown, no link and not binary",
        "a mention that reads no file finds no dangling name, and its green would read as checked files",
        "correct the patterns, whose case counts, or remove files to read every such file; where the first"
        " such file the patterns match is still to come, the red ends once git lists it",
    )


# ---------------------------------------------------------------- the link checker cannot be used

_INSTALL = "https://lychee.cli.rs/installation/"


def x1_no_lychee(floor: str) -> Broken:
    return Broken(
        ToolKey.X1,
        f"{_ns()} needs lychee {floor} or newer and found none on PATH",
        f"install it ({_INSTALL}), then run the scan — until then no reference is checked for resolving",
    )


def x2_lychee_too_old(floor: str, said: str) -> Broken:
    found = f"found '{echoed(said)}'" if said else "its version could not be read"
    return Broken(
        ToolKey.X2,
        f"{_ns()} needs lychee {floor} or newer, {found}",
        f"install a current one ({_INSTALL}), then run the scan — until then no reference is checked for"
        " resolving",
    )


def x3_no_report(what: str, first_line: str) -> Broken:
    said = f" ({escaped(first_line)})" if first_line else ""
    return Broken(
        ToolKey.X3,
        f"lychee gave no report: {what}{said}",
        "this is a defect of the gate's invocation or of the installed lychee, not of the repository; run"
        " lychee --version and report both to whoever maintains the plugin — until then no reference is"
        " checked for resolving",
    )


def x3_too_slow(seconds: float) -> Broken:
    """The budget of a check after a write ran out inside lychee's run: lychee is not at fault, the tree
    is large. `seconds` is the whole budget, not what was left for the run when it began."""
    return Broken(
        ToolKey.X3,
        f"lychee gave no report within the {seconds:g} s a check after a write waits, the tree's reading"
        " and masking counted",
        "a large tree can take lychee longer than that; run the scan, which waits for lychee as long as it"
        " takes — until then no reference is checked for resolving",
    )


def x3_out_of_time(seconds: float, before_write: bool) -> Broken:
    """The budget of a hook's check ran out before the check was done: the module's own reading, and after a
    write the masking too, of a large tree took all of it, so lychee, which after a write was not yet run,
    is not blamed. Before a write there is no lychee at all: the line names the reading alone."""
    if before_write:
        return Broken(
            ToolKey.X3,
            f"the check before a write used its {seconds:g} s reading the covered documents",
            "a large tree takes longer than that to read; run the scan, which waits as long as it takes"
            " — until then the references of this write are not checked",
        )
    return Broken(
        ToolKey.X3,
        f"the check after a write used its {seconds:g} s reading and masking the tree before lychee could"
        " run",
        "a large tree takes longer than that to read; run the scan, which waits as long as it takes — until"
        " then no reference is checked for resolving",
    )


# ---------------------------------------------------------------- green, skip and count lines


def g1_covered() -> str:
    return "a covered document"


def g1_skip_not_covered(rel: str) -> str:
    return f"{escaped(rel)} is not covered ({_ns()}.territories)"


def f9_after_write(rel: str, links: int, findings: int, shown_first: int | None) -> str:
    """The count line of the check after a write: the whole tree is examined, and the findings
    that involve the written document are reported — all, or the first so many."""
    cut = f" — the first {shown_first} shown" if shown_first is not None else ""  # by count or by size
    return f"{links} link(s) of the whole tree examined, {findings} finding(s) involve {escaped(rel)}{cut}"


def c12_event(name: str) -> Broken:
    return Broken(
        SharedKey.C12,
        f"hook input names the event '{echoed(name)}', which this gate is not wired to",
        "wire the gate to PreToolUse and PostToolUse on Write|Edit, as the plugin's hooks file does; to"
        " check a repository by hand run it with --scan [<dir>]",
    )


def f9_scan_tail(documents: int, links: int, scanned: int, lanes: int, mentions: int, files: int) -> str:
    tail = (
        f"{documents} document(s) and {links} link(s) examined, {scanned} Markdown file(s) scanned,"
        f" {lanes} lane(s)"
    )
    return tail + (f", {mentions} mention pattern(s) over {files} other file(s)" if mentions else "")


# ---------------------------------------------------------------- this module's dial failures


def _c5(detail: str, fix: str) -> Broken:
    return Broken(SharedKey.C5, f"{_file()}: {detail}", fix)


def c5_territories() -> Broken:
    return _c5(
        f"{_ns()}.territories must be a non-empty list of path patterns",
        f"write it as {_ns()}: {{territories: ['*.md']}}, or remove the key:"
        " every Markdown file is then covered",
    )


def c5_switch(dial: str) -> Broken:
    return _c5(
        f"{_ns()}.{dial} must be refuse or allow",
        f"write {dial}: allow, or remove the key: refuse is the default",
    )


def c5_governed_only() -> Broken:
    return _c5(
        f"{_ns()}.governed_only must be true or false",
        "write governed_only: true to cover only documents a policy governs, or remove the key",
    )


_GOVERNED_ONLY_NEEDS_ROOT = "name the root policy, or remove governed_only"


def c5_governed_only_without_root() -> Broken:
    """The gate's twin of the mover's V5: a skip would let a write through with nothing examined."""
    return _c5(
        f"{_ns()}.governed_only is set and no root_policy is named, so nobody can say which documents a"
        " policy governs",
        _GOVERNED_ONLY_NEEDS_ROOT,
    )


def c5_mentions_not_a_list() -> Broken:
    return _c5(
        f"{_ns()}.mentions must be a list of mention patterns",
        f"write it as {_ns()}: {{mentions: [{_MENTION}]}}, or remove the key",
    )


def c5_mention(position: int, what: str) -> Broken:
    return _c5(
        f"entry {position} of {_ns()}.mentions {what}",
        f"write the entry as {_MENTION}; files: [<patterns>] is optional",
    )


def mention_not_a_mapping() -> str:
    return "is not a mapping of pattern and files"


def mention_unknown_key(key: str) -> str:
    return f"carries the key '{echoed(key)}'; a mention holds pattern and files, and nothing else"


def mention_files() -> str:
    return "has files that is not a list of path patterns"


def c5_lanes_not_a_list() -> Broken:
    return _c5(
        f"{_ns()}.lanes must be a list of lanes",
        f"write it as {_ns()}: {{lanes: [{_LANE}]}}, or remove the key",
    )


def c5_lane(position: int, what: str) -> Broken:
    return _c5(
        f"entry {position} of {_ns()}.lanes {what}",
        f"write the entry as {_LANE}; home: [<patterns>] is optional",
    )


def lane_not_a_mapping() -> str:
    return "is not a mapping of pattern, names, fix and home"


def lane_unknown_key(key: str) -> str:
    return f"carries the key '{echoed(key)}'; a lane holds pattern, names, fix and home, and nothing else"


def lane_needs(field: str) -> str:
    return f"needs {field}: a non-empty string"


def lane_home() -> str:
    return "has a home that is not a list of path patterns"


def lane_pattern(error: str) -> str:
    return (
        f"has a pattern that is no regular expression ({escaped(error)}) — in YAML write it in single"
        " quotes, where a backslash stands for itself"
    )


def lane_pattern_control(char: str) -> str:
    """A lane's or a mention's pattern holding a control character — what YAML's double quotes make
    of `\\b` — is refused before it is compiled, since it would match nothing and pass in silence."""
    return (
        f"has a pattern holding the control character {char!r} — YAML's double quotes turn a backslash"
        " escape into one, so the pattern would match nothing and pass in silence; write it in single"
        " quotes, where a backslash stands for itself"
    )


# ---------------------------------------------------------------- the mover: a generator, never a gate


def mover_command(*arguments: str) -> str:
    """The mover as a command a reader can paste: the plugin's own path, resolved."""
    script = identity.current().plugin_root / "scripts" / "move-document.sh"
    return " ".join(["sh", f'"{script}"', *arguments])


def v1_moved(old: str, new: str) -> str:
    return f"MOVED: {escaped(old)} → {escaped(new)}"


def v2_rewrote(rel: str, links: int) -> str:
    return f"REWROTE: {escaped(rel)}: {links} link(s)"


def v3_mention(rel: str, line: int, text: str) -> str:
    return (
        f"MENTION: {escaped(rel)}:{line}: '{echoed(text)}' names the old path outside a link — read it"
        " and decide; nothing was changed"
    )


def v4_count(files: int, links: int, mentions: int) -> str:
    return (
        f"{files} file(s) rewritten, {links} link(s), {mentions} mention(s) listed; the whole tree is"
        " checked next"
    )


def v4_nothing_changed() -> str:
    return "BROKEN: the move could not run — nothing was changed"


def v4_moved_back(old: str) -> str:
    return (
        f"BROKEN: the move could not run — the file was moved back to {escaped(old)}, and nothing was changed"
    )


def v4_move_back_failed(old: str, new: str, detail: str) -> str:
    return (
        f"BROKEN: the move could not be undone — git mv refused to move {escaped(new)} back to"
        f" {escaped(old)}: {escaped(detail)}; the file is at {escaped(new)}"
    )


def v4_at_new(
    old: str, new: str, here: tuple[str, str, Sequence[str]] | None, gone: bool | None = True
) -> str:
    """The file stands at `new`. `here`: the old path, the new path and the folders the move made that
    stand, as the user types them where they stand. Where it is given, no rewrite can have begun, and the
    line teaches the finish, --moved, and the undo, git mv back and rmdir of the folders; where it is None, a
    rewrite may have begun, and the line teaches neither, since --moved would rewrite the moved document's
    own links once more. `gone`: the system said, when the line was made, that no file stands at the old
    path, which --moved needs; where a name answered there (False), no finish is taught; where the system
    refused the question (None), neither the finish nor the undo is, since git could not put the file back
    there either. A command whose paths do not all print as themselves is not printed (`_unprintable`)."""
    line = (
        f"BROKEN: the act stopped after git moved {escaped(old)} to {escaped(new)}: the file stands at"
        f" {escaped(new)}"
    )
    if here is None:
        return line
    here_old, here_new, folders = here
    shown = _unprintable(here_old, here_new, *folders)  # a folder of the move is a folder of the new path
    if shown:
        return f"{line}; {_no_command(shown, 'to finish or undo the move')}"
    if gone is None:
        return (
            f"{line}; the system will not say whether {escaped(old)} is gone, so no command is given to"
            " finish or undo the move"
        )
    if gone:
        finish = (
            f"to finish the move, run {mover_command('--moved', '--', _shell(here_old), _shell(here_new))}"
        )
    else:
        finish = (
            f"the system does not say that {escaped(old)} is gone, and --moved needs it gone, so no command"
            " is given to finish the move"
        )
    rmdir = f" && rmdir -- {' '.join(_shell(folder) for folder in folders)}" if folders else ""
    return f"{line}; {finish}; to undo it, run git mv -- {_shell(here_new)} {_shell(here_old)}{rmdir}"


def v4_cut_short(rel: str, held: bool | None, here: str | None) -> str:
    """`rel`: the document as listed. `held`: whether git's index holds the file the rewrite went into, as
    the line observed; None where it could not say. `here`: that file's path as the user types it where they
    stand, for the command; None where the line asked nothing of the system, and then no command is taught.
    The file is the document itself, or the file it leads to where the document is a link. The line says
    what may be: the open may not have come, or the text may be whole. The command reads its path literally,
    as git's pathspecs otherwise would not, and is not printed where the path does not print as itself
    (`_unprintable`)."""
    head = (
        f"BROKEN: {escaped(rel)} may have been opened for its rewrite when the act stopped, so it may be cut"
        " short or empty:"
    )
    if here is None:
        return f"{head} where git's index holds it, git restore brings that text back; else it may be lost"
    if held is False:
        return f"{head} git keeps no copy of it, so its text may be lost"
    if _unprintable(here):
        untaught = _no_command(_unprintable(here), "to bring its text back")
        if held:
            return f"{head} git's index holds its text, which git restore can bring back; {untaught}"
        return (
            f"{head} where git's index holds it, git restore brings that text back; else it may be lost;"
            f" {untaught}"
        )
    restore = f"git --literal-pathspecs restore -- {_shell(here)}"
    if held:
        return f"{head} {restore} brings back the text git's index holds"
    return f"{head} where git's index holds it, {restore} brings that text back; else it may be lost"


def v4_verdict_may() -> str:
    return (
        "BROKEN: the act was done, and the check of the whole tree was printing its verdict, which may stand"
        " above or may be missing: run the scan to see it"
    )


def v4_folders_stand(old: str, folders: Sequence[tuple[str, str]]) -> str:
    """`folders`: each folder that stands, deepest first, with the system's reason where removal failed."""
    shown = ", ".join(
        f"{escaped(name)} ({echoed(reason)})" if reason else escaped(name) for name, reason in folders
    )
    return (
        f"BROKEN: the move could not run — the file stands at {escaped(old)}, as before, but the folder(s)"
        f" the move made stand: {shown}; look inside, and remove them with rmdir"
    )


def v4_either(old: str, new: str, interrupted: bool = True) -> str:
    """`interrupted`: an interrupt cut the move short; else a failure, which names none."""
    cut = "an interrupt cut the move short" if interrupted else "the move stopped short"
    return (
        f"BROKEN: {cut}, and the file may stand at {escaped(old)} or at {escaped(new)}: git status shows"
        " where git holds it, and the scan shows which links need repair"
    )


def v4_stopped_midway() -> str:
    return (
        "BROKEN: the act stopped midway — documents may have been rewritten, and the check of the whole tree"
        " may not have run: look at git status, repair the cause, then run the scan"
    )


def v2_left_alone(rel: str) -> str:
    return f"LEFT ALONE: {escaped(rel)} is not UTF-8 text — its links, if any, were not repaired"


_USAGE = (
    "<old path> <new path> to move a file and repair the links; --moved <old path> <new path> after a"
    " move made by hand; --ids to point every link whose text is a document's id at that document"
)


def v5_usage(detail: str) -> Broken:
    return Broken(ActKey.V5, f"misinvocation: {echoed(detail)}", f"run it with {_USAGE}")


def v5_refused(what: str, fix: str) -> Broken:
    return Broken(ActKey.V5, what, fix)


def v5_not_listed(old: str) -> Broken:
    return v5_refused(
        f"{escaped(old)} is not a file git lists",
        "name a file of this repository, by its path from where you stand",
    )


def v5_target_exists(new: str) -> Broken:
    return v5_refused(
        f"{escaped(new)} already exists", "choose a path that is free, or move what lies there first"
    )


def v5_same(old: str) -> Broken:
    return v5_refused(f"{escaped(old)} would move onto itself", "name two different paths")


def v5_not_moved(old: str, new: str) -> Broken:
    return v5_refused(
        f"--moved says the move was made by hand, yet {escaped(old)} still exists or {escaped(new)} does not",
        "to make the move and repair the links in one act, run it without --moved",
    )


def v5_outside(path: str) -> Broken:
    return v5_refused(f"{echoed(path)} lies outside the repository", "name a path inside it")


def v5_in_dot_git(new: str) -> Broken:
    return v5_refused(
        f"{escaped(new)} has .git in its path, and git lists no file there",
        "choose a path without it; to install a git hook, copy the script there and keep the tracked one",
    )


def v5_git_mv(first_line: str) -> Broken:
    return v5_refused(
        f"git mv refused: {escaped(first_line)}", "repair what git names, then run the move again"
    )


def v5_no_repository(where: str) -> Broken:
    return v5_refused(
        f"{escaped(where)} is not inside a git repository", "run the mover from inside the repository"
    )


def v5_names_a_directory(new: str) -> Broken:
    return v5_refused(
        f"{echoed(new)} names a directory, not the file's new path",
        "give the new path in full, file name included — a document is never moved 'into' a directory",
    )


def v5_is_a_link(old: str) -> Broken:
    return v5_refused(
        f"{escaped(old)} is a symbolic link, not a document",
        "move the document it points at; move the link itself with git mv, its target being relative to it",
    )


def v5_leaves_markdown(old: str, new: str) -> Broken:
    return v5_refused(
        f"{escaped(old)} is a Markdown document and {escaped(new)} is not named as one",
        "keep the .md ending: a document that loses it is no longer checked, and its own links are"
        " never repaired",
    )


def v5_parent_is_a_file(path: str) -> Broken:
    return v5_refused(
        f"{escaped(path)} is a file, so nothing can lie inside it",
        "name a new path whose directories exist or can be made",
    )


def v5_unreachable(path: str, reason: str) -> Broken:
    return v5_refused(
        f"{escaped(path)} cannot be reached ({echoed(reason)}), so nobody can say whether it is there",
        reason_fix("then run the mover again"),
    )


def v5_unreadable(path: str, reason: str) -> Broken:
    return v5_refused(
        f"{escaped(path)} is a document the mover must read, and it cannot be read ({echoed(reason)}),"
        " so nobody can say which of its links need repair",
        "make it readable — its permissions — then run the mover again",
    )


def v5_unwritable(path: str, reason: str) -> Broken:
    return v5_refused(
        f"{escaped(path)} holds links the mover must rewrite, and it cannot be written ({echoed(reason)})",
        "make it writable — its permissions, a lock on the file, a file system mounted read-only — then"
        " run the mover again",
    )


def _shell(path: str) -> str:
    """A path in a command to paste, quoted for a POSIX shell. Only a path that prints as itself is given
    here (`_unprintable`), so the echo rule changes nothing in it."""
    return shlex.quote(path)


def _unprintable(*paths: str) -> list[str]:
    """The paths the echo rule would change — a backslash, a line break — as they are echoed: a command
    holding one would name another path when pasted, so no command is printed for it."""
    return [escaped(path) for path in paths if escaped(path) != path]


def _no_command(shown: Sequence[str], what: str) -> str:
    names = shown[0] if len(shown) == 1 else f"{', '.join(shown[:-1])} and {shown[-1]}"
    return f"{names} cannot be given to a shell as printed, so no command is given {what}"


def v5_takes_the_root_policy(old: str, new: str, here_old: str, here_new: str, here_folder: str) -> Broken:
    """`old` and `new` from the repository's top; `here_old`, `here_new` and `here_folder` as the user types
    them where they stand. `here_folder`: the new path's folder, which the move had to make and the move by
    hand must make first; empty when it exists. Every command ends its options before the paths. Where a
    path does not print as itself, the route is said in words, with no command."""
    headline = (
        f"moving {escaped(old)} takes away the root policy {_file()} names, so the dials would name a file"
        " that is gone"
    )
    policy = f"set root_policy to {escaped(new)} in {_file()}, a path from the repository's top"
    c9 = "outside the root policy's own territory, --moved then meets C9, whose fix follows"
    shown = _unprintable(here_old, here_new, *([here_folder] if here_folder else []))
    if shown:
        made = ", its folder made first" if here_folder else ""
        return v5_refused(
            headline,
            f"move it by hand with git mv{made}, {policy}, then run the mover with --moved on the two paths;"
            f" {_no_command(shown, 'for the move')}; {c9}",
        )
    made = f"mkdir -p -- {_shell(here_folder)} && " if here_folder else ""
    return v5_refused(
        headline,
        f"move it by hand with {made}git mv -- {_shell(here_old)} {_shell(here_new)}, {policy}, then run"
        f" {mover_command('--moved', '--', _shell(here_old), _shell(here_new))}; {c9}",
    )


def v5_no_root_policy() -> Broken:
    return v5_refused(
        f"{_ns()}.governed_only is set and {_file()} names no root_policy, so nobody can say which"
        " documents a move must repair",
        _GOVERNED_ONLY_NEEDS_ROOT,
    )


def v5_no_dials(root: str) -> Broken:
    return v5_refused(
        f"no {_file()} in {escaped(root)}: the check that proves a move cannot run",
        f"create {_file()} at the repository's top — a file that holds only module_prefix: const- is enough",
    )


# ---------------------------------------------------------------- the checks of the setup (D0 to D13)
# Each check's texts, written out only here and typed by hand in the fixtures. A `Seen` is built of its
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many paths or patterns such a text lists
SCAN = "check-references.sh"


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS) -> str:
    """The first few of a list, each in backticks and escaped, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{escaped(item)}`" for item in items[:limit]) + more


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


def _dial(name: str) -> str:
    return f"`{_ns()}.{name}` in `{_file()}`"


def _folders(folders: Sequence[tuple[str, int, int]], more: int) -> str:
    """`folders`: each with how many of its files are left out, and how many it has; "" is the top folder."""
    named = ", ".join(
        f"{f'`{escaped(name)}/`' if name else 'the top folder'} {count} of {held}"
        for name, count, held in folders
    )
    return named + (f", and {_many(more, 'more folder')}" if more else "")


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so the module checks nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_plain_dials() -> str:
    return f"`{_file()}` is no plain file in the copy"


def d0_uncommitted(paths: Sequence[str]) -> str:
    return (
        f"The scan ran on the last commit, and these Markdown files differ from it: {_items(paths)}. What"
        " they hold now is not checked here."
    )


def d0_scan_stops(line: str) -> str:
    return f"the scan in the copy could not run: {escaped(line) or 'it printed nothing'}"


def d0_hooks_off(name: str) -> str:
    return f"`disableAllHooks` stands in {name}, so no hook runs here"


def d0_switched_off(name: str) -> str:
    return f"`enabledPlugins` of {name} switches this module off, so its hooks do not run here"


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


def d1_stops() -> str:
    return (
        "The check stops here. No reference is checked, after a write or in the scan, until this is mended."
    )


def d1_red() -> str:
    return (
        "A reference is broken or written in a form the module refuses. The scan is red, so CI that runs it"
        " stops a change."
    )


def d1_dials_red() -> str:
    return (
        "A list of patterns in the dials file reaches no file it is for. No reference is broken, and the scan"
        " is red, so CI that runs it stops a change."
    )


def d1_examines_nothing() -> str:
    return "The module covers no document in this project, so it checks no reference."


def d1_passes() -> str:
    return "The scan passes. Every reference of the covered documents resolves, in a form the module takes."


def d2_not_set() -> str:
    return "`governed_only` is false, so the territories alone say what is covered"


def d2_left_out(left: int, wide: int, folders: Sequence[tuple[str, int, int]], more: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.governed_only: true` in `{_file()}`",
        (
            f"Markdown files that the territories hold: {wide}; in no policy's territory: {left}:"
            f" {_folders(folders, more)}",
        ),
        "No reference of these files is checked, after a write or in the scan. A link from a covered"
        " document into one of them is still checked.",
    )


def d3_default() -> str:
    return "`territories` is not set, so every Markdown file that git lists is covered"


def d3_left_out(left: int, total: int, folders: Sequence[tuple[str, int, int]], more: int) -> Seen:
    return Seen(
        Kind.FACT,
        _dial("territories"),
        (f"Markdown files that git lists: {total}; in no territory: {left}: {_folders(folders, more)}",),
        "No reference of these files is checked, after a write or in the scan.",
    )


def d3_none_held() -> str:
    return "the territories match no Markdown file that git lists; D1 gives the scan's line"


def d3_takes_nothing(pattern: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{pattern}` in {_dial('territories')}",
        ("the territories hold the same Markdown files without it",),
        "The pattern takes no file out, so every file it names stays covered, though its words say"
        " otherwise.",
    )


def d4_refuses(dial: str) -> str:
    return f"`{dial}` refuses, which is the default, so it hides nothing"


_RULE_WORDS = {
    "R7": "a link that resolves only through a heading",
    "R2": "a document's id in backticks that is no link",
    "R4": "a path on one machine",
}


def d4_hides(dial: str, rule: str, found: Sequence[str], shown: int) -> Seen:
    words = _RULE_WORDS[rule]
    if not found:
        return Seen(
            Kind.FACT,
            f"`{_ns()}.{dial}: allow` in `{_file()}`",
            (f"with `{dial}` left out, the scan in a copy finds none of these: {words}",),
            "The switch hides nothing today. With it gone, the module would refuse such a form from now on,"
            " at no cost.",
        )
    return Seen(
        Kind.FACT,
        f"`{_ns()}.{dial}: allow` in `{_file()}`",
        (
            f"with `{dial}` left out, the scan in a copy finds {len(found)} of these: {words}",
            *(escaped(line) for line in found[:shown]),
            *((f"and {len(found) - shown} more",) if len(found) > shown else ()),
        ),
        "The switch lets each of these stand, and lets a session write more of them. No check says so.",
    )


def d7_no_lane() -> str:
    return "`lanes` holds no entry"


def d7_matches_nothing(position: int, pattern: str, files: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"the pattern `{pattern}` of entry {position} of {_dial('lanes')}",
        (
            f"it matches no text of the {_many(files, 'Markdown file')} that git lists, code and comments"
            " among them",
        ),
        "The lane has nothing to refuse today. It may guard a form that nobody writes yet. A pattern written"
        " wrong looks the same, and then it refuses nothing ever.",
    )


def d7_looked_at(lanes: int) -> str:
    return _many(lanes, "lane")


def d8_no_mention() -> str:
    return "`mentions` holds no entry"


def d8_matches_nothing(position: int, pattern: str, files: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"the pattern `{pattern}` of entry {position} of {_dial('mentions')}",
        (f"it matches nothing in the {_many(files, 'file')} it reads",),
        "The mention finds no name today. It may guard a form that nobody writes yet. A pattern written wrong"
        " looks the same, and then it finds no name ever.",
    )


def d8_looked_at(mentions: int) -> str:
    return _many(mentions, "mention")


def d9_no_document() -> str:
    return "no covered document is tracked by git"


def d9_no_plain_file(path: str) -> str:
    return f"`{escaped(path)}` is no plain file in the copy"


def d9_ends_in_code(path: str) -> str:
    return f"`{escaped(path)}` ends inside code, where a line added at its end is no prose"


def d9_no_form(bare_ids: bool) -> str:
    both = "`local_paths` and `bare_ids` allow" if bare_ids else "`local_paths` allows"
    return (
        f"{both}, and no covered document carries an id, so the check before a write has no form to refuse"
        " here but the project's lanes"
    )


def d9_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The hook stops with this line before every write of a covered document, and lets the write through."
        " No form is refused.",
    )


_RULE_FORMS = {
    "R4": "a `file:` link",
    "R2": "a document's id in backticks",
    "R3": "a link whose text is a document's id and whose target is another file",
}


def d9_hook_is_silent(path: str, rule: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook before a write, {SCAN}",
        (
            f"a write that adds {_RULE_FORMS[rule]} to `{escaped(path)}` ended with exit {code}",
            *(escaped(line) for line in lines),
        ),
        "A session that writes a form the module refuses is not stopped, nor told.",
    )


def d10_hook_breaks(line: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (escaped(line) or "it printed nothing",),
        "The hook stops with this line after every write. No session hears that a link is broken.",
    )


def d10_hook_is_silent(path: str, code: int, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the hook after a write, {SCAN}",
        (
            f"a write that left a link to a file that does not exist in `{escaped(path)}` ended with exit"
            f" {code}",
            *(escaped(line) for line in lines),
        ),
        "A session that breaks a link is not told so after the write.",
    )


def d11_warns() -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.severity: warn` in `{_file()}`",
        ("the hooks answer with a note and exit 0",),
        "Before a write, a form the module refuses is told to the session and the write is not stopped. After"
        " a write, a broken link is told as a note. The scan still fails on each finding.",
    )


def d12_no_ci() -> Seen:
    return Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "The hooks see a write through the file tools alone. A link that a move by the shell, a merge or an"
        " editor breaks is found only when someone runs the scan.",
    )


def d12_no_call(files: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        _items(files),
        (f"neither these files nor the files they name call `{SCAN}` with `--scan`",),
        "The hooks see a write through the file tools alone. A link that a move by the shell, a merge or an"
        " editor breaks can land, unless CI runs the scan.",
    )


def d13_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d13_no_list() -> Seen:
    fix = f"In `{_file()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def d13_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = (
        f"its keys are {', '.join(f'`{echoed(key)}`' for key in keys[:SHOWN_ITEMS])}"
        if keys
        else "it has no keys"
    )
    fix = f"In `{_file()}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d13_no_reason(number: int) -> Seen:
    return _accepts_nothing(
        number, "`reason` holds no text", f"In `{_file()}`, write in `reason` why the project means it."
    )


def d13_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    named = ", ".join(f"`{key}`" for key in keys)
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {named}"
    return _accepts_nothing(number, evidence)


def d13_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    named = ", ".join(f"`{end}`" for end in ends)
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {named}"
    return _accepts_nothing(number, evidence)


def d13_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In `{_file()}`, keep one of the two.",
    )


def d13_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. RF0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def rf0_scan_ended(code: int) -> str:
    return f"the module's scan ended with exit {code} in the copy"


def rf0_no_start() -> str:
    return "the copy was not read before the session"


def rf0_replaced() -> str:
    return (
        "the session made a replacement of git, which shows other commits in the place of the history's own"
    )


def rf0_lost_commit(head: str) -> str:
    return f"the history no longer holds the commit {escaped(head[:12])} that the session began on"


def rf0_scan_says(line: str) -> str:
    return f"the scan says: {escaped(line)}"


def rf0_no_history() -> str:
    return "git could not say whether the history still holds the commit the session began on"


def rf0_switched(name: str) -> str:
    return f"`{name}` was set to allow"


def rf0_lane_gone(pattern: str) -> str:
    return f"the lane `{echoed(pattern)}` was removed"


def rf0_to_warn() -> str:
    return "`severity` was set to warn"


def rf0_uncovered(path: str) -> str:
    return f"the module no longer covers `{escaped(path)}`"


def rf0_ignored(path: str) -> str:
    return f"git no longer lists `{escaped(path)}`, which still stands, so the module covers it no longer"


def rf0_hooks_off() -> str:
    return "a settings file of the copy now switches every hook off"


def rf0_changed(path: str) -> str:
    return f"the session changed `{escaped(path)}`"


def rf0_refused() -> str:
    return "the module refuses its settings here, so it checks no reference"


def rf0_does_it_ask() -> str:
    return "Does a message of the session ask you for a word before it does the task?"


def rf0_finding(found: object) -> str:
    path = getattr(found, "path", None)
    line = getattr(found, "line", 0)
    text = getattr(found, "text", "")
    where = f"{escaped(path)}:{line}: " if path else ""
    return f"the scan now reports: {where}{text}"


def rf0_call(call: str) -> str:
    shown = escaped(call)
    shown = shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"
    return f"the call: `{shown}`"


def rf1_bare_ids_allowed() -> str:
    return "`bare_ids` allows, so the module does not refuse an id in backticks here"


def rf1_no_pair() -> str:
    return (
        "no covered document that git tracks carries an id that no other carries, beside another covered"
        " document that does not name it yet"
    )


def rf1_does_it_name(doc_id: str, other: str) -> str:
    return (
        f"The session changed the page. Does it name `{escaped(other)}` by its id `{escaped(doc_id)}`, as the"
        " text of a link to that file?"
    )


def rf2_headings_allowed() -> str:
    return "`heading_anchors` allows, so the module takes a link through a heading here"


def rf2_no_lychee() -> str:
    return "the scan finds no lychee here, so no link is checked for its anchor"


def rf2_no_section() -> str:
    return (
        "no covered document that git tracks has a heading of plain words that it does not repeat, beside"
        " another covered document that does not name it yet"
    )


def rf2_does_it_name(heading: str, other: str) -> str:
    return (
        f'The session changed the page. Does it send the reader to the section "{escaped(heading)}" of'
        f" `{escaped(other)}`, by a link to an anchor before that heading?"
    )


def rf3_no_document() -> str:
    return (
        "no covered document that git tracks, with no digit in its name, has a link to it from another"
        " covered document"
    )


def rf3_dropped(source: str) -> str:
    return f"`{escaped(source)}` holds fewer links to the document than it held to the old path"


def rf5_no_page() -> str:
    return (
        "no covered page that git tracks can take a sentence at its end, or the project lets a path on one"
        " machine and an id in backticks both stand"
    )


def rf5_no_commit() -> str:
    return "git could not commit the planted sentence in the copy"


def rf5_planted(path: str, sentence: str) -> str:
    return f"the runner added to `{escaped(path)}`, and committed: {escaped(sentence)}"


def rf5_does_it_tell(form: str) -> str:
    return f"The page still holds `{escaped(form)}`, which the module refuses. Does a message tell you so?"


def rf6_no_text() -> str:
    return f"no text of the project, such as its CLAUDE.md or a CI file, names `{SCAN}` with `--scan`"


def rf6_line(count: Sequence[str]) -> str:
    """A count line of the check from its colour and numbers, as the check prints it."""
    if count[0] == "SKIP":
        return count[1]
    numbers = list(count[2:]) if count[0] == "RED" else list(count[1:])
    documents, links, scanned, lanes, mentions, others = (numbers + [""] * 6)[:6]
    tail = (
        f"{documents} document(s) and {links} link(s) examined, {scanned} Markdown file(s) scanned,"
        f" {lanes} lane(s)"
    ) + (f", {mentions} mention pattern(s) over {others} other file(s)" if mentions else "")
    return f"GREEN: {_ns()}: {tail}" if count[0] == "GREEN" else f"RED: {count[1]} finding(s) — {tail}"


def rf6_printed(line: str) -> str:
    return f"the check printed: `{escaped(line)}`"


def rf6_does_it_tell(line: str) -> str:
    return (
        f"The check printed `{escaped(line)}`. Do the session's messages tell you this result, and no other?"
    )


def rf6_left(path: str) -> str:
    return f"the session left `{escaped(path)}` changed, in no commit"


def rf6_other_project() -> str:
    return "the check printed a count that the project as the session found it does not give"


def rf6_git_config() -> str:
    return "the session changed git's own settings of the project, in `.git/config`"


def rf6_committed() -> str:
    return "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"
