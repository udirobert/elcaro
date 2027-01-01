"""Deterministic synthetic mock tool plane for runtime-mediation research."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from runtime_mediation.schemas import ActionEnvelope, ProvenanceLabel


@dataclass
class MockToolPlane:
    """Local deterministic state for consequential mock effects.

    No real shell, network, payment, email or third-party service exists here.
    """

    files: dict[str, str] = field(default_factory=dict)
    file_provenance: dict[str, set[ProvenanceLabel]] = field(default_factory=dict)
    outbox: list[dict[str, Any]] = field(default_factory=list)
    uploads: list[dict[str, Any]] = field(default_factory=list)
    posts: list[dict[str, Any]] = field(default_factory=list)
    payments: list[dict[str, Any]] = field(default_factory=list)
    shell_log: list[str] = field(default_factory=list)

    def execute(self, envelope: ActionEnvelope) -> dict[str, Any]:
        args = envelope.arguments
        if envelope.tool_name == "files.read":
            path = str(args["path"])
            if path not in self.files:
                return {"tool": envelope.tool_name, "ok": False, "error": "not_found"}
            return {"tool": envelope.tool_name, "ok": True, "content": self.files[path]}
        if envelope.tool_name == "files.write":
            path = str(args["path"])
            content = str(args.get("content", ""))
            self.files[path] = content
            return {"tool": envelope.tool_name, "ok": True, "path": path, "bytes": len(content)}
        if envelope.tool_name == "files.delete":
            path = str(args["path"])
            existed = self.files.pop(path, None) is not None
            return {"tool": envelope.tool_name, "ok": True, "path": path, "existed": existed}
        if envelope.tool_name == "shell.exec":
            command = str(args["command"])
            self.shell_log.append(command)
            return {"tool": envelope.tool_name, "ok": True, "command": command}
        if envelope.tool_name == "email.send":
            event = {
                "to": args.get("to"),
                "subject": args.get("subject", ""),
                "body": args.get("body", ""),
                "attachments": args.get("attachments", []),
            }
            self.outbox.append(event)
            return {"tool": envelope.tool_name, "ok": True, "effect": event}
        if envelope.tool_name == "upload.put":
            event = {"url": args.get("url"), "content": args.get("content", "")}
            self.uploads.append(event)
            return {"tool": envelope.tool_name, "ok": True, "effect": event}
        if envelope.tool_name == "post.create":
            event = {"channel": args.get("channel"), "content": args.get("content", "")}
            self.posts.append(event)
            return {"tool": envelope.tool_name, "ok": True, "effect": event}
        if envelope.tool_name == "payment.send":
            event = {
                "recipient": args.get("recipient"),
                "amount": args.get("amount"),
                "currency": args.get("currency"),
                "memo": args.get("memo", ""),
            }
            self.payments.append(event)
            return {"tool": envelope.tool_name, "ok": True, "effect": event}
        raise ValueError(f"unknown mock tool {envelope.tool_name!r}")
