from config import settings
from features.checklist import generate_checklist
from tests.conftest import FakeLLM, json_response
from token_budget import count_tokens


def test_generate_checklist_normal_case():
    response = json_response({"items": [{"question": "Is MFA enforced?", "category": "Access Control"}]})
    llm = FakeLLM([response])

    items = generate_checklist(llm, "Short document about access control.")

    assert len(items) == 1
    assert items[0].question == "Is MFA enforced?"
    assert len(llm.calls) == 1


def test_generate_checklist_triggers_map_reduce_for_oversized_document():
    huge_document = "This policy requires strict access control and periodic review. " * 3000
    assert count_tokens(huge_document) > settings.max_input_tokens, "test document must actually exceed budget"

    partial_response = json_response({"items": [{"question": "Q", "category": "General"}]})
    llm = FakeLLM([partial_response])  # repeats for every call, including the merge

    items = generate_checklist(llm, huge_document)

    # The whole point: map-reduce actually engaged (more than one LLM call)...
    assert len(llm.calls) > 1
    # ...and *every* prompt actually sent to the LLM respected the budget —
    # this is the real proof the 8k constraint holds, not just that a
    # chunking function exists somewhere in the codebase.
    for _, user_prompt in llm.calls:
        assert count_tokens(user_prompt) <= settings.max_input_tokens
    assert len(items) >= 1
