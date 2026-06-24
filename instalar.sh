#!/bin/bash
# =============================================================================
# Script de instalacion para Agente OS BERT en Linux/Mac
# =============================================================================

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║   INSTALADOR - AGENTE OS BERT (Linux/Mac)             ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Verificar si Python esta instalado
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 no esta instalado"
    echo "Ubuntu/Debian: sudo apt-get install python3 python3-pip"
    echo "MacOS: brew install python3"
    exit 1
fi

echo "[OK] Python detectado"
python3 --version

# Crear entorno virtual
echo ""
echo "[1/4] Creando entorno virtual..."
if [ -d "venv" ]; then
    echo "[INFO] El entorno virtual ya existe"
else
    python3 -m venv venv
    echo "[OK] Entorno virtual creado"
fi

# Activar entorno virtual
echo ""
echo "[2/4] Activando entorno virtual..."
source venv/bin/activate
echo "[OK] Entorno virtual activado"

# Actualizar pip
echo ""
echo "[3/4] Actualizando pip..."
python -m pip install --upgrade pip setuptools wheel

# Instalar dependencias
echo ""
echo "[4/4] Instalando dependencias (esto puede tomar varios minutos)..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] Hubo un problema instalando las dependencias"
    echo "Por favor, revisa los errores arriba"
    exit 1
fi

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║   INSTALACION COMPLETADA                              ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo "Para ejecutar el agente:"
echo "  1. source venv/bin/activate"
echo "  2. python agente_bert_gui.py"
echo ""
