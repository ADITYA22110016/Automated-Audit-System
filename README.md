# Compliance Audit Copilot

A four-stage, **token-budgeted** audit workflow: upload policy documents,
get an AI-generated checklist of audit questions, write raw observations
and get them rewritten into professional phrasing, get an AI severity
score per finding, and generate an executive summary across the whole
audit. Every LLM call — in every feature — is routed through a real,
tested 8,000-token budget with automatic map-reduce fallback for oversized
input, not a "keep it short" comment.

![Checklist item with three paraphrase options and an AI severity score](assets/observation_severity.png)

![Generated executive summary synthesizing all findings](assets/executive_summary.png)

## The four features

1. **Checklist generation** — upload a PDF (extracted via `pymupdf4llm`),
   get back a structured list of specific, answerable audit questions.
2. **Observation optimizer** — write a raw, informal observation; get three
   professionally-phrased alternatives to choose from.
3. **AI severity scoring** — a continuous 0.0–1.0 severity rating per
   observation, with a short rationale, relative to its question.
4. **Executive summary** — synthesizes every question, observation, and
   severity score in the audit into one coherent summary for leadership.

## Token budgeting — the actual point of this project

`token_budget.py` enforces a hard 8,000-token context budget
(`MAX_CONTEXT_TOKENS`), with ~7,000 tokens reserved for input after
accounting for the expected completion. Every feature routes its prompt
construction through it:

- **Observation optimizer & severity scoring** operate on one question +
  one observation — comfortably within budget by construction, but still
  routed through the same `fit_to_budget` guard defensively (a
  pathologically long raw observation shouldn't be able to blow the budget).
- **Checklist generation & executive summary** are the two places a real
  audit can genuinely exceed the budget (a long policy document; a large
  number of findings). Both fall back to **map-reduce**: split into
  token-sized chunks, process each chunk independently, then merge/combine
  the partial results into one final output — all individually
  budget-checked, including the merge/combine step itself.

This isn't asserted, it's tested: `tests/test_checklist.py` and
`tests/test_summary.py` each feed in a deliberately oversized input and
assert that **every single prompt actually sent to the LLM** — across every
map call and the final reduce call — measured with `tiktoken`, fits the
budget. That's the proof the constraint is real, not just a docstring.

### A real off-by-one bug this caught

Early on, a test failed with the prompt at *6,977 tokens against a 6,976
budget* — off by exactly one token. The cause: BPE tokens can merge
differently at the boundary where a prompt template and inserted content
join, so `count(template) + count(content)` isn't always exactly
`count(template.format(content))`. The fix wasn't tighter arithmetic, it
was accepting that boundary effects exist: `content_budget()` reserves a
small safety margin (`BOUNDARY_SAFETY_MARGIN`) specifically for this,
found by a test catching a real violation, not by inspection.

## Architecture

- **Direct LLM calls, not an agent framework.** `llm.py` / `llm_json.py`
  wrap a plain OpenAI-compatible client against the NVIDIA NIM endpoint.
  This system is four independent, linear, structured-output calls behind
  a CRUD workflow — not a multi-step agentic loop — so pulling in
  LangGraph/LangChain (used in the other two portfolio projects) would be
  unjustified complexity for this task shape. Right tool for the job, not
  a hammer looking for a nail.
- **Structured output, verified not trusted.** `llm_json.py` prompts for
  strict JSON, extracts it with a balanced-brace parser that tolerates
  markdown fences and surrounding prose, validates against a Pydantic
  schema, and retries once with corrective feedback on failure — the same
  "don't just trust the model's JSON" lesson learned (and re-learned)
  across all three portfolio projects.
- **Real persistence.** SQLAlchemy + SQLite — audits, documents, checklist
  items, and observations survive a restart; this is a system, not a demo
  script that forgets everything on refresh.

```mermaid
flowchart LR
    UI[React UI] -->|REST| API[FastAPI]
    API --> DB[(SQLite)]
    API --> PDF[pymupdf4llm]
    API --> Budget[token_budget.py]
    Budget --> LLM[NVIDIA Nemotron]
    subgraph Features
        C[checklist.py]
        O[observation.py]
        S[severity.py]
        Sum[summary.py]
    end
    API --> Features
    Features --> Budget
```

## A note on originality

This project deliberately mirrors a pattern (checklist → observation →
severity → summary) similar to production audit-automation work. To avoid
any overlap with employer IP, this is an independent implementation built
from scratch, applied to a different domain (generic IT security /
operational compliance, not banking/regulatory), using entirely synthetic
sample documents — no real organization's data or proprietary logic.

## Getting started

```bash
git clone <your-fork-url>
cd compliance-audit-copilot
cp .env.example .env
# edit .env and add your NVIDIA_API_KEY (free key: https://build.nvidia.com)

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# terminal 1 — backend
uvicorn backend.main:app --host 127.0.0.1 --port 8001

# terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (proxies `/api` to the backend on `:8001`).

## Testing

```bash
pytest -q          # 38 tests
ruff check .

cd frontend && npm run build && npm run lint
```

- `tests/test_token_budget.py` — counting, truncation, chunking, and the
  boundary safety margin.
- `tests/test_llm_json.py` — JSON extraction (fences, embedded prose) and
  the validate-then-retry-once structured output flow.
- `tests/test_pdf_extraction.py` — real extraction from a generated PDF.
- One test file per feature, each with an oversized-input case proving the
  map-reduce path actually engages and stays under budget.
- `tests/test_api.py` — the full workflow (create → upload → generate
  checklist → observe → optimize → select → score → summarize) through the
  real FastAPI app and a real (temporary) SQLite database, LLM mocked.

## Project structure

```
compliance-audit-copilot/
├── config.py                # settings, including token budget constants
├── token_budget.py            # the core differentiator — see above
├── llm.py, llm_json.py          # NVIDIA client + verified structured output
├── pdf_extraction.py              # pymupdf4llm wrapper
├── models.py, db.py                 # SQLAlchemy models + session management
├── features/
│   ├── checklist.py                   # + map-reduce for oversized documents
│   ├── observation.py
│   ├── severity.py
│   └── summary.py                     # + map-reduce for oversized findings
├── backend/main.py            # FastAPI REST endpoints
├── frontend/src/
│   ├── pages/{AuditList,AuditDetail}.tsx
│   └── components/{ChecklistItemCard,DocumentUpload,ExecutiveSummary,...}.tsx
├── tests/
└── .github/workflows/ci.yml
```

## Known limitations

- Token counting uses `tiktoken`'s `cl100k_base` encoding as a standard
  proxy — Nemotron doesn't publish a public tiktoken-compatible encoding,
  but this is close enough in practice for budgeting purposes.
- SQLite is fine for a portfolio demo; a real multi-user deployment would
  need a proper server-based database and auth.
- Regenerating a checklist replaces the previous one (and, via cascade, its
  observations) — simplest consistent behavior for a demo, not full
  version history.

## License

MIT — see [LICENSE](LICENSE).
