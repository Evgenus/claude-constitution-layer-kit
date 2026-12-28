"""The reader of a project's CI files: which lines call a script. Each line and each text is typed by hand."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import ci, own_check
from constitution_layer_kit.diagnose.model import Kind, Seen
from probe import small_with

NAME = "check-x.sh"
CALL = 'sh "$P/scripts/check-x.sh" --scan --since "$BASE"'
GITHUB = ".github/workflows/ci.yml"


def found(files: Mapping[str, str], flag: str = "--scan") -> dict[str, list[str]]:
    return ci.calls_in(sorted(files), files.get, NAME, flag)


def workflow(*steps: str) -> str:
    return "jobs:\n  a:\n    steps:\n" + "".join(f"      - {step}\n" for step in steps)


def test_each_name_of_a_script() -> None:
    """A line that any of the names fits is kept, and a line that two of them fit is kept once."""
    lines = (f"run: {CALL}", "run: python3 check-x.py --scan", "run: sh check-x.sh --scan check-x.py")
    files = {GITHUB: workflow(*lines, "run: sh other.sh --scan")}
    held = ci.calls_in([GITHUB], files.get, (NAME, "check-x.py"), "--scan")
    assert held == {GITHUB: [line.removeprefix("run: ") for line in lines]}


@pytest.mark.parametrize(
    ("path", "text"),
    [
        (GITHUB, workflow(f"run: {CALL}")),
        (".github/workflows/x.yaml", workflow(f"run: |\n          cd a\n          {CALL}")),
        (".github/actions/scan/action.yml", f"runs:\n  steps:\n    - run: {CALL}\n"),
        (".gitlab-ci.yml", f"a:\n  script:\n    - !reference [b, script]\n    - {CALL}\n"),
        (".gitlab-ci.yml", f"spec:\n  inputs: {{}}\n---\na:\n  script: {CALL}\n"),
        (".circleci/config.yml", f"jobs:\n  a:\n    steps:\n      - run:\n          command: {CALL}\n"),
        (".gitlab-ci.yaml", f"a:\n  script: {CALL}\n"),
        (".travis.yml", f"script: {CALL}\n"),
        ("azure-pipelines.yml", f"steps:\n  - script: {CALL}\n    displayName: the scan\n"),
        (
            "bitbucket-pipelines.yml",
            f"pipelines:\n  default:\n    - step:\n        script:\n          - {CALL}\n",
        ),
        (".buildkite/pipeline.yml", f"steps:\n  - command: '{CALL}'\n"),
        ("Jenkinsfile", f"stage('a') {{\n  steps {{\n    sh '{CALL}'\n  }}\n}}\n"),
        ("Jenkinsfile", f"sh(script: '''\n  set -e\n  {CALL}\n''', returnStatus: true)\n"),
        (GITHUB, f"a: [\n{CALL}\n"),  # no YAML: the lines are read as they stand
        (GITHUB, f'a: "\\U00110000"\n{CALL}\n'),  # an escape that names no character: no YAML either
    ],
)
def test_ci_files_of_each_service(path: str, text: str) -> None:
    """A text of such a file can also tell a session how to run the project's own check."""
    assert own_check.TEXTS.fullmatch(path)
    assert found({path: text}) == {path: [CALL]}
    assert found({f"docs/{path}": text}) == {}


@pytest.mark.parametrize(
    "line",
    [
        "sh check-x.sh --scan || true",
        "if sh check-x.sh --scan; then echo ok; fi",
        "cd a && ./check-x.sh --scan",
        "timeout 60 nice sh check-x.sh --scan 2>&1 | tee log",
        "out=$(sh check-x.sh --scan)",
        'echo "$(sh check-x.sh --scan)"',
        "echo `check-x.sh --scan`",
        "sh -ec 'cd b; sh check-x.sh --scan'",
        "sh -eu check-x.sh --scan=.",
        "bash --norc check-x.sh --scan -n",
        "A=1 sh check-x.sh $(git rev-parse HEAD) --scan",
        "sh check-x.sh --since ${{ a || b }} --scan",
        "{ sh check-x.sh --scan; }",
        "sh check-x.sh 2>&1 --scan",
        "sh check-x.sh &>log --scan",
        "echo it\\'s on; sh check-x.sh --scan",
    ],
)
def test_line_that_is_a_call(line: str) -> None:
    text = "jobs:\n  a:\n    steps:\n      - run: |\n          " + line
    assert found({GITHUB: f"{text}  # said here\n"}) == {GITHUB: [line]}


