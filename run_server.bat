@echo off
title HOUSEPREDICT 2.0 - Dynamic Database Server
color 0b
echo ===================================================================
echo     HOUSEPREDICT 2.0 - Dynamic Backend ^& Database Server
echo ===================================================================
echo.
echo   Database: SQLite (backend\house_price_dev.db)
echo   API Base: http://127.0.0.1:5000/api
echo   Frontend: http://127.0.0.1:5000/
echo.
echo   Press Ctrl+C to stop the server.
echo ===================================================================
echo.

if exist "G:\Anaconda3\python.exe" (
    "G:\Anaconda3\python.exe" backend\run.py
) else (
    python backend\run.py
)

pause

