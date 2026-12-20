# Multijugador (@multi.jugador) — bot de posteos

Cuenta de Instagram de noticias gamer ("noticias para gamers por accidente"). Idioma: español rioplatense neutro.
**Nada se publica sin el OK explícito del dueño en la sesión.** No usar API de Anthropic ni claves de IA en el repo: la redacción la hace Claude en la sesión.

## Cómo funciona
1. `inbox.yml` (cron diario) corre `scripts/inbox.mjs`: junta RSS y deja candidatas en `inbox/AAAA-MM-DD.md`.
2. Cuando el dueño pide revisar: leer la última `inbox/`, proponer **1 posteo** (el más interesante) con copy listo y la imagen.
3. Guardar el borrador en `queue/AAAA-MM-DD-slug.json` con `"approved": false` y mostrárselo al dueño.
4. **Solo si el dueño da el OK en el chat**: poner `"approved": true`, commit y push a `main`.
5. `publish.yml` se dispara con el push, publica 1 aprobado por corrida y mueve el registro a `published/`.

Formato de `queue/*.json`:
```json
{ "caption": "texto + hashtags", "image": "media/AAAA-MM-DD-slug.jpg", "approved": false }
```
- Imagen de la card: `python scripts/card.py <url de la nota o imagen> media/AAAA-MM-DD-slug.jpg [verde|azul]` (Pillow, solo local) mete la foto de la noticia en la ventana del fondo de marca y exporta 1080x1080. Usa el `og:image` de la nota; verificar que sea nítida y que no sea un logo.
- **Reel** (video vertical, 12–20 s): `python scripts/reel.py spec.json media/AAAA-MM-DD-slug.mp4` (ffmpeg + Pillow, solo local; tarda ~30 s; el formato de `spec.json` está en el docstring de `scripts/reel.py`). Sucesión de pantallas animadas: foto con zoom hacia un punto (`focus`, `zoom`) + titular grande (máx. ~8 palabras, una idea por pantalla, `*palabra*` la resalta) + logo; última pantalla de cierre con invitación a compartir. Estructura: 1) gancho, 2–4) datos, 5) "nuestra lectura"/cierre. Necesita varias imágenes **distintas** por noticia (si se repite la misma, cambiar el `focus`). Música chiptune original generada por código (`scripts/music.py`, sin derechos de autor); la voz del dueño se suma con `"audio"` en el spec. Revisar siempre cuadros del mp4 (ffmpeg `-ss`) antes de mostrarlo. En el JSON de la cola va `"video": "media/x.mp4"` en lugar de `"image"`; mp4 H.264 ≤ ~10 MB. Tipografía: Bahnschrift condensada (parecida al "NOTICIAS" de marca; el logo parece Montserrat ExtraBold).
- La imagen tiene que ser **JPEG** y estar commiteada en `media/` (el repo debe ser público para que Instagram la lea desde raw.githubusercontent.com) o ser una URL https pública.
- Probar sin publicar: `DRY_RUN=1 node --env-file=.env scripts/publish.mjs`.
- Frecuencia objetivo: 1 por día. No encolar más de 1 aprobado a la vez.

## Voz (sacada de los posteos de referencia)
- Arranca con un título en MAYÚSCULAS o un gancho coloquial ("GoGo…si Power Rangers en Fortnite!").
- Después el dato con fecha y contexto, en párrafos cortos separados por línea en blanco. Sin emojis. Tercera persona.
- Una lectura propia de la noticia ("no deja claro quién tendrá los derechos").
- Cierre con expectativa ("Esperamos que se aclare… mientras tanto, a esperar").
- 120–200 palabras.
- Citar la fuente **al menos una vez dentro del texto**, de preferencia en el primer párrafo, como recurso periodístico y variando la fórmula: "Según informó Nintenderos…", "según el medio especializado…", "según la propia Nintendo…". No hace falta repetirla en cada párrafo (queda exagerado). Si es rumor o filtración, decirlo y atribuirlo. Lo que es opinión propia, marcarlo ("nuestra lectura"). Sin URL: no se puede tocar en Instagram.
- Hashtags en una sola línea al final: 6–7. Juego/franquicia + empresa + genéricos (`#gamers #noticias #juegos`). Sin duplicar variantes (`#gamer`/`#gamers`).
- Nunca usar el país de origen, la nacionalidad o la etnia de nadie (personas, estudios, organizadores) como argumento de credibilidad ni como dato de color: es un prejuicio y puede leerse como xenofobia. A un medio, premio o estudio se lo juzga por quién lo organiza, su trayectoria y quién lo respalda.
- Analizar antes de redactar: no repetir la nota. Preguntarse qué tan importante es de verdad, qué contexto falta (otras fuentes, otros premios o fechas), si el título de la fuente es clickbait y cuál es el ángulo propio para el público argentino.
- Contrastar siempre con al menos una segunda fuente independiente antes de proponer el posteo, y buscar si existe un hecho mayor que cambie el sentido de la noticia (ej.: un premio menor no se cuenta sin decir qué pasó en el premio principal). Si la fuente única es dudosa, decirlo o no publicar. Si se publicó algo que resultó engañoso, avisar al dueño de inmediato.
- Nunca inventar datos: todo sale de la fuente linkeada en la candidata. Si hay rumor, decirlo como rumor.

## Secrets (GitHub) y local
- `IG_TOKEN` (token de usuario del sistema, no caduca; revocable en Meta Business → Usuarios del sistema → multijugador-bot) e `IG_USER_ID` (17841447728803092).
- Local: `.env` (ignorado por git). Nunca imprimir ni commitear el token.
- Meta app: "Multijugador Bot" (ID 2706574749777689), portfolio Multijugador.

## Uso rápido (desde cualquier computadora)
`git clone https://github.com/cubo1991/multijugador-bot`, abrir Claude Code en la carpeta y escribir `/posteo`. No hace falta `.env`: la publicación corre en GitHub Actions con los secrets. Para el push hace falta `gh auth login` (o credenciales de git) con permiso sobre el repo.

## Marca
Logos y fondos de feed en el Drive compartido "Multijugador" → carpeta "Marca" (Marca AZUL/VERDE, Fondo Noticias Feed Azul/Verde). Colores: azul oscuro y verde agua, patrón gamer.

## Pendiente
- Reels: soportados (`video` en el JSON), pero **sin probar contra la API real** hasta el primer reel aprobado. Mejoras: texto en pantalla, música libre de derechos, varias imágenes.
- Carruseles: falta `media_type=CAROUSEL` con contenedores hijos en `publish.mjs`.
- Plan de comunicación y tendencias del sector gaming (lo pidió el dueño; se hace después de la plantilla).
- Fuera de alcance por ahora: respuestas a comentarios.
