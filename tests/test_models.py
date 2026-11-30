import unittest
from abaqus_tool.models import RingCoreConfig, get_cs8_presets


class TestModels(unittest.TestCase):
    def test_default_config_matches_reference_din2_dout4(self):
        cfg = RingCoreConfig()
        self.assertEqual(cfg.case_id, "Din2-Dout4")
        self.assertEqual(cfg.job_name, "data")
        self.assertEqual(cfg.d_in, 2.0)
        self.assertEqual(cfg.d_out, 4.0)
        self.assertEqual(cfg.r_in, 1.0)
        self.assertEqual(cfg.r_out, 2.0)
        self.assertEqual(cfg.r_max, 40.0)
        self.assertEqual(cfg.t_film, 0.25)
        self.assertEqual(cfg.dh, 0.05)
        self.assertEqual(cfg.e_film, 550000.0)
        self.assertEqual(cfg.nu_film, 0.25)
        self.assertEqual(cfg.e_subs, 165000.0)
        self.assertEqual(cfg.nu_subs, 0.22)
        self.assertEqual(cfg.active_groove_step, 1)
        self.assertEqual(cfg.loaded_layer, 1)
        self.assertEqual(cfg.load_pressure, 1.0)
        errors, warnings = cfg.validate()
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_validation_rejects_invalid_geometry(self):
        cfg = RingCoreConfig(d_in=4.0, d_out=3.0)
        errors, _ = cfg.validate()
        self.assertTrue(any("d_out" in e.lower() for e in errors))

        cfg2 = RingCoreConfig(d_in=4.0, d_out=6.0, r_max=2.5)
        errors2, _ = cfg2.validate()
        self.assertTrue(any("r_max" in e.lower() for e in errors2))

        cfg3 = RingCoreConfig(active_groove_step=2, loaded_layer=5)
        errors3, _ = cfg3.validate()
        self.assertTrue(any("loaded_layer" in e.lower() for e in errors3))

    def test_validation_warns_when_t_film_over_d_in_exceeds_0_3(self):
        cfg = RingCoreConfig(d_in=2.0, d_out=4.0, t_film=0.75)
        errors, warnings = cfg.validate()
        self.assertEqual(errors, [])
        self.assertTrue(any("0.3" in w for w in warnings))

    def test_material_assignments_by_film_thickness(self):
        cfg_250 = RingCoreConfig(t_film=0.25)
        self.assertEqual(
            cfg_250.section_materials(),
            {
                "elset_sub": "mtl_Si",
                "elset_075": "mtl_Si",
                "elset_050": "mtl_Si",
                "elset_025": "mtl_TiN",
            },
        )

        cfg_500 = RingCoreConfig(t_film=0.50)
        self.assertEqual(
            cfg_500.section_materials(),
            {
                "elset_sub": "mtl_Si",
                "elset_075": "mtl_Si",
                "elset_050": "mtl_TiN",
                "elset_025": "mtl_TiN",
            },
        )

        cfg_750 = RingCoreConfig(t_film=0.75)
        self.assertEqual(
            cfg_750.section_materials(),
            {
                "elset_sub": "mtl_Si",
                "elset_075": "mtl_TiN",
                "elset_050": "mtl_TiN",
                "elset_025": "mtl_TiN",
            },
        )

    def test_cs8_presets_exist(self):
        presets = get_cs8_presets()
        self.assertIn("Din2-Dout4", presets)
        self.assertIn("Din3-Dout5", presets)
        self.assertIn("Din4-Dout6", presets)
        self.assertIn("Din5-Dout7", presets)
        self.assertEqual(presets["Din3-Dout5"].d_in, 3.0)
        self.assertEqual(presets["Din3-Dout5"].d_out, 5.0)


if __name__ == "__main__":
    unittest.main()
