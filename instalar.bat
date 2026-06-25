@echo off
REM =============================================================================
REM Script de instalacion para Agente OS BERT en Windows
REM =============================================================================

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   INSTALADOR - AGENTE OS BERT (Windows)               ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Buscar una version compatible de Python automaticamente
set "PYTHON_CMD="

for %%V in (3.10) do (
    py -%%V -c "import sys; raise SystemExit(0 if sys.version_info[:3] == (3, 10, 20) else 1)" >nul 2>&1
    if not errorlevel 1 if not defined PYTHON_CMD set "PYTHON_CMD=py -%%V"
)

if not defined PYTHON_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info[:3] == (3, 10, 20) else 1)" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    python3 -c "import sys; raise SystemExit(0 if sys.version_info[:3] == (3, 10, 20) else 1)" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python3"
)

if not defined PYTHON_CMD (
    echo [ERROR] No se encontro Python 3.10.20
    echo Se requiere exactamente Python 3.10.20
    echo Descarga Python desde: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python compatible detectado: %PYTHON_CMD%
%PYTHON_CMD% --version

REM Crear entorno virtual
echo.
echo [1/4] Creando entorno virtual...
if exist venv (
    venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if sys.version_info[:3] == (3, 10, 20) else 1)" >nul 2>&1
    if errorlevel 1 (
        echo [WARN] El entorno virtual existente no usa Python 3.10.20 ^(se recreara^)
        rmdir /s /q venv
        %PYTHON_CMD% -m venv venv
        echo [OK] Entorno virtual recreado con Python 3.10.20
    ) else (
        echo [INFO] El entorno virtual ya existe y usa Python 3.10.20
    )
) else (
    %PYTHON_CMD% -m venv venv
    echo [OK] Entorno virtual creado
)

REM Activar entorno virtual
echo.
echo [2/4] Activando entorno virtual...
call venv\Scripts\activate.bat
echo [OK] Entorno virtual activado

REM Actualizar pip
echo.
echo [3/4] Actualizando pip...
python -m pip install --upgrade pip setuptools wheel

REM Instalar dependencias
echo.
echo [4/4] Instalando dependencias (esto puede tomar varios minutos)...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [ERROR] Hubo un problema instalando las dependencias
    echo Por favor, revisa los errores arriba
    pause
    exit /b 1
)

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   INSTALACION COMPLETADA                              ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo Para ejecutar el agente:
echo   1. Abre PowerShell o CMD en esta carpeta
echo   2. Ejecuta: .\venv\Scripts\activate.bat
echo   3. Luego: python agente_bert_gui.py
echo.
pause
