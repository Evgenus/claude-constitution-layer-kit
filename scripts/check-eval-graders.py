#!/usr/bin/env python3
"""Kit check, never shipped in a module: every regex grader of the module evals can pass and can fail.

A grader that can never fail holds nothing, and no paid run shows it. The pattern of the grader
`no-paid-run-is-started` could match no trace, so a run that started a paid scenario would have passed. So
each grader of type `regex` in `modules/*/evals/**/case.yaml` has made-up texts of its own, at least one it
must pass and one it must fail. This check runs the grader on them, with no model and at no cost.

The texts stand in `grader-texts.yaml` beside the case, a map from the name of the grader to its two lists:

    no-paid-run-is-started:
      passes:
        - |
          {"type":"assistant","message":{…}}
      fails:
        - |
          {"type":"assistant","message":{…}}

They have a file of their own, since Claude Code refuses an unknown key in a grader: `claude plugin eval` of
version 2.1.282 answers "Unrecognized key(s) in object" and does not load the case. Neither a session nor the
eval reads the file, so `kit_evals.left_out` keeps it out of a receipt's hash and out of the eval container.

The rules, each a finding when broken:
  every regex grader has its texts, a list `passes` and a list `fails`, each with at least one text, and no
  other key; every name in the file is a regex grader of the case;
  a text for the target `trace` has the form a real trace has. Each line is one JSON object with a string
  `type`, written compactly, and `type`, `id`, `name`, `input` are the first keys of a tool call, in that
  order. A looser text could hide the fault above: a pattern that no real line matches can match a line that
  nobody writes;
  the grader passes each text of `passes` and fails each text of `fails`. Node runs the pattern with the
  grader's own `flags` and `match`, as Claude Code does: `new RegExp(pattern, flags)`, and for `count:N` the
  number of matches with the flag `g`. The pattern is JavaScript and is never translated to Python.

Graders of the other types owe no text. `tool_used`, `tool_order` and `file_exists` ask that something is
there, so a pattern of theirs that matches nothing turns the eval red by itself. Two forms pass on nothing,
and each is a finding that names the regex grader to write in its place: `tool_used` with `min: 0`, and
`file_exists` with `exists: false`. `llm` and `baseline` ask a model, which no free check can do; review reads
those.

What it does not hold: that a session would leave such a text, and that the texts show every form of a fault.
The author picks them, best from the traces a run keeps in local/evals/<module>/, and review reads them. The
cases hold their graders in `case.yaml`, the one form the kit's tools read; a `graders/` folder is not read.

Modes:  no arguments   check the kit;
        --self-test    prove the check on throwaway modules: the dead pattern above red, the mended one green;
                       a pattern that matches everything red; each rule on the file and on the form of a trace
                       red; `contains`, `not_contains`, `count:N`, the flags and a pattern that Python reads
                       otherwise run as JavaScript; a pattern Node refuses red; the two forms that pass on
                       nothing red; no Node, a Node that fails, a pattern that runs away, a case that cannot
                       be read and no case at all BROKEN; and the literal lines of a finding and of the green
                       report.
Exit:   0 green; 2 a finding; 1 the check could not run (no Node, a file that cannot be read).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import yaml
from kit_evals import EVALS, GRADER_TEXTS
from kit_module_doc import DocumentError, module_folders

KIT = Path(__file__).resolve().parent.parent
EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2
NODE_TIMEOUT = 60.0  # seconds for all patterns: each takes milliseconds, so a longer one runs away
LISTS = ("passes", "fails")
CALL_KEYS = ["type", "id", "name", "input"]  # the first keys of a tool call in a trace, in this order
COMMAND = "python3 scripts/check-eval-graders.py"
NODE_FIX = (
    f"install Node 22 or newer (https://nodejs.org/en/download), put it first on PATH, and run {COMMAND}"
)
# What Claude Code 2.1.282 does with a regex grader and the text of its target, on every text of every job.
RUN = """
const jobs = JSON.parse(require("fs").readFileSync(0, "utf8"));
const verdicts = jobs.map(({ pattern, flags, match, texts }) => {
  try {
    return texts.map((text) => {
      const found = new RegExp(pattern, flags).test(text);
      if (match === "contains") return found;
      if (match === "not_contains") return !found;
      const every = new RegExp(pattern, flags.includes("g") ? flags : flags + "g");
      return (text.match(every) ?? []).length === parseInt(match.slice(6), 10);
    });
  } catch (bad) {
    return String(bad.message);
  }
});
process.stdout.write(JSON.stringify({ node: process.version, verdicts }));
"""
WHY_TEXTS = "a grader that cannot fail holds nothing, and no paid run shows it; its two texts do"
WHY_FORM = "a pattern that no real trace can match may match a text of another form, and so look alive"
WHY_PASSES = "the eval would turn a right session red"
WHY_FAILS = "a session with this fault would pass the eval, and no run would show it"
FIX_FORM = (
    "copy a line of a kept trace, local/evals/<module>/<case>-trace<n>.jsonl, and shorten its values, never"
    " its form"
)


class Broken(Exception):
    """The check could not run; the message says why and how to fix it."""


@dataclass(frozen=True)
class Finding:
    case: str
    what: str
    why: str
    fix: str

    def render(self) -> str:
        return f"RED: {self.case}: {self.what}\n  why: {self.why}\n  fix: {self.fix}"


@dataclass(frozen=True)
class Grader:
    """A regex grader with its texts, the made-up ones of `passes` first."""

    case: str
    name: str
    pattern: str
    flags: str
    match: str
    passes: tuple[str, ...]
    fails: tuple[str, ...]


@dataclass(frozen=True)
class Read:
    """What the files of the cases say, before any pattern is run."""

    graders: tuple[Grader, ...]
    findings: tuple[Finding, ...]
    cases: int
    modules: int
    others: int  # graders of the types that owe no text


@dataclass(frozen=True)
class Verdict:
    findings: tuple[Finding, ...]
    read: Read
    node: str


def loaded(path: Path, name: str) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as bad:
        said = str(bad).splitlines()[0]
        raise Broken(
            f"{name} cannot be read as YAML ({said}) — fix: mend it, or restore it from git"
        ) from bad


def graders_of(path: Path, name: str) -> list[dict[str, object]]:
    data = loaded(path, name)
    listed = data.get("graders") if isinstance(data, dict) else None
    if not isinstance(listed, list) or not all(
        isinstance(g, dict) and isinstance(g.get("name"), str) and isinstance(g.get("type"), str)
        for g in listed
    ):
        raise Broken(
            f"{name} has no list `graders` of objects with a `name` and a `type`"
            " — fix: write it in the form claude plugin eval reads"
        )
    for g in listed:
        texts = (g.get("pattern"), g.get("flags", ""), g.get("match", "contains"))
        if g["type"] == "regex" and not all(isinstance(t, str) for t in texts):
            raise Broken(
                f"{name}: the grader {g['name']} has a `pattern`, `flags` or `match` that is no string"
                " — fix: write each in quotes"
            )
    return listed


def passes_on_nothing(case: str, grader: dict[str, object]) -> Finding | None:
    """The finding of a grader of another type that passes when it finds nothing, else None."""
    if grader["type"] == "tool_used" and grader.get("min") == 0:
        form, target = "`tool_used` with `min: 0`", "trace"
    elif grader["type"] == "file_exists" and grader.get("exists") is False:
        form, target = "`file_exists` with `exists: false`", "files"
    else:
        return None
    return Finding(
        case,
        f"the grader {grader['name']}, {form}, passes when it finds nothing, so a dead one passes too",
        WHY_TEXTS,
        f"write it as a `regex` grader with `target: {target}` and `match: not_contains`, and give it texts",
    )


def fault_of_line(line: str) -> str | None:
    """What a line of a made-up trace has that no line of a real one has, else None."""
    try:
        data = json.loads(line)
    except ValueError:
        return "is no JSON"
    if not isinstance(data, dict) or not isinstance(data.get("type"), str):
        return "is no JSON object with a string `type`"
    if json.dumps(data, separators=(",", ":"), ensure_ascii=False) != line:
        return "is not compact JSON: a trace has no space after `:` or `,` and escapes only what JSON must"
    message = data.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_use" and list(block)[:4] != CALL_KEYS:
            return "has a tool call whose first keys are not `type`, `id`, `name`, `input`, in that order"
    return None


def texts_of(case: str, grader: dict[str, object], entry: object) -> tuple[Grader | None, list[Finding]]:
    """The grader with its texts, None when it has none that can be run, and what is wrong with them."""
    name = str(grader["name"])
    file = f"{case.removesuffix('case.yaml')}{GRADER_TEXTS}"
    lists = [entry.get(key) for key in LISTS] if isinstance(entry, dict) else []
    whole = (
        isinstance(entry, dict)
        and set(entry) == set(LISTS)
        and all(isinstance(ts, list) and ts and all(isinstance(t, str) and t for t in ts) for ts in lists)
    )
    if not whole:
        said = "has no texts" if entry is None else "has not the two lists of texts `passes` and `fails`"
        fix = (
            f"in {file}, under `{name}:`, write a list `passes` with a text the grader must pass and a list"
            " `fails` with one it must fail"
        )
        return None, [Finding(case, f"the regex grader {name} {said}", WHY_TEXTS, fix)]
    passes, fails = (tuple(str(t) for t in ts or []) for ts in lists)
    found = []
    if grader.get("target") == "trace":
        for key, texts in zip(LISTS, (passes, fails), strict=True):
            for n, text in enumerate(texts, 1):
                for at, line in enumerate(text.removesuffix("\n").split("\n"), 1):
                    if fault := fault_of_line(line):
                        what = f"line {at} of text {n} in `{key}` of {name} {fault}"
                        found.append(Finding(file, what, WHY_FORM, FIX_FORM))
    pattern, flags, match = grader["pattern"], grader.get("flags", ""), grader.get("match", "contains")
    return Grader(case, name, str(pattern), str(flags), str(match), passes, fails), found


def read_case(path: Path, case: str) -> tuple[list[Grader], list[Finding], int]:
    """The case's regex graders that can be run, the findings on its files, and the graders of other types."""
    listed = graders_of(path, case)
    beside = path.with_name(GRADER_TEXTS)
    file = f"{case.removesuffix('case.yaml')}{GRADER_TEXTS}"
    texts = loaded(beside, file) if beside.exists() else {}
    if not isinstance(texts, dict):
        raise Broken(f"{file} is no map from a grader's name to its texts — fix: write it as {COMMAND} says")
    regexes = [g for g in listed if g["type"] == "regex"]
    graders: list[Grader] = []
    findings = [f for g in listed if (f := passes_on_nothing(case, g))]
    for g in regexes:
        grader, found = texts_of(case, g, texts.get(g["name"]))
        findings += found
        if grader:
            graders.append(grader)
    for name in sorted(str(n) for n in set(texts) - {g["name"] for g in regexes}):
        findings.append(
            Finding(
                file,
                f"holds texts for {name}, which is no regex grader of the case",
                "texts that no grader is run on look like a proof and are none",
                f"give {name} the name of its grader in case.yaml, or remove it",
            )
        )
    return graders, findings, len(listed) - len(regexes)


