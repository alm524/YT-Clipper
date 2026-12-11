# ✂️ Clipeador de YouTube → Google Drive

Le pasás el link de un video y los tiempos de inicio/fin de cada clip; la app descarga **sólo esos tramos**, los corta y los sube a una carpeta de tu Google Drive (`Clips YouTube/<título del video>/`).

Se usa de tres formas:

1. **Línea de comandos** (`python -m clipper ...` o `clipear.bat` en Windows).
2. **Interfaz web / app del celular** (`servidor.bat`): un formulario con casillas de inicio y fin para varios clips, instalable en el celular como app.
3. **Pidiéndoselo a Claude**: Claude puede correr el comando en tu PC por Remote Control (ver abajo).

## Formato de los clips

Un clip por línea (o un argumento por clip): `inicio-fin nombre opcional`.

```
0:15-0:42 Intro
1:02:10-1:03:00 Mejor momento
90-120
1m30s a 2m
```

Tiempos válidos: `75`, `1:15`, `01:01:15`, `1m15s`, `1h2m`. Los archivos quedan como `01 - Intro.mp4`, `02 - Mejor momento.mp4`, etc.

## Instalación (Windows)

1. Instalá **Python 3.11+** y **ffmpeg** (en PowerShell):
   ```powershell
   winget install Python.Python.3.13
   winget install Gyan.FFmpeg
   ```
   Cerrá y volvé a abrir la terminal para que tome el PATH.
2. Cloná el repo:
   ```powershell
   git clone https://github.com/alm524/yt-clipper.git
   cd yt-clipper
   ```
3. La primera vez que corras `clipear.bat` o `servidor.bat` se crea el entorno virtual e instala las dependencias solo.

En Mac/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` y usá `.venv/bin/python -m clipper`.

## Conectar Google Drive (una sola vez)

La app usa el permiso `drive.file`: **sólo ve los archivos y carpetas que ella misma crea**, no el resto de tu Drive.

1. Entrá a <https://console.cloud.google.com/> y creá un proyecto (p. ej. "clipeador").
2. **APIs y servicios → Biblioteca** → buscá **Google Drive API** → *Habilitar*.
3. **APIs y servicios → Pantalla de consentimiento OAuth** (Google Auth Platform):
   - Tipo de usuario: **Externo**. Completá nombre y tu email.
   - En *Público / Audience*, agregate como **usuario de prueba** y luego tocá **Publicar app** (pasarla a *En producción*). Si la dejás en *Prueba*, el token vence cada 7 días.
4. **Credenciales → Crear credenciales → ID de cliente de OAuth** → tipo **App de escritorio**. Descargá el JSON y guardalo en la carpeta del repo como `client_secret.json` (está en `.gitignore`, no se sube).
5. Autorizá:
   ```powershell
   clipear.bat auth client_secret.json
   ```
   Se abre el navegador; elegí tu cuenta. Como la app no está verificada por Google vas a ver un aviso: *Configuración avanzada → Ir a clipeador*. El token queda en `%USERPROFILE%\.yt-clipper\token.json`.

## Uso

### Línea de comandos

```powershell
clipear.bat "https://www.youtube.com/watch?v=XXXX" "0:15-0:42 Intro" "1:02:10-1:03:00 Final"
```

Opciones útiles:

| Opción | Qué hace |
|---|---|
| `-f clips.txt` | Lee los clips de un archivo (uno por línea) |
| `-o carpeta` | Además guarda una copia local |
| `--no-drive` | No sube a Drive; guarda en `./clips` |
| `--drive-folder "Mis clips"` | Cambia la carpeta raíz en Drive |
| `--json` | Imprime el resultado (links) como JSON |

También acepta un archivo local en vez de un link: `clipear.bat "C:\videos\partido.mp4" "10:00-10:30 Gol"`.

### Interfaz web

```powershell
servidor.bat
```

Abrí <http://localhost:8000>. Pegás el link, completás las casillas **Inicio / Fin / Nombre** de cada clip y con **＋ Agregar clip** sumás todos los que quieras del mismo video. Las filas vacías se ignoran.

Definí `APP_PASSWORD` para pedir contraseña (usuario: cualquiera):

```powershell
set APP_PASSWORD=algo-largo
servidor.bat
```

API JSON: `POST /api/jobs` con `{"url": "...", "clips": [{"start": "0:10", "end": "0:20", "name": "A"}, {"start": "1:00", "end": "1:30"}]}` (o `clips` como texto, un clip por línea) → `{"id": ...}`; `GET /api/jobs/{id}` devuelve estado, log y links.

## 📱 Como app en el celular

La web es una **PWA**: se instala en el celular como una app (ícono propio, pantalla completa) y en Android aparece en el menú **Compartir** de YouTube, así mandás el video directo al clipeador. El trabajo pesado lo sigue haciendo tu PC, que tiene que estar prendida con `servidor.bat` corriendo.

Para instalarla, el celular tiene que abrirla por **HTTPS**. La forma más simple y gratis es **Tailscale**, que además te deja usarla fuera de tu casa:

1. Instalá Tailscale en la PC (<https://tailscale.com/download>) y en el celular (Play Store / App Store) y entrá con la **misma cuenta** en los dos.
2. En la PC, con `servidor.bat` corriendo, abrí otra terminal y ejecutá:
   ```powershell
   tailscale serve --bg 8000
   ```
   La primera vez te puede pedir habilitar HTTPS en tu cuenta de Tailscale (te da un link: aceptá). Al final muestra una dirección tipo `https://mv04.tu-red.ts.net`.
