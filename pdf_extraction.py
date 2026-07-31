"""PDF text extraction via pymupdf4llm — chosen specifically because it
extracts to Markdown, preserving headings/structure reasonably well, which
is friendlier LLM input than raw whitespace-mangled PDF text.
"""
from pathlib import Path

import pymupdf4llm


def extract_text(path: Path | str) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return pymupdf4llm.to_markdown(str(path))
