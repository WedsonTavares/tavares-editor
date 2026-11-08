#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motor de Shorts com mapa ilustrado (Fábrica de Vídeos Dark).

Uso:
  python mapa_shorts.py "pasta do short"            faz tudo: narração, legendas, vídeo
  python mapa_shorts.py "pasta do short" --rapido   prévia leve (540x960, 15 qps)
  python mapa_shorts.py "pasta do short" --narracao só gera a narração
  python mapa_shorts.py "pasta do short" --teste    sem VoiceStudio: narração muda com tempo estimado (e CPU)
  python mapa_shorts.py "pasta do short" --quadros 0.5,50%,fim
                                                    só desenha esses instantes em quadro-chave/*.png
                                                    (segundos, porcentagem da duração ou "fim"; sem VoiceStudio)

Opções extras:
  --ate N            renderiza só os primeiros N segundos
  --cpu              codifica pela CPU mesmo com placa NVIDIA
  --progresso-json   além do log, imprime eventos "@@ {json}" (fase, feito, total, mensagem) para o painel
  --manter-quadros   não apaga os quadros JPEG depois de codificar

Precisa de: Python 3.10+, Pillow e FFmpeg. A narração usa a API local do VoiceStudio.
"""
import difflib, json, math, os, random, re, shutil, subprocess, sys, time, unicodedata, urllib.request, uuid, wave
from multiprocessing import Pool, cpu_count
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

MOTOR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(MOTOR, 'assets')
FONTES = os.path.join(MOTOR, 'fontes')
VOICESTUDIO = 'http://127.0.0.1:3900'

W, H, FPS = 1080, 1920, 30
ESCALA = 1.0  # 0.5 no modo rápido

# ----------------------------------------------------------------- utilidades
PROGRESSO = False  # --progresso-json

def log(*a):
    print(time.strftime('[%H:%M:%S]'), *a, flush=True)

def progresso(fase, **dados):
    """Evento para o painel: uma linha '@@ ' + JSON. Só sai com --progresso-json."""
    if PROGRESSO:
        print('@@ ' + json.dumps({'fase': fase, **dados}, ensure_ascii=False), flush=True)

def die(msg):
    log('ERRO:', msg); progresso('erro', mensagem=msg); sys.exit(1)

def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '', s)

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, t):
    return a + (b - a) * t

def ease_out(t):
    t = clamp(t); return 1 - (1 - t) ** 3

def ease_in_out(t):
    t = clamp(t); return 3 * t * t - 2 * t * t * t

def ease_back(t, s=1.70158):
    t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1

def hexcor(c, a=255):
    if isinstance(c, (list, tuple)):
        return tuple(c[:3]) + ((c[3],) if len(c) > 3 else (a,))
    c = c.lstrip('#'); return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)

def S(v):
    """Converte medida de tela (pensada em 1080x1920) para a resolução atual."""
    return v * ESCALA

_fontes = {}
def fonte(nome, tam):
    tam = max(6, int(round(S(tam))))
    k = (nome, tam)
    if k not in _fontes:
        arq = {'titulo': 'Cinzel-Black.ttf', 'faixa': 'Cinzel-Bold.ttf', 'legenda': 'Montserrat-Black.ttf',
               'texto': 'Montserrat-ExtraBold.ttf', 'leve': 'Montserrat-SemiBold.ttf'}[nome]
        _fontes[k] = ImageFont.truetype(os.path.join(FONTES, arq), tam)
    return _fontes[k]

def ffmpeg_bin():
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    la = os.environ.get('LOCALAPPDATA', '')
    for p in [os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'ffmpeg.exe')]:
        if os.path.exists(p):
            return p
    pk = os.path.join(la, 'Microsoft', 'WinGet', 'Packages')
    if os.path.isdir(pk):
        for root, _, files in os.walk(pk):
            if 'ffmpeg.exe' in files:
                return os.path.join(root, 'ffmpeg.exe')
    die('FFmpeg não encontrado. Rode o instalador do Tavares Editor (ou: winget install Gyan.FFmpeg).')

def ffprobe_dur(ff, path):
    r = subprocess.run([ff, '-hide_banner', '-i', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0

# ----------------------------------------------------------------- narração (VoiceStudio)
def vs_request(path, payload=None, timeout=600, raw=None, headers=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    req = urllib.request.Request(VOICESTUDIO + path, data=data, method='POST' if data is not None else 'GET')
    if payload is not None and raw is None:
        req.add_header('Content-Type', 'application/json')
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with opener.open(req, timeout=timeout) as r:
        return r.read()

def gerar_narracao(proj, pasta):
    voz = proj['voz']
    os.makedirs(os.path.join(pasta, 'audio'), exist_ok=True)
    faltam = [c for c in proj['cenas'] if not os.path.exists(os.path.join(pasta, 'audio', c['id'] + '.wav'))]
    if not faltam:
        return
    try:
        vs_request('/health', timeout=8)
    except Exception:
        die('O VoiceStudio não está respondendo. Abra o VoiceStudio e espere aparecer "Motor pronto".')
    for i, c in enumerate(faltam, 1):
        log(f'Narração {c["id"]} ({i}/{len(faltam)})...')
        progresso('narracao', feito=i - 1, total=len(faltam), mensagem=f'Narração {c["id"]}')
        texto = c.get('fala', c['texto'])
        audio = vs_request('/v1/audio/speech', {'model': voz.get('modelo', 'omnivoice'), 'input': texto, 'voice': voz['perfil'],
                                                'response_format': 'wav', 'language': voz.get('idioma', 'pt'),
                                                'speed': voz.get('velocidade', 1.0), 'num_step': voz.get('num_step', 32)})
        tmp = os.path.join(pasta, 'audio', '_gerando.wav')
        open(tmp, 'wb').write(audio)
        os.replace(tmp, os.path.join(pasta, 'audio', c['id'] + '.wav'))
    progresso('narracao', feito=len(faltam), total=len(faltam))

def transcrever(path, prompt=''):
    b = uuid.uuid4().hex
    partes = []
    def campo(n, v):
        partes.append(f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode())
    campo('model', 'whisper-1'); campo('language', 'pt'); campo('response_format', 'verbose_json')
    campo('timestamp_granularities[]', 'word'); campo('timestamp_granularities[]', 'segment')
    if prompt:
        campo('prompt', prompt[:800])
    partes.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
    partes.append(open(path, 'rb').read()); partes.append(f'\r\n--{b}--\r\n'.encode())
    r = vs_request('/v1/audio/transcriptions', raw=b''.join(partes), headers={'Content-Type': f'multipart/form-data; boundary={b}'}, timeout=600)
    return json.loads(r.decode('utf-8'))

def palavras_do_texto(texto):
    return [w for w in re.findall(r"[\wÀ-ÿ'’.,;:!?%º°ª-]+", texto) if norm(w)]

def alinhar(texto, dur, trans):
    """Tempos de cada palavra do roteiro, usando a transcrição quando existe."""
    pal = palavras_do_texto(texto)
    n = len(pal)
    # estimativa proporcional aos caracteres
    pesos = [max(2, len(norm(w))) + 1.5 for w in pal]
    tot = sum(pesos); acc = 0; est = []
    ini, fim = 0.08, max(0.3, dur - 0.12)
    for p in pesos:
        a = ini + (fim - ini) * acc / tot; acc += p
        est.append([a, ini + (fim - ini) * acc / tot])
    if not trans or not trans.get('words'):
        return [(w, s, e) for w, (s, e) in zip(pal, est)]
    tw = trans['words']
    A = [norm(w) for w in pal]; B = [norm(x.get('word', '')) for x in tw]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    tempos = [None] * n
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            x = tw[blk.b + k]; tempos[blk.a + k] = [float(x['start']), float(x['end'])]
    # interpola os que não casaram
    for i in range(n):
        if tempos[i] is None:
            j0 = i - 1
            while j0 >= 0 and tempos[j0] is None: j0 -= 1
            j1 = i + 1
            while j1 < n and tempos[j1] is None: j1 += 1
            t0 = tempos[j0][1] if j0 >= 0 else est[i][0]
            t1 = tempos[j1][0] if j1 < n else max(t0, est[i][1])
            k = (i - j0) / (j1 - j0) if j1 > j0 else 0
            k2 = (i - j0 + 1) / (j1 - j0) if j1 > j0 else 1
            tempos[i] = [lerp(t0, t1, k), lerp(t0, t1, k2)]
    return [(w, s, e) for w, (s, e) in zip(pal, tempos)]

# ----------------------------------------------------------------- linha do tempo
class Linha:
    def __init__(self, proj, pasta, teste=False):
        self.proj = proj; self.pasta = pasta
        self.cenas = proj['cenas']
        self.ff = None  # só procura o FFmpeg se precisar medir uma narração
        self.inicio = {}; self.dur = {}; self.palavras = {}
        t = float(proj.get('respiro_inicial', 0.25))
        gap = float(proj.get('pausa_entre_cenas', 0.12))
        for c in self.cenas:
            cid = c['id']
            wav = os.path.join(pasta, 'audio', cid + '.wav')
            if teste and not os.path.exists(wav):
                n = len(palavras_do_texto(c.get('fala', c['texto'])))
                d = max(1.2, n / (proj.get('palavras_por_minuto', 165) / 60.0))
            else:
                if not os.path.exists(wav):
                    die(f'Falta a narração audio/{cid}.wav. Rode a narração primeiro.')
                self.ff = self.ff or ffmpeg_bin()
                d = ffprobe_dur(self.ff, wav)
            trans = None
            tj = os.path.join(pasta, 'audio', cid + '.json')
            if os.path.exists(tj):
                trans = json.load(open(tj, encoding='utf-8'))
            self.inicio[cid] = t; self.dur[cid] = d
            self.palavras[cid] = [(w, t + s, t + e) for (w, s, e) in alinhar(c['texto'], d, trans)]
            t += d + gap + float(c.get('pausa_depois', 0))
        self.total = t + float(proj.get('respiro_final', 0.9))
        self.ordem = [c['id'] for c in self.cenas]

    def fim_cena(self, cid):
        i = self.ordem.index(cid)
        return self.inicio[self.ordem[i + 1]] if i + 1 < len(self.ordem) else self.total

    def tempo(self, ref, cena_atual=None, padrao=None):
        """'S03', 'S03+1.2', 'S03:fome', 'S03:fome+0.3', ':fome' (na cena atual), '+1.5', número."""
        if ref is None:
            return padrao
        if isinstance(ref, (int, float)):
            return self.inicio[cena_atual] + float(ref)
        ref = str(ref).strip()
        if ref == 'fim':
            return self.total
        m = re.match(r'^(S\d+[a-z]?)?(?::([^+\-]+?))?(?:([+\-][\d.]+))?$', ref)
        if not m:
            die(f'Referência de tempo inválida: {ref}')
        cid = m.group(1) or cena_atual
        palavra = m.group(2); off = float(m.group(3) or 0)
        if cid not in self.inicio:
            die(f'Cena {cid} não existe (ref {ref})')
        if palavra == 'fim':
            return self.fim_cena(cid) + off
        if palavra:
            alvo = norm(palavra)
            for w, s, e in self.palavras[cid]:
                if norm(w).startswith(alvo):
                    return s + off
            log(f'  aviso: palavra "{palavra}" não achada na cena {cid}; usando o início da cena')
        return self.inicio[cid] + off

# ----------------------------------------------------------------- mapa
class Mapa:
    def __init__(self):
        self.meta = json.load(open(os.path.join(ASSETS, 'mapa_meta.json')))
        m = self.meta
        self.k = m['k']; self.cx = m['cx']; self.lon0 = m['lon0']; self.lat1 = m['lat1']
        base = Image.open(os.path.join(ASSETS, 'mapa_base.jpg')).convert('RGB')
        self.BW, self.BH = base.size
        self.niveis = {1: base, 2: base.reduce(2), 3: base.reduce(3)}
        self.camadas = {}
        self.variantes = {}

    def proj(self, lon, lat):
        return ((lon - self.lon0) * self.cx * self.k, (self.lat1 - lat) * self.k)

    def unproj(self, x, y):
        return (x / (self.cx * self.k) + self.lon0, self.lat1 - y / self.k)

    def camada(self, nome):
        if nome not in self.camadas:
            im = Image.open(os.path.join(ASSETS, nome + '.png')).convert('RGBA')
            off = self.meta['camadas'][nome]
            self.camadas[nome] = (im, off, {1: im, 2: im.reduce(2), 3: im.reduce(3)})
        return self.camadas[nome]

    def nivel_com(self, d, fixas):
        """Nível d do mapa base já com as camadas fixas (totalmente visíveis) aplicadas."""
        k = (d, tuple(sorted(fixas)))
        if k not in self.variantes:
            img = self.niveis[d].copy()
            for nome in sorted(fixas):
                im, off, lv = self.camada(nome)
                img.paste(lv[d].convert('RGB'), (int(off[0] / d), int(off[1] / d)), lv[d])
            if len(self.variantes) > 6:
                self.variantes.pop(next(iter(self.variantes)))
            self.variantes[k] = img
        return self.variantes[k]

    def caixa(self, cam):
        lon, lat, zoom = cam
        cxp, cyp = self.proj(lon, lat)
        vw = 3.0 * 1080 / zoom; vh = 3.0 * 1920 / zoom
        x0 = clamp(cxp - vw / 2, 0, self.BW - vw); y0 = clamp(cyp - vh / 2, 0, self.BH - vh)
        return x0, y0, vw, vh

    def para_tela(self, cam_caixa, lon, lat):
        x0, y0, vw, vh = cam_caixa
        x, y = self.proj(lon, lat)
        return ((x - x0) / vw * W, (y - y0) / vh * H)

    def render(self, cam, fixas, fades):
        x0, y0, vw, vh = cx = self.caixa(cam)
        fator = vw / W  # px do base por px da tela
        d = 3 if fator >= 3 else 2 if fator >= 2 else 1
        img = self.nivel_com(d, fixas)
        box = (x0 / d, y0 / d, (x0 + vw) / d, (y0 + vh) / d)
        out = img.resize((W, H), Image.BILINEAR, box=box)
        for nome, a in fades:
            im, off, lv = self.camada(nome)
            L = lv[d]
            # interseção da vista com a camada (coordenadas do nível d)
            vx0, vy0, vx1, vy1 = x0 / d, y0 / d, (x0 + vw) / d, (y0 + vh) / d
            lx0, ly0 = off[0] / d, off[1] / d
            ix0, iy0 = max(vx0, lx0), max(vy0, ly0)
            ix1, iy1 = min(vx1, lx0 + L.width), min(vy1, ly0 + L.height)
            if ix1 - ix0 < 1 or iy1 - iy0 < 1:
                continue
            sx = W / (vx1 - vx0); sy = H / (vy1 - vy0)
            px0, py0 = int(math.floor((ix0 - vx0) * sx)), int(math.floor((iy0 - vy0) * sy))
            px1, py1 = int(math.ceil((ix1 - vx0) * sx)), int(math.ceil((iy1 - vy0) * sy))
            px1, py1 = min(W, max(px0 + 1, px1)), min(H, max(py0 + 1, py1))
            # caixa exata correspondente aos pixels inteiros
            bx = (vx0 + px0 / sx - lx0, vy0 + py0 / sy - ly0, vx0 + px1 / sx - lx0, vy0 + py1 / sy - ly0)
            bx = (max(0.0, bx[0]), max(0.0, bx[1]), min(float(L.width), bx[2]), min(float(L.height), bx[3]))
            lay = L.resize((px1 - px0, py1 - py0), Image.BILINEAR, box=bx)
            if a < 0.999:
                al = lay.getchannel('A').point(lambda v: int(v * a))
                lay.putalpha(al)
            out.paste(lay.convert('RGB'), (px0, py0), lay)
        return out, cx

# ----------------------------------------------------------------- desenho
_cache = {}
def adesivo(nome, tam, cor, contorno=(255, 255, 255), borda=None):
    """Ícone colorido com contorno branco e sombra (estilo adesivo)."""
    tam = int(round(tam))
    k = ('ad', nome, tam, tuple(hexcor(cor)), contorno, borda)
    if k in _cache:
        return _cache[k]
    m = Image.open(os.path.join(ASSETS, 'icones', nome + '.png')).convert('L')
    r = tam / max(m.size)
    m = m.resize((max(1, int(m.width * r)), max(1, int(m.height * r))), Image.LANCZOS)
    b = borda if borda is not None else max(2, int(tam * 0.07))
    Wc, Hc = m.width + 4 * b, m.height + 4 * b
    canvas = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0))
    mm = Image.new('L', (Wc, Hc), 0); mm.paste(m, (2 * b, 2 * b))
    grosso = mm.filter(ImageFilter.MaxFilter(2 * b + 1)) if b < 12 else mm.filter(ImageFilter.GaussianBlur(b / 2)).point(lambda v: 255 if v > 20 else 0)
    sombra = grosso.filter(ImageFilter.GaussianBlur(b))
    canvas.paste((30, 22, 16, 150), (int(b * 0.6), int(b * 0.9)), sombra)
    canvas.paste(contorno + (255,), (0, 0), grosso)
    canvas.paste(hexcor(cor), (0, 0), mm)
    _cache[k] = canvas
    if len(_cache) > 600:
        _cache.pop(next(iter(_cache)))
    return canvas

def navio_img(tipo, tam, alfa=1.0, espelho=False):
    tam = max(6, int(round(tam)))
    k = ('nv', tipo, tam, espelho)
    if k not in _cache:
        im = Image.open(os.path.join(ASSETS, 'navios', tipo + '.png')).convert('RGBA')
        r = tam / im.width
        im = im.resize((tam, max(1, int(im.height * r))), Image.LANCZOS)
        if espelho:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        _cache[k] = im
    im = _cache[k]
    if alfa < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alfa)))
    return im

def colar(dst, im, cx, cy, escala=1.0, alfa=1.0):
    if escala <= 0.01 or alfa <= 0.01:
        return
    if abs(escala - 1) > 0.01:
        im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BILINEAR)
    if alfa < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alfa)))
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    if x > dst.width or y > dst.height or x + im.width < 0 or y + im.height < 0:
        return
    dst.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))

def texto_contorno(d, xy, txt, f, cor=(255, 255, 255), contorno=(30, 22, 16), larg=6, anchor='mm'):
    d.text(xy, txt, font=f, fill=cor, stroke_width=int(S(larg)), stroke_fill=contorno, anchor=anchor)

def caixa_com_sombra(w, h, raio, cor_fundo, borda=None, larg_borda=3):
    """Caixa arredondada com sombra embaixo, para rótulos e botões. Devolve a imagem e o desenho dela."""
    sh = int(S(6))
    im = Image.new('RGBA', (int(w + sh * 2), int(h + sh * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((sh * 0.6, sh * 1.2, w + sh * 0.6, h + sh * 1.2), raio, fill=(20, 14, 10, 110))
    im = im.filter(ImageFilter.GaussianBlur(sh * 0.5))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, h), raio, fill=hexcor(cor_fundo), outline=hexcor(borda) if borda else None,
                        width=int(S(larg_borda)) if borda else 0)
    return im, d

def caixa_texto(txt, f, pad_x, pad_y, cor_fundo, cor_texto, raio=12, borda=None):
    k = ('cx', txt, id(f), pad_x, pad_y, cor_fundo, cor_texto, raio, borda)
    if k in _cache:
        return _cache[k]
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = tmp.textbbox((0, 0), txt, font=f, anchor='lt')
    w, h = r - l + 2 * pad_x, b - t + 2 * pad_y
    im, d = caixa_com_sombra(w, h, raio, cor_fundo, borda)
    d.text((pad_x - l, pad_y - t), txt, font=f, fill=hexcor(cor_texto), anchor='lt')
    _cache[k] = im
    return im

def faixa_img(txt, tam=46, cor='#a8261f'):
    k = ('fx', txt, tam, cor)
    if k in _cache:
        return _cache[k]
    f = fonte('faixa', tam)
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = tmp.textbbox((0, 0), txt, font=f, anchor='lt')
    tw, th = r - l, b - t
    px, py = S(34), S(16)
    w, h = tw + 2 * px, th + 2 * py
    ponta = S(34)
    Wt, Ht = int(w + 2 * ponta + S(20)), int(h + S(40))
    im = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox, oy = ponta + S(10), S(12)
    c = hexcor(cor); esc = tuple(int(v * 0.62) for v in c[:3]) + (255,)
    # pontas dobradas atrás
    d.polygon([(ox - ponta, oy + S(14)), (ox + S(8), oy + S(14)), (ox + S(8), oy + h + S(14)), (ox - ponta, oy + h + S(14)), (ox - ponta + S(18), oy + h / 2 + S(14))], fill=esc)
    d.polygon([(ox + w + ponta, oy + S(14)), (ox + w - S(8), oy + S(14)), (ox + w - S(8), oy + h + S(14)), (ox + w + ponta, oy + h + S(14)), (ox + w + ponta - S(18), oy + h / 2 + S(14))], fill=esc)
    sombra = Image.new('L', im.size, 0); ds = ImageDraw.Draw(sombra)
    ds.rectangle((ox + S(4), oy + S(8), ox + w + S(4), oy + h + S(8)), fill=120)
    im.paste((20, 10, 8, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(6))))
    d = ImageDraw.Draw(im)
    d.rectangle((ox, oy, ox + w, oy + h), fill=c)
    d.line((ox + S(6), oy + S(7), ox + w - S(6), oy + S(7)), fill=(255, 255, 255, 70), width=max(1, int(S(2))))
    d.line((ox + S(6), oy + h - S(7), ox + w - S(6), oy + h - S(7)), fill=(255, 255, 255, 70), width=max(1, int(S(2))))
    d.text((ox + px - l, oy + py - t), txt, font=f, fill=(255, 246, 228), anchor='lt')
    _cache[k] = im
    return im

def seta_pontos(p0, p1, curva):
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    cx, cy = mx - dy * curva, my + dx * curva
    pts = []
    for i in range(41):
        t = i / 40
        pts.append(((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1))
    return pts

def desenhar_seta(d, pts, prog, cor, larg, tracejada=False, ponta=True):
    if prog <= 0:
        return
    n = max(2, int(len(pts) * prog))
    pp = pts[:n]
    if prog < 1 and n < len(pts):
        pp = pp + [pts[n]] if False else pp
    c = hexcor(cor)
    sombra = (20, 14, 10, 90)
    if tracejada:
        for i in range(0, len(pp) - 1, 2):
            d.line([pp[i], pp[i + 1]], fill=c, width=int(larg))
    else:
        d.line([(x + S(3), y + S(4)) for x, y in pp], fill=sombra, width=int(larg), joint='curve')
        d.line(pp, fill=(255, 250, 238, 255), width=int(larg + S(6)), joint='curve')
        d.line(pp, fill=c, width=int(larg), joint='curve')
    if ponta and len(pp) >= 2:
        (xa, ya), (xb, yb) = pp[-2], pp[-1]
        ang = math.atan2(yb - ya, xb - xa)
        L = larg * 2.6
        p1 = (xb + math.cos(ang) * L * 0.5, yb + math.sin(ang) * L * 0.5)
        p2 = (xb + math.cos(ang + 2.5) * L, yb + math.sin(ang + 2.5) * L)
        p3 = (xb + math.cos(ang - 2.5) * L, yb + math.sin(ang - 2.5) * L)
        d.polygon([p1, p2, p3], fill=(255, 250, 238, 255))
        k = 0.7
        q1 = (xb + math.cos(ang) * L * 0.3, yb + math.sin(ang) * L * 0.3)
        q2 = (xb + math.cos(ang + 2.5) * L * k, yb + math.sin(ang + 2.5) * L * k)
        q3 = (xb + math.cos(ang - 2.5) * L * k, yb + math.sin(ang - 2.5) * L * k)
        d.polygon([q1, q2, q3], fill=c)

# ----------------------------------------------------------------- elementos
class Elemento:
    def __init__(self, spec, cena, linha, mapa):
        self.s = spec; self.cena = cena; self.L = linha; self.mapa = mapa
        self.t0 = linha.tempo(spec.get('em'), cena, linha.inicio[cena])
        fim_padrao = linha.total if spec.get('fica') else linha.fim_cena(cena)
        self.t1 = linha.tempo(spec.get('ate'), cena, fim_padrao)
        self.t1 = max(self.t1, self.t0 + float(spec.get('minimo', 0.9)))
        self.entra = float(spec.get('entrada', 0.45))
        self.sai = float(spec.get('saida', 0.3))
        self.camada_z = spec.get('z', getattr(self, 'Z', 5))
        self.sfx = []
        self.preparar()

    def preparar(self):
        pass

    def ativo(self, t):
        return self.t0 <= t <= self.t1 + self.sai

    def k_in(self, t):
        return clamp((t - self.t0) / self.entra) if self.entra > 0 else 1.0

    def k_out(self, t):
        return 1 - clamp((t - self.t1) / self.sai) if self.sai > 0 else (1.0 if t <= self.t1 else 0.0)

    def pos(self, cx, chave='pos'):
        p = self.s[chave]
        if isinstance(p, dict):
            return S(p['x']), S(p['y'])
        x, y = self.mapa.para_tela(cx, p[0], p[1])
        return x, y

    def desenhar(self, t, quadro, d, cx, cam):
        pass

class Titulo(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, self.s.get('som', 'impacto'), self.s.get('volume', 0.5)))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        if a <= 0: return
        tam = self.s.get('tam', 120)
        f = fonte('titulo', tam)
        x, y = self.pos(cx) if 'pos' in self.s else (S(540), S(self.s.get('y', 300)))
        linhas = self.s['texto'].split('\n')
        tmp = Image.new('RGBA', (int(S(1080)), int(S(tam * 1.35 * len(linhas) + 60))), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tmp)
        for i, ln in enumerate(linhas):
            yy = S(30) + (i + 0.5) * S(tam * 1.3)
            dt.text((tmp.width / 2 + S(5), yy + S(7)), ln, font=f, fill=(20, 14, 10, 120), anchor='mm', stroke_width=int(S(10)), stroke_fill=(20, 14, 10, 120))
            texto_contorno(dt, (tmp.width / 2, yy), ln, f, cor=hexcor(self.s.get('cor', '#ffffff')), larg=9)
        colar(q, tmp, x, y, 0.55 + 0.45 * k, a)

class Faixa(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.6))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_out(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        im = faixa_img(self.s['texto'], self.s.get('tam', 44), self.s.get('cor', '#a8261f'))
        x, y = self.pos(cx) if 'pos' in self.s else (S(540), S(self.s.get('y', 500)))
        if k < 1:
            w = max(1, int(im.width * (0.15 + 0.85 * k)))
            im = im.resize((w, im.height), Image.BILINEAR)
        colar(q, im, x, y, 1.0, a * clamp(k * 2))

class Rotulo(Elemento):
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        f = fonte('texto', self.s.get('tam', 30))
        estilo = self.s.get('estilo', 'escuro')
        if estilo == 'claro':
            im = caixa_texto(self.s['texto'], f, S(16), S(10), '#f3e9cf', '#2e2219', raio=int(S(8)), borda='#2e2219')
        else:
            im = caixa_texto(self.s['texto'], f, S(16), S(10), '#2e2219', '#fff4dc', raio=int(S(8)))
        x, y = self.pos(cx)
        dx, dy = self.s.get('desloc', [0, 0])
        colar(q, im, x + S(dx), y + S(dy), 0.6 + 0.4 * k, a)

class Icone(Elemento):
    def preparar(self):
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t), 2.2); a = self.k_out(t)
        if a <= 0 or k <= 0: return
        tam = self.s.get('tam', 90)
        if self.s.get('escala_zoom'):
            tam = tam * (cam[2] / self.s['escala_zoom']) ** 0.5
        im = adesivo(self.s['icone'], S(tam), self.s.get('cor', '#2e2219'))
        x, y = self.pos(cx)
        dx, dy = self.s.get('desloc', [0, 0])
        x += S(dx); y += S(dy)
        if 'mover' in self.s:
            mv = self.s['mover']
            ta = self.L.tempo(mv['em'], self.cena); tb = ta + mv.get('dur', 1.5)
            kk = ease_in_out((t - ta) / (tb - ta)) if tb > ta else 1
            p2 = mv['para']
            x2, y2 = (S(p2['x']), S(p2['y'])) if isinstance(p2, dict) else self.mapa.para_tela(cx, p2[0], p2[1])
            x, y = lerp(x, x2, kk), lerp(y, y2, kk)
        if self.s.get('pulsar'):
            k = k * (1 + 0.06 * math.sin(t * 6))
        colar(q, im, x, y, k, a)
        if self.s.get('riscar'):
            tr = self.L.tempo(self.s['riscar'], self.cena)
            kr = ease_back(clamp((t - tr) / 0.35))
            if kr > 0:
                xm = adesivo('cross-mark', S(tam * 0.9), '#c0281e')
                colar(q, xm, x, y, kr, a)

class Curtir(Elemento):
    """Botão de curtir (regra do pedido de like): entra com um pop, leva um clique (afunda, volta e muda de cor) e sai.
    Fica logo acima da legenda (ou em `y`, ou em `pos`) e dura `dur` segundos (padrão 1,6), sem passar do fim da cena:
    numa troca de câmera ele sairia por cima da cena seguinte. Dura sempre o bastante para o clique aparecer inteiro."""
    Z = 9
    CLIQUE, APERTO = 0.55, 0.3  # o clique, em segundos depois da entrada, e quanto ele dura
    CREME = '#fff4dc'

    def preparar(self):
        self.t_clique = self.t0 + self.CLIQUE
        if self.s.get('ate') is None:
            self.t1 = min(self.t0 + float(self.s.get('dur', 1.6)), self.L.fim_cena(self.cena))
        self.t1 = max(self.t1, self.t_clique + self.APERTO + 0.05)
        if self.s.get('som', 'pop'):
            volume = self.s.get('volume', 0.45)
            self.sfx.append((self.t0, self.s.get('som', 'pop'), volume))
            self.sfx.append((self.t_clique, 'tique', min(1.0, volume * 1.2)))

    def botao_img(self, apertado):
        texto = self.s.get('texto', 'CURTIR'); tam = self.s.get('tam', 58); cor = self.s.get('cor', '#a8261f')
        k = ('curtir', texto, tam, cor, apertado, ESCALA)
        if k in _cache:
            return _cache[k]
        f = fonte('texto', tam)
        ic = adesivo('thumb-up', S(tam * 1.25), self.CREME if apertado else '#c8962e', contorno=hexcor(self.CREME)[:3], borda=int(S(3)))
        l, t, r, b = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), texto, font=f, anchor='lt')
        pad = S(tam * 0.45)
        h = max(ic.height, b - t) + pad
        w = pad + ic.width + pad * 0.5 + (r - l) + pad * 1.2
        im, d = caixa_com_sombra(w, h, h / 2, cor if apertado else '#2e2219', borda=self.CREME, larg_borda=4)
        im.alpha_composite(ic, (int(pad), int((h - ic.height) / 2)))
        d.text((pad + ic.width + pad * 0.5 - l, (h - (b - t)) / 2 - t), texto, font=f, fill=hexcor(self.CREME), anchor='lt')
        _cache[k] = im
        return im

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t), 2.2); a = self.k_out(t)
        if a <= 0 or k <= 0: return
        kc = (t - self.t_clique) / self.APERTO
        if 0 <= kc <= 1:  # afunda na primeira metade e passa um pouco do tamanho na volta
            k *= 1 - 0.12 * math.sin(math.pi * kc * 2) if kc < 0.5 else 1 + 0.08 * math.sin(math.pi * (kc - 0.5) * 2)
        y_padrao = self.L.proj.get('y_legenda', 1440) - 190  # logo acima da legenda, acompanhando a altura dela
        x, y = self.pos(cx) if 'pos' in self.s else (S(540), S(self.s.get('y', y_padrao)))
        colar(q, self.botao_img(t >= self.t_clique), x, y, k, a)

class Seta(Elemento):
    def preparar(self):
        if self.s.get('som', 'whoosh'):
            self.sfx.append((self.t0, self.s.get('som', 'whoosh'), 0.35))
    def desenhar(self, t, q, d, cx, cam):
        prog = ease_in_out(clamp((t - self.t0) / self.s.get('dur', 1.0)))
        a = self.k_out(t)
        if prog <= 0 or a <= 0: return
        p0 = self.mapa.para_tela(cx, *self.s['de']) if isinstance(self.s['de'], list) else (S(self.s['de']['x']), S(self.s['de']['y']))
        p1 = self.mapa.para_tela(cx, *self.s['para']) if isinstance(self.s['para'], list) else (S(self.s['para']['x']), S(self.s['para']['y']))
        pts = seta_pontos(p0, p1, self.s.get('curva', 0.18))
        if a < 1:
            camada = Image.new('RGBA', q.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(camada)
            desenhar_seta(dd, pts, prog, self.s.get('cor', '#a8261f'), S(self.s.get('larg', 12)), self.s.get('tracejada', False))
            camada.putalpha(camada.getchannel('A').point(lambda v: int(v * a)))
            q.alpha_composite(camada)
        else:
            desenhar_seta(d, pts, prog, self.s.get('cor', '#a8261f'), S(self.s.get('larg', 12)), self.s.get('tracejada', False))

class Regua(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, 'whoosh', 0.35))
    def desenhar(self, t, q, d, cx, cam):
        prog = ease_in_out(clamp((t - self.t0) / self.s.get('dur', 1.2))); a = self.k_out(t)
        if prog <= 0 or a <= 0: return
        x0, y0 = self.mapa.para_tela(cx, *self.s['de']); x1, y1 = self.mapa.para_tela(cx, *self.s['para'])
        y = min(y0, y1) + S(self.s.get('desloc_y', -60))
        xe = lerp(x0, x1, prog)
        c = (255, 246, 228, int(255 * a)); esc = (30, 22, 16, int(200 * a))
        for off, cor, lw in [((S(3), S(4)), esc, S(9)), ((0, 0), c, S(6))]:
            d.line((x0 + off[0], y + off[1], xe + off[0], y + off[1]), fill=cor, width=int(lw))
            d.line((x0 + off[0], y - S(18) + off[1], x0 + off[0], y + S(18) + off[1]), fill=cor, width=int(lw))
            if prog >= 1:
                d.line((x1 + off[0], y - S(18) + off[1], x1 + off[0], y + S(18) + off[1]), fill=cor, width=int(lw))
        if prog > 0.6:
            f = fonte('titulo', self.s.get('tam', 84))
            ka = clamp((prog - 0.6) / 0.4)
            texto_contorno(d, ((x0 + x1) / 2, y - S(70)), self.s['texto'], f, cor=(255, 255, 255, int(255 * ka * a)), larg=8)

class Cartao(Elemento):
    """Painel com linhas: ícone, número que sobe e rótulo."""
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.5))
        for i, ln in enumerate(self.s['linhas']):
            tl = self.L.tempo(ln.get('em'), self.cena, self.t0 + 0.3 + i * 0.5)
            ln['_t'] = tl
            self.sfx.append((tl, 'impacto' if ln.get('forte') else 'pop', 0.35))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        n = len(self.s['linhas'])
        w, h = S(self.s.get('larg', 760)), S(70 + 132 * n + (70 if self.s.get('titulo') else 0))
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8)))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=(243, 233, 207, 255), outline=(46, 34, 25, 255), width=int(S(5)))
        y = S(40)
        if self.s.get('titulo'):
            dd.text((w / 2, y + S(18)), self.s['titulo'], font=fonte('faixa', 44), fill=(120, 30, 24), anchor='mm')
            y += S(70)
        for ln in self.s['linhas']:
            kl = clamp((t - ln['_t']) / 0.9)
            if kl > 0:
                ic = adesivo(ln['icone'], S(84), ln.get('cor', '#a8261f'))
                im.alpha_composite(ic, (int(S(40)), int(y + S(66) - ic.height / 2)))
                alvo = ln['numero']
                if isinstance(alvo, (int, float)):
                    v = int(round(alvo * ease_out(kl)))
                    txt = f'{v:,}'.replace(',', '.')
                else:
                    txt = str(alvo)
                dd.text((S(170), y + S(66)), txt, font=fonte('titulo', 76), fill=(46, 34, 25), anchor='lm')
                tw = dd.textlength(txt, font=fonte('titulo', 76))
                dd.text((S(190) + tw, y + S(72)), ln.get('rotulo', ''), font=fonte('texto', 34), fill=(120, 30, 24), anchor='lm')
            y += S(132)
        x, yy = (S(540), S(self.s.get('y', 960))) if 'pos' not in self.s else self.pos(cx)
        colar(q, im, x, yy, 0.7 + 0.3 * k, a)

class Grafico(Elemento):
    """Cartão com o preço subindo e despencando."""
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.5))
        self.tq = self.L.tempo(self.s.get('queda'), self.cena, self.t0 + 1.0)
        self.sfx.append((self.tq, 'whoosh', 0.45))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        w, h = S(760), S(520)
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=(243, 233, 207, 255), outline=(46, 34, 25, 255), width=int(S(5)))
        dd.text((w / 2, S(62)), self.s.get('titulo', 'PREÇO DA COMIDA'), font=fonte('faixa', 46), fill=(120, 30, 24), anchor='mm')
        ic = adesivo(self.s.get('icone', 'grain-bundle'), S(150), '#c8962e')
        im.alpha_composite(ic, (int(S(40)), int(S(200))))
        # eixo
        gx0, gy0, gx1, gy1 = S(250), S(130), S(720), S(470)
        dd.line((gx0, gy1, gx1, gy1), fill=(46, 34, 25), width=int(S(4)))
        dd.line((gx0, gy0, gx0, gy1), fill=(46, 34, 25), width=int(S(4)))
        pts = [(0, .55), (.12, .62), (.25, .7), (.38, .8), (.5, .9), (.56, .92), (.64, .55), (.74, .38), (.86, .3), (1, .26)]
        kk = clamp((t - self.t0 - 0.2) / 0.8) * 0.56 + clamp((t - self.tq) / 1.0) * 0.44
        vis = [p for p in pts if p[0] <= kk]
        if len(vis) >= 1 and kk > 0:
            # ponto interpolado
            nxt = [p for p in pts if p[0] > kk]
            if nxt:
                p0 = vis[-1]; p1 = nxt[0]; r = (kk - p0[0]) / (p1[0] - p0[0])
                vis = vis + [(kk, lerp(p0[1], p1[1], r))]
            xy = [(gx0 + x * (gx1 - gx0), gy1 - y * (gy1 - gy0)) for x, y in vis]
            if len(xy) >= 2:
                cor = (176, 52, 43) if kk < 0.57 else (60, 120, 70)
                dd.line(xy, fill=cor, width=int(S(10)), joint='curve')
            dd.ellipse((xy[-1][0] - S(12), xy[-1][1] - S(12), xy[-1][0] + S(12), xy[-1][1] + S(12)), fill=(46, 34, 25))
        if t > self.tq + 0.6:
            seta = adesivo('arrow-down' if os.path.exists(os.path.join(ASSETS, 'icones', 'arrow-down.png')) else 'chart', S(110), '#3c7846')
            im.alpha_composite(seta, (int(w - S(170)), int(S(110))))
        x, y = S(540), S(self.s.get('y', 960))
        colar(q, im, x, y, 0.7 + 0.3 * k, a)

class Medalhao(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, 'impacto', 0.45))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        k2 = ('md', self.s['nome'], self.s.get('icone', 'stone-bust'), ESCALA)
        if k2 not in _cache:
            R = S(170)
            im = Image.new('RGBA', (int(R * 2 + S(60)), int(R * 2 + S(140))), (0, 0, 0, 0))
            dd = ImageDraw.Draw(im)
            c = (im.width / 2, R + S(20))
            dd.ellipse((c[0] - R + S(8), c[1] - R + S(12), c[0] + R + S(8), c[1] + R + S(12)), fill=(20, 14, 10, 120))
            im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
            dd.ellipse((c[0] - R, c[1] - R, c[0] + R, c[1] + R), fill=(196, 150, 60), outline=(90, 62, 22), width=int(S(6)))
            r2 = R - S(22)
            dd.ellipse((c[0] - r2, c[1] - r2, c[0] + r2, c[1] + r2), fill=(150, 40, 32), outline=(250, 226, 160), width=int(S(4)))
            for i in range(28):  # louros
                ang = math.pi * 0.62 + i * (math.pi * 1.76 / 27)
                px, py = c[0] + math.cos(ang) * (R - S(11)), c[1] + math.sin(ang) * (R - S(11))
                dd.ellipse((px - S(7), py - S(4), px + S(7), py + S(4)), fill=(110, 130, 50))
            busto = adesivo(self.s.get('icone', 'stone-bust'), r2 * 1.45, '#f0e2c0', contorno=(60, 30, 20))
            im.alpha_composite(busto, (int(c[0] - busto.width / 2), int(c[1] - busto.height / 2 + S(8))))
            fx = faixa_img(self.s['nome'], 44)
            im.alpha_composite(fx, (int(c[0] - fx.width / 2), int(c[1] + R - S(40))))
            _cache[k2] = im
        x, y = self.pos(cx) if 'pos' in self.s else (S(540), S(900))
        colar(q, _cache[k2], x, y, 0.5 + 0.5 * k, a)

class Pergaminho(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.6))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_out(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        w, h = S(self.s.get('larg', 420)), S(self.s.get('alt', 300))
        hv = h * (0.12 + 0.88 * k)
        im = Image.new('RGBA', (int(w + S(40)), int(h + S(80))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        ox, oy = S(20), S(30)
        dd.rectangle((ox + S(8), oy + S(12), ox + w + S(8), oy + hv + S(12)), fill=(20, 14, 10, 100))
        im = im.filter(ImageFilter.GaussianBlur(S(6))); dd = ImageDraw.Draw(im)
        dd.rectangle((ox, oy, ox + w, oy + hv), fill=(240, 226, 190), outline=(110, 80, 50), width=int(S(3)))
        for yy in (oy, oy + hv):
            dd.rounded_rectangle((ox - S(16), yy - S(16), ox + w + S(16), yy + S(16)), S(16), fill=(200, 170, 120), outline=(110, 80, 50), width=int(S(3)))
        if k > 0.7:
            al = int(255 * clamp((k - 0.7) / 0.3))
            linhas = self.s['texto'].split('\n')
            for i, ln in enumerate(linhas):
                f = fonte('titulo' if i == 0 else 'faixa', 58 if i == 0 else 34)
                dd.text((ox + w / 2, oy + S(70) + i * S(78)), ln, font=f, fill=(90, 30, 22, al), anchor='mm')
        x, y = self.pos(cx) if 'pos' in self.s else (S(540), S(900))
        colar(q, im, x, y, 1.0, a)

class Barras(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.5))
        for i, b in enumerate(self.s['barras']):
            b['_t'] = self.L.tempo(b.get('em'), self.cena, self.t0 + 0.4 + i * 0.9)
            self.sfx.append((b['_t'], 'whoosh', 0.35))
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        w, h = S(860), S(80 + 150 * len(self.s['barras']))
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=(243, 233, 207, 255), outline=(46, 34, 25, 255), width=int(S(5)))
        y = S(50)
        for b in self.s['barras']:
            kb = ease_out(clamp((t - b['_t']) / 1.0))
            dd.text((S(40), y + S(18)), b['rotulo'], font=fonte('texto', 36), fill=(46, 34, 25), anchor='lm')
            bw = (w - S(80)) * b['frac'] * kb
            dd.rounded_rectangle((S(40), y + S(50), S(40) + max(S(16), bw), y + S(100)), S(12), fill=hexcor(b.get('cor', '#a8261f')))
            if kb > 0.6:
                fv = fonte('titulo', 46)
                tv = dd.textlength(b['valor'], font=fv)
                if bw > tv + S(50):
                    dd.text((S(40) + bw - S(20), y + S(77)), b['valor'], font=fv, fill=(255, 246, 228), anchor='rm')
                else:
                    dd.text((S(40) + max(S(16), bw) + S(16), y + S(77)), b['valor'], font=fv, fill=(46, 34, 25), anchor='lm')
            y += S(150)
        x, yy = S(540), S(self.s.get('y', 960))
        colar(q, im, x, yy, 0.7 + 0.3 * k, a)

class Escurecer(Elemento):
    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t) * clamp(self.k_in(t)) * self.s.get('forca', 0.45)
        if a <= 0: return
        q.alpha_composite(Image.new('RGBA', q.size, (18, 12, 8, int(255 * a))))

class Frota(Elemento):
    """Muitos navios no mapa, com eventos: mover, juntar, limpar de oeste para leste, sumir."""
    Z = 4
    def preparar(self):
        s = self.s
        rnd = random.Random(s.get('semente', 1))
        mapa = self.mapa
        regiao = s.get('regiao', 'mediterraneo')
        pts = []
        if 'pontos' in s:
            pts = [tuple(p) for p in s['pontos']]
        else:
            mask = Image.open(os.path.join(ASSETS, 'mediterraneo_h.png')) if regiao in ('mediterraneo',) else None
            zonas = Image.open(os.path.join(ASSETS, 'zonas_h.png')) if isinstance(regiao, dict) and 'zona' in regiao else None
            bb = s.get('caixa', [-6, 30, 37, 46.5])
            n = s.get('n', 60)
            mind = s.get('distancia_min', 0.75)
            tent = 0
            while len(pts) < n and tent < n * 400:
                tent += 1
                lon = rnd.uniform(bb[0], bb[2]); lat = rnd.uniform(bb[1], bb[3])
                x, y = mapa.proj(lon, lat)
                hx, hy = int(x / 2), int(y / 2)
                if mask is not None:
                    if not (0 <= hx < mask.width and 0 <= hy < mask.height) or mask.getpixel((hx, hy)) < 128:
                        continue
                    # longe da costa: confere vizinhos
                    ok = True
                    for ddx, ddy in ((8, 0), (-8, 0), (0, 8), (0, -8)):
                        if mask.getpixel((min(mask.width - 1, max(0, hx + ddx)), min(mask.height - 1, max(0, hy + ddy)))) < 128:
                            ok = False; break
                    if not ok: continue
                elif zonas is not None:
                    if zonas.getpixel((hx, hy)) != regiao['zona']:
                        continue
                if any(((lon - a) * mapa.cx) ** 2 + (lat - b) ** 2 < mind ** 2 for a, b in pts):
                    continue
                pts.append((lon, lat))
        self.pts = pts
        self.fase = [rnd.random() * 6.28 for _ in pts]
        self.espelho = [rnd.random() < 0.5 for _ in pts]
        ordem = list(range(len(pts))); rnd.shuffle(ordem)
        espalhar = s.get('espalhar', 1.2)
        self.t_ap = [self.t0 + espalhar * (ordem.index(i) / max(1, len(pts) - 1)) for i in range(len(pts))]
        self.eventos = []
        for ev in s.get('eventos', []):
            e = dict(ev); e['_t'] = self.L.tempo(ev['em'], self.cena)
            self.eventos.append(e)
            if ev['tipo'] in ('mover', 'juntar'):
                self.sfx.append((e['_t'], 'whoosh', 0.3))
        if s.get('som', 'pop') and len(pts) > 0:
            passos = min(10, len(pts))
            for i in range(passos):
                self.sfx.append((self.t0 + espalhar * i / passos, 'pop', 0.22))

    def estado(self, i, t):
        lon, lat = self.pts[i]; alfa = 1.0
        for e in self.eventos:
            te = e['_t']; dur = e.get('dur', 1.5)
            tipo = e['tipo']
            if tipo == 'mover':
                sel = e.get('so_leste_de');
                if sel is not None and lon < sel: continue
                k = ease_in_out((t - te) / dur)
                lon += e['desloc'][0] * k; lat += e['desloc'][1] * k
            elif tipo == 'juntar':
                if e.get('so_leste_de') is not None and self.pts[i][0] < e['so_leste_de']: continue
                k = ease_in_out((t - te - (i % 7) * 0.05) / dur)
                alvo = e['para']; r = e.get('raio', 0.8)
                ang = self.fase[i]; rr = r * (0.3 + 0.7 * ((i * 37) % 100) / 100)
                tx, ty = alvo[0] + math.cos(ang) * rr / self.mapa.cx, alvo[1] + math.sin(ang) * rr * 0.6
                lon, lat = lerp(lon, tx, k), lerp(lat, ty, k)
            elif tipo == 'limpar':
                a0, a1 = e.get('lon_de', -6), e.get('lon_ate', 20)
                if self.pts[i][0] <= a1:
                    frac = (self.pts[i][0] - a0) / max(0.1, a1 - a0)
                    tl = te + clamp(frac) * dur
                    alfa = min(alfa, 1 - clamp((t - tl) / 0.4))
            elif tipo == 'esmaecer':
                tb = self.L.tempo(e['ate'], self.cena) if e.get('ate') else te + dur
                kin = clamp((t - te) / 0.5); kout = clamp((t - tb) / 0.5)
                alfa = min(alfa, 1 - (1 - e.get('alfa', 0.3)) * kin * (1 - kout))
            elif tipo == 'sumir':
                sel = e.get('so_leste_de')
                if sel is not None and self.pts[i][0] < sel: continue
                alfa = min(alfa, 1 - clamp((t - te - (i % 9) * 0.06) / e.get('dur', 0.6)))
        return lon, lat, alfa

    def desenhar(self, t, q, d, cx, cam):
        a_glob = self.k_out(t)
        if a_glob <= 0: return
        tam = self.s.get('tam', 46) * (cam[2] ** 0.32)
        tipo = self.s.get('tipo_navio', 'pirata')
        for i in range(len(self.pts)):
            ka = clamp((t - self.t_ap[i]) / 0.35)
            if ka <= 0: continue
            lon, lat, alfa = self.estado(i, t)
            alfa *= a_glob
            if alfa <= 0.02: continue
            x, y = self.mapa.para_tela(cx, lon, lat)
            if x < -S(80) or x > S(1160) or y < -S(80) or y > S(2000): continue
            bob = math.sin(t * 2.2 + self.fase[i]) * S(2.5)
            im = navio_img(tipo, S(tam) * ease_back(ka, 2.5), 1.0, self.espelho[i])
            colar(q, im, x, y + bob, 1.0, alfa)

class Zonas(Elemento):
    """As 13 zonas de Pompeu, com aparecimento uma a uma, pulso e limpeza de oeste para leste."""
    Z = 3
    CORES = ['#e07a5f', '#f2cc8f', '#81b29a', '#a5a8d8', '#e5989b', '#9ad1d4', '#f4a261', '#b5838d', '#90be6d', '#cdb4db', '#ffd166', '#83c5be', '#f28482']
    def preparar(self):
        self.lab = Image.open(os.path.join(ASSETS, 'zonas_h.png'))
        self.masks = []
        for i in range(13):
            self.masks.append(self.lab.point(lambda v, z=i + 1: 255 if v == z else 0).filter(ImageFilter.GaussianBlur(1.2)))
        bordas = self.lab.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 0 else 0)
        med = Image.open(os.path.join(ASSETS, 'mediterraneo_h.png'))
        self.bordas = ImageChops.multiply(bordas, med.filter(ImageFilter.MinFilter(3)))
        self.cor_img = Image.new('RGB', self.lab.size, 0)
        for i, m in enumerate(self.masks):
            self.cor_img.paste(hexcor(self.CORES[i])[:3], (0, 0), m)
        self.t_zona = [self.L.tempo(self.s.get('em'), self.cena) + i * self.s.get('passo', 0.35) for i in range(13)]
        for tz in self.t_zona:
            self.sfx.append((tz, 'pop', 0.3))
        self.eventos = []
        for ev in self.s.get('eventos', []):
            e = dict(ev); e['_t'] = self.L.tempo(ev['em'], self.cena); self.eventos.append(e)
        self.sementes = self.mapa.meta['zonas_sementes']
        self._ultimo = None

    def alfas(self, t):
        al = []
        for i in range(13):
            a = clamp((t - self.t_zona[i]) / 0.35) * self.s.get('opacidade', 0.55)
            for e in self.eventos:
                te = e['_t']
                if e['tipo'] == 'pulsar':
                    k = clamp((t - te) / e.get('dur', 1.6))
                    if 0 < k < 1: a = min(0.95, a + 0.35 * math.sin(k * math.pi * 3) ** 2)
                elif e['tipo'] == 'limpar':
                    a0, a1 = e.get('lon_de', -6), e.get('lon_ate', 20)
                    lon = self.sementes[i][0]
                    if lon <= a1:
                        tl = te + clamp((lon - a0) / max(0.1, a1 - a0)) * e.get('dur', 3)
                        a *= 1 - clamp((t - tl) / 0.6)
            al.append(round(a * 40) / 40)
        return al

    def desenhar(self, t, q, d, cx, cam):
        ag = self.k_out(t)
        if ag <= 0: return
        al = [a * ag for a in self.alfas(t)]
        if max(al) <= 0.01: return
        chave = tuple(int(a * 100) for a in al)
        if self._ultimo and self._ultimo[0] == chave:
            camada = self._ultimo[1]
        else:
            alpha = Image.new('L', self.lab.size, 0)
            for i, a in enumerate(al):
                if a > 0.01:
                    alpha.paste(int(255 * a), (0, 0), self.masks[i])
            bord = self.bordas.point(lambda v: int(v * 0.9 * max(al)))
            camada = self.cor_img.convert('RGBA'); camada.putalpha(alpha)
            branco = Image.new('RGBA', self.lab.size, (255, 248, 230, 0)); branco.putalpha(bord)
            camada.alpha_composite(branco)
            self._ultimo = (chave, camada)
        x0, y0, vw, vh = cx
        box = (x0 / 2, y0 / 2, (x0 + vw) / 2, (y0 + vh) / 2)
        lay = camada.resize(q.size, Image.BILINEAR, box=box)
        q.alpha_composite(lay)

class Territorio(Elemento):
    """Camada do mapa (ex.: território romano). Tratada no fundo do quadro."""
    pass

TIPOS = {'titulo': Titulo, 'faixa': Faixa, 'rotulo': Rotulo, 'icone': Icone, 'seta': Seta, 'regua': Regua,
         'cartao': Cartao, 'grafico': Grafico, 'medalhao': Medalhao, 'pergaminho': Pergaminho, 'barras': Barras,
         'escurecer': Escurecer, 'frota': Frota, 'zonas': Zonas, 'territorio': Territorio, 'curtir': Curtir}

# ----------------------------------------------------------------- composição
class Video:
    def __init__(self, proj, linha):
        self.proj = proj; self.L = linha
        self.mapa = Mapa()
        self.elems = []
        for c in proj['cenas']:
            for e in c.get('elementos', []):
                cls = TIPOS.get(e['tipo'])
                if not cls:
                    die(f'Tipo de elemento desconhecido: {e["tipo"]}')
                self.elems.append(cls(e, c['id'], linha, self.mapa))
        self.elems.sort(key=lambda e: e.camada_z)
        # câmera
        self.cams = []
        for c in proj['cenas']:
            cam = c.get('camera')
            self.cams.append(tuple(cam) if cam else None)
        prev = None
        for i, cam in enumerate(self.cams):
            if cam is None:
                self.cams[i] = prev
            prev = self.cams[i]
        if self.cams[0] is None:
            die('A primeira cena precisa de "camera": [lon, lat, zoom].')
        self.empurrao = float(proj.get('empurrao_camera', 0.035))

    def camera(self, t):
        L = self.L; ordem = L.ordem
        i = 0
        for j, cid in enumerate(ordem):
            if t >= L.inicio[cid]:
                i = j
        def fim(j):  # estado no fim da cena j
            lon, lat, z = self.cams[j]
            return (lon, lat, z * (1 + self.empurrao))
        alvo = self.cams[i]
        T0 = L.inicio[ordem[i]]; T1 = L.fim_cena(ordem[i])
        dur_tr = float(self.proj['cenas'][i].get('transicao', 0.9))
        ini = fim(i - 1) if i > 0 else alvo
        if t < T0 + dur_tr and ini != alvo:
            k = ease_in_out((t - T0) / dur_tr)
            # zoom em escala log, com leve afastamento no meio para viagens longas
            z = math.exp(lerp(math.log(ini[2]), math.log(alvo[2]), k))
            dist = math.hypot((alvo[0] - ini[0]) * 0.766, alvo[1] - ini[1])
            z = z / (1 + min(0.5, dist / 40) * math.sin(k * math.pi))
            return (lerp(ini[0], alvo[0], k), lerp(ini[1], alvo[1], k), max(1.0, z))
        base_t = T0 + (dur_tr if ini != alvo else 0)
        k = clamp((t - base_t) / max(0.1, T1 - base_t))
        return (alvo[0], alvo[1], max(1.0, alvo[2] * (1 + self.empurrao * k)))

    def camadas_mapa(self, t):
        fixas, fades = [], []
        for e in self.elems:
            if isinstance(e, Territorio) and e.ativo(t):
                a = clamp(e.k_in(t)) * e.k_out(t)
                if a >= 0.999:
                    fixas.append(e.s['camada'])
                elif a > 0:
                    fades.append((e.s['camada'], a))
        return fixas, fades

    def quadro(self, t):
        cam = self.camera(t)
        fixas, fades = self.camadas_mapa(t)
        fundo, cx = self.mapa.render(cam, fixas, fades)
        q = fundo.convert('RGBA')
        d = ImageDraw.Draw(q)
        for e in self.elems:
            if not isinstance(e, Territorio) and e.ativo(t):
                e.desenhar(t, q, d, cx, cam)
                d = ImageDraw.Draw(q)
        self.legenda(t, q)
        q.alpha_composite(self.vinheta(q.size))
        return q.convert('RGB')

    _vin = None
    def vinheta(self, size):
        if Video._vin is None or Video._vin.size != size:
            w, h = size
            m = Image.new('L', (w // 8, h // 8), 0)
            dd = ImageDraw.Draw(m)
            for i in range(40):
                k = i / 40
                dd.rectangle((int(k * w / 8 * 0.18), int(k * h / 8 * 0.12), w // 8 - int(k * w / 8 * 0.18), h // 8 - int(k * h / 8 * 0.12)), fill=int(150 * (1 - k) ** 2.2))
            m = m.resize(size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(S(30)))
            v = Image.new('RGBA', size, (20, 12, 8, 0)); v.putalpha(m)
            Video._vin = v
        return Video._vin

    def legenda(self, t, q):
        if not self.proj.get('legendas', True):
            return
        # acha a cena e a palavra atual
        for cid in self.L.ordem:
            pal = self.L.palavras[cid]
            if not pal or t < pal[0][1] - 0.05 or t > pal[-1][2] + 0.35:
                continue
            blocos = self.blocos(cid)
            for b in blocos:
                if b[0][1] - 0.05 <= t <= b[-1][2] + 0.3 or (t < b[-1][2] + 0.3 and t >= b[0][1] - 0.05):
                    self.desenhar_bloco(q, b, t)
                    return

    _blocos = {}
    def blocos(self, cid):
        if cid not in self._blocos:
            pal = self.L.palavras[cid]; out = []; atual = []
            f = fonte('legenda', self.proj.get('tam_legenda', 66))
            dmed = ImageDraw.Draw(Image.new('L', (1, 1)))
            larg_max = S(self.proj.get('largura_legenda', 900))
            def largura(ws):
                return dmed.textlength(' '.join(w[0].upper() for w in ws), font=f)
            for w in pal:
                if atual and (len(atual) >= 3 or largura(atual + [w]) > larg_max):
                    out.append(atual); atual = []
                atual.append(w)
                if w[0][-1] in '.!?:;,' and len(atual) >= 2:
                    out.append(atual); atual = []
            if atual:
                if out and len(atual) == 1 and len(out[-1]) < 3 and largura(out[-1] + atual) <= larg_max:
                    out[-1].extend(atual)
                else:
                    out.append(atual)
            for i in range(len(out) - 1):
                nxt = out[i + 1][0][1]
                w, s_, e = out[i][-1]
                out[i][-1] = (w, s_, min(e, nxt - 0.02))
            self._blocos[cid] = out
        return self._blocos[cid]

    def desenhar_bloco(self, q, bloco, t):
        tam = self.proj.get('tam_legenda', 66)
        f = fonte('legenda', tam)
        y = S(self.proj.get('y_legenda', 1440))
        palavras = [w.upper() for w, s_, e in bloco]
        d = ImageDraw.Draw(q)
        larg = [d.textlength(p, font=f) for p in palavras]
        esp = d.textlength(' ', font=f)
        total = sum(larg) + esp * (len(palavras) - 1)
        lim = S(self.proj.get('largura_legenda', 900)) * 1.12
        if total > lim:  # palavra muito longa: reduz a fonte
            f = fonte('legenda', int(tam * lim / total))
            larg = [d.textlength(p, font=f) for p in palavras]; esp = d.textlength(' ', font=f)
            total = sum(larg) + esp * (len(palavras) - 1)
        x = S(540) - total / 2
        k = ease_back(clamp((t - bloco[0][1] + 0.05) / 0.18), 2.0)
        for (w, s_, e), p, lw in zip(bloco, palavras, larg):
            atual = s_ - 0.03 <= t < e + 0.02
            cor = (255, 214, 77) if atual else (255, 255, 255)
            dy = -S(6) if atual else 0
            d.text((x, y + dy + (1 - k) * S(20)), p, font=f, fill=cor, anchor='lm', stroke_width=int(S(9)), stroke_fill=(20, 14, 10))
            x += lw + esp

    def sfx(self):
        ev = []
        for e in self.elems:
            ev.extend(e.sfx)
        # whoosh nas viagens de câmera
        for i, cid in enumerate(self.L.ordem[1:], 1):
            if self.cams[i] != self.cams[i - 1]:
                ev.append((self.L.inicio[cid], 'whoosh', 0.4))
        return sorted([x for x in ev if x[0] is not None and 0 <= x[0] < self.L.total])

# ----------------------------------------------------------------- render paralelo
_V = None
def _init(proj, pasta, teste, escala):
    global _V, ESCALA, W, H
    ESCALA = escala; W, H = int(1080 * escala), int(1920 * escala)
    _V = Video(proj, Linha(proj, pasta, teste))

def _render_faixa(args):
    i0, i1, fps, pasta_q = args
    feitos = 0
    for i in range(i0, i1):
        p = os.path.join(pasta_q, f'{i:05d}.jpg')
        if os.path.exists(p):
            continue
        im = _V.quadro(i / fps)
        im.save(p + '.tmp.jpg', quality=93, subsampling=0)
        os.replace(p + '.tmp.jpg', p)
        feitos += 1
    return feitos

def tem_nvenc(ff):
    try:
        r = subprocess.run([ff, '-hide_banner', '-f', 'lavfi', '-i', 'color=c=black:s=256x256:d=0.2', '-c:v', 'h264_nvenc', '-f', 'null', '-'],
                           capture_output=True, timeout=60)
        return r.returncode == 0
    except Exception:
        return False

def montar_audio(ff, proj, pasta, linha, video, saida, teste):
    """Narração + efeitos + música (opcional), normalizado para Shorts."""
    entradas = []; filtros = []; rot = []
    n = 0
    for c in proj['cenas']:
        wav = os.path.join(pasta, 'audio', c['id'] + '.wav')
        if not os.path.exists(wav):
            continue
        entradas += ['-i', wav]
        ms = int(linha.inicio[c['id']] * 1000)
        filtros.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[n{n}]'); rot.append(f'[n{n}]'); n += 1
    narr = n
    if narr:
        filtros.append(f'{"".join(rot)}amix=inputs={narr}:normalize=0:dropout_transition=0,apad=whole_dur={linha.total:.3f},loudnorm=I=-15:TP=-1.5:LRA=9[narr]')
    else:
        filtros.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{linha.total:.3f}[narr]')
    rot2 = ['[narr]']
    vol_sfx = float(proj.get('volume_efeitos', 0.55))
    for (tt, nome, g) in video.sfx():
        arq = os.path.join(ASSETS, 'sfx', nome + '.wav')
        if not os.path.exists(arq):
            continue
        entradas += ['-i', arq]
        ms = int(tt * 1000)
        filtros.append(f'[{n}:a]volume={g * vol_sfx:.3f},adelay={ms}|{ms}[s{n}]'); rot2.append(f'[s{n}]'); n += 1
    musica = None
    md = os.path.join(pasta, 'musica')
    if os.path.isdir(md):
        for f in sorted(os.listdir(md)):
            if f.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg')):
                musica = os.path.join(md, f); break
    if musica:
        entradas += ['-stream_loop', '-1', '-i', musica]
        vm = float(proj.get('volume_musica', 0.09))
        filtros.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vm},atrim=0:{linha.total:.3f},afade=t=out:st={max(0, linha.total - 1.5):.3f}:d=1.5[m]'); rot2.append('[m]'); n += 1
    filtros.append(f'{"".join(rot2)}amix=inputs={len(rot2)}:normalize=0:dropout_transition=0,atrim=0:{linha.total:.3f},alimiter=limit=0.95[out]')
    graf = os.path.join(os.path.dirname(saida), 'audio_filtro.txt')
    open(graf, 'w', encoding='utf-8').write(';\n'.join(filtros))
    erro = ''
    for opcao in (['-/filter_complex', graf], ['-filter_complex_script', graf]):
        cmd = [ff, '-y', '-hide_banner', '-loglevel', 'error'] + entradas + opcao + ['-map', '[out]', '-ar', '48000', '-c:a', 'pcm_s16le', saida]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode == 0:
            return
        erro = r.stderr[-800:]
    print(erro)
    die('Falha ao montar o áudio.')

def instantes(spec, total):
    """'0.5,50%,fim' -> [0.5, total/2, quase o fim]. Segundos, porcentagem da duração ou 'fim'."""
    ts = []
    for parte in [p.strip() for p in spec.split(',') if p.strip()]:
        if parte == 'fim':
            t = total - 0.05
        elif parte.endswith('%'):
            t = total * float(parte[:-1]) / 100.0
        else:
            t = float(parte)
        ts.append(max(0.0, min(t, total - 0.05)))
    return ts

def desenhar_quadros(proj, pasta, spec):
    """Quadro-chave: desenha só os instantes pedidos, em 1080x1920, sem narração nem VoiceStudio."""
    linha = Linha(proj, pasta, teste=True)  # sem narração gravada, usa o tempo estimado pela fala
    video = Video(proj, linha)
    destino = os.path.join(pasta, 'quadro-chave')
    os.makedirs(destino, exist_ok=True)
    ts = instantes(spec, linha.total)
    for i, t in enumerate(ts, 1):
        progresso('quadros', feito=i - 1, total=len(ts))
        arq = os.path.join(destino, f'quadro_{i:02d}_{t:05.1f}s.png')
        video.quadro(t).convert('RGB').save(arq)
        log(f'Quadro {i}/{len(ts)}: {os.path.basename(arq)}')
    progresso('quadros', feito=len(ts), total=len(ts))
    progresso('pronto', arquivo=destino, quadros=len(ts))
    log(f'Pronto: {len(ts)} quadros em {destino}')

def opcao(args, nome):
    if nome not in args:
        return None
    i = args.index(nome)
    if i + 1 >= len(args):
        die(f'Falta o valor de {nome}.')
    return args[i + 1]

def main():
    global ESCALA, W, H, PROGRESSO
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    PROGRESSO = '--progresso-json' in args
    pasta = os.path.abspath(args[0])
    rapido = '--rapido' in args; so_narr = '--narracao' in args; teste = '--teste' in args
    cpu = teste or '--cpu' in args
    ate = opcao(args, '--ate')
    ate = float(ate) if ate is not None else None
    arq_proj = os.path.join(pasta, 'projeto.json')
    if not os.path.isfile(arq_proj):
        die(f'Não achei o projeto.json em {pasta}.')
    try:
        proj = json.load(open(arq_proj, encoding='utf-8'))
    except ValueError as e:
        die(f'O projeto.json não é um JSON válido: {e}')
    spec_quadros = opcao(args, '--quadros')
    if spec_quadros:
        desenhar_quadros(proj, pasta, spec_quadros); return
    ff = ffmpeg_bin()
    trabalho = os.path.join(pasta, '_teste') if teste else pasta  # o teste nunca toca nos arquivos de verdade
    render = os.path.join(trabalho, '_render')
    os.makedirs(render, exist_ok=True)
    if not teste:
        gerar_narracao(proj, pasta)
        # transcrição para sincronizar legenda e animações
        for c in proj['cenas']:
            wav = os.path.join(pasta, 'audio', c['id'] + '.wav'); tj = os.path.join(pasta, 'audio', c['id'] + '.json')
            if os.path.exists(wav) and not os.path.exists(tj):
                log(f'Sincronizando palavras {c["id"]}...')
                progresso('sincronizacao', mensagem=f'Sincronizando palavras {c["id"]}')
                try:
                    res = transcrever(wav, c['texto'])
                    json.dump(res, open(tj, 'w', encoding='utf-8'), ensure_ascii=False)
                except Exception as e:
                    log(f'  aviso: transcrição falhou ({e}); usando tempo estimado')
        if so_narr:
            log('Narração pronta.')
            progresso('pronto', arquivo=os.path.join(pasta, 'audio')); return
    escala = 0.5 if rapido else 1.0
    fps = 15 if rapido else int(proj.get('fps', 30))
    ESCALA = escala; W, H = int(1080 * escala), int(1920 * escala)
    linha = Linha(proj, pasta, teste)
    video = Video(proj, linha)
    total = linha.total if ate is None else min(ate, linha.total)
    nq = int(math.ceil(total * fps))
    log(f'Duração: {linha.total:.1f} s · {nq} quadros · {W}x{H} @ {fps}')
    tag = f'{W}x{H}_{fps}'
    pasta_q = os.path.join(render, 'quadros_' + tag)
    # invalida os quadros se o projeto ou a narração mudaram
    assinatura = json.dumps([proj, {k: round(v, 3) for k, v in linha.inicio.items()}, round(linha.total, 3),
                             os.path.getmtime(os.path.abspath(__file__))], sort_keys=True, ensure_ascii=False)
    sig_arq = os.path.join(pasta_q, 'assinatura.txt')
    if os.path.isdir(pasta_q) and (not os.path.exists(sig_arq) or open(sig_arq, encoding='utf-8').read() != assinatura):
        shutil.rmtree(pasta_q, ignore_errors=True)
    os.makedirs(pasta_q, exist_ok=True)
    open(sig_arq, 'w', encoding='utf-8').write(assinatura)
    nproc = max(1, min(int(proj.get('processos', 0)) or (cpu_count() - 1), 8))
    fatias = []
    passo = max(10, nq // (nproc * 6))
    for i in range(0, nq, passo):
        fatias.append((i, min(nq, i + passo), fps, pasta_q))
    t0 = time.time()
    ja = sum(1 for i in range(nq) if os.path.exists(os.path.join(pasta_q, f'{i:05d}.jpg')))
    feitos = ja
    log(f'Desenhando os quadros com {nproc} processos...')
    progresso('quadros', feito=ja, total=nq, retomado=ja > 0)
    with Pool(nproc, initializer=_init, initargs=(proj, pasta, teste, escala)) as pool:
        for n in pool.imap_unordered(_render_faixa, fatias):
            feitos += n
            el = time.time() - t0
            ritmo = (feitos - ja) / max(1, el)
            falta = (nq - feitos) / max(0.1, ritmo)
            log(f'  {feitos}/{nq} quadros ({ritmo:.1f}/s, falta ~{falta / 60:.1f} min)')
            progresso('quadros', feito=feitos, total=nq, falta_s=round(falta))
    log('Montando o áudio...')
    progresso('audio', mensagem='Montando o áudio')
    aud = os.path.join(render, 'audio_final.wav')
    montar_audio(ff, proj, pasta, linha, video, aud, teste)
    nome = proj.get('arquivo_saida', 'short.mp4')
    if rapido:
        nome = nome.replace('.mp4', '_previa.mp4')
    saida = os.path.join(trabalho, nome)
    log('Codificando o vídeo...')
    progresso('codificacao', mensagem='Codificando o vídeo')
    nv = (not rapido) and (not cpu) and tem_nvenc(ff)
    if not rapido and not cpu and not nv:
        log('Aviso: NVENC indisponível; codificando pela CPU (mais lento).')
        progresso('aviso', mensagem='NVENC indisponível; codificando pela CPU')
    venc = (['-c:v', 'h264_nvenc', '-preset', 'p7', '-tune', 'hq', '-rc', 'vbr', '-cq', '18', '-b:v', '0', '-spatial-aq', '1', '-profile:v', 'high']
            if nv else ['-c:v', 'libx264', '-preset', 'medium' if not rapido else 'veryfast', '-crf', '17' if not rapido else '23', '-profile:v', 'high'])
    cmd = [ff, '-y', '-hide_banner', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(pasta_q, '%05d.jpg'), '-i', aud,
           '-frames:v', str(nq)] + venc + ['-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', '-movflags', '+faststart', saida]
    r = subprocess.run(cmd)
    if r.returncode != 0 and nv:
        log('NVENC falhou, usando a CPU...')
        progresso('aviso', mensagem='NVENC falhou; codificando pela CPU')
        cmd = [x for x in cmd]
        i = cmd.index('h264_nvenc'); cmd[i - 1:i + 15] = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-profile:v', 'high']
        r = subprocess.run(cmd)
    if r.returncode != 0:
        die('Falha ao codificar o vídeo.')
    # legenda em .srt (para subir no YouTube, opcional)
    srt = []
    n = 1
    for cid in linha.ordem:
        for b in video.blocos(cid):
            def ts(x):
                h_ = int(x // 3600); m_ = int(x % 3600 // 60); s_ = x % 60
                return f'{h_:02d}:{m_:02d}:{s_:06.3f}'.replace('.', ',')
            srt.append(f'{n}\n{ts(b[0][1])} --> {ts(b[-1][2] + 0.2)}\n{" ".join(w for w, s, e in b)}\n'); n += 1
    open(os.path.join(trabalho, 'legendas.srt'), 'w', encoding='utf-8').write('\n'.join(srt))
    if not rapido and '--manter-quadros' not in args:
        shutil.rmtree(pasta_q, ignore_errors=True)  # libera espaço (os quadros ocupam ~2 GB)
    log(f'Pronto: {saida} ({total:.1f} s)')
    progresso('pronto', arquivo=saida, duracao=round(total, 2))

if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # todo erro precisa chegar ao painel como evento
        import traceback
        traceback.print_exc()
        die(f'Erro inesperado no motor: {type(e).__name__}: {e}')
