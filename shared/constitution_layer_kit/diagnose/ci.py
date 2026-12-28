"""Whether a project's CI calls a script of the module: the CI files of the services this reader knows, and
the files that they start, one level deep.

It reads text and runs nothing, so it says where a call is written, not that it is made. A call is a line that
starts something with the script's whole file name in it, and with the flag after it where one is asked for. A
comment, an `echo` and a `sh -n` are none. The name of a step is none either, nor a list of paths that starts
a job. It does not follow a target of a Makefile, a script of `package.json`, a path that a variable holds, or
a step in another repository. A step that is switched off counts as a call."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Sequence

import yaml

from .. import messages
from ..envelope import compose_yaml
from ..repository import is_markdown
from .model import Kind, Seen
from .project import Project

# The CI files of the services this reader knows, as git lists them. It is a text, for longer patterns.
CI = (
    r"\.github/(?:workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.ya?ml|\.circleci/config\.ya?ml"
    r"|\.travis\.yml|azure-pipelines\.ya?ml|bitbucket-pipelines\.ya?ml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)
# The keys of these files whose value is no command: a name, a condition, or paths.
NO_COMMAND = frozenset(
    "name displayName description label title if paths paths-ignore changes exists path key".split()
)
# What a line of the shell may hold before its command: a sign of `make`, a word of the shell, a variable.
_BEFORE = re.compile(
    r"(?:[@!{\s-]+|(?:if|then|do|else|elif|while|until|time|exec|command|sudo)\s|\w+=\S*\s)*"
)
_ANY_FOLDER = r"(?<![\w.-])"  # before a file name
_TOP = r"(?:(?<![\w./-])(?:\./)?|\$\w+/|\}/)"  # before a path from the top: a variable may hold the top
_SAYS = re.compile(r"(?:echo|printf|:)(?:\s|$)")
_READS_ALONE = (
    r"\b(?:ba|da|k|z)?sh(?:\s+-[\w-]+)*\s+(?:-[a-zA-Z]*n[a-zA-Z]*|-o\s+noexec)\b(?:\s+-[\w-]+)*\s+\S*"
)
_GIVEN = re.compile(r"\s-[a-z]*c\s+(['\"])(.*)\1")  # the text that `sh -c` runs
_INNER = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
_GROOVY = re.compile(
    r"\bsh\b\s*(?:\([^'\"]*)?(?:'''(.*?)'''|\"\"\"(.*?)\"\"\"|'((?:\\.|[^'\\\n])*)'|\"((?:\\.|[^\"\\\n])*)\")",
    re.DOTALL,
)


def texts(project: Project, paths: Sequence[str]) -> dict[str, str]:
    """Files with their text. A line that is a comment is left out, and a command broken over lines stands
    on one."""
    found = {path: re.sub(r"(?m)^\s*#.*$", "", project.text(path) or "") for path in paths}
    return {path: re.sub(r"\s*\\\n\s*|\n\s*(?=--\w)", " ", text) for path, text in found.items()}


def ci_files(project: Project) -> dict[str, str]:
    return texts(project, [path for path in project.tracked if re.fullmatch(CI, path)])


def calls(project: Project, script: str | Sequence[str], flag: str = "") -> dict[str, list[str]]:
    """The lines that call a script, for each file that holds one: first the files that CI starts, then those
    of CI. `script` is its file name, such as `check.sh`, or each name of it where it has more than one, and
    `flag` a word that has to follow it."""

    def text(path: str) -> str | None:
        return None if (project.root / path).is_dir() else project.text(path)  # a submodule is a folder

    return calls_in(project.tracked, text, script, flag)


def calls_in(
    paths: Sequence[str], text: Callable[[str], str | None], script: str | Sequence[str], flag: str = ""
) -> dict[str, list[str]]:
    """The same for any files, such as those of a run's copy: their paths, and a function that gives the text
    of one, or None where there is no plain file."""
    ci = {path: list(_commands(path, text(path) or "")) for path in paths if re.fullmatch(CI, path)}
    lines = [line for held in ci.values() for line in held]
    whole = "\n".join(lines)
    started = {
        path: list(_commands(path, text(path) or ""))
        for path in paths
        if path in whole and path not in ci and not is_markdown(path)
        if any(_calls(line, path, before=_TOP) for line in lines)
    }
    names = (script,) if isinstance(script, str) else script
    found = {
        path: [line for line in held if any(_calls(line, name, flag) for name in names)]
        for path, held in {**started, **ci}.items()
    }
    return {path: held for path, held in found.items() if held}


def uncalled(project: Project, script: str, flag: str, no_ci: str, no_call: str) -> Iterator[Seen]:
    """What a check of a module's setup says where the project has no CI, or where nothing in it calls the
    script, a `.sh` file, or the `.py` file of the same name that it starts. `no_ci` and `no_call` say in the
    module's words what that means there."""
    ci = [path for path in project.tracked if re.fullmatch(CI, path)]
    if not ci:
        what, evidence = messages.o25_no_ci()
        yield Seen(Kind.FACT, what, (evidence,), no_ci)
    elif not calls(project, (script, script.replace(".sh", ".py")), flag):
        what, evidence = messages.o25_no_call(ci, script, flag)
        yield Seen(Kind.FACT, what, (evidence,), f"{messages.o25_no_deeper()} {no_call}")


