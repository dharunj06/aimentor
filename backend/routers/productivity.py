from fastapi import APIRouter, HTTPException
from typing import Optional, List
from ml.productivity_model import predict_productivity, generate_weekly_data
from models.schemas import ProductivityEntry
from datetime import datetime

router = APIRouter()

# In-memory productivity log (replace with MongoDB in production)
productivity_logs: List[dict] = []

@router.post("/predict")
async def predict(data: dict):
    """Predict productivity score from user input"""
    required = ["study_hours", "tasks_completed", "break_time", "focus_score"]
    for field in required:
        if field not in data:
            raise HTTPException(status_code=400, detail=f"Missing field: {field}")
    
    study_hours = float(data.get("study_hours", 0))
    tasks = int(data.get("tasks_completed", 0))
    break_time = float(data.get("break_time", 0))
    focus = float(data.get("focus_score", 50))
    consistency = int(data.get("consistency_days", 1))
    user_id = data.get("user_id", "anonymous")

    if study_hours < 0 or study_hours > 24:
        raise HTTPException(status_code=400, detail="Study hours must be between 0 and 24")
    if focus < 0 or focus > 100:
        raise HTTPException(status_code=400, detail="Focus score must be between 0 and 100")

    result = predict_productivity({
        "study_hours": study_hours,
        "tasks_completed": tasks,
        "break_time": break_time,
        "focus_score": focus,
        "consistency_days": consistency
    })

    # Log it
    log_entry = {
        "user_id": user_id,
        "date": datetime.utcnow().isoformat(),
        "input": data,
        "result": result
    }
    productivity_logs.append(log_entry)
    if len(productivity_logs) > 1000:
        productivity_logs.pop(0)  # Rolling window

    weekly = generate_weekly_data(result["productivity_score"])
    result["weekly_trend_data"] = weekly

    return {"success": True, "data": result}

@router.get("/history/{user_id}")
async def get_history(user_id: str, limit: int = 14):
    """Get productivity history for a user"""
    user_logs = [l for l in productivity_logs if l["user_id"] == user_id]
    user_logs = user_logs[-limit:]
    return {"success": True, "data": user_logs, "count": len(user_logs)}

@router.get("/weekly/{user_id}")
async def get_weekly(user_id: str):
    """Get weekly productivity summary"""
    user_logs = [l for l in productivity_logs if l["user_id"] == user_id][-7:]
    if not user_logs:
        # Return demo data
        demo_data = generate_weekly_data(65)
        return {"success": True, "data": demo_data, "is_demo": True}
    
    weekly = [
        {
            "day": l["date"][:10],
            "score": l["result"]["productivity_score"],
            "label": l["result"]["label"]
        }
        for l in user_logs
    ]
    return {"success": True, "data": weekly}

@router.get("/leaderboard")
async def get_leaderboard():
    """Get top performers leaderboard (demo data)"""
    import random
    names = ["Alex K.", "Maria S.", "John D.", "Priya R.", "Daniel W.",
             "Fatima A.", "Carlos M.", "Yuki T.", "Aarav P.", "Sofia L."]
    leaderboard = sorted([
        {"rank": i+1, "name": n, "score": round(random.uniform(72, 98), 1), "streak": random.randint(3, 30)}
        for i, n in enumerate(names)
    ], key=lambda x: x["score"], reverse=True)
    for i, entry in enumerate(leaderboard):
        entry["rank"] = i + 1
    return {"success": True, "data": leaderboard}
