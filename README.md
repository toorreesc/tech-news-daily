# Tech News Daily

Un resumen diario de noticias tecnológicas enviado a Telegram. La fuente por
defecto es IEEE Spectrum. Se ejecuta gratis con GitHub Actions.

## Cómo funciona

1. Lee varios feeds RSS/Atom.
2. Se queda con los artículos de las últimas 26 horas, quita duplicados por enlace
   y limita a 5 (configurable con `MAX_ITEMS`).
3. Limpia el resumen del feed, recorta el texto y prepara mensajes de hasta
   3500 caracteres. Si la primera noticia con imagen válida tiene foto, se envía
   con `sendPhoto` y un caption de hasta 1024 caracteres; como máximo una foto por día.
4. Los envía por Telegram. Si Telegram no puede descargar la foto (algunos sites
   bloquean su descargador), se envía el mismo texto como mensaje normal.

Todo se maneja en UTC. Un feed caído no impide que se envíen el resto.

## Instalación local (Windows)

```powershell
cd C:\Users\JAVI\PROYECTOS\tech-news-daily
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
```

Copia `.env.example` a `.env` y rellena el token y el chat ID. El archivo `.env`
está en `.gitignore`, así que no se subirá a GitHub.

## Prueba sin enviar nada

```powershell
.\.venv\Scripts\python.exe -m tech_news_daily --dry-run
```

Imprime los mensajes que se enviarían. Para ver solo los tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Crear el bot de Telegram

1. Habla con [@BotFather](https://t.me/BotFather) y usa `/newbot`.
2. Copia el token que te da (parece `123456:ABC-DEF...`).
3. Envía cualquier mensaje al bot desde tu cuenta.
4. Obtén el chat ID sin poner el token en la barra del navegador:

   ```powershell
   $token = Read-Host -AsSecureString -Prompt "Token del bot"
   $url = "https://api.telegram.org/bot$([System.Net.NetworkCredential]::new('', $token).Password)/getUpdates"
   (Invoke-RestMethod $url).result | Select-Object -ExpandProperty message | Select-Object -ExpandProperty chat
   ```

   Copia el valor de `id`. Ese es tu `TELEGRAM_CHAT_ID`.
5. Si prefieres un canal, añade el bot como administrador y usa el chat ID del canal.

## Ponerlo en GitHub Actions

1. Crea un repositorio en GitHub y sube esta carpeta:

   ```powershell
   git remote add origin https://github.com/TU_USUARIO/tech-news-daily.git
   git add .
   git commit -m "Resumen diario de noticias tech"
   git push -u origin main
   ```

2. En el repo: **Settings → Secrets and variables → Actions → New repository secret**.
   Añade `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.
3. En **Actions**, ejecuta *Daily tech news* con **Run workflow** para probarlo.
4. El cron está a las 07:00 UTC (08:00 en España en invierno, 09:00 en verano).

## Configuración

| Variable | Por defecto | Significado |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | — | Token del bot (obligatorio para enviar) |
| `TELEGRAM_CHAT_ID` | — | Chat o canal destino (obligatorio para enviar) |
| `NOTIFIERS` | `telegram` | Canales activos, separados por comas |
| `FEEDS` | solo IEEE Spectrum | URLs RSS/Atom separadas por comas; sirve para añadir más fuentes |
| `LOOKBACK_HOURS` | `26` | Ventana temporal de noticias |
| `MAX_ITEMS` | `5` | Máximo de artículos por día |

## Añadir correo más adelante

La lógica de noticias no depende del canal. Para añadir email haría falta crear
`tech_news_daily/notifiers/email.py` con una clase `EmailNotifier` que implemente
`send(mensaje: OutgoingMessage)`, registrarla en `notifiers/__init__.py` y poner
`NOTIFIERS=telegram,email`. No habría que tocar `fetcher`, `select` ni `formatter`.
