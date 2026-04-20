"""
APScheduler — Daily Task Notification Scheduler
Runs behavior-aware task planning at 06:55 IST, then sends email at 07:00 IST.
"""

from apscheduler.schedulers.background import BackgroundScheduler
import logging
import asyncio

logger = logging.getLogger("scheduler")

# Lazy imports to avoid circular deps — resolved at runtime
_scheduler: BackgroundScheduler | None = None


def _run_daily_auto_planning():
    """Generate daily tasks automatically from user behavior before message dispatch."""
    from routers.planner import email_store, auto_generate_tasks_for_user

    # Generate once per user for any active notification channel.
    user_ids = set()
    user_ids.update(uid for uid, cfg in list(email_store.items()) if cfg.get("enabled", False))

    for user_id in user_ids:
        try:
            result = auto_generate_tasks_for_user(user_id=user_id, force=False)
            logger.info(
                f"🧠 Auto-plan for {user_id}: generated={result.get('generated')} count={result.get('count', 0)}"
            )
        except Exception as exc:
            logger.error(f"❌ Auto-plan failed for {user_id}: {exc}")

def _run_daily_email_notifications():
    """
    Called daily at 07:00 IST by APScheduler.
    Sends each enabled user's daily task list by email.
    """
    from routers.planner import (
        email_store,
        daily_tasks_store,
        auto_generate_tasks_for_user,
        _persist_email_cfg,
    )
    from services.email_service import send_daily_tasks_email
    from datetime import date

    today = date.today().isoformat()

    for user_id, cfg in list(email_store.items()):
        if not cfg.get("enabled", False):
            continue

        if cfg.get("last_sent") == today:
            continue

        email = cfg.get("email", "")
        user_name = cfg.get("user_name", "Student")
        if not email:
            cfg["last_result"] = "error: email not set"
            continue

        tasks = [
            t for t in daily_tasks_store.get(user_id, [])
            if t.get("date") == today
        ]

        if not tasks:
            try:
                auto_generate_tasks_for_user(user_id=user_id, force=False)
            except Exception as exc:
                logger.error(f"❌ Auto-plan fail-safe failed for email user {user_id}: {exc}")
            tasks = [
                t for t in daily_tasks_store.get(user_id, [])
                if t.get("date") == today
            ]

        try:
            send_daily_tasks_email(
                email=email,
                user_name=user_name,
                tasks=tasks,
            )
            cfg["last_sent"] = today
            cfg["last_result"] = "success"
            try:
                asyncio.run(_persist_email_cfg(user_id, cfg))
            except Exception:
                pass
            logger.info(f"✅ Email sent to {user_id} ({email})")
        except Exception as exc:
            cfg["last_result"] = f"error: {exc}"
            try:
                asyncio.run(_persist_email_cfg(user_id, cfg))
            except Exception:
                pass
            logger.error(f"❌ Email failed for {user_id}: {exc}")


def start_scheduler() -> BackgroundScheduler:
    """Start the APScheduler background scheduler. Call once on FastAPI startup."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    _scheduler.add_job(
        _run_daily_auto_planning,
        trigger="cron",
        hour=6,
        minute=55,
        id="daily_auto_plan",
        replace_existing=True,
        max_instances=1,
    )
    _scheduler.add_job(
        _run_daily_email_notifications,
        trigger="cron",
        hour=7,
        minute=0,
        id="daily_email",
        replace_existing=True,
        max_instances=1,
    )
    _scheduler.start()
    logger.info("📅 APScheduler started — auto planning at 06:55 IST, email send at 07:00 IST")
    return _scheduler


def stop_scheduler():
    """Gracefully shut down the scheduler on FastAPI shutdown."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("📅 APScheduler stopped")