3. En el celular, con Tailscale activado, abrí esa dirección:
   - **Android (Chrome):** menú ⋮ → **Instalar app** (o *Agregar a la pantalla principal*).
   - **iPhone (Safari):** botón Compartir → **Agregar a inicio**.
4. Listo. En Android, desde YouTube: **Compartir → Clipeador** y el link se carga solo; ponés los tiempos y le das a *Clipear*.

Sólo los dispositivos de tu cuenta de Tailscale pueden abrirla. Igual podés sumar `APP_PASSWORD` por las dudas.

**Sin Tailscale (sólo en tu Wi-Fi):** abrí `http://<IP-de-tu-PC>:8000` en el celular (la IP sale de `ipconfig`; Windows puede pedir permitir Python en el firewall). Funciona y la podés agregar a la pantalla de inicio como acceso directo, pero sin HTTPS no se instala como app completa ni aparece en Compartir.

**Que arranque sola con Windows:** apretá `Win+R`, escribí `shell:startup` y poné ahí un acceso directo a `servidor.bat`. `tailscale serve --bg` ya queda activo entre reinicios.

### Pedírselo a Claude

Con la app de escritorio de Claude abierta en tu PC, en un proyecto de Claude podés escribir algo como *"clipeá https://youtu.be/XXXX de 1:10 a 1:45 y de 3:00 a 3:20"*. Claude abre una sesión de Remote Control en la carpeta del repo y corre `clipear.bat ...` en tu PC, que es donde está tu token de Drive y desde donde YouTube no bloquea las descargas.

## Desplegar en un servidor (opcional)

Hay un `Dockerfile`. Variables de entorno:

| Variable | Para qué |
|---|---|
| `GOOGLE_TOKEN_JSON` | Contenido de tu `token.json` (generalo localmente con `auth`) |
| `APP_PASSWORD` | Contraseña de la interfaz web (**obligatoria** si es público) |
| `DRIVE_ROOT_FOLDER` | Carpeta raíz en Drive (por defecto `Clips YouTube`) |
| `YTDLP_COOKIES_FILE` | Ruta a un `cookies.txt` de YouTube (ayuda con el bloqueo anti-bots) |
| `YTDLP_PROXY` | Proxy para yt-dlp |
| `YTDLP_FORMAT` | Formato de yt-dlp (por defecto mp4 hasta 1080p) |

⚠️ **Limitación real:** YouTube suele bloquear las IPs de servidores en la nube ("Sign in to confirm you're not a bot"). Por eso lo recomendado es correrlo en tu PC. En un servidor puede funcionar con cookies o un proxy residencial, pero no está garantizado.

## Notas

- Se descarga sólo el tramo pedido de cada clip (no el video entero), con cortes en el cuadro exacto (re-encode de los bordes).
- Mantené yt-dlp actualizado (`.venv\Scripts\python.exe -m pip install -U yt-dlp`): YouTube cambia seguido y las versiones viejas dejan de funcionar.
- Usalo con videos que tengas derecho a descargar y reutilizar.

## Desarrollo

```bash
pip install -r requirements.txt pytest httpx
python -m pytest
```
