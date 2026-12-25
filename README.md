# Compliance Audit Copilot

[![CI](https://github.com/ADITYA22110016/Automated-Audit-System/actions/workflows/ci.yml/badge.svg)](https://github.com/ADITYA22110016/Automated-Audit-System/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

An audit workbench for IT and operational compliance reviews. Upload a policy PDF and it drafts an audit checklist from that policy; write a rough finding and it gives you three cleaner phrasings; it scores how severe the finding is and writes the executive summary at the end.

The part I care about most: **every LLM call fits a hard 8,000-token budget**, enforced and tested in code. Long documents go through map-reduce instead of being silently cut off.

![Demo: create an audit, upload a policy PDF, generate a checklist, rewrite two findings, score severity and generate the summary](assets/demo.gif)

*Recorded from a real run on 25 Dec 2026 with Nemotron 3.5 Lightning. The policy is fictional: [`samples/access_policy_sample.md`](samples/access_policy_sample.md).*

## The workflow

1. **Checklist** from the uploaded PDF (text extracted with `pymupdf4llm`): specific questions an auditor can actually test, grouped by category.
2. **Observation rewrite**: type the finding the way you'd scribble it ("3 leavers still had VPN 4-6 days after exit") and pick one of three professional phrasings.
3. **Severity**: a 0.0 to 1.0 score with a one-line rationale, judged against the checklist question.
4. **Executive summary** across every question, finding and score in the audit.

Audits, documents, checklist items and observations are stored in SQLite, so nothing is lost on refresh.

## Measured on the sample policy

Median of 3 end-to-end runs through the API (25 Dec 2026, `nemotron-3.5-lightning-30b-a3b`):

| Step | Median time |
|---|---|
| Upload + PDF extraction | 0.3 s |
| Checklist generation (7-8 questions) | 3.7 s |
| Observation rewrite (3 options) | 2.6 s |
| Severity score | 1.1 s |
| Executive summary | 1.1 s |

## Token budgeting

`token_budget.py` enforces an 8,000-token context window per call, with 1,024 tokens reserved for the reply. Short inputs (one question plus one finding) still go through the same guard. The two places a real audit can overflow, a long policy and a large set of findings, fall back to map-reduce: split into budget-sized chunks, process each, then merge, with the merge step budget-checked as well.

`scripts/budget_benchmark.py` feeds checklist generation documents of growing size and records every prompt that would be sent:

| Document | LLM calls | Largest prompt | Prompt + reserved reply | Within 8k |
|---|---|---|---|---|
| 512 tokens | 1 | 618 | 1,642 | yes |
| 2,560 tokens | 1 | 2,666 | 3,690 | yes |
| 10,240 tokens | 3 | 6,967 | 7,991 | yes |
| 30,720 tokens | 6 | 6,967 | 7,991 | yes |
| 76,800 tokens | 13 | 6,967 | 7,991 | yes |

The tests check the same thing on oversized inputs: every prompt sent across all map calls and the final reduce, measured with `tiktoken`, has to fit.

**An off-by-one the tests caught.** One run failed with a prompt of 6,977 tokens against a 6,976 budget. Tokenisers can merge tokens differently where a template meets the inserted text, so `count(template) + count(content)` isn't always `count(template + content)`. Tighter arithmetic doesn't fix that, so `content_budget()` keeps a small `BOUNDARY_SAFETY_MARGIN`.

## Design choices

- **Plain API calls, no agent framework.** These are four independent structured-output calls behind a CRUD app, not a multi-step agent, so LangChain or LangGraph would only add weight. `llm.py` is a thin OpenAI-compatible client for the NVIDIA endpoint.
- **JSON is verified, not trusted.** `llm_json.py` asks for strict JSON, pulls the first balanced object out of the reply (models still add fences and prose), validates it with Pydantic and retries once with the validation error if it fails.
- **Reasoning off by default.** Nemotron 3.5 reasons before answering and those tokens count against `max_tokens`, which can leave the visible answer empty under a tight budget. `NEMOTRON_REASONING=false` turns it off; set it to `true` if you have tokens to spare.

```mermaid
flowchart LR
    UI[React UI] -->|REST| API[FastAPI]
    API --> DB[(SQLite)]
    API --> PDF[pymupdf4llm]
    API --> F[checklist / observation / severity / summary]
    F --> Budget[token_budget.py]
    Budget --> LLM[NVIDIA Nemotron]
```

## Run it

```bash
git clone https://github.com/ADITYA22110016/Automated-Audit-System.git
cd Automated-Audit-System
cp .env.example .env              # add NVIDIA_API_KEY (free at https://build.nvidia.com)

python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --port 8001

cd frontend && npm install && npm run dev     # http://localhost:5173
```

## Tests

```bash
pytest -q                     # 38 tests
ruff check .
python scripts/budget_benchmark.py
```

- `test_token_budget.py`: counting, truncation, chunking and the boundary margin.
- `test_llm_json.py`: JSON extraction from messy replies and the validate-then-retry flow.
- One test file per feature, each with an oversized input that must go through map-reduce and stay within budget.
- `test_api.py`: the whole workflow (create, upload, checklist, observe, rewrite, select, score, summarise) through the real FastAPI app and a temporary SQLite database, with the LLM mocked.

## Layout

```
token_budget.py     budget enforcement (the core of the project)
llm.py, llm_json.py NVIDIA client and verified structured output
features/           checklist, observation, severity, summary
backend/main.py     FastAPI endpoints
frontend/src/       React + TypeScript UI
scripts/            budget benchmark
samples/            fictional sample policy (PDF + Markdown)
tests/              pytest suite
```

## Limitations

- Token counts use `tiktoken`'s `cl100k_base` as a proxy; Nemotron doesn't publish a compatible tokenizer, so the budget is an approximation with a margin.
- SQLite and no auth: fine for one user, not for a team.
- Regenerating a checklist replaces the old one and its observations; there's no version history yet.

All sample documents are synthetic. No real organisation's data is used.

## License

MIT
