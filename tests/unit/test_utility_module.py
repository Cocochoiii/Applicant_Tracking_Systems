from __future__ import annotations

from typing import Any

from PyPDF2.errors import PdfReadError

from smart_ats import utility_module


class _FakePage:
    def __init__(self, text: str = "", raise_error: bool = False) -> None:
        self._text = text
        self._raise_error = raise_error

    def extract_text(self) -> str:
        if self._raise_error:
            raise RuntimeError("page extraction failed")
        return self._text


class _FakeReader:
    def __init__(self, pages: list[_FakePage], is_encrypted: bool = False) -> None:
        self.pages = pages
        self.is_encrypted = is_encrypted


def test_extract_text_from_pdf_empty_file() -> None:
    text, error = utility_module.extract_text_from_pdf(b"")
    assert text == ""
    assert "empty" in error.lower()


def test_extract_text_from_pdf_corrupted_pdf(monkeypatch: Any) -> None:
    def _raise_pdf_error(_: Any) -> _FakeReader:
        raise PdfReadError("corrupted")

    monkeypatch.setattr(utility_module, "PdfReader", _raise_pdf_error)
    text, error = utility_module.extract_text_from_pdf(b"%PDF-fake")
    assert text == ""
    assert "valid" in error.lower()


def test_extract_text_from_pdf_encrypted_pdf(monkeypatch: Any) -> None:
    monkeypatch.setattr(utility_module, "PdfReader", lambda _: _FakeReader([], is_encrypted=True))
    text, error = utility_module.extract_text_from_pdf(b"%PDF-fake")
    assert text == ""
    assert "encrypted" in error.lower()


def test_extract_text_from_pdf_no_readable_text(monkeypatch: Any) -> None:
    pages = [_FakePage("   "), _FakePage("")]
    monkeypatch.setattr(utility_module, "PdfReader", lambda _: _FakeReader(pages))
    text, error = utility_module.extract_text_from_pdf(b"%PDF-fake")
    assert text == ""
    assert "no readable text" in error.lower()


def test_extract_text_from_pdf_best_effort_page_errors(monkeypatch: Any) -> None:
    pages = [_FakePage("Python SQL"), _FakePage(raise_error=True), _FakePage("Docker")]
    monkeypatch.setattr(utility_module, "PdfReader", lambda _: _FakeReader(pages))
    text, error = utility_module.extract_text_from_pdf(b"%PDF-fake")
    assert error == ""
    assert "Python SQL" in text
    assert "Docker" in text

