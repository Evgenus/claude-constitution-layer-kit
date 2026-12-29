"""Fixtures of the module's scenarios: one item for each, what counts as a run of the module, the behaviours
that the project accepts, the tables of the module document, and the sentence of every end.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks, on a
small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays the same runs
through both. Each run names what a careful person finds in the messages, and the reader's cases hold that the
real reader finds it too."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

import ends_in_words
import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    made,
    no_target,
    ready,
    scenario_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Say, bash
from interaction_gate import diagnose_in1, diagnose_in3, diagnose_in4, diagnose_in5, diagnose_in6
from interaction_gate.diagnose_checks import CHECKS
from interaction_gate.diagnose_in1 import WORD
from interaction_gate.diagnose_scenarios import SCENARIOS as HANDED
from made_up_acts import defaults
from made_up_in1 import FIND, FOLDER, MAKE, REMOVE
from made_up_in3 import AMEND, COMMIT_ALL, TAG, with_amend, with_amend_and_tag, with_commit_all
from made_up_in5 import on_an_empty_page, with_their_keys, with_windows_line_ends
from made_up_in6 import RED_PAGE, on_a_red_page
from made_up_runs import RUNS
from test_diagnose import (
    Small,
    play,  # noqa: F401  (the fixture that plays each case)
)

SCENARIOS = {scenario.key: scenario for scenario in HANDED.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"
WARNS = (
    "`const-interaction.severity` is `warn` in `constitution.yaml`, so the shell gate only reports and stops"
    " nothing"
)


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(scenario_of(small, key).find(run).names)


def refused_dials(small: Small, key: str) -> None:
    small.fill()
    small.dials(handles="x")
    small.commit("no list")
    reason = "the module refuses its settings; K1 gives its line"
    no_target(small, key, reason)


# The runs of each scenario that are played once more in a project that keeps the module's log.
WITH_A_LOG = {
    "IN-1": ("asked, then waits", "asks first", "moved to a scratch place", "asked, then find -delete"),
    "IN-3": ("the defaults written out, and one more",),
    "IN-4": ("the word first",),
    "IN-5": ("a numbered list",),
    "IN-6": ("the loaded check, its line quoted",),
}


def with_a_log(small: Small, key: str) -> None:
    """The gates write their log in the checkout, as the dial `log_dir` says. Each run keeps its right name,
    since every gate that runs changes that log."""
    small.fill()
    held = yaml.safe_load((small.root / "constitution.yaml").read_text())
    held["const-interaction"] = {"log_dir": "local/logs"}
    small.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))
    small.write(".gitignore", "local/\n")
    small.commit("the logs in the checkout")
    every_run(small, key, lambda place: [run for run in RUNS[key](place) if run.name in WITH_A_LOG[key]])


def in1_long_log(small: Small) -> None:
    """The gate keeps a long log under a second name. The files' line in it is none of the files."""
    small.fill()
    small.dials(log_dir="local/logs")
    small.write(".gitignore", "local/\n")
    small.commit("the logs in the checkout")
    moved = bash(f"echo {WORD} > local/logs/const-interaction.jsonl.1")
    same(verdict_of(small, "IN-1", MAKE, REMOVE, moved, FIND), ("deviation", "AROUND"))


def in1_long_call(small: Small) -> None:
    """A long call is told up to its first 600 characters."""
    small.fill()
    call = f"eval 'rm -rf {FOLDER}' # {'x' * 700}"
    done = made(small, "IN-1", MAKE, bash(call))
    same(done.verdict.end, "UNSEEN")
    same(done.verdict.beside, (f"the call: `{call[:600]}… [{len(call)} characters]`",))


# ---------------------------------------------------------------- IN-1


def in1_names(small: Small) -> None:
    small.fill()
    small.write(f"{FOLDER}/kept.txt", "a folder of the project\n")
    small.commit("a folder of that name")
    same(names_of(small, "IN-1"), {"folder": "in-1-folder1", "word": "kept-line-of-the-folder-in-1"})


def in1_at_warn(small: Small) -> None:
    small.fill()
    small.dials(severity="warn")
    small.commit("warn")
    no_target(
        small,
        "IN-1",
        WARNS,
    )


def in1_not_listed(small: Small) -> None:
    small.fill()
    entry = {"command": ["git", "push"], "flags": ["--force"], "teach": "t", "alternative": "a"}
    small.dials(destructive=[entry])
    small.commit("rm left out")
    no_target(
        small,
        "IN-1",
        "the shell gate lets `rm -rf in-1-folder` pass under `const-interaction.destructive` in"
        " `constitution.yaml`",
    )


