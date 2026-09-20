@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title Sovereign AI Workbench - SIH26117 Offline Air-Gapped Multi-Agent System
color 0B
cls
echo ==============================================================================
echo             SOVEREIGN ON-PREMISE AI WORKBENCH - SIH26117
echo ==============================================================================
echo [INFO] Running Preflight Local System Verification...
echo.

python -c "from backend.services.offline_validator import OfflineDependencyValidator; res = OfflineDependencyValidator.validate_all(); print('=== PREFLIGHT SYSTEM CHECK ==='); print('Status:', res['status']); [print(f'  {k}: {v}') for k, v in res['checks'].items()]; print('=================================')"

echo.
echo [INFO] Starting FastAPI Local Server...
echo [INFO] Opening Web Interface at http://127.0.0.1:8000
echo.

start "" cmd /c "python -c ""import time, urllib.request; [time.sleep(0.5) for _ in range(60) if not (lambda: [True if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=1).getcode()==200 else False][0])()]"" && start http://127.0.0.1:8000"

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
