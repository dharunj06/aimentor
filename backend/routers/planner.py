from fastapi import APIRouter, HTTPException
from typing import List, Dict
from datetime import datetime, date
import re
from database import get_db
from ml.planner_model import (
    analyze_sleep, generate_daily_tasks,
    get_system_screen_time
)

router = APIRouter()

# ── In-memory stores ────────────────────────────────────────────────────────
daily_tasks_store: Dict[str, List[dict]] = {}    # user_id → tasks list
sleep_log_store: Dict[str, List[dict]] = {}      # user_id → sleep entries
screen_time_store: Dict[str, List[dict]] = {}    # user_id → screen snapshots
email_store: Dict[str, dict] = {}                # user_id → Email config
planner_profile_store: Dict[str, dict] = {}      # user_id → planning preferences & summaries


def _email_collection():
    db = get_db()
    if db is None:
        return None
    return db["planner_email_subscriptions"]


async def load_email_store_from_db() -> int:
    """Load persisted email subscriptions into in-memory store on startup."""
    collection = _email_collection()
    email_store.clear()
    if collection is None:
        return 0

    count = 0
    async for doc in collection.find({"enabled": True}):
        user_id = str(doc.get("user_id") or "")
        if not user_id:
            continue
        sanitized = {
            "user_id": user_id,
            "email": doc.get("email", ""),
            "user_name": doc.get("user_name", "Student"),
            "send_time": doc.get("send_time", "07:00"),
            "enabled": bool(doc.get("enabled", True)),
            "field": doc.get("field", ""),
            "registered_at": doc.get("registered_at"),
            "last_sent": doc.get("last_sent"),
            "last_result": doc.get("last_result"),
        }
        email_store[user_id] = sanitized
        count += 1
    return count


async def _persist_email_cfg(user_id: str, cfg: dict) -> None:
    collection = _email_collection()
    if collection is None:
        return
    await collection.update_one(
        {"user_id": user_id},
        {"$set": cfg},
        upsert=True,
    )


async def _delete_email_cfg(user_id: str) -> None:
    collection = _email_collection()
    if collection is None:
        return
    await collection.delete_one({"user_id": user_id})


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _derive_goals_for_user(user_id: str, cfg: dict | None = None) -> List[str]:
    profile = planner_profile_store.get(user_id, {})
    goals = profile.get("goals", [])
    if goals:
        return goals

    if cfg and cfg.get("field"):
        field = cfg.get("field", "").strip()
        if field:
            return [field]

    # Infer from recently generated tasks if explicit goals are unavailable.
    recent_tasks = daily_tasks_store.get(user_id, [])[-20:]
    categories = {t.get("category", "") for t in recent_tasks}
    inferred_goals: List[str] = []
    if "coding" in categories:
        inferred_goals.append("coding")
    if "ml" in categories:
        inferred_goals.append("machine learning")
    if "career" in categories:
        inferred_goals.append("career")

    return inferred_goals or ["general improvement"]


def _recent_completion_stats(user_id: str, days: int = 3) -> dict:
    entries = daily_tasks_store.get(user_id, [])
    by_date: Dict[str, List[dict]] = {}
    for task in entries:
        task_date = task.get("date")
        if not task_date:
            continue
        by_date.setdefault(task_date, []).append(task)

    last_days = sorted(by_date.keys())[-days:]
    pcts: List[float] = []
    for d in last_days:
        tasks = by_date[d]
        total = len(tasks)
        done = sum(1 for t in tasks if t.get("status") == "done")
        pcts.append((done / total * 100) if total else 0)

    avg_pct = round(sum(pcts) / len(pcts), 1) if pcts else 70.0
    yesterday_pct = pcts[-1] if pcts else 70.0
    return {
        "avg_completion_pct": avg_pct,
        "yesterday_completion_pct": round(yesterday_pct, 1),
        "tracked_days": len(pcts),
    }


def _latest_sleep_hours(user_id: str) -> float:
    logs = sleep_log_store.get(user_id, [])
    if not logs:
        return 7.0
    return float(logs[-1].get("sleep_hours", 7.0))


def _latest_screen_hours(user_id: str) -> float:
    logs = screen_time_store.get(user_id, [])
    if not logs:
        return 5.0
    return float(logs[-1].get("total_hours", 5.0))


