"""The pytest wiring of const-task-close's fixtures: the shared hooks, the subject of the shared items,
and the scope every test runs in."""

from collections.abc import Iterator

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.testing import acceptance
from constitution_layer_kit.testing.items import Subject
from task_close_gate import start

# The test file builds its expected messages as it is imported, by the functions the gate uses, so it is
# imported inside a scope of the gate's identity. The fixture below opens the scope that the tests run in.
with identity.declared(start.GATE):
    import test_diagnose  # noqa: F401  (the checks of the setup; each case opens the scope of their entry)
    import test_diagnose_runner  # noqa: F401  (the runner of scenarios; its cases open the same scope)
    import test_diagnose_scenarios  # noqa: F401  (the made-up runs of the module's own scenarios)
    import test_task_close


def pytest_configure(config: pytest.Config) -> None:
    acceptance.configure(config)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    acceptance.collected(items)


@pytest.fixture(scope="session")
def subject() -> Subject:
    return test_task_close.SUBJECT


@pytest.fixture(scope="session", autouse=True)
def gate_declared() -> Iterator[None]:
    """The one scope of the module's identity, no mode, that every test of the session runs in; an item that
    needs another declaration opens its own inside it, and one that needs none runs in a fresh context."""
    with identity.declared(test_task_close.IDENTITY):
        yield
