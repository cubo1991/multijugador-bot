"""Arma un reel vertical 1080x1920 (mp4) con una sucesión de pantallas: foto con zoom lento + texto grande + logo.

Uso (ffmpeg + Pillow, solo local, desde la raíz del repo): python scripts/reel.py <spec.json> <salida.mp4>

spec.json:
{ "variant": "azul" | "verde",            # azul = fondo azul oscuro y texto verde agua; verde = al revés
  "slides": [ { "image": "ruta|url de imagen|url de nota", "text": "TEXTO CORTO", "secs": 2.6 },
              { "text": "CIERRE / INVITACIÓN A COMPARTIR", "secs": 3 } ],   # sin "image" = pantalla de cierre con logo grande
  "audio": "media/voz.m4a" }              # opcional: narración; si no hay, pista silenciosa (Instagram espera audio)

Zona segura: Instagram tapa ~250 px arriba y ~340 px abajo; todo el contenido queda entre y=260 y y=1580.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
from card import load  # mismo directorio: acepta archivo, URL de imagen o URL de nota (og:image)

W, H, FPS = 1080, 1920, 30
BG = {"verde": ((0, 255, 176), (0, 10, 100), "AZUL"), "azul": ((0, 10, 100), (0, 255, 176), "VERDE")}  # fondo, texto, logo
PX, PY, PW, PH = 80, 440, 920, 760           # ventana de la foto
TX0, TX1, TY0, TY1 = 80, 1000, 1235, 1570    # caja del texto
FONTS = ["C:/Windows/Fonts/bahnschrift.ttf"]  # sans condensada (variable); en otra PC se puede sumar la ruta


def font(size):
    for p in FONTS:
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            f.set_variation_by_axes([700, 75])  # peso 700, ancho condensado
            return f
    sys.exit("no encuentro la tipografía: agregá su ruta a FONTS en scripts/reel.py")


def wrap(draw, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if draw.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur]


def frame(slide, variant, path):
    bg, fg, logo = BG[variant]
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    big = "image" not in slide
    lg = Image.open(f"media/brand/Multijugador Marca{'+bajada' if big else ''} {logo}.png").convert("RGBA")
    lw = 760 if big else 230
    lg = lg.resize((lw, round(lg.height * lw / lg.width)), Image.LANCZOS)
    im.paste(lg, ((W - lw) // 2, 330 if big else 262), lg)
    top, bottom = (900, 1570) if big else (TY0, TY1)
    for size in range(130, 40, -4):  # el texto más grande que entre en la caja
        f = font(size)
        lines = wrap(d, slide["text"].upper(), f, TX1 - TX0)
        lh = round(size * 1.08)
        if len(lines) * lh <= bottom - top and all(d.textlength(l, font=f) <= TX1 - TX0 for l in lines):
            break
    y = top + (bottom - top - len(lines) * lh) // 2
    for l in lines:
        d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=fg)
        y += lh
    im.save(path)


def main(spec_path, out):
    spec = json.load(open(spec_path, encoding="utf-8"))
    variant, slides = spec.get("variant", "azul"), spec["slides"]
    inputs, chains, tags, total, n = [], [], [], 0, 0  # n = cantidad de inputs de ffmpeg hasta ahora
    with tempfile.TemporaryDirectory() as tmp:
        for i, s in enumerate(slides):
            secs = s.get("secs", 2.6)
            total += secs
            fr = os.path.join(tmp, f"f{i}.png")
            frame(s, variant, fr)
            inputs += ["-loop", "1", "-t", str(secs), "-framerate", str(FPS), "-i", fr]
            fi, n = n, n + 1
            if "image" in s:
                ph = os.path.join(tmp, f"p{i}.png")
                ImageOps.fit(load(s["image"]).convert("RGB"), (PW * 2, PH * 2), Image.LANCZOS).save(ph)  # 2x: el zoom no pixela
                inputs += ["-i", ph]
                pi, n = n, n + 1
                chains.append(f"[{pi}:v]zoompan=z='min(zoom+0.0006,1.09)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={round(secs * FPS)}:s={PW}x{PH}:fps={FPS}[z{i}];"
                              f"[{fi}:v][z{i}]overlay={PX}:{PY}[s{i}];")
            else:
                chains.append(f"[{fi}:v]null[s{i}];")
            tags.append(f"[s{i}]")
        inputs += ["-i", spec["audio"]] if spec.get("audio") else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]  # Instagram espera pista de audio
        fc = "".join(chains) + "".join(tags) + f"concat=n={len(slides)}:v=1:a=0,format=yuv420p[v]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                        "-map", "[v]", "-map", f"{n}:a", "-t", f"{total:.2f}",
                        "-c:v", "libx264", "-crf", "22", "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
                        "-movflags", "+faststart", out], check=True)
    print(f"ok {out} ({total:.1f} s)")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:3])
