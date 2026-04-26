@echo off
REM ingest_nocturno.bat - corrida larga de ingest.py para dejarla toda la noche.
REM
REM Caracteristicas:
REM   * --skip-existing  : no re-descarga IDs que ya estan en la BD
REM   * --batch-size 25  : commitea cada 25 recetas (no se pierde si peta)
REM   * Log con timestamp en logs\ingest_YYYYMMDD_HHMM.log
REM
REM Uso:
REM   ingest_nocturno.bat              -> target 3000
REM   ingest_nocturno.bat 5000         -> target 5000

setlocal
set "PROJECT_DIR=%~dp0"
set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=3000"

REM Timestamp para el log (YYYYMMDD_HHMM, independiente del locale).
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set "TS=%%i"

if not exist "%PROJECT_DIR%logs" mkdir "%PROJECT_DIR%logs"
set "LOGFILE=%PROJECT_DIR%logs\ingest_%TS%.log"

echo.
echo === TFG Thermomix - ingest nocturno ===
echo Proyecto: %PROJECT_DIR%
echo Target  : %TARGET% recetas (oversample x1.6 antes de filtrar PT)
echo Log     : %LOGFILE%
echo.

REM --- Prerrequisito: Postgres en Docker en 5433 ---
docker compose -f "%PROJECT_DIR%docker-compose.yml" ps --status running 2>nul | findstr /I /C:"postgres" >nul
if errorlevel 1 (
    echo [AVISO] No se detecta Postgres corriendo. Intentando arrancarlo...
    docker compose -f "%PROJECT_DIR%docker-compose.yml" up -d
    if errorlevel 1 (
        echo [ERROR] No pude arrancar Postgres. Abre Docker Desktop y reintenta.
        exit /b 1
    )
    timeout /t 5 /nobreak >nul
)

echo Lanzando ingest.py... (no cierres esta ventana)
echo.

cd /d "%PROJECT_DIR%"
python -u ingest.py --target %TARGET% --skip-existing --batch-size 25 2>&1 | powershell -NoProfile -Command "$input | Tee-Object -FilePath '%LOGFILE%'"

echo.
echo === Ingest terminado. Log completo en %LOGFILE% ===
echo.
endlocal
