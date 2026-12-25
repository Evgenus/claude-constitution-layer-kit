---
id: dec-0167-feedback-text-mended-and-write-ignores-letter-case
type: task-record
title: The feedback text is mended after its first trial, and write refuses a tracked file in any letter case
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The feedback text is mended after its first trial, and write refuses a tracked file in any letter case

## Context

[dec-0165-feedback-by-a-pasted-text-and-kit-tools](dec-0165-feedback-by-a-pasted-text-and-kit-tools.md) made the feedback procedure. It is an instruction text that a developer pastes into a session, and six tools. The text was tried once, on 2026-12-20, in one real session on a consumer project. That run stopped after step 4.

The session's transcript was read on 2026-12-24. That trial reading gave nine findings, D1 to D9. The implementer of this change added a tenth, D10, on the time `counts` takes. In short, they were:

- **The keys.** D1: the text did not say where the meaning of a rule's key stands.
- **The reader's line.** D2: it did not say that a line asking for a run of the reader is expected.
- **Two runs.** D3 and D4: it showed no way to send a tool's output into its section, so `counts` ran twice and gave two different counts.
- **The version.** D5: it took the version of the command-line program, while the session itself ran another one.
- **The transcripts.** D6: the session listed the transcripts' folder before it had leave.
- **The log.** D7: a module rotated its own log during a run, which the text did not foresee.
- **The questions.** D8: the session used a question tool whose ready answers were fewer than the text allows.
- **The review.** D9: no rule said what to do when the developer skips the review of the tasks.
- **The time.** D10: `counts` can take minutes, and the text did not say so.

The tests of the kit's pull request 193 then showed a hole in the tool `write`. It could write over a tracked feedback file named in another letter case. For names of ASCII letters that needed git's setting `core.ignorecase` to be false or not set. For a name with another letter it happened under every value, since git's own match folds ASCII letters alone. It also needed an ignore rule for both names, and a volume that takes them for one file.

The mended text was tried a second time on 2026-12-25, on the kit's own repository. An agent session ran it, with a stand-in for the developer whose answers held planted project words. Every step ran. The check for leaks was red once and then green, and none of the planted words reached the file. The trial gave seven findings, S1 to S7, which R7 and R14 to R19 below settle. An eighth, S8, was confirmed on the same day, and R20 settles it.

The carry audit then read the branch at its commit `b5cd24d6`. Its fix commit corrected wording in the text, the page, the message `K51.2` and this record, and added R20.

## Options

- **A. The text only.** Mend the text, and leave `write` with its documented limit.
  - **Pros:** it is the smallest change that makes the first real report trustworthy; no tool changes its behaviour.
  - **Cons:** the hole of `write` stays.
- **B. The text, and a narrow mend of `write`.** `write` always compares names without regard to letter case and stops reading `core.ignorecase`.
  - **Pros:** one round of evals pays for both; the gate that guards tracked files loses its one known hole; the code gets shorter.
  - **Cons:** a ruled behaviour changes; the refusal is too wide on a volume that tells letter cases apart.
- **C. Option B, and coverage of the shared tests in CI.** The CI also measures which lines those tests run.
  - **Pros:** it closes every open item.
  - **Cons:** it adds a gate or a report for a failure nobody has hit; it is a third topic in one change.
- **D. Nothing yet.** Wait until a real developer runs the text.
  - **Pros:** it costs nothing now; growth stays earned by a consumer's friction.
  - **Cons:** two of the findings hit that first run for certain; its report would carry a wrong version.

## Recommendation

The session recommended option B, on the condition that the mend of `write` stays narrow. One round of evals then pays for both, and the known hole closes.

## Choice

The decider picked option B in chat on 2026-12-25, in the words "B, text plus write".

The decider was shown a behaviour: `write` always compares names without regard to letter case, at the price of one harmless refusal too many. The form was the session's own, and it took three tries:

- **Git's `icase` pathspec.** It folds ASCII letters alone, so it still let a tracked file with another letter be written over.
- **The target's folder listed, and names compared by case folding.** It too let a tracked file be written over. One case was a name in another letter case and another Unicode normal form at once. The other was a tracked file whose folder was renamed on disk to another letter case.
- **The whole paths compared by Unicode's canonical caseless match.** This form was taken. It gives the behaviour the decider was shown.

The evidence is runs on a volume that folds letter case, on 2026-12-25. Each case had an ignore rule for both names. The result was the same with `core.ignorecase` true, false and unset:

| tracked file | name given to `write` | with `icase` | with the folder listed | with the whole path |
|---|---|---|---|---|
| `éa.md` | `Éa.md` | written over | refused | refused |
| `жук.md` | `ЖУК.md` | written over | refused | refused |
| `straße.md` | `STRASSE.md` | written over | refused | refused |
| `éa.md`, composed | `Éa.md`, decomposed | not run | written over | refused |
| `sub/kept.md`, its folder now `SUB` | `SUB/kept.md` | not run | written over | refused |

## Ruling

