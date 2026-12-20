"""Música original estilo chiptune generada por código (sin librerías ni derechos de autor).

synth(salida.wav, duración_en_segundos, hits=[segundos de cada corte de pantalla]) -> escribe un wav estéreo 44.1 kHz.
Am - F - C - G a 124 BPM: arpegio de onda pulso, bajo, bombo, caja y hi-hat, más un "blip" en cada corte.
"""
import math, random, wave
from array import array

SR = 44100


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def tone(freq, length, duty=0.5, decay=6.0, vol=1.0):
    out, ph, inc = [], 0.0, freq / SR
    for k in range(int(length * SR)):
        ph = (ph + inc) % 1
        out.append((1.0 if ph < duty else -1.0) * math.exp(-decay * k / SR) * vol * min(1, k / 90))
    return out


def kick():
    out, ph = [], 0.0
    for k in range(int(0.2 * SR)):
        t = k / SR
        ph += (45 + 120 * math.exp(-t * 30)) / SR
        out.append(math.sin(2 * math.pi * ph) * math.exp(-t * 15))
    return out


def noise(rnd, length, decay, tone_hz=0, hat=False):
    out, prev = [], 0.0
    for k in range(int(length * SR)):
        t = k / SR
        n = rnd.uniform(-1, 1)
        v = (n - prev) * 0.5 if hat else n  # el hi-hat es ruido filtrado hacia agudos
        prev = n
        if tone_hz:
            v = v * 0.7 + math.sin(2 * math.pi * tone_hz * t) * 0.5
        out.append(v * math.exp(-decay * t))
    return out


def blip(f0, f1, length=0.09):
    out, ph = [], 0.0
    n = int(length * SR)
    for k in range(n):
        ph = (ph + (f0 + (f1 - f0) * k / n) / SR) % 1
        out.append((1.0 if ph < 0.5 else -1.0) * (1 - k / n) * min(1, k / 60))
    return out


def synth(path, dur, hits=(), bpm=124, seed=3):
    rnd = random.Random(seed)
    N = int(dur * SR)
    buf = [0.0] * N

    def add(t, samples, gain):
        i0 = int(t * SR)
        for k, v in enumerate(samples):
            if i0 + k >= N:
                break
            buf[i0 + k] += v * gain

    beat = 60 / bpm
    step = beat / 4
    roots = [45, 41, 48, 43]
    chords = [[57, 60, 64], [53, 57, 60], [60, 64, 67], [55, 59, 62]]
    K, S, Hh = kick(), noise(rnd, 0.14, 25, 190), noise(rnd, 0.04, 90, hat=True)
    s = 0
    while s * step < dur:
        t = s * step
        bar = int(t / (4 * beat)) % 4
        arp = chords[bar][[0, 1, 2, 1][s % 4]] + 12
        add(t, tone(midi(arp), step * 1.6, 0.25, 12), 0.15)
        if s % 2 == 0:
            add(t, tone(midi(roots[bar] + (12 if s % 8 == 6 else 0)), step * 1.8, 0.5, 5), 0.26)
        if s % 4 == 0:
            add(t, K, 0.55)
        if s % 8 == 4:
            add(t, S, 0.2)
        if s % 4 == 2:
            add(t, Hh, 0.1)
        s += 1
    for h in hits:
        add(h, blip(500, 1100), 0.22)
    out = array("h")
    fade = int(0.7 * SR)
    for i, v in enumerate(buf):
        v = math.tanh(v * 1.3) * 0.85 * (min(1, (N - i) / fade))
        x = int(v * 32767)
        out.extend((x, x))
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(out.tobytes())
