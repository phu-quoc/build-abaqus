import json
import re
from typing import Any, Dict, Tuple
import urllib.error
import urllib.request

from .models import RingCoreConfig

VISION_SYSTEM_PROMPT = """You are an expert Abaqus FEA Ring-Core configuration extractor.
Analyze the provided image (a table, technical drawing, screenshot, or specification of a FIB-DIC Ring-Core simulation)
and extract one or more parameter configurations as strict JSON with this schema:
{
  "configs": [
    {
      "case_id": "string identifier (e.g. Din2-Dout4)",
      "job_name": "string job name (default: data)",
      "d_in": 2.0,
      "d_out": 4.0,
      "r_max": 40.0,
      "t_film": 0.25,
      "dh": 0.05,
      "e_film": 550000.0,
      "nu_film": 0.25,
      "e_subs": 165000.0,
      "nu_subs": 0.22,
      "sim_mode": "mode_a_equibiaxial",
      "active_groove_step": 1,
      "loaded_layer": 1,
      "load_pressure": 1.0,
      "output_format": "split"
    }
  ],
  "notes": "Brief summary of what was extracted from the image"
}
Notes on unit conversions:
- Convert any film thickness in nanometers (e.g. 250 nm, 500 nm, 750 nm) to micrometers (0.25, 0.50, 0.75).
- Convert Young's modulus in GPa (e.g. 550 GPa, 165 GPa) to MPa (550000.0, 165000.0).
- If d_out is not explicitly shown, use d_out = d_in + 2.0.
Return ONLY valid JSON."""


def parse_vision_llm_json(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]

    data = json.loads(cleaned)
    raw_configs = data.get("configs")
    if not isinstance(raw_configs, list):
        if isinstance(data, dict) and ("d_in" in data or "case_id" in data):
            raw_configs = [data]
        else:
            raw_configs = []

    normalized = []
    for item in raw_configs:
        if not isinstance(item, dict):
            continue
        # Convert nm -> um if user/LLM returned > 10 for t_film
        if "t_film" in item and float(item["t_film"]) > 10.0:
            item["t_film"] = float(item["t_film"]) / 1000.0
        # Convert GPa -> MPa if E < 5000
        if "e_film" in item and 0 < float(item["e_film"]) < 5000.0:
            item["e_film"] = float(item["e_film"]) * 1000.0
        if "e_subs" in item and 0 < float(item["e_subs"]) < 5000.0:
            item["e_subs"] = float(item["e_subs"]) * 1000.0

        cfg = RingCoreConfig.from_dict(item)
        normalized.append(cfg.to_dict())

    return {
        "configs": normalized,
        "notes": data.get("notes", "Extracted successfully."),
    }


def build_vision_payload(
    provider: str,
    api_key: str,
    model: str,
    image_base64: str,
    mime_type: str = "image/png",
    custom_prompt: str = "",
) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
    provider_clean = provider.strip().lower()
    # Strip data URL prefix if present
    if "," in image_base64 and image_base64.startswith("data:"):
        header, image_base64 = image_base64.split(",", 1)
        if ";" in header and ":" in header:
            mime_type = header.split(":", 1)[1].split(";", 1)[0]

    prompt_text = VISION_SYSTEM_PROMPT
    if custom_prompt.strip():
        prompt_text += f"\n\nAdditional user hint: {custom_prompt.strip()}"

    if provider_clean == "gemini":
        model_name = model.strip() or "gemini-2.5-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent?key={api_key.strip()}"
        )
        headers = {"Content-Type": "application/json"}
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt_text},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": image_base64.strip(),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }
        return url, headers, body

    # OpenAI or OpenAI-compatible provider
    model_name = model.strip() or "gpt-4o-mini"
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key.strip()}",
    }
    data_url = f"data:{mime_type};base64,{image_base64.strip()}"
    body = {
        "model": model_name,
        "temperature": 0.1,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
    }
    return url, headers, body


def extract_params_from_image(
    provider: str,
    api_key: str,
    model: str,
    image_base64: str,
    mime_type: str = "image/png",
    custom_prompt: str = "",
) -> Dict[str, Any]:
    if not api_key or not api_key.strip():
        raise ValueError("API Key is required to call Vision API.")
    if not image_base64 or not image_base64.strip():
        raise ValueError("Image data is required.")

    url, headers, body = build_vision_payload(
        provider=provider,
        api_key=api_key,
        model=model,
        image_base64=image_base64,
        mime_type=mime_type,
        custom_prompt=custom_prompt,
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            resp_json = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Vision API HTTP {e.code}: {err_body}") from e
    except Exception as e:
        raise RuntimeError(f"Vision API request failed: {e}") from e

    if provider.strip().lower() == "gemini":
        candidates = resp_json.get("candidates", [])
        if not candidates:
            raise RuntimeError(f"Empty response from Gemini API: {resp_json}")
        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = "".join(p.get("text", "") for p in parts)
    else:
        choices = resp_json.get("choices", [])
        if not choices:
            raise RuntimeError(f"Empty response from OpenAI API: {resp_json}")
        raw_text = choices[0].get("message", {}).get("content", "")

    return parse_vision_llm_json(raw_text)
