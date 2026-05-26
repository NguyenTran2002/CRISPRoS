@echo off
echo === CRISPR-M Training Only ===
echo Started at: %date% %time%
.venv\Scripts\python.exe scripts\train_crispr_m.py %*
echo Finished at: %date% %time%
pause
