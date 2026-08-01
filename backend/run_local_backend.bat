@echo off
cd /d C:\Users\Sinan\OneDrive\Desktop\Clause\contract-review\backend
call .venv\Scripts\activate.bat
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
