import pymupdf
import pytest

from pdf_extraction import extract_text


@pytest.fixture
def sample_pdf(tmp_path):
    path = tmp_path / "sample.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Security Policy Document")
    page.insert_text((72, 100), "All employees must use multi-factor authentication.")
    doc.save(str(path))
    doc.close()
    return path


def test_extract_text_returns_string_with_expected_content(sample_pdf):
    text = extract_text(sample_pdf)
    assert isinstance(text, str)
    assert "Security Policy Document" in text
    assert "multi-factor authentication" in text


def test_extract_text_raises_for_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_text(tmp_path / "does_not_exist.pdf")
