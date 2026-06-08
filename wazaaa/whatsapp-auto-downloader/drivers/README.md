# Instrucciones para ChromeDriver

## Que es ChromeDriver?

ChromeDriver es un ejecutable que Selenium utiliza para controlar el navegador Google Chrome. Es necesario para que esta aplicacion funcione.

## Instalacion

### Opcion 1: Instalacion Automatica (Recomendada)

Esta aplicacion usa `webdriver-manager` que descarga automaticamente el ChromeDriver correcto. Solo necesitas:

```bash
pip install webdriver-manager
```

La aplicacion detectara y descargara el driver automaticamente.

### Opcion 2: Instalacion Manual

1. **Verificar version de Chrome:**
   - Abre Chrome
   - Ve a `chrome://settings/help`
   - Anota el numero de version (ej: 119.0.6045.105)

2. **Descargar ChromeDriver:**
   - Ve a: https://googlechromelabs.github.io/chrome-for-testing/
   - Descarga la version que coincida con tu Chrome
   - Para Windows: `chromedriver-win64.zip`
   - Para Linux: `chromedriver-linux64.zip`
   - Para Mac: `chromedriver-mac-x64.zip`

3. **Instalar ChromeDriver:**

   **Windows:**
   - Extrae `chromedriver.exe`
   - Coloca en esta carpeta (`drivers/`)
   - O agrega la carpeta al PATH del sistema

   **Linux/Mac:**
   ```bash
   # Extraer
   unzip chromedriver-linux64.zip

   # Mover a ubicacion del sistema
   sudo mv chromedriver /usr/local/bin/

   # Dar permisos de ejecucion
   sudo chmod +x /usr/local/bin/chromedriver
   ```

4. **Configurar en la aplicacion:**

   Edita `src/config.py` y especifica la ruta:
   ```python
   CHROMEDRIVER_PATH = "drivers/chromedriver.exe"  # Windows
   # o
   CHROMEDRIVER_PATH = "/usr/local/bin/chromedriver"  # Linux/Mac
   ```

## Verificar Instalacion

Ejecuta este comando para verificar:

```bash
chromedriver --version
```

Deberia mostrar algo como:
```
ChromeDriver 119.0.6045.105 (...)
```

## Problemas Comunes

### "ChromeDriver not found"
- Verifica que chromedriver este en el PATH
- O especifica la ruta completa en `config.py`

### "This version of ChromeDriver only supports Chrome version XX"
- Actualiza ChromeDriver a la version que coincida con tu Chrome
- O actualiza/degrada Chrome para que coincida

### "Chrome failed to start"
- Verifica que Chrome este instalado
- En Linux, puede necesitar: `sudo apt install chromium-browser`

### En Windows: "chromedriver.exe is not recognized"
- Agrega la carpeta de drivers al PATH del sistema
- O usa la ruta completa en la configuracion

## Notas Importantes

- ChromeDriver debe coincidir con la version de Chrome instalada
- Chrome se actualiza automaticamente, puede ser necesario actualizar ChromeDriver
- La aplicacion guarda la sesion de WhatsApp, no necesitas escanear QR cada vez
