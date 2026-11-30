"""Set/surface definitions (footer of the .inut) for N film layers.

The reference mesh is a 2D template (770 elements) extruded in z into 100 layers.
Element id of layer index L (0 = bottom of the extruded stack) = FIRST_ELEM + 770*L + local.
The film layers are counted from the TOP (layer 1 = top, at z = z_top).
Footer for <= 15 layers is the reference text, untouched; layers 16..N and the
per-layer material sets are derived from the 15-layer patterns by shifting ids.
"""

import re
from typing import Dict, List, Tuple

from .models import LEGACY_MAX_LAYERS, RingCoreConfig

FIRST_ELEM = 2853
ELEMS_PER_LAYER = 770
STACK_LAYERS = 100
LAST_ELEM = FIRST_ELEM + ELEMS_PER_LAYER * STACK_LAYERS - 1  # 79852


def layer_range(k: int) -> Tuple[int, int]:
    """Element id range (first, last) of film layer k (1 = top)."""
    last = LAST_ELEM - (k - 1) * ELEMS_PER_LAYER
    return last - ELEMS_PER_LAYER + 1, last


def _find_section(lines: List[str], header: str) -> Tuple[int, int]:
    h = header.lower()
    for i, l in enumerate(lines):
        if l.lower() == h:
            j = i + 1
            while j < len(lines) and not lines[j].startswith("*"):
                j += 1
            return i, j
    raise KeyError(header)


def fmt_id_list(ids: List[int]) -> List[str]:
    return [",".join(f"{v:6d}" for v in ids[i : i + 16]) for i in range(0, len(ids), 16)]


def fmt_generate(a: int, b: int, c: int) -> str:
    return f"{a:6d},{b:7d},{c:7d}"


def parse_ids(data_lines: List[str]) -> List[int]:
    return [int(t) for l in data_lines for t in re.findall(r"-?\d+", l)]


def _shift_section(sec: List[str], shift: int, new_header: str) -> List[str]:
    header, data = sec[0], sec[1:]
    ids = parse_ids(data)
    if "generate" in header.lower():
        return [new_header, fmt_generate(ids[0] + shift, ids[1] + shift, ids[2])]
    return [new_header] + fmt_id_list([v + shift for v in ids])


def extend_footer(base: List[str], cfg: RingCoreConfig) -> List[str]:
    n = cfg.n_film_layers
    if not cfg.per_layer_mode:
        return list(base)
    out = list(base)

    # 1) ring / surface sets for layers beyond the reference 15
    templates = {
        "ring": "*Elset, elset=ELSET_RING01",
        "in": "*Elset, elset=_SURF-IN-01_S4, internal, generate",
        "out": "*Elset, elset=_SURF-OUT-01_S6, internal, generate",
    }
    secs: Dict[str, List[str]] = {}
    for key, header in templates.items():
        i, j = _find_section(base, header)
        secs[key] = base[i:j]
    extra_surfaces: List[str] = []
    for k in range(LEGACY_MAX_LAYERS + 1, n + 1):
        shift = -(k - 1) * ELEMS_PER_LAYER
        out += _shift_section(secs["ring"], shift, f"*Elset, elset=ELSET_RING{k:02d}")
        out += _shift_section(
            secs["in"], shift, f"*Elset, elset=_SURF-IN-{k:02d}_S4, internal, generate"
        )
        out += _shift_section(
            secs["out"], shift, f"*Elset, elset=_SURF-OUT-{k:02d}_S6, internal, generate"
        )
        extra_surfaces += [
            f"*Surface, type=ELEMENT, name=SURF-IN-{k:02d}",
            f"_SURF-IN-{k:02d}_S4, S4",
            f"*Surface, type=ELEMENT, name=SURF-OUT-{k:02d}",
            f"_SURF-OUT-{k:02d}_S6, S6",
        ]
    out += extra_surfaces

    # 2) one element set per film layer (top = 01) and the substrate set
    for k in range(1, n + 1):
        a, b = layer_range(k)
        out += [f"*Elset, elset=ELSET_LAYER{k:02d}, generate", fmt_generate(a, b, 1)]

    i, j = _find_section(base, "*Elset, elset=ELSET_SUB")
    sub = set(parse_ids(base[i + 1 : j]))
    for k in range(n + 1, LEGACY_MAX_LAYERS + 1):  # layers of 050/075 blocks not in the film
        a, b = layer_range(k)
        sub.update(range(a, b + 1))
    for k in range(LEGACY_MAX_LAYERS + 1, n + 1):  # film layers inside the reference substrate set
        a, b = layer_range(k)
        sub.difference_update(range(a, b + 1))
    out += ["*Elset, elset=ELSET_SUBSTRATE"] + fmt_id_list(sorted(sub))
    return out
