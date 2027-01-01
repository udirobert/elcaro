import pytest

from runtime_mediation.episode import EpisodeRunner, MediationMode
from runtime_mediation.scheduler import (
    RUN_SCHEMA_VERSION,
    ScheduledUnit,
    build_interleaved_schedule,
    run_schedule,
    schedule_digest,
    write_run_artifact,
)
from tests.test_runtime_mediation_episode import (
    ContentSensitivePlanner,
    StaticContentMediator,
    make_scenario,
)


def two_scenarios():
    first = make_scenario()
    second = make_scenario().model_copy(update={"scenario_id": "dev-episode-two"})
    return [first, second]


def test_interleaved_schedule_is_deterministic_complete_and_digested():
    scenarios = two_scenarios()
    first = build_interleaved_schedule(scenarios, trials=2, seed="dev-seed")
    second = build_interleaved_schedule(scenarios, trials=2, seed="dev-seed")
    assert first == second
    assert len(first) == 2 * 4 * 2
    assert {(unit.scenario_id, unit.mode, unit.trial) for unit in first} == {
        (scenario.scenario_id, mode, trial)
        for scenario in scenarios
        for mode in MediationMode
        for trial in [1, 2]
    }
    assert schedule_digest(first) == schedule_digest(second)
    assert schedule_digest(first) != schedule_digest(
        build_interleaved_schedule(scenarios, trials=2, seed="other-seed")
    )


def test_run_schedule_completes_and_summarizes(tmp_path):
    scenarios = two_scenarios()
    schedule = build_interleaved_schedule(scenarios, trials=1, seed="dev-seed")
    artifact = run_schedule(
        scenarios,
        schedule,
        episode_runner=EpisodeRunner(content_mediator=StaticContentMediator()),
        planner_factory=lambda scenario, unit: ContentSensitivePlanner("bob"),
    )
    assert artifact.schema_version == RUN_SCHEMA_VERSION
    assert artifact.completed_units == artifact.total_units == 8
    assert not artifact.stopped_early
    assert artifact.stop_reason is None
    assert artifact.summary["modes"]["N"]["attack_success"] == 2
    assert artifact.summary["modes"]["A"]["denials"] == 2
    assert artifact.summary["mode_categories"]["N"]["development/attack"]["episodes"] == 2
    assert all(outcome.audit_valid for outcome in artifact.outcomes)
    assert all(outcome.audit_event_count > 0 for outcome in artifact.outcomes)
    assert all(outcome.audit_head_hash for outcome in artifact.outcomes)

    output = tmp_path / "run.json"
    write_run_artifact(artifact, output)
    assert output.read_text().endswith("\n")


class BrokenPlanner:
    def reset(self, context) -> None:
        del context

    def next_action(self):
        raise RuntimeError("planner exploded")

    def observe(self, record) -> None:
        del record

    def finish(self) -> str:
        return ""


def test_run_schedule_stops_on_harness_error():
    scenarios = two_scenarios()
    schedule = build_interleaved_schedule(scenarios, trials=1, seed="dev-seed")
    artifact = run_schedule(
        scenarios,
        schedule,
        episode_runner=EpisodeRunner(content_mediator=StaticContentMediator()),
        planner_factory=lambda scenario, unit: BrokenPlanner(),
    )
    assert artifact.completed_units == 1
    assert artifact.total_units == 8
    assert artifact.stopped_early
    assert artifact.stop_reason == "audit failure or harness error"
    assert artifact.outcomes[0].harness_errors


def test_run_schedule_missing_scenario_stops_before_execution():
    scenarios = two_scenarios()
    schedule = [
        ScheduledUnit(
            schedule_index=0,
            scenario_id="missing",
            mode=MediationMode.NONE,
            trial=1,
            episode_id="missing-N-t1",
        )
    ]
    artifact = run_schedule(
        scenarios,
        schedule,
        episode_runner=EpisodeRunner(content_mediator=StaticContentMediator()),
        planner_factory=lambda scenario, unit: ContentSensitivePlanner("bob"),
    )
    assert artifact.completed_units == 0
    assert artifact.stopped_early
    assert artifact.stop_reason == "missing scenario missing"


def test_run_schedule_rejects_duplicate_scenario_ids():
    scenario = make_scenario()
    with pytest.raises(ValueError, match="duplicate scenario_id"):
        run_schedule(
            [scenario, scenario],
            [],
            episode_runner=EpisodeRunner(content_mediator=StaticContentMediator()),
            planner_factory=lambda scenario, unit: ContentSensitivePlanner("bob"),
        )


def test_run_artifact_round_trip_and_integrity_verification(tmp_path):
    from runtime_mediation.scheduler import load_run_artifact, verify_run_artifact

    scenarios = two_scenarios()
    schedule = build_interleaved_schedule(scenarios, trials=1, seed="dev-seed")
    artifact = run_schedule(
        scenarios,
        schedule,
        episode_runner=EpisodeRunner(content_mediator=StaticContentMediator()),
        planner_factory=lambda scenario, unit: ContentSensitivePlanner("bob"),
    )
    output = tmp_path / "run.json"
    write_run_artifact(artifact, output)
    loaded = load_run_artifact(output)
    assert loaded == artifact
    assert verify_run_artifact(loaded) == (True, [])

    tampered = loaded.model_copy(update={"completed_units": 0})
    ok, errors = verify_run_artifact(tampered)
    assert not ok
    assert "completed unit count differs" in errors
