@echo off
echo ========================================================
echo   Running HOUSEPREDICT 2.0 Backend Test Suite
echo ========================================================
G:\Anaconda3\python.exe -m pytest backend/tests/test_backend.py -v
echo ========================================================
pause