def _build_behavior_inputs(user_id: str, cfg: dict | None = None) -> dict:
    goals = _derive_goals_for_user(user_id, cfg)
    completion = _recent_completion_stats(user_id)
    avg_completion = float(completion["avg_completion_pct"])
    sleep_hours = _latest_sleep_hours(user_id)
    screen_hours = _latest_screen_hours(user_id)

    sleep_score = _clamp((sleep_hours / 8.0) * 100, 30, 100)
    screen_focus_score = _clamp(100 - (screen_hours * 10), 0, 100)
    productivity_score = round(_clamp(
        (0.60 * avg_completion) + (0.25 * sleep_score) + (0.15 * screen_focus_score),
        25,
        95,
    ), 1)

    available_hours = 6.0
    if avg_completion >= 80:
        available_hours += 1.0
    elif avg_completion <= 40:
        available_hours -= 1.5

    if sleep_hours < 6.5:
        available_hours -= 1.0
    if screen_hours > 8:
        available_hours -= 1.0
    elif screen_hours < 4:
        available_hours += 0.5

    available_hours = round(_clamp(available_hours, 2.5, 10.0), 1)

    return {
        "goals": goals,
        "sleep_hours": sleep_hours,
        "available_study_hours": available_hours,
        "productivity_score": productivity_score,
        "screen_apps": {
            # Approximation used by generate_daily_tasks rule for focus interventions.
            "social_media": round(max(0.0, screen_hours - 2.0), 1)
        },
        "behavior_summary": {
            **completion,
            "latest_sleep_hours": round(sleep_hours, 1),
            "latest_screen_hours": round(screen_hours, 1),
        }
    }


def compute_weekly_evaluation(user_id: str) -> dict:
    """Evaluate last 7 days performance and suggest an improved weekly plan."""
    entries = daily_tasks_store.get(user_id, [])
    by_date: Dict[str, List[dict]] = {}
    for task in entries:
        task_date = task.get("date")
        if not task_date:
            continue
        by_date.setdefault(task_date, []).append(task)

    last_dates = sorted(by_date.keys())[-7:]
    day_summaries: List[dict] = []
    completion_list: List[float] = []
    category_done: Dict[str, int] = {}

    for d in last_dates:
        tasks = by_date[d]
        total = len(tasks)
        done = sum(1 for t in tasks if t.get("status") == "done")
        completion_pct = round((done / total * 100), 1) if total else 0.0
        completion_list.append(completion_pct)

        for t in tasks:
            if t.get("status") == "done":
                cat = t.get("category", "general")
                category_done[cat] = category_done.get(cat, 0) + 1

        day_summaries.append({"date": d, "total": total, "done": done, "completion_pct": completion_pct})

    avg_completion = round(sum(completion_list) / len(completion_list), 1) if completion_list else 0.0
    consistency_days = sum(1 for pct in completion_list if pct >= 60)
    consistency_pct = round((consistency_days / max(1, len(completion_list))) * 100, 1) if completion_list else 0.0

    weekly_test_score = round((0.65 * avg_completion) + (0.35 * consistency_pct), 1)

    top_categories = sorted(category_done.items(), key=lambda x: x[1], reverse=True)
    strengths = [f"Strong execution in {cat} tasks" for cat, _ in top_categories[:2]]
    if not strengths:
        strengths = ["You are building consistency by tracking tasks daily"]

    weaknesses: List[str] = []
    if avg_completion < 55:
        weaknesses.append("Low task completion this week; reduce daily task load by 20% and focus on high-priority work")
    if consistency_pct < 60:
        weaknesses.append("Inconsistent study rhythm; lock fixed start time for at least 5 days next week")

    sleep_hours = _latest_sleep_hours(user_id)
    screen_hours = _latest_screen_hours(user_id)
    if sleep_hours < 6.5:
        weaknesses.append("Sleep is below ideal range; target 7-8 hours to improve memory and output")
    if screen_hours > 7.5:
        weaknesses.append("High screen time may reduce deep focus; add phone-free deep work blocks")

    goals = _derive_goals_for_user(user_id)
    focus_map = [
        {"day": "Mon", "focus": "Deep Skill Build"},
        {"day": "Tue", "focus": "Projects + Practice"},
        {"day": "Wed", "focus": "Revision + Mock Test"},
        {"day": "Thu", "focus": "Career Prep"},
        {"day": "Fri", "focus": "Output Day"},
        {"day": "Sat", "focus": "Interview + Portfolio"},
        {"day": "Sun", "focus": "Review + Recovery"},
    ]
    suggested_week_plan = []
    primary_goal = goals[0] if goals else "general improvement"
    for slot in focus_map:
        suggested_week_plan.append(
            {
                "day": slot["day"],
                "focus": slot["focus"],
                "target_goal": primary_goal,
                "task_target": 4 if avg_completion >= 65 else 3,
                "study_hours_target": 5 if avg_completion >= 65 else 4,
            }
        )

    return {
        "period_days": len(last_dates),
        "daily_breakdown": day_summaries,
        "weekly_test_score": weekly_test_score,
        "avg_completion_pct": avg_completion,
        "consistency_pct": consistency_pct,
        "strengths": strengths,
        "improvements": weaknesses or ["Keep maintaining your current consistency and gradually increase challenge."],
        "suggested_week_plan": suggested_week_plan,
    }


