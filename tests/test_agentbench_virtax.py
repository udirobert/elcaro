"""Offline checker tests for the first virtax machine-slice evidence schema."""

from __future__ import annotations

import copy

import pytest

from elcaro.agentbench import BenchError
from elcaro.agentbench_virtax import VIRTAX_EVIDENCE_SCHEMA, validate_virtax_evidence


def valid_evidence() -> dict:
    cleanup = {
        "agent_machine_gone": True,
        "agent_boot_disk_gone": True,
        "broker_machine_gone": True,
        "broker_boot_disk_gone": True,
        "before_point_gone": True,
        "after_point_gone": True,
        "fork_machine_gone": True,
        "fork_boot_disk_gone": True,
        "network_gone": True,
        "base_image_disk_gone": True,
    }
    deny = [{"action": "deny", "to": "0.0.0.0/0", "ports": []}]
    return {
        "schema": VIRTAX_EVIDENCE_SCHEMA,
        "checker_schema": "elcaro-guarded-agent-virtax-checker-v1",
        "execution": {
            "network_policy": {"enforcement": "virtax_machine_egress_readback"},
            "virtax": {
                "used": True,
                "machines": [
                    {"id": "mch_abc123", "role": "agent"},
                    {"id": "mch_def456", "role": "broker"},
                ],
                "capture_points": [
                    {"id": "pnt_111111", "role": "before_run", "ready": True},
                    {"id": "pnt_222222", "role": "after_run", "ready": True},
                ],
                "forks": [{"point": "pnt_222222", "artifact_sha256": "a" * 64}],
                "network_readback": {
                    "machine_egress": deny,
                    "broker_egress": deny,
                    "broker_address": "10.91.50.2",
                },
            },
        },
        "broker": {
            "transport": "private_machine_to_machine_http",
            "bind": {"host": "10.91.50.2", "port": 18123},
            "machine_identity": {"attested": False},
            "granted_request_sha256": "b" * 64,
            "model_calls": [{"machine_id": "mch_abc123", "request_sha256": "b" * 64}],
            "accepted_invocations": 1,
            "secrets_present": False,
        },
        "guest": {
            "artifact_sha256": "a" * 64,
            "network_probes": {
                "broker_tcp": "open",
                "direct_tcp_80": "closed-or-filtered",
                "direct_tcp_443": "closed-or-filtered",
            },
        },
        "artifact": {"sha256": "a" * 64},
        "cleanup": cleanup,
    }


def test_valid_virtax_evidence_shape_is_accepted():
    validate_virtax_evidence(valid_evidence())


@pytest.mark.parametrize(
    ("path", "value", "match"),
    [
        (("execution", "virtax", "used"), False, "live virtax use"),
        (("guest", "network_probes", "direct_tcp_443"), "open", "direct internet"),
        (("execution", "virtax", "forks", 0, "point"), "pnt_111111", "post-run capture"),
        (("broker", "machine_identity", "attested"), True, "attested"),
        (("cleanup", "network_gone"), False, "cleanup incomplete"),
        (("broker", "accepted_invocations"), 2, "exactly one accepted invocation"),
    ],
)
def test_checker_rejects_tampering(path, value, match):
    evidence = copy.deepcopy(valid_evidence())
    target = evidence
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(BenchError, match=match):
        validate_virtax_evidence(evidence)


def test_checker_rejects_unexpected_egress_allowance():
    evidence = copy.deepcopy(valid_evidence())
    evidence["execution"]["virtax"]["network_readback"]["machine_egress"] = [
        {"action": "allow", "to": "10.91.50.2/32", "ports": [18123]},
        {"action": "deny", "to": "0.0.0.0/0", "ports": []},
    ]
    with pytest.raises(BenchError, match="only deny-all"):
        validate_virtax_evidence(evidence)
