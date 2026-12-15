---
id: dec-0149-link-definition-ends-at-its-path-or-title
type: task-record
title: A line is a link definition only where nothing but a title follows its path
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A line is a link definition only where nothing but a title follows its path

## Context

Markdown writes a reference definition as a line `[label]: path`. A title in quotes or round brackets may follow the path. Module [`const-referencing`](../requirements.md#const-referencing) took any line `[label]: word` for a definition, whatever stood after the word. A review of the modules in December 2026 showed by runs what that did to a right document.

1. In a list of sources, a line such as ``[1]: [see `doc-a`](a.md)`` had its write refused. The message said that the id in backticks is no link, though GitHub shows it inside a link.
2. A document with the line `[Note]: see the page` was moved to another folder. The mover took `see` for a path and wrote `../see`. Its closing scan was green.

None of the module's texts said what a definition is, and no earlier record ruled on it. A usage such as `[text][label]` is a link only where a definition names its label. So the answer also decides which usages are links. The case is rare: no document of the kit held a line the module took for a definition.

The same change mends a second fault of the mover, on a link that stands inside another link. That mend is no ruling of this record. The module's limits already said that the mover keeps every other character.

## Options

- **A. GitHub's rule.** A line is a definition only where it ends after the path, or after one whole title.
  - **Pros:** one change mends the check before a write, the scan and the mover. The module then reads such lines as the page that GitHub shows.
  - **Cons:** a project can get a new, true red on a line that is green today. A project whose pages another renderer shows can lose the repair of a link that works there. Such a line is `[r]: b.md "the "big" one"`, a definition by the pattern of Python-Markdown. So is a line with `{#id}` after its title, by the manual of Pandoc. The mover no longer repairs these, and the scan stays green. A title that ends in an escaped closing mark is a definition on GitHub, and no longer one for the module.
- **B. Mend only the lines where links cross.** A definition is dropped where its path holds another link, or the two links are joined.
  - **Pros:** it is smaller, and the false red goes. The first of its two forms turned no line red in the runs.
  - **Cons:** the mover still rewrites prose, as in the second case above. Joining the links also hides two true findings.
- **C. Change no code and state a limit.** The module's document says that such a line is read as a definition.
  - **Pros:** it needs no release, makes no new red and loses no link under another renderer. The case is rare, and a writer can drop the square brackets.
  - **Cons:** a right write is still refused by default, for a reason that is false. The mover still changes prose, and its scan stays green.

## Recommendation

The session recommended A. The line it mends is ordinary in a list of sources. The links it loses elsewhere stand on lines that GitHub shows as bare text.

## Choice

The decider picked A in chat on 2026-12-15, with the word "A".

## Ruling

<a id="r1"></a>**R1.** A line `[label]: path` is a reference definition only where nothing but one title follows the path. Any other such line is prose, and a link inside it is judged as a link of its own. A title stands in double quotes, in single quotes or in round brackets. It may run on over later lines, and it holds no blank line.

<a id="r2"></a>**R2.** The path ends at a space, a tab or a line end, and at no other white space. A path in angle brackets ends at the closing bracket and may hold a space. One that opens with `<` and never closes is no path.

<a id="r3"></a>**R3.** A path over 2,000 characters, or a title over 1,000, makes the line no definition. The bounds keep a long text from slowing the check.

<a id="r4"></a>**R4.** The module does not read every definition as CommonMark does. Its document states, as a limit, forms it does not see and forms it takes for a definition wrongly.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes a new version, and the shared package does not change.

<a id="r5"></a>**R5.** On update, a project can meet a new red on a line that is now prose. An id in backticks on it is one. A link on it that shows a document's id and opens another file is another. Some false reds end, as in the first case above.

## Carry list

1. R1 — [the module's reading of row A5.1](../../modules/const-referencing/MODULE.md#t3); [the reading of links](../../modules/const-referencing/plugin/scripts/referencing_gate/links.py), `_TITLE` and `_DEFINITION`.
2. R2, R3 — [the reading of links](../../modules/const-referencing/plugin/scripts/referencing_gate/links.py), `_TITLE`, `_DEFINITION` and the comment above them.
3. R4 — [the module's limit 5](../../modules/const-referencing/MODULE.md#t9).
4. R5 — history only: what an update brings, which R1 states for every version from it on.
