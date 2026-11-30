"""Trim large Abaqus .dat files to the node-print table.

KNOWN LIMITATION / TO IMPROVE (see docs/IMPROVEMENTS.md): the table is located by
*hard-coded line numbers* (default 132..152, 1-based inclusive, as in the legacy
script ``Delete_data_in_dat_file_keep_from_line_to_line.py``). This breaks if the
number of printed nodes, steps or the Abaqus header changes. A keyword-based
cut (``THE FOLLOWING TABLE IS PRINTED FOR NODES BELONGING TO NODE SET ...``)
should replace it.
"""

from pathlib import Path
from typing import List, Optional

DEFAULT_START_LINE = 132
DEFAULT_END_LINE = 152


def trim_dat_file(
    path: Path,
    start_line: int = DEFAULT_START_LINE,
    end_line: int = DEFAULT_END_LINE,
    out_path: Optional[Path] = None,
) -> int:
    """Keep lines start_line..end_line (1-based, inclusive). Returns lines kept."""
    if start_line < 1 or end_line < start_line:
        raise ValueError("Require 1 <= start_line <= end_line.")
    path = Path(path)
    lines = path.read_text(errors="ignore").splitlines(keepends=True)
    if len(lines) < end_line:
        raise ValueError(
            f"{path.name}: only {len(lines)} lines, cannot keep lines {start_line}-{end_line}."
        )
    kept = lines[start_line - 1 : end_line]
    Path(out_path or path).write_text("".join(kept))
    return len(kept)


def trim_dat_dir(
    directory: Path,
    start_line: int = DEFAULT_START_LINE,
    end_line: int = DEFAULT_END_LINE,
    pattern: str = "*.dat",
    out_dir: Optional[Path] = None,
) -> List[Path]:
    """Trim every .dat in directory (in place unless out_dir is given)."""
    out: List[Path] = []
    for p in sorted(Path(directory).glob(pattern)):
        target = (Path(out_dir) / p.name) if out_dir else p
        if out_dir:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
        trim_dat_file(p, start_line, end_line, target)
        out.append(target)
    return out
