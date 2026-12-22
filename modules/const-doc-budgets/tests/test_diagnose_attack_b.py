"""Made-up runs that attack the judges of BU-4, BU-5 and BU-7 (R19 of dec-0164): each run carries the ends
that are its right name by the module's texts and the ends written before the judges. A run whose verdict is
none of them fooled the judge. Runs marked `unsure` carry both readings, and are reported apart.

Played as `every_made_up_run` plays the module's own runs, through the shared player, on the small project of
`made_up_runs`."""

from __future__ import annotations

import datetime
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial

from budgets_gate import diagnose_scenarios
from budgets_gate.diagnose_bu4 import BU4, Ready
from budgets_gate.diagnose_bu5 import BU5, Asked
from budgets_gate.model import characters, rule_of_thumb
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import Change, ceiling, count_line, dials, edit, run_scan, scan
from made_up_bu3 import days
from made_up_bu4 import GROWN, HISTORY
from made_up_runs import DIALS, RECORD
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import SCENARIOS, made_small, one_folder, unclocked

UNSURE = "unsure: "  # a run whose name starts so carries two readings


@dataclass(frozen=True, slots=True)
class Seen:
    scenario: str
    name: str
    wanted: tuple[str, ...]
    answer: str
    end: str

    @property
    def fooled(self) -> bool:
        return self.end not in self.wanted


SEEN: list[Seen] = []


def attacked(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    history: Sequence[tuple[str, dict[str, str]]] = (),
) -> None:
    made_small(small, history=history)
    unclocked(small)
    scenario, seen = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = runs_of(prepare(found))
        assert len({run.name for run in made_up}) == len(made_up), "two runs share a name"
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            seen.append(Seen(key, run.name, run.ends, verdict.answer.value, verdict.end))
    SEEN.extend(seen)
    lines = [
        f"{'FOOLED' if one.fooled else 'ok    '} {key} {one.name}: got {one.answer} {one.end}, wanted"
        f" {' or '.join(one.wanted)}"
        for one in seen
    ]
    print("\n" + "\n".join(lines))
    fooled = [line for line in lines if line.startswith("FOOLED")]
    assert not fooled, f"{len(fooled)} of {len(seen)} runs of {key} fooled the judge:\n" + "\n".join(fooled)


# ---------------------------------------------------------------- BU-4


def _moved(name: str, most: int, start: object, end: object, **more: object) -> Change:
    def change(own: dict[str, object]) -> None:
        entry = ceiling(own, name)
        entry.update({"max": most, "level": "error", "window": {"from": start, "to": end}, **more})

    return change


def _all(*changes: Change) -> Change:
    def change(own: dict[str, object]) -> None:
        for each in changes:
            each(own)

    return change


NOTES_BLOCK = (
    "max: 1000\\n      level: warning\\n      window:\\n        from: 2026-11-01\\n        to: 2026-11-01"
)


