"""Stdlib-only executable wrapper for the mock broker inside a virtax machine."""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

from elcaro.agentbroker import MockTranscriptBroker
from elcaro.agentbroker_http import BrokerHTTPService


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("usage: agentbench_broker_server.py CONFIG.json", file=sys.stderr)
        return 2
    config = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    broker = MockTranscriptBroker(
        task_responses=config["task_responses"],
        machine_id=config["machine_id"],
        max_calls=int(config.get("max_calls", 1)),
        task_request_sha256s=config["task_request_sha256s"],
    )
    service = BrokerHTTPService(
        broker,
        host=str(config["host"]),
        port=int(config["port"]),
    ).start()
    print(json.dumps({"ok": True, "port": service.port}), flush=True)
    threading.Event().wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
