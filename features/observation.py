"""Observation optimizer: rewrites a user's raw audit observation into three
professionally-phrased alternatives for the auditor to choose from.
"""
from pydantic import BaseModel

from llm import NemotronClient
from llm_json import call_structured
from token_budget import content_budget, count_tokens, fit_to_budget

SYSTEM_PROMPT = (
    "You are an experienced IT security and compliance auditor, skilled at "
    "writing clear, precise audit findings."
)

OPTIMIZE_PROMPT_TEMPLATE = """Audit question: {question}

Auditor's raw observation: {raw_observation}

Rewrite this observation as three alternative, professionally-phrased versions suitable for a formal audit \
report. Keep the factual content identical — only improve clarity, tone, and precision. Each should be a \
single paragraph.

Respond with ONLY a JSON object: {{"options": ["...", "...", "..."]}}
"""


class ParaphraseSchema(BaseModel):
    options: list[str]


def optimize_observation(llm: NemotronClient, question: str, raw_observation: str) -> list[str]:
    template_overhead = count_tokens(OPTIMIZE_PROMPT_TEMPLATE.format(question="", raw_observation=""))
    budget = content_budget(template_overhead)

    question = fit_to_budget(question, min(count_tokens(question), budget // 4))
    raw_observation = fit_to_budget(raw_observation, budget - count_tokens(question))

    prompt = OPTIMIZE_PROMPT_TEMPLATE.format(question=question, raw_observation=raw_observation)
    result = call_structured(llm, SYSTEM_PROMPT, prompt, ParaphraseSchema, max_tokens=768)
    return result.options[:3]
