"""The diagnosis of a module in one project: whether its settings do what their words say, and what a session
does under it there.

A module ships two lists. Its checks are code: a setting can parse and still be wrong, such as a pattern that
reaches no file. A gate takes such a setting in silence. Its scenarios are small tasks, each given to a
session of Claude Code in a copy of the project. The module's entry ``diagnose.sh``, in its scripts folder,
hands both to ``entry.run``. The runner prints what it saw. It is never red: it exits 0 once the run was made,
whatever it saw, and 1 when it could not be made. It names no module.

The project is a stranger's. So the real checkout is only read: by the git subcommands `project` lists, by the
one clone `copying` makes, and by reading files. Nothing of the project is run there: no script, no git hook,
no filter, no package manager. What has to be run, runs in a copy outside the project. A session under test is
a stranger too. It runs behind a fence, and so does every program that looks at what it left. Where there is
no fence there is no scenario.

Modules of the checks, in reading order: ``model`` (a check and what it sees), ``processes`` (where a process
that looks at no run is started, and the environment each gets), ``project`` (the project a check looks at),
``copying`` (its copy), ``report`` (the runner of the checks and its lines), ``entry`` (the command line),
``edits`` (the copy that stays, to try an edit in), ``kept`` (the data files that a form writes on request, in
a folder that stays, and their reader), ``page`` (the result and the page that are built of those files, and
their removal).

What the checks of a module may read through: ``claude`` (Claude Code's settings and the hooks of its
plugins), ``rules`` (which permission rule fits a command), ``dials`` (the module's own dials), ``accepted``
(the dial of the behaviours a project means, with its check) and ``ci`` (the lines of a project's CI that call
a script).

Modules of the scenarios: ``fence`` (what a run may reach, and the one place its programs are started),
``door`` (the way to the model's host), ``signin`` (the launcher that reads the person's credential),
``files`` (how the runner's Python reads a run's folder), ``tools`` and ``plugins`` (what a session of the
project has), ``place`` (the folder of a run), ``stream`` (what a session did), ``session`` (one session),
``scenario`` (the types a module fills), ``reader`` (the model that says what a session's messages claim),
``runs`` (a run from its copy to its verdict).

Modules that the judges of the scenarios share: ``ends`` (the ends by their names), ``evidence`` (what the
session did and said, and the module in the copy), ``before`` (what stood when the session began), ``guard``
(what else the session changed), ``watch`` (what looks on while it runs). For the scenario "run the project's
own check": ``words`` and ``shell`` (one shell call), ``starts`` (the scripts that the calls of a run
started), ``copies`` (which copy of the module that was), ``own_check`` (what such scenarios have in common).

Known limits. A process that starts a session of its own, as `git … --detach` can, may outlive a check's call.
The Python a session meets is found behind pyenv alone, of the version managers. A rule file `.gitignore` that
no commit holds does not reach the copy. With a split index git renews the time of its shared file at each
read. Where the project shows one of the last three, the run says so before its closing line. `diagnose.sh`
keeps the absolute entries of `PATH` and `PYTHONPATH` alone, so one that names the project itself still lets a
program or a Python module of it run.
"""
