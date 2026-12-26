"""Fixtures of the prices: what a model that the pinned ccusage's own table lacks costs, and when a kept count
is made again. The clone, the transcripts and the installed ccusage are those of `test_change_cost.py`.

Every expected price is typed by hand from the public price page, https://platform.claude.com/docs/en/about-claude/pricing,
in dollars per million tokens, as the page gives it on 2026-12-26."""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Mapping, Sequence

import pytest
from change_cost_gate import counter as counters
from change_cost_gate import counting, logs, prices
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.testing.acceptance import item
from test_change_cost import (
    COUNTS_OF_ONE,
    S1,
    S2,
    SONNET,
    Clone,
    ccusage_of,
    closing,
    counted_line,
    git_in,
    kept_line,
    line_of,
    payload,
    run_report,
    stamp,
    start_hook,
    tool_folder,
)

PAGE = "https://platform.claude.com/docs/en/about-claude/pricing"
# input, output, cache write for an hour, cache read: dollars per million tokens
ON_THE_PAGE = {
    "claude-opus-5-6": (4.0, 20.0, 8.0, 0.20),
    "claude-sonnet-5-6": (2.0, 10.0, 4.0, 0.10),
    "claude-fable-5-2": (8.0, 40.0, 16.0, 0.20),
}
TOKENS = (1000, 200, 3000, 40000)  # of each reply below: input, output, cache write, cache read
A, B, C = "a" * 40, "b" * 40, "c" * 40
NEW = "claude-opus-9-1"  # a model no list names, of a family the shipped list holds
NEW_FAMILY = "claude-novel-1"  # a model of a family no list holds


def cost_at(rates: Sequence[float]) -> float:
    return sum(count * rate for count, rate in zip(TOKENS, rates, strict=True)) / 1_000_000


def reply(model: str, number: int, seconds: float, fast: bool = False) -> str:
    usage: dict[str, object] = {
        "input_tokens": TOKENS[0],
        "output_tokens": TOKENS[1],
        "cache_creation_input_tokens": TOKENS[2],
        "cache_read_input_tokens": TOKENS[3],
        "cache_creation": {"ephemeral_1h_input_tokens": TOKENS[2], "ephemeral_5m_input_tokens": 0},
    }
    if fast:
        usage["speed"] = "fast"
    return line_of(
        {
            "type": "assistant",
            "timestamp": stamp(seconds),
            "sessionId": S1,
            "requestId": f"req_{number}",
            "message": {"id": f"msg_{number}", "role": "assistant", "model": model, "usage": usage},
        }
    )


def session_of(clone: Clone, replies: Sequence[tuple[str, bool]], sha: str = A) -> None:
    """The session S1 with one commit, after one reply of each model given, each fast or not. The fixture's
    agents are taken out: their replies have a cost of their own."""
    shutil.rmtree(clone.projects / S1)
    clone.transcript(S1).write_text(
        "".join(reply(model, number, 1 + number, fast) for number, (model, fast) in enumerate(replies)),
        encoding="utf-8",
    )
    clone.append_record(S1, 60)
    clone.start(S1, 0)
    clone.commit(sha, 50, S1)


def one(clone: Clone, *models: str) -> dict[str, object]:
    """The kept line of a session that replied once with each of `models`."""
    session_of(clone, [(model, False) for model in models])
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 0, 0, 0)), done.stderr
    return clone.kept()[-1]


def dollars(line: Mapping[str, object]) -> float:
    return round(float(str(line["cost"])), 6)


def dials(clone: Clone, text: str) -> None:
    (clone.root / "constitution.yaml").write_text("module_prefix: const-\n" + text, encoding="utf-8")


def saved(model: str, rates: Sequence[float], more: str = "") -> str:
    """The project's price of `model`, from the page's four numbers with the cache write of five minutes."""
    keys = (
        "inputCostPerToken",
        "outputCostPerToken",
        "cacheCreationInputTokenCost",
        "cacheReadInputTokenCost",
    )
    lines = "".join(f"      {key}: {rate / 1_000_000:.10f}\n" for key, rate in zip(keys, rates, strict=True))
    return f"const-change-cost:\n  pricing_overrides:\n    {model}:\n{lines}{more}"


