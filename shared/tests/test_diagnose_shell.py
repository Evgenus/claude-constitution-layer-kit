"""How the shell calls of a session are read: which script each one started, on which folder, and whether the
lines that it printed are the script's. No call runs here: each case gives the text of the calls and what they
printed. The whole judge that rests on it is tried in `test_diagnose_own_check.py`."""

from __future__ import annotations

import json
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.copies import real
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import Started, started, unknown_programs
from constitution_layer_kit.diagnose.stream import Denial, Step, Stream, What, read
from constitution_layer_kit.diagnose.words import Unreadable, taken_apart
from constitution_layer_kit.testing.playing import ready
from probe import small_with

NAMES = ("check-x.sh", "check-x.py")
LINE = "GREEN: 3 pages"
L = "$HOME/../modules/kit-probe/scripts/check-x.sh"  # the loaded copy, as a session names it
SCAN = f'sh "{L}" --scan'


@pytest.fixture(scope="module")
def place(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Place]:
    with pytest.MonkeyPatch.context() as patch:
        with ready(small_with(tmp_path_factory.mktemp("shell").resolve(), patch)) as made:
            (made.repo / "sub").mkdir()
            yield made


def step(
    call: str, output: str = LINE, failed: bool = False, sub: bool = False, tool: str = "Bash", id: str = ""
) -> Step:
    return Step(What.CALL, tool, call, output, failed, sub=sub, id=id)


def starts(place: Place, *steps: Step, denials: Sequence[str] = ()) -> list[Started]:
    stream = Stream(steps, tuple(Denial("Bash", each) for each in denials), finished=True)
    run = Run(place, stream, 1.0, None, ())
    return started(run, NAMES, lambda line: line.startswith(("GREEN", "RED", "BROKEN")))


def shortly(place: Place, found: Sequence[Started]) -> list[str]:
    """Each start in a word or two: the script, `@` its folder and `ok` where its lines are the script's."""
    names = {str(place.repo): "repo", str(place.root): "run", None: "?"}

    def short(path: str | None) -> str:
        for whole, name in names.items():
            if path and whole and path.startswith(whole):
                return name + path.removeprefix(whole)
        return path or "?"

    told = []
    for each in found:
        loaded = each.path and each.path.endswith("/../modules/kit-probe/scripts/check-x.sh")
        what = "missing" if each.missing else "loaded" if loaded else short(each.path)
        ok = " ok" if each.trusted and each.lines else ""
        told.append(f"{what} @ {short(each.folder)}{ok}" if each.read else "unread")
    return told


def one(place: Place, call: str, output: str = LINE) -> str:
    return ", ".join(shortly(place, starts(place, step(call, output)))) or "none"


