"""Arma la card 1080x1080 de Multijugador: la imagen de la noticia va dentro de la ventana del fondo de marca.

Uso (necesita Pillow, solo local): python scripts/card.py <imagen|url de imagen|url de nota> <salida.jpg> [verde|azul]
- verde = fondo verde agua con ventana azul oscuro; azul = fondo azul oscuro con ventana verde agua.
- Si le pasás la URL de una nota, usa su og:image.
"""
import io, re, sys, urllib.request
from PIL import Image, ImageOps

SIZE = 1080
UA = {"User-Agent": "Mozilla/5.0 (multijugador-bot card)"}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)


def load(src):
    if not src.startswith("http"):
        return Image.open(src)
    r = fetch(src)
    data = r.read()
    if r.headers.get_content_type() == "text/html":  # nota -> og:image
        html = data.decode("utf-8", "replace")
        m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html) or \
            re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', html)
        if not m:
            sys.exit("la nota no tiene og:image")
        data = fetch(m.group(1).replace("&amp;", "&")).read()
    return Image.open(io.BytesIO(data))


def window(bg):
    """Caja (x0,y0,x1,y1) del bloque de color liso que ocupa el centro del fondo."""
    w, h = bg.size
    c = bg.getpixel((w // 2, h // 2))
    same = lambda p: sum(abs(a - b) for a, b in zip(p, c)) < 12
    x0 = x1 = w // 2
    y0 = y1 = h // 2
    while same(bg.getpixel((x0 - 1, h // 2))): x0 -= 1
    while same(bg.getpixel((x1 + 1, h // 2))): x1 += 1
    while same(bg.getpixel((w // 2, y0 - 1))): y0 -= 1
    while same(bg.getpixel((w // 2, y1 + 1))): y1 += 1
    return x0, y0, x1 + 1, y1 + 1


def main(src, out, variant="verde"):
    # el archivo "Feed_Verde" es el de ventana azul oscuro y "Feed_Azul" el de ventana verde agua
    bg = Image.open(f"media/brand/Fondo Noticias Feed_{variant.capitalize()}.png").convert("RGB")
    x0, y0, x1, y1 = window(bg)
    photo = ImageOps.fit(load(src).convert("RGB"), (x1 - x0, y1 - y0), Image.LANCZOS)
    bg.paste(photo, (x0, y0))
    bg.resize((SIZE, SIZE), Image.LANCZOS).save(out, "JPEG", quality=92, optimize=True)
    print("ok", out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
