"""
Manejador de Media de Telegram
==============================
Modulo para procesar y descargar media de mensajes de Telegram.
"""

import os
import json
import logging
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

from telethon.tl.types import (
    MessageMediaPhoto,
    MessageMediaDocument,
    MessageMediaWebPage,
    DocumentAttributeVideo,
    DocumentAttributeAudio,
    DocumentAttributeFilename
)

from config import (
    MEDIA_TYPES,
    MAX_FILE_SIZE_MB,
    ALLOWED_EXTENSIONS,
    BLOCKED_EXTENSIONS,
    HISTORY_FILE,
    obtener_carpeta_destino
)

# Configurar logger
logger = logging.getLogger(__name__)


@dataclass
class MediaInfo:
    """Informacion de un archivo media."""
    mensaje_id: int
    chat_id: int
    chat_nombre: str
    tipo: str  # video, audio, document, photo, etc.
    nombre_archivo: str
    tamano_bytes: int
    mime_type: str
    fecha_mensaje: datetime
    descargado: bool = False
    ruta_local: str = ""
    error: str = ""

    @property
    def tamano_mb(self) -> float:
        return self.tamano_bytes / (1024 * 1024)


class HistorialMedia:
    """Gestiona el historial de descargas para evitar duplicados."""

    def __init__(self, archivo_historial: Path = None):
        self.archivo = archivo_historial or HISTORY_FILE
        self.historial = self._cargar()

    def _cargar(self) -> Dict:
        """Carga el historial desde archivo."""
        if self.archivo.exists():
            try:
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error al cargar historial: {e}")

        return {
            "descargas": {},
            "estadisticas": {"total": 0, "exitosas": 0, "fallidas": 0, "omitidas": 0}
        }

    def _guardar(self):
        """Guarda el historial en archivo."""
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(self.historial, f, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"Error al guardar historial: {e}")

    def _generar_id(self, chat_id: int, mensaje_id: int) -> str:
        """Genera un ID unico para un media."""
        return f"{chat_id}_{mensaje_id}"

    def ya_descargado(self, chat_id: int, mensaje_id: int) -> bool:
        """Verifica si un media ya fue descargado."""
        media_id = self._generar_id(chat_id, mensaje_id)
        entrada = self.historial["descargas"].get(media_id)
        return entrada is not None and entrada.get("descargado", False)

    def registrar(self, media_info: MediaInfo):
        """Registra una descarga en el historial."""
        media_id = self._generar_id(media_info.chat_id, media_info.mensaje_id)
        self.historial["descargas"][media_id] = asdict(media_info)

        self.historial["estadisticas"]["total"] += 1
        if media_info.descargado:
            self.historial["estadisticas"]["exitosas"] += 1
        elif media_info.error:
            self.historial["estadisticas"]["fallidas"] += 1
        else:
            self.historial["estadisticas"]["omitidas"] += 1

        self._guardar()

    def obtener_estadisticas(self) -> Dict:
        """Obtiene estadisticas de descargas."""
        return self.historial["estadisticas"]


