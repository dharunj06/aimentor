from fastapi import APIRouter
import random
from datetime import datetime, timedelta

from routers.planner import compute_weekly_evaluation
from routers.resume import resume_profile_store
from ml.job_match_model import recommend_from_resume_text

router = APIRouter()


def _job_section_for_user(user_id: str) -> dict:
    profile = resume_profile_store.get(user_id)
    if not profile or not profile.get("last_text"):
        return {
            "status": "resume_needed",
            "message": "Upload your resume to unlock personalized internship and job matches.",
            "resume_detected": False,
            "total_matches": 0,
            "top_matches": [],
            "suggested_actions": [
                "Upload your latest resume in Resume Analyzer.",
                "Add 8+ skills and project impact points for better match quality.",
            ],
        }

    latest = profile.get("latest_opportunities")
    if not latest:
        latest = recommend_from_resume_text(profile.get("last_text", ""), top_k=10)
        profile["latest_opportunities"] = latest
        resume_profile_store[user_id] = profile

    return {
        "status": latest.get("status", "ok"),
        "message": "Top internship and job recommendations based on your resume.",
        "resume_detected": True,
        "total_matches": len(latest.get("matches", [])),
        "top_matches": latest.get("matches", [])[:6],
        "suggested_actions": latest.get("suggested_actions", []),
        "profile_summary": latest.get("summary", {}),
    }

@router.get("/summary")
async def get_dashboard_summary(user_id: str = "demo"):
    """Get full dashboard summary for a user"""
    weekly_eval = compute_weekly_evaluation(user_id)
    job_recommendations = _job_section_for_user(user_id)

    return {
        "success": True,
        "data": {
            "user_id": user_id,
            "overview": {
                "productivity_score": round(random.uniform(62, 88), 1),
                "ats_score": round(random.uniform(55, 82), 1),
                "github_score": round(random.uniform(45, 78), 1),
                "career_readiness": round(random.uniform(40, 75), 1),
                "cognitive_score": round(random.uniform(65, 90), 1),
            },
            "weekly_activity": [
                {"day": (datetime.now() - timedelta(days=6-i)).strftime("%a"),
                 "productivity": round(random.uniform(50, 95), 1),
                 "study_hours": round(random.uniform(2, 8), 1)}
                for i in range(7)
            ],
            "recent_achievements": [
                {"title": "7-Day Streak! 🔥", "date": "Today", "type": "streak"},
                {"title": "Resume Score: 78/100", "date": "Yesterday", "type": "resume"},
                {"title": "Memory Game: 850pts", "date": "2 days ago", "type": "game"},
                {"title": "New Career Match: ML Engineer", "date": "3 days ago", "type": "career"},
            ],
            "top_skills": ["Python", "Machine Learning", "React", "SQL", "Docker"],
            "skill_gaps": ["Kubernetes", "GraphQL", "MLOps"],
            "weekly_evaluation": weekly_eval,
            "job_internship_recommendations": job_recommendations,
            "motivational_quote": random.choice([
                "Every expert was once a beginner. Keep going! 🚀",
                "Consistency beats talent every time. Show up daily! 💪",
                "Your future self will thank you for the work you do today! ⭐",
                "Small progress every day adds up to big results! 📈",
                "The best investment you can make is in yourself! 🧠"
            ])
        }
    }


@router.get("/weekly-test-plan")
async def get_weekly_test_plan(user_id: str = "demo"):
    """Get weekly test, evaluation, and next-week suggested plan as a dedicated feature endpoint."""
    weekly_eval = compute_weekly_evaluation(user_id)
    return {
        "success": True,
        "data": {
            "user_id": user_id,
            "weekly_evaluation": weekly_eval,
        },
    }


@router.get("/job-finder")
async def get_job_finder(user_id: str = "demo"):
    """Get resume-based internship and job finder recommendations as a dedicated feature endpoint."""
    job_recommendations = _job_section_for_user(user_id)
    return {
        "success": True,
        "data": {
            "user_id": user_id,
            "job_internship_recommendations": job_recommendations,
        },
    }

@router.get("/stats")
async def get_stats():
    """Platform-wide stats"""
    return {
        "success": True,
        "data": {
            "total_users": 1247,
            "resumes_analyzed": 3891,
            "github_profiles_scored": 2104,
            "career_plans_generated": 987,
            "games_played": 15632
        }
    }
