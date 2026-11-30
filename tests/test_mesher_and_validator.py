import math
import unittest
from abaqus_tool.models import RingCoreConfig, get_cs8_presets
from abaqus_tool.mesher import generate_mesh
from abaqus_tool.validator import compute_mesh_jacobian_stats, validate_mesh_and_config


class TestMesherAndValidator(unittest.TestCase):
    def test_default_mesh_counts_and_positive_jacobians(self):
        cfg = RingCoreConfig()
        mesh = generate_mesh(cfg)
        self.assertEqual(mesh.node_count, 96396)
        self.assertEqual(mesh.element_count, 88550)
        self.assertEqual(len(mesh.xy_coords), 831)
        self.assertEqual(len(mesh.z_coords), 116)

        min_j, max_j, neg_count = compute_mesh_jacobian_stats(mesh)
        self.assertEqual(neg_count, 0)
        self.assertGreater(min_j, 0.0)
        self.assertGreater(max_j, min_j)

    def test_parametric_scaling_for_din3_dout5_and_din5_dout7(self):
        presets = get_cs8_presets()
        cfg3 = presets["Din3-Dout5"]
        mesh3 = generate_mesh(cfg3)
        # First node in Din3-Dout5 (new_data03.inut) has x=0.448318571*1.5=0.672477856, y=0.212159291*1.5=0.318238936
        x0, y0 = mesh3.xy_coords[0]
        self.assertAlmostEqual(x0, 0.672477841, places=5)
        self.assertAlmostEqual(y0, 0.318238944, places=5)

        min_j3, _, neg_count3 = compute_mesh_jacobian_stats(mesh3)
        self.assertEqual(neg_count3, 0)
        self.assertGreater(min_j3, 0.0)

        cfg5 = presets["Din5-Dout7"]
        mesh5 = generate_mesh(cfg5)
        x0_5, y0_5 = mesh5.xy_coords[0]
        self.assertAlmostEqual(x0_5, 1.12079644, places=5)
        self.assertAlmostEqual(y0_5, 0.53039819, places=5)

        min_j5, _, neg_count5 = compute_mesh_jacobian_stats(mesh5)
        self.assertEqual(neg_count5, 0)
        self.assertGreater(min_j5, 0.0)

    def test_extrapolated_din1_and_din2_5_have_positive_jacobians(self):
        for d_in in (1.0, 2.5):
            cfg = RingCoreConfig(
                case_id=f"Din{d_in}",
                d_in=d_in,
                d_out=d_in + 2.0,
                t_film=0.25,
            )
            report = validate_mesh_and_config(cfg, generate_mesh(cfg))
            self.assertTrue(report.is_valid)
            self.assertGreater(report.min_jacobian, 0.0)
            self.assertEqual(report.node_count, 96396)
            self.assertEqual(report.element_count, 88550)


if __name__ == "__main__":
    unittest.main()
