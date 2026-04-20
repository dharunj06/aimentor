@echo off
echo =============================================
echo   UPROS-X AI Platform - Backend Startup
echo =============================================
echo.

REM Create and activate virtual environment if not exists
if not exist ".venv" (
    echo Creating Python virtual environment...
    python -m venv .venv
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

echo Installing dependencies...
pip install -r requirements.txt --quiet

echo.
echo Starting FastAPI backend on http://localhost:8000
echo API Docs: http://localhost:8000/api/docs
echo.
python main.py
