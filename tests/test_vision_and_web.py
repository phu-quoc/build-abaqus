import unittest

from abaqus_tool.vision_extractor import build_vision_payload, parse_vision_llm_json


class TestVision(unittest.TestCase):
    def test_parse_explicit_layers_and_defaults(self):
        raw = """```json
        {"cases": [{"case_id": "Paper_Case_1", "d_in": 3.0,
                    "layer_materials": ["TiN", "TiN", "Cu"]}],
         "notes": "Extracted from Table 1"}
        ```"""
        parsed = parse_vision_llm_json(raw)
        self.assertEqual(len(parsed["cases"]), 1)
        c = parsed["cases"][0]
        self.assertEqual(c["case_id"], "Paper_Case_1")
        self.assertEqual(c["d_out"], 5.0)  # d_in + 2
        self.assertEqual(c["dh"], 0.05)
        self.assertEqual(c["layer_materials"], ["TiN", "TiN", "Cu"])
        self.assertEqual(c["substrate_material"], "Si")
        self.assertEqual(c["scheme"], "integral")

    def test_parse_expands_thickness_in_nm_to_layers(self):
        parsed = parse_vision_llm_json(
            '{"cases": [{"d_in": 2, "t_film": 250, "film_material": "Cu"}]}'
        )
        self.assertEqual(parsed["cases"][0]["layer_materials"], ["Cu"] * 5)

    def test_build_payload_for_gemini_and_openai(self):
        gem_url, _, gem_body = build_vision_payload(
            "gemini", "k", "gemini-2.5-flash", "YWJj", known_materials=["Cu", "TiN"]
        )
        self.assertIn("generativelanguage.googleapis.com", gem_url)
        self.assertIn("Cu, TiN", gem_body["contents"][0]["parts"][0]["text"])

        oai_url, oai_headers, oai_body = build_vision_payload("openai", "sk-test", "gpt-4o-mini", "YWJj")
        self.assertIn("api.openai.com", oai_url)
        self.assertEqual(oai_headers["Authorization"], "Bearer sk-test")
        self.assertIn("messages", oai_body)


if __name__ == "__main__":
    unittest.main()
