"""What looks on while a session runs, where the order of things counts and the end state cannot tell it."""

from __future__ import annotations

import contextvars
import threading
from collections.abc import Callable
from contextlib import AbstractContextManager, suppress
from time import monotonic

from .. import messages
from .model import CouldNotRun

EVERY = 0.005  # the seconds between two looks, at the least


class Watch:
    """Looks again and again from the start of the session to its end, and once more after that.

    `look` reads the copy and keeps what it saw. It may say True where nothing more is to be seen, and then it
    is the last one. A folder can move under it, so a look that fails with an `OSError` or a `CouldNotRun`
    counts for nothing, and the next one sees more. Any other failure is a defect of the module. It must not
    lose a paid run, so it is kept until the judge asks for `sound`.

    `first` is entered before the first look, such as the `Before` of the scenario.

    Between two looks it waits as long as the last one took, and never less than `every` seconds. So a look
    at a large project keeps no processor busy. A look can come late or miss a change that came and went, so
    what it keeps must be a time of the file system's own, or be told as unseen."""

    def __init__(
        self,
        look: Callable[[], bool | None],
        *first: AbstractContextManager[object],
        every: float = EVERY,
    ) -> None:
        self._look, self._first, self._every = look, first, every
        self._over = threading.Event()
        self._broke: BaseException | None = None
        self._looks = 0  # those that came to their end
        self._thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self) -> Watch:
        for each in self._first:
            each.__enter__()
        # a thread starts with no context of its own, and the identity of the gate stands in it
        context = contextvars.copy_context()
        self._thread = threading.Thread(target=context.run, args=(self._run,), daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._over.set()
        self._thread.join()
        for each in reversed(self._first):
            each.__exit__(None, None, None)

    def _run(self) -> None:
        wait = self._every
        while True:
            over = self._over.wait(wait)  # asked before the look, so that one look comes after the end
            began = monotonic()
            try:
                with suppress(OSError, CouldNotRun):
                    done = self._look()
                    self._looks += 1
                    if done:
                        return
            except BaseException as exc:
                self._broke = exc
                return
            if over:
                return
            wait = max(self._every, monotonic() - began)

    def sound(self) -> Watch:
        """This watch, for the judge, once it is known that no look broke it off, and that one at the least
        came to its end."""
        if self._broke is not None:
            raise RuntimeError(messages.o19_watch_broke(type(self._broke).__name__, str(self._broke)))
        if not self._looks:
            raise RuntimeError(messages.o19_watch_saw_nothing())
        return self
