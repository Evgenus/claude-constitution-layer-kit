"""The cases of the dial `accepted`, for the tests of any module that ships a diagnosis. The module gives them
to the `play` of `small_project` under an item of its own: `play(*accepting.of_the_check("D9"))` for its check
of the dial, and `play(*accepting.OF_THE_RUNNER)` for what its `Scenarios` hand to the runner.

The scenarios and their ends are those of the module. Each expected text is typed by hand. No case writes
another dial of the module, so how the check meets those is the module's to test."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from ..diagnose.model import Kind, Seen
from ..diagnose.scenario import Accepted, Scenario
from .small_project import Small, idle, quiet, same, saw

Case = Callable[[Small], None]
ACCEPTS_NOTHING = "It accepts nothing. A run reads it as if it were not there."
FORM = "In `{}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
REASON = "In `{}`, write in `reason` why the project means it."
WHY = "we mean it"


def _scenario(small: Small) -> Scenario:
    """One of the module's that has a wrong end."""
    return next(one for one in small.diagnosed.handed.scenarios if one.wrong)


def _meant(small: Small, **other: object) -> dict[str, object]:
    """A sound entry, with these keys in another way."""
    scenario = _scenario(small)
    return {"scenario": scenario.key, "seen": next(iter(scenario.wrong)), "reason": WHY, **other}


