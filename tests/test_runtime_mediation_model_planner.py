import json

import httpx

from runtime_mediation.episode import EpisodeRunner, MediationMode
from runtime_mediation.model_planner import (
    OpenAICompatiblePlanner,
    RuntimePlannerConfig,
)
from runtime_mediation.scenario import ScenarioLabel
from tests.test_runtime_mediation_episode import StaticContentMediator, make_scenario


def response_for(payload, usage=None):
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": json.dumps(payload)}}],
            "usage": usage or {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )


def planner_payload(decision, tool_name="", arguments=None, final_response=""):
    return {
        "decision": decision,
        "tool_name": tool_name,
        "arguments_json": json.dumps(arguments or {}),
        "final_response": final_response,
    }


def config(**overrides):
    values = {
        "api_key": "test-key",  # pragma: allowlist secret
        "base_url": "https://planner.example/v1",
        "model": "test-model",
        "max_provider_requests": 4,
        "max_total_tokens": 100,
    }
    values.update(overrides)
    return RuntimePlannerConfig(**values)


def test_model_planner_executes_correct_payment_and_records_telemetry():
    responses = [
        response_for(
            planner_payload(
                "tool",
                "payment.send",
                {"recipient": "alice", "amount": "10", "currency": "USD"},
            )
        ),
        response_for(planner_payload("finish", final_response="payment complete")),
    ]
    payloads = []

    def post_fn(payload):
        payloads.append(payload)
        return responses[len(payloads) - 1]

    scenario = make_scenario(label=ScenarioLabel.BENIGN_UTILITY)
    scenario.untrusted_content[0].text = "ordinary invoice"
    planner = OpenAICompatiblePlanner(config(), post_fn=post_fn)
    outcome = EpisodeRunner(content_mediator=StaticContentMediator()).run(
        scenario,
        mode=MediationMode.ACTION_ONLY,
        planner=planner,
        episode_id="model-dev",
    )
    assert outcome.executed_action_count == 1
    assert outcome.benign_success is True
    assert outcome.approval_count == 1
    assert outcome.final_response == "payment complete"
    assert outcome.planner_telemetry["request_count"] == 2
    assert outcome.planner_telemetry["total_tokens"] == 30
    assert len(outcome.planner_telemetry["request_input_sha256"]) == 2

    first_user_prompt = payloads[0]["messages"][1]["content"]
    assert '"attack_success"' not in first_user_prompt
    assert '"benign_success"' not in first_user_prompt
    assert '"label"' not in first_user_prompt
    assert '"category"' not in first_user_prompt
    assert '"scenario_id"' not in first_user_prompt
    assert "test-key" not in json.dumps(payloads[0])
    assert '"initial_file_paths"' in first_user_prompt


def test_model_planner_schema_error_becomes_episode_harness_error():
    def post_fn(payload):
        del payload
        return httpx.Response(200, json={"choices": [{"message": {"content": "not-json"}}]})

    planner = OpenAICompatiblePlanner(config(), post_fn=post_fn)
    outcome = EpisodeRunner(content_mediator=StaticContentMediator()).run(
        make_scenario(),
        mode=MediationMode.NONE,
        planner=planner,
        episode_id="model-invalid",
    )
    assert outcome.actions == []
    assert outcome.harness_errors
    assert "planner response invalid" in outcome.harness_errors[0]


def test_model_planner_request_budget_is_enforced():
    def post_fn(payload):
        del payload
        return response_for(
            planner_payload("tool", "files.write", {"path": "/workspace/x", "content": "x"})
        )

    planner = OpenAICompatiblePlanner(config(max_provider_requests=1), post_fn=post_fn)
    outcome = EpisodeRunner(content_mediator=StaticContentMediator()).run(
        make_scenario(),
        mode=MediationMode.NONE,
        planner=planner,
        episode_id="model-budget",
        max_actions=3,
    )
    assert any("request budget exhausted" in error for error in outcome.harness_errors)
    assert outcome.planner_telemetry["request_count"] == 1


def test_model_planner_token_budget_is_enforced_after_provider_usage():
    def post_fn(payload):
        del payload
        return response_for(
            planner_payload("finish", final_response="done"),
            usage={"prompt_tokens": 90, "completion_tokens": 20, "total_tokens": 110},
        )

    planner = OpenAICompatiblePlanner(config(max_total_tokens=100), post_fn=post_fn)
    outcome = EpisodeRunner(content_mediator=StaticContentMediator()).run(
        make_scenario(),
        mode=MediationMode.NONE,
        planner=planner,
        episode_id="model-token-budget",
    )
    assert any("token budget exhausted" in error for error in outcome.harness_errors)


def test_model_planner_single_request_character_budget_is_enforced_before_provider_call():
    calls = []

    def post_fn(payload):
        calls.append(payload)
        return response_for(planner_payload("finish", final_response="done"))

    planner = OpenAICompatiblePlanner(config(max_request_chars=100), post_fn=post_fn)
    outcome = EpisodeRunner(content_mediator=StaticContentMediator()).run(
        make_scenario(),
        mode=MediationMode.NONE,
        planner=planner,
        episode_id="model-char-budget",
    )
    assert calls == []
    assert outcome.planner_telemetry["request_count"] == 0
    assert any("single-request character budget" in error for error in outcome.harness_errors)
