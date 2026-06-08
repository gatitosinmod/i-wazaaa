"""
Configuracion del Descargador Automatico de Telegram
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

# Archivo de sesion de Telegram
SESSION_FILE = BASE_DIR / "telegram_session"

# Archivo de historial de descargas
HISTORY_FILE = BASE_DIR / "download_history.json"

# ============================================
# CONFIGURACION DE TELEGRAM API
# ============================================

# Credenciales de la API de Telegram
# Obtener en: https://my.telegram.org/apps
API_ID = None  # Tu api_id aqui (numero entero)
API_HASH = None  # Tu api_hash aqui (string)

# Nombre de la sesion
SESSION_NAME = "telegram_downloader"

# ============================================
# CONFIGURACION DEL BOT (ALTERNATIVA)
# ============================================

# Si prefieres usar un bot en lugar de cuenta de usuario
# Crear bot en: @BotFather
BOT_TOKEN = None  # Token del bot (si usas modo bot)

# ============================================
# CONFIGURACION DE DESCARGA
# ============================================

# Tipos de media a descargar
MEDIA_TYPES = {
    "video": True,
    "audio": True,
    "document": True,
    "photo": False,  # Fotos generalmente no
    "voice": True,
    "video_note": True,  # Videos circulares
}

# Limite de tamano de archivo (MB)
MAX_FILE_SIZE_MB = 500

# Descargar desde chats/grupos/canales
DOWNLOAD_FROM = {
    "private_chats": True,    # Chats privados
    "groups": True,           # Grupos
    "channels": True,         # Canales
    "bots": False,           # Bots
}

# ============================================
# FILTROS DE DESCARGA
# ============================================

# Chats especificos a monitorear (IDs o usernames)
# Vacio = todos los chats permitidos
MONITORED_CHATS = []

# Chats a ignorar (IDs o usernames)
IGNORED_CHATS = []

# Solo descargar si el archivo tiene estas extensiones
ALLOWED_EXTENSIONS = [
    ".mp4", ".mkv", ".avi", ".mov", ".webm",  # Video
    ".mp3", ".m4a", ".wav", ".ogg", ".flac",  # Audio
    ".pdf", ".doc", ".docx", ".zip", ".rar",  # Documentos
]

# Ignorar archivos con estas extensiones
BLOCKED_EXTENSIONS = [
    ".exe", ".msi", ".bat", ".cmd", ".sh",  # Ejecutables
]

# ============================================
# CONFIGURACION DE ORGANIZACION
# ============================================

# Organizar descargas por fecha
ORGANIZE_BY_DATE = True

# Formato de fecha para carpetas
DATE_FORMAT = "%Y-%m-%d"

# Crear subcarpetas por tipo de media
ORGANIZE_BY_TYPE = True

# Crear subcarpetas por chat
ORGANIZE_BY_CHAT = True

# ============================================
# CONFIGURACION DE LOGS
# ============================================

# Nivel de logging
LOG_LEVEL = "INFO"

# Formato del log
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Archivo de log actual
LOG_FILE = LOGS_DIR / f"telegram_downloader_{datetime.now().strftime('%Y%m%d')}.log"

# ============================================
# NOTIFICACIONES
# ============================================

# Mostrar notificaciones del sistema
SHOW_NOTIFICATIONS = True

# Notificar solo errores
NOTIFY_ONLY_ERRORS = False

# ============================================
# CONFIGURACION DE RED
# ============================================

# Usar proxy (si es necesario)
PROXY = None  # Ejemplo: "socks5://127.0.0.1:9050"

# Timeout de conexion (segundos)
CONNECTION_TIMEOUT = 30

# Reintentos en caso de error
MAX_RETRIES = 3

# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def crear_directorios():
    """Crea los directorios necesarios si no existen."""
    directorios = [DOWNLOADS_DIR, LOGS_DIR]
    for directorio in directorios:
        directorio.mkdir(parents=True, exist_ok=True)

def obtener_carpeta_destino(tipo_media: str = None, chat_name: str = None) -> Path:
    """
    Obtiene la carpeta de destino para una descarga.

    Args:
        tipo_media: Tipo de media (video, audio, document, etc.)
        chat_name: Nombre del chat de origen

    Returns:
        Path de la carpeta de destino
    """
    carpeta = DOWNLOADS_DIR

    if ORGANIZE_BY_DATE:
        fecha = datetime.now().strftime(DATE_FORMAT)
        carpeta = carpeta / fecha

    if ORGANIZE_BY_CHAT and chat_name:
        # Limpiar nombre para usar como carpeta
        chat_limpio = "".join(c for c in chat_name if c.isalnum() or c in (" ", "-", "_"))
        chat_limpio = chat_limpio.strip()[:50]  # Limitar longitud
        if chat_limpio:
            carpeta = carpeta / chat_limpio

    if ORGANIZE_BY_TYPE and tipo_media:
        carpeta = carpeta / tipo_media

    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta

def validar_configuracion() -> bool:
    """
    Valida que la configuracion sea correcta.

    Returns:
        True si la configuracion es valida
    """
    if not API_ID or not API_HASH:
        print("ERROR: Debes configurar API_ID y API_HASH en config.py")
        print("Obtenlos en: https://my.telegram.org/apps")
        return False

    return True

# Crear directorios al importar
crear_directorios()