OWN = (3.0, 11.0, 5.0, 0.7)  # a price of the project's own, unlike every price of the page
OWN_HOUR = (3.0, 11.0, 6.0, 0.7)  # the same with the hour's cache write: ccusage takes twice the input price


@item(
    59,
    "a commit of each of the three models the table lacks has the price page's cost, and no model unpriced",
)
def test_shipped_prices(clone: Clone) -> None:
    session_of(clone, [(model, False) for model in ON_THE_PAGE])
    done = clone.count("--all")
    assert (done.code, done.stderr) == (0, ""), done.stderr
    line = clone.kept()[0]
    assert dollars(line) == round(sum(cost_at(rates) for rates in ON_THE_PAGE.values()), 6)
    assert (line["unpriced"], "estimated" in line) == ([], False)
    assert line["models"] == {model: sum(TOKENS) for model in ON_THE_PAGE}
    shown = run_report(clone).stdout.splitlines()[1]
    assert "at least" not in shown and "about" not in shown and shown.endswith("unpriced: none"), shown
    # each model alone, so that no error in one hides behind another
    for number, (model, rates) in enumerate(ON_THE_PAGE.items()):
        path = clone.tmp / f"alone-{number}" / "projects" / "p"
        path.mkdir(parents=True)
        (path / f"{S1}.jsonl").write_text(reply(model, 1, 1), encoding="utf-8")
        shipped = prices.Prices((), prices.shipped())
        counted = counters.count(ccusage_of(clone.data), path.parent.parent, S1, shipped)
        assert round(counted.report.total_cost, 6) == round(cost_at(rates), 6), model
        assert (counted.unpriced, counted.estimated) == ((), ())
    # every number of the shipped list, as the page gives it: input, output, the write of five minutes, the
    # read, all per million tokens, and how many times the price a fast reply costs
    listed = {
        held.model: [
            round(number * (1 if key == "fastMultiplier" else 1_000_000), 6) for key, number in held.fields
        ]
        for held in prices.shipped()
    }
    assert listed == {
        "claude-fable-5-2": [8, 40, 10, 0.2, 2],
        "claude-mythos-5-2": [8, 40, 10, 0.2, 2],
        "claude-opus-5-6": [4, 20, 5, 0.2, 2],
        "claude-sonnet-5-6": [2, 10, 2.5, 0.1],
        "claude-haiku-5-5": [0.1, 0.5, 0.125, 0.01],
    }
    # the shipped list names its page, and holds one newest model for each family it knows
    text = json.loads(prices.SHIPPED.read_text(encoding="utf-8"))
    assert text["source"] == PAGE
    families = [found.family for name in text["models"] if (found := prices.version_of(name)) is not None]
    assert sorted(families) == ["fable", "haiku", "mythos", "opus", "sonnet"]


@item(60, "a newer model of a known family is counted at the newest known one's price, said as an estimate")
def test_family_estimate(clone: Clone) -> None:
    line = one(clone, NEW)
    assert dollars(line) == round(cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)
    assert (line["unpriced"], line["estimated"]) == ([NEW], {NEW: "claude-opus-5-6"})
    shown = run_report(clone).stdout.splitlines()[1]
    assert "; about $0.04 at list price;" in shown, shown
    assert shown.endswith(f"unpriced: {NEW} at the price of claude-opus-5-6"), shown
    # a family nobody knows has no price: a lower bound, as before; beside an estimate it is both
    clone.commit(B, 70, S1)
    clone.transcript(S1).write_text(
        clone.transcript(S1).read_text(encoding="utf-8")
        + reply(NEW, 8, 65)
        + reply(NEW_FAMILY, 9, 66)
        + reply(NEW_FAMILY, 10, 72),
        encoding="utf-8",
    )
    clone.commit(C, 75, S1)
    clone.append_record(S1, 80)
    assert clone.count("--all").code == 0
    both, alone = clone.kept()[1:]
    assert (both["unpriced"], both["estimated"]) == ([NEW_FAMILY, NEW], {NEW: "claude-opus-5-6"})
    assert (alone["unpriced"], "estimated" in alone, dollars(alone)) == ([NEW_FAMILY], False, 0)
    lines = run_report(clone).stdout.splitlines()
    assert "; at least about $0.04 at list price;" in lines[2], lines[2]
    assert "; at least $0.00 at list price;" in lines[3], lines[3]
    assert lines[2].endswith(f"unpriced: {NEW_FAMILY}, {NEW} at the price of claude-opus-5-6"), lines[2]


