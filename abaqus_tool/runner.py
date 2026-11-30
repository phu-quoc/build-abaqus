"""Batch execution of Abaqus jobs (Windows machines with Abaqus installed).

On machines without Abaqus (e.g. this Mac) use ``dry_run=True`` / the generated
run script. Jobs are ordered naturally: ring01_A01, ring02_A01, ring02_A02, ...
"""

import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple


def _natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.stem)]


def collect_inp(directory: Path, pattern: str = "ring*_A*.inp") -> List[Path]:
    return sorted(Path(directory).glob(pattern), key=_natural_key)


def write_run_scripts(directory: Path, files: List[Path]) -> Tuple[Path, Path]:
    directory = Path(directory)
    bat = directory / "run_inp.bat"
    sh = directory / "run_inp.sh"
    bat.write_bytes("".join(f"call abaqus job={f.stem} int\r\n" for f in files).encode("utf-8"))
    sh.write_text("#!/bin/sh\n" + "".join(f"abaqus job={f.stem} interactive\n" for f in files), encoding="utf-8")
    return bat, sh


def run_jobs(
    directory: Path,
    files: List[Path],
    abaqus_cmd: str = "abaqus",
    dry_run: bool = False,
    skip_existing: bool = True,
) -> List[Tuple[str, str]]:
    """Run jobs sequentially; returns [(job, status)] with status ok|skipped|failed|dry-run."""
    directory = Path(directory)
    if not dry_run and shutil.which(abaqus_cmd) is None:
        raise RuntimeError(
            f"'{abaqus_cmd}' not found in PATH. Run on a machine with Abaqus, or use --dry-run."
        )
    results: List[Tuple[str, str]] = []
    for f in files:
        job = f.stem
        if dry_run:
            results.append((job, "dry-run"))
            continue
        if skip_existing and (directory / f"{job}.dat").exists():
            results.append((job, "skipped"))
            continue
        rc = subprocess.run([abaqus_cmd, f"job={job}", "interactive"], cwd=directory).returncode
        results.append((job, "ok" if rc == 0 else "failed"))
    return results
