# Changelog

## Unreleased

### Changed
- License is GNU AGPL v3 (full text in `LICENSE`) because the project depends on PyMuPDF, which uses that license.

### Changed (branch `backend/pymupdf`)
- **BACKEND-001**: Replaced `pypdf` PDF extraction backend with `pymupdf` (`fitz`).
  - `pyproject.toml`: dependency changed from `pypdf>=4.0` to `pymupdf>=1.24`.
  - `src/pdf_to_markdown/cli.py`: extraction now uses `fitz.open()` + `page.get_text("text")`; page separators (`---`) preserved.
  - Improves multi-column PDF text ordering (pymupdf reads in natural reading order by default).