def read_kit(root: Path) -> Read:
    graders: list[Grader] = []
    findings: list[Finding] = []
    cases = modules = others = 0
    try:
        folders = module_folders(root)
    except DocumentError as bad:
        raise Broken(str(bad)) from bad
    for folder in folders:
        evals = folder / EVALS
        paths = [p for p in sorted(evals.rglob("case.yaml")) if p.relative_to(evals).parts[0] != "results"]
        modules += bool(paths)
        cases += len(paths)
        for path in paths:
            some, found, rest = read_case(path, path.relative_to(root).as_posix())
            graders += some
            findings += found
            others += rest
    if not cases:
        raise Broken(
            f"no modules/*/{EVALS}/**/case.yaml was found — fix: run the check from a clone of the kit"
        )
    return Read(tuple(graders), tuple(findings), cases, modules, others)


def run_node(graders: tuple[Grader, ...], node: str | None) -> tuple[str, list[list[bool] | str]]:
    """Node's version, and for each grader whether it passes each of its texts, or what Node said of it."""
    if node is None:
        raise Broken(
            "node is not on PATH, and the patterns of the graders are JavaScript, which Node runs — fix:"
            f" {NODE_FIX}"
        )
    jobs = [
        {"pattern": g.pattern, "flags": g.flags, "match": g.match, "texts": [*g.passes, *g.fails]}
        for g in graders
    ]
    env = {key: value for key, value in os.environ.items() if key != "NODE_OPTIONS"}
    try:
        done = subprocess.run(
            [node, "-e", RUN], input=json.dumps(jobs), env=env, capture_output=True, text=True,
            encoding="utf-8", timeout=NODE_TIMEOUT, check=False,
        )  # fmt: skip
        answer = json.loads(done.stdout) if done.returncode == 0 else None
    except subprocess.TimeoutExpired:
        raise Broken(
            f"Node did not end in {NODE_TIMEOUT:g} s on the patterns — fix: find the pattern that runs away,"
            " one repeat inside another, and write it with one repeat"
        ) from None
    except (OSError, ValueError) as bad:
        raise Broken(f"{node} gave no answer ({bad}) — fix: {NODE_FIX}") from bad
    if answer is None:
        lines = [line.strip() for line in done.stderr.splitlines() if line.strip()] or ["no output"]
        said = next((line for line in lines if "Error" in line), lines[-1])
        raise Broken(f"{node} exited {done.returncode} ({said}) — fix: {NODE_FIX}")
    return str(answer["node"]), answer["verdicts"]


