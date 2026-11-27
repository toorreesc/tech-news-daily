# Roadmap de Tech News Daily

Lista viva de mejoras pendientes. Marca `- [x]` cuando esté terminado y añade aquí
todo lo que se te ocurra; este archivo es para ir corrigiendo cosas con calma, no
para hacerlas todas de una vez.

Última revisión: 2026-11-21.

---

## Antes de subir a GitHub

- [ ] **Fijar 08:00 en España durante todo el año**
  - Estado actual: `cron: '0 7 * * *'` en `.github/workflows/daily-news.yml:6`.
  - GitHub Actions siempre interpreta el cron en UTC: 08:00 en invierno, 09:00 en verano.
  - Opción propuesta: dos reglas estacionales, p. ej. invierno `0 7 * * 11,12,1-3` y verano `0 6 * * 4-10`.
  - Criterio de hecho: el mensaje llega a las 08:00 tanto en enero como en julio.

- [ ] **Evitar duplicados si se ejecuta dos veces el mismo día**
  - Hoy solo se deduplica por enlace dentro de una misma ejecución.
  - Riesgo: un *Run workflow* manual justo después del automático reenvía lo mismo.
  - Opción propuesta: guardar la fecha/hora del último envío en un archivo ignorado por Git, o usar `update_id` de Telegram.
  - Criterio de hecho: dos ejecuciones seguidas no duplican noticias en Telegram.

- [ ] **Dar más protagonismo a IEEE Spectrum**
  - Requisito original: IEEE Spectrum como fuente principal.
  - Hoy los tres feeds pesan igual y suelen ganar Ars Technica / The Verge.
  - Opciones: reservar N plazas para IEEE, o agrupar el resumen por fuente con cabeceras.
  - Criterio de hecho: si IEEE publica, aparece en el resumen con peso visible.

- [ ] **Añadir un comando de prueba de envío**
  - Por ejemplo `--send-test`, que envíe un texto fijo sin leer feeds.
  - Criterio de hecho: comprobar token + chat ID en menos de 10 segundos.

- [ ] **Pulir el README antes de publicarlo**
  - Añadir la sección de problemas habituales que ya vimos al sacar el chat ID.
  - Criterio de hecho: una persona nueva configura el bot sin preguntar nada.

---

## Checklist de publicación

- [ ] `git status --short` y comprobar que `.env` **no** aparece (sí debe aparecer `.env.example`).
- [ ] Crear un repositorio vacío en GitHub.
- [ ] `git branch -M main` → `git remote add origin ...` → `git add .` → `git commit` → `git push -u origin main`.
- [ ] Crear los Secrets `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` en **Settings → Secrets and variables → Actions**.
- [ ] *Actions → Daily tech news → Run workflow* y confirmar que llega el mensaje.

---

## Justo después de publicar

- [ ] **Notificador de correo**
  - Crear `tech_news_daily/notifiers/email.py` con una clase `EmailNotifier` que implemente `send(mensaje: OutgoingMessage)`.
  - Registrarla en `notifiers/__init__.py`.
  - Activar con `NOTIFIERS=telegram,email`.
  - Criterio de hecho: mismo resumen por ambos canales sin tocar `fetcher`, `select` ni `formatter`.

- [ ] **Comprobar los feeds en CI una vez por semana**
  - Un workflow dominical que solo ejecute `--dry-run`.
  - Criterio de hecho: detectar un feed caído antes de que falle el envío diario.

- [ ] **Añadir `LICENSE` y badge de estado en el README**

- [ ] **Dependabot para renovar los pins** de `requirements.txt` y `requirements-dev.txt`

---

## Ideas para más adelante

- [ ] Filtrado por palabras clave o temas: IA, robótica, seguridad, hardware…
- [ ] Dedup por título normalizado, además de por enlace.
- [ ] Resumen agrupado por fuente: `## IEEE Spectrum`, `## Ars Technica`, `## The Verge`.
- [ ] Opciones de CLI para depurar: `--date`, `--feeds`, `--max-items`.
- [ ] Guardar cada resumen como *artifact* del workflow para consultarlo después.
- [ ] Más fuentes: Hacker News, GitHub Trending, blogs concretos.
- [ ] Un panel web mínimo para ver resúmenes anteriores (solo si algún día hace falta).

- [ ] **Descargar y subir la foto a Telegram en vez de pasarle la URL**
  - Motivo detectado: The Verge bloquea el descargador de Telegram (`failed to get HTTP URL
    content`), así que hoy esa noticia se envía solo como texto de respaldo.
  - Descargar la imagen con `urllib` y un `User-Agent` de navegador (con límite de bytes),
    comprobar por cabecera/`Content-Type` que es JPEG/PNG/WebP y enviarla con `sendPhoto`
    como `InputFile` (multipart/form-data).
  - El caption sigue con límite de 1024 caracteres y se mantiene el respaldo a `sendMessage`
    si la subida falla.
  - Criterio de hecho: una noticia de The Verge llega con foto; si no hay imagen usable,
    sigue llegando el texto y el enlace.

---

## Ya hecho

- [x] Proyecto creado en `C:\Users\JAVI\PROYECTOS\tech-news-daily` y README con la ruta correcta.
- [x] Syncthing y su espejo eliminados, conservando solo los proyectos reales.
- [x] TDD completado: 69 tests en verde.
- [x] Instalación limpia verificada en Python 3.13 con dependencias fijadas.
- [x] `--dry-run` real con los tres feeds funcionando.
- [x] Token de Telegram y chat ID obtenidos (faltan solo los Secrets de GitHub).
- [x] Resumen limpio extraído del RSS, con el enlace siempre conservado.
- [x] Máximo 5 noticias por día, configurable con `MAX_ITEMS`.
- [x] Máximo 1 foto al día mediante `sendPhoto`, con caption ≤ 1024 caracteres.
- [x] Contrato de notificador migrado a `OutgoingMessage` (prepara el notificador de correo).
- [x] Revisión final atendida: 66 tests en verde, texto Unicode intacto en Telegram,
      CP1252 solo en la consola, feeds con límite de tamaño y sin destinos privados.
- [x] Si Telegram no puede descargar la foto, se envía el texto como respaldo.