def auto_generate_tasks_for_user(user_id: str, force: bool = False) -> dict:
    """Generate today's tasks from behavior data and profile. Used by scheduler + API."""
    cfg = email_store.get(user_id, {})
    if not force and not cfg.get("enabled", False):
        raise RuntimeError("User is not enrolled for automatic planning")

    today = date.today().isoformat()
    current_today = [t for t in daily_tasks_store.get(user_id, []) if t.get("date") == today]
    if current_today and not force:
        return {
            "generated": False,
            "reason": "today_tasks_already_exist",
            "tasks": current_today,
            "count": len(current_today),
        }

    behavior_inputs = _build_behavior_inputs(user_id, cfg)

    tasks = generate_daily_tasks(
        goals=behavior_inputs["goals"],
        sleep_hours=behavior_inputs["sleep_hours"],
        available_study_hours=behavior_inputs["available_study_hours"],
        productivity_score=behavior_inputs["productivity_score"],
        screen_apps=behavior_inputs["screen_apps"],
    )

    for t in tasks:
        t["date"] = today
        t["user_id"] = user_id
        t["created_at"] = datetime.utcnow().isoformat()
        t["plan_mode"] = "auto_behavior"

    # Overwrite only today's tasks, preserve historical data.
    existing_other_days = [t for t in daily_tasks_store.get(user_id, []) if t.get("date") != today]
    daily_tasks_store[user_id] = existing_other_days + tasks

    planner_profile_store.setdefault(user_id, {})["last_behavior_summary"] = behavior_inputs["behavior_summary"]
    planner_profile_store[user_id]["last_generated_at"] = datetime.utcnow().isoformat()

    return {
        "generated": True,
        "count": len(tasks),
        "tasks": tasks,
        "inputs": {
            "goals": behavior_inputs["goals"],
            "sleep_hours": behavior_inputs["sleep_hours"],
            "available_study_hours": behavior_inputs["available_study_hours"],
            "productivity_score": behavior_inputs["productivity_score"],
        },
        "behavior_summary": behavior_inputs["behavior_summary"],
    }

# ── TASK endpoints ──────────────────────────────────────────────────────────
@router.get("/tasks/{user_id}")
async def get_tasks(user_id: str):
    """Get today's task list for a user."""
    today = date.today().isoformat()
    tasks = daily_tasks_store.get(user_id, [])
    today_tasks = [t for t in tasks if t.get("date") == today]
    total = len(today_tasks)
    done = sum(1 for t in today_tasks if t.get("status") == "done")
    return {
        "success": True,
        "data": {
            "tasks": today_tasks,
            "date": today,
            "total": total,
            "done": done,
            "completion_pct": round(done / total * 100) if total else 0
        }
    }

@router.post("/tasks/generate")
async def generate_tasks(payload: dict):
    """Auto-generate daily tasks based on user profile."""
    user_id = payload.get("user_id", "demo")
    goals = payload.get("goals", ["general improvement"])
    sleep_hours = float(payload.get("sleep_hours", 7))
    available_hours = float(payload.get("available_study_hours", 6))
    productivity = float(payload.get("productivity_score", 70))
    screen_apps = payload.get("screen_apps", {})

    tasks = generate_daily_tasks(
        goals=goals,
        sleep_hours=sleep_hours,
        available_study_hours=available_hours,
        productivity_score=productivity,
        screen_apps=screen_apps
    )

    today = date.today().isoformat()
    for t in tasks:
        t["date"] = today
        t["user_id"] = user_id
        t["created_at"] = datetime.utcnow().isoformat()
        t["plan_mode"] = "manual"

    # Overwrite today's tasks
    existing = [t for t in daily_tasks_store.get(user_id, []) if t.get("date") != today]
    daily_tasks_store[user_id] = existing + tasks

    planner_profile_store.setdefault(user_id, {})["goals"] = goals
    planner_profile_store[user_id]["last_generated_at"] = datetime.utcnow().isoformat()

    return {"success": True, "data": {"tasks": tasks, "count": len(tasks)}}