@item(
    68, "the total, the trailers and the pull request's block name each estimate, by the last part of a name"
)
def test_estimates_shared(clone: Clone) -> None:
    git_in(clone.root, "commit", "--allow-empty", "-m", "base", session=None)
    git_in(clone.root, "tag", "base", session=None)
    figures: dict[str, object] = {**COUNTS_OF_ONE, "models": {f"some/{NEW}": 6000}, "cost": 1.5}
    for name, estimated in (("one", "claude-opus-5-6"), ("two", "claude-opus-5-7")):
        git_in(clone.root, "commit", "--allow-empty", "-m", name, session=None)
        sha = git_in(clone.root, "rev-parse", "HEAD", session=None)
        line = kept_line(sha, S1, {**figures, "unpriced": [f"some/{NEW}"]})
        clone.append_line("counts.jsonl", {**line, "estimated": {f"some/{NEW}": estimated}})
    total = run_report(clone, "base..HEAD").stdout.splitlines()[-1]
    each = [f"{NEW} at the price of claude-opus-5-{number}" for number in (6, 7)]
    assert "; about $3.00 at list price;" in total, total
    assert total.endswith(f"unpriced: some/{each[0]}, some/{each[1]}"), total
    trailers = run_report(clone, "--trailer", "base..HEAD").stdout.splitlines()
    assert ["; about $" in held for held in trailers] == [True] * 3, trailers
    assert [held.partition("unpriced: ")[2] for held in trailers] == [*each, ", ".join(each)]
    block = run_report(clone, "--pr", "base..HEAD", path=tool_folder(clone.tmp / "tools")).stdout.splitlines()
    rows = [held for held in block if held.startswith("| `") or held.startswith("| total")]
    assert [held.split(" | ")[6] for held in rows] == ["about $1.50", "about $1.50", "about $3.00"], rows
    assert [held.split(" | ")[-1].removesuffix(" |") for held in rows] == [*each, ", ".join(each)]


@item(
    61,
    "a model's family and version are read from its name in every form, and the newest of a family is taken",
)
def test_names_and_families() -> None:
    forms = {
        "claude-opus-5-7": ("opus", (5, 7)),
        "claude-opus-5-7[1m]": ("opus", (5, 7)),
        "claude-opus-5-7-20270131": ("opus", (5, 7)),
        "claude-opus-6-20270131": ("opus", (6, 0)),
        "claude-opus-6": ("opus", (6, 0)),
        "us.anthropic.claude-opus-5-7-v1:0": ("opus", (5, 7)),
        "anthropic/claude-sonnet-5-10": ("sonnet", (5, 10)),
        "claude-opus-5@20270131": ("opus", (5, 0)),
    }
    for name, (family, number) in forms.items():
        assert prices.version_of(name) == prices.Version(family, number), name
    for name in ("claude-3-5-sonnet-20241022", "gpt-9", "claude", "opus-5-7", ""):
        assert prices.version_of(name) is None, name

    def price(name: str) -> prices.Price:
        return prices.Price(name, (("inputCostPerToken", 1e-6),))

    listed = tuple(price(name) for name in ("claude-opus-5-9", "claude-opus-5-10", "claude-opus-5-2"))
    known = prices.Prices((), listed)
    assert known.of("claude-opus-5-11") == prices.Priced(price("claude-opus-5-10"), estimate=True)
    # the same version under a provider's name or with a date is the model itself, never an estimate
    assert known.of("us.anthropic.claude-opus-5-9-v1:0") == prices.Priced(price("claude-opus-5-9"), False)
    assert known.of("claude-sonnet-5-9") is None
    assert prices.Prices().of("claude-opus-5-9") is None
    # a name of no known form gets a price only where a list holds that very name
    assert prices.Prices((price("my-model"),)).of("my-model") == prices.Priced(price("my-model"), False)
    assert prices.Prices((price("my-model"),)).of("my-model-2") is None


