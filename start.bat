@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Ilk kurulum yapiliyor, bir dakika surebilir...
  python -m venv .venv || goto :hata
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\pip install -r requirements.txt || goto :hata
)
echo.
echo Sunucu calisiyor: http://127.0.0.1:8787  (kapatmak icin bu pencereyi kapat)
.venv\Scripts\python server.py
goto :eof

:hata
echo.
echo Kurulum basarisiz. Python 3.10+ yuklu mu? (python --version)
pause
