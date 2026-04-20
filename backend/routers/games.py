from fastapi import APIRouter, HTTPException
from typing import List
from datetime import datetime
import random

router = APIRouter()

# In-memory game scores
game_scores: List[dict] = []

GAME_CONFIGS = {
    "memory": {
        "name": "Memory Matrix",
        "description": "Test your short-term memory by matching patterns",
        "cognitive_metrics": ["memory", "attention"],
        "max_score": 1000
    },
    "reaction": {
        "name": "Reaction Speed",
        "description": "Measure your reaction time to visual stimuli",
        "cognitive_metrics": ["focus", "speed"],
        "max_score": 100
    },
    "pattern": {
        "name": "Pattern Recognition",
        "description": "Identify hidden patterns in sequences",
        "cognitive_metrics": ["logic", "pattern recognition"],
        "max_score": 500
    },
    "math": {
        "name": "Mental Math Sprint",
        "description": "Solve arithmetic problems against the clock",
        "cognitive_metrics": ["numeracy", "speed", "logic"],
        "max_score": 300
    },
    "word": {
        "name": "Word Association",
        "description": "Connect words by hidden semantic links",
        "cognitive_metrics": ["vocabulary", "creativity"],
        "max_score": 200
    }
}

def calculate_cognitive_score(game_type: str, score: int, duration: int) -> dict:
    """Map game performance to cognitive metrics"""
    config = GAME_CONFIGS.get(game_type, {})
    max_score = config.get("max_score", 100)
    performance = min(score / max_score, 1.0)

    base = round(performance * 100, 1)
    time_bonus = max(0, 1 - (duration / 120)) * 10  # bonus for speed

    cognitive_map = {
        "memory": {"Memory Score": base, "Attention": round(base * 0.85, 1)},
        "reaction": {"Focus Score": base, "Reaction Speed": round(base + time_bonus, 1)},
        "pattern": {"Logic Score": base, "IQ Indicator": round(base * 0.9, 1)},
        "math": {"Numeracy": base, "Logic Score": round(base * 0.8, 1), "Speed": round(time_bonus * 5, 1)},
        "word": {"Vocabulary": base, "Creativity": round(base * 0.75, 1)}
    }
    return cognitive_map.get(game_type, {"General Score": base})

@router.post("/score")
async def submit_score(payload: dict):
    """Submit a game score"""
    required = ["game_type", "score", "duration_seconds"]
    for f in required:
        if f not in payload:
            raise HTTPException(status_code=400, detail=f"Missing: {f}")

    game_type = payload["game_type"]
    if game_type not in GAME_CONFIGS:
        raise HTTPException(status_code=400, detail=f"Unknown game type: {game_type}")

    score = int(payload["score"])
    duration = int(payload["duration_seconds"])
    user_id = payload.get("user_id", "anonymous")

    cognitive = calculate_cognitive_score(game_type, score, duration)

    entry = {
        "user_id": user_id,
        "game_type": game_type,
        "game_name": GAME_CONFIGS[game_type]["name"],
        "score": score,
        "duration_seconds": duration,
        "cognitive_metrics": cognitive,
        "played_at": datetime.utcnow().isoformat()
    }
    game_scores.append(entry)

    return {
        "success": True,
        "data": {
            "score": score,
            "cognitive_metrics": cognitive,
            "percentile": random.randint(60, 95),
            "message": "Score recorded! Great performance! 🎮"
        }
    }

@router.get("/leaderboard/{game_type}")
async def get_leaderboard(game_type: str):
    """Get top scores for a specific game"""
    game_data = [s for s in game_scores if s["game_type"] == game_type]
    game_data.sort(key=lambda x: x["score"], reverse=True)

    # Add some demo entries if empty
    if not game_data:
        config = GAME_CONFIGS.get(game_type, {})
        max_s = config.get("max_score", 100)
        names = ["Alex", "Priya", "Carlos", "Yuki", "Maria"]
        game_data = [
            {"rank": i+1, "name": n, "score": random.randint(int(max_s*0.5), max_s),
             "game_name": config.get("name", game_type)}
            for i, n in enumerate(names)
        ]
        game_data.sort(key=lambda x: x["score"], reverse=True)
        for i, e in enumerate(game_data):
            e["rank"] = i + 1

    return {"success": True, "data": game_data[:10]}

@router.get("/user/{user_id}/cognitive")
async def get_cognitive_summary(user_id: str):
    """Get aggregated cognitive scores for a user"""
    user_games = [s for s in game_scores if s["user_id"] == user_id]
    
    if not user_games:
        # Return demo data
        return {
            "success": True,
            "data": {
                "memory_score": random.randint(60, 90),
                "logic_score": random.randint(55, 88),
                "focus_score": random.randint(65, 92),
                "speed_score": random.randint(50, 85),
                "games_played": 0,
                "is_demo": True
            }
        }

    all_metrics = {}
    for g in user_games:
        for key, val in g["cognitive_metrics"].items():
            if key not in all_metrics:
                all_metrics[key] = []
            all_metrics[key].append(val)

    averaged = {k: round(sum(v)/len(v), 1) for k, v in all_metrics.items()}
    return {
        "success": True,
        "data": {**averaged, "games_played": len(user_games)}
    }

@router.get("/catalog")
async def get_game_catalog():
    """Return all available games"""
    return {"success": True, "data": GAME_CONFIGS}
