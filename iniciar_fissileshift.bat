@echo off
setlocal
cd /d "%~dp0"

rem Si ya hay algo en el puerto 8000, solo abre el navegador
powershell -NoProfile -Command "try { $c = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop; if ($c) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %ERRORLEVEL%==0 (
  echo FissileShift ya esta corriendo.
  start "" "http://127.0.0.1:8000/bienvenida"
  goto :eof
)

echo Iniciando FissileShift...
start "FissileShift" /MIN cmd /c "py -3 -m uvicorn web.app:app --host 127.0.0.1 --port 8000"

echo Esperando servidor...
py -3 scripts\esperar_servidor.py
if errorlevel 1 (
  echo No se pudo iniciar. Revisa la ventana FissileShift.
  pause
  goto :eof
)

start "" "http://127.0.0.1:8000/bienvenida"
endlocal
