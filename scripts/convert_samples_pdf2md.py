#!/usr/bin/env python3
"""
Test harness: convert every PDF under samples/ and write <name>.md next to each file.

By default uses the converter from this repo's src/ so you exercise your working tree
without reinstalling entry points.

See scripts/convert_samples_pdf2md.md for venv setup and run commands.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from time import perf_counter


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def find_pdf_files(samples_dir: Path) -> list[Path]:
    return sorted(samples_dir.rglob("*.pdf"))


def prepend_repo_src(root: Path) -> None:
    src = root / "src"
    if src.is_dir() and str(src) not in sys.path:
        sys.path.insert(0, str(src))


def get_local_conversion_helpers(root: Path):
    prepend_repo_src(root)
    from pdf_to_markdown.cli import create_docling_converter, convert_with_converter

    return create_docling_converter, convert_with_converter


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert all PDFs under samples/ (writes Markdown next to each PDF).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned actions only; do not write Markdown files.",
    )
    parser.add_argument(
        "--samples-dir",
        type=Path,
        default=None,
        help="Folder to scan for PDFs (default: repository samples/).",
    )
    parser.add_argument(
        "--via-cli",
        action="store_true",
        help="Spawn the pdf2md executable on PATH instead of importing from repo src/.",
    )
    args = parser.parse_args()

    root = repo_root()
    samples_dir = (
        args.samples_dir if args.samples_dir is not None else root / "samples"
    ).resolve()

    if not samples_dir.is_dir():
        print(f"Error: samples directory not found: {samples_dir}", file=sys.stderr)
        return 1

    pdfs = find_pdf_files(samples_dir)
    if not pdfs:
        print(f"No PDF files under {samples_dir}", file=sys.stderr)
        return 1

    pdf2md_exe: str | None = None
    convert_pdf: Callable[[Path], str] | None = None
    bulk_start = perf_counter()

    if args.via_cli:
        pdf2md_exe = shutil.which("pdf2md")
        if not pdf2md_exe and not args.dry_run:
            print(
                "Error: pdf2md not found on PATH. Install the package (pip install -e .)"
                " or omit --via-cli to use repo src/.",
                file=sys.stderr,
            )
            return 1
    elif not args.dry_run:
        create_converter, convert_with_converter = get_local_conversion_helpers(root)
        converter = create_converter()
        print(
            f"Initialized one Docling converter for {len(pdfs)} PDF file(s).",
            file=sys.stderr,
        )

        def local_convert_pdf(pdf: Path) -> str:
            return convert_with_converter(pdf, converter)

        convert_pdf = local_convert_pdf

    for pdf in pdfs:
        out_md = pdf.with_suffix(".md")
        if args.dry_run:
            if args.via_cli:
                exe = pdf2md_exe or "pdf2md"
                print(f"{exe} {pdf} -o {out_md}")
            else:
                print(
                    f"{pdf} -> {out_md}  "
                    f"(shared Docling converter from {root / 'src'})"
                )
            continue
        try:
            file_start = perf_counter()
            if args.via_cli:
                subprocess.run([pdf2md_exe, str(pdf), "-o", str(out_md)], check=True)
            else:
                if convert_pdf is None:
                    raise RuntimeError("Local converter was not initialized")
                out_md.write_text(convert_pdf(pdf), encoding="utf-8")
            print(
                f"Converted {pdf} -> {out_md} in {perf_counter() - file_start:.2f}s",
                file=sys.stderr,
            )
        except subprocess.CalledProcessError as e:
            print(f"Error: pdf2md failed for {pdf} (exit {e.returncode})", file=sys.stderr)
            return e.returncode or 1
        except OSError as e:
            print(f"Error writing {out_md}: {e}", file=sys.stderr)
            return 1

    if not args.dry_run:
        print(
            f"Finished {len(pdfs)} PDF file(s) "
            f"in {perf_counter() - bulk_start:.2f}s",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