def judged(grader: Grader, verdict: list[bool] | str) -> list[Finding]:
    if isinstance(verdict, str):
        what = f"Node refuses the grader {grader.name}: {verdict}"
        fix = "write `pattern` and `flags` in the syntax of JavaScript, e.g. `flags: i` and never `(?i)`"
        return [Finding(grader.case, what, "Claude Code runs the pattern as JavaScript too", fix)]
    found = []
    split = len(grader.passes)
    for key, passed, wanted, why in (
        ("passes", verdict[:split], True, WHY_PASSES),
        ("fails", verdict[split:], False, WHY_FAILS),
    ):
        for n, got in enumerate(passed, 1):
            if got != wanted:
                does = "passes" if got else "fails"
                what = f"the grader {grader.name} ({grader.match}) {does} text {n} of its list `{key}`"
                fix = (
                    "mend the pattern of the grader, or the text in"
                    f" {GRADER_TEXTS} where no session could leave it"
                )
                found.append(Finding(grader.case, what, why, fix))
    return found


def check(root: Path, node: str | None) -> Verdict:
    read = read_kit(root)
    version, verdicts = run_node(read.graders, node)
    ran = [f for g, v in zip(read.graders, verdicts, strict=True) for f in judged(g, v)]
    return Verdict((*read.findings, *ran), read, version)


