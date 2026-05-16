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
