@echo off
title AI Video Studio — Server
cd /d "%~dp0"
echo ============================================
echo   AI Video Studio — Iniciando servidor...
echo   URL: http://127.0.0.1:8765
echo ============================================
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8765"
"%~dp0.venv\Scripts\python.exe" -m uvicorn ai_video_studio.api.server:app --host 127.0.0.1 --port 8765
pause
