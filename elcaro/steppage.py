"""Minimal stdio MCP client for StepPage publishing — verdict reports on
StepFun's own page hosting. steppage-mcp is provisioned by Step Code; this
client speaks to it directly so report publishing works outside the editor
too (demo scripts, CI, judge reproduction).
"""

from __future__ import annotations

import json
import os
import select
import subprocess
import time
from pathlib import Path


class SteppageError(Exception):
    pass


class SteppageClient:
    def __init__(self, binary: str = "steppage-mcp", env: dict | None = None):
        launch_env = dict(os.environ)
        if env:
            launch_env.update(env)
        self.proc = subprocess.Popen(  # noqa: S603 - fixed binary name, no shell
            [binary],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=launch_env,
        )
        self._id = 0
        self._call(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "elcaro-verdict-report", "version": "1.0"},
            },
        )
        self._notify("notifications/initialized")

    def _send(self, obj: dict) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write((json.dumps(obj) + "\n").encode())
        self.proc.stdin.flush()

    def _read(self, timeout: float = 30.0) -> dict:
        assert self.proc.stdout is not None
        deadline = time.time() + timeout
        while time.time() < deadline:
            if select.select([self.proc.stdout], [], [], 2)[0]:
                line = self.proc.stdout.readline()
                if line:
                    return json.loads(line)
        raise SteppageError("timed out waiting for steppage-mcp response")

    def _notify(self, method: str) -> None:
        self._send({"jsonrpc": "2.0", "method": method})

    def _call(self, method: str, params: dict) -> dict:
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        response = self._read()
        if "error" in response:
            raise SteppageError(str(response["error"])[:300])
        return response.get("result", {})

    def tool(self, name: str, arguments: dict) -> dict:
        result = self._call("tools/call", {"name": name, "arguments": arguments})
        return result

    def deploy(self, directory: str | Path, name: str, go_live: bool = True) -> dict:
        return self.tool(
            "page_deploy",
            {"path": str(Path(directory).resolve()), "name": name, "goLive": go_live},
        )

    def close(self) -> None:
        try:
            self.proc.kill()
        except Exception:  # noqa: S110 - killing a dead process is expected on cleanup
            pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def publish_report_directory(
    directory: str | Path,
    site_name: str,
    *,
    go_live: bool = True,
) -> dict:
    """Deploy a directory containing index.html to StepFun Page hosting."""
    if not (Path(directory) / "index.html").exists():
        raise SteppageError("directory has no index.html")
    key = os.environ.get("STEPFUN_API_KEY", "").strip()
    if not key:
        raise SteppageError("STEPFUN_API_KEY required for StepPage publishing")
    # The steppage-mcp binary defaults to the China platform host; international
    # platform accounts (platform.stepfun.ai) must override the base URL. Measured
    # 2027-01-02: without this the deploy rejects valid international keys.
    env = {}
    if not os.environ.get("STEPFUN_API_BASE_URL"):
        env["STEPFUN_API_BASE_URL"] = "https://platform.stepfun.ai"
    with SteppageClient(env=env) as client:
        return client.deploy(directory, site_name, go_live=go_live)
