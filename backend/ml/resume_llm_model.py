"""
Experimental Resume LLM Analyzer (sample module)
This is a prototype helper that uses Mistral chat completions to generate
structured resume feedback. It is not wired into production routes.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict

import httpx

from config import MISTRAL_API_BASE, MISTRAL_API_KEY, MISTRAL_MODEL


def _strip_markdown_fence(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_json_object(text: str) -> Dict[str, Any]:
    raw = _strip_markdown_fence(text)
    candidates = [raw]

    obj_match = re.search(r"\{[\s\S]*\}", raw)
    if obj_match:
        candidates.append(obj_match.group(0))

    for item in candidates:
        try:
            parsed = json.loads(item)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return {}


async def analyze_resume_with_mistral(resume_text: str, target_role: str = "software engineer") -> Dict[str, Any]:
    """
    Returns structured feedback for a resume text using Mistral.
    Safe fallback is returned when API key is missing or response is invalid.
    """
    if not resume_text.strip():
        return {
            "source": "validation",
            "error": "resume_text is empty",
        }

    if not MISTRAL_API_KEY:
        return {
            "source": "fallback",
            "ats_score": 0,
            "strengths": [],
            "missing_skills": [],
            "improvements": ["Set MISTRAL_API_KEY to enable LLM analysis"],
        }

    system_prompt = (
        "You are a senior ATS recruiter. Return ONLY valid JSON object."
    )
    user_prompt = (
        "Analyze this resume for target role: "
        f"{target_role}. "
        "Return exact JSON keys: "
        "{ats_score, strengths, missing_skills, improvements, summary}. "
        "Rules: ats_score must be 0-100 integer, arrays max 6 items.\n\n"
        f"Resume:\n{resume_text[:12000]}"
    )

    payload = {
        "model": MISTRAL_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 1000,
    }

    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{MISTRAL_API_BASE.rstrip('/')}/chat/completions",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
    except Exception as exc:
        return {
            "source": "fallback",
            "error": f"mistral_request_failed: {exc}",
            "ats_score": 0,
            "strengths": [],
            "missing_skills": [],
            "improvements": ["Could not reach Mistral API"],
        }

    parsed = _extract_json_object(str(content))
    if not parsed:
        return {
            "source": "fallback",
            "error": "invalid_json_from_mistral",
            "ats_score": 0,
            "strengths": [],
            "missing_skills": [],
            "improvements": ["Model response could not be parsed"],
        }

    return {
        "source": "mistral",
        "ats_score": int(parsed.get("ats_score", 0)) if str(parsed.get("ats_score", "")).isdigit() else 0,
        "strengths": list(parsed.get("strengths", []))[:6],
        "missing_skills": list(parsed.get("missing_skills", []))[:6],
        "improvements": list(parsed.get("improvements", []))[:6],
        "summary": str(parsed.get("summary", "")).strip(),
    }
