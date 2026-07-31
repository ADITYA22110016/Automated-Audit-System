"""Checklist generation: turns uploaded document text into a list of audit
questions. If the document text exceeds the token budget, falls back to a
map-reduce pipeline — generate partial checklists per chunk, then merge and
dedupe into one final list — rather than silently truncating away most of
the source material.
"""
from pydantic import BaseModel

from llm import NemotronClient
from llm_json import call_structured
from token_budget import chunk_by_tokens, content_budget, count_tokens, fit_to_budget

SYSTEM_PROMPT = "You are an experienced IT security and compliance auditor."

CHECKLIST_PROMPT_TEMPLATE = """Based on the following policy/procedure document, generate a checklist of \
specific, answerable audit questions a compliance auditor would ask to verify the organization follows its \
own stated policy. Focus on concrete, verifiable practices, not vague generalities.

Document:
{document_text}

Respond with ONLY a JSON object: {{"items": [{{"question": "...", "category": "..."}}]}}
Generate between 3 and 10 questions. Category should be a short label like "Access Control" or "Data Retention".
"""

MERGE_PROMPT_TEMPLATE = """The following are partial audit checklists generated from different sections of the \
same document. Merge them into a single deduplicated checklist, removing near-duplicate questions and keeping \
the clearest phrasing of each.

Partial checklists:
{partial_checklists}

Respond with ONLY a JSON object: {{"items": [{{"question": "...", "category": "..."}}]}}
"""


class ChecklistItemSchema(BaseModel):
    question: str
    category: str = "General"


class ChecklistSchema(BaseModel):
    items: list[ChecklistItemSchema]


def _generate_from_text(llm: NemotronClient, document_text: str) -> list[ChecklistItemSchema]:
    prompt = CHECKLIST_PROMPT_TEMPLATE.format(document_text=document_text)
    return call_structured(llm, SYSTEM_PROMPT, prompt, ChecklistSchema, max_tokens=1024).items


def generate_checklist(llm: NemotronClient, document_text: str) -> list[ChecklistItemSchema]:
    template_overhead = count_tokens(CHECKLIST_PROMPT_TEMPLATE.format(document_text=""))
    budget_for_document = content_budget(template_overhead)

    if count_tokens(document_text) <= budget_for_document:
        return _generate_from_text(llm, document_text)

    # Map: one partial checklist per chunk.
    chunks = chunk_by_tokens(document_text, chunk_size=budget_for_document, overlap=100)
    partial_items: list[ChecklistItemSchema] = []
    for chunk in chunks:
        partial_items.extend(_generate_from_text(llm, chunk))

    # Reduce: merge + dedupe. Pass compact lines, not full JSON, and keep
    # this step budget-checked too — a large enough document could still
    # produce more partial items than fit in one merge call.
    partial_lines = "\n".join(f"- [{item.category}] {item.question}" for item in partial_items)
    merge_overhead = count_tokens(MERGE_PROMPT_TEMPLATE.format(partial_checklists=""))
    partial_lines = fit_to_budget(partial_lines, content_budget(merge_overhead))

    merge_prompt = MERGE_PROMPT_TEMPLATE.format(partial_checklists=partial_lines)
    return call_structured(llm, SYSTEM_PROMPT, merge_prompt, ChecklistSchema, max_tokens=1536).items
