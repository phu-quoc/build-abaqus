from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Tuple


LEGACY_MAX_LAYERS = 15  # layers with predefined sets in the reference mesh
MESH_MAX_LAYERS = 100  # mesh extrudes 100 layers of dh above z=0


@dataclass
class ValidationReport:
    is_valid: bool
    node_count: int = 0
    element_count: int = 0
    min_jacobian: float = 0.0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    exact_inut_match: bool = False
    exact_inp_match: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RingCoreConfig:
    case_id: str = "Din2-Dout4"
    job_name: str = "data"
    d_in: float = 2.0
    d_out: float = 4.0
    r_max: float = 40.0
    t_film: float = 0.25
    dh: float = 0.05
    z_top: float = 5.0
    z_zero: float = 0.0
    z_bot: float = -30.0
    e_film: float = 550000.0
    nu_film: float = 0.25
    e_subs: float = 165000.0
    nu_subs: float = 0.22
    sim_mode: str = "mode_a_equibiaxial"
    active_groove_step: int = 1
    loaded_layer: int = 1
    load_pressure: float = 1.0
    residual_sxx: float = -100.0
    residual_syy: float = -50.0
    residual_sxy: float = 0.0
    include_filename: str = "data.inut"
    output_format: str = "split"  # "split", "merged", "both"
    bot_bc: str = "ZSYMM"
    side_bc: str = "PINNED"
    # Multi-layer (v2). Empty layer_materials => legacy behaviour when n_film_layers <= 15.
    layer_materials: List[str] = field(default_factory=list)  # top layer first
    substrate_material: str = "Si"
    material_overrides: Dict[str, List[float]] = field(default_factory=dict)  # name -> [E_MPa, nu]

    @property
    def r_in(self) -> float:
        return self.d_in / 2.0

    @property
    def r_out(self) -> float:
        return self.d_out / 2.0

    @property
    def n_film_layers(self) -> int:
        return max(1, int(round(self.t_film / self.dh)))

    @property
    def per_layer_mode(self) -> bool:
        return bool(self.layer_materials) or self.n_film_layers > LEGACY_MAX_LAYERS

    @property
    def max_layer_index(self) -> int:
        return max(LEGACY_MAX_LAYERS, self.n_film_layers)

    def validate(self) -> Tuple[List[str], List[str]]:
        errors: List[str] = []
        warnings: List[str] = []

        if self.d_in <= 0:
            errors.append("d_in must be positive.")
        if self.d_out <= self.d_in:
            errors.append(f"d_out ({self.d_out}) must be greater than d_in ({self.d_in}).")
        if self.r_max <= self.r_out * 1.5:
            errors.append(
                f"r_max ({self.r_max}) must be at least 1.5 * r_out ({self.r_out * 1.5})."
            )
        if self.t_film <= 0:
            errors.append("t_film must be positive.")
        elif self.n_film_layers > MESH_MAX_LAYERS:
            errors.append(f"Too many film layers ({self.n_film_layers}); mesh supports up to {MESH_MAX_LAYERS}.")
        elif not (0.1 - 1e-9 <= self.t_film <= 1.0 + 1e-9):
            warnings.append("t_film outside the specified 0.1-1.0 um (100-1000 nm) range.")
        if self.d_in > 0 and not (2.0 - 1e-9 <= self.d_in <= 5.0 + 1e-9):
            warnings.append("d_in outside the specified 2-5 um range.")
        if self.layer_materials and len(self.layer_materials) != self.n_film_layers:
            errors.append(
                f"layer_materials has {len(self.layer_materials)} entries but n_film_layers = {self.n_film_layers}."
            )
        if self.dh <= 0:
            errors.append("dh must be positive.")
        if not (1 <= self.active_groove_step <= self.max_layer_index):
            errors.append(f"active_groove_step must be between 1 and {self.max_layer_index}.")
        if not (1 <= self.loaded_layer <= self.active_groove_step):
            errors.append(
                f"loaded_layer ({self.loaded_layer}) cannot exceed active_groove_step ({self.active_groove_step})."
            )
        if self.e_film <= 0 or self.e_subs <= 0:
            errors.append("Young's modulus values (e_film, e_subs) must be positive.")
        if not (0.0 <= self.nu_film < 0.5) or not (0.0 <= self.nu_subs < 0.5):
            errors.append("Poisson's ratio must be in [0.0, 0.5).")

        if self.d_in > 0 and (self.t_film / self.d_in) > 0.3 + 1e-9:
            warnings.append(
                f"Stability criterion warning: t_film / d_in = {self.t_film / self.d_in:.3f} > 0.3."
            )

        return errors, warnings

    def section_materials(self) -> Dict[str, str]:
        """Assign mtl_TiN or mtl_Si to elset_sub, elset_075, elset_050, elset_025 based on t_film."""
        return {
            "elset_sub": "mtl_Si",
            "elset_075": "mtl_TiN" if self.t_film >= 0.75 - 1e-6 else "mtl_Si",
            "elset_050": "mtl_TiN" if self.t_film >= 0.50 - 1e-6 else "mtl_Si",
            "elset_025": "mtl_TiN" if self.t_film >= 0.25 - 1e-6 else "mtl_Si",
        }

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["r_in"] = self.r_in
        data["r_out"] = self.r_out
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RingCoreConfig":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered: Dict[str, Any] = {}
        float_fields = {
            "d_in",
            "d_out",
            "r_max",
            "t_film",
            "dh",
            "z_top",
            "z_zero",
            "z_bot",
            "e_film",
            "nu_film",
            "e_subs",
            "nu_subs",
            "load_pressure",
            "residual_sxx",
            "residual_syy",
            "residual_sxy",
        }
        int_fields = {"active_groove_step", "loaded_layer"}
        for k, v in data.items():
            if k in valid_fields and v is not None and v != "":
                if k == "layer_materials":
                    filtered[k] = (
                        [x.strip() for x in str(v).split(";") if x.strip()]
                        if isinstance(v, str)
                        else [str(x) for x in v]
                    )
                elif k == "material_overrides":
                    filtered[k] = {n: [float(a) for a in vals] for n, vals in dict(v).items()}
                elif k in float_fields:
                    filtered[k] = float(v)
                elif k in int_fields:
                    filtered[k] = int(float(v))
                else:
                    filtered[k] = str(v)
        return cls(**filtered)


def get_cs8_presets() -> Dict[str, RingCoreConfig]:
    return {
        "Din2-Dout4": RingCoreConfig(
            case_id="Din2-Dout4",
            job_name="data",
            d_in=2.0,
            d_out=4.0,
            t_film=0.25,
            nu_film=0.25,
            include_filename="data.inut",
        ),
        "Din3-Dout5": RingCoreConfig(
            case_id="Din3-Dout5",
            job_name="data2",
            d_in=3.0,
            d_out=5.0,
            t_film=0.25,
            nu_film=0.20,
            include_filename="data03.inut",
        ),
        "Din4-Dout6": RingCoreConfig(
            case_id="Din4-Dout6",
            job_name="Job-7",
            d_in=4.0,
            d_out=6.0,
            t_film=0.25,
            nu_film=0.20,
            include_filename="data04.inut",
        ),
        "Din5-Dout7": RingCoreConfig(
            case_id="Din5-Dout7",
            job_name="data3",
            d_in=5.0,
            d_out=7.0,
            t_film=0.25,
            nu_film=0.20,
            include_filename="data05.inut",
        ),
    }
