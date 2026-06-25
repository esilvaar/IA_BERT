#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de verificación de dependencias para Agente OS BERT
Ejecutar: python verificar.py
"""

import sys
import importlib
from pathlib import Path

print("\n" + "="*60)
print("  VERIFICACION DE DEPENDENCIAS - AGENTE OS BERT")
print("="*60 + "\n")

# Verificar Python
python_version = sys.version_info
print(f"[1] Python: {python_version.major}.{python_version.minor}.{python_version.micro}")
if (python_version.major, python_version.minor, python_version.micro) == (3, 10, 20):
    print("    ✅ Versión compatible\n")
else:
    print("    ❌ Se requiere exactamente Python 3.10.20\n")
    sys.exit(1)

# Lista de dependencias a verificar
dependencias = [
    ("torch", "PyTorch"),
    ("transformers", "Transformers"),
    ("speech_recognition", "SpeechRecognition"),
    ("pyttsx3", "pyttsx3"),
    ("numpy", "NumPy"),
    ("scipy", "SciPy"),
    ("tqdm", "tqdm"),
    ("tkinter", "Tkinter (built-in)"),
]

print("[2] Verificando paquetes...\n")

fallos = []
for i, (modulo, nombre) in enumerate(dependencias, start=1):
    try:
        if modulo == "tkinter":
            # Tkinter es un módulo especial
            import tkinter
            version = tkinter.TkVersion
            print(f"    [{i}] {nombre:30} ✅ v{version}")
        else:
            mod = importlib.import_module(modulo)
            version = getattr(mod, "__version__", "desconocida")
            print(f"    [{i}] {nombre:30} ✅ v{version}")
    except ImportError:
        print(f"    [{i}] {nombre:30} ❌ NO INSTALADO")
        fallos.append(nombre)

if fallos:
    print(f"\n❌ Faltan dependencias: {', '.join(fallos)}")
    print("\nInstala con:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

print("\n[3] Verificando directorios...\n")

# Verificar estructura
archivos_requeridos = [
    "agente_bert_gui.py",
    "requirements.txt",
]

directorio_actual = Path(".")
for archivo in archivos_requeridos:
    ruta = directorio_actual / archivo
    if ruta.exists():
        tamaño = ruta.stat().st_size / 1024  # KB
        print(f"    ✅ {archivo:30} ({tamaño:.1f} KB)")
    else:
        print(f"    ❌ {archivo:30} NO ENCONTRADO")
        fallos.append(archivo)

# Modelo (puede no existir la primera vez)
modelo_dir = directorio_actual / "modelo_bert"
if modelo_dir.exists():
    print(f"    ✅ modelo_bert/                    (GUARDADO)")
else:
    print(f"    ⓘ modelo_bert/                    (Se creará en primera ejecución)")

print("\n[4] Verificando hardware...\n")

# Verificar CUDA/GPU
try:
    import torch
    if torch.cuda.is_available():
        print(f"    ✅ GPU disponible: {torch.cuda.get_device_name(0)}")
    else:
        print(f"    ⓘ GPU no disponible (usará CPU)")
except Exception as e:
    print(f"    ⓘ No se pudo verificar GPU: {e}")

# Verificar micrófono
try:
    import speech_recognition as sr
    mic = sr.Microphone()
    print(f"    ✅ Micrófono detectado")
except Exception as e:
    print(f"    ⚠️  Micrófono: {str(e)}")
    print("       Nota: Aún puedes usar entrada de texto")

print("\n" + "="*60)
print("  RESULTADO: ✅ TODO LISTO PARA EJECUTAR")
print("="*60)
print("\nEjecuta con:")
print("  python agente_bert_gui.py")
print()
