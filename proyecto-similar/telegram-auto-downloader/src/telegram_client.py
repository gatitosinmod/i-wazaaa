"""
Cliente de Telegram
===================
Modulo para conectar y manejar la sesion de Telegram.
"""

import asyncio
import logging
from pathlib import Path
from typing import Optional, List, Callable, Any

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    FloodWaitError,
    AuthKeyUnregisteredError
)

from config import (
    API_ID,
    API_HASH,
    SESSION_NAME,
    SESSION_FILE,
    PROXY,
    CONNECTION_TIMEOUT,
    validar_configuracion
)

# Configurar logger
logger = logging.getLogger(__name__)


class TelegramClientManager:
    """
    Gestor del cliente de Telegram usando Telethon.

    Maneja:
    - Autenticacion (codigo SMS o 2FA)
    - Sesion persistente
    - Reconexion automatica
    """

    def __init__(self):
        """Inicializa el gestor del cliente."""
        self.client: Optional[TelegramClient] = None
        self._conectado = False

        logger.info("TelegramClientManager inicializado")

    async def conectar(self) -> bool:
        """
        Conecta al cliente de Telegram.

        Returns:
            True si la conexion fue exitosa
        """
        if not validar_configuracion():
            return False

        try:
            # Configurar proxy si existe
            proxy = None
            if PROXY:
                # Parsear proxy (formato: tipo://host:puerto)
                import re
                match = re.match(r"(\w+)://([^:]+):(\d+)", PROXY)
                if match:
                    tipo, host, puerto = match.groups()
                    proxy = (tipo, host, int(puerto))

            # Crear cliente
            session_path = str(SESSION_FILE)
            self.client = TelegramClient(
                session_path,
                API_ID,
                API_HASH,
                proxy=proxy,
                connection_retries=3,
                retry_delay=1,
                timeout=CONNECTION_TIMEOUT
            )

            # Conectar
            await self.client.connect()

            # Verificar autorizacion
            if not await self.client.is_user_authorized():
                logger.info("Se requiere autenticacion...")
                exito = await self._autenticar()
                if not exito:
                    return False

            self._conectado = True
            me = await self.client.get_me()
            logger.info(f"Conectado como: {me.first_name} (@{me.username})")

            return True

        except AuthKeyUnregisteredError:
            logger.error("Sesion invalida. Elimina el archivo de sesion e intenta de nuevo.")
            return False

        except Exception as e:
            logger.error(f"Error al conectar: {e}")
            return False

    async def _autenticar(self) -> bool:
        """
        Realiza el proceso de autenticacion.

        Returns:
            True si la autenticacion fue exitosa
        """
        print("\n" + "=" * 50)
        print("AUTENTICACION DE TELEGRAM")
        print("=" * 50)

        # Solicitar numero de telefono
        telefono = input("\nIngresa tu numero de telefono (con codigo de pais, ej: +521234567890): ")
        telefono = telefono.strip()

        try:
            # Enviar codigo
            await self.client.send_code_request(telefono)
            print("\nSe ha enviado un codigo a tu Telegram.")

            # Solicitar codigo
            codigo = input("Ingresa el codigo recibido: ").strip()

            try:
                # Intentar login con codigo
                await self.client.sign_in(telefono, codigo)

            except SessionPasswordNeededError:
                # Se requiere contrasena 2FA
                print("\nTu cuenta tiene verificacion en dos pasos.")
                password = input("Ingresa tu contrasena: ").strip()
                await self.client.sign_in(password=password)

            print("\nAutenticacion exitosa!")
            return True

        except PhoneCodeInvalidError:
            logger.error("Codigo invalido")
            print("Error: El codigo ingresado es invalido.")
            return False

        except PhoneCodeExpiredError:
            logger.error("Codigo expirado")
            print("Error: El codigo ha expirado. Intenta de nuevo.")
            return False

        except FloodWaitError as e:
            logger.error(f"FloodWait: esperar {e.seconds} segundos")
            print(f"Error: Demasiados intentos. Espera {e.seconds} segundos.")
            return False

        except Exception as e:
            logger.error(f"Error de autenticacion: {e}")
            print(f"Error: {e}")
            return False

    async def desconectar(self):
        """Desconecta el cliente."""
        if self.client:
            await self.client.disconnect()
            self._conectado = False
            logger.info("Cliente desconectado")

    def esta_conectado(self) -> bool:
        """Verifica si el cliente esta conectado."""
        return self._conectado and self.client and self.client.is_connected()

    async def obtener_chats(self, limit: int = 50) -> List[dict]:
        """
        Obtiene la lista de chats.

        Args:
            limit: Numero maximo de chats a obtener

        Returns:
            Lista de diccionarios con informacion de chats
        """
        if not self.esta_conectado():
            return []

        chats = []

        async for dialog in self.client.iter_dialogs(limit=limit):
            chat_info = {
                "id": dialog.id,
                "nombre": dialog.name,
                "tipo": self._obtener_tipo_chat(dialog),
                "unread": dialog.unread_count,
                "entity": dialog.entity
            }
            chats.append(chat_info)

        return chats

    def _obtener_tipo_chat(self, dialog) -> str:
        """Determina el tipo de chat."""
        if dialog.is_user:
            return "private"
        elif dialog.is_group:
            return "group"
        elif dialog.is_channel:
            return "channel"
        else:
            return "unknown"

    async def obtener_mensajes(
        self,
        chat_id: int,
        limit: int = 100,
        offset_date: Any = None
    ) -> List:
        """
        Obtiene mensajes de un chat.

        Args:
            chat_id: ID del chat
            limit: Numero maximo de mensajes
            offset_date: Fecha desde la cual obtener

        Returns:
            Lista de mensajes
        """
        if not self.esta_conectado():
            return []

        mensajes = []

        async for mensaje in self.client.iter_messages(
            chat_id,
            limit=limit,
            offset_date=offset_date
        ):
            mensajes.append(mensaje)

        return mensajes

    async def descargar_media(
        self,
        mensaje,
        ruta_destino: Path,
        callback_progreso: Callable = None
    ) -> Optional[str]:
        """
        Descarga el media de un mensaje.

        Args:
            mensaje: Objeto mensaje de Telethon
            ruta_destino: Carpeta donde guardar
            callback_progreso: Funcion para reportar progreso

        Returns:
            Ruta del archivo descargado o None
        """
        if not mensaje.media:
            return None

        try:
            # Preparar callback de progreso
            if callback_progreso:
                def progress_callback(current, total):
                    porcentaje = (current / total) * 100 if total > 0 else 0
                    callback_progreso({
                        "actual": current,
                        "total": total,
                        "porcentaje": porcentaje
                    })
            else:
                progress_callback = None

            # Descargar
            ruta_destino.mkdir(parents=True, exist_ok=True)

            archivo = await self.client.download_media(
                mensaje,
                file=str(ruta_destino) + "/",
                progress_callback=progress_callback
            )

            if archivo:
                logger.info(f"Media descargado: {archivo}")
                return archivo

        except Exception as e:
            logger.error(f"Error al descargar media: {e}")

        return None

    async def __aenter__(self):
        """Soporte para async context manager."""
        await self.conectar()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Soporte para async context manager."""
        await self.desconectar()


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

async def verificar_conexion() -> bool:
    """Verifica que se pueda conectar a Telegram."""
    async with TelegramClientManager() as manager:
        return manager.esta_conectado()


# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    import asyncio

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    async def main():
        print("=" * 50)
        print("PRUEBA DE CONEXION A TELEGRAM")
        print("=" * 50)

        async with TelegramClientManager() as manager:
            if manager.esta_conectado():
                print("\nConexion exitosa!")

                # Listar chats
                chats = await manager.obtener_chats(10)
                print(f"\nPrimeros {len(chats)} chats:")

                for chat in chats:
                    print(f"  - [{chat['tipo']}] {chat['nombre']} (ID: {chat['id']})")
            else:
                print("\nNo se pudo conectar.")

    asyncio.run(main())
