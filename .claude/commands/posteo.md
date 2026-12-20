---
description: Propone el posteo del día de @multi.jugador y lo publica solo si el dueño da el OK
---
Seguí el flujo de CLAUDE.md para armar el posteo de hoy:

1. `git pull`. Leé la última `inbox/*.md` y lo que ya hay en `published/` y `queue/` para no repetir temas.
2. Elegí **una** noticia (la más interesante para gamers argentinos). Abrí la fuente y verificá los datos; no inventes nada.
3. Redactá el copy con la voz de CLAUDE.md y armá la imagen con `python scripts/card.py <url de la nota o imagen> media/AAAA-MM-DD-slug.jpg [verde|azul]` (alterná los fondos entre posteos; si falta Pillow: `pip install pillow`). Mirá el JPEG resultante antes de mostrarlo. Si te pido reel: armá un `spec.json` (ver docstring de `scripts/reel.py`), corré `python scripts/reel.py spec.json media/AAAA-MM-DD-slug.mp4` y poné `"video"` en el JSON; extraé fotogramas con ffmpeg para revisarlo.
4. Guardá el borrador en `queue/AAAA-MM-DD-slug.json` con `"approved": false` y mostrámelo completo (copy + imagen).
5. **Esperá mi OK en el chat.** Sin OK explícito no pongas `approved: true` ni hagas push.
6. Con el OK: `approved: true`, commit, push a `main`, y confirmá con `gh run watch` que se publicó.

$ARGUMENTS
