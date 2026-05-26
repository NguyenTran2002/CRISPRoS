@echo off
echo === Post-train sanity check ===
echo Validates that trained weights produce learned signal (CRISPR-M AUROC ^> 0.7,
echo DeepMEns Spearman ^> 0.4 on a 100-row sample of bundled training data).
echo.
.venv\Scripts\python.exe scripts\sanity_check.py %*
pause
