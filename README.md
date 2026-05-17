# pdf-to-markdown

CLI tool that converts PDF files to Markdown.

## Install

```bash
uv tool install git+https://github.com/zanybaka/pdf-to-markdown@backend/marker
```

On first run marker downloads ~2-3 GB of ML model weights into `~/.cache/huggingface/hub/`.
This cache is global — subsequent runs from any project reuse it instantly.
Python packages are cached by uv in `~/.cache/uv/` and hard-linked, so they are also downloaded only once.

## Usage

```bash
# Print to stdout
pdf2md file.pdf

# Save to file
pdf2md file.pdf -o output.md

# Describe figures and charts via local Ollama (no API key needed)
pdf2md file.pdf --describe-images

# Use a persistent background server (faster for repeated calls)
pdf2md file.pdf --server
```

## Image description (--describe-images)

Off by default. Pass `--describe-images` to replace image references with text
descriptions generated locally by `llava-phi3` via Ollama.

Requirements:
- [Ollama](https://ollama.com) installed and running (`ollama serve`)
- `llava-phi3` pulled: `ollama pull llava-phi3` (~2.9 GB, one-time)

Expect ~10–30 s per figure on Apple Silicon. Weights are cached globally in
`~/.ollama/` and reused across all projects. Vector charts with embedded text
are handled without calling the model at all.

## Server mode (--server)

Off by default. Pass `--server` to route conversions through a local
`marker_server` instance on port 8765. The server starts automatically on the
first call (model loading, ~30 s) and stays alive for subsequent calls, which
skip model loading entirely.

Useful when calling `pdf2md` repeatedly from scripts or skill agents in the
same session. For one-off calls there is no benefit.

## Notes

- Produces structured Markdown with headers, lists, and code blocks.
- Requires Python 3.11+.
- **License:** `marker-pdf` is GPL-3.0; this tool is GPL-3.0 on this branch.

## Dev

For local bulk conversion of files under `samples/`, see [scripts/convert_samples_pdf2md.md](scripts/convert_samples_pdf2md.md).
