"""The one door of the fence: a proxy on this machine that opens a tunnel to the model's host and refuses
every other name. It sees names and no content, since a tunnel is encrypted from end to end. `asked` keeps
each name that was asked for, with the answer."""

from __future__ import annotations

import select
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Protocol

HOST = "api.anthropic.com"  # the model's host, the one name the door opens
IDLE_SECONDS = 600
PIECE = 65536


class Way(Protocol):
    """How a session reaches what answers it: a port of this machine, the one the fence opens, and the
    variables that send Claude Code there."""

    @property
    def port(self) -> int: ...

    @property
    def variables(self) -> dict[str, str]: ...

    @property
    def asked(self) -> list[tuple[str, bool]]: ...

    def close(self) -> None: ...


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request: object, client_address: object) -> None:
        """A session that breaks a connection off is no failure of the run, and says nothing on the screen."""


class Door:
    def __init__(self) -> None:
        self.asked: list[tuple[str, bool]] = []
        asked = self.asked

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                pass

            def do_CONNECT(self) -> None:
                good = self.path == f"{HOST}:443"
                asked.append((self.path, good))
                if not good:
                    self.send_error(403)
                    return
                try:
                    far = socket.create_connection((HOST, 443), timeout=20)
                except OSError:
                    self.send_error(502)
                    return
                with far:
                    far.settimeout(None)
                    self.send_response(200, "Connection established")
                    self.end_headers()
                    _joined(self.connection, far)

            def _refuse(self) -> None:
                asked.append((self.path, False))
                self.send_error(403)

            do_GET = do_POST = do_PUT = do_HEAD = do_DELETE = do_OPTIONS = do_PATCH = _refuse

        self._server = _Server(("127.0.0.1", 0), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    @property
    def port(self) -> int:
        return self._server.server_port

    @property
    def variables(self) -> dict[str, str]:
        return {"HTTPS_PROXY": f"http://127.0.0.1:{self.port}"}

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def _joined(near: socket.socket, far: socket.socket) -> None:
    """Passes each piece on to the other side until one side ends, or both are silent for long."""
    while True:
        ready, _, _ = select.select((near, far), (), (), IDLE_SECONDS)
        if not ready:
            return
        for one in ready:
            data = one.recv(PIECE)
            if not data:
                return
            (far if one is near else near).sendall(data)
