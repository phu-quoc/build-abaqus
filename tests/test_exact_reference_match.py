from pathlib import Path
import tempfile
import unittest

from abaqus_tool.models import RingCoreConfig
from abaqus_tool.mesher import generate_mesh
from abaqus_tool.inp_writer import write_inut, write_inp
from abaqus_tool.validator import compare_with_reference_files


ROOT_DIR = Path(__file__).resolve().parent.parent
REF_INUT = ROOT_DIR / "data" / "samples" / "data_test.inut"
REF_INP = ROOT_DIR / "data" / "samples" / "ring01_test.inp"


class TestExactReferenceMatch(unittest.TestCase):
    def test_generated_inut_and_inp_match_data_test_and_ring01_test_100_percent(self):
        self.assertTrue(REF_INUT.exists(), f"Missing {REF_INUT}")
        self.assertTrue(REF_INP.exists(), f"Missing {REF_INP}")

        cfg = RingCoreConfig(
            case_id="Din2-Dout4",
            job_name="data",
            d_in=2.0,
            d_out=4.0,
            r_max=40.0,
            t_film=0.25,
            dh=0.05,
            e_film=550000.0,
            nu_film=0.25,
            e_subs=165000.0,
            nu_subs=0.22,
            active_groove_step=1,
            loaded_layer=1,
            load_pressure=1.0,
            include_filename="data.inut",
        )
        mesh = generate_mesh(cfg)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            out_inut = tmp_path / "data.inut"
            out_inp = tmp_path / "ring01.inp"

            write_inut(mesh, out_inut)
            write_inp(cfg, out_inp)

            cmp_result = compare_with_reference_files(
                gen_inut=out_inut,
                ref_inut=REF_INUT,
                gen_inp=out_inp,
                ref_inp=REF_INP,
            )
            self.assertTrue(
                cmp_result["inut_exact_match"],
                f"data.inut mismatch: {cmp_result.get('inut_first_diff')}",
            )
            self.assertTrue(
                cmp_result["inp_exact_match"],
                f"ring01.inp mismatch: {cmp_result.get('inp_first_diff')}",
            )
            self.assertEqual(cmp_result["inut_line_count"], 191009)
            self.assertEqual(cmp_result["inp_line_count"], 90)


if __name__ == "__main__":
    unittest.main()
