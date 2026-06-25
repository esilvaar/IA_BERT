#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Setup para instalar Agente OS BERT como paquete Python
"""

from setuptools import setup, find_packages
from pathlib import Path

# Leer el README
this_directory = Path(__file__).parent
long_description = (this_directory / "INSTALACION.md").read_text(encoding="utf-8")

setup(
    name="agente-os-bert",
    version="1.0.0",
    description="Asistente inteligente para automatizar tareas del SO con reconocimiento de voz y BERT",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Equipo IA",
    author_email="contact@example.com",
    url="https://github.com/usuario/agente-os-bert",
    license="MIT",
    
    # Dependencias
    install_requires=[
        "SpeechRecognition==3.10.1",
        "pyaudio==0.2.13; python_version < '3.14'",
        "pyttsx3==2.90",
        "torch==2.1.1",
        "transformers==4.35.2",
        "tokenizers==0.14.1",
        "numpy==1.24.3",
        "scipy==1.11.4",
        "tqdm==4.66.1",
    ],
    
    # Metadatos
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Multimedia :: Sound/Audio :: Speech Recognition",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Operating System :: OS Independent",
    ],
    
    python_requires=">=3.10,<3.14",
    keywords="bert nlp voice recognition automation os-automation spanish",
    
    # Entry point (opcional, si quieres comando global)
    entry_points={
        "console_scripts": [
            "agente-bert=agente_bert_gui:main",
        ],
    },
    
    # Incluir archivos adicionales
    include_package_data=True,
    package_data={
        "": ["*.md", "*.txt"],
    },
    
    zip_safe=False,
)
