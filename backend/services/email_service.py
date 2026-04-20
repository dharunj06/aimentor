"""
Email Notification Service — SMTP Integration
Sends daily AI-generated task summaries via email.
"""

from datetime import datetime
from email.message import EmailMessage
import smtplib
from typing import Dict, List

from config import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_PASSWORD,
    SMTP_USE_TLS,
    EMAIL_FROM,
)


def _smtp_ready() -> bool:
    return bool(SMTP_HOST and SMTP_PORT and SMTP_USERNAME and SMTP_PASSWORD and EMAIL_FROM)


def format_task_email(user_name: str, tasks: List[dict], completion_pct: int = 0) -> tuple[str, str]:
    """Format task list into subject + plaintext email body."""
    today = datetime.now().strftime("%B %d, %Y")
    day = datetime.now().strftime("%A")

    subject = f"UPROS-X Daily Plan • {day}, {today}"

    lines = [
        f"Good Morning, {user_name}!",
        f"Date: {day}, {today}",
        "",
        f"Your AI Daily Plan ({len(tasks)} tasks)",
        "-" * 34,
    ]

    pending = [t for t in tasks if t.get("status") in ("pending", "in_progress")][:12]
    done = [t for t in tasks if t.get("status") == "done"]

    if not pending and not done:
        lines.append("No tasks generated yet. Open Planner to auto-generate today's plan.")
    else:
        for idx, task in enumerate(pending, 1):
            name = task.get("task", "Untitled task")
            pri = task.get("priority", "medium")
            mins = int(task.get("duration_mins", 0) or 0)
            dur = f" ({mins} min)" if mins > 0 else ""
            lines.append(f"{idx}. [{pri}] {name}{dur}")

        if done:
            lines.append("")
            lines.append(f"Completed already: {len(done)}")

    if completion_pct > 0:
        lines.append("")
        lines.append(f"Yesterday completion: {completion_pct}%")

    lines.append("")
    lines.append("Powered by UPROS-X AI")

    return subject, "\n".join(lines)


def send_email_message(to_email: str, subject: str, body: str) -> Dict[str, str]:
    """Send plaintext email via configured SMTP server."""
    if not _smtp_ready():
        raise RuntimeError("SMTP is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_FROM in backend/.env")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = to_email
    msg.set_content(body)

    smtp_user = SMTP_USERNAME.strip()
    smtp_pass = SMTP_PASSWORD.strip()
    smtp_host = SMTP_HOST.strip().lower()
    # Gmail app passwords are often copied with spaces (e.g., "abcd efgh ijkl mnop").
    # Strip them automatically to avoid false auth failures.
    if "gmail" in smtp_host:
        smtp_pass = smtp_pass.replace(" ", "")

    def _auth_error_hint() -> str:
        if "gmail" in smtp_host:
            return (
                " Gmail auth failed. Use a 16-character Google App Password (not your normal Gmail password), "
                "ensure 2-Step Verification is enabled, and set SMTP_USERNAME to your full Gmail address."
            )
        return (
            " Check SMTP_USERNAME/SMTP_PASSWORD, SMTP host/port, and whether your provider requires an app-specific password."
        )

    try:
        if SMTP_USE_TLS:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        raise RuntimeError(f"SMTP auth failed: {exc}.{_auth_error_hint()}") from exc
    except Exception as exc:
        raise RuntimeError(f"SMTP send failed: {exc}") from exc

    return {
        "success": "True",
        "to": to_email,
        "from": EMAIL_FROM,
        "subject": subject,
    }


def send_daily_tasks_email(email: str, user_name: str, tasks: List[dict], completion_pct: int = 0) -> Dict[str, str]:
    """High-level helper: format + send daily task list email."""
    subject, body = format_task_email(user_name, tasks, completion_pct)
    return send_email_message(email, subject, body)
