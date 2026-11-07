#!/usr/bin/env python3
"""Desenha os navios e gera os efeitos sonoros (tudo original, sem licença de terceiros)."""
import os, sys, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else '../assets'
os.makedirs(os.path.join(OUT, 'navios'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'sfx'), exist_ok=True)

def galley(sail, stripe, hull=(92, 58, 34), deck=(140, 96, 58), flag=None, s=8):
    W, H = 64 * s, 52 * s
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S = lambda pts: [(x * s, y * s) for x, y in pts]
    # remos
    for i in range(7):
        x = 14 + i * 5.6
        d.line(S([(x, 40), (x - 4, 49)]), fill=(70, 44, 26, 255), width=int(1.3 * s))
    # casco
    d.polygon(S([(3, 33), (61, 33), (57, 42), (50, 45), (12, 45), (6, 41)]), fill=hull + (255,))
    d.polygon(S([(3, 33), (61, 33), (60, 36), (4, 36)]), fill=deck + (255,))
    d.polygon(S([(58, 33), (63, 27), (64, 28), (61, 34)]), fill=hull + (255,))   # proa
    d.polygon(S([(4, 33), (1, 26), (3, 25), (7, 33)]), fill=hull + (255,))      # popa
    # mastro e vela
    d.line(S([(32, 6), (32, 34)]), fill=(70, 44, 26, 255), width=int(1.6 * s))
    d.line(S([(20, 9), (44, 9)]), fill=(70, 44, 26, 255), width=int(1.4 * s))
    d.polygon(S([(20.5, 9.5), (43.5, 9.5), (45, 27), (19, 27)]), fill=sail + (255,))
    if stripe:
        d.polygon(S([(28, 9.5), (36, 9.5), (36.6, 27), (27.4, 27)]), fill=stripe + (255,))
    if flag:
        d.polygon(S([(32, 3), (39, 4.5), (32, 6.5)]), fill=flag + (255,))
    # contorno escuro
    a = im.getchannel('A')
    edge = a.filter(ImageFilter.MaxFilter(int(1.6 * s) | 1))
    out = Image.new('RGBA', (W, H), (52, 36, 24, 0))
    out.putalpha(edge)
    out.alpha_composite(im)
    return out.resize((W // s * 3, H // s * 3), Image.LANCZOS)  # 192x156

galley((238, 228, 204), (176, 52, 43), flag=(176, 52, 43)).save(os.path.join(OUT, 'navios', 'romano.png'))
galley((58, 54, 52), None, hull=(60, 44, 34), deck=(88, 66, 48), flag=(20, 20, 20)).save(os.path.join(OUT, 'navios', 'pirata.png'))
galley((226, 200, 140), (140, 110, 60), flag=None).save(os.path.join(OUT, 'navios', 'cargueiro.png'))

# ---------------- efeitos sonoros ----------------
SR = 48000
def save(name, x, gain=0.8):
    x = np.asarray(x, np.float64)
    x = x / (np.max(np.abs(x)) + 1e-9) * gain
    st = np.stack([x, x], 1)
    with wave.open(os.path.join(OUT, 'sfx', name + '.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())

rng = np.random.default_rng(3)
def env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)

def lowpass(x, k):
    ker = np.ones(k) / k
    return np.convolve(x, ker, mode='same')

# pop: bolha curta com queda de tom
n = int(0.12 * SR); t = np.arange(n) / SR
f = 900 * np.exp(-t * 22) + 260
pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)
save('pop', pop, 0.7)
# whoosh: ruído filtrado com envelope em sino
n = int(0.55 * SR); t = np.arange(n) / SR
nz = rng.standard_normal(n)
w1 = lowpass(nz, 18) - lowpass(nz, 90)
shape = np.sin(np.pi * t / t[-1]) ** 2
save('whoosh', w1 * shape, 0.55)
# papel/faixa: ruído rápido granulado
n = int(0.32 * SR); t = np.arange(n) / SR
nz = rng.standard_normal(n) * (rng.random(n) > 0.6)
save('faixa', (nz - lowpass(nz, 6)) * np.sin(np.pi * t / t[-1]) ** 1.5, 0.45)
# tique para contadores
n = int(0.035 * SR); t = np.arange(n) / SR
save('tique', np.sin(2 * np.pi * 2400 * t) * env(n, 0.0005, 0.006), 0.35)
# impacto grave para números grandes
n = int(0.7 * SR); t = np.arange(n) / SR
boom = np.sin(2 * np.pi * (55 + 40 * np.exp(-t * 9)) * t) * env(n, 0.003, 0.22) + lowpass(rng.standard_normal(n), 40) * env(n, 0.001, 0.05) * 0.6
save('impacto', boom, 0.8)
# sino suave (conclusão)
n = int(1.4 * SR); t = np.arange(n) / SR
bell = sum(np.sin(2 * np.pi * f0 * t) * a for f0, a in [(660, 1), (990, .5), (1320, .3), (1650, .15)]) * env(n, 0.002, 0.45)
save('sino', bell, 0.45)
# ondas do mar (fundo opcional, 6 s em loop)
n = int(6 * SR); t = np.arange(n) / SR
nz = lowpass(rng.standard_normal(n), 60)
swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / 3.0) ** 2
fade = np.minimum(1, np.minimum(t, t[-1] - t) / 0.5)
save('mar', nz * swell * fade, 0.25)
print('ok')
