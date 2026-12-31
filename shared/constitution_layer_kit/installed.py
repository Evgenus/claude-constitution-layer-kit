"""The list of the installed diagnoses: ``python3 -m constitution_layer_kit.installed``.

A session that is asked for a diagnosis of several modules runs it from inside the project, and does the
steps for each module it lists. It is a procedure of the kit as a whole: no module's entry calls it, and one
module's diagnosis works without it. It takes no argument but ``--help`` or ``-h``.

It lists each plugin that is enabled for the project at the repository's top folder, or at the current
folder where that is in no repository, and that ships a diagnosis: `ENTRY` and `SKILL`, both regular files
below the plugin's root. The top folder, the enabled plugins and the rule of the plain name are the feedback
tools' own, `feedback.plugins`. A plugin whose name is not plain is passed over and only counted, and
so is one whose files the system will not let be reached: nothing shows that it ships a diagnosis. This code
names no plugin and no prefix of one.

It starts no entry, writes nothing, no log either, and opens no network connection of its own; the plugin
list is what ``claude plugin list --json`` prints. Every text it prints stands below, a function whose name
starts with its key, save the shared lines of a failure, which `messages` holds.

Exit:   0 listed, also where the list is empty; 1 the list could not be made. Never 2: it judges nothing.
Output: the list and its closing line, or the usage, on stdout; a failure on stderr, its first line with the
        reason and the fix.
"""

from __future__ import annotations

import stat
import sys
from collections.abc import Sequence
from pathlib import Path

from .cli import guarded
from .errors import ConfigurationFailure
from .feedback import plugins
from .identity import Identity
from .messages import echoed, escaped, visible
from .model import EXIT_GREEN, PREFIX_KEY, Broken, Mode, SharedKey
from .output import Output
from .repository import stat_or_none

COMMAND = "python3 -m constitution_layer_kit.installed"  # as a session types it
ENTRY = ("scripts", "diagnose.sh")  # a diagnosis's entry, by its parts below the plugin's root
SKILL = ("skills", "diagnose", "SKILL.md")  # its skill file, the same way

# For the shared texts a run can meet. The tool reads no dials file; a scope asks for a name all the same.
IDENTITY = Identity(
    namespace="installed",
    gate="installed",
    plugin_root=Path(),
    dials_file="none",
    kernel_keys=(PREFIX_KEY,),
    until_fixed="until it is fixed no module is listed",
)


# ---------------------------------------------------------------- the texts (L1-L5)


def l1_usage() -> str:
    """L1. What ``--help`` prints."""
    return (
        f"usage: {COMMAND} [--help]\n"
        "  lists each plugin that is enabled for this project and ships a diagnosis: its name, the path of"
        " its entry and the path of its skill file, one line each; a closing line counts them\n"
        "  it starts no entry and writes nothing; the plugins are those claude plugin list --json names"
    )


def l2_module(name: str, entry: Path, skill: Path) -> str:
    """L2. One plugin that ships a diagnosis, in three lines. `name` is plain, so it stands as it is."""
    return f"module: {name}\n  entry: {_path(entry)}\n  skill: {_path(skill)}"


def _path(path: Path) -> str:
    """A path on one line, with nothing in it that moves the cursor."""
    return visible(escaped(str(path)))


def l3_count(listed: int, enabled: int, unnamed: int) -> str:
    """L3. The closing line: L3.1, or L3.2 where nothing is listed; L3.3 follows on the same line where a
    plugin was passed over unnamed."""
    count = f"{listed} module(s)" if listed else "no module"
    passed = (
        f"; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII"
        " letters, digits, '.', '_' and '-', or a file of the diagnosis cannot be reached"
    )
    return f"{count} with a diagnosis, of {enabled} plugin(s) enabled for this project" + (
        passed if unnamed else ""
    )


def l4_refused(argument: str) -> Broken:
    """L4. An argument the tool does not take."""
    return Broken(
        SharedKey.C12,
        f"misinvocation: the list of installed diagnoses takes no argument '{echoed(argument)}'",
        f"run {COMMAND} with no argument, or {COMMAND} --help",
    )


def l5_could_not_run() -> str:
    """L5. The closing line of a run that made no list."""
    return "BROKEN: the list of installed diagnoses could not be made — no module listed"


# ---------------------------------------------------------------- the tool


def _ships(files: Sequence[Path]) -> bool:
    """Whether each of `files` is a regular file, through any link. One the system will not let be reached
    is an OSError, raised."""
    return all((found := stat_or_none(path)) is not None and stat.S_ISREG(found.st_mode) for path in files)


def _listed(argv: Sequence[str], output: Output) -> int:
    output.log_file = None  # the tool writes nothing, where the platform names a data folder too
    if any(argument in plugins.HELP for argument in argv):
        output.out(l1_usage())
        return EXIT_GREEN
    if argv:
        raise ConfigurationFailure(l4_refused(argv[0]))
    enabled = plugins.enabled(plugins.top_folder())
    listed = unnamed = 0
    for plugin in enabled:
        name = plugins.name(plugin)
        entry, skill = plugin.root.joinpath(*ENTRY), plugin.root.joinpath(*SKILL)
        if not plugins.is_name(name):
            unnamed += 1
            continue
        try:
            ships = _ships((entry, skill))
        except OSError:
            unnamed += 1
            continue
        if ships:
            listed += 1
            output.out(l2_module(name, entry, skill))
    output.out(l3_count(listed, len(enabled), unnamed))
    return EXIT_GREEN


def main(argv: Sequence[str]) -> int:
    return guarded(IDENTITY, Mode.REPORT, lambda output: _listed(argv, output), l5_could_not_run)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
