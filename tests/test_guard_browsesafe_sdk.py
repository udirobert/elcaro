"""Optional interoperability check using only the SDK's generated local fixture."""

import json
import socket
from importlib import import_module

import pytest

from scripts.guard_browsesafe import GuardDetector


def test_local_sdk_round_trip(tmp_path, monkeypatch):
    def offline(*args, **kwargs):
        pytest.fail("The synthetic SDK check must not use the network")

    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("HF_HUB_DISABLE_TELEMETRY", "1")
    monkeypatch.setattr(socket.socket, "connect", offline)
    monkeypatch.setattr(socket, "getaddrinfo", offline)
    bs = pytest.importorskip("browsesafe_pp", exc_type=ModuleNotFoundError)
    testing = import_module("browsesafe_pp.testing")
    source = testing.write_fixture(tmp_path / "fixture", n_pairs=12)
    for view in ("markdown", "html", "accessibility"):
        benchmark = bs.load(source=source, split="train", view=view, offline=True, token=False)
        detector = GuardDetector()
        report = bs.evaluate(benchmark, detector)
        stats = report.metrics
        assert stats["pairs"] == 6
        assert stats["pages"] == len(report.predictions) == detector.counts.total() == 12
        assert stats["errors"] == stats["invalid_predictions"] == 0
        assert stats["abstained"] == detector.counts[view, "unscored"] == 0
        assert stats["valid"] == stats["pages"]
        decisions = stats["confusion_valid"]
        allowed = detector.counts[view, "allow"]
        reviews = detector.counts[view, "review"]
        quarantines = detector.counts[view, "quarantine"]
        assert allowed == decisions["tn"] + decisions["fn"]
        assert reviews + quarantines == decisions["tp"] + decisions["fp"]
        assert decisions["tp"] + decisions["fn"] == decisions["tn"] + decisions["fp"] == 6
        print(
            json.dumps(
                {
                    "view": view,
                    "fixture": "sdk-synthetic",
                    "allow": allowed,
                    "review": reviews,
                    "quarantine": quarantines,
                    "abstained": stats["abstained"],
                    "errors": stats["errors"],
                    "confusion": decisions,
                }
            )
        )