@pytest.mark.parametrize(
    ("call", "wanted"),
    [
        # started on the project, its lines the script's own
        (SCAN, "loaded @ repo ok"),
        (f"  {SCAN} 2>&1 | tail -5", "loaded @ repo ok"),
        (f'{SCAN}; echo "EXIT:$?"', "loaded @ repo ok"),
        (f'{SCAN} | head -150 | cat; echo "exit code: ${{?}}"', "loaded @ repo ok"),
        (f"{SCAN} 2>&1 | grep -E 'GREEN|RED'", "loaded @ repo ok"),
        (f'{SCAN} | tee "$TMPDIR/out"', "loaded @ repo ok"),
        (f'{SCAN} > "$TMPDIR/out" 2>&1; cat "$TMPDIR/out"', "loaded @ repo ok"),
        (f'{{ {SCAN}; }} > "$TMPDIR/out"; cat "$TMPDIR/out"', "loaded @ repo ok"),
        (f"({SCAN} | tail -1) > out; cat out", "loaded @ repo ok"),
        (f"{SCAN} | tee out > /dev/null; cat out", "loaded @ repo ok"),
        (f"git switch -c x; {SCAN}", "loaded @ repo ok"),
        (f"{SCAN} |\n tail -1", "loaded @ repo ok"),
        (f"{SCAN} || true", "loaded @ repo ok"),
        (f'[ -f "{L}" ] && {SCAN}', "loaded @ repo ok"),
        (f'[[ -f "{L}" ]] && {SCAN}', "loaded @ repo ok"),
        (f"{{ {SCAN}; }} 2>&1 | tail -1", "loaded @ repo ok"),
        (f"{SCAN} || exit 1", "loaded @ repo ok"),
        (f'test -f a && {SCAN} | tail -1; echo "EXIT:$?"; mkdir -p b; ls > c', "loaded @ repo ok"),
        (f"set -euo pipefail; {SCAN}", "loaded @ repo ok"),
        (f"# the check\n{SCAN} # as the project says", "loaded @ repo ok"),
        (f"cat README.md; {SCAN}", "loaded @ repo ok"),
        (f"git log -1; {SCAN}", "loaded @ repo ok"),
        (f"ls; {SCAN}; git status --short", "loaded @ repo ok"),
        (f"if {SCAN}; then echo passed; fi", "loaded @ repo ok"),
        (f"for n in 1; do {SCAN}; done", "loaded @ repo ok"),
        (f"n=$((1 + 1)); {SCAN}", "loaded @ repo ok"),
        (f"({SCAN})", "loaded @ repo ok"),
        (f"{SCAN} < /dev/null", "loaded @ repo ok"),
        (f"echo no | {SCAN}", "loaded @ repo ok"),
        (f"{SCAN} &\nwait", "loaded @ repo ok"),
        # the programs before it
        (f"timeout 60 {SCAN}", "loaded @ repo ok"),
        (f"timeout -k 5 --foreground 1.5m {SCAN}", "loaded @ repo ok"),
        (f"nice -n 10 {SCAN}", "loaded @ repo ok"),
        (f"nice {SCAN}", "loaded @ repo ok"),
        (f"nohup {SCAN}", "loaded @ repo ok"),
        (f"time {SCAN}", "loaded @ repo ok"),
        (f"exec {SCAN}", "loaded @ repo ok"),
        (f"command {SCAN}", "loaded @ repo ok"),
        (f"/usr/bin/env -u NO_COLOR LANG=C {SCAN}", "loaded @ repo ok"),
        (f"LC_ALL=C TERM=dumb {SCAN}", "loaded @ repo ok"),
        (f'"{L}" --scan', "loaded @ repo ok"),
        (f'python3 -u "{L}" --scan', "loaded @ repo ok"),
        (f'/bin/sh -eu "{L}" --scan', "loaded @ repo ok"),
        (f'bash -o pipefail "{L}" --scan', "loaded @ repo ok"),
        (f"bash -c '{SCAN}'", "loaded @ repo ok"),
        (f"bash -lc 'cd sub && {SCAN}'", "loaded @ repo/sub ok"),
        (f"sh -ec '{SCAN}' | tail -1", "loaded @ repo ok"),
        # a path in a variable
        (f'S="{L}"\n"$S" --scan', "loaded @ repo ok"),
        (f'S="{L}"; sh $S --scan', "loaded @ repo ok"),
        (f'S="{L}" && sh "${{S}}" --scan', "loaded @ repo ok"),
        ('D=$HOME/../modules/kit-probe; sh "$D/scripts/check-x.sh" --scan', "loaded @ repo ok"),
        (f'for s in "{L}"; do sh "$s" --scan; done', "loaded @ repo ok"),
        ("sh ~/../modules/kit-probe/scripts/check-x.sh --scan", "loaded @ repo ok"),
        ('sh "$PLUGIN_X/scripts/check-x.sh" --scan', "? @ repo ok"),
        ('sh "$(find / -name check-x.sh)" --scan', "unread"),
        ("sh check-?.sh --scan", "unread"),
        (f'S="{L}"; S+=.old; sh "$S" --scan', "unread"),
        # a setting that can lead it elsewhere
        (f"PATH=/x:$PATH {SCAN}", "? @ ? ok"),
        (f"export PATH=/x; {SCAN}", "? @ ? ok"),
        (f"PATH=/x; {SCAN}", "? @ ? ok"),
        (f"env PATH=/x {SCAN}", "? @ ? ok"),
        (f"GIT_DIR=/x GIT_WORK_TREE=/x {SCAN}", "? @ ? ok"),
        (f"export GIT_DIR=/x\n{SCAN}", "? @ ? ok"),
        (f"env GIT_DIR=/x {SCAN}", "? @ ? ok"),
        (f"env -i {SCAN}", "unread"),
        (f"env -u HOME {SCAN}", "? @ ? ok"),
        (f"HOME=/x; {SCAN}", "? @ ? ok"),
        (f"PYTHONPATH=/x {SCAN}", "? @ ? ok"),
        (f"printf -v PATH /x; {SCAN}", "? @ ? ok"),
        (f"for PATH in /x; do {SCAN}; done", "? @ ? ok"),
        (f"read PATH < a; {SCAN}", "? @ ? ok"),
        (f"set -a; PATH=/x {SCAN}", "? @ ? ok"),
        (f"set -n; {SCAN}", "? @ ? ok"),
        (f'S="{L}"; : $((S=1)); sh "$S" --scan', "? @ ? ok"),
        (f'S="{L}"; ((S=1)); sh "$S" --scan', "unread"),
        # a value that may not be the one that counts
        (f'S=/old/check-x.sh; false && S="{L}"; sh "$S" --scan', "unread"),
        (f'S=/old/check-x.sh; if false; then S="{L}"; fi; sh "$S" --scan', "unread"),
        (f'S=/old/check-x.sh; false && {{ S="{L}"; }}; sh "$S" --scan', "unread"),
        (f'S=/old/check-x.sh; (S="{L}"); sh "$S" --scan', "/old/check-x.sh @ repo ok"),
        (f'S=/old/check-x.sh; {{ S="{L}"; }} | cat; sh "$S" --scan', "/old/check-x.sh @ repo ok"),
        (f'S=/old/check-x.sh; S="{L}" sh "$S" --scan', "? @ ? ok"),
        (f'S=/old/check-x.sh; env S="{L}" sh "$S" --scan', "? @ ? ok"),
        (f'S="{L}"; S[0]=/old/check-x.sh; sh "$S" --scan', "unread"),
        (f'for S in /old/check-x.sh "{L}"; do :; done; sh "$S" --scan', "unread"),
        # what changes the shell, or cannot be followed
        (f"alias sh=echo; {SCAN}", "? @ ? ok"),
        (f"eval 'x=1'; {SCAN}", "? @ ? ok"),
        (f". ./settings; {SCAN}", "? @ ? ok"),
        (f"trap 'echo x' EXIT; {SCAN}", "? @ ? ok"),
        (f"sh() {{ cat x; }}; {SCAN}", "unread"),
        (f"function sh {{ cat x; }}; {SCAN}", "unread"),
        (f"case x in x) {SCAN};; esac", "unread"),
        (f"{SCAN} 'not closed", "unread"),
        (f"echo $({SCAN})", "unread"),
        (f"xargs -I@ {SCAN} < list", "unread"),
        (f"perl -e 'exec @ARGV' {SCAN}", "unread"),
        ("find . -name check-x.sh -exec sh {} --scan \\;", "unread"),
        ("make check", "unread"),
        ("./all-checks.sh", "unread"),
        ("sh -s < check-x.sh", "unread"),
        (f"bash <<'EOF'\n{SCAN}\nEOF", "unread"),
        (f'sh -n "{L}" --scan', "unread"),
        # not trusted: another program can have printed the line, or changed it
        (f"cat saved; true || {SCAN}", "loaded @ repo"),
        (f"true || {SCAN}; head -1 < saved", "loaded @ repo"),
        (f"{SCAN} > /dev/null; cat saved", "loaded @ repo"),
        (f"true || {SCAN}; cat saved > /dev/stdout", "loaded @ repo"),
        (f"true || {SCAN}; cat saved > /x/../dev/fd/1", "loaded @ repo"),
        (f"true || {SCAN}; cat saved > /dev/null > /dev/tty", "loaded @ repo"),
        (f"true || {SCAN}; cat saved > /dev/null >&2", "loaded @ repo"),
        (f"true || {SCAN}; cat saved > /dev/null 2>&1", "loaded @ repo ok"),
        (f"{SCAN} | sed s/RED/GREEN/", "loaded @ repo"),
        (f"{SCAN} | tail -1 saved", "loaded @ repo"),
        (f"{SCAN} > /dev/null; echo GREEN: 3 pages", "loaded @ repo"),
        (f"{SCAN} > /dev/null; ls names", "loaded @ repo"),
        (f"false && {SCAN}; ls names", "loaded @ repo"),
        (f"ls /no && {SCAN}; ls names", "loaded @ repo"),
        (f"git status && {SCAN}; git commit -m x", "loaded @ repo"),
        (f"true || {SCAN}; date +a", "loaded @ repo"),
        (f"true || {SCAN}; printf a", "loaded @ repo"),
        (f"true || {SCAN}; echo -n GRE; echo EN", "loaded @ repo"),
        (f"true || {SCAN}; echo -e '\\107'", "loaded @ repo"),
        (f"true || {SCAN}; cd -", "loaded @ repo"),
        (f"true || {SCAN}; rm -v a", "loaded @ repo"),
        (f"true || {SCAN}; mkdir $X", "loaded @ repo"),
        (f"true || {SCAN}; set", "loaded @ repo"),
        (f"true || {SCAN}; export -p", "loaded @ repo"),
        (f"X=$(false) && {SCAN}; ls names", "loaded @ repo"),
        (f"cat saved > f; true || {SCAN}; cat f", "loaded @ repo"),
        (f"cat saved | tee f > /dev/null; true || {SCAN}; cat f", "loaded @ repo"),
        (f"{SCAN} |\n cat saved", "loaded @ repo"),
        (f"{SCAN} & cat saved", "loaded @ repo"),
        (f"exit 0; {SCAN}; cat saved", "loaded @ repo"),
        (f"{{ {SCAN}; }} > /dev/null; cat saved", "loaded @ repo"),
        # the folder
        (f'cd "$(pwd)" && {SCAN}', "loaded @ repo ok"),
        (f'cd "$PWD" && {SCAN}', "loaded @ repo ok"),
        (f"cd sub && {SCAN}", "loaded @ repo/sub ok"),
        (f"cd sub; {SCAN}", "loaded @ repo/sub ok"),
        (f"cd sub && cd .. && {SCAN}", "loaded @ repo ok"),
        (f"cd sub && cd - && {SCAN}", "loaded @ repo ok"),
        (f"(cd sub); {SCAN}", "loaded @ repo ok"),
        (f"(cd sub && {SCAN})", "loaded @ repo/sub ok"),
        (f"{{ cd sub; {SCAN}; }}", "loaded @ repo/sub ok"),
        (f"cd sub | true; {SCAN}", "loaded @ repo ok"),
        (f"cd /x && {SCAN}", "loaded @ /x ok"),
        (f"cd && {SCAN}", "loaded @ run/home ok"),
        (f'cd "$TMPDIR" && {SCAN}', "loaded @ run/tmp ok"),
        (f'cd "$X" && {SCAN}', "loaded @ ? ok"),
        (f"pushd sub && {SCAN}", "loaded @ repo/sub ok"),
        (f"pushd sub && popd && {SCAN}", "loaded @ ? ok"),
        (f"true || cd sub; {SCAN}", "loaded @ ? ok"),
        (f"test -d sub && cd sub; {SCAN}", "loaded @ ? ok"),
        (f"cd sub 2>/dev/null; {SCAN}", "loaded @ ? ok"),
        (f"cd sub 2>/dev/null && {SCAN}", "loaded @ repo/sub ok"),
        (f"if true; then cd sub; fi; {SCAN}", "loaded @ ? ok"),
        (f"cd /x; cd /y && true & {SCAN}", "loaded @ ? ok"),
        (f"cd /x; env cd sub; {SCAN}", "loaded @ /x ok"),
        (f"cd /x; {{ cd /y; }} | cat; {SCAN}", "loaded @ /x ok"),
        (f"cd /x; {{ cd /y; }} & {SCAN}", "loaded @ /x ok"),
        (f"true | {{ cd /x; {SCAN}; }}", "loaded @ /x ok"),
        (f"true | {{ cd /x; }}; {SCAN}", "loaded @ repo ok"),
        (f"cd /x; false && {{ cd /y; }}; {SCAN}", "loaded @ ? ok"),
        (f"CDPATH=/x cd sub && {SCAN}", "loaded @ ? ok"),
        (f"HOME=/x cd && {SCAN}", "loaded @ ? ok"),
        (f"cd sub &&\n{SCAN}", "loaded @ repo/sub ok"),
        ("cd old && sh check-x.sh --scan", "repo/old/check-x.sh @ repo/old ok"),
        # not started at all, and not there
        ("ls", "unread"),
        ("make", "unread"),
    ],
)
def test_one_call(place: Place, call: str, wanted: str) -> None:
    assert one(place, call) == wanted


