"""The prices of the models that the pinned ccusage's own table lacks, and which of them a model gets.

Two lists give an official price, each under ccusage's own names and in dollars per single token: the
project's, the key `pricing_overrides` of the module's block in the dials file, which a session fills from
the public price page; and the shipped one, `model-prices.json` beside this file, which holds the newest
model of each family, and an older one while the pinned ccusage lacks it. A model gets the project's price,
else the shipped one, where a list names it or names the same family and version. Where neither does, it
gets the price of the newest listed model of its family, an estimate that is said as one. A model of a
family neither list holds gets no price.

ccusage does the arithmetic: a price reaches it as an entry of `pricingOverrides` in a configuration file
that the count writes for one window. No price here is used for a model that ccusage's own table holds."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import repo_root

from . import messages
from .model import Estimate, Kept

SHIPPED = Path(__file__).resolve().parent / "model-prices.json"  # the shipped list
DIAL = "pricing_overrides"  # the project's list, in the module's block of the dials file
ACCEPTED = "accepted"  # the diagnosis's own dial: the behaviours of a session that the project means
OWN_DIALS = (DIAL, ACCEPTED)  # the dials of the module itself, beside the two that every namespace may hold
NEEDED = (
    "inputCostPerToken",
    "outputCostPerToken",
    "cacheCreationInputTokenCost",
    "cacheReadInputTokenCost",
)
OPTIONAL = ("fastMultiplier",)
# The dearest price of the page is far below it: a larger number is a price per million tokens.
MOST_PER_TOKEN = 0.001
MOST_TIMES = 100  # a reply in fast mode costs a few times the plain price
FAST = "-fast"  # what ccusage adds to the name of a model whose reply ran in fast mode
_CLAUDE = re.compile(r"claude-([a-z]+)-(\d{1,2})(?:[-.](\d{1,2}))?(?!\d)")
_EXPONENT = re.compile(r"\d+[eE][-+]?\d+")  # `4e-6`, which YAML 1.1 reads as text


@dataclass(frozen=True, slots=True)
class Version:
    """A Claude model's family and its version, as its name gives them."""

    family: str
    number: tuple[int, int]


def version_of(name: str) -> Version | None:
    """The family and version in a model's name, whatever a provider writes around them and with or without a
    date; None for a name of another form."""
    found = _CLAUDE.search(name)
    if found is None:
        return None
    return Version(found[1], (int(found[2]), int(found[3] or 0)))


@dataclass(frozen=True, slots=True)
class Price:
    """The official price of one model: ccusage's own keys, each with its number."""

    model: str
    fields: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class Priced:
    """The price a model gets: its own, or, with `estimate`, that of the newest known model of its family."""

    price: Price
    estimate: bool


def _own(listed: Iterable[Price], name: str) -> Price | None:
    """The price that one list gives the model itself: under its name, under its plain name where the reply
    ran in fast mode, or under another name of the same family and version."""
    held = {price.model: price for price in listed}
    for wanted in (name, name.removesuffix(FAST)):
        if wanted in held:
            return held[wanted]
    version = version_of(name)
    if version is None:
        return None
    return next((price for price in held.values() if version_of(price.model) == version), None)


@dataclass(frozen=True, slots=True)
class Prices:
    """The two lists. The empty one prices nothing."""

    project: tuple[Price, ...] = ()
    shipped: tuple[Price, ...] = ()

    def of(self, name: str) -> Priced | None:
        for listed in (self.project, self.shipped):  # the whole of one list before the other
            own = _own(listed, name)
            if own is not None:
                return Priced(own, estimate=False)
        wanted = version_of(name)
        family = [
            (version.number, held)
            for held in (*self.project, *self.shipped)
            if (version := version_of(held.model)) is not None
            and wanted is not None
            and version.family == wanted.family
        ]
        if not family:
            return None
        newest = max(number for number, _ in family)
        return Priced(next(held for number, held in family if number == newest), estimate=True)


def configuration(missing: Iterable[str], prices: Prices) -> str | None:
    """The text of the configuration file that gives ccusage a price for each model of `missing`; None where
    no list has one for any of them. A price stands under the name ccusage marked and under the plain name of
    a reply in fast mode. A model with no price stands there with a price of zero: ccusage would otherwise
    give it that of a model whose name is a part of its own, and say nothing."""
    held = {name: prices.of(name) for name in missing}
    if not any(held.values()):
        return None
    overrides: dict[str, dict[str, float]] = {}
    for name, priced in held.items():
        overrides[name] = dict(priced.price.fields) if priced is not None else dict.fromkeys(NEEDED, 0.0)
    for name in held:
        overrides.setdefault(name.removesuffix(FAST), overrides[name])
    return json.dumps({"defaults": {"pricingOverrides": overrides}})


