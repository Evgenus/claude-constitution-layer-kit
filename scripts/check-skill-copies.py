#!/usr/bin/env python3
"""Kit check, never shipped in a module: the modules' copies of the skill `diagnose` agree where they say the
same.

The copies are `modules/<module>/plugin/skills/diagnose/SKILL.md`. Each is cut into blocks: a key of the
frontmatter, a heading, a paragraph, a list item, a table row, a fenced block. The module's own name reads as
`{module}` in all of them. How a paragraph or an item wraps makes no difference, save where a wrapped line
starts as an item, a table row or a heading does: it is then read as one, and the finding shows it cut.

A block is common when MORE THAN HALF of the copies hold it: 7 of 12, 2 of 3. A half is not enough, so
where 6 copies say one thing and 6 another, both wordings are red. A block is common twice only where more
than half hold it twice. A copy that lacks a common block is red, and so is a block that a copy holds and
that is not common. A block worded otherwise is both, so it gives two findings.

`scripts/skill-copies-allowed.toml` lets a difference stand. An entry names the module, the opening words of
the block, the block's digest, as the finding prints it, and the reason. The digest ties the entry to the
exact words, so any change of them is red again. An entry that matches no difference is red too.

What the gate cannot see: words that are wrong in every copy, or in most of them, since most is all that says
what is right; a part that no wording holds in most copies, such as a step each copy words for its own module,
so a copy without that part is green; the order of the blocks, how deep an item is nested and the heading a
block stands under; whether a copy's words are true of its module; and a module that has no copy.

Modes:  no arguments   judge the kit;
        --self-test    prove the check on throwaway kits.
Exit:   0 green; 2 a finding; 1 the check could not run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import tomllib
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from kit_check import EXIT_BROKEN, EXIT_GREEN, EXIT_RED, Broken, Check, Finding, Tally, at, captured, read
from kit_check import report as verdict
from kit_module_doc import DocumentError, module_folders

CHECK = Check("check-skill-copies", "0 copies examined", errors=(DocumentError,))
KIT = Path(__file__).resolve().parent.parent
COPY = "modules/{}/plugin/skills/diagnose/SKILL.md"
ALLOWED = "scripts/skill-copies-allowed.toml"
NAME = "{module}"
FENCES = ("```", "~~~")
ALONE = re.compile(r"#{1,6} |\|")  # a heading or a table row: a block of its own line
ITEM = re.compile(r"(?:[-*+]|\d+[.)]) ")
OPENING = 40  # the characters of a block that the entry a finding prints names it by
KEYS = {"module", "block", "digest", "reason"}
NO_REASON = "<why the difference is meant, in one line>"
WHY = "a mend made in one copy and not in the others leaves a module's users with the old words"

Block = tuple[str, int]  # the text of a block, and the line it starts at
Entry = tuple[str, str, str]  # the module, the opening words and the digest


def blocks(text: str) -> list[Block]:
    """The blocks of one copy, in their order."""
    lines = text.split("\n")
    matter = lines.index("---", 1) if lines[0] == "---" and "---" in lines[1:] else -1  # its closing line
    found: list[Block] = []
    held: list[str] = []
    first = 0
    fence = ""  # the mark of the fenced block that is open

    def close() -> None:
        if held:
            found.append((("\n" if held[0].startswith(FENCES) else " ").join(held), first))
            held.clear()

    for index, line in enumerate(lines):
        bare = line.strip()
        inside = index < matter
        edge = matter > 0 and index in (0, matter)
        if edge or not fence and (not bare or bare.startswith(FENCES)):
            close()
        elif not fence and (not line.startswith(" ") if inside else ALONE.match(bare) or ITEM.match(bare)):
            close()
        if edge or not (bare or fence):
            continue
        first = first if held else index + 1
        held.append(line if fence else bare)
        if fence:
            if bare.startswith(fence):
                fence = ""
                close()
        elif not inside and bare.startswith(FENCES):
            fence = bare[:3]
        elif not inside and ALONE.match(bare):
            close()
    close()
    return found


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def allowed(root: Path) -> list[Entry]:
    """The module, the opening words and the digest of each entry of the list."""
    form = f"fix: give {ALLOWED} entries `[[allowed]]`, each with `module`, `block`, `digest` and `reason`"
    try:
        held = tomllib.loads(read(root, ALLOWED))
    except tomllib.TOMLDecodeError as bad:
        raise Broken(f"{ALLOWED} is no TOML: {bad} — {form}") from bad
    entries = held.pop("allowed", [])
    if held or not isinstance(entries, list):
        raise Broken(f"{ALLOWED} holds something other than entries — {form}")
    out = []
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != KEYS:
            raise Broken(f"entry {number} of {ALLOWED} has other keys — {form}")
        if not all(isinstance(value, str) and value.strip() for value in entry.values()):
            raise Broken(f"entry {number} of {ALLOWED} has an empty value or one that is no text — {form}")
        if entry["reason"] == NO_REASON:
            raise Broken(
                f"entry {number} of {ALLOWED} has the reason that the check prints as a blank"
                " — fix: write there why the difference is meant"
            )
        out.append((entry["module"], entry["block"], entry["digest"]))
    return out


def copies(root: Path) -> dict[str, list[Block]]:
    """The blocks of each module's copy, its own name read as `{module}`."""
    found = {}
    for folder in module_folders(root):
        path = COPY.format(folder.name)
        if (root / path).is_file():
            own = re.compile(re.escape(folder.name) + r"(?![a-z0-9-])")
            found[folder.name] = blocks(own.sub(NAME, read(root, path)))
    if not found:
        raise Broken(
            f"no {COPY.format('<module>')} was found — fix: run the check from a checkout of the kit"
        )
    return found


