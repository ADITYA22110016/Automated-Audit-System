from config import settings
from features.observation import optimize_observation
from tests.conftest import FakeLLM, json_response
from token_budget import count_tokens


def test_optimize_observation_normal_case():
    response = json_response({"options": ["Version A.", "Version B.", "Version C."]})
    llm = FakeLLM([response])

    options = optimize_observation(llm, "Is MFA enforced?", "we dont always use mfa on old systems")

    assert options == ["Version A.", "Version B.", "Version C."]
    assert len(llm.calls) == 1


def test_optimize_observation_truncates_oversized_raw_text_to_fit_budget():
    huge_observation = "the system logs show repeated failures " * 3000
    response = json_response({"options": ["A", "B", "C"]})
    llm = FakeLLM([response])

    optimize_observation(llm, "Is logging reviewed regularly?", huge_observation)

    _, user_prompt = llm.calls[0]
    assert count_tokens(user_prompt) <= settings.max_input_tokens
