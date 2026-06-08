"""
Monitor de WhatsApp Web
=======================
Modulo para monitorear WhatsApp Web y detectar mensajes con enlaces de video.
"""

import time
import logging
from pathlib import Path
from typing import List, Dict, Optional, Callable, Set
from datetime import datetime
from dataclasses import dataclass

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException
)

from config import (
    WHATSAPP_WEB_URL,
    CHROME_OPTIONS,
    CHROMEDRIVER_PATH,
    SELENIUM_WAIT_TIMEOUT,
    SCAN_INTERVAL,
    MAX_MESSAGES_TO_SCAN,
    MONITORED_CHATS,
    IGNORED_CHATS,
    CHROME_PROFILE_DIR
)
from link_detector import LinkDetector

# Configurar logger
logger = logging.getLogger(__name__)


@dataclass
class MensajeWhatsApp:
    """Representa un mensaje de WhatsApp."""
    texto: str
    chat: str
    timestamp: str
    es_entrante: bool
    enlaces: List[Dict] = None

    def __post_init__(self):
        if self.enlaces is None:
            self.enlaces = []


class WhatsAppMonitor:
    """
    Monitor de WhatsApp Web usando Selenium.

    Caracteristicas:
    - Mantiene sesion de WhatsApp (no requiere escanear QR cada vez)
    - Detecta mensajes nuevos con enlaces de video
    - Soporta filtrado por chats
    - Callbacks para procesar mensajes
    """

    # Selectores CSS de WhatsApp Web (pueden cambiar con actualizaciones)
    SELECTORES = {
        "qr_code": "canvas[aria-label='Scan this QR code to link a device!']",
        "chat_list": "div[aria-label='Chat list']",
        "chat_item": "div[data-testid='cell-frame-container']",
        "chat_title": "span[data-testid='conversation-info-header-chat-title']",
        "message_list": "div[data-testid='conversation-panel-messages']",
        "message_in": "div.message-in",
        "message_out": "div.message-out",
        "message_text": "span.selectable-text",
        "search_box": "div[data-testid='chat-list-search']",
        "side_panel": "div[id='side']",
        "main_panel": "div[id='main']",
    }

    def __init__(
        self,
        callback_mensaje: Callable[[MensajeWhatsApp], None] = None,
        callback_enlace: Callable[[Dict], None] = None
    ):
        """
        Inicializa el monitor.

        Args:
            callback_mensaje: Funcion a llamar cuando se detecta un mensaje
            callback_enlace: Funcion a llamar cuando se detecta un enlace
        """
        self.driver: Optional[webdriver.Chrome] = None
        self.detector = LinkDetector()
        self.callback_mensaje = callback_mensaje
        self.callback_enlace = callback_enlace

        # Control de mensajes ya procesados
        self._mensajes_procesados: Set[str] = set()
        self._ejecutando = False

        logger.info("WhatsAppMonitor inicializado")

    def _configurar_chrome(self) -> webdriver.Chrome:
        """
        Configura y crea una instancia de Chrome.

        Returns:
            Instancia de Chrome WebDriver
        """
        opciones = Options()

        # Usar perfil persistente para mantener sesion
        opciones.add_argument(f"--user-data-dir={CHROME_PROFILE_DIR}")

        if CHROME_OPTIONS.get("headless"):
            opciones.add_argument("--headless=new")

        if CHROME_OPTIONS.get("disable_notifications"):
            opciones.add_argument("--disable-notifications")

        if CHROME_OPTIONS.get("start_maximized"):
            opciones.add_argument("--start-maximized")

        # Opciones adicionales para estabilidad
        opciones.add_argument("--no-sandbox")
        opciones.add_argument("--disable-dev-shm-usage")
        opciones.add_argument("--disable-gpu")
        opciones.add_argument("--disable-extensions")

        # Evitar deteccion de automatizacion
        opciones.add_experimental_option("excludeSwitches", ["enable-automation"])
        opciones.add_experimental_option("useAutomationExtension", False)

        # Crear servicio
        if CHROMEDRIVER_PATH:
            servicio = Service(CHROMEDRIVER_PATH)
        else:
            servicio = Service()

        driver = webdriver.Chrome(service=servicio, options=opciones)

        # Ocultar webdriver
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        return driver

    def iniciar(self) -> bool:
        """
        Inicia el navegador y abre WhatsApp Web.

        Returns:
            True si se inicio correctamente
        """
        try:
            logger.info("Iniciando Chrome...")
            self.driver = self._configurar_chrome()

            logger.info(f"Abriendo {WHATSAPP_WEB_URL}...")
            self.driver.get(WHATSAPP_WEB_URL)

            return True

        except WebDriverException as e:
            logger.error(f"Error al iniciar Chrome: {e}")
            return False

    def esperar_login(self, timeout: int = 120) -> bool:
        """
        Espera a que el usuario escanee el codigo QR si es necesario.

        Args:
            timeout: Tiempo maximo de espera en segundos

        Returns:
            True si el login fue exitoso
        """
        logger.info("Verificando estado de login...")

        try:
            wait = WebDriverWait(self.driver, timeout)

            # Verificar si ya hay sesion (chat list visible)
            try:
                chat_list = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, self.SELECTORES["side_panel"]))
                )
                logger.info("Sesion existente detectada - ya logueado")
                return True
            except TimeoutException:
                pass

            # Esperar codigo QR
            logger.info("Esperando codigo QR...")
            print("\n" + "=" * 50)
            print("ESCANEA EL CODIGO QR EN TU TELEFONO")
            print("La sesion se guardara para futuros usos")
            print("=" * 50 + "\n")

            # Esperar hasta que aparezca el panel lateral (indica login exitoso)
            wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, self.SELECTORES["side_panel"]))
            )

            logger.info("Login exitoso!")
            return True

        except TimeoutException:
            logger.error("Timeout esperando login")
            return False

    def obtener_chats(self) -> List[str]:
        """
        Obtiene la lista de chats disponibles.

        Returns:
            Lista de nombres de chats
        """
        chats = []

        try:
            elementos = self.driver.find_elements(
                By.CSS_SELECTOR, self.SELECTORES["chat_item"]
            )

            for elemento in elementos[:20]:  # Limitar a primeros 20
                try:
                    titulo = elemento.find_element(By.CSS_SELECTOR, "span[title]")
                    nombre = titulo.get_attribute("title")
                    if nombre:
                        chats.append(nombre)
                except NoSuchElementException:
                    continue

        except Exception as e:
            logger.error(f"Error al obtener chats: {e}")

        return chats

    def abrir_chat(self, nombre_chat: str) -> bool:
        """
        Abre un chat especifico.

        Args:
            nombre_chat: Nombre del chat a abrir

        Returns:
            True si se abrio correctamente
        """
        try:
            # Buscar el chat
            elementos = self.driver.find_elements(
                By.CSS_SELECTOR, self.SELECTORES["chat_item"]
            )

            for elemento in elementos:
                try:
                    titulo = elemento.find_element(By.CSS_SELECTOR, "span[title]")
                    if titulo.get_attribute("title") == nombre_chat:
                        elemento.click()
                        time.sleep(1)  # Esperar carga
                        logger.info(f"Chat abierto: {nombre_chat}")
                        return True
                except (NoSuchElementException, StaleElementReferenceException):
                    continue

            logger.warning(f"Chat no encontrado: {nombre_chat}")
            return False

        except Exception as e:
            logger.error(f"Error al abrir chat: {e}")
            return False

    def obtener_mensajes_chat_actual(self) -> List[MensajeWhatsApp]:
        """
        Obtiene los mensajes del chat actualmente abierto.

        Returns:
            Lista de mensajes
        """
        mensajes = []

        try:
            # Obtener nombre del chat actual
            try:
                titulo_elem = self.driver.find_element(
                    By.CSS_SELECTOR, self.SELECTORES["chat_title"]
                )
                chat_actual = titulo_elem.text
            except NoSuchElementException:
                chat_actual = "Desconocido"

            # Obtener mensajes entrantes
            elementos_in = self.driver.find_elements(
                By.CSS_SELECTOR, self.SELECTORES["message_in"]
            )[-MAX_MESSAGES_TO_SCAN:]

            for elem in elementos_in:
                mensaje = self._extraer_mensaje(elem, chat_actual, es_entrante=True)
                if mensaje:
                    mensajes.append(mensaje)

            # Obtener mensajes salientes (opcional)
            elementos_out = self.driver.find_elements(
                By.CSS_SELECTOR, self.SELECTORES["message_out"]
            )[-MAX_MESSAGES_TO_SCAN:]

            for elem in elementos_out:
                mensaje = self._extraer_mensaje(elem, chat_actual, es_entrante=False)
                if mensaje:
                    mensajes.append(mensaje)

        except Exception as e:
            logger.error(f"Error al obtener mensajes: {e}")

        return mensajes

    def _extraer_mensaje(self, elemento, chat: str, es_entrante: bool) -> Optional[MensajeWhatsApp]:
        """
        Extrae informacion de un elemento de mensaje.

        Args:
            elemento: Elemento web del mensaje
            chat: Nombre del chat
            es_entrante: Si es mensaje recibido

        Returns:
            MensajeWhatsApp o None
        """
        try:
            # Buscar texto del mensaje
            textos = elemento.find_elements(By.CSS_SELECTOR, self.SELECTORES["message_text"])

            if not textos:
                return None

            texto_completo = " ".join([t.text for t in textos if t.text])

            if not texto_completo.strip():
                return None

            # Detectar enlaces
            enlaces = self.detector.detectar_links(texto_completo)

            mensaje = MensajeWhatsApp(
                texto=texto_completo,
                chat=chat,
                timestamp=datetime.now().isoformat(),
                es_entrante=es_entrante,
                enlaces=enlaces
            )

            return mensaje

        except (NoSuchElementException, StaleElementReferenceException):
            return None

    def _generar_id_mensaje(self, mensaje: MensajeWhatsApp) -> str:
        """Genera un ID unico para un mensaje."""
        import hashlib
        contenido = f"{mensaje.chat}:{mensaje.texto[:100]}"
        return hashlib.md5(contenido.encode()).hexdigest()

    def escanear_mensajes_nuevos(self) -> List[MensajeWhatsApp]:
        """
        Escanea mensajes nuevos con enlaces de video.

        Returns:
            Lista de mensajes nuevos con enlaces
        """
        mensajes_con_enlaces = []

        # Obtener lista de chats
        chats = self.obtener_chats()

        # Filtrar chats segun configuracion
        if MONITORED_CHATS:
            chats = [c for c in chats if c in MONITORED_CHATS]

        if IGNORED_CHATS:
            chats = [c for c in chats if c not in IGNORED_CHATS]

        for chat in chats:
            if not self.abrir_chat(chat):
                continue

            mensajes = self.obtener_mensajes_chat_actual()

            for mensaje in mensajes:
                # Solo mensajes con enlaces
                if not mensaje.enlaces:
                    continue

                # Verificar si ya fue procesado
                id_mensaje = self._generar_id_mensaje(mensaje)
                if id_mensaje in self._mensajes_procesados:
                    continue

                self._mensajes_procesados.add(id_mensaje)
                mensajes_con_enlaces.append(mensaje)

                logger.info(f"Nuevo mensaje con {len(mensaje.enlaces)} enlace(s) en {chat}")

                # Callbacks
                if self.callback_mensaje:
                    self.callback_mensaje(mensaje)

                for enlace in mensaje.enlaces:
                    if self.callback_enlace:
                        self.callback_enlace(enlace)

        return mensajes_con_enlaces

    def ejecutar_monitoreo(self, intervalo: int = None):
        """
        Ejecuta el monitoreo continuo.

        Args:
            intervalo: Segundos entre escaneos (usa config si no se especifica)
        """
        intervalo = intervalo or SCAN_INTERVAL
        self._ejecutando = True

        logger.info(f"Iniciando monitoreo continuo (intervalo: {intervalo}s)")
        print("\nMonitoreo activo. Presiona Ctrl+C para detener.\n")

        try:
            while self._ejecutando:
                mensajes = self.escanear_mensajes_nuevos()

                if mensajes:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                          f"Se encontraron {len(mensajes)} mensaje(s) con enlaces")

                time.sleep(intervalo)

        except KeyboardInterrupt:
            logger.info("Monitoreo detenido por el usuario")
            print("\nMonitoreo detenido.")

    def detener(self):
        """Detiene el monitoreo y cierra el navegador."""
        self._ejecutando = False

        if self.driver:
            try:
                self.driver.quit()
                logger.info("Navegador cerrado")
            except Exception as e:
                logger.error(f"Error al cerrar navegador: {e}")

    def __enter__(self):
        """Soporte para context manager."""
        self.iniciar()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Soporte para context manager."""
        self.detener()


# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    # Configurar logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    def al_detectar_mensaje(mensaje: MensajeWhatsApp):
        """Callback cuando se detecta un mensaje con enlaces."""
        print(f"\n{'='*50}")
        print(f"MENSAJE DETECTADO")
        print(f"Chat: {mensaje.chat}")
        print(f"Texto: {mensaje.texto[:100]}...")
        print(f"Enlaces: {len(mensaje.enlaces)}")
        for enlace in mensaje.enlaces:
            print(f"  - {enlace['plataforma']}: {enlace['url']}")
        print(f"{'='*50}\n")

    def al_detectar_enlace(enlace: Dict):
        """Callback cuando se detecta un enlace."""
        print(f"[ENLACE] {enlace['plataforma']}: {enlace['url']}")

    # Usar el monitor
    print("=" * 50)
    print("MONITOR DE WHATSAPP WEB")
    print("=" * 50)

    with WhatsAppMonitor(
        callback_mensaje=al_detectar_mensaje,
        callback_enlace=al_detectar_enlace
    ) as monitor:

        if monitor.esperar_login():
            print("\nLogin exitoso!")

            # Mostrar chats disponibles
            chats = monitor.obtener_chats()
            print(f"\nChats encontrados: {len(chats)}")
            for chat in chats[:10]:
                print(f"  - {chat}")

            # Iniciar monitoreo
            monitor.ejecutar_monitoreo()
