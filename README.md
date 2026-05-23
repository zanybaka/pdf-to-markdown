# pdf-to-markdown

CLI tool that converts PDF files to Markdown.

## Install

```bash
uv tool install git+https://github.com/zanybaka/pdf-to-markdown
```

## Usage

```bash
# Print to stdout
pdf2md file.pdf

# Save to file
pdf2md file.pdf -o output.md
```

Pages are separated by `---` in the output.

## Python API

For imports from another project, install the package into that project's environment. `uv tool install` is best for the `pdf2md` CLI; library users should use `uv add git+https://github.com/zanybaka/pdf-to-markdown@backend/docling` or `uv pip install git+https://github.com/zanybaka/pdf-to-markdown@backend/docling`.

For a single PDF:

```python
from pathlib import Path
from pdf_to_markdown.cli import convert

markdown = convert(Path("file.pdf"))
```

For bulk conversion, create one Docling converter and reuse it. This avoids loading the Docling models once per file.

```python
from pathlib import Path
from pdf_to_markdown.cli import create_docling_converter, convert_with_converter

converter = create_docling_converter()

for pdf in Path("pdfs").glob("*.pdf"):
    markdown = convert_with_converter(pdf, converter)
    pdf.with_suffix(".md").write_text(markdown, encoding="utf-8")
```

AI agent note: when converting many PDFs in one Python process, do not call `convert()` in a loop. Use `create_docling_converter()` once, then pass that converter to `convert_with_converter()` for each PDF.

## Notes

- Text-based PDFs only. Image-only PDFs produce no output.
- Requires Python 3.11+.

## Dev

For local bulk conversion of files under `samples/`, see [scripts/convert_samples_pdf2md.md](scripts/convert_samples_pdf2md.md).
For a one-off local conversion from the working tree:

```bash
python3 -m venv ~/.venv/pdf-to-markdown
source ~/.venv/pdf-to-markdown/bin/activate
pip install -e .
PYTHONPATH=src python3 -c 'from pathlib import Path; from pdf_to_markdown.cli import convert; Path("test.md").write_text(convert(Path("test.pdf")), encoding="utf-8")'
```
