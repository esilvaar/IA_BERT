#!/usr/bin/env bash

set -e

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║   INSTALADOR - AGENTE OS BERT (uv)                    ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Verificar uv
if ! command -v uv >/dev/null 2>&1; then
    echo "[ERROR] uv no está instalado."
    echo ""
    echo "Instalar:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "[OK] uv encontrado"

echo ""
echo "[1/4] Instalando Python 3.10.20..."
uv python install 3.10.20

echo ""
echo "[2/4] Creando entorno virtual..."

if [ -d ".venv" ]; then
    rm -rf .venv
fi

uv venv .venv --python 3.10.20

echo ""
echo "[3/4] Sincronizando dependencias..."
uv sync

echo ""
echo "[4/4] Verificando instalación..."

.venv/bin/python --version

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║   INSTALACION COMPLETADA                              ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

echo "Ejecutar:"
echo "uv run python agente_bert_gui.py"
echo ""