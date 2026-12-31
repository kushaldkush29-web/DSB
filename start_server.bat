@echo off
cd /d "%~dp0"
echo Starting Chikkamagaluru Digital Suggestion Box...
start "" http://127.0.0.1:5000
"C:\Users\admin\anaconda3\python.exe" app.py
pause
