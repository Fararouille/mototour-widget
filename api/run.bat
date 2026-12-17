@echo off
echo ========================================
echo  IONOS Mototour Widget - Starting API
echo ========================================
cd /d "%~dp0"
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo Starting API on http://localhost:8000
echo Admin Panel: http://localhost:8000/admin-panel
echo API Docs:    http://localhost:8000/docs
echo Embed Widget: http://localhost:8000/embed/widget?program_slug=YOUR_SLUG
python main.py
