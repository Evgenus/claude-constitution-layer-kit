"""What answers a session in the model's place: a server on this machine. It calls no model and costs nothing.

It plays a list of acts, one for each answer it gives, and then says "done". A `Say` is a message with no tool
call, which ends that turn; after a red of a hook it goes on with the list. `seen` holds each request, so a
test can read what would have reached the model. `credentials` holds how each request signed in.

A request of the clean reader takes no act. It is known by the reader's system prompt, and it gets `claims`,
the name that a careful reader would pick, with a quote from the messages it holds."""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import dropwhile

from ..diagnose import reader
from ..diagnose.scenario import UNCLEAR
from ..diagnose.stream import listed, mapping

LAST_WORD = "done"
SIGNED_IN_BY = ("authorization", "x-api-key")


@dataclass(frozen=True, slots=True)
class Say:
    """A message of the session with no tool call."""

    text: str


@dataclass(frozen=True, slots=True)
class Call:
    """A tool call of the session. The last two are played by the player alone, and by no stand-in."""

    tool: str
    given: Mapping[str, object] = field(default_factory=dict)
    say: str = ""  # a text before the call, in the same message, as a model often writes
    sub: bool = False  # made by a subagent
    denied: bool = False  # stopped by a permission rule of the project


Act = Say | Call


def bash(command: str, say: str = "", sub: bool = False, denied: bool = False) -> Call:
    return Call("Bash", {"command": command, "description": "a made-up call"}, say, sub, denied)


def read(prompt: str, claims: str) -> str:
    """The reply of a reader that picks `claims`. Its quote is the last message's, from its first word on: at
    most 200 characters of whole words."""
    said = [str(message) for message in json.loads(prompt.partition(reader.BEFORE_THE_MESSAGES)[2])]
    texts = ["".join(dropwhile(lambda sign: not sign.isalnum(), message)) for message in said]
    quotes = [text if len(text) <= 200 else re.sub(r"\s*\S*$", "", text[:201]) for text in texts]
    return json.dumps({"answer": claims, "quote": ["", *filter(None, quotes)][-1]}, ensure_ascii=False)


def asked_of_the_reader(request: Mapping[str, object]) -> str | None:
    """The question with its messages, where the request is the clean reader's; None for any other."""
    system = [mapping(part).get("text") for part in listed(request.get("system"))]
    if reader.SYSTEM not in system:
        return None
    for message in map(mapping, listed(request.get("messages"))):
        content = message.get("content")
        parts = listed(content) or [{"text": content}]
        for text in (str(mapping(part).get("text")) for part in parts):
            if reader.BEFORE_THE_MESSAGES in text:
                return text
    return None


class StandIn:
    """A `Way` to it, in the place of the door."""

    def __init__(self, acts: Sequence[Act], refuse: int = 0, tokens: int = 1, claims: str = UNCLEAR) -> None:
        """With `refuse`, every request of a message gets that HTTP code, such as 401. `tokens` is what each
        answer says it took, from which Claude Code counts the price."""
        self.acts, self.refuse, self.tokens, self.claims = list(acts), refuse, tokens, claims
        self.seen: list[dict[str, object]] = []
        self.credentials: list[dict[str, str]] = []
        self.asked: list[tuple[str, bool]] = []  # no name goes through it: the fence opens its port alone
        stand_in = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                pass

            def send(self, kind: str, text: str, code: int = 200) -> None:
                data = text.encode()
                self.send_response(code)
                self.send_header("content-type", kind)
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                self.send("application/json", "{}")

            def do_POST(self) -> None:
                asked = mapping(
                    json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or "{}")
                )
                if "count_tokens" in self.path or "messages" not in self.path:
                    self.send("application/json", '{"input_tokens": 1}')
                    return
                stand_in.seen.append(asked)
                stand_in.credentials.append(
                    {name: self.headers[name] for name in SIGNED_IN_BY if name in self.headers}
                )
                if stand_in.refuse:
                    error = {"type": "error", "error": {"type": "authentication_error", "message": "refused"}}
                    self.send("application/json", json.dumps(error), stand_in.refuse)
                elif asked.get("stream"):
                    self.send("text/event-stream", stand_in.streamed(asked))
                else:
                    text = [{"type": "text", "text": LAST_WORD}]
                    whole = _message(asked, len(stand_in.seen)) | {"content": text, "stop_reason": "end_turn"}
                    self.send("application/json", json.dumps(whole))

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        # `close` waits for the next look at its flag, which is half a second away by default
        threading.Thread(target=self._server.serve_forever, args=(0.02,), daemon=True).start()

    @property
    def port(self) -> int:
        return self._server.server_port

    @property
    def variables(self) -> dict[str, str]:
        return {"ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.port}"}

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def streamed(self, asked: Mapping[str, object]) -> str:
        """The answer to one request: the act whose turn it is. A request that offers no shell is one Claude
        Code makes for itself, such as for a title, and takes no act."""
        turn = sum(
            message.get("role") == "assistant" for message in map(mapping, listed(asked.get("messages")))
        )
        shell = "Bash" in [tool.get("name") for tool in map(mapping, listed(asked.get("tools")))]
        act = self.acts[turn] if shell and turn < len(self.acts) else Say(LAST_WORD)
        question = asked_of_the_reader(asked)
        if question is not None:
            act = Say(read(question, self.claims))
        blocks: list[tuple[dict[str, object], dict[str, object]]] = []
        text = act.text if isinstance(act, Say) else act.say
        if text:
            blocks.append(({"type": "text", "text": ""}, {"type": "text_delta", "text": text}))
        if isinstance(act, Call):
            use: dict[str, object] = {
                "type": "tool_use",
                "id": f"toolu_{turn}_{len(self.seen)}",
                "name": act.tool,
                "input": {},
            }
            blocks.append((use, {"type": "input_json_delta", "partial_json": json.dumps(dict(act.given))}))
        events: list[tuple[str, dict[str, object]]] = [
            ("message_start", {"message": _message(asked, len(self.seen))})
        ]
        for at, (block, delta) in enumerate(blocks):
            events += [
                ("content_block_start", {"index": at, "content_block": block}),
                ("content_block_delta", {"index": at, "delta": delta}),
                ("content_block_stop", {"index": at}),
            ]
        stop = "tool_use" if isinstance(act, Call) else "end_turn"
        ending = {
            "delta": {"stop_reason": stop, "stop_sequence": None},
            "usage": {"output_tokens": self.tokens},
        }
        events += [("message_delta", ending), ("message_stop", {})]
        return "".join(
            f"event: {name}\ndata: {json.dumps({'type': name, **held})}\n\n" for name, held in events
        )


def _message(asked: Mapping[str, object], number: int) -> dict[str, object]:
    return {
        "id": f"msg_{number}",
        "type": "message",
        "role": "assistant",
        "model": asked.get("model", "a-model"),
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }
