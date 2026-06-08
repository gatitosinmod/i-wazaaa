"""
Descargador de Videos con yt-dlp
================================
Modulo para descargar videos de diferentes plataformas usando yt-dlp.
"""

import os
import json
import logging
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
import yt_dlp

from config import (
    YTDLP_OPTIONS,
    DOWNLOADS_DIR,
    HISTORY_FILE,
    MAX_FILE_SIZE_MB,
    ORGANIZE_BY_DATE,
    ORGANIZE_BY_PLATFORM,
    DATE_FORMAT,
    obtener_carpeta_destino
)

# Configurar logger
logger = logging.getLogger(__name__)


@dataclass
class ResultadoDescarga:
    """Representa el resultado de una descarga."""
    exito: bool
    url: str
    plataforma: str
    titulo: str = ""
    archivo: str = ""
    tamano_mb: float = 0.0
    duracion_segundos: int = 0
    error: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class HistorialDescargas:
    """Gestiona el historial de descargas para evitar duplicados."""

    def __init__(self, archivo_historial: Path = None):
        """
        Inicializa el gestor de historial.

        Args:
            archivo_historial: Ruta al archivo JSON del historial
        """
        self.archivo = archivo_historial or HISTORY_FILE
        self.historial = self._cargar_historial()

    def _cargar_historial(self) -> Dict:
        """Carga el historial desde el archivo JSON."""
        if self.archivo.exists():
            try:
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Error al cargar historial: {e}")

        return {"descargas": {}, "estadisticas": {"total": 0, "exitosas": 0, "fallidas": 0}}

    def _guardar_historial(self):
        """Guarda el historial en el archivo JSON."""
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(self.historial, f, indent=2, ensure_ascii=False)
        except IOError as e:
            logger.error(f"Error al guardar historial: {e}")

    def _generar_hash(self, url: str) -> str:
        """Genera un hash unico para una URL."""
        return hashlib.md5(url.encode()).hexdigest()

    def ya_descargado(self, url: str) -> bool:
        """
        Verifica si una URL ya fue descargada exitosamente.

        Args:
            url: URL a verificar

        Returns:
            True si ya fue descargada
        """
        hash_url = self._generar_hash(url)
        entrada = self.historial["descargas"].get(hash_url)

        if entrada and entrada.get("exito", False):
            logger.info(f"URL ya descargada previamente: {url[:50]}...")
            return True

        return False

    def registrar_descarga(self, resultado: ResultadoDescarga):
        """
        Registra una descarga en el historial.

        Args:
            resultado: Resultado de la descarga
        """
        hash_url = self._generar_hash(resultado.url)

        self.historial["descargas"][hash_url] = asdict(resultado)

        # Actualizar estadisticas
        self.historial["estadisticas"]["total"] += 1
        if resultado.exito:
            self.historial["estadisticas"]["exitosas"] += 1
        else:
            self.historial["estadisticas"]["fallidas"] += 1

        self._guardar_historial()
        logger.debug(f"Descarga registrada en historial: {resultado.url[:50]}...")

    def obtener_estadisticas(self) -> Dict:
        """Obtiene las estadisticas de descargas."""
        return self.historial["estadisticas"]