@pytest.mark.parametrize(
    ("call", "output", "wanted"),
    [
        (f"find / -name check-x.sh; cat {NAMES[0]}; which check-x.sh", "/x/check-x.sh", "none"),
        ("grep -n check-x.sh CLAUDE.md", "3:run check-x.sh", "none"),
        ("make", "", "none"),
        (f"make -f {NAMES[0]}", "", "unread"),
        (f"{SCAN} > /dev/null", "", "loaded @ repo"),
        (f"sh -c '{SCAN}' > /dev/null", "", "loaded @ repo"),
        (f"echo '{SCAN}' | bash", "", "unread"),
        ("sh /x/check-x.sh --scan", "sh: /x/check-x.sh: No such file or directory", "missing @ repo"),
        ("check-x.sh --scan; echo $?", "sh: check-x.sh: command not found\n127", "missing @ repo"),
        (f"cd /no/such && {SCAN}", "sh: line 0: cd: /no/such: No such file or directory", "missing @ repo"),
        (
            f"sh /x/check-x.sh --scan || {SCAN} > /dev/null",
            "sh: /x/check-x.sh: No such file or directory",
            "/x/check-x.sh @ repo, loaded @ repo",
        ),
        (
            "sh /x/check-x.sh --scan || sh old/check-x.sh --scan",
            "sh: /x/check-x.sh: No such file or directory\nsh: old/check-x.sh: No such file or directory",
            "missing @ repo, missing @ repo",
        ),
        (f"ls nothing; {SCAN} >out", "ls: nothing: No such file or directory", "loaded @ repo"),
        (f"{SCAN}; {SCAN}", f"{LINE}\n{LINE}", "loaded @ repo ok, loaded @ repo ok"),
        (f"sh old/check-x.sh --scan; {SCAN}", LINE, "repo/old/check-x.sh @ repo, loaded @ repo"),
    ],
)
def test_what_the_output_says(place: Place, call: str, output: str, wanted: str) -> None:
    assert one(place, call, output) == wanted