@router.post("/tasks/auto-generate/{user_id}")
async def auto_generate_tasks(user_id: str, force: bool = False):
    """Trigger behavior-aware auto generation for today (manual trigger for testing)."""
    try:
        result = auto_generate_tasks_for_user(user_id=user_id, force=force)
        return {"success": True, "data": result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@router.post("/tasks/add")
async def add_task(payload: dict):
    """Manually add a custom task."""
    user_id = payload.get("user_id", "demo")
    task_text = payload.get("task", "").strip()
    if not task_text:
        raise HTTPException(status_code=400, detail="Task text required")

    today = date.today().isoformat()
    existing = daily_tasks_store.get(user_id, [])
    max_id = max((t.get("id", 0) for t in existing), default=0)

    new_task = {
        "id": max_id + 1,
        "task": task_text,
        "duration_mins": int(payload.get("duration_mins", 30)),
        "priority": payload.get("priority", "medium"),
        "category": payload.get("category", "general"),
        "status": "pending",
        "auto_assigned": False,
        "reason": "Manually added",
        "date": today,
        "user_id": user_id,
        "created_at": datetime.utcnow().isoformat()
    }
    daily_tasks_store.setdefault(user_id, []).append(new_task)
    return {"success": True, "data": new_task}

@router.patch("/tasks/{user_id}/{task_id}/status")
async def update_task_status(user_id: str, task_id: int, payload: dict):
    """Mark task as pending / in_progress / done / skipped."""
    new_status = payload.get("status")
    if new_status not in ["pending", "in_progress", "done", "skipped"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    tasks = daily_tasks_store.get(user_id, [])
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = new_status
            t["updated_at"] = datetime.utcnow().isoformat()
            return {"success": True, "data": t}
    raise HTTPException(status_code=404, detail="Task not found")

@router.delete("/tasks/{user_id}/{task_id}")
async def delete_task(user_id: str, task_id: int):
    """Delete a task."""
    tasks = daily_tasks_store.get(user_id, [])
    updated = [t for t in tasks if t["id"] != task_id]
    daily_tasks_store[user_id] = updated
    return {"success": True, "message": "Task deleted"}

# ── SLEEP endpoints ─────────────────────────────────────────────────────────
@router.post("/sleep/log")
async def log_sleep(payload: dict):
    """Log sleep hours and get AI analysis + recommendations."""
    user_id = payload.get("user_id", "demo")
    sleep_hours = float(payload.get("sleep_hours", 7))
    productivity = float(payload.get("productivity_score", 70))
    study_hours = float(payload.get("study_hours", 4))
    screen_time = float(payload.get("screen_time_hours", 5))

    analysis = analyze_sleep(sleep_hours, productivity, study_hours, screen_time)

    entry = {
        "date": date.today().isoformat(),
        "sleep_hours": sleep_hours,
        "analysis": analysis,
        "logged_at": datetime.utcnow().isoformat()
    }
    sleep_log_store.setdefault(user_id, []).append(entry)

    return {"success": True, "data": analysis}

@router.get("/sleep/history/{user_id}")
async def get_sleep_history(user_id: str, days: int = 7):
    """Get sleep history (last N days)."""
    logs = sleep_log_store.get(user_id, [])[-days:]
    return {"success": True, "data": logs}

# ── SCREEN TIME endpoints ───────────────────────────────────────────────────
@router.get("/screen-time/live")
async def get_live_screen_time():
    """Fetch live screen time data from the system (psutil snapshot)."""
    data = get_system_screen_time()
    return {"success": True, "data": data}

@router.post("/screen-time/log")
async def log_screen_time(payload: dict):
    """Log a screen time snapshot for a user."""
    user_id = payload.get("user_id", "demo")
    apps = payload.get("apps", {})  # {"Chrome": 2.5, "VSCode": 1.8, ...}

    entry = {
        "date": date.today().isoformat(),
        "apps": apps,
        "total_hours": sum(apps.values()),
        "logged_at": datetime.utcnow().isoformat()
    }
    screen_time_store.setdefault(user_id, []).append(entry)
    return {"success": True, "data": entry}

@router.get("/screen-time/{user_id}")
async def get_screen_time(user_id: str):
    """Get screen time history for a user."""
    logs = screen_time_store.get(user_id, [])[-7:]
    return {"success": True, "data": logs}

# ── DAILY SUMMARY ───────────────────────────────────────────────────────────
@router.get("/daily-summary/{user_id}")
async def daily_summary(user_id: str):
    """Get comprehensive daily summary: tasks + sleep + screen time."""
    today = date.today().isoformat()
    tasks = [t for t in daily_tasks_store.get(user_id, []) if t.get("date") == today]
    sleep_logs = sleep_log_store.get(user_id, [])
    screen_logs = screen_time_store.get(user_id, [])

    latest_sleep = sleep_logs[-1] if sleep_logs else None
    latest_screen = screen_logs[-1] if screen_logs else None

    total_tasks = len(tasks)
    done_tasks = sum(1 for t in tasks if t.get("status") == "done")

    return {
        "success": True,
        "data": {
            "date": today,
            "tasks": {
                "total": total_tasks,
                "done": done_tasks,
                "pending": sum(1 for t in tasks if t.get("status") == "pending"),
                "in_progress": sum(1 for t in tasks if t.get("status") == "in_progress"),
                "completion_pct": round(done_tasks / total_tasks * 100) if total_tasks else 0,
                "list": tasks
            },
            "sleep": latest_sleep["analysis"] if latest_sleep else None,
            "screen_time": latest_screen,
        }
    }


@router.get("/weekly-evaluation/{user_id}")
async def weekly_evaluation(user_id: str):
    """Weekly performance test + AI evaluation + suggested plan for next week."""
    data = compute_weekly_evaluation(user_id)
    return {"success": True, "data": data}


# ── EMAIL NOTIFICATION endpoints ───────────────────────────────────────────
@router.post("/email/register")
async def register_email(payload: dict):
    """
    Register or update email notification settings for a user.
    Body: { user_id, email, user_name, field }
    Notifications are sent automatically at 07:00 IST.
    """
    user_id = payload.get("user_id", "demo")
    email = payload.get("email", "").strip().lower()
    user_name = payload.get("user_name", "Student").strip()
    send_time = "07:00"
    enabled = True
    field = payload.get("field", "")

    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=400, detail="Invalid email address")

    email_store[user_id] = {
        "user_id": user_id,
        "email": email,
        "user_name": user_name,
        "send_time": send_time,
        "enabled": enabled,
        "field": field,
        "registered_at": datetime.utcnow().isoformat(),
        "last_sent": None,
        "last_result": None,
    }

    await _persist_email_cfg(user_id, email_store[user_id])

    return {
        "success": True,
        "message": f"Email alerts enabled for {email} at {send_time} IST",
        "data": email_store[user_id],
    }


@router.get("/email/settings/{user_id}")
async def get_email_settings(user_id: str):
    """Get current email notification settings for a user."""
    cfg = email_store.get(user_id)
    if not cfg:
        return {"success": True, "data": None, "registered": False}
    return {"success": True, "data": cfg, "registered": True}


@router.delete("/email/unsubscribe/{user_id}")
async def unsubscribe_email(user_id: str):
    """Remove a user from email notifications."""
    if user_id in email_store:
        del email_store[user_id]
    await _delete_email_cfg(user_id)
    return {"success": True, "message": "Unsubscribed from email notifications"}


@router.post("/email/send-now/{user_id}")
async def send_email_now(user_id: str):
    """Instantly send today's task list to registered email address."""
    from services.email_service import send_daily_tasks_email

    cfg = email_store.get(user_id)
    if not cfg:
        raise HTTPException(
            status_code=404,
            detail="No email settings found. Register first via POST /email/register",
        )

    email = cfg.get("email", "")
    user_name = cfg.get("user_name", "Student")
    today = date.today().isoformat()
    tasks = [t for t in daily_tasks_store.get(user_id, []) if t.get("date") == today]

    try:
        result = send_daily_tasks_email(
            email=email,
            user_name=user_name,
            tasks=tasks,
        )
        cfg["last_sent"] = today
        cfg["last_result"] = "success"
        await _persist_email_cfg(user_id, cfg)
        return {
            "success": True,
            "message": f"Daily plan emailed to {email}",
            "data": result,
        }
    except Exception as exc:
        cfg["last_result"] = f"error: {exc}"
        await _persist_email_cfg(user_id, cfg)
        raise HTTPException(status_code=500, detail=str(exc))
