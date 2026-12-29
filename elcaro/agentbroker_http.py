"""Small private-network HTTP transport for the mock capability broker.

This is deliberately stdlib-only because the first guest-side transport test
must be easy to reproduce inside a minimal virtax machine. It is not a public
internet service: bind it to a private/control-plane address, keep live
credentials outside the guest, and treat machine identity as declared
control-plane identity rather than attestation.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from elcaro.agentbroker import BrokerError, MockTranscriptBroker

MAX_BODY_BYTES = 200_000


class BrokerHTTPService:
    """Run one MockTranscriptBroker behind a bounded JSON HTTP transport."""

    def __init__(self, broker: MockTranscriptBroker, *, host: str = "127.0.0.1", port: int = 0):
        self.broker = broker
        self.host = host
        self.requested_port = port
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        if self._server is None:
            return self.requested_port
        return int(self._server.server_address[1])

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> BrokerHTTPService:
        if self._server is not None:
            return self
        broker = self.broker

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def _json(self, status: int, value: dict[str, Any]) -> None:
                data = json.dumps(value, sort_keys=True).encode("utf-8")
                self.send_response(status)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _read_body(self) -> dict[str, Any] | None:
                try:
                    length = int(self.headers.get("content-length", "0"))
                except ValueError:
                    self._json(400, {"ok": False, "error": "invalid content length"})
                    return None
                if length < 1 or length > MAX_BODY_BYTES:
                    self._json(400, {"ok": False, "error": "invalid body length"})
                    return None
                try:
                    value = json.loads(self.rfile.read(length).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return None
                if not isinstance(value, dict):
                    self._json(400, {"ok": False, "error": "request must be an object"})
                    return None
                return value

            def do_GET(self) -> None:  # noqa: N802
                if self.path == "/healthz":
                    self._json(200, {"ok": True})
                    return
                if self.path == "/v1/capabilities":
                    self._json(
                        200,
                        {
                            "ok": True,
                            "capabilities": [broker.capability],
                            "max_calls": broker.max_calls,
                            "calls_used": len(broker.invocations),
                        },
                    )
                    return
                self._json(404, {"ok": False, "error": "unknown endpoint"})

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/v1/invoke":
                    self._json(404, {"ok": False, "error": "unknown endpoint"})
                    return
                body = self._read_body()
                if body is None:
                    return
                capability = body.get("capability")
                task_id = body.get("task_id")
                machine_id = body.get("machine_id")
                request_text = body.get("request_text")
                if not all(
                    isinstance(value, str)
                    for value in (capability, task_id, machine_id, request_text)
                ):
                    self._json(400, {"ok": False, "error": "missing or invalid string fields"})
                    return
                try:
                    invocation = broker.invoke(
                        capability,
                        task_id=task_id,
                        machine_id=machine_id,
                        request_text=request_text,
                    )
                except BrokerError as e:
                    reason = str(e)
                    status = 429 if "limit" in reason else 403
                    self._json(status, {"ok": False, "error": reason})
                    return
                self._json(
                    200,
                    {
                        "ok": True,
                        "capability": invocation.capability,
                        "task_id": invocation.task_id,
                        "machine_id": invocation.machine_id,
                        "request_sha256": invocation.request_sha256,
                        "response_sha256": invocation.response_sha256,
                        "response_text": invocation.response_text,
                    },
                )

        self._server = ThreadingHTTPServer((self.host, self.requested_port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def close(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def __enter__(self) -> BrokerHTTPService:
        return self.start()

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()
