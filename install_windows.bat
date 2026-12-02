@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title Libra-TTS Multi-Emotion Studio - Installer

echo ========================================================
echo    Libra-TTS Multi-Emotion Studio - Windows Installer
echo ========================================================
echo.

:: 1. Verify Python is installed and accessible
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found in your system PATH.
    echo Please install Python 3.10 - 3.12 from https://www.python.org/downloads/
    echo IMPORTANT: Check "Add python.exe to PATH" during installation.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PY_VER=%%i
echo [OK] Found %PY_VER%
echo.

:: 2. Create virtual environment
if not exist "venv\Scripts\python.exe" (
    echo [1/5] Creating isolated virtual environment in .\venv ...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/5] Existing .\venv detected. Reusing environment...
)
echo.

:: 3. Upgrade pip
echo [2/5] Updating pip...
venv\Scripts\python.exe -m pip install --upgrade pip
echo.

:: 4. Hardware backend selection
echo Select your hardware backend:
echo   [1] NVIDIA GPU (CUDA - Recommended, fastest)
echo   [2] CPU Only   (ONNX Runtime - No dedicated GPU required)
echo.
set /p CHOICE="Enter 1 or 2 [Default: 1]: "
if "%CHOICE%"=="" set CHOICE=1

echo.
if "%CHOICE%"=="2" (
    echo [3/5] Installing Libra-TTS [CPU / ONNX Runtime]...
    venv\Scripts\python.exe -m pip install onnxruntime
    if errorlevel 1 (
        echo [ERROR] Failed to install onnxruntime.
        pause
        exit /b 1
    )
    venv\Scripts\python.exe -m pip install "libra-tts[onnx,ja] @ https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip"
) else (
    echo [3/5] Installing PyTorch CUDA and Libra-TTS [NVIDIA GPU]...
    :: Remove any existing +cpu torch build so CUDA wheel is guaranteed
    venv\Scripts\python.exe -m pip uninstall -y torch torchvision torchaudio >nul 2>&1
    venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu128 || venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu124
    if errorlevel 1 (
        echo [ERROR] Failed to install PyTorch CUDA. Check your internet connection or Python version.
        pause
        exit /b 1
    )
    venv\Scripts\python.exe -m pip install onnxruntime
    venv\Scripts\python.exe -m pip install "libra-tts[cuda,ja] @ https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip"
)

if errorlevel 1 (
    echo.
    echo [ERROR] Libra-TTS installation failed. Check the error message above.
    pause
    exit /b 1
)
echo.

:: 5. Install Web UI and audio packages explicitly
echo [4/5] Installing Gradio UI and audio dependencies...
venv\Scripts\python.exe -m pip install "gradio>=5.0.0" "numpy>=1.24.0" "scipy>=1.10.0" "huggingface_hub>=0.25.0"
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install Gradio and audio dependencies.
    pause
    exit /b 1
)

:: Verify imports and hardware backend inside venv
echo.
echo Verifying installed packages and backend...
if "%CHOICE%"=="2" (
    venv\Scripts\python.exe -c "import gradio, numpy, scipy, onnxruntime, libra_tts; print('[OK] CPU/ONNX packages verified!')"
) else (
    venv\Scripts\python.exe -c "import torch, gradio, numpy, scipy, onnxruntime, libra_tts; assert torch.cuda.is_available(), 'CUDA not detected by PyTorch'; print('[OK] CUDA GPU verified:', torch.cuda.get_device_name(0))"
)
if errorlevel 1 (
    echo.
    echo [ERROR] Verification failed. Check the message above for details.
    pause
    exit /b 1
)
echo.

:: 6. Ask which drive/folder to store AI model weights
echo [5/5] Model Storage Location (~1 - 2.7 GB)
echo Enter a drive letter (e.g. D or E) or full folder path (e.g. D:\AI_Models\Libra-TTS).
echo Press ENTER to use the default folder inside this directory (.\models).
echo.
set /p USER_DRIVE="Drive letter or path [Default: .\models]: "

if "%USER_DRIVE%"=="" (
    set "MODEL_PATH=%~dp0models"
) else (
    set "CLEAN_INPUT=%USER_DRIVE%"
    if "!CLEAN_INPUT:~1,2!"==":" set "CLEAN_INPUT=!CLEAN_INPUT:~0,1!"
    if "!CLEAN_INPUT:~1,2!"==":\" set "CLEAN_INPUT=!CLEAN_INPUT:~0,1!"

    if "!CLEAN_INPUT:~1,1!"=="" (
        set "MODEL_PATH=!CLEAN_INPUT!:\LibraTTS_Models"
    ) else (
        set "MODEL_PATH=%USER_DRIVE%"
    )
)

echo %MODEL_PATH%> model_dir.txt
echo [OK] Model cache location saved to model_dir.txt: %MODEL_PATH%
echo.

echo ========================================================
echo    Installation Complete!
echo    Use run_windows.bat anytime to launch the studio.
echo ========================================================
echo.
set /p LAUNCH_NOW="Launch Libra-TTS Studio now? (Y/N) [Default: Y]: "
if /i "%LAUNCH_NOW%"=="" set LAUNCH_NOW=Y
if /i "%LAUNCH_NOW%"=="Y" (
    call run_windows.bat
)

endlocal