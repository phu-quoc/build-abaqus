"""Parse generated .inut and .inp files into structured geometry/load data for Web preview."""

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

_RING_RE = re.compile(r"elset_ring(\d+)", re.IGNORECASE)
_LAYER_RE = re.compile(r"elset_layer(\d+)", re.IGNORECASE)
_DSLOAD_RE = re.compile(
    r"surf-(in|out)-(\d+)\s*,\s*P\s*,\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)",
    re.IGNORECASE,
)


def parse_inp(inp_path: Path) -> Dict[str, Any]:
    """Extract include filename, per-layer sections, materials, removed rings, and loads from .inp."""
    lines = Path(inp_path).read_text(encoding="utf-8", errors="ignore").splitlines()
    include_file: Optional[str] = None
    layers_map: Dict[int, str] = {}
    substrate_mat: Optional[str] = None
    materials: Dict[str, Dict[str, float]] = {}
    removed_rings: Set[int] = set()
    loads: List[Dict[str, Any]] = []

    section = ""
    current_mat: Optional[str] = None
    expect_elastic = False

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("**"):
            continue
        low = line.lower()

        if low.startswith("*include"):
            m = re.search(r"input\s*=\s*([^\s,]+)", line, re.IGNORECASE)
            if m:
                include_file = m.group(1).strip()
            continue

        if low.startswith("*solid section"):
            m_el = re.search(r"elset\s*=\s*([^\s,]+)", line, re.IGNORECASE)
            m_mt = re.search(r"material\s*=\s*([^\s,]+)", line, re.IGNORECASE)
            if m_el and m_mt:
                elset = m_el.group(1).strip()
                mat = m_mt.group(1).strip()
                ml = _LAYER_RE.fullmatch(elset)
                if ml:
                    layers_map[int(ml.group(1))] = mat
                elif elset.lower() in ("elset_substrate", "elset_sub"):
                    substrate_mat = mat
            section = ""
            continue

        if low.startswith("*material"):
            m = re.search(r"name\s*=\s*([^\s,]+)", line, re.IGNORECASE)
            current_mat = m.group(1).strip() if m else None
            expect_elastic = False
            section = "material"
            continue

        if low.startswith("*elastic"):
            expect_elastic = True
            continue

        if low.startswith("*model change") and "remove" in low:
            section = "remove"
            continue

        if low.startswith("*dsload"):
            section = "dsload"
            continue

        if low.startswith("*"):
            section = ""
            expect_elastic = False
            continue

        if expect_elastic and current_mat:
            parts = [p.strip() for p in line.split(",") if p.strip()]
            if len(parts) >= 2:
                e_mpa = float(parts[0])
                nu = float(parts[1])
                materials[current_mat] = {
                    "E_MPa": e_mpa,
                    "E_GPa": round(e_mpa / 1000.0, 3),
                    "nu": nu,
                }
            expect_elastic = False
            continue

        if section == "remove":
            for m in _RING_RE.finditer(line):
                removed_rings.add(int(m.group(1)))
            continue

        if section == "dsload":
            m = _DSLOAD_RE.search(line)
            if m:
                loads.append(
                    {
                        "side": m.group(1).lower(),
                        "layer": int(m.group(2)),
                        "pressure": float(m.group(3)),
                    }
                )

    def _display_name(mat_id: str) -> str:
        return mat_id[4:] if mat_id.startswith("mtl_") else mat_id

    layers = [
        {"index": idx, "material_id": mat_id, "material": _display_name(mat_id)}
        for idx, mat_id in sorted(layers_map.items())
    ]
    mat_list = [
        {"id": mid, "name": _display_name(mid), **vals}
        for mid, vals in sorted(materials.items(), key=lambda kv: kv[0].lower())
    ]

    return {
        "inp_file": Path(inp_path).name,
        "include_file": include_file,
        "layers": layers,
        "substrate_material_id": substrate_mat,
        "substrate_material": _display_name(substrate_mat) if substrate_mat else "Si",
        "materials": mat_list,
        "removed_rings": sorted(removed_rings),
        "loads": loads,
    }


def parse_inut(inut_path: Path) -> Dict[str, Any]:
    """Extract node/element counts and actual geometry dimensions from a .inut mesh file."""
    node_count = 0
    element_count = 0
    z_values: Set[float] = set()
    r_max = 0.0
    # Track radial distance of nodes on the top z-plane and elements of layer 1 (79083..79852)
    node_r_by_z: Dict[float, Dict[int, float]] = {}
    layer1_elems: Dict[int, List[int]] = {}
    ring01_eids: List[int] = []

    section = ""
    with Path(inut_path).open("r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            low = line.lower()
            if low.startswith("*node"):
                section = "node"
                continue
            if low.startswith("*element"):
                section = "element"
                continue
            if low.startswith("*elset") and "elset=elset_ring01" in low and "generate" not in low:
                section = "ring01"
                continue
            if low.startswith("*"):
                section = ""
                continue

            if section == "node":
                parts = line.split(",")
                if len(parts) >= 4:
                    nid = int(parts[0])
                    x = float(parts[1])
                    y = float(parts[2])
                    z = float(parts[3])
                    r = math.hypot(x, y)
                    node_count += 1
                    if r > r_max:
                        r_max = r
                    zr = round(z, 6)
                    z_values.add(zr)
                    # Keep only the highest z plane seen so far to save memory
                    if not node_r_by_z or zr >= max(node_r_by_z):
                        if node_r_by_z and zr > max(node_r_by_z):
                            node_r_by_z.clear()
                        node_r_by_z.setdefault(zr, {})[nid] = r
            elif section == "element":
                element_count += 1
                parts = line.split(",")
                eid = int(parts[0])
                if 79083 <= eid <= 79852:
                    layer1_elems[eid] = [int(p) for p in parts[1:9]]
            elif section == "ring01":
                ring01_eids.extend(int(t) for t in re.findall(r"\d+", line))

    sorted_z = sorted(z_values)
    z_bot = sorted_z[0] if sorted_z else -30.0
    z_top = sorted_z[-1] if sorted_z else 5.0
    dh = round(sorted_z[-1] - sorted_z[-2], 6) if len(sorted_z) >= 2 else 0.05

    top_nodes = node_r_by_z.get(z_top, {})
    ring_radii: List[float] = []
    for eid in ring01_eids:
        for nid in layer1_elems.get(eid, ()):
            if nid in top_nodes:
                ring_radii.append(top_nodes[nid])

    r_in = round(min(ring_radii), 6) if ring_radii else 1.0
    r_out = round(max(ring_radii), 6) if ring_radii else 2.0

    return {
        "inut_file": Path(inut_path).name,
        "node_count": node_count,
        "element_count": element_count,
        "r_in": r_in,
        "r_out": r_out,
        "d_in": round(r_in * 2.0, 6),
        "d_out": round(r_out * 2.0, 6),
        "r_max": round(r_max, 6),
        "z_top": z_top,
        "z_bot": z_bot,
        "dh": dh,
    }


def parse_preview_data(inut_path: Path, inp_path: Path) -> Dict[str, Any]:
    """Combine parsed .inut geometry and .inp step/material data for rendering."""
    inp_data = parse_inp(inp_path)
    inut_data = parse_inut(inut_path)
    n_layers = len(inp_data["layers"])
    t_film = round(n_layers * inut_data["dh"], 6)
    return {
        "geometry": {**inut_data, "n_layers": n_layers, "t_film": t_film},
        **inp_data,
    }
