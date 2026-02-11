@echo off
cd /d "%~dp0"
echo Running Unit Tests...
python -m unittest discover tests
pause
