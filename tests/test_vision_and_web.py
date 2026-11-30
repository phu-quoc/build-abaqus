import unittest
from abaqus_tool.vision_extractor import parse_vision_llm_json, build_vision_payload
from abaqus_tool.web_server import handle_api_request


class TestVisionAndWeb(unittest.TestCase):
    def test_parse_vision_llm_json_handles_code_fences_and_defaults(self):
        raw_response = """```json
        {
          "configs": [
            {
              "case_id": "Paper_Case_1",
              "d_in": 3.0,
              "d_out": 5.0,
              "t_film": 0.50,
              "e_film": 550000,
              "nu_film": 0.20
            }
          ],
          "notes": "Extracted from Table 1"
        }
        ```"""
        parsed = parse_vision_llm_json(raw_response)
        self.assertEqual(len(parsed["configs"]), 1)
        cfg = parsed["configs"][0]
        self.assertEqual(cfg["case_id"], "Paper_Case_1")
        self.assertEqual(cfg["d_in"], 3.0)
        self.assertEqual(cfg["d_out"], 5.0)
        self.assertEqual(cfg["t_film"], 0.50)
        self.assertEqual(cfg["e_subs"], 165000.0)

    def test_build_vision_payload_for_gemini_and_openai(self):
        gem_url, gem_headers, gem_body = build_vision_payload(
            provider="gemini",
            api_key="test-key",
            model="gemini-2.5-flash",
            image_base64="YWJj",
            mime_type="image/png",
        )
        self.assertIn("generativelanguage.googleapis.com", gem_url)
        self.assertIn("contents", gem_body)

        oai_url, oai_headers, oai_body = build_vision_payload(
            provider="openai",
            api_key="sk-test",
            model="gpt-4o-mini",
            image_base64="YWJj",
            mime_type="image/png",
        )
        self.assertIn("api.openai.com", oai_url)
        self.assertEqual(oai_headers["Authorization"], "Bearer sk-test")
        self.assertIn("messages", oai_body)

    def test_web_api_presets_and_single_generate(self):
        status, presets_res = handle_api_request("GET", "/api/presets", {})
        self.assertEqual(status, 200)
        self.assertIn("Din2-Dout4", presets_res["presets"])

        status_gen, gen_res = handle_api_request(
            "POST",
            "/api/generate",
            {
                "case_id": "Din2-Dout4",
                "job_name": "data",
                "d_in": 2.0,
                "d_out": 4.0,
                "t_film": 0.25,
                "nu_film": 0.25,
                "include_filename": "data.inut",
            },
        )
        self.assertEqual(status_gen, 200)
        self.assertTrue(gen_res["validation"]["is_valid"])
        self.assertTrue(gen_res["reference_comparison"]["inut_exact_match"])
        self.assertTrue(gen_res["reference_comparison"]["inp_exact_match"])


if __name__ == "__main__":
    unittest.main()