@item(62, "a reply in fast mode gets the fast price, and one of an unpriced model is named, not passed over")
def test_fast_mode(clone: Clone) -> None:
    """ccusage marks a fast reply's model under the name with `-fast`, which no entry of its report carries.
    A line that took the names as they came showed a cost that was short with nothing said."""
    session_of(clone, [("claude-opus-5-6", True), (NEW_FAMILY, True)])
    assert clone.count("--all").code == 0
    line = clone.kept()[0]
    assert dollars(line) == round(2 * cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)
    assert (line["unpriced"], "estimated" in line) == ([NEW_FAMILY], False)
    # a name of no known form is looked up, and handed to ccusage, by its plain name
    mine = prices.Price("my-model", (("inputCostPerToken", 1e-6),))
    text = prices.configuration(["my-model-fast"], prices.Prices((mine,)))
    assert text is not None
    each = {"inputCostPerToken": 1e-6}
    assert json.loads(text) == {"defaults": {"pricingOverrides": {"my-model": each, "my-model-fast": each}}}


@item(
    63, "the project's price is taken before the shipped one, and never for a model ccusage's own table holds"
)
def test_project_prices(clone: Clone) -> None:
    dials(clone, saved(NEW, OWN))
    line = one(clone, NEW)
    assert (dollars(line), line["unpriced"]) == (round(cost_at(OWN_HOUR), 6), [])
    known = prices.Prices(prices.of_project(clone.root), prices.shipped())
    newer = known.of("claude-opus-9-2")  # the project's newer model is the newest known of its family
    assert newer is not None and (newer.price.model, newer.estimate) == (NEW, True)
    # over the shipped price of a model both lists name
    dials(clone, saved("claude-opus-5-6", OWN))
    both = prices.Prices(prices.of_project(clone.root), prices.shipped()).of("claude-opus-5-6")
    assert both is not None and dict(both.price.fields)["outputCostPerToken"] == 0.000011
    # a model of ccusage's own table keeps the table's price beside a model that needs a list
    dials(clone, saved(SONNET, OWN))
    clone.commit(B, 70, S1)
    with clone.transcript(S1).open("a", encoding="utf-8") as handle:
        handle.write(reply(SONNET, 8, 65) + reply("claude-opus-5-6", 9, 66))
    clone.append_record(S1, 80)
    assert clone.count("--all").code == 0
    table = cost_at((3.0, 15.0, 6.0, 0.30))
    assert dollars(clone.kept()[1]) == round(table + cost_at(ON_THE_PAGE["claude-opus-5-6"]), 6)


FIX = (
    " — fix: write each model with its prices in dollars per single token, the number of the price page"
    f" ({PAGE}) divided by 1,000,000; the skill const-change-cost:share-costs shows the form"
)
WITHOUT = "BROKEN: the count ran without the project's own prices — its line COUNTED says what was counted"
KEYS = (
    "inputCostPerToken, outputCostPerToken, cacheCreationInputTokenCost, cacheReadInputTokenCost,"
    " fastMultiplier"
)


