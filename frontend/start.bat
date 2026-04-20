@echo off
echo =============================================
echo   UPROS-X AI Platform - Frontend Startup
echo =============================================
echo.
echo Installing dependencies...
call npm install
echo.
echo Starting React dev server on http://localhost:5173
echo.
call npm run dev
