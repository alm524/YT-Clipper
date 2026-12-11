@echo off
REM Levanta la interfaz web en http://localhost:8000 (y en tu red local: http://IP-de-tu-PC:8000)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python.exe -m pip install -q -r requirements.txt
)
.venv\Scripts\python.exe -m clipper serve --host 0.0.0.0 --port 8000