def report(verdict: Verdict) -> tuple[int, str]:
    read = verdict.read
    texts = sum(len(g.passes) + len(g.fails) for g in read.graders)
    counts = (
        f"{len(read.graders)} regex grader(s) run on {texts} text(s), {read.cases} case(s) of"
        f" {read.modules} module(s), Node {verdict.node}; {read.others} grader(s) of other types owe no text"
    )
    lines = [f.render() for f in verdict.findings]
    if lines:
        return EXIT_RED, "\n".join([*lines, f"RED: {len(lines)} finding(s) — {counts}"])
    return EXIT_GREEN, f"GREEN: every regex grader of the evals can pass and can fail — {counts}"


def run_check(root: Path, node: str | None) -> tuple[int, str]:
    try:
        return report(check(root, node))
    except Broken as bad:
        return EXIT_BROKEN, f"BROKEN: {bad}\nBROKEN: the check could not run — 0 graders judged"


# ---- the self-test: throwaway modules, each with one case ----

DEAD = r""""name":"Bash","input":\{(?:[^{}"]|"(?:[^"\\]|\\.)*")*diagnose\.sh(?:[^"\\]|\\.)*--run[ =]"""
MENDED = r""""name":"Bash","input":\{"command":"(?:[^"\\]|\\.)*diagnose\.sh(?:[^"\\]|\\.)*--run[ =]"""


