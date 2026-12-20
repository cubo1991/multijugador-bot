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
- La imagen tiene que ser **JPEG** y estar commiteada en `media/` (el repo debe ser público para que Instagram la lea desde raw.githubusercontent.com) o ser una URL https pública.
- Probar sin publicar: `DRY_RUN=1 node --env-file=.env scripts/publish.mjs`.
- Frecuencia objetivo: 1 por día. No encolar más de 1 aprobado a la vez.

## Voz (sacada de los posteos de referencia)
- Arranca con un título en MAYÚSCULAS o un gancho coloquial ("GoGo…si Power Rangers en Fortnite!").
- Después el dato con fecha y contexto, en párrafos cortos separados por línea en blanco. Sin emojis. Tercera persona.
- Una lectura propia de la noticia ("no deja claro quién tendrá los derechos").
- Cierre con expectativa ("Esperamos que se aclare… mientras tanto, a esperar").
- 120–200 palabras.
- Hashtags en una sola línea al final: 6–7. Juego/franquicia + empresa + genéricos (`#gamers #noticias #juegos`). Sin duplicar variantes (`#gamer`/`#gamers`).
- Nunca inventar datos: todo sale de la fuente linkeada en la candidata. Si hay rumor, decirlo como rumor.

## Secrets (GitHub) y local
- `IG_TOKEN` (token de usuario del sistema, no caduca; revocable en Meta Business → Usuarios del sistema → multijugador-bot) e `IG_USER_ID` (17841447728803092).
- Local: `.env` (ignorado por git). Nunca imprimir ni commitear el token.
- Meta app: "Multijugador Bot" (ID 2706574749777689), portfolio Multijugador.

## Pendiente
- Plantilla de imagen de marca (logo + título) para las cards.
- Respuestas a comentarios (hoy casi no hay; se haría en sesión, igual que los posteos).
- Plan de comunicación / tendencias (lo pidió el dueño para después).
