from pathlib import Path
from typing import Any, Dict, List, Tuple

from .mesher import MeshData
from .models import RingCoreConfig, ValidationReport


def compute_mesh_jacobian_stats(mesh: MeshData) -> Tuple[float, float, int]:
    """
    Compute 3D C3D8R Jacobian determinant stats (min_J, max_J, negative_count)
    across all 88,550 elements using 2D base quads and vertical layer thicknesses.
    """
    nid_to_xy = {
        nid: xy for nid, xy in zip(mesh.c0_nids, mesh.xy_coords)
    }

    j2d_list: List[float] = []
    for row in mesh.c0_elems:
        _, n1, n2, n3, n4, _, _, _, _ = row
        x1, y1 = nid_to_xy[n1]
        x2, y2 = nid_to_xy[n2]
        x3, y3 = nid_to_xy[n3]
        x4, y4 = nid_to_xy[n4]
        x_xi = (-x1 + x2 + x3 - x4) * 0.25
        x_eta = (-x1 - x2 + x3 + x4) * 0.25
        y_xi = (-y1 + y2 + y3 - y4) * 0.25
        y_eta = (-y1 - y2 + y3 + y4) * 0.25
        j2d = x_xi * y_eta - x_eta * y_xi
        j2d_list.append(j2d)

    # Layer thickness factors |dz| / 2 across all 115 Z intervals
    z = mesh.z_coords
    dz_half_list: List[float] = []
    # Upper 100 layers: z[0] -> z[1] .. z[99] -> z[100]
    for k in range(100):
        dz_half_list.append((z[k + 1] - z[k]) * 0.5)
    # Lower 15 layers: z[0] -> z[101], z[101] -> z[102] .. z[114] -> z[115]
    dz_half_list.append((z[0] - z[101]) * 0.5)
    for k in range(101, 115):
        dz_half_list.append((z[k] - z[k + 1]) * 0.5)

    neg_2d = sum(1 for j in j2d_list if j <= 0.0)
    neg_dz = sum(1 for dz in dz_half_list if dz <= 0.0)

    if neg_2d > 0 or neg_dz > 0:
        neg_total = sum(
            1 for dz in dz_half_list for j in j2d_list if (j * dz) <= 0.0
        )
    else:
        neg_total = 0

    min_j = min(j2d_list) * min(dz_half_list)
    max_j = max(j2d_list) * max(dz_half_list)
    return min_j, max_j, neg_total


def validate_mesh_and_config(
    config: RingCoreConfig, mesh: MeshData
) -> ValidationReport:
    errors, warnings = config.validate()
    min_j, _, neg_count = compute_mesh_jacobian_stats(mesh)
    if neg_count > 0 or min_j <= 0.0:
        errors.append(
            f"Mesh contains {neg_count} elements with non-positive Jacobian (min_J={min_j:.6e})."
        )

    return ValidationReport(
        is_valid=(len(errors) == 0),
        node_count=mesh.node_count,
        element_count=mesh.element_count,
        min_jacobian=min_j,
        errors=errors,
        warnings=warnings,
    )


def compare_with_reference_files(
    gen_inut: Path,
    ref_inut: Path,
    gen_inp: Path,
    ref_inp: Path,
) -> Dict[str, Any]:
    gen_inut_lines = gen_inut.read_text(encoding="utf-8").splitlines()
    ref_inut_lines = ref_inut.read_text(encoding="utf-8").splitlines()
    gen_inp_lines = gen_inp.read_text(encoding="utf-8").splitlines()
    ref_inp_lines = ref_inp.read_text(encoding="utf-8").splitlines()

    inut_first_diff = None
    if len(gen_inut_lines) != len(ref_inut_lines):
        inut_first_diff = f"Line count mismatch: {len(gen_inut_lines)} vs {len(ref_inut_lines)}"
    else:
        for idx, (a, b) in enumerate(zip(gen_inut_lines, ref_inut_lines), start=1):
            if a != b:
                inut_first_diff = f"Line {idx}: generated={a!r} != reference={b!r}"
                break

    inp_first_diff = None
    if len(gen_inp_lines) != len(ref_inp_lines):
        inp_first_diff = f"Line count mismatch: {len(gen_inp_lines)} vs {len(ref_inp_lines)}"
    else:
        for idx, (a, b) in enumerate(zip(gen_inp_lines, ref_inp_lines), start=1):
            if a != b:
                inp_first_diff = f"Line {idx}: generated={a!r} != reference={b!r}"
                break

    return {
        "inut_exact_match": (inut_first_diff is None),
        "inut_first_diff": inut_first_diff,
        "inut_line_count": len(gen_inut_lines),
        "inp_exact_match": (inp_first_diff is None),
        "inp_first_diff": inp_first_diff,
        "inp_line_count": len(gen_inp_lines),
    }
