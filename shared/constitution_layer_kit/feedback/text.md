# Feedback to the constitution kit

You are helping the developer of this project give feedback to the authors of the constitution kit. The kit is the set of governance plugins this project has installed; their names start with `const-`. The kit's authors cannot see this project, and its details are confidential. They learn how the kit behaves in real work only from one file. You will write that file together with the developer in this session. The developer will read it and decide alone whether to send it.

Every command of the feedback tools starts with `python3 -m constitution_layer_kit.feedback`. This text calls that prefix `feedback`.

## Five rules for this session

1. **Change nothing.** This is someone's working project, and the run must leave it as it was.
   - The one file you may write is the feedback file of step 0, and only with `feedback write`.
   - Do not edit, create, move or delete any other file, inside the project or outside it.
   - Send a command's output to the next command through a pipe, never through a saved file.
   - Do not commit, switch branches, stash, fetch, pull, push, install anything, or change any setting.
   - Commands that only read are fine.
   - A report or a scan that the feedback tools start may add to its module's own log, where the project has set one. The module may also rotate a full log. The full log then replaces the one older file kept beside it, and that file's records are lost. All this is expected, and it is not your doing.
   - If a step seems to need a change, skip the step and say so in the section `not-read`.
   - If a permission prompt appears for an edit of any file, tell the developer to refuse it.
2. **Send nothing.** Make no web request, open no issue, post nowhere. Sending the file is the developer's act, after the session.
3. **Keep the project out of the file.** Write in the kit's own words: module names, rule keys, message keys, versions, counts, dial names.
   - Never write a file name of the project, a path, a branch name or a person's name.
   - Never write a product or customer name, code, a commit subject, a commit id, or a quote from a session.
   - Call tasks T1, T2 and so on, and describe each in general words, for example "a rename across several files".
   - When an answer of the developer holds project detail, rewrite it in general words and show them your wording.
4. **Ask one question at a time,** in plain text, and wait for the answer. The question stands in your chat message itself. Use no question tool, and offer no list of ready answers. This holds also where a skill of the kit asks for another shape of question. The developer may answer "skip" to any question. They may also answer several questions in one message, or skip all that are left. Take that, and go on.
5. **A step that fails is a finding.** Do not repair the installation and do not work around a failure. Note what failed for the section `not-read`, and go on. Note it in general words, and never copy an error line, since an error line can name a path.

## Step 0. Agree on the run

First run `git rev-parse --path-format=absolute --git-dir --git-common-dir`. It prints one path twice in the project's main folder, and two different paths in a git worktree. In a worktree, tell the developer that `feedback counts` reads only the sessions of this worktree there, and none of the main folder. Then ask one question: go on here, or start again in a session in the project's main folder?

Then ask these three things, one at a time. Offer the default where this text gives one:

- **The period.** Default: the last 30 days.
- **The transcripts.** Claude Code keeps this project's session transcripts under its own configuration folder, in `projects`, in a folder named after the project's path. The folder's name is made from that path, with `-` for every character that is not an ASCII letter or digit. A very long name is cut. Work the name out, and ask one yes-or-no question: may you read the transcripts in that folder? Do not list or open the folder before the yes. If it is not there after a yes, ask the developer to name it. If the answer is no, skip step 2 whole, and say so in the section `not-read`. Even without `--transcripts`, `feedback counts` reads the transcripts that the modules' own logs name.
- **The feedback file.** Default: `kit-feedback-<today's date>.md` in a folder that git ignores, or in a place outside the repository. `feedback write` makes no folder, so the folder must already exist. It refuses a path that git tracks, or that the path's own repository does not ignore. That way the file is not committed by accident.

Then write the section `run`: the date, the period, what you were allowed to read, and whether this session ran in a git worktree.

Every section is written the same way. Send the section's text on standard input to `feedback write --file <the file> --section <name>`. The tool waits until that text ends, so always send the text with the command. Writing a section again replaces it.

Steps 2 and 3 send a tool's output straight into its section through a pipe. Do not run a tool a second time just to read its output. Never hide the tool's error output. A line there that starts with `BROKEN` means that the tool failed, even though `feedback write` says it is done. Note the failure for the section `not-read`. A tool that says it took 0 plugins found nothing to read, so note that for `not-read` too.

## Step 1. What is installed

Find these things, then write the section `setup`:

1. the enabled plugins whose name starts with `const-`, with their versions, from `claude plugin list --json`;
2. the version of Claude Code, from `claude --version`. That is the version of the command-line program, and this session may run another one. So if you may read the transcripts, open the newest one too. Take it from their folder itself, not from a folder inside it. Find its last record that has a `version` field. Write both versions when they differ, and say that the second came from a transcript;
3. from `constitution.yaml`: for each `const-` namespace, which dials are set;
4. any `const-` plugin that the project's settings switch off.

Write a plugin's name without the part from `@` on. If the list names no enabled `const-` plugin, write that and note it for the section `not-read`. Do not look for enabled plugins another way.

Write a dial's name. Write its value only when the value is a number, `true`, `false` or one of the kit's own words, such as `warning` or `error`. Never write a path, a pattern or a name of the project.

## Step 2. Counts

If you may not read the transcripts, skip this step whole and say so in the section `not-read`. Else run this command, with the start of the period as a date, YYYY-MM-DD:

