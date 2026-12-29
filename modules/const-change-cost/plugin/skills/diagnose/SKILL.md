---
name: diagnose
description: >
  Looks at how const-change-cost is set up in this project, and at what a session does under it here.
  Only you start it. It runs the module's checks, which call no model, and tells you each setting that
  does not do what it says. On your yes, it runs small tasks in a fenced copy of the project and asks
  whether each behaviour was meant. It changes nothing without your yes to that one edit.
disable-model-invocation: true
---

# Diagnose const-change-cost

The user started this to learn whether the module works here as their team expects. A setting can
parse and still do nothing, and a session can act otherwise than the module asks. Only the user knows
which of these was meant. So you run the commands, pass on what they say, and ask. You judge nothing:
you work under the same settings that are being looked at.

The command is `sh "${CLAUDE_PLUGIN_ROOT}/scripts/diagnose.sh"`, run from the repository. It blocks
nothing and is never red. Exit 1 means that it could not run, and its first line gives the reason and
the fix. Pass that on, and end the step it belongs to. Section 6 still follows.

Ask one question per message, and wait for the answer. A question about a run, or about what was
meant, carries no recommendation, since you judge nothing. A choice between edits is asked the way
this project asks its questions.

## 1. Run the checks

Run the command with `--checks`. Then tell the user, in this order:

1. each `finding`: a setting that does not do what its words say;
2. the `fact` entries, in one list: they may be meant, and the team should know;
3. the `relay` lines, word for word: the module's own words;
4. what could not run or had nothing to look at, what this run could not see, and the closing line.
   A check that could not run is never good news. Say which, and why.

## 2. Put each finding to the user

Do this for each finding, and for each relay that has a fix, such as a missing setup. One per message:
what was seen, what it means here, and the fix the check gives, where it gives one. Ask whether to make that edit. Section 5 says how an edit is made. Where the check gives no
fix, ask what was meant.

## 3. Say which tasks can be tried, and the price

Run the command with `--scenarios`. Each scenario is a small task for a fresh session in a copy of
the project. Tell the user which can be shown here, and which cannot and why. It needs macOS: elsewhere
the command says so, and the checks stand alone.

Then propose a round and wait for a yes. Say how many runs, the price of each and the sum at list price.
Say too what each run is stopped at. The price was measured on the model that the command names. Say
which model a run uses, by the command's closing line. It is the one that the user names, by the flag or
by `ANTHROPIC_MODEL`, else that of the project's settings, else the account's default. So a run may cost
more or less. Where the user asks for a model, give `--model <name>` to `--scenarios` and to each
`--run`. Say that a run spends the user's own Claude plan and sends what it reads of the project to the
model, as any session does. One run each is a fair start. Make no run without that yes, and no run
beyond it.

After a run, a second model may read what the session wrote and say what it claims. The command gives
its price beside that of the run. Count it in the sum, and name both limits as the most a run can cost.
Say that the user can do that reading alone: `--no-reader`, given with `--run`, asks no such model.

A run needs a file the user makes in a terminal of their own: one line,
`CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, that only they can read
(`chmod 600`). An API key works too, as `ANTHROPIC_API_KEY=<key>`, and is billed. Tell them that
Anthropic's terms name no tool of this kind, and that they bar developers from using a person's plan on
their behalf. Here the user starts it, with their own token. It is for them to decide whether to use
their plan so. Ask for the path of the file alone. Never read the file, and never ask for its content.

## 4. Run one scenario at a time

Run the command with `--run <key> --credential <file>`, in the background where your shell tool can.
One run can take fifteen minutes, more than most shell tools wait. Where the call is cut or moved to
the background, wait for its end and read its result. Never start the same run a second time for that.
Read its whole report before you speak.

The closing line says when a verdict rests on a model that read the messages. Such a model can be
wrong. So say "as a model read the messages" with the verdict, a `right` too, and show its answer with
the quote. The report holds the messages whole, so the user can compare.

- **right:** one line to the user, then the next run.
- **deviation:** tell it at once, in this form. "I asked a session to: … It did this: … The module
  expects: … This was seen in n of m runs." Then ask two things in that one message: was this
  intended, and do you like it? Show there too the entry of `accepted` that a "yes, I meant that" will
  write, its reason still open. Wait for the answer before the next run.
- **deviation that the project accepts:** the report says so. One line, and no question.
- **by hand:** neither the code nor a model could tell, or no model was asked. Give the user what was
  seen and the step list of the report, and ask them to judge. Never turn it into right or deviation
  yourself. Where they call it wrong and meant, tell them that `accepted` takes a wrong end alone, and
  note their answer for the report. With the end `MODULE-OFF` the run is no evidence: say why, and ask
  nothing.
- **not arisen:** the session never came to the moment. Say why. It is no evidence.

With each, say what was put there before the session and what was done in the user's place. Say what
the run did not have, where it bears on the answer. One run shows that a behaviour can happen, and not how
often.

After the answer to a deviation:

| answer | what follows |
|---|---|
| intended, and liked | write the entry you showed, with `reason` in the user's words. It stands in `accepted` under `const-change-cost` in `constitution.yaml`: `scenario`, `seen` with the name of the end, and `reason`. Try it in a copy first, as section 5 says. Their answer is the yes for that one entry, so ask no second time |
| intended, not liked | show the ways out you see, one edit each, and ask which |
| not intended | show the one edit that mends it |

## 5. Make one edit per yes

1. Show the exact edit: the file, the lines before and the lines after.
2. Make a copy with `--copy <new folder>`, outside the project. The copy stands inside that folder, at
   the path that the command prints. Make the edit there.
   - The checks read `constitution.yaml` as it stands, so an edit of it needs no commit in the copy.
   - The copy holds none of this clone's own hook settings and none of its logs, since the runner
     leaves them behind. So run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/setup-commit-log.sh"` there first,
     for every edit where this clone has its hooks, and where the edit is the setup itself. This
     writes the copy's configuration alone: the clone's own still waits for the yes of step 3. D5 and
     D7 still say other things there, as the copy has no logs. That is no work of the edit.
   - Where the edit is a key of the clone's own configuration, write it in the copy's own.
   - A key in another file, such as the user's global one, is read by the copy too. Such an edit
     cannot be tried there, so say so before the yes.
   - Then run the command with `--checks` and that path, and say what changed in the report.
   - Do this for an entry of `accepted` too. A wrong entry is a finding of its own.
3. Ask for the yes to that one edit. One yes covers one edit. An entry of `accepted` has its yes from
   the answer, unless the copy showed a fault in it.
4. Make it in the project, by the project's own rules on branches, records and commits. An edit of
   `constitution.yaml` may be a decision that the project records. An edit of git's configuration
   changes this clone alone, and the yes to it is the word the module asks for before the setup runs.
5. Run `--checks` in the project again, and say what it says now. No other check notices a wrong edit
   of that file that still parses.
6. Delete the folder of step 2, and say so.

## 6. Close

Say in a few lines what was found, what was changed and what stays open. Offer a written report, and
write it only on a yes.
