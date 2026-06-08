"""
Tests para el Detector de Enlaces
=================================
Pruebas unitarias para link_detector.py
"""

import sys
import unittest
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from link_detector import LinkDetector, DetectorMultilinea, detectar_enlaces_rapido, es_video_url


class TestLinkDetector(unittest.TestCase):
    """Pruebas para la clase LinkDetector."""

    def setUp(self):
        """Configuracion inicial para cada test."""
        self.detector = LinkDetector()

    # ============================================
    # TESTS DE YOUTUBE
    # ============================================

    def test_youtube_url_completa(self):
        """Detecta URLs completas de YouTube."""
        urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "http://youtube.com/watch?v=dQw4w9WgXcQ",
            "www.youtube.com/watch?v=dQw4w9WgXcQ",
        ]

        for url in urls:
            with self.subTest(url=url):
                enlaces = self.detector.detectar_links(url)
                self.assertEqual(len(enlaces), 1)
                self.assertEqual(enlaces[0]["plataforma"], "youtube")

    def test_youtube_url_corta(self):
        """Detecta URLs cortas de youtu.be."""
        url = "https://youtu.be/dQw4w9WgXcQ"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "youtube")

    def test_youtube_shorts(self):
        """Detecta URLs de YouTube Shorts."""
        url = "https://www.youtube.com/shorts/abcdef123"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "youtube")

    def test_youtube_extraer_id(self):
        """Extrae correctamente el ID de videos de YouTube."""
        casos = [
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/shorts/abcdef123", "abcdef123"),
        ]

        for url, id_esperado in casos:
            with self.subTest(url=url):
                id_video = self.detector.obtener_id_video(url, "youtube")
                self.assertEqual(id_video, id_esperado)

    # ============================================
    # TESTS DE TIKTOK
    # ============================================

    def test_tiktok_url_completa(self):
        """Detecta URLs completas de TikTok."""
        url = "https://www.tiktok.com/@usuario/video/1234567890"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "tiktok")

    def test_tiktok_url_corta(self):
        """Detecta URLs cortas de vm.tiktok."""
        url = "https://vm.tiktok.com/ZMYaBcDeF/"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "tiktok")

    def test_tiktok_extraer_id(self):
        """Extrae correctamente el ID de videos de TikTok."""
        url = "https://www.tiktok.com/@usuario/video/1234567890"
        id_video = self.detector.obtener_id_video(url, "tiktok")

        self.assertEqual(id_video, "1234567890")

    # ============================================
    # TESTS DE INSTAGRAM
    # ============================================

    def test_instagram_reel(self):
        """Detecta URLs de Instagram Reels."""
        url = "https://www.instagram.com/reel/ABC123xyz/"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "instagram")

    def test_instagram_post(self):
        """Detecta URLs de posts de Instagram."""
        url = "https://www.instagram.com/p/ABC123xyz/"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "instagram")

    def test_instagram_tv(self):
        """Detecta URLs de IGTV."""
        url = "https://www.instagram.com/tv/ABC123xyz/"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "instagram")

    # ============================================
    # TESTS DE TWITTER/X
    # ============================================

    def test_twitter_url(self):
        """Detecta URLs de Twitter."""
        url = "https://twitter.com/usuario/status/1234567890123456789"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "twitter")

    def test_x_url(self):
        """Detecta URLs de X (nuevo Twitter)."""
        url = "https://x.com/usuario/status/1234567890123456789"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "twitter")

    # ============================================
    # TESTS DE FACEBOOK
    # ============================================

    def test_facebook_video(self):
        """Detecta URLs de videos de Facebook."""
        url = "https://www.facebook.com/usuario/videos/1234567890"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "facebook")

    def test_facebook_watch(self):
        """Detecta URLs de fb.watch."""
        url = "https://fb.watch/abc123XYZ/"
        enlaces = self.detector.detectar_links(url)

        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0]["plataforma"], "facebook")

    # ============================================
    # TESTS DE MULTIPLES ENLACES
    # ============================================

    def test_multiples_enlaces(self):
        """Detecta multiples enlaces en un texto."""
        texto = """
        Mira estos videos:
        - YouTube: https://www.youtube.com/watch?v=abc123
        - TikTok: https://vm.tiktok.com/ZMYaBcDeF/
        - Instagram: https://www.instagram.com/reel/ABC123/
        """

        enlaces = self.detector.detectar_links(texto)

        self.assertEqual(len(enlaces), 3)
        plataformas = {e["plataforma"] for e in enlaces}
        self.assertEqual(plataformas, {"youtube", "tiktok", "instagram"})

    def test_sin_duplicados(self):
        """No detecta duplicados del mismo enlace."""
        texto = """
        https://www.youtube.com/watch?v=abc123
        Mira este video: https://www.youtube.com/watch?v=abc123
        """

        enlaces = self.detector.detectar_links(texto)
        self.assertEqual(len(enlaces), 1)

    # ============================================
    # TESTS DE CASOS ESPECIALES
    # ============================================

    def test_texto_vacio(self):
        """Maneja texto vacio correctamente."""
        enlaces = self.detector.detectar_links("")
        self.assertEqual(len(enlaces), 0)

    def test_texto_sin_enlaces(self):
        """Maneja texto sin enlaces correctamente."""
        texto = "Este es un mensaje normal sin enlaces de video."
        enlaces = self.detector.detectar_links(texto)
        self.assertEqual(len(enlaces), 0)

    def test_urls_invalidas(self):
        """No detecta URLs invalidas."""
        urls_invalidas = [
            "https://www.google.com",
            "https://www.ejemplo.com/video.mp4",
            "no es una url",
        ]

        for url in urls_invalidas:
            with self.subTest(url=url):
                enlaces = self.detector.detectar_links(url)
                self.assertEqual(len(enlaces), 0)

    def test_es_url_valida(self):
        """Verifica el metodo es_url_valida."""
        self.assertTrue(self.detector.es_url_valida("https://www.youtube.com/watch?v=abc"))
        self.assertFalse(self.detector.es_url_valida("https://www.google.com"))
        self.assertFalse(self.detector.es_url_valida("texto normal"))

    def test_obtener_plataforma(self):
        """Verifica el metodo obtener_plataforma."""
        self.assertEqual(
            self.detector.obtener_plataforma("https://www.youtube.com/watch?v=abc"),
            "youtube"
        )
        self.assertEqual(
            self.detector.obtener_plataforma("https://vm.tiktok.com/abc"),
            "tiktok"
        )
        self.assertIsNone(
            self.detector.obtener_plataforma("https://www.google.com")
        )


