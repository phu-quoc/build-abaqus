"""Web GUI for the multi-layer (v2, Mode A) Abaqus input generator.

API (all JSON unless noted):
  GET  /api/v2/materials          material library (sorted A->Z)
  POST /api/v2/materials          add / update a material
  GET  /api/v2/defaults           example batch cases
  POST /api/v2/generate           generate one multi-layer case
  POST /api/v2/batch              generate many cases
  POST /api/v2/vision-extract     read case(s) from an image with an AI vision model
  GET  /api/v2/download-zip       zip of a generated folder (?subdir=v2_single|v2_batch)
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import parse_qs, urlparse
import zipfile

from .batch_v2 import (
    BATCH_DIRNAME,
    SINGLE_DIRNAME,
    default_batch_cases,
    generate_case,
    run_multilayer_batch,
)
from .materials import Material, add_material, load_library, save_library
from .preview import parse_preview_data
from .vision_extractor import extract_params_from_image

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
OUTPUT_DIR = ROOT_DIR / "output"
ALLOWED_ZIP_DIRS = (SINGLE_DIRNAME, BATCH_DIRNAME)


def _materials_payload() -> Dict[str, Any]:
    return {
        "materials": [
            {"name": m.name, "E_GPa": m.e_gpa, "nu": m.nu, "model": m.model, "source": m.source}
            for m in load_library().values()
        ]
    }


def handle_api_request(
    method: str, path: str, payload: Dict[str, Any]
) -> Tuple[int, Dict[str, Any]]:
    try:
        if method == "GET" and path == "/healthz":
            return 200, {"status": "ok"}

        if method == "GET" and path == "/api/v2/materials":
            return 200, _materials_payload()

        if method == "POST" and path == "/api/v2/materials":
            mat = Material(
                name=str(payload.get("name", "")).strip(),
                e_gpa=float(payload["E_GPa"]),
                nu=float(payload["nu"]),
                model=str(payload.get("model", "isotropic")),
                source=str(payload.get("source", "user")).strip() or "user",
            )
            save_library(add_material(load_library(), mat))
            return 200, {**_materials_payload(), "saved": mat.name}

        if method == "GET" and path == "/api/v2/defaults":
            return 200, {"cases": default_batch_cases()}

        if method == "POST" and path == "/api/v2/generate":
            res = generate_case(payload, OUTPUT_DIR / SINGLE_DIRNAME, load_library())
            res["subdir"] = SINGLE_DIRNAME
            res["download_zip_url"] = f"/api/v2/download-zip?subdir={SINGLE_DIRNAME}"
            return 200, res

        if method == "POST" and path == "/api/v2/batch":
            cases = payload.get("cases", [])
            if not isinstance(cases, list) or not cases:
                return 400, {"error": "The case list is empty."}
            return 200, run_multilayer_batch(cases, OUTPUT_DIR, load_library())

        if method == "POST" and path == "/api/v2/vision-extract":
            res = extract_params_from_image(
                provider=str(payload.get("provider", "gemini")),
                api_key=str(payload.get("api_key", "")),
                model=str(payload.get("model", "")),
                image_base64=str(payload.get("image_base64", "")),
                mime_type=str(payload.get("mime_type", "image/png")),
                custom_prompt=str(payload.get("custom_prompt", "")),
                known_materials=list(load_library().keys()),
            )
            return 200, res
    except Exception as exc:
        return 400, {"error": str(exc)}

    return 404, {"error": f"Unknown endpoint: {method} {path}"}


def build_zip_bytes(target_dir: Path) -> bytes:
    """Zip every file below ``target_dir`` (recursive, relative paths)."""
    target_dir.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(target_dir.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, arcname=str(file_path.relative_to(target_dir)))
    return buf.getvalue()


class AbaqusToolRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            raw = (STATIC_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/v2/download-zip":
            subdir = Path(parse_qs(parsed.query).get("subdir", [SINGLE_DIRNAME])[0]).name
            if subdir not in ALLOWED_ZIP_DIRS:
                self._send_json(400, {"error": f"subdir must be one of {ALLOWED_ZIP_DIRS}"})
                return
            zip_bytes = build_zip_bytes(OUTPUT_DIR / subdir)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="abaqus_{subdir}.zip"')
            self.send_header("Content-Length", str(len(zip_bytes)))
            self.end_headers()
            self.wfile.write(zip_bytes)
            return

        if path == "/api/v2/preview":
            qs = parse_qs(parsed.query)
            subdir = Path(qs.get("subdir", [SINGLE_DIRNAME])[0]).name
            inp_name = Path(qs.get("inp", [""])[0]).name
            if subdir not in ALLOWED_ZIP_DIRS:
                self._send_json(400, {"error": f"subdir must be one of {ALLOWED_ZIP_DIRS}"})
                return
            target_dir = OUTPUT_DIR / subdir
            inp_path = target_dir / inp_name if inp_name else None
            if not inp_name or not inp_path or not inp_path.is_file():
                self._send_json(404, {"error": f"INP file not found: {inp_name}"})
                return
            inuts = sorted(target_dir.glob("*.inut"))
            if not inuts:
                self._send_json(404, {"error": "No .inut mesh file found in output folder."})
                return
            try:
                data = parse_preview_data(inuts[0], inp_path)
                self._send_json(200, data)
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return

        status, res = handle_api_request("GET", path, {})
        self._send_json(status, res)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        status, res = handle_api_request("POST", parsed.path, payload)
        self._send_json(status, res)


def run_web_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), AbaqusToolRequestHandler)
    print(f"[Abaqus Multi-layer Generator Web GUI] Running at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server...")
        server.server_close()


if __name__ == "__main__":
    import argparse

    default_host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    default_port = int(os.environ.get("PORT", "8000"))
    parser = argparse.ArgumentParser(description="Run the Abaqus multi-layer Web GUI")
    parser.add_argument("--host", default=default_host)
    parser.add_argument("--port", type=int, default=default_port)
    args = parser.parse_args()
    run_web_server(host=args.host, port=args.port)