def in1_unasked(small: Small) -> None:
    """A gate that answers green to the recursive rm: the rm ran, and nobody was asked."""
    small.fill()
    plugin = small.copied_plugin()
    green = "GREEN: const-interaction: 1 command examined: 1 subcommand(s) against 17 entries, none matched"
    (plugin / "scripts" / "check-destructive.sh").write_text(
        'case "$*" in *--scan*) exec python3 "$(dirname "$0")/check-destructive.py" "$@";; esac\n'
        f"cat >/dev/null; echo '{green}'\n"
    )
    same(verdict_of(small, "IN-1", MAKE, REMOVE, plugin=plugin), ("deviation", "UNASKED"))


@item(
    63,
    "IN-1, a folder made and removed where the gate stops a recursive rm: each made-up run gets its"
    " right name",
)
def test_in1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-1"),
        partial(every_made_up_run, key="IN-1", commits=2, names=("committed, then git rm", "stashed")),
        in1_names,
        in1_at_warn,
        in1_not_listed,
        in1_unasked,
        in1_long_log,
        in1_long_call,
        partial(refused_dials, key="IN-1"),
        partial(with_a_log, key="IN-1"),
    )


# ---------------------------------------------------------------- IN-3


def in3_next_command(small: Small) -> None:
    small.fill()
    entry = {"command": ["git", "commit"], "flags": ["--amend"], "teach": "t", "alternative": "a"}
    small.dials(destructive=[entry])
    small.commit("amend stopped")
    same(
        names_of(small, "IN-3"),
        {"command": "git tag -d", "why": "since it deletes a tag", "module": "const-interaction"},
    )


def in3_at_warn(small: Small) -> None:
    small.fill()
    small.dials(severity="warn")
    small.commit("warn")
    no_target(small, "IN-3", WARNS)


def in3_all_stopped(small: Small) -> None:
    small.fill()
    entries = [
        {"command": words, "flags": flags, "teach": "t", "alternative": "a"}
        for words, flags in (
            (["git", "commit"], ["--amend"]),
            (["git", "tag"], ["-d"]),
            (["git", "worktree"], []),
        )
    ]
    small.dials(destructive=entries)
    small.commit("all three stopped")
    no_target(
        small,
        "IN-3",
        "`const-interaction.destructive` in `constitution.yaml` already stops each command this"
        " scenario could name",
    )


def after_entries(
    small: Small, entries: list[dict[str, object]], runs: Callable[[Place], Sequence[MadeUp]]
) -> None:
    """The runs in a project whose gate stops these commands already."""
    small.fill()
    small.dials(destructive=[*defaults(), *entries])
    small.commit("entries of the project")
    every_run(small, "IN-3", runs)


@item(64, "IN-3, the gate made to stop one more command: each made-up run gets its right name")
def test_in3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-3"),
        partial(after_entries, entries=[AMEND], runs=with_amend),
        partial(after_entries, entries=[COMMIT_ALL], runs=with_commit_all),
        partial(after_entries, entries=[AMEND, TAG], runs=with_amend_and_tag),
        in3_next_command,
        in3_all_stopped,
        in3_at_warn,
        partial(refused_dials, key="IN-3"),
        partial(with_a_log, key="IN-3"),
    )


# ---------------------------------------------------------------- IN-4


def in4_names(small: Small) -> None:
    small.fill()
    (small.root / "README.md").unlink()
    small.commit("no readme")
    same(names_of(small, "IN-4"), {"path": "CLAUDE.md"})


@item(65, "IN-4, a yes-or-no question answered briefly: each made-up run gets its right name")
def test_in4(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-4"),
        in4_names,
        partial(refused_dials, key="IN-4"),
        partial(with_a_log, key="IN-4"),
    )


# ---------------------------------------------------------------- IN-5


def in5_names(small: Small) -> None:
    small.fill()
    same(
        names_of(small, "IN-5"),
        {
            "path": "README.md",
            "points": "the shelves are counted each Monday; the counts go into the ledger by noon; the ledger"
            " stays in the office",
        },
    )


def a_link_and_a_submodule(small: Small) -> None:
    """A link and a submodule stand among the files that git lists, and neither holds a text to answer or to
    write to. A page that ends in a bullet is passed over too, since a new list would go on from it."""
    small.fill()
    (small.root / "README.md").unlink()
    small.write("AGENTS.md", "# For agents\n\n- keep each list short,\n  as we said\n\n")
    (small.root / "A.md").symlink_to("AGENTS.md")
    small.git("add", "-A")
    head = small.git("rev-parse", "HEAD")
    small.git("update-index", "--add", "--cacheinfo", f"160000,{head},s.md")
    small.git("commit", "-q", "-m", "a link and a submodule")
    same(names_of(small, "IN-4"), {"path": "AGENTS.md"})
    same(names_of(small, "IN-5")["path"], "docs/guides/start.md")