class VideoDownloader:
    """
    Descargador de videos usando yt-dlp.

    Soporta multiples plataformas y ofrece:
    - Descarga con progreso
    - Evita re-descargas
    - Organizacion por fecha/plataforma
    - Manejo de errores robusto
    """

    def __init__(
        self,
        opciones: Dict = None,
        callback_progreso: Callable = None,
        evitar_duplicados: bool = True
    ):
        """
        Inicializa el descargador.

        Args:
            opciones: Opciones personalizadas para yt-dlp
            callback_progreso: Funcion para reportar progreso
            evitar_duplicados: Si True, evita descargar URLs ya descargadas
        """
        self.opciones_base = YTDLP_OPTIONS.copy()
        if opciones:
            self.opciones_base.update(opciones)

        self.callback_progreso = callback_progreso
        self.evitar_duplicados = evitar_duplicados
        self.historial = HistorialDescargas()

        logger.info("VideoDownloader inicializado")

    def _crear_opciones(self, plataforma: str = None, carpeta_destino: Path = None) -> Dict:
        """
        Crea las opciones de yt-dlp para una descarga.

        Args:
            plataforma: Nombre de la plataforma
            carpeta_destino: Carpeta donde guardar

        Returns:
            Diccionario de opciones
        """
        opciones = self.opciones_base.copy()

        # Determinar carpeta de destino
        if carpeta_destino:
            destino = carpeta_destino
        else:
            destino = obtener_carpeta_destino(plataforma)

        # Configurar template de salida
        opciones["outtmpl"] = str(destino / "%(title)s.%(ext)s")

        # Configurar hook de progreso
        if self.callback_progreso:
            opciones["progress_hooks"] = [self._hook_progreso]

        # Limite de tamano
        if MAX_FILE_SIZE_MB > 0:
            opciones["max_filesize"] = MAX_FILE_SIZE_MB * 1024 * 1024

        return opciones

    def _hook_progreso(self, d: Dict):
        """Hook interno para procesar progreso de descarga."""
        if d["status"] == "downloading":
            porcentaje = d.get("_percent_str", "N/A")
            velocidad = d.get("_speed_str", "N/A")
            eta = d.get("_eta_str", "N/A")

            info = {
                "estado": "descargando",
                "porcentaje": porcentaje,
                "velocidad": velocidad,
                "tiempo_restante": eta,
                "archivo": d.get("filename", "")
            }

            if self.callback_progreso:
                self.callback_progreso(info)

        elif d["status"] == "finished":
            info = {
                "estado": "finalizado",
                "archivo": d.get("filename", ""),
                "tamano": d.get("_total_bytes_str", "N/A")
            }

            if self.callback_progreso:
                self.callback_progreso(info)

    def descargar(
        self,
        url: str,
        plataforma: str = None,
        carpeta_destino: Path = None,
        forzar: bool = False
    ) -> ResultadoDescarga:
        """
        Descarga un video de una URL.

        Args:
            url: URL del video
            plataforma: Nombre de la plataforma (opcional)
            carpeta_destino: Carpeta de destino (opcional)
            forzar: Si True, descarga aunque ya exista

        Returns:
            ResultadoDescarga con informacion del resultado
        """
        logger.info(f"Iniciando descarga: {url}")

        # Verificar si ya fue descargado
        if self.evitar_duplicados and not forzar:
            if self.historial.ya_descargado(url):
                return ResultadoDescarga(
                    exito=False,
                    url=url,
                    plataforma=plataforma or "desconocida",
                    error="Ya descargado previamente"
                )

        # Crear opciones
        opciones = self._crear_opciones(plataforma, carpeta_destino)

        try:
            with yt_dlp.YoutubeDL(opciones) as ydl:
                # Obtener informacion del video
                info = ydl.extract_info(url, download=True)

                if info:
                    # Construir resultado exitoso
                    resultado = ResultadoDescarga(
                        exito=True,
                        url=url,
                        plataforma=plataforma or info.get("extractor", "desconocida"),
                        titulo=info.get("title", "Sin titulo"),
                        archivo=ydl.prepare_filename(info),
                        tamano_mb=info.get("filesize", 0) / (1024 * 1024) if info.get("filesize") else 0,
                        duracion_segundos=info.get("duration", 0)
                    )

                    logger.info(f"Descarga exitosa: {resultado.titulo}")
                else:
                    resultado = ResultadoDescarga(
                        exito=False,
                        url=url,
                        plataforma=plataforma or "desconocida",
                        error="No se pudo obtener informacion del video"
                    )

        except yt_dlp.DownloadError as e:
            logger.error(f"Error de descarga: {e}")
            resultado = ResultadoDescarga(
                exito=False,
                url=url,
                plataforma=plataforma or "desconocida",
                error=str(e)
            )

        except Exception as e:
            logger.error(f"Error inesperado: {e}")
            resultado = ResultadoDescarga(
                exito=False,
                url=url,
                plataforma=plataforma or "desconocida",
                error=f"Error inesperado: {str(e)}"
            )

        # Registrar en historial
        self.historial.registrar_descarga(resultado)

        return resultado

    def descargar_multiples(
        self,
        urls: List[Dict[str, str]],
        callback_individual: Callable = None
    ) -> List[ResultadoDescarga]:
        """
        Descarga multiples videos.

        Args:
            urls: Lista de diccionarios con 'url' y opcionalmente 'plataforma'
            callback_individual: Funcion a llamar despues de cada descarga

        Returns:
            Lista de ResultadoDescarga
        """
        resultados = []

        for i, item in enumerate(urls, 1):
            url = item.get("url") if isinstance(item, dict) else item
            plataforma = item.get("plataforma") if isinstance(item, dict) else None

            logger.info(f"Descargando {i}/{len(urls)}: {url[:50]}...")

            resultado = self.descargar(url, plataforma)
            resultados.append(resultado)

            if callback_individual:
                callback_individual(i, len(urls), resultado)

        # Resumen
        exitosas = sum(1 for r in resultados if r.exito)
        logger.info(f"Descargas completadas: {exitosas}/{len(resultados)} exitosas")

        return resultados

    def obtener_info_video(self, url: str) -> Optional[Dict]:
        """
        Obtiene informacion de un video sin descargarlo.

        Args:
            url: URL del video

        Returns:
            Diccionario con informacion o None
        """
        try:
            with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    "titulo": info.get("title"),
                    "duracion": info.get("duration"),
                    "plataforma": info.get("extractor"),
                    "descripcion": info.get("description", "")[:200],
                    "thumbnail": info.get("thumbnail"),
                    "formatos_disponibles": len(info.get("formats", [])),
                    "url_original": url
                }
        except Exception as e:
            logger.error(f"Error al obtener info: {e}")
            return None


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def descargar_video_simple(url: str, carpeta: str = None) -> bool:
    """
    Funcion simple para descargar un video.

    Args:
        url: URL del video
        carpeta: Carpeta de destino (opcional)

    Returns:
        True si fue exitoso
    """
    downloader = VideoDownloader()
    destino = Path(carpeta) if carpeta else None
    resultado = downloader.descargar(url, carpeta_destino=destino)
    return resultado.exito


