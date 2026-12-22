"""The texts of the module's diagnosis: what its checks say. Each scenario's own texts stand beside its judge,
in `diagnose_lo<n>.py`. No document repeats these texts (R26 of dec-0164); the fixtures type them by hand."""

from __future__ import annotations

from constitution_layer_kit.identity import current


def _file() -> str:
    return current().dials_file


def d0_no_dials() -> str:
    return f"there is no `{_file()}`, so no kind is declared and the module creates nothing"


def d0_refused() -> str:
    return "the module refuses its settings; D1 gives its line"
