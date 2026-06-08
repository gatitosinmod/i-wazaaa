"""
Programador de Inicio Automatico
================================
Modulo para ejecutar el descargador al iniciar el sistema.
"""

import os
import sys
import logging
import subprocess
from pathlib import Path
from typing import Optional
import platform

# Configurar logger
logger = logging.getLogger(__name__)


class AutostartManager:
    """
    Gestor de inicio automatico para Windows y Linux.

    Permite configurar la aplicacion para que se ejecute
    automaticamente cuando el sistema operativo inicia.
    """

    def __init__(self, nombre_app: str = "WhatsAppAutoDownloader"):
        """
        Inicializa el gestor de autostart.

        Args:
            nombre_app: Nombre de la aplicacion para el registro
        """
        self.nombre_app = nombre_app
        self.sistema = platform.system().lower()
        self.script_principal = Path(__file__).parent / "main.py"

        logger.info(f"AutostartManager inicializado para {self.sistema}")

    def _obtener_comando_python(self) -> str:
        """Obtiene el comando de Python del sistema."""
        return sys.executable

    def _obtener_comando_ejecucion(self) -> str:
        """Obtiene el comando completo para ejecutar la aplicacion."""
        python = self._obtener_comando_python()
        script = str(self.script_principal.absolute())
        return f'"{python}" "{script}"'

    # ============================================
    # WINDOWS
    # ============================================

    def _windows_agregar_registro(self) -> bool:
        """Agrega la aplicacion al registro de Windows."""
        try:
            import winreg

            clave = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )

            comando = self._obtener_comando_ejecucion()
            winreg.SetValueEx(clave, self.nombre_app, 0, winreg.REG_SZ, comando)
            winreg.CloseKey(clave)

            logger.info("Agregado al registro de Windows")
            return True

        except Exception as e:
            logger.error(f"Error al agregar al registro: {e}")
            return False

    def _windows_eliminar_registro(self) -> bool:
        """Elimina la aplicacion del registro de Windows."""
        try:
            import winreg

            clave = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )

            try:
                winreg.DeleteValue(clave, self.nombre_app)
            except FileNotFoundError:
                pass  # Ya no existe

            winreg.CloseKey(clave)
            logger.info("Eliminado del registro de Windows")
            return True

        except Exception as e:
            logger.error(f"Error al eliminar del registro: {e}")
            return False

    def _windows_verificar_registro(self) -> bool:
        """Verifica si la aplicacion esta en el registro."""
        try:
            import winreg

            clave = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ
            )

            try:
                winreg.QueryValueEx(clave, self.nombre_app)
                existe = True
            except FileNotFoundError:
                existe = False

            winreg.CloseKey(clave)
            return existe

        except Exception:
            return False

    def _windows_crear_tarea_programada(self) -> bool:
        """
        Crea una tarea programada en Windows.
        Alternativa al registro con mas opciones.
        """
        try:
            comando = self._obtener_comando_ejecucion()

            # Crear tarea con schtasks
            cmd = [
                "schtasks", "/create",
                "/tn", self.nombre_app,
                "/tr", comando,
                "/sc", "onlogon",
                "/rl", "highest",
                "/f"  # Forzar (sobrescribir si existe)
            ]

            resultado = subprocess.run(cmd, capture_output=True, text=True)

            if resultado.returncode == 0:
                logger.info("Tarea programada creada en Windows")
                return True
            else:
                logger.error(f"Error al crear tarea: {resultado.stderr}")
                return False

        except Exception as e:
            logger.error(f"Error al crear tarea programada: {e}")
            return False

    def _windows_eliminar_tarea_programada(self) -> bool:
        """Elimina la tarea programada de Windows."""
        try:
            cmd = ["schtasks", "/delete", "/tn", self.nombre_app, "/f"]
            resultado = subprocess.run(cmd, capture_output=True, text=True)
            return resultado.returncode == 0
        except Exception as e:
            logger.error(f"Error al eliminar tarea: {e}")
            return False

    # ============================================
    # LINUX
    # ============================================

    def _linux_obtener_ruta_autostart(self) -> Path:
        """Obtiene la ruta de autostart en Linux."""
        config_home = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
        return Path(config_home) / "autostart"

    def _linux_obtener_archivo_desktop(self) -> Path:
        """Obtiene la ruta del archivo .desktop."""
        return self._linux_obtener_ruta_autostart() / f"{self.nombre_app}.desktop"

    def _linux_crear_desktop_entry(self) -> bool:
        """Crea un archivo .desktop para autostart en Linux."""
        try:
            directorio = self._linux_obtener_ruta_autostart()
            directorio.mkdir(parents=True, exist_ok=True)

            archivo = self._linux_obtener_archivo_desktop()
            comando = self._obtener_comando_ejecucion()

            contenido = f"""[Desktop Entry]
Type=Application
Name={self.nombre_app}
Comment=Descargador automatico de videos de WhatsApp
Exec={comando}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=10
"""

            archivo.write_text(contenido)
            logger.info(f"Archivo .desktop creado: {archivo}")
            return True

        except Exception as e:
            logger.error(f"Error al crear .desktop: {e}")
            return False

    def _linux_eliminar_desktop_entry(self) -> bool:
        """Elimina el archivo .desktop de autostart."""
        try:
            archivo = self._linux_obtener_archivo_desktop()
            if archivo.exists():
                archivo.unlink()
            logger.info("Archivo .desktop eliminado")
            return True
        except Exception as e:
            logger.error(f"Error al eliminar .desktop: {e}")
            return False

    def _linux_verificar_autostart(self) -> bool:
        """Verifica si existe el archivo de autostart."""
        return self._linux_obtener_archivo_desktop().exists()

    def _linux_crear_servicio_systemd(self) -> bool:
        """
        Crea un servicio de usuario systemd.
        Alternativa mas robusta al .desktop.
        """
        try:
            systemd_dir = Path.home() / ".config" / "systemd" / "user"
            systemd_dir.mkdir(parents=True, exist_ok=True)

            archivo = systemd_dir / f"{self.nombre_app.lower()}.service"
            python = self._obtener_comando_python()
            script = str(self.script_principal.absolute())

            contenido = f"""[Unit]
Description=WhatsApp Auto Downloader
After=network.target

[Service]
Type=simple
ExecStart={python} {script}
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
"""

            archivo.write_text(contenido)

            # Recargar systemd y habilitar servicio
            subprocess.run(["systemctl", "--user", "daemon-reload"])
            subprocess.run(["systemctl", "--user", "enable", f"{self.nombre_app.lower()}.service"])

            logger.info("Servicio systemd creado y habilitado")
            return True

        except Exception as e:
            logger.error(f"Error al crear servicio systemd: {e}")
            return False

    # ============================================
    # METODOS PUBLICOS
    # ============================================

    def habilitar_autostart(self, metodo: str = "default") -> bool:
        """
        Habilita el inicio automatico.

        Args:
            metodo: Metodo a usar:
                - "default": Usa el metodo predeterminado del SO
                - "registro": Solo Windows - usa registro
                - "tarea": Solo Windows - usa tarea programada
                - "desktop": Solo Linux - usa archivo .desktop
                - "systemd": Solo Linux - usa servicio systemd

        Returns:
            True si fue exitoso
        """
        logger.info(f"Habilitando autostart (metodo: {metodo})")

        if self.sistema == "windows":
            if metodo in ("default", "registro"):
                return self._windows_agregar_registro()
            elif metodo == "tarea":
                return self._windows_crear_tarea_programada()
            else:
                logger.warning(f"Metodo '{metodo}' no soportado en Windows")
                return self._windows_agregar_registro()

        elif self.sistema == "linux":
            if metodo in ("default", "desktop"):
                return self._linux_crear_desktop_entry()
            elif metodo == "systemd":
                return self._linux_crear_servicio_systemd()
            else:
                logger.warning(f"Metodo '{metodo}' no soportado en Linux")
                return self._linux_crear_desktop_entry()

        else:
            logger.error(f"Sistema operativo no soportado: {self.sistema}")
            return False

    def deshabilitar_autostart(self) -> bool:
        """
        Deshabilita el inicio automatico.

        Returns:
            True si fue exitoso
        """
        logger.info("Deshabilitando autostart")

        if self.sistema == "windows":
            # Intentar ambos metodos
            self._windows_eliminar_registro()
            self._windows_eliminar_tarea_programada()
            return True

        elif self.sistema == "linux":
            return self._linux_eliminar_desktop_entry()

        else:
            logger.error(f"Sistema operativo no soportado: {self.sistema}")
            return False

    def esta_habilitado(self) -> bool:
        """
        Verifica si el autostart esta habilitado.

        Returns:
            True si esta habilitado
        """
        if self.sistema == "windows":
            return self._windows_verificar_registro()
        elif self.sistema == "linux":
            return self._linux_verificar_autostart()
        else:
            return False

    def obtener_info(self) -> dict:
        """
        Obtiene informacion sobre la configuracion de autostart.

        Returns:
            Diccionario con informacion
        """
        return {
            "nombre_app": self.nombre_app,
            "sistema": self.sistema,
            "habilitado": self.esta_habilitado(),
            "script": str(self.script_principal),
            "python": self._obtener_comando_python(),
            "comando": self._obtener_comando_ejecucion()
        }


