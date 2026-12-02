@echo off
cd /d "%~dp0"
title Libra-TTS Multi-Emotion Studio

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please run install_windows.bat first.
    pause
    exit /b 1
)

:: Load saved model path from model_dir.txt if present
if exist "model_dir.txt" (
    set /p LIBRA_MODEL_DIR=<model_dir.txt
)

if not defined LIBRA_MODEL_DIR (
    set "LIBRA_MODEL_DIR=%~dp0models"
)

echo Model Cache Directory: %LIBRA_MODEL_DIR%
echo Starting Libra-TTS Multi-Emotion Studio...
echo Your browser will open automatically at http://127.0.0.1:7860/
echo.
venv\Scripts\python.exe app.py
pause