@item(
    64,
    "a price that cannot be read: J6.17 or the shared line, exit 1, and the commits are counted all the same",
)
def test_unreadable_prices(clone: Clone) -> None:
    block = "const-change-cost:\n  pricing_overrides:"
    good = saved(NEW, OWN)
    cases = {
        f"{block} 5\n": "it holds no models",
        f"{block}\n    {NEW}: 5\n": f"{NEW} holds no keys",
        good + "      input: 4\n": f"{NEW} holds the key input, and a price takes {KEYS}",
        good.replace("      outputCostPerToken: 0.0000110000\n", ""): f"{NEW} lacks outputCostPerToken",
        good.replace("0.0000110000", "eleven"): f"outputCostPerToken of {NEW} is no number",
        good.replace("0.0000110000", "true"): f"outputCostPerToken of {NEW} is no number",
        good.replace("0.0000110000", ".nan"): f"outputCostPerToken of {NEW} is no number",
        good
        + "      fastMultiplier: 0\n": f"fastMultiplier of {NEW} says how many times the plain price a fast"
        " reply costs, 1 to 100",
        good
        + f"      fastMultiplier: 1{'0' * 400}\n": f"fastMultiplier of {NEW} says how many times the plain"
        " price a fast reply costs, 1 to 100",
        good.replace(
            "0.0000110000", "1" + "0" * 400
        ): f"outputCostPerToken of {NEW} is {'1'.ljust(80, '0')}… [401 characters], too"
        " large for one token: the price page gives dollars per million tokens",
        good.replace("0.0000110000", "-0.1"): f"outputCostPerToken of {NEW} is below zero",
        good.replace("0.0000110000", "11"): f"outputCostPerToken of {NEW} is 11, too large for one token: the"
        " price page gives dollars per million tokens",
    }
    for text, detail in cases.items():
        dials(clone, text)
        with pytest.raises(ConfigurationFailure) as raised:
            prices.of_project(clone.root)
        head = f"BROKEN: const-change-cost.pricing_overrides in constitution.yaml cannot be read: {detail}"
        assert raised.value.broken.render() == head + FIX
    # the pass counts without them, at the estimate, says so, and exits 1
    session_of(clone, [(NEW, False)])
    done = clone.count("--all")
    assert (done.code, closing(done)) == (1, counted_line(1, 0, 0, 0)), done.stderr
    assert done.stderr.splitlines() == [head + FIX, WITHOUT]
    assert clone.kept()[0]["estimated"] == {NEW: "claude-opus-5-6"}
    # a file that is no YAML is the shared line's, and the pass counts too
    (clone.root / "constitution.yaml").write_text("a: [\n", encoding="utf-8")
    broken = clone.count("--all")
    assert (broken.code, closing(broken)) == (1, counted_line(0, 1, 0, 0))
    assert broken.stderr.splitlines()[0].startswith("BROKEN: constitution.yaml"), broken.stderr
    assert broken.stderr.splitlines()[1] == WITHOUT
    # the forms a number may take: `4e-6`, which YAML 1.1 reads as text, a whole 0, and the fast multiplier
    dials(
        clone,
        good.replace("0.0000110000", "11e-6").replace("0.0000007000", "0") + "      fastMultiplier: 2\n",
    )
    fields = dict(prices.of_project(clone.root)[0].fields)
    assert (fields["outputCostPerToken"], fields["cacheReadInputTokenCost"]) == (11e-6, 0)
    assert fields["fastMultiplier"] == 2
    for text in ("", "const-change-cost:\n  severity: warn\n"):  # no block, and a block without the key
        dials(clone, text)
        assert prices.of_project(clone.root) == ()


@item(69, "a model with no price never takes that of a model whose name is a part of its own")
def test_names_in_part(clone: Clone) -> None:
    """ccusage matches a saved price by a part of the model's name, and then marks nothing as unpriced."""
    dials(clone, saved("my-llm", OWN))
    line = one(clone, "my-llm", "my-llm-large", "llm")
    assert (dollars(line), line["unpriced"]) == (round(cost_at(OWN_HOUR), 6), ["llm", "my-llm-large"])


def as_before(line: Mapping[str, object]) -> dict[str, object]:
    """A kept line as a release without prices of its own wrote it: the model unpriced, the cost 0."""
    old = {key: value for key, value in line.items() if key != "estimated"}
    models = line["models"]
    assert isinstance(models, dict)
    return {**old, "cost": 0, "unpriced": sorted(models)}


AGAIN = (
    "note: 1 commit(s) counted before were counted again: a model that had no official price has a better one"
    " now"
)


