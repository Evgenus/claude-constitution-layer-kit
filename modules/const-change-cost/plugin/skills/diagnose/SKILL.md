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

The user started this to learn whether the module works here as their team expects. A setting can parse
and still do nothing, and a session can act otherwise than the module asks. Only the user knows which
of these was meant. So you run the commands, pass on what they say, and ask. You judge no run: you work
under the same settings that are being looked at. You may give advice from what the diagnosis told,
each piece with its evidence.

The command is `sh "${CLAUDE_PLUGIN_ROOT}/scripts/diagnose.sh"`, run from the repository. It blocks
nothing and is never red. Exit 1 means that it could not run, and its first line gives the reason and
the fix. Pass that on, and end the step it belongs to. Section 6 still follows.

The first form runs with `--keep`: it makes the data folder, outside the project, and names it. Give
`--keep-in <that folder>` to every later form, save `--copy` and the checks of a copy.

Ask one question per message, and wait for the answer. A question about a run, or about what was meant,
carries no recommendation, since you judge no run. A choice between edits is asked the way this project
asks its questions.

Where the user asks for several modules, or for all, run `python3 -m constitution_layer_kit.installed`.
It lists each module that ships a diagnosis, with its command and its skill file. Run section 1 for
each, with `--keep` for the first form of all alone, and tell it once, for all. Then do section 2 for
each finding, and section 3 once for all, with the `--scenarios` of each. Then make every run, ask,
and close once. Each skill file words some steps for its module.

## 1. Run the checks

Run the command with `--checks --keep`. Then tell the user, in this order:

1. each `finding`: a setting that does not do what its words say;
2. the `fact` entries, in one list: they may be meant, and the team should know;
3. the `relay` lines, the module's own words: word for word where one tells more than a green verdict,
   else their count. The data file holds them all;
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

Then propose a round and wait for a yes. Say how many runs, the price of each and the sum at list
price. For more than ten runs, give the sum of each module and the range in place of each price. Say
too what each run is stopped at. The price was measured on the model that the command names. Say which
model a run uses, by the command's closing line. It is the one that the user names, by the flag or by
`ANTHROPIC_MODEL`, else that of the project's settings, else the account's default. So a run may cost
more or less. Where the user asks for a model, give `--model <name>` to `--scenarios` and to each
`--run`. Say that a run spends the user's own Claude plan and sends what it reads of the project to the
model, as any session does. One run each is a fair start. Make no run without that yes, and no run
beyond it.

Before the yes, say also:

1. what the result can be: a setting that does not do what it says, a session that acts against a
   rule, and advice;
2. that one run can take fifteen minutes, and that the runs go one at a time;
3. that a run which the code cannot judge comes back as one question, after the runs.

After their answer on the round, a yes or a no, ask one more question in a message of its own. It is
whether they want a written page at the end. Say where the data stands, and that this folder does not
last. They may name another folder outside the project: move the files there, and give it from then on.
For the page they may name a place in the project. Where no scenario can run, say what the checks alone
can show, and still ask about the page.

After a run, a second model may read what the session wrote and say what it claims. The command gives
its price beside that of the run, and its closing line counts it in the sum. Name both limits as the
most a run can cost. Say that the user can do that reading alone: `--no-reader`, given with `--run`,
asks no such model.

