"""Extract total element strains of ELSET_GAGE080 (legacy Filter_element_strain)."""

from pathlib import Path
from typing import List

SEARCH = "ASSEMBLY_PART-1-1_ELSET_GAGE080"


def extract_strain_totals(directory: Path, pattern: str = "*.dat", search: str = SEARCH) -> List[List[str]]:
    rows: List[List[str]] = []
    for p in sorted(Path(directory).glob(pattern)):
        found = False
        for line in p.read_text(errors="ignore").splitlines()[1:]:
            if search in line:
                found = True
            elif found and "TOTAL" in line and line.strip():
                rows.append(line.split()[1:])
                found = False
    return rows


def write_strain_file(path: Path, rows: List[List[str]]) -> None:
    Path(path).write_text("0 0 0\n" + "".join(" ".join(r) + "\n" for r in rows))
