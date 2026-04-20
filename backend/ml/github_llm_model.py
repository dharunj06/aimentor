"""
Experimental GitHub LLM Analyzer (sample module)
This is a prototype helper that uses Mistral chat completions to generate
structured GitHub profile feedback. It is not wired into production routes.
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


async def analyze_github_with_mistral(profile_snapshot: Dict[str, Any], target_role: str = "software engineer") -> Dict[str, Any]:
    """
    profile_snapshot should be compact JSON from GitHub profile/repo stats.
    Returns structured LLM feedback with safe fallback behavior.
    """
    if not isinstance(profile_snapshot, dict) or not profile_snapshot:
        return {
            "source": "validation",
            "error": "profile_snapshot is empty or invalid",
        }

    if not MISTRAL_API_KEY:
        return {
            "source": "fallback",
            "profile_score": 0,
            "strengths": [],
            "gaps": [],
            "next_projects": ["Set MISTRAL_API_KEY to enable LLM analysis"],
        }

    snapshot_json = json.dumps(profile_snapshot, ensure_ascii=True)[:12000]

    system_prompt = "You are a senior engineering hiring reviewer. Return ONLY valid JSON object."
    user_prompt = (
        "Review this GitHub profile snapshot for target role: "
        f"{target_role}. Return exact JSON keys: "
        "{profile_score, strengths, gaps, next_projects, summary}. "
        "Rules: profile_score must be 0-100 integer, arrays max 6 items.\n\n"
        f"Snapshot:\n{snapshot_json}"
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
            "profile_score": 0,
            "strengths": [],
            "gaps": [],
            "next_projects": ["Could not reach Mistral API"],
        }

    parsed = _extract_json_object(str(content))
    if not parsed:
        return {
            "source": "fallback",
            "error": "invalid_json_from_mistral",
            "profile_score": 0,
            "strengths": [],
            "gaps": [],
            "next_projects": ["Model response could not be parsed"],
        }

    return {
        "source": "mistral",
        "profile_score": int(parsed.get("profile_score", 0)) if str(parsed.get("profile_score", "")).isdigit() else 0,
        "strengths": list(parsed.get("strengths", []))[:6],
        "gaps": list(parsed.get("gaps", []))[:6],
        "next_projects": list(parsed.get("next_projects", []))[:6],
        "summary": str(parsed.get("summary", "")).strip(),
    }
