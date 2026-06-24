# Instrucciones para ejecutar transformers2.py

Requisitos:
- Python 3.10+ (recomendado)

Instalación (pip):

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate     # Windows PowerShell
pip install --upgrade pip
pip install -r requirements.txt
```

Instalación (conda):

```bash
conda create -n iaenv python=3.10 -y
conda activate iaenv
pip install -r requirements.txt
```

Uso:

```bash
python transformers2.py
```

Notas:
- Si no tienes GPU, la instalación de `torch` instalará la versión CPU por defecto.
- Si tienes GPU NVIDIA y quieres aprovechar CUDA, instala `torch` siguiendo las instrucciones en https://pytorch.org/
