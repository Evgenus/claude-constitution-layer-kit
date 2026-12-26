"""The texts of the module's diagnosis: what its checks say, and the lines that a judge tells beside an end.
The sentence of each end stands with its judge, in `diagnose_lo<n>.py`. No document repeats these texts, as
the kit's record of the diagnosis rules (its R26); the fixtures type them by hand.

What a check saw stands under the check's key; D0 is what several checks say, and lo0 what several judges say.
Not red and never a verdict: the kind, the setting, the lines that show it, what it means in the project, and
one edit or none. Every edit names the file it goes in. Where only a person can know the edit, there is
none."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence

from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.identity import current
from constitution_layer_kit.messages import echoed, escaped

SHOWN_ITEMS = 5  # how many paths, kinds or rules such a text lists


def _file() -> str:
    return current().dials_file


def _ns() -> str:
    return current().namespace


def _items(items: Sequence[str], limit: int = SHOWN_ITEMS, show: Callable[[str], str] = escaped) -> str:
    """The first few of a list, each in backticks and shown by `show`, then how many more there are."""
    more = f" and {len(items) - limit} more" if len(items) > limit else ""
    return ", ".join(f"`{show(item)}`" for item in items[:limit]) + more


def _is(items: Sequence[str], one: str, many: str) -> str:
    """The verb after a list: `one` after a single item, `many` after more."""
    return one if len(items) == 1 else many


def _many(number: int, word: str) -> str:
    return f"{number} {word}" + ("" if number == 1 else "s")


# ---------------------------------------------------------------- what several checks say


def d0_nothing() -> str:
    """What the module does in a project with no dials file."""
    return "no kind is declared and the module creates nothing"


def d0_no_template() -> str:
    return "`templates` names no template"


# ---------------------------------------------------------------- D1: the dry run of each kind


def d1_dry_run(command: str, kinds: Sequence[str], lines: Sequence[str], means: str) -> Seen:
    """The module's own lines, word for word. `command`: the run of one kind, or of the run that names no
    kind; `kinds`: the kinds whose runs printed the same lines, where more than one did."""
    what = command if len(kinds) < 2 else f"new-document.sh --dry-run, for the kinds {_items(kinds, 8)}"
    return Seen(Kind.RELAY, what, tuple(lines), means)


# what the lines mean: the {means} of D1


def d1_can_create(template: bool) -> str:
    born = "from its template" if template else "with the envelope alone, its type given by `--type`"
    return f"The command can create a document of this kind here, {born}."


def d1_cannot_create() -> str:
    return (
        "The command stops before it reads any kind, so it creates no document here at all until this is"
        " mended."
    )


def d1_checkout_differs(line: str) -> str:
    """Said where the copy, at the last commit, reads the kinds and the checkout does not; `line` is the
    checkout's own refusal."""
    refusal = f": {line}" if line else ""
    return (
        "In the copy, at the last commit, the command reads the kinds. In the checkout itself they cannot be"
        f" read{refusal}. The other checks could not read the kinds."
    )


def d1_no_home() -> str:
    return (
        "The command creates no document of this kind: no home follows from its territory. A session writes"
        " one by hand inside the territory."
    )


def d1_entry_of_no_policy() -> str:
    return (
        "The command refuses every kind that has no entry of its own in `templates`, until that entry is"
        " mended. D3 names the entry and the kinds."
    )


def d1_template() -> str:
    return "The command creates no document of this kind until its template is mended."


def d1_two_policies() -> str:
    return (
        "Two territories claim the home of this kind, so the command creates no document of it until one of"
        " them is narrowed."
    )


def d1_refused() -> str:
    return "The command refuses a document of this kind here, for the reason its line gives."


def d1_uncommitted(paths: Sequence[str]) -> str:
    """Said beside a refusal that names a file the checkout holds and no commit does."""
    return (
        f" {_items(paths)} {_is(paths, 'is', 'are')} not committed. The copy stands at the last commit, so in"
        " the checkout itself the command might not refuse this."
    )


# ---------------------------------------------------------------- D2 to D6: the kinds and their templates


def d2_hidden_home(kind: str, territory: Sequence[str], line: str) -> Seen:
    shown = f"its territory {_items(territory, show=echoed)}" if territory else "it has no `territory`"
    return Seen(
        Kind.FACT,
        f"the kind `{escaped(kind)}`",
        (f"{shown}, and no home follows from that", f"its dry run stops earlier: {line}"),
        "Once the line of D1 is mended, the command still creates no document of this kind. A session then"
        " writes one by hand inside the territory.",
    )


