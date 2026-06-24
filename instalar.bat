@echo off
REM =============================================================================
REM Script de instalacion para Agente OS BERT en Windows
REM =============================================================================

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   INSTALADOR - AGENTE OS BERT (Windows)               ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Verificar si Python esta instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no esta instalado o no esta en PATH
    echo Descarga Python desde: https://www.python.org/downloads/
    echo Asegurate de marcar "Add Python to PATH" durante la instalacion
    pause
    exit /b 1
)

echo [OK] Python detectado
python --version

REM Crear entorno virtual
echo.
echo [1/4] Creando entorno virtual...
if exist venv (
    echo [INFO] El entorno virtual ya existe
) else (
    python -m venv venv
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
