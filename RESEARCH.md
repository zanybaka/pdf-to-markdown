# Research notes: docling backend on Apple Silicon

## Stack versions

- `docling` 2.93.0, `docling-core` 2.75.0, `PyMuPDF` 1.27.2, PyTorch 2.12.0
- Hardware: Apple M4, 16 GB unified memory

---

## Docling pipeline internals

### Layout model

Docling uses **DocLayNet** (IBM, via `docling-ibm-models`) as its layout classifier. It classifies each PDF region into one of: `Text`, `Title`, `Section-header`, `List-item`, `Table`, `Picture`, `Formula`, `Page-header`, `Page-footer`, etc.

When a region is classified as `Picture`, docling emits a `PictureItem` node in the document tree and calls `export_to_markdown()` on it as `<!-- image -->`. **All text that falls inside the Picture bounding box is discarded** — DocLayNet treats the region as opaque.

This is the root cause of the vector-chart problem: a bar chart built from PDF vector paths (lines, filled rectangles) is classified as `Picture` even though the chart contains fully readable text labels. The text exists in the PDF but docling's export layer never touches it.

### Accessing provenance

Each `DocItem` carries a `prov` list of `ProvenanceItem` objects:

```python
for item, level in result.document.iterate_items():
    if isinstance(item, PictureItem) and item.prov:
        prov = item.prov[0]
        # prov.page_no  — 1-based page index
        # prov.bbox     — BoundingBox with coord_origin=BOTTOMLEFT
```

`BoundingBox.to_top_left_origin(page_height)` converts to PyMuPDF's top-left coordinate system. `result.pages[prov.page_no - 1].size.height` provides the page height.

---

## PyMuPDF fallbacks

### Vector-chart text recovery

After docling conversion, iterate `PictureItem` nodes. For each, clip the corresponding PyMuPDF page to the picture bbox and extract text:

```python
mupdf_page = mupdf[prov.page_no - 1]
bbox_tl = prov.bbox.to_top_left_origin(page.size.height)
text = mupdf_page.get_text("text", clip=fitz.Rect(bbox_tl.l, bbox_tl.t, bbox_tl.r, bbox_tl.b)).strip()
```

If `text` is non-empty the region is a vector graphic with readable labels. Replace `<!-- image -->` with the text as a blockquote. If `text` is empty the region is a raster image — leave `<!-- image -->` unchanged.

### Hyperlink injection

`page.get_links()` returns annotation dicts with `"uri"` and `"from"` (the link rect). Clip the page to each link rect to recover the visible link text, deduplicate by `(text.lower(), uri)` across pages (footers repeat), then inject `[text](uri)` into the final Markdown.

Three edge cases handled:

1. **Existing links** — protect all `[text](url)` patterns with null-byte placeholders before processing, restore after.
2. **Partial-match clobbering** — sort by text length descending; replace longer strings before shorter substrings.
3. **Case mismatch** — DocLayNet may normalise capitalisation. Use `re.IGNORECASE` and `lambda m: f'[{m.group()}]({uri})'` to preserve the case in the Markdown output.

---

## Performance

### Model initialisation

| Step | Time |
|---|---|
| `DocumentConverter()` import + init | ~3 s |
| First `converter.convert()` call (cold) | ~2.7 s |
| Subsequent calls (warm models) | ~0.24 s/page |

### Wall-clock throughput (cold start, `uv run pdf2md`)

Includes Python interpreter startup, uv overhead, model loading, and inference:

| PDF | Pages | Total | Per page |
|---|---|---|---|
| basic-text.pdf | 1 | ~9 s | — |
| dev-example.pdf | 2 | ~8.7 s | — |
| sample-5-page-pdf-a4-size.pdf | 5 | ~6 s | ~1.2 s |

The per-page figure improves with more pages because model loading is amortised. For a single page the cold-start cost dominates.

### Warm inference throughput

5-page PDF with pre-warmed models: **1.18 s total → 0.24 s/page**. Well within the 5 s/page DoD target.

### Device selection

Docling defaults to `AcceleratorDevice.AUTO`. On Apple Silicon with PyTorch 2.12 this selects MPS automatically — no configuration required.

---

## Known limitations

| Limitation | Root cause | Workaround |
|---|---|---|
| Inline bold/italic lost | DocLayNet classifies at block level; span-level flags not surfaced | Read PyMuPDF `span['flags']` and match spans back to Markdown text (fragile) |
| Capitalisation normalised | DocLayNet text extraction normalises some leading characters | Compare with raw PyMuPDF text; patch first character only (risky) |
| Flat heading hierarchy | DocLayNet emits `SectionHeaderItem` but `export_to_markdown()` maps all levels to `##` | Override heading level via `item.level` if DocLayNet exposes it (not confirmed) |
| Raster images opaque | No text in bbox; PyMuPDF fallback yields empty string | `--describe-images` flag via Ollama (BACKEND-006) |

---

## Dependency licences

| Dependency | Version | Licence | Impact |
|---|---|---|---|
| `docling` | 2.93.0 | MIT | permissive |
| `docling-core` | 2.75.0 | MIT | permissive |
| `pymupdf` | 1.27.2 | AGPL-3.0 | copyleft — distribution requires AGPL compliance |
| `torch` | 2.12.0 | BSD-3-Clause | permissive |

PyMuPDF is a direct dependency (explicitly `import fitz`). The project licence is therefore **AGPL-3.0-only** on this branch. See `LICENSE`.
