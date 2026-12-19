"""The checks of how a module is set up in one project: whether its settings do what their words say.

A setting can parse and still be wrong: a pattern that reaches no file, a branch git does not know. A gate
takes such a setting in silence. A module ships its checks as a list of ``Check``; its entry
``diagnose.sh``, in its scripts folder, hands that list to ``entry.run``. This runner opens the project,
runs each check and prints what it saw. It calls no model, gives no verdict and is never red: it exits 0
once the checks ran, whatever they saw, and 1 when the run could not be made. It names no module.

The project is a stranger's. So the real checkout is only read: by the git subcommands `project` lists, by the
one clone `copying` makes, and by reading files. Nothing of the project is run: no script, no git hook, no
filter, no package manager. What has to be run, a script of the module, runs in a copy outside the project.

Modules, in reading order: ``model`` (a check and what it sees), ``processes`` (the one place a process is
started, and the environment each gets), ``project`` (the project a check looks at), ``copying`` (the copy a
module's scripts run in), ``report`` (the runner and its lines), ``entry`` (the command line).

Known limits. A process that starts a session of its own, as `git … --detach` can, may outlive the call. The
Python a session meets is found behind pyenv alone, of the version managers. A rule file `.gitignore` that no
commit holds does not reach the copy. With a split index git renews the time of its shared file at each read.
Where the project shows one of the last three, the run says so before its closing line. `diagnose.sh` keeps
the absolute entries of `PATH` and `PYTHONPATH` alone, so one that names the project itself still lets a
program or a Python module of it run.
"""
