# 🤖 Agente OS BERT - Guía de Instalación

Asistente inteligente para automatizar tareas del SO con reconocimiento de voz y clasificación BERT.

El instalador busca automaticamente una version compatible de Python (3.10 a 3.13) y la usa para crear el entorno virtual aunque el Python por defecto del sistema sea otra version. En Linux/macOS, si no hay ninguna instalada, intenta usar `pyenv` para instalar Python 3.13.0 y continuar.

## 📋 Requisitos Previos

- **Python 3.10 a 3.13** ([Descargar](https://www.python.org/downloads/))
- **pip** (gestor de paquetes Python)
- **Micrófono** (para entrada de voz)

## 🚀 Instalación Rápida (Windows)

### Opción 1: Instalador Automático (Recomendado)

```powershell
# Haz doble clic en: instalar.bat
# O ejecuta desde PowerShell:
.\instalar.bat
```

### Opción 2: Manual

```powershell
# 1. Crear entorno virtual
python -m venv venv

# Si quieres fijar una version concreta, usa el ejecutable completo:
# py -3.13 -m venv venv

# 2. Activar entorno
.\venv\Scripts\activate.bat

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python agente_bert_gui.py
```

## 🐧 Instalación en Linux/Mac

### Opción 1: Instalador Automático

```bash
chmod +x instalar.sh
./instalar.sh
```

Si tu sistema no tiene Python 3.10 a 3.13, el instalador intentará usar `pyenv` para descargar una versión compatible. Si `pyenv` no está instalado, verás instrucciones para instalarlo.

### Opción 2: Manual

```bash
# 1. Crear entorno virtual
python3 -m venv venv

# Si quieres fijar una version concreta, usa el ejecutable completo:
# python3.13 -m venv venv

# 2. Activar entorno
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python agente_bert_gui.py
```

## 📦 Dependencias Principales

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| `torch` | 2.1.1 | Framework de Deep Learning |
| `transformers` | 4.35.2 | Modelos BERT y NLP |
| `SpeechRecognition` | 3.10.1 | Reconocimiento de voz |
| `pyttsx3` | 2.90 | Síntesis de voz |
| `pyaudio` | 0.2.13 | Entrada de micrófono en Python compatibles |

> Nota: este proyecto está validado para Python 3.10, 3.11, 3.12 y 3.13. Si usas otra versión, el instalador se detendrá antes de crear el entorno.

## 🎤 Primeros Pasos

Una vez instalado y ejecutando:

1. **Primera ejecución**: El modelo se entrenará (~30-60 segundos)
2. **Próximas ejecuciones**: Se carga desde archivo (~2-3 segundos)
3. **Prueba comandos**:
   - "abre youtube"
   - "crea una carpeta"
   - "abre discord"
   - "necesito hacer un reporte"

## 🔧 Solución de Problemas

### Error: "Python no está instalado"
```
→ Descarga Python desde https://www.python.org/
→ Marca "Add Python to PATH" durante la instalación
→ Reinicia la terminal
```

### Error: "No se detecta el micrófono"
```
→ Verifica permisos de micrófono en Configuración
→ En Linux: sudo usermod -aG audio $USER
→ Reinicia la sesión
```

### Error: "Modelo no se carga"
```
→ Asegúrate de que carpeta "modelo_bert/" existe
→ Primera ejecución puede requerir internet
→ Verifica espacio en disco (>2GB recomendado)
```

### Entorno virtual no activa (Windows)
```
Si obtienes error de ejecución:
→ Abre PowerShell como Administrador
→ Ejecuta: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned
→ Vuelve a intentar
```

## 📁 Estructura del Proyecto

```
IA/
├── agente_bert_gui.py      # Programa principal
├── requirements.txt        # Dependencias
├── instalar.bat           # Instalador (Windows)
├── instalar.sh            # Instalador (Linux/Mac)
├── README.md              # Este archivo
├── transformers2.py       # Script de entrenamiento (opcional)
└── modelo_bert/           # Modelos guardados (se crea automático)
    ├── modelo.pt          # Pesos del modelo BERT
    └── tokenizador/       # Tokenizer guardado
```

## 🤝 Contribuciones

Para mejorar el proyecto:

1. Amplía el dataset en `DATASET_ENTRENAMIENTO`
2. Añade nuevas aplicaciones en `MAPA_APPS`
3. Mejora keywords en `KEYWORDS_ACCION`

## 📝 Licencia

Proyecto educativo - Libre para usar y modificar

## ✨ Características Principales

- ✅ Reconocimiento de voz en español
- ✅ Clasificación BERT de 6 categorías
- ✅ Automatización de tareas del SO
- ✅ Persistencia de modelo entrenado
- ✅ Interfaz gráfica con Tkinter
- ✅ Cross-platform (Windows, Linux, Mac)

---

**¿Preguntas?** Revisa el código o modifica según necesites 🚀
