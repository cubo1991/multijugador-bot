"""Arma un reel vertical 1080x1920 (mp4) con una sucesión de pantallas animadas: foto + texto + logo + música.

Uso (ffmpeg + Pillow, solo local, desde la raíz del repo): python scripts/reel.py <spec.json> <salida.mp4>

spec.json:
{ "variant": "azul" | "verde",       # azul = fondo azul oscuro y texto verde agua; verde = al revés
  "slides": [
    { "image": "ruta|url de imagen|url de nota", "text": "*GTA 6* se quedó sin el premio",
      "secs": 2.6, "focus": [0.5, 0.3], "zoom": 1.15 },
    { "text": "¿Lo esperabas? *Mandáselo* a un amigo", "secs": 3.4 } ],   # sin "image" = cierre con logo grande
  "music": true,                      # música chiptune original (por defecto sí)
  "audio": "media/voz.m4a" }          # opcional: narración propia; reemplaza a la música

- *palabra* resalta (bloque de color) las palabras entre asteriscos. Texto corto: ~8 palabras por pantalla.
- focus = hacia dónde se acerca el zoom (x, y entre 0 y 1); zoom = escala final (1.0 a 1.4).
Zona segura: Instagram tapa ~250 px arriba y ~340 px abajo; el contenido queda entre y=260 y y=1580.
"""
import json, math, os, random, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
from card import load  # mismo directorio: acepta archivo, URL de imagen o URL de nota (og:image)
import music

W, H, FPS = 1080, 1920, 30
BG = {"verde": ((0, 255, 176), (0, 10, 100), "AZUL"), "azul": ((0, 10, 100), (0, 255, 176), "VERDE")}  # fondo, acento, logo
PX, PY, PW, PH = 80, 440, 920, 760           # ventana de la foto
TX0, TX1, TY0, TY1 = 80, 1000, 1250, 1570    # caja del texto
FONTS = ["C:/Windows/Fonts/bahnschrift.ttf"]  # sans condensada (variable); en otra PC sumar la ruta


def clamp(p):
    return max(0.0, min(1.0, p))


def ease(p):  # arranque rápido, frenada suave
    return 1 - (1 - clamp(p)) ** 3


def back(p):  # pasa de largo y vuelve (rebote)
    p = clamp(p) - 1
    return 1 + 2.70158 * p ** 3 + 1.70158 * p ** 2


def font(size):
    for p in FONTS:
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            f.set_variation_by_axes([700, 75])  # peso 700, ancho condensado
            return f
    sys.exit("no encuentro la tipografía: agregá su ruta a FONTS en scripts/reel.py")


def pattern(variant):
    """Capa de figuras 'memphis' (cruces, círculos, rombos, zigzags) en el color de acento, translúcidas."""
    _, fg, _ = BG[variant]
    pw, ph = W + 240, H + 240
    lay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d, r, col = ImageDraw.Draw(lay), random.Random(7), fg + (55,)
    for gx in range(5):
        for gy in range(9):
            x, y = (gx + 0.5) * pw / 5 + r.uniform(-60, 60), (gy + 0.5) * ph / 9 + r.uniform(-50, 50)
            k, s = r.choice("pcdtzo"), r.uniform(22, 34)
            if k == "p":
                d.line([(x - s, y), (x + s, y)], fill=col, width=9); d.line([(x, y - s), (x, y + s)], fill=col, width=9)
            elif k == "c":
                d.ellipse([x - s, y - s, x + s, y + s], outline=col, width=7)
            elif k == "d":
                d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], outline=col, width=7)
            elif k == "t":
                d.polygon([(x - s, y + s), (x + s, y + s), (x, y - s)], outline=col, width=7)
            elif k == "z":
                d.line([(x - s * 1.6, y + s / 2), (x - s * .5, y - s / 2), (x + s * .5, y + s / 2), (x + s * 1.6, y - s / 2)], fill=col, width=7)
            else:
                for i in range(5):
                    d.ellipse([x - s * 1.4 + i * s * .7 - 5, y - 5, x - s * 1.4 + i * s * .7 + 5, y + 5], fill=col)
    return lay


def parse(text):
    """'*GTA 6* ganó' -> [('GTA', True), ('6', True), ('GANÓ', False)]"""
    words, hl = [], False
    for seg in re.split(r"(\*)", text.upper()):
        if seg == "*":
            hl = not hl
        else:
            words += [(w, hl) for w in seg.split()]
    return words


