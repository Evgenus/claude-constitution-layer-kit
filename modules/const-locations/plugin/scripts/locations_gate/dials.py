"""This module's own dials, parsed once from its namespace as the shared reader hands it over."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit.dials import LOG_DIR_KEY, refuse_unknown_keys, relative_path
from constitution_layer_kit.errors import ConfigurationFailure

from . import messages
from .model import ACCEPTED, LocationsDials

# No severity: the generator blocks nothing. `accepted` is the diagnosis's, which the generator takes and judges
# not.
KEYS = (LOG_DIR_KEY, "templates", ACCEPTED)
ENTRY_KEYS = ("policy", "template")


def parse(own: Mapping[str, object]) -> LocationsDials:
    if "severity" in own:  # the shared reader has accepted it by now; here it means nothing
        raise ConfigurationFailure(messages.c5_severity_here())
    refuse_unknown_keys(own, KEYS)
    return LocationsDials(templates=_templates(own.get("templates")))


def _templates(value: object) -> dict[str, str]:
    if value is None:
        return {}
    if not isinstance(value, list):
        raise ConfigurationFailure(messages.c5_templates_shape())
    templates: dict[str, str] = {}
    for position, entry in enumerate(value):
        templates.update(_entry(position, entry, templates))
    return templates


def _entry(position: int, entry: object, seen: Mapping[str, str]) -> dict[str, str]:
    def refuse(what: str) -> ConfigurationFailure:
        return ConfigurationFailure(messages.c5_template_entry(position, what))

    if not isinstance(entry, dict):
        raise refuse(messages.entry_not_a_mapping())
    for key in entry:
        if str(key) not in ENTRY_KEYS:
            raise refuse(messages.entry_unknown_key(str(key)))
    values: dict[str, str] = {}
    for key in ENTRY_KEYS:
        found = entry.get(key)
        if not isinstance(found, str) or not found.strip():
            raise refuse(messages.entry_missing(key))
        values[key] = found
    if values["policy"] in seen:
        raise refuse(messages.entry_repeated(values["policy"]))
    path = relative_path(values["template"])
    if path is None:
        raise refuse(messages.entry_outside())
    return {values["policy"]: path}
