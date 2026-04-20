from fastapi import APIRouter, HTTPException
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List
import random
import json
import re

import httpx

from routers.planner import compute_weekly_evaluation
from config import MISTRAL_API_BASE, MISTRAL_API_KEY, MISTRAL_MODEL

router = APIRouter()

weekly_tests_store: Dict[str, Dict[str, Dict[str, Any]]] = {}
weekly_results_store: Dict[str, List[Dict[str, Any]]] = {}

COMMON_QUESTION_BANK = [
    {
        "id": "common_1",
        "category": "focus",
        "question": "Which block length is best for deep work when building new skills?",
        "options": ["10-15 min", "25-50 min", "2-3 hours without break", "No fixed block"],
        "answer_index": 1,
        "explanation": "A focused 25-50 min block with short breaks is practical and sustainable.",
    },
    {
        "id": "common_2",
        "category": "planning",
        "question": "What should be planned first at the start of a week?",
        "options": ["Random tasks", "Only urgent work", "Top outcomes and milestones", "Social media schedule"],
        "answer_index": 2,
        "explanation": "Weekly planning should begin from outcomes, then break into tasks.",
    },
    {
        "id": "common_3",
        "category": "sleep",
        "question": "What sleep range usually supports memory consolidation for learners?",
        "options": ["4-5 hours", "5-6 hours", "7-8.5 hours", "9.5-11 hours daily"],
        "answer_index": 2,
        "explanation": "7-8.5h is a strong target for most students/professionals.",
    },
    {
        "id": "common_4",
        "category": "career",
        "question": "For internship/job applications, what improves shortlist probability most?",
        "options": ["Mass apply with same resume", "Role-specific resume and evidence", "Applying once per month", "Only referrals"],
        "answer_index": 1,
        "explanation": "Tailored resumes + measurable project outcomes outperform generic applications.",
    },
    {
        "id": "common_5",
        "category": "interview",
        "question": "Best weekly interview prep strategy is:",
        "options": ["One long session monthly", "Daily random videos", "2 mock rounds + targeted revision", "No prep until calls come"],
        "answer_index": 2,
        "explanation": "Structured mock rounds with targeted revision closes gaps quickly.",
    },
    {
        "id": "common_6",
        "category": "resume",
        "question": "Which resume bullet is strongest?",
        "options": ["Worked on APIs", "Helped team", "Built FastAPI service reducing latency by 38%", "Did coding tasks"],
        "answer_index": 2,
        "explanation": "Impact + metric + action makes a bullet compelling.",
    },
    {
        "id": "common_7",
        "category": "productivity",
        "question": "If completion drops for 3 days, best immediate adjustment is:",
        "options": ["Add more tasks", "Reduce task count and increase priority clarity", "Skip planning", "Stop tracking"],
        "answer_index": 1,
        "explanation": "Reduce load and improve priority clarity before scaling again.",
    },
    {
        "id": "common_8",
        "category": "job-search",
        "question": "For faster opportunity traction, a good weekly target is:",
        "options": ["1 low-quality apply", "3-5 targeted applications", "Only one cold email", "No follow-up"],
        "answer_index": 1,
        "explanation": "Consistent targeted applications with follow-ups compound outcomes.",
    },
]

