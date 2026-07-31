from config import settings
from token_budget import (
    BOUNDARY_SAFETY_MARGIN,
    chunk_by_tokens,
    content_budget,
    count_tokens,
    fit_to_budget,
    fits_budget,
)


def test_content_budget_subtracts_overhead_and_safety_margin():
    template_overhead = 100
    expected = settings.max_input_tokens - template_overhead - BOUNDARY_SAFETY_MARGIN
    assert content_budget(template_overhead) == expected


def test_content_budget_never_goes_negative():
    assert content_budget(settings.max_input_tokens * 10) == 0


def test_count_tokens_is_positive_and_reasonable():
    n = count_tokens("Hello world, this is a test sentence.")
    assert 5 <= n <= 15


def test_count_tokens_empty_string():
    assert count_tokens("") == 0


def test_fits_budget_true_for_short_text():
    assert fits_budget("short text", max_tokens=100) is True


def test_fits_budget_false_for_long_text():
    long_text = "word " * 5000  # way more than 100 tokens
    assert fits_budget(long_text, max_tokens=100) is False


def test_fit_to_budget_leaves_short_text_unchanged():
    text = "a short sentence"
    assert fit_to_budget(text, max_tokens=1000) == text


def test_fit_to_budget_truncates_to_at_most_max_tokens():
    long_text = "word " * 5000
    truncated = fit_to_budget(long_text, max_tokens=50)
    assert count_tokens(truncated) <= 50
    assert len(truncated) < len(long_text)


def test_chunk_by_tokens_returns_single_chunk_for_short_text():
    text = "a short sentence"
    chunks = chunk_by_tokens(text, chunk_size=1000)
    assert chunks == [text]


def test_chunk_by_tokens_returns_empty_list_for_empty_text():
    assert chunk_by_tokens("", chunk_size=100) == []
    assert chunk_by_tokens("   ", chunk_size=100) == []


def test_chunk_by_tokens_splits_long_text_into_multiple_chunks():
    long_text = "word " * 5000
    chunks = chunk_by_tokens(long_text, chunk_size=200)
    assert len(chunks) > 1
    for chunk in chunks:
        assert count_tokens(chunk) <= 200


def test_chunk_by_tokens_covers_all_content():
    # Every distinct word should appear in at least one chunk.
    words = [f"token{i}" for i in range(2000)]
    long_text = " ".join(words)
    chunks = chunk_by_tokens(long_text, chunk_size=300)
    combined = " ".join(chunks)
    for word in ("token0", "token999", "token1999"):
        assert word in combined


def test_chunk_by_tokens_rejects_overlap_not_smaller_than_chunk_size():
    import pytest

    with pytest.raises(ValueError):
        chunk_by_tokens("some text " * 100, chunk_size=50, overlap=50)