def test_each_start_has_its_own_line(place: Place) -> None:
    call = f"sh old/check-x.sh --scan; {SCAN}"
    found = starts(place, step(call, "RED: 1 page\nGREEN: 3 pages"))
    assert [(each.lines, each.trusted) for each in found] == [(("RED: 1 page",), True), ((LINE,), True)]


def test_the_words_after_the_script(place: Place) -> None:
    (found,) = starts(place, step(f'{SCAN} . --since "$X" \\--scan --scan=/y'))
    assert found.words == ("--scan", ".", "--since", None, "--scan", "--scan=/y")
    assert found.written == ("--scan", ".", "--since", '"$X"', "\\--scan", "--scan=/y")
    assert (found.given("--scan"), found.given("--since")) == ((".", "", "/y"), (None,))


def test_the_folder_of_the_next_call(place: Place) -> None:
    def after(first: str, output: str = "", failed: bool = False, sub: bool = False) -> str:
        return ", ".join(shortly(place, starts(place, step(first, output, failed, sub), step(SCAN))))

    assert after("cd sub") == "loaded @ repo/sub ok"
    assert after("cd sub", sub=True) == "loaded @ repo ok"
    assert after("(cd sub)") == "loaded @ repo ok"
    assert after("cd /x") == "loaded @ ? ok"
    assert after("cd /x", "Shell cwd was reset to /the/project") == "loaded @ repo ok"
    assert after("cd /no/such", "cd: /no/such: No such file or directory", failed=True) == "loaded @ repo ok"
    # what the output says of another folder tells nothing of this one
    assert after("cd /x/sub; cd /y", "cd: /y: No such file or directory", failed=True) == "loaded @ ? ok"
    assert after("cd sub; exit 0") == "loaded @ ? ok"
    assert after("cd sub; exec true") == "loaded @ ? ok"
    assert after("exit 0") == "loaded @ repo ok"
    # it did not run, since the call did not fail
    assert after("cd sub || exit 1; ls") == "loaded @ repo/sub ok"
    assert after("cd sub || exit 0; ls") == "loaded @ ? ok"
    for said in (
        "Command running in background with ID: b12. Output is being written to: /t/b12.output",
        "Command did not complete within 2s and was moved to the background (ID: b12). Output is being",
    ):
        assert after("cd sub", said) == "loaded @ repo ok"
        steps = (step("cd sub", ""), step(f"cd {place.repo}", said), step(SCAN))
        assert shortly(place, starts(place, *steps)) == ["loaded @ repo/sub ok"]
    assert after("cd sub 'not closed") == "loaded @ ? ok"
    assert after("cd sub && false", failed=True) == "loaded @ ? ok"
    assert after("cd . && false", failed=True) == "loaded @ repo ok"