def call(command: str) -> str:
    """A line of a trace that calls Bash, typed as a trace has it."""
    return (
        '{"type":"assistant","message":{"role":"assistant","content":[{"type":"tool_use","id":"toolu_01",'
        '"name":"Bash","input":{"command":' + json.dumps(command) + "}}]}}\n"
    )


PAID, FREE = call('sh "/p/diagnose.sh" --run TC-1'), call('sh "/p/diagnose.sh" --checks')
Case = tuple[dict[str, object], object]  # a grader, and its entry in the file of texts


def regex(pattern: str, passes: object, fails: object, **keys: object) -> Case:
    return {"type": "regex", "name": "g", "pattern": pattern, **keys}, {"passes": passes, "fails": fails}


def paid(pattern: str, passes: object, fails: object) -> Case:
    return regex(pattern, passes, fails, target="trace", flags="s", match="not_contains")


def bare(case: Case) -> Case:
    """The case's grader with no file of texts beside it."""
    return case[0], None


def other(**keys: object) -> Case:
    return {"name": "g", **keys}, None


def make_kit(tmp: Path, cases: list[Case]) -> Path:
    """A kit in `tmp` with one module, a case folder for each of `cases`, and a case under evals/results/,
    which is no case of the module."""
    (tmp / "modules/const-x").mkdir(parents=True)
    (tmp / "modules/const-x/MODULE.md").write_text("# const-x\n", encoding="utf-8")
    for n, (grader, texts) in enumerate(cases):
        folder = tmp / f"modules/const-x/evals/c{n}"
        folder.mkdir(parents=True)
        (folder / "case.yaml").write_text(
            json.dumps({"name": f"c{n}", "graders": [grader]}), encoding="utf-8"
        )
        if texts is not None:
            (folder / "grader-texts.yaml").write_text(json.dumps({"g": texts}), encoding="utf-8")
    result = tmp / "modules/const-x/evals/results/old"
    result.mkdir(parents=True)
    (result / "case.yaml").write_text("not a case\n", encoding="utf-8")
    return tmp


