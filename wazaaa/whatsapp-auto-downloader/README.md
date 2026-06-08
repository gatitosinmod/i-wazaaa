# WhatsApp Auto Downloader

Descargador automatico de videos compartidos en WhatsApp Web.

## Descripcion

Esta aplicacion monitorea WhatsApp Web y descarga automaticamente los videos que te comparten. Detecta enlaces de:
- YouTube (videos, shorts, youtu.be)
- TikTok (videos, vm.tiktok)
- Instagram (reels, posts, IGTV)
- Twitter/X (tweets con video)
- Facebook (videos, fb.watch)

## Caracteristicas

- **Sesion persistente**: Solo escaneas el QR una vez
- **Deteccion automatica**: Encuentra enlaces de video en los mensajes
- **Evita duplicados**: No descarga el mismo video dos veces
- **Organizacion**: Carpetas por fecha y plataforma
- **Inicio automatico**: Se puede ejecutar al encender la PC
- **Logs detallados**: Registro de todas las operaciones

## Requisitos

- Python 3.8 o superior
- Google Chrome instalado
- ChromeDriver (se instala automaticamente)

## Instalacion

1. **Clonar o descargar el proyecto**

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verificar ChromeDriver:**
   - Se instalara automaticamente al ejecutar
   - O sigue las instrucciones en `drivers/README.md`

## Uso

### Modo Normal (con interfaz)

```bash
python src/main.py
```

Esto:
1. Abre Chrome con WhatsApp Web
2. Espera a que escanees el QR (solo la primera vez)
3. Monitorea los chats en busca de enlaces
4. Descarga automaticamente los videos

### Comandos Disponibles

```bash
# Iniciar el monitor
python src/main.py

# Configurar inicio automatico
python src/main.py --setup

# Ver estado
python src/main.py --status

# Ejecutar prueba del detector
python src/main.py --test

# Ejecutar en segundo plano
python src/main.py --daemon

# Detener servicio en segundo plano
python src/main.py --stop
```

### Configurar Inicio Automatico

```bash
python setup_autostart.py
```

O directamente:
```bash
python setup_autostart.py --enable   # Habilitar
python setup_autostart.py --disable  # Deshabilitar
python setup_autostart.py --check    # Verificar estado
```

## Configuracion

Edita `src/config.py` para personalizar:

```python
# Intervalo de escaneo (segundos)
SCAN_INTERVAL = 5

# Chats a monitorear (vacio = todos)
MONITORED_CHATS = ["Familia", "Amigos"]

# Chats a ignorar
IGNORED_CHATS = ["Trabajo", "Spam"]

# Organizar por fecha y plataforma
ORGANIZE_BY_DATE = True
ORGANIZE_BY_PLATFORM = True

# Ejecutar Chrome en modo invisible
CHROME_OPTIONS["headless"] = True
```

## Estructura del Proyecto

```
whatsapp-auto-downloader/
├── src/
│   ├── main.py           # Aplicacion principal
│   ├── monitor.py        # Monitor de WhatsApp Web
│   ├── downloader.py     # Descargador con yt-dlp
│   ├── scheduler.py      # Inicio automatico
│   ├── link_detector.py  # Detector de enlaces
│   └── config.py         # Configuracion
├── drivers/              # ChromeDriver
├── downloads/            # Videos descargados
├── logs/                 # Registros
├── tests/                # Pruebas unitarias
├── requirements.txt
├── setup_autostart.py
└── README.md
```

## Donde se Guardan los Videos

Por defecto en:
```
downloads/
├── 2024-01-15/
│   ├── youtube/
│   │   └── Video_de_ejemplo.mp4
│   └── tiktok/
│       └── Otro_video.mp4
└── 2024-01-16/
    └── ...
```

## Ejecutar Tests

```bash
cd tests
python -m pytest test_detector.py -v
```

O:
```bash
python tests/test_detector.py
```

## Problemas Comunes

### "ChromeDriver not found"
- Instala con: `pip install webdriver-manager`
- O descarga manualmente (ver `drivers/README.md`)

### "No se puede conectar a WhatsApp"
- Verifica tu conexion a internet
- Asegurate de que Chrome este instalado
- Intenta borrar la carpeta `chrome_profile/`

### "Los videos no se descargan"
- Verifica que `yt-dlp` este instalado: `pip install yt-dlp`
- Algunos videos pueden tener restricciones geograficas

### El QR no aparece
- Elimina `chrome_profile/` para resetear la sesion
- Verifica que Chrome no este ejecutandose

## Notas de Seguridad

- La sesion de WhatsApp se guarda localmente en `chrome_profile/`
- No se envian datos a servidores externos
- Los videos se guardan solo en tu computadora

## Licencia

Proyecto de uso personal/educativo.

## Contribuir

Sugerencias y mejoras son bienvenidas.
