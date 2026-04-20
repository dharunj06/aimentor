# UPROS-X AI Platform

> **Intelligent Career, Productivity & Cognitive Development Platform**

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-blue)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5-purple)](https://vitejs.dev)

---

## 🚀 Project Structure

```
ai mentor/
├── frontend/          # React + Vite (Port 5173)
│   ├── src/
│   │   ├── pages/         # Dashboard, Resume, GitHub, Productivity, Career, Games
│   │   ├── components/    # Layout, Sidebar, Topbar
│   │   ├── context/       # Auth context (JWT)
│   │   ├── api.js         # Axios API client
│   │   └── index.css      # Full design system
│   ├── package.json
│   └── start.bat
│
└── backend/           # Python FastAPI (Port 8000)
    ├── ml/
    │   ├── resume_model.py      # TF-IDF + ATS scoring
    │   ├── github_model.py      # GitHub profile analyzer
    │   ├── productivity_model.py# UPROS ML model
    │   └── career_model.py      # KNN-style career recommender
    ├── routers/
    │   ├── auth.py        # JWT authentication
    │   ├── resume.py      # Resume upload + analysis
    │   ├── github.py      # GitHub profile API
    │   ├── productivity.py# Productivity predictions
    │   ├── career.py      # Career recommendations
    │   ├── games.py       # Cognitive game scores
    │   └── dashboard.py   # User dashboard summary
    ├── models/schemas.py  # Pydantic models
    ├── main.py            # FastAPI entry point
    ├── requirements.txt
    └── start.bat
```

---

## ⚡ Quick Start

### Backend (Terminal 1)
```bash
cd backend
start.bat        # Windows — creates venv, installs, starts
# OR manually:
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Frontend (Terminal 2)
```bash
cd frontend
start.bat        # Windows — installs and starts
# OR manually:
npm install
npm run dev
```

Then open: **http://localhost:5173**

---

## 🧠 AI Models

| Model | Algorithm | Output |
|-------|-----------|--------|
| Resume Analyzer | TF-IDF + Scoring | ATS Score, Skills, Suggestions |
| GitHub Analyzer | Feature Engineering | GitHub Score, Repo Insights |
| Productivity (UPROS) | Gradient Boosting Style | Productivity Score, Fake Detection |
| Career Recommender | KNN / Cosine Similarity | Career Paths, Roadmaps |

---

## 🎮 Cognitive Games

- **Memory Matrix** — Pattern sequence memory test
- **Reaction Speed** — Response time measurement
- **Math Sprint** — Timed arithmetic challenges
- **Pattern Recognition** — Visual pattern matching

---

## 🌐 API Endpoints

| Route | Description |
|-------|-------------|
| `GET /api/docs` | Swagger UI |
| `POST /api/auth/register` | User registration |
| `POST /api/auth/login-json` | Login → JWT |
| `POST /api/resume/analyze` | Upload & analyze resume |
| `POST /api/resume/analyze-text` | Analyze resume text |
| `POST /api/resume/opportunities/search-text` | Real jobs/internships from live market + resume match |
| `POST /api/resume/opportunities/search-file` | Same as above using resume file upload |
| `GET /api/resume/opportunities-market` | Live jobs/internships feed (no resume needed) |
| `GET /api/github/analyze/{username}` | GitHub profile score |
| `POST /api/productivity/predict` | Predict productivity |
| `POST /api/career/recommend` | Career recommendations |
| `POST /api/games/score` | Submit game score |
| `GET /api/dashboard/summary` | Dashboard data |

---

## 🔧 Configuration

Edit `backend/.env`:
```env
MONGODB_URL=mongodb://localhost:27017
SECRET_KEY=your-secret-key
GITHUB_TOKEN=your_github_token   # Optional but recommended

# Optional: enable Mistral reranking for opportunities
MISTRAL_API_KEY=your_mistral_api_key
MISTRAL_MODEL=mistral-small-latest
MISTRAL_API_BASE=https://api.mistral.ai/v1

# Optional: enable second live source (Adzuna)
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_COUNTRY=in

# Daily plan email notifications (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_USE_TLS=true
EMAIL_FROM=your_email@gmail.com
```

Gmail users:
1. Turn on Google 2-Step Verification.
2. Generate an App Password and use it in `SMTP_PASSWORD` (not your normal Gmail password).
3. Keep `SMTP_USERNAME` and `EMAIL_FROM` as your full Gmail address.
4. If your copied app password has spaces, it is okay; backend now normalizes it.

---

## 📦 Tech Stack

**Frontend:** React 18, Vite 5, Recharts, Framer Motion, Lucide Icons, React Router v6  
**Backend:** FastAPI, scikit-learn, pandas, numpy, XGBoost, NLTK, httpx  
**Database:** MongoDB (Motor async) — falls back to in-memory for demo  
**Auth:** JWT (python-jose) + bcrypt (passlib)
