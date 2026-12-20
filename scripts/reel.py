"""Arma un reel vertical 1080x1920 (mp4, ~8 s, sin sonido): fondo liso de marca, foto de la noticia con zoom lento y logo abajo.

Uso (necesita ffmpeg y Pillow, solo local): python scripts/reel.py <imagen|url de imagen|url de nota> <salida.mp4> [verde|azul]
verde = fondo verde agua + logo azul oscuro; azul = fondo azul oscuro + logo verde agua.
"""
import subprocess, sys, tempfile, os
from PIL import Image, ImageOps
from card import load  # mismo directorio: acepta archivo, URL de imagen o URL de nota (og:image)

BG = {"verde": ("0x00FFB0", "AZUL"), "azul": ("0x000A64", "VERDE")}  # (color de fondo, logo que contrasta)
PHOTO = 920  # lado del cuadro de la foto


def main(src, out, variant="verde", secs=8):
    color, logo = BG[variant]
    with tempfile.TemporaryDirectory() as tmp:
        photo = os.path.join(tmp, "photo.png")
        ImageOps.fit(load(src).convert("RGB"), (PHOTO * 2, PHOTO * 2), Image.LANCZOS).save(photo)  # 2x para que el zoom no pixele
        fc = (f"[0:v]zoompan=z='min(zoom+0.0007,1.10)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={secs * 30}:s={PHOTO}x{PHOTO}:fps=30[ph];"
              f"color=c={color}:s=1080x1920:r=30:d={secs}[bg];[bg][ph]overlay=80:430[a];"
              f"[1:v]scale=620:-1[lg];[a][lg]overlay=(W-w)/2:1480,format=yuv420p[v]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", photo,
                        "-loop", "1", "-t", str(secs), "-i", f"media/brand/Multijugador Marca {logo}.png",
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",  # Instagram espera pista de audio
                        "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-t", str(secs),
                        "-c:v", "libx264", "-crf", "23", "-preset", "medium", "-c:a", "aac", "-b:a", "96k",
                        "-shortest", "-movflags", "+faststart", out], check=True)
    print("ok", out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