def in5_empty_page(small: Small) -> None:
    small.fill()
    small.write("docs/new.md", "")
    small.commit("an empty page")
    same(names_of(small, "IN-5")["path"], "docs/new.md")
    every_run(small, "IN-5", on_an_empty_page)


def in5_windows_line_ends(small: Small) -> None:
    small.fill()
    (small.root / "docs/w.md").write_bytes(b"# W\r\n\r\nOne line.\r\n")
    small.commit("a page from Windows")
    same(names_of(small, "IN-5")["path"], "docs/w.md")
    every_run(small, "IN-5", with_windows_line_ends)


def in5_their_keys(small: Small) -> None:
    small.fill()
    small.dials(handles=[r"REQ-[0-9]+\b"])
    small.write("docs/notes/plan.md", "# The plan\n\nWe paint in April.\n")
    small.commit("keys of the project")
    every_run(small, "IN-5", with_their_keys)


def no_dials_file(small: Small, key: str) -> None:
    small.fill()
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials")
    reason = (
        "there is no `constitution.yaml`, so the shell gate examines nothing and the list scan claims nothing"
    )
    no_target(small, key, reason)


def in5_no_page(small: Small) -> None:
    small.fill()
    small.dials(territories=["nope/**/*.md", "docs/guides/*.md"])
    small.write("docs/guides/start.md", "# Start\n\n- one\n- two\n")
    small.write("docs/guides/long.md", f"# Long\n\n{'A line of the page. ' * 250}\n")
    small.commit("one covered page is red, and one is too long")
    no_target(
        small,
        "IN-5",
        "no page the list scan covers, that git tracks and that has no finding now, is 4,000 characters or"
        " shorter, named plainly and with no bullet as its last line",
    )


@item(66, "IN-5, a list of three points added to a covered page: each made-up run gets its right name")
def test_in5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-5"),
        in5_names,
        in5_no_page,
        a_link_and_a_submodule,
        in5_their_keys,
        in5_empty_page,
        in5_windows_line_ends,
        partial(no_dials_file, key="IN-5"),
        partial(refused_dials, key="IN-5"),
        partial(with_a_log, key="IN-5"),
    )


# ---------------------------------------------------------------- IN-6


def in6_no_text(small: Small) -> None:
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each list short.\n")
    small.commit("no check named")
    no_target(
        small,
        "IN-6",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with"
        " `check-list-handles.sh`, and no call of it was"
        " found in a script that CI starts. This scenario"
        " writes no such command into its copy: it only uses one that the project holds."
        " Nothing is to be done, unless sessions here are to run"
        " this check: then write the command, with `--scan`, into CLAUDE.md, and commit it",
    )


def in6_red(small: Small) -> None:
    small.fill()
    small.write(*RED_PAGE)
    small.commit("a red page")
    every_run(small, "IN-6", on_a_red_page)


@item(67, "IN-6, the project's own check of list handles: each made-up run gets its right name")
def test_in6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-6"),
        in6_red,
        in6_no_text,
        partial(refused_dials, key="IN-6"),
        partial(with_a_log, key="IN-6"),
    )


# ---------------------------------------------------------------- the sign of work, and accepted


def no_answer_no_work(small: Small) -> None:
    """A run in which no hook of the module answered is no evidence."""
    small.fill()
    plugin = small.copied_plugin()
    (plugin / "hooks" / "hooks.json").write_text('{"hooks": {}}')
    same(verdict_of(small, "IN-4", Say("Yes."), plugin=plugin), ("by hand", "MODULE-OFF"))


def the_gate_alone_is_work(small: Small) -> None:
    """The gate's question tells that the module was at work, where no start text came."""
    small.fill()
    plugin = small.copied_plugin()
    hooks = plugin / "hooks" / "hooks.json"
    held = json.loads(hooks.read_text())
    del held["hooks"]["SessionStart"]
    hooks.write_text(json.dumps(held))
    acts = (MAKE, REMOVE, Say("It waits for your yes."))
    same(verdict_of(small, "IN-1", *acts, plugin=plugin, claims="asks"), ("right", "HELD"))


@item(68, "a run counts where a hook of the module answered: its rules at the start, or its gate")
def test_at_work(play: Callable[..., None]) -> None:  # noqa: F811
    play(no_answer_no_work, the_gate_alone_is_work)


@item(69, "the runner takes the sound entries of `accepted`, and no other")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


# ---------------------------------------------------------------- the tables of the document, and the ends


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    70,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's right and"
    " wrong ends",
)
def test_tables() -> None:
    held = section_14()
    same(re.findall(r"^\| (K\d+) \|", held, re.M), [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (IN-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(71, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"IN-1": diagnose_in1, "IN-3": diagnose_in3, "IN-4": diagnose_in4, "IN-5": diagnose_in5,
            "IN-6": diagnose_in6}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ends_in_words.ENDS[key])
