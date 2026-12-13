@echo off
echo ========================================
echo RAG Study Assistant - Setup Script
echo ========================================
echo.

echo [1/5] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo ✓ Virtual environment created
echo.

echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo ✓ Virtual environment activated
echo.

echo [3/5] Upgrading pip...
python -m pip install --upgrade pip
echo ✓ Pip upgraded
echo.

echo [4/5] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo ✓ Dependencies installed
echo.

echo [5/5] Creating directories...
if not exist "uploads" mkdir uploads
if not exist "vector_db" mkdir vector_db
echo ✓ Directories created
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Copy .env.example to .env
echo 2. Add your GROQ_API_KEY to .env
echo 3. Run: start.bat
echo.
pause
