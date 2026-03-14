@echo off
chcp 65001 >nul
echo ========================================
echo AI SYSTEM ARCHITECT - Windows Commands
echo ========================================
echo.

if "%1"=="" goto menu
if "%1"=="api" goto run-api
if "%1"=="ui" goto run-ui
if "%1"=="test" goto test
if "%1"=="validate" goto validate
if "%1"=="cli" goto cli
goto menu

:menu
echo Usage: run.bat [command]
echo.
echo Commands:
echo   api       - Run FastAPI server (port 8000)
echo   ui        - Run Streamlit UI (port 8501)
echo   test      - Run tests
echo   validate  - Validate environment setup
echo   cli       - Run CLI interface
echo.
echo Examples:
echo   run.bat api
echo   run.bat ui
echo   run.bat validate
goto end

:run-api
echo [Starting FastAPI Server...]
echo [URL: http://localhost:8000]
echo [Docs: http://localhost:8000/docs]
echo.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
goto end

:run-ui
echo [Starting Streamlit UI...]
echo [URL: http://localhost:8501]
echo.
python -m streamlit run app/streamlit_app.py
goto end

:test
echo [Running Tests...]
python -m pytest tests/ -v --tb=short
goto end

:validate
echo [Validating Environment...]
python test_env.py
goto end

:cli
echo [Starting CLI...]
python -m app.cli %2 %3 %4 %5 %6 %7 %8 %9
goto end

:end
