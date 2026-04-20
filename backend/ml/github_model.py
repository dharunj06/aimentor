"""
GitHub Profile Analyzer ML Model
Uses Random Forest-style feature scoring to evaluate GitHub profiles
"""
import httpx
from typing import Dict, List, Optional
from config import GITHUB_TOKEN, GITHUB_API_BASE
import math


def _build_headers(access_token: Optional[str] = None, allow_env_token: bool = True) -> Dict[str, str]:
    token_source = access_token if access_token is not None else (GITHUB_TOKEN if allow_env_token else "")
    token = (token_source or "").strip()
    headers: Dict[str, str] = {
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

LANGUAGE_TIERS = {
    "tier1": ["python", "javascript", "typescript", "go", "rust", "java", "c++"],
    "tier2": ["c#", "kotlin", "swift", "scala", "ruby", "php", "r"],
    "tier3": ["html", "css", "shell", "markdown", "dockerfile"]
}

PROJECT_QUALITY_KEYWORDS = [
    "readme", "license", "contributing", "tests", "ci", "deploy",
    "api", "backend", "frontend", "fullstack", "machine learning",
    "deep learning", "data science", "web app"
]

def score_languages(languages: List[str]) -> float:
    """Score based on language diversity and tier"""
    if not languages:
        return 0
    score = 0
    for lang in languages:
        lang_lower = lang.lower()
        if lang_lower in LANGUAGE_TIERS["tier1"]:
            score += 15
        elif lang_lower in LANGUAGE_TIERS["tier2"]:
            score += 10
        else:
            score += 5
    diversity_bonus = min(len(languages) * 2, 20)
    return min(score + diversity_bonus, 30)

def score_activity(repos: List[Dict]) -> Dict:
    """Score based on repository activity and consistency"""
    if not repos:
        return {"score": 0, "frequency": "Inactive"}
    
    recent_repos = [r for r in repos if r.get("updated_at", "")[:4] in ["2024", "2025", "2026"]]
    activity_ratio = len(recent_repos) / max(len(repos), 1)
    
    if activity_ratio > 0.7:
        frequency = "Very Active"
        freq_score = 25
    elif activity_ratio > 0.4:
        frequency = "Active"
        freq_score = 18
    elif activity_ratio > 0.2:
        frequency = "Moderate"
        freq_score = 10
    else:
        frequency = "Infrequent"
        freq_score = 5
    
    return {"score": freq_score, "frequency": frequency}

def score_impact(repos: List[Dict]) -> float:
    """Score based on stars, forks and watchers"""
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    total_forks = sum(r.get("forks_count", 0) for r in repos)
    
    star_score = min(math.log1p(total_stars) * 5, 20)
    fork_score = min(math.log1p(total_forks) * 3, 10)
    return round(star_score + fork_score, 1)

def generate_suggestions(profile: Dict, repos: List[Dict], languages: List[str]) -> List[str]:
    suggestions = []
    
    if not profile.get("bio"):
        suggestions.append("Add a bio to your GitHub profile — it builds credibility")
    if not profile.get("blog"):
        suggestions.append("Link your portfolio or LinkedIn in your GitHub profile")
    if len(repos) < 5:
        suggestions.append("Create more public repositories to showcase your work")
    if len(languages) < 3:
        suggestions.append("Diversify your tech stack — explore new languages/frameworks")
    
    # Check README quality
    repos_without_desc = [r["name"] for r in repos if not r.get("description")]
    if repos_without_desc:
        suggestions.append(f"Add descriptions to repos: {', '.join(repos_without_desc[:3])}")
    
    # Suggest popular areas
    lang_lower = [l.lower() for l in languages]
    if "python" not in lang_lower:
        suggestions.append("Consider Python projects — highly valued in ML/AI/Data Science")
    
    # Check for trending tech
    for tech in ["docker", "kubernetes", "terraform", "react", "fastapi"]:
        topics_all = []
        for r in repos:
            topics_all.extend(r.get("topics", []))
        if tech not in topics_all and len(suggestions) < 8:
            suggestions.append(f"Add a {tech} project — trending in the industry")
            break
    
    return suggestions[:8]

async def analyze_github(username: str, access_token: Optional[str] = None) -> Dict:
    """Main GitHub analysis function"""
    headers = _build_headers(access_token, allow_env_token=True)
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            # Fetch profile
            profile_resp = await client.get(
                f"{GITHUB_API_BASE}/users/{username}",
                headers=headers
            )

            # If token is invalid, retry without auth to allow public-profile analysis.
            if profile_resp.status_code == 401 and "Authorization" in headers:
                headers = _build_headers(access_token=None, allow_env_token=False)
                profile_resp = await client.get(
                    f"{GITHUB_API_BASE}/users/{username}",
                    headers=headers
                )

            if profile_resp.status_code == 404:
                return {"error": f"GitHub user '{username}' not found"}
            if profile_resp.status_code == 403:
                reset_at = profile_resp.headers.get("x-ratelimit-reset")
                return {
                    "error": "GitHub API rate limit exceeded. Provide a GitHub personal access token to continue real-time analysis.",
                    "rate_limit_reset": reset_at,
                }
            if profile_resp.status_code == 401:
                return {"error": "GitHub authentication failed. Please use a valid GitHub token or clear the invalid one."}
            if profile_resp.status_code >= 400:
                return {"error": f"GitHub API returned {profile_resp.status_code} while reading user profile"}
            
            profile = profile_resp.json()
            
            # Fetch repos
            repos_resp = await client.get(
                f"{GITHUB_API_BASE}/users/{username}/repos?per_page=100&sort=updated",
                headers=headers
            )

            if repos_resp.status_code == 401 and "Authorization" in headers:
                headers = _build_headers(access_token=None, allow_env_token=False)
                repos_resp = await client.get(
                    f"{GITHUB_API_BASE}/users/{username}/repos?per_page=100&sort=updated",
                    headers=headers
                )

            if repos_resp.status_code == 403:
                reset_at = repos_resp.headers.get("x-ratelimit-reset")
                return {
                    "error": "GitHub API rate limit exceeded while fetching repositories. Provide a GitHub token.",
                    "rate_limit_reset": reset_at,
                }
            if repos_resp.status_code == 401:
                return {"error": "GitHub authentication failed while fetching repositories. Use a valid token."}
            repos = repos_resp.json() if repos_resp.status_code == 200 else []
            
            # Extract languages
            all_languages = list(set([
                r.get("language", "") for r in repos if r.get("language")
            ]))
            
            # Score components
            lang_score = score_languages(all_languages)
            activity = score_activity(repos)
            impact_score = score_impact(repos)
            
            # Profile completeness score (20 pts)
            completeness = 0
            if profile.get("bio"): completeness += 5
            if profile.get("blog"): completeness += 3
            if profile.get("company"): completeness += 3
            if profile.get("location"): completeness += 2
            if profile.get("email"): completeness += 2
            if profile.get("twitter_username"): completeness += 2
            repo_bonus = min(len(repos) * 0.5, 3)
            completeness = min(completeness + repo_bonus, 20)
            
            total_score = min(
                lang_score + activity["score"] + impact_score + completeness,
                100
            )
            total_score = round(total_score, 1)
            
            # Skill validation
            skill_validation = []
            if "Python" in all_languages:
                skill_validation.append("Python ✓ (verified via repositories)")
            if "JavaScript" in all_languages or "TypeScript" in all_languages:
                skill_validation.append("JavaScript/TypeScript ✓ (verified)")
            for lang in all_languages[:3]:
                if lang not in ["Python", "JavaScript", "TypeScript"]:
                    skill_validation.append(f"{lang} ✓ (verified)")
            
            suggestions = generate_suggestions(profile, repos, all_languages)
            
            # Profile strength label
            if total_score >= 80:
                strength = "Outstanding"
            elif total_score >= 60:
                strength = "Strong"
            elif total_score >= 40:
                strength = "Moderate"
            else:
                strength = "Beginner"
            
            return {
                "username": username,
                "name": profile.get("name", username),
                "profile_url": profile.get("html_url", f"https://github.com/{username}"),
                "bio": profile.get("bio", ""),
                "avatar_url": profile.get("avatar_url", ""),
                "data_source": "live_github_api",
                "github_score": total_score,
                "profile_strength": strength,
                "total_repos": len(repos),
                "total_stars": sum(r.get("stargazers_count", 0) for r in repos),
                "total_forks": sum(r.get("forks_count", 0) for r in repos),
                "followers": profile.get("followers", 0),
                "following": profile.get("following", 0),
                "languages": all_languages,
                "commit_frequency": activity["frequency"],
                "score_breakdown": {
                    "language_diversity": lang_score,
                    "activity": activity["score"],
                    "impact": impact_score,
                    "profile_completeness": round(completeness, 1)
                },
                "project_suggestions": suggestions,
                "skill_validation": skill_validation,
                "top_repos": [
                    {
                        "name": r["name"],
                        "description": r.get("description", "No description"),
                        "stars": r.get("stargazers_count", 0),
                        "language": r.get("language", "Unknown"),
                        "url": r.get("html_url", "")
                    }
                    for r in sorted(repos, key=lambda x: x.get("stargazers_count", 0), reverse=True)[:5]
                ]
            }
        except httpx.TimeoutException:
            return {"error": "GitHub API timeout — please try again"}
        except Exception as e:
            return {"error": f"Analysis failed: {str(e)}"}