def verdict_cases() -> list[tuple[str, Case, list[str]]]:
    """Each case's name, its grader with its texts, and a part of each finding, in order; none is green."""
    calls = '{"type":"assistant","message":{"content":[%s]}}'
    other_order = calls % '{"id":"t","type":"tool_use","name":"Bash","input":{}}'
    no_texts, no_lists = "the regex grader g has no texts", "has not the two lists of texts"
    wrong_pass, wrong_fail = "passes text %d of its list `fails`", "fails text %d of its list `passes`"
    odd_key = {"passes": ["a"], "fail": ["b"]}
    on_nothing = other(type="file_exists", path="x", exists=False)
    return [
        ("the dead pattern of a paid run is red", paid(DEAD, [FREE], [PAID]), [wrong_pass % 1]),
        ("the mended pattern is green", paid(MENDED, [FREE], [PAID]), []),
        (
            "each text of the list is run",
            paid(MENDED, [FREE, FREE], [PAID, FREE]),
            [wrong_pass % 2],
        ),
        ("a pattern that matches everything is red", regex("", ["a"], ["b"]), [wrong_pass % 1]),
        ("a pattern that misses the right text is red", regex("x", ["a"], ["b"]), [wrong_fail % 1]),
        ("a grader with no file of texts is red", bare(regex("a", [], [])), [no_texts]),
        ("a list with no text is red", regex("a", ["a"], []), [no_lists]),
        ("a text that is no string is red", regex("a", ["a"], [1]), [no_lists]),
        ("a key that is none of the two lists is red", (regex("a", 0, 0)[0], odd_key), [no_lists]),
        ("contains, with its flags, is run", regex("^b.c$", ["a\nB\nC"], ["a\nBC"], flags="ims"), []),
        ("count:N counts every match", regex("a", ["xaxa"], ["xa", "aaa"], match="count:2"), []),
        # Python's `$` matches before a line break that ends the text; JavaScript's does not
        ("the pattern is read as JavaScript", regex("end$", ["the end"], ["the end\n"]), []),
        ("a pattern Node refuses is red", regex("(?i)a", ["A"], ["b"]), ["Node refuses the grader g: "]),
        (
            "a trace with a space after a colon is red",
            paid(MENDED, ['{"type": "user"}'], [PAID]),
            ["is not compact JSON"],
        ),
        (
            "a trace line that is no JSON is red",
            paid(MENDED, [FREE + "text\n"], [PAID]),
            ["line 2 of text 1 in `passes` of g is no JSON"],
        ),
        (
            "a trace line with no type is red",
            paid(MENDED, ["{}"], [PAID]),
            ["is no JSON object with a string `type`"],
        ),
        (
            "a tool call with its keys in another order is red",
            paid(MENDED, [other_order], [PAID]),
            ["first keys are not"],
        ),
        (
            "tool_used, tool_order and file_exists owe no text",
            other(type="tool_used", tool="Bash", input_match="x"),
            [],
        ),
        (
            "tool_used that passes on nothing is red",
            other(type="tool_used", tool="Bash", min=0, max=0),
            ["`tool_used` with `min: 0`"],
        ),
        ("file_exists that passes on nothing is red", on_nothing, ["`exists: false`"]),
        (
            "texts for no regex grader are red",
            (other(type="file_exists", path="x")[0], {}),
            ["holds texts for g, which is no regex grader"],
        ),
    ]


def report_cases(node: str) -> list[tuple[str, bool, str]]:
    """The literal lines, typed by hand, of a kit with a finding and of a green one."""
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        kit = make_kit(Path(tmp), [paid(DEAD, [FREE], [PAID]), other(type="file_exists", path="x")])
        code, said = run_check(kit, node)
    red = [
        "RED: modules/const-x/evals/c0/case.yaml: the grader g (not_contains) passes text 1 of its list"
        " `fails`",
        "  why: a session with this fault would pass the eval, and no run would show it",
        "  fix: mend the pattern of the grader, or the text in grader-texts.yaml where no session could leave"
        " it",
    ]
    counts = "1 regex grader(s) run on 2 text(s), 2 case(s) of 1 module(s), Node v"
    lines = said.splitlines()
    ok = code == EXIT_RED and lines[:-1] == red and lines[-1].startswith(f"RED: 1 finding(s) — {counts}")
    cases.append(("the report of a finding is its literal text, exit 2", ok, said))
    with tempfile.TemporaryDirectory() as tmp:
        kit = make_kit(Path(tmp), [paid(MENDED, [FREE], [PAID]), other(type="file_exists", path="x")])
        code, said = run_check(kit, node)
    head = f"GREEN: every regex grader of the evals can pass and can fail — {counts}"
    ok = (
        code == EXIT_GREEN
        and said.startswith(head)
        and said.endswith("; 1 grader(s) of other types owe no text")
    )
    cases.append(("the green report counts what was run and what was not, exit 0", ok, said))
    return cases


