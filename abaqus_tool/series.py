"""Generate the full set of Mode A input files for one multi-layer configuration.

Naming follows the legacy scripts:
  incremental : ring{NN}.inp          groove removed down to layer NN, load on layer 1
  integral    : ring{NN}_A{jj}.inp    groove removed to layer NN, load on layer jj (jj <= NN)
Job name = file stem (``abaqus job=<stem> int``).
"""

from dataclasses import replace
from pathlib import Path
from typing import List, Optional, Tuple

from .inp_writer import write_inp, write_inut
from .mesher import generate_mesh
from .models import RingCoreConfig
from .validator import validate_mesh_and_config


def series_plan(n_layers: int, scheme: str = "integral", prefix: str = "ring") -> List[Tuple[str, int, int]]:
    """(file_stem, active_groove_step NN, loaded_layer jj) for every file."""
    if scheme not in ("integral", "incremental"):
        raise ValueError("scheme must be 'integral' or 'incremental'")
    plan = []
    for nn in range(1, n_layers + 1):
        if scheme == "incremental":
            plan.append((f"{prefix}{nn:02d}", nn, 1))
        else:
            for jj in range(1, nn + 1):
                plan.append((f"{prefix}{nn:02d}_A{jj:02d}", nn, jj))
    return plan


def generate_series(
    cfg: RingCoreConfig,
    out_dir: Path,
    scheme: str = "integral",
    prefix: str = "ring",
    library=None,
    write_mesh: bool = True,
) -> List[Path]:
    out_dir = Path(out_dir)
    mesh = generate_mesh(cfg)
    report = validate_mesh_and_config(cfg, mesh)
    if not report.is_valid:
        raise ValueError("; ".join(report.errors))
    if write_mesh:
        write_inut(mesh, out_dir / cfg.include_filename)
    paths: List[Path] = []
    for stem, nn, jj in series_plan(cfg.n_film_layers, scheme, prefix):
        c = replace(cfg, active_groove_step=nn, loaded_layer=jj, job_name=stem)
        path = out_dir / f"{stem}.inp"
        write_inp(c, path, mesh=mesh, library=library)
        paths.append(path)
    return paths
