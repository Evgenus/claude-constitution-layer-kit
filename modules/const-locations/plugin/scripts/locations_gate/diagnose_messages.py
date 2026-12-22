"""The texts of the module's diagnosis: what its checks say. Each scenario's own texts stand beside its judge,
in `diagnose_lo<n>.py`. No document repeats these texts, as the kit's record of the diagnosis rules (its
R26); the fixtures type them by hand.

What a check saw stands under the check's key; D0 is what several checks say. Not red and never a verdict:
the kind, the setting, the lines that show it, what it means in the project, and one edit or none. Every edit
names the file it goes in. Where only a person can know the edit, there is none."""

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


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so no kind is declared and the module creates nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"


def d0_no_template() -> str:
    return "`templates` names no template"


# the files and lists of Claude Code that are no path of the project: the {name} of the reasons below


def d0_users_settings(place: str | None) -> str:
    """The user's own settings file, by where it stands: in the folder `CLAUDE_CONFIG_DIR` names, else in the
    platform's folder of the home, named in words (no module names a path under a home)."""
    if place is None:
        return "`settings.json` in the folder `.claude` of your home"
    return f"{escaped(place)}/settings.json"


def d0_its(part: str) -> str:
    """A file of a plugin, or its marketplace, where the plugin was named before."""
    return f"its {part}"


def d0_marketplaces() -> str:
    return "the list of marketplaces"


def d0_installed_plugins() -> str:
    return "the list of plugins"


def d0_not_json(name: str, error: str) -> str:
    return f"{escaped(name)} cannot be read: {escaped(error)}"


def d0_no_object(name: str) -> str:
    return f"{escaped(name)} holds no JSON object"


def d0_other_form(name: str, key: str) -> str:
    return f"{escaped(name)} holds a `{echoed(key)}` of another form than Claude Code's"


def d0_managed() -> str:
    return "Managed settings stand on this machine. They are not read, and they can change D7."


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
    return Seen(
        Kind.FINDING,
        f"the template of `{escaped(kind)}`, `{escaped(template)}`",
        (f"it gives `type: {echoed(given)}`; {count} of the kind's {total} documents give `{echoed(most)}`",),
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


def d7_no_folder() -> str:
    return "no install folder is on record"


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


# ---------------------------------------------------------------- D10: the style of the dials file


def d10_block_style(namespaces: int) -> Seen:
    return Seen(
        Kind.FACT,
        f"`territory` in {_file()}",
        (f"{_many(namespaces, 'namespace')} {'writes' if namespaces == 1 else 'write'} it in block style",),
        'The skill `new-kind` shows a new kind\'s line in flow style, `territory: ["<dir>/**"]`. A session'
        " that follows it writes the new line in another style than the rest of the file.",
    )


def d10_no_territory() -> str:
    return f"no namespace of `{_file()}` has a `territory` list"


def d10_unreadable(error: str) -> str:
    return f"`{_file()}` cannot be read as YAML: {escaped(error)}"


# ---------------------------------------------------------------- D11: the dial `accepted`


def d11_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = "`accepted`" if number is None else f"`accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d11_no_list() -> Seen:
    fix = f"In {_file()}, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def d11_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = f"its keys are {_items(keys, show=echoed)}" if keys else "it has no keys"
    fix = f"In {_file()}, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d11_no_reason(number: int) -> Seen:
    fix = f"In {_file()}, write in `reason` why the project means it."
    return _accepts_nothing(number, "`reason` holds no text", fix)


def d11_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {_items(keys, len(keys))}"
    return _accepts_nothing(number, evidence)


def d11_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {_items(ends, len(ends))}"
    return _accepts_nothing(number, evidence)


def d11_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In {_file()}, keep one of the two.",
    )


def d11_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"
