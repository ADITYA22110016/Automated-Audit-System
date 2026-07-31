import json


class FakeLLM:
    """Mimics NemotronClient's .complete() interface with scripted responses.
    If more calls happen than responses were provided, repeats the last one —
    tests that care about exact call counts should provide exactly enough."""

    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls: list[tuple[str, str]] = []

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, max_tokens: int = 1024) -> str:
        self.calls.append((system_prompt, user_prompt))
        idx = min(len(self.calls) - 1, len(self._responses) - 1)
        return self._responses[idx]


def json_response(obj) -> str:
    return json.dumps(obj)
