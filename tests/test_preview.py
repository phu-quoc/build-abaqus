import tempfile
import unittest
from pathlib import Path

from abaqus_tool.batch_v2 import generate_case
from abaqus_tool.preview import parse_preview_data


class TestModelPreview(unittest.TestCase):
    def test_parse_preview_data_from_generated_inut_and_inp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            generate_case(
                {
                    "case_id": "prev",
                    "d_in": 3.0,
                    "d_out": 5.0,
                    "r_max": 40.0,
                    "dh": 0.05,
                    "layer_materials": ["TiN", "Cu", "TiN"],
                    "substrate_material": "Si",
                    "scheme": "integral",
                },
                out,
            )
            data = parse_preview_data(out / "data_prev.inut", out / "ring03_A02.inp")
            g = data["geometry"]
            self.assertEqual(g["node_count"], 96396)
            self.assertEqual(g["element_count"], 88550)
            self.assertAlmostEqual(g["d_in"], 3.0, places=3)
            self.assertAlmostEqual(g["d_out"], 5.0, places=3)
            self.assertAlmostEqual(g["r_max"], 40.0, places=3)
            self.assertEqual(g["n_layers"], 3)
            self.assertEqual([l["material"] for l in data["layers"]], ["TiN", "Cu", "TiN"])
            self.assertEqual(data["substrate_material"], "Si")
            self.assertEqual(data["removed_rings"], [1, 2, 3])
            self.assertEqual(len(data["loads"]), 2)
            self.assertTrue(all(ld["layer"] == 2 for ld in data["loads"]))


if __name__ == "__main__":
    unittest.main()
