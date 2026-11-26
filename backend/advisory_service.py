"""Integrated Gemini + verified-fallback wheat crop advisory generator."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from typing import Any

from .config import CLASS_CATALOG, GEMINI_MODEL, build_platform_links


def _format_location_context(location: dict[str, str] | None) -> tuple[str, bool]:
    loc = location or {}
    parts = []
    if loc.get("state"):
        parts.append(f"State: {loc['state']}")
    if loc.get("district"):
        parts.append(f"District: {loc['district']}")
    if loc.get("village"):
        parts.append(f"Village/Locality: {loc['village']}")
    if loc.get("growth_stage"):
        parts.append(f"Crop growth stage: {loc['growth_stage']}")
    if loc.get("sowing_season"):
        parts.append(f"Sowing season: {loc['sowing_season']}")
    if not parts:
        return (
            "No specific location provided. Provide general Indian wheat-crop guidance and clearly state that recommendations may vary by agro-climatic zone and state.",
            False,
        )
    return "; ".join(parts), True


def _build_verified_fallback_advisory(
    *,
    predicted_class: str,
    confidence_pct: float | None,
    location: dict[str, str] | None,
    research_result: dict[str, Any],
    gemini_note: str,
) -> dict[str, Any]:
    meta = CLASS_CATALOG.get(predicted_class, {})
    loc_text, has_location = _format_location_context(location)
    loc = location or {}
    state = loc.get("state", "")
    district = loc.get("district", "")
    growth_stage = loc.get("growth_stage", "")

    if has_location:
        region_bits = [b for b in [loc.get("village"), district, state] if b]
        stage_bits = [b for b in [growth_stage, loc.get("sowing_season")] if b]
        location_note = (
            f"Tailored context: {', '.join(region_bits)}"
            + (f" ({', '.join(stage_bits)})" if stage_bits else "")
            + ". Confirm local cultivar resistance and KVK threshold advisories for your district."
        )
    else:
        location_note = (
            "General Indian wheat-crop guidance shown because no state/district was entered. "
            "Recommendations may vary by agro-climatic zone (NWPZ, NEPZ, CZ, PZ, NHZ); enter your location for localized context."
        )

    online_snippets = [
        s.get("excerpt") or s.get("snippet")
        for s in research_result.get("sources", [])[:3]
        if (s.get("excerpt") or s.get("snippet"))
    ]

    return {
        "predicted_class": predicted_class,
        "category": meta.get("category", "disease"),
        "scientific_name": meta.get("scientific_name", ""),
        "confidence_pct": confidence_pct,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_mode": "verified_fallback",
        "gemini_available": False,
        "gemini_status_message": gemini_note,
        "location_note": location_note,
        "diagnosis_summary": (
            f"{predicted_class} ({meta.get('scientific_name', '')}) was identified. "
            f"{meta.get('short_explanation', '')}"
        ),
        "symptoms_and_identification": meta.get("symptoms", []),
        "crop_impact": meta.get("crop_impact", ""),
        "immediate_action": meta.get("immediate_steps", []),
        "recommended_management": meta.get("cultural_ipm", []),
        "prevention": meta.get("prevention", []),
        "chemical_control": {
            "applicable": predicted_class != "Healthy",
            "summary": meta.get(
                "chemical_guidance",
                "Confirm any chemical option with your local Krishi Vigyan Kendra (KVK) or State Agriculture Department.",
            ),
            "verification_notice": (
                "No exact dosages or spray intervals are invented here. Always verify CIB&RC-approved product labels and local KVK recommendations."
            ),
        },
        "safety_precautions": meta.get("safety_precautions", []),
        "retrieved_highlights": online_snippets,
        "retrieval_status": research_result.get("retrieval_status", "unavailable"),
        "retrieval_message": research_result.get("message", ""),
        "sources": research_result.get("sources", []),
        "platform_links": build_platform_links(predicted_class, state=state, district=district),
        "disclaimer": (
            "Verified baseline wheat agronomy information + retrieved online sources (where reachable). "
            "AI summarization via Gemini was not used for this response."
        ),
    }


def _call_gemini_sync(prompt: str, api_key: str) -> dict[str, Any]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.25,
        ),
    )
    text = (response.text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:].strip()
    return json.loads(text)


async def generate_crop_advisory(
    *,
    predicted_class: str,
    confidence_pct: float | None,
    top_predictions: list[dict[str, Any]],
    location: dict[str, str] | None,
    research_result: dict[str, Any],
) -> dict[str, Any]:
    """Generate a farmer-friendly wheat advisory grounded in retrieved sources + Gemini."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _build_verified_fallback_advisory(
            predicted_class=predicted_class,
            confidence_pct=confidence_pct,
            location=location,
            research_result=research_result,
            gemini_note=(
                "GEMINI_API_KEY is not configured in environment variables. "
                "Displaying verified knowledge-base advisory and live retrieved references."
            ),
        )

    meta = CLASS_CATALOG.get(predicted_class, {})
    loc_text, has_location = _format_location_context(location)
    loc = location or {}
    sources = research_result.get("sources", [])

    sources_context = [
        {
            "title": s.get("title"),
            "source_name": s.get("source_name"),
            "published_date": s.get("published_date"),
            "url": s.get("url"),
            "content": s.get("excerpt") or s.get("snippet"),
        }
        for s in sources
    ]

    prompt = f"""
You are an expert Indian agricultural extension advisor assisting a wheat farmer.
Generate a clear, practical, farmer-friendly advisory in JSON ONLY (no markdown wrappers).

Classification result from YOLO11s-cls:
- Predicted class: {predicted_class} ({meta.get('scientific_name', '')})
- Category: {meta.get('category', 'disease')}
- Model confidence: {f"{confidence_pct:.2f}%" if confidence_pct is not None else "Manual reference lookup (no image classified)"} (IMPORTANT: confidence is classification certainty, NOT disease severity!)
- Top predictions: {json.dumps(top_predictions[:3])}

Farmer location & crop context:
- {loc_text}

Verified baseline facts for {predicted_class}:
- Explanation: {meta.get('short_explanation', '')}
- Symptoms: {json.dumps(meta.get('symptoms', []))}
- Crop impact: {meta.get('crop_impact', '')}
- Immediate steps: {json.dumps(meta.get('immediate_steps', []))}
- Cultural & IPM management: {json.dumps(meta.get('cultural_ipm', []))}
- Prevention: {json.dumps(meta.get('prevention', []))}
- Chemical guidance note: {meta.get('chemical_guidance', '')}
- Safety precautions: {json.dumps(meta.get('safety_precautions', []))}

Live retrieved online agricultural sources:
{json.dumps(sources_context, ensure_ascii=False)}

STRICT RULES:
1. Never invent pesticide dosages (g/L, ml/acre), spray frequencies, or unverified chemical names.
2. When chemical management is mentioned, reference only general active ingredients supported in the baseline/retrieved sources and explicitly instruct the farmer to verify exact CIB&RC label rates and eligibility with their nearest KVK or State Agriculture Department.
3. Do NOT fabricate citations or URLs. Refer only to sources present in the live retrieved list or clearly label general ICAR/KVK baseline guidance as baseline knowledge.
4. Keep language clear, practical, and easy for a farmer to follow.
5. Do NOT embed the numeric confidence percentage inside diagnosis_summary; prediction confidence is displayed separately in the UI.
6. Return valid JSON with EXACTLY these keys:
{{
  "diagnosis_summary": "2-3 sentence plain-language explanation of the detected wheat problem without repeating the confidence percentage",
  "symptoms_and_identification": ["3-4 concrete field symptoms to confirm visually"],
  "crop_impact": "1-2 sentences on potential impact on wheat yield/quality",
  "immediate_action": ["2-4 immediate steps farmer should take today"],
  "recommended_management": ["3-5 practical cultural and IPM actions"],
  "prevention": ["2-4 preventive steps for current/next season"],
  "chemical_control": {{
    "applicable": true or false,
    "summary": "Clear non-invented guidance on when/if chemical control applies and approved active classes if verified",
    "verification_notice": "Explicit reminder to confirm local dosage & CIB&RC approval with KVK/SAU"
  }},
  "safety_precautions": ["2-4 PPE, resistance-management, and restriction precautions"],
  "location_note": "How location/stage/season shapes this advice, or general Indian wheat-zone guidance note"
}}
"""
    try:
        parsed = await asyncio.to_thread(_call_gemini_sync, prompt, api_key)
        chem = parsed.get("chemical_control") or {}
        return {
            "predicted_class": predicted_class,
            "category": meta.get("category", "disease"),
            "scientific_name": meta.get("scientific_name", ""),
            "confidence_pct": confidence_pct,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generation_mode": "gemini_grounded",
            "gemini_available": True,
            "gemini_status_message": f"AI explanation synthesized by {GEMINI_MODEL} grounded in retrieved sources & ICAR baseline.",
            "location_note": parsed.get("location_note") or (
                "Tailored to entered field location." if has_location else "General Indian wheat guidance; regional advisories may vary."
            ),
            "diagnosis_summary": parsed.get("diagnosis_summary", meta.get("short_explanation", "")),
            "symptoms_and_identification": parsed.get("symptoms_and_identification") or meta.get("symptoms", []),
            "crop_impact": parsed.get("crop_impact") or meta.get("crop_impact", ""),
            "immediate_action": parsed.get("immediate_action") or meta.get("immediate_steps", []),
            "recommended_management": parsed.get("recommended_management") or meta.get("cultural_ipm", []),
            "prevention": parsed.get("prevention") or meta.get("prevention", []),
            "chemical_control": {
                "applicable": bool(chem.get("applicable", predicted_class != "Healthy")),
                "summary": chem.get("summary") or meta.get("chemical_guidance", ""),
                "verification_notice": chem.get("verification_notice") or (
                    "Verify exact product registration, dosage, and pre-harvest interval with your local KVK or State Agriculture Department."
                ),
            },
            "safety_precautions": parsed.get("safety_precautions") or meta.get("safety_precautions", []),
            "retrieved_highlights": [
                s.get("excerpt") or s.get("snippet")
                for s in sources[:3]
                if (s.get("excerpt") or s.get("snippet"))
            ],
            "retrieval_status": research_result.get("retrieval_status", "unavailable"),
            "retrieval_message": research_result.get("message", ""),
            "sources": sources,
            "platform_links": build_platform_links(
                predicted_class,
                state=loc.get("state", ""),
                district=loc.get("district", ""),
            ),
            "disclaimer": (
                "AI-generated explanation is synthesized from verified baseline agronomy and the retrieved online sources listed below. "
                "Always confirm field interventions with your local KVK or agricultural officer."
            ),
        }
    except Exception as exc:
        return _build_verified_fallback_advisory(
            predicted_class=predicted_class,
            confidence_pct=confidence_pct,
            location=location,
            research_result=research_result,
            gemini_note=(
                f"Gemini API could not be reached ({type(exc).__name__}). "
                "Showing verified knowledge-base advisory and live retrieved references instead."
            ),
        )
