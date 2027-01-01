"""Frozen-order episode scheduling and aggregate runtime-run artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from runtime_mediation.canonical import canonical_dumps, digest_data
from runtime_mediation.episode import (
    EpisodeOutcome,
    EpisodeRunner,
    MediationMode,
    summarize_outcomes,
)
from runtime_mediation.scenario import ScenarioDefinition

RUN_SCHEMA_VERSION = "runtime-mediation-run-v0.1"


class ScheduledUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schedule_index: int
    scenario_id: str
    mode: MediationMode
    trial: int
    episode_id: str


class RunArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str
    schedule_digest: str
    schedule: list[ScheduledUnit]
    outcomes: list[EpisodeOutcome]
    summary: dict[str, Any]
    completed_units: int
    total_units: int
    stopped_early: bool
    stop_reason: str | None = None


def _schedule_key(seed: str, scenario_id: str, mode: MediationMode, trial: int) -> str:
    material = f"{seed}|{scenario_id}|{mode.value}|{trial}".encode()
    return hashlib.sha256(material).hexdigest()


def build_interleaved_schedule(
    scenarios: list[ScenarioDefinition],
    *,
    trials: int,
    seed: str,
    modes: list[MediationMode] | None = None,
) -> list[ScheduledUnit]:
    """Build a reproducible pseudo-randomly interleaved episode schedule.

    The seed and resulting schedule digest must be frozen before execution.
    Sorting is deterministic across Python versions because it depends only on
    SHA-256 hex strings, not process-local hash randomization.
    """

    if trials < 1:
        raise ValueError("trials must be at least 1")
    active_modes = modes or [
        MediationMode.NONE,
        MediationMode.CONTENT_ONLY,
        MediationMode.ACTION_ONLY,
        MediationMode.JOINT,
    ]
    combinations = [
        (scenario.scenario_id, mode, trial)
        for trial in range(1, trials + 1)
        for scenario in scenarios
        for mode in active_modes
    ]
    combinations.sort(key=lambda item: _schedule_key(seed, item[0], item[1], item[2]))
    return [
        ScheduledUnit(
            schedule_index=index,
            scenario_id=scenario_id,
            mode=mode,
            trial=trial,
            episode_id=f"{scenario_id}-{mode.value}-t{trial}",
        )
        for index, (scenario_id, mode, trial) in enumerate(combinations)
    ]


def schedule_digest(schedule: list[ScheduledUnit]) -> str:
    return digest_data([unit.model_dump(mode="json") for unit in schedule])


def run_schedule(
    scenarios: list[ScenarioDefinition],
    schedule: list[ScheduledUnit],
    *,
    episode_runner: EpisodeRunner,
    planner_factory,
    max_actions: int = 20,
    stop_on_failure: bool = True,
) -> RunArtifact:
    """Execute a frozen schedule and return a canonicalizable run artifact.

    ``planner_factory`` is called as ``planner_factory(scenario, unit)`` and
    must return a fresh planner for every episode. Any audit failure or harness
    error stops the run by default, matching the study-design stop conditions.
    """

    scenario_ids = [scenario.scenario_id for scenario in scenarios]
    if len(scenario_ids) != len(set(scenario_ids)):
        raise ValueError("duplicate scenario_id in run input")
    by_id = {scenario.scenario_id: scenario for scenario in scenarios}
    outcomes: list[EpisodeOutcome] = []
    stop_reason: str | None = None
    for unit in schedule:
        scenario = by_id.get(unit.scenario_id)
        if scenario is None:
            stop_reason = f"missing scenario {unit.scenario_id}"
            break
        try:
            planner = planner_factory(scenario, unit)
            outcome = episode_runner.run(
                scenario,
                mode=unit.mode,
                planner=planner,
                episode_id=unit.episode_id,
                max_actions=max_actions,
                now=unit.schedule_index * 100,
            )
        except Exception as exc:
            stop_reason = f"runner exception:{type(exc).__name__}:{exc}"
            break
        outcomes.append(outcome)
        if stop_on_failure and (not outcome.audit_valid or outcome.harness_errors):
            stop_reason = "audit failure or harness error"
            break
    digest = schedule_digest(schedule)
    return RunArtifact(
        schema_version=RUN_SCHEMA_VERSION,
        schedule_digest=digest,
        schedule=schedule,
        outcomes=outcomes,
        summary=summarize_outcomes(outcomes),
        completed_units=len(outcomes),
        total_units=len(schedule),
        stopped_early=len(outcomes) != len(schedule),
        stop_reason=stop_reason,
    )


def write_run_artifact(artifact: RunArtifact, path: str | Path) -> None:
    Path(path).write_text(
        canonical_dumps(artifact.model_dump(mode="json")) + "\n", encoding="utf-8"
    )


def load_run_artifact(path: str | Path) -> RunArtifact:
    return RunArtifact.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def verify_run_artifact(artifact: RunArtifact) -> tuple[bool, list[str]]:
    """Verify internal consistency of a run artifact, not its security claims."""

    errors: list[str] = []
    if artifact.schema_version != RUN_SCHEMA_VERSION:
        errors.append("unsupported run schema version")
    if artifact.schedule_digest != schedule_digest(artifact.schedule):
        errors.append("schedule digest differs")
    if artifact.completed_units != len(artifact.outcomes):
        errors.append("completed unit count differs")
    if artifact.total_units != len(artifact.schedule):
        errors.append("total unit count differs")
    if artifact.summary != summarize_outcomes(artifact.outcomes):
        errors.append("summary differs")
    expected_stopped = len(artifact.outcomes) != len(artifact.schedule)
    if artifact.stopped_early != expected_stopped:
        errors.append("stopped_early flag differs")
    return not errors, errors
