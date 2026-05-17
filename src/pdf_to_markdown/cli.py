import argparse
import json
import logging
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import List

import requests
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered
from marker.services.ollama import OllamaService
from marker.schema.blocks import Block
from pydantic import BaseModel

log = logging.getLogger(__name__)

_MARKER_SERVER_PORT = 8765
_MARKER_SERVER_URL = f"http://127.0.0.1:{_MARKER_SERVER_PORT}"


# ---------------------------------------------------------------------------
# Marker server (on-demand)
# ---------------------------------------------------------------------------

def _server_is_up() -> bool:
    try:
        return requests.get(f"{_MARKER_SERVER_URL}/", timeout=1).status_code == 200
    except Exception:
        return False


def _ensure_server() -> None:
    if _server_is_up():
        return

    marker_server = Path(sys.executable).parent / "marker_server"
    if not marker_server.exists():
        marker_server = Path("marker_server")  # fall back to PATH

    print("Starting marker server (first call — models loading, ~30s)…", file=sys.stderr)
    env = {**__import__("os").environ, "COMPILE_LAYOUT": "1", "IMAGE_DPI": "72"}
    subprocess.Popen(
        [str(marker_server), "--port", str(_MARKER_SERVER_PORT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
    )

    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        time.sleep(1)
        if _server_is_up():
            return

    raise RuntimeError("marker_server did not become ready within 120 s")


def _convert_via_server(pdf_path: Path) -> str:
    _ensure_server()
    with open(pdf_path, "rb") as f:
        resp = requests.post(
            f"{_MARKER_SERVER_URL}/marker/upload",
            files={"file": (pdf_path.name, f, "application/pdf")},
            data={"output_format": "markdown"},
            timeout=300,
        )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"marker server error: {data.get('error')}")
    return data["output"]


# ---------------------------------------------------------------------------
# Ollama vision service (--describe-images)
# ---------------------------------------------------------------------------

class OllamaVisionService(OllamaService):
    """OllamaService variant that skips structured `format` for vision requests.

    llava-phi3 (and similar vision models) time out when the Ollama `format`
    parameter is set.  We instead append a JSON instruction to the prompt and
    extract the JSON from the free-text reply.

    Also encodes images as PNG instead of WEBP — llava-phi3 rejects WEBP.

    Short-circuits to raw text when the figure already contains readable text
    (vector charts), avoiding the Ollama call entirely.

    Set ollama_describe_images=False (default) to use only the text short-circuit
    and silently skip raster images without calling Ollama.
    """

    ollama_describe_images: bool = False

    def img_to_base64(self, img, format: str = "PNG"):
        from io import BytesIO
        import base64
        buf = BytesIO()
        img.save(buf, format=format)
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    def __call__(
        self,
        prompt: str,
        image,
        block: Block | None,
        response_schema: type[BaseModel],
        max_retries: int | None = None,
        timeout: int | None = None,
    ):
        if timeout is None:
            timeout = self.timeout

        image_bytes: List[str] = self.format_image_for_llm(image)
        has_images = bool(image_bytes)

        if has_images:
            raw_text = _extract_raw_text(prompt)
            if len(raw_text) > 50:
                # Vector figure with embedded text — no vision model needed.
                return {"image_description": raw_text}
            if not self.ollama_describe_images:
                # Real raster image but Ollama disabled — skip silently.
                return {}

        if has_images:
            schema = response_schema.model_json_schema()
            keys = list(schema.get("properties", {}).keys())
            example = "{" + ", ".join(f'"{k}": "..."' for k in keys) + "}"
            json_hint = f"\n\nRespond ONLY with a JSON object with the key(s): {keys}. Example: {example}."
            payload = {
                "model": self.ollama_model,
                "prompt": prompt + json_hint,
                "stream": False,
                "images": image_bytes,
            }
        else:
            schema = response_schema.model_json_schema()
            payload = {
                "model": self.ollama_model,
                "prompt": prompt,
                "stream": False,
                "format": {
                    "type": "object",
                    "properties": schema["properties"],
                    "required": schema["required"],
                },
            }

        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            raw = data.get("response", "")
            result = _extract_json(raw) if has_images else json.loads(raw)
            result = _flatten_strings(result)
            if block and result:
                total = data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
                block.update_metadata(llm_request_count=1, llm_tokens_used=total)
            return result
        except Exception as e:
            log.warning("OllamaVisionService inference failed: %s", e)

        return {}


def _extract_raw_text(prompt: str) -> str:
    """Return the last ```text...``` block from the prompt (the {raw_text} slot)."""
    matches = re.findall(r"```text\n(.*?)\n```", prompt, re.DOTALL)
    return matches[-1].strip() if matches else ""


def _flatten_strings(d: dict) -> dict:
    return {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in d.items()}


def _extract_json(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return {}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _apply_perf_settings() -> None:
    import os
    os.environ.setdefault("COMPILE_LAYOUT", "1")
    os.environ.setdefault("IMAGE_DPI", "72")


def convert(pdf_path: Path, describe_images: bool = False, use_server: bool = False) -> str:
    if use_server:
        return _convert_via_server(pdf_path)

    _apply_perf_settings()

    converter = PdfConverter(
        artifact_dict=create_model_dict(),
        llm_service="pdf_to_markdown.cli.OllamaVisionService",
        config={
            "ollama_model": "llava-phi3",
            "ollama_describe_images": describe_images,
            "extract_images": False,
            "use_llm": True,
            "timeout": 120,
        },
    )
    rendered = converter(str(pdf_path))
    text, _, _ = text_from_rendered(rendered)
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert PDF to Markdown")
    parser.add_argument("pdf", type=Path, help="Input PDF file")
    parser.add_argument("-o", "--output", type=Path, help="Output file (default: stdout)")
    parser.add_argument(
        "--describe-images",
        action="store_true",
        help="Describe images via local Ollama (llava-phi3). Requires Ollama running.",
    )
    parser.add_argument(
        "--server",
        action="store_true",
        help=(
            f"Use a persistent marker server (port {_MARKER_SERVER_PORT}). "
            "Starts it automatically on first call; subsequent calls skip model loading."
        ),
    )
    args = parser.parse_args()

    if not args.pdf.exists():
        print(f"Error: {args.pdf} not found", file=sys.stderr)
        sys.exit(1)

    md = convert(args.pdf, describe_images=args.describe_images, use_server=args.server)

    if args.output:
        args.output.write_text(md, encoding="utf-8")
    else:
        print(md)