@pytest.mark.parametrize(
    "step",
    [
        "run: echo sh check-x.sh --scan",
        "run: \"echo 'we no longer run check-x.sh --scan'\"",
        "run: sh -n check-x.sh # --scan",
        "run: sh -n check-x.sh --scan",
        "run: bash -eun a/check-x.sh --scan",
        "run: sh -o noexec check-x.sh --scan",
        "run: \"sh -c 'echo check-x.sh --scan'\"",
        "run: '! echo check-x.sh --scan'",
        "run: make scan || echo 'a; sh check-x.sh --scan'",
        "run: |\n          # sh check-x.sh --scan\n          true",
        "run: npm run check-x --scan",
        "run: sh my-check-x.sh --scan",
        "run: sh check-x.sh.bak --scan",
        "run: sh check-x.sh/other --scan",
        "run: sh check-x.sh < event.json",
        "run: sh check-x.sh --scanner",
        "run: sh check-x.sh; sh other.sh --scan",
        'run: sh "$SCAN" --scan',
        "name: sh check-x.sh --scan",
        "if: contains(a, 'check-x.sh --scan')",
    ],
)
def test_line_that_is_no_call(step: str) -> None:
    assert found({GITHUB: workflow(step)}) == {}


def test_comment_and_message_of_jenkins() -> None:
    assert found({"Jenkinsfile": f"  // sh '{CALL}'\n  echo '{CALL}'\n"}) == {}


def test_command_over_lines() -> None:
    folded = "run: >\n          sh check-x.sh\n          --scan"
    broken = "run: |\n          sh check-x.sh \\\n            --scan"
    assert found({GITHUB: workflow(folded, broken)}) == {GITHUB: ["sh check-x.sh --scan"] * 2}


def test_no_flag_is_asked_for() -> None:
    text = workflow("run: sh check-x.sh < event.json", "run: sh -n check-x.sh")
    assert found({GITHUB: text}, flag="") == {GITHUB: ["sh check-x.sh < event.json"]}


def test_files_that_ci_starts() -> None:
    """One level deep, with those files first. A page is none, nor a path that only starts the job, that CI
    prints or that is a part of a longer one. A Makefile that CI does not name is not read."""
    files = {
        GITHUB: "on:\n  push:\n    paths: [ci/path.sh]\n"
        + workflow(
            "run: sh ci/a.sh", "run: echo ci/said.sh", "run: cat docs/ci.md", "run: make", f"run: {CALL}"
        ),
        "ci/a.sh": f"sh ci/b.sh\n{CALL}\n",
        **dict.fromkeys(("ci/b.sh", "ci/path.sh", "ci/said.sh", "docs/ci.md", "a.sh", "Makefile"), CALL),
    }
    assert found(files) == {"ci/a.sh": [CALL], GITHUB: [CALL]}
    assert list(found(files)) == ["ci/a.sh", GITHUB]


@pytest.mark.parametrize(
    ("line", "started"),
    [
        ("./ci/a.sh", True),
        ('"$TOP/ci/a.sh" x', True),
        ("sh ${TOP}/ci/a.sh", True),
        ("sh ${{ github.workspace }}/ci/a.sh", True),
        ("sh $(pwd)/ci/a.sh", True),
        ("sh other/ci/a.sh", False),
        ("sh my-ci/a.sh", False),
        ("sh ci/a.sh.old", False),
    ],
)
def test_path_that_ci_starts(line: str, started: bool) -> None:
    files = {GITHUB: workflow(f"run: |\n          {line}"), "ci/a.sh": CALL}
    assert found(files) == ({"ci/a.sh": [CALL]} if started else {})


def test_yaml_that_holds_itself() -> None:
    text = f"a: &a\n  script: [&s '{CALL}', *s]\n  again: *a\n"
    assert found({".gitlab-ci.yml": text}) == {".gitlab-ci.yml": [CALL]}


# ---------------------------------------------------------------- in a project


def test_in_a_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Of the tracked files alone. A submodule that CI names is a folder, and it is not read."""
    small = small_with(tmp_path.resolve(), monkeypatch)

    def seen() -> list[Seen]:
        with small.opened() as project:
            return list(ci.uncalled(project, NAME, "--scan", "Nobody looks.", "It can land."))

    none = Seen(
        Kind.FACT,
        "the project's CI",
        ("git ls-files shows no CI file of a service this check knows",),
        "Nobody looks.",
    )
    assert seen() == [none]
    for number in range(6):
        small.write(f".github/workflows/{number}.yml", workflow("run: sh sub", "run: sh check-x.sh"))
    assert seen() == [none]  # not yet tracked
    small.git("clone", "-q", str(small.root), str(small.root / "sub"))
    small.git("-c", "advice.addEmbeddedRepo=false", "add", "-A")
    shown = ", ".join(f"`.github/workflows/{number}.yml`" for number in range(5))
    assert seen() == [
        Seen(
            Kind.FACT,
            f"{shown} and 1 more",
            ("neither these files nor the files they name call `check-x.sh` with `--scan`",),
            "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable"
            " or a script of a script. It can land.",
        )
    ]
    small.write(".github/workflows/0.yml", workflow("run: python3 check-x.py --scan"))
    assert seen() == []  # the file that the script starts
    small.write(".github/workflows/0.yml", workflow("run: sh sub"))
    assert seen() != []
    small.write(GITHUB, f"# a note\n{workflow(f'run: {CALL}')}")
    small.git("add", GITHUB)
    assert seen() == []
    with small.opened() as project:
        assert ci.calls(project, NAME, "--scan") == {GITHUB: [CALL]}
        assert len(ci.ci_files(project)) == 7
        assert "a note" not in ci.ci_files(project)[GITHUB]