class MediaHandler:
    """
    Manejador de media de Telegram.

    Funciones:
    - Analiza mensajes para detectar media
    - Filtra segun configuracion
    - Coordina descargas
    - Organiza archivos
    """

    def __init__(self, cliente_telegram):
        """
        Inicializa el manejador.

        Args:
            cliente_telegram: Instancia de TelegramClientManager
        """
        self.cliente = cliente_telegram
        self.historial = HistorialMedia()

        logger.info("MediaHandler inicializado")

    def analizar_mensaje(self, mensaje, chat_nombre: str = "") -> Optional[MediaInfo]:
        """
        Analiza un mensaje y extrae informacion del media.

        Args:
            mensaje: Objeto mensaje de Telethon
            chat_nombre: Nombre del chat de origen

        Returns:
            MediaInfo si el mensaje tiene media descargable, None si no
        """
        if not mensaje.media:
            return None

        # Determinar tipo de media
        tipo = self._determinar_tipo(mensaje)
        if not tipo:
            return None

        # Verificar si este tipo esta habilitado
        if not MEDIA_TYPES.get(tipo, False):
            logger.debug(f"Tipo '{tipo}' no habilitado para descarga")
            return None

        # Obtener informacion del archivo
        nombre, tamano, mime = self._obtener_info_archivo(mensaje)

        # Verificar tamano
        tamano_mb = tamano / (1024 * 1024)
        if MAX_FILE_SIZE_MB > 0 and tamano_mb > MAX_FILE_SIZE_MB:
            logger.debug(f"Archivo muy grande: {tamano_mb:.2f} MB > {MAX_FILE_SIZE_MB} MB")
            return None

        # Verificar extension
        if nombre:
            extension = Path(nombre).suffix.lower()
            if extension in BLOCKED_EXTENSIONS:
                logger.debug(f"Extension bloqueada: {extension}")
                return None
            if ALLOWED_EXTENSIONS and extension not in ALLOWED_EXTENSIONS:
                logger.debug(f"Extension no permitida: {extension}")
                return None

        return MediaInfo(
            mensaje_id=mensaje.id,
            chat_id=mensaje.chat_id,
            chat_nombre=chat_nombre,
            tipo=tipo,
            nombre_archivo=nombre or f"media_{mensaje.id}",
            tamano_bytes=tamano,
            mime_type=mime or "application/octet-stream",
            fecha_mensaje=mensaje.date
        )

    def _determinar_tipo(self, mensaje) -> Optional[str]:
        """Determina el tipo de media de un mensaje."""
        media = mensaje.media

        if isinstance(media, MessageMediaPhoto):
            return "photo"

        elif isinstance(media, MessageMediaDocument):
            documento = media.document
            if documento:
                # Revisar atributos para determinar tipo
                for attr in documento.attributes:
                    if isinstance(attr, DocumentAttributeVideo):
                        if attr.round_message:
                            return "video_note"
                        return "video"
                    elif isinstance(attr, DocumentAttributeAudio):
                        if attr.voice:
                            return "voice"
                        return "audio"

                # Si tiene nombre, es documento
                return "document"

        return None

    def _obtener_info_archivo(self, mensaje) -> tuple:
        """
        Obtiene nombre, tamano y mime type del archivo.

        Returns:
            Tupla (nombre, tamano_bytes, mime_type)
        """
        nombre = None
        tamano = 0
        mime = None

        media = mensaje.media

        if isinstance(media, MessageMediaPhoto):
            # Las fotos no tienen nombre
            tamano = media.photo.sizes[-1].size if media.photo.sizes else 0
            mime = "image/jpeg"

        elif isinstance(media, MessageMediaDocument):
            documento = media.document
            if documento:
                tamano = documento.size or 0
                mime = documento.mime_type

                # Buscar nombre en atributos
                for attr in documento.attributes:
                    if isinstance(attr, DocumentAttributeFilename):
                        nombre = attr.file_name
                        break

        return nombre, tamano, mime

    async def descargar_media(
        self,
        mensaje,
        media_info: MediaInfo,
        callback_progreso=None
    ) -> bool:
        """
        Descarga el media de un mensaje.

        Args:
            mensaje: Objeto mensaje de Telethon
            media_info: Informacion del media
            callback_progreso: Funcion para reportar progreso

        Returns:
            True si la descarga fue exitosa
        """
        # Verificar si ya fue descargado
        if self.historial.ya_descargado(media_info.chat_id, media_info.mensaje_id):
            logger.info(f"Media ya descargado: {media_info.nombre_archivo}")
            return False

        # Obtener carpeta destino
        carpeta = obtener_carpeta_destino(media_info.tipo, media_info.chat_nombre)

        try:
            # Callback de progreso
            if callback_progreso:
                def progress(current, total):
                    porcentaje = (current / total) * 100 if total > 0 else 0
                    callback_progreso({
                        "archivo": media_info.nombre_archivo,
                        "actual": current,
                        "total": total,
                        "porcentaje": f"{porcentaje:.1f}%"
                    })
            else:
                progress = None

            # Descargar
            ruta = await self.cliente.client.download_media(
                mensaje,
                file=str(carpeta) + "/",
                progress_callback=progress
            )

            if ruta:
                media_info.descargado = True
                media_info.ruta_local = str(ruta)
                logger.info(f"Descargado: {ruta}")

                self.historial.registrar(media_info)
                return True
            else:
                media_info.error = "No se pudo descargar"
                self.historial.registrar(media_info)
                return False

        except Exception as e:
            media_info.error = str(e)
            self.historial.registrar(media_info)
            logger.error(f"Error al descargar {media_info.nombre_archivo}: {e}")
            return False

    async def procesar_mensajes(
        self,
        mensajes: List,
        chat_nombre: str,
        callback_media=None
    ) -> List[MediaInfo]:
        """
        Procesa una lista de mensajes y descarga el media.

        Args:
            mensajes: Lista de mensajes de Telethon
            chat_nombre: Nombre del chat
            callback_media: Funcion a llamar por cada media procesado

        Returns:
            Lista de MediaInfo procesados
        """
        resultados = []

        for mensaje in mensajes:
            media_info = self.analizar_mensaje(mensaje, chat_nombre)

            if not media_info:
                continue

            # Callback antes de descargar
            if callback_media:
                callback_media("encontrado", media_info)

            # Descargar
            exito = await self.descargar_media(mensaje, media_info)

            # Callback despues de descargar
            if callback_media:
                estado = "descargado" if exito else "error"
                callback_media(estado, media_info)

            resultados.append(media_info)

        return resultados

    def obtener_estadisticas(self) -> Dict:
        """Obtiene estadisticas de descargas."""
        return self.historial.obtener_estadisticas()


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def formatear_tamano(bytes: int) -> str:
    """Formatea tamano en bytes a formato legible."""
    for unidad in ["B", "KB", "MB", "GB"]:
        if bytes < 1024:
            return f"{bytes:.2f} {unidad}"
        bytes /= 1024
    return f"{bytes:.2f} TB"


def obtener_tipo_desde_mime(mime_type: str) -> str:
    """Obtiene el tipo de media desde el mime type."""
    if not mime_type:
        return "unknown"

    if mime_type.startswith("video/"):
        return "video"
    elif mime_type.startswith("audio/"):
        return "audio"
    elif mime_type.startswith("image/"):
        return "photo"
    else:
        return "document"


# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    print("=" * 50)
    print("MEDIA HANDLER - EJEMPLO")
    print("=" * 50)

    # Mostrar configuracion actual
    print("\nTipos de media habilitados:")
    for tipo, habilitado in MEDIA_TYPES.items():
        estado = "SI" if habilitado else "NO"
        print(f"  {tipo}: {estado}")

    print(f"\nTamano maximo: {MAX_FILE_SIZE_MB} MB")
    print(f"\nExtensiones permitidas: {ALLOWED_EXTENSIONS[:5]}...")
    print(f"Extensiones bloqueadas: {BLOCKED_EXTENSIONS}")

    # Mostrar estadisticas del historial
    historial = HistorialMedia()
    stats = historial.obtener_estadisticas()
    print(f"\nEstadisticas de descargas:")
    print(f"  Total procesadas: {stats['total']}")
    print(f"  Exitosas: {stats['exitosas']}")
    print(f"  Fallidas: {stats['fallidas']}")
    print(f"  Omitidas: {stats['omitidas']}")
