from fastapi import APIRouter, HTTPException
from typing import List, Optional
from ml.career_model import recommend_careers

router = APIRouter()

@router.post("/recommend")
async def get_recommendations(payload: dict):
    """Get career recommendations based on skills and interests"""
    skills = payload.get("skills", [])
    interests = payload.get("interests", [])
    user_id = payload.get("user_id")

    if not skills:
        raise HTTPException(status_code=400, detail="Please provide at least one skill")

    if not isinstance(skills, list):
        raise HTTPException(status_code=400, detail="Skills must be a list")

    result = recommend_careers(skills, interests)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return {"success": True, "data": result}

@router.get("/paths")
async def get_career_paths():
    """Get all available career paths"""
    from ml.career_model import CAREER_PATHS
    paths = [
        {
            "name": name,
            "avg_salary": data["avg_salary"],
            "growth": data["growth"],
            "difficulty": data["difficulty"],
            "description": data["description"],
            "timeline_months": data["timeline_months"]
        }
        for name, data in CAREER_PATHS.items()
    ]
    return {"success": True, "data": paths}

@router.get("/skills-taxonomy")
async def get_skills():
    """Return skills taxonomy for UI autocomplete"""
    from ml.resume_model import TECH_SKILLS
    return {"success": True, "data": TECH_SKILLS}
