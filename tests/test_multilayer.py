import tempfile
import unittest
from pathlib import Path

from abaqus_tool import materials as M
from abaqus_tool.footer import FIRST_ELEM, layer_range, parse_ids
from abaqus_tool.inp_writer import generate_inp_lines
from abaqus_tool.mesher import generate_mesh
from abaqus_tool.models import RingCoreConfig
from abaqus_tool.postprocess import (
    extract_axis_profile, extract_strain_totals, parse_numeric_rows, trim_dat_file,
)
from abaqus_tool.runner import collect_inp, run_jobs, write_run_scripts
from abaqus_tool.series import generate_series, series_plan


def _sets(footer):
    """name(lower) -> set of element ids for *Elset sections."""
    out, i = {}, 0
    while i < len(footer):
        h = footer[i]
        if h.lower().startswith("*elset"):
            name = h.split("elset=")[1].split(",")[0].lower()
            j = i + 1
            data = []
            while j < len(footer) and not footer[j].startswith("*"):
                data.append(footer[j]); j += 1
            ids = parse_ids(data)
            out[name] = set(range(ids[0], ids[1] + 1, ids[2])) if "generate" in h.lower() else set(ids)
            i = j
        else:
            i += 1
    return out


class FooterTests(unittest.TestCase):
    def test_legacy_footer_untouched_for_5_layers(self):
        mesh = generate_mesh(RingCoreConfig(t_film=0.25))
        self.assertEqual(len(mesh.footer_lines), 6054)

    def test_20_layers_partition_elements_exactly_once(self):
        cfg = RingCoreConfig(t_film=1.0, layer_materials=["TiN", "Cu"] * 10)
        sets = _sets(generate_mesh(cfg).footer_lines)
        parts = [sets[f"elset_layer{k:02d}"] for k in range(1, 21)] + [sets["elset_substrate"]]
        union = set().union(*parts)
        self.assertEqual(sum(len(p) for p in parts), len(union))  # no overlap
        self.assertEqual(union, set(range(FIRST_ELEM, FIRST_ELEM + 770 * 115)))  # 100 film-capable + 15 graded substrate layers
        for k in range(16, 21):
            self.assertIn(f"elset_ring{k:02d}", sets)
            self.assertEqual(len(sets[f"elset_ring{k:02d}"]), len(sets["elset_ring01"]))
            # ring k is the groove part of layer k
            a, b = layer_range(k)
            self.assertTrue(all(a <= e <= b for e in sets[f"elset_ring{k:02d}"]))

    def test_layers_fewer_than_15_put_rest_in_substrate(self):
        cfg = RingCoreConfig(t_film=0.25, layer_materials=["TiN"] * 5)
        sets = _sets(generate_mesh(cfg).footer_lines)
        a, b = layer_range(6)
        self.assertTrue(set(range(a, b + 1)) <= sets["elset_substrate"])
        self.assertFalse(sets["elset_layer05"] & sets["elset_substrate"])


class InpTests(unittest.TestCase):
    def test_per_layer_sections_and_materials_sorted(self):
        cfg = RingCoreConfig(t_film=0.2, layer_materials=["TiN", "Cu", "TiN", "Al"], active_groove_step=3, loaded_layer=2)
        text = "\n".join(generate_inp_lines(cfg))
        self.assertIn("*Solid Section, elset=elset_layer02, material=mtl_Cu", text)
        self.assertIn("*Solid Section, elset=elset_substrate, material=mtl_Si", text)
        order = [l for l in text.splitlines() if l.startswith("*Material")]
        self.assertEqual(order, sorted(order, key=str.lower))
        self.assertIn("PART-1-1.elset_ring01, PART-1-1.elset_ring02, PART-1-1.elset_ring03", text)
        self.assertIn("PART-1-1.Surf-in-02, P", text)

    def test_override_beats_library(self):
        cfg = RingCoreConfig(t_film=0.1, layer_materials=["Cu", "Cu"], material_overrides={"Cu": [100000.0, 0.3]})
        text = "\n".join(generate_inp_lines(cfg))
        self.assertIn("*Material, name=mtl_Cu\n*Elastic\n100000., 0.3", text)

    def test_unknown_material_raises(self):
        cfg = RingCoreConfig(t_film=0.1, layer_materials=["Unobtainium"] * 2)
        with self.assertRaises(KeyError):
            generate_inp_lines(cfg)

    def test_layer_count_mismatch_is_error(self):
        errors, _ = RingCoreConfig(t_film=0.25, layer_materials=["TiN"] * 3).validate()
        self.assertTrue(any("layer_materials" in e for e in errors))

    def test_more_than_15_layers_default_materials(self):
        cfg = RingCoreConfig(t_film=1.0, active_groove_step=20, loaded_layer=17)
        self.assertEqual(cfg.validate()[0], [])
        text = "\n".join(generate_inp_lines(cfg))
        self.assertIn("PART-1-1.Surf-in-17, P", text)
        self.assertIn("elset_layer20, material=mtl_TiN", text)


