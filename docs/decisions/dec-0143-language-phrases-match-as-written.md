---
id: dec-0143-language-phrases-match-as-written
type: task-record
title: Project phrases of the language check match as written, with no boundary at a sign, and two simpler keys in two cases are refused
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Project phrases of the language check match as written, with no boundary at a sign, and two simpler keys in two cases are refused

A review of the modules in December 2026 found two faults in module [`const-language`](../requirements.md#const-language). It showed each by a run. The commits of this record's branch give the red and the green of each.

The first fault was in how the gate builds its rules. It handed each phrase of the dials `forbidden` and `simpler` to Vale as written. Vale reads such a phrase as a pattern, with a word boundary at each end. So `a.b` matched `axb`. A phrase such as `C++` stopped the whole check, with "vale could not run".

The second fault was in how the gate reads the dials. [§7 of the module document](../../modules/const-language/MODULE.md#t7) said the phrases match in any case. But the dials parser compared them with their case. So a project that forbade a phrase and kept it as an exception, in capitals, lost the check on every write. Two keys of a project's own `simpler` list that differ only in case, such as `Foo` and `foo`, both reached Vale. The fix text then named one plain word or the other, and it changed from run to run.

The change escapes each phrase, and it compares the phrases without regard to case. Each fix left one point open. The two sections below rule on them.

## 1. The boundary at an end that is no word character

After the change, an end of a phrase that is a word character stands at a word boundary, as before. The open point was an end of another kind, such as `+`, `)` or `:`.

- **A. No boundary at such an end.** The phrase matches wherever its characters stand.
  - **Pros:** `(s)` matches in `file(s)`, which is what a project that forbids `(s)` means. It is the plainer rule, in the checker's own terms.
  - **Cons:** `C++` also matches inside `C++C`.
- **B. No word character beside the phrase at such an end.** The phrase matches only where it stands free.
  - **Pros:** `C++` does not match inside `C++C` or `abC++`.
  - **Cons:** `(s)` is missed in `file(s)`. The pattern is longer and names a class of characters by hand.

The session recommended A. A phrase that begins or ends with a sign is nearly always a piece of a longer word. The case B guards against is rare in prose. Both forms had been tested on Vale 3.23.0 and behaved as stated. The decider picked A in chat on 2026-12-12, with the words "A, no boundary".

<a id="r1"></a>**R1.** A phrase of the dial `forbidden`, and a key of the dial `simpler`, is matched as written, never as a pattern. The gate escapes it before it reaches Vale. This holds for the founding phrases and for the project's own.

<a id="r2"></a>**R2.** An end of such a phrase that is a word character stands at a word boundary. An end of any other character has no boundary: the phrase matches wherever its characters stand. So `(s)` fires in `file(s)`, and `C++` fires inside `C++C`.

<a id="r3"></a>**R3.** The word characters are the checker's own class, as measured on Vale 3.23.0. They are a letter, a nonspacing mark (Unicode Mn), a decimal digit, a connector such as `_`, U+200C and U+200D.

<a id="r4"></a>**R4.** The plain word of a pair is still read by the checker as a pattern. Where it matches its own phrase, as `colo.r` matches `colour`, the pair never fires. This limit stays.

## 2. Two keys of a project's `simpler` list in two cases

The change compares phrases without regard to case. So two keys of a project's own `simpler` list that differ only in case can no longer both stand. The open point was what the gate does with them.

- **A. Refuse them.** A configuration failure, with a new line that names both keys and the fix.
  - **Pros:** a typo or a doubled entry cannot hide. It is how the kit treats every unclear dial.
  - **Cons:** a project that has two such keys today goes from a wavering fix text to a stop on every write, until it removes one. While it is stopped, the language check examines nothing, and only the person sees the line.
- **B. The last one wins.** The later key replaces the earlier, with no message.
  - **Pros:** nothing stops, and the result is the same on every run.
  - **Cons:** the earlier key is dropped in silence, so a typo or a doubled entry hides.

The session recommended A. A dropped key that nobody is told about is a quiet fault, and the stop costs one edit that the message names. The decider picked A in chat on 2026-12-12, with the words "A, refuse them".

<a id="r5"></a>**R5.** Two keys of a project's own `simpler` list that differ only in case are a configuration failure. The new line of C5 of the module names both keys. Its fix is to keep one of them.

<a id="r6"></a>**R6.** The dials `forbidden`, `simpler` and `exceptions` are compared without regard to case. A project's key of `simpler` that differs from a founding key only in case replaces the founding pair. This carries what the module document already said, and is no new ruling.

## Applied

The four commits before this record on its branch apply every item. They raised the module from `0.1.3` to `0.1.4`. So the record is born `inactive`.

<a id="r7"></a>**R7.** On update to `0.1.4`, a project meets two changes. A phrase it wrote as a pattern on purpose now matches only itself. Two `simpler` keys in two cases stop the check until one is removed.

## Carry list

1. R1 — [the dials of the module](../../modules/const-language/MODULE.md#t7), rows `forbidden` and `simpler`; [the rules the gate builds](../../modules/const-language/plugin/scripts/language_gate/rules.py).
2. R2, R3 — [the dials of the module](../../modules/const-language/MODULE.md#t7), row `forbidden`; [the honest limits](../../modules/const-language/MODULE.md#t9), limit 3; [the rules the gate builds](../../modules/const-language/plugin/scripts/language_gate/rules.py).
3. R4 — [the honest limits](../../modules/const-language/MODULE.md#t9), limit 3.
4. R5 — [the error messages of the module](../../modules/const-language/MODULE.md#t6), row C5; [the dials of the module](../../modules/const-language/MODULE.md#t7), row `simpler`; [the dials reader](../../modules/const-language/plugin/scripts/language_gate/dials.py).
5. R6 — [the dials of the module](../../modules/const-language/MODULE.md#t7), rows `forbidden`, `simpler` and `exceptions`; [the invariant](../../modules/const-language/MODULE.md#t5); [the dials reader](../../modules/const-language/plugin/scripts/language_gate/dials.py).
6. R7 — history only: what an update to `0.1.4` brings, which R1 and R5 state for every version from it on.
