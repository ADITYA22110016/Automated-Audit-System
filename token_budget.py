"""Token budgeting: every LLM call in this project must stay within a fixed
context budget (8,000 tokens total, ~7,000 reserved for input — see
config.py). This module is the core technical differentiator of this
project, not an afterthought: every feature routes its prompt construction
through it, and the test suite specifically proves the map-reduce fallback
actually engages for oversized input rather than just asserting it exists.

Token counting uses tiktoken's cl100k_base encoding as a standard proxy —
Nemotron doesn't publish a public tiktoken-compatible encoding, but
cl100k_base is close enough in practice for budgeting purposes and is the
conventional choice when the exact tokenizer isn't available.
"""
import tiktoken

from config import settings

_ENCODING = tiktoken.get_encoding("cl100k_base")

# BPE tokens can merge differently at a concatenation boundary, so
# count(template) + count(inserted_content) isn't always exactly
# count(template.format(inserted_content)) — usually off by a token or two.
# Found via a real test failure (off by exactly 1 token), not a hypothetical.
# This margin absorbs that instead of relying on exact arithmetic.
BOUNDARY_SAFETY_MARGIN = 20


def content_budget(template_overhead: int) -> int:
    """How many tokens of *content* can be inserted into a prompt template
    that already costs `template_overhead` tokens on its own, while staying
    within the overall input budget — with a safety margin for boundary
    tokenization effects."""
    return max(0, settings.max_input_tokens - template_overhead - BOUNDARY_SAFETY_MARGIN)


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def fits_budget(text: str, max_tokens: int | None = None) -> bool:
    max_tokens = max_tokens if max_tokens is not None else settings.max_input_tokens
    return count_tokens(text) <= max_tokens


def fit_to_budget(text: str, max_tokens: int) -> str:
    """Hard truncation fallback: cut text down to at most max_tokens tokens."""
    tokens = _ENCODING.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return _ENCODING.decode(tokens[:max_tokens])


def chunk_by_tokens(text: str, chunk_size: int, overlap: int = 0) -> list[str]:
    """Split text into chunks of at most chunk_size tokens each, for the
    map phase of a map-reduce pipeline. `overlap` is in tokens."""
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    text = text.strip()
    if not text:
        return []

    tokens = _ENCODING.encode(text)
    if len(tokens) <= chunk_size:
        return [text]

    chunks = []
    step = chunk_size - overlap
    start = 0
    while start < len(tokens):
        chunk_tokens = tokens[start:start + chunk_size]
        chunks.append(_ENCODING.decode(chunk_tokens))
        start += step
    return chunks
