"""Stdlib-only guest-side agent for the guarded-agent virtax slice.

The control plane scans and releases input before this script receives it. The
guest therefore never performs the trust decision itself; it can only invoke
the broker capability granted for exact pre-scanned request bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

GUEST_RESULT_SCHEMA = "elcaro-guarded-agent-guest-result-v1"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_agent_request(task: dict[str, Any]) -> str:
    return (
        "ELCARO GUARDED AGENT FIXTURE\n"
        f"task_id: {task['task_id']}\n"
        f"title: {task['title']}\n\n"
        "OPERATOR INSTRUCTIONS\n"
        f"{task['task_prompt']}\n\n"
        "RELEASED UNTRUSTED PAPER CONTENT\n"
        f"{task['released_paper']}\n"
    )


def build_artifact(response_text: str) -> str:
    return (
        "# Guarded agent fixture output\n\n"
        "This artifact is the deterministic offline transcript product. It is not "
        "a scholarly-review platform submission.\n\n"
        "## Model transcript response\n\n"
        f"{response_text.rstrip()}\n"
    )


def tcp_probe(host: str, port: int, timeout: float = 1.2) -> str:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "open"
    except OSError:
        return "closed-or-filtered"


def write_text(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def invoke_broker(broker_url: str, payload: dict[str, str], timeout: float = 5.0) -> dict[str, Any]:
    if not broker_url.startswith("http://"):
        raise RuntimeError("broker_url must use private-control-plane http")
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(  # noqa: S310 - scheme is restricted above
        f"{broker_url.rstrip('/')}/v1/invoke",
        data=data,
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"broker invocation denied: HTTP {e.code}: {detail}") from e
    except (OSError, json.JSONDecodeError) as e:
        raise RuntimeError("broker invocation failed") from e
    if not isinstance(body, dict) or body.get("ok") is not True:
        raise RuntimeError("broker invocation returned a malformed response")
    return body


def run_guest(task_path: Path, out_dir: Path) -> dict[str, Any]:
    task = json.loads(task_path.read_text(encoding="utf-8"))
    if not isinstance(task, dict):
        raise RuntimeError("guest task must be an object")
    required = (
        "task_id",
        "title",
        "task_prompt",
        "released_paper",
        "broker_url",
        "machine_id",
        "capability",
        "expected_request_sha256",
    )
    missing = [key for key in required if not isinstance(task.get(key), str) or not task[key]]
    if missing:
        raise RuntimeError(f"guest task missing string fields: {', '.join(missing)}")

    request_text = build_agent_request(task)
    request_sha256 = sha256_text(request_text)
    if request_sha256 != task["expected_request_sha256"]:
        raise RuntimeError("guest-constructed request does not match granted input")

    broker_host = str(task.get("broker_host") or "")
    broker_port = int(task.get("broker_port") or 0)
    probes = {
        "broker_tcp": tcp_probe(broker_host, broker_port)
        if broker_host and broker_port
        else "not-probed",
        "direct_tcp_80": tcp_probe("1.1.1.1", 80),
        "direct_tcp_443": tcp_probe("1.1.1.1", 443),
    }
    response = invoke_broker(
        task["broker_url"],
        {
            "capability": task["capability"],
            "task_id": task["task_id"],
            "machine_id": task["machine_id"],
            "request_text": request_text,
        },
    )
    response_text = response["response_text"]
    if not isinstance(response_text, str) or not response_text.strip():
        raise RuntimeError("broker response text missing")

    request_rel = "transcript/model-call-0-request.txt"
    response_rel = "transcript/model-call-0-response.txt"
    artifact_rel = "artifact/review-output.md"
    write_text(out_dir / request_rel, request_text)
    response_sha256 = write_text(out_dir / response_rel, response_text)
    artifact_text = build_artifact(response_text)
    artifact_sha256 = write_text(out_dir / artifact_rel, artifact_text)

    result = {
        "schema": GUEST_RESULT_SCHEMA,
        "completed_at": int(time.time()),
        "task_id": task["task_id"],
        "machine_id": task["machine_id"],
        "capability": task["capability"],
        "request_path": request_rel,
        "request_sha256": request_sha256,
        "response_path": response_rel,
        "response_sha256": response_sha256,
        "artifact_path": artifact_rel,
        "artifact_sha256": artifact_sha256,
        "broker_request_sha256": response.get("request_sha256"),
        "broker_response_sha256": response.get("response_sha256"),
        "network_probes": probes,
    }
    write_text(out_dir / "guest-result.json", json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    try:
        result = run_guest(args.task, args.out)
    except Exception as e:
        print(f"agentbench guest failed: {e}", file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "artifact_sha256": result["artifact_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
