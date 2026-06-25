import os
import re
import sys
import platform
import subprocess
import webbrowser
import warnings
warnings.filterwarnings("ignore")

import random
import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
from pathlib import Path

import speech_recognition as sr
import pyttsx3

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

# ==========================================================
# VOZ
# ==========================================================

voz = pyttsx3.init()
voz.setProperty("rate", 170)
voz.setProperty("volume", 1.0)

def hablar(texto):
    voz.say(texto)
    voz.runAndWait()

def escuchar():
    """Captura audio del micrófono y lo convierte a texto."""
    try:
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
        
    except sr.UnknownValueError:
        print("⚠️ No se entendió el audio")
        return ""
    except sr.RequestError as e:
        print(f"❌ Error de conexión con Google: {e}")
        return ""
    except Exception as e:
        print(f"❌ Error al capturar audio: {e}")
        return ""

def _es_windows() -> bool:
    return OS_ACTUAL == "Windows"

def _es_linux() -> bool:
    return OS_ACTUAL == "Linux"

def _es_mac() -> bool:
    return OS_ACTUAL == "Darwin"

def _lanzar(cmd_windows=None, cmd_linux=None, cmd_mac=None, fallback_linux=None):
    try:
        if _es_windows() and cmd_windows:
            subprocess.Popen(cmd_windows, shell=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif _es_mac() and cmd_mac:
            subprocess.Popen(cmd_mac, shell=False,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif _es_linux():
            candidatos = ([cmd_linux] if isinstance(cmd_linux, list) else []) + (fallback_linux or [])
            for candidato in candidatos:
                binario = candidato[0] if isinstance(candidato, list) else candidato.split()[0]
                if subprocess.call(["which", binario],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL) == 0:
                    subprocess.Popen(candidato, shell=isinstance(candidato, str),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
    except Exception as e:
        pass


# ==============================================================================
# 2. EXTRACCIÓN DINÁMICA DE ENTIDADES
# ==============================================================================

MAPA_URL = {
    "google": "www.google.com", "bing": "www.bing.com", "duckduckgo": "duckduckgo.com",
    "yahoo": "www.yahoo.com", "yandex": "yandex.com",
    "youtube": "www.youtube.com", "twitch": "www.twitch.tv", "netflix": "www.netflix.com",
    "primevideo": "www.primevideo.com", "hulu": "www.hulu.com", "disneyplus": "www.disneyplus.com",
    "disney": "www.disneyplus.com", "hbomax": "www.max.com", "max": "www.max.com",
    "facebook": "www.facebook.com", "instagram": "www.instagram.com",
    "twitter": "twitter.com", "x": "x.com", "tiktok": "www.tiktok.com",
    "linkedin": "www.linkedin.com", "reddit": "www.reddit.com", "pinterest": "www.pinterest.com",
    "snapchat": "www.snapchat.com", "whatsapp": "web.whatsapp.com",
    "github": "github.com", "gitlab": "gitlab.com", "stackoverflow": "stackoverflow.com",
    "notion": "www.notion.so", "jira": "www.atlassian.com/software/jira",
    "confluence": "www.atlassian.com/software/confluence", "trello": "trello.com",
    "slack": "slack.com", "teams": "teams.microsoft.com", "zoom": "zoom.us",
    "meet": "meet.google.com", "calendar": "calendar.google.com",
    "drive": "drive.google.com", "dropbox": "www.dropbox.com",
    "chatgpt": "chatgpt.com", "openai": "openai.com", "claude": "claude.ai",
    "gemini": "gemini.google.com", "copilot": "copilot.microsoft.com",
    "perplexity": "www.perplexity.ai", "huggingface": "huggingface.co",
    "amazon": "www.amazon.com", "ebay": "www.ebay.com", "mercadolibre": "www.mercadolibre.com",
    "aliexpress": "www.aliexpress.com", "paypal": "www.paypal.com",
    "wikipedia": "www.wikipedia.org", "coursera": "www.coursera.org",
    "udemy": "www.udemy.com", "duolingo": "www.duolingo.com",
    "bbc": "www.bbc.com", "cnn": "edition.cnn.com", "elmundo": "www.elmundo.es",
    "elpais": "elpais.com",
    "spotify": "open.spotify.com", "soundcloud": "soundcloud.com",
    "bandcamp": "bandcamp.com",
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

    verbos_cmd = {"abre", "navega", "navegar", "busca", "búscame", "buscame",
                  "ve", "entra", "ingresa", "muestra", "pon", "visita", "ve a",
                  "abre el", "la", "el", "a", "en", "un", "una", "página", "pagina",
                  "sitio", "web", "por favor"}
    query_tokens = [t for t in tokens if t not in verbos_cmd]
    query = "+".join(query_tokens) if query_tokens else "search"
    return f"https://www.google.com/search?q={query}"


MAPA_APPS = {
    "chrome":       {"windows": "start chrome",          "linux": ["google-chrome"],          "mac": ["open", "-a", "Google Chrome"]},
    "firefox":      {"windows": "start firefox",         "linux": ["firefox"],                "mac": ["open", "-a", "Firefox"]},
    "edge":         {"windows": "start msedge",          "linux": ["microsoft-edge"],         "mac": ["open", "-a", "Microsoft Edge"]},
    "brave":        {"windows": "start brave",           "linux": ["brave-browser"],          "mac": ["open", "-a", "Brave Browser"]},
    "vscode":       {"windows": "code",                  "linux": ["code"],                   "mac": ["open", "-a", "Visual Studio Code"]},
    "code":         {"windows": "code",                  "linux": ["code"],                   "mac": ["open", "-a", "Visual Studio Code"]},
    "sublime":      {"windows": "start subl",            "linux": ["subl"],                   "mac": ["open", "-a", "Sublime Text"]},
    "atom":         {"windows": "start atom",            "linux": ["atom"],                   "mac": ["open", "-a", "Atom"]},
    "notepad":      {"windows": "notepad",               "linux": ["gedit", "kate", "nano"],  "mac": ["open", "-a", "TextEdit"]},
    "nano":         {"windows": "notepad",               "linux": ["nano"],                   "mac": ["open", "-a", "TextEdit"]},
    "vim":          {"windows": "vim",                   "linux": ["vim"],                    "mac": ["vim"]},
    "gedit":        {"windows": "notepad",               "linux": ["gedit"],                  "mac": ["open", "-a", "TextEdit"]},
    "word":         {"windows": "start winword",         "linux": ["libreoffice", "--writer"],"mac": ["open", "-a", "Microsoft Word"]},
    "excel":        {"windows": "start excel",           "linux": ["libreoffice", "--calc"],  "mac": ["open", "-a", "Microsoft Excel"]},
    "powerpoint":   {"windows": "start powerpnt",        "linux": ["libreoffice", "--impress"],"mac": ["open", "-a", "Microsoft PowerPoint"]},
    "libreoffice":  {"windows": "start soffice",         "linux": ["libreoffice"],            "mac": ["open", "-a", "LibreOffice"]},
    "writer":       {"windows": "start soffice --writer","linux": ["libreoffice", "--writer"],"mac": ["open", "-a", "LibreOffice"]},
    "calc":         {"windows": "start soffice --calc",  "linux": ["libreoffice", "--calc"],  "mac": ["open", "-a", "LibreOffice"]},
    "spotify":      {"windows": "start spotify",         "linux": ["spotify"],                "mac": ["open", "-a", "Spotify"]},
    "vlc":          {"windows": "start vlc",             "linux": ["vlc"],                    "mac": ["open", "-a", "VLC"]},
    "rhythmbox":    {"windows": "start wmplayer",        "linux": ["rhythmbox"],              "mac": ["open", "-a", "iTunes"]},
    "audacious":    {"windows": "start wmplayer",        "linux": ["audacious"],              "mac": ["open", "-a", "iTunes"]},
    "itunes":       {"windows": "start itunes",          "linux": ["rhythmbox"],              "mac": ["open", "-a", "iTunes"]},
    "winamp":       {"windows": "start winamp",          "linux": ["audacious"],              "mac": ["open", "-a", "iTunes"]},
    "discord":      {"windows": "start discord",         "linux": ["discord"],                "mac": ["open", "-a", "Discord"]},
    "slack":        {"windows": "start slack",           "linux": ["slack"],                  "mac": ["open", "-a", "Slack"]},
    "telegram":     {"windows": "start telegram",        "linux": ["telegram-desktop"],       "mac": ["open", "-a", "Telegram"]},
    "whatsapp":     {"windows": "start whatsapp",        "linux": ["whatsapp-desktop"],       "mac": ["open", "-a", "WhatsApp"]},
    "zoom":         {"windows": "start zoom",            "linux": ["zoom"],                   "mac": ["open", "-a", "zoom.us"]},
    "teams":        {"windows": "start teams",           "linux": ["teams"],                  "mac": ["open", "-a", "Microsoft Teams"]},
    "skype":        {"windows": "start skype",           "linux": ["skype"],                  "mac": ["open", "-a", "Skype"]},
    "calculadora":  {"windows": "calc",                  "linux": ["gnome-calculator", "kcalc", "xcalc"], "mac": ["open", "-a", "Calculator"]},
    "calculator":   {"windows": "calc",                  "linux": ["gnome-calculator", "kcalc", "xcalc"], "mac": ["open", "-a", "Calculator"]},
    "paint":        {"windows": "mspaint",               "linux": ["gimp", "pinta"],          "mac": ["open", "-a", "Preview"]},
    "gimp":         {"windows": "start gimp",            "linux": ["gimp"],                   "mac": ["open", "-a", "GIMP"]},
    "explorador":   {"windows": "explorer",              "linux": ["nautilus", "dolphin", "thunar"], "mac": ["open", "."]},
    "archivos":     {"windows": "explorer",              "linux": ["nautilus", "dolphin", "thunar"], "mac": ["open", "."]},
    "taskmanager":  {"windows": "taskmgr",               "linux": ["gnome-system-monitor", "htop"],  "mac": ["open", "-a", "Activity Monitor"]},
    "monitor":      {"windows": "taskmgr",               "linux": ["gnome-system-monitor", "htop"],  "mac": ["open", "-a", "Activity Monitor"]},
    "configuracion":{"windows": "start ms-settings:",   "linux": ["gnome-control-center", "systemsettings5"], "mac": ["open", "-a", "System Preferences"]},
    "ajustes":      {"windows": "start ms-settings:",   "linux": ["gnome-control-center"],   "mac": ["open", "-a", "System Preferences"]},
    "obsidian":     {"windows": "start obsidian",        "linux": ["obsidian"],               "mac": ["open", "-a", "Obsidian"]},
    "notion":       {"windows": "start notion",          "linux": ["notion-app"],             "mac": ["open", "-a", "Notion"]},
    "postman":      {"windows": "start postman",         "linux": ["postman"],                "mac": ["open", "-a", "Postman"]},
    "docker":       {"windows": "start docker",          "linux": ["docker"],                 "mac": ["open", "-a", "Docker"]},
    "virtualbox":   {"windows": "start virtualbox",      "linux": ["virtualbox"],             "mac": ["open", "-a", "VirtualBox"]},
}

def extraer_nombre_app(entrada: str) -> str | None:
    entrada_lower = entrada.lower()
    for clave in sorted(MAPA_APPS.keys(), key=len, reverse=True):
        if re.search(r'\b' + re.escape(clave) + r'\b', entrada_lower):
            return clave
    return None


# ==============================================================================
# 3. ACTION HANDLERS
# ==============================================================================

def accion_directorio(entrada: str):
    match = re.search(r'(?:llamada?|nombre[d]?|con nombre)\s+["\']?([a-zA-Z0-9_\- ]+)["\']?', entrada, re.IGNORECASE)
    if match:
        nombre_carpeta = match.group(1).strip().replace(" ", "_")
    else:
        nombre_carpeta = "AgenteCarpeta_AutoAtencion"

    if _es_windows():
        base = os.path.join(os.path.expanduser("~"), "Desktop")
    elif _es_mac():
        base = os.path.join(os.path.expanduser("~"), "Desktop")
    else:
        desktop_linux = os.path.join(os.path.expanduser("~"), "Escritorio")
        base = desktop_linux if os.path.isdir(desktop_linux) else os.path.expanduser("~")

    ruta = os.path.join(base, nombre_carpeta)
    os.makedirs(ruta, exist_ok=True)
    return f"✔ Carpeta creada → {ruta}"


def accion_navegador(entrada: str):
    url = extraer_url(entrada)
    webbrowser.open(url)
    return f"✔ Navegador abierto → {url}"


def accion_terminal(entrada: str):
    _lanzar(
        cmd_windows="start cmd",
        cmd_linux=["gnome-terminal"],
        cmd_mac=["open", "-a", "Terminal"],
        fallback_linux=[
            ["xterm"], ["konsole"], ["xfce4-terminal"], ["lxterminal"], ["tilix"]
        ]
    )
    return "✔ Terminal abierta"


def accion_abrir_app(entrada: str):
    clave = extraer_nombre_app(entrada)

    if clave and clave in MAPA_APPS:
        info = MAPA_APPS[clave]
        if _es_windows():
            cmd = info.get("windows")
            if cmd:
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"✔ Abriendo '{clave}'"
        elif _es_mac():
            cmd = info.get("mac")
            if cmd:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"✔ Abriendo '{clave}'"
        else:
            candidatos_raw = info.get("linux", [])
            if candidatos_raw and isinstance(candidatos_raw[0], str):
                candidatos = [candidatos_raw]
            else:
                candidatos = candidatos_raw

            for cmd_lista in candidatos:
                binario = cmd_lista[0]
                if subprocess.call(["which", binario],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL) == 0:
                    subprocess.Popen(cmd_lista,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return f"✔ Abriendo '{clave}'"
            return f"⚠ No se encontró binario para '{clave}'"
    else:
        tokens = entrada.lower().split()
        verbos = {"abre", "abrir", "inicia", "iniciar", "ejecuta", "ejecutar",
                  "lanza", "lanzar", "pon", "poner", "quiero", "necesito", "la", "el",
                  "un", "una", "por", "favor", "por favor", "app", "aplicacion",
                  "aplicación", "programa", "software"}
        candidatos_nombre = [t for t in tokens if t not in verbos and len(t) > 2]
        nombre_app = candidatos_nombre[0] if candidatos_nombre else "?"

        if nombre_app != "?":
            if _es_windows():
                subprocess.Popen(f"start {nombre_app}", shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                if subprocess.call(["which", nombre_app],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL) == 0:
                    subprocess.Popen([nombre_app],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    return f"⚠ Aplicación '{nombre_app}' no encontrada"
            return f"✔ Intentando abrir '{nombre_app}'"
        else:
            return "⚠ No pude identificar qué aplicación abrir"


def accion_reporte(entrada: str):
    _lanzar(
        cmd_windows="notepad",
        cmd_linux=["gedit"],
        cmd_mac=["open", "-a", "TextEdit"],
        fallback_linux=[["kate"], ["mousepad"], ["xed"], ["nano"], ["vi"]]
    )
    return "✔ Editor de documentos abierto"


ACTION_HANDLER = {
    "DIRECTORIO":  accion_directorio,
    "NAVEGADOR":   accion_navegador,
    "TERMINAL":    accion_terminal,
    "ABRIR_APP":   accion_abrir_app,
    "REPORTE":     accion_reporte,
}


# ==============================================================================
# 4. CONFIGURACIÓN DEL MODELO FUNDACIONAL (TRANSFER LEARNING - BERT)
# ==============================================================================
MODELO_BASE = "dccuchile/bert-base-spanish-wwm-uncased"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print(f"Dispositivo de cómputo: {DEVICE}")
print(f"Descargando modelo pre-entrenado: '{MODELO_BASE}'...")

tokenizador = AutoTokenizer.from_pretrained(MODELO_BASE)


# ==============================================================================
# 5. DATASET ENRIQUECIDO
# ==============================================================================
CATEGORIAS = ["DIRECTORIO", "NAVEGADOR", "TERMINAL", "ABRIR_APP", "REPORTE", "SALUDO"]

DATASET_ENTRENAMIENTO = [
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
    ("crea un folder con el nombre música", 0),
    ("organiza mis archivos en una carpeta", 0),
    ("nueva carpeta en el escritorio por favor", 0),
    ("genera una carpeta llamada respaldos", 0),
    ("necesito un directorio nuevo para el proyecto", 0),
    ("oye, crea una carpeta de trabajo", 0),
    ("pon una carpeta en el escritorio", 0),
    ("haz un directorio donde guardar cosas", 0),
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
    ("búscame información sobre python en google", 1),
    ("abre el navegador y ve a reddit", 1),
    ("pon el navegador en twitter", 1),
    ("quiero ver stackoverflow", 1),
    ("abre la página de amazon", 1),
    ("navega hasta el sitio de huggingface", 1),
    ("entra a notion en el browser", 1),
    ("abre claude.ai en el navegador", 1),
    ("ve a la página de udemy", 1),
    ("busca en la web las últimas noticias", 1),
    ("abre el explorador de internet", 1),
    ("ingresa a la web de mi correo", 1),
    ("abre la consola", 2),
    ("inicia la terminal", 2),
    ("necesito el cmd", 2),
    ("abre una ventana de comandos", 2),
    ("quiero ver la terminal", 2),
    ("lanza la consola del sistema", 2),
    ("abre bash", 2),
    ("necesito una shell", 2),
    ("inicia la línea de comandos", 2),
    ("quiero ejecutar comandos", 2),
    ("abre powershell", 2),
    ("pon la terminal por favor", 2),
    ("abrir consola de texto", 2),
    ("necesito acceso a la terminal linux", 2),
    ("dame una ventana de bash", 2),
    ("inicia el prompt de comandos", 2),
    ("abre xterm", 2),
    ("quiero la interfaz de línea de comandos", 2),
    ("lanza un cmd nuevo", 2),
    ("abre gnome terminal", 2),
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
    ("quiero programar, abre vscode", 3),
    ("abre la calculadora", 3),
    ("necesito la calculadora", 3),
    ("inicia excel", 3),
    ("abre microsoft word", 3),
    ("pon word para escribir", 3),
    ("lanza powerpoint", 3),
    ("abre libreoffice", 3),
    ("inicia telegram", 3),
    ("abre whatsapp", 3),
    ("lanza zoom", 3),
    ("quiero hacer una videollamada, abre zoom", 3),
    ("abre el reproductor de musica", 3),
    ("inicia rhythmbox", 3),
    ("pon audacious", 3),
    ("abre gimp para editar imágenes", 3),
    ("necesito paint", 3),
    ("abre el explorador de archivos", 3),
    ("inicia obsidian", 3),
    ("lanza notion", 3),
    ("abre postman", 3),
    ("ejecuta docker", 3),
    ("quiero abrir slack", 3),
    ("inicia teams", 3),
    ("necesito el task manager", 3),
    ("abre el administrador de tareas", 3),
    ("abre la configuración del sistema", 3),
    ("entra a los ajustes del sistema", 3),
    ("abre brave browser", 3),
    ("inicia firefox", 3),
    ("quiero abrir el navegador chrome", 3),
    ("abre un documento", 4),
    ("necesito hacer un reporte", 4),
    ("abre el bloc de notas", 4),
    ("quiero escribir un informe", 4),
    ("crea un archivo de texto", 4),
    ("quiero redactar un documento", 4),
    ("abre notepad para escribir", 4),
    ("necesito un editor de texto", 4),
    ("quiero escribir notas", 4),
    ("abre un editor para mi reporte", 4),
    ("inicia el editor de textos", 4),
    ("crea un informe nuevo", 4),
    ("necesito escribir un documento de trabajo", 4),
    ("quiero hacer anotaciones en texto", 4),
    ("abre un cuaderno de notas", 4),
    ("genera un archivo de texto plano", 4),
    ("redacta un informe de actividades", 4),
    ("abre gedit para escribir", 4),
    ("necesito kate o notepad", 4),
    ("quiero un documento de word para el informe", 4),
    ("hola, ¿qué tal?", 5),
    ("buenos días", 5),
    ("hola, ¿cómo estás?", 5),
    ("buenas tardes", 5),
    ("buenas noches", 5),
    ("hey, ¿cómo va todo?", 5),
    ("hola agente", 5),
    ("qué onda, bot", 5),
    ("saludos, ¿qué puedes hacer?", 5),
    ("hola, estoy aquí", 5),
    ("ey, ¿estás disponible?", 5),
    ("buen día, bot", 5),
    ("hi, ¿me puedes ayudar?", 5),
    ("hola de nuevo", 5),
    ("hola, necesito ayuda", 5),
    ("oye, hey", 5),
    ("hola bot, estás ahí", 5),
    ("qué tal agente, cómo te va", 5),
    ("muy buenas", 5),
    ("hello, ¿funcionas?", 5),
]


# ==============================================================================
# 6. KEYWORDS AMPLIADAS PARA ENSEMBLE
# ==============================================================================
KEYWORDS_ACCION = {
    "DIRECTORIO": {
        "carpeta", "directorio", "folder", "crea", "nuevo", "nueva", "crear",
        "organiza", "archivos", "respaldo", "escritorio",
    },
    "NAVEGADOR": {
        "navega", "navegar", "busca", "búscame", "buscame",
        "visita", "ve", "entra", "ingresa",
        "web", "internet", "pagina", "página", "sitio", "browser", "explorador",
        "www", "http", "https", "url", "link", "enlace", "dominio",
        "google", "bing", "duckduckgo", "wikipedia", "reddit", "youtube",
        "netflix", "twitch", "instagram", "twitter", "facebook", "tiktok",
        "linkedin", "github", "gitlab", "stackoverflow", "notion", "trello",
        "chatgpt", "openai", "claude", "gemini", "perplexity", "huggingface",
        "amazon", "ebay", "mercadolibre", "paypal", "coursera", "udemy",
        "duolingo", "bbc", "cnn", "soundcloud", "bandcamp",
    },
    "TERMINAL": {
        "terminal", "consola", "cmd", "bash", "shell", "powershell", "xterm",
        "comandos", "comando", "linea", "línea", "prompt", "cli",
        "gnome-terminal", "konsole", "zsh", "sh", "scripting",
    },
    "ABRIR_APP": {
        "spotify", "vlc", "rhythmbox", "audacious", "itunes", "winamp",
        "musica", "música", "audio", "reproductor", "sonido", "cancion", "canción",
        "discord", "slack", "telegram", "whatsapp", "zoom", "teams", "skype",
        "meet", "videollamada",
        "vscode", "code", "sublime", "atom", "vim", "ide", "editor", "programar",
        "postman", "docker", "virtualbox",
        "excel", "word", "powerpoint", "libreoffice", "writer", "calc",
        "presentacion", "presentación", "hoja", "calculo", "cálculo",
        "calculadora", "calculator", "paint", "gimp",
        "explorador", "archivos", "taskmanager", "monitor",
        "configuracion", "configuración", "ajustes", "settings",
        "chrome", "firefox", "edge", "brave",
        "obsidian", "notion", "aplicacion", "aplicación", "app", "programa",
        "software", "inicia", "lanza",
    },
    "REPORTE": {
        "reporte", "informe", "documento", "bloc", "notas", "notepad", "gedit",
        "kate", "mousepad", "nano", "escritura", "redactar", "escribir",
        "anotaciones", "cuaderno", "texto", "plano", "actividades",
    },
}

PREFIJOS_SALUDO = (
    "hola,", "hola", "buenos días,", "buenos dias,", "buenas tardes,",
    "buenas noches,", "oye,", "oye", "hey,", "hey", "buenas,", "ey,",
    "saludos,", "hi,", "hello,",
)


def detectar_categoria_por_keywords(frase: str) -> str | None:
    frase_normalizada = frase.lower()
    frase_normalizada = re.sub(r"[,\.\!\?¿¡]", "", frase_normalizada)
    tokens = set(frase_normalizada.split())

    conteo = {}
    for categoria, keywords in KEYWORDS_ACCION.items():
        hits = tokens & keywords
        if hits:
            conteo[categoria] = len(hits)

    if not conteo:
        return None

    if "REPORTE" in conteo and "ABRIR_APP" in conteo:
        if any(p in frase_normalizada for p in ("reporte", "informe", "anotacion", "anotaciones")):
            del conteo["ABRIR_APP"]

    return max(conteo, key=lambda k: conteo[k])


def limpiar_prefijo_saludo(frase: str) -> str:
    frase_lower = frase.lower()
    for prefijo in sorted(PREFIJOS_SALUDO, key=len, reverse=True):
        if frase_lower.startswith(prefijo):
            return frase[len(prefijo):].strip(" ,")
    return frase


# ==============================================================================
# 7. FUNCIONES DE GUARDAR Y CARGAR MODELO
# ==============================================================================
def guardar_modelo():
    """Guarda el modelo y tokenizador entrenados."""
    try:
        torch.save(modelo.state_dict(), MODEL_PATH)
        tokenizador.save_pretrained(TOKENIZADOR_PATH)
        print(f"✅ Modelo guardado en: {MODEL_PATH}")
        return True
    except Exception as e:
        print(f"❌ Error al guardar modelo: {e}")
        return False

def cargar_modelo():
    """Carga el modelo y tokenizador si existen."""
    global modelo, tokenizador
    try:
        if MODEL_PATH.exists() and TOKENIZADOR_PATH.exists():
            print(f"📂 Cargando modelo desde: {MODEL_PATH}")
            modelo.load_state_dict(torch.load(MODEL_PATH, map_location=DEVICE))
            tokenizador = AutoTokenizer.from_pretrained(str(TOKENIZADOR_PATH))
            modelo.to(DEVICE)
            print("✅ Modelo cargado correctamente")
            return True
    except Exception as e:
        print(f"⚠️ Error al cargar modelo: {e}")
    return False

# ==============================================================================
# 8. ENTRENAMIENTO DEL MODELO BERT (FINE-TUNING)
# ==============================================================================
BATCH_SIZE = 8

def crear_batches(dataset, batch_size, shuffle=True):
    datos = list(dataset)
    if shuffle:
        random.shuffle(datos)
    batches = []
    for i in range(0, len(datos), batch_size):
        chunk = datos[i: i + batch_size]
        frases   = [x[0] for x in chunk]
        etiquetas = torch.tensor([x[1] for x in chunk], dtype=torch.long)
        inputs_t = tokenizador(
            frases, padding=True, truncation=True,
            max_length=64, return_tensors="pt"
        )
        batches.append((inputs_t, etiquetas))
    return batches


modelo = AutoModelForSequenceClassification.from_pretrained(
    MODELO_BASE, num_labels=len(CATEGORIAS)
)
modelo.to(DEVICE)

# Intentar cargar modelo guardado
modelo_cargado = cargar_modelo()

if not modelo_cargado:
    # Solo entrenar si no se cargó un modelo existente
    print("\n" + "="*50)
    print("  INICIANDO FINE-TUNING PARA AGENTE OS-BERT")
    print("="*50 + "\n")
    
    optimizador = AdamW(modelo.parameters(), lr=3e-5, weight_decay=0.01)
    
    EPOCHS = 20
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
            outputs  = modelo(**inputs_b, labels=labels_b)
            perdida  = outputs.loss
            perdida.backward()
            torch.nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=1.0)
            optimizador.step()

            if paso_global < pasos_warmup:
                scheduler.step()
            paso_global += 1

            perdida_ep += perdida.item()

        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f"   Época {epoch+1:>2}/{EPOCHS} | Loss medio: {perdida_ep / max(1, len(batches)):.4f}")

    print("\n[OK] Entrenamiento completado!\n")
    
    # Guardar modelo despues del entrenamiento
    guardar_modelo()
else:
    print("[INFO] Modelo cargado desde archivo - Saltando entrenamiento\n")


# ==============================================================================
# 9. INFERENCIA CON ENSEMBLE (BERT + KEYWORDS)
# ==============================================================================

def inferir(frase: str) -> tuple[str, float, str]:
    def predecir_probs(texto: str) -> torch.Tensor:
        enc = tokenizador(
            texto, padding=True, truncation=True,
            max_length=64, return_tensors="pt"
        )
        enc = {k: v.to(DEVICE) for k, v in enc.items()}
        with torch.no_grad():
            logits = modelo(**enc).logits
        return torch.nn.functional.softmax(logits, dim=-1)[0]

    probs_original = predecir_probs(frase)
    frase_limpia   = limpiar_prefijo_saludo(frase)
    probs_limpia   = predecir_probs(frase_limpia) if frase_limpia != frase else probs_original

    probs_ensemble = (probs_original + probs_limpia) / 2.0
    indice    = torch.argmax(probs_ensemble).item()
    confianza = probs_ensemble[indice].item() * 100
    return CATEGORIAS[indice], confianza, frase_limpia


# ==============================================================================
# 10. GUI CON TKINTER
# ==============================================================================

class AgenteBERTGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Agente OS BERT")
        self.root.geometry("900x650")
        self.escuchando = False
        
        modelo.eval()
        
        # Frame superior con título
        titulo_frame = tk.Frame(root, bg="#2c3e50", height=60)
        titulo_frame.pack(fill=tk.X)
        
        titulo = tk.Label(
            titulo_frame,
            text="🤖 AGENTE OS BERT - Sistema Automático de Intenciones",
            font=("Arial", 14, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        titulo.pack(pady=10)
        
        # Frame principal
        main_frame = tk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Área de chat
        chat_label = tk.Label(main_frame, text="Conversación:", font=("Arial", 10, "bold"))
        chat_label.pack(anchor="w")
        
        self.chat = scrolledtext.ScrolledText(
            main_frame,
            wrap=tk.WORD,
            height=18,
            font=("Courier", 10),
            bg="#ecf0f1",
            state="disabled"
        )
        self.chat.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
        
        # Frame de entrada
        input_frame = tk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        input_label = tk.Label(input_frame, text="Tu comando:", font=("Arial", 10, "bold"))
        input_label.pack(anchor="w")
        
        self.input_field = tk.Entry(input_frame, font=("Courier", 10))
        self.input_field.pack(fill=tk.X, pady=(5, 0))
        self.input_field.bind("<Return>", lambda e: self.procesar_entrada())
        
        # Frame de botones
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_enviar = tk.Button(
            button_frame,
            text="📤 Enviar",
            command=self.procesar_entrada,
            bg="#3498db",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=20,
            pady=8
        )
        btn_enviar.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_voz = tk.Button(
            button_frame,
            text="🎤 Usar Voz",
            command=self.iniciar_escucha_voz,
            bg="#27ae60",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=20,
            pady=8
        )
        self.btn_voz.pack(side=tk.LEFT, padx=(0, 5))
        
        btn_limpiar = tk.Button(
            button_frame,
            text="🗑️ Limpiar",
            command=self.limpiar_chat,
            bg="#e74c3c",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=20,
            pady=8
        )
        btn_limpiar.pack(side=tk.LEFT)
        
        # Frame de estado
        status_frame = tk.Frame(main_frame, bg="#34495e")
        status_frame.pack(fill=tk.X, pady=(0, 5))
        
        status_text = "[OK] Modelo cargado | [OK] Voz habilitada" if modelo_cargado else "[OK] Modelo entrenado | [OK] Voz habilitada"
        status_label = tk.Label(
            status_frame,
            text=status_text,
            font=("Arial", 9),
            bg="#34495e",
            fg="#2ecc71"
        )
        status_label.pack(padx=10, pady=5)
        
        # Mostrar mensaje de bienvenida
        self.escribir_chat("[BOT] Bienvenido al Agente OS BERT!")
        self.escribir_chat("Modo de uso:")
        self.escribir_chat("  1. Escribe un comando y presiona ENTER")
        self.escribir_chat("  2. O usa el botton VOZ para hablar")
        self.escribir_chat("")
        self.escribir_chat("Ejemplos de comandos:")
        self.escribir_chat("  - 'navega a chatgpt' -> abre navegador")
        self.escribir_chat("  - 'abre discord' -> lanza Discord")
        self.escribir_chat("  - 'crea una carpeta' -> crea directorio")
        self.escribir_chat("  - 'abre la terminal' -> abre consola")
        self.escribir_chat("  - 'necesito hacer un reporte' -> editor de texto")
        self.escribir_chat("")
        
    def escribir_chat(self, texto):
        """Escribe texto en el área de chat de forma segura, garantizando el orden."""
        def _actualizar_gui(mensaje):
            try:
                self.chat.config(state="normal")
                self.chat.insert(tk.END, mensaje + "\n")
                self.chat.config(state="disabled")
                self.chat.see(tk.END) # Auto-scroll hacia abajo
            except Exception as e:
                print(f"Error interno GUI: {e}")
        
        # Enviar el comando a la cola principal de Tkinter pasando el parámetro de forma segura
        self.root.after(0, _actualizar_gui, str(texto))
    
    def limpiar_chat(self):
        """Limpia el área de chat."""
        try:
            self.chat.config(state="normal")
            self.chat.delete(1.0, tk.END)
            self.chat.config(state="disabled")
        except Exception as e:
            pass
    
    def procesar_entrada(self):
        """Procesa la entrada del usuario en un thread para no bloquear la GUI."""
        frase_usuario = self.input_field.get().strip()
        self.input_field.delete(0, tk.END)
        
        if not frase_usuario:
            return
        
        if frase_usuario.lower() in ("salir", "exit", "quit", "q"):
            self.escribir_chat("\n[SISTEMA] Hasta luego!")
            self.root.after(1000, self.root.quit)
            return
        
        # Mostrar entrada del usuario
        self.escribir_chat(f"\n[TU] {frase_usuario}")
        
        # Procesar en thread para no bloquear la GUI
        thread = threading.Thread(target=self._procesar_en_thread, args=(frase_usuario,), daemon=True)
        thread.start()
    
    def _procesar_en_thread(self, frase_usuario):
        """Procesa la entrada en un thread separado."""
        try:
            # Lógica exacta del modelo original
            cat_keyword = detectar_categoria_por_keywords(frase_usuario)
            categoria_bert, nivel_confianza, frase_limpia = inferir(frase_usuario)
            
            if cat_keyword:
                categoria_predicha = cat_keyword
                if categoria_bert != cat_keyword:
                    enc = tokenizador(
                        frase_limpia, padding=True, truncation=True,
                        max_length=64, return_tensors="pt"
                    )
                    enc = {k: v.to(DEVICE) for k, v in enc.items()}
                    with torch.no_grad():
                        probs = torch.nn.functional.softmax(modelo(**enc).logits, dim=-1)[0]
                    idx = CATEGORIAS.index(cat_keyword)
                    nivel_confianza = probs[idx].item() * 100
                    nivel_confianza = max(nivel_confianza, 50.0)
            else:
                categoria_predicha = categoria_bert
            
            UMBRAL = 30.0
            
            # Mostrar análisis
            self.escribir_chat(f"[IA] Categoria: '{categoria_predicha}' | Confianza: {nivel_confianza:.1f}%")
            
            if nivel_confianza < UMBRAL:
                self.escribir_chat("[BOT] No estoy seguro. Reformula el comando.")
                return
            
            if categoria_predicha == "SALUDO":
                self.escribir_chat("[BOT] Hola! Soy tu agente de SO. Dime que quieres hacer.")
            elif categoria_predicha in ACTION_HANDLER:
                self.escribir_chat(f"[BOT] Ejecutando: {categoria_predicha}...")
                resultado = ACTION_HANDLER[categoria_predicha](frase_usuario)
                self.escribir_chat(f"[OK] {resultado}")
            else:
                self.escribir_chat("[BOT] Categoria no mapeada. Intenta otro comando.")
                
        except Exception as e:
            self.escribir_chat(f"[ERROR] {str(e)}")
    
    def iniciar_escucha_voz(self):
        """Inicia el reconocimiento de voz en un thread."""
        if self.escuchando:
            self.escribir_chat("[INFO] Ya hay una captura de voz en progreso")
            return
        
        self.escuchando = True
        self.btn_voz.config(state="disabled", bg="#95a5a6")
        self.escribir_chat("\n[SISTEMA] Iniciando captura de voz...")
        
        thread = threading.Thread(target=self._escuchar_en_thread)
        thread.daemon = True
        thread.start()
    
    def _escuchar_en_thread(self):
        """Captura audio en un thread separado."""
        try:
            self.escribir_chat("[MIC] Habla ahora (maximo 10 segundos)...")
            texto = escuchar()
            
            if texto.strip():
                self.escribir_chat(f"\n[VOZ] {texto}")
                self._procesar_en_thread(texto)
            else:
                self.escribir_chat("[INFO] No se capturo audio. Intenta de nuevo.")
        except Exception as e:
            self.escribir_chat(f"[ERROR] {str(e)}")
        finally:
            # Restaurar el botón de forma segura en el hilo principal
            def _restaurar_boton():
                self.escuchando = False
                self.btn_voz.config(state="normal", bg="#27ae60")
            
            self.root.after(0, _restaurar_boton)


if __name__ == "__main__":
    root = tk.Tk()
    app = AgenteBERTGUI(root)
    root.mainloop()