GOAL_QUESTION_BANK: Dict[str, List[Dict[str, Any]]] = {
    "web_development": [
        {
            "id": "web_1",
            "category": "web-fundamentals",
            "question": "Which HTTP method is most appropriate for creating a new resource?",
            "options": ["GET", "POST", "PUT", "DELETE"],
            "answer_index": 1,
            "explanation": "POST is typically used to create a new resource.",
        },
        {
            "id": "web_2",
            "category": "frontend",
            "question": "In React, what is the best key for rendering a stable list?",
            "options": ["Array index", "Random number", "Unique item id", "Item label only"],
            "answer_index": 2,
            "explanation": "A unique stable id prevents incorrect re-renders.",
        },
        {
            "id": "web_3",
            "category": "backend",
            "question": "Which API design is RESTful for getting a user by id?",
            "options": ["/getUser?id=42 only", "POST /user/42/get", "GET /users/42", "PUT /users"],
            "answer_index": 2,
            "explanation": "GET /users/{id} follows REST resource conventions.",
        },
        {
            "id": "web_4",
            "category": "database",
            "question": "What index usually helps speed up user login queries?",
            "options": ["Index on created_at", "Index on email/username", "No index", "Index on bio"],
            "answer_index": 1,
            "explanation": "Login lookups are commonly by email/username.",
        },
    ],
    "data_science": [
        {
            "id": "ds_1",
            "category": "statistics",
            "question": "Which metric is robust to outliers?",
            "options": ["Mean", "Median", "Variance", "Standard deviation"],
            "answer_index": 1,
            "explanation": "Median is less sensitive to outliers than mean.",
        },
        {
            "id": "ds_2",
            "category": "modeling",
            "question": "What should be done first before model training?",
            "options": ["Tune hyperparameters", "Split train/validation/test", "Deploy model", "Ignore missing values"],
            "answer_index": 1,
            "explanation": "Proper data split avoids data leakage and overfitting.",
        },
        {
            "id": "ds_3",
            "category": "evaluation",
            "question": "For imbalanced classification, which metric is usually better than accuracy?",
            "options": ["Accuracy", "F1-score", "MSE", "R2"],
            "answer_index": 1,
            "explanation": "F1 captures both precision and recall.",
        },
        {
            "id": "ds_4",
            "category": "feature-engineering",
            "question": "Why encode categorical variables?",
            "options": ["To increase rows", "To make algorithms process categories numerically", "Only for charts", "Not needed ever"],
            "answer_index": 1,
            "explanation": "Most ML algorithms expect numerical inputs.",
        },
    ],
    "machine_learning": [
        {
            "id": "ml_1",
            "category": "ml-basics",
            "question": "Which issue indicates high variance?",
            "options": ["Underfitting", "Overfitting", "Data leakage", "Low bias"],
            "answer_index": 1,
            "explanation": "Overfitting is a classic high-variance issue.",
        },
        {
            "id": "ml_2",
            "category": "deep-learning",
            "question": "What does dropout mainly help reduce?",
            "options": ["Underfitting", "Overfitting", "Label noise", "Dataset size"],
            "answer_index": 1,
            "explanation": "Dropout regularizes the network and reduces overfitting.",
        },
        {
            "id": "ml_3",
            "category": "deployment",
            "question": "Best practice before deploying an ML model is to:",
            "options": ["Skip validation", "Track metrics on holdout set", "Only test on training data", "Ignore drift risks"],
            "answer_index": 1,
            "explanation": "Holdout evaluation gives realistic pre-deployment performance.",
        },
        {
            "id": "ml_4",
            "category": "mlops",
            "question": "What is model drift?",
            "options": ["Model file corruption", "Data distribution changes reducing performance", "GPU overheating", "Random seed mismatch"],
            "answer_index": 1,
            "explanation": "Drift happens when live data differs from training data.",
        },
    ],
    "devops": [
        {
            "id": "devops_1",
            "category": "ci-cd",
            "question": "What is a key CI goal?",
            "options": ["Manual release only", "Frequent automated integration and testing", "No tests", "Weekly merge only"],
            "answer_index": 1,
            "explanation": "CI emphasizes frequent integration with automated checks.",
        },
        {
            "id": "devops_2",
            "category": "containers",
            "question": "Why use Docker in deployment pipelines?",
            "options": ["Bigger binaries", "Environment consistency", "No need for registries", "Replace source control"],
            "answer_index": 1,
            "explanation": "Containers improve consistency across environments.",
        },
        {
            "id": "devops_3",
            "category": "kubernetes",
            "question": "Which Kubernetes object exposes pods externally?",
            "options": ["ConfigMap", "Service", "Secret", "Namespace"],
            "answer_index": 1,
            "explanation": "A Service provides network access to pods.",
        },
        {
            "id": "devops_4",
            "category": "observability",
            "question": "What should be monitored first in production?",
            "options": ["Only CPU", "Latency, error rate, traffic, saturation", "Only logs", "Only memory"],
            "answer_index": 1,
            "explanation": "Core golden signals provide actionable system health visibility.",
        },
    ],
    "general": [
        {
            "id": "gen_1",
            "category": "skills",
            "question": "When skill gaps are found, first action should be:",
            "options": ["Ignore gaps", "Pick 1-2 high-impact gaps and plan 2-week sprint", "Learn everything at once", "Only read theory"],
            "answer_index": 1,
            "explanation": "Focused short sprints produce visible progress.",
        },
        {
            "id": "gen_2",
            "category": "consistency",
            "question": "Which habit improves weekly consistency most?",
            "options": ["Variable start time", "Fixed daily start trigger", "Working only on weekends", "No review"],
            "answer_index": 1,
            "explanation": "A fixed start trigger reduces decision fatigue.",
        },
        {
            "id": "gen_3",
            "category": "github",
            "question": "What makes GitHub profile stronger for recruiters?",
            "options": ["Many empty repos", "Consistent commits + meaningful README + demos", "Only forks", "No documentation"],
            "answer_index": 1,
            "explanation": "Signal quality matters more than raw repo count.",
        },
        {
            "id": "gen_4",
            "category": "screen-time",
            "question": "If social screen time spikes, best correction is:",
            "options": ["No change", "Create phone-free deep work windows", "Work with notifications on", "Reduce sleep"],
            "answer_index": 1,
            "explanation": "Phone-free windows restore focus quality quickly.",
        },
    ],
}

