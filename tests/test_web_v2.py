import tempfile
import unittest
from pathlib import Path
from unittest import mock

from abaqus_tool import web_server


class TestWebServerV2(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(web_server, "OUTPUT_DIR", Path(self._tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)

    def test_materials_sorted(self) -> None:
        status, data = web_server.handle_api_request("GET", "/api/v2/materials", {})
        self.assertEqual(status, 200)
        names = [m["name"].lower() for m in data["materials"]]
        self.assertEqual(names, sorted(names))

    def test_generate_case_writes_inp_run_scripts_and_log(self) -> None:
        payload = {"case_id": "t1", "d_in": 2.0, "dh": 0.05, "scheme": "integral",
                   "substrate_material": "Si", "layer_materials": ["TiN", "Cu", "TiN"]}
        status, data = web_server.handle_api_request("POST", "/api/v2/generate", payload)
        self.assertEqual(status, 200, data)
        self.assertEqual(data["inp_count"], 6)  # 3*4/2
        out = Path(data["output_dir"])
        for name in ("data_t1.inut", "ring03_A03.inp", "run_inp.bat", "run_inp.sh", "generation_log.txt"):
            self.assertTrue((out / name).is_file(), name)
        self.assertIn("*Material, name=mtl_Cu", data["preview"] + (out / "ring03_A03.inp").read_text())
        self.assertIn("call abaqus job=ring03_A03 int", (out / "run_inp.bat").read_text())
        self.assertFalse(list(out.glob("*.dat")))  # .dat comes from Abaqus, not from us

    def test_generate_rejects_empty_and_unknown_material(self) -> None:
        s1, d1 = web_server.handle_api_request("POST", "/api/v2/generate", {"layer_materials": []})
        self.assertEqual(s1, 400)
        s2, d2 = web_server.handle_api_request(
            "POST", "/api/v2/generate", {"layer_materials": ["NopeMat"], "d_in": 2.0}
        )
        self.assertEqual(s2, 400)
        self.assertIn("error", d2)

    def test_batch_continues_after_failure_and_names_folders(self) -> None:
        cases = [
            {"case_id": "a", "d_in": 2.0, "layer_materials": ["TiN", "TiN"], "scheme": "incremental"},
            {"case_id": "bad", "d_in": 2.0, "layer_materials": ["NopeMat"]},
            {"case_id": "a", "d_in": 3.0, "layer_materials": ["Cu"]},
        ]
        status, data = web_server.handle_api_request("POST", "/api/v2/batch", {"cases": cases})
        self.assertEqual(status, 200, data)
        self.assertEqual((data["succeeded"], data["failed"]), (2, 1))
        base = Path(data["output_dir"])
        self.assertTrue((base / "a" / "ring02.inp").is_file())
        self.assertTrue((base / "a_2" / "ring01_A01.inp").is_file())  # duplicate id gets suffix
        self.assertTrue((base / "generation_log.txt").is_file())
        self.assertIn("FAILED", data["log_text"])

    def test_batch_empty_is_error(self) -> None:
        status, _ = web_server.handle_api_request("POST", "/api/v2/batch", {"cases": []})
        self.assertEqual(status, 400)

    def test_zip_is_recursive(self) -> None:
        web_server.handle_api_request(
            "POST", "/api/v2/batch",
            {"cases": [{"case_id": "z", "d_in": 2.0, "layer_materials": ["TiN"]}]},
        )
        import io, zipfile
        raw = web_server.build_zip_bytes(Path(self._tmp.name) / "v2_batch")
        names = zipfile.ZipFile(io.BytesIO(raw)).namelist()
        self.assertIn("z/ring01_A01.inp", names)
        self.assertIn("generation_log.txt", names)


if __name__ == "__main__":
    unittest.main()
