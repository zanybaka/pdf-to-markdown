# pdf-to-markdown

CLI tool that converts PDF files to Markdown.

## Implementations

| Branch | Library | Quality | Size | License |
|---|---|---|---|---|
| `main` | pypdf | basic | ~1 MB | MIT |
| `backend/pymupdf` | PyMuPDF | good | ~10 MB | AGPL-3.0 |
| `backend/docling` | docling + PyMuPDF | high | ~200 MB | AGPL-3.0 |
| `backend/marker` | marker-pdf | highest | ~3 GB ML models | GPL-3.0 |

## Install

```bash
# main — lightweight, no ML models (FASTEST)
uv tool install git+https://github.com/zanybaka/pdf-to-markdown

# backend/pymupdf — a bit better text and layout extraction
uv tool install git+https://github.com/zanybaka/pdf-to-markdown@backend/pymupdf

# backend/docling — AI-powered, handles complex layouts (RECOMMENDED)
uv tool install git+https://github.com/zanybaka/pdf-to-markdown@backend/docling

# backend/marker — Also AI-powered: + supports headers, lists, code blocks, optional image descriptions (via Ollama, slow)
uv tool install git+https://github.com/zanybaka/pdf-to-markdown@backend/marker
```

> **marker** downloads ~2–3 GB of ML model weights on first run into `~/.cache/huggingface/hub/`. Subsequent runs reuse the cache instantly.

## Usage

```bash
# Print to stdout
pdf2md file.pdf

# Save to file
pdf2md file.pdf -o output.md
```

Pages are separated by `---` in the output.

### marker-only flags

```bash
# Describe figures via local Ollama (no API key needed)
pdf2md file.pdf --describe-images

# Use a persistent background server (faster for repeated calls)
pdf2md file.pdf --server
```

## Notes

- `pypdf` and `pymupdf`: text-based PDFs only. Image-only PDFs produce no output.
- Requires Python 3.11+.

## Dev

For local bulk conversion of files under `samples/`, see [scripts/convert_samples_pdf2md.md](scripts/convert_samples_pdf2md.md).
