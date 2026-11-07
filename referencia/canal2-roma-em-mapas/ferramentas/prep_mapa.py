#!/usr/bin/env python3
"""Gera o mapa base ilustrado do Mediterrâneo e as camadas (território, zonas, máscara do mar)."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'assets')
os.makedirs(OUT, exist_ok=True)

# Projeção: equiretangular com escala de longitude cos(40°)
LON0, LON1 = -14.0, 46.0
LAT0, LAT1 = 0.0, 72.0          # LAT1 = topo
K = 84.6                         # px por grau de latitude no mapa base (3x o zoom 1)
CX = math.cos(math.radians(40))
W = int(round((LON1 - LON0) * CX * K))
H = int(round((LAT1 - LAT0) * K))
SS = 2                           # supersampling das máscaras

def proj(lon, lat, s=1.0):
    return ((lon - LON0) * CX * K * s, (LAT1 - lat) * K * s)

def rings(geom):
    t = geom['type']; c = geom['coordinates']
    if t == 'Polygon':
        yield c
    elif t == 'MultiPolygon':
        for p in c:
            yield p

def bbox_ok(ring):
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    return not (max(xs) < LON0 - 2 or min(xs) > LON1 + 2 or max(ys) < LAT0 - 2 or min(ys) > LAT1 + 2)

def draw_geoms(feats, s):
    m = Image.new('L', (W * s, H * s), 0)
    d = ImageDraw.Draw(m)
    for f in feats:
        g = f['geometry']
        if not g: continue
        for poly in rings(g):
            if not bbox_ok(poly[0]): continue
            d.polygon([proj(x, y, s) for x, y in poly[0]], fill=255)
            for hole in poly[1:]:
                d.polygon([proj(x, y, s) for x, y in hole], fill=0)
    return m

def fbm(w, h, seed, octaves=(4, 8, 16, 32, 64, 128, 256), weights=None):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32); tot = 0
    for i, cell in enumerate(octaves):
        gw, gh = max(2, w // cell + 2), max(2, h // cell + 2)
        g = (rng.random((gh, gw)) * 255).astype(np.uint8)
        up = np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), np.float32) / 255.0
        wt = (weights[i] if weights else 1.0 / (1 + i * 0.6))
        acc += up * wt; tot += wt
    acc /= tot
    return (acc - acc.mean()) / (acc.std() + 1e-6)

print('mapa base', W, 'x', H)
land_geo = json.load(open(os.path.join(HERE, 'dl', 'ne_10m_land.geojson')))
land_ss = draw_geoms(land_geo['features'], SS)
land = land_ss.resize((W, H), Image.LANCZOS)
lakes_geo = json.load(open(os.path.join(HERE, 'dl', 'ne_10m_lakes.geojson')))
lakes = draw_geoms([f for f in lakes_geo['features'] if (f['properties'].get('scalerank') or 9) <= 4], SS).resize((W, H), Image.LANCZOS)
land = ImageChops.subtract(land, lakes)
landa = np.asarray(land, np.float32) / 255.0

# Cores
PAPEL = np.array([222, 208, 172], np.float32)
PAPEL_ESC = np.array([196, 178, 136], np.float32)
MAR = np.array([64, 96, 108], np.float32)
MAR_RASO = np.array([96, 132, 140], np.float32)
TINTA = np.array([62, 48, 36], np.float32)

n1 = fbm(W // 2, H // 2, 1)
n1 = np.asarray(Image.fromarray(((n1 * 40 + 128).clip(0, 255)).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255.0 - 0.5
fine = (np.random.default_rng(7).random((H, W)).astype(np.float32) - 0.5)
fine = np.asarray(Image.fromarray(((fine * 255) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0 - 0.5

# distância à costa (aprox. por desfoque)
blur_l = np.asarray(land.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255.0
blur_l2 = np.asarray(land.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255.0

# Terra: papel com manchas e borda interna mais escura
t_land = PAPEL[None, None, :] + (n1[..., None] * 38) + fine[..., None] * 14
inner = np.clip((1 - blur_l) * 2.2, 0, 1)  # perto da costa, dentro da terra
t_land = t_land * (1 - inner[..., None] * 0.18) + PAPEL_ESC[None, None, :] * (inner[..., None] * 0.18)

# Mar: azul acinzentado, mais claro perto da costa, com textura leve
shallow = np.clip(blur_l2 * 2.4, 0, 1) ** 1.4
t_sea = MAR[None, None, :] * (1 - shallow[..., None] * 0.55) + MAR_RASO[None, None, :] * (shallow[..., None] * 0.55)
t_sea = t_sea + n1[..., None] * 16 + fine[..., None] * 8
# linhas de onda bem sutis ao redor da costa
ring = np.clip(1 - np.abs(blur_l - 0.12) * 18, 0, 1) * (1 - landa)
t_sea = t_sea + ring[..., None] * 18

img = t_sea * (1 - landa[..., None]) + t_land * landa[..., None]

# Contorno da costa (tinta)
edge = land.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.9))
edgea = np.clip(np.asarray(edge, np.float32) / 255.0 * 1.6, 0, 1)
img = img * (1 - edgea[..., None] * 0.85) + TINTA[None, None, :] * (edgea[..., None] * 0.85)

base = Image.fromarray(img.clip(0, 255).astype(np.uint8), 'RGB')
base.save(os.path.join(OUT, 'mapa_base.jpg'), quality=90)
land.resize((W // 4, H // 4), Image.BILINEAR).save(os.path.join(OUT, 'terra_mask_q.png'))
print('base ok')

# ---------- Mediterrâneo (máscara do mar usado pelas zonas e frotas) ----------
Q = 4  # resolução 1/4
wq, hq = W // Q, H // Q
lonq = LON0 + (np.arange(wq) + 0.5) * Q / (CX * K)
latq = LAT1 - (np.arange(hq) + 0.5) * Q / K
LON, LAT = np.meshgrid(lonq, latq)
landq = np.asarray(land.resize((wq, hq), Image.BILINEAR), np.float32) / 255.0
med = (landq < 0.5) & (LON > -5.6) & (LAT < 46.2) & (LAT > 29.5) & (LON < 37)
med &= ~((LAT > 43.2) & (LON < 3.0))            # Golfo da Biscaia
med &= ~((LON > 26.3) & (LAT > 40.25))          # Mármara e Mar Negro
Image.fromarray((med * 255).astype(np.uint8)).save(os.path.join(OUT, 'mediterraneo_q.png'))

# ---------- 13 zonas de Pompeu (Voronoi dentro do Mediterrâneo) ----------
seeds = [(-2.5, 36.2), (2.5, 39.2), (5.5, 42.4), (8.0, 39.6), (11.0, 41.8), (13.0, 39.2), (11.5, 36.0),
         (16.0, 42.6), (17.5, 37.8), (21.0, 35.8), (25.0, 38.8), (25.0, 34.0), (32.0, 34.9)]
best = None; lab = np.zeros(LON.shape, np.int32)
for i, (lo, la) in enumerate(seeds):
    d = ((LON - lo) * CX) ** 2 + (LAT - la) ** 2
    if best is None:
        best = d; lab[:] = i
    else:
        m = d < best; best[m] = d[m]; lab[m] = i
lab = np.where(med, lab + 1, 0).astype(np.uint8)
Image.fromarray(lab).save(os.path.join(OUT, 'zonas_q.png'))  # 0 = fora, 1..13 = zona

# ---------- Território romano em 67 a.C. ----------
hb = json.load(open(os.path.join(HERE, 'hb', 'geojson', 'world_bc100.geojson')))
rom = [f for f in hb['features'] if f['properties'].get('NAME') == 'Roman Republic']
extra = [  # províncias que Roma ganhou entre 100 e 67 a.C. (aproximadas)
    {'geometry': {'type': 'Polygon', 'coordinates': [[(28.9, 40.25), (30.2, 39.95), (31.4, 40.15), (32.4, 40.6), (32.7, 41.2), (32.7, 42.2), (28.9, 42.2), (28.9, 40.25)]]}},  # Bitínia (74 a.C.)
    {'geometry': {'type': 'Polygon', 'coordinates': [[(19.9, 30.35), (20.6, 30.05), (21.6, 30.25), (22.6, 30.55), (23.6, 31.0), (24.5, 31.35), (25.1, 31.55), (25.1, 33.2), (19.9, 33.2), (19.9, 30.35)]]}},  # Cirenaica (74 a.C.)
]
rm = draw_geoms(rom + extra, SS).resize((W, H), Image.LANCZOS)
rm = ImageChops.multiply(rm, land)
rma = np.asarray(rm, np.float32) / 255.0
VERM = np.array([176, 52, 43], np.float32)
tex = VERM[None, None, :] + n1[..., None] * 30 + fine[..., None] * 12
rgba = np.zeros((H, W, 4), np.uint8)
rgba[..., :3] = tex.clip(0, 255).astype(np.uint8)
# borda mais escura
redge = rm.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
reda = np.clip(np.asarray(redge, np.float32) / 255.0 * 1.4, 0, 1)
rgba[..., :3] = (rgba[..., :3] * (1 - reda[..., None] * 0.6) + np.array([90, 22, 18]) * reda[..., None] * 0.6).astype(np.uint8)
rgba[..., 3] = (rma * 235).astype(np.uint8)
ys, xs = np.nonzero(rma > 0.02)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
Image.fromarray(rgba[y0:y1, x0:x1], 'RGBA').save(os.path.join(OUT, 'roma_67ac.png'))

meta = {'lon0': LON0, 'lon1': LON1, 'lat0': LAT0, 'lat1': LAT1, 'k': K, 'cx': CX, 'w': W, 'h': H, 'q': Q,
        'camadas': {'roma_67ac': [int(x0), int(y0)]},
        'zonas_sementes': seeds}
json.dump(meta, open(os.path.join(OUT, 'mapa_meta.json'), 'w'), indent=1)
print('ok', meta['camadas'])
