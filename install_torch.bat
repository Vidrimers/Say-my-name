@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo.
echo === Install PyTorch (CUDA) into venv ===
echo ~2.5 GB. Uses isolated pip (ignores extra mirrors).
echo.

if not exist "venv\Scripts\python.exe" (
    echo venv not found. Run start.bat first.
    pause
    exit /b 1
)

echo [1/2] CUDA 12.6...
venv\Scripts\python.exe -m pip --isolated install --force-reinstall torch --index-url https://download.pytorch.org/whl/cu126

if errorlevel 1 (
    echo.
    echo [2/2] CUDA 12.8...
    venv\Scripts\python.exe -m pip --isolated install --force-reinstall torch --index-url https://download.pytorch.org/whl/cu128
)

echo.
venv\Scripts\python.exe -c "import torch; print('torch', torch.__version__, '| cuda:', torch.cuda.is_available())"
echo.
venv\Scripts\python.exe -c "import torch; import sys; sys.exit(0 if torch.cuda.is_available() else 1)"
if errorlevel 1 (
    echo WARNING: CUDA is still not available.
    echo download.pytorch.org may be blocked. Try a VPN or manual wheel.
)
echo.
pause
