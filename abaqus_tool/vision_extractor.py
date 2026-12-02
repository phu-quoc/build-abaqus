import json
import re
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.request

VISION_SYSTEM_PROMPT = """You are an expert Abaqus FEA Ring-Core configuration extractor.
Analyze the provided image (a table, technical drawing, screenshot, or specification of a
multi-layer FIB-DIC Ring-Core simulation) and extract one or more cases as strict JSON:
{
  "cases": [
    {
      "case_id": "string identifier (e.g. Din2-Dout4_TiN-Cu)",
      "d_in": 2.0,
      "d_out": 4.0,
      "dh": 0.05,
      "layer_materials": ["TiN", "TiN", "Cu", "Cu", "Cu"],
      "substrate_material": "Si",
      "scheme": "integral"
    }
  ],
  "notes": "Brief summary of what was extracted from the image"
}
Rules:
- layer_materials lists the film layers from the TOP layer down to the substrate, one entry per layer.
- If the image only gives a total film thickness and a material, repeat that material
  round(thickness / dh) times. Default dh = 0.05 um (50 nm). You may instead return
  "t_film" plus "film_material" and the tool will expand it.
- Convert nanometers to micrometers (250 nm -> 0.25). All lengths are in micrometers.
- If d_out is not shown, use d_out = d_in + 2.0.
- scheme is "integral" (default) or "incremental".
Return ONLY valid JSON."""


def _expand_layers(item: Dict[str, Any], dh: float) -> List[str]:
    layers = item.get("layer_materials")
    if isinstance(layers, list) and layers:
        return [str(m).strip() for m in layers if str(m).strip()]
    t_film = float(item.get("t_film", 0.25))
    if t_film > 10.0:  # nm -> um
        t_film /= 1000.0
    n = max(1, int(round(t_film / dh)))
    return [str(item.get("film_material") or "TiN").strip()] * n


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
    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list):
        if isinstance(data, dict) and ("d_in" in data or "case_id" in data):
            raw_cases = [data]
        else:
            raw_cases = []

    normalized: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_cases, start=1):
        if not isinstance(item, dict):
            continue
        d_in = float(item.get("d_in", 2.0))
        d_out = float(item["d_out"]) if item.get("d_out") not in (None, "") else d_in + 2.0
        dh = float(item.get("dh", 0.05))
        if dh <= 0:
            dh = 0.05
        scheme = str(item.get("scheme", "integral")).lower()
        normalized.append(
            {
                "case_id": str(item.get("case_id") or f"case{idx}"),
                "d_in": d_in,
                "d_out": d_out,
                "r_max": float(item.get("r_max", 40.0)),
                "dh": dh,
                "layer_materials": _expand_layers(item, dh),
                "substrate_material": str(item.get("substrate_material") or "Si").strip(),
                "scheme": scheme if scheme in ("integral", "incremental") else "integral",
            }
        )

    return {
        "cases": normalized,
        "notes": data.get("notes", "Extracted successfully."),
    }


def build_vision_payload(
    provider: str,
    api_key: str,
    model: str,
    image_base64: str,
    mime_type: str = "image/png",
    custom_prompt: str = "",
    known_materials: Optional[List[str]] = None,
) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
    provider_clean = provider.strip().lower()
    # Strip data URL prefix if present
    if "," in image_base64 and image_base64.startswith("data:"):
        header, image_base64 = image_base64.split(",", 1)
        if ";" in header and ":" in header:
            mime_type = header.split(":", 1)[1].split(";", 1)[0]

    prompt_text = VISION_SYSTEM_PROMPT
    if known_materials:
        prompt_text += (
            "\n\nMaterial names available in the tool (use exactly these names when they match): "
            + ", ".join(known_materials)
        )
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
    known_materials: Optional[List[str]] = None,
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
        known_materials=known_materials,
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
