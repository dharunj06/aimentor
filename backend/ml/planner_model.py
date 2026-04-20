"""
Smart Daily Planner & Screen Time Monitor
- Tracks daily tasks (auto-assigned based on goals & screen time)
- Sleep optimizer with AI suggestions
- PC screen time collector (Windows-native via psutil + win32)
"""

import psutil
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import random

# ── STUDY PLAN TEMPLATES ────────────────────────────────────────────────────
TOPIC_PLANS = {
    "coding": [
        {"task": "Solve 2 LeetCode problems (Easy)", "duration_mins": 45, "priority": "high", "category": "coding"},
        {"task": "Build a small feature in your project", "duration_mins": 60, "priority": "high", "category": "coding"},
        {"task": "Read documentation / tutorials", "duration_mins": 30, "priority": "medium", "category": "coding"},
        {"task": "Review & refactor yesterday's code", "duration_mins": 30, "priority": "medium", "category": "coding"},
    ],
    "ml": [
        {"task": "Study one ML algorithm with notes", "duration_mins": 50, "priority": "high", "category": "ml"},
        {"task": "Implement a model from scratch", "duration_mins": 60, "priority": "high", "category": "ml"},
        {"task": "Kaggle mini-challenge (1 hour)", "duration_mins": 60, "priority": "medium", "category": "ml"},
        {"task": "Watch an ML lecture / paper summary", "duration_mins": 40, "priority": "medium", "category": "ml"},
    ],
    "general": [
        {"task": "Morning planning & goal review", "duration_mins": 15, "priority": "high", "category": "planning"},
        {"task": "Deep work session (no distractions)", "duration_mins": 90, "priority": "high", "category": "focus"},
        {"task": "Read a technical article or book chapter", "duration_mins": 30, "priority": "medium", "category": "reading"},
        {"task": "Evening review & tomorrow planning", "duration_mins": 20, "priority": "medium", "category": "planning"},
        {"task": "Exercise / walk break", "duration_mins": 30, "priority": "medium", "category": "health"},
    ],
    "career": [
        {"task": "Update LinkedIn profile / resume section", "duration_mins": 30, "priority": "medium", "category": "career"},
        {"task": "Apply to 2–3 job openings", "duration_mins": 45, "priority": "high", "category": "career"},
        {"task": "Research target companies", "duration_mins": 30, "priority": "medium", "category": "career"},
    ]
}