def common(counts: Sequence[Counter[str]]) -> Counter[str]:
    """Each block that more than half of the copies hold, as often as more than half of them hold it."""
    most: Counter[str] = Counter()
    for text in dict.fromkeys(text for each in counts for text in each):
        # in falling order, the number at this place is reached by more than half of the copies
        most[text] = sorted((each[text] for each in counts), reverse=True)[len(counts) // 2]
    return +most


def entry_of(module: str, text: str) -> str:
    values = {"module": module, "block": text[:OPENING], "digest": digest(text)}
    lines = [f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in values.items()]
    return "\n".join(["[[allowed]]", *lines, f'reason = "{NO_REASON}"'])


def finding(module: str, text: str, place: str, what: str, fix: str) -> Finding:
    entry = f"where the difference is meant, add to {ALLOWED}:\n{entry_of(module, text)}"
    return Finding(place, f"{what}:\n{text}", WHY, f"{fix}; {entry}")


def differences(found: dict[str, list[Block]]) -> list[tuple[str, str, Finding]]:
    """The module, the block and the finding of each difference from the common text."""
    counts = {module: Counter(text for text, _ in each) for module, each in found.items()}
    most = common(list(counts.values()))
    out = []
    for module, have in counts.items():
        path = COPY.format(module)
        lacking = most - have
        for text in lacking:
            other = next(name for name, held in counts.items() if held[text] >= most[text])
            fix = f"write the block here as {COPY.format(other)} has it"
            fix += f", with {module} in the place of {NAME}" if NAME in text else ""
            out.append(
                (module, text, finding(module, text, path, "lacks a block that most copies hold", fix))
            )
        for text in have - most:
            place = at(path, [line for held, line in found[module] if held == text][-1])
            what = "holds a block that most copies do not"
            fix = "word it as a block that this copy lacks, or take it out" if lacking else "take it out"
            out.append((module, text, finding(module, text, place, what, fix)))
    return out


def stale(entry: Entry) -> Finding:
    module, opening, sum_ = entry
    named = f"the entry for {module}, block {json.dumps(opening, ensure_ascii=False)}, digest {sum_},"
    return Finding(
        ALLOWED,
        f"{named} matches no difference",
        "a list with dead entries hides which differences are live",
        "take the entry out; where the block's words changed, take the entry that its finding prints",
    )


def judge(root: Path) -> int:
    found = copies(root)
    entries = allowed(root)
    unused = list(entries)
    findings = []
    for module, text, told in differences(found):
        of_it = (each for each in unused if each[0] == module and each[2] == digest(text))
        match = next((each for each in of_it if text.startswith(each[1])), None)
        if match:
            unused.remove(match)
        else:
            findings.append(told)
    findings += [stale(entry) for entry in unused]
    counts = f"{len(found)} copies examined, {len(entries)} difference(s) allowed"
    return verdict(findings, f"the copies of the skill diagnose agree; {counts}", counts)


HEAD = "---\nname: diagnose\ndescription: >\n  Looks at {0}.\n  Only you.\n---\n\n# Diagnose {0}\n\n"
BODY = (
    "Run it\nfrom here.\n\n- ask one\n- ask two\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```sh\nls\n\nls\n```\n"
)
NAMES = ("const-a", "const-b", "const-c", "const-d")


def kit(root: Path, texts: Sequence[str | None], entries: str) -> Path:
    """A throwaway kit, one module per text; a text of None is a module with no copy."""
    for name, text in zip(NAMES, texts, strict=False):
        (root / "modules" / name).mkdir(parents=True)
        (root / "modules" / name / "MODULE.md").write_text(f"# {name}\n", encoding="utf-8")
        if text is not None:
            path = root / COPY.format(name)
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
    (root / "scripts").mkdir()
    (root / ALLOWED).write_text(entries, encoding="utf-8")
    return root


def self_test() -> int:
    tally = Tally()
    plain = [HEAD.format(name) + BODY for name in NAMES[:3]]
    with tempfile.TemporaryDirectory(prefix="skill-copies-self-") as folder:
        scratch = Path(folder).resolve()

        def run(texts: Sequence[str | None], entries: str = "") -> tuple[int, str]:
            root = kit(scratch / str(len(list(scratch.iterdir()))), texts, entries)
            return captured(lambda: CHECK.run(lambda: judge(root)))

        def green(case: str, texts: Sequence[str | None], entries: str = "") -> None:
            code, said = run(texts, entries)
            tally.judge(code == EXIT_GREEN and said.startswith("GREEN: "), case, said)

        def red(case: str, texts: Sequence[str | None], heads: Sequence[str], entries: str = "") -> str:
            """Red, the first line of each finding the given one, in this order, and no other finding."""
            code, said = run(texts, entries)
            firsts = [
                line for line in said.splitlines() if line.startswith(("RED: modules/", "RED: scripts/"))
            ]
            tally.judge(code == EXIT_RED and firsts == list(heads), case, said)
            return said

        def changed(old: str, new: str) -> list[str]:
            return [plain[0].replace(old, new), *plain[1:]]

        def lacks(name: str = "const-a") -> str:
            return f"RED: {COPY.format(name)}: lacks a block that most copies hold:"

        def holds(line: int, name: str = "const-a") -> str:
            return f"RED: {COPY.format(name)}:{line}: holds a block that most copies do not:"

        green("copies that differ by their module's name are green", plain)
        green("a paragraph wrapped otherwise is green", changed("Run it\nfrom", "Run\nit from"))
        green("a module with no copy is not seen", [*plain, None])
        red("a copy that lacks a list item is red", changed("- ask two\n", ""), [lacks()])
        said = red("a lacking heading is red", changed("# Diagnose const-a\n", ""), [lacks()])
        own = f"write the block here as {COPY.format('const-b')} has it, with const-a in the place of {NAME};"
        tally.judge(own in said, "the fix of a block that names the module says which name to write", said)
        red("a lacking table row is red", changed("| 1 | 2 |\n", ""), [lacks()])
        red("an added paragraph is red, with its line", changed("Run it", "More.\n\nRun it"), [holds(10)])
        red("a block held twice is red", changed("- ask two\n", "- ask two\n- ask two\n"), [holds(15)])
        for case, old, new, line in (
            ("a paragraph", "from here", "from there", 10),
            ("a key of the frontmatter", "Only you", "Only they", 3),
            ("a fenced block", "ls\n\nls", "ls\n\nrm", 20),
        ):
            red(f"{case} worded otherwise is red", changed(old, new), [lacks(), holds(line)])
        red(
            "another module's name stays as written", changed("Run it", "See const-b.\n\nRun it"), [holds(10)]
        )

        more = [text + "\nMore.\n" for text in plain[1:]]
        four = [*plain[:2], *(HEAD.format(name) + BODY + "\nMore.\n" for name in NAMES[2:])]
        red("what half of the copies hold is not common", four, [holds(26, name) for name in NAMES[2:]])
        red("what most hold is common, and the copy without it is red", [plain[0], *more], [lacks()])

        extra = changed("Run it", 'Say "more".\n\nRun it')
        said = red("a difference is red before it is allowed", extra, [holds(10)])
        tally.judge("fix: take it out;" in said, "a copy that lacks nothing is told no other wording", said)
        printed = said[said.index("[[allowed]]") : said.index("RED: 1 finding(s)")]
        entry = printed.replace(NO_REASON, "it is meant")
        green("the entry that a finding prints lets it stand, once it has a reason", extra, entry)
        gone = 'Say "more".'
        named = f"the entry for const-a, block {json.dumps(gone)}, digest {digest(gone)}"
        unmatched = f"RED: {ALLOWED}: {named}, matches no difference"
        red("an entry that matches nothing is red", plain, [unmatched], entry)
        red("an entry given twice is red", extra, [unmatched], entry + entry)
        other = changed("Run it", 'Say "more". Now.\n\nRun it')
        red("an entry holds for its own words alone", other, [holds(10), unmatched], entry)
        theirs = [plain[0], plain[1].replace("Run it", 'Say "more".\n\nRun it'), plain[2]]
        red("an entry holds for its own module alone", theirs, [holds(10, "const-b"), unmatched], entry)

        broken: list[tuple[str, Sequence[str | None], str, str]] = [
            ("a list that is no TOML", plain, "[", f"BROKEN: {ALLOWED} is no TOML"),
            ("an entry with other keys", plain, '[[allowed]]\nmodule = "const-a"\n', "BROKEN: entry 1 of "),
            ("an empty reason", extra, printed.replace(NO_REASON, " "), "BROKEN: entry 1 of "),
            (
                "the reason left as printed",
                extra,
                printed,
                f"BROKEN: entry 1 of {ALLOWED} has the reason that",
            ),
            ("another table", plain, "[other]\n", f"BROKEN: {ALLOWED} holds something other"),
            ("a kit with no copy", [None], "", f"BROKEN: no {COPY.format('<module>')} was found"),
        ]
        for case, texts, entries, first in broken:
            code, said = run(texts, entries)
            tally.judge(
                code == EXIT_BROKEN and said.startswith(first), f"{case} is BROKEN, never a pass", said
            )
    return tally.close()


def main(argv: list[str]) -> int:
    def judged(_: argparse.Namespace) -> int:
        return judge(KIT)

    return CHECK.main(argv, judged, self_test)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
