# 📋 Archivos de Distribución - Agente OS BERT

Este documento lista todos los archivos necesarios para distribuir el proyecto a otros computadores.

## ✅ Archivos Creados

### Archivos de Instalación

| Archivo | Propósito | Uso |
|---------|-----------|-----|
| `requirements.txt` | Lista de dependencias Python | `pip install -r requirements.txt` |
| `instalar.bat` | Script automático para Windows | Doble clic en Windows |
| `instalar.sh` | Script automático para Linux/Mac | `chmod +x instalar.sh && ./instalar.sh` |
| `setup.py` | Configuración profesional del paquete | `pip install -e .` (opcional) |
| `verificar.py` | Verificador de dependencias | `python verificar.py` |

### Documentación

| Archivo | Contenido |
|---------|----------|
| `INSTALACION.md` | Guía completa de instalación |
| `README.md` | Descripción del proyecto (original) |
| `.gitignore` | Archivos a excluir de Git |

### Archivos Principales

| Archivo | Descripción |
|---------|------------|
| `agente_bert_gui.py` | **Programa principal** - GUI e IA |
| `transformers2.py` | Script de entrenamiento (opcional) |

## 📦 Estructura para Compartir

Para compartir con otros computadores:

```
agente-os-bert/
├── agente_bert_gui.py        ← PRINCIPAL
├── transformers2.py          ← Opcional
├── requirements.txt          ← IMPORTANTE
├── instalar.bat             ← Para Windows
├── instalar.sh              ← Para Linux/Mac
├── setup.py                 ← Distribución profesional
├── verificar.py             ← Verificación
├── INSTALACION.md           ← Guía de instalación
├── README.md                ← Descripción
└── .gitignore               ← Configuración Git
```

## 🚀 Proceso de Instalación en Otra PC

### Usuario en Windows:
```
1. Descomprime la carpeta
2. Abre PowerShell en la carpeta
3. Ejecuta: .\instalar.bat
4. Automáticamente se crea venv e instala todo
5. Ejecuta: python agente_bert_gui.py
```

### Usuario en Linux/Mac:
```
1. Descomprime la carpeta
2. Abre terminal en la carpeta
3. Ejecuta: bash instalar.sh
4. Automáticamente se crea venv e instala todo
5. Ejecuta: python agente_bert_gui.py
```

### Método Manual (todas las plataformas):
```
1. python -m venv venv
2. Activa: ./venv/Scripts/activate (Windows) o source venv/bin/activate (Linux/Mac)
3. pip install -r requirements.txt
4. python agente_bert_gui.py
```

## 📊 Detalles de Dependencias

```
torch                2.1.1      - Framework de Deep Learning
transformers        4.35.2     - Modelos BERT
SpeechRecognition   3.10.1     - Reconocimiento de voz
pyttsx3             2.90       - Síntesis de voz
numpy               1.24.3     - Computación científica
scipy               1.11.4     - Funciones científicas
tqdm                4.66.1     - Barras de progreso
pyaudio             0.2.13     - Audio input/output en Python compatibles
```

## ⚙️ Verificación Rápida

Antes de ejecutar:
```bash
python verificar.py
```

Esto verifica:
- ✅ Versión de Python
- ✅ Todos los paquetes instalados
- ✅ Hardware disponible (GPU)
- ✅ Micrófono detectado
- ✅ Estructura de archivos

## 📝 Cambios a Hacer Antes de Distribuir

Si quieres personalizar antes de compartir:

1. **Actualizar README.md** con tu información
2. **Modificar INSTALACION.md** si necesitas instrucciones específicas
3. **Agregar más ejemplos** en `DATASET_ENTRENAMIENTO`
4. **Personalizar apps** en `MAPA_APPS` según región

## 🔐 Seguridad

El archivo `.gitignore` asegura que NO se compartan:
- ❌ Entorno virtual (`venv/`)
- ❌ Caché Python (`__pycache__/`)
- ❌ Modelos grandes descargados (se bajan automáticamente)
- ❌ Archivos de sistema (`.DS_Store`, `Thumbs.db`)

## 📦 Tamaño Esperado

```
Carpeta sin venv:        ~200 MB (incluye modelo descargado)
Carpeta con venv:        ~800 MB (después de instalar)
Descarga de dependencias: ~2.5 GB (primera vez)
```

## ✨ Compatibilidad

- ✅ Windows 10/11 (Python 3.10+)
- ✅ Linux (Ubuntu/Debian, Python 3.10+)
- ✅ macOS (Intel/M1/M2, Python 3.10+)

## 🆘 Si Algo Falla

1. Ejecuta `python verificar.py` para diagnosticar
2. Revisa `INSTALACION.md` - Solución de problemas
3. Asegúrate de tener Python 3.10+ (`python --version`)
4. Intenta instalar manualmente: `pip install -r requirements.txt --upgrade`

---

**Fecha de creación**: 2026-06-24  
**Versión**: 1.0.0  
**Autor**: Equipo IA
