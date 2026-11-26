@echo off
title Enterprise AI Solutions & RAG Agent
echo ====================================================================
echo Starting Enterprise AI Solutions & RAG Agent (FDE Project)
echo ====================================================================
echo.

cd /d "%~dp0"

REM Check if tattoo-studio-backend venv exists and use its python if available
if exist "..\..\tattoo-studio-backend\venv\Scripts\python.exe" (
    set "PY_EXE=..\..\tattoo-studio-backend\venv\Scripts\python.exe"
) else (
    set "PY_EXE=python"
)

echo Using Python runtime: %PY_EXE%
echo Initializing database and starting FastAPI server...
echo.
echo Application will be available at: http://127.0.0.1:8000
echo.

start http://127.0.0.1:8000
%PY_EXE% -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

pause