# ---------------------------------------------------------------- the lines of a file that start something


def _commands(path: str, text: str) -> Iterator[str]:
    """The lines of the shell in a file, each whole and with no comment."""
    if path.endswith((".yml", ".yaml")):
        held = _of_yaml(text)
    elif path.rpartition("/")[2] == "Jenkinsfile":
        plain = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("//"))
        held = ["".join(filter(None, literal)) for literal in _GROOVY.findall(plain)]
    else:
        held = [text]
    for each in held:
        for line in re.sub(r"\s*\\\n\s*", " ", each).split("\n"):
            if kept := _split(line)[0].strip():
                yield kept


def _of_yaml(text: str) -> list[str]:
    """Each text of a YAML file that may be a command. A file that YAML cannot read is taken as it stands."""
    found: list[str] = []
    met: set[int] = set()  # an alias stands for a node met before, and may stand in itself

    def walk(node: yaml.Node | None, key: str) -> None:
        if node is None or id(node) in met:
            return
        met.add(id(node))
        if isinstance(node, yaml.MappingNode):
            for name, below in node.value:
                walk(below, str(name.value))
        elif isinstance(node, yaml.SequenceNode):
            for below in node.value:
                walk(below, key)
        elif key not in NO_COMMAND:
            found.append(node.value)

    try:
        for tree in compose_yaml(text):
            walk(tree, "")
    except (yaml.YAMLError, RecursionError):
        return [text]
    return found


def _calls(line: str, name: str, flag: str = "", before: str = _ANY_FOLDER) -> bool:
    """Whether a line starts something with this file in it, and with the flag after it. `before`: what may
    stand before the name."""
    word = rf"{before}{re.escape(name)}(?![\w/-]|\.\w)"
    asked = re.compile(word + (rf".*(?<![\w-]){re.escape(flag)}(?![\w-])" if flag else ""))
    looks_alone = re.compile(_READS_ALONE + word)

    def is_one(part: str) -> bool:
        start = part[found.end() :] if (found := _BEFORE.match(part)) else part
        if not asked.search(part) or _SAYS.match(start) or looks_alone.search(part):
            return False
        given = _GIVEN.search(part)
        return given is None or any(map(is_one, _parts(given[2])))

    return name in line and any(map(is_one, _parts(line)))


def _parts(line: str) -> list[str]:
    """The simple commands of a line, those inside `$(…)` too."""
    line, inner = re.sub(r"\$\{\{.*?\}\}", "$X", line), []
    while found := _INNER.search(line):
        inner.append(found[1] or found[2] or "")
        line = f"{line[: found.start()]}$X{line[found.end() :]}"
    return [part for text in (line, *inner) for part in _split(text)[1]]


def _split(line: str) -> tuple[str, list[str]]:
    """A line of the shell with no comment at its end, and its simple commands. A quote that nothing closes
    reaches to the end of the line."""
    parts, start, quote, at = [], 0, "", 0
    while at < len(line):
        sign, before = line[at], line[at - 1 : at]
        if sign == "\\" and quote != "'":
            at += 1
        elif quote:
            quote = "" if sign == quote else quote
        elif sign in "'\"":
            quote = sign
        elif sign == "#" and before in ("", " ", "\t", ";"):
            break
        elif sign in ";|()" or (sign == "&" and before != ">" and line[at + 1 : at + 2] != ">"):
            parts.append(line[start:at])
            start = at + 1
        at += 1
    return line[:at], [*parts, line[start:at]]
