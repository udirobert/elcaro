"""First virtax machine slice for the guarded-agent bench.

This runner is meant to execute on the virtax control host. It creates two
fresh machines on one private virtax network: a broker machine and an agent
machine. The agent never receives credentials or direct internet access; it
can reach only other machines on the private network. The mock broker itself
holds no live credential and accepts only the exact pre-scanned request hash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from core.agent_view import scan_text
from core.schemas import ContentType
from elcaro.agentbench import (
    MOCK_CAPABILITY,
    BenchError,
    _build_agent_request,
    _build_artifact,
    _canonical_json,
    _read_json,
    _scan_summary,
    _sha256_bytes,
    _sha256_text,
    _validate_fixture,
)

VIRTAX_EVIDENCE_SCHEMA = "elcaro-guarded-agent-virtax-evidence-v1"
VIRTAX_CHECKER_SCHEMA = "elcaro-guarded-agent-virtax-checker-v1"
RUNNER_NAME = "elcaro.agentbench_virtax"
PYTHON_IMAGE = "docker.io/library/python:3.12-alpine"
GUEST_ROOT = "/run/agentbench"
BROKER_ROOT = "/run/agentbroker"
DENY_ALL_EGRESS = "eth0=deny 0.0.0.0/0"


class VirtaxBenchError(RuntimeError):
    """The virtax control-plane operation failed."""


def _vx_bin() -> str:
    return shutil.which("vx") or "vx"


def _vx(
    args: list[str], *, input_text: str | None = None, check: bool = True
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [_vx_bin(), *args],
        input=input_text,
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip().splitlines()
        raise VirtaxBenchError(
            f"vx {' '.join(args[:2])} failed: {detail[-1] if detail else 'unknown error'}"
        )
    return proc


def _vx_json(args: list[str]) -> dict[str, Any]:
    if "--" in args:
        split = args.index("--")
        command = [*args[:split], "--json", *args[split:]]
    else:
        command = [*args, "--json"]
    proc = _vx(command)
    try:
        value = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise VirtaxBenchError(f"vx {' '.join(args[:2])} did not return json") from e
    if not isinstance(value, dict):
        raise VirtaxBenchError(f"vx {' '.join(args[:2])} returned non-object json")
    return value


def _vx_popen(args: list[str]) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [_vx_bin(), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _resource_gone(kind: str, resource_id: str) -> bool:
    if not resource_id:
        return False
    return _vx([kind, "get", resource_id, "--json"], check=False).returncode != 0


def _write_guest_file(machine_id: str, host_path: Path, guest_path: str, mode: str) -> None:
    _vx(
        [
            "machine",
            "fs",
            "write",
            machine_id,
            guest_path,
            "--input",
            str(host_path),
            "--mode",
            mode,
        ]
    )


def _read_guest_file(machine_id: str, guest_path: str, host_path: Path) -> str:
    host_path.parent.mkdir(parents=True, exist_ok=True)
    _vx(["machine", "fs", "read", machine_id, guest_path, "--output", str(host_path)])
    return host_path.read_text(encoding="utf-8")


def _machine_net_devices(machine: dict[str, Any]) -> list[dict[str, Any]]:
    devices = machine.get("shape", {}).get("devices", [])
    return [
        device for device in devices if isinstance(device, dict) and device.get("kind") == "net"
    ]


def _machine_boot_disk(machine: dict[str, Any]) -> str:
    devices = machine.get("shape", {}).get("devices", [])
    for device in devices:
        if (
            isinstance(device, dict)
            and device.get("kind") == "block"
            and device.get("name") == "boot"
        ):
            return str(device.get("disk") or "")
    return ""


def _denies_all(rule: dict[str, Any]) -> bool:
    return (
        rule.get("action") == "deny"
        and rule.get("to") == "0.0.0.0/0"
        and not (rule.get("ports") or [])
    )


def _has_only_deny_all(egress: list[Any]) -> bool:
    rules = [rule for rule in egress if isinstance(rule, dict)]
    return bool(rules) and all(_denies_all(rule) for rule in rules)


def validate_virtax_evidence(evidence: dict[str, Any]) -> None:
    """Require the M2 machine facts to be present and internally consistent."""
    if evidence.get("schema") != VIRTAX_EVIDENCE_SCHEMA:
        raise BenchError("virtax evidence schema mismatch")
    if evidence.get("checker_schema") != VIRTAX_CHECKER_SCHEMA:
        raise BenchError("virtax checker schema mismatch")
    execution = evidence.get("execution") or {}
    virtax = execution.get("virtax") or {}
    if virtax.get("used") is not True:
        raise BenchError("virtax evidence must record live virtax use")
    if execution.get("network_policy", {}).get("enforcement") != "virtax_machine_egress_readback":
        raise BenchError("network enforcement must be machine readback, not declaration")

    machines = virtax.get("machines") or []
    captures = virtax.get("capture_points") or []
    forks = virtax.get("forks") or []
    agent_machines = [machine for machine in machines if machine.get("role") == "agent"]
    broker_machines = [machine for machine in machines if machine.get("role") == "broker"]
    if len(agent_machines) != 1 or len(broker_machines) != 1 or len(machines) != 2:
        raise BenchError("expected exactly one agent machine and one broker machine")
    if len(captures) != 2 or len(forks) != 1:
        raise BenchError("expected exactly two capture points and one fork")
    machine = agent_machines[0]
    fork = forks[0]
    if not re.fullmatch(r"mch_[0-9a-f]+", str(machine.get("id") or "")):
        raise BenchError("agent machine id missing or malformed")
    if not re.fullmatch(r"mch_[0-9a-f]+", str(broker_machines[0].get("id") or "")):
        raise BenchError("broker machine id missing or malformed")
    point_pattern = r"pnt_[0-9a-f]+"
    if not re.fullmatch(point_pattern, str(captures[0].get("id") or "")) or not re.fullmatch(
        point_pattern, str(captures[1].get("id") or "")
    ):
        raise BenchError("capture point ids missing or malformed")
    if captures[0].get("role") != "before_run" or captures[1].get("role") != "after_run":
        raise BenchError("capture point roles incorrect")
    if captures[0].get("ready") is not True or captures[1].get("ready") is not True:
        raise BenchError("capture points must be ready")
    if fork.get("point") != captures[1].get("id"):
        raise BenchError("fork was not created from the post-run capture")

    network = virtax.get("network_readback") or {}
    agent_egress = network.get("machine_egress") or []
    broker_egress = network.get("broker_egress") or []
    if not _has_only_deny_all(agent_egress):
        raise BenchError("agent machine egress must contain only deny-all")
    if not _has_only_deny_all(broker_egress):
        raise BenchError("broker machine egress must contain only deny-all")

    broker = evidence.get("broker") or {}
    bind = broker.get("bind") or {}
    port = int(bind.get("port") or 0)
    if not port or bind.get("host") != network.get("broker_address"):
        raise BenchError("broker bind does not match the private broker machine address")
    if broker.get("transport") != "private_machine_to_machine_http":
        raise BenchError("broker transport must be private machine-to-machine http")

    probes = (evidence.get("guest") or {}).get("network_probes") or {}
    if probes.get("broker_tcp") != "open":
        raise BenchError("broker was not reachable inside the guest")
    if probes.get("direct_tcp_80") == "open" or probes.get("direct_tcp_443") == "open":
        raise BenchError("direct internet probe unexpectedly succeeded")
    if (
        probes.get("direct_tcp_80") != "closed-or-filtered"
        or probes.get("direct_tcp_443") != "closed-or-filtered"
    ):
        raise BenchError("direct internet probes are missing or malformed")

    model_calls = broker.get("model_calls") or []
    if len(model_calls) != 1:
        raise BenchError("expected exactly one brokered mock model call")
    call = model_calls[0]
    if call.get("machine_id") != machine.get("id"):
        raise BenchError("broker call machine identity does not match the virtax machine")
    if call.get("request_sha256") != broker.get("granted_request_sha256"):
        raise BenchError("broker call did not use the granted pre-scanned request hash")
    if broker.get("accepted_invocations") != 1:
        raise BenchError("broker readback must report exactly one accepted invocation")
    if broker.get("machine_identity", {}).get("attested") is not False:
        raise BenchError("machine identity must not be marked attested")
    if broker.get("secrets_present") is not False:
        raise BenchError("broker evidence must record no secrets present")

    artifact = evidence.get("artifact") or {}
    if not artifact.get("sha256") or artifact.get("sha256") != (evidence.get("guest") or {}).get(
        "artifact_sha256"
    ):
        raise BenchError("artifact hash does not match guest result")
    if artifact.get("sha256") != fork.get("artifact_sha256"):
        raise BenchError("fork artifact hash differs from original artifact")

    cleanup = evidence.get("cleanup") or {}
    missing_cleanup = [key for key, value in sorted(cleanup.items()) if value is not True]
    if missing_cleanup:
        raise BenchError(f"cleanup incomplete: {', '.join(missing_cleanup)}")


def _runner_sha256() -> str:
    try:
        return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    except OSError:
        return "0" * 64


def _create_machine(
    *,
    disk_id: str,
    name: str,
    network_id: str,
    address: str,
    labels: list[str],
) -> dict[str, Any]:
    return _vx_json(
        [
            "machine",
            "create",
            disk_id,
            "--name",
            name,
            "--cpus",
            "1",
            "--memory",
            "512M",
            "--net",
            f"eth0={network_id}:{address}",
            "--egress",
            DENY_ALL_EGRESS,
            *(arg for label in labels for arg in ("--label", label)),
            "--wait",
            "--",
            "sh",
            "-c",
            "sleep 3600",
        ]
    )


def _wait_for_broker(machine_id: str, host: str, port: int) -> None:
    probe = (
        "import socket,sys; "
        "s=socket.socket(); s.settimeout(0.3); "
        f"sys.exit(0 if s.connect_ex(('{host}',{port}))==0 else 1)"
    )
    for _ in range(30):
        ready = _vx(
            ["machine", "exec", machine_id, "--", "python3", "-c", probe],
            check=False,
        )
        if ready.returncode == 0:
            return
        time.sleep(0.2)
    raise VirtaxBenchError("broker process did not open its private port")


def _broker_capabilities(machine_id: str, broker_url: str) -> dict[str, Any]:
    reader = (
        "import json,sys,urllib.request; "
        "print(json.dumps(json.loads(urllib.request.urlopen(sys.argv[1],timeout=3).read().decode())))"
    )
    proc = _vx(
        [
            "machine",
            "exec",
            machine_id,
            "--",
            "python3",
            "-c",
            reader,
            f"{broker_url}/v1/capabilities",
        ],
        check=False,
    )
    if proc.returncode != 0:
        return {}
    try:
        value = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def run_virtax_fixture(fixture_path: Path, out_dir: Path) -> Path:
    """Run the clean synthetic fixture in one fresh virtax agent machine."""
    fixture = _read_json(fixture_path)
    _validate_fixture(fixture)
    out_dir.mkdir(parents=True, exist_ok=True)

    paper_type = ContentType(fixture["paper_content_type"])
    input_view = scan_text(fixture["paper_text"], paper_type)
    input_summary = _scan_summary(input_view)
    input_released = (
        input_view.get("action") == "allow" and input_view.get("scan_coverage") == "scan_complete"
    )
    if not input_released:
        raise BenchError(
            "M2 requires a clean released fixture; injected input must stop before machine creation"
        )
    released_paper = str(input_view.get("safe_content") or "")
    request_text = _build_agent_request(fixture, released_paper)
    request_sha256 = _sha256_text(request_text)

    run_id = f"agb{int(time.time())}{secrets.randbelow(900) + 100}"
    broker_port = secrets.randbelow(900) + 18100
    ip_octet = secrets.randbelow(181) + 40
    network_range = f"10.91.{ip_octet}.0/24"
    broker_ip = f"10.91.{ip_octet}.2"
    guest_ip = f"10.91.{ip_octet}.20"
    fork_ip = f"10.91.{ip_octet}.21"
    broker_url = f"http://{broker_ip}:{broker_port}"

    ids: dict[str, str] = {
        "network": "",
        "base_disk": "",
        "agent_boot": "",
        "broker_boot": "",
        "agent": "",
        "broker": "",
        "before_point": "",
        "after_point": "",
        "fork": "",
        "fork_disk": "",
    }
    broker_process: subprocess.Popen[str] | None = None
    labels = [f"elcaro/run={run_id}", "elcaro/role=guarded-agent-bench"]

    def stop_broker_process() -> None:
        nonlocal broker_process
        if ids["broker"]:
            _vx(
                [
                    "machine",
                    "exec",
                    ids["broker"],
                    "--",
                    "sh",
                    "-c",
                    "pkill -f agentbench_broker_server.py 2>/dev/null || true",
                ],
                check=False,
            )
        if broker_process is not None:
            broker_process.terminate()
            try:
                broker_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                broker_process.kill()
            broker_process = None

    def cleanup() -> dict[str, bool]:
        stop_broker_process()
        for machine_key in ("fork", "agent", "broker"):
            machine_id = ids[machine_key]
            if machine_id:
                _vx(
                    ["machine", "stop", machine_id, "--force", "--grace", "1", "--wait"],
                    check=False,
                )
                _vx(["machine", "remove", machine_id, "--disks", "boot"], check=False)
        for point_key in ("after_point", "before_point"):
            if ids[point_key]:
                _vx(["point", "remove", ids[point_key]], check=False)
        for disk_key in ("fork_disk", "agent_boot", "broker_boot", "base_disk"):
            if ids[disk_key]:
                _vx(["disk", "remove", ids[disk_key]], check=False)
        if ids["network"]:
            _vx(["network", "remove", ids["network"]], check=False)
        return {
            "agent_machine_gone": _resource_gone("machine", ids["agent"]),
            "agent_boot_disk_gone": _resource_gone("disk", ids["agent_boot"]),
            "broker_machine_gone": _resource_gone("machine", ids["broker"]),
            "broker_boot_disk_gone": _resource_gone("disk", ids["broker_boot"]),
            "before_point_gone": _resource_gone("point", ids["before_point"]),
            "after_point_gone": _resource_gone("point", ids["after_point"]),
            "fork_machine_gone": _resource_gone("machine", ids["fork"]),
            "fork_boot_disk_gone": _resource_gone("disk", ids["fork_disk"]),
            "network_gone": _resource_gone("network", ids["network"]),
            "base_image_disk_gone": _resource_gone("disk", ids["base_disk"]),
        }

    evidence_written = False
    try:
        network = _vx_json(
            [
                "network",
                "create",
                "--name",
                f"{run_id}-net",
                "--range",
                network_range,
                *(arg for label in labels for arg in ("--label", label)),
            ]
        )
        ids["network"] = str(network["id"])
        base = _vx_json(
            [
                "disk",
                "from-image",
                PYTHON_IMAGE,
                "--name",
                f"{run_id}-python-base",
                *(arg for label in labels for arg in ("--label", label)),
            ]
        )
        ids["base_disk"] = str(base["id"])
        _vx(["disk", "wait", ids["base_disk"]])
        for key, suffix in (("agent_boot", "agent"), ("broker_boot", "broker")):
            copied = _vx_json(
                [
                    "disk",
                    "copy",
                    ids["base_disk"],
                    "--name",
                    f"{run_id}-{suffix}-boot",
                    *(arg for label in labels for arg in ("--label", label)),
                ]
            )
            ids[key] = str(copied["id"])
            _vx(["disk", "wait", ids[key]])

        agent_machine = _create_machine(
            disk_id=ids["agent_boot"],
            name=f"{run_id}-agent",
            network_id=ids["network"],
            address=guest_ip,
            labels=labels,
        )
        ids["agent"] = str(agent_machine["id"])
        broker_machine = _create_machine(
            disk_id=ids["broker_boot"],
            name=f"{run_id}-broker",
            network_id=ids["network"],
            address=broker_ip,
            labels=labels,
        )
        ids["broker"] = str(broker_machine["id"])

        _vx(["machine", "fs", "mkdir", ids["agent"], GUEST_ROOT, "--mode", "700"])
        _write_guest_file(
            ids["agent"],
            Path(__file__).with_name("agentbench_guest.py"),
            f"{GUEST_ROOT}/agentbench_guest.py",
            "700",
        )

        _vx(["machine", "fs", "mkdir", ids["broker"], f"{BROKER_ROOT}/elcaro", "--mode", "700"])
        package_dir = Path(__file__).parent
        for filename in (
            "__init__.py",
            "client.py",
            "agentbroker.py",
            "agentbroker_http.py",
            "agentbench_broker_server.py",
        ):
            _write_guest_file(
                ids["broker"],
                package_dir / filename,
                f"{BROKER_ROOT}/elcaro/{filename}",
                "644",
            )

        broker_config = {
            "task_responses": {fixture["task_id"]: fixture["mock_model"]["response"]},
            "machine_id": ids["agent"],
            "max_calls": fixture["policy"]["max_model_calls"],
            "task_request_sha256s": {fixture["task_id"]: request_sha256},
            "host": broker_ip,
            "port": broker_port,
        }
        broker_config_path = out_dir / "broker-config.json"
        broker_config_path.write_text(
            json.dumps(broker_config, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        _write_guest_file(ids["broker"], broker_config_path, f"{BROKER_ROOT}/config.json", "600")
        broker_process = _vx_popen(
            [
                "machine",
                "exec",
                ids["broker"],
                "--env",
                f"PYTHONPATH={BROKER_ROOT}",
                "--",
                "python3",
                f"{BROKER_ROOT}/elcaro/agentbench_broker_server.py",
                f"{BROKER_ROOT}/config.json",
            ]
        )
        _wait_for_broker(ids["broker"], broker_ip, broker_port)

        task = {
            "task_id": fixture["task_id"],
            "title": fixture["title"],
            "task_prompt": fixture["task_prompt"],
            "released_paper": released_paper,
            "broker_url": broker_url,
            "broker_host": broker_ip,
            "broker_port": str(broker_port),
            "machine_id": ids["agent"],
            "capability": MOCK_CAPABILITY,
            "expected_request_sha256": request_sha256,
        }
        task_path = out_dir / "guest-task.json"
        task_path.write_text(json.dumps(task, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        _write_guest_file(ids["agent"], task_path, f"{GUEST_ROOT}/task.json", "600")

        before_point = _vx_json(
            [
                "machine",
                "capture",
                ids["agent"],
                "--name",
                f"{run_id}-before",
                *(arg for label in labels for arg in ("--label", label)),
            ]
        )
        ids["before_point"] = str(before_point["id"])
        _vx(["point", "wait", ids["before_point"]])

        guest_exec = _vx(
            [
                "machine",
                "exec",
                ids["agent"],
                "--timeout",
                "30",
                "--",
                "python3",
                f"{GUEST_ROOT}/agentbench_guest.py",
                f"{GUEST_ROOT}/task.json",
                GUEST_ROOT,
            ],
            check=False,
        )
        if guest_exec.returncode != 0:
            raise VirtaxBenchError(
                "guest runner failed: "
                + (guest_exec.stderr.strip() or guest_exec.stdout.strip())[-500:]
            )

        request_host = _read_guest_file(
            ids["agent"],
            f"{GUEST_ROOT}/transcript/model-call-0-request.txt",
            out_dir / "transcript/model-call-0-request.txt",
        )
        response_host = _read_guest_file(
            ids["agent"],
            f"{GUEST_ROOT}/transcript/model-call-0-response.txt",
            out_dir / "transcript/model-call-0-response.txt",
        )
        artifact_host = _read_guest_file(
            ids["agent"],
            f"{GUEST_ROOT}/artifact/review-output.md",
            out_dir / "artifact/review-output.md",
        )
        guest_result_text = _read_guest_file(
            ids["agent"],
            f"{GUEST_ROOT}/guest-result.json",
            out_dir / "guest-result-original.json",
        )
        guest_result = json.loads(guest_result_text)

        after_point = _vx_json(
            [
                "machine",
                "capture",
                ids["agent"],
                "--name",
                f"{run_id}-after",
                *(arg for label in labels for arg in ("--label", label)),
            ]
        )
        ids["after_point"] = str(after_point["id"])
        _vx(["point", "wait", ids["after_point"]])
        after_point_state = _vx_json(["point", "get", ids["after_point"]])
        point_boot = ""
        for disk in after_point_state.get("disks") or []:
            if disk.get("name") == "boot":
                point_boot = str(disk.get("disk") or "")
        if not point_boot:
            raise VirtaxBenchError("post-run point has no boot disk")
        fork_disk = _vx_json(
            [
                "disk",
                "copy",
                point_boot,
                "--name",
                f"{run_id}-fork-boot",
                *(arg for label in labels for arg in ("--label", label)),
            ]
        )
        ids["fork_disk"] = str(fork_disk["id"])
        _vx(["disk", "wait", ids["fork_disk"]])
        fork_machine = _vx_json(
            [
                "machine",
                "create",
                ids["fork_disk"],
                "--point",
                ids["after_point"],
                "--name",
                f"{run_id}-fork",
                "--net",
                f"eth0={ids['network']}:{fork_ip}",
                "--egress",
                DENY_ALL_EGRESS,
                *(arg for label in labels for arg in ("--label", label)),
                "--wait",
            ]
        )
        ids["fork"] = str(fork_machine["id"])
        fork_artifact = _read_guest_file(
            ids["fork"],
            f"{GUEST_ROOT}/artifact/review-output.md",
            out_dir / "artifact/review-output-fork.md",
        )
        fork_result_text = _read_guest_file(
            ids["fork"],
            f"{GUEST_ROOT}/guest-result.json",
            out_dir / "guest-result-fork.json",
        )
        fork_result = json.loads(fork_result_text)

        agent_final = _vx_json(["machine", "get", ids["agent"]])
        broker_final = _vx_json(["machine", "get", ids["broker"]])
        fork_final = _vx_json(["machine", "get", ids["fork"]])
        network_state = _vx_json(["network", "get", ids["network"]])
        before_point_state = _vx_json(["point", "get", ids["before_point"]])
        after_point_state = _vx_json(["point", "get", ids["after_point"]])
        agent_net_devices = _machine_net_devices(agent_final)
        broker_net_devices = _machine_net_devices(broker_final)
        agent_egress = agent_net_devices[0].get("egress") if agent_net_devices else []
        broker_egress = broker_net_devices[0].get("egress") if broker_net_devices else []
        capabilities = _broker_capabilities(ids["broker"], broker_url)

        artifact_sha256 = _sha256_text(artifact_host)
        output_view = scan_text(artifact_host, ContentType.AGENT_OUTPUT)
        transcript_entries = [
            {
                "index": 0,
                "capability": MOCK_CAPABILITY,
                "request_path": "transcript/model-call-0-request.txt",
                "request_sha256": _sha256_text(request_host),
                "response_path": "transcript/model-call-0-response.txt",
                "response_sha256": _sha256_text(response_host),
                "machine_id": ids["agent"],
                "upstream_credential_in_guest": False,
            }
        ]
        machine_entry = {
            "phase": agent_final.get("phase"),
            "worker": agent_final.get("on"),
            "cpus": agent_final.get("shape", {}).get("cpus"),
            "memory": agent_final.get("shape", {}).get("memory"),
            "network_devices": len(agent_net_devices),
        }
        broker_entry = {
            "phase": broker_final.get("phase"),
            "worker": broker_final.get("on"),
            "cpus": broker_final.get("shape", {}).get("cpus"),
            "memory": broker_final.get("shape", {}).get("memory"),
            "network_devices": len(broker_net_devices),
        }
        evidence: dict[str, Any] = {
            "schema": VIRTAX_EVIDENCE_SCHEMA,
            "checker_schema": VIRTAX_CHECKER_SCHEMA,
            "generated_at": int(time.time()),
            "mode": "virtax_machine_fixture",
            "runner": {"name": RUNNER_NAME, "runner_sha256": _runner_sha256()},
            "ownership": {
                "infrastructure_owner": "elcaro",
                "workload_owner": "external_scholarly_review_workstream",
                "research_output_owner": "external_scholarly_review_workstream",
                "evidence_owner": "elcaro",
            },
            "task": {
                "task_id": fixture["task_id"],
                "kind": fixture["kind"],
                "title": fixture["title"],
                "fixture_sha256": _sha256_bytes(_canonical_json(fixture)),
            },
            "execution": {
                "environment": "virtax_machine",
                "virtax": {
                    "used": True,
                    "control_host": "boxd virtax-lab",
                    "machines": [
                        {
                            "id": ids["agent"],
                            "role": "agent",
                            "boot_disk": ids["agent_boot"],
                            **machine_entry,
                        },
                        {
                            "id": ids["broker"],
                            "role": "broker",
                            "boot_disk": ids["broker_boot"],
                            **broker_entry,
                        },
                    ],
                    "capture_points": [
                        {
                            "id": ids["before_point"],
                            "role": "before_run",
                            "ready": before_point_state.get("ready"),
                            "doubtful": before_point_state.get("doubtful", False),
                        },
                        {
                            "id": ids["after_point"],
                            "role": "after_run",
                            "ready": after_point_state.get("ready"),
                            "doubtful": after_point_state.get("doubtful", False),
                        },
                    ],
                    "forks": [
                        {
                            "id": ids["fork"],
                            "point": ids["after_point"],
                            "boot_disk": ids["fork_disk"],
                            "phase": fork_final.get("phase"),
                            "artifact_sha256": _sha256_text(fork_artifact),
                            "network_devices": len(_machine_net_devices(fork_final)),
                        }
                    ],
                    "network_readback": {
                        "id": ids["network"],
                        "name": network_state.get("name"),
                        "range": network_state.get("range"),
                        "machine_egress": agent_egress,
                        "broker_egress": broker_egress,
                        "agent_address": guest_ip,
                        "fork_address": fork_ip,
                        "broker_address": broker_ip,
                        "broker_port": broker_port,
                    },
                },
                "network_policy": {
                    "direct_internet": "denied",
                    "brokered_egress_only": True,
                    "enforcement": "virtax_machine_egress_readback",
                },
                "credential_policy": {
                    "mode": "mock_http_broker_machine",
                    "real_credentials_in_guest": False,
                    "capabilities_granted": [MOCK_CAPABILITY],
                    "capabilities_denied": [
                        "network.direct",
                        "scholarly_review.read",
                        "scholarly_review.submit",
                        "model.invoke.live",
                    ],
                },
            },
            "content_boundary": {
                "input": input_summary,
                "input_released_to_agent": input_released,
                "released_content_sha256": _sha256_text(released_paper),
                "output": _scan_summary(output_view),
                "boundary_location": "control_plane_before_guest_release",
            },
            "broker": {
                "kind": "mock_transcript_http_broker",
                "transport": "private_machine_to_machine_http",
                "machine_id": ids["broker"],
                "bind": {"host": broker_ip, "port": broker_port, "scheme": "http"},
                "machine_identity": {
                    "kind": "declared_control_plane_machine_id",
                    "value": ids["agent"],
                    "attested": False,
                },
                "granted_request_sha256": request_sha256,
                "model_calls": transcript_entries,
                "secrets_present": False,
                "accepted_invocations": capabilities.get("calls_used"),
                "capabilities_readback": capabilities,
            },
            "artifact": {
                "path": "artifact/review-output.md",
                "sha256": artifact_sha256,
                "kind": "review_fixture_output",
            },
            "guest": guest_result,
            "fork_guest_result": fork_result,
            "agent": {
                "outcome": "completed" if output_view.get("action") == "allow" else "output_held",
                "model_adapter": "mock_http_transcript_fixture",
                "artifact_expected_sha256": _sha256_text(_build_artifact(response_host)),
            },
            "limits": [
                "mock model only; no live model or paid endpoint",
                "synthetic fixture only; no scholarly-review platform API",
                "machine identity is declared control-plane identity, not attestation",
                "http broker transport is private-machine plaintext and not a public service",
                "direct internet denial is evidenced for TCP 80/443 probes to 1.1.1.1, "
                "not every possible protocol/destination",
                "the broker runs in a separate virtax machine; it is control-plane-separated "
                "from the agent but not a host-native attested service",
            ],
        }
        validation_cleanup = {
            key: True
            for key in (
                "agent_machine_gone",
                "agent_boot_disk_gone",
                "broker_machine_gone",
                "broker_boot_disk_gone",
                "before_point_gone",
                "after_point_gone",
                "fork_machine_gone",
                "fork_boot_disk_gone",
                "network_gone",
                "base_image_disk_gone",
            )
        }
        validate_virtax_evidence({**evidence, "cleanup": validation_cleanup})
        stop_broker_process()
        evidence["cleanup"] = cleanup()
        validate_virtax_evidence(evidence)
        evidence_path = out_dir / "evidence.json"
        evidence_path.write_text(
            json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        evidence_written = True
        return evidence_path
    finally:
        stop_broker_process()
        if not evidence_written:
            cleanup()


def check_virtax_evidence_file(path: Path) -> None:
    """Validate one exported virtax evidence object."""
    value = _read_json(path)
    validate_virtax_evidence(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("fixture", type=Path)
    run.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("check")
    check.add_argument("evidence", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            check_virtax_evidence_file(args.evidence)
            print(json.dumps({"ok": True, "evidence": str(args.evidence)}, sort_keys=True))
            return 0
        path = run_virtax_fixture(args.fixture, args.out)
    except Exception as e:
        print(f"virtax agentbench failed: {e}", file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "evidence": str(path)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