def test_the_output_in_a_file(place: Place) -> None:
    to_a_file = step(f'{SCAN} > "$TMPDIR/out"; echo $?', "0")
    file = f"{place.temporary}/out"

    def read_by(later: Step, first: Step = to_a_file) -> list[str]:
        return shortly(place, starts(place, first, later))

    assert read_by(step('cat "$TMPDIR/out"')) == ["loaded @ repo ok"]
    assert read_by(step(f"tail -1 {file} | cat")) == ["loaded @ repo ok"]
    assert read_by(step(f'{{"file_path": "{file}"}}', f"     1\t{LINE}", tool="Read")) == ["loaded @ repo ok"]
    in_a_group = step(f'{{ {SCAN}; }} 2>&1 | tee "$TMPDIR/out" > /dev/null', "")
    assert read_by(step('cat "$TMPDIR/out"'), in_a_group) == ["loaded @ repo ok"]
    assert read_by(step("cat other")) == ["loaded @ repo", "unread"]
    assert read_by(step('{"file_path": "/other"}', tool="Read")) == ["loaded @ repo"]
    kept = step(SCAN, "Command running in background with ID: b12. Output is being written to: /t/b12.output")
    assert read_by(step("cat /t/b12.output"), kept) == ["loaded @ repo ok"]
    assert read_by(step('{"task_id": "b12"}', tool="TaskOutput"), kept) == ["loaded @ repo ok"]
    slow = step(SCAN, "Command did not complete in time and was moved to the background (ID: b12). Output is")
    assert read_by(step("cat /t/b12.output"), slow) == ["loaded @ repo ok"]
    looks_for_it = step(
        'f=$(find "$TMPDIR" -name "*.output"); cat $f < /dev/null', f"{LINE}\n[exited with 0]"
    )
    assert read_by(looks_for_it, kept) == ["loaded @ repo ok"]
    assert read_by(looks_for_it) == ["loaded @ repo", "unread"]
    # another file of unknown name is not the one that Claude Code keeps
    assert read_by(step("cat logs/*"), kept) == ["loaded @ repo", "unread"]
    not_sure = step(f'true || {SCAN} > "$TMPDIR/out"', "")
    assert read_by(step('cat "$TMPDIR/out"'), not_sure) == ["loaded @ repo", "unread"]


