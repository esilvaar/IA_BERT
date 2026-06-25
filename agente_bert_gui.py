import os
import re
import sys
import platform
import subprocess
import webbrowser
import warnings
import threading
import random
import queue
import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
from pathlib import Path

warnings.filterwarnings("ignore")

import torch
from torch.optim import AdamW
from torch.optim.lr_scheduler import LinearLR
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# ==============================================================================
# CONFIGURACIÓN DE ALMACENAMIENTO
# ==============================================================================
MODEL_DIR = Path(__file__).parent / "modelo_bert"
MODEL_PATH = MODEL_DIR / "modelo.pt"
TOKENIZADOR_PATH = MODEL_DIR / "tokenizador"
MODEL_DIR.mkdir(exist_ok=True)

# ==============================================================================
# 1. UTILIDADES DEL SISTEMA OPERATIVO
# ==============================================================================
OS_ACTUAL = platform.system()   # "Windows", "Linux", "Darwin"

# Detectar entorno de escritorio en Linux
DE_ACTUAL = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
SESSION_TYPE = os.environ.get("XDG_SESSION_TYPE", "").lower()

def _es_windows() -> bool:
    return OS_ACTUAL == "Windows"

def _es_linux() -> bool:
    return OS_ACTUAL == "Linux"

def _es_mac() -> bool:
    return OS_ACTUAL == "Darwin"

def _es_kde() -> bool:
    return "kde" in DE_ACTUAL or "plasma" in DE_ACTUAL

def _tiene_binario(nombre: str) -> bool:
    """Verifica si un binario existe en el PATH."""
    return subprocess.call(
        ["which", nombre],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    ) == 0

