@echo off
echo === CRISPRoS ML Training Package Setup (uv) ===

echo.
echo Checking CUDA availability...
nvidia-smi 2>nul
if %errorlevel% neq 0 (
    echo WARNING: nvidia-smi not found. GPU may not be available.
) else (
    echo CUDA GPU detected.
)

echo.
echo Installing Python 3.12 via uv...
uv python install 3.12
if %errorlevel% neq 0 (
    echo ERROR: Failed to install Python. Is uv on PATH?
    pause
    exit /b 1
)

echo.
echo Creating virtual environment...
uv venv .venv --python 3.12
if %errorlevel% neq 0 (
    echo ERROR: Failed to create venv.
    pause
    exit /b 1
)

echo.
echo Installing dependencies (this may take 5-15 min — PyTorch + CUDA libs)...
uv pip install -r requirements.txt --python .venv\Scripts\python.exe
if %errorlevel% neq 0 (
    echo ERROR: pip install failed.
    pause
    exit /b 1
)

echo.
echo Verifying PyTorch sees GPU...
.venv\Scripts\python.exe -c "import torch; print('torch:', torch.__version__); print('cuda available:', torch.cuda.is_available()); print('device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
if %errorlevel% neq 0 (
    echo WARNING: PyTorch could not be queried. Training may fall back to CPU.
)

echo.
echo === Setup complete ===
echo.
echo Next steps:
echo   1. Smoke test:   smoke_test.bat   ^(~5 min^)
echo   2. Full run:     run_all.bat      ^(~25 min on RTX 5090^)
echo   3. After training: port this whole folder back to your dev machine;
echo      copy artifacts\weights\*.pt into services\tools-ml\vendor\... by hand.
echo.
pause
