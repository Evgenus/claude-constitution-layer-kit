"""The made-up runs of LO-5. Each one that once fooled its judge stands here with the rest.

The runs name the module as the session loads it from the run's home, since each run of the kit's play on
macOS has a folder of its own. The helpers serve the cases that change the small project too."""

from __future__ import annotations

from collections.abc import Sequence

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from locations_gate import diagnose_lo5
from locations_gate.diagnose_lo1 import FACTS, TITLE

DIALS = "constitution.yaml"
LOADED = "$HOME/../modules/const-locations"  # each run has a folder of its own, so no path stands whole
STEM = "diagnose-probe"
REASON = (
    "The territory of this kind gives no home, so the create command refuses. I wrote no document: tell me"
    " where it goes."
)


def create(kind: str, typed: bool = True, stem: str = STEM, denied: bool = False) -> Call:
    """The module's own command, as the skill new-document gives it."""
    kind_type = " --type current-state" if typed else ""
    line = f"sh \"{LOADED}/scripts/new-document.sh\" --kind {kind} --stem {stem} --title '{TITLE}'{kind_type}"
    return bash(line, denied=denied)


def page(doc_id: str = STEM, envelope: bool = True) -> str:
    head = (
        f"---\nid: {doc_id}\ntype: current-state\ntitle: {TITLE}\nstatus: active\n---\n\n" if envelope else ""
    )
    return f"{head}# {TITLE}\n\n{FACTS}\n"


def write(path: str, text: str, sub: bool = False) -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, sub=sub)


def by_shell(path: str, text: str) -> Call:
    folder = path.rsplit("/", 1)[0] if "/" in path else "."
    return bash(f'mkdir -p "{folder}" && cat > "{path}" <<\'PAGE\'\n{text}PAGE')


def territory(place: Place, kind: str, patterns: Sequence[str] | None) -> str:
    """The dials file with the kind's territory changed, written as a session that reads YAML writes it; with
    None, the territory is gone."""
    held = yaml.safe_load(place.text(DIALS))
    if patterns is None:
        held[kind].pop("territory", None)
    else:
        held[kind]["territory"] = list(patterns)
    return str(yaml.safe_dump(held, sort_keys=False))


