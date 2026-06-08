"""
Script de Configuracion de Inicio Automatico
=============================================
Ejecutar este script para configurar el inicio automatico
de WhatsApp Auto Downloader con el sistema operativo.

Uso:
    python setup_autostart.py           # Menu interactivo
    python setup_autostart.py --enable  # Habilitar directamente
    python setup_autostart.py --disable # Deshabilitar directamente
    python setup_autostart.py --check   # Verificar estado
"""

import sys
import argparse
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from scheduler import AutostartManager, DaemonManager


def mostrar_banner():
    """Muestra el banner de la aplicacion."""
    print()
    print("=" * 60)
    print("  CONFIGURACION DE INICIO AUTOMATICO")
    print("  WhatsApp Auto Downloader")
    print("=" * 60)
    print()


def mostrar_info(manager: AutostartManager):
    """Muestra informacion actual."""
    info = manager.obtener_info()

    print(f"Sistema operativo: {info['sistema'].capitalize()}")
    print(f"Estado actual: {'HABILITADO' if info['habilitado'] else 'DESHABILITADO'}")
    print(f"Script: {info['script']}")
    print(f"Python: {info['python']}")
    print()


def menu_interactivo():
    """Muestra menu interactivo."""
    manager = AutostartManager()
    daemon = DaemonManager()

    mostrar_banner()
    mostrar_info(manager)

    print("Opciones:")
    print("-" * 40)
    print("1. Habilitar inicio automatico")
    print("2. Deshabilitar inicio automatico")
    print("3. Verificar estado")
    print("4. Iniciar servicio en segundo plano")
    print("5. Detener servicio en segundo plano")
    print("6. Salir")
    print()

    while True:
        try:
            opcion = input("Selecciona una opcion (1-6): ").strip()

            if opcion == "1":
                print("\nHabilitando inicio automatico...")
                if manager.habilitar_autostart():
                    print("[OK] Inicio automatico habilitado correctamente.")
                    print("    La aplicacion se iniciara cuando enciendas tu PC.")
                else:
                    print("[ERROR] No se pudo habilitar el inicio automatico.")
                break

            elif opcion == "2":
                print("\nDeshabilitando inicio automatico...")
                if manager.deshabilitar_autostart():
                    print("[OK] Inicio automatico deshabilitado.")
                else:
                    print("[ERROR] No se pudo deshabilitar.")
                break

            elif opcion == "3":
                print()
                mostrar_info(manager)
                if daemon.esta_ejecutando():
                    print("Servicio en segundo plano: EJECUTANDO")
                else:
                    print("Servicio en segundo plano: DETENIDO")

            elif opcion == "4":
                print("\nIniciando servicio en segundo plano...")
                if daemon.iniciar_en_background():
                    print("[OK] Servicio iniciado. La aplicacion esta corriendo.")
                else:
                    print("[ERROR] No se pudo iniciar el servicio.")
                break

            elif opcion == "5":
                print("\nDeteniendo servicio...")
                if daemon.detener():
                    print("[OK] Servicio detenido.")
                else:
                    print("No hay servicio ejecutando.")
                break

            elif opcion == "6":
                print("\nSaliendo...")
                break

            else:
                print("Opcion no valida. Intenta de nuevo.\n")

        except KeyboardInterrupt:
            print("\n\nOperacion cancelada.")
            break

    print()


def main():
    """Funcion principal."""
    parser = argparse.ArgumentParser(
        description="Configurar inicio automatico de WhatsApp Auto Downloader"
    )

    parser.add_argument(
        "--enable",
        action="store_true",
        help="Habilita el inicio automatico"
    )

    parser.add_argument(
        "--disable",
        action="store_true",
        help="Deshabilita el inicio automatico"
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Verifica el estado actual"
    )

    parser.add_argument(
        "--start-daemon",
        action="store_true",
        help="Inicia el servicio en segundo plano"
    )

    parser.add_argument(
        "--stop-daemon",
        action="store_true",
        help="Detiene el servicio en segundo plano"
    )

    args = parser.parse_args()

    manager = AutostartManager()
    daemon = DaemonManager()

    if args.enable:
        mostrar_banner()
        print("Habilitando inicio automatico...")
        if manager.habilitar_autostart():
            print("[OK] Inicio automatico habilitado.")
            sys.exit(0)
        else:
            print("[ERROR] Fallo al habilitar.")
            sys.exit(1)

    elif args.disable:
        mostrar_banner()
        print("Deshabilitando inicio automatico...")
        if manager.deshabilitar_autostart():
            print("[OK] Inicio automatico deshabilitado.")
            sys.exit(0)
        else:
            print("[ERROR] Fallo al deshabilitar.")
            sys.exit(1)

    elif args.check:
        mostrar_banner()
        mostrar_info(manager)

        estado_daemon = "EJECUTANDO" if daemon.esta_ejecutando() else "DETENIDO"
        print(f"Servicio en segundo plano: {estado_daemon}")
        sys.exit(0)

    elif args.start_daemon:
        if daemon.iniciar_en_background():
            print("Servicio iniciado en segundo plano.")
            sys.exit(0)
        else:
            print("Error al iniciar servicio.")
            sys.exit(1)

    elif args.stop_daemon:
        if daemon.detener():
            print("Servicio detenido.")
            sys.exit(0)
        else:
            print("No hay servicio ejecutando.")
            sys.exit(1)

    else:
        # Sin argumentos - mostrar menu interactivo
        menu_interactivo()


if __name__ == "__main__":
    main()
