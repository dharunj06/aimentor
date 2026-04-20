"""
Career Recommendation Model
Uses KNN-style skill similarity with clustering to suggest career paths
"""
from typing import List, Dict, Tuple
import numpy as np
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics.pairwise import cosine_similarity

# ─── CAREER DATABASE ────────────────────────────────────────────────────────
CAREER_PATHS = {
    "Machine Learning Engineer": {
        "required_skills": ["python", "tensorflow", "pytorch", "scikit-learn", "numpy", "pandas", "statistics", "mathematics", "api", "sql"],
        "optional_skills": ["spark", "kafka", "docker", "aws", "airflow", "mlflow"],
        "avg_salary": "$110,000 - $160,000",
        "growth": "Very High",
        "difficulty": "Advanced",
        "timeline_months": 12,
        "description": "Build and deploy ML models at scale",
        "roadmap": ["Learn Python → Statistics → ML Algorithms → Deep Learning → MLOps → Deploy"],
        "companies": ["Google", "Meta", "OpenAI", "Netflix", "Uber"]
    },
    "Full Stack Developer": {
        "required_skills": ["javascript", "react", "nodejs", "html", "css", "sql", "git", "api", "testing"],
        "optional_skills": ["typescript", "graphql", "docker", "aws", "redis", "mongodb"],
        "avg_salary": "$85,000 - $130,000",
        "growth": "High",
        "difficulty": "Intermediate",
        "timeline_months": 8,
        "description": "Build complete web applications end-to-end",
        "roadmap": ["HTML/CSS → JavaScript → React → Node.js → Database → Deploy"],
        "companies": ["Startups", "FAANG", "Consulting firms"]
    },
    "Data Scientist": {
        "required_skills": ["python", "statistics", "machine learning", "pandas", "numpy", "matplotlib", "sql", "data science"],
        "optional_skills": ["r", "spark", "tableau", "power bi", "deep learning", "nlp"],
        "avg_salary": "$95,000 - $145,000",
        "growth": "Very High",
        "difficulty": "Advanced",
        "timeline_months": 10,
        "description": "Extract insights from complex data",
        "roadmap": ["Statistics → Python → Pandas → Visualization → ML → Projects"],
        "companies": ["Amazon", "Microsoft", "Healthcare firms", "Finance firms"]
    },
    "DevOps Engineer": {
        "required_skills": ["linux", "docker", "kubernetes", "ci/cd", "aws", "terraform", "git", "python"],
        "optional_skills": ["ansible", "jenkins", "prometheus", "grafana", "kafka"],
        "avg_salary": "$100,000 - $150,000",
        "growth": "Very High",
        "difficulty": "Advanced",
        "timeline_months": 9,
        "description": "Automate and optimize software delivery pipelines",
        "roadmap": ["Linux → Docker → CI/CD → Kubernetes → Cloud → Security"],
        "companies": ["AWS", "Azure", "DevOps consulting", "Enterprise"]
    },
    "Mobile Developer": {
        "required_skills": ["swift", "kotlin", "react", "javascript", "api", "git"],
        "optional_skills": ["flutter", "dart", "firebase", "testing", "ui/ux"],
        "avg_salary": "$90,000 - $140,000",
        "growth": "High",
        "difficulty": "Intermediate",
        "timeline_months": 8,
        "description": "Build iOS and Android applications",
        "roadmap": ["Choose platform → Core SDK → UI → API Integration → Deploy"],
        "companies": ["Apple", "Google", "Startups", "Mobile agencies"]
    },
    "Cybersecurity Analyst": {
        "required_skills": ["linux", "networking", "python", "sql", "cryptography"],
        "optional_skills": ["penetration testing", "ethical hacking", "siem", "forensics"],
        "avg_salary": "$80,000 - $130,000",
        "growth": "Very High",
        "difficulty": "Advanced",
        "timeline_months": 12,
        "description": "Protect systems and data from cyber threats",
        "roadmap": ["Networking → Linux → Security Fundamentals → CEH → Penetration Testing"],
        "companies": ["Government", "Banks", "Defense", "Big Tech"]
    },
    "Cloud Architect": {
        "required_skills": ["aws", "azure", "gcp", "docker", "kubernetes", "terraform", "networking", "linux"],
        "optional_skills": ["cost optimization", "serverless", "microservices", "security"],
        "avg_salary": "$130,000 - $180,000",
        "growth": "Very High",
        "difficulty": "Expert",
        "timeline_months": 15,
        "description": "Design and optimize cloud infrastructure at scale",
        "roadmap": ["Cloud Basics → AWS/Azure → Architecture Patterns → Certifications"],
        "companies": ["Deloitte", "Accenture", "Big Tech", "Enterprise"]
    },
    "UI/UX Designer": {
        "required_skills": ["figma", "html", "css", "javascript", "design thinking", "prototyping"],
        "optional_skills": ["react", "user research", "animation", "adobe xd"],
        "avg_salary": "$70,000 - $120,000",
        "growth": "High",
        "difficulty": "Intermediate",
        "timeline_months": 6,
        "description": "Create intuitive and beautiful user experiences",
        "roadmap": ["Design Principles → Figma → Prototyping → User Research → Portfolio"],
        "companies": ["Design agencies", "Tech companies", "Startups"]
    }
}

