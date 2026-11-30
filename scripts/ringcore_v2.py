#!/usr/bin/env python3
"""v2 workflow CLI (Mode A, multi-layer).

  generate : write .inut + ring*_A*.inp for one multi-layer case
  run      : run the generated jobs with Abaqus (Windows) or --dry-run
  post     : trim .dat files (hard-coded lines, see docs/IMPROVEMENTS.md) and extract data
  materials: list / add / import into the material library (sorted A->Z)
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from abaqus_tool import materials as M
from abaqus_tool.models import RingCoreConfig
from abaqus_tool.postprocess import (
    DEFAULT_END_LINE, DEFAULT_START_LINE, extract_axis_profile, extract_strain_totals,
    parse_numeric_rows, trim_dat_dir,
)
from abaqus_tool.postprocess.extract import first_value_per_file, write_profile
from abaqus_tool.postprocess.strain import write_strain_file
from abaqus_tool.runner import collect_inp, run_jobs, write_run_scripts
from abaqus_tool.series import generate_series


def cmd_generate(a) -> int:
    d_out = a.dout if a.dout else a.din + 2.0
    cfg = RingCoreConfig(
        case_id=a.case_id, d_in=a.din, d_out=d_out, t_film=a.t_film, dh=a.dh,
        layer_materials=[m for m in a.layers.split(";") if m] if a.layers else [],
        substrate_material=a.substrate, include_filename=f"data_{a.case_id}.inut",
    )
    if a.override:
        for item in a.override:
            name, e, nu = item.split(":")
            cfg.material_overrides[name] = [float(e), float(nu)]
    errors, warnings = cfg.validate()
    for w in warnings:
        print(f"[warn] {w}")
    if errors:
        print("[error] " + "; ".join(errors))
        return 1
    out = Path(a.out_dir)
    files = generate_series(cfg, out, scheme=a.scheme, library=M.load_library(a.library))
    bat, sh = write_run_scripts(out, files)
    print(f"Generated {len(files)} .inp ({cfg.n_film_layers} layers) + {cfg.include_filename} in {out}")
    print(f"Run scripts: {bat.name}, {sh.name}")
    return 0


def cmd_run(a) -> int:
    d = Path(a.dir)
    files = collect_inp(d, a.pattern)
    if not files:
        print(f"No files match {a.pattern} in {d}")
        return 1
    for job, status in run_jobs(d, files, a.abaqus, a.dry_run, not a.no_skip):
        print(f"{job}: {status}")
    return 0


def cmd_post(a) -> int:
    d = Path(a.dir)
    if not a.no_trim:
        out = trim_dat_dir(d, a.start_line, a.end_line, out_dir=Path(a.out_dir) if a.out_dir else None)
        print(f"Trimmed {len(out)} .dat file(s) to lines {a.start_line}-{a.end_line}")
    src = Path(a.out_dir) if a.out_dir else d
    if a.strain:
        write_strain_file(src / "StrainEXP1.txt", extract_strain_totals(src))
        print("Wrote StrainEXP1.txt")
    if a.profile:
        for p in sorted(src.glob("*.dat")):
            rows = parse_numeric_rows(p.read_text(errors="ignore").splitlines())
            write_profile(src / f"{p.stem}_profile_{a.axis}.txt", extract_axis_profile(rows, a.axis))
        print("Wrote profile files")
    return 0


def cmd_materials(a) -> int:
    lib = M.load_library(a.library)
    if a.csv:
        lib = M.import_csv(lib, Path(a.csv))
    if a.add:
        name, e, nu = a.add
        lib = M.add_material(lib, M.Material(name, float(e), float(nu)))
    if a.csv or a.add:
        print(f"Saved {M.save_library(lib, a.library)}")
    for m in lib.values():
        print(f"{m.name:8s} E={m.e_gpa:8.1f} GPa  nu={m.nu:.2f}  ({m.source})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate")
    g.add_argument("--case-id", default="Din2-Dout4")
    g.add_argument("--din", type=float, default=2.0)
    g.add_argument("--dout", type=float, default=0.0, help="default Din + 2")
    g.add_argument("--t-film", type=float, default=0.25, help="um (0.1-1.0)")
    g.add_argument("--dh", type=float, default=0.05)
    g.add_argument("--layers", default="", help="film materials top->bottom, ';'-separated (e.g. 'TiN;TiN;Cu')")
    g.add_argument("--substrate", default="Si")
    g.add_argument("--override", nargs="*", help="NAME:E_MPa:nu overrides")
    g.add_argument("--scheme", choices=["integral", "incremental"], default="integral")
    g.add_argument("--out-dir", default="output")
    g.add_argument("--library", default=None)
    g.set_defaults(fn=cmd_generate)

    r = sub.add_parser("run")
    r.add_argument("--dir", default="output")
    r.add_argument("--pattern", default="ring*_A*.inp")
    r.add_argument("--abaqus", default="abaqus")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--no-skip", action="store_true")
    r.set_defaults(fn=cmd_run)

    p = sub.add_parser("post")
    p.add_argument("--dir", default="output")
    p.add_argument("--out-dir", default=None, help="write trimmed copies here instead of in place")
    p.add_argument("--start-line", type=int, default=DEFAULT_START_LINE)
    p.add_argument("--end-line", type=int, default=DEFAULT_END_LINE)
    p.add_argument("--no-trim", action="store_true")
    p.add_argument("--strain", action="store_true", help="extract ELSET_GAGE080 TOTAL strains")
    p.add_argument("--profile", action="store_true", help="extract sorted (x,y,U) profile per file")
    p.add_argument("--axis", choices=["x", "y"], default="x")
    p.set_defaults(fn=cmd_post)

    m = sub.add_parser("materials")
    m.add_argument("--library", default=None)
    m.add_argument("--csv", help="import name,E_GPa,nu[,source]")
    m.add_argument("--add", nargs=3, metavar=("NAME", "E_GPa", "NU"))
    m.set_defaults(fn=cmd_materials)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