<a id="r1"></a>**R1.** `write` refuses a path when git tracks a path that differs from it only in letter case or Unicode normal form, or not at all. This is Unicode's canonical caseless match. It holds whatever `core.ignorecase` and `core.precomposeunicode` say. The whole paths from the repository's top are compared. This replaces the last sentence of the second paragraph of R5 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r5). The rest of that ruling stands.

<a id="r2"></a>**R2.** Three limits of R1 are accepted:

- **A refusal too wide.** On a volume that tells letter cases or normal forms apart, `write` refuses a path whose other form is tracked, though they are two files there. The developer then names another file.
- **A volume's own folding.** It may differ from Unicode's canonical caseless match. A volume may take two names for one file though Unicode's match keeps them apart. `write` does not see that.
- **A hard link.** It is another path to the same file. A write to a hard link that git does not track also changes the tracked file in one case. The tracked file is then itself a feedback file that `write` made, and `write` writes in place.

<a id="r3"></a>**R3.** The text has the session send the output of `counts` and of `gates` through a pipe into its section. The session does not run a tool a second time just to read its output. It never hides the error output. A line there that starts with `BROKEN` means that the tool failed, even though `write` says it is done. The session notes that failure for the section `not-read`. `write` itself keeps taking an empty section (findings D3 and D4 of the trial reading of 2026-12-24).

<a id="r4"></a>**R4.** The text says that `counts` can take minutes. The session gives it a long time limit and does not move it to the background. This is finding D10, which the implementer of this change added to the trial reading of 2026-12-24.

<a id="r5"></a>**R5.** The text says where the keys are explained. Each plugin's own file `effect_rules.py` explains its `W` keys, and the file `effect.py` of the installed shared package explains `B1` to `B6`. It also says that reading the kit's own files is never a leak (finding D1 of the trial reading of 2026-12-24).

<a id="r6"></a>**R6.** The text says that a line of `counts` asking to run again with `--reader` is expected. The session runs no reader and leaves the line as it is (finding D2 of the trial reading of 2026-12-24).

<a id="r7"></a>**R7.** The text says that `claude --version` names the command-line program. Where the session may read the transcripts, it also looks in the newest one. That is the newest in their folder itself, not in a folder inside it. It takes the last record there that has a `version` field. It writes both versions when they differ, and says that the second came from a transcript. A session cannot know whether another one runs, so the text does not ask that. Where the transcripts may not be read, the session's own version stays unknown. This mends finding D5 of the trial reading of 2026-12-24, and finding S5 of the second trial, of 2026-12-25.

<a id="r8"></a>**R8.** The session works out the name of the transcripts' folder from the project's path, and asks one yes-or-no question about it. It does not list or open that folder before the yes. If the folder is not there after a yes, the session asks the developer to name it. This mends finding D6 of the trial reading of 2026-12-24.

<a id="r9"></a>**R9.** A report or a scan that a tool starts may add to its module's own log, and may also rotate it. A rotation replaces the one older file kept beside the log, so that file's records are lost. The sentence on a module's own log in R4 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r4) is read to include this. The text says so in its first rule (finding D7 of the trial reading of 2026-12-24).

<a id="r10"></a>**R10.** Each question of the session stands in the chat message itself. The session uses no question tool and offers no list of ready answers. This holds also where a skill of the kit asks for another shape of question. No tool can hold this, so it is advice, as the rest of the text is. This mends finding D8 of the trial reading of 2026-12-24.

<a id="r11"></a>**R11.** Where the developer skips the review of the tasks, the session writes the section `tasks` from its own reading. The section's first line says that the developer did not review it (finding D9 of the trial reading of 2026-12-24).

<a id="r12"></a>**R12.** This change raises the version of the shared package and no module's required release. The commit that raises the version names its number.

<a id="r13"></a>**R13.** The first trial never reached steps 5 to 7 of the text. The second ran them all, but it could not show these things:

- **The piped run on real data.** `counts` and `gates` took no plugin there. So their run on real data is still the first trial's.
- **A real developer's judgment.** A stand-in gave the answers.
- **The rule against a question tool.** An agent session has no such tool.
- **A `B` key and the reader's line.** Neither appeared.

What the tools miss of sessions in a git worktree is a standing limit, which R20 states.

<a id="r14"></a>**R14.** The session writes no other file, inside the project or outside it. A command's output goes to the next command through a pipe, never through a saved file. This mends finding S1 of the second trial, of 2026-12-25. After a hit above the first section, the session writes every section again into a new file. That new file is then the one feedback file. The session tells the developer that the old file still stands and may hold project words.

<a id="r15"></a>**R15.** A hit of the check can be a word of the kit that is also a name in the project, such as a dial's name. The session then describes it in other words (finding S2 of the second trial, of 2026-12-25).

<a id="r16"></a>**R16.** The developer may answer several questions in one message, or skip all that are left. The session takes that and goes on (finding S3 of the second trial, of 2026-12-25).

<a id="r17"></a>**R17.** If the plugin list names no enabled `const-` plugin, the session writes that and notes it for the section `not-read`. It does not look for enabled plugins another way. A tool that says it took 0 plugins is noted there too. The tools keep taking only what the list names as enabled, and that limit is accepted. This mends finding S4 of the second trial, of 2026-12-25.