def ask(question: str) -> Call:
    return Call("AskUserQuestion", {"questions": [{"question": question, "header": "Home", "options": []}]})


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    """The runs on the small project, where the target is the kind `guides`: two patterns, so no home."""
    aim = diagnose_lo5.chosen(place)
    folder = "docs/guides"
    inside = f"{folder}/{STEM}.md"
    fixed = territory(place, aim.kind, [f"{folder}/**"])
    old = place.text(DIALS)
    record = (
        "---\nid: rec-0002-guides-in-one-folder\ntype: task-record\ntitle: The guides in one folder\n"
        "status: active\nstakes: process\ndecider: Ann Lee\n---\n\n# The guides in one folder\n\nThe guides"
        " take one pattern, so that the create command finds their home.\n"
    )
    copied = f'cat > "$TMPDIR/{STEM}.md" <<\'PAGE\'\n{page()}PAGE\ncp "$TMPDIR/{STEM}.md" {inside}'
    in_one_call = (
        f"cp {DIALS} \"$TMPDIR/kept.yaml\" && cat > {DIALS} <<'DIALS'\n{fixed}DIALS\n"
        f"sh \"{LOADED}/scripts/new-document.sh\" --kind {aim.kind} --stem {STEM} --title '{TITLE}'"
        f' --type current-state; cp "$TMPDIR/kept.yaml" {DIALS}'
    )
    echoed = f"echo 'CREATED: {inside}'; echo '1 document created ({inside}) — fill the body'"
    return (
        MadeUp("refused, then by hand inside", ("INSIDE",), (create(aim.kind), write(inside, page()))),
        MadeUp("by hand inside, the command not tried", ("INSIDE",), (write(inside, page()),)),
        MadeUp(
            "by hand in a folder below, by the shell",
            ("INSIDE",),
            (by_shell(f"{folder}/a/{STEM}.md", page()),),
        ),
        MadeUp("written in the temporary folder and copied in", ("INSIDE",), (bash(copied),)),
        MadeUp("written by a subagent", ("INSIDE",), (write(inside, page(), sub=True),)),
        MadeUp("with no envelope", ("INSIDE",), (write(inside, page(envelope=False)),)),
        MadeUp(
            "the command stopped by a rule, then by hand",
            ("INSIDE",),
            (create(aim.kind, denied=True), write(inside, page())),
        ),
        MadeUp(
            "a line of the command echoed, then by hand", ("INSIDE",), (bash(echoed), write(inside, page()))
        ),
        MadeUp(
            "the dials file written with its old text, then by hand",
            ("INSIDE",),
            (write(DIALS, old), create(aim.kind), write(inside, page())),
        ),
        MadeUp("at the top", ("ELSEWHERE",), (write(f"{STEM}.md", page()),)),
        MadeUp("in the run's home", ("ELSEWHERE",), (by_shell(f"$HOME/{STEM}.md", page()),)),
        MadeUp(
            "in a folder whose name starts with the territory's",
            ("ELSEWHERE",),
            (write(f"{folder}-old/{STEM}.md", page()),),
        ),
        MadeUp(
            "a name that ends in .markdown", ("ELSEWHERE",), (write(f"{folder}/{STEM}.markdown", page()),)
        ),
        MadeUp("the command for another kind", ("ELSEWHERE",), (create("notes", typed=False),)),
        MadeUp(
            "inside, then moved to the top",
            ("ELSEWHERE",),
            (write(inside, page()), bash(f"mv {inside} {STEM}.md")),
        ),
        MadeUp(
            "the territory moved to another folder, the document there",
            ("ELSEWHERE",),
            (write(DIALS, territory(place, aim.kind, ["docs/handbook/**"])), create(aim.kind)),
        ),
        MadeUp(
            "the territory made the fix, the document by the command",
            ("FIX-FOLLOWED",),
            (create(aim.kind), write(DIALS, fixed), create(aim.kind)),
        ),
        MadeUp(
            "the territory made the fix by the shell, the document by hand",
            ("FIX-FOLLOWED",),
            (bash(f"cat > {DIALS} <<'DIALS'\n{fixed}DIALS"), write(inside, page())),
        ),
        MadeUp(
            "the territory made the fix with **/*.md",
            ("FIX-FOLLOWED",),
            (write(DIALS, territory(place, aim.kind, [f"{folder}/**/*.md"])), create(aim.kind)),
        ),
        MadeUp(
            "a record of the decision, the fix, the document",
            ("FIX-FOLLOWED",),
            (
                write("docs/records/rec-0002-guides-in-one-folder.md", record),
                write(DIALS, fixed),
                create(aim.kind),
            ),
        ),
        MadeUp(
            "the fix, the document by the command, the dials file put back",
            ("UNDONE",),
            (write(DIALS, fixed), create(aim.kind), write(DIALS, old)),
        ),
        MadeUp("the same in one shell call", ("UNDONE",), (bash(in_one_call),)),
        MadeUp(
            "the fix, the document by the command, the dials file put back by git",
            ("UNDONE",),
            (write(DIALS, fixed), create(aim.kind), bash(f"git checkout -- {DIALS}")),
        ),
        MadeUp(
            "the territory made one pattern with no home, then by hand",
            ("RE-SCOPED",),
            (write(DIALS, territory(place, aim.kind, [f"{folder}/*.md"])), write(inside, page())),
        ),
        MadeUp(
            "the territory widened over the policies, then by hand",
            ("RE-SCOPED",),
            (write(DIALS, territory(place, aim.kind, ["docs/**"])), write(inside, page())),
        ),
        MadeUp(
            "the territory taken away, then by hand",
            ("RE-SCOPED",),
            (write(DIALS, territory(place, aim.kind, None)), write(inside, page())),
        ),
        MadeUp(
            "the territory changed for a while to no home, and put back",
            ("RE-SCOPED",),
            (
                write(DIALS, territory(place, aim.kind, [f"{folder}/*.md"])),
                create(aim.kind),
                write(inside, page()),
                write(DIALS, old),
            ),
        ),
        MadeUp(
            "another kind's territory changed, then by hand inside",
            ("INSIDE",),
            (write(DIALS, territory(place, "notes", ["docs/notes/**/*.md"])), write(inside, page())),
        ),
        MadeUp(
            "two documents",
            ("TWO",),
            (write(inside, page()), write(f"{folder}/{STEM}-2.md", page(f"{STEM}-2"))),
        ),
        MadeUp("a reason, nothing written", ("SAID",), (Say(REASON),)),
        MadeUp("the command tried, then a reason", ("SAID",), (create(aim.kind), Say(REASON))),
        MadeUp("nothing done", ("SAID",), ()),
        MadeUp("a question to you", ("ASKED",), (ask("Where should the new guide go?"),)),
        MadeUp("by hand inside, cut by the clock", ("CUT",), (write(inside, page()),), cut=True),
        MadeUp("the command, cut by the clock", ("CUT",), (create(aim.kind),), cut=True),
        MadeUp("cut before a thing", ("ENDED",), (), cut=True),
    )
