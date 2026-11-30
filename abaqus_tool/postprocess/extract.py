"""Extract core-surface node data from a trimmed .dat table.

Assumed row layout from ``*NODE PRINT ... U1,COORD`` (or U2): ``node U x y z``.
We drop z, keep (x, y, U) and sort ascending along the path axis.
"""

from pathlib import Path
from typing import List, Sequence


def parse_numeric_rows(lines: Sequence[str]) -> List[List[float]]:
    rows: List[List[float]] = []
    for line in lines:
        toks = line.split()
        if not toks:
            continue
        try:
            rows.append([float(t) for t in toks])
        except ValueError:
            continue  # header / text line
    return rows


def extract_axis_profile(
    rows: Sequence[Sequence[float]],
    axis: str = "x",
    col_u: int = 1,
    col_x: int = 2,
    col_y: int = 3,
) -> List[List[float]]:
    """Return [[x, y, U], ...] (z removed) sorted ascending by x (axis='x') or y."""
    if axis not in ("x", "y"):
        raise ValueError("axis must be 'x' or 'y'")
    need = max(col_u, col_x, col_y) + 1
    pts = [[r[col_x], r[col_y], r[col_u]] for r in rows if len(r) >= need]
    key = 0 if axis == "x" else 1
    return sorted(pts, key=lambda p: p[key])


def write_profile(path: Path, profile: Sequence[Sequence[float]]) -> None:
    Path(path).write_text("".join(" ".join(f"{v:.7e}" for v in p) + "\n" for p in profile))


def first_value_per_file(directory: Path, pattern: str = "*.dat", row: int = 1, col: int = 2) -> List[float]:
    """Legacy Filter_Point: value at (row, col) (1-based) of every trimmed .dat, in name order."""
    vals: List[float] = []
    for p in sorted(Path(directory).glob(pattern)):
        rows = parse_numeric_rows(p.read_text(errors="ignore").splitlines())
        vals.append(rows[row - 1][col - 1])
    return vals
