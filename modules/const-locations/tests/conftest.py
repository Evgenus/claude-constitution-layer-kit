"""The pytest wiring of const-locations' fixtures: the shared hooks, the subject of the shared items,
and the scope every test runs in."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.testing import acceptance
from constitution_layer_kit.testing.items import Subject
from locations_gate import start
from small_project import played

# The test file builds its expected messages as it is imported, by the functions the gate uses, so it is
# imported inside a scope of the gate's identity. The fixture below opens the scope that the tests run in.
with identity.declared(start.GENERATOR):
    import test_locations


def pytest_configure(config: pytest.Config) -> None:
    acceptance.configure(config)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    acceptance.collected(items)


@pytest.fixture(scope="session")
def subject() -> Subject:
    return test_locations.SUBJECT


@pytest.fixture(scope="session", autouse=True)
def gate_declared() -> Iterator[None]:
    """The one scope of the module's identity, no mode, that every test of the session runs in; an item that
    needs another declaration opens its own inside it, and one that needs none runs in a fresh context."""
    with identity.declared(test_locations.IDENTITY):
        yield


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    """Plays each case of a diagnosis item on a small project of its own (`small_project.Small`)."""
    return played(tmp_path)