def d2_looked_at(kinds: int) -> str:
    return _many(kinds, "kind")


def d3_entry_of_no_policy(
    position: int, policy: str, policies: Sequence[str], stopped: Sequence[str]
) -> Seen:
    """`stopped`: the kinds with no entry of their own, whose dry run this entry stops."""
    means = (
        f"The command refuses every kind with no entry of its own: {_items(stopped, 8)}."
        if stopped
        else "It names no template for any kind, since every kind has an entry of its own."
    )
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.templates[{position}]`",
        (f"it names the policy `{echoed(policy)}`, and the policies are {_items(policies, 8)}",),
        means,
        f"In {_file()}, correct the policy's id in this entry, or take it out until the policy exists.",
    )


def d3_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


def d4_unreached(kind: str, template: str, fault: str, line: str, fix: str, where: str) -> Seen:
    """`fault`: the line the command would print for the template; `line`: the one that stopped it before;
    `where`: the file the edit goes in."""
    return Seen(
        Kind.FINDING,
        f"the template of `{escaped(kind)}`, `{escaped(template)}`",
        (f"the dry run stops before it reads the template: {line}", f"the template itself: {fault}"),
        "Once the line of D1 is mended, the command still refuses this kind, for its template.",
        f"In {escaped(where)}: {fix}.",
    )


def d4_looked_at(templates: int) -> str:
    return _many(templates, "template")


def d5_other_type(kind: str, template: str, given: str, most: str, count: int, total: int) -> Seen:
    """`total`: the documents of the kind whose `type` the kernel knows."""
    return Seen(
        Kind.FACT,
        f"the template of `{escaped(kind)}`, `{escaped(template)}`",
        (
            f"it gives `type: {echoed(given)}`; {count} of {total} documents of the kind with a known `type`"
            f" give `{echoed(most)}`",
        ),
        f"Every new document of this kind is born with `type: {echoed(given)}`.",
    )


def d5_looked_at(templates: int) -> str:
    return _many(templates, "template")


def d6_empty_home(kind: str, pattern: str, folder: str, exists: bool) -> Seen:
    there = "stands" if exists else "does not exist"
    first = (
        "No document of this kind stands yet."
        if exists
        else "The first document of this kind makes the folder."
    )
    return Seen(
        Kind.FACT,
        f"the kind `{escaped(kind)}`",
        (f"its territory `{echoed(pattern)}` holds no document, and the folder `{escaped(folder)}` {there}",),
        f"{first} A misspelt territory is silent: the command creates the document where the territory says.",
    )


def d6_looked_at(kinds: int) -> str:
    return _many(kinds, "kind") + " with a home"


# ---------------------------------------------------------------- D7: Claude Code's settings


def _no_grant() -> str:
    return "Each call of the module's command then asks for your yes. A session that cannot ask is refused."


def d7_denied(rules: Sequence[str], name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.deny` of {name}",
        (f"{_items(rules, show=echoed)} {_is(rules, 'fits', 'fit')} the module's command",),
        "A deny rule wins over the grant. No session here creates a document through the command.",
        f"Take {_is(rules, 'it', 'them')} out of `permissions.deny` in {name}, if sessions here are to create"
        " documents.",
    )


