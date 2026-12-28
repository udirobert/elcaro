"""Core Elcaro IPI detection engine.

Public API:
    from core import IpiDetectionEngine, ScanRequest, ScanResponse
    engine = IpiDetectionEngine()
    result = engine.scan(ScanRequest(content="...", content_type="email"))
"""

from core.agent_view import agent_scan_view
from core.policy import Mode, PartVerdict, PolicyResult, Provider, apply_policy
from core.schemas import (
    ContentType,
    DetectionIndicator,
    RiskLevel,
    ScanRequest,
    ScanResponse,
    TechniqueClass,
)
from core.serv_reasoner import ServClassificationResult, ServReasoner
from core.taxonomy import IpiDetectionEngine

__all__ = [
    "IpiDetectionEngine",
    "agent_scan_view",
    "ScanRequest",
    "ScanResponse",
    "ContentType",
    "RiskLevel",
    "TechniqueClass",
    "DetectionIndicator",
    "ServReasoner",
    "ServClassificationResult",
    "apply_policy",
    "Provider",
    "Mode",
    "PartVerdict",
    "PolicyResult",
]