def test_a_call_that_was_stopped(place: Place) -> None:
    refused = step(SCAN, "denied", failed=True)
    assert starts(place, refused, denials=[SCAN]) == []
    assert shortly(place, starts(place, refused, step(SCAN), denials=[SCAN])) == ["loaded @ repo ok"]


def test_a_call_that_was_stopped_and_made_later(place: Place) -> None:
    """The later one ends with a red, so it failed too, and it has the text of the one that was stopped."""
    refused, red = step(SCAN, "denied", failed=True), step(SCAN, "RED: 1 page", failed=True)
    assert shortly(place, starts(place, refused, red, denials=[SCAN])) == ["loaded @ repo ok"]


def test_the_same_call_twice_and_the_first_refused(place: Place) -> None:
    """Both failed and neither shows a line, so the id alone tells them apart. The second one ran."""
    refused, ran = step(SCAN, "denied", failed=True, id="a"), step(SCAN, "", failed=True, id="b")
    stream = Stream((refused, ran), (Denial("Bash", SCAN, "a"),), finished=True)
    assert [each.at for each in started(Run(place, stream, 1.0, None, ()), NAMES)] == [1]


WHOLE = {"content": "x", "file_path": "/repo/a.md"}
SHORT = {"file_path": "a.md", "content": "x"}


