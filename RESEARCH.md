# Research notes: marker-pdf on Apple Silicon

## Stack versions

- `marker-pdf` 1.10.2, `surya-ocr` 0.17.1, PyTorch 2.12.0
- Hardware: Apple M4, 16 GB unified memory

---

## marker API (v1.x)

`convert_single_pdf()` is removed. Current API:

```python
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered

converter = PdfConverter(artifact_dict=create_model_dict())
rendered = converter("file.pdf")
text, metadata, images = text_from_rendered(rendered)
```

`PdfConverter` accepts `llm_service`, `processor_list`, `config` — all optional.

---

## Performance

### Bottleneck

**Layout inference (Surya)** — 7–25 s/page on M4. Not model loading.

All 5 models load in ~3 s total:

| Model | Load time |
|---|---|
| layout_model | 1.17s |
| recognition_model | 1.24s |
| table_rec_model | 0.22s |
| detection_model | 0.15s |
| ocr_error_model | 0.38s |

### What works (benchmarked)

| Method | Effect | How |
|---|---|---|
| `COMPILE_LAYOUT=1` | ~40% faster layout inference | env var at process start |
| `IMAGE_DPI=72` | ~40% faster (smaller neural net input) | env var |
| Both combined | ~40% (same bottleneck, gains overlap) | — |
| Trim processor list | **No effect** | — |
| Fewer models loaded | **No effect** (loading is fast) | — |

Stable throughput after warm-up (3–4 requests): **~7 s/page**.

### Server mode

`marker_server` is a built-in FastAPI server. Upload endpoint: `POST /marker/upload` (multipart).

Requires extra deps not bundled with `marker-pdf`: `fastapi`, `uvicorn[standard]`, `python-multipart`, `starlette`.

Server mode eliminates cold start (~15–20 s) but does not speed up inference itself. Useful when making multiple calls in one session.

### Summary

- The only real lever is COMPILE + DPI → ~7 s/page.
- For text-only PDFs marker is overkill (layout model is wasted), but there is no way to skip it without a pymupdf bypass.

---

## PyTorch MPS bug: TableRecEncoderDecoderModel

`TableRecEncoderDecoderModel` (Surya table recognition) is **intentionally** blocked from MPS in `surya/table_rec/loader.py`:

```python
if device == "mps":
    logger.warning("... not compatible with mps backend. Defaulting to cpu instead")
    device = "cpu"
```

The model loads on MPS fine but crashes on the first forward pass:

```
The size of tensor a (4096) must match the size of tensor b (36864) at non-singleton dimension 1
```

Root cause: PyTorch MPS bug with Swin Transformer attention (likely relative position bias). PyTorch 2.12 is the latest version — no fix available.

**Running on MPS:** detection, ocr_error, layout, recognition models.  
**Running on CPU:** table_rec only — impacts documents with tables.

---

## Ollama + marker (local vision models)

### llava-phi3 incompatibilities

1. **`format` parameter** — structured JSON output + image → timeout. Fix: drop `format`, append JSON instruction to prompt, parse manually.
2. **WEBP encoding** — llava-phi3 rejects WEBP (Ollama 500). Fix: encode as PNG.
3. **Nested response** — model may return a nested dict instead of a string. Fix: flatten all values to `str`.

### Short-circuit for vector charts

If a figure contains text (headings, labels, numbers), it is already present in the prompt inside the last ` ```text ... ``` ` block. If `len(raw_text) > 50`, skip Ollama and return the text directly.

Extraction:
```python
matches = re.findall(r"```text\n(.*?)\n```", prompt, re.DOTALL)
raw_text = matches[-1].strip() if matches else ""
```

### Config required to activate LLM processing in marker

```python
PdfConverter(
    artifact_dict=create_model_dict(),
    llm_service="my.module.MyService",
    config={"extract_images": False, "use_llm": True, "timeout": 120},
)
```

- Without `use_llm: True` → `LLMSimpleBlockMetaProcessor` skips all LLM calls (`if not self.use_llm: return`).
- Without `extract_images: False` → `LLMImageDescriptionProcessor.inference_blocks()` returns `[]` — images are saved as files instead of being described.

### Vision models on M4 16 GB

| Model | Size | RAM at inference | Structured output |
|---|---|---|---|
| moondream | 1.7 GB | ~2 GB | no |
| llava-phi3 | 2.9 GB | ~4 GB | no (times out) |
| llava:7b | 4.7 GB | ~6 GB | untested |
| llama3.2-vision | ~7 GB | ~8 GB | likely yes |

Structured output via Ollama `format` param requires a model that supports it. llava-phi3 does not.

---

## Model caching

- **Python packages** (torch etc.): uv global cache `~/.cache/uv/` — downloaded once, hard-linked into envs.
- **HuggingFace weights** (surya, marker): `~/.cache/huggingface/hub/` — global, shared across all projects.
- **Ollama models**: `~/.ollama/` — global.

---

## Dependency licenses

| Branch | Dependency | License | Impact |
|---|---|---|---|
| main | pypdf | BSD-3-Clause | MIT-compatible |
| backend/pymupdf | PyMuPDF | AGPL-3.0 | requires AGPL distribution |
| backend/marker | marker-pdf | GPL-3.0 | requires GPL distribution |
| backend/docling (planned) | docling | MIT | MIT-compatible |