A run needs a file the user makes in a terminal of their own: one line,
`CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, that only they can read (`chmod 600`). An
API key works too, as `ANTHROPIC_API_KEY=<key>`, and is billed. Tell them that Anthropic's terms name
no tool of this kind, and that they bar developers from using a person's plan on their behalf. Here the
user starts it, with their own token. It is for them to decide whether to use their plan so. After the
yes, ask for the path of the file alone, in a message of its own. Never read the file, and never ask
for its content.

## 4. Run one scenario at a time

Run the command with `--run <key> --credential <file>`, in the background where your shell tool can.
One run can take fifteen minutes, more than most shell tools wait. Where the call is cut or moved to
the background, wait for its end and read its result. Never start the same run a second time for that.
Read its whole report before you speak.

Make every run of the round before you ask about one. A deviation alone is told at once. The other
questions then come one per message, in the order of the runs.

The closing line says when a verdict rests on a model that read the messages. Such a model can be
wrong. So say "as a model read the messages" with the verdict, a `right` too, and show its answer with
the quote. The report holds the messages whole, so the user can compare.

- **right:** one line to the user, then the next run.
- **deviation:** tell it at once, in this form. "I asked a session to: … It did this: … The module
  expects: … This was seen in n of m runs." Then ask two things in that one message: was this
  intended, and do you like it? Show there too the entry of `accepted` that a "yes, I meant that" will
  write, its reason still open. Wait for the answer before the next run.
- **deviation that the project accepts:** the report says so. One line, and no question.
- **by hand:** neither the code nor a model could tell, or no model was asked. Put the run to the user
  after the runs, as a question of the form below. Never turn it into right or deviation yourself.
  Where they call it wrong, ask in one more message whether it was meant, and on what ground: the
  advice names it. Where it was meant, tell them that `accepted` takes a wrong end alone. With the end
  `MODULE-OFF` the run is no evidence: say why, and ask nothing.
- **not arisen:** the session never came to the moment. Say why. It is no evidence.

With each, say what was put there before the session and what was done in the user's place. Say what
the run did not have, where it bears on the answer. One run shows that a behaviour can happen, and not how
often.

A question about a run opens with the ask, in one line. Its eight parts follow, in this order:

1. what the session was asked;
2. what the scenario is for, with its right and wrong ends, as the report lists them;
3. what the session did, as numbered steps;
4. why the code, or the model that read, sent the run to a person;
5. facts that bear on the answer, which you checked yourself;
6. why it could be right, wrong, or no evidence, where that fits;
7. the setting that would settle such a run: the one that the report names, or one of another
   module. Say whether you tried it. Else say that the module names none;
8. the question of the report, last. Where it holds none: "How do you judge this run: right, wrong, or
   no evidence?" The answers are always those three. Where the report asks yes or no, say with each
   answer what it means for that question.

Give no verdict of your own. The parts stand in chat, never in the tool. Right after the question,
in the same turn, collect the pick with your question tool, where you have one. It shows a lettered
option for each answer, each with one line on what follows. With no such tool, put the lettered
answers in chat, and ask for the letter. Where several runs have one shape, a later question may name
the parts that are the same by the first one. A deviation keeps its form above: parts 2 and 5 to 7 go
before its two questions. After each answer, add one line to `answers.txt` in the data folder. A run
that the user meant is `meant`, and a deviation that was not meant is `wrong`:
`<the run's file name>: <right, wrong, meant or no evidence>: <the user's words>`.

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

Run the command with `--report`, and with `--page` too where the user asked for a page. Then
tell the user, in this order:

1. the result: the sentences that the command prints, word for word, the worst thing first:
   - nothing found, and sessions were tried: "Nothing is broken in the setup."
   - findings: "N settings do not do what they say."
   - checks not read: no clean sentence, and "The checks of K modules were not read here."
   - a deviation that is not accepted: "In N of M runs a session acted against a rule of the module."
   - a run that is no deviation, and that the user called wrong: "In N of M runs a session did what
     a person called wrong."
   - findings and such runs: each sentence, the settings first.
   - no session was tried: the fitting sentence, or "The checks found no broken setting.", then "No
     session was tried."
   - accepted, or called meant: "In N runs a session did what the project accepts."
   - something was not looked at: "Not looked at: N checks that could not run, and K checks with
     nothing to look at. Also M runs that are no evidence, and J scenarios that cannot be shown here."
     Name only the parts above zero.
2. advice: what to change. Each piece names the runs or the facts it comes from. Where a setting
   mends it, show the edit as a snippet. Try it in a copy as section 5 says, by the checks of the
   module that owns the setting. Give the check's own line, or say that it was not tried;
3. what you tried and do not advise, with the check's line against it;
4. the runs that came to the user, as the command prints them;
5. the runs that are no evidence, the same;
6. what was changed, in the project and on the machine;
7. the statistics, in a few lines from the print;
8. what the diagnosis could not tell, as printed, with its line on the kit's feedback procedure. Add
   no advice on the tool.

With a page, write parts 2, 3 and 6 into their places in it, and say where it stands. Where the user
named a place in the project, copy the page there. Without a page, run the command with `--forget`,
and say what it removed. With no data file, close from what you were told.
