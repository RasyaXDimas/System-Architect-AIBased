# AI System Architect - Windows PowerShell Commands
# Usage: .\run.ps1 [command]

param(
    [Parameter(Position=0)]
    [ValidateSet("api", "ui", "test", "validate", "cli", "install", "help")]
    [string]$Command = "help"
)

function Show-Menu {
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "AI SYSTEM ARCHITECT - Windows Commands" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\run.ps1 [command]" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Commands:" -ForegroundColor Green
    Write-Host "  api       - Run FastAPI server (port 8000)" -ForegroundColor White
    Write-Host "  ui        - Run Streamlit UI (port 8501)" -ForegroundColor White
    Write-Host "  test      - Run tests" -ForegroundColor White
    Write-Host "  validate  - Validate environment setup" -ForegroundColor White
    Write-Host "  cli       - Run CLI interface" -ForegroundColor White
    Write-Host "  install   - Install dependencies" -ForegroundColor White
    Write-Host "  help      - Show this help" -ForegroundColor White
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Yellow
    Write-Host '  .\run.ps1 api' -ForegroundColor Gray
    Write-Host '  .\run.ps1 ui' -ForegroundColor Gray
    Write-Host '  .\run.ps1 validate' -ForegroundColor Gray
}

function Start-ApiServer {
    Write-Host "[Starting FastAPI Server...]" -ForegroundColor Green
    Write-Host "[URL: http://localhost:8000]" -ForegroundColor Cyan
    Write-Host "[Docs: http://localhost:8000/docs]" -ForegroundColor Cyan
    Write-Host ""
    python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
}

function Start-Ui {
    Write-Host "[Starting Streamlit UI...]" -ForegroundColor Green
    Write-Host "[URL: http://localhost:8501]" -ForegroundColor Cyan
    Write-Host ""
    python -m streamlit run app.streamlit_app.py
}

function Start-Tests {
    Write-Host "[Running Tests...]" -ForegroundColor Green
    python -m pytest tests/ -v --tb=short
}

function Start-Validate {
    Write-Host "[Validating Environment...]" -ForegroundColor Green
    python test_env.py
}

function Start-Cli {
    Write-Host "[Starting CLI...]" -ForegroundColor Green
    python -m app.cli
}

function Install-Dependencies {
    Write-Host "[Installing Dependencies...]" -ForegroundColor Green
    pip install -r requirements.txt
    Write-Host "[Done!]" -ForegroundColor Green
}

# Main switch
switch ($Command) {
    "api" { Start-ApiServer }
    "ui" { Start-Ui }
    "test" { Start-Tests }
    "validate" { Start-Validate }
    "cli" { Start-Cli }
    "install" { Install-Dependencies }
    "help" { Show-Menu }
    default { Show-Menu }
}
