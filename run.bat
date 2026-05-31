@echo off
title InsightForge AI Platform Launcher
echo ====================================================================
echo             InsightForge AI Platform - Local Launcher              
echo ====================================================================
echo.
echo This unified script will launch all active system components locally:
echo.
echo   [1] MLflow Server      : http://localhost:5000
echo   [2] FastAPI Backend    : http://localhost:8000 (Swagger: http://localhost:8000/docs)
echo   [3] React Dev Frontend : http://localhost:3000
echo.
echo Requirements: Python (via Anaconda) and Node.js should be configured.
echo.
echo Press any key to spin up the local ecosystem...
pause > nul

echo.
echo --------------------------------------------------------------------
echo [1/3] Launching MLflow Tracking Server...
start "InsightForge MLflow Server" cmd /c "C:\Users\Mr\anaconda3\python.exe -m mlflow server --host 0.0.0.0 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns"

echo [2/3] Launching FastAPI Backend Engine...
start "InsightForge Backend API" cmd /c "C:\Users\Mr\anaconda3\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload"

echo [3/3] Launching React Dev Frontend (Vite)...
start "InsightForge Frontend UI" cmd /c "cd frontend && npm run dev -- --port 3000 --host"

echo.
echo ====================================================================
echo   SUCCESS: All systems are starting up in separate CLI windows!
echo ====================================================================
echo.
echo   - Frontend Portal  : http://localhost:3000
echo   - Backend OpenAPI  : http://localhost:8000/docs
echo   - MLflow Tracking  : http://localhost:5000
echo.
echo   To shut down, simply close the three individual windows.
echo --------------------------------------------------------------------
echo.
pause
