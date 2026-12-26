"""This module's own dials, parsed once from its namespace as the shared reader hands it over.
The module has no dial for its gate beyond the two every gate has, `severity` and `log_dir`, which
the shared code reads. The third, `accepted`, is the diagnosis's: the gate takes it, whatever it
holds, and check D11 judges it. Parsing here refuses any other key, so that a misspelt one is a
configuration failure, never a setting ignored in silence."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit.dials import GATE_KEYS, refuse_unknown_keys

from .model import ACCEPTED

KEYS = (*GATE_KEYS, ACCEPTED)  # any value of `accepted` is taken here


def parse(own: Mapping[str, object]) -> None:
    refuse_unknown_keys(own, KEYS)
