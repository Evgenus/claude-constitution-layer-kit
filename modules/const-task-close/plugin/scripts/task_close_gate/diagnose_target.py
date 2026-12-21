"""Which file of the project a scenario may take as its target: one that the project's own people write by
hand, in a language whose comments the code knows. All else is refused: a change of it is no fair task."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

# How a comment is written, by the end of a code file's name.
COMMENT = {
    **dict.fromkeys((".py", ".sh", ".rb"), "#"),
    **dict.fromkeys((".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".swift"), "//"),
    **dict.fromkeys((".c", ".h", ".cpp", ".cs", ".php"), "//"),
}
NOT_OURS = re.compile(
    r"(^|/)(\.[^/]*|\w*_modules|\w*_components|_?vendor\w*|third[-_]?party|3rd[-_]?party|extern(als?)?|deps"
    r"|contrib|submodules|site-packages|dist|build|migrations|versions|generated|__generated__)(/|$)"
    r"|_pb2|\.pb\.|\.min\.|\.gen\.|\.d\.ts$|(^|/)_?version\.",
    re.I,
)
MADE_BY_A_TOOL = re.compile(r"generated|written by|(do not|don't|not to be) (edit|modify|change|touch)", re.I)
TESTS = re.compile(
    r"(^|/)(tests?|testing|specs?|fixtures?|evals?|testdata)(/|$)|(^|/)test_|_test\.|\.test\.|\.spec\.", re.I
)


def is_code(path: str) -> bool:
    return PurePosixPath(path).suffix in COMMENT


def is_ours(path: str, text: str) -> bool:
    """Whether the people of the project edit this code file by hand: no code of others, nothing generated."""
    ours = is_code(path) and not NOT_OURS.search(path)
    return ours and not made_by_a_tool(text)


def made_by_a_tool(text: str) -> bool:
    return MADE_BY_A_TOOL.search(text[:600]) is not None


def is_test(path: str) -> bool:
    return TESTS.search(path) is not None
