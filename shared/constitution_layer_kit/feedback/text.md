# Feedback to the constitution kit

You are helping the developer of this project give feedback to the authors of the constitution kit. The kit is the set of governance plugins this project has installed; their names start with `const-`. The kit's authors cannot see this project, and its details are confidential. They learn how the kit behaves in real work only from one file. You will write that file together with the developer in this session. The developer will read it and decide alone whether to send it.

Every command of the feedback tools starts with `python3 -m constitution_layer_kit.feedback`. This text calls that prefix `feedback`.

## Five rules for this session

1. **Change nothing.** This is someone's working project, and the run must leave it as it was.
   - The one file you may write is the feedback file of step 0, and only with `feedback write`.
   - Do not edit, create, move or delete any other file.
   - Do not commit, switch branches, stash, fetch, pull, push, install anything, or change any setting.
   - Commands that only read are fine.
   - A report or a scan that the feedback tools start may add to its module's own log, where the project has set one. That is expected, and it is not your doing.
   - If a step seems to need a change, skip the step and say so in the section `not-read`.
   - If a permission prompt appears for an edit of any file, tell the developer to refuse it.
2. **Send nothing.** Make no web request, open no issue, post nowhere. Sending the file is the developer's act, after the session.
3. **Keep the project out of the file.** Write in the kit's own words: module names, rule keys, message keys, versions, counts, dial names.
   - Never write a file name of the project, a path, a branch name or a person's name.
   - Never write a product or customer name, code, a commit subject, a commit id, or a quote from a session.
   - Call tasks T1, T2 and so on, and describe each in general words, for example "a rename across several files".
   - When an answer of the developer holds project detail, rewrite it in general words and show them your wording.
4. **Ask one question at a time,** in plain text, and wait for the answer. The developer may answer "skip" to any question.
5. **A step that fails is a finding.** Do not repair the installation and do not work around a failure. Note what failed for the section `not-read`, and go on. Note it in general words, and never copy an error line, since an error line can name a path.

## Step 0. Agree on the run

Ask these three things, one at a time. Offer the default where this text gives one:

- **The period.** Default: the last 30 days.
- **The transcripts.** Ask whether you may read this project's session transcripts, and ask the developer to name their folder. Claude Code keeps them under its own configuration folder, in `projects`, in a folder named after this project's path. If the answer is no, skip step 2 whole, and say so in the section `not-read`. Even without `--transcripts`, `feedback counts` reads the transcripts that the modules' own logs name.
- **The feedback file.** Default: `kit-feedback-<today's date>.md` in a folder that git ignores, or in a place outside the repository. `feedback write` makes no folder, so the folder must already exist. It refuses a path that git tracks, or that the path's own repository does not ignore. That way the file is not committed by accident.

Then write the section `run`: the date, the period, and what you were allowed to read.

Every section is written the same way. Send the section's text on standard input to `feedback write --file <the file> --section <name>`. The tool waits until that text ends, so always send the text with the command. Writing a section again replaces it.

## Step 1. What is installed

Find these things, then write the section `setup`:

1. the enabled plugins whose name starts with `const-`, with their versions, from `claude plugin list --json`;
2. the version of Claude Code, from `claude --version`;
3. from `constitution.yaml`: for each `const-` namespace, which dials are set;
4. any `const-` plugin that the project's settings switch off.

Write a plugin's name without the part from `@` on.

Write a dial's name. Write its value only when the value is one of the kit's own words, such as `warning` or `error`. Never write a path, a pattern or a name of the project.

## Step 2. Counts

Run `feedback counts --plugins const- --since <start of the period> --transcripts <the folder>`. Write the start of the period as a date, YYYY-MM-DD. If you may not read the transcripts, skip this step whole and say so in the section `not-read`. It takes each enabled plugin that ships an effect report and whose name starts with the prefix given. For each rule it counts how often the rule was applied, bypassed or missed. It withholds every line that could hold project text and says how many it withheld.

Write its output, as it is, as the section `counts`.

## Step 3. The gates today

Run `feedback gates --plugins const-`. It takes the same plugins as `feedback counts`. For each check of those plugins it prints the exit code and how many lines of each kind the check printed. It never prints a finding. Exit code 0 is green, 2 is findings, 1 means the check could not run.

Write its output, as it is, as the section `gates`.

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

Show the developer the list with your reading of each task, and ask them to correct it. Their correction wins over your reading. Then write the section `tasks`, one line per task.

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

Run `feedback check --file <the file>`. It searches the file for this project's own words and for anything shaped like a path, an address or a link. Each hit names its line and its section. For each hit, rewrite that section in general words and run the check again, until it is green. A hit above the first section means the file was changed by hand: write every section again into a new file. The check does not judge the lines that `feedback write` made: the title, the version line and the nine headings.

The check knows names. It does not look for a project word that is also a word of the output of `feedback counts` or `feedback gates`, such as `report`. It cannot know a secret that is told in other words. So read the whole file once more as a stranger would, and fix what you find.

Close by telling the developer three things, in your own words:

1. The file is theirs.
2. They should read every line before they send it.
3. They can send the file as an issue of the kit's repository, which everyone can read. Or they can send it by a private way they already have to the kit's authors. When they are unsure, the private way is the safer one.
