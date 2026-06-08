"""
Detector de Enlaces de Video
============================
Modulo para detectar y extraer URLs de video de texto.
"""

import re
import logging
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse, parse_qs
from config import VIDEO_PATTERNS

# Configurar logger
logger = logging.getLogger(__name__)


class LinkDetector:
    """
    Clase para detectar enlaces de video en texto.

    Soporta:
    - YouTube (videos, shorts, youtu.be)
    - TikTok (videos, vm.tiktok)
    - Instagram (posts, reels, IGTV)
    - Twitter/X (tweets con video)
    - Facebook (videos, fb.watch)
    """

    def __init__(self, patrones_adicionales: Dict[str, List[str]] = None):
        """
        Inicializa el detector de enlaces.

        Args:
            patrones_adicionales: Diccionario con patrones regex adicionales
        """
        self.patrones = VIDEO_PATTERNS.copy()

        if patrones_adicionales:
            for plataforma, lista_patrones in patrones_adicionales.items():
                if plataforma in self.patrones:
                    self.patrones[plataforma].extend(lista_patrones)
                else:
                    self.patrones[plataforma] = lista_patrones

        # Compilar todos los patrones para mejor rendimiento
        self._patrones_compilados = {}
        for plataforma, lista_patrones in self.patrones.items():
            self._patrones_compilados[plataforma] = [
                re.compile(patron, re.IGNORECASE) for patron in lista_patrones
            ]

        logger.info(f"LinkDetector inicializado con {len(self.patrones)} plataformas")

    def detectar_links(self, texto: str) -> List[Dict[str, str]]:
        """
        Detecta todos los enlaces de video en un texto.

        Args:
            texto: Texto donde buscar enlaces

        Returns:
            Lista de diccionarios con 'url' y 'plataforma'
        """
        if not texto:
            return []

        enlaces_encontrados = []
        urls_vistas = set()  # Para evitar duplicados

        for plataforma, patrones in self._patrones_compilados.items():
            for patron in patrones:
                coincidencias = patron.findall(texto)
                for url in coincidencias:
                    # Normalizar URL
                    url_normalizada = self._normalizar_url(url)

                    if url_normalizada and url_normalizada not in urls_vistas:
                        urls_vistas.add(url_normalizada)
                        enlaces_encontrados.append({
                            "url": url_normalizada,
                            "plataforma": plataforma,
                            "url_original": url
                        })
                        logger.debug(f"Enlace detectado: {url_normalizada} ({plataforma})")

        logger.info(f"Se detectaron {len(enlaces_encontrados)} enlaces en el texto")
        return enlaces_encontrados

    def _normalizar_url(self, url: str) -> Optional[str]:
        """
        Normaliza una URL agregando protocolo si falta.

        Args:
            url: URL a normalizar

        Returns:
            URL normalizada o None si es invalida
        """
        if not url:
            return None

        url = url.strip()

        # Agregar protocolo si falta
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        # Validar que sea una URL valida
        try:
            resultado = urlparse(url)
            if resultado.scheme and resultado.netloc:
                return url
        except Exception as e:
            logger.warning(f"Error al normalizar URL '{url}': {e}")

        return None

    def obtener_id_video(self, url: str, plataforma: str = None) -> Optional[str]:
        """
        Extrae el ID del video de una URL.

        Args:
            url: URL del video
            plataforma: Plataforma (opcional, se detecta automaticamente)

        Returns:
            ID del video o None
        """
        if not plataforma:
            enlaces = self.detectar_links(url)
            if enlaces:
                plataforma = enlaces[0]["plataforma"]
            else:
                return None

        try:
            parsed = urlparse(url)

            if plataforma == "youtube":
                # youtube.com/watch?v=ID
                if "youtube.com" in parsed.netloc:
                    params = parse_qs(parsed.query)
                    return params.get("v", [None])[0]
                # youtu.be/ID
                elif "youtu.be" in parsed.netloc:
                    return parsed.path.strip("/")
                # youtube.com/shorts/ID
                elif "/shorts/" in parsed.path:
                    return parsed.path.split("/shorts/")[1].split("/")[0]

            elif plataforma == "tiktok":
                # tiktok.com/@user/video/ID
                if "/video/" in parsed.path:
                    return parsed.path.split("/video/")[1].split("/")[0].split("?")[0]
                # vm.tiktok.com/ID
                elif "vm.tiktok.com" in parsed.netloc:
                    return parsed.path.strip("/")

            elif plataforma == "instagram":
                # instagram.com/p/ID o /reel/ID o /tv/ID
                partes = parsed.path.strip("/").split("/")
                if len(partes) >= 2:
                    return partes[1]

            elif plataforma == "twitter":
                # twitter.com/user/status/ID
                if "/status/" in parsed.path:
                    return parsed.path.split("/status/")[1].split("/")[0].split("?")[0]

            elif plataforma == "facebook":
                # facebook.com/.../videos/ID
                if "/videos/" in parsed.path:
                    partes = parsed.path.split("/videos/")
                    if len(partes) > 1:
                        return partes[1].strip("/").split("/")[0]
                # fb.watch/ID
                elif "fb.watch" in parsed.netloc:
                    return parsed.path.strip("/")

        except Exception as e:
            logger.error(f"Error al extraer ID de video: {e}")

        return None

    def es_url_valida(self, url: str) -> bool:
        """
        Verifica si una URL es un enlace de video valido.

        Args:
            url: URL a verificar

        Returns:
            True si es valida, False en caso contrario
        """
        enlaces = self.detectar_links(url)
        return len(enlaces) > 0

    def obtener_plataforma(self, url: str) -> Optional[str]:
        """
        Obtiene la plataforma de una URL de video.

        Args:
            url: URL del video

        Returns:
            Nombre de la plataforma o None
        """
        enlaces = self.detectar_links(url)
        if enlaces:
            return enlaces[0]["plataforma"]
        return None