@item(
    65,
    "a kept count is made again only at a better price: with the same tokens, and never at a worse price",
)
def test_counted_again(clone: Clone) -> None:
    counts = clone.folder / "counts.jsonl"
    first = as_before(one(clone, NEW))
    counts.write_text(line_of(first), encoding="utf-8")
    # an earlier release's line, with no price: now the estimate
    done = clone.count("--all")
    assert done.stdout.splitlines() == [AGAIN, counted_line(0, 1, 0, 0)], done.stderr
    assert [line.get("estimated") for line in clone.kept()] == [None, {NEW: "claude-opus-5-6"}]
    # nothing better is known: nothing is made again
    before = counts.read_bytes()
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]
    assert counts.read_bytes() == before
    # the project saves the price: the last line stands for the commit, in the report too
    dials(clone, saved(NEW, OWN))
    assert clone.count("--session", env={"CLAUDE_CODE_SESSION_ID": S2}).stdout.splitlines()[0] != AGAIN
    own = clone.count("--session", env={"CLAUDE_CODE_SESSION_ID": S1})
    assert own.stdout.splitlines() == [AGAIN, counted_line(0, 1, 0, 0)], own.stderr
    last = clone.kept()[-1]
    assert (len(clone.kept()), last["unpriced"], dollars(last)) == (3, [], round(cost_at(OWN_HOUR), 6))
    assert {**last, "counted_ms": 0, "cost": 0} == {**first, "counted_ms": 0, "unpriced": []}
    shown = run_report(clone).stdout.splitlines()
    assert len(shown) == 2 and "; $0.05 at list price;" in shown[1], shown
    # with no ccusage to be had, a kept commit is no commit that waits
    for found in (None, lambda: None):
        tally = counting.Tally()
        old = {A: logs.parse_kept(first)}
        starts, commits = logs.read_starts(clone.folder)[0], logs.read_commits(clone.folder)[0]
        known = prices.Prices((), prices.shipped())
        counting.count_session(S1, commits, starts, old, found, clone.folder, tally, known)
        assert (tally.before, tally.not_counted, tally.again) == (1, [], 0)
    # another worktree without that price takes nothing back
    dials(clone, "")
    before = counts.read_bytes()
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]
    assert counts.read_bytes() == before


@item(
    70,
    "a session with no start line that can be read: its kept counts stay, and every other commit is counted",
)
def test_no_start_left(clone: Clone) -> None:
    old = as_before(one(clone, NEW))
    (clone.folder / "counts.jsonl").write_text(line_of(old), encoding="utf-8")
    (clone.folder / "starts.jsonl").write_text("torn\n", encoding="utf-8")
    clone.start(S2, 0)
    clone.commit(B, 13, S2)
    clone.append_record(S2, 60)
    done = clone.count("--all")
    assert (done.code, closing(done)) == (0, counted_line(1, 1, 0, 0)), done.stderr
    assert [held["sha"] for held in clone.kept()] == [A, B] and clone.kept()[0] == old


@item(71, "a line of another ccusage version with an estimate is counted once more, and then not again")
def test_another_version(clone: Clone) -> None:
    line = {**one(clone, NEW), "ccusage": "20.0.47"}
    counts = clone.folder / "counts.jsonl"
    counts.write_text(line_of(line), encoding="utf-8")
    assert clone.count("--all").stdout.splitlines() == [counted_line(0, 1, 0, 0)]  # no better: no J5.5
    assert [held["ccusage"] for held in clone.kept()] == ["20.0.47", "20.0.48"]
    before = counts.read_bytes()
    assert clone.count("--all").code == 0
    assert counts.read_bytes() == before
    # a line with an official price for each model is not asked again, whatever version counted it
    priced = {key: value for key, value in line.items() if key != "estimated"}
    counts.write_text(line_of({**priced, "unpriced": []}), encoding="utf-8")
    assert clone.count("--all").code == 0
    assert len(clone.kept()) == 1


