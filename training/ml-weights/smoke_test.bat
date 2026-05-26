@echo off
echo === Smoke Test (CRISPR-M + DeepMEns, ~5 min total) ===
echo Started at: %date% %time%
echo.

echo [1/3] CRISPR-M smoke (1 fold, 1 epoch)...
.venv\Scripts\python.exe scripts\train_crispr_m.py --smoke
if %errorlevel% neq 0 (
    echo ERROR: CRISPR-M smoke failed.
    pause
    exit /b 1
)
echo.

echo [2/3] DeepMEns smoke (1 fold, 1 epoch)...
.venv\Scripts\python.exe scripts\train_deepmens.py --smoke
if %errorlevel% neq 0 (
    echo ERROR: DeepMEns smoke failed.
    pause
    exit /b 1
)
echo.

echo [3/3] Validating weight shapes against CRISPRoS architectures...
.venv\Scripts\python.exe scripts\validate_weights.py
if %errorlevel% neq 0 (
    echo ERROR: Weight validation failed — shapes don't match CRISPRoS architectures.
    pause
    exit /b 1
)
echo.

echo === Smoke test complete — weights in artifacts\weights\ ===
echo Finished at: %date% %time%
pause
