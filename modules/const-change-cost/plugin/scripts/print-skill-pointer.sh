#!/bin/sh
# const-change-cost: the always-on pointer to the module's skill, printed at session start and, as the
# context a subagent starts with, at every subagent's start, so that the skill is loaded at the
# moment it applies. Advisory: it shapes when the skill is loaded and checks nothing. Reads nothing
# but its one argument; its only failure is printing nothing, which costs a session the pointer and
# no count. The text holds no double quote and no backslash, so it stands in JSON unescaped.
pointer='const-change-cost (advisory): before a pull request is opened or merged, or a work branch is merged into the main branch with git merge, load the skill const-change-cost:share-costs.'
if [ "$1" = "--subagent" ]; then
  printf '{"hookSpecificOutput":{"hookEventName":"SubagentStart","additionalContext":"%s"}}\n' "$pointer"
else
  printf '%s\n' "$pointer"
fi