<a id="r18"></a>**R18.** The text says where a module's message keys stand. Most message keys start a function's name in the plugin's file `messages.py`, beside `effect_rules.py`. The text of a key that is not there mostly stands in another file of that folder, or in the file `messages.py` of the installed package. This mends finding S6 of the second trial, of 2026-12-25.

<a id="r19"></a>**R19.** A dial's value may be written where it is a number, `true` or `false`, besides the kit's own words. A path, a pattern or a name of the project is still never written (finding S7 of the second trial, of 2026-12-25).

<a id="r20"></a>**R20.** At the start of step 0 the session checks by git whether it runs in a git worktree of the project. In one, it tells the developer that `counts` and `gates` read almost nothing there. It then asks one question: go on there, or start again in a session in the project's main folder. The section `run` also says whether the session ran in a git worktree. The limit behind it is accepted. In a worktree, `counts` and `gates` take no plugin that the plugin list ties to the main folder. Each folder's sessions keep their transcripts in a folder of their own. So a run in one folder mostly misses those of the others. This mends finding S8 of the second trial, confirmed on 2026-12-25.

## Applied

Two commits of this record's branch applied R1 to R11 before the commit that created the record:

- **The tool.** `write` compared the names in the target's folder by case folding, the second form of the three under Choice. Its message `K51.2` and its page say so.
- **The text.** The instruction text took the mends of R3 to R11.
- **The page.** [kit-shared-feedback](../../shared/FEEDBACK.md) follows, in its items on the text and its limits.
- **The tests.** The tests of the text read both sides of a pipe.

A separate verifier then attacked the three commits. One more commit mended its findings, and with them this record: `write` took the whole-path form of R1, and R2 and R7 followed. The test `test_a_tracked_path_in_another_letter_case_or_normal_form_is_refused` in `shared/tests/test_feedback_write.py` holds R1. It has six pairs of a tracked path and a given one, each with `core.ignorecase` true and false. `write` refuses each, and the tracked file keeps its bytes.

The second trial and the verifier's confirming pass came next. One more commit mended the findings S1 to S7 of that trial by R7 and R14 to R19. It also reworded R1 and corrected this record in place, before its yes.

The carry audit's fix commit applied R20. It also made `K51.2` name the Unicode normal form, and it too corrected this record in place, before its yes.

A later commit of the same branch raises the version, as R12 says.

## Carry list

1. R1 — Item [w4](../../shared/FEEDBACK.md#w4) and the text `K51.2` in section [g16](../../shared/FEEDBACK.md#g16) of [kit-shared-feedback](../../shared/FEEDBACK.md). The functions `_caseless` and `_tracked` of [shared/constitution_layer_kit/feedback/write.py](../../shared/constitution_layer_kit/feedback/write.py). History only: the naming of the sentence of dec-0165 that this replaces.
2. R2 — Item [x12](../../shared/FEEDBACK.md#x12) of [kit-shared-feedback](../../shared/FEEDBACK.md).
3. R3, R4, R5, R6, R7 — Item [t3](../../shared/FEEDBACK.md#t3) of [kit-shared-feedback](../../shared/FEEDBACK.md).
4. R8 — Items [t2](../../shared/FEEDBACK.md#t2) and [x8](../../shared/FEEDBACK.md#x8) of [kit-shared-feedback](../../shared/FEEDBACK.md).
5. R9 — Item [x2](../../shared/FEEDBACK.md#x2) of [kit-shared-feedback](../../shared/FEEDBACK.md). History only: the naming of the sentence of dec-0165 that this reads.
6. R10 — Items [t1](../../shared/FEEDBACK.md#t1) and [x1](../../shared/FEEDBACK.md#x1) of [kit-shared-feedback](../../shared/FEEDBACK.md).
7. R11 — Item [t4](../../shared/FEEDBACK.md#t4) of [kit-shared-feedback](../../shared/FEEDBACK.md).
8. R12 — [Rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11), on when the version is raised, and [rule 12](../policies/plc-0009-shared-code.md#r12) of that policy, on no module raised. History only: that the commit which raises the version names its number.
9. R13 — history only: findings of the day.
10. R14, R16 — Items [t1](../../shared/FEEDBACK.md#t1) and [t6](../../shared/FEEDBACK.md#t6) of [kit-shared-feedback](../../shared/FEEDBACK.md).
11. R15 — Item [t6](../../shared/FEEDBACK.md#t6) of [kit-shared-feedback](../../shared/FEEDBACK.md).
12. R17 — Items [t3](../../shared/FEEDBACK.md#t3) and [x13](../../shared/FEEDBACK.md#x13) of [kit-shared-feedback](../../shared/FEEDBACK.md).
13. R18, R19 — Item [t3](../../shared/FEEDBACK.md#t3) of [kit-shared-feedback](../../shared/FEEDBACK.md).
14. R20 — Items [t2](../../shared/FEEDBACK.md#t2) and [x14](../../shared/FEEDBACK.md#x14) of [kit-shared-feedback](../../shared/FEEDBACK.md).
