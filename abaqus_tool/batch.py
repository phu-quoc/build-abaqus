import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .inp_writer import write_inp, write_inut
from .mesher import generate_mesh
from .models import RingCoreConfig
from .validator import validate_mesh_and_config

CSV_HEADERS = [
    "case_id",
    "job_name",
    "d_in",
    "d_out",
    "r_max",
    "t_film",
    "dh",
    "e_film",
    "nu_film",
    "e_subs",
    "nu_subs",
    "sim_mode",
    "active_groove_step",
    "loaded_layer",
    "load_pressure",
    "output_format",
]


def get_default_cs8_rows() -> List[Dict[str, Any]]:
    return [
        {
            "case_id": "Din2-Dout4",
            "job_name": "data",
            "d_in": 2.0,
            "d_out": 4.0,
            "r_max": 40.0,
            "t_film": 0.25,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.25,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
        {
            "case_id": "Din3-Dout5",
            "job_name": "data2",
            "d_in": 3.0,
            "d_out": 5.0,
            "r_max": 40.0,
            "t_film": 0.25,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.25,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
        {
            "case_id": "Din4-Dout6",
            "job_name": "Job-7",
            "d_in": 4.0,
            "d_out": 6.0,
            "r_max": 40.0,
            "t_film": 0.25,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.25,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
        {
            "case_id": "Din5-Dout7",
            "job_name": "data3",
            "d_in": 5.0,
            "d_out": 7.0,
            "r_max": 40.0,
            "t_film": 0.25,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.25,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
        {
            "case_id": "Din1-Dout3-Extrap",
            "job_name": "data_din1",
            "d_in": 1.0,
            "d_out": 3.0,
            "r_max": 40.0,
            "t_film": 0.25,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.20,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
        {
            "case_id": "Din2.5-Dout4.5-Extrap",
            "job_name": "data_din25",
            "d_in": 2.5,
            "d_out": 4.5,
            "r_max": 40.0,
            "t_film": 0.50,
            "dh": 0.05,
            "e_film": 550000.0,
            "nu_film": 0.20,
            "e_subs": 165000.0,
            "nu_subs": 0.22,
            "sim_mode": "mode_a_equibiaxial",
            "active_groove_step": 1,
            "loaded_layer": 1,
            "load_pressure": 1.0,
            "output_format": "split",
        },
    ]


def write_default_cs8_csv(csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    rows = get_default_cs8_rows()
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def run_batch_configs(
    configs: List[Dict[str, Any]], output_dir: Path
) -> Dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    log_lines: List[str] = [
        f"=== ABAQUS PARAMETRIC INP GENERATION LOG ({datetime.now().isoformat()}) ==="
    ]

    succeeded = 0
    failed = 0

    for idx, raw_row in enumerate(configs, start=1):
        case_label = str(raw_row.get("case_id", f"row_{idx}"))
        try:
            cfg = RingCoreConfig.from_dict(raw_row)
            inut_name = f"data_{cfg.case_id}.inut"
            if cfg.case_id == "Din2-Dout4" and raw_row.get("include_filename") == "data.inut":
                inut_name = "data.inut"
            else:
                cfg.include_filename = inut_name

            inp_name = f"RingCore_Din_{cfg.d_in}_{cfg.case_id}.inp"

            mesh = generate_mesh(cfg)
            report = validate_mesh_and_config(cfg, mesh)
            if not report.is_valid:
                raise ValueError("; ".join(report.errors))

            inut_path = output_dir / inut_name
            inp_path = output_dir / inp_name

            if cfg.output_format in ("split", "both"):
                write_inut(mesh, inut_path)
                write_inp(cfg, inp_path, mesh=None)
            elif cfg.output_format == "merged":
                write_inp(cfg, inp_path, mesh=mesh)

            succeeded += 1
            warn_str = f" | WARNINGS: {'; '.join(report.warnings)}" if report.warnings else ""
            log_line = (
                f"[{idx:02d}] SUCCESS | Case={cfg.case_id} | Din={cfg.d_in} | Dout={cfg.d_out} | "
                f"Nodes={report.node_count} | Elements={report.element_count} | "
                f"MinJacobian={report.min_jacobian:.6e} | INP={inp_name} | INUT={inut_name}{warn_str}"
            )
            log_lines.append(log_line)
            results.append(
                {
                    "index": idx,
                    "case_id": cfg.case_id,
                    "status": "SUCCESS",
                    "inp_file": inp_name,
                    "inut_file": inut_name if cfg.output_format != "merged" else None,
                    "node_count": report.node_count,
                    "element_count": report.element_count,
                    "min_jacobian": report.min_jacobian,
                    "warnings": report.warnings,
                    "errors": [],
                }
            )
        except Exception as exc:
            failed += 1
            log_line = f"[{idx:02d}] FAILED  | Case={case_label} | Error={exc}"
            log_lines.append(log_line)
            results.append(
                {
                    "index": idx,
                    "case_id": case_label,
                    "status": "FAILED",
                    "inp_file": None,
                    "inut_file": None,
                    "node_count": 0,
                    "element_count": 0,
                    "min_jacobian": 0.0,
                    "warnings": [],
                    "errors": [str(exc)],
                }
            )

    log_lines.append(
        f"=== SUMMARY: Total={len(configs)}, Succeeded={succeeded}, Failed={failed} ==="
    )
    log_path = output_dir / "generation_log.txt"
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    return {
        "total": len(configs),
        "succeeded": succeeded,
        "failed": failed,
        "log_file": str(log_path),
        "log_text": "\n".join(log_lines),
        "results": results,
    }


def run_batch_csv(csv_path: Path, output_dir: Path) -> Dict[str, Any]:
    with csv_path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return run_batch_configs(rows, output_dir)
