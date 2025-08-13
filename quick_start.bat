@echo off
setlocal ENABLEDELAYEDEXPANSION
chcp 65001 >nul
color 0B
title SLOTS XAI • Local Quick Start

echo.
echo    ███████╗██╗      ██████╗ ████████╗███████╗    ██╗  ██╗██╗ █████╗ ██╗
echo    ██╔════╝██║     ██╔═══██╗╚══██╔══╝██╔════╝    ██║ ██╔╝██║██╔══██╗██║
echo    ███████╗██║     ██║   ██║   ██║   █████╗      █████╔╝ ██║███████║██║
echo    ╚════██║██║     ██║   ██║   ██║   ██╔══╝      ██╔═██╗ ██║██╔══██║██║
echo    ███████║███████╗╚██████╔╝   ██║   ███████╗    ██║  ██╗██║██║  ██║███████╗
echo    ╚══════╝╚══════╝ ╚═════╝    ╚═╝   ╚══════╝    ╚═╝  ╚═╝╚═╝╚═╝  ╚═╝╚══════╝
echo.

set ROOT=%~dp0
set BACKEND=%ROOT%backend
set FRONTEND=%ROOT%frontend

echo [SLOTS.XAI] Preparing backend venv...
if not exist "%BACKEND%\.venv\Scripts\python.exe" (
  echo Creating venv in backend\.venv
  python -m venv "%BACKEND%\.venv"
)


REM --- Backend AI configuration ---
REM Quick fix: do NOT require classifier; heuristics + OCR/YOLO will be used if no weights
set REQUIRE_CLASSIFIER=false
REM Optional: enable auto-training of classifier on your local screenshots
set AUTO_TRAIN_CLS=true
REM Point to your screenshots folders (relative to project root)
set POSITIVE_DIRS=%ROOT%slots-screenshots
set NEGATIVE_DIRS=%ROOT%slots_not_selected
REM Classifier runtime thresholds/classes (for binary slot/not_slot)
set ALLOWED_SLOT_CLASSES=slot
set CLS_SLOT_THRESH=0.6
REM YOLO detector weights (small, CPU-friendly)
set YOLO_WEIGHTS=yolov8n.pt
REM Optional classifier training params
set CLS_MODEL=yolov8n-cls.pt
set CLS_EPOCHS=30
set CLS_IMG=320
set CLS_BATCH=16

echo [SLOTS.XAI] Starting backend at http://localhost:8000 ...
pushd "%BACKEND%"
start "SLOTSXAI BACKEND" "%BACKEND%\.venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8000
popd

echo [SLOTS.XAI] Installing frontend deps...
pushd "%FRONTEND%"
if exist package-lock.json (
  call npm ci --silent
) else (
  call npm install --silent
)
set "VITE_API_BASE=http://localhost:8000"
echo [SLOTS.XAI] Starting frontend at http://localhost:5173 ...
start "SLOTSXAI FRONTEND" cmd /k "npm run dev -- --host 0.0.0.0"
popd

timeout /t 3 >nul

echo.
echo ✅ Готово!
echo    Frontend: http://localhost:5173
echo    Backend:  http://localhost:8000  (Swagger: /docs)
echo.
echo    Остановить: закройте окна "SLOTS XAI - Backend" и "SLOTS XAI - Frontend"
echo.

