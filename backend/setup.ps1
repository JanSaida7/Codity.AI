# Setup and Verification Script for Codity AI Backend (Windows)
# Run this from the backend directory in PowerShell

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Codity AI - Backend Setup and Verification" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check Python
Write-Host "Step 1: Checking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python not found. Install Python 3.12+" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Python OK: $pythonVersion" -ForegroundColor Green
Write-Host ""

# Step 2: Create virtual environment (if needed)
if (-not (Test-Path "venv")) {
    Write-Host "Step 2: Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "Step 2: Virtual environment already exists" -ForegroundColor Yellow
}
Write-Host ""

# Step 3: Activate virtual environment
Write-Host "Step 3: Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"
Write-Host "✅ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Step 4: Install dependencies
Write-Host "Step 4: Installing dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Step 5: Create .env file if not exists
if (-not (Test-Path ".env")) {
    Write-Host "Step 5: Creating .env file..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "✅ .env file created. Edit with your settings if needed." -ForegroundColor Green
} else {
    Write-Host "Step 5: .env file already exists" -ForegroundColor Yellow
}
Write-Host ""

# Step 6: Start PostgreSQL
Write-Host "Step 6: Starting PostgreSQL with Docker..." -ForegroundColor Yellow
docker-compose up postgres -d
Start-Sleep -Seconds 3
Write-Host "✅ PostgreSQL started" -ForegroundColor Green
Write-Host ""

# Step 7: Run verification
Write-Host "Step 7: Verifying setup..." -ForegroundColor Yellow
python verify_setup.py
Write-Host ""

# Step 8: Initialize database
Write-Host "Step 8: Initializing database..." -ForegroundColor Yellow
Push-Location "app\database\migrations"
alembic upgrade head
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database initialized" -ForegroundColor Green
} else {
    Write-Host "⚠️  Database initialization failed (may need manual intervention)" -ForegroundColor Yellow
}
Pop-Location
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To start the API server, run:" -ForegroundColor Green
Write-Host "  python run_dev.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "API will be available at:" -ForegroundColor Green
Write-Host "  http://localhost:8000" -ForegroundColor Cyan
Write-Host "  Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