@item(
    66,
    "a count that cannot be made again stays: other tokens settle it, a transcript that is gone leaves it",
)
def test_not_counted_again(clone: Clone) -> None:
    counts = clone.folder / "counts.jsonl"
    line = one(clone, NEW, "claude-opus-5-6")
    old = as_before(line)
    # the transcripts hold other replies now: the first figures stand, settled, and no pass tries again
    counts.write_text(line_of({**old, "replies": 3}), encoding="utf-8")
    done = clone.count("--all")
    assert done.stdout.splitlines() == [counted_line(0, 1, 0, 0)], done.stderr
    assert clone.kept()[-1] == {**old, "replies": 3, "settled": True}
    before = counts.read_bytes()
    assert clone.count("--all").code == 0
    assert counts.read_bytes() == before
    # better in one model and worse in the other, as in a worktree that lacks a price: not kept
    kept = logs.parse_kept({**old, "unpriced": [NEW]})
    worse = logs.parse_kept({**old, "estimated": {NEW: "x", "claude-opus-5-6": "x"}})
    assert not prices.improves(kept, worse)
    assert prices.improves(kept, logs.parse_kept({**old, "unpriced": [NEW], "estimated": {NEW: "x"}}))
    assert prices.improves(kept, kept) is None
    # the transcript is gone: the line stays, and the commit is not named as one without a count
    counts.write_text(line_of(old), encoding="utf-8")
    clone.transcript(S1).unlink()
    gone = clone.count("--all")
    assert (gone.code, gone.stdout.splitlines()) == (0, [counted_line(0, 1, 0, 0)]), gone.stderr
    assert clone.kept() == [old]
    # an estimate that is no text is a line that cannot be read
    counts.write_text(line_of({**old, "estimated": {NEW: 1}}), encoding="utf-8")
    noted = clone.count("--all").stdout.splitlines()[0]
    assert noted.endswith("counts.jsonl line 1: the field estimated is missing or has the wrong type"), noted


def j20(names: str) -> str:
    return (
        f"const-change-cost (advisory): commits of this clone used {names}, and the project knows no official"
        " price of it, so their cost is an estimate or falls short. Before you share a cost, load the skill"
        " const-change-cost:share-costs and do its step 7: read the price on the official page and save it in"
        " constitution.yaml."
    )


@item(67, "the start line J20 names each counted Claude model with no official price, until one is known")
def test_start_line(clone: Clone) -> None:
    def said() -> list[str]:
        done = start_hook(clone, payload(S1, clone.root))
        assert (done.code, done.stderr) == (0, ""), done.stderr
        return [line for line in done.stdout.splitlines() if "official price" in line]

    assert said() == []  # nothing counted yet
    figures = {
        "input": 1,
        "output": 0,
        "cache_write": 0,
        "cache_read": 0,
        "total": 1,
        "cost": 0,
        "replies": 1,
        "models": {},
        "compactions": 0,
    }

    def counted(sha: str, unpriced: list[str], **more: object) -> None:
        clone.append_line("counts.jsonl", {**kept_line(sha, S1, {**figures, "unpriced": unpriced}), **more})

    counted(A, ["a-local-model", "claude-opus-5-6"])  # no Claude model, and one whose price is shipped
    assert said() == []
    counted(B, [NEW], estimated={NEW: "claude-opus-5-6"})
    counted(C, [NEW_FAMILY])
    assert said() == [j20(f"{NEW_FAMILY}, {NEW}")]
    assert len(j20("")) == 309  # the size the module's document states
    dials(clone, saved(NEW, OWN))
    assert said() == [j20(NEW_FAMILY)]
    # a setting that cannot be read is said to the session, and the start is logged all the same
    dials(clone, saved(NEW, OWN).replace("0.0000110000", "11"))
    logged = len(logs.read_starts(clone.folder)[0])
    assert start_hook(clone, payload(S1, clone.root)).stdout.splitlines()[-1] == (
        "const-change-cost (advisory): no commit is counted at the project's own prices —"
        " const-change-cost.pricing_overrides in constitution.yaml cannot be read: outputCostPerToken of"
        f" {NEW} is 11, too large for one token: the price page gives dollars per million tokens. Tell the"
        f" person before a cost is shared. The fix: {FIX.removeprefix(' — fix: ')}."
    )
    assert len(logs.read_starts(clone.folder)[0]) == logged + 1
    # counts nobody may read never turn a logged start into one said to be lost
    dials(clone, "")
    if os.geteuid() != 0:  # as root a mode bit denies nothing
        (clone.folder / "counts.jsonl").chmod(0)
        assert said() == []
        assert len(logs.read_starts(clone.folder)[0]) == logged + 2