class TestDetectorMultilinea(unittest.TestCase):
    """Pruebas para la clase DetectorMultilinea."""

    def setUp(self):
        """Configuracion inicial."""
        self.detector = DetectorMultilinea()

    def test_procesar_mensajes(self):
        """Procesa lista de mensajes correctamente."""
        mensajes = [
            "Mira esto: https://www.youtube.com/watch?v=abc",
            "Mensaje sin enlaces",
            "TikTok: https://vm.tiktok.com/xyz",
        ]

        resultados = self.detector.procesar_mensajes(mensajes)

        self.assertEqual(len(resultados), 2)
        self.assertEqual(resultados[0]["mensaje_index"], 0)
        self.assertEqual(resultados[1]["mensaje_index"], 2)

    def test_cache_funciona(self):
        """Verifica que el cache funciona."""
        mensajes = ["https://www.youtube.com/watch?v=abc"]

        # Primera llamada
        self.detector.procesar_mensajes(mensajes)

        # Verificar que hay algo en cache
        self.assertTrue(len(self.detector._cache) > 0)

        # Limpiar cache
        self.detector.limpiar_cache()
        self.assertEqual(len(self.detector._cache), 0)


class TestFuncionesUtilidad(unittest.TestCase):
    """Pruebas para funciones de utilidad."""

    def test_detectar_enlaces_rapido(self):
        """Prueba la funcion detectar_enlaces_rapido."""
        texto = "Video: https://www.youtube.com/watch?v=abc123"
        urls = detectar_enlaces_rapido(texto)

        self.assertEqual(len(urls), 1)
        self.assertIn("youtube.com", urls[0])

    def test_es_video_url(self):
        """Prueba la funcion es_video_url."""
        self.assertTrue(es_video_url("https://www.youtube.com/watch?v=abc"))
        self.assertFalse(es_video_url("https://www.google.com"))


# ============================================
# EJECUTAR TESTS
# ============================================

if __name__ == "__main__":
    # Ejecutar tests con verbosidad
    unittest.main(verbosity=2)