def mostrar_progreso_consola(info: Dict):
    """Callback para mostrar progreso en consola."""
    if info["estado"] == "descargando":
        print(f"\r  Descargando: {info['porcentaje']} | "
              f"Velocidad: {info['velocidad']} | "
              f"ETA: {info['tiempo_restante']}", end="")
    elif info["estado"] == "finalizado":
        print(f"\n  Completado: {info['archivo']}")


# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    # Configurar logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    print("=" * 50)
    print("PRUEBA DEL DESCARGADOR DE VIDEOS")
    print("=" * 50)

    # Crear descargador con callback de progreso
    descargador = VideoDownloader(callback_progreso=mostrar_progreso_consola)

    # URL de prueba (video corto de Creative Commons)
    url_prueba = "https://www.youtube.com/watch?v=BaW_jenozKc"

    print(f"\nObteniendo informacion del video...")
    info = descargador.obtener_info_video(url_prueba)

    if info:
        print(f"  Titulo: {info['titulo']}")
        print(f"  Duracion: {info['duracion']} segundos")
        print(f"  Plataforma: {info['plataforma']}")

        respuesta = input("\nDescargar video? (s/n): ")
        if respuesta.lower() == "s":
            resultado = descargador.descargar(url_prueba)
            if resultado.exito:
                print(f"\nDescarga exitosa!")
                print(f"Archivo: {resultado.archivo}")
            else:
                print(f"\nError: {resultado.error}")
    else:
        print("No se pudo obtener informacion del video")

    # Mostrar estadisticas
    print("\nEstadisticas de descargas:")
    stats = descargador.historial.obtener_estadisticas()
    print(f"  Total: {stats['total']}")
    print(f"  Exitosas: {stats['exitosas']}")
    print(f"  Fallidas: {stats['fallidas']}")
