# Changelog

## Unreleased

### Changed

- **BACKEND-007** (branch `backend/docling`): Bulk sample conversion now creates one Docling converter per run and reuses it for every PDF, avoiding repeated model initialization while preserving the one-off `convert(pdf_path)` API.
- Pinned `transformers==5.8.1` to avoid a `transformers 5.9.0` RT-DETRv2 regression that creates unsupported `float64` tensors on Apple MPS during Docling layout inference. The converter also retries the same PDF on CPU when this MPS error is detected, so future upstream device regressions fail over instead of aborting conversion.
- **BACKEND-004** (branch `backend/docling`): Project metadata uses `license = "AGPL-3.0-only"` and the `LICENSE` file is the full GNU Affero General Public License version 3. `pymupdf>=1.0` is listed explicitly alongside `docling>=2.0` so the PyMuPDF (AGPL) linkage is reflected in packaged dependencies.

### Added

- **BACKEND-005** (branch `backend/docling`): Added `RESEARCH.md` documenting docling pipeline internals, PyMuPDF fallback design, performance benchmarks (0.24 s/page warm, ~1.2 s/page cold-start wall-clock on M4), known limitations, and dependency licence table.
- **BACKEND-003** (branch `backend/docling`): Docling backend using IBM's `docling` library (MIT license). Uses `DocumentConverter` + `result.document.export_to_markdown()` for high-fidelity Markdown with preserved section hierarchy, tables, and lists. MPS is auto-selected on Apple Silicon via PyTorch AUTO mode. Dependency changed from `pypdf>=4.0` to `docling>=2.0`.
