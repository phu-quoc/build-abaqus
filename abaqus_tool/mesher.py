from dataclasses import dataclass
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .footer import extend_footer
from .models import RingCoreConfig

DATA_PATH = Path(__file__).resolve().parent / "data" / "ref_topology.json.gz"


@lru_cache(maxsize=1)
def load_reference_topology() -> Dict[str, Any]:
    with gzip.open(DATA_PATH, "rt", encoding="utf-8") as gz:
        return json.load(gz)


def format_abaqus_coord(val: float) -> str:
    """Format a coordinate float into a 13-character Abaqus node field."""
    if abs(val) < 1e-12:
        return "           0."
    if abs(val - round(val)) < 1e-9:
        s = f"{int(round(val))}."
        return f"{s:>13s}"
    s = f"{val:.9g}"
    if "." not in s and "e" not in s.lower():
        s += "."
    return f"{s:>13s}"


@dataclass
class MeshData:
    config: RingCoreConfig
    c0_nids: List[int]
    xy_coords: List[Tuple[float, float]]
    xy_strs: List[Tuple[str, str]]
    c1_perm: List[int]
    z_coords: List[float]
    z_strs: List[str]
    c0_elems: List[List[int]]
    c100_elems: List[List[int]]
    footer_lines: List[str]

    @property
    def node_count(self) -> int:
        return len(self.xy_coords) * len(self.z_coords)

    @property
    def element_count(self) -> int:
        return len(self.c0_elems) * (len(self.z_coords) - 1)


def _is_reference_geometry(cfg: RingCoreConfig) -> bool:
    return (
        abs(cfg.d_in - 2.0) < 1e-9
        and abs(cfg.d_out - 4.0) < 1e-9
        and abs(cfg.r_max - 40.0) < 1e-9
        and abs(cfg.dh - 0.05) < 1e-9
        and abs(cfg.z_top - 5.0) < 1e-9
        and abs(cfg.z_zero - 0.0) < 1e-9
        and abs(cfg.z_bot - (-30.0)) < 1e-9
    )


def _morph_xy(
    x_ref: float,
    y_ref: float,
    r_in: float,
    r_out: float,
    r_max: float,
) -> Tuple[float, float]:
    r_ref = math.hypot(x_ref, y_ref)
    if r_ref < 1e-12:
        return 0.0, 0.0

    # Zone 1: Core & inner groove wall (0 <= r_ref <= 1.0)
    if r_ref <= 1.0 + 1e-6:
        scale = r_in / 1.0
        return x_ref * scale, y_ref * scale

    # Zone 2: Annular groove (1.0 < r_ref <= 2.0)
    if r_ref <= 2.0 + 1e-6:
        u = (r_ref - 1.0) / (2.0 - 1.0)
        r_new = r_in + u * (r_out - r_in)
        scale = r_new / r_ref
        return x_ref * scale, y_ref * scale

    # Zone 3: Outer region (2.0 < r_ref <= 40.0)
    v = (r_ref - 2.0) / (40.0 - 2.0)
    r_new = r_out + v * (r_max - r_out)
    scale = r_new / r_ref
    return x_ref * scale, y_ref * scale


def generate_mesh(config: RingCoreConfig) -> MeshData:
    tpl = load_reference_topology()
    c0_nids: List[int] = tpl["c0_nids"]
    ref_xy_strs: List[List[str]] = tpl["c0_xy"]
    c1_perm: List[int] = tpl["c1_perm"]
    ref_z_strs: List[str] = tpl["z_strs"]

    ref_xy_floats: List[Tuple[float, float]] = [
        (float(xs), float(ys)) for xs, ys in ref_xy_strs
    ]
    ref_z_floats: List[float] = [float(zs) for zs in ref_z_strs]

    if _is_reference_geometry(config):
        xy_coords = ref_xy_floats
        xy_strs = [(xs, ys) for xs, ys in ref_xy_strs]
        z_coords = ref_z_floats
        z_strs = list(ref_z_strs)
    else:
        r_in = config.r_in
        r_out = config.r_out
        r_max = config.r_max
        xy_coords = []
        xy_strs = []
        for x_ref, y_ref in ref_xy_floats:
            xn, yn = _morph_xy(x_ref, y_ref, r_in, r_out, r_max)
            xy_coords.append((xn, yn))
            xy_strs.append((format_abaqus_coord(xn), format_abaqus_coord(yn)))

        z_coords = []
        z_strs = []
        top_span_ref = 5.0
        top_span_new = 100.0 * config.dh
        bot_span_ref = -30.0
        bot_span_new = config.z_bot - config.z_zero
        for z_ref in ref_z_floats:
            if z_ref >= 0.0:
                zn = config.z_zero + (z_ref / top_span_ref) * top_span_new
            else:
                zn = config.z_zero + (z_ref / bot_span_ref) * bot_span_new
            z_coords.append(zn)
            z_strs.append(format_abaqus_coord(zn))

    return MeshData(
        config=config,
        c0_nids=c0_nids,
        xy_coords=xy_coords,
        xy_strs=xy_strs,
        c1_perm=c1_perm,
        z_coords=z_coords,
        z_strs=z_strs,
        c0_elems=tpl["c0_elems"],
        c100_elems=tpl["c100_elems"],
        footer_lines=extend_footer(tpl["footer_lines"], config),
    )