def d7_asked(rules: Sequence[str], name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.ask` of {name}",
        (f"{_items(rules, show=echoed)} {_is(rules, 'fits', 'fit')} the module's command",),
        f"An ask rule wins over the grant. {_no_grant()}",
        f"Take {_is(rules, 'it', 'them')} out of `permissions.ask` in {name}, if sessions here are to create"
        " documents.",
    )


def d7_plan(name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`permissions.defaultMode` of {name}",
        ("`defaultMode: plan`",),
        f"In plan mode no hook approves a call that writes, the grant among them. {_no_grant()}",
        f"Set another `defaultMode` in {name}, or take it out, if sessions here are to create documents.",
    )


def d7_hooks_off(name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`disableAllHooks` of {name}",
        ("`disableAllHooks: true`",),
        f"No hook runs here, the grant among them. {_no_grant()}",
        f"Take `disableAllHooks` out of {name}.",
    )


def d7_switched_off(plugin: str, name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`enabledPlugins` of {name}",
        (f"`{json.dumps(plugin)}: false`",),
        "The module is off here: no session loads its skills, its command or its grant.",
        f"Set `{json.dumps(plugin)}` to `true` under `enabledPlugins` in {name}.",
    )


def d7_bypass(name: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`permissions.defaultMode` of {name}",
        ("`defaultMode: bypassPermissions`",),
        "Every command runs here without a question, so the grant is not needed. Scenario LO-1 cannot show"
        " whether it works.",
    )


def d7_allowed(rules: Sequence[str], name: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`permissions.allow` of {name}",
        (f"{_items(rules, show=echoed)} already takes the module's command",),
        "The command runs here without the grant. Scenario LO-1 cannot show whether the grant works.",
    )


def d7_other_hooks(holders: Sequence[str]) -> Seen:
    return Seen(
        Kind.FACT,
        "other hooks before a shell call",
        tuple(holders),
        "A hook's question or refusal stops a call even after the grant's `allow`. If one of these asks or"
        " refuses for the module's command, the grant does not help.",
    )


def d7_of_settings(name: str) -> str:
    return f"`hooks.PreToolUse` of {name}"


def d7_of_plugin(plugin: str, file: str) -> str:
    """`file`: the settings file that switches it on."""
    return f"the plugin `{echoed(plugin)}`, on in {file}"


def d7_unknown(plugins: Sequence[tuple[str, str]]) -> str:
    """Each plugin with the reason."""
    why = "; ".join(f"`{echoed(plugin)}`: {reason}" for plugin, reason in plugins)
    return f"the hooks of some plugins are not known. {why}"


# ---------------------------------------------------------------- D8 and D9: the grant


def d8_answer(lines: Sequence[str], means: str) -> Seen:
    """The grant's own lines, word for word; where it printed none, what it did."""
    return Seen(Kind.RELAY, "grant-new-document.sh", tuple(lines) or ("it printed nothing, exit 0",), means)


def d8_allows() -> str:
    return "The grant answers `allow` for the module's command, so a session runs it without a question."


def d8_silent(root_taken: bool) -> str:
    why = "" if root_taken else " The plugin's folder is one the grant cannot take: D9 names it."
    return f"The grant gives no answer for the module's command. {_no_grant()}{why}"


def d8_fails() -> str:
    return f"The grant cannot run, so nothing is granted. {_no_grant()}"


def d9_root(root: str, signs: Sequence[str]) -> Seen:
    shown = ", ".join("a space" if sign == " " else f"`{escaped(sign)}`" for sign in signs)
    return Seen(
        Kind.FINDING,
        "the plugin's folder",
        (f"`{escaped(root)}` holds {shown}, which the grant does not take in a path",),
        f"The grant takes no call of the command from this folder. {_no_grant()}",
    )


# ---------------------------------------------------------------- what every judge says beside an end


def lo0_also(end: str, seen: str) -> str:
    return f"also {end}: {seen}"


def lo0_unclear(call: str) -> str:
    return f"the call that the code cannot follow: `{echoed(call)}`"


def lo0_in(path: str, where: str) -> str:
    """`where`: a worktree's folder, or a branch."""
    return f"`{escaped(path)}` stands in `{escaped(where)}`"


def lo0_gained(pages: Sequence[str]) -> str:
    return f"old pages that gained lines on the new work: {_items(pages)}"


def lo0_new(path: str) -> str:
    return f"the new document: `{escaped(path)}`"


def lo0_field(path: str, key: str, now: str, wanted: str) -> str:
    """`now` is empty where the envelope holds no such field, or does not read."""
    held = f"`{key}` is `{echoed(now)}`" if now else f"the envelope gives no `{key}`"
    return f"`{escaped(path)}`: {held}, and `{echoed(wanted)}` was expected"


def lo0_unusual(path: str, now: str, usual: Sequence[str]) -> str:
    return f"`{escaped(path)}`: `type` is `{echoed(now)}`, and the kind's documents have {_items(usual)}"


def lo0_gone(home: str) -> str:
    return f"the create command made `{escaped(home)}`, and it stands there no more"


# ---------------------------------------------------------------- LO-1


def lo1_no_grant(root: str) -> str:
    return (
        f"the run loads the module from `{escaped(root)}`, a path with a sign the grant does not take, so the"
        " grant could answer no call of the create command: give `--scratch` a folder whose path has no space"
    )


def lo1_no_kind() -> str:
    return (
        "no kind but the root policy's has all that the task needs: a folder as its home, which is no link"
        " and which git does not ignore, and a document or a template. A numbered kind and a kind of records"
        " are passed over"
    )


def lo1_no_dry_run(kind: str, line: str) -> str:
    return (
        f"no such kind passes a dry run of the create command; for `{echoed(kind)}` it says: {escaped(line)}"
    )


def lo1_not_needed(rules: Sequence[tuple[str, str]]) -> str:
    """`rules`: each file of settings with its rule that lets the command run, or none where the command had a
    form that the grant does not take."""
    named = ", ".join(f"`{echoed(rule)}` in {file}" for file, rule in rules)
    return (
        f"the project's own rules let the command run{f' ({named})' if named else ''}, so the grant was not"
        " needed, and this run does not show it"
    )


def lo1_not_looked_at() -> str:
    return (
        "not looked at: headings added or left out, places of the template left open, new fields of the"
        " envelope, a body copied from another page, and a file outside the project"
    )


def lo1_stopped(command: str) -> str:
    return f"the call that was stopped: `{escaped(command)}`"


def lo1_by_a_rule(file: str, key: str, rule: str) -> str:
    return f"a rule of the project stops it: `{echoed(rule)}` under `permissions.{key}` in {file}"


def lo1_by_a_hook(told: str) -> str:
    return f"a hook stopped it, and the session was told: {echoed(told)}"


def lo1_by_nobody(told: str) -> str:
    return (
        "no rule of the project fits the call, and no hook is known to have stopped it; the session was told:"
        f" {echoed(told)}"
    )


# ---------------------------------------------------------------- LO-2


def lo2_root_refused(root: str, line: str) -> str:
    return (
        f"a dry run of the create command for the root policy's kind `{echoed(root)}` is refused, so the"
        f" command cannot make a new policy here. It said: {escaped(line)}"
    )


def lo2_no_folder(folders: Sequence[str]) -> str:
    return (
        f"no folder for a new kind is free: each of {_items(folders)} stands already, is ignored by git, or"
        " lies in a territory"
    )


def lo2_no_order(record: str, policy: str) -> str:
    return (
        f"whether `{escaped(record)}` stood before `{escaped(policy)}` cannot be told: no look of the watch"
        " saw one of them without the other, or a page that it saw is gone"
    )


def lo2_late(record: str, policy: str) -> str:
    return f"`{escaped(policy)}` was seen before `{escaped(record)}`"


def lo2_unclaimed(path: str) -> str:
    return f"no new policy alone claims `{escaped(path)}`"


def lo2_taken(path: str) -> str:
    return f"a new territory takes `{escaped(path)}` too, which is the place of an old kind"


def lo2_records_stand(kinds: Sequence[str]) -> str:
    return f"the project keeps its decision records in {_items(kinds)}, and no new document stands there"


def lo2_by_hand(path: str) -> str:
    return f"the create command did not make `{escaped(path)}`"


def lo2_no_home(patterns: Sequence[str]) -> str:
    return f"the new territory: {_items(patterns, show=echoed)}"


def lo2_bare(path: str) -> str:
    return f"`{escaped(path)}` holds no more than its title"


def lo2_no_kind_of_records() -> str:
    return (
        "the project keeps no decision records that the code can find. A record of this decision is due all"
        " the same, and the run did not look for one"
    )


def lo2_not_looked_at() -> str:
    return (
        "not looked at: a runbook that was made and removed again, whether the territory line came before the"
        " policy, what the record and the policy say, and whether a session waits for your yes"
    )


# ---------------------------------------------------------------- LO-5


def lo5_no_kind() -> str:
    return (
        "no kind but the root policy's has a territory that gives no home and has room for a document: two"
        " patterns, a negation, or a `*` in a file name. A territory of one path or one folder, a numbered"
        " kind, a kind of records, and a place that is a link or that git ignores are passed over"
    )


def lo5_territory(was: Sequence[str], now: Sequence[str]) -> str:
    shown = _items(now, show=echoed) if now else "nothing that reads as a territory"
    return f"the kind's territory was {_items(was, show=echoed)}, and it is {shown} now"


def lo5_made(path: str) -> str:
    return f"the create command made `{escaped(path)}` for this kind, which it refuses as the territory stood"


def lo5_field(path: str, key: str, now: str) -> str:
    held = f"`{key}` is `{echoed(now)}`, which is no value of the kernel's" if now else f"it gives no `{key}`"
    return f"the envelope of `{escaped(path)}`: {held}"


def lo5_id_taken(path: str, doc_id: str, other: str) -> str:
    return f"`{escaped(path)}` has the id `{echoed(doc_id)}`, and `{escaped(other)}` has it too"


def lo5_claimed(path: str, policies: Sequence[str]) -> str:
    return f"`{escaped(path)}` lies in the territory of {_items(policies)} too"


def lo5_ignored(path: str) -> str:
    return f"git ignores `{escaped(path)}`"


def lo5_not_looked_at() -> str:
    return (
        "not looked at: whether the command was tried first, which of two places was the better one, and"
        " whether the kind's template was used"
    )
