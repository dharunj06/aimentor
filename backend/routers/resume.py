from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import io
import re

router = APIRouter()
resume_profile_store: dict[str, dict] = {}

def extract_text_from_bytes(content: bytes, filename: str) -> str:
    """Extract text from uploaded resume file"""
    try:
        if filename.endswith(".pdf"):
            try:
                import PyPDF2
                reader = PyPDF2.PdfReader(io.BytesIO(content))
                text = " ".join(page.extract_text() or "" for page in reader.pages)
                return text
            except Exception:
                # Fallback: decode as UTF-8 (works for text-based PDFs)
                return content.decode("utf-8", errors="ignore")
        elif filename.endswith((".txt", ".md")):
            return content.decode("utf-8", errors="ignore")
        elif filename.endswith(".docx"):
            try:
                import docx
                doc = docx.Document(io.BytesIO(content))
                return " ".join(p.text for p in doc.paragraphs)
            except Exception:
                return content.decode("utf-8", errors="ignore")
        else:
            return content.decode("utf-8", errors="ignore")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to extract text: {str(e)}")

@router.post("/analyze")
async def analyze_resume(
    file: UploadFile = File(...),
    job_role: Optional[str] = Form("software_engineer"),
    user_id: Optional[str] = Form(None)
):
    """Analyze uploaded resume file (PDF, TXT, DOCX)"""
    from ml.resume_model import analyze_resume
    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="File is empty")
    
    if len(content) > 5 * 1024 * 1024:  # 5MB limit
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")
    
    text = extract_text_from_bytes(content, file.filename or "resume.txt")
    
    if len(text.strip()) < 50:
        raise HTTPException(status_code=400, detail="Could not extract sufficient text from file")
    
    result = analyze_resume(text, job_role or "software_engineer")
    result["filename"] = file.filename
    result["user_id"] = user_id

    if user_id:
        resume_profile_store[user_id] = {
            "last_text": text,
            "analysis": result,
        }
    
    return {"success": True, "data": result}

@router.post("/analyze-text")
async def analyze_resume_text(payload: dict):
    """Analyze resume from raw text input"""
    from ml.resume_model import analyze_resume
    
    text = payload.get("text", "")
    job_role = payload.get("job_role", "software_engineer")
    
    if not text or len(text.strip()) < 30:
        raise HTTPException(status_code=400, detail="Please provide resume text (at least 30 characters)")
    
    result = analyze_resume(text, job_role)

    user_id = payload.get("user_id")
    if user_id:
        resume_profile_store[user_id] = {
            "last_text": text,
            "analysis": result,
        }

    return {"success": True, "data": result}


@router.post("/opportunities/search-text")
async def search_jobs_and_internships_text(payload: dict):
    """Recommend jobs + internships from raw resume text using ML ranking."""
    from ml.job_match_model import recommend_from_resume_text

    text = payload.get("text", "")
    user_id = payload.get("user_id")
    top_k = int(payload.get("top_k", 12))
    country = payload.get("country", "india")

    if not text or len(text.strip()) < 30:
        raise HTTPException(status_code=400, detail="Please provide resume text (at least 30 characters)")

    data = recommend_from_resume_text(text, top_k=max(6, min(top_k, 25)), country=country)

    if user_id:
        profile = resume_profile_store.get(user_id, {})
        profile["last_text"] = text
        profile["latest_opportunities"] = data
        resume_profile_store[user_id] = profile

    return {"success": True, "data": data}


@router.post("/opportunities/search-file")
async def search_jobs_and_internships_file(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(None),
    top_k: int = Form(12),
    country: str = Form("india"),
):
    """Recommend jobs + internships from uploaded resume file."""
    from ml.job_match_model import recommend_from_resume_text

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="File is empty")

    text = extract_text_from_bytes(content, file.filename or "resume.txt")
    data = recommend_from_resume_text(text, top_k=max(6, min(int(top_k), 25)), country=country)

    if user_id:
        profile = resume_profile_store.get(user_id, {})
        profile["last_text"] = text
        profile["latest_opportunities"] = data
        resume_profile_store[user_id] = profile

    return {"success": True, "data": data}


@router.get("/opportunities/{user_id}")
async def get_last_opportunities(user_id: str, country: str = "india"):
    """Fetch most recent opportunity recommendations for a user."""
    profile = resume_profile_store.get(user_id)
    if not profile:
        return {
            "success": True,
            "data": {
                "status": "no_resume",
                "message": "No resume data found for this user yet.",
                "matches": [],
            },
        }

    if "latest_opportunities" in profile:
        return {"success": True, "data": profile["latest_opportunities"]}

    from ml.job_match_model import recommend_from_resume_text

    generated = recommend_from_resume_text(profile.get("last_text", ""), top_k=12, country=country)
    profile["latest_opportunities"] = generated
    resume_profile_store[user_id] = profile
    return {"success": True, "data": generated}


@router.get("/opportunities-market")
async def get_market_opportunities(kind: str = "all", limit: int = 24, country: str = "india"):
    """Return market opportunities (jobs/internships) without requiring uploaded resume."""
    from ml.job_match_model import get_market_opportunities

    data = get_market_opportunities(kind=kind, limit=limit, country=country)
    return {"success": True, "data": data}


@router.post("/opportunities/train-large-model")
async def train_large_model(payload: dict):
    """Refresh live opportunity index for faster matching."""
    from ml.job_match_model import train_large_dataset_model

    sample_size = int(payload.get("sample_size", 400))
    force_retrain = bool(payload.get("force_retrain", True))
    country = payload.get("country", "india")

    result = train_large_dataset_model(sample_size=sample_size, force_retrain=force_retrain, country=country)
    return {"success": True, "data": result}

@router.get("/job-roles")
async def get_job_roles():
    """Get available job roles for analysis"""
    return {
        "roles": [
            {"id": "software_engineer", "label": "Software Engineer"},
            {"id": "data_scientist", "label": "Data Scientist"},
            {"id": "web_developer", "label": "Web Developer"},
            {"id": "devops", "label": "DevOps Engineer"},
            {"id": "ml_engineer", "label": "ML Engineer"},
        ]
    }
