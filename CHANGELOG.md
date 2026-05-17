# Changelog

## Unreleased

### backend/marker branch

- Replace `pypdf` with `marker-pdf` (GPL-3.0) as the PDF conversion backend.
- Use `PdfConverter` + `create_model_dict` + `text_from_rendered` from marker ≥ 1.7.
- Output is structured Markdown with headers, lists, and code blocks where present.
- GPL-3.0 license noted in README.
