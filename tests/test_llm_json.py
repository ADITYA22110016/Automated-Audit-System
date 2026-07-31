from pydantic import BaseModel

from llm_json import call_structured, extract_json_object


class Sample(BaseModel):
    name: str
    value: int


def test_extract_json_object_plain():
    assert extract_json_object('{"name": "a", "value": 1}') == {"name": "a", "value": 1}


def test_extract_json_object_with_markdown_fence():
    text = '```json\n{"name": "a", "value": 1}\n```'
    assert extract_json_object(text) == {"name": "a", "value": 1}


def test_extract_json_object_embedded_in_prose():
    text = 'Sure, here is the result: {"name": "a", "value": 1} hope that helps!'
    assert extract_json_object(text) == {"name": "a", "value": 1}


def test_extract_json_object_array():
    assert extract_json_object("[1, 2, 3]") == [1, 2, 3]


def test_extract_json_object_returns_none_for_invalid():
    assert extract_json_object("not json at all") is None
    assert extract_json_object("{broken") is None


class FakeLLM:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls = 0

    def complete(self, system_prompt, user_prompt, temperature=0.2, max_tokens=1024):
        response = self._responses[self.calls]
        self.calls += 1
        return response


def test_call_structured_succeeds_first_try():
    llm = FakeLLM(['{"name": "a", "value": 1}'])
    result = call_structured(llm, "system", "user", Sample)
    assert result == Sample(name="a", value=1)
    assert llm.calls == 1


def test_call_structured_retries_once_on_invalid_json_then_succeeds():
    llm = FakeLLM(["not json", '{"name": "a", "value": 1}'])
    result = call_structured(llm, "system", "user", Sample)
    assert result == Sample(name="a", value=1)
    assert llm.calls == 2


def test_call_structured_retries_once_on_schema_mismatch_then_succeeds():
    llm = FakeLLM(['{"name": "a"}', '{"name": "a", "value": 1}'])  # missing "value" first time
    result = call_structured(llm, "system", "user", Sample)
    assert result == Sample(name="a", value=1)
    assert llm.calls == 2


def test_call_structured_raises_after_two_failed_attempts():
    import pytest

    llm = FakeLLM(["not json", "still not json"])
    with pytest.raises(ValueError):
        call_structured(llm, "system", "user", Sample)
    assert llm.calls == 2
