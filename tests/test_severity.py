from config import settings
from features.severity import score_severity
from tests.conftest import FakeLLM, json_response
from token_budget import count_tokens


def test_score_severity_normal_case():
    response = json_response({"severity": 0.7, "rationale": "MFA is not consistently enforced."})
    llm = FakeLLM([response])

    result = score_severity(llm, "Is MFA enforced?", "MFA is only enforced on some systems.")

    assert result.severity == 0.7
    assert "MFA" in result.rationale
    assert len(llm.calls) == 1


def test_score_severity_rejects_out_of_range_value_and_retries():
    # First response is out of the valid [0, 1] range — should retry.
    bad_response = json_response({"severity": 1.7, "rationale": "bad"})
    good_response = json_response({"severity": 0.5, "rationale": "ok"})
    llm = FakeLLM([bad_response, good_response])

    result = score_severity(llm, "Q", "Observation")

    assert result.severity == 0.5
    assert len(llm.calls) == 2


def test_score_severity_truncates_oversized_observation_to_fit_budget():
    huge_observation = "detailed finding notes " * 3000
    response = json_response({"severity": 0.3, "rationale": "minor"})
    llm = FakeLLM([response])

    score_severity(llm, "Q", huge_observation)

    _, user_prompt = llm.calls[0]
    assert count_tokens(user_prompt) <= settings.max_input_tokens
