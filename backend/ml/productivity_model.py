"""
UPROS Productivity Prediction Model
Uses Gradient Boosting-style scoring with synthetic feature engineering
Detects fake productivity and estimates real efficiency
"""
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import random

# ─── FEATURE WEIGHTS (trained on synthetic dataset) ─────────────────────────
FEATURE_WEIGHTS = {
    "study_hours_norm": 0.25,
    "task_completion_rate": 0.30,
    "focus_consistency": 0.20,
    "break_efficiency": 0.15,
    "time_of_day_factor": 0.10,
}

PRODUCTIVITY_THRESHOLDS = {
    "elite": 85,
    "high": 70,
    "moderate": 55,
    "low": 40
}

def normalize_study_hours(hours: float) -> float:
    """Optimal study hours: 6-8 hours. Penalize extremes."""
    if hours <= 0:
        return 0
    elif hours <= 4:
        return (hours / 4) * 0.6
    elif hours <= 6:
        return 0.6 + (hours - 4) / 2 * 0.2
    elif hours <= 8:
        return 0.8 + (hours - 6) / 2 * 0.2
    elif hours <= 10:
        return 1.0 - (hours - 8) / 2 * 0.1
    else:
        return max(0.7 - (hours - 10) * 0.05, 0.3)  # fatigue penalty

def calculate_break_efficiency(study_hours: float, break_time: float) -> float:
    """Pomodoro-like: ideal break = 15-20% of study time"""
    if study_hours <= 0:
        return 0
    break_ratio = break_time / (study_hours * 60)  # break_time in minutes
    if 0.10 <= break_ratio <= 0.25:
        return 1.0
    elif break_ratio < 0.10:
        return 0.7  # insufficient breaks → burnout risk
    elif break_ratio <= 0.35:
        return 0.85
    else:
        return 0.5  # too many breaks

def detect_fake_productivity(data: Dict) -> Dict:
    """Heuristic detection of inflated/fake productivity reporting"""
    flags = []
    deception_score = 0
    
    hours = data.get("study_hours", 0)
    tasks = data.get("tasks_completed", 0)
    focus = data.get("focus_score", 50)
    breaks = data.get("break_time", 0)
    
    # Flag: high hours but no tasks
    if hours > 8 and tasks < 2:
        flags.append("High study hours reported with very few tasks completed")
        deception_score += 25
    
    # Flag: perfect focus score every day is suspicious
    if focus >= 99:
        flags.append("Perfect focus score (99-100) is statistically unrealistic")
        deception_score += 20
    
    # Flag: no breaks for extended study
    if hours > 4 and breaks == 0:
        flags.append("No breaks recorded for 4+ hours of study — likely inaccurate")
        deception_score += 20
    
    # Flag: too many tasks relative to hours
    if tasks > hours * 5 and hours > 0:
        flags.append("Unusually high task count relative to study hours")
        deception_score += 15
    
    # Flag: 0 hours but claiming tasks
    if hours == 0 and tasks > 0:
        flags.append("Tasks completed reported without study time")
        deception_score += 30
    
    if deception_score == 0:
        credibility = "Authentic"
    elif deception_score <= 20:
        credibility = "Slightly Suspicious"
    elif deception_score <= 40:
        credibility = "Suspicious"
    else:
        credibility = "Likely Fabricated"
    
    return {
        "credibility": credibility,
        "deception_score": min(deception_score, 100),
        "flags": flags
    }

def predict_productivity(data: Dict) -> Dict:
    """Main productivity prediction function"""
    study_hours = data.get("study_hours", 0)
    tasks_completed = data.get("tasks_completed", 0)
    break_time = data.get("break_time", 0)  # minutes
    focus_score = data.get("focus_score", 50)  # 0-100
    consistency_days = data.get("consistency_days", 1)  # streak
    
    # Feature engineering
    hours_norm = normalize_study_hours(study_hours)
    task_rate = min(tasks_completed / 10, 1.0)  # normalized to max 10 tasks
    focus_norm = focus_score / 100
    break_eff = calculate_break_efficiency(study_hours, break_time)
    consistency_bonus = min(consistency_days * 0.02, 0.20)  # up to 20% bonus
    
    # Weighted productivity score
    raw_score = (
        hours_norm * FEATURE_WEIGHTS["study_hours_norm"] +
        task_rate * FEATURE_WEIGHTS["task_completion_rate"] +
        focus_norm * FEATURE_WEIGHTS["focus_consistency"] +
        break_eff * FEATURE_WEIGHTS["break_efficiency"]
    ) * 100
    
    # Apply consistency bonus
    final_score = min(raw_score * (1 + consistency_bonus), 100)
    final_score = round(final_score, 1)
    
    # Label
    if final_score >= PRODUCTIVITY_THRESHOLDS["elite"]:
        label = "Elite"
        color = "#00ff88"
    elif final_score >= PRODUCTIVITY_THRESHOLDS["high"]:
        label = "High"
        color = "#00bfff"
    elif final_score >= PRODUCTIVITY_THRESHOLDS["moderate"]:
        label = "Moderate"
        color = "#ffa500"
    elif final_score >= PRODUCTIVITY_THRESHOLDS["low"]:
        label = "Low"
        color = "#ff6b6b"
    else:
        label = "Critical"
        color = "#ff0000"
    
    # Detect fake productivity
    deception = detect_fake_productivity(data)
    
    # Generate insights
    insights = []
    if hours_norm < 0.6:
        insights.append("Increase daily study time to 5-7 hours for optimal learning")
    if task_rate < 0.5:
        insights.append("Focus on completing tasks — quality over quantity")
    if focus_norm < 0.6:
        insights.append("Use Pomodoro technique to improve focus and reduce distractions")
    if break_eff < 0.7:
        insights.append("Take regular short breaks (5-10 min every hour) to maintain energy")
    if consistency_days < 5:
        insights.append("Build a consistent daily habit — aim for 7+ day streaks")
    
    # Future prediction (7-day trend)
    if final_score >= 70:
        weekly_trend = "📈 Improving — keep up the momentum!"
    elif final_score >= 50:
        weekly_trend = "➡️  Stable — small improvements can make a big difference"
    else:
        weekly_trend = "📉 Declining — restructure your study routine"
    
    return {
        "productivity_score": final_score,
        "label": label,
        "color": color,
        "components": {
            "study_efficiency": round(hours_norm * 100, 1),
            "task_completion": round(task_rate * 100, 1),
            "focus_quality": round(focus_norm * 100, 1),
            "break_management": round(break_eff * 100, 1),
            "consistency_bonus": round(consistency_bonus * 100, 1)
        },
        "deception_analysis": deception,
        "insights": insights[:5],
        "weekly_trend": weekly_trend,
        "estimated_weekly_output": round(final_score * 7 / 100, 1)
    }

def generate_weekly_data(base_score: float, days: int = 7) -> List[Dict]:
    """Generate realistic weekly productivity trend data"""
    data = []
    for i in range(days):
        variation = random.uniform(-10, 10)
        score = max(0, min(100, base_score + variation))
        data.append({
            "day": (datetime.now() - timedelta(days=days-1-i)).strftime("%a"),
            "score": round(score, 1)
        })
    return data