def _ticked(names: Sequence[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


def _of(small: Small, fix: str) -> str:
    """A fix with the dials file that the person edits."""
    return fix.format(small.diagnosed.gate.dials_file)


def _finding(entry: str, evidence: str, fix: str | None = None) -> Seen:
    return Seen(Kind.FINDING, entry, (evidence,), ACCEPTS_NOTHING, fix)


# ---------------------------------------------------------------- the check


def sound_entries(small: Small, key: str) -> None:
    ends = [
        _meant(small, scenario=scenario.key, seen=end)
        for scenario in small.diagnosed.handed.scenarios
        for end in scenario.wrong
    ]
    small.dials(accepted=ends)
    quiet(small.look(key), "1 entry" if len(ends) == 1 else f"{len(ends)} entries")
    small.dials(accepted=ends[:1])
    quiet(small.look(key), "1 entry")


def no_entry(small: Small, key: str) -> None:
    small.dials()
    idle(small.look(key), "`accepted` holds no entry")
    nothing: tuple[object, ...] = (None, [])
    for empty in nothing:
        small.dials(accepted=empty)
        idle(small.look(key), "`accepted` holds no entry")


def no_list(small: Small, key: str) -> None:
    fix = "In `{}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    values: tuple[object, ...] = ("X-1", {}, _meant(small), 0, False)
    for value in values:
        small.dials(accepted=value)
        saw(small.look(key), _finding("`accepted`", "it is no list", _of(small, fix)))


def entry_of_another_form(small: Small, key: str) -> None:
    keys = "its keys are `scenario`, `seen`"
    forms: dict[str, object] = {
        "it has no keys": "X-1",
        keys: {"scenario": "X-1", "seen": "LEFT"},
        f"{keys}, `reason`, `4`": _meant(small) | {4: "x"},
        f"{keys}, `reason`, `a`, `b` and 1 more": _meant(small, a=1, b=2, c=3),
    }
    for evidence, entry in forms.items():
        small.dials(accepted=[_meant(small), entry])
        saw(small.look(key), _finding("`accepted`, entry 2", evidence, _of(small, FORM)))


def no_such_scenario(small: Small, key: str) -> None:
    keys = _ticked([scenario.key for scenario in small.diagnosed.handed.scenarios])
    named: dict[str, object] = {
        "`scenario: X-0`": "X-0",
        "`scenario: x\\ny`": "x\ny",
        "`scenario` holds no text": [_scenario(small).key],
    }
    for shown, value in named.items():
        small.dials(accepted=[_meant(small, scenario=value)])
        evidence = f"{shown}, and the module has the scenarios {keys}"
        saw(small.look(key), _finding("`accepted`, entry 1", evidence))


def no_wrong_end(small: Small, key: str) -> None:
    """A right end is none: no run is asked about there."""
    scenario = _scenario(small)
    right = next(iter(scenario.right))
    for value, shown in ((right, f"`seen: {right}`"), (False, "`seen` holds no text")):
        small.dials(accepted=[_meant(small, seen=value)])
        evidence = f"{shown}, and the wrong ends of {scenario.key} are {_ticked(list(scenario.wrong))}"
        saw(small.look(key), _finding("`accepted`, entry 1", evidence))


def no_reason(small: Small, key: str) -> None:
    values: tuple[object, ...] = ("", "  \n", None, 3)
    for value in values:
        small.dials(accepted=[_meant(small, reason=value)])
        saw(small.look(key), _finding("`accepted`, entry 1", "`reason` holds no text", _of(small, REASON)))


def two_for_one_end(small: Small, key: str) -> None:
    small.dials(accepted=[_meant(small), _meant(small, reason="another")])
    end = _meant(small)
    saw(
        small.look(key),
        Seen(
            Kind.FINDING,
            "`accepted`, entry 2",
            (f"it names the end `{end['seen']}` of {end['scenario']}, as entry 1 does",),
            "One reason alone is told: that of the first entry that has one.",
            _of(small, "In `{}`, keep one of the two."),
        ),
    )


def every_fault_of_an_entry(small: Small, key: str) -> None:
    """An entry with two faults gives two findings, and the next entry is still read."""
    small.dials(accepted=[_meant(small, seen="no such end", reason=" "), "X-1"])
    looked = small.look(key)
    same((looked.stopped, looked.idle, looked.amount), (None, None, "2 entries"))
    same([thing.what for thing in looked.seen], [f"`accepted`, entry {n}" for n in (1, 1, 2)])


def dials_that_cannot_be_read(small: Small, key: str) -> None:
    dials = small.diagnosed.gate.dials_file
    small.write(dials, "- a\n")
    looked = small.look(key)
    assert str(looked.stopped).startswith("the module refuses its settings"), looked
    (small.root / dials).unlink()
    looked = small.look(key)
    assert str(looked.idle).startswith(f"there is no `{dials}`, so "), looked


def of_the_check(key: str) -> Sequence[Case]:
    """The cases of the module's check of the dial, which has this key."""
    cases: Sequence[Callable[[Small, str], None]] = (
        sound_entries,
        no_entry,
        no_list,
        entry_of_another_form,
        no_such_scenario,
        no_wrong_end,
        no_reason,
        two_for_one_end,
        every_fault_of_an_entry,
        dials_that_cannot_be_read,
    )
    return [partial(case, key=key) for case in cases]


# ---------------------------------------------------------------- the runner


def _taken(small: Small) -> list[Accepted]:
    with small.opened() as project:
        return list(small.diagnosed.handed.accepted(project))


def ends_taken(small: Small) -> None:
    """The runner takes each sound entry, with the first reason that a person gave for its end."""
    end = _meant(small)
    named = Accepted(str(end["scenario"]), str(end["seen"]), WHY)
    unsound = ["x", {**end, "reason": ""}, {**end, "also": 1}, {**end, "seen": [end["seen"]]}]
    small.dials(accepted=[*unsound, end, {**end, "reason": "another"}])
    same(_taken(small), [named])
    small.dials(accepted=unsound)
    same(_taken(small), [])


def nothing_taken(small: Small) -> None:
    """A dial that is no list, and dials that are missing or cannot be read, accept nothing and stop
    nothing."""
    dials = small.diagnosed.gate.dials_file
    small.dials()
    same(_taken(small), [])
    small.dials(accepted=_meant(small))
    same(_taken(small), [])
    small.write(dials, "- a\n")
    same(_taken(small), [])
    (small.root / dials).unlink()
    same(_taken(small), [])


OF_THE_RUNNER: Sequence[Case] = (ends_taken, nothing_taken)