def layout_text(slide, variant, top, bottom):
    """Devuelve [(imagen RGBA de la línea, y)] con el texto más grande que entre en la caja."""
    bg, fg, _ = BG[variant]
    words = parse(slide["text"])
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for size in range(150, 40, -4):
        f = font(size)
        space, pad = size * 0.25, size * 0.12
        lines, cur = [], []
        for w in words:
            trial = cur + [w]
            width = sum(probe.textlength(x, font=f) for x, _ in trial) + space * (len(trial) - 1) + 2 * pad
            if width <= TX1 - TX0 or not cur:
                cur = trial
            else:
                lines.append(cur); cur = [w]
        lines.append(cur)
        lh = round(size * 1.2)
        widths = [sum(probe.textlength(x, font=f) for x, _ in l) + space * (len(l) - 1) + 2 * pad for l in lines]
        if len(lines) * lh <= bottom - top and max(widths) <= TX1 - TX0:
            break
    out = []
    y = top + (bottom - top - len(lines) * lh) // 2
    head = round(size * 0.3)  # margen arriba para las tildes
    ct, cb = ImageDraw.Draw(Image.new("RGB", (10, 10))).textbbox((0, 0), "H", font=f)[1::2]  # alto de las mayúsculas
    pv = round(size * 0.13)
    for l, wd in zip(lines, widths):
        im = Image.new("RGBA", (TX1 - TX0, lh + head), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = (TX1 - TX0 - wd) / 2 + pad
        rt = min([head + ct - pv] + [head + d.textbbox((0, 0), w, font=f)[1] - pv for w, hl in l if hl])  # el bloque cubre las tildes
        for w, hl in l:
            tw = d.textlength(w, font=f)
            if hl:
                d.rectangle([x - pad, rt, x + tw + pad, head + cb + pv], fill=fg)
            d.text((x, head), w, font=f, fill=bg if hl else fg)
            x += tw + space
        out.append((im, y - head))
        y += lh
    return out


def render_slide(slide, variant, pat, solid, logo_small, logo_big, push, t0, t_total):
    """Genera los cuadros (PIL) de una pantalla; push(img) los manda a ffmpeg."""
    bg, fg, _ = BG[variant]
    secs = slide.get("secs", 2.6)
    big = "image" not in slide
    lines = layout_text(slide, variant, 900 if big else TY0, 1570 if big else TY1)
    if not big:
        fx, fy = slide.get("focus", (0.5, 0.5))
        ph2 = ImageOps.fit(load(slide["image"]).convert("RGB"), (PW * 2, PH * 2), Image.LANCZOS, centering=(fx, fy))
        z1 = slide.get("zoom", 1.12)
    for f in range(round(secs * FPS)):
        t, tg = f / FPS, t0 + f / FPS
        im = solid.copy()
        ox, oy = int(120 + 60 * math.sin(tg * 0.7)), int(120 + 60 * math.cos(tg * 0.5))
        crop = pat.crop((ox, oy, ox + W, oy + H))
        im.paste(crop, (0, 0), crop)
        if big:
            s = max(0.05, back(t / 0.5))
            lg = logo_big.resize((round(logo_big.width * s), round(logo_big.height * s)), Image.BILINEAR)
            im.paste(lg, ((W - lg.width) // 2, 330 + (logo_big.height - lg.height) // 2), lg)
        else:
            im.paste(logo_small, ((W - logo_small.width) // 2, 262), logo_small)
            y = PY + round((1 - ease(t / 0.35)) * 90)
            z = 1 + (z1 - 1) * (t / secs)
            cw, ch = PW * 2 / z, PH * 2 / z
            x0, y0 = (ph2.width - cw) / 2 + (fx - .5) * (ph2.width - cw), (ph2.height - ch) / 2 + (fy - .5) * (ph2.height - ch)
            ph = ph2.resize((PW, PH), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
            ImageDraw.Draw(im).rectangle([PX + 16, y + 16, PX + PW + 16, y + PH + 16], fill=fg)  # sombra dura de marca
            im.paste(ph, (PX, y))
        for i, (li, ly) in enumerate(lines):
            p = (t - 0.18 - i * 0.12) / 0.3
            if p <= 0:
                continue
            a = clamp(p)
            li2 = li.copy()
            li2.putalpha(li.getchannel("A").point(lambda v: int(v * a)))
            im.paste(li2, (TX0, ly + round((1 - ease(p)) * 50)), li2)
        push(im)


def main(spec_path, out):
    spec = json.load(open(spec_path, encoding="utf-8"))
    variant, slides = spec.get("variant", "azul"), spec["slides"]
    bg, fg, logo = BG[variant]
    total = sum(s.get("secs", 2.6) for s in slides)
    starts = [sum(s.get("secs", 2.6) for s in slides[:i]) for i in range(len(slides))]
    pat, solid = pattern(variant), Image.new("RGB", (W, H), bg)
    lg = Image.open(f"media/brand/Multijugador Marca {logo}.png").convert("RGBA")
    logo_small = lg.resize((230, round(lg.height * 230 / lg.width)), Image.LANCZOS)
    lg2 = Image.open(f"media/brand/Multijugador Marca+bajada {logo}.png").convert("RGBA")
    logo_big = lg2.resize((760, round(lg2.height * 760 / lg2.width)), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        if spec.get("audio"):
            audio = spec["audio"]
        elif spec.get("music", True):
            audio = os.path.join(tmp, "musica.wav")
            music.synth(audio, total, hits=starts)
        else:
            audio = None
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
        cmd += ["-i", audio] if audio else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]  # Instagram espera pista de audio
        cmd += ["-map", "0:v", "-map", "1:a", "-t", f"{total:.2f}", "-c:v", "libx264", "-crf", "21", "-preset", "medium",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        push = lambda im: proc.stdin.write(im.tobytes())
        for s, t0 in zip(slides, starts):
            render_slide(s, variant, pat, solid, logo_small, logo_big, push, t0, total)
        proc.stdin.close()
        if proc.wait():
            sys.exit("ffmpeg falló")
    print(f"ok {out} ({total:.1f} s)")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:3])
