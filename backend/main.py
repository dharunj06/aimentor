from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from routers import resume, github, productivity, career, games, auth, dashboard, planner, weekly_test
from database import connect_db, close_db
from services.scheduler import start_scheduler, stop_scheduler

app = FastAPI(
    title="UPROS-X AI API",
    description="Intelligent Career, Productivity & Cognitive Development Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lifecycle
@app.on_event("startup")
async def on_startup():
    await connect_db()
    loaded_email = await planner.load_email_store_from_db()
    start_scheduler()
    print("🚀 UPROS-X AI Backend started")
    print(f"📧 Email subscribers loaded: {loaded_email}")
    print("🧠 Auto Planner active (06:55 IST) + Email Sender active (07:00 IST)")

@app.on_event("shutdown")
async def on_shutdown():
    await close_db()
    stop_scheduler()

# Include routers
app.include_router(auth.router,         prefix="/api/auth",        tags=["Authentication"])
app.include_router(resume.router,       prefix="/api/resume",      tags=["Resume Analyzer"])
app.include_router(github.router,       prefix="/api/github",      tags=["GitHub Analyzer"])
app.include_router(productivity.router, prefix="/api/productivity", tags=["Productivity"])
app.include_router(career.router,       prefix="/api/career",      tags=["Career Recommendation"])
app.include_router(games.router,        prefix="/api/games",       tags=["Cognitive Games"])
app.include_router(dashboard.router,    prefix="/api/dashboard",   tags=["Dashboard"])
app.include_router(planner.router,      prefix="/api/planner",     tags=["Daily Planner & Sleep"])
app.include_router(weekly_test.router,  prefix="/api/weekly-test", tags=["Weekly Test"])

@app.get("/")
async def root():
    return {
        "message": "UPROS-X AI Platform API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/api/docs"
    }

@app.get("/api/health")
async def health():
    return {"status": "healthy", "service": "UPROS-X AI"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
