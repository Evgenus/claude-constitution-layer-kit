"""This module's own dials, parsed once from its namespace as the shared reader hands it over."""

from __future__ import annotations

import math
from collections.abc import Mapping

from constitution_layer_kit import identity
from constitution_layer_kit import messages as shared
from constitution_layer_kit.dials import GATE_KEYS, refuse_unknown_keys, refuse_unreadable_patterns, texts
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import echoed

from . import messages, rules
from .model import (
    ACCEPTED,
    DEFAULT_GRADE_CEILING,
    DEFAULT_LEVELS,
    DEFAULT_SENTENCE_WORDS,
    DEFAULT_TERRITORIES,
    Departure,
    LanguageDials,
    Level,
    Rule,
)

KEYS = (
    *GATE_KEYS,
    "territories",
    "grade_ceiling",
    "sentence_words",
    "levels",
    "forbidden",
    "simpler",
    "exceptions",
    "departures",
    ACCEPTED,  # any value of `accepted` is taken here: the checks of the diagnosis judge it
)
ENTRY_KEYS = ("paths", "allow", "reason")


def parse(own: Mapping[str, object]) -> LanguageDials:
    refuse_unknown_keys(own, KEYS)
    territories = texts(own.get("territories", list(DEFAULT_TERRITORIES)))
    if not territories:
        raise ConfigurationFailure(messages.c5_territories())
    refuse_unreadable_patterns(f"{identity.current().namespace}.territories", territories)
    grade = own.get("grade_ceiling", DEFAULT_GRADE_CEILING)
    if isinstance(grade, bool) or not isinstance(grade, int | float) or not math.isfinite(grade) or grade < 0:
        raise ConfigurationFailure(messages.c5_grade_ceiling())
    words = own.get("sentence_words", DEFAULT_SENTENCE_WORDS)
    if isinstance(words, bool) or not isinstance(words, int) or words < 1:
        raise ConfigurationFailure(messages.c5_sentence_words())
    levels = _levels(own.get("levels"))
    forbidden_extra = _phrases_or_none(own.get("forbidden"), "forbidden")
    simpler_extra = _simpler(own.get("simpler"))
    exceptions = _phrases_or_none(own.get("exceptions"), "exceptions")
    # the lists match case-insensitively: a phrase is compared by its lowered form, and shown as written
    forbidden = _joined(rules.FORBIDDEN, forbidden_extra)
    simpler = _merged(rules.SIMPLER, simpler_extra)
    held = {phrase.lower() for phrase in (*forbidden, *simpler)}
    lowered = tuple(phrase.lower() for phrase in exceptions)
    for phrase in exceptions:
        if phrase.lower() not in held:
            raise ConfigurationFailure(messages.c5_exception(phrase))
    return LanguageDials(
        territories=territories,
        departures=_departures(own.get("departures")),
        grade_ceiling=float(grade),
        sentence_words=words,
        levels=levels,
        forbidden=tuple(p for p in forbidden if p.lower() not in lowered),
        simpler={k: v for k, v in simpler.items() if k.lower() not in lowered},
        exceptions=exceptions,
    )


def _departures(value: object) -> tuple[Departure, ...]:
    """Absent or an empty list: no departure. Anything else is a list of well-formed entries, or a
    configuration failure naming the first bad one."""
    if value is None or value == []:
        return ()
    if not isinstance(value, list):
        raise ConfigurationFailure(messages.c5_departures())
    entries: list[Departure] = []
    known = {r.value for r in Rule}
    for index, item in enumerate(value, 1):
        if not isinstance(item, dict):
            raise ConfigurationFailure(messages.c5_departure(index, "it is not a mapping"))
        unknown = sorted(str(key) for key in item if key not in ENTRY_KEYS)
        if unknown:
            raise ConfigurationFailure(
                messages.c5_departure(index, f"'{echoed(unknown[0])}' is no field of an entry")
            )
        paths = texts(item.get("paths"))
        if not paths:
            raise ConfigurationFailure(
                messages.c5_departure(index, "paths must be a non-empty list of path patterns")
            )
        refuse_unreadable_patterns(f"{identity.current().namespace}.departures entry {index} paths", paths)
        allow = texts(item.get("allow"))
        if not allow:
            raise ConfigurationFailure(
                messages.c5_departure(index, "allow must be a non-empty list of rule keys")
            )
        for key in allow:
            if key not in known:
                raise ConfigurationFailure(
                    messages.c5_departure(index, f"'{echoed(key)}' is no rule this gate knows")
                )
        reason = item.get("reason")
        if not _reason(reason):
            raise ConfigurationFailure(
                messages.c5_departure(index, "reason must be one non-empty line saying why")
            )
        entries.append(Departure(paths, tuple(Rule(key) for key in allow), str(reason).strip()))
    return tuple(entries)


