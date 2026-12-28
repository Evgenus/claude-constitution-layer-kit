"""A value that PyYAML cannot make, such as a date that no calendar has: the file is malformed, and each
reader of the shared package says so. Python's own words differ between its versions, so they are asked of
Python here; every other word is typed by hand."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import pytest
from constitution_layer_kit import identity, ways
from constitution_layer_kit.dials import load_dials
from constitution_layer_kit.effect import History
from constitution_layer_kit.envelope import load_yaml, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.index import build_index
from constitution_layer_kit.model import KERNEL_KEYS, EnvelopeState
from constitution_layer_kit.territory import Matcher


def said(call: Callable[[], object]) -> str:
    with pytest.raises(ValueError) as raised:
        call()
    return str(raised.value)


NO_DAY = said(lambda: date(2026, 2, 31))
NO_NUMBER = said(lambda: int("x"))


def no_date(line: int, column: int, words: str = NO_DAY) -> str:
    return (
        f'line {line}, column {column}: a value looks like a date and is none: Python says "{words}"; write a'
        " real date, or put the value in quotes"
    )


@pytest.mark.parametrize(
    ("text", "detail"),
    [
        ("a: 2026-02-31\n", no_date(1, 4)),
        ("a: 1\nb:\n  - 2026-02-28\n  - 2026-02-31\n", no_date(4, 5)),
        ("a: 2026-01-01 25:00:00\n", no_date(1, 4, said(lambda: datetime(2026, 1, 1, 25)))),
        ("a: &a [*a]\nb: 2026-02-31\n", no_date(2, 4)),  # an alias that stands in itself
        ('a: [!!int ""]\nb: 2026-02-31\n', no_date(2, 4)),  # a value that the loader did not come to
        (
            "a: !!int x\n",
            f'line 1, column 4: a value looks like a number and is none: Python says "{NO_NUMBER}"; write a'
            " real number, or put the value in quotes",
        ),
        ('a: "\\U00110000"\n', f"a value cannot be read: {said(lambda: chr(0x110000))}"),
    ],
)
def test_a_value_that_is_none(text: str, detail: str) -> None:
    with pytest.raises(Exception) as raised:
        load_yaml(text)
    assert (type(raised.value).__name__, str(raised.value)) == ("YAMLError", detail)


def test_the_dials_file(tmp_path: Path) -> None:
    (tmp_path / "constitution.yaml").write_text("module_prefix: kit-\nsince: 2026-02-31\n")
    with identity.declared(Identity("kit-probe", "probe", Path(), "constitution.yaml", KERNEL_KEYS)):
        with pytest.raises(ConfigurationFailure) as raised:
            load_dials(tmp_path)
    assert raised.value.broken.headline == f"constitution.yaml is not valid YAML ({no_date(2, 8)})"


def test_one_document_among_others(tmp_path: Path) -> None:
    """The bad one alone is unreadable: the scan's index is built, and the good ones are read."""
    documents = {
        "constitution.yaml": 'module_prefix: kit-\nroot_policy: p/root.md\nroot:\n  territory: ["p/*.md"]\n',
        "p/root.md": "---\nid: root\n---\n",
        "p/bad.md": "---\nid: bad\nmade: 2026-02-31\n---\n",
        "p/good.md": "---\nid: good\nmade: 2026-02-28\n---\n",
    }
    for name, text in documents.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    with identity.declared(Identity("kit-probe", "probe", Path(), "constitution.yaml", KERNEL_KEYS)):
        dials = load_dials(tmp_path)
        assert dials is not None
        with Matcher() as matcher:
            index = build_index(tmp_path, dials, "p/root.md", matcher)
    assert sorted(index.policies) == ["good", "root"]
    bad, good = (parse_envelope(documents[name]) for name in ("p/bad.md", "p/good.md"))
    assert (bad.state, bad.detail) == (EnvelopeState.INVALID, no_date(2, 7))
    assert (good.state, good.text("id")) == (EnvelopeState.OK, "good")


def test_the_history_of_the_dials(tmp_path: Path) -> None:
    """A commit whose file cannot be read is counted in a note of the effect report, which goes on."""

    def git(*args: str) -> None:
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.hooksPath=/dev/null"]
        subprocess.run(["git", *who, *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    for value in ("2026-02-28", "2026-02-31", "2026-03-01"):
        (tmp_path / "constitution.yaml").write_text(f"kit-probe:\n  since: {value}\n")
        git("add", "-A")
        git("commit", "-qm", value)
    history = History(tmp_path, frozenset(), (), (), "", "kit-probe", "constitution.yaml")
    with identity.declared(Identity("kit-probe", "probe", Path(), "constitution.yaml", KERNEL_KEYS)):
        moments = ways._dials_moments(history, "B2", None, "block")
    assert len(moments) == 1  # the commit that added the file
    assert ["2 commit(s) with YAMLError" in line for line in history.notes] == [True]
