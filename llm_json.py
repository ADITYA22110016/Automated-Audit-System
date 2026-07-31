"""Structured LLM output: prompt for strict JSON, extract it robustly (the
model doesn't reliably avoid markdown fences or extra prose even when asked
not to — the same lesson learned the hard way in the other two portfolio
projects), validate against a Pydantic schema, and retry once with
corrective feedback on failure rather than trusting the first attempt.
"""
import json
import re

from pydantic import BaseModel, ValidationError

from llm import NemotronClient

_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL)


def extract_json_object(text: str) -> dict | list | None:
    """Pull the first balanced JSON object/array out of a possibly-messy LLM
    response, stripping a markdown fence first if present."""
    text = text.strip()
    fence_match = _FENCE_RE.search(text)
    if fence_match:
        text = fence_match.group(1).strip()

    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start == -1:
            continue
        depth = 0
        for i in range(start, len(text)):
            if text[i] == opener:
                depth += 1
            elif text[i] == closer:
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        break
    return None


def call_structured[T: BaseModel](
    llm: NemotronClient,
    system_prompt: str,
    user_prompt: str,
    schema: type[T],
    max_tokens: int = 1024,
) -> T:
    """Call the LLM and parse+validate its response against `schema`,
    retrying once with corrective feedback if parsing/validation fails."""
    current_user_prompt = user_prompt
    last_error: str | None = None

    for _ in range(2):
        if last_error:
            current_user_prompt = (
                f"{user_prompt}\n\nYour previous response was invalid: {last_error}\n"
                "Reply again with ONLY valid JSON matching the required shape."
            )
        raw = llm.complete(system_prompt, current_user_prompt, max_tokens=max_tokens)
        parsed = extract_json_object(raw)
        if parsed is None:
            last_error = "no valid JSON object found in the response"
            continue
        try:
            return schema.model_validate(parsed)
        except ValidationError as e:
            last_error = str(e)
            continue

    raise ValueError(f"LLM failed to produce valid {schema.__name__} JSON after 2 attempts: {last_error}")
