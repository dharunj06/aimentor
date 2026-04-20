from pydantic import BaseModel, Field
from typing import Optional, List

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str
    password: str = Field(..., min_length=6)
    role: str = "student"

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    avatar: Optional[str] = None
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ProductivityEntry(BaseModel):
    user_id: str
    study_hours: float = Field(ge=0, le=24)
    tasks_completed: int = Field(ge=0)
    break_time: float = Field(ge=0)
    focus_score: float = Field(ge=0, le=100)
    date: Optional[str] = None

class GameScore(BaseModel):
    user_id: str
    game_type: str
    score: int
    duration_seconds: int
    difficulty: str = "medium"

class ResumeAnalysis(BaseModel):
    user_id: Optional[str] = None
    filename: str
    ats_score: float
    skills_found: List[str]
    missing_keywords: List[str]
    suggestions: List[str]
    experience_years: float
    education_level: str

class GitHubAnalysis(BaseModel):
    username: str
    github_score: float
    total_repos: int
    total_stars: int
    languages: List[str]
    commit_frequency: str
    project_suggestions: List[str]
    skill_validation: List[str]
    profile_strength: str

class CareerRecommendation(BaseModel):
    user_id: Optional[str] = None
    skills: List[str]
    interests: List[str]
    recommended_paths: List[dict]
    skill_gaps: List[str]
    timeline_months: int
    readiness_score: float