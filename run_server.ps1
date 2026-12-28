Write-Host "===================================================================" -ForegroundColor Cyan
Write-Host "    HOUSEPREDICT 2.0 - Dynamic Backend & Database Server" -ForegroundColor Green
Write-Host "===================================================================" -ForegroundColor Cyan
Write-Host "  Database: SQLite (backend\house_price_dev.db)" -ForegroundColor Yellow
Write-Host "  API Base: http://127.0.0.1:5000/api" -ForegroundColor Yellow
Write-Host "  Frontend: http://127.0.0.1:5000/" -ForegroundColor Yellow
Write-Host "===================================================================" -ForegroundColor Cyan
Write-Host ""

if (Test-Path "G:\Anaconda3\python.exe") {
    & "G:\Anaconda3\python.exe" backend\run.py
} else {
    python backend\run.py
}

