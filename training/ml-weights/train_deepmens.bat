@echo off
echo === DeepMEns Training Only ===
echo Started at: %date% %time%
.venv\Scripts\python.exe scripts\train_deepmens.py %*
echo Finished at: %date% %time%
pause
