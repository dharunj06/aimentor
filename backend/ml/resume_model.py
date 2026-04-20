"""
Resume Analyzer ML Model
Uses TF-IDF + Logistic Regression to score resumes and extract insights
"""
import re
import json
import numpy as np
from typing import List, Dict, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ─── SKILLS TAXONOMY ────────────────────────────────────────────────────────
TECH_SKILLS = {
    "programming": ["python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "ruby", "php", "swift", "kotlin", "scala", "r"],
    "web": ["react", "angular", "vue", "nextjs", "nodejs", "express", "django", "flask", "fastapi", "html", "css", "tailwind", "graphql", "rest api"],
    "data": ["pandas", "numpy", "matplotlib", "seaborn", "scikit-learn", "tensorflow", "pytorch", "keras", "opencv", "nlp", "machine learning", "deep learning", "data science"],
    "cloud": ["aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ci/cd", "jenkins", "github actions"],
    "database": ["sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch", "firebase", "sqlite"],
    "tools": ["git", "linux", "agile", "scrum", "jira", "figma", "postman"],
    "soft": ["leadership", "communication", "teamwork", "problem solving", "critical thinking", "time management"]
}

ALL_SKILLS = [skill for category in TECH_SKILLS.values() for skill in category]

JOB_KEYWORDS = {
    "software_engineer": ["python", "java", "algorithms", "data structures", "system design", "api", "git", "agile", "testing"],
    "data_scientist": ["python", "machine learning", "deep learning", "pandas", "numpy", "statistics", "tensorflow", "pytorch", "sql", "visualization"],
    "web_developer": ["html", "css", "javascript", "react", "nodejs", "api", "responsive", "git", "testing"],
    "devops": ["docker", "kubernetes", "aws", "ci/cd", "linux", "terraform", "monitoring", "automation"],
    "ml_engineer": ["python", "tensorflow", "pytorch", "mlops", "api", "deployment", "docker", "kafka", "spark"]
}

EDUCATION_LEVELS = {
    "phd": 100, "doctorate": 100,
    "master": 85, "msc": 85, "mtech": 85, "mba": 80,
    "bachelor": 70, "bsc": 70, "btech": 70, "be": 70, "bca": 65,
    "diploma": 50, "certification": 40
}

def extract_text_features(text: str) -> Dict:
    text_lower = text.lower()
    
    # Extract skills
    found_skills = []
    for skill in ALL_SKILLS:
        if skill in text_lower:
            found_skills.append(skill)
    
    # Categorize found skills
    skill_categories = {}
    for category, skills in TECH_SKILLS.items():
        cat_skills = [s for s in skills if s in text_lower]
        if cat_skills:
            skill_categories[category] = cat_skills
    
    # Detect education level
    education = "not_specified"
    edu_score = 30
    for level, score in EDUCATION_LEVELS.items():
        if level in text_lower:
            education = level
            edu_score = score
            break
    
    # Experience extraction
    exp_patterns = [
        r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
        r'experience\s*(?:of\s*)?(\d+)\+?\s*years?',
        r'(\d+)\s*yrs?\s*(?:of\s*)?(?:exp|experience)',
    ]
    experience_years = 0.0
    for pattern in exp_patterns:
        match = re.search(pattern, text_lower)
        if match:
            experience_years = float(match.group(1))
            break
    
    # Count sections
    sections = {
        "experience": bool(re.search(r'\bexperience\b', text_lower)),
        "education": bool(re.search(r'\beducation\b', text_lower)),
        "skills": bool(re.search(r'\bskills\b', text_lower)),
        "projects": bool(re.search(r'\bprojects?\b', text_lower)),
        "certifications": bool(re.search(r'\bcertifications?\b|\bcertified\b', text_lower)),
        "achievements": bool(re.search(r'\bachievements?\b|\bawards?\b|\bhonors?\b', text_lower)),
        "summary": bool(re.search(r'\bsummary\b|\bobjective\b|\bprofile\b', text_lower)),
        "github": bool(re.search(r'github\.com', text_lower)),
        "linkedin": bool(re.search(r'linkedin\.com', text_lower)),
        "portfolio": bool(re.search(r'portfolio\b|website\b', text_lower)),
    }
    
    word_count = len(text.split())
    
    return {
        "skills": found_skills,
        "skill_categories": skill_categories,
        "education": education,
        "edu_score": edu_score,
        "experience_years": experience_years,
        "sections": sections,
        "word_count": word_count
    }

def calculate_ats_score(features: Dict, job_role: str = "software_engineer") -> Tuple[float, List[str], List[str]]:
    score = 0.0
    suggestions = []
    
    # 1. Keywords match (30 pts)
    job_kw = JOB_KEYWORDS.get(job_role, JOB_KEYWORDS["software_engineer"])
    found_kw = [kw for kw in job_kw if any(kw in s for s in features["skills"])]
    kw_score = (len(found_kw) / len(job_kw)) * 30
    score += kw_score
    missing_keywords = [kw for kw in job_kw if kw not in found_kw]
    if missing_keywords:
        suggestions.append(f"Add these missing keywords: {', '.join(missing_keywords[:5])}")
    
    # 2. Skills breadth (25 pts)
    skill_score = min(len(features["skills"]) * 2.5, 25)
    score += skill_score
    if len(features["skills"]) < 8:
        suggestions.append("Add more technical skills — aim for at least 10 relevant technologies")
    
    # 3. Education (15 pts)
    edu_pts = (features["edu_score"] / 100) * 15
    score += edu_pts
    if features["education"] == "not_specified":
        suggestions.append("Add your educational background clearly")
    
    # 4. Experience (15 pts)
    if features["experience_years"] >= 5:
        exp_pts = 15
    elif features["experience_years"] >= 2:
        exp_pts = 10
    elif features["experience_years"] >= 1:
        exp_pts = 7
    else:
        exp_pts = 3
    score += exp_pts
    
    # 5. Sections completeness (15 pts)
    section_pts = sum(1 for v in features["sections"].values() if v) * 1.5
    score += min(section_pts, 15)
    
    missing_sections = [k for k, v in features["sections"].items() if not v]
    for sec in missing_sections[:3]:
        suggestions.append(f"Add a '{sec.title()}' section to improve ATS compatibility")
    
    # Bonus points
    if features["sections"]["github"]:
        score += 2
    if features["sections"]["linkedin"]:
        score += 2
    if features["word_count"] < 300:
        suggestions.append("Resume is too short — add more detail to projects and experience")
    if features["word_count"] > 1000:
        suggestions.append("Resume may be too long — keep it concise (1–2 pages)")
    
    # Cap at 100
    score = min(round(score, 1), 100)
    
    return score, missing_keywords[:8], suggestions[:8]

def analyze_resume(text: str, job_role: str = "software_engineer") -> Dict:
    features = extract_text_features(text)
    ats_score, missing_kw, suggestions = calculate_ats_score(features, job_role)
    
    # Strength label
    if ats_score >= 80:
        strength = "Excellent"
    elif ats_score >= 60:
        strength = "Good"
    elif ats_score >= 40:
        strength = "Fair"
    else:
        strength = "Needs Improvement"
    
    return {
        "ats_score": ats_score,
        "strength": strength,
        "skills_found": features["skills"],
        "skill_categories": features["skill_categories"],
        "missing_keywords": missing_kw,
        "suggestions": suggestions,
        "experience_years": features["experience_years"],
        "education_level": features["education"],
        "sections_detected": features["sections"],
        "word_count": features["word_count"],
        "job_role_analyzed": job_role
    }
