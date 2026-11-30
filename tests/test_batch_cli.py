from pathlib import Path
import tempfile
import unittest

from abaqus_tool.batch import run_batch_csv, write_default_cs8_csv


class TestBatchCLI(unittest.TestCase):
    def test_batch_csv_generation_and_error_handling(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            csv_path = tmp_path / "cs8_batch_inputs.csv"
            write_default_cs8_csv(csv_path)
            self.assertTrue(csv_path.exists())

            # Append one invalid row to verify try...except resilience
            with csv_path.open("a", encoding="utf-8") as f:
                f.write("BadCase,bad_job,5.0,3.0,40.0,0.25,0.05,550000.0,0.20,165000.0,0.22,mode_a_equibiaxial,1,1,1.0,split\n")

            out_dir = tmp_path / "out"
            summary = run_batch_csv(csv_path, out_dir)

            self.assertGreaterEqual(summary["total"], 7)
            self.assertEqual(summary["failed"], 1)
            self.assertEqual(summary["succeeded"], summary["total"] - 1)

            log_file = out_dir / "generation_log.txt"
            self.assertTrue(log_file.exists())
            log_text = log_file.read_text(encoding="utf-8")
            self.assertIn("SUCCESS", log_text)
            self.assertIn("FAILED", log_text)
            self.assertIn("96396", log_text)
            self.assertIn("88550", log_text)

            # Check generated file naming convention RingCore_Din_<value>_<case_id>.inp
            expected_inp = out_dir / "RingCore_Din_2.0_Din2-Dout4.inp"
            self.assertTrue(expected_inp.exists())


if __name__ == "__main__":
    unittest.main()
