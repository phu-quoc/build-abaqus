from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import parse_qs, urlparse
import zipfile

from .batch import get_default_cs8_rows, run_batch_configs
from .inp_writer import generate_inp_lines, write_inp, write_inut
from .mesher import generate_mesh
from .models import RingCoreConfig, get_cs8_presets
from .validator import compare_with_reference_files, validate_mesh_and_config
from .vision_extractor import extract_params_from_image

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
OUTPUT_DIR = ROOT_DIR / "output"
REF_INUT = ROOT_DIR / "data" / "samples" / "data_test.inut"
REF_INP = ROOT_DIR / "data" / "samples" / "ring01_test.inp"


def handle_api_request(
    method: str, path: str, payload: Dict[str, Any]
) -> Tuple[int, Dict[str, Any]]:
    if method == "GET" and path == "/api/presets":
        presets = {k: v.to_dict() for k, v in get_cs8_presets().items()}
        return 200, {
            "presets": presets,
            "default_batch": get_default_cs8_rows(),
        }

    if method == "POST" and path == "/api/generate":
        try:
            cfg = RingCoreConfig.from_dict(payload)
            mesh = generate_mesh(cfg)
            report = validate_mesh_and_config(cfg, mesh)
            if not report.is_valid:
                return 400, {
                    "error": "; ".join(report.errors),
                    "validation": report.to_dict(),
                }

            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            inut_name = cfg.include_filename or f"data_{cfg.case_id}.inut"
            inp_name = (
                "ring01.inp"
                if (cfg.case_id == "Din2-Dout4" and inut_name == "data.inut")
                else f"RingCore_Din_{cfg.d_in}_{cfg.case_id}.inp"
            )
            inut_path = OUTPUT_DIR / inut_name
            inp_path = OUTPUT_DIR / inp_name

            if cfg.output_format in ("split", "both"):
                write_inut(mesh, inut_path)
                write_inp(cfg, inp_path, mesh=None)
            else:
                write_inp(cfg, inp_path, mesh=mesh)

            ref_cmp = None
            if REF_INUT.exists() and REF_INP.exists() and inut_path.exists():
                ref_cmp = compare_with_reference_files(
                    gen_inut=inut_path,
                    ref_inut=REF_INUT,
                    gen_inp=inp_path,
                    ref_inp=REF_INP,
                )
                report.exact_inut_match = bool(ref_cmp["inut_exact_match"])
                report.exact_inp_match = bool(ref_cmp["inp_exact_match"])

            inp_preview = "\n".join(generate_inp_lines(cfg, mesh=None))
            return 200, {
                "config": cfg.to_dict(),
                "validation": report.to_dict(),
                "inp_file": inp_name,
                "inut_file": inut_name if cfg.output_format != "merged" else None,
                "output_dir": str(OUTPUT_DIR),
                "inp_preview": inp_preview,
                "reference_comparison": ref_cmp,
            }
        except Exception as exc:
            return 400, {"error": str(exc)}

    if method == "POST" and path == "/api/batch":
        try:
            rows = payload.get("configs", [])
            if not isinstance(rows, list) or not rows:
                return 400, {"error": "Batch configs list is empty."}
            summary = run_batch_configs(rows, OUTPUT_DIR)
            return 200, summary
        except Exception as exc:
            return 400, {"error": str(exc)}

    if method == "POST" and path == "/api/vision-extract":
        try:
            res = extract_params_from_image(
                provider=str(payload.get("provider", "gemini")),
                api_key=str(payload.get("api_key", "")),
                model=str(payload.get("model", "")),
                image_base64=str(payload.get("image_base64", "")),
                mime_type=str(payload.get("mime_type", "image/png")),
                custom_prompt=str(payload.get("custom_prompt", "")),
            )
            return 200, res
        except Exception as exc:
            return 400, {"error": str(exc)}

    return 404, {"error": f"Unknown endpoint: {method} {path}"}


def build_output_zip_bytes() -> bytes:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(OUTPUT_DIR.iterdir()):
            if file_path.is_file():
                zf.write(file_path, arcname=file_path.name)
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
            html_file = STATIC_DIR / "index.html"
            raw = html_file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/download-zip":
            zip_bytes = build_output_zip_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header(
                "Content-Disposition",
                'attachment; filename="abaqus_generated_inp_bundle.zip"',
            )
            self.send_header("Content-Length", str(len(zip_bytes)))
            self.end_headers()
            self.wfile.write(zip_bytes)
            return

        if path == "/api/download-file":
            qs = parse_qs(parsed.query)
            fname = Path(qs.get("name", [""])[0]).name
            target = OUTPUT_DIR / fname
            if not fname or not target.is_file():
                self._send_json(404, {"error": f"File not found: {fname}"})
                return
            raw = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header(
                "Content-Disposition", f'attachment; filename="{fname}"'
            )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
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
    server = HTTPServer((host, port), AbaqusToolRequestHandler)
    print(f"[Abaqus INP Generator Web GUI] Running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server...")
        server.server_close()