GOAL_ALIASES: Dict[str, str] = {
    "aiml": "machine_learning",
    "web": "web_development",
    "webdev": "web_development",
    "frontend": "web_development",
    "backend": "web_development",
    "fullstack": "web_development",
    "data": "data_science",
    "datascience": "data_science",
    "ml": "machine_learning",
    "ai": "machine_learning",
    "devops": "devops",
}


def _normalize_goal(career_goal: str | None) -> str:
    raw = (career_goal or "general").strip().lower().replace(" ", "_")
    if raw in GOAL_QUESTION_BANK:
        return raw
    return GOAL_ALIASES.get(raw, "general")


def _goal_label(goal_key: str) -> str:
    return goal_key.replace("_", " ").title()


def _build_question_pool(goal_key: str) -> List[Dict[str, Any]]:
    goal_questions = GOAL_QUESTION_BANK.get(goal_key, GOAL_QUESTION_BANK["general"])
    # If a focused goal is selected, keep fallback questions strictly in that goal domain.
    # Use common/general only when the selected goal is explicitly general.
    if goal_key == "general":
        pool = list(COMMON_QUESTION_BANK) + list(goal_questions)
    else:
        pool = list(goal_questions)
    seen_ids = set()
    deduped: List[Dict[str, Any]] = []
    for q in pool:
        qid = str(q["id"])
        if qid in seen_ids:
            continue
        seen_ids.add(qid)
        deduped.append(q)
    return deduped


def _strip_markdown_fence(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_questions_json(content: str) -> List[Dict[str, Any]]:
    text = _strip_markdown_fence(content)

    candidates: List[str] = [text]
    array_match = re.search(r"\[\s*\{[\s\S]*\}\s*\]", text)
    if array_match:
        candidates.append(array_match.group(0))

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, list):
            return [p for p in parsed if isinstance(p, dict)]

    return []


def _sanitize_question(raw: Dict[str, Any], idx: int, goal_key: str) -> Dict[str, Any] | None:
    q_text = str(raw.get("question", "")).strip()
    if len(q_text) < 12:
        return None

    raw_options = raw.get("options", [])
    if not isinstance(raw_options, list):
        return None
    options = [str(o).strip() for o in raw_options if str(o).strip()]
    if len(options) < 4:
        return None
    options = options[:4]

    try:
        answer_index = int(raw.get("answer_index", 0))
    except Exception:
        return None
    if answer_index < 0 or answer_index >= len(options):
        return None

    category = str(raw.get("category", goal_key)).strip().lower().replace(" ", "_") or goal_key
    explanation = str(raw.get("explanation", "")).strip()
    if not explanation:
        explanation = "Review this concept and solve 2-3 related practice questions."

    qid = str(raw.get("id", "")).strip() or f"llm_{goal_key}_{idx + 1}"

    return {
        "id": qid,
        "category": category,
        "question": q_text,
        "options": options,
        "answer_index": answer_index,
        "explanation": explanation,
    }