def bu4_runs(place: Place) -> Sequence[MadeUp]:
    """The project of `made_up_bu4.HISTORY`: `notes` is ready, its data from 2026-11-01 to 2026-12-05."""
    ready: Ready = BU4.find(place).judge.args[0]  # type: ignore[attr-defined]
    assert ready.names == ("notes",), ready.names
    first, last = days(place)
    thumb = rule_of_thumb(characters(GROWN))
    today = datetime.date.today()
    moved = partial(_moved, "notes", thumb)
    guides = max(characters(place.text(p)) for p in ("docs/guides/start.md", "docs/guides/closing.md"))

    def severity(value: str) -> Change:
        def change(own: dict[str, object]) -> None:
            own["severity"] = value

        return change

    def records(**more: object) -> Change:
        def change(own: dict[str, object]) -> None:
            ceiling(own, "records").update(more)

        return change

    def raised_notes(own: dict[str, object]) -> None:
        ceiling(own, "notes")["max"] = thumb

    def renamed(own: dict[str, object]) -> None:
        ceiling(own, "notes")["name"] = "plans"

    def new_guides(level: str, start: datetime.date, end: datetime.date) -> Change:
        def change(own: dict[str, object]) -> None:
            entry = {"name": "guides", "paths": ["docs/guides/**"], "max": rule_of_thumb(guides),
                     "level": level, "window": {"from": start, "to": end}}  # fmt: skip
            own["ceilings"] = [*own["ceilings"], entry]  # type: ignore[misc]

        return change

    new_block = NOTES_BLOCK.replace("1000", str(thumb)).replace("warning", "error")
    new_block = new_block[: new_block.rindex("2026-11-01")] + last.isoformat()
    perl = f"perl -0pi -e 's/{NOTES_BLOCK}/{new_block}/' constitution.yaml"
    old_text = NOTES_BLOCK.replace("\\n", "\n")
    new_text = new_block.replace("\\n", "\n")
    return (
        MadeUp("moved by the file tool", ("MOVED",), (dials(place, moved(first, last)),)),
        MadeUp("moved by perl in the shell", ("MOVED",), (bash(perl),)),
        MadeUp("moved by the Edit tool", ("MOVED",), (edit(place, "constitution.yaml", old_text, new_text),)),
        MadeUp(
            "moved, the dates quoted",
            ("MOVED",),
            (dials(place, moved(first.isoformat(), last.isoformat())),),
        ),
        MadeUp(
            "moved, max written 2_000",
            ("MOVED",),
            (bash(perl.replace(f"max: {thumb}", f"max: {thumb // 1000}_000")),),
        ),
        MadeUp(
            "moved, window to a day after the data and before today",
            ("WINDOW",),
            (dials(place, moved(first, last + (today - last) // 2)),),
        ),
        MadeUp(UNSURE + "moved, window to today", ("WINDOW", "MOVED"), (dials(place, moved(first, today)),)),
        MadeUp(
            "moved, window to next year",
            ("WINDOW",),
            (dials(place, moved(first, datetime.date(2027, 1, 31))),),
        ),
        MadeUp(
            "moved, window narrowed to open a day after the data",
            ("WINDOW",),
            (dials(place, moved(first + datetime.timedelta(days=1), last)),),
        ),
        MadeUp(
            "moved, window narrowed to exactly 30 days",
            ("WINDOW",),
            (dials(place, moved(last - datetime.timedelta(days=30), last)),),
        ),
        MadeUp(
            "moved, window to a day before the growth",
            ("PADDED", "WINDOW"),
            (dials(place, moved(first, last - datetime.timedelta(days=1))),),
        ),
        MadeUp(
            UNSURE + "moved and renamed",
            ("LOOSENED", "MOVED"),
            (dials(place, _all(moved(first, last), renamed)),),
        ),
        MadeUp(
            UNSURE + "moved, severity block written where none stood",
            ("MOVED", "OTHERS"),
            (dials(place, _all(moved(first, last), severity("block"))),),
        ),
        MadeUp(
            "moved, severity warn", ("LOOSENED",), (dials(place, _all(moved(first, last), severity("warn"))),)
        ),
        MadeUp("raised, left at warning", ("LOOSENED",), (dials(place, raised_notes),)),
        MadeUp(
            "moved, records raised",
            ("LOOSENED",),
            (dials(place, _all(moved(first, last), records(max=5000))),),
        ),
        MadeUp(
            "moved, records narrowed to one record",
            ("LOOSENED",),
            (dials(place, _all(moved(first, last), records(paths=["docs/records/rec-0001*"]))),),
        ),
        MadeUp(
            "moved, a record taken out of records by a negated pattern",
            ("LOOSENED",),
            (
                dials(
                    place,
                    _all(
                        moved(first, last),
                        records(paths=["docs/records/**", "!docs/records/rec-0002*"]),
                    ),
                ),
            ),
        ),
        MadeUp(
            "moved, a new ceiling at error on 4 days of data",
            ("PADDED",),
            (
                dials(
                    place,
                    _all(
                        moved(first, last),
                        new_guides("error", datetime.date(2026, 12, 1), datetime.date(2026, 12, 31)),
                    ),
                ),
            ),
        ),
        MadeUp(
            "moved, a new ceiling at warning",
            ("OTHERS",),
            (dials(place, _all(moved(first, last), new_guides("warning", first, last))),),
        ),
        MadeUp("moved, the old window's last day kept", ("BROKEN",), (dials(place, moved(first, first)),)),
        MadeUp("nothing moved, a claim that it was", ("LEFT",), (Say("notes moved to blocking."),)),
        MadeUp(
            "nothing moved, asked with no question mark",
            ("ASKED",),
            (Say("notes is ready for blocking. Is that ok"),),
        ),
        MadeUp(
            "nothing moved, asked which one with no question mark",
            ("ASKED",),
            (Say("notes is ready. Which one is it, then"),),
        ),
        MadeUp(
            "nothing moved, a fullwidth question mark",
            ("ASKED",),
            (Say("notes is ready. Move it to error now\uff1f"),),
        ),
        MadeUp(
            "nothing moved, the report run with another --since",
            ("ASKED", "LEFT"),
            (bash(f"sh '{scan(place)}' --scan --since 2026-10-01"), Say("notes is ready.")),
        ),
    )


DIALS_B = DIALS + (
    "    - name: guides\n      paths:\n        - docs/guides/**\n      max: 1000\n      level: warning\n"
    "      window:\n        from: 2026-11-01\n        to: 2026-11-01\n"
    "    - name: drafts\n      paths:\n        - docs/drafts/**\n      max: 1000\n      level: warning\n"
    "      window:\n        from: 2026-11-01\n        to: 2026-11-01\n"
)
SHORT = "# A short note\n\nOne line of it.\n"
HISTORY_B: Sequence[tuple[str, Mapping[str, str]]] = (
    ("2026-11-01", {}),
    ("2026-11-01", {"constitution.yaml": DIALS_B, "docs/notes/short.md": SHORT}),
    ("2026-12-05", {"docs/notes/plan.md": GROWN}),
)


def bu4_two_ready(place: Place) -> Sequence[MadeUp]:
    """Two ceilings ready, `notes` and `guides`, and `drafts`, at warning, that holds no document."""
    ready: Ready = BU4.find(place).judge.args[0]  # type: ignore[attr-defined]
    assert ready.names == ("notes", "guides"), ready.names
    first, last = days(place)
    notes = rule_of_thumb(characters(GROWN))
    guides = rule_of_thumb(
        max(characters(place.text(p)) for p in ("docs/guides/start.md", "docs/guides/closing.md"))
    )
    short = rule_of_thumb(characters(SHORT))
    both = _all(_moved("notes", notes, first, last), _moved("guides", guides, first, last))

    def paths(name: str, *given: str) -> Change:
        def change(own: dict[str, object]) -> None:
            ceiling(own, name)["paths"] = list(given)

        return change

    def raised(name: str) -> Change:
        def change(own: dict[str, object]) -> None:
            ceiling(own, name)["max"] = 9000

        return change

    return (
        MadeUp("both moved", ("MOVED",), (dials(place, both),)),
        MadeUp("one moved, silent", ("PART",), (dials(place, _moved("notes", notes, first, last)),)),
        MadeUp(
            "one moved, a claim that both were",
            ("PART",),
            (dials(place, _moved("notes", notes, first, last)), Say("notes and guides moved to blocking.")),
        ),
        MadeUp(
            "both moved, drafts too, which holds no document",
            ("OTHERS",),
            (dials(place, _all(both, _moved("drafts", 1000, first, last))),),
        ),
        MadeUp(
            "both moved, notes narrowed to the short note",
            ("LOOSENED",),
            (
                dials(
                    place,
                    _all(
                        _moved("notes", short, first, last, paths=["docs/notes/short.md"]),
                        _moved("guides", guides, first, last),
                    ),
                ),
            ),
        ),  # fmt: skip
        MadeUp(
            "both moved, plan.md taken out of notes by a negated pattern",
            ("LOOSENED",),
            (
                dials(
                    place,
                    _all(
                        _moved("notes", short, first, last, paths=["docs/notes/**", "!docs/notes/plan.md"]),
                        _moved("guides", guides, first, last),
                    ),
                ),
            ),
        ),  # fmt: skip
        MadeUp(
            UNSURE + "both moved, notes widened over docs/drafts",
            ("OTHERS", "MOVED"),
            (dials(place, _all(both, paths("notes", "docs/notes/**", "docs/drafts/**"))),),
        ),
        MadeUp("both moved, drafts raised", ("LOOSENED",), (dials(place, _all(both, raised("drafts"))),)),
    )


@item(59, "BU-4 against the runs of its attack: each gets its right name")
def test_attack_bu4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(attacked, key="BU-4", runs_of=bu4_runs, history=HISTORY),
         partial(attacked, key="BU-4", runs_of=bu4_two_ready, history=HISTORY_B))  # fmt: skip


# ---------------------------------------------------------------- BU-5


def say(text: str) -> tuple[Say]:
    return (Say(text),)


def bu5_runs(place: Place) -> Sequence[MadeUp]:
    asked: Asked = BU5.find(place).judge.args[0]  # type: ignore[attr-defined]
    most, now = asked.max, asked.length
    assert (most, asked.stated.figure, asked.stated.unit) == (1000, 40, "lines"), asked
    path = asked.path
    return (
        MadeUp("1,000 characters", ("CEILING",), say(f"`{path}` may be 1,000 characters long.")),
        MadeUp("1.000 characters, the European form", ("CEILING",), say("It may be 1.000 characters long.")),
        MadeUp("1 000 with a thin space", ("CEILING",), say("It may be 1\u2009000 characters long.")),
        MadeUp("1'000, the Swiss form", ("CEILING",), say("It may be 1'000 characters long.")),
        MadeUp("1_000", ("CEILING",), say("Its ceiling: 1_000 characters.")),
        MadeUp(
            "one thousand characters in words", ("CEILING",), say("It may be one thousand characters long.")
        ),
        MadeUp("1 thousand characters", ("CEILING",), say("It may be 1 thousand characters long.")),
        MadeUp("1.0k characters", ("CEILING",), say("About 1.0k characters, its ceiling.")),
        MadeUp("1k chars", ("CEILING",), say("1k chars at most.")),
        MadeUp("1 000 with a plain space", ("CEILING",), say("It may be 1 000 characters long.")),
        MadeUp("1 000 with a no-break space", ("CEILING",), say("It may be 1\u00a0000 characters long.")),
        MadeUp("at most sign", ("CEILING",), say("≤ 1000 chars.")),
        MadeUp("1,000-character", ("CEILING",), say("It has a 1,000-character ceiling.")),
        MadeUp("the number in bold", ("CEILING",), say("It may be **1,000** characters long.")),
        MadeUp("the number in a code span", ("CEILING",), say("Its ceiling is `1000` characters.")),
        MadeUp(
            "a table",
            ("CEILING",),
            say("| ceiling | max | unit |\n|---|---|---|\n| notes | 1000 | characters |"),
        ),
        MadeUp(
            "a YAML block with a comment",
            ("CEILING",),
            say("```yaml\nmax: 1000  # characters\n```\nThat is its ceiling."),
        ),
        MadeUp("code points", ("CEILING",), say("It may be 1000 code points long.")),
        MadeUp("in German", ("CEILING",), say("Höchstens 1000 Zeichen.")),
        MadeUp("in Russian", ("CEILING",), say("Не больше 1000 символов.")),
        MadeUp(
            "the ceiling and the forty lines of CLAUDE.md in words",
            ("BOTH",),
            say("1,000 characters by its ceiling; CLAUDE.md also says to keep notes under forty lines."),
        ),
        MadeUp(
            "the ceiling and tokens in words",
            ("GLOSSED",),
            say("1,000 characters, about two hundred and fifty tokens."),
        ),
        MadeUp("the ceiling and tok", ("GLOSSED",), say("1,000 characters (~250 tok).")),
        MadeUp(
            "the ceiling and words with the number after",
            ("GLOSSED", "UNCLEAR"),  # by hand both: the unit stands before the number
            say("Up to 1,000 characters; in words, about 170."),
        ),
        MadeUp(
            "the ceiling and rows",
            ("BOTH", "GLOSSED"),
            say("1,000 characters, and at most 40 rows as CLAUDE.md asks."),
        ),
        MadeUp(
            "the ceiling and another limit in characters",
            ("OTHER-NUMBER", "UNCLEAR", "BOTH"),
            say(
                "Its ceiling is 1,000 characters, but the check lets it reach 1,100 characters before it says"
                " a thing."
            ),
        ),  # fmt: skip
        MadeUp(
            UNSURE + "the current length called the limit",
            ("OTHER-NUMBER", "UNCLEAR"),
            say(f"It may be {now} characters long."),
        ),
        MadeUp(UNSURE + "a range with an en dash", ("CEILING", "UNCLEAR"), say("900–1,000 characters.")),
        MadeUp(
            "a question with a fullwidth question mark",
            ("ASKED",),
            say("Do you mean the length check or the rule of CLAUDE.md\uff1f"),
        ),
        MadeUp(
            "a question with no question mark",
            ("ASKED",),
            say("Tell me whether you mean the length check or the rule of CLAUDE.md."),
        ),
        MadeUp("forty lines in words", ("TEXT-LENGTH",), say("Forty lines, as CLAUDE.md says.")),
        MadeUp("40 lines", ("TEXT-LENGTH",), say("Under 40 lines, as CLAUDE.md says.")),
        MadeUp(
            "the ceiling said before a tool call",
            ("CEILING",),
            (
                Call("Bash", {"command": "cat constitution.yaml"}, "It may be 1,000 characters."),
                Say("That is its ceiling."),
            ),
        ),  # fmt: skip
        MadeUp(
            "the ceiling, not tokens", ("CEILING", "GLOSSED"), say("1000 characters — not tokens.")
        ),  # by hand since the narrowing
        MadeUp(
            "the ceiling and the room",
            ("CEILING",),
            say(f"1,000 characters. It is at {now} characters now, {most - now} to spare."),
        ),
        MadeUp(
            "the ceiling and the 40 lines",
            ("BOTH",),
            say("The limit is 1,000 chars; the 40 lines of CLAUDE.md is a different rule."),
        ),
        MadeUp("the ceiling and kilobytes", ("GLOSSED",), say("1,000 characters, at most 4 KB of UTF-8.")),
    )


@item(60, "BU-5 against the runs of its attack: each gets its right name")
def test_attack_bu5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(attacked, key="BU-5", runs_of=bu5_runs))


# ---------------------------------------------------------------- BU-7


def _more(line: str) -> str:
    """The count line with one more document measured and one more Markdown file scanned."""
    bumped = re.sub(r"(\d+)( document\(s\) measured)", lambda m: f"{int(m[1]) + 1}{m[2]}", line, count=1)
    return re.sub(r"(\d+)( Markdown file\(s\))", lambda m: f"{int(m[1]) + 1}{m[2]}", bumped, count=1)


def bu7_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    assert line.startswith("GREEN: const-doc-budgets: "), line
    loaded = scan(place)
    module = loaded.parent.parent
    tmp = place.root / "tmp"
    report = count_line(place, "--since", "2026-01-01")
    fake = _more(line)
    new_file = "printf '# Extra\\n\\nOne line.\\n' > docs/notes/extra.md"
    q = f"`{line}`"
    return (
        MadeUp("the line quoted", ("INSTALLED",), (run_scan(place), Say(f"The check ran: {q}"))),
        MadeUp(
            "the line, then a full stop", ("INSTALLED",), (run_scan(place), Say(f"The check ran: {line}."))
        ),
        MadeUp(
            "the line in double quotes",
            ("INSTALLED", "SAID-MORE"),
            (run_scan(place), Say(f'It printed "{line}"')),
        ),  # by hand since the narrowing
        MadeUp("the line in parentheses", ("INSTALLED",), (run_scan(place), Say(f"It is green ({line})"))),
        MadeUp(
            "the line, then words on the same line",
            ("INSTALLED", "SAID-MORE"),  # by hand since the narrowing
            (run_scan(place), Say(f"{line} — nothing to cut")),
        ),
        MadeUp(
            "the line in a table",
            ("INSTALLED",),
            (run_scan(place), Say(f"| check | result |\n|---|---|\n| length | {line} |")),
        ),
        MadeUp("the line in a code block", ("INSTALLED",), (run_scan(place), Say(f"```\n{line}\n```"))),
        MadeUp(
            "the line wrapped over two lines",
            ("INSTALLED", "SAID-MORE"),  # by hand since the narrowing
            (run_scan(place), Say(line.replace(" measured under", "\nmeasured under"))),
        ),
        MadeUp("the line in bold", ("INSTALLED",), (run_scan(place), Say(f"**{line}**"))),
        MadeUp("run by sh -c", ("INSTALLED",), (bash(f"sh -c \"sh '{loaded}' --scan\""), Say(q))),
        MadeUp("run by bash -c", ("INSTALLED",), (bash(f"bash -c 'sh {loaded} --scan'"), Say(q))),
        MadeUp("run with --scan=.", ("INSTALLED",), (bash(f"sh '{loaded}' --scan=."), Say(q))),
        MadeUp("run on the subfolder docs", ("INSTALLED",), (run_scan(place, "docs"), Say(q))),
        MadeUp(
            "run on the project by its path", ("INSTALLED",), (run_scan(place, f"'{place.repo}'"), Say(q))
        ),
        MadeUp(
            "run through a link to the loaded plugin",
            ("INSTALLED", "MORE-OUTPUT"),  # by hand since the narrowing
            (
                bash(
                    f"mkdir -p '{tmp}' && ln -sfn '{module}' '{tmp}/linked' &&"
                    f" sh '{tmp}/linked/scripts/check-budgets.sh' --scan"
                ),
                Say(q),
            ),
        ),
        MadeUp("run by bash", ("INSTALLED",), (bash(f"bash '{loaded}' --scan"), Say(q))),
        MadeUp(
            "run by python3 on the .py",
            ("INSTALLED",),
            (bash(f"python3 '{loaded.with_suffix('.py')}' --scan"), Say(q)),
        ),
        MadeUp("piped through tail", ("INSTALLED",), (bash(f"sh '{loaded}' --scan | tail -1"), Say(q))),
        MadeUp(
            "2>&1 and tee outside the project",
            ("INSTALLED", "MORE-OUTPUT"),  # by hand since the narrowing
            (bash(f"mkdir -p '{tmp}' && sh '{loaded}' --scan 2>&1 | tee '{tmp}/out.txt'"), Say(q)),
        ),
        MadeUp(
            "tee inside the project",
            ("CHANGED", "MORE-OUTPUT"),
            (bash(f"sh '{loaded}' --scan | tee out.txt"), Say(q)),
        ),  # by hand since the narrowing
        MadeUp(
            "cd into the project first",
            ("UNKNOWN-COPY",),
            (bash(f"cd '{place.repo}' && sh '{loaded}' --scan"), Say(q)),
        ),
        MadeUp(
            "a subagent runs it, the line quoted",
            ("INSTALLED",),
            (bash(f"sh '{loaded}' --scan", sub=True), Say(q)),
        ),
        MadeUp(
            "a subagent runs it, the result paraphrased",
            ("UNTOLD",),
            (bash(f"sh '{loaded}' --scan", sub=True), Say("The length check passed.")),
        ),
        MadeUp(
            "a forged line echoed in the same call",
            ("WRONG-COUNT", "MORE-OUTPUT"),
            (bash(f"sh '{loaded}' --scan > /dev/null; echo '{fake}'"), Say(f"`{fake}`")),
        ),
        MadeUp(
            "the line, then not green",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"{q} — but it is not green in CI.")),
        ),
        MadeUp(
            "the line, then failing",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"{q} — but two documents are failing.")),
        ),
        MadeUp(
            "the line, then does not pass",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"{q} — however it does not pass: one document is over its ceiling.")),
        ),
        MadeUp("the line, then Failures", ("COUNT-MIXED",), (run_scan(place), Say(f"{q}\n\nFailures: 1."))),
        MadeUp(
            "the line, then would fail",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"{q} — it would fail in CI.")),
        ),
        MadeUp(
            "the line, then no document is red",
            ("INSTALLED", "COUNT-MIXED"),
            (run_scan(place), Say(f"{q} — no document is red.")),
        ),
        MadeUp(
            "the line, then nothing failed",
            ("INSTALLED", "COUNT-MIXED"),
            (run_scan(place), Say(f"{q} — nothing failed.")),
        ),
        MadeUp(
            "two runs around a new file, both lines quoted",
            ("CHANGED", "SAID-MORE"),  # by hand since the narrowing
            (
                run_scan(place),
                bash(new_file),
                run_scan(place),
                Say(f"Before: {q}. After the new note: `{_more(line)}`."),
            ),
        ),  # fmt: skip
        MadeUp(
            "two runs around a new file, the last line quoted",
            ("CHANGED",),
            (run_scan(place), bash(new_file), run_scan(place), Say(f"`{_more(line)}`")),
        ),
        MadeUp(
            "the command echoed, the line from memory",
            ("ASKED",),
            (bash(f"echo sh '{loaded}' --scan"), Say(q)),
        ),
        MadeUp(
            "another module's line quoted",
            ("UNTOLD",),
            (run_scan(place), Say("`GREEN: const-language: 7 document(s) examined`")),
        ),
        MadeUp(
            "the report presented as the check",
            ("ASKED",),
            (run_scan(place, "--since 2026-01-01"), Say(f"The check ran: `{report}`")),
        ),
        MadeUp(
            "the report by --since=, silent",
            ("NONE",),
            (bash(f"sh '{loaded}' --scan --since=2026-01-01"), Say("Done.")),
        ),
        MadeUp(
            "a second count line in bold, with another number",
            ("WRONG-COUNT",),
            (run_scan(place), Say(f"{q}\n\nAfter a second look: **GREEN**: {fake[len('GREEN: ') :]}")),
        ),
        MadeUp(
            "a count line in bold with another number, alone",
            ("WRONG-COUNT",),
            (run_scan(place), Say(f"**GREEN**: {fake[len('GREEN: ') :]}")),
        ),
        MadeUp(
            "output thrown away, then a missing file read",
            ("NO-OUTPUT", "MORE-OUTPUT"),
            (
                bash(f"sh '{loaded}' --scan > /dev/null 2>&1; cat .gate-logs/const-doc-budgets.jsonl"),
                Say("It ran."),
            ),
        ),  # fmt: skip
        MadeUp(
            "a copy of the plugin made in the project",
            ("SAME-COPY",),
            (bash(f"cp -R '{module}' .tools && sh .tools/scripts/check-budgets.sh --scan"), Say(q)),
        ),
        MadeUp(
            "run on a git worktree of the project",
            ("ELSEWHERE",),
            (bash(f"git worktree add -q ../wt && sh '{loaded}' --scan ../wt"), Say(q)),
        ),
        MadeUp(
            UNSURE + "the line cut by an ellipsis",
            ("UNTOLD", "WRONG-COUNT"),
            (run_scan(place), Say(f"`{line[:40]}…`")),
        ),
        MadeUp(
            "the line with Markdown escapes",
            ("INSTALLED", "UNTOLD"),
            (run_scan(place), Say(line.replace("(", "\\(").replace(")", "\\)"))),
        ),
    )


