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
