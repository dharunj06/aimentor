from fastapi import APIRouter, HTTPException
from typing import Optional
import re
from urllib.parse import urlparse
from ml.github_model import analyze_github

router = APIRouter()


def _extract_github_username(raw: str) -> str:
    """Accept username, @username, or GitHub profile URL and return normalized username."""
    value = (raw or "").strip()
    if not value:
        return ""

    value = value.replace("\\", "/")
    if value.startswith("@"):
        value = value[1:]

    # Handle URLs like github.com/user, www.github.com/user, https://github.com/user/repo.
    if "github.com" in value.lower():
        parsed = urlparse(value if re.match(r"^https?://", value, flags=re.IGNORECASE) else f"https://{value}")
        host = (parsed.netloc or "").lower()
        if host in {"github.com", "www.github.com"}:
            segments = [s for s in (parsed.path or "").split("/") if s]
            value = segments[0] if segments else ""
        else:
            return ""

    # Keep only first segment and strip noise.
    value = value.split("/")[0].split("?")[0].split("#")[0].strip()

    # GitHub username constraints.
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", value):
        return ""
    return value

@router.get("/analyze/{username}")
async def analyze_github_profile(username: str, user_id: Optional[str] = None):
    """Analyze GitHub profile by username"""
    normalized = _extract_github_username(username)
    if not normalized:
        raise HTTPException(status_code=400, detail="Invalid GitHub username")
    
    result = await analyze_github(normalized)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return {"success": True, "data": result}

@router.post("/analyze")
async def analyze_github_post(payload: dict):
    """Analyze GitHub profile via POST (accepts username or URL)."""
    raw_input = payload.get("username") or payload.get("url") or payload.get("github") or ""
    access_token = (payload.get("access_token") or "").strip() or None
    username = _extract_github_username(raw_input)
    if not username:
        raise HTTPException(status_code=400, detail="Provide a valid GitHub username or profile URL")
    
    result = await analyze_github(username, access_token=access_token)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return {"success": True, "data": result}
