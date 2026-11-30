"""Material library: reference values, editable, always sorted A->Z by name.

Seed values are *typical bulk handbook values* meant as starting points. Thin-film
moduli usually differ from bulk; edit ``configs/materials.json`` (or pass
``material_overrides`` in a config) with measured values for real studies.
"""

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_LIBRARY_PATH = Path(__file__).resolve().parent.parent / "configs" / "materials.json"

# name: (E in GPa, nu, note)
_SEED = {
    "Ag": (83.0, 0.37, "typical bulk value"),
    "Al": (70.0, 0.35, "typical bulk value"),
    "Al2O3": (370.0, 0.22, "typical bulk value"),
    "Au": (79.0, 0.44, "typical bulk value"),
    "Cr": (279.0, 0.21, "typical bulk value"),
    "Cu": (120.0, 0.34, "typical bulk value"),
    "Mo": (329.0, 0.31, "typical bulk value"),
    "Ni": (200.0, 0.31, "typical bulk value"),
    "Pt": (168.0, 0.38, "typical bulk value"),
    "Si": (165.0, 0.22, "project config (abaqus_ring_core_fea_configuration.md)"),
    "Si3N4": (250.0, 0.23, "typical LPCVD film value"),
    "SiO2": (72.0, 0.17, "typical fused silica"),
    "Ta": (186.0, 0.34, "typical bulk value"),
    "Ti": (116.0, 0.32, "typical bulk value"),
    "TiN": (550.0, 0.20, "project config (abaqus_ring_core_fea_configuration.md)"),
    "W": (411.0, 0.28, "typical bulk value"),
}


@dataclass
class Material:
    name: str
    e_gpa: float
    nu: float
    model: str = "isotropic"  # isotropic | anisotropic | plastic (last two: reserved)
    source: str = "user"

    @property
    def e_mpa(self) -> float:
        return self.e_gpa * 1000.0

    def validate(self) -> None:
        if not self.name or any(c in self.name for c in " ,\t"):
            raise ValueError(f"Invalid material name: {self.name!r}")
        if self.e_gpa <= 0:
            raise ValueError(f"{self.name}: E must be positive.")
        if not (0.0 <= self.nu < 0.5):
            raise ValueError(f"{self.name}: nu must be in [0, 0.5).")


def _sorted(lib: Dict[str, Material]) -> Dict[str, Material]:
    return {k: lib[k] for k in sorted(lib, key=lambda s: s.lower())}


def seed_library() -> Dict[str, Material]:
    return _sorted(
        {n: Material(n, e, nu, source=src) for n, (e, nu, src) in _SEED.items()}
    )


def load_library(path: Optional[Path] = None) -> Dict[str, Material]:
    path = Path(path) if path else DEFAULT_LIBRARY_PATH
    if not path.exists():
        return seed_library()
    data = json.loads(path.read_text(encoding="utf-8"))
    lib: Dict[str, Material] = {}
    for item in data.get("materials", []):
        m = Material(
            name=item["name"],
            e_gpa=float(item["E_GPa"]),
            nu=float(item["nu"]),
            model=item.get("model", "isotropic"),
            source=item.get("source", "user"),
        )
        m.validate()
        lib[m.name] = m
    return _sorted(lib)


def save_library(lib: Dict[str, Material], path: Optional[Path] = None) -> Path:
    path = Path(path) if path else DEFAULT_LIBRARY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    items = [
        {"name": m.name, "E_GPa": m.e_gpa, "nu": m.nu, "model": m.model, "source": m.source}
        for m in _sorted(lib).values()
    ]
    path.write_text(
        json.dumps({"materials": items}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path


def add_material(lib: Dict[str, Material], mat: Material) -> Dict[str, Material]:
    """Add or replace a material; returns a new library sorted A->Z."""
    mat.validate()
    new = dict(lib)
    new[mat.name] = mat
    return _sorted(new)


def import_csv(lib: Dict[str, Material], csv_path: Path) -> Dict[str, Material]:
    """CSV columns: name,E_GPa,nu[,source]. Existing names are overwritten."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lib = add_material(
                lib,
                Material(
                    row["name"].strip(),
                    float(row["E_GPa"]),
                    float(row["nu"]),
                    source=(row.get("source") or f"csv:{Path(csv_path).name}"),
                ),
            )
    return lib


def names(lib: Dict[str, Material]) -> List[str]:
    return list(_sorted(lib).keys())