class DetectorMultilinea:
    """
    Detector optimizado para procesar multiples lineas de texto.
    Util para procesar mensajes de chat en lote.
    """

    def __init__(self):
        self.detector = LinkDetector()
        self._cache = {}  # Cache de resultados

    def procesar_mensajes(self, mensajes: List[str]) -> List[Dict]:
        """
        Procesa una lista de mensajes y extrae todos los enlaces.

        Args:
            mensajes: Lista de textos de mensajes

        Returns:
            Lista de diccionarios con informacion de enlaces
        """
        todos_enlaces = []

        for i, mensaje in enumerate(mensajes):
            # Usar cache si el mensaje ya fue procesado
            hash_mensaje = hash(mensaje)
            if hash_mensaje in self._cache:
                enlaces = self._cache[hash_mensaje]
            else:
                enlaces = self.detector.detectar_links(mensaje)
                self._cache[hash_mensaje] = enlaces

            for enlace in enlaces:
                enlace["mensaje_index"] = i
                enlace["mensaje_original"] = mensaje[:100]  # Primeros 100 chars
                todos_enlaces.append(enlace)

        return todos_enlaces

    def limpiar_cache(self):
        """Limpia el cache de resultados."""
        self._cache.clear()
        logger.info("Cache del detector limpiado")


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def detectar_enlaces_rapido(texto: str) -> List[str]:
    """
    Funcion rapida para detectar enlaces sin instanciar clase.

    Args:
        texto: Texto donde buscar

    Returns:
        Lista de URLs encontradas
    """
    detector = LinkDetector()
    enlaces = detector.detectar_links(texto)
    return [e["url"] for e in enlaces]


def es_video_url(url: str) -> bool:
    """
    Verifica rapidamente si una URL es de video.

    Args:
        url: URL a verificar

    Returns:
        True si es URL de video
    """
    detector = LinkDetector()
    return detector.es_url_valida(url)


# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    # Configurar logging para pruebas
    logging.basicConfig(level=logging.DEBUG)

    # Crear detector
    detector = LinkDetector()

    # Texto de ejemplo
    texto_prueba = """
    Mira este video de YouTube: https://www.youtube.com/watch?v=dQw4w9WgXcQ
    Y este TikTok esta muy bueno: https://vm.tiktok.com/ZMYaBcDeF/
    Tambien vi este en Instagram: https://www.instagram.com/reel/ABC123xyz/
    youtu.be/test123 - version corta
    """

    print("=" * 50)
    print("PRUEBA DEL DETECTOR DE ENLACES")
    print("=" * 50)

    # Detectar enlaces
    enlaces = detector.detectar_links(texto_prueba)

    print(f"\nEnlaces encontrados: {len(enlaces)}\n")

    for i, enlace in enumerate(enlaces, 1):
        print(f"{i}. Plataforma: {enlace['plataforma']}")
        print(f"   URL: {enlace['url']}")
        video_id = detector.obtener_id_video(enlace['url'], enlace['plataforma'])
        print(f"   ID del video: {video_id}")
        print()