ALL_SKILLS_LIST = list(set([
    skill for career in CAREER_PATHS.values()
    for skill in career["required_skills"] + career["optional_skills"]
]))

def vectorize_skills(skills: List[str]) -> np.ndarray:
    """Convert skill list to binary vector"""
    skills_lower = [s.lower() for s in skills]
    return np.array([1 if skill in skills_lower else 0 for skill in ALL_SKILLS_LIST])

def calculate_career_match(user_skills: List[str], career_name: str, career: Dict) -> Tuple[float, List[str], float]:
    """Calculate match % and skill gaps for a career"""
    user_lower = [s.lower() for s in user_skills]
    required = career["required_skills"]
    optional = career["optional_skills"]
    
    required_match = sum(1 for s in required if any(s in us or us in s for us in user_lower))
    optional_match = sum(1 for s in optional if any(s in us or us in s for us in user_lower))
    
    required_score = (required_match / len(required)) * 70
    optional_score = (optional_match / max(len(optional), 1)) * 30
    match_score = round(required_score + optional_score, 1)
    
    # Skill gaps
    skill_gaps = [s for s in required if not any(s in us or us in s for us in user_lower)]
    
    # Adjusted timeline based on gap
    gap_ratio = len(skill_gaps) / max(len(required), 1)
    adjusted_timeline = round(career["timeline_months"] * (1 + gap_ratio * 0.5))
    
    return match_score, skill_gaps[:6], adjusted_timeline

def recommend_careers(skills: List[str], interests: List[str] = [], top_n: int = 4) -> Dict:
    """Main career recommendation function"""
    if not skills:
        return {"error": "Please provide at least some skills for analysis"}
    
    # Combine skills and interests for matching
    all_input = (skills + interests)
    
    career_scores = []
    for career_name, career in CAREER_PATHS.items():
        match_score, skill_gaps, timeline = calculate_career_match(all_input, career_name, career)
        career_scores.append({
            "career": career_name,
            "match_score": match_score,
            "skill_gaps": skill_gaps,
            "adjusted_timeline": timeline,
            "career_data": career
        })
    
    # Sort by match score
    career_scores.sort(key=lambda x: x["match_score"], reverse=True)
    top_careers = career_scores[:top_n]
    
    # Build recommendations
    recommendations = []
    for item in top_careers:
        career = item["career_data"]
        recommendations.append({
            "career_path": item["career"],
            "match_percentage": item["match_score"],
            "avg_salary": career["avg_salary"],
            "growth_outlook": career["growth"],
            "difficulty": career["difficulty"],
            "description": career["description"],
            "timeline_months": item["adjusted_timeline"],
            "skill_gaps": item["skill_gaps"],
            "roadmap": career["roadmap"],
            "top_companies": career["companies"]
        })
    
    # Overall skill analysis
    all_skill_gaps = list(set([
        gap for item in top_careers[:2] for gap in item["skill_gaps"]
    ]))
    
    # Job readiness (based on top match)
    top_match = top_careers[0]["match_score"] if top_careers else 0
    if top_match >= 75:
        readiness = "Job Ready"
        readiness_score = 90
    elif top_match >= 55:
        readiness = "Nearly Ready"
        readiness_score = 65
    elif top_match >= 35:
        readiness = "In Progress"
        readiness_score = 40
    else:
        readiness = "Early Stage"
        readiness_score = 20
    
    return {
        "recommended_careers": recommendations,
        "all_skill_gaps": all_skill_gaps[:8],
        "readiness_status": readiness,
        "readiness_score": readiness_score,
        "estimated_timeline_months": top_careers[0]["adjusted_timeline"] if top_careers else 12,
        "skills_analyzed": skills,
        "total_careers_analyzed": len(CAREER_PATHS)
    }
