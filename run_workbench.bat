@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title Sovereign AI Workbench - SIH26117 Offline Air-Gapped Multi-Agent System
color 0B
cls
echo ==============================================================================
echo             SOVEREIGN ON-PREMISE AI WORKBENCH - SIH26117
echo ==============================================================================
curl -s -o nul http://127.0.0.1:11434 || start "Ollama" /min ollama serve
echo [INFO] Running Preflight Local System Verification...
echo.

python -c "from backend.services.offline_validator import OfflineDependencyValidator; res = OfflineDependencyValidator.validate_all(); print('=== PREFLIGHT SYSTEM CHECK ==='); print('Status:', res['status']); [print(f'  {k}: {v}') for k, v in res['checks'].items()]; print('=================================')"

echo.
echo [INFO] Starting FastAPI Local Server...
echo [INFO] Opening Web Interface at http://127.0.0.1:8000
echo.

start "" /min cmd /c "for /l %%i in (1,1,90) do (curl -s -o nul http://127.0.0.1:8000/ && (start http://127.0.0.1:8000 & exit) || ping -n 2 127.0.0.1 >nul)"

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
