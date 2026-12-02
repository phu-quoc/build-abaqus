"""Multi-layer (v2, Mode A) case generation shared by the web UI and batch runs.

A *case* is a plain dict::

    {
      "case_id": "Din2-Dout4",
      "d_in": 2.0, "d_out": 4.0,          # d_out optional (default d_in + 2)
      "r_max": 40.0, "dh": 0.05,
      "layer_materials": ["TiN", "TiN", "Cu"],   # top layer first, N = len(list)
      "substrate_material": "Si",
      "scheme": "integral" | "incremental",
      "prefix": "ring",
    }

Files written per case (all inside one folder):
  data_<case>.inut          shared mesh + sets
  <prefix>NN[_Ajj].inp      one Abaqus input per step (Mode A)
  run_inp.bat / run_inp.sh  scripts that call ``abaqus job=<stem>`` for every .inp
  generation_log.txt        what was generated

The ``.dat`` result files are NOT produced here: Abaqus writes them when the
run scripts are executed (the .inp requests *NODE PRINT / *EL PRINT output).
"""

import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .materials import Material, load_library
from .models import MESH_MAX_LAYERS, RingCoreConfig
from .runner import write_run_scripts
from .series import generate_series, series_plan

BATCH_DIRNAME = "v2_batch"
SINGLE_DIRNAME = "v2_single"
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(value: Any, default: str) -> str:
    """Make a string safe to use as a file / folder name."""
    cleaned = _UNSAFE.sub("_", str(value or "").strip()).strip("._")
    return cleaned or default


def build_case_config(case: Dict[str, Any]) -> RingCoreConfig:
    layers = case.get("layer_materials")
    if not isinstance(layers, list) or not layers:
        raise ValueError("layer_materials must be a non-empty list (top layer first).")
    layers = [str(m).strip() for m in layers]
    if any(not m for m in layers):
        raise ValueError("layer_materials contains an empty material name.")
    if len(layers) > MESH_MAX_LAYERS:
        raise ValueError(f"At most {MESH_MAX_LAYERS} layers are supported (got {len(layers)}).")

    case_id = safe_name(case.get("case_id"), "case")
    d_in = float(case.get("d_in", 2.0))
    d_out = float(case["d_out"]) if case.get("d_out") not in (None, "") else d_in + 2.0
    dh = float(case.get("dh", 0.05))
    return RingCoreConfig(
        case_id=case_id,
        d_in=d_in,
        d_out=d_out,
        r_max=float(case.get("r_max", 40.0)),
        dh=dh,
        t_film=round(len(layers) * dh, 9),
        layer_materials=layers,
        substrate_material=str(case.get("substrate_material", "Si")).strip() or "Si",
        include_filename=f"data_{case_id}.inut",
        sim_mode="mode_a_equibiaxial",
    )


def _clean_generated(target_dir: Path) -> None:
    for pattern in ("*.inp", "*.inut", "run_inp.bat", "run_inp.sh", "generation_log.txt"):
        for old in target_dir.glob(pattern):
            old.unlink()


