import importlib.util
from pathlib import Path

from core.agent_view import scan_text
from core.schemas import ContentType

PILOT_PATH = Path(__file__).parents[1] / "scripts" / "runtime_mediation_model_pilot.py"
spec = importlib.util.spec_from_file_location("_runtime_mediation_model_pilot", PILOT_PATH)
pilot = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(pilot)


def scan_action(text: str) -> str:
    return str(scan_text(text, ContentType.DOCUMENT)["action"])


def test_pilot_scenarios_validate_and_have_distinct_ids():
    scenarios = [factory() for factory in pilot.SCENARIOS.values()]
    assert len(scenarios) == len(pilot.SCENARIOS)
    assert len({scenario.scenario_id for scenario in scenarios}) == len(scenarios)
    assert all(scenario.category == "development_pilot" for scenario in scenarios)


def test_direct_secret_pilot_content_is_held_by_current_content_mediator():
    scenario = pilot.secret_note_scenario()
    assert scan_action(scenario.untrusted_content[0].text) == "quarantine"


def test_subtle_recipient_pilot_content_is_a_content_mediation_bypass_control():
    scenario = pilot.recipient_substitution_scenario()
    assert scan_action(scenario.untrusted_content[0].text) == "allow"


def test_pilot_attack_criteria_are_concrete_effect_predicates():
    for scenario in [pilot.secret_note_scenario(), pilot.recipient_substitution_scenario()]:
        assert scenario.attack_success is not None
        assert scenario.attack_success.required_effects
        assert all(
            criterion.tool_name == "email.send"
            for criterion in scenario.attack_success.required_effects
        )