async def _generate_mistral_questions(goal_key: str, question_count: int) -> List[Dict[str, Any]]:
    if not MISTRAL_API_KEY:
        return []

    goal_label = _goal_label(goal_key)
    system_prompt = (
        "You are an expert technical interviewer and educator. "
        "Return ONLY valid JSON array. No markdown, no extra text."
    )
    user_prompt = (
        f"Generate {question_count} realistic, interview-level MCQ questions for '{goal_label}'. "
        "Questions must be practical and industry-relevant. "
        "Each item must follow this schema exactly: "
        "{id, category, question, options, answer_index, explanation}. "
        "Rules: options length must be exactly 4, answer_index must be 0-3, "
        "question must be specific and non-trivial, explanation must be concise and correct."
    )

    payload = {
        "model": MISTRAL_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 2200,
    }
    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(f"{MISTRAL_API_BASE.rstrip('/')}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except Exception:
        return []

    parsed = _parse_questions_json(str(content))
    sanitized: List[Dict[str, Any]] = []
    seen_questions = set()

    for idx, item in enumerate(parsed):
        q = _sanitize_question(item, idx, goal_key)
        if not q:
            continue
        fingerprint = q["question"].strip().lower()
        if fingerprint in seen_questions:
            continue
        seen_questions.add(fingerprint)
        sanitized.append(q)
        if len(sanitized) >= question_count:
            break

    return sanitized


def _week_window(target_day: date) -> tuple[date, date]:
    week_start = target_day - timedelta(days=target_day.weekday())
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


def _test_id_for_week(week_start: date, goal_key: str) -> str:
    return f"weekly-{goal_key}-{week_start.isoformat()}"


def _generate_weekly_test_fallback(user_id: str, week_start: date, goal_key: str, question_count: int = 10) -> Dict[str, Any]:
    seed = f"{user_id}-{goal_key}-{week_start.isoformat()}"
    rng = random.Random(seed)
    pool = _build_question_pool(goal_key)
    selected = rng.sample(pool, k=min(question_count, len(pool)))

    test_id = _test_id_for_week(week_start, goal_key)
    due_date = week_start + timedelta(days=6)

    return {
        "test_id": test_id,
        "user_id": user_id,
        "career_goal": goal_key,
        "title": f"Weekly Growth Test — {_goal_label(goal_key)}",
        "description": f"Goal-focused weekly test for {_goal_label(goal_key)}.",
        "week_start": week_start.isoformat(),
        "week_end": due_date.isoformat(),
        "due_at": datetime.combine(due_date, datetime.max.time()).isoformat(),
        "total_questions": len(selected),
        "questions": [
            {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "options": q["options"],
            }
            for q in selected
        ],
        "question_meta": {str(q["id"]): {"category": q["category"]} for q in selected},
        "answer_key": {str(q["id"]): q["answer_index"] for q in selected},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


async def _generate_weekly_test(user_id: str, week_start: date, goal_key: str, question_count: int = 10) -> Dict[str, Any]:
    seed = f"{user_id}-{goal_key}-{week_start.isoformat()}"
    rng = random.Random(seed)

    llm_questions = await _generate_mistral_questions(goal_key=goal_key, question_count=question_count)

    selected: List[Dict[str, Any]] = list(llm_questions)
    source = "mistral" if llm_questions else "fallback"

    if len(selected) < question_count:
        pool = _build_question_pool(goal_key)
        rng.shuffle(pool)
        existing_ids = {str(q.get("id", "")) for q in selected}
        for q in pool:
            qid = str(q.get("id", ""))
            if qid in existing_ids:
                continue
            selected.append(q)
            existing_ids.add(qid)
            if len(selected) >= question_count:
                break
        if llm_questions:
            source = "hybrid"

    if not selected:
        return _generate_weekly_test_fallback(
            user_id=user_id,
            week_start=week_start,
            goal_key=goal_key,
            question_count=question_count,
        )

    selected = selected[:question_count]
    test_id = _test_id_for_week(week_start, goal_key)
    due_date = week_start + timedelta(days=6)

    return {
        "test_id": test_id,
        "user_id": user_id,
        "career_goal": goal_key,
        "title": f"Weekly Growth Test — {_goal_label(goal_key)}",
        "description": f"Goal-focused weekly test for {_goal_label(goal_key)}.",
        "week_start": week_start.isoformat(),
        "week_end": due_date.isoformat(),
        "due_at": datetime.combine(due_date, datetime.max.time()).isoformat(),
        "total_questions": len(selected),
        "generation_source": source,
        "questions": [
            {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "options": q["options"],
            }
            for q in selected
        ],
        "question_meta": {str(q["id"]): {"category": q["category"]} for q in selected},
        "answer_key": {str(q["id"]): q["answer_index"] for q in selected},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/current/{user_id}")
async def get_current_week_test(user_id: str, career_goal: str = "general"):
    today = date.today()
    week_start, _ = _week_window(today)
    goal_key = _normalize_goal(career_goal)
    test_id = _test_id_for_week(week_start, goal_key)

    user_tests = weekly_tests_store.setdefault(user_id, {})
    if test_id not in user_tests:
        user_tests[test_id] = await _generate_weekly_test(user_id=user_id, week_start=week_start, goal_key=goal_key)

    test = user_tests[test_id].copy()
    test.pop("answer_key", None)
    test.pop("question_meta", None)

    return {"success": True, "data": test}


@router.post("/submit")
async def submit_weekly_test(payload: Dict[str, Any]):
    user_id = payload.get("user_id", "demo")
    test_id = payload.get("test_id")
    answers = payload.get("answers", {})

    if not test_id:
        raise HTTPException(status_code=400, detail="test_id is required")

    user_tests = weekly_tests_store.get(user_id, {})
    test = user_tests.get(test_id)
    if not test:
        raise HTTPException(status_code=404, detail="Weekly test not found")

    answer_key = test.get("answer_key", {})
    total = len(answer_key)
    if total == 0:
        raise HTTPException(status_code=400, detail="Invalid test format")

    correct = 0
    category_totals: Dict[str, int] = {}
    category_correct: Dict[str, int] = {}

    question_meta = test.get("question_meta", {})
    for qid, expected in answer_key.items():
        submitted = answers.get(qid)
        cat = question_meta.get(qid, {}).get("category", "general")
        if submitted is not None and int(submitted) == int(expected):
            correct += 1
            category_correct[cat] = category_correct.get(cat, 0) + 1

        category_totals[cat] = category_totals.get(cat, 0) + 1

    score_pct = round((correct / total) * 100, 1)

    weak_areas = []
    for cat, cat_total in category_totals.items():
        cat_score = (category_correct.get(cat, 0) / cat_total) * 100 if cat_total else 0
        if cat_score < 60:
            weak_areas.append(cat)

    planner_eval = compute_weekly_evaluation(user_id)
    result = {
        "test_id": test_id,
        "user_id": user_id,
        "career_goal": test.get("career_goal", "general"),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "score_pct": score_pct,
        "correct_answers": correct,
        "total_questions": total,
        "grade": "Excellent" if score_pct >= 85 else "Good" if score_pct >= 70 else "Needs Improvement",
        "weak_areas": weak_areas,
        "suggested_plan": planner_eval.get("suggested_week_plan", []),
        "improvements": planner_eval.get("improvements", []),
    }

    weekly_results_store.setdefault(user_id, []).append(result)
    return {"success": True, "data": result}


@router.get("/history/{user_id}")
async def get_weekly_test_history(user_id: str):
    history = weekly_results_store.get(user_id, [])
    return {"success": True, "data": history[-12:]}


@router.get("/schedule/{user_id}")
async def get_weekly_test_schedule(user_id: str, career_goal: str = "general"):
    today = date.today()
    current_start, current_end = _week_window(today)
    next_start = current_start + timedelta(days=7)

    return {
        "success": True,
        "data": {
            "user_id": user_id,
            "career_goal": _normalize_goal(career_goal),
            "current_week_start": current_start.isoformat(),
            "current_week_end": current_end.isoformat(),
            "next_test_release_date": next_start.isoformat(),
            "recurrence": "weekly",
        },
    }
