@echo off
cd /d D:\physical_ai\backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8010
