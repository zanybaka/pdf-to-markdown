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

## License

GNU Affero General Public License v3 (see [`LICENSE`](LICENSE)): required for distribution alongside [PyMuPDF](https://pymupdf.readthedocs.io/).

## Dev

For local bulk conversion of files under `samples/`, see [scripts/convert_samples_pdf2md.md](scripts/convert_samples_pdf2md.md).