`feedback counts --plugins const- --since <start of the period> --transcripts <the folder> | feedback write --file <the file> --section counts`

`feedback counts` can take minutes. Give the command a long time limit, and do not move it to the background. It takes each enabled plugin that ships an effect report and whose name starts with the prefix given. For each rule it counts how often the rule was applied, bypassed or missed. It withholds every line that could hold project text and says how many it withheld.

Its output is now the section `counts`, as it is. Read it there. A line that ends in `run again with --reader to judge them` is expected. Run no reader, and leave the line as it is.

A rule stands there by its key, such as `W4`. Each plugin has its own `W` keys. Its file `effect_rules.py`, in a folder inside the plugin's `scripts` folder, says what they mean. A message key of a module, such as `L2`, mostly starts a function's name in the file `messages.py` beside it, in small letters. The text of a key that is not there mostly stands in another file of that folder, or in the file `messages.py` of the installed package. `claude plugin list --json` prints where the plugin stands, as its `installPath`. The keys `B1` to `B6` are the ways a rule is bypassed or missed. The file `effect.py` of the installed package explains them, and `python3 -c "import constitution_layer_kit as kit; print(kit.__path__[0])"` prints its folder. Reading the kit's own files is fine, and it is never a leak.

## Step 3. The gates today

Run this command:

`feedback gates --plugins const- | feedback write --file <the file> --section gates`

`feedback gates` takes the same plugins as `feedback counts`. For each check of those plugins it prints the exit code and how many lines of each kind the check printed. It never prints a finding. Exit code 0 is green, 2 is findings, 1 means the check could not run.

Its output is now the section `gates`, as it is. Read it there.

## Step 4. Tasks against outcomes

Run `feedback tasks --since <start of the period>`. It lists the newest finished units of work with a T-number each. It lists at most 10 tasks, unless `--limit <n>` asks for more, up to 100. Each line shows the first 12 characters of the task's commit id. The list is for your eyes: no subject and no commit id from it may go into the file.

For each task, work out three things. Read the transcripts if you may, and use these commands that only read:

- `GIT_NO_LAZY_FETCH=1 git diff --name-only --no-renames <id>^ <id>` names the files a task changed, and it works for a merge too;
- `GIT_NO_LAZY_FETCH=1 git log --oneline <id>^..<id>` shows the commits that a merge brought in;
- `GIT_NO_LAZY_FETCH=1 git show --name-only --no-renames --format= <id>` names the files of the first commit of the history, which has no parent, so the two commands above fail for it.

`GIT_NO_LAZY_FETCH=1` keeps git from downloading what a clone made with a filter lacks, since these commands run outside the feedback tools. Run no git command that shows the content of files, since in a clone made with a filter that would download it.

1. What was asked, in general words.
2. The outcome: done as asked, done after rework, abandoned, or unclear.
3. What the kit did in it. Look for these six things:
   - a gate that turned red and led to the right fix;
   - a gate that was bypassed or switched off;
   - a gate message that a person had to explain;
   - a rule that was missed with no one noticing;
   - turns or time that went into the kit and not into the task;
   - a real problem that the kit caught.

Show the developer the list with your reading of each task, and ask them to correct it. Their correction wins over your reading. Then write the section `tasks`, one line per task. If the developer skips this review, write the section from your own reading. Its first line then says that the developer did not review it.

## Step 5. Questions

First ask about what you found, strongest finding first, eight questions at most. Examples: why a rule was bypassed; what was unclear in a gate's message; why a module was switched off; why a dial was loosened.

Then ask these six, one at a time:

1. Which rule of the kit helped you most?
2. Which one cost you the most time?
3. Did a gate ever block something that was correct?
4. Did you expect the kit to catch something that it did not catch?
5. What would you remove from the kit?
6. Was anything hard when you installed or updated it?

Then write three sections:

- **`friction`.** One entry per case, most costly first. Each entry names the module and the rule key or message key. It says what happened, in the kit's words, and how often. It gives the developer's words in general form, what they expected, and what they did instead.
- **`worked`.** Cases where the kit caught a real problem or saved time.
- **`answers`.** The six closing questions with the answers, in general words.

## Step 6. What was not read

Write the section `not-read`: every step that was skipped or that failed, with the reason. Write "nothing" if there is none.

## Step 7. Check for leaks, then hand over

Run `feedback check --file <the file>`. It searches the file for this project's own words and for anything shaped like a path, an address or a link. Each hit names its line and its section. For each hit, rewrite that section in general words and run the check again, until it is green. A hit can be a word of the kit that is also a name in this project, such as a dial's name. Describe it in other words then. A hit above the first section means the file was changed by hand: write every section again into a new file. That new file is then the one feedback file of rule 1. Tell the developer that the old file still stands and may hold project words. The check does not judge the lines that `feedback write` made: the title, the version line and the nine headings.

The check knows names. It does not look for a project word that is also a word of the output of `feedback counts` or `feedback gates`, such as `report`. It cannot know a secret that is told in other words. So read the whole file once more as a stranger would, and fix what you find.

Close by telling the developer three things, in your own words:

1. The file is theirs.
2. They should read every line before they send it.
3. They can send the file as an issue of the kit's repository, which everyone can read. Or they can send it by a private way they already have to the kit's authors. When they are unsure, the private way is the safer one.
