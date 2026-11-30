#!/usr/bin/env python3
"""
CLI & Web Entry Point for Pure-Python Abaqus Parametric Ring-Core .inp/.inut Generator.
"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from abaqus_tool.batch import run_batch_csv, write_default_cs8_csv
from abaqus_tool.inp_writer import write_inp, write_inut
from abaqus_tool.mesher import generate_mesh
from abaqus_tool.models import RingCoreConfig
from abaqus_tool.validator import compare_with_reference_files, validate_mesh_and_config
from abaqus_tool.web_server import run_web_server


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pure-Python Abaqus Parametric Ring-Core .inp / .inut Generator Tool"
    )
    parser.add_argument("--web", action="store_true", help="Launch Web GUI (with AI Vision Image-to-Parameters)")
    parser.add_argument("--host", default="127.0.0.1", help="Web server host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Web server port (default: 8000)")
    parser.add_argument("--batch", type=str, help="Path to batch CSV file (e.g. configs/cs8_batch_inputs.csv)")
    parser.add_argument("--out-dir", type=str, default="output", help="Output directory for generated files")
    parser.add_argument("--verify-test", action="store_true", help="Generate and verify 100%% exact match against data_test.inut and ring01_test.inp")

    # Single config CLI parameters
    parser.add_argument("--case-id", type=str, default="Din2-Dout4")
    parser.add_argument("--job-name", type=str, default="data")
    parser.add_argument("--din", type=float, default=2.0)
    parser.add_argument("--dout", type=float, default=4.0)
    parser.add_argument("--rmax", type=float, default=40.0)
    parser.add_argument("--t-film", type=float, default=0.25)
    parser.add_argument("--dh", type=float, default=0.05)
    parser.add_argument("--e-film", type=float, default=550000.0)
    parser.add_argument("--nu-film", type=float, default=0.25)
    parser.add_argument("--e-subs", type=float, default=165000.0)
    parser.add_argument("--nu-subs", type=float, default=0.22)
    parser.add_argument("--mode", type=str, default="mode_a_equibiaxial")
    parser.add_argument("--step", type=int, default=1, help="Active groove removal step i (1..15)")
    parser.add_argument("--layer", type=int, default=1, help="Loaded groove layer j (1..i)")
    parser.add_argument("--pressure", type=float, default=1.0)
    parser.add_argument("--format", type=str, default="split", choices=["split", "merged", "both"])

    args = parser.parse_args()

    if args.web:
        run_web_server(host=args.host, port=args.port)
        return 0

    out_dir = Path(args.out_dir)

    if args.verify_test:
        cfg = RingCoreConfig()
        mesh = generate_mesh(cfg)
        report = validate_mesh_and_config(cfg, mesh)
        out_inut = out_dir / "data.inut"
        out_inp = out_dir / "ring01.inp"
        write_inut(mesh, out_inut)
        write_inp(cfg, out_inp)

        root = Path(__file__).resolve().parent.parent
        cmp_res = compare_with_reference_files(
            gen_inut=out_inut,
            ref_inut=root / "data" / "samples" / "data_test.inut",
            gen_inp=out_inp,
            ref_inp=root / "data" / "samples" / "ring01_test.inp",
        )
        print(f"[Verification] Nodes={report.node_count}, Elements={report.element_count}, MinJacobian={report.min_jacobian:.6e}")
        print(f"[Verification] data.inut exact match ({cmp_res['inut_line_count']} lines): {cmp_res['inut_exact_match']}")
        print(f"[Verification] ring01.inp exact match ({cmp_res['inp_line_count']} lines): {cmp_res['inp_exact_match']}")
        if not (cmp_res["inut_exact_match"] and cmp_res["inp_exact_match"]):
            print("Mismatch details:", cmp_res)
            return 1
        return 0

    if args.batch:
        csv_path = Path(args.batch)
        if not csv_path.exists():
            print(f"Creating default batch CSV at {csv_path}...")
            write_default_cs8_csv(csv_path)
        summary = run_batch_csv(csv_path, out_dir)
        print(summary["log_text"])
        return 0 if summary["failed"] == 0 else 1

    # Single model generation
    include_name = "data.inut" if args.case_id == "Din2-Dout4" else f"data_{args.case_id}.inut"
    cfg = RingCoreConfig(
        case_id=args.case_id,
        job_name=args.job_name,
        d_in=args.din,
        d_out=args.dout,
        r_max=args.rmax,
        t_film=args.t_film,
        dh=args.dh,
        e_film=args.e_film,
        nu_film=args.nu_film,
        e_subs=args.e_subs,
        nu_subs=args.nu_subs,
        sim_mode=args.mode,
        active_groove_step=args.step,
        loaded_layer=args.layer,
        load_pressure=args.pressure,
        include_filename=include_name,
        output_format=args.format,
    )
    mesh = generate_mesh(cfg)
    report = validate_mesh_and_config(cfg, mesh)
    if not report.is_valid:
        print("Configuration/Mesh errors:", "; ".join(report.errors), file=sys.stderr)
        return 1

    inp_path = out_dir / f"RingCore_Din_{cfg.d_in}_{cfg.case_id}.inp"
    inut_path = out_dir / include_name

    if cfg.output_format in ("split", "both"):
        write_inut(mesh, inut_path)
        write_inp(cfg, inp_path, mesh=None)
        print(f"[OK] Generated {inp_path} and {inut_path}")
    else:
        write_inp(cfg, inp_path, mesh=mesh)
        print(f"[OK] Generated merged {inp_path}")

    print(
        f"     Nodes={report.node_count:,} | Elements={report.element_count:,} | MinJacobian={report.min_jacobian:.6e}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
