@echo off
chcp 65001 > nul
echo ====================================================
echo   SIRDARYO 24 — Sayt va Admin Panelni ishga tushirish
echo ====================================================
echo.
cd /d "%~dp0"
echo Server ishga tushirilmoqda...
echo Asosiy sayt: http://127.0.0.1:8000
echo Admin panel: http://127.0.0.1:8000/admin
echo.
echo Login: admin
echo Parol: admin123
echo.
"..\.venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
