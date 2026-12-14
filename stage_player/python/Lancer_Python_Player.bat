@echo off
cd /d "%~dp0"
python "%~dp0m2_stage_ui.py"
if errorlevel 1 pause
