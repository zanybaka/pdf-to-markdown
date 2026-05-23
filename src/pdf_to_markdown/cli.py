import argparse
import re
import sys
from pathlib import Path

import fitz
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.exceptions import ConversionError
from docling_core.types.doc import PictureItem


MPS_FLOAT64_ERROR = "Cannot convert a MPS Tensor to float64 dtype"


def _picture_texts(mupdf: fitz.Document, result) -> list[str]:
    """Extract raw text from each PictureItem bbox via PyMuPDF."""
    texts = []
    for item, _level in result.document.iterate_items():
        if not isinstance(item, PictureItem) or not item.prov:
            continue
        prov = item.prov[0]
        page = result.pages[prov.page_no - 1]
        bbox = prov.bbox.to_top_left_origin(page.size.height)
        rect = fitz.Rect(bbox.l, bbox.t, bbox.r, bbox.b)
        text = mupdf[prov.page_no - 1].get_text("text", clip=rect).strip()
        texts.append(text)
    return texts


def _inject_picture_texts(markdown: str, texts: list[str]) -> str:
    """Replace each <!-- image --> with extracted figure text (blockquote)."""
    for text in texts:
        if not text:
            continue
        lines = "\n".join(f"> {line}" for line in text.splitlines())
        markdown = markdown.replace("<!-- image -->", lines, 1)
    return markdown


def _extract_links(mupdf: fitz.Document) -> list[tuple[str, str]]:
    """Return deduplicated (link_text, uri) pairs from all pages."""
    seen: set[tuple[str, str]] = set()
    pairs: list[tuple[str, str]] = []
    for page in mupdf:
        for lnk in page.get_links():
            uri = lnk.get("uri")
            if not uri:
                continue
            text = page.get_text("text", clip=fitz.Rect(lnk["from"])).strip()
            if text and (text.lower(), uri) not in seen:
                seen.add((text.lower(), uri))
                pairs.append((text, uri))
    return pairs


def _inject_links(markdown: str, links: list[tuple[str, str]]) -> str:
    """Replace plain-text occurrences with Markdown [text](uri) syntax."""
    if not links:
        return markdown

    # Protect existing markdown links so we never nest inside them.
    # Uses null-byte sentinels which never appear in PDF-extracted text.
    placeholders: dict[str, str] = {}

    def protect(m: re.Match) -> str:
        key = f"\x00LINK{len(placeholders)}\x00"
        placeholders[key] = m.group()
        return key

    result = re.sub(r'\[[^\]]*\]\([^)]*\)', protect, markdown)

    # Longest text first — prevents a shorter match clobbering part of a
    # longer one before it gets a chance to be replaced.
    for text, uri in sorted(links, key=lambda x: len(x[0]), reverse=True):
        result = re.sub(
            re.escape(text),
            lambda m, u=uri: f'[{m.group()}]({u})',
            result,
            flags=re.IGNORECASE,
        )

    for key, val in placeholders.items():
        result = result.replace(key, val)

    return result


def _document_converter(device: str | None = None) -> DocumentConverter:
    if device is None:
        return DocumentConverter()

    options = PdfPipelineOptions()
    options.accelerator_options.device = device
    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )


def _is_mps_float64_error(exc: ConversionError) -> bool:
    return MPS_FLOAT64_ERROR in str(exc)


def create_docling_converter() -> DocumentConverter:
    """Create a Docling converter that can be reused across many PDFs."""
    return _document_converter()


def convert_with_converter(pdf_path: Path, converter: DocumentConverter) -> str:
    """Convert one PDF using an existing converter.

    Use this for bulk conversion to avoid reloading Docling models for every file.
    For one-off conversion, use convert().
    """
    try:
        result = converter.convert(pdf_path)
    except ConversionError as exc:
        if not _is_mps_float64_error(exc):
            raise
        result = _document_converter("cpu").convert(pdf_path)

    with fitz.open(pdf_path) as mupdf:
        picture_texts = _picture_texts(mupdf, result)
        links = _extract_links(mupdf)

    markdown = result.document.export_to_markdown()
    markdown = _inject_picture_texts(markdown, picture_texts)
    markdown = _inject_links(markdown, links)
    return markdown


def convert(pdf_path: Path) -> str:
    """Convert one PDF to Markdown."""
    return convert_with_converter(pdf_path, create_docling_converter())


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
