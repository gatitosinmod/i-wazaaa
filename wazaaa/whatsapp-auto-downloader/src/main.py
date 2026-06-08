"""
WhatsApp Auto Downloader - Aplicacion Principal
================================================
Descarga automatica de videos compartidos en WhatsApp Web.

Uso:
    python main.py              # Inicia el monitor
    python main.py --setup      # Configura inicio automatico
    python main.py --status     # Muestra estado
    python main.py --test       # Prueba de deteccion
"""

import sys
import argparse
import logging
import signal
from pathlib import Path
from datetime import datetime
from typing import Dict

# Agregar directorio src al path
sys.path.insert(0, str(Path(__file__).parent))

from config import (
    LOG_LEVEL,
    LOG_FORMAT,
    LOG_FILE,
    DOWNLOADS_DIR,
    crear_directorios
)
from monitor import WhatsAppMonitor, MensajeWhatsApp
from downloader import VideoDownloader, mostrar_progreso_consola
from link_detector import LinkDetector
from scheduler import AutostartManager, DaemonManager


# ============================================
# CONFIGURACION DE LOGGING
# ============================================

def configurar_logging():
    """Configura el sistema de logging."""
    # Crear directorio de logs si no existe
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Configurar logging
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )

    return logging.getLogger(__name__)


# ============================================
# CLASE PRINCIPAL
# ============================================

class WhatsAppAutoDownloader:
    """
    Aplicacion principal que coordina monitor y descargador.

    Flujo:
    1. Inicia WhatsApp Web con Selenium
    2. Espera login (escaneo QR si es necesario)
    3. Monitorea chats en busca de enlaces de video
    4. Descarga automaticamente los videos detectados
    5. Organiza descargas por fecha y plataforma
    """

    def __init__(self):
        """Inicializa la aplicacion."""
        self.logger = configurar_logging()
        self.monitor = None
        self.descargador = None
        self._ejecutando = False

        # Crear directorios necesarios
        crear_directorios()

        self.logger.info("WhatsAppAutoDownloader inicializado")

    def _callback_mensaje(self, mensaje: MensajeWhatsApp):
        """
        Callback cuando se detecta un mensaje con enlaces.

        Args:
            mensaje: Mensaje detectado
        """
        self.logger.info(
            f"Mensaje con {len(mensaje.enlaces)} enlace(s) detectado en '{mensaje.chat}'"
        )

        # Mostrar info en consola
        print(f"\n{'='*60}")
        print(f"NUEVO MENSAJE CON ENLACES")
        print(f"{'='*60}")
        print(f"Chat: {mensaje.chat}")
        print(f"Texto: {mensaje.texto[:100]}..." if len(mensaje.texto) > 100 else f"Texto: {mensaje.texto}")
        print(f"Enlaces encontrados: {len(mensaje.enlaces)}")

    def _callback_enlace(self, enlace: Dict):
        """
        Callback cuando se detecta un enlace de video.
        Inicia la descarga automaticamente.

        Args:
            enlace: Diccionario con info del enlace
        """
        url = enlace["url"]
        plataforma = enlace["plataforma"]

        print(f"\n  Procesando: {plataforma} - {url}")
        self.logger.info(f"Procesando enlace: {url}")

        # Descargar video
        resultado = self.descargador.descargar(url, plataforma)

        if resultado.exito:
            print(f"  [OK] Descargado: {resultado.titulo}")
            print(f"       Archivo: {resultado.archivo}")
            self.logger.info(f"Descarga exitosa: {resultado.titulo}")
        else:
            print(f"  [ERROR] {resultado.error}")
            self.logger.error(f"Error en descarga: {resultado.error}")

    def iniciar(self):
        """Inicia la aplicacion."""
        self._ejecutando = True

        print("\n" + "=" * 60)
        print("  WHATSAPP AUTO DOWNLOADER")
        print("  Descarga automatica de videos de WhatsApp")
        print("=" * 60)

        # Crear instancias
        self.descargador = VideoDownloader(
            callback_progreso=mostrar_progreso_consola
        )

        self.monitor = WhatsAppMonitor(
            callback_mensaje=self._callback_mensaje,
            callback_enlace=self._callback_enlace
        )

        # Iniciar monitor
        print("\nIniciando navegador...")
        if not self.monitor.iniciar():
            print("\nError: No se pudo iniciar el navegador.")
            print("Verifica que Chrome y ChromeDriver esten instalados.")
            return False

        # Esperar login
        print("\nEsperando login en WhatsApp Web...")
        if not self.monitor.esperar_login():
            print("\nError: No se pudo completar el login.")
            self.monitor.detener()
            return False

        print("\nLogin exitoso! Iniciando monitoreo...")
        print(f"Las descargas se guardaran en: {DOWNLOADS_DIR}")
        print("\nPresiona Ctrl+C para detener.\n")

        # Configurar signal handler para salida limpia
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Iniciar monitoreo
        try:
            self.monitor.ejecutar_monitoreo()
        except Exception as e:
            self.logger.error(f"Error durante monitoreo: {e}")
        finally:
            self.detener()

        return True

    def _signal_handler(self, signum, frame):
        """Maneja senales de interrupcion."""
        print("\n\nRecibida senal de detencion...")
        self.detener()
        sys.exit(0)

    def detener(self):
        """Detiene la aplicacion de forma limpia."""
        if not self._ejecutando:
            return

        self._ejecutando = False
        self.logger.info("Deteniendo aplicacion...")

        if self.monitor:
            self.monitor.detener()

        print("\nAplicacion detenida.")

        # Mostrar estadisticas finales
        if self.descargador:
            stats = self.descargador.historial.obtener_estadisticas()
            print(f"\nEstadisticas de sesion:")
            print(f"  Descargas totales: {stats['total']}")
            print(f"  Exitosas: {stats['exitosas']}")
            print(f"  Fallidas: {stats['fallidas']}")


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

