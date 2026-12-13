@echo off
echo ========================================
echo RAG Study Assistant - OCR Setup
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate

echo Installing OCR dependencies...
pip install pdf2image==1.17.0 pytesseract==0.3.10 pillow==10.1.0

echo.
echo ========================================
echo Python packages installed!
echo ========================================
echo.
echo NEXT STEPS:
echo 1. Install Tesseract OCR:
echo    Download from: https://github.com/UB-Mannheim/tesseract/wiki
echo    Install and add to PATH
echo.
echo 2. Install Poppler:
echo    Download from: https://github.com/oschwartz10612/poppler-windows/releases/
echo    Extract and add bin folder to PATH
echo.
echo 3. See OCR_SETUP.md for detailed instructions
echo.
echo After installing Tesseract and Poppler, restart the server:
echo    .\start.bat
echo.
pause
