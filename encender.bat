@echo off
REM encender.bat - arranca FastAPI (alexa_server.py) + ngrok para la skill Thermomix.
REM Cubre los pasos 2 y 3 de encender.md. El paso 1 (Postgres en Docker) se comprueba como prerrequisito.

setlocal
set "PROJECT_DIR=%~dp0"
set "NGROK_URL=underdone-snide-onstage.ngrok-free.dev"
set "FASTAPI_PORT=8000"

echo.
echo === TFG Thermomix - encender FastAPI + ngrok ===
echo Proyecto: %PROJECT_DIR%
echo.

REM --- Asegurar que ngrok esta en PATH (winget/scoop pueden no haber refrescado la sesion) ---
where ngrok >nul 2>nul
if errorlevel 1 (
    set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe;%USERPROFILE%\scoop\shims"
    where ngrok >nul 2>nul
    if errorlevel 1 (
        echo [ERROR] No encuentro ngrok ni en PATH ni en las rutas conocidas de winget/scoop.
        echo         Instalalo con:  winget install -e --id Ngrok.Ngrok
        exit /b 1
    )
)

REM --- Paso 1 (prerrequisito): Postgres en Docker en 5433 ---
docker compose -f "%PROJECT_DIR%docker-compose.yml" ps --status running 2>nul | findstr /I /C:"postgres" >nul
if errorlevel 1 (
    echo [AVISO] No se detecta el contenedor de Postgres corriendo.
    echo         Antes de seguir, en otra terminal:  docker compose up -d
    echo         Si Docker Desktop no esta abierto, abrelo y espera al icono verde.
    echo.
    choice /M "Continuar de todas formas"
    if errorlevel 2 (
        echo Cancelado.
        exit /b 1
    )
)

REM --- Paso 2: FastAPI en ventana propia ---
echo Lanzando FastAPI...
start "Thermomix - FastAPI (alexa_server.py)" cmd /k "cd /d %PROJECT_DIR% && python alexa_server.py"

REM Pequena espera para que uvicorn termine de bindear antes de abrir el tunel.
timeout /t 3 /nobreak >nul

REM --- Paso 3: ngrok con subdominio reservado ---
echo Lanzando ngrok hacia %NGROK_URL% (puerto %FASTAPI_PORT%)...
start "Thermomix - ngrok" cmd /k "ngrok http --url=%NGROK_URL% %FASTAPI_PORT%"

echo.
echo Listo. Dos ventanas abiertas (FastAPI y ngrok).
echo.
echo Comprobaciones rapidas:
echo   curl http://localhost:%FASTAPI_PORT%/health
echo   curl https://%NGROK_URL%/health
echo.
echo Para parar: Ctrl+C en cada ventana, y despues  docker compose down  si quieres.
echo.

endlocal