def estimates(names: Iterable[str], prices: Prices) -> tuple[Estimate, ...]:
    """Which of `names` got the price of another model of their family, and which model's."""
    found = []
    for name in sorted(names):
        held = prices.of(name)
        if held is not None and held.estimate:
            found.append(Estimate(name, held.price.model))
    return tuple(found)


def can_improve(kept: Kept, prices: Prices, version: str) -> bool:
    """Whether a kept line could get a better price now: a model with none has one, or a model with an
    estimate has its own. So could one that a ccusage of another version than `version` counted, whose own
    table may know the model. A line marked settled is never asked again."""
    if kept.settled or not (kept.unpriced or kept.estimated):
        return False
    if kept.ccusage != version:
        return True
    if any(prices.of(name) is not None for name in kept.unpriced):
        return True
    return any(
        held is not None and not held.estimate
        for held in (prices.of(estimate.model) for estimate in kept.estimated)
    )


def improves(before: Kept, after: Kept) -> bool | None:
    """Whether the second count is better in one model and worse in none; None where it is as good in each. A
    worktree whose dials file lacks a
    price that another's holds would otherwise turn an official price back into an estimate."""

    def grade(kept: Kept, name: str) -> int:
        if name in kept.unpriced:
            return 0
        return 1 if any(held.model == name for held in kept.estimated) else 2

    names = [held.model for held in before.models]
    grades = [(grade(before, name), grade(after, name)) for name in names]
    if all(new == old for old, new in grades):
        return None
    return all(new >= old for old, new in grades)


def lacking(kept: Iterable[Kept], prices: Prices) -> tuple[str, ...]:
    """The Claude models of the kept lines, each with a version in its name, that have no official price in
    either list now, sorted."""
    names = {name for line in kept for name in (*line.unpriced, *(held.model for held in line.estimated))}
    return tuple(
        sorted(
            name
            for name in names
            if version_of(name) is not None and ((held := prices.of(name)) is None or held.estimate)
        )
    )


def _number(model: str, key: str, value: object) -> float:
    if isinstance(value, str) and _EXPONENT.fullmatch(value):
        value = float(value)
    if isinstance(value, bool) or not isinstance(value, int | float) or value != value:
        raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_no_number(model, key)))
    if value < 0:
        raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_negative(model, key)))
    if key in OPTIONAL:
        if not 1 <= value <= MOST_TIMES:
            raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_no_times(model, key)))
    elif value > MOST_PER_TOKEN:
        raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_too_large(model, key, value)))
    return float(value)


def parse(listed: object) -> tuple[Price, ...]:
    """A list of prices as either file holds it; a ConfigurationFailure, J6.17, for one of another form."""
    if not isinstance(listed, Mapping):
        raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_no_mapping("")))
    found = []
    for name, entry in listed.items():
        model = str(name)
        if not isinstance(entry, Mapping):
            raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_no_mapping(model)))
        known = (*NEEDED, *OPTIONAL)
        unknown = sorted(str(key) for key in entry if key not in known)
        if unknown:
            raise ConfigurationFailure(
                messages.j6_17_bad_price(messages.detail_unknown_key(model, unknown[0], known))
            )
        absent = [key for key in NEEDED if key not in entry]
        if absent:
            raise ConfigurationFailure(messages.j6_17_bad_price(messages.detail_absent(model, absent)))
        found.append(
            Price(
                model,
                tuple((key, _number(model, key, entry[key])) for key in known if key in entry),
            )
        )
    return tuple(found)


def shipped() -> tuple[Price, ...]:
    return parse(json.loads(SHIPPED.read_text(encoding="utf-8"))["models"])


def of_project(root: Path) -> tuple[Price, ...]:
    """The project's own list; empty without a dials file, a block or the key. A ConfigurationFailure where
    the file or the list is malformed, or the block holds a key that nothing reads."""
    # Necessary here, not at the top, for a generator's act, the count, and for a session-start printer's
    # dials: the shared reader imports PyYAML, and only after the preflight does a missing one become its
    # designed message instead of a traceback.
    from constitution_layer_kit.dials import GATE_KEYS, load_dials, refuse_unknown_keys  # noqa: PLC0415

    dials = load_dials(root)
    if dials is None:
        return ()
    refuse_unknown_keys(dials.own, (*OWN_DIALS, *GATE_KEYS))  # a misspelt dial is never ignored in silence
    if DIAL not in dials.own:
        return ()
    return parse(dials.own[DIAL])


def load(directory: Path) -> tuple[Prices, ConfigurationFailure | None]:
    """Both lists, and the failure that left the project's out. A count that stops for a malformed setting
    could lose a window for good, once the platform deletes its transcript; the caller says the failure.
    Where git gives no top folder, as in a bare repository, there is no dials file to read and no failure."""
    ours = shipped()
    try:
        root = repo_root(directory) or directory
    except ConfigurationFailure:
        return Prices((), ours), None
    try:
        return Prices(of_project(root), ours), None
    except ConfigurationFailure as failure:
        return Prices((), ours), failure