class SeriesTests(unittest.TestCase):
    def test_plan_counts_and_names(self):
        self.assertEqual(len(series_plan(5)), 15)  # legacy run_inp.bat for N=5
        self.assertEqual(len(series_plan(20)), 210)
        self.assertEqual(series_plan(3)[1], ("ring02_A01", 2, 1))
        self.assertEqual([p[0] for p in series_plan(5, "incremental")], [f"ring{i:02d}" for i in range(1, 6)])
        self.assertTrue(all(jj <= nn for _, nn, jj in series_plan(7)))

    def test_generate_and_run_dry(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = RingCoreConfig(t_film=0.15, include_filename="data.inut")
            files = generate_series(cfg, Path(d))
            self.assertEqual(len(files), 6)
            bat, _ = write_run_scripts(Path(d), collect_inp(Path(d)))
            self.assertEqual(bat.read_bytes().count(b"call abaqus job="), 6)
            res = run_jobs(Path(d), collect_inp(Path(d)), dry_run=True)
            self.assertEqual({s for _, s in res}, {"dry-run"})
            with self.assertRaises(RuntimeError):
                run_jobs(Path(d), files, abaqus_cmd="definitely-not-abaqus")


class MaterialTests(unittest.TestCase):
    def test_library_sorted_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            lib = M.add_material(M.seed_library(), M.Material("Zinc", 100.0, 0.25))
            lib = M.add_material(lib, M.Material("aaa", 10.0, 0.3))
            p = Path(d) / "m.json"
            M.save_library(lib, p)
            names = M.names(M.load_library(p))
            self.assertEqual(names, sorted(names, key=str.lower))
            self.assertEqual(names[0], "aaa")

    def test_invalid_material_rejected(self):
        with self.assertRaises(ValueError):
            M.add_material({}, M.Material("X", -1.0, 0.3))
        with self.assertRaises(ValueError):
            M.add_material({}, M.Material("X", 1.0, 0.6))


class PostprocessTests(unittest.TestCase):
    def test_trim_hard_coded_lines(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.dat"
            p.write_text("".join(f"line{i}\n" for i in range(1, 201)))
            self.assertEqual(trim_dat_file(p), 21)
            lines = p.read_text().splitlines()
            self.assertEqual((lines[0], lines[-1]), ("line132", "line152"))
            short = Path(d) / "s.dat"
            short.write_text("x\n" * 10)
            with self.assertRaises(ValueError):
                trim_dat_file(short)

    def test_profile_drops_z_and_sorts(self):
        rows = parse_numeric_rows(["NODE U1 X Y Z", "3 0.3 0.9 0.0 0.0", "1 0.1 0.1 0.0 0.0", "2 0.2 0.5 0.0 0.0"])
        self.assertEqual(extract_axis_profile(rows, "x"), [[0.1, 0.0, 0.1], [0.5, 0.0, 0.2], [0.9, 0.0, 0.3]])

    def test_strain_totals(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.dat").write_text("hdr\nASSEMBLY_PART-1-1_ELSET_GAGE080\nx\nTOTAL 1.0 2.0 3.0\n")
            self.assertEqual(extract_strain_totals(Path(d)), [["1.0", "2.0", "3.0"]])


if __name__ == "__main__":
    unittest.main()
