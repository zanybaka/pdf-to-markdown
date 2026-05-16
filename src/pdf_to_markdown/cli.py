import argparse
import sys
from pathlib import Path

import pypdf


def convert(pdf_path: Path) -> str:
    reader = pypdf.PdfReader(pdf_path)
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    return "\n\n---\n\n".join(pages)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert PDF to Markdown")
    parser.add_argument("pdf", type=Path, help="Input PDF file")
    parser.add_argument("-o", "--output", type=Path, help="Output file (default: stdout)")
    args = parser.parse_args()

    if not args.pdf.exists():
        print(f"Error: {args.pdf} not found", file=sys.stderr)
        sys.exit(1)

    md = convert(args.pdf)

    if args.output:
        args.output.write_text(md, encoding="utf-8")
    else:
        print(md)
