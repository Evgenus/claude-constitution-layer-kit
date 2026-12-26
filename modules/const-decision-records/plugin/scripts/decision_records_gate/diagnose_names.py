"""How the judges compare a name with another and look for one in a text. Two forms of one name in Unicode are
the same here. What is not found so may still be there in other letters."""

from __future__ import annotations

import re
import unicodedata

ARTICLES = frozenset({"a", "an", "the"})  # shared by two names, they say nothing


def words(text: str) -> str:
    """The words of a text in small letters and in one Unicode form, with a space before and after each."""
    return f" {' '.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', text).lower()))} "


def one_name(first: str, second: str) -> bool:
    """The same name, letter case, spaces and the Unicode form aside."""
    one, other = (unicodedata.normalize("NFKC", name).lower().split() for name in (first, second))
    return one == other != []


def akin(first: str, second: str) -> bool:
    """Two names that share a word, or of which one holds the other, spaces and signs aside."""
    one, other = (words(name).split() for name in (first, second))
    held = one and other and ("".join(one) in "".join(other) or "".join(other) in "".join(one))
    return bool(held or set(one) & set(other) - ARTICLES)


def other_letters(name: str, text: str) -> bool:
    """Whether a text has no letter of the scripts that a name is written in, so no search finds it there."""
    one, other = (
        {unicodedata.name(x, "").split(" ")[0] for x in words(each) if x.isalpha()} for each in (name, text)
    )
    return one.isdisjoint(other)