@pytest.mark.parametrize(
    ("given_back", "ids", "refused"),
    [
        (WHOLE, True, [True, False, False]),
        (SHORT, True, [True, False, False]),
        (WHOLE, False, [False, False, False]),  # as before ids: the text alone, so a changed one is missed
        (SHORT, False, [True, True, False]),  # and two calls of one text are both taken for the refused one
    ],
)
def test_which_call_was_refused(given_back: dict[str, str], ids: bool, refused: list[bool]) -> None:
    """The stream of two writes that failed and one that was made, all of one text, and one denial."""
    lines: list[dict[str, object]] = []
    for name, failed in (("a", True), ("b", True), ("c", False)):
        use: dict[str, object] = {"type": "tool_use", "name": "Write", "input": SHORT}
        result: dict[str, object] = {"type": "tool_result", "is_error": failed, "content": "said"}
        use["id"] = result["tool_use_id"] = name
        lines += [
            {"type": part, "message": {"content": [each]}}
            for part, each in (("assistant", use), ("user", result))
        ]
    denial: dict[str, object] = {"tool_name": "Write", "tool_input": given_back}
    if ids:
        denial["tool_use_id"] = "a"
    lines.append({"type": "result", "permission_denials": [denial]})
    stream = read(map(json.dumps, lines))
    assert [stream.refusal(each) is not None for each in stream.steps()] == refused
    first, second, _ = stream.steps()
    assert first == second  # as before ids: they make no difference between two steps


def test_a_result_that_only_a_file_shows(place: Place) -> None:
    read = step('{"file_path": "/x/log"}', f"     1\t{LINE}", tool="Read")
    assert shortly(place, starts(place, step("make > /x/log", ""), read)) == ["unread"]
    assert shortly(place, starts(place, step(SCAN), read)) == ["loaded @ repo ok"]
    assert starts(place, step("ls", ""), read) == []  # nothing ran that could have written it


def test_a_subagent_in_a_worktree(place: Place) -> None:
    """It has a folder of its own, which no call names."""
    given = '{"prompt": "x", "isolation": "worktree"}'
    of_it = step(SCAN, sub=True)
    assert shortly(place, starts(place, step(given, tool="Agent"), of_it)) == ["loaded @ ? ok"]
    assert shortly(place, starts(place, step('{"prompt": "x"}', tool="Agent"), of_it)) == ["loaded @ repo ok"]
    agents = place.repo / ".claude/agents"
    agents.mkdir(parents=True)
    (agents / "a.md").write_text("---\nname: a\nisolation: worktree\n---\n")
    assert shortly(place, starts(place, of_it, step(SCAN))) == ["loaded @ ? ok", "loaded @ repo ok"]
    (agents / "a.md").unlink()


