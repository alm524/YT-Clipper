# ✂️ Clipeador de YouTube → Google Drive

Le pasás el link de un video y los tiempos de inicio/fin de cada clip; la app descarga **sólo esos tramos**, los corta y los sube a una carpeta de tu Google Drive (`Clips YouTube/<título del video>/`).

**Corre 100 % en la nube, sin PC:** el trabajo lo hace GitHub Actions y la app del celular es una página instalable (PWA) publicada en GitHub Pages.

Formas de usarlo:

1. **App del celular** (`https://<tu-usuario>.github.io/yt-clipper/`): casillas de inicio/fin por clip, botón para agregar más, y en Android aparece en *Compartir* de YouTube.
2. **Pidiéndoselo a Claude** en el proyecto: "clipeá https://youtu.be/XXXX de 1:10 a 1:45 y de 3:00 a 3:20". Claude dispara el workflow.
3. **Desde GitHub** (web o app): *Actions → Clipear → Run workflow*.
4. **Local** (opcional): línea de comandos o servidor web en una PC (ver más abajo).

## ☁️ Puesta en marcha en la nube (todo desde el celular)

### 1. Repo y app

1. El repo `yt-clipper` en tu GitHub (con este código).
2. *Settings → Pages → Build and deployment*: **Deploy from a branch**, rama `main`, carpeta `/ (root)`. A los minutos queda en `https://<tu-usuario>.github.io/yt-clipper/`. (En planes gratis, Pages requiere repo público. Las claves van en *Secrets*, que nunca se ven.)

### 2. Credencial de Google Drive (una vez, ~5 min)

La app usa el permiso `drive.file`: **sólo ve lo que ella misma crea**, no el resto de tu Drive.

1. Entrá a <https://console.cloud.google.com/> y creá un proyecto (p. ej. "clipeador").
2. Buscá **Google Drive API** → *Habilitar*.
3. **Google Auth Platform** (pantalla de consentimiento): tipo **Externo**, nombre de la app y tu email. En *Público / Audience* tocá **Publicar app** (*En producción*); si queda en *Prueba* el permiso vence cada 7 días.
4. **Clientes → Crear cliente** → tipo **TV y dispositivos de entrada limitada** (*TVs and Limited Input devices*). Copiá el **ID de cliente** y el **secreto**.
5. Autorizá con un código: Claude (o `python -m clipper auth-device <ID> <SECRETO>` en cualquier compu) te da un código que ingresás en <https://www.google.com/device> desde el celular.
6. En el repo: *Settings → Secrets and variables → Actions → New repository secret* con nombre `GOOGLE_TOKEN_JSON` y valor `{"type":"authorized_user","client_id":"…","client_secret":"…","refresh_token":"…"}`. (También acepta los tres por separado: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN`.)

Como la app no está verificada por Google, al autorizar vas a ver un aviso: *Configuración avanzada → Ir a clipeador*.

### 3. Token para la app del celular

1. <https://github.com/settings/personal-access-tokens/new> → *Fine-grained token*.
2. *Repository access*: **Only select repositories** → `yt-clipper`.
3. *Permissions → Actions*: **Read and write**. Generalo y copialo.
4. Abrí la app en el celular, tocá ⚙️ y pegalo (queda guardado sólo en tu teléfono).

### 4. Instalar en el celular

- **Android (Chrome):** menú ⋮ → **Instalar app**. Después, en YouTube: *Compartir → Clipeador*.
- **iPhone (Safari):** Compartir → **Agregar a inicio**.

### Si YouTube bloquea la descarga

YouTube a veces bloquea servidores en la nube ("Sign in to confirm you're not a bot"). El workflow ya incluye un generador de tokens anti-bot ([bgutil](https://github.com/Brainicism/bgutil-ytdlp-pot-provider)). Si igual falla, agregá **uno** de estos secretos:

| Secreto | Qué es | Costo |
|---|---|---|
| `YTDLP_COOKIES` | Contenido de un `cookies.txt` de YouTube, **de una cuenta de Google secundaria** (hay riesgo de que la bloqueen) | Gratis, puede vencer |
| `YTDLP_PROXY` | Proxy residencial, `http://usuario:clave@host:puerto` | ~USD 3–5 por GB (un clip de 1 min en 1080p ≈ 20–40 MB) |

### Privacidad (repo público)

El link del video, los tiempos y los nombres se ocultan en los logs, y el resultado público sólo muestra el link de la carpeta de Drive (que nadie más puede abrir). Igual, los datos del pedido viajan en el evento del workflow; si preferís privacidad total, usá un repo privado (2000 minutos gratis de Actions por mes) y publicá `index.html`, `manifest.webmanifest`, `sw.js`, los íconos y `privacidad.html` en un repo público aparte.

## Formato de los clips

Un clip por línea (o un argumento por clip): `inicio-fin nombre opcional`.

```
0:15-0:42 Intro
1:02:10-1:03:00 Mejor momento
90-120
1m30s a 2m
```

Tiempos válidos: `75`, `1:15`, `01:01:15`, `1m15s`, `1h2m`. Los archivos quedan como `01 - Intro.mp4`, `02 - Mejor momento.mp4`, etc.

## 💻 Uso local (opcional)

### Instalación (Windows)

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

### Conectar Google Drive en una PC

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

### Servidor local como app del celular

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

## Desplegar en un servidor propio (opcional)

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