class DaemonManager:
    """
    Gestor para ejecutar la aplicacion como demonio/servicio.
    """

    def __init__(self):
        self.sistema = platform.system().lower()
        self.pid_file = Path(__file__).parent.parent / "daemon.pid"

    def _obtener_pid(self) -> Optional[int]:
        """Obtiene el PID del proceso si existe."""
        if self.pid_file.exists():
            try:
                return int(self.pid_file.read_text().strip())
            except (ValueError, IOError):
                pass
        return None

    def _guardar_pid(self, pid: int):
        """Guarda el PID en el archivo."""
        self.pid_file.write_text(str(pid))

    def _eliminar_pid(self):
        """Elimina el archivo PID."""
        if self.pid_file.exists():
            self.pid_file.unlink()

    def esta_ejecutando(self) -> bool:
        """Verifica si el demonio esta ejecutando."""
        pid = self._obtener_pid()
        if pid is None:
            return False

        try:
            os.kill(pid, 0)  # No mata, solo verifica
            return True
        except (OSError, ProcessLookupError):
            self._eliminar_pid()
            return False

    def iniciar_en_background(self) -> bool:
        """
        Inicia la aplicacion en segundo plano.

        Returns:
            True si se inicio correctamente
        """
        if self.esta_ejecutando():
            logger.warning("El demonio ya esta ejecutando")
            return False

        try:
            python = sys.executable
            script = Path(__file__).parent / "main.py"

            if self.sistema == "windows":
                # Windows: usar subprocess con CREATE_NO_WINDOW
                proceso = subprocess.Popen(
                    [python, str(script)],
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            else:
                # Linux: usar nohup
                proceso = subprocess.Popen(
                    ["nohup", python, str(script)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )

            self._guardar_pid(proceso.pid)
            logger.info(f"Demonio iniciado con PID: {proceso.pid}")
            return True

        except Exception as e:
            logger.error(f"Error al iniciar demonio: {e}")
            return False

    def detener(self) -> bool:
        """
        Detiene el demonio si esta ejecutando.

        Returns:
            True si se detuvo correctamente
        """
        pid = self._obtener_pid()

        if pid is None:
            logger.warning("No hay demonio ejecutando")
            return False

        try:
            if self.sistema == "windows":
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            else:
                os.kill(pid, 15)  # SIGTERM

            self._eliminar_pid()
            logger.info(f"Demonio detenido (PID: {pid})")
            return True

        except Exception as e:
            logger.error(f"Error al detener demonio: {e}")
            return False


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
    print("GESTOR DE INICIO AUTOMATICO")
    print("=" * 50)

    manager = AutostartManager()
    info = manager.obtener_info()

    print(f"\nSistema: {info['sistema']}")
    print(f"Aplicacion: {info['nombre_app']}")
    print(f"Script: {info['script']}")
    print(f"Estado actual: {'Habilitado' if info['habilitado'] else 'Deshabilitado'}")

    print("\nOpciones:")
    print("1. Habilitar inicio automatico")
    print("2. Deshabilitar inicio automatico")
    print("3. Verificar estado")
    print("4. Salir")

    opcion = input("\nSelecciona una opcion: ")

    if opcion == "1":
        if manager.habilitar_autostart():
            print("\nInicio automatico habilitado correctamente!")
        else:
            print("\nError al habilitar inicio automatico")

    elif opcion == "2":
        if manager.deshabilitar_autostart():
            print("\nInicio automatico deshabilitado correctamente!")
        else:
            print("\nError al deshabilitar inicio automatico")

    elif opcion == "3":
        estado = "Habilitado" if manager.esta_habilitado() else "Deshabilitado"
        print(f"\nEstado: {estado}")

    elif opcion == "4":
        print("\nSaliendo...")

    else:
        print("\nOpcion no valida")