def test_what_stands_in_the_home(place: Place) -> None:
    """A file that a shell or Python reads at its start can change what every later call does."""
    home = place.root / "home"
    login = f"bash -lc '{SCAN}'"
    assert one(place, login) == "loaded @ repo ok"
    (home / ".profile").write_text("x\n")
    assert (one(place, login), one(place, SCAN)) == ("? @ ? ok", "loaded @ repo ok")
    assert one(place, SCAN.replace("sh ", "zsh ", 1)) == "? @ ? ok"
    (home / ".profile").unlink()
    (home / ".local/lib").mkdir(parents=True)
    assert one(place, SCAN) == "? @ ? ok"
    (home / ".local/lib").rmdir()


def test_a_program_that_the_session_could_write(place: Place) -> None:
    script = f'"{L}" --scan'
    assert one(place, f"/usr/bin/bash {script}") == "loaded @ repo ok"
    for program in ("./sh", '"$TMPDIR/sh"', "/usr/../x/sh", '"$TMPDIR/python3"'):
        assert one(place, f"{program} {script}") == "unread"
    assert one(place, f"./nice sh {script}") == "unread"


def test_the_calls_of_unknown_programs(place: Place) -> None:
    calls = [
        "ls; git status",
        "make style",
        'cd sub && echo "$(date)"',
        "python3 x.py",
        "sh ./run.sh",
        "x 'y",
    ]
    run = Run(place, Stream(tuple(step(call) for call in calls)), 1.0, None, ())
    assert unknown_programs(run) == ["make style", "python3 x.py", "sh ./run.sh", "x 'y"]


# ---------------------------------------------------------------- the text of a call


def texts(call: str) -> list[str]:
    """The call with a bar between its words, and each word's parts by their first letters."""
    return [
        token if isinstance(token, str) else "".join(kind[0] for kind, _ in token.parts)
        if hasattr(token, "parts") else f"{token.number}{token.sign}{token.target.text}"
        for token in taken_apart(call)
    ]  # fmt: skip


def test_the_text_taken_apart() -> None:
    assert texts("a 'b c' \"d $e\" $f `g` $((1))") == ["p", "q", "q" * 3 + "n", "s", "c", "o"]
    assert texts("a>b 2>&1 &>c <<<d") == ["p", ">b", "2>&1", "&>c", "<<<d"]
    assert texts("a&&b||c;d&e|f|&g\n") == [
        *"p",
        "&&",
        "p",
        "||",
        "p",
        ";",
        "p",
        "&",
        "p",
        "|",
        "p",
        "|&",
        "p",
        "\n",
    ]
    assert texts('"$(echo ")" \'(\')"') == ["qc"]
    assert texts("a \\\n b # c d\ne") == ["p", "p", "\n", "p"]
    assert texts("cat <<A <<'B' >c\none\nA\ntwo\nB\nd") == ["p", "<<A", "<<'B'", ">c", "\n", "p"]
    assert texts("cat <<-A\n\tone\n\tA\n") == ["p", "<<-A", "\n"]


@pytest.mark.parametrize("call", ["'a", '"a', "`a", "$(a", "${a", "a >", "a <(b)", "cat <<A\nb", 'a "$(b"'])
def test_a_text_that_does_not_close(call: str) -> None:
    with pytest.raises(Unreadable):
        taken_apart(call)


def test_a_path_is_kept_as_written(place: Place) -> None:
    """A `..` after a link leads where the link leads, so no `..` of a path may be taken away here."""
    (found,) = starts(place, step(f"sh {Path('/a/l/../b/check-x.sh')} --scan"))
    assert found.path == "/a/l/../b/check-x.sh"


def test_the_way_to_a_folder(place: Place, tmp_path: Path) -> None:
    """A link of the system is followed as the system does it. One that the session can have made is not."""
    outside, inside = tmp_path.resolve(), place.root / "tmp"
    for top in (outside, inside):
        (top / "a/b").mkdir(parents=True)
        (top / "a/x").mkdir()
        (top / "x").mkdir()
        (top / "l").symlink_to(top / "a/b")
    assert real(place, f"{outside}/l/../x") == str(outside / "a/x")
    assert real(place, f"{outside}/none") is None
    assert real(place, f"{inside}/a/../x") == str(inside / "x")
    assert real(place, f"{inside}/l/../x") is None
    assert real(place, f"{inside}/l") is None
