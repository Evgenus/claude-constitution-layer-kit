#!/bin/sh
# const-decision-records: POSIX entry point of the checks of the module's setup in a project. Reads no YAML.
# Finds python3, then hands the arguments to the Python entry point, which checks the interpreter
# floor. A missing or too-old interpreter is a configuration failure: exit 1 with the fix on the first
# line, never a silent report. -B: the run leaves no compiled file beside the plugin's code, which can
# stand in the project itself.
# First the two search paths lose each entry that is no absolute path: such an entry means the folder the run
# stands in, so a `git` or a `yaml.py` of the project would run. An absolute entry stays, whatever it names.
absolute() {
  kept=
  rest=$1:
  while [ -n "$rest" ]; do
    entry=${rest%%:*}
    rest=${rest#*:}
    case $entry in /*) kept=${kept:+$kept:}$entry ;; esac
  done
}
absolute "${PATH-}"
PATH=${kept:-/dev/null} # an empty one would name the current folder
absolute "${PYTHONPATH-}"
PYTHONPATH=$kept
export PATH PYTHONPATH
if ! command -v python3 >/dev/null 2>&1; then
  echo "BROKEN: const-decision-records needs python3 — fix: install Python 3.12 or newer (https://www.python.org/downloads/)" >&2
  echo "BROKEN: the checks could not run — none was made" >&2
  exit 1
fi
here=$(dirname "$0")
exec python3 -B "$here/diagnose.py" "$@"
