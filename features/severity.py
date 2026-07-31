"""AI severity scoring: rates how severe an audit observation is relative to
its question, on a continuous 0-1 scale, with a short rationale.
"""
from pydantic import BaseModel, Field

from llm import NemotronClient
from llm_json import call_structured
from token_budget import content_budget, count_tokens, fit_to_budget

SYSTEM_PROMPT = (
    "You are an experienced IT security and compliance auditor, skilled at risk assessment."
)

SEVERITY_PROMPT_TEMPLATE = """Audit question: {question}

Observation: {observation}

Rate the severity of this observation on a scale from 0.0 (no issue / fully compliant) to 1.0 (critical \
finding / severe non-compliance). Consider the potential business/security impact if this observation \
reflects an ongoing gap.

Respond with ONLY a JSON object: {{"severity": <float between 0 and 1>, "rationale": "<1-2 sentence explanation>"}}
"""


class SeveritySchema(BaseModel):
    severity: float = Field(ge=0.0, le=1.0)
    rationale: str


def score_severity(llm: NemotronClient, question: str, observation: str) -> SeveritySchema:
    template_overhead = count_tokens(SEVERITY_PROMPT_TEMPLATE.format(question="", observation=""))
    budget = content_budget(template_overhead)

    question = fit_to_budget(question, min(count_tokens(question), budget // 4))
    observation = fit_to_budget(observation, budget - count_tokens(question))

    prompt = SEVERITY_PROMPT_TEMPLATE.format(question=question, observation=observation)
    return call_structured(llm, SYSTEM_PROMPT, prompt, SeveritySchema, max_tokens=256)