def _levels(value: object) -> dict[Rule, Level]:
    levels = dict(DEFAULT_LEVELS)
    if value is None:
        return levels
    if not isinstance(value, dict):
        raise ConfigurationFailure(messages.c5_levels())
    known = {r.value for r in Rule}
    for raw_rule, raw_level in sorted(value.items(), key=lambda pair: str(pair[0])):  # C5.10: sorted order
        rule = str(raw_rule)
        if rule not in known:
            raise ConfigurationFailure(
                shared.c5_unknown_dial(f"levels.{rule}", [f"levels.{r.value}" for r in Rule])
            )
        if raw_level is False:  # a bare `off` is a boolean to YAML: read as the level it was written as
            raw_level = Level.OFF.value
        if not isinstance(raw_level, str) or raw_level not in {lv.value for lv in Level}:
            raise ConfigurationFailure(messages.c5_level(rule, str(raw_level)))
        levels[Rule(rule)] = Level(raw_level)
    if all(level is Level.OFF for level in levels.values()):
        raise ConfigurationFailure(messages.c5_all_off())
    return levels


def _phrases(value: object) -> tuple[str, ...]:
    """The non-empty one-line strings of a list; empty when the value is no such list."""
    if not isinstance(value, list) or not all(_one_line(t) for t in value):
        return ()
    return tuple(str(t).strip() for t in value)


def _phrases_or_none(value: object, key: str) -> tuple[str, ...]:
    if value is None or value == []:
        return ()
    phrases = _phrases(value)
    if not phrases:
        raise ConfigurationFailure(messages.c5_phrases(key))
    return phrases


def _simpler(value: object) -> dict[str, str]:
    if value is None or value == {}:
        return {}
    if not isinstance(value, dict) or not all(_one_line(k) and _one_line(v) for k, v in value.items()):
        raise ConfigurationFailure(messages.c5_simpler())
    pairs = {str(k).strip(): str(v).strip() for k, v in value.items()}
    seen: dict[str, str] = {}
    for key in pairs:
        if key.lower() in seen:
            raise ConfigurationFailure(messages.c5_simpler_case(seen[key.lower()], key))
        seen[key.lower()] = key
    return pairs


def _joined(founding: tuple[str, ...], extra: tuple[str, ...]) -> list[str]:
    """The founding phrases, then each phrase of the project's whose lowered form is not yet held."""
    joined = list(founding)
    held = {phrase.lower() for phrase in founding}
    for phrase in extra:
        if phrase.lower() not in held:
            joined.append(phrase)
            held.add(phrase.lower())
    return joined


def _merged(founding: dict[str, str], extra: dict[str, str]) -> dict[str, str]:
    """The founding pairs, a project key in its own spelling replacing the founding pair of its lowered
    form where it stood, then the project's other pairs."""
    by_lower = {key.lower(): key for key in extra}
    merged: dict[str, str] = {}
    for key, word in founding.items():
        own = by_lower.pop(key.lower(), None)
        merged[own if own is not None else key] = extra[own] if own is not None else word
    merged.update((key, extra[key]) for key in by_lower.values())
    return merged


def _one_line(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value and "\r" not in value


def _reason(value: object) -> bool:
    """A reason is one non-empty line; a line break at its end, which a YAML block scalar gives,
    is trimmed, one in the middle is refused."""
    return isinstance(value, str) and _one_line(value.strip())
