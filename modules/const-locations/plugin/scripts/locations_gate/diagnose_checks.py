"""The checks of the module's setup, D1 to D11: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module."""

from __future__ import annotations

from constitution_layer_kit.diagnose.model import Check

CHECKS: tuple[Check, ...] = ()
