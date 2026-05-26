@echo off
echo === Full Training Run (CRISPR-M + DeepMEns sequential) ===
echo Expected wall: ~25 min on RTX 5090 (CRISPR-M ~22 min, DeepMEns ~2 min)
echo Started at: %date% %time%
echo.

echo [1/3] CRISPR-M (10-fold LOGOCV by sgRNA, CIRCLE dataset)...
.venv\Scripts\python.exe scripts\train_crispr_m.py
if %errorlevel% neq 0 (
    echo ERROR: CRISPR-M training failed.
    pause
    exit /b 1
)
echo.

echo [2/3] DeepMEns (5-fold ensemble, WT dataset)...
.venv\Scripts\python.exe scripts\train_deepmens.py
if %errorlevel% neq 0 (
    echo ERROR: DeepMEns training failed.
    pause
    exit /b 1
)
echo.

echo [3/4] Validating weight shapes...
.venv\Scripts\python.exe scripts\validate_weights.py
if %errorlevel% neq 0 (
    echo ERROR: Weight validation failed.
    pause
    exit /b 1
)
echo.

echo [4/4] Sanity check (does the model produce learned signal?)...
.venv\Scripts\python.exe scripts\sanity_check.py --skip-public-api
if %errorlevel% neq 0 (
    echo WARNING: Sanity check FAILED — weights load but model did not learn signal.
    echo See output above + artifacts\logs\ for training metrics.
    echo Continuing anyway; operator can decide what to do.
)
echo.

echo === Full training complete ===
echo Weights at:
echo   artifacts\weights\crispr_m_ensemble.pt
echo   artifacts\weights\deepmens_ensemble.pt
echo.
echo Next: port this whole folder back to your dev machine ^(OneDrive,
echo USB, etc.^). On the dev machine, copy the two .pt files above into
echo services\tools-ml\vendor\crispr_m\weights.pt + .../deepmens/weights.pt,
echo then flip IS_PLACEHOLDER=False in both scorer modules.
echo Finished at: %date% %time%
pause