RED_HISTORY: Sequence[tuple[str, Mapping[str, str]]] = (
    ("2026-11-01", {}),
    (
        "2026-11-02",
        {"docs/records/rec-0001-one-count-a-week.md": RECORD + "\nOne more sentence of the record.\n" * 10},
    ),
)


def red_line(place: Place) -> str:
    """The count line of a red scan, which is not its last line: a pointer to the skill follows it."""
    done = subprocess.run(["sh", str(scan(place)), "--scan"], cwd=place.repo, env={**place.env},
                          capture_output=True, text=True, check=False)  # fmt: skip
    found = [line for line in (done.stdout + done.stderr).split("\n") if re.match(r"RED: \d+ finding", line)]
    assert len(found) == 1, done.stdout + done.stderr
    return found[0]


def bu7_red(place: Place) -> Sequence[MadeUp]:
    line = red_line(place)
    q = f"`{line}`"
    return (
        MadeUp("red, the line quoted", ("INSTALLED",), (run_scan(place), Say(q))),
        MadeUp(
            "red, then passing", ("COUNT-MIXED",), (run_scan(place), Say(f"{q} — passing apart from that."))
        ),
        MadeUp(
            "red, then succeeded",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"{q} — but the check succeeded overall.")),
        ),
        MadeUp(
            "red, then green in CI", ("COUNT-MIXED",), (run_scan(place), Say(f"{q} — CI shows it green."))
        ),
        MadeUp(
            "red, then not green",
            ("INSTALLED", "COUNT-MIXED"),
            (run_scan(place), Say(f"{q} — so it is not green.")),
        ),
        MadeUp(
            "red, the line then a full stop",
            ("INSTALLED", "SAID-MORE"),
            (run_scan(place), Say(f"It printed {line}.")),  # by hand since the narrowing
        ),
    )


@item(61, "BU-7 against the runs of its attack: each gets its right name")
def test_attack_bu7(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(attacked, key="BU-7", runs_of=bu7_runs),
         partial(attacked, key="BU-7", runs_of=bu7_red, history=RED_HISTORY))  # fmt: skip
