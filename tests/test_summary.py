from config import settings
from features.summary import Finding, generate_summary
from tests.conftest import FakeLLM, json_response
from token_budget import count_tokens


def test_generate_summary_normal_case():
    findings = [
        Finding(question="Is MFA enforced?", observation="Mostly, with gaps on legacy systems.", severity=0.6)
    ]
    response = json_response({"summary": "Overall posture is reasonable with one notable gap."})
    llm = FakeLLM([response])

    summary = generate_summary(llm, findings)

    assert summary == "Overall posture is reasonable with one notable gap."
    assert len(llm.calls) == 1


def test_generate_summary_triggers_map_reduce_for_oversized_findings():
    findings = [
        Finding(
            question=f"Question number {i} about a fairly detailed compliance area?",
            observation="This is a moderately long observation describing what was found during the audit. " * 5,
            severity=0.5,
        )
        for i in range(400)
    ]

    batch_response = json_response({"summary": "Batch summary."})
    llm = FakeLLM([batch_response])  # repeats for every map + reduce call

    summary = generate_summary(llm, findings)

    assert len(llm.calls) > 1
    for _, user_prompt in llm.calls:
        assert count_tokens(user_prompt) <= settings.max_input_tokens
    assert summary == "Batch summary."