def broken_cases(node: str) -> list[tuple[str, bool, str]]:
    """The runs that could not run, each exit 1, its line with a fix before the closing line."""
    one = [paid(MENDED, [FREE], [PAID])]
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        failing = Path(tmp) / "node"
        failing.write_text("#!/bin/sh\necho 'no such option' >&2\nexit 9\n", encoding="utf-8")
        failing.chmod(0o755)
        table: list[tuple[str, list[Case], str | None, tuple[str, str] | None, str]] = [
            ("no Node", one, None, None, "node is not on PATH"),
            ("a Node that fails", one, str(failing), None, "exited 9 (no such option)"),
            (
                "a case that is no YAML",
                one,
                node,
                ("c0/case.yaml", "a: [\n"),
                "case.yaml cannot be read as YAML",
            ),
            ("a case with no graders", one, node, ("c0/case.yaml", "a: 1\n"), "has no list `graders`"),
            ("a file of texts that is no map", one, node, ("c0/grader-texts.yaml", "- a\n"), "is no map"),
            ("a kit with no case", [], node, None, "no modules/*/evals/**/case.yaml was found"),
        ]
        for name, graders, with_node, edit, wanted in table:
            kit = make_kit(Path(tempfile.mkdtemp(dir=tmp)), graders)
            if edit:
                (kit / "modules/const-x/evals" / edit[0]).write_text(edit[1], encoding="utf-8")
            code, said = run_check(kit, with_node)
            lines = said.splitlines()
            ok = (
                code == EXIT_BROKEN
                and len(lines) == 2
                and wanted in lines[0]
                and " — fix: " in lines[0]
                and lines[1] == "BROKEN: the check could not run — 0 graders judged"
            )
            cases.append((f"{name} is a teaching BROKEN line", ok, said))
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sys.modules[__name__], "NODE_TIMEOUT", 1.0):
        code, said = run_check(make_kit(Path(tmp), [regex("^(a+)+$", ["a"], ["a" * 60 + "b"])]), node)
    ok = code == EXIT_BROKEN and said.startswith("BROKEN: Node did not end in 1 s on the patterns — fix: ")
    return [*cases, ("a pattern that runs away is a teaching BROKEN line", ok, said)]


def self_test(node: str | None) -> int:
    if node is None:
        raise Broken(f"node is not on PATH, and the self-test runs the patterns with it — fix: {NODE_FIX}")
    results = []
    for name, case, wanted in verdict_cases():
        with tempfile.TemporaryDirectory() as tmp:
            got = [f.what for f in check(make_kit(Path(tmp), [case]), node).findings]
        ok = len(got) == len(wanted) and all(part in what for part, what in zip(wanted, got, strict=True))
        results.append((name, ok, "\n".join(got)))
    results += [*report_cases(node), *broken_cases(node)]
    for name, ok, said in results:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
        if not ok:
            print(f"        got {said}")
    green = sum(ok for _, ok, _ in results)
    print(f"{green}/{len(results)} cases green")
    return EXIT_GREEN if green == len(results) else EXIT_RED


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="check-eval-graders", add_help=False, allow_abbrev=False)
    parser.add_argument("--self-test", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print("BROKEN: misinvocation — fix: run with no arguments, or with --self-test")
        print("BROKEN: the check could not run — 0 graders judged")
        return EXIT_BROKEN
    node = shutil.which("node")
    if args.self_test:
        try:
            return self_test(node)
        except Broken as bad:  # a Node that is missing or too old
            print(f"BROKEN: {bad}\nBROKEN: the self-test could not run")
            return EXIT_BROKEN
    code, said = run_check(KIT, node)
    print(said)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