# ── SLEEP ANALYSIS ENGINE ───────────────────────────────────────────────────
def analyze_sleep(
    sleep_hours: float,
    productivity_score: float,
    study_hours: float,
    screen_time_hours: float = 0
) -> Dict:
    """Analyze sleep and give personalised recommendations."""
    recommendations = []
    ideal_min, ideal_max = 7.0, 8.5
    sleep_debt = max(0, ideal_min - sleep_hours)
    oversleep = max(0, sleep_hours - ideal_max)

    # Sleep quality rating
    if 7 <= sleep_hours <= 8.5:
        sleep_quality = "Optimal 🟢"
        quality_score = 100
    elif 6 <= sleep_hours < 7:
        sleep_quality = "Slightly Low 🟡"
        quality_score = 75
        recommendations.append("Aim for 7–8.5 hours. Try sleeping 30 min earlier tonight.")
    elif sleep_hours < 6:
        sleep_quality = "Insufficient 🔴"
        quality_score = 40
        recommendations.append("Severe sleep debt detected! Target 8h sleep for the next 3 nights.")
        recommendations.append("Reduce screen time 1 hour before bed.")
    elif sleep_hours > 9:
        sleep_quality = "Oversleeping 🟠"
        quality_score = 60
        recommendations.append("Sleeping too much can reduce alertness. Set a consistent wake-up time.")
    else:
        sleep_quality = "Acceptable 🟡"
        quality_score = 80

    # Correlate with productivity
    if productivity_score < 50 and sleep_hours < 7:
        recommendations.append("Low productivity may be caused by lack of sleep. Prioritize rest tonight.")

    # Screen time impact
    if screen_time_hours > 8:
        recommendations.append(f"High screen time ({screen_time_hours:.1f}h) strains eyes & disrupts melatonin. Use blue-light filter after 8pm.")

    # Study vs sleep balance
    if study_hours > 8 and sleep_hours < 7:
        recommendations.append("You studied a lot but slept little — this reduces memory consolidation. Sleep is your #1 study tool!")

    # Target recommendation
    if sleep_hours < ideal_min:
        target = sleep_hours + min(sleep_debt, 1.5)
        action = f"Sleep {target:.1f}h tonight (increase by {target - sleep_hours:.1f}h)"
    elif sleep_hours > ideal_max:
        target = ideal_max
        action = f"Reduce sleep to {target:.1f}h — set a consistent alarm"
    else:
        target = sleep_hours
        action = "Maintain your current sleep schedule — it's working!"

    return {
        "sleep_hours": sleep_hours,
        "sleep_quality": sleep_quality,
        "quality_score": quality_score,
        "ideal_range": f"{ideal_min}–{ideal_max}h",
        "sleep_debt_hours": round(sleep_debt, 1),
        "target_tonight": target,
        "action": action,
        "recommendations": recommendations[:5],
        "memory_impact": "High" if sleep_hours >= 7 else ("Medium" if sleep_hours >= 6 else "Low"),
        "energy_forecast": "High" if quality_score >= 80 else ("Medium" if quality_score >= 60 else "Low"),
    }

# ── TASK AUTO-GENERATOR ─────────────────────────────────────────────────────
def generate_daily_tasks(
    goals: List[str],
    sleep_hours: float,
    available_study_hours: float,
    productivity_score: float = 70,
    screen_apps: Dict[str, float] = None
) -> List[Dict]:
    """Auto-generate daily tasks based on goals, sleep & screen time data."""
    tasks = []
    task_id = 1

    # Start with essential tasks
    tasks.append({
        "id": task_id, "task": "Morning mindfulness / planning (10 min)",
        "duration_mins": 10, "priority": "high",
        "category": "wellbeing", "status": "pending",
        "auto_assigned": True, "reason": "Daily routine starter"
    })
    task_id += 1

    # Sleep-based tasks
    if sleep_hours < 6.5:
        tasks.append({
            "id": task_id, "task": "Power nap (20 min) to recover focus",
            "duration_mins": 20, "priority": "high",
            "category": "health", "status": "pending",
            "auto_assigned": True, "reason": f"Sleep deficit detected ({sleep_hours}h < 6.5h)"
        })
        task_id += 1
        available_study_hours = max(0, available_study_hours - 1)  # reduce workload

    # Screen time-based warning task
    if screen_apps:
        social_time = screen_apps.get("social_media", 0)
        if social_time > 2:
            tasks.append({
                "id": task_id, "task": f"Limit social media to 30 min today (was {social_time:.1f}h yesterday)",
                "duration_mins": 0, "priority": "high",
                "category": "focus", "status": "pending",
                "auto_assigned": True, "reason": "High social media screen time detected"
            })
            task_id += 1

    # Goal-based study tasks
    goal_pool = []
    for goal in goals:
        goal_lower = goal.lower()
        if any(k in goal_lower for k in ["code", "programming", "developer", "software"]):
            goal_pool.extend(TOPIC_PLANS["coding"])
        elif any(k in goal_lower for k in ["ml", "machine learning", "ai", "data"]):
            goal_pool.extend(TOPIC_PLANS["ml"])
        elif any(k in goal_lower for k in ["career", "job", "interview", "resume"]):
            goal_pool.extend(TOPIC_PLANS["career"])
        else:
            goal_pool.extend(TOPIC_PLANS["general"])

    # Based on productivity, adjust task count
    max_tasks = 3 if productivity_score < 50 else (5 if productivity_score < 75 else 7)
    study_budget = available_study_hours * 60  # convert to minutes

    random.shuffle(goal_pool)
    for t in goal_pool:
        if task_id > max_tasks + 2 or study_budget <= 0:
            break
        task = {**t, "id": task_id, "status": "pending", "auto_assigned": True,
                "reason": f"Based on goal: {goals[0] if goals else 'general improvement'}"}
        tasks.append(task)
        study_budget -= t["duration_mins"]
        task_id += 1

    # Evening routine
    tasks.append({
        "id": task_id, "task": "Evening review: log progress & plan tomorrow",
        "duration_mins": 15, "priority": "medium",
        "category": "planning", "status": "pending",
        "auto_assigned": True, "reason": "Daily habit tracker"
    })
    task_id += 1

    # Sleep task
    bedtime_hour = max(21, 24 - int(sleep_hours))
    tasks.append({
        "id": task_id, "task": f"Sleep by {bedtime_hour}:00 (target {max(7, sleep_hours):.1f}h)",
        "duration_mins": 0, "priority": "high",
        "category": "health", "status": "pending",
        "auto_assigned": True, "reason": "Sleep optimizer"
    })

    return tasks

