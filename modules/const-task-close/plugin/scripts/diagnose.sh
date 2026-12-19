#!/bin/sh
# const-task-close: POSIX entry point of the checks of the module's setup in a project. Reads no YAML.
# Finds python3, then hands the arguments to the Python entry point, which checks the interpreter
# floor. A missing or too-old interpreter is a configuration failure: exit 1 with the fix on the first
# line, never a silent report. -B: the run leaves no compiled file beside the plugin's code, which can
# stand in the project itself.
here=$(dirname "$0")
if ! command -v python3 >/dev/null 2>&1; then
  echo "BROKEN: const-task-close needs python3 — fix: install Python 3.12 or newer (https://www.python.org/downloads/)" >&2
  echo "BROKEN: the checks could not run — none was made" >&2
  exit 1
fi
exec python3 -B "$here/diagnose.py" "$@"