def mostrar_estado():
    """Muestra el estado actual de la aplicacion."""
    print("\n" + "=" * 50)
    print("ESTADO DE WHATSAPP AUTO DOWNLOADER")
    print("=" * 50)

    # Verificar autostart
    autostart = AutostartManager()
    info = autostart.obtener_info()

    print(f"\nSistema: {info['sistema']}")
    print(f"Inicio automatico: {'Habilitado' if info['habilitado'] else 'Deshabilitado'}")

    # Verificar demonio
    daemon = DaemonManager()
    print(f"Servicio en ejecucion: {'Si' if daemon.esta_ejecutando() else 'No'}")

    # Mostrar rutas
    print(f"\nDirectorio de descargas: {DOWNLOADS_DIR}")
    print(f"Archivo de log: {LOG_FILE}")

    # Contar descargas
    if DOWNLOADS_DIR.exists():
        archivos = list(DOWNLOADS_DIR.rglob("*"))
        videos = [a for a in archivos if a.suffix in ('.mp4', '.mkv', '.webm', '.avi')]
        print(f"\nVideos descargados: {len(videos)}")


def configurar_autostart():
    """Configura el inicio automatico."""
    print("\n" + "=" * 50)
    print("CONFIGURACION DE INICIO AUTOMATICO")
    print("=" * 50)

    manager = AutostartManager()
    habilitado = manager.esta_habilitado()

    print(f"\nEstado actual: {'Habilitado' if habilitado else 'Deshabilitado'}")

    if habilitado:
        respuesta = input("\nDesea deshabilitar el inicio automatico? (s/n): ")
        if respuesta.lower() == 's':
            if manager.deshabilitar_autostart():
                print("\nInicio automatico deshabilitado.")
            else:
                print("\nError al deshabilitar.")
    else:
        respuesta = input("\nDesea habilitar el inicio automatico? (s/n): ")
        if respuesta.lower() == 's':
            if manager.habilitar_autostart():
                print("\nInicio automatico habilitado.")
                print("La aplicacion se iniciara con el sistema.")
            else:
                print("\nError al habilitar.")


def ejecutar_prueba():
    """Ejecuta una prueba del detector de enlaces."""
    print("\n" + "=" * 50)
    print("PRUEBA DEL DETECTOR DE ENLACES")
    print("=" * 50)

    detector = LinkDetector()

    texto_prueba = """
    Mira estos videos que te mando:

    YouTube: https://www.youtube.com/watch?v=dQw4w9WgXcQ
    TikTok: https://vm.tiktok.com/ZMYaBcDeF/
    Instagram: https://www.instagram.com/reel/ABC123/
    Twitter: https://twitter.com/user/status/123456789

    Tambien estos:
    youtu.be/test123
    www.youtube.com/shorts/abcdef
    """

    print("\nTexto de prueba:")
    print("-" * 40)
    print(texto_prueba)
    print("-" * 40)

    enlaces = detector.detectar_links(texto_prueba)

    print(f"\nEnlaces detectados: {len(enlaces)}\n")

    for i, enlace in enumerate(enlaces, 1):
        print(f"{i}. [{enlace['plataforma'].upper()}]")
        print(f"   URL: {enlace['url']}")
        video_id = detector.obtener_id_video(enlace['url'], enlace['plataforma'])
        if video_id:
            print(f"   ID: {video_id}")
        print()

    print("Prueba completada!")


# ============================================
# PUNTO DE ENTRADA
# ============================================

def main():
    """Funcion principal."""
    parser = argparse.ArgumentParser(
        description="WhatsApp Auto Downloader - Descarga automatica de videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python main.py              Inicia el monitor de WhatsApp
  python main.py --setup      Configura inicio automatico
  python main.py --status     Muestra estado de la aplicacion
  python main.py --test       Ejecuta prueba del detector
  python main.py --daemon     Ejecuta en segundo plano
  python main.py --stop       Detiene el servicio en segundo plano
        """
    )

    parser.add_argument(
        "--setup",
        action="store_true",
        help="Configura el inicio automatico con el sistema"
    )

    parser.add_argument(
        "--status",
        action="store_true",
        help="Muestra el estado de la aplicacion"
    )

    parser.add_argument(
        "--test",
        action="store_true",
        help="Ejecuta una prueba del detector de enlaces"
    )

    parser.add_argument(
        "--daemon",
        action="store_true",
        help="Ejecuta la aplicacion en segundo plano"
    )

    parser.add_argument(
        "--stop",
        action="store_true",
        help="Detiene el servicio en segundo plano"
    )

    args = parser.parse_args()

    # Ejecutar segun argumentos
    if args.setup:
        configurar_autostart()

    elif args.status:
        mostrar_estado()

    elif args.test:
        ejecutar_prueba()

    elif args.daemon:
        daemon = DaemonManager()
        if daemon.iniciar_en_background():
            print("Servicio iniciado en segundo plano.")
        else:
            print("Error al iniciar servicio.")

    elif args.stop:
        daemon = DaemonManager()
        if daemon.detener():
            print("Servicio detenido.")
        else:
            print("No hay servicio ejecutando.")

    else:
        # Modo normal - iniciar aplicacion
        app = WhatsAppAutoDownloader()
        app.iniciar()


if __name__ == "__main__":
    main()
