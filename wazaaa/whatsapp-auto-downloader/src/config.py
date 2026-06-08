"""
Configuracion del Descargador Automatico de WhatsApp
====================================================
Archivo de configuracion central para el proyecto.
"""

import os
from pathlib import Path
from datetime import datetime

# ============================================
# RUTAS DEL PROYECTO
# ============================================

# Directorio base del proyecto
BASE_DIR = Path(__file__).parent.parent.absolute()

# Directorio de descargas
DOWNLOADS_DIR = BASE_DIR / "downloads"

# Directorio de logs
LOGS_DIR = BASE_DIR / "logs"

# Directorio de datos de sesion de Chrome
CHROME_PROFILE_DIR = BASE_DIR / "chrome_profile"

# Archivo de historial de descargas (para evitar re-descargas)
HISTORY_FILE = BASE_DIR / "download_history.json"

# ============================================
# CONFIGURACION DE SELENIUM / CHROME
# ============================================

# Ruta al ChromeDriver (dejar None para usar PATH del sistema)
CHROMEDRIVER_PATH = None  # Ejemplo: "D:/drivers/chromedriver.exe"

# Opciones de Chrome
CHROME_OPTIONS = {
    "headless": False,  # True para ejecutar sin ventana visible
    "disable_notifications": True,
    "start_maximized": True,
    "user_data_dir": str(CHROME_PROFILE_DIR),  # Para mantener sesion
}

# URL de WhatsApp Web
WHATSAPP_WEB_URL = "https://web.whatsapp.com"

# Tiempo de espera para cargar elementos (segundos)
SELENIUM_WAIT_TIMEOUT = 30

# ============================================
# CONFIGURACION DE DETECCION DE LINKS
# ============================================

# Patrones de URLs de video soportadas
VIDEO_PATTERNS = {
    "youtube": [
        r"(?:https?://)?(?:www\.)?youtube\.com/watch\?v=[\w-]+",
        r"(?:https?://)?(?:www\.)?youtu\.be/[\w-]+",
        r"(?:https?://)?(?:www\.)?youtube\.com/shorts/[\w-]+",
    ],
    "tiktok": [
        r"(?:https?://)?(?:www\.)?tiktok\.com/@[\w.]+/video/\d+",
        r"(?:https?://)?(?:vm\.)?tiktok\.com/[\w]+",
    ],
    "instagram": [
        r"(?:https?://)?(?:www\.)?instagram\.com/(?:p|reel|tv)/[\w-]+",
    ],
    "twitter": [
        r"(?:https?://)?(?:www\.)?(?:twitter|x)\.com/\w+/status/\d+",
    ],
    "facebook": [
        r"(?:https?://)?(?:www\.)?facebook\.com/.+/videos/\d+",
        r"(?:https?://)?(?:www\.)?fb\.watch/[\w]+",
    ],
}

# ============================================
# CONFIGURACION DE YT-DLP
# ============================================

# Opciones de descarga por defecto
YTDLP_OPTIONS = {
    "format": "best[ext=mp4]/best",  # Preferir MP4
    "outtmpl": str(DOWNLOADS_DIR / "%(upload_date)s" / "%(title)s.%(ext)s"),
    "restrictfilenames": True,  # Nombres de archivo seguros
    "noplaylist": True,  # No descargar playlists completas
    "quiet": False,
    "no_warnings": False,
    "extract_flat": False,
    "socket_timeout": 30,
    "retries": 3,
}

# Limite de tamano de archivo (en MB, 0 = sin limite)
MAX_FILE_SIZE_MB = 500

# ============================================
# CONFIGURACION DEL MONITOR
# ============================================

# Intervalo de escaneo de mensajes (segundos)
SCAN_INTERVAL = 5

# Numero maximo de mensajes a revisar por chat
MAX_MESSAGES_TO_SCAN = 50

# Lista de chats a monitorear (vacio = todos)
# Ejemplo: ["Familia", "Amigos", "Trabajo"]
MONITORED_CHATS = []

# Lista de chats a ignorar
IGNORED_CHATS = []

# ============================================
# CONFIGURACION DE ORGANIZACION
# ============================================

# Organizar descargas por fecha
ORGANIZE_BY_DATE = True

# Formato de fecha para carpetas
DATE_FORMAT = "%Y-%m-%d"

# Crear subcarpetas por plataforma
ORGANIZE_BY_PLATFORM = True

# ============================================
# CONFIGURACION DE LOGS
# ============================================

# Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL = "INFO"

# Formato del log
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Archivo de log actual
LOG_FILE = LOGS_DIR / f"whatsapp_downloader_{datetime.now().strftime('%Y%m%d')}.log"

# Rotacion de logs (dias)
LOG_ROTATION_DAYS = 7

# ============================================
# NOTIFICACIONES
# ============================================

# Mostrar notificaciones del sistema
SHOW_NOTIFICATIONS = True

# Sonido al completar descarga
PLAY_SOUND_ON_COMPLETE = False

# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def crear_directorios():
    """Crea los directorios necesarios si no existen."""
    directorios = [DOWNLOADS_DIR, LOGS_DIR, CHROME_PROFILE_DIR]
    for directorio in directorios:
        directorio.mkdir(parents=True, exist_ok=True)

def obtener_carpeta_destino(plataforma: str = None) -> Path:
    """
    Obtiene la carpeta de destino para una descarga.

    Args:
        plataforma: Nombre de la plataforma (youtube, tiktok, etc.)

    Returns:
        Path de la carpeta de destino
    """
    carpeta = DOWNLOADS_DIR

    if ORGANIZE_BY_DATE:
        fecha = datetime.now().strftime(DATE_FORMAT)
        carpeta = carpeta / fecha

    if ORGANIZE_BY_PLATFORM and plataforma:
        carpeta = carpeta / plataforma

    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta

# Crear directorios al importar el modulo
crear_directorios()