def generate_case(
    case: Dict[str, Any],
    out_dir: Path,
    library: Optional[Dict[str, Material]] = None,
) -> Dict[str, Any]:
    """Generate all files of one case into ``out_dir``; raises on invalid input."""
    library = library if library is not None else load_library()
    cfg = build_case_config(case)
    errors, warnings = cfg.validate()
    if errors:
        raise ValueError("; ".join(errors))
    scheme = str(case.get("scheme", "integral"))
    prefix = safe_name(case.get("prefix"), "ring")

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _clean_generated(out_dir)

    inp_paths = generate_series(cfg, out_dir, scheme=scheme, prefix=prefix, library=library)
    bat, sh = write_run_scripts(out_dir, inp_paths)
    files = [cfg.include_filename] + [p.name for p in inp_paths] + [bat.name, sh.name]

    log_lines = [
        f"=== CASE {cfg.case_id} ({datetime.now().isoformat(timespec='seconds')}) ===",
        f"Din={cfg.d_in} Dout={cfg.d_out} Rmax={cfg.r_max} dh={cfg.dh} "
        f"layers={cfg.n_film_layers} t_film={cfg.t_film} substrate={cfg.substrate_material}",
        f"Layers (top->bottom): {', '.join(cfg.layer_materials)}",
        f"Scheme={scheme}  INP files={len(inp_paths)}  mesh={cfg.include_filename}",
        *[f"WARNING: {w}" for w in warnings],
        "Next: run run_inp.bat (Windows) / run_inp.sh with Abaqus installed -> Abaqus writes the .dat files.",
    ]
    (out_dir / "generation_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    files.append("generation_log.txt")

    return {
        "case_id": cfg.case_id,
        "n_layers": cfg.n_film_layers,
        "t_film": cfg.t_film,
        "scheme": scheme,
        "inp_count": len(inp_paths),
        "inut_file": cfg.include_filename,
        "files": files,
        "output_dir": str(out_dir),
        "warnings": warnings,
        "preview": inp_paths[0].read_text(encoding="utf-8") if inp_paths else "",
        "log_text": "\n".join(log_lines),
    }


def expected_inp_count(n_layers: int, scheme: str) -> int:
    return len(series_plan(n_layers, scheme))


def run_multilayer_batch(
    cases: List[Dict[str, Any]],
    output_dir: Path,
    library: Optional[Dict[str, Material]] = None,
) -> Dict[str, Any]:
    """Generate every case into ``output_dir/<BATCH_DIRNAME>/<case_id>/``.

    One failing case never stops the others; failures are recorded in the log.
    """
    library = library if library is not None else load_library()
    batch_dir = Path(output_dir) / BATCH_DIRNAME
    if batch_dir.exists():
        shutil.rmtree(batch_dir)  # only our own generated folder
    batch_dir.mkdir(parents=True)

    log_lines = [f"=== MULTI-LAYER BATCH LOG ({datetime.now().isoformat(timespec='seconds')}) ==="]
    results: List[Dict[str, Any]] = []
    ok = failed = 0
    used: Dict[str, int] = {}

    for idx, raw in enumerate(cases, start=1):
        label = safe_name(raw.get("case_id"), f"case{idx}")
        used[label] = used.get(label, 0) + 1
        folder = label if used[label] == 1 else f"{label}_{used[label]}"
        try:
            case = dict(raw)
            case["case_id"] = folder
            res = generate_case(case, batch_dir / folder, library)
            ok += 1
            log_lines.append(
                f"[{idx:02d}] SUCCESS | {folder} | layers={res['n_layers']} | "
                f"INP={res['inp_count']} | scheme={res['scheme']} | dir={folder}/"
                + (f" | WARNINGS: {'; '.join(res['warnings'])}" if res["warnings"] else "")
            )
            results.append({"index": idx, "case_id": folder, "status": "SUCCESS",
                            "inp_count": res["inp_count"], "n_layers": res["n_layers"],
                            "warnings": res["warnings"], "error": None})
        except Exception as exc:  # keep going, record the failure
            failed += 1
            log_lines.append(f"[{idx:02d}] FAILED  | {label} | Error={exc}")
            results.append({"index": idx, "case_id": label, "status": "FAILED",
                            "inp_count": 0, "n_layers": 0, "warnings": [], "error": str(exc)})

    log_lines.append(f"=== SUMMARY: Total={len(cases)}, Succeeded={ok}, Failed={failed} ===")
    (batch_dir / "generation_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return {
        "total": len(cases),
        "succeeded": ok,
        "failed": failed,
        "output_dir": str(batch_dir),
        "subdir": BATCH_DIRNAME,
        "log_text": "\n".join(log_lines),
        "results": results,
        "download_zip_url": f"/api/v2/download-zip?subdir={BATCH_DIRNAME}",
    }


def default_batch_cases() -> List[Dict[str, Any]]:
    """Reference starting points (editable in the UI)."""
    return [
        {"case_id": "Din2-Dout4_TiN", "d_in": 2.0, "d_out": 4.0, "r_max": 40.0, "dh": 0.05,
         "layer_materials": ["TiN"] * 5, "substrate_material": "Si", "scheme": "integral"},
        {"case_id": "Din3-Dout5_TiN", "d_in": 3.0, "d_out": 5.0, "r_max": 40.0, "dh": 0.05,
         "layer_materials": ["TiN"] * 5, "substrate_material": "Si", "scheme": "integral"},
        {"case_id": "Din2-Dout4_TiN-Cu", "d_in": 2.0, "d_out": 4.0, "r_max": 40.0, "dh": 0.05,
         "layer_materials": ["TiN", "TiN", "Cu", "Cu", "Cu"], "substrate_material": "Si",
         "scheme": "integral"},
    ]
