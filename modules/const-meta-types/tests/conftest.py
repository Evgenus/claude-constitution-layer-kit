"""The pytest wiring of const-meta-types' fixtures: the shared hooks, the subject of the shared items,
and the scope every test runs in."""

from collections.abc import Iterator

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.testing import acceptance
from constitution_layer_kit.testing.items import Subject
from meta_types_gate import start

# The test file builds its expected messages as it is imported, by the functions the gate uses, so it is
# imported inside a scope of the gate's identity. The fixture below opens the scope that the tests run in.
with identity.declared(start.GATE):
    import test_diagnose  # noqa: F401  (the checks of the setup; each case opens the scope of their entry)
    import test_diagnose_attack_a  # noqa: F401  (the runs of the attack on MT-1 to MT-3)
    import test_diagnose_attack_b  # noqa: F401  (the runs of the attack on MT-4 and MT-5)
    import test_diagnose_attack_c  # noqa: F401  (the runs of the confirming attack on all five)
    import test_diagnose_attack_d  # noqa: F401  (the runs of the last confirming reader)
    import test_meta_types


def pytest_configure(config: pytest.Config) -> None:
    acceptance.configure(config)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    acceptance.collected(items)


@pytest.fixture(scope="session")
def subject() -> Subject:
    return test_meta_types.SUBJECT


@pytest.fixture(scope="session", autouse=True)
def gate_declared() -> Iterator[None]:
    """The one scope of the module's identity, no mode, that every test of the session runs in; an item that
    needs another declaration opens its own inside it, and one that needs none runs in a fresh context."""
    with identity.declared(test_meta_types.IDENTITY):
        yield
