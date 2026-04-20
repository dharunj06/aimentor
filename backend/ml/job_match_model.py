"""
Resume-to-Opportunity Matching Model
- Uses LIVE market sources (Remotive + optional Adzuna) for real jobs/internships.
- Ranks results with TF-IDF similarity + skill overlap.
- Optionally reranks top matches with Mistral if API key is configured.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import (
    ADZUNA_APP_ID,
    ADZUNA_APP_KEY,
    ADZUNA_COUNTRY,
    MISTRAL_API_BASE,
    MISTRAL_API_KEY,
    MISTRAL_MODEL,
)


ROLE_SKILLS: Dict[str, List[str]] = {
    "software_engineer": ["python", "java", "javascript", "data structures", "algorithms", "api", "git", "sql"],
    "frontend_engineer": ["javascript", "typescript", "react", "css", "html", "vite", "testing", "ui"],
    "backend_engineer": ["python", "java", "nodejs", "api", "fastapi", "database", "redis", "docker"],
    "data_scientist": ["python", "pandas", "numpy", "statistics", "machine learning", "sql", "visualization"],
    "ml_engineer": ["python", "pytorch", "tensorflow", "mlops", "docker", "api", "feature engineering"],
    "devops_engineer": ["aws", "azure", "docker", "kubernetes", "ci/cd", "linux", "terraform", "monitoring"],
    "qa_engineer": ["testing", "selenium", "api testing", "pytest", "automation", "bug tracking"],
    "product_analyst": ["sql", "excel", "python", "analytics", "dashboard", "communication", "a/b testing"],
}

ALL_SKILLS = sorted({skill for skills in ROLE_SKILLS.values() for skill in skills})

DEFAULT_FETCH_LIMIT = 80
CACHE_TTL_SECONDS = 10 * 60
ARTIFACT_DIR = Path(__file__).resolve().parent / ".artifacts"
ARTIFACT_FILE = ARTIFACT_DIR / "job_live_index.joblib"
DEFAULT_TARGET_COUNTRY = "india" if (ADZUNA_COUNTRY or "").lower() == "in" else (ADZUNA_COUNTRY or "india").lower()

_live_cache: Dict[str, Any] = {
    "ts": 0.0,
    "items": [],
}


def _extract_experience_years(text: str) -> float:
    text = text.lower()
    patterns = [
        r"(\d+)\+?\s*years?\s*(?:of\s*)?experience",
        r"experience\s*(?:of\s*)?(\d+)\+?\s*years?",
        r"(\d+)\s*yrs?\s*(?:of\s*)?(?:exp|experience)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return float(match.group(1))
    return 0.0


def _extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    return [skill for skill in ALL_SKILLS if skill in text_lower]


def _normalize_type(title: str, category: str = "") -> str:
    hay = f"{title} {category}".lower()
    return "internship" if "intern" in hay else "job"


def _safe_text(value: Any) -> str:
    return str(value or "").strip()


def _parse_salary_from_remotive(raw: Dict[str, Any]) -> str | None:
    salary = _safe_text(raw.get("salary"))
    return salary or None


def _country_normalized(country: str | None) -> str:
    c = _safe_text(country).lower()
    if c in {"in", "india"}:
        return "india"
    return c or DEFAULT_TARGET_COUNTRY


def _location_matches_country(location_text: str, country: str) -> bool:
    hay = _safe_text(location_text).lower()
    target = _country_normalized(country)
    if not hay:
        return False

    # Accept global-remote roles as eligible for India users.
    if target == "india" and any(token in hay for token in ["worldwide", "global", "anywhere"]):
        return True

    if target in hay:
        return True

    if target == "india":
        india_city_tokens = [
            "bengaluru", "bangalore", "hyderabad", "pune", "mumbai", "delhi", "noida",
            "gurugram", "gurgaon", "chennai", "kolkata", "ahmedabad", "india",
        ]
        return any(token in hay for token in india_city_tokens)

    return False


def _fetch_remotive(limit: int = 60, country: str = DEFAULT_TARGET_COUNTRY) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0) as client:
            # One broad fetch; we filter/rank locally.
            resp = client.get("https://remotive.com/api/remote-jobs", params={"limit": max(30, min(limit, 200))})
            if resp.status_code != 200:
                return items
            data = resp.json()
            jobs = data.get("jobs", []) if isinstance(data, dict) else []

            for j in jobs:
                title = _safe_text(j.get("title"))
                company = _safe_text(j.get("company_name")) or "Unknown"
                description = _safe_text(j.get("description"))
                category = _safe_text(j.get("category"))
                candidate_location = _safe_text(j.get("candidate_required_location"))
                job_type = _normalize_type(title, category)
                skills = _extract_skills(f"{title} {description} {category}")

                if country and not _location_matches_country(candidate_location or "Remote", country):
                    continue

                items.append(
                    {
                        "id": f"remotive_{j.get('id')}",
                        "title": title,
                        "company": company,
                        "location": candidate_location or "Remote",
                        "type": job_type,
                        "experience_required_years": 0 if job_type == "internship" else 1,
                        "required_skills": skills[:10],
                        "description": description,
                        "salary": _parse_salary_from_remotive(j),
                        "stipend": None,
                        "source": "remotive",
                        "apply_url": _safe_text(j.get("url")) or _safe_text(j.get("job_url")),
                        "published_at": _safe_text(j.get("publication_date")),
                    }
                )
    except Exception:
        return items

    return items


def _fetch_adzuna(limit: int = 40, country: str = DEFAULT_TARGET_COUNTRY) -> List[Dict[str, Any]]:
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        return []

    items: List[Dict[str, Any]] = []
    per_page = min(50, max(20, limit))
    try:
        with httpx.Client(timeout=15.0) as client:
            country_code = "in" if _country_normalized(country) == "india" else (ADZUNA_COUNTRY or "in")
            resp = client.get(
                f"https://api.adzuna.com/v1/api/jobs/{country_code}/search/1",
                params={
                    "app_id": ADZUNA_APP_ID,
                    "app_key": ADZUNA_APP_KEY,
                    "results_per_page": per_page,
                    "what": "software developer OR data scientist OR machine learning",
                    "content-type": "application/json",
                },
            )
            if resp.status_code != 200:
                return items
            data = resp.json()
            results = data.get("results", []) if isinstance(data, dict) else []

            for j in results:
                title = _safe_text(j.get("title"))
                company = _safe_text((j.get("company") or {}).get("display_name")) or "Unknown"
                loc = _safe_text((j.get("location") or {}).get("display_name")) or "Unknown"
                description = _safe_text(j.get("description"))
                job_type = _normalize_type(title)
                skills = _extract_skills(f"{title} {description}")

                salary_min = j.get("salary_min")
                salary_max = j.get("salary_max")
                salary = None
                if salary_min or salary_max:
                    salary = f"{int(salary_min or 0):,} - {int(salary_max or 0):,}"

                items.append(
                    {
                        "id": f"adzuna_{j.get('id')}",
                        "title": title,
                        "company": company,
                        "location": loc,
                        "type": job_type,
                        "experience_required_years": 0 if job_type == "internship" else 1,
                        "required_skills": skills[:10],
                        "description": description,
                        "salary": salary,
                        "stipend": None,
                        "source": "adzuna",
                        "apply_url": _safe_text(j.get("redirect_url")),
                        "published_at": _safe_text(j.get("created")),
                    }
                )
    except Exception:
        return items

    return items


def _dedupe_opportunities(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique = []
    for item in items:
        key = (
            _safe_text(item.get("title")).lower(),
            _safe_text(item.get("company")).lower(),
            _safe_text(item.get("source")).lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _fetch_live_opportunities(
    limit: int = DEFAULT_FETCH_LIMIT,
    force_refresh: bool = False,
    country: str = DEFAULT_TARGET_COUNTRY,
) -> List[Dict[str, Any]]:
    now = time.time()
    if not force_refresh and _live_cache["items"] and (now - float(_live_cache["ts"])) < CACHE_TTL_SECONDS:
        return _live_cache["items"]

    remotive_items = _fetch_remotive(limit=limit, country=country)
    adzuna_items = _fetch_adzuna(limit=max(20, limit // 2), country=country)

    merged = _dedupe_opportunities(remotive_items + adzuna_items)
    _live_cache["items"] = merged
    _live_cache["ts"] = now
    return merged


def _mistral_rerank(resume_text: str, opportunities: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    if not MISTRAL_API_KEY or not opportunities:
        return {}

    compact = [
        {
            "id": item["id"],
            "title": item.get("title", ""),
            "company": item.get("company", ""),
            "type": item.get("type", "job"),
            "location": item.get("location", ""),
            "required_skills": item.get("required_skills", []),
            "description": _safe_text(item.get("description", ""))[:500],
        }
        for item in opportunities[:15]
    ]

    prompt = {
        "resume_text": resume_text[:4000],
        "opportunities": compact,
        "task": (
            "Rerank opportunities for best fit. Return strict JSON with this shape: "
            "{'rankings':[{'id':'<id>','score':0-100,'reason':'short reason'}]}"
        ),
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            resp = client.post(
                f"{MISTRAL_API_BASE.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {MISTRAL_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MISTRAL_MODEL,
                    "temperature": 0.2,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a job matching assistant. Always output valid JSON only.",
                        },
                        {
                            "role": "user",
                            "content": json.dumps(prompt),
                        },
                    ],
                },
            )
            if resp.status_code >= 300:
                return {}
            data = resp.json()
            content = (
                ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
                if isinstance(data, dict)
                else None
            )
            if not content:
                return {}

            parsed = json.loads(content)
            rankings = parsed.get("rankings", []) if isinstance(parsed, dict) else []
            mapped = {}
            for row in rankings:
                rid = _safe_text((row or {}).get("id"))
                if not rid:
                    continue
                mapped[rid] = {
                    "ai_score": float((row or {}).get("score", 0)),
                    "ai_reason": _safe_text((row or {}).get("reason", ""))[:220],
                }
            return mapped
    except Exception:
        return {}


def _predict_roles(profile_skills: List[str]) -> List[Dict[str, Any]]:
    if not profile_skills:
        return []

    preds = []
    skill_set = set(profile_skills)
    for role, required in ROLE_SKILLS.items():
        overlap = len(skill_set & set(required))
        conf = round((overlap / max(1, len(required))) * 100, 1)
        preds.append({"role": role, "confidence": conf})
    preds.sort(key=lambda x: x["confidence"], reverse=True)
    return preds[:3]


def recommend_from_resume_text(
    resume_text: str,
    top_k: int = 12,
    corpus_size: int = 0,
    country: str = DEFAULT_TARGET_COUNTRY,
) -> Dict[str, Any]:
    text = resume_text.strip()
    if len(text) < 40:
        return {
            "status": "insufficient_resume",
            "message": "Resume text is too short to compute reliable matches.",
            "matches": [],
            "summary": {},
        }

    profile_skills = _extract_skills(text)
    exp_years = _extract_experience_years(text)

    normalized_country = _country_normalized(country)
    opportunities = _fetch_live_opportunities(limit=max(50, top_k * 6), country=normalized_country)
    if not opportunities:
        return {
            "status": "no_live_data",
            "message": "No live opportunities fetched right now. Check network or provider credentials.",
            "matches": [],
            "summary": {
                "profile_skills_count": len(profile_skills),
                "experience_years": exp_years,
                "mistral_enabled": bool(MISTRAL_API_KEY),
                "target_country": normalized_country,
            },
        }

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=12000, min_df=1)
    opp_texts = [f"{o['title']} {o['description']} {' '.join(o.get('required_skills', []))}" for o in opportunities]
    corpus = [text] + opp_texts
    x = vectorizer.fit_transform(corpus)
    x_resume = x[0:1]
    x_opp = x[1:]
    semantic_scores = cosine_similarity(x_resume, x_opp)[0]

    ranked = []
    for idx, opp in enumerate(opportunities):
        required = opp.get("required_skills", []) or []
        skill_overlap = len(set(profile_skills) & set(required))
        skill_ratio = skill_overlap / max(1, len(required))
        exp_required = float(opp.get("experience_required_years", 0) or 0)
        exp_fit = 1.0 if exp_years >= exp_required else 0.55

        base_score = (0.60 * float(semantic_scores[idx])) + (0.30 * skill_ratio) + (0.10 * exp_fit)
        ranked.append(
            {
                **opp,
                "match_score": round(min(100.0, base_score * 100), 1),
                "matched_skills": sorted(list(set(profile_skills) & set(required))),
                "missing_skills": sorted(list(set(required) - set(profile_skills))),
                "base_score": round(base_score * 100, 1),
            }
        )

    ranked.sort(key=lambda x: x["match_score"], reverse=True)

    # Mistral rerank on top candidates only to keep calls fast and cheap.
    candidate_slice = ranked[: min(15, len(ranked))]
    ai_scores = _mistral_rerank(text, candidate_slice)
    if ai_scores:
        for item in ranked:
            ai = ai_scores.get(item["id"])
            if not ai:
                continue
            blended = (0.70 * float(item["match_score"])) + (0.30 * float(ai["ai_score"]))
            item["ai_score"] = round(float(ai["ai_score"]), 1)
            item["ai_reason"] = ai["ai_reason"]
            item["match_score"] = round(blended, 1)
        ranked.sort(key=lambda x: x["match_score"], reverse=True)

    top = ranked[: max(6, min(top_k, 25))]
    internships = [x for x in top if x.get("type") == "internship"]
    jobs = [x for x in top if x.get("type") == "job"]

    profile_strength = "high" if (len(profile_skills) >= 8 and exp_years >= 1) else ("medium" if len(profile_skills) >= 5 else "early")
    sources = sorted(list({x.get("source", "unknown") for x in top}))

    return {
        "status": "ok",
        "summary": {
            "profile_skills_count": len(profile_skills),
            "experience_years": exp_years,
            "profile_strength": profile_strength,
            "top_role_predictions": _predict_roles(profile_skills),
            "live_sources": sources,
            "mistral_enabled": bool(MISTRAL_API_KEY),
            "target_country": normalized_country,
        },
        "matches": top,
        "internships": internships,
        "jobs": jobs,
        "suggested_actions": [
            "Apply to top 3 matches and customize your resume summary for each role.",
            "Cover the top missing skills shown in your best 5 matches.",
            "Use referral outreach for roles with 80%+ match score.",
        ],
    }


def train_large_dataset_model(
    sample_size: int = 400,
    force_retrain: bool = True,
    country: str = DEFAULT_TARGET_COUNTRY,
) -> Dict[str, Any]:
    """
    Build a lightweight index from LIVE opportunities.
    This replaces synthetic training and stores only real-market data features.
    """
    normalized_country = _country_normalized(country)
    opportunities = _fetch_live_opportunities(
        limit=max(80, min(sample_size, 600)),
        force_refresh=force_retrain,
        country=normalized_country,
    )
    if not opportunities:
        return {
            "trained": False,
            "message": "No live opportunities available to index.",
            "sample_size": 0,
        }

    docs = [f"{o['title']} {o['description']} {' '.join(o.get('required_skills', []))}" for o in opportunities]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=10000, min_df=1)
    matrix = vectorizer.fit_transform(docs)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "created_at": int(time.time()),
        "count": len(opportunities),
        "sources": sorted(list({o.get("source", "unknown") for o in opportunities})),
        "vectorizer": vectorizer,
        "matrix_shape": matrix.shape,
    }
    joblib.dump(artifact, ARTIFACT_FILE)

    return {
        "trained": True,
        "sample_size": len(opportunities),
        "artifact_file": str(ARTIFACT_FILE),
        "sources": artifact["sources"],
        "target_country": normalized_country,
        "message": "Live opportunity index refreshed successfully.",
    }


def get_market_opportunities(
    kind: str = "all",
    limit: int = 24,
    corpus_size: int = 0,
    country: str = DEFAULT_TARGET_COUNTRY,
) -> Dict[str, Any]:
    """Return real market opportunities from live providers (no synthetic records)."""
    normalized_country = _country_normalized(country)
    opportunities = _fetch_live_opportunities(limit=max(50, limit * 3), country=normalized_country)

    kind_normalized = (kind or "all").strip().lower()
    if kind_normalized in {"job", "jobs"}:
        filtered = [o for o in opportunities if o.get("type") == "job"]
    elif kind_normalized in {"intern", "internship", "internships"}:
        filtered = [o for o in opportunities if o.get("type") == "internship"]
    else:
        filtered = opportunities

    limited = filtered[: max(6, min(limit, 60))]
    return {
        "status": "ok" if limited else "empty",
        "kind": kind_normalized,
        "total": len(limited),
        "matches": limited,
        "live_sources": sorted(list({o.get("source", "unknown") for o in limited})),
        "mistral_enabled": bool(MISTRAL_API_KEY),
        "target_country": normalized_country,
    }
