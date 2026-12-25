"""Measure what the token-budget engine actually sends to the model.

Feeds checklist generation documents of increasing size and records every
prompt that would go to the LLM (a recording fake stands in for Nemotron, so
this runs offline and costs nothing). For each size it reports how many LLM
calls were made, the largest prompt in tokens, and whether every prompt fit
the hard 8,000-token context budget.

    python scripts/budget_benchmark.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import settings  # noqa: E402
from features.checklist import generate_checklist  # noqa: E402
from token_budget import count_tokens  # noqa: E402

SAMPLE = (Path(__file__).resolve().parents[1] / "samples" / "access_policy_sample.md").read_text()


class RecordingLLM:
    def __init__(self):
        self.prompts = []

    def complete(self, system_prompt, user_prompt, temperature=0.2, max_tokens=1024):
        self.prompts.append((count_tokens(system_prompt) + count_tokens(user_prompt), max_tokens))
        return json.dumps({"items": [{"question": "Is control X evidenced?", "category": "General"}]})


def main() -> None:
    budget = settings.max_context_tokens
    print(f"context budget: {budget} tokens (prompt + reserved completion)\n")
    print(f"{'document':>10} | {'LLM calls':>9} | {'largest prompt':>14} | {'prompt+completion':>17} | within budget")
    print("-" * 78)
    base = count_tokens(SAMPLE)
    for copies in (1, 5, 20, 60, 150):
        doc = "\n\n".join(f"## Section group {i + 1}\n{SAMPLE}" for i in range(copies))
        llm = RecordingLLM()
        generate_checklist(llm, doc)
        largest = max(p for p, _ in llm.prompts)
        worst_total = max(p + m for p, m in llm.prompts)
        ok = all(p + m <= budget for p, m in llm.prompts)
        print(f"{count_tokens(doc):>9,}t | {len(llm.prompts):>9} | {largest:>13,}t | {worst_total:>16,}t | {'yes' if ok else 'NO'}")
    print(f"\n(sample document alone: {base:,} tokens)")


if __name__ == "__main__":
    main()
