"""Executive summary: synthesizes the whole audit (all questions,
observations, severities) into one executive summary. Falls back to
map-reduce when the combined content exceeds the token budget — batches of
findings are summarized independently, then those batch summaries are
combined into the final executive summary.
"""
from pydantic import BaseModel

from llm import NemotronClient
from llm_json import call_structured
from token_budget import chunk_by_tokens, content_budget, count_tokens, fit_to_budget

SYSTEM_PROMPT = (
    "You are an experienced IT security and compliance auditor writing an "
    "executive summary for leadership."
)

SUMMARY_PROMPT_TEMPLATE = """The following are audit findings (question, observation, severity 0-1) from a \
compliance audit. Write a concise executive summary (3-6 sentences) covering: overall compliance posture, the \
most severe findings, and a general recommendation. Plain prose, no headers.

Findings:
{findings_text}

Respond with ONLY a JSON object: {{"summary": "..."}}
"""

COMBINE_PROMPT_TEMPLATE = """The following are partial executive summaries covering different parts of the same \
compliance audit. Combine them into a single coherent executive summary (4-8 sentences).

Partial summaries:
{partial_summaries}

Respond with ONLY a JSON object: {{"summary": "..."}}
"""


class SummarySchema(BaseModel):
    summary: str


class Finding(BaseModel):
    question: str
    observation: str
    severity: float | None = None


def _format_findings(findings: list[Finding]) -> str:
    lines = []
    for f in findings:
        severity_str = f"{f.severity:.2f}" if f.severity is not None else "n/a"
        lines.append(f"- Q: {f.question}\n  Observation: {f.observation}\n  Severity: {severity_str}")
    return "\n".join(lines)


def _summarize_text(llm: NemotronClient, findings_text: str) -> str:
    prompt = SUMMARY_PROMPT_TEMPLATE.format(findings_text=findings_text)
    return call_structured(llm, SYSTEM_PROMPT, prompt, SummarySchema, max_tokens=512).summary


def generate_summary(llm: NemotronClient, findings: list[Finding]) -> str:
    findings_text = _format_findings(findings)
    template_overhead = count_tokens(SUMMARY_PROMPT_TEMPLATE.format(findings_text=""))
    budget = content_budget(template_overhead)

    if count_tokens(findings_text) <= budget:
        return _summarize_text(llm, findings_text)

    # Map: summarize in budget-sized batches.
    chunks = chunk_by_tokens(findings_text, chunk_size=budget, overlap=0)
    partial_summaries = [_summarize_text(llm, chunk) for chunk in chunks]

    # Reduce: combine partial summaries into the final one.
    combined_text = "\n\n".join(f"- {s}" for s in partial_summaries)
    combine_overhead = count_tokens(COMBINE_PROMPT_TEMPLATE.format(partial_summaries=""))
    combined_text = fit_to_budget(combined_text, content_budget(combine_overhead))

    combine_prompt = COMBINE_PROMPT_TEMPLATE.format(partial_summaries=combined_text)
    return call_structured(llm, SYSTEM_PROMPT, combine_prompt, SummarySchema, max_tokens=768).summary