# ── PC SCREEN TIME COLLECTOR (Windows native) ───────────────────────────────
def get_system_screen_time() -> Dict:
    """
    Collect system-level screen time data using psutil.
    Returns running process stats + uptime.
    NOTE: For per-app screen time, a background watcher is needed (see screen_watcher router).
    """
    try:
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime_hours = (datetime.now() - boot_time).total_seconds() / 3600

        # Top CPU/memory processes
        processes = []
        for proc in psutil.process_iter(['name', 'cpu_percent', 'memory_percent', 'status']):
            try:
                info = proc.info
                if info['cpu_percent'] > 0 or info['memory_percent'] > 0.1:
                    processes.append({
                        "name": info['name'],
                        "cpu": round(info['cpu_percent'], 1),
                        "memory": round(info['memory_percent'], 1),
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        # Sort by memory usage
        processes.sort(key=lambda x: x['memory'], reverse=True)
        top_apps = processes[:10]

        # Categorize rough app types
        browser_apps = ["chrome.exe", "firefox.exe", "msedge.exe", "brave.exe", "opera.exe"]
        code_apps = ["code.exe", "pycharm64.exe", "idea64.exe", "notepad++.exe", "vim.exe", "cursor.exe"]
        social_apps = ["discord.exe", "slack.exe", "teams.exe", "zoom.exe", "whatsapp.exe"]
        media_apps = ["vlc.exe", "spotify.exe", "netflix.exe", "mpv.exe"]

        running_names = [p['name'].lower() for p in top_apps]

        categories = {
            "browser": any(a in running_names for a in browser_apps),
            "coding": any(a in running_names for a in code_apps),
            "communication": any(a in running_names for a in social_apps),
            "media": any(a in running_names for a in media_apps),
        }

        # Estimate (since we can't track per-app time without a watcher)
        screen_time_estimate = min(uptime_hours * 0.75, 12.0)

        return {
            "system_uptime_hours": round(uptime_hours, 1),
            "screen_time_estimate_hours": round(screen_time_estimate, 1),
            "top_processes": top_apps[:8],
            "active_categories": categories,
            "boot_time": boot_time.strftime("%Y-%m-%d %H:%M"),
            "platform": platform.system(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "data_source": "psutil (system snapshot)",
            "note": "For precise per-app time tracking, keep the UPROS-X screen watcher running in background."
        }
    except Exception as e:
        return {
            "error": str(e),
            "screen_time_estimate_hours": 6.0,
            "system_uptime_hours": 8.0,
            "top_processes": [],
            "active_categories": {},
            "note": "Could not access system data."
        }