def _lanzar(cmd_windows=None, cmd_linux=None, cmd_mac=None, fallback_linux=None):
    """Lanza un proceso de forma no bloqueante según el SO."""
    try:
        if _es_windows() and cmd_windows:
            subprocess.Popen(cmd_windows, shell=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif _es_mac() and cmd_mac:
            subprocess.Popen(cmd_mac, shell=False,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif _es_linux():
            candidatos = ([cmd_linux] if cmd_linux else []) + (fallback_linux or [])
            for candidato in candidatos:
                if not candidato:
                    continue
                binario = candidato[0] if isinstance(candidato, list) else candidato.split()[0]
                if _tiene_binario(binario):
                    subprocess.Popen(
                        candidato,
                        shell=isinstance(candidato, str),
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                    return
    except Exception as e:
        print(f"[WARN] _lanzar: {e}")


# ==============================================================================
# VOZ (con manejo de errores robusto para Linux/CachyOS)
# ==============================================================================
_voz_disponible = False
_voz_engine = None

def _init_voz():
    """Inicializa pyttsx3. Retorna False si no está disponible."""
    global _voz_engine, _voz_disponible
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 170)
        engine.setProperty("volume", 1.0)
        _voz_engine = engine
        _voz_disponible = True
        print("✅ Motor de voz inicializado")
        return True
    except Exception as e:
        print(f"⚠️  Motor de voz no disponible: {e}")
        print("   Instala espeak-ng: sudo pacman -S espeak-ng")
        _voz_disponible = False
        return False

def hablar(texto: str):
    """Síntesis de voz en hilo separado para no bloquear la GUI."""
    if not _voz_disponible or _voz_engine is None:
        return
    def _tts():
        try:
            _voz_engine.say(texto)
            _voz_engine.runAndWait()
        except Exception:
            pass
    t = threading.Thread(target=_tts, daemon=True)
    t.start()

def escuchar() -> str:
    """Captura audio del micrófono y lo convierte a texto."""
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 4000
        with sr.Microphone() as source:
            print("🎤 Escuchando...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=10)
        print("⏳ Procesando audio...")
        texto = recognizer.recognize_google(audio, language="es-ES")
        print(f"✅ Texto capturado: {texto}")
        return texto
    except ImportError:
        print("⚠️  speech_recognition no instalado")
        return ""
    except Exception as e:
        print(f"❌ Error al capturar audio: {e}")
        return ""


# ==============================================================================
# 2. MAPA DE URLs
# ==============================================================================
MAPA_URL = {
    "google": "www.google.com", "bing": "www.bing.com", "duckduckgo": "duckduckgo.com",
    "yahoo": "www.yahoo.com", "yandex": "yandex.com",
    "youtube": "www.youtube.com", "twitch": "www.twitch.tv", "netflix": "www.netflix.com",
    "primevideo": "www.primevideo.com", "hulu": "www.hulu.com",
    "disneyplus": "www.disneyplus.com", "disney": "www.disneyplus.com",
    "hbomax": "www.max.com", "max": "www.max.com",
    "facebook": "www.facebook.com", "instagram": "www.instagram.com",
    "twitter": "twitter.com", "x": "x.com", "tiktok": "www.tiktok.com",
    "linkedin": "www.linkedin.com", "reddit": "www.reddit.com",
    "pinterest": "www.pinterest.com", "snapchat": "www.snapchat.com",
    "whatsapp": "web.whatsapp.com",
    "github": "github.com", "gitlab": "gitlab.com",
    "stackoverflow": "stackoverflow.com",
    "notion": "www.notion.so", "jira": "www.atlassian.com/software/jira",
    "confluence": "www.atlassian.com/software/confluence", "trello": "trello.com",
    "slack": "slack.com", "teams": "teams.microsoft.com",
    "zoom": "zoom.us", "meet": "meet.google.com",
    "calendar": "calendar.google.com", "drive": "drive.google.com",
    "dropbox": "www.dropbox.com",
    "chatgpt": "chatgpt.com", "openai": "openai.com", "claude": "claude.ai",
    "gemini": "gemini.google.com", "copilot": "copilot.microsoft.com",
    "perplexity": "www.perplexity.ai", "huggingface": "huggingface.co",
    "amazon": "www.amazon.com", "ebay": "www.ebay.com",
    "mercadolibre": "www.mercadolibre.com", "aliexpress": "www.aliexpress.com",
    "paypal": "www.paypal.com",
    "wikipedia": "www.wikipedia.org", "coursera": "www.coursera.org",
    "udemy": "www.udemy.com", "duolingo": "www.duolingo.com",
    "bbc": "www.bbc.com", "cnn": "edition.cnn.com",
    "elmundo": "www.elmundo.es", "elpais": "elpais.com",
    "spotify": "open.spotify.com", "soundcloud": "soundcloud.com",
    "bandcamp": "bandcamp.com",
    "archlinux": "archlinux.org", "aur": "aur.archlinux.org",
}

_RE_URL_CRUDA = re.compile(
    r"(https?://[^\s]+|www\.[^\s]+\.[a-zA-Z]{2,}|[a-zA-Z0-9\-]+\.(com|org|net|io|ai|dev|co|cl|es|mx)[^\s]*)",
    re.IGNORECASE
)

def extraer_url(entrada: str) -> str:
    match = _RE_URL_CRUDA.search(entrada)
    if match:
        url = match.group(0)
        if not url.startswith("http"):
            url = "https://" + url
        return url
    tokens = re.sub(r"[,\.\!\?]", "", entrada.lower()).split()
    for token in tokens:
        if token in MAPA_URL:
            return "https://" + MAPA_URL[token]
    verbos_cmd = {
        "abre", "navega", "navegar", "busca", "ve", "entra", "ingresa",
        "la", "el", "a", "en", "un", "una", "pagina", "página",
        "sitio", "web", "por", "favor"
    }
    query_tokens = [t for t in tokens if t not in verbos_cmd]
    query = "+".join(query_tokens) if query_tokens else "search"
    return f"https://www.google.com/search?q={query}"


# ==============================================================================
# 3. MAPA DE APLICACIONES (optimizado para CachyOS / KDE / Wayland)
# ==============================================================================
MAPA_APPS = {
    # Navegadores
    "chrome":       {"windows": "start chrome",
                     "linux": ["google-chrome", "google-chrome-stable", "chromium"],
                     "mac": ["open", "-a", "Google Chrome"]},
    "firefox":      {"windows": "start firefox",
                     "linux": ["firefox"],
                     "mac": ["open", "-a", "Firefox"]},
    "edge":         {"windows": "start msedge",
                     "linux": ["microsoft-edge", "microsoft-edge-stable"],
                     "mac": ["open", "-a", "Microsoft Edge"]},
    "brave":        {"windows": "start brave",
                     "linux": ["brave", "brave-browser", "brave-browser-stable"],
                     "mac": ["open", "-a", "Brave Browser"]},
    "vivaldi":      {"windows": "start vivaldi",
                     "linux": ["vivaldi", "vivaldi-stable"],
                     "mac": ["open", "-a", "Vivaldi"]},
    # Editores de código
    "vscode":       {"windows": "code",
                     "linux": ["code", "code-oss"],
                     "mac": ["open", "-a", "Visual Studio Code"]},
    "code":         {"windows": "code",
                     "linux": ["code", "code-oss"],
                     "mac": ["open", "-a", "Visual Studio Code"]},
    "sublime":      {"windows": "start subl",
                     "linux": ["subl", "sublime_text"],
                     "mac": ["open", "-a", "Sublime Text"]},
    "vim":          {"windows": "vim",  "linux": ["vim", "nvim"], "mac": ["vim"]},
    "neovim":       {"windows": "nvim", "linux": ["nvim"],        "mac": ["nvim"]},
    "nvim":         {"windows": "nvim", "linux": ["nvim"],        "mac": ["nvim"]},
    "gedit":        {"windows": "notepad",
                     "linux": ["gedit", "kate", "mousepad", "xed"],
                     "mac": ["open", "-a", "TextEdit"]},
    "kate":         {"windows": "notepad",
                     "linux": ["kate"],
                     "mac": ["open", "-a", "TextEdit"]},
    "nano":         {"windows": "notepad", "linux": ["nano"], "mac": ["nano"]},
    "notepad":      {"windows": "notepad",
                     "linux": ["kate", "gedit", "mousepad"],
                     "mac": ["open", "-a", "TextEdit"]},
    # Ofimática
    "word":         {"windows": "start winword",
                     "linux": ["libreoffice", "--writer"],
                     "mac": ["open", "-a", "Microsoft Word"]},
    "excel":        {"windows": "start excel",
                     "linux": ["libreoffice", "--calc"],
                     "mac": ["open", "-a", "Microsoft Excel"]},
    "powerpoint":   {"windows": "start powerpnt",
                     "linux": ["libreoffice", "--impress"],
                     "mac": ["open", "-a", "Microsoft PowerPoint"]},
    "libreoffice":  {"windows": "start soffice",
                     "linux": ["libreoffice"],
                     "mac": ["open", "-a", "LibreOffice"]},
    "writer":       {"windows": "start soffice --writer",
                     "linux": ["libreoffice", "--writer"],
                     "mac": ["open", "-a", "LibreOffice"]},
    "calc":         {"windows": "start soffice --calc",
                     "linux": ["libreoffice", "--calc"],
                     "mac": ["open", "-a", "LibreOffice"]},
    # Multimedia
    "spotify":      {"windows": "start spotify",
                     "linux": ["spotify", "spotify-launcher"],
                     "mac": ["open", "-a", "Spotify"]},
    "vlc":          {"windows": "start vlc",
                     "linux": ["vlc"],
                     "mac": ["open", "-a", "VLC"]},
    "rhythmbox":    {"windows": "start wmplayer",
                     "linux": ["rhythmbox", "elisa", "cantata"],
                     "mac": ["open", "-a", "Music"]},
    "audacious":    {"windows": "start wmplayer",
                     "linux": ["audacious"],
                     "mac": ["open", "-a", "Music"]},
    "elisa":        {"windows": "start wmplayer",
                     "linux": ["elisa"],
                     "mac": ["open", "-a", "Music"]},
    # Mensajería
    "discord":      {"windows": "start discord",
                     "linux": ["discord", "discord-canary"],
                     "mac": ["open", "-a", "Discord"]},
    "slack":        {"windows": "start slack",
                     "linux": ["slack"],
                     "mac": ["open", "-a", "Slack"]},
    "telegram":     {"windows": "start telegram",
                     "linux": ["telegram-desktop", "telegram"],
                     "mac": ["open", "-a", "Telegram"]},
    "whatsapp":     {"windows": "start whatsapp",
                     "linux": ["whatsapp-nativefier", "whatsapp"],
                     "mac": ["open", "-a", "WhatsApp"]},
    "zoom":         {"windows": "start zoom",
                     "linux": ["zoom"],
                     "mac": ["open", "-a", "zoom.us"]},
    "teams":        {"windows": "start teams",
                     "linux": ["teams", "teams-for-linux"],
                     "mac": ["open", "-a", "Microsoft Teams"]},
    "skype":        {"windows": "start skype",
                     "linux": ["skype"],
                     "mac": ["open", "-a", "Skype"]},
    # Utilidades del sistema — KDE primero para CachyOS
    "calculadora":  {"windows": "calc",
                     "linux": ["kcalc", "gnome-calculator", "galculator", "qalculate-gtk"],
                     "mac": ["open", "-a", "Calculator"]},
    "calculator":   {"windows": "calc",
                     "linux": ["kcalc", "gnome-calculator", "galculator"],
                     "mac": ["open", "-a", "Calculator"]},
    "paint":        {"windows": "mspaint",
                     "linux": ["krita", "pinta", "gimp"],
                     "mac": ["open", "-a", "Preview"]},
    "gimp":         {"windows": "start gimp",
                     "linux": ["gimp"],
                     "mac": ["open", "-a", "GIMP"]},
    "krita":        {"windows": "start krita",
                     "linux": ["krita"],
                     "mac": ["open", "-a", "Krita"]},
    # Gestores de archivos — dolphin primero para CachyOS KDE
    "explorador":   {"windows": "explorer",
                     "linux": ["dolphin", "nautilus", "thunar", "nemo", "pcmanfm"],
                     "mac": ["open", "."]},
    "archivos":     {"windows": "explorer",
                     "linux": ["dolphin", "nautilus", "thunar", "nemo"],
                     "mac": ["open", "."]},
    "dolphin":      {"windows": "explorer",
                     "linux": ["dolphin"],
                     "mac": ["open", "."]},
    "nautilus":     {"windows": "explorer",
                     "linux": ["nautilus"],
                     "mac": ["open", "."]},
    "thunar":       {"windows": "explorer",
                     "linux": ["thunar"],
                     "mac": ["open", "."]},
    # Monitor del sistema — plasma-systemmonitor es KDE 6 (CachyOS)
    "taskmanager":  {"windows": "taskmgr",
                     "linux": ["plasma-systemmonitor", "ksysguard", "gnome-system-monitor", "htop"],
                     "mac": ["open", "-a", "Activity Monitor"]},
    "monitor":      {"windows": "taskmgr",
                     "linux": ["plasma-systemmonitor", "ksysguard", "gnome-system-monitor"],
                     "mac": ["open", "-a", "Activity Monitor"]},
    # Configuración del sistema — systemsettings es KDE
    "configuracion": {"windows": "start ms-settings:",
                      "linux": ["systemsettings", "systemsettings5", "gnome-control-center"],
                      "mac": ["open", "-a", "System Settings"]},
    "ajustes":      {"windows": "start ms-settings:",
                     "linux": ["systemsettings", "systemsettings5", "gnome-control-center"],
                     "mac": ["open", "-a", "System Settings"]},
    # Dev / DevOps
    "postman":      {"windows": "start postman",
                     "linux": ["postman"],
                     "mac": ["open", "-a", "Postman"]},
    "docker":       {"windows": "start docker",
                     "linux": ["docker"],
                     "mac": ["open", "-a", "Docker"]},
    "virtualbox":   {"windows": "start virtualbox",
                     "linux": ["virtualbox", "VirtualBox"],
                     "mac": ["open", "-a", "VirtualBox"]},
    # Productividad
    "obsidian":     {"windows": "start obsidian",
                     "linux": ["obsidian"],
                     "mac": ["open", "-a", "Obsidian"]},
    "notion":       {"windows": "start notion",
                     "linux": ["notion-app", "notion"],
                     "mac": ["open", "-a", "Notion"]},
    # Terminales como aplicaciones
    "kitty":        {"windows": "start kitty",
                     "linux": ["kitty"],
                     "mac": ["open", "-a", "kitty"]},
    "alacritty":    {"windows": "start alacritty",
                     "linux": ["alacritty"],
                     "mac": ["open", "-a", "Alacritty"]},
    "konsole":      {"windows": "start konsole",
                     "linux": ["konsole"],
                     "mac": ["open", "-a", "Terminal"]},
}


def extraer_nombre_app(entrada: str) -> str | None:
    entrada_lower = entrada.lower()
    for clave in sorted(MAPA_APPS.keys(), key=len, reverse=True):
        if re.search(r'\b' + re.escape(clave) + r'\b', entrada_lower):
            return clave
    return None


# ==============================================================================
# 4. ACTION HANDLERS
# ==============================================================================

def accion_directorio(entrada: str) -> str:
    match = re.search(
        r'(?:llamada?|nombre[d]?|con nombre|de)\s+["\']?([a-zA-Z0-9_\-áéíóúñ ]+)["\']?',
        entrada, re.IGNORECASE
    )
    nombre_carpeta = match.group(1).strip().replace(" ", "_") if match else "AgenteCarpeta_AutoAtencion"

    if _es_windows() or _es_mac():
        base = os.path.join(os.path.expanduser("~"), "Desktop")
    else:
        desktop_linux = os.path.join(os.path.expanduser("~"), "Escritorio")
        base = desktop_linux if os.path.isdir(desktop_linux) else os.path.expanduser("~")

    ruta = os.path.join(base, nombre_carpeta)
    os.makedirs(ruta, exist_ok=True)
    return f"Carpeta creada -> {ruta}"


def accion_navegador(entrada: str) -> str:
    url = extraer_url(entrada)
    webbrowser.open(url)
    return f"Navegador abierto -> {url}"


def accion_terminal(entrada: str) -> str:
    """
    Abre una terminal. En CachyOS la prioridad es:
    kitty / alacritty / konsole / xterm
    """
    if _es_kde():
        linux_preferida = ["konsole"]
        fallback = [
            ["kitty"], ["alacritty"], ["xterm"],
            ["gnome-terminal"], ["xfce4-terminal"], ["tilix"]
        ]
    else:
        linux_preferida = ["kitty"]
        fallback = [
            ["alacritty"], ["konsole"], ["gnome-terminal"],
            ["xterm"], ["xfce4-terminal"], ["tilix"]
        ]

    _lanzar(
        cmd_windows="start cmd",
        cmd_linux=linux_preferida,
        cmd_mac=["open", "-a", "Terminal"],
        fallback_linux=fallback
    )
    return "Terminal abierta"


def accion_abrir_app(entrada: str) -> str:
    clave = extraer_nombre_app(entrada)

    if clave and clave in MAPA_APPS:
        info = MAPA_APPS[clave]

        if _es_windows():
            cmd = info.get("windows")
            if cmd:
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Abriendo '{clave}'"
        elif _es_mac():
            cmd = info.get("mac")
            if cmd:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Abriendo '{clave}'"
        else:
            candidatos_raw = info.get("linux", [])
            if candidatos_raw and isinstance(candidatos_raw[0], str):
                candidatos = [candidatos_raw]
            else:
                candidatos = candidatos_raw

            for cmd_lista in candidatos:
                binario = cmd_lista[0]
                if _tiene_binario(binario):
                    subprocess.Popen(cmd_lista,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return f"Abriendo '{clave}'"
            return f"Aplicacion '{clave}' no encontrada. Prueba: sudo pacman -S {clave}"
    else:
        tokens = entrada.lower().split()
        verbos = {
            "abre", "abrir", "inicia", "iniciar", "ejecuta", "lanza", "pon",
            "quiero", "necesito", "la", "el", "un", "una", "por", "favor",
            "app", "aplicacion", "aplicacion", "programa", "software"
        }
        candidatos_nombre = [t for t in tokens if t not in verbos and len(t) > 2]
        nombre_app = candidatos_nombre[0] if candidatos_nombre else None

        if nombre_app:
            if _es_linux():
                if _tiene_binario(nombre_app):
                    subprocess.Popen([nombre_app],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return f"Intentando abrir '{nombre_app}'"
                return f"'{nombre_app}' no encontrado. Prueba: sudo pacman -S {nombre_app}"
            elif _es_windows():
                subprocess.Popen(f"start {nombre_app}", shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Intentando abrir '{nombre_app}'"

    return "No pude identificar que aplicacion abrir"


def accion_reporte(entrada: str) -> str:
    """Abre un editor de texto apropiado según el DE."""
    if _es_kde():
        linux_preferida = ["kate"]
        fallback = [["gedit"], ["mousepad"], ["xed"], ["nano"]]
    else:
        linux_preferida = ["gedit"]
        fallback = [["kate"], ["mousepad"], ["xed"], ["nano"]]

    _lanzar(
        cmd_windows="notepad",
        cmd_linux=linux_preferida,
        cmd_mac=["open", "-a", "TextEdit"],
        fallback_linux=fallback
    )
    return "Editor de texto abierto"


def accion_captura(entrada: str) -> str:
    """Toma una captura de pantalla."""
    _lanzar(
        cmd_windows="snippingtool",
        cmd_linux=["spectacle"],
        cmd_mac=["screencapture", "-i", "/tmp/captura.png"],
        fallback_linux=[["gnome-screenshot"], ["flameshot", "gui"], ["scrot"]]
    )
    return "Herramienta de captura abierta"


def accion_volumen(entrada: str) -> str:
    """Sube, baja o mutea el volumen del sistema via pactl."""
    entrada_lower = entrada.lower()
    if any(p in entrada_lower for p in ("mute", "silenci", "silencia", "callar")):
        cmd = "pactl set-sink-mute @DEFAULT_SINK@ toggle"
        accion = "Volumen silenciado/activado"
    elif any(p in entrada_lower for p in ("sube", "subir", "aumenta", "mas volumen")):
        cmd = "pactl set-sink-volume @DEFAULT_SINK@ +10%"
        accion = "Volumen subido 10%"
    elif any(p in entrada_lower for p in ("baja", "bajar", "reduce", "menos volumen")):
        cmd = "pactl set-sink-volume @DEFAULT_SINK@ -10%"
        accion = "Volumen bajado 10%"
    else:
        return "No entendi la accion de volumen (sube/baja/silencia)"

    if _es_linux():
        result = subprocess.run(cmd, shell=True, capture_output=True)
        return accion if result.returncode == 0 else f"Error con pactl: {result.stderr.decode()}"
    return "Control de volumen por voz solo disponible en Linux"


def accion_brillo(entrada: str) -> str:
    """Sube o baja el brillo via brightnessctl (CachyOS)."""
    entrada_lower = entrada.lower()
    if any(p in entrada_lower for p in ("sube", "subir", "aumenta", "mas brillo")):
        cmd = "brightnessctl set +10%"
        accion = "Brillo subido 10%"
    elif any(p in entrada_lower for p in ("baja", "bajar", "reduce", "menos brillo")):
        cmd = "brightnessctl set 10%-"
        accion = "Brillo bajado 10%"
    else:
        return "No entendi la accion de brillo (sube/baja)"

    if _es_linux():
        if _tiene_binario("brightnessctl"):
            result = subprocess.run(cmd, shell=True, capture_output=True)
            return accion if result.returncode == 0 else f"Error: {result.stderr.decode()}"
        return "brightnessctl no instalado. Prueba: sudo pacman -S brightnessctl"
    return "Control de brillo solo disponible en Linux"


def accion_info_sistema(entrada: str) -> str:
    """Muestra información básica del sistema."""
    info = [
        f"SO: {platform.system()} {platform.release()}",
        f"Arquitectura: {platform.machine()}",
        f"Python: {sys.version.split()[0]}",
        f"DE: {DE_ACTUAL or 'desconocido'}",
        f"Sesion: {SESSION_TYPE or 'desconocido'}",
        f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU mode'}"
    ]
    return " | ".join(info)


ACTION_HANDLER = {
    "DIRECTORIO":   accion_directorio,
    "NAVEGADOR":    accion_navegador,
    "TERMINAL":     accion_terminal,
    "ABRIR_APP":    accion_abrir_app,
}


# ==============================================================================
# 5. MODELO BERT
# ==============================================================================
MODELO_BASE = "dccuchile/bert-base-spanish-wwm-uncased"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Dispositivo de computo: {DEVICE}")

CATEGORIAS = [
    "DIRECTORIO", "NAVEGADOR", "TERMINAL", "ABRIR_APP", "SALUDO"
]

# ==============================================================================
# 6. DATASET ENRIQUECIDO
# ==============================================================================
DATASET_ENTRENAMIENTO = [
    # DIRECTORIO (0)
    ("crea una carpeta nueva", 0),
    ("haz un directorio en el escritorio", 0),
    ("necesito crear una carpeta", 0),
    ("crea un nuevo directorio llamado proyectos", 0),
    ("abre una carpeta nueva por favor", 0),
    ("haz una carpeta llamada trabajo", 0),
    ("genera un directorio para mis archivos", 0),
    ("necesito una nueva carpeta en el escritorio", 0),
    ("crea la carpeta de documentos", 0),
    ("puedes crear un directorio de descargas", 0),
    ("quiero un nuevo directorio en el sistema", 0),
    ("haz una carpeta para guardar mis fotos", 0),
    ("crea un folder con el nombre musica", 0),
    ("organiza mis archivos en una carpeta", 0),
    ("nueva carpeta en el escritorio por favor", 0),
    ("genera una carpeta llamada respaldos", 0),
    ("necesito un directorio nuevo para el proyecto", 0),
    ("pon una carpeta en el escritorio", 0),
    ("crea directorio de trabajo", 0),
    ("haz una carpeta de fotos", 0),
    # NAVEGADOR (1)
    ("abre el navegador web", 1),
    ("navegar a www.google.com", 1),
    ("abre una pagina de internet", 1),
    ("quiero buscar en la web", 1),
    ("abre chrome o firefox", 1),
    ("ve a youtube", 1),
    ("navega a chatgpt", 1),
    ("abre instagram en el navegador", 1),
    ("busca noticias en la web", 1),
    ("abre github", 1),
    ("quiero entrar a linkedin", 1),
    ("ve a netflix", 1),
    ("abre el sitio de wikipedia", 1),
    ("buscame informacion sobre python en google", 1),
    ("abre el navegador y ve a reddit", 1),
    ("pon el navegador en twitter", 1),
    ("quiero ver stackoverflow", 1),
    ("abre la pagina de amazon", 1),
    ("navega hasta el sitio de huggingface", 1),
    ("entra a notion en el browser", 1),
    ("abre claude.ai en el navegador", 1),
    ("ve a la pagina de udemy", 1),
    ("busca en la web las ultimas noticias", 1),
    ("abre el explorador de internet", 1),
    ("ingresa a la web de mi correo", 1),
    # TERMINAL (2)
    ("abre la consola", 2),
    ("inicia la terminal", 2),
    ("necesito el cmd", 2),
    ("abre una ventana de comandos", 2),
    ("quiero ver la terminal", 2),
    ("lanza la consola del sistema", 2),
    ("abre bash", 2),
    ("necesito una shell", 2),
    ("inicia la linea de comandos", 2),
    ("quiero ejecutar comandos", 2),
    ("abre powershell", 2),
    ("pon la terminal por favor", 2),
    ("abrir consola de texto", 2),
    ("necesito acceso a la terminal linux", 2),
    ("dame una ventana de bash", 2),
    ("abre xterm", 2),
    ("quiero la interfaz de linea de comandos", 2),
    ("abre gnome terminal", 2),
    ("abre kitty", 2),
    ("inicia alacritty", 2),
    ("necesito konsole", 2),
    ("lanza la terminal de kde", 2),
    # ABRIR_APP (3)
    ("abre spotify", 3),
    ("pon musica en spotify", 3),
    ("inicia spotify", 3),
    ("quiero escuchar spotify", 3),
    ("abre vlc", 3),
    ("pon algo de musica con vlc", 3),
    ("abre discord", 3),
    ("lanza discord por favor", 3),
    ("quiero entrar a discord", 3),
    ("abre vscode", 3),
    ("inicia visual studio code", 3),
    ("quiero programar abre vscode", 3),
    ("abre la calculadora", 3),
    ("necesito la calculadora", 3),
    ("inicia excel", 3),
    ("abre microsoft word", 3),
    ("lanza powerpoint", 3),
    ("abre libreoffice", 3),
    ("inicia telegram", 3),
    ("abre whatsapp", 3),
    ("lanza zoom", 3),
    ("quiero hacer una videollamada abre zoom", 3),
    ("abre el reproductor de musica", 3),
    ("inicia rhythmbox", 3),
    ("abre gimp para editar imagenes", 3),
    ("abre el explorador de archivos", 3),
    ("inicia obsidian", 3),
    ("lanza notion", 3),
    ("abre postman", 3),
    ("ejecuta docker", 3),
    ("quiero abrir slack", 3),
    ("inicia teams", 3),
    ("abre el administrador de tareas", 3),
    ("abre la configuracion del sistema", 3),
    ("abre brave browser", 3),
    ("inicia firefox", 3),
    ("quiero abrir el navegador chrome", 3),
    ("abre dolphin el gestor de archivos", 3),
    ("lanza krita para dibujar", 3),
    ("abre el monitor del sistema", 3),
    ("inicia elisa para musica", 3),
    ("necesito kate editor", 3),
    # SALUDO (4)
    ("hola que tal", 4),
    ("buenos dias", 4),
    ("hola como estas", 4),
    ("buenas tardes", 4),
    ("buenas noches", 4),
    ("hey como va todo", 4),
    ("hola agente", 4),
    ("que onda bot", 4),
    ("saludos que puedes hacer", 4),
    ("hola estoy aqui", 4),
    ("ey estas disponible", 4),
    ("buen dia bot", 4),
    ("hi me puedes ayudar", 4),
    ("hola de nuevo", 4),
    ("hola necesito ayuda", 4),
    ("oye hey", 4),
    ("muy buenas", 4),
    ("hello funcionas", 4),
    ("que tal agente como te va", 4),
    ("ey bot estas ahi", 4),
]


# ==============================================================================
# 7. KEYWORDS PARA ENSEMBLE
# ==============================================================================
KEYWORDS_ACCION = {
    "DIRECTORIO": {
        "carpeta", "directorio", "folder", "crea", "nuevo", "nueva", "crear",
        "organiza", "respaldo", "escritorio",
    },
    "NAVEGADOR": {
        "navega", "navegar", "busca", "buscame",
        "visita", "ve", "entra", "ingresa",
        "web", "internet", "pagina", "pagina", "sitio", "browser",
        "www", "http", "https", "url", "link",
        "google", "bing", "duckduckgo", "wikipedia", "reddit", "youtube",
        "netflix", "twitch", "instagram", "twitter", "facebook", "tiktok",
        "linkedin", "github", "gitlab", "stackoverflow",
        "chatgpt", "openai", "claude", "gemini", "perplexity", "huggingface",
        "amazon", "ebay", "mercadolibre", "paypal", "coursera", "udemy",
    },
    "TERMINAL": {
        "terminal", "consola", "cmd", "bash", "shell", "powershell", "xterm",
        "comandos", "comando", "linea", "prompt", "cli",
        "gnome-terminal", "konsole", "zsh", "kitty", "alacritty",
    },
    "ABRIR_APP": {
        "spotify", "vlc", "rhythmbox", "audacious", "elisa",
        "musica", "audio", "reproductor",
        "discord", "slack", "telegram", "whatsapp", "zoom", "teams",
        "vscode", "code", "sublime", "vim", "nvim", "ide", "programar",
        "postman", "docker", "virtualbox",
        "excel", "word", "powerpoint", "libreoffice", "writer",
        "calculadora", "calculator", "paint", "gimp", "krita",
        "dolphin", "nautilus", "thunar", "taskmanager",
        "configuracion", "ajustes",
        "chrome", "firefox", "edge", "brave", "vivaldi",
        "obsidian", "notion", "aplicacion", "app",
        "programa", "software", "inicia", "lanza",
    },
}

PREFIJOS_SALUDO = (
    "hola,", "hola", "buenos dias,", "buenos dias", "buenas tardes,",
    "buenas noches,", "oye,", "oye", "hey,", "hey", "buenas,", "ey,",
    "saludos,", "hi,", "hello,",
)


def detectar_categoria_por_keywords(frase: str) -> str | None:
    frase_n = re.sub(r"[,\.\!\?]", "", frase.lower())
    tokens = set(frase_n.split())

    conteo: dict[str, int] = {}
    for categoria, keywords in KEYWORDS_ACCION.items():
        hits = tokens & keywords
        if hits:
            conteo[categoria] = len(hits)

    if not conteo:
        return None

    return max(conteo, key=lambda k: conteo[k])


def limpiar_prefijo_saludo(frase: str) -> str:
    frase_lower = frase.lower()
    for prefijo in sorted(PREFIJOS_SALUDO, key=len, reverse=True):
        if frase_lower.startswith(prefijo):
            return frase[len(prefijo):].strip(" ,")
    return frase


# ==============================================================================
# 8. GUARDAR / CARGAR MODELO
# ==============================================================================
def guardar_modelo():
    try:
        torch.save(modelo.state_dict(), MODEL_PATH)
        tokenizador.save_pretrained(TOKENIZADOR_PATH)
        print(f"Modelo guardado en: {MODEL_PATH}")
        return True
    except Exception as e:
        print(f"Error al guardar modelo: {e}")
        return False


def cargar_modelo() -> bool:
    global modelo, tokenizador
    try:
        if MODEL_PATH.exists() and TOKENIZADOR_PATH.exists():
            print(f"Cargando modelo desde: {MODEL_PATH}")
            # weights_only=True evita FutureWarning en PyTorch >= 2.0
            modelo.load_state_dict(
                torch.load(MODEL_PATH, map_location=DEVICE, weights_only=True)
            )
            tokenizador = AutoTokenizer.from_pretrained(str(TOKENIZADOR_PATH))
            modelo.to(DEVICE)
            print("Modelo cargado correctamente")
            return True
    except Exception as e:
        print(f"Error al cargar modelo: {e}")
    return False


# ==============================================================================
# 9. CARGA DEL TOKENIZADOR Y MODELO BASE
# ==============================================================================
print(f"Descargando tokenizador base: '{MODELO_BASE}'...")
tokenizador = AutoTokenizer.from_pretrained(MODELO_BASE)

modelo = AutoModelForSequenceClassification.from_pretrained(
    MODELO_BASE, num_labels=len(CATEGORIAS)
)
modelo.to(DEVICE)

modelo_cargado = cargar_modelo()


# ==============================================================================
# 10. FINE-TUNING
# ==============================================================================
BATCH_SIZE = 8
EPOCHS = 25

def crear_batches(dataset, batch_size, shuffle=True):
    datos = list(dataset)
    if shuffle:
        random.shuffle(datos)
    batches = []
    for i in range(0, len(datos), batch_size):
        chunk = datos[i: i + batch_size]
        frases    = [x[0] for x in chunk]
        etiquetas = torch.tensor([x[1] for x in chunk], dtype=torch.long)
        inputs_t  = tokenizador(
            frases, padding=True, truncation=True,
            max_length=64, return_tensors="pt"
        )
        batches.append((inputs_t, etiquetas))
    return batches


def entrenar_modelo(callback_progreso=None):
    """Entrena el modelo. callback_progreso(epoch, total, loss) actualiza la GUI."""
    global modelo_cargado

    print("\n" + "="*50)
    print("  INICIANDO FINE-TUNING PARA AGENTE OS-BERT")
    print("="*50 + "\n")

    optimizador = AdamW(modelo.parameters(), lr=3e-5, weight_decay=0.01)
    pasos_totales = EPOCHS * max(1, len(DATASET_ENTRENAMIENTO) // BATCH_SIZE)
    pasos_warmup  = max(1, pasos_totales // 5)
    scheduler = LinearLR(
        optimizador, start_factor=0.1, end_factor=1.0,
        total_iters=pasos_warmup
    )

    modelo.train()
    paso_global = 0

    for epoch in range(EPOCHS):
        batches = crear_batches(DATASET_ENTRENAMIENTO, BATCH_SIZE, shuffle=True)
        perdida_ep = 0.0
        for inputs_b, labels_b in batches:
            inputs_b = {k: v.to(DEVICE) for k, v in inputs_b.items()}
            labels_b = labels_b.to(DEVICE)
            optimizador.zero_grad()
            outputs = modelo(**inputs_b, labels=labels_b)
            perdida = outputs.loss
            perdida.backward()
            torch.nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=1.0)
            optimizador.step()
            if paso_global < pasos_warmup:
                scheduler.step()
            paso_global += 1
            perdida_ep += perdida.item()

        loss_medio = perdida_ep / max(1, len(batches))
        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f"   Epoca {epoch+1:>2}/{EPOCHS} | Loss: {loss_medio:.4f}")
        if callback_progreso:
            callback_progreso(epoch + 1, EPOCHS, loss_medio)

    print("\n[OK] Entrenamiento completado!\n")
    guardar_modelo()
    modelo_cargado = True


if not modelo_cargado:
    entrenar_modelo()
else:
    print("[INFO] Modelo cargado desde archivo — Saltando entrenamiento\n")


# ==============================================================================
# 11. INFERENCIA CON ENSEMBLE
# ==============================================================================
def inferir(frase: str):

    def predecir_probs(texto: str):
        enc = tokenizador(
            texto,
            padding=True,
            truncation=True,
            max_length=64,
            return_tensors="pt"
        )

        enc = {k: v.to(DEVICE) for k, v in enc.items()}

        with torch.no_grad():
            logits = modelo(**enc).logits

        return torch.nn.functional.softmax(logits, dim=-1)[0]

    probs_original = predecir_probs(frase)

    frase_limpia = limpiar_prefijo_saludo(frase)

    if frase_limpia != frase:
        probs_limpia = predecir_probs(frase_limpia)
    else:
        probs_limpia = probs_original

    probs_ensemble = (probs_original + probs_limpia) / 2.0

    indice = torch.argmax(probs_ensemble).item()

    confianza = probs_ensemble[indice].item() * 100

    ranking = []

    for i, prob in enumerate(probs_ensemble):
        ranking.append(
            (
                CATEGORIAS[i],
                float(prob.item() * 100)
            )
        )

    ranking.sort(
        key=lambda x: x[1],
        reverse=True
    )

    return (
        CATEGORIAS[indice],
        confianza,
        frase_limpia,
        ranking
    )   

# ==============================================================================
# 12. GUI — TEMA OSCURO (estilo Catppuccin Mocha, adecuado para CachyOS)
# ==============================================================================
class AgenteBERTGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Agente OS BERT — CachyOS Edition")
        self.root.geometry("960x700")
        self.root.configure(bg="#1e1e2e")
        self.escuchando = False
        self._voz_disponible = _voz_disponible
        self._btn_voz_ref = None
        self.queue = queue.Queue()

        modelo.eval()
        self._construir_ui()
        self.procesar_cola()

    def _construir_ui(self):
        root = self.root

        # ── Título ──────────────────────────────────────────────────────────
        titulo_frame = tk.Frame(root, bg="#181825", height=56)
        titulo_frame.pack(fill=tk.X)
        titulo_frame.pack_propagate(False)

        tk.Label(
            titulo_frame,
            text="  AGENTE OS BERT  |  CachyOS Edition",
            font=("Monospace", 13, "bold"),
            bg="#181825", fg="#cba6f7"
        ).pack(side=tk.LEFT, padx=16, pady=14)

        de_label = (
            f"{DE_ACTUAL.upper() or '?'} | "
            f"{SESSION_TYPE.upper() or '?'} | "
            f"{'CUDA' if torch.cuda.is_available() else 'CPU'}"
        )
        tk.Label(
            titulo_frame, text=de_label,
            font=("Monospace", 9), bg="#181825", fg="#585b70"
        ).pack(side=tk.RIGHT, padx=16)

        # ── Chat ─────────────────────────────────────────────────────────────
        chat_frame = tk.Frame(root, bg="#1e1e2e")
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(10, 0))

        self.chat = scrolledtext.ScrolledText(
            chat_frame, wrap=tk.WORD, height=22,
            font=("Monospace", 10),
            bg="#313244", fg="#cdd6f4",
            insertbackground="#cdd6f4",
            state="disabled", relief=tk.FLAT, bd=0
        )
        self.chat.pack(fill=tk.BOTH, expand=True)

        self.chat.tag_configure("bot",     foreground="#a6e3a1")
        self.chat.tag_configure("user",    foreground="#89b4fa")
        self.chat.tag_configure("ia",      foreground="#fab387", font=("Monospace", 9))
        self.chat.tag_configure("error",   foreground="#f38ba8")
        self.chat.tag_configure("sistema", foreground="#585b70", font=("Monospace", 9, "italic"))
        self.chat.tag_configure("ok",      foreground="#94e2d5")

        # ── Entrada ───────────────────────────────────────────────────────────
        input_frame = tk.Frame(root, bg="#1e1e2e")
        input_frame.pack(fill=tk.X, padx=12, pady=(8, 0))

        tk.Label(
            input_frame, text="Comando:", font=("Monospace", 9, "bold"),
            bg="#1e1e2e", fg="#585b70"
        ).pack(anchor="w")

        self.input_field = tk.Entry(
            input_frame, font=("Monospace", 11),
            bg="#313244", fg="#cdd6f4",
            insertbackground="#cdd6f4",
            relief=tk.FLAT, bd=4
        )
        self.input_field.pack(fill=tk.X, pady=(4, 0))
        self.input_field.bind("<Return>", lambda e: self.procesar_entrada())
        self.input_field.focus_set()

        # ── Botones ───────────────────────────────────────────────────────────
        btn_frame = tk.Frame(root, bg="#1e1e2e")
        btn_frame.pack(fill=tk.X, padx=12, pady=8)

        bots = [
            ("Enviar",        self.procesar_entrada,    "#89b4fa", "#1e1e2e"),
            ("Voz",           self.iniciar_escucha_voz, "#a6e3a1", "#1e1e2e"),
            ("Limpiar",       self.limpiar_chat,        "#f38ba8", "#1e1e2e"),
            ("Info Sistema",  self._mostrar_info,       "#fab387", "#1e1e2e"),
        ]
        for texto, cmd, bg, fg in bots:
            b = tk.Button(
                btn_frame, text=texto, command=cmd,
                bg=bg, fg=fg, font=("Monospace", 10, "bold"),
                relief=tk.FLAT, padx=14, pady=6, cursor="hand2"
            )
            b.pack(side=tk.LEFT, padx=(0, 6))
            if texto == "Voz":
                self._btn_voz_ref = b

        # ── Estado ────────────────────────────────────────────────────────────
        estado_txt = (
            "Modelo cargado" if modelo_cargado else "Modelo entrenado"
        ) + (
            " | Voz activa" if _voz_disponible else " | Sin voz (instala espeak-ng)"
        )
        tk.Label(
            root, text=estado_txt,
            font=("Monospace", 8), bg="#181825", fg="#585b70", anchor="w"
        ).pack(fill=tk.X, side=tk.BOTTOM, ipady=4, padx=12)

        # ── Bienvenida ────────────────────────────────────────────────────────
        msgs = [
            ("bot", "Bienvenido al Agente OS BERT — CachyOS Edition"),
            ("sistema", ""),
            ("sistema", "Comandos disponibles:"),
            ("sistema", "  navega a github         -> abre navegador"),
            ("sistema", "  abre discord            -> lanza aplicacion"),
            ("sistema", "  crea una carpeta        -> crea directorio"),
            ("sistema", "  abre la terminal        -> lanza konsole/kitty"),
            ("sistema", ""),
        ]
        for tag, msg in msgs:
            self.escribir_chat(msg, tag=tag)

    # ── Chat ─────────────────────────────────────────────────────────────────

    def escribir_chat(self, texto: str, tag: str = "bot"):
        def _update():
            try:
                self.chat.config(state="normal")
                self.chat.insert(tk.END, str(texto) + "\n", tag)
                self.chat.config(state="disabled")
                self.chat.see(tk.END)
            except Exception:
                pass
        self.queue.put(_update)

    def procesar_cola(self):
        try:
            while True:
                callback = self.queue.get_nowait()
                callback()
                self.queue.task_done()
        except queue.Empty:
            pass
        self.root.after(50, self.procesar_cola)

    def limpiar_chat(self):
        try:
            self.chat.config(state="normal")
            self.chat.delete(1.0, tk.END)
            self.chat.config(state="disabled")
        except Exception:
            pass

    def _mostrar_info(self):
        info = accion_info_sistema("")
        self.escribir_chat(info, tag="ok")

    # ── Procesamiento ─────────────────────────────────────────────────────────

    def procesar_entrada(self):
        frase = self.input_field.get().strip()
        self.input_field.delete(0, tk.END)
        if not frase:
            return
        if frase.lower() in ("salir", "exit", "quit", "q"):
            self.escribir_chat("Hasta luego!", tag="sistema")
            self.root.after(800, self.root.quit)
            return
        self.escribir_chat(f"[TU] {frase}", tag="user")
        threading.Thread(
            target=self._procesar_en_thread,
            args=(frase,), daemon=True
        ).start()

    def _procesar_en_thread(self, frase_usuario):
            """Procesa la entrada en un thread separado."""

            try:

                cat_keyword = detectar_categoria_por_keywords(
                    frase_usuario
                )

                categoria_bert, nivel_confianza, frase_limpia, ranking = inferir(
                    frase_usuario
                )

                # Umbral para confiar en la predicción de BERT
                UMBRAL_BERT_ALTO = 80.0

                if cat_keyword and (nivel_confianza < UMBRAL_BERT_ALTO or categoria_bert == cat_keyword):
                    categoria_predicha = cat_keyword
                    if categoria_bert != cat_keyword:
                        enc = tokenizador(
                            frase_limpia,
                            padding=True,
                            truncation=True,
                            max_length=64,
                            return_tensors="pt"
                        )
                        enc = {
                            k: v.to(DEVICE)
                            for k, v in enc.items()
                        }
                        with torch.no_grad():
                            probs = torch.nn.functional.softmax(
                                modelo(**enc).logits,
                                dim=-1
                            )[0]
                        idx = CATEGORIAS.index(cat_keyword)
                        nivel_confianza = (
                            probs[idx].item() * 100
                        )
                        nivel_confianza = max(
                            nivel_confianza,
                            50.0
                        )
                else:
                    categoria_predicha = categoria_bert

                # ==================================================
                # MOSTRAR INFERENCIA COMPLETA
                # ==================================================

                self.escribir_chat("")
                self.escribir_chat("====================================")
                self.escribir_chat("INFERENCIA DEL MODELO")
                self.escribir_chat("====================================")

                self.escribir_chat(
                    f"Texto original : {frase_usuario}"
                )

                self.escribir_chat(
                    f"Texto limpio   : {frase_limpia}"
                )

                self.escribir_chat("")

                self.escribir_chat("Ranking de categorias:")

                for categoria, probabilidad in ranking:

                    self.escribir_chat(
                        f"  {categoria:<12} -> {probabilidad:6.2f}%"
                    )

                self.escribir_chat("")

                self.escribir_chat(
                    f"BERT           : {categoria_bert}"
                )

                if cat_keyword:
                    self.escribir_chat(
                        f"Keywords       : {cat_keyword}"
                    )

                self.escribir_chat(
                    f"Categoria final: {categoria_predicha}"
                )

                self.escribir_chat(
                    f"Confianza final: {nivel_confianza:.2f}%"
                )

                self.escribir_chat("====================================")
                self.escribir_chat("")

                # ==================================================
                # VALIDACION DE CONFIANZA
                # ==================================================

                UMBRAL = 30.0

                if nivel_confianza < UMBRAL:

                    self.escribir_chat(
                        "[BOT] No estoy seguro. Reformula el comando."
                    )

                    return

                # ==================================================
                # RESPUESTA
                # ==================================================

                if categoria_predicha == "SALUDO":

                    self.escribir_chat(
                        "[BOT] Hola! Soy tu agente de SO. Dime que quieres hacer."
                    )

                elif categoria_predicha in ACTION_HANDLER:

                    self.escribir_chat(
                        f"[BOT] Ejecutando: {categoria_predicha}..."
                    )

                    resultado = ACTION_HANDLER[
                        categoria_predicha
                    ](frase_usuario)

                    self.escribir_chat(
                        f"[OK] {resultado}"
                    )

                else:

                    self.escribir_chat(
                        "[BOT] Categoria no mapeada. Intenta otro comando."
                    )

            except Exception as e:

                import traceback

                self.escribir_chat(
                    "[ERROR]"
                )

                self.escribir_chat(
                    str(e)
                )

                self.escribir_chat(
                    traceback.format_exc()
                )
    # ── Voz ───────────────────────────────────────────────────────────────────

    def iniciar_escucha_voz(self):
        if not self._voz_disponible:
            self.escribir_chat(
                "Motor de voz no disponible. Instala: sudo pacman -S espeak-ng",
                tag="error"
            )
            return
        if self.escuchando:
            self.escribir_chat("Ya hay una captura de voz en progreso", tag="sistema")
            return
        self.escuchando = True
        if self._btn_voz_ref:
            self._btn_voz_ref.config(state="disabled", bg="#585b70")
        self.escribir_chat("Iniciando captura de voz...", tag="sistema")
        threading.Thread(target=self._escuchar_en_thread, daemon=True).start()

    def _escuchar_en_thread(self):
        try:
            self.escribir_chat("Habla ahora (max. 10 segundos)...", tag="sistema")
            texto = escuchar()
            if texto.strip():
                self.escribir_chat(f"[VOZ] {texto}", tag="user")
                self._procesar_en_thread(texto)
            else:
                self.escribir_chat("No se capto audio. Intenta de nuevo.", tag="error")
        except Exception as e:
            self.escribir_chat(f"[ERROR] {e}", tag="error")
        finally:
            def _restaurar():
                self.escuchando = False
                if self._btn_voz_ref:
                    self._btn_voz_ref.config(state="normal", bg="#a6e3a1")
            self.queue.put(_restaurar)


# ==============================================================================
# MAIN
# ==============================================================================
if __name__ == "__main__":
    _init_voz()
    root = tk.Tk()
    app = AgenteBERTGUI(root)
    root.mainloop()