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
  python mapa_shorts.py "pasta do short" --capa S05 a base da capa (tarefa 47): o quadro da cena S05 (ou de um
                                                    instante, em segundos) sem a legenda, em capa-base.png
  python mapa_shorts.py "pasta do short" --revisao  folhas de contato de todas as cenas e o relatório do que estraga
                                                    o vídeo (painéis que se cobrem, palavra fora da fala, régua que não
                                                    se lê, painel que não sai), em quadro-chave/revisao/

Opções extras:
  --ate N            renderiza só os primeiros N segundos
  --cpu              codifica pela CPU mesmo com placa NVIDIA
  --progresso-json   além do log, imprime eventos "@@ {json}" (fase, feito, total, mensagem) para o painel
  --manter-quadros   não apaga os quadros JPEG depois de codificar

Precisa de: Python 3.10+, Pillow e FFmpeg. A narração usa a API local do VoiceStudio.
"""
import sys as _sys
# 11/11: a saída do motor é sempre UTF-8, que é como o painel lê. No Windows, a saída por cano usava o padrão antigo (cp1252),
# e o caminho com emoji ("a pé 🚶🌍") derrubava o motor no fim do quadro-chave; rodando pelo terminal, vale o mesmo.
for _fluxo in (_sys.stdout, _sys.stderr):
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
import difflib, json, math, os, random, re, shutil, subprocess, sys, time, unicodedata, urllib.request, uuid, wave, zlib
from multiprocessing import Pool, cpu_count
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance, ImageOps

MOTOR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(MOTOR, 'assets')
FONTES = os.path.join(MOTOR, 'fontes')
sys.path.insert(0, os.path.dirname(MOTOR))
import marca_dagua  # noqa: E402  (tarefa 41: a marca d'água do canal, a mesma dos três motores)
VOICESTUDIO = os.environ.get('TAVARES_VOICESTUDIO', 'http://127.0.0.1:3900')  # os testes apontam para um de mentira

W, H, FPS = 1080, 1920, 30
# Tarefa 98, o 3.0 (o vídeo longo deitado): o tamanho da tela vem do formato do projeto. BASE_W x BASE_H é a tela em pixels
# de medida (a que S() converte), MEIO_X o meio dela; em pé, os Shorts, são os números de sempre.
FORMATOS = {'em_pe': (1080, 1920), 'deitado': (1920, 1080)}
BASE_W, BASE_H = FORMATOS['em_pe']
MEIO_X = BASE_W // 2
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

def usar_formato(proj):
    """Tarefa 98: a tela do projeto: "formato": "deitado" é 1920x1080 (o vídeo longo do 3.0); sem ele, a tela em pé."""
    global BASE_W, BASE_H, MEIO_X, W, H, TELA, LARGURA_UTIL, MINIATURA
    BASE_W, BASE_H = FORMATOS['deitado' if proj.get('formato') == 'deitado' else 'em_pe']
    MEIO_X = BASE_W // 2
    W, H = int(BASE_W * ESCALA), int(BASE_H * ESCALA)
    TELA = (0, 0, BASE_W, BASE_H)
    LARGURA_UTIL = BASE_W - 120
    MINIATURA = (360, 640) if BASE_H > BASE_W else (640, 360)

def deitado():
    return BASE_W > BASE_H

def Y(v):
    """Tarefa 98: uma altura pensada na tela em pé (1920) na tela de agora: a mesma em pé, proporcional deitada."""
    return v if BASE_H == 1920 else v * BASE_H / 1920

Y_LEGENDA_DEITADA = 940  # px de 1080: a legenda perto do pé da tela, como nos vídeos longos

def S(v):
    """Converte medida de tela (pensada em 1080x1920) para a resolução atual."""
    return v * ESCALA

_fontes = {}
ARQUIVOS_DAS_FONTES = {'titulo': 'Cinzel-Black.ttf', 'faixa': 'Cinzel-Bold.ttf', 'legenda': 'Montserrat-Black.ttf',
                       'texto': 'Montserrat-ExtraBold.ttf', 'leve': 'Montserrat-SemiBold.ttf',
                       'ano': 'EBGaramond.ttf'}  # tarefa 115: o ano da linha do tempo do modo história
PESOS_VARIAVEIS = {'EBGaramond.ttf': 600}  # a letra variável sai no peso do eixo (a EB Garamond vai de 400 a 800)

def fonte(nome, tam):
    tam = max(6, int(round(S(tam))))
    k = (nome, tam)
    if k not in _fontes:
        arq = ARQUIVOS_DAS_FONTES[nome]
        _fontes[k] = ImageFont.truetype(os.path.join(FONTES, arq), tam)
        if arq in PESOS_VARIAVEIS:
            _fontes[k].set_variation_by_axes([PESOS_VARIAVEIS[arq]])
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

# 17/11 (o vídeo 16 do Lupa no Mapa; pedido do Wedson: "gera frase por frase isolada e depois junta"): cada cena sai do
# VoiceStudio sozinha e inteira. A narração em blocos da tarefa 36 cortava o áudio no silêncio curto de dentro da palavra
# (o "das" de "caídas", o "pa" de "mapa"), e o pedaço ia para a cena seguinte com a pausa errada junto.
MARGEM_DO_CORTE = 0.1  # s de silêncio que fica antes da fala quando o som solto do começo sai

def sintetizar(voz, texto):
    return vs_request('/v1/audio/speech', {'model': voz.get('modelo', 'omnivoice'), 'input': texto, 'voice': voz['perfil'],
                                           'response_format': 'wav', 'language': voz.get('idioma', 'pt'),
                                           'speed': voz.get('velocidade', 1.0), 'num_step': voz.get('num_step', 32)})

def para_a_voz(texto, pronuncia):
    """O texto como a voz lê: cada nome do "pronuncia" do projeto ({"Arles": "Árlis"}) trocado pela grafia de pronúncia,
    palavra inteira. Só a voz usa; o texto, a legenda e o roteiro ficam com a grafia certa (Short 06: a legenda saiu
    "ÁRLIS")."""
    for certo, como_le in (pronuncia or {}).items():
        texto = re.sub(r'(?<!\w)' + re.escape(certo) + r'(?!\w)', como_le, texto, flags=re.IGNORECASE)
    return texto

def ler_wav(caminho):
    with wave.open(caminho, 'rb') as w:
        params = w.getparams(); dados = w.readframes(w.getnframes())
    return params, dados

COMECO_SOLTO_ATE_S = 1.6  # s: o começo da fala que passa disso não é som solto, é a transcrição que errou
PROCURA_DO_COMECO = 3      # a primeira palavra do texto tem de estar entre as 3 primeiras ouvidas

def parecida(a, b):
    """A palavra do texto e a ouvida: iguais, ou quase ("Karl" e "Carl", "Búxbi" e "Buxby")."""
    return a == b or (len(a) >= 3 and len(b) >= 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.75)

def comeco_da_fala(fala, palavras):
    """Onde a fala do texto começa no áudio (s), ou None para não mexer. A voz às vezes solta um som antes da primeira
    palavra (o "1" e o "Um" do vídeo 01 do Lupa no Mapa, em 11/11) ou demora a começar (1,4 s na S05). A transcrição mostra
    onde está a primeira palavra do texto; só vale se ela estiver entre as 3 primeiras ouvidas."""
    esperadas = [norm(p) for p in fala.split() if norm(p)][:PROCURA_DO_COMECO]
    ouvidas = [(norm(w.get('word', '')), float(w.get('start', 0))) for w in palavras if norm(w.get('word', ''))]
    for i, (ouvida, inicio) in enumerate(ouvidas[:PROCURA_DO_COMECO]):
        if any(parecida(ouvida, e) for e in esperadas):
            return inicio if (i > 0 or inicio > 0.35) and inicio <= COMECO_SOLTO_ATE_S else None
    return None

def sem_o_som_solto(audio, fala, pasta):
    """A cena narrada sozinha, sem o som solto antes da primeira palavra (pela transcrição). Na dúvida, fica como veio."""
    tmp = os.path.join(pasta, 'audio', '_conferir.wav')
    try:
        open(tmp, 'wb').write(audio)
        inicio = comeco_da_fala(fala, transcrever(tmp, fala).get('words') or [])
        if inicio is None:
            return audio
        params, dados = ler_wav(tmp)
        gravar_trecho(tmp, params, dados, max(0.0, inicio - MARGEM_DO_CORTE), params.nframes / params.framerate)
        log(f'  o som solto antes da fala ({inicio:.2f} s) saiu')
        return open(tmp, 'rb').read()
    except Exception:  # noqa: BLE001 - sem a transcrição, a cena fica como veio
        return audio
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

def gravar_trecho(caminho, params, dados, t0, t1):
    """O pedaço [t0, t1] do WAV, sem o silêncio além da margem nas pontas e com 10 ms de fade (o corte não estala)."""
    import array
    taxa, canais = params.framerate, params.nchannels
    amostras = array.array('h'); amostras.frombytes(dados)
    i0, i1 = int(t0 * taxa) * canais, min(len(amostras), int(t1 * taxa) * canais)
    trecho = amostras[i0:i1]
    limiar = max(200, max((abs(v) for v in trecho), default=0) * 0.03)
    falados = [k for k in range(0, len(trecho), canais) if abs(trecho[k]) > limiar]
    if falados:
        m = int(MARGEM_DO_CORTE * taxa) * canais
        trecho = trecho[max(0, falados[0] - m):min(len(trecho), falados[-1] + canais + m)]
    fade = int(0.01 * taxa)
    n = len(trecho) // canais
    for k in range(min(fade, n)):
        g = k / fade
        for c in range(canais):
            trecho[k * canais + c] = int(trecho[k * canais + c] * g)
            trecho[(n - 1 - k) * canais + c] = int(trecho[(n - 1 - k) * canais + c] * g)
    with wave.open(caminho, 'wb') as w:
        w.setnchannels(canais); w.setsampwidth(params.sampwidth); w.setframerate(taxa)
        w.writeframes(trecho.tobytes())

# 01/12 (o vídeo 19 do Lupa no Mapa, a voz nova no VoxCPM2): o painel só mostrava "HTTPError: HTTP Error 500". O
# VoiceStudio guarda uma cópia do motor da voz para a tela dele e outra para a API; com a da tela ainda carregada (ela fica
# 5 minutos depois da última geração), a do painel não coube na memória e caiu ao carregar ("voxcpm2 sidecar closed pipe
# mid-generate. Last stderr: ..."). O "closed pipe" diz só que o motor da voz caiu; o resto (o fim do log dele) fica fora.
MOTOR_DA_VOZ_CAIU, LOG_DO_MOTOR_DA_VOZ = 'closed pipe', '. Last stderr'

def erro_da_fala(cena, e):
    """O motivo que o VoiceStudio deu para não narrar a cena, para o painel mostrar (e o log guardar)."""
    try:
        texto = e.read().decode('utf-8', 'replace')
    except Exception:
        texto = ''
    try:
        corpo = json.loads(texto)
        motivo = corpo['error']['message'] if isinstance(corpo.get('error'), dict) else corpo.get('detail')
    except Exception:
        motivo = texto
    motivo = str(motivo or e.reason).split(LOG_DO_MOTOR_DA_VOZ)[0].strip()[:300]
    log(f'Resposta do VoiceStudio (erro {e.code}): {motivo}')
    if MOTOR_DA_VOZ_CAIU in motivo:
        return (f'O VoiceStudio não conseguiu narrar a {cena}: o motor da voz dele caiu ("{motivo}"). Isso costuma acontecer '
                'quando o motor ainda está carregado por uma geração feita na tela do VoiceStudio (ele fica 5 minutos depois '
                'da última) e não sobra memória para a cópia do painel. Espere uns 5 minutos sem gerar nada pela tela, ou '
                'feche e abra o VoiceStudio, e clique em Tentar de novo: as frases já narradas ficam.')
    return f'O VoiceStudio não conseguiu narrar a {cena} (erro {e.code}): {motivo}'

def gerar_narracao(proj, pasta):
    """Narra as cenas sem áudio, uma a uma: cada frase sai sozinha e inteira, sem corte, e o motor põe as pausas entre
    elas (a Linha conta da última palavra de uma cena à primeira da seguinte)."""
    voz = proj['voz']
    fala_de = lambda c: para_a_voz(c.get('fala', c['texto']), proj.get('pronuncia'))
    os.makedirs(os.path.join(pasta, 'audio'), exist_ok=True)
    faltam = [c for c in proj['cenas'] if not os.path.exists(os.path.join(pasta, 'audio', c['id'] + '.wav'))]
    if not faltam:
        return
    try:
        vs_request('/health', timeout=8)
    except Exception:
        die('O VoiceStudio não está respondendo. Abra o VoiceStudio e espere aparecer "Motor pronto".')
    for feitas, c in enumerate(faltam):
        log(f'Narração {c["id"]} ({feitas + 1}/{len(faltam)})...')
        progresso('narracao', feito=feitas, total=len(faltam), mensagem=f'Narração {c["id"]}')
        try:
            falado = sintetizar(voz, fala_de(c))
        except urllib.error.HTTPError as e:
            die(erro_da_fala(c['id'], e))
        audio = sem_o_som_solto(falado, fala_de(c), pasta)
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

# Tarefa 118a (16/11, o vídeo 10, aos 1:13: "as falas se misturaram"): o reconhecedor resumiu "quilômetro quadrado" como
# "km²" e marcou o fim da fala 0,38 s antes do real; a cena seguinte entrou em cima. No Atlas novo, o começo e o fim da
# fala vêm do som de verdade: o primeiro e o último trecho de 10 ms acima de VOZ_ABAIXO_DO_PICO dB do pico da fala.
VOZ_ABAIXO_DO_PICO = 35.0
_voz_no_wav = {}

def voz_no_wav(caminho):
    """(começo, fim) da voz no WAV, em segundos, ou None se o arquivo não der para ler."""
    if caminho in _voz_no_wav:
        return _voz_no_wav[caminho]
    res = None
    try:
        with wave.open(caminho) as w:
            taxa, canais, larg = w.getframerate(), w.getnchannels(), w.getsampwidth()
            bruto = w.readframes(w.getnframes())
        tipo = {2: np.int16, 4: np.int32}.get(larg)
        if tipo is not None:
            x = np.frombuffer(bruto, tipo).astype(np.float64)
            if canais > 1:
                x = x[: len(x) // canais * canais].reshape(-1, canais).mean(axis=1)
            passo = max(1, taxa // 100)
            n = len(x) // passo
            if n:
                db = 20 * np.log10(np.sqrt((x[: n * passo].reshape(n, passo) ** 2).mean(axis=1)) + 1e-9)
                acima = np.nonzero(db > db.max() - VOZ_ABAIXO_DO_PICO)[0]
                if len(acima) and db.max() > 20:  # o WAV mudo não tem voz para medir
                    # números do Python: o numpy chegava ao filtro do globo do PIL, que compara o raio com (0, 0)
                    res = (float(acima[0] * passo / taxa), float((acima[-1] + 1) * passo / taxa))
    except (OSError, EOFError, wave.Error, ValueError):
        res = None
    _voz_no_wav[caminho] = res
    return res

# ----------------------------------------------------------------- linha do tempo
class Linha:
    def __init__(self, proj, pasta, teste=False):
        self.proj = proj; self.pasta = pasta
        self.cenas = proj['cenas']
        self.ff = None  # só procura o FFmpeg se precisar medir uma narração
        self.inicio = {}; self.dur = {}; self.palavras = {}
        t = float(proj.get('respiro_inicial', 0.0 if proj.get('tema') == 'atlas2' else 0.25))  # tarefa 91
        gap = float(proj.get('pausa_entre_cenas', 0.12))
        # tarefa 116a: no Atlas novo, o buraco entre as falas é contado da última palavra de uma cena à primeira da
        # seguinte (o "pausa_depois" da cena é esse tempo total); fora dele, as cenas seguem uma depois da outra, como antes
        historia = bool(proj.get('historia')) and proj.get('tema') == 'atlas2'
        ultima_palavra, fim_da_fala = None, t
        for i_cena, c in enumerate(self.cenas):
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
            relativas = alinhar(c['texto'], d, trans)
            voz = voz_no_wav(wav) if historia and os.path.exists(wav) else None  # tarefa 118a
            comeco = min(relativas[0][1], voz[0]) if voz and relativas else (relativas[0][1] if relativas else 0.0)
            if historia and ultima_palavra is not None and relativas:
                buraco = buraco_da_historia(self.cenas[i_cena - 1])
                t = ultima_palavra + buraco - comeco
            self.inicio[cid] = t; self.dur[cid] = d
            self.palavras[cid] = [(w, t + s, t + e) for (w, s, e) in relativas]
            if historia:
                fim = max(relativas[-1][2], voz[1]) if voz and relativas else (relativas[-1][2] if relativas else d)
                ultima_palavra = t + fim
                fim_da_fala = t + d
                t += d
            else:
                t += d + gap + float(c.get('pausa_depois', 0))
        self.total = (fim_da_fala if historia else t) + float(proj.get('respiro_final', 0.9))
        ultima = self.palavras[self.cenas[-1]['id']] if self.cenas else []
        if proj.get('laco') and ultima:  # 12/11: no laço, o vídeo acaba logo depois da última palavra falada
            fim_da_voz = ultima_palavra if historia and ultima_palavra is not None else ultima[-1][2]  # 118a
            self.total = min(self.total, fim_da_voz + RESPIRO_DO_LACO)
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
            if (cid, ref) not in AVISOS_DE_TEMPO:
                log(f'  aviso: palavra "{palavra}" não achada na cena {cid}; usando o início da cena')
            AVISOS_DE_TEMPO.add((cid, ref))
        return self.inicio[cid] + off

    def fim_da_palavra(self, ref, cena_atual=None):
        """Quando a palavra de uma referência ("S03:fome", ":180") termina na fala, ou None (sem palavra ou não achada)."""
        m = re.match(r'^(S\d+[a-z]?)?:([^+\-]+?)(?:[+\-][\d.]+)?$', str(ref or '').strip())
        if not m or m.group(2) == 'fim':
            return None
        cid = m.group(1) or cena_atual
        alvo = norm(m.group(2))
        return next((e for w, s, e in self.palavras.get(cid, []) if norm(w).startswith(alvo)), None)

# ----------------------------------------------------------------- mapa
class Mapa:
    def __init__(self):
        self.meta = json.load(open(os.path.join(ASSETS, 'mapa_meta.json')))
        m = self.meta
        self.k = m['k']; self.cx = m['cx']; self.lon0 = m['lon0']; self.lat1 = m['lat1']
        self.k_zoom = self.k  # tarefa 53: o k que dá o sentido do zoom (no satélite, a base pode ter menos resolução)
        base = Image.open(os.path.join(ASSETS, 'mapa_base.jpg')).convert('RGB')
        self.BW, self.BH = base.size
        self.niveis = {1: base, 2: base.reduce(2), 3: base.reduce(3)}
        self.camadas = {}
        self.variantes = {}

    def proj(self, lon, lat):
        return ((lon - self.lon0) * self.cx * self.k, (self.lat1 - lat) * self.k)

    def proj_pergaminho(self, lon, lat):
        """O ponto na base do pergaminho, onde estão as máscaras do mar e das zonas (tarefa 53: no satélite também)."""
        m = getattr(self, '_pergaminho', None) or self.meta
        return ((lon - m['lon0']) * m['cx'] * m['k'], (m['lat1'] - lat) * m['k'])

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
        vw = 3.0 * BASE_W / zoom; vh = 3.0 * BASE_H / zoom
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

# ----------------------------------------------------------------- tema satélite (tarefa 53)
# Pedido do Wedson em 10/11 (com uma imagem do Brasil em satélite, contorno branco com brilho): "quero o globo com esse
# nível no começo; se começar moderno, tem que ser moderno no Short todo; não esqueça o globo animado". O projeto com
# "tema": "satelite" usa o mundo como a NASA fotografou (Blue Marble com relevo e batimetria) no globo e no mapa plano,
# do mundo inteiro, com as fronteiras finas dos países e dos estados. Ver scripts/gerar_satelite.py.
SATELITE = os.path.join(ASSETS, 'satelite')
# tarefa 59: o "atlas" é o satélite com os países pintados (o visual do GeoGlobeTales, do canal Lupa no Mapa): a mesma
# base, o mesmo globo no espaço; o elemento "pintar" só vale nele
SATELITES = ('satelite', 'atlas', 'atlas2')
# tarefa 87 (13/11, pedido do Wedson: "crie um novo visual, Atlas 2.0 [...] não pode se perder nada do que tem o outro"): o
# Atlas 2.0 é o Atlas inteiro (os elementos, as cores, a legenda, os sons, o laço) num globo só (ver MapaGlobo)
ATLAS = ('atlas', 'atlas2')
SAT_COLUNAS, SAT_LINHAS, SAT_LADO, SAT_PX_GRAU = 8, 4, 2700, 60.0  # 21600x10800 em blocos, 60 px por grau
K_DO_ZOOM = 84.6       # px do mapa base por grau no zoom 1, o mesmo do pergaminho: o zoom quer dizer o mesmo nos dois temas
BASE_MAXIMA = 9000     # px: a base maior que isso perde resolução (o vídeo que vai de um continente a outro)
_FRONTEIRAS = None

def fronteiras():
    """As fronteiras do satélite, com os apelidos (11/11): o nome do Brasil e o inglês que o Natural Earth não tinha ("Irã",
    "EUA", "Alaska"). O painel lê o mesmo arquivo (servidor/projeto_mapa.py), para os dois aceitarem os mesmos nomes."""
    global _FRONTEIRAS
    if _FRONTEIRAS is None:
        f = json.load(open(os.path.join(SATELITE, 'fronteiras.json'), encoding='utf-8'))
        arq = os.path.join(SATELITE, 'apelidos.json')
        extra = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else {}
        f['nomes'] = {**extra.get('paises', {}), **f['nomes']}
        f['apelidos_estados'] = extra.get('estados', {})
        _FRONTEIRAS = f
    return _FRONTEIRAS

def chave_de_nome(nome):
    return unicodedata.normalize('NFKD', str(nome)).encode('ascii', 'ignore').decode().lower().strip()

def aneis_de(pais=None, estado=None):
    """Os contornos de um país ("Brasil", "Brazil" ou "BRA") ou de um estado ("Bahia"; com o país, quando o nome se
    repete). None se não existir."""
    f = fronteiras()
    codigo = f['nomes'].get(chave_de_nome(pais)) if pais else None
    if estado:
        alvo = chave_de_nome(estado)
        canonico = f['apelidos_estados'].get(alvo, '')  # "alaska" -> "USA:alasca"
        if canonico in f['estados']:
            e = f['estados'][canonico]
            return e['aneis'] if codigo is None or e['pais'] == codigo else None
        achados = [e for k, e in f['estados'].items() if k.split(':', 1)[1] == alvo and (codigo is None or e['pais'] == codigo)]
        return achados[0]['aneis'] if achados else None
    return f['paises'][codigo]['aneis'] if codigo else None

def cameras_do_projeto(proj):
    cams, atual = [], None
    for c in proj['cenas']:
        atual = tuple(c['camera']) if c.get('camera') else atual
        if atual:
            cams.append(atual)
    return cams

def regiao_das_cameras(proj):
    """As câmeras das cenas e os pontos das linhas que a câmera segue (tarefa 62): a base do satélite tem de cobrir os
    lugares por onde a câmera passa, não só os enquadramentos das cenas."""
    cams = cameras_do_projeto(proj)
    zoom_de = {}
    atual = None
    for c in proj['cenas']:
        atual = c.get('camera') or atual
        for e in c.get('elementos', []):
            if isinstance(e, dict) and e.get('tipo') == 'linha' and e.get('seguir') and atual:
                z = e['seguir'] if isinstance(e['seguir'], (int, float)) and not isinstance(e['seguir'], bool) else atual[2]
                cams += [(float(p[0]), float(p[1]), float(z)) for p in e.get('pontos', []) if not isinstance(p, dict)]
    return cams

LONGE_DO_GLOBO = 45.0  # graus: no Atlas, a viagem mais longa que isso vai pelo globo (afasta, gira e aproxima)

def viagem_da_camera(ini, alvo, transicao=0.9, atlas=False, dada=False, sem_globo=False):
    """A viagem da câmera entre duas cenas: a duração, quanto ela se afasta no meio e se vai pelo globo. Fora do Atlas,
    a de sempre (0,9 s, quase sem afastar). No Atlas (pedido do Wedson em 11/11: "quando for mostrar um ponto em outro
    lugar do mapa, deve ser mais devagar, com o globo se distanciando e depois se aproximando"), demora conforme a
    distância e se afasta mais; muito longe, vai pelo globo. `sem_globo` (tarefa 122): a de longe que não coube no globo
    vai pelo mapa, afastando como as outras."""
    if not atlas:
        dist = math.hypot((alvo[0] - ini[0]) * 0.766, alvo[1] - ini[1])
        return {'dur': transicao, 'afasta': min(0.5, dist / 40), 'globo': False}
    if abs(alvo[0] - ini[0]) > 180 and not sem_globo:  # tarefa 65: pela linha de data (o Bering), no mapa plano seria o
        dist = distancia_graus(ini, alvo)  # mundo inteiro; vai pelo globo, no tempo da distância de verdade
        return {'dur': clamp(2.2 + dist / 90, 2.2, 3.6), 'afasta': 0.0, 'globo': True}
    dist = distancia_no_mapa(ini, alvo)
    if dist > LONGE_DO_GLOBO and not sem_globo:
        return {'dur': clamp(2.2 + dist / 90, 2.2, 3.6), 'afasta': 0.0, 'globo': True}
    if dist < 1.0:
        return {'dur': transicao, 'afasta': min(0.5, dist / 40), 'globo': False}
    return {'dur': transicao if dada else clamp(0.9 + dist / 18, 0.9, 2.6), 'afasta': min(2.5, dist / 12), 'globo': False}

def recorte_do_mundo(lon0, lon1, lat0, lat1):
    """O pedaço do mundo entre as longitudes e latitudes (60 px por grau), lendo só os blocos dele."""
    x0, x1 = int((lon0 + 180) * SAT_PX_GRAU), int(math.ceil((lon1 + 180) * SAT_PX_GRAU))
    y0, y1 = int((90 - lat1) * SAT_PX_GRAU), int(math.ceil((90 - lat0) * SAT_PX_GRAU))
    saida = Image.new('RGB', (x1 - x0, y1 - y0))
    for linha in range(y0 // SAT_LADO, (y1 - 1) // SAT_LADO + 1):
        for coluna in range(x0 // SAT_LADO, (x1 - 1) // SAT_LADO + 1):
            bloco = Image.open(os.path.join(SATELITE, 'blocos', f'b_{linha}_{coluna}.jpg'))
            saida.paste(bloco, (coluna * SAT_LADO - x0, linha * SAT_LADO - y0))
    return saida

class MapaSatelite(Mapa):
    """O mapa plano do tema satélite: a base é montada para a região que as câmeras do vídeo mostram (com folga), na
    mesma projeção do pergaminho (x = longitude x cos(latitude do meio) x k; y = latitude x k), e por cima vão as
    fronteiras finas, desenhadas a cada quadro (ficam nítidas em qualquer zoom). O território do pergaminho (camada
    roma_67ac) é levado para esta projeção."""
    def __init__(self, proj):
        cams = regiao_das_cameras(proj)  # tarefa 62: e as rotas que a câmera segue
        self.cx = max(0.35, math.cos(math.radians(sum(c[1] for c in cams) / len(cams))))
        lons, lats = [], []
        for lon, lat, zoom in cams:
            meia_l = 3.0 * BASE_W / zoom / 2 / (self.cx * K_DO_ZOOM) * 1.3
            meia_a = 3.0 * BASE_H / zoom / 2 / K_DO_ZOOM * 1.3
            lons += [lon - meia_l, lon + meia_l]; lats += [lat - meia_a, lat + meia_a]
        lon0, lon1 = max(-180.0, min(lons)), min(180.0, max(lons))
        lat0, lat1 = max(-85.0, min(lats)), min(85.0, max(lats))
        lon0, lat1 = math.floor(lon0 * SAT_PX_GRAU) / SAT_PX_GRAU, math.ceil(lat1 * SAT_PX_GRAU) / SAT_PX_GRAU  # no pixel
        larg, alt = (lon1 - lon0) * self.cx * K_DO_ZOOM, (lat1 - lat0) * K_DO_ZOOM
        fator = min(1.0, BASE_MAXIMA / max(larg, alt))
        self.k, self.k_zoom, self.lon0, self.lat1 = K_DO_ZOOM * fator, K_DO_ZOOM, lon0, lat1
        base = recorte_do_mundo(lon0, lon1, lat0, lat1).resize((max(1, int(larg * fator)), max(1, int(alt * fator))), Image.LANCZOS)
        self.BW, self.BH = base.size
        self.niveis = {1: base, 2: base.reduce(2), 3: base.reduce(3)}
        self.camadas, self.variantes = {}, {}
        self._pergaminho = json.load(open(os.path.join(ASSETS, 'mapa_meta.json')))
        self.meta = {**self._pergaminho, 'k': self.k, 'cx': self.cx, 'lon0': lon0, 'lat1': lat1, 'zonas_sementes': []}
        self._linhas = self._preparar_fronteiras(lon0, lon1, lat0, lat1)

    def caixa(self, cam):
        lon, lat, zoom = cam
        fator = self.k / self.k_zoom
        cxp, cyp = self.proj(lon, lat)
        vw = 3.0 * BASE_W / zoom * fator; vh = 3.0 * BASE_H / zoom * fator
        x0 = clamp(cxp - vw / 2, 0, max(0.0, self.BW - vw)); y0 = clamp(cyp - vh / 2, 0, max(0.0, self.BH - vh))
        return x0, y0, vw, vh

    def camada(self, nome):
        """A camada do pergaminho (feita para a base dele) levada para esta projeção: as duas são lineares na longitude e
        na latitude, então basta escalar e mudar de lugar."""
        if nome not in self.camadas:
            im = Image.open(os.path.join(ASSETS, nome + '.png')).convert('RGBA')
            e = self._pergaminho
            ox, oy = e['camadas'][nome]
            sx, sy = self.cx * self.k / (e['cx'] * e['k']), self.k / e['k']
            im = im.resize((max(1, round(im.width * sx)), max(1, round(im.height * sy))), Image.BILINEAR)
            im.putalpha(im.getchannel('A').point(lambda v: int(v * 0.72)))  # o relevo do satélite aparece por baixo da cor
            off = ((ox / (e['cx'] * e['k']) + e['lon0'] - self.lon0) * self.cx * self.k, (self.lat1 - e['lat1'] + oy / e['k']) * self.k)
            self.camadas[nome] = (im, off, {1: im, 2: im.reduce(2), 3: im.reduce(3)})
        return self.camadas[nome]

    def _preparar_fronteiras(self, lon0, lon1, lat0, lat1):
        """As linhas dos estados e dos países que passam pela região, em px da base, com a caixa de cada uma."""
        f, linhas = fronteiras(), []
        for grupo, largura, alfa in ((f['estados'].values(), 1.5, 80), (f['paises'].values(), 2.2, 150)):
            for item in grupo:
                for anel in item['aneis']:
                    xs = [p[0] for p in anel]; ys = [p[1] for p in anel]
                    if max(xs) < lon0 or min(xs) > lon1 or max(ys) < lat0 or min(ys) > lat1:
                        continue
                    pts = [self.proj(lon, lat) for lon, lat in anel]
                    bx = [q[0] for q in pts]; by = [q[1] for q in pts]
                    linhas.append((pts, min(bx), min(by), max(bx), max(by), largura, alfa))
        return linhas

    def render(self, cam, fixas, fades):
        out, caixa = super().render(cam, fixas, fades)
        x0, y0, vw, vh = caixa
        sx, sy = W / vw, H / vh
        camada = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        for pts, ax, ay, bx, by, largura, alfa in self._linhas:
            if bx < x0 or ax > x0 + vw or by < y0 or ay > y0 + vh:
                continue
            d.line([((x - x0) * sx, (y - y0) * sy) for x, y in pts], fill=(255, 255, 255, alfa), width=max(1, round(S(largura))))
        out.paste(camada, (0, 0), camada)
        return out, caixa

class CaixaGlobo(tuple):
    """Tarefa 87: a caixa do mapa plano equivalente (x0, y0, largura, altura: a escala que os elementos usam para os
    tamanhos) e, em atributos, a câmera do globo: o centro (lon0, lat0), o raio R e o centro dele na tela (cxs, cys)."""
    def __new__(cls, caixa, lon0, lat0, R, cys):
        c = super().__new__(cls, caixa)
        c.lon0, c.lat0, c.R, c.cxs, c.cys = lon0, lat0, R, W / 2, cys
        return c

def projetar_no_globo(cx, lon, lat):
    """Tarefa 87: (x, y, cosseno) do ponto na tela, em projeção ortográfica. O ponto do outro lado da Terra (cosseno
    negativo) vai para a borda do globo, na direção dele: o polígono que passa para trás fica cortado no horizonte."""
    l, b = math.radians(lon - cx.lon0), math.radians(lat)
    b0 = math.radians(cx.lat0)
    x = math.cos(b) * math.sin(l)
    y = math.cos(b0) * math.sin(b) - math.sin(b0) * math.cos(b) * math.cos(l)
    cosc = math.sin(b0) * math.sin(b) + math.cos(b0) * math.cos(b) * math.cos(l)
    if cosc < 0:
        n = math.hypot(x, y) or 1.0
        x, y = x / n, y / n
    return cx.cxs + cx.R * x, cx.cys - cx.R * y, cosc

class MapaGlobo(MapaSatelite):
    """Tarefa 87, o Atlas 2.0 (13/11; pedido do Wedson: "o nosso, às vezes, o mapa gira, mas ele engloba uma foto [...]
    esse aí acontece, as animações tudo no mapa mesmo"). O mapa é o próprio globo: do espaço ao close, a mesma projeção
    ortográfica, com o satélite de alta resolução da região do vídeo (a base do mapa do satélite) e o globo inteiro em
    volta. O zoom das câmeras vira o raio do globo (o mesmo enquadramento do Atlas), os elementos vão para a tela pela
    projeção do globo (giram com ele e somem atrás do horizonte), e o território do pergaminho é levado para o globo."""
    def __init__(self, proj):
        super().__init__(proj)
        self._base_np = None
        self._camadas_np = {}
        self._bordas = None
        self._ultimo = None  # tarefa 92: o último globo desenhado (a câmera parada o reaproveita)

    historia = False  # tarefa 115: o modo história (o Video liga): os tons do Isso Virou História, sem as fronteiras

    def _base_do_globo(self):
        base = np.asarray(self.niveis[1], dtype=np.uint8)
        return tons_da_historia(base) if self.historia else base

    def _textura(self):
        return textura_da_historia() if self.historia else textura_do_mundo('satelite')

    def raio(self, zoom):
        return self.k_zoom * zoom * ESCALA / 3.0 * 180.0 / math.pi

    def centro_na_tela(self, R):
        """Como no globo do Atlas: a Terra inteira sobe um pouco (deixa a legenda livre) e o close fica no meio."""
        longe = GLOBO_RAIO * ESCALA
        perto = max(longe * 1.01, self.raio(1.0))
        return H * lerp(0.46, 0.5, clamp((R - longe) / (perto - longe)))

    def caixa(self, cam):
        R = self.raio(cam[2])
        return CaixaGlobo(super().caixa(cam[:3]), cam[0], cam[1], R, self.centro_na_tela(R))

    def para_tela(self, cx, lon, lat):
        if not isinstance(cx, CaixaGlobo):
            return super().para_tela(cx, lon, lat)
        x, y, _ = projetar_no_globo(cx, lon, lat)
        return x, y

    def _preparar_fronteiras(self, lon0, lon1, lat0, lat1):
        return []  # no globo, as fronteiras vão pelo _desenhar_fronteiras (o mundo inteiro, em longitude e latitude)

    def _vetores_das_fronteiras(self):
        """As fronteiras em vetores: os países do mundo todo e os estados da região do vídeo."""
        if self._bordas is None:
            f, lons, lats, quebras, estilos = fronteiras(), [], [], [0], []
            lon1, lat0 = self.lon0 + self.BW / (self.cx * self.k), self.lat1 - self.BH / self.k  # a região da base
            for grupo, largura, alfa, so_regiao in ((f['estados'].values(), 1.5, 80, True), (f['paises'].values(), 2.2, 150, False)):
                for item in grupo:
                    for anel in item['aneis']:
                        xs = [p[0] for p in anel]; ys = [p[1] for p in anel]
                        if so_regiao and (max(xs) < self.lon0 or min(xs) > lon1 or max(ys) < lat0 or min(ys) > self.lat1
                                          or len(anel) < 2):
                            continue
                        lons += xs; lats += ys
                        quebras.append(len(lons)); estilos.append((largura, alfa))
            self._bordas = (np.radians(np.array(lons)), np.radians(np.array(lats)), quebras, estilos)
        return self._bordas

    def _desenhar_fronteiras(self, img, cx):
        lon, lat, quebras, estilos = self._vetores_das_fronteiras()
        b0, l = math.radians(cx.lat0), lon - math.radians(cx.lon0)
        x = np.cos(lat) * np.sin(l)
        y = math.cos(b0) * np.sin(lat) - math.sin(b0) * np.cos(lat) * np.cos(l)
        vis = (math.sin(b0) * np.sin(lat) + math.cos(b0) * np.cos(lat) * np.cos(l)) > 0
        sx, sy = cx.cxs + cx.R * x, cx.cys - cx.R * y
        dentro = vis & (sx > -50) & (sx < W + 50) & (sy > -50) & (sy < H + 50)
        longe = GLOBO_RAIO * ESCALA
        forca = clamp(0.35 + (cx.R - longe) / max(1.0, self.raio(1.0) - longe))  # longe, a Terra inteira: linhas mais leves
        camada = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        for i, (largura, alfa) in enumerate(estilos):
            a, b = quebras[i], quebras[i + 1]
            if not dentro[a:b].any():
                continue
            pts, run = list(zip(sx[a:b].tolist(), sy[a:b].tolist())), []
            for j, ok in enumerate(vis[a:b].tolist()):
                if ok:
                    run.append(pts[j])
                elif run:
                    if len(run) > 1:
                        d.line(run, fill=(255, 255, 255, int(alfa * forca)), width=max(1, round(S(largura))))
                    run = []
            if len(run) > 1:
                d.line(run, fill=(255, 255, 255, int(alfa * forca)), width=max(1, round(S(largura))))
        img.alpha_composite(camada)

    def _amostrar(self, tex, u, v):
        h, w = tex.shape[:2]
        u = np.clip(u, 0, w - 1.001); v = np.clip(v, 0, h - 1.001)
        u0 = u.astype(np.int32); v0 = v.astype(np.int32)
        fu = (u - u0)[:, None]; fv = (v - v0)[:, None]
        u1 = np.minimum(u0 + 1, w - 1); v1 = np.minimum(v0 + 1, h - 1)
        return (tex[v0, u0] * (1 - fu) * (1 - fv) + tex[v0, u1] * fu * (1 - fv) + tex[v1, u0] * (1 - fu) * fv
                + tex[v1, u1] * fu * fv)

    def render(self, cam, fixas, fades):
        """O globo na câmera (no espaço, com a atmosfera, enquanto a Terra cabe na tela), as fronteiras e o território.
        Tarefa 92 (a 60 qps, o quadro do Atlas 2.0 levava 0,9 s): com a câmera parada (as pausas), o globo do quadro
        anterior vale de novo; e, com o OpenCV, a amostragem do satélite é feita por ele, na grade inteira."""
        chave = (tuple(round(float(c), 7) for c in cam[:3]), tuple(fixas), tuple((n, round(float(a), 4)) for n, a in fades))
        if self._ultimo is not None and self._ultimo[0] == chave:
            return self._ultimo[1].copy(), self._ultimo[2]
        img, cx = self._render_opencv(cam, fixas, fades) if cv2 is not None else self._render_numpy(cam, fixas, fades)
        self._ultimo = (chave, img, cx)
        return img.copy(), cx

    def _render_opencv(self, cam, fixas, fades):
        """O mesmo desenho do _render_numpy, com as contas na grade inteira (sem escolher os pixels um a um) e a
        amostragem bilinear do cv2.remap."""
        cx = self.caixa(cam)
        R, cys = cx.R, cx.cys
        q = Image.new('RGBA', (W, H), FUNDO_DO_ESPACO + (255,))
        if R < H * 1.2:
            q.alpha_composite(estrelas(q.size))
            halo = Image.new('L', (W, H), 0)
            ImageDraw.Draw(halo).ellipse((W / 2 - R * 1.05, cys - R * 1.05, W / 2 + R * 1.05, cys + R * 1.05), fill=150)
            q.paste(ATMOSFERA + (255,), (0, 0), halo.filter(ImageFilter.GaussianBlur(max(4, R * 0.04))))
        x0, x1 = max(0, int(W / 2 - R) - 1), min(W, int(W / 2 + R) + 2)
        y0, y1 = max(0, int(cys - R) - 1), min(H, int(cys + R) + 2)
        if x1 > x0 and y1 > y0:
            x = ((np.arange(x0, x1, dtype=np.float32) + 0.5 - W / 2) / R)[None, :]
            y = ((cys - np.arange(y0, y1, dtype=np.float32) - 0.5) / R)[:, None]
            r2 = x * x + y * y
            z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
            sf, cf = math.sin(math.radians(cx.lat0)), math.cos(math.radians(cx.lat0))
            lat = np.degrees(np.arcsin(np.clip(z * sf + y * cf, -1.0, 1.0)))
            lon = (cx.lon0 + np.degrees(np.arctan2(np.broadcast_to(x, z.shape), z * cf - y * sf)) + 180.0) % 360.0 - 180.0
            if self._base_np is None:
                self._base_np = self._base_do_globo()
            bx = ((lon - self.lon0) * self.cx * self.k).astype(np.float32)
            by = ((self.lat1 - lat) * self.k).astype(np.float32)
            reg = (bx >= 0) & (bx < self.BW - 1) & (by >= 0) & (by < self.BH - 1)
            cor = cv2.remap(self._base_np, bx, by, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            if not reg.all():
                tex = self._textura(); Ht, Wt = tex.shape[:2]
                gu = ((lon + 180.0) / 360.0 * Wt - 0.5).astype(np.float32)
                gv = ((90.0 - lat) / 180.0 * Ht - 0.5).astype(np.float32)
                fora = cv2.remap(tex, gu, gv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                cor = np.where(reg[..., None], cor, fora)
            for nome, a in [(n, 1.0) for n in fixas] + list(fades):  # o território do pergaminho, levado para o globo
                im, off, _lv = self.camada(nome)
                if nome not in self._camadas_np:
                    self._camadas_np[nome] = np.asarray(im, dtype=np.uint8)
                lay = self._camadas_np[nome]
                lx, ly = bx - off[0], by - off[1]
                sel = (lx >= 0) & (lx < lay.shape[1] - 1) & (ly >= 0) & (ly < lay.shape[0] - 1) & (r2 < 1.0)
                if sel.any():
                    rgba = self._amostrar(lay, lx[sel], ly[sel])
                    k = (rgba[:, 3:4] / 255.0) * a
                    cor[sel] = cor[sel] * (1 - k) + rgba[:, :3] * k
            luz = 0.80 + 0.20 * z + 0.08 * np.clip(-0.45 * x + 0.55 * y, -1, 1)
            rgb = np.clip(cor * luz[..., None], 0, 255)
            alfa = np.clip((1.0 - np.sqrt(r2)) * R, 0.0, 1.0) * 255.0
            rgba = np.dstack([rgb, alfa]).astype(np.uint8)
            q.alpha_composite(Image.fromarray(rgba, 'RGBA'), (x0, y0))
        if not self.historia:  # tarefa 115: no deles, o satélite é liso (só o país pintado tem borda)
            self._desenhar_fronteiras(q, cx)
        return q.convert('RGB'), cx

    def _render_numpy(self, cam, fixas, fades):
        """O desenho do globo só com o numpy (sem o OpenCV)."""
        cx = self.caixa(cam)
        R, cys = cx.R, cx.cys
        q = Image.new('RGBA', (W, H), FUNDO_DO_ESPACO + (255,))
        if R < H * 1.2:
            q.alpha_composite(estrelas(q.size))
            halo = Image.new('L', (W, H), 0)
            ImageDraw.Draw(halo).ellipse((W / 2 - R * 1.05, cys - R * 1.05, W / 2 + R * 1.05, cys + R * 1.05), fill=150)
            q.paste(ATMOSFERA + (255,), (0, 0), halo.filter(ImageFilter.GaussianBlur(max(4, R * 0.04))))
        x0, x1 = max(0, int(W / 2 - R) - 1), min(W, int(W / 2 + R) + 2)
        y0, y1 = max(0, int(cys - R) - 1), min(H, int(cys + R) + 2)
        if x1 > x0 and y1 > y0:
            ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            x = (xs + 0.5 - W / 2) / R; y = (cys - ys - 0.5) / R
            r2 = x * x + y * y
            dentro = r2 < 1.0
            xi, yi = x[dentro], y[dentro]
            z = np.sqrt(np.clip(1.0 - r2[dentro], 0.0, 1.0))
            sf, cf = math.sin(math.radians(cx.lat0)), math.cos(math.radians(cx.lat0))
            lat = np.degrees(np.arcsin(np.clip(z * sf + yi * cf, -1.0, 1.0)))
            lon = (cx.lon0 + np.degrees(np.arctan2(xi, z * cf - yi * sf)) + 180.0) % 360.0 - 180.0
            if self._base_np is None:
                self._base_np = self._base_do_globo()
            bx = (lon - self.lon0) * self.cx * self.k; by = (self.lat1 - lat) * self.k
            reg = (bx >= 0) & (bx < self.BW - 1) & (by >= 0) & (by < self.BH - 1)
            cor = np.empty((len(lon), 3), np.float32)
            cor[reg] = self._amostrar(self._base_np, bx[reg], by[reg])
            tex = self._textura(); Ht, Wt = tex.shape[:2]
            fora = ~reg
            cor[fora] = self._amostrar(tex, (lon[fora] + 180.0) / 360.0 * Wt - 0.5, (90.0 - lat[fora]) / 180.0 * Ht - 0.5)
            for nome, a in [(n, 1.0) for n in fixas] + list(fades):  # o território do pergaminho, levado para o globo
                im, off, _lv = self.camada(nome)
                if nome not in self._camadas_np:
                    self._camadas_np[nome] = np.asarray(im, dtype=np.uint8)
                lay = self._camadas_np[nome]
                lx, ly = bx - off[0], by - off[1]
                sel = (lx >= 0) & (lx < lay.shape[1] - 1) & (ly >= 0) & (ly < lay.shape[0] - 1)
                if sel.any():
                    rgba = self._amostrar(lay, lx[sel], ly[sel])
                    k = (rgba[:, 3:4] / 255.0) * a
                    cor[sel] = cor[sel] * (1 - k) + rgba[:, :3] * k
            luz = 0.80 + 0.20 * z + 0.08 * np.clip(-0.45 * xi + 0.55 * yi, -1, 1)
            rgb = np.clip(cor * luz[:, None], 0, 255)
            alfa = np.clip((1.0 - np.sqrt(r2[dentro])) * R, 0.0, 1.0) * 255.0
            rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
            rgba[dentro] = np.concatenate([rgb, alfa[:, None]], axis=1).astype(np.uint8)
            q.alpha_composite(Image.fromarray(rgba, 'RGBA'), (x0, y0))
        if not self.historia:  # tarefa 115: no deles, o satélite é liso (só o país pintado tem borda)
            self._desenhar_fronteiras(q, cx)
        return q.convert('RGB'), cx

_ESTRELAS = {}

def estrelas(size):
    """O céu do tema satélite: pontinhos de luz parados, sempre os mesmos (a semente é fixa)."""
    if size not in _ESTRELAS:
        w, h = size
        r = random.Random(53)
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for _ in range(int(320 * w * h / (1080 * 1920))):
            x, y, t = r.random() * w, r.random() * h, r.choice((0.7, 0.9, 1.2, 1.6))
            d.ellipse((x - S(t), y - S(t), x + S(t), y + S(t)), fill=(255, 255, 255, r.randint(60, 200)))
        _ESTRELAS[size] = im
    return _ESTRELAS[size]

# ----------------------------------------------------------------- desenho
_cache = {}
_REG = None    # na revisão: lista de (elemento, caixa na tela) de tudo o que foi colado no quadro
_ATUAL = None  # o elemento que está desenhando agora (ou 'legenda')
AVISOS_DE_TEMPO = set()  # (cena, referência) de palavra que não existe na fala da cena
ICONES_DO_VIDEO = None  # a pasta icones/ do vídeo: o que a IA trouxe do game-icons.net ("autor/nome")

def arquivo_do_icone(nome):
    """'galley' vem dos ícones do motor; 'delapouite/dig-hole', da pasta icones/ do vídeo (o painel baixou)."""
    if '/' in nome and ICONES_DO_VIDEO:
        return os.path.join(ICONES_DO_VIDEO, nome.replace('/', '--') + '.png')
    return os.path.join(ASSETS, 'icones', nome + '.png')

def adesivo(nome, tam, cor, contorno=(255, 255, 255), borda=None):
    """Ícone colorido com contorno branco e sombra (estilo adesivo)."""
    tam = int(round(tam))
    k = ('ad', nome, tam, tuple(hexcor(cor)), contorno, borda)
    if k in _cache:
        return _cache[k]
    m = Image.open(arquivo_do_icone(nome)).convert('L')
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

def colar(dst, im, cx, cy, escala=1.0, alfa=1.0, registrar=True):
    if escala <= 0.01 or alfa <= 0.01:
        return
    if registrar and _REG is not None and alfa > 0.5 and escala > 0.5:  # revisão (tarefa 33): onde cada elemento ocupa a tela
        bb = im.getchannel('A').point(lambda v: 255 if v > 90 else 0).getbbox()  # só o que aparece, sem a sombra
        if bb:
            x0, y0 = cx - im.width * escala / 2, cy - im.height * escala / 2
            _REG.append((_ATUAL, (x0 + bb[0] * escala, y0 + bb[1] * escala, x0 + bb[2] * escala, y0 + bb[3] * escala)))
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

def com_brilho(im, cor, raio, forca=1.0):
    """Tarefa 62: o desenho com o halo da cor em volta, o neon do GeoGlobeTales (o Darién que acende, o X vermelho): a
    forma borrada e tingida, por trás, duas vezes."""
    pad = int(raio * 2)
    base = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    base.alpha_composite(im, (pad, pad))
    alfa = base.getchannel('A').filter(ImageFilter.GaussianBlur(raio)).point(lambda v, f=forca: min(255, int(v * 1.8 * f)))
    halo = Image.new('RGBA', base.size, tuple(hexcor(cor)[:3]) + (0,)); halo.putalpha(alfa)
    out = Image.new('RGBA', base.size, (0, 0, 0, 0))
    out.alpha_composite(halo); out.alpha_composite(halo); out.alpha_composite(base)
    return out

def forca_do_brilho(s, t):
    """O halo pulsa com "pulsar" (o perigo que chama a atenção); sem ele, fica firme."""
    return 0.65 + 0.35 * math.sin(t * 5.0) if s.get('pulsar') else 1.0

def coeficientes_da_perspectiva(destino, origem):
    """Os 8 coeficientes do Image.PERSPECTIVE que levam cada canto da tela (destino) ao canto da imagem (origem)."""
    linhas = []
    for (x, y), (u, v) in zip(destino, origem):
        linhas.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        linhas.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    for i in range(8):  # eliminação de Gauss, com o maior pivô
        piv = max(range(i, 8), key=lambda r: abs(linhas[r][i]))
        linhas[i], linhas[piv] = linhas[piv], linhas[i]
        for r in range(8):
            if r != i and linhas[i][i]:
                f = linhas[r][i] / linhas[i][i]
                linhas[r] = [a - f * b for a, b in zip(linhas[r], linhas[i])]
    return [linhas[i][8] / linhas[i][i] for i in range(8)]

_PLANTA = {}

def fundo_de_planta(size):
    """O fundo azul quadriculado em volta do cartão 3D, como a planta do GeoGlobeTales."""
    if size not in _PLANTA:
        w, h = size
        im = Image.new('RGBA', size, (22, 58, 107, 255)); d = ImageDraw.Draw(im)
        passo = max(8, int(S(60)))
        for x in range(0, w, passo):
            d.line((x, 0, x, h), fill=(42, 90, 153, 255), width=1)
        for y in range(0, h, passo):
            d.line((0, y, w, y), fill=(42, 90, 153, 255), width=1)
        _PLANTA[size] = im
    return _PLANTA[size]

def cartao_3d(q, inclinado):
    """Tarefa 62: o quadro como um cartão deitado sobre a planta azul, como o "Let's take a look" do GeoGlobeTales.
    "inclinado" 1 é o cartão deitado; 0, a tela cheia de sempre."""
    if inclinado <= 0.001:
        return q
    w, h = q.size
    base = w * (1 - 0.10 * inclinado); topo = base * (1 - 0.30 * inclinado)  # deitado numa mesa, quase simétrico
    y0, y1 = h * 0.20 * inclinado, h * (1 - 0.08 * inclinado)
    ang, mx, my = math.radians(-2.5 * inclinado), w / 2, (y0 + y1) / 2
    cantos = [(mx - topo / 2, y0), (mx + topo / 2, y0), (mx + base / 2, y1), (mx - base / 2, y1)]
    cantos = [(mx + (x - mx) * math.cos(ang) - (y - my) * math.sin(ang), my + (x - mx) * math.sin(ang) + (y - my) * math.cos(ang))
              for x, y in cantos]
    coef = coeficientes_da_perspectiva(cantos, [(0, 0), (w, 0), (w, h), (0, h)])
    plano = q.transform((w, h), Image.PERSPECTIVE, coef, Image.BICUBIC)
    mascara = Image.new('L', (w, h), 255).transform((w, h), Image.PERSPECTIVE, coef, Image.BILINEAR)
    saida = fundo_de_planta((w, h)).copy()
    saida.paste((0, 0, 0, 255), (int(S(10)), int(S(18))), mascara.filter(ImageFilter.GaussianBlur(S(14))).point(lambda v: int(v * 0.5)))
    saida.paste(plano, (0, 0), mascara)
    ImageDraw.Draw(saida).line(cantos + cantos[:1], fill=(255, 255, 255, 255), width=max(2, int(S(5))), joint='curve')
    return saida

MERGULHO_LIMIAR = 0.9  # ln(zoom) por segundo: aproximando mais rápido que isso (2,5 vezes em 1 s), entra o borrão

def rapidez_da_viagem(z0, z1, afasta, dur, n=40):
    """Tarefa 88: o quanto a viagem no mapa aproxima por segundo, no ponto mais rápido (em ln(zoom) por segundo), com a
    mesma curva da câmera das cenas."""
    def z(k):
        k = ease_in_out(k)
        return math.exp(lerp(math.log(z0), math.log(z1), k)) / (1 + afasta * math.sin(k * math.pi))
    passo = 1.0 / n
    return max((math.log(z((j + 1) * passo)) - math.log(z(j * passo))) / (passo * dur) for j in range(n))

def desfoque_de_zoom(q, forca):
    """Tarefa 62: o borrão do mergulho, como o da selva do Darién no GeoGlobeTales: o quadro misturado com cópias um
    pouco maiores, a partir do centro. "forca" de 0 a 1."""
    if forca <= 0.01:
        return q
    w, h = q.size
    saida = q
    for i, passo in enumerate((0.02, 0.04, 0.06), 1):
        esc = 1 + passo * forca * 2
        cw, ch = int(w / esc), int(h / esc)
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        saida = Image.blend(saida, q.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR), 1 / (i + 1))
    return saida

def no_atlas(mapa):
    """Tarefa 60: o visual Atlas usa o texto moderno do GeoGlobeTales (Montserrat branca, sombra suave)."""
    return getattr(mapa, 'tema', 'pergaminho') in ATLAS

def texto_moderno(txt, f, cor=(255, 255, 255), contorno=2):
    """Tarefa 60: o texto do GeoGlobeTales: branco, contorno fino e sombra suave embaixo (sem o contorno grosso do
    pergaminho). Aceita mais de uma linha."""
    k = ('moderno', txt, id(f), tuple(cor), contorno)
    if k not in _cache:
        c = max(1, round(S(contorno)))
        x0, y0, x1, y1 = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), txt, font=f, stroke_width=c, align='center')
        m = int(S(16))
        im = Image.new('RGBA', (int(x1 - x0 + 2 * m), int(y1 - y0 + 2 * m)), (0, 0, 0, 0))
        sombra = Image.new('L', im.size, 0)
        ImageDraw.Draw(sombra).text((m - x0 + S(2), m - y0 + S(4)), txt, font=f, fill=170, stroke_width=c, align='center')
        im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(5))))
        ImageDraw.Draw(im).text((m - x0, m - y0), txt, font=f, fill=tuple(cor[:3]) + (255,), stroke_width=c,
                                stroke_fill=(20, 20, 20, 200), align='center')
        _cache[k] = im
    return _cache[k]

AMARELO_DA_LEGENDA = (255, 214, 77)  # a palavra da vez, a mesma da legenda do pergaminho e do satélite

def legenda_do_atlas(palavras, atual, tam):
    """12/11: a legenda do Atlas, palavra por palavra: Montserrat ExtraBold, branca, com contorno escuro e a sombra suave do
    texto moderno; a palavra de índice "atual" (-1: nenhuma) sai em amarelo, um pouco acima. Larga demais, a letra encolhe
    para caber na tela."""
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    c = max(1, round(S(5)))
    f = fonte('texto', tam)
    larg = [d.textlength(p, font=f) for p in palavras]; esp = d.textlength(' ', font=f)
    total = sum(larg) + esp * (len(palavras) - 1)
    lim = S(960)
    if total > lim:  # palavra muito longa: reduz a fonte, como na legenda do Roma
        f = fonte('texto', int(tam * lim / total))
        larg = [d.textlength(p, font=f) for p in palavras]; esp = d.textlength(' ', font=f)
        total = sum(larg) + esp * (len(palavras) - 1)
    _l, topo, _r, base = d.textbbox((0, 0), 'ÁÉgjpq', font=f, stroke_width=c)
    sobe, m = int(S(5)), int(S(16))
    im = Image.new('RGBA', (int(total + 2 * (c + m)), int(base - topo + sobe + 2 * m)), (0, 0, 0, 0))
    y0 = m + sobe - topo
    sombra = Image.new('L', im.size, 0)
    ds = ImageDraw.Draw(sombra)
    x = m + c
    for p, lw in zip(palavras, larg):
        ds.text((x + S(2), y0 + S(4)), p, font=f, fill=170, stroke_width=c)
        x += lw + esp
    im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(5))))
    dt = ImageDraw.Draw(im)
    x = m + c
    for i, (p, lw) in enumerate(zip(palavras, larg)):
        cor = AMARELO_DA_LEGENDA if i == atual else (255, 255, 255)
        dt.text((x, y0 - (sobe if i == atual else 0)), p, font=f, fill=cor + (255,), stroke_width=c,
                stroke_fill=(20, 20, 20, 230))
        x += lw + esp
    return im

AMARELO_DA_HISTORIA, BRANCO_DA_HISTORIA = (251, 225, 61), (255, 250, 243)  # tarefa 115b, medidos nos quadros deles
Y_LEGENDA_DA_HISTORIA = 1320  # 116c (15/11): 69% da tela; a deles fica a 65% (1253), que no nosso cobria o meio do mapa,
                               # e o YouTube cobre a tela de uns 1550 px para baixo

def legenda_da_historia(palavras, atual, tam):
    """Tarefa 115b: a legenda do Isso Virou História, palavra por palavra (medida nos quadros deles: "um exército
    gigante" com 440 px de largura e 59 de altura): a Alegreya Sans ExtraBold 66, as palavras bem separadas (mais 0,12 da
    letra no espaço), branca, com contorno fino escuro e um halo escuro em volta; a palavra da vez em amarelo, no lugar
    (sem subir). Larga demais, a letra encolhe para caber na tela."""
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    c = max(1, round(S(2)))

    def medir(f):
        trk = f.size * 0.01
        larg = [sum(d.textlength(ch, font=f) for ch in p) + trk * (len(p) - 1) for p in palavras]
        return larg, d.textlength(' ', font=f) + f.size * 0.12 + trk, trk

    f = fonte('texto', tam)
    larg, esp, trk = medir(f)
    total = sum(larg) + esp * (len(palavras) - 1)
    lim = S(960)
    if total > lim:
        f = fonte('texto', int(tam * lim / total))
        larg, esp, trk = medir(f)
        total = sum(larg) + esp * (len(palavras) - 1)
    _l, topo, _r, base = d.textbbox((0, 0), 'ÁÉgjpq', font=f, stroke_width=c)
    m = int(S(16))
    im = Image.new('RGBA', (int(total + 2 * (c + m)), int(base - topo + 2 * m)), (0, 0, 0, 0))
    y0 = m - topo
    sombra = Image.new('L', im.size, 0)
    ds, dt = ImageDraw.Draw(sombra), ImageDraw.Draw(im)
    for camada in ('sombra', 'texto'):
        x = m + c
        for i, p in enumerate(palavras):
            for ch in p:
                if camada == 'sombra':
                    ds.text((x + S(1), y0 + S(3)), ch, font=f, fill=220, stroke_width=c + max(1, round(S(2))))
                else:
                    cor = AMARELO_DA_HISTORIA if i == atual else BRANCO_DA_HISTORIA
                    dt.text((x, y0), ch, font=f, fill=cor + (255,), stroke_width=c, stroke_fill=(20, 20, 20, 200))
                x += d.textlength(ch, font=f) + trk
            x += esp - trk
        if camada == 'sombra':
            im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(3))))
            dt = ImageDraw.Draw(im)
    return im

def bandeira_de(nome):
    """Tarefa 60: a imagem da bandeira do país ("Reino Unido", "United Kingdom" ou "GBR"), de assets/bandeiras (domínio
    público, do flagcdn.com; ver scripts/baixar_bandeiras.py). None se não houver."""
    codigo = fronteiras()['nomes'].get(chave_de_nome(nome)) if nome else None
    arquivo = os.path.join(ASSETS, 'bandeiras', f'{codigo}.png') if codigo else None
    if not arquivo or not os.path.exists(arquivo):
        return None
    k = ('bandeira', codigo)
    if k not in _cache:
        _cache[k] = Image.open(arquivo).convert('RGBA')
    return _cache[k]

def ponto_no_caminho(pts, dist):
    """O ponto e o ângulo (radianos) a "dist" px do começo da linha."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        seg = math.hypot(xb - xa, yb - ya)
        if dist <= seg or (xb, yb) == pts[-1]:
            k = clamp(dist / seg) if seg > 0 else 0
            return xa + (xb - xa) * k, ya + (yb - ya) * k, math.atan2(yb - ya, xb - xa)
        dist -= seg
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    return xb, yb, math.atan2(yb - ya, xb - xa)

def texto_no_caminho(q, pts, texto, f, prog, alfa=1.0, desloc=0.0, espalhar=False, cor=(255, 255, 255)):
    """Tarefa 60: o texto que segue a linha ("Rodovia Pan-Americana" ao longo da estrada, "LOOOOONGO" ao longo do Chile),
    cada letra virada com o caminho e aparecendo quando a linha passa por ela. "espalhar" distribui as letras pela
    linha inteira."""
    if len(pts) < 2 or alfa <= 0.01:
        return
    total = sum(math.hypot(xb - xa, yb - ya) for (xa, ya), (xb, yb) in zip(pts, pts[1:]))
    medir = ImageDraw.Draw(Image.new('L', (1, 1)))
    larg = [medir.textlength(c, font=f) + f.size * 0.08 for c in texto]  # um respiro entre as letras viradas
    soma = sum(larg)
    passo = max(0.0, (total - soma) / (len(texto) - 1)) if espalhar and len(texto) > 1 else 0.0
    s = 0.0 if espalhar else max(0.0, (total - soma) / 2)
    for c, lw in zip(texto, larg):
        meio = s + lw / 2
        s += lw + passo
        if c == ' ':
            continue
        if total <= 0 or meio / total > prog + 1e-6:
            break
        x, y, ang = ponto_no_caminho(pts, meio)
        letra = texto_moderno(c, f, cor, 2).rotate(-math.degrees(ang), resample=Image.BICUBIC, expand=True)
        colar(q, letra, x - math.sin(ang) * desloc, y + math.cos(ang) * desloc, 1.0, alfa)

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

LARGURA_UTIL = 960  # px numa tela de 1080: o texto mais largo que isso encolhe, para não encostar nas bordas

def faixa_img(txt, tam=46, cor='#a8261f', letra='faixa'):
    k = ('fx', txt, tam, cor, letra)
    if k in _cache:
        return _cache[k]
    f = fonte(letra, tam)
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, b = tmp.textbbox((0, 0), txt, font=f, anchor='lt')
    tw, th = r - l, b - t
    cabe = S(LARGURA_UTIL) - 2 * S(34) - 2 * S(34)  # o texto, sem as margens e as pontas dobradas da faixa
    if tw > cabe and tam > 18:  # faixa comprida encolhe para caber
        return faixa_img(txt, max(18, tam * cabe / tw), cor, letra)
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

    ESPERA = 0.8   # s: o painel que ficaria vazio na tela mais que isso entra junto do primeiro conteúdo
    MOSTRA = 1.0   # s: o último conteúdo de um painel fica na tela pelo menos isso antes de ele sair

    def entrar_junto(self, primeiro):
        """Short 06 (09/11): a lupa e a barra de fôlego entravam vazias e ficavam assim por segundos. Quando o primeiro
        conteúdo vem bem depois, o painel entra logo antes dele. Devolve True se mudou a entrada."""
        if primeiro is None or primeiro <= self.t0 + self.ESPERA:
            return False
        self.t0 = primeiro - 0.4
        self.t1 = max(self.t1, self.t0 + float(self.s.get('minimo', 0.9)))
        return True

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

def tempos_das_palavras(texto, falas, t0):
    """Tarefa 90: quando cada palavra do título é dita na cena (o começo dela), na ordem. A palavra que a fala não diz
    (o número escrito, o artigo que sobra) entra junto com a anterior. None se a fala não diz pelo menos metade delas: o
    título não é a frase falada, e entra inteiro."""
    palavras = [norm(w) for w in texto.split()]
    ditas = [(norm(w), s) for w, s, _e in falas if s >= t0 - 0.6]
    tempos, achadas, j = [], 0, 0
    for alvo in palavras:
        achou = None
        for k in range(j, min(len(ditas), j + 5)):
            w = ditas[k][0]
            if alvo and (w == alvo or (len(alvo) >= 3 and w.startswith(alvo))):
                achou = k
                break
        if achou is None:
            tempos.append(None)
            continue
        tempos.append(ditas[achou][1]); achadas += 1; j = achou + 1
    if not palavras or achadas * 2 < len(palavras):
        return None
    ultimo = t0
    for i, tp in enumerate(tempos):
        tempos[i] = ultimo = max(ultimo, tp) if tp is not None else ultimo
    return tempos

# Tarefa 115c: o título do Isso Virou História (medido nos quadros deles): a primeira linha grande, em maiúsculas
# brancas, com a palavra-chave num dourado claro em degradê (253, 240, 205 no alto; 232, 196, 120 no pé), o meio em
# 270 px; a segunda linha menor, com as letras espaçadas, o meio em 385 px. Sem contorno: só a sombra escura suave.
BRANCO_DO_TITULO = ((255, 255, 255), (240, 239, 242))
DOURADO_DO_TITULO = ((253, 240, 205), (232, 196, 120))

def palavra_da_historia(txt, f, cores, espaco_letra=0.0):
    """Tarefa 115c: uma palavra do título do modo história, com o degradê de cima para baixo e a sombra; todas na
    altura da linha (a mesma base). Devolve (imagem, margem)."""
    k = ('palavra_historia', txt, id(f), cores, espaco_letra)
    if k not in _cache:
        sobe, desce = f.getmetrics()
        trk = f.size * espaco_letra
        larg = sum(f.getlength(ch) for ch in txt) + trk * (len(txt) - 1)
        m = int(S(20))
        w, h = int(larg + 2 * m), int(sobe + desce + 2 * m)
        letras, sombra = Image.new('L', (w, h), 0), Image.new('L', (w, h), 0)
        dl, ds = ImageDraw.Draw(letras), ImageDraw.Draw(sombra)
        x = m
        for ch in txt:
            dl.text((x, m), ch, font=f, fill=255)
            ds.text((x + S(2), m + S(5)), ch, font=f, fill=210)
            x += f.getlength(ch) + trk
        y = np.clip((np.arange(h, dtype=np.float32) - (m + sobe * 0.3)) / (sobe * 0.7), 0, 1)[:, None]
        c0, c1 = np.array(cores[0], np.float32), np.array(cores[1], np.float32)
        grad = (c0 * (1 - y) + c1 * y).astype(np.uint8)[:, None, :]
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(6))))
        tinta = Image.fromarray(np.ascontiguousarray(np.broadcast_to(grad, (h, w, 3))), 'RGB').convert('RGBA')
        tinta.putalpha(letras)
        im.alpha_composite(tinta)
        _cache[k] = (im, m)
    return _cache[k]

def palavra_moderna(txt, f, cor=(255, 255, 255), contorno=3, bandeira=None):
    """Tarefa 90: uma palavra do título no estilo do texto_moderno, na altura da linha (todas na mesma base). Com a
    bandeira, as letras vêm pintadas com ela, com o contorno escuro em volta (o "BOLÍVIA" do modelo)."""
    k = ('palavra', txt, id(f), tuple(cor), contorno, id(bandeira))
    if k not in _cache:
        c = max(1, round(S(contorno)))
        sobe, desce = f.getmetrics()
        larg = f.getlength(txt)
        m = int(S(16))
        im = Image.new('RGBA', (int(larg + 2 * m + 2 * c), int(sobe + desce + 2 * m)), (0, 0, 0, 0))
        sombra = Image.new('L', im.size, 0)
        ImageDraw.Draw(sombra).text((m + c + S(2), m + S(4)), txt, font=f, fill=170, stroke_width=c)
        im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(5))))
        if bandeira is None:
            ImageDraw.Draw(im).text((m + c, m), txt, font=f, fill=tuple(cor[:3]) + (255,), stroke_width=c,
                                    stroke_fill=(20, 20, 20, 200))
        else:
            ImageDraw.Draw(im).text((m + c, m), txt, font=f, fill=(20, 20, 20, 255), stroke_width=c + max(1, round(S(2))),
                                    stroke_fill=(20, 20, 20, 255))
            letras = Image.new('L', im.size, 0)
            ImageDraw.Draw(letras).text((m + c, m), txt, font=f, fill=255)
            caixa = letras.getbbox()
            if caixa:
                pano = bandeira.convert('RGB').resize((caixa[2] - caixa[0], caixa[3] - caixa[1]), Image.LANCZOS)
                im.paste(pano, (caixa[0], caixa[1]), letras.crop(caixa))
        _cache[k] = im
    return _cache[k]

class Capitulo(Elemento):
    """Tarefa 99: o título do capítulo do vídeo longo ("CAPÍTULO 2" e o nome), no alto à esquerda da tela deitada, por
    uns segundos, entrando pela esquerda. Vem de "capitulos" no projeto do take (o painel numera)."""
    Z = 9
    DURA = 3.6  # s

    def __init__(self, cap, n, linha, mapa):
        em = cap.get('em') or linha.ordem[0]
        cena = em.split(':')[0].split('+')[0] if str(em).startswith('S') else linha.ordem[0]
        super().__init__({'tipo': 'capitulo', 'texto': cap.get('titulo', ''), 'em': em,
                          'numero': cap.get('numero', n + 1)}, cena if cena in linha.inicio else linha.ordem[0], linha, mapa)

    def preparar(self):
        self.t1 = self.t0 + self.DURA
        self.entra, self.sai = 0.45, 0.4

    def imagem(self):
        chave = ('capitulo', self.s['texto'], self.s['numero'])
        if chave not in _cache:
            numero = texto_moderno(f"CAPÍTULO {self.s['numero']}", fonte('texto', 28), AMARELO_DA_LEGENDA, 2)
            nome = texto_moderno(self.s['texto'], fonte('legenda', 46), (255, 255, 255), 3)
            im = Image.new('RGBA', (max(numero.width, nome.width), int(numero.height + nome.height - S(26))), (0, 0, 0, 0))
            im.alpha_composite(numero, (0, 0))
            im.alpha_composite(nome, (0, int(numero.height - S(26))))
            _cache[chave] = im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_out(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 2)
        if a <= 0:
            return
        im = self.imagem()
        colar(q, im, S(48) + im.width / 2 - S(60) * (1 - k), S(40) + im.height / 2, 1.0, a)

class Titulo(Elemento):
    def preparar(self):
        self.sfx.append((self.t0, self.s.get('som', 'impacto'), self.s.get('volume', 0.5)))
        self.tempos = None  # tarefa 90: no Atlas 2.0, o título que a fala diz entra palavra por palavra, com a voz
        if getattr(self.mapa, 'tema', None) == 'atlas2' and self.s.get('palavra_por_palavra', True):
            self.tempos = tempos_das_palavras(self.s['texto'], self.L.palavras.get(self.cena) or [], self.t0)

    PALAVRA_ENTRA = 0.22  # s
    COR_DO_COMPLEMENTO = (255, 230, 170)

    def com_complemento(self, f):
        """Tarefa 94: o título do ano do modelo da Bolívia: o "1879" grande e, embaixo, o complemento menor ("GUERRA DO
        PACÍFICO") entre duas linhas finas."""
        chave = ('titulo_complemento', self.s['texto'], self.s['complemento'], id(f), self.s.get('cor', '#ffffff'))
        if chave not in _cache:
            grande = texto_moderno(self.s['texto'], f, hexcor(self.s.get('cor', '#ffffff'))[:3], 3)
            pequeno = texto_moderno(self.s['complemento'], fonte('texto', max(24, f.size / ESCALA * 0.3)), self.COR_DO_COMPLEMENTO, 2)
            w = int(max(grande.width, pequeno.width + S(170)))
            im = Image.new('RGBA', (w, int(grande.height + pequeno.height - S(20))), (0, 0, 0, 0))
            im.alpha_composite(grande, ((w - grande.width) // 2, 0))
            y_linha = int(grande.height - S(20) + pequeno.height / 2)
            d = ImageDraw.Draw(im)
            cor = self.COR_DO_COMPLEMENTO + (210,)
            d.line((S(12), y_linha, (w - pequeno.width) // 2 + S(6), y_linha), fill=cor, width=max(1, int(S(2))))
            d.line(((w + pequeno.width) // 2 - S(6), y_linha, w - S(12), y_linha), fill=cor, width=max(1, int(S(2))))
            im.alpha_composite(pequeno, ((w - pequeno.width) // 2, int(grande.height - S(20))))
            _cache[chave] = im
        return _cache[chave]

    def desenhar_palavra_por_palavra(self, t, q, f, x, y, a):
        """Tarefa 90: cada palavra no lugar dela no título inteiro (as linhas centradas), entrando pulando e subindo um
        pouco quando a voz a diz. O nome de um país vem com a bandeira dentro das letras ("bandeira": false tira)."""
        cor = hexcor(self.s.get('cor', '#ffffff'))[:3]
        sobe, desce = f.getmetrics()
        alto = sobe + desce + S(4)
        linhas = [ln.split() for ln in self.s['texto'].split('\n')]
        espaco = f.getlength(' ')
        i = 0
        for n, linha in enumerate(linhas):
            larguras = [f.getlength(w) for w in linha]
            xx = x - (sum(larguras) + espaco * (len(linha) - 1)) / 2
            yy = y + (n - (len(linhas) - 1) / 2) * alto
            for w, lw in zip(linha, larguras):
                quando = self.tempos[i] if i < len(self.tempos) else self.tempos[-1]
                if i == 0 and self.t0 < 0:  # no laço, a primeira palavra já está no primeiro quadro (tarefa 83)
                    quando = self.t0
                k = clamp((t - quando) / self.PALAVRA_ENTRA)
                if k > 0:
                    pais = bandeira_de(w.strip('.,?!:;')) if self.s.get('bandeira', True) and len(norm(w)) >= 4 else None
                    im = palavra_moderna(w, f, cor, 3, pais)
                    colar(q, im, xx + lw / 2, yy + S(18) * (1 - ease_out(k)), 0.85 + 0.15 * ease_back(k),
                          a * clamp(k * 1.6))
                xx += lw + espaco
                i += 1

    PALAVRA_DA_HISTORIA = 0.2  # s: a palavra do título do modo história aparece e sobe um pouco

    def desenhar_historia(self, t, q):
        """Tarefa 115c: o título do Isso Virou História. A primeira linha em maiúsculas brancas, com a palavra-chave
        ("destaque": as palavras; sem ele, a última da linha) em dourado; a segunda menor, com as letras espaçadas. Cada
        palavra aparece quando a voz a diz (sem pular: só aparece e sobe um pouco); a letra encolhe se a linha não cabe."""
        a = self.k_out(t)
        if a <= 0 or t < self.t0:
            return
        linhas = [ln.split() for ln in self.s['texto'].upper().split('\n') if ln.split()]
        destaque = {norm(w) for w in (self.s.get('destaque') or [])} or {norm(linhas[0][-1].strip('.,?!:;'))}
        tam = float(self.s.get('tam', 94))
        y = S(self.s.get('y', 270))
        i = 0
        for n, linha in enumerate(linhas):
            nome, tam_linha, trk, esp = ('titulo', tam, 0.0, 1.5) if n == 0 else ('texto', tam * 0.64, 0.1, 1.6)
            f = fonte(nome, tam_linha)
            larg = sum(f.getlength(w) + f.size * trk * (len(w) - 1) for w in linha) + f.getlength(' ') * esp * (len(linha) - 1)
            if larg > S(LARGURA_UTIL):
                f = fonte(nome, tam_linha * S(LARGURA_UTIL) / larg)
            pecas = [palavra_da_historia(w, f, DOURADO_DO_TITULO if norm(w.strip('.,?!:;')) in destaque
                                         else BRANCO_DO_TITULO, trk) for w in linha]
            espaco = f.getlength(' ') * esp
            xx = S(MEIO_X) - (sum(im.width - 2 * mg for im, mg in pecas) + espaco * (len(linha) - 1)) / 2
            yy = y + n * S(tam * 1.22)
            for im, mg in pecas:
                quando = self.tempos[min(i, len(self.tempos) - 1)] if self.tempos else self.t0
                k = clamp((t - quando) / self.PALAVRA_DA_HISTORIA)
                if k > 0:
                    colar(q, im, xx + (im.width - 2 * mg) / 2, yy + S(12) * (1 - ease_out(k)), 1.0, a * k)
                xx += im.width - 2 * mg + espaco
                i += 1

    def fim_da_fala(self):
        """Tarefa 115c: (o começo da primeira, o começo da última) palavra do título que a voz diz, ou None."""
        return (self.tempos[0], self.tempos[-1]) if self.tempos else None

    def desenhar(self, t, q, d, cx, cam):
        if getattr(self.mapa, 'historia', False):  # tarefa 115c: o título do Isso Virou História
            return self.desenhar_historia(t, q)
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        if a <= 0: return
        tam = self.s.get('tam', 120)
        atlas = no_atlas(self.mapa)  # tarefa 60: no Atlas, o título do GeoGlobeTales (o "1998"), em Montserrat
        nome_da_fonte = 'legenda' if atlas else 'titulo'
        f = fonte(nome_da_fonte, tam)
        # tarefa 98: deitada, o título de duas linhas cabe com o meio em 210 (a altura proporcional, 169, cortava o alto)
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', 210 if deitado() else 300)))
        linhas = self.s['texto'].split('\n')
        larga = max(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(ln, font=f) for ln in linhas)
        if larga > S(LARGURA_UTIL):  # texto comprido encolhe para caber (Short 07: o título encostava nas bordas)
            tam = tam * S(LARGURA_UTIL) / larga
            f = fonte(nome_da_fonte, tam)
        if atlas and self.tempos:  # tarefa 90
            self.desenhar_palavra_por_palavra(t, q, f, x, y, self.k_out(t))
            return
        if atlas and self.s.get('complemento') and getattr(self.mapa, 'tema', None) == 'atlas2':  # tarefa 94
            colar(q, self.com_complemento(f), x, y, 0.55 + 0.45 * k, a)
            return
        if atlas:
            colar(q, texto_moderno(self.s['texto'], f, hexcor(self.s.get('cor', '#ffffff'))[:3], 3), x, y, 0.55 + 0.45 * k, a)
            return
        tmp = Image.new('RGBA', (int(S(BASE_W)), int(S(tam * 1.35 * len(linhas) + 60))), (0, 0, 0, 0))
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
        im = faixa_img(self.s['texto'], self.s.get('tam', 44), self.s.get('cor', '#a8261f'),
                       'legenda' if no_atlas(self.mapa) else 'faixa')  # tarefa 60: no Atlas, a letra moderna
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(500))))
        if k < 1:
            w = max(1, int(im.width * (0.15 + 0.85 * k)))
            im = im.resize((w, im.height), Image.BILINEAR)
        colar(q, im, x, y, 1.0, a * clamp(k * 2))

class Rotulo(Elemento):
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        if self.s.get('bandeira') or self.s.get('alfinete'):  # tarefa 60, Atlas: o alfinete do GeoGlobeTales
            return self.desenhar_alfinete(q, cx, k, a)
        f = fonte('texto', self.s.get('tam', 30))
        estilo = self.s.get('estilo', 'escuro')
        if estilo == 'claro':
            im = caixa_texto(self.s['texto'], f, S(16), S(10), '#f3e9cf', '#2e2219', raio=int(S(8)), borda='#2e2219')
        else:
            im = caixa_texto(self.s['texto'], f, S(16), S(10), '#2e2219', '#fff4dc', raio=int(S(8)))
        x, y = self.pos(cx)
        dx, dy = self.s.get('desloc', [0, 0])
        colar(q, im, x + S(dx), y + S(dy), 0.6 + 0.4 * k, a)

    def desenhar_alfinete(self, q, cx, k, a):
        """Tarefa 60: o ponto branco no lugar e, em cima dele, a bandeira e o nome em branco, ligados por uma haste."""
        x, y = self.pos(cx)
        dx, dy = self.s.get('desloc', [0, -46])
        r = S(9)
        ponto = Image.new('RGBA', (int(r * 2 + 4), int(r * 2 + 4)), (0, 0, 0, 0))
        ImageDraw.Draw(ponto).ellipse((2, 2, 2 + r * 2, 2 + r * 2), fill=(255, 255, 255, 255), outline=(25, 25, 25, 220),
                                      width=max(1, round(S(3))))
        haste = Image.new('RGBA', (max(2, round(S(3))), max(1, int(abs(S(dy)) - S(24)))), (255, 255, 255, 235))
        colar(q, haste, x + S(dx) / 2, y + S(dy) / 2, 1.0, a * clamp(k), registrar=False)
        colar(q, ponto, x, y, 0.5 + 0.5 * k, a, registrar=False)
        colar(q, self.etiqueta_da_bandeira(), x + S(dx), y + S(dy) - S(10), 0.6 + 0.4 * k, a)

    def etiqueta_da_bandeira(self):
        chave = ('alfinete', self.s['texto'], self.s.get('bandeira'), self.s.get('tam', 34))
        if chave not in _cache:
            nome = texto_moderno(self.s['texto'], fonte('legenda', self.s.get('tam', 34)), (255, 255, 255), 2)
            bandeira = bandeira_de(self.s.get('bandeira'))
            if bandeira is None:
                _cache[chave] = nome
            else:
                h = int(nome.height - S(30))
                b = bandeira.resize((max(1, round(bandeira.width * h / bandeira.height)), h), Image.LANCZOS)
                moldura = Image.new('RGBA', (b.width + 2, b.height + 2), (25, 25, 25, 200))
                moldura.alpha_composite(b, (1, 1))
                im = Image.new('RGBA', (int(moldura.width + S(8) + nome.width - S(16)), nome.height), (0, 0, 0, 0))
                im.alpha_composite(moldura, (0, (nome.height - moldura.height) // 2))
                im.alpha_composite(nome, (int(moldura.width + S(8) - S(16)), 0))
                _cache[chave] = im
        return _cache[chave]

class Etiqueta(Elemento):
    """Tarefa 60, só no Atlas: a etiqueta de duas cores do GeoGlobeTales ("27 anos" na caixa vermelha e "andando" em
    branco embaixo, um pouco para a direita), meio inclinada, que entra pulando."""
    Z = 7
    def preparar(self):
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))

    def imagem(self):
        chave = ('etiqueta', self.s['texto'], self.s.get('complemento'), self.s.get('cor', '#d7263d'), self.s.get('tam', 48),
                 self.s.get('inclinar', -4))
        if chave not in _cache:
            f = fonte('legenda', self.s.get('tam', 48))
            caixa = caixa_texto(self.s['texto'], f, S(14), S(6), self.s.get('cor', '#d7263d'), '#ffffff', raio=int(S(4)))
            resto = texto_moderno(self.s['complemento'], f, (255, 255, 255), 2) if self.s.get('complemento') else None
            w = max(caixa.width, int(resto.width + S(70)) if resto else 0)
            h = caixa.height + (int(resto.height - S(26)) if resto else 0)
            im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
            im.alpha_composite(caixa, (0, 0))
            if resto:
                im.alpha_composite(resto, (int(w - resto.width), int(caixa.height - S(26))))
            ang = float(self.s.get('inclinar', -4))
            _cache[chave] = im.rotate(ang, resample=Image.BICUBIC, expand=True) if ang else im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        if a <= 0:
            return
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(640))))
        colar(q, self.imagem(), x, y, 0.5 + 0.5 * k, a)

# Tarefa 68 (pedido do Wedson no vídeo 02 do Lupa no Mapa, o El Niño: "ele criou uns navios branquinhos de recorte, mas
# poderia colocar uns naviozinhos legais, bem feitinhos, alinhados com o design do vídeo, inclusive as animações dos navios
# se movimentando quando for o caso"): no Atlas, o ícone de barco vira um navio desenhado no estilo das figurinhas
# (assets/navios_atlas, gerados no ComfyUI), que vira para o lado em que anda (`mover`) e deixa espuma atrás. Nos outros
# visuais, o ícone continua o mesmo.
NAVIOS_DO_ATLAS = os.path.join(ASSETS, 'navios_atlas')
NAVIO_POR_PALAVRA = (('caravel', 'caravela'), ('galleon', 'caravela'), ('sailing-ship', 'caravela'), ('drakkar', 'caravela'),
                     ('cargo', 'cargueiro'), ('container', 'cargueiro'), ('tanker', 'cargueiro'), ('freighter', 'cargueiro'),
                     ('steamship', 'cargueiro'), ('cruise', 'cargueiro'), ('fishing', 'pesqueiro'), ('trawler', 'pesqueiro'),
                     ('rowboat', 'pesqueiro'), ('sailboat', 'veleiro'), ('yacht', 'veleiro'))
NAO_E_NAVIO = ('sinking', 'wreck', 'wheel', 'anchor')

def navio_do_icone(nome):
    """'caravel' -> 'caravela', 'delapouite/cargo-ship' -> 'cargueiro'; o que não é barco (ou é o naufrágio, a âncora, o
    timão) -> None."""
    n = str(nome).split('/')[-1].lower()
    if any(p in n for p in NAO_E_NAVIO):
        return None
    return next((tipo for palavra, tipo in NAVIO_POR_PALAVRA if palavra in n), None)

def imagem_do_navio(tipo, altura, esquerda):
    """O navio de lado, com o contorno branco das figurinhas; o desenho olha para a direita e é espelhado para a esquerda."""
    k = ('navio', tipo, int(altura), esquerda)
    if k not in _cache:
        im = Image.open(os.path.join(NAVIOS_DO_ATLAS, tipo + '.png')).convert('RGBA')
        im = im.resize((max(1, round(im.width * altura / im.height)), max(1, int(altura))), Image.LANCZOS)
        _cache[k] = recorte_com_contorno(ImageOps.mirror(im) if esquerda else im, S(5))
    return _cache[k]

def desenhar_espuma(q, cauda, popa, larg, alfa):
    """A esteira do navio, em V: a faixa de espuma no meio, que afina e some para trás, e as duas ondas que abrem para
    os lados, mais fracas, da popa até a cauda."""
    (xa, ya), (xb, yb) = cauda, popa
    comp = math.hypot(xb - xa, yb - ya)
    if alfa <= 0.02 or comp < 2:
        return
    camada = Image.new('RGBA', q.size, (0, 0, 0, 0)); d = ImageDraw.Draw(camada)
    px, py = -(yb - ya) / comp, (xb - xa) / comp  # a perpendicular da rota
    n = 16
    for i in range(n):
        k0, k1 = i / n, (i + 1) / n
        p0, p1 = (lerp(xa, xb, k0), lerp(ya, yb, k0)), (lerp(xa, xb, k1), lerp(ya, yb, k1))
        d.line([p0, p1], fill=(255, 255, 255, int(210 * alfa * k1 ** 1.4)), width=max(1, int(larg * (0.2 + 0.8 * k1))))
        for lado in (-1, 1):  # as ondas do V abrem conforme se afastam da popa
            a0, a1 = (1 - k0) * comp * 0.22 * lado, (1 - k1) * comp * 0.22 * lado
            d.line([(p0[0] + px * a0, p0[1] + py * a0), (p1[0] + px * a1, p1[1] + py * a1)],
                   fill=(255, 255, 255, int(120 * alfa * k1 ** 1.6)), width=max(1, int(larg * 0.22)))
    q.alpha_composite(camada.filter(ImageFilter.GaussianBlur(S(2))))

class Icone(Elemento):
    # tarefa 44 (pedido do Wedson, 09/11: "tá muito paradinho"): depois de entrar, o bonequinho sobe e desce uns pixels e
    # inclina um pouco, cada um no seu ritmo; "movimento" aumenta (2), diminui (0,5) ou tira (0) o balanço
    BALANCO_PX, BALANCO_GRAUS = 5, 3.0
    RITMO_SOBE, RITMO_INCLINA = 0.55, 0.4  # voltas por segundo

    def preparar(self):
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))
        # a fase e o ritmo vêm do próprio ícone (e não do hash do Python, que muda entre os processos do render paralelo):
        # o mesmo bonequinho mexe igual em todos os quadros, e dois lado a lado não mexem juntos
        semente = zlib.crc32(json.dumps([self.s.get('icone'), self.s.get('pos'), self.s.get('desloc'), self.cena],
                                        sort_keys=True, default=str).encode())
        self.fase = (semente % 6283) / 1000.0
        self.ritmo = 0.85 + ((semente // 6283) % 31) / 100.0

    def balanco(self, t):
        """(quanto desce, em px da tela, e quanto inclina, em graus) no instante t: nada durante a entrada."""
        forca = float(self.s.get('movimento', 1.0))
        if forca <= 0:
            return 0.0, 0.0
        idade = t - self.t0
        liga = clamp((idade - self.entra) / 0.4)  # começa macio, depois que o ícone terminou de entrar
        if liga <= 0:
            return 0.0, 0.0
        sobe = math.sin(idade * 2 * math.pi * self.RITMO_SOBE * self.ritmo + self.fase)
        inclina = math.sin(idade * 2 * math.pi * self.RITMO_INCLINA * self.ritmo + self.fase * 1.7)
        return S(self.BALANCO_PX) * forca * liga * sobe, self.BALANCO_GRAUS * forca * liga * inclina
    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t), 2.2); a = self.k_out(t)
        if a <= 0 or k <= 0: return
        tam = self.s.get('tam', 90)
        if self.s.get('escala_zoom'):
            tam = tam * (cam[2] / self.s['escala_zoom']) ** 0.5
        navio = navio_do_icone(self.s['icone']) if no_atlas(self.mapa) else None  # tarefa 68
        x, y = self.pos(cx)
        dx, dy = self.s.get('desloc', [0, 0])
        x += S(dx); y += S(dy)
        esquerda, esteira = bool(self.s.get('virar')), None
        if 'mover' in self.s:
            mv = self.s['mover']
            ta = self.L.tempo(mv['em'], self.cena); tb = ta + mv.get('dur', 1.5)
            kk = ease_in_out((t - ta) / (tb - ta)) if tb > ta else 1
            p2 = mv['para']
            x2, y2 = (S(p2['x']), S(p2['y'])) if isinstance(p2, dict) else self.mapa.para_tela(cx, p2[0], p2[1])
            if navio and abs(x2 - x) > 1:
                esquerda = x2 < x  # o navio olha para onde vai
            if navio and t > ta:
                esteira = (x, y, tb)
            x, y = lerp(x, x2, kk), lerp(y, y2, kk)
        cor = self.s.get('cor', '#2e2219')
        if self.s['icone'] == 'cross-mark' and getattr(self.mapa, 'historia', False):
            cor = VERMELHO_DO_X  # tarefa 118c: no Atlas novo, o X é sempre o vermelho (o branco sumia no contorno)
        im = imagem_do_navio(navio, S(tam * 0.9), esquerda) if navio else adesivo(self.s['icone'], S(tam), cor)
        if esteira:  # a espuma atrás da popa, na linha da água, e que some depois da chegada
            xa, ya, tb = esteira
            comp = math.hypot(x - xa, y - ya)
            if comp > 1:
                ux, uy = (x - xa) / comp, (y - ya) / comp
                popa = (x - ux * im.width * 0.36, y + im.height * 0.26)
                cauda = min(comp, S(280))
                desenhar_espuma(q, (popa[0] - ux * cauda, popa[1] - uy * cauda), popa, S(16),
                                a * (1 - clamp((t - tb) / 0.8)))
        if self.s.get('pulsar'):
            k = k * (1 + 0.06 * math.sin(t * 6))
        desce, inclina = self.balanco(t)
        y += desce
        if self.s.get('brilho'):  # tarefa 62: o halo do Atlas
            im = com_brilho(im, self.s['brilho'], S(14), forca_do_brilho(self.s, t))
        if abs(inclina) > 0.05:
            im = im.rotate(inclina, resample=Image.BICUBIC, expand=True)
        colar(q, im, x, y, k, a)
        if self.s.get('riscar'):
            tr = self.L.tempo(self.s['riscar'], self.cena)
            kr = ease_back(clamp((t - tr) / 0.35))
            if kr > 0:
                xm = adesivo('cross-mark', S(tam * 0.9), '#c0281e')
                colar(q, xm, x, y, kr, a)

CURTIR_3D = os.path.join(ASSETS, 'curtir_3d')  # tarefa 95: o polegar, o sino e a mãozinha 3D (Fluent Emoji, MIT)

def icone_3d(nome, tam):
    """Um dos ícones 3D do like do Atlas 2.0, no tamanho pedido."""
    k = ('icone_3d', nome, int(tam))
    if k not in _cache:
        im = Image.open(os.path.join(CURTIR_3D, f'{nome}.png')).convert('RGBA')
        _cache[k] = im.resize((max(1, int(tam)), max(1, int(tam))), Image.LANCZOS)
    return _cache[k]

class Curtir(Elemento):
    """Botão de curtir (regra do pedido de like): entra com um pop, leva um clique (afunda, volta e muda de cor) e sai.
    Ao lado dele entra o INSCREVA-SE (tarefa 43, pedido do Wedson: "na hora que pedir o like, pedir para se inscrever
    também"), que leva o próprio clique e vira INSCRITO, como no YouTube; `"inscrever": false` deixa só o CURTIR.
    Fica logo acima da legenda (ou em `y`, ou em `pos`) e dura `dur` segundos (padrão 2,4 com a inscrição e 1,6 sem), sem
    passar do fim da cena: numa troca de câmera ele sairia por cima da cena seguinte. Dura sempre o bastante para os
    cliques aparecerem inteiros."""
    Z = 9
    CLIQUE, APERTO = 0.55, 0.3  # o clique, em segundos depois da entrada, e quanto ele dura
    INSCRICAO, CLIQUE_DA_INSCRICAO = 0.75, 1.25  # quando o INSCREVA-SE entra e quando leva o clique
    CREME = '#fff4dc'
    VERMELHO_DO_YOUTUBE, INSCRITO = '#cc1f1f', '#3a3a3a'
    ESPACO = 24  # px entre os dois botões

    def preparar(self):
        self.inscrever = self.s.get('inscrever', True) is not False
        if getattr(self.mapa, 'tema', None) == 'atlas2':  # tarefa 95: o estilo do aplicativo, na lateral
            self.preparar_lateral()
            return
        self.t_clique = self.t0 + self.CLIQUE
        self.t_inscricao = self.t0 + self.INSCRICAO if self.inscrever else None
        self.t_clique_inscricao = self.t0 + self.CLIQUE_DA_INSCRICAO if self.inscrever else None
        if self.s.get('ate') is None:
            self.t1 = min(self.t0 + float(self.s.get('dur', 2.4 if self.inscrever else 1.6)), self.L.fim_cena(self.cena))
        self.t1 = max(self.t1, (self.t_clique_inscricao or self.t_clique) + self.APERTO + 0.05)
        if self.s.get('som', 'pop'):
            volume = self.s.get('volume', 0.45)
            self.sfx.append((self.t0, self.s.get('som', 'pop'), volume))
            self.sfx.append((self.t_clique, 'tique', min(1.0, volume * 1.2)))
            if self.inscrever:
                self.sfx.append((self.t_inscricao, self.s.get('som', 'pop'), volume))
                self.sfx.append((self.t_clique_inscricao, 'tique', min(1.0, volume * 1.2)))

    def inscricao_img(self, apertado):
        """O INSCREVA-SE vermelho que, no clique, vira INSCRITO cinza (como o botão do YouTube)."""
        tam = self.s.get('tam', 58)
        texto = 'INSCRITO' if apertado else 'INSCREVA-SE'
        k = ('inscricao', texto, tam, ESCALA)
        if k in _cache:
            return _cache[k]
        f = fonte('texto', tam)
        l, t, r, b = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), texto, font=f, anchor='lt')
        pad = S(tam * 0.45)
        h = max(S(tam * 1.25), b - t) + pad
        w = pad * 1.3 + (r - l) + pad * 1.3
        im, d = caixa_com_sombra(w, h, h / 2, self.INSCRITO if apertado else self.VERMELHO_DO_YOUTUBE, borda=self.CREME,
                                 larg_borda=4)
        d.text((pad * 1.3 - l, (h - (b - t)) / 2 - t), texto, font=f, fill=hexcor(self.CREME), anchor='lt')
        _cache[k] = im
        return im

    @staticmethod
    def _apertar(k, t, t_clique, aperto):
        kc = (t - t_clique) / aperto
        if 0 <= kc <= 1:  # afunda na primeira metade e passa um pouco do tamanho na volta
            k *= 1 - 0.12 * math.sin(math.pi * kc * 2) if kc < 0.5 else 1 + 0.08 * math.sin(math.pi * (kc - 0.5) * 2)
        return k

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

    # ------------------------------------------------------------- tarefa 95: o like do Atlas 2.0, na lateral
    # Pedido do Wedson em 13/11 ("o pedido de like via emoji ali tá feio [...] mais moderno, 3D, animado"; dos três
    # modelos, "eu gostei mais do estilo 3"): os botões redondos de curtir e de se inscrever na lateral direita, como no
    # aplicativo, com o polegar e o sino 3D. A mãozinha 3D toca um e depois o outro; o círculo pisca, fica vermelho e solta
    # uma onda, o polegar pula com o "+1", e o sino toca. Entram e saem deslizando pela direita.
    LATERAL_X, LATERAL_Y, LATERAL_PASSO, LATERAL_RAIO = 112, 930, 200, 70  # px numa tela de 1080
    TOQUE, TOQUE_DA_INSCRICAO, SEGUNDO = 0.76, 1.62, 0.12  # s depois da entrada

    def preparar_lateral(self):
        self.entra, self.sai = 0.35, 0.3
        self.t_clique = self.t0 + self.TOQUE
        self.t_inscricao = self.t0 + self.SEGUNDO if self.inscrever else None
        self.t_clique_inscricao = self.t0 + self.TOQUE_DA_INSCRICAO if self.inscrever else None
        if self.s.get('ate') is None:
            self.t1 = min(self.t0 + float(self.s.get('dur', 2.55 if self.inscrever else 1.7)), self.L.fim_cena(self.cena))
        self.t1 = max(self.t1, (self.t_clique_inscricao or self.t_clique) + 0.5)
        if self.s.get('som', 'pop'):
            volume = self.s.get('volume', 0.45)
            self.sfx.append((self.t0, self.s.get('som', 'pop'), volume))
            if self.inscrever:
                self.sfx.append((self.t_inscricao, self.s.get('som', 'pop'), volume))
            self.sfx.append((self.t_clique, 'tique', min(1.0, volume * 1.2)))
            if self.inscrever:
                self.sfx.append((self.t_clique_inscricao, 'tique', min(1.0, volume * 1.2)))
                self.sfx.append((self.t_clique_inscricao + 0.14, 'sino', volume * 0.8))  # depois do clique (o colado some)

    def centro_do_botao(self, i):
        """O centro do botão i (0 o de curtir, 1 o de se inscrever) quando ele está no lugar."""
        y = S(self.s.get('y', Y(self.LATERAL_Y))) + i * S(Y(self.LATERAL_PASSO))
        return S(BASE_W - self.LATERAL_X), y

    @staticmethod
    def circulo_3d(ativo, raio):
        """O botão redondo: escuro e translúcido, ou vermelho em degradê depois do toque, com a borda clara e sombra."""
        k = ('circulo_3d', ativo, raio)
        if k not in _cache:
            lado = 2 * raio + int(S(40))
            im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
            forma = Image.new('L', (2 * raio, 2 * raio), 0)
            ImageDraw.Draw(forma).ellipse((0, 0, 2 * raio - 1, 2 * raio - 1), fill=255)
            sombra = Image.new('L', (lado, lado), 0)
            sombra.paste(forma.point(lambda v: v // 2), (int(S(20)), int(S(28))))
            im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(10))))
            topo, base = ((255, 70, 70), (200, 0, 0)) if ativo else ((40, 40, 48), (10, 10, 14))
            corpo = Image.new('RGBA', (2 * raio, 2 * raio))
            dc = ImageDraw.Draw(corpo)
            for y in range(2 * raio):
                dc.line([(0, y), (2 * raio, y)], fill=tuple(int(lerp(a, b, y / max(1, 2 * raio - 1))) for a, b in zip(topo, base)) + (255,))
            if not ativo:
                corpo.putalpha(150)
            ImageDraw.Draw(corpo).ellipse((1, 1, 2 * raio - 2, 2 * raio - 2), outline=(255, 255, 255, 120), width=max(2, int(S(3))))
            im.paste(corpo, (int(S(20)), int(S(20))), forma)
            _cache[k] = im
        return _cache[k]

    def desenhar_lateral(self, t, q, cx):
        r = int(S(self.LATERAL_RAIO))
        saindo = ease_in_out(1 - self.k_out(t)) if t > self.t1 else 0.0
        botoes = [(0, 'polegar', self.t0, self.t_clique, 'Curtir', 'Curtido')]
        if self.inscrever:
            botoes.append((1, 'sino', self.t_inscricao, self.t_clique_inscricao, 'Inscrever', 'Inscrito'))
        for i, nome, t_in, t_toque, rotulo, feito in botoes:
            k = ease_back(clamp((t - t_in) / self.entra), 1.6) if t > t_in else 0.0
            if k <= 0:
                continue
            x0, y = self.centro_do_botao(i)
            x = lerp(S(BASE_W + 120), x0, k) + S(240) * saindo
            ativo = t >= t_toque
            pulo = math.sin(math.pi * clamp((t - t_toque) / 0.3)) if ativo else 0.0
            colar(q, self.circulo_3d(ativo, r), x, y, 1 + 0.12 * math.sin(math.pi * clamp((t - t_toque) / 0.25)) if ativo else 1.0, 1.0)
            if ativo and t - t_toque < 0.12:  # o clarão do toque
                colar(q, self.circulo_3d(False, r), x, y, 1.0, 0.0, registrar=False)
                branco = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
                ImageDraw.Draw(branco).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=(255, 255, 255, int(255 * (1 - (t - t_toque) / 0.12))))
                q.alpha_composite(branco, (int(x - r), int(y - r)))
            onda = (t - t_toque) / 0.5
            if 0 < onda < 1:  # a onda que sai do botão
                ro = r * (1 + 1.1 * ease_out(onda))
                camada, (ox, oy) = _camada_local(q, [(x - ro, y - ro), (x + ro, y + ro)], S(8))
                if camada is not None:
                    ImageDraw.Draw(camada).ellipse((x - ox - ro, y - oy - ro, x - ox + ro, y - oy + ro),
                                                   outline=(255, 255, 255, int(220 * (1 - onda))), width=max(2, int(S(5))))
                    q.alpha_composite(camada, (ox, oy))
            if nome == 'sino':
                s = t - t_toque
                gira = 22 * math.sin(2 * math.pi * 6 * s) * math.exp(-3.2 * s) if s > 0 else 0.0
            else:
                gira = -14 * pulo
            ic = icone_3d(nome, int(S(96)))
            colar(q, ic.rotate(gira, resample=Image.BICUBIC, expand=True) if gira else ic, x, y - S(2), 1 + 0.35 * pulo, 1.0)
            colar(q, texto_moderno(feito if ativo else rotulo, fonte('texto', 30), (255, 255, 255), 2), x, y + r + S(24), 1.0, 1.0)
            mais = (t - t_toque) / 0.7
            if nome == 'polegar' and 0 < mais < 1:
                colar(q, texto_moderno('+1', fonte('legenda', 54), (255, 255, 255), 3), x - S(70), y - S(30) - S(110) * ease_out(mais),
                      0.8 + 0.3 * ease_back(min(1.0, mais * 3)), 1 - mais ** 3, registrar=False)
        self.desenhar_mao(t, q)

    def desenhar_mao(self, t, q):
        """A mãozinha 3D: entra por baixo, toca o curtir, desce até o de se inscrever, toca e sai."""
        (x0, y1), (_, y2) = self.centro_do_botao(0), self.centro_do_botao(1)
        s = t - self.t0
        fim = (self.TOQUE_DA_INSCRICAO if self.inscrever else self.TOQUE) + 0.28
        if not 0.35 < s < fim + 0.3:
            return
        if s < 0.66:
            k = ease_out((s - 0.35) / 0.31); x, y = lerp(x0 - S(320), x0, k), lerp(y1 + S(380), y1, k)
        elif not self.inscrever or s < 1.3:
            x, y = x0, y1
            if s > fim:
                k = ease_in_out((s - fim) / 0.3); x, y = lerp(x0, x0 - S(300), k), lerp(y1, y1 + S(420), k)
        elif s < 1.52:
            k = ease_in_out((s - 1.3) / 0.22); x, y = x0, lerp(y1, y2, k)
        elif s < fim:
            x, y = x0, y2
        else:
            k = ease_in_out((s - fim) / 0.3); x, y = lerp(x0, x0 - S(300), k), lerp(y2, y2 + S(420), k)
        toque = self.t_clique if (not self.inscrever or s < 1.3) else self.t_clique_inscricao
        k = clamp((t - toque + 0.06) / 0.12)
        aperta = math.sin(math.pi * k) if 0 < k < 1 else 0.0
        mao = icone_3d('mao', int(S(120))).rotate(12, resample=Image.BICUBIC, expand=True)
        colar(q, mao, x - S(20) + S(26), y + S(58) + S(12) * aperta, 1 - 0.08 * aperta, 1.0, registrar=False)

    def desenhar(self, t, q, d, cx, cam):
        if getattr(self.mapa, 'tema', None) == 'atlas2':  # tarefa 95
            if self.k_out(t) > 0 and t >= self.t0:
                self.desenhar_lateral(t, q, cx)
            return
        k = ease_back(self.k_in(t), 2.2); a = self.k_out(t)
        if a <= 0 or k <= 0: return
        k = self._apertar(k, t, self.t_clique, self.APERTO)
        y_padrao = self.L.proj.get('y_legenda', Y(1440)) - Y(190)  # logo acima da legenda, acompanhando a altura dela
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', y_padrao)))
        curtir = self.botao_img(t >= self.t_clique)
        if not self.inscrever:
            colar(q, curtir, x, y, k, a)
            return
        inscricao = self.inscricao_img(t >= self.t_clique_inscricao)  # os dois lado a lado, centrados onde era o botão
        largura = curtir.width + S(self.ESPACO) + max(inscricao.width, self.inscricao_img(True).width)
        x_curtir = x - largura / 2 + curtir.width / 2
        x_inscricao = x - largura / 2 + curtir.width + S(self.ESPACO) + inscricao.width / 2
        colar(q, curtir, x_curtir, y, k, a)
        ki = ease_back(clamp((t - self.t_inscricao) / self.entra), 2.2) if t >= self.t_inscricao else 0
        if ki > 0:
            colar(q, inscricao, x_inscricao, y, self._apertar(ki, t, self.t_clique_inscricao, self.APERTO), a)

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
        def tempos():
            for i, ln in enumerate(self.s['linhas']):
                ln['_t'] = self.L.tempo(ln.get('em'), self.cena, self.t0 + 0.3 + i * 0.5)
        tempos()
        if self.s['linhas'] and self.entrar_junto(min(ln['_t'] for ln in self.s['linhas'])):
            tempos()
        if self.s['linhas']:
            self.t1 = max(self.t1, max(ln['_t'] for ln in self.s['linhas']) + self.MOSTRA)
        self.sfx.append((self.t0, 'faixa', 0.5))
        for ln in self.s['linhas']:
            self.sfx.append((ln['_t'], 'impacto' if ln.get('forte') else 'pop', 0.35))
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
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=PAPEL + (255,), outline=TINTA + (255,), width=int(S(5)))
        y = S(40)
        if self.s.get('titulo'):
            dd.text((w / 2, y + S(18)), self.s['titulo'], font=fonte('faixa', 44), fill=DESTAQUE, anchor='mm')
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
                dd.text((S(170), y + S(66)), txt, font=fonte('titulo', 76), fill=TINTA, anchor='lm')
                tw = dd.textlength(txt, font=fonte('titulo', 76))
                dd.text((S(190) + tw, y + S(72)), ln.get('rotulo', ''), font=fonte('texto', 34), fill=DESTAQUE, anchor='lm')
            y += S(132)
        x, yy = (S(MEIO_X), S(self.s.get('y', Y(960)))) if 'pos' not in self.s else self.pos(cx)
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
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=PAPEL + (255,), outline=TINTA + (255,), width=int(S(5)))
        dd.text((w / 2, S(62)), self.s.get('titulo', 'PREÇO DA COMIDA'), font=fonte('faixa', 46), fill=DESTAQUE, anchor='mm')
        ic = adesivo(self.s.get('icone', 'grain-bundle'), S(150), '#c8962e')
        im.alpha_composite(ic, (int(S(40)), int(S(200))))
        # eixo
        gx0, gy0, gx1, gy1 = S(250), S(130), S(720), S(470)
        dd.line((gx0, gy1, gx1, gy1), fill=TINTA, width=int(S(4)))
        dd.line((gx0, gy0, gx0, gy1), fill=TINTA, width=int(S(4)))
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
            dd.ellipse((xy[-1][0] - S(12), xy[-1][1] - S(12), xy[-1][0] + S(12), xy[-1][1] + S(12)), fill=TINTA)
        if t > self.tq + 0.6:
            seta = adesivo('arrow-down' if os.path.exists(os.path.join(ASSETS, 'icones', 'arrow-down.png')) else 'chart', S(110), '#3c7846')
            im.alpha_composite(seta, (int(w - S(170)), int(S(110))))
        x, y = S(MEIO_X), S(self.s.get('y', Y(960)))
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
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(Y(900)))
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
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(Y(900)))
        colar(q, im, x, y, 1.0, a)

class Barras(Elemento):
    def preparar(self):
        barras = self.s['barras']
        def tempos():
            for i, b in enumerate(barras):
                b['_t'] = self.L.tempo(b.get('em'), self.cena, self.t0 + 0.4 + i * 0.9)
        tempos()
        if barras and self.entrar_junto(min(b['_t'] for b in barras)):
            tempos()
        if barras:  # Short 06: a última barra começava no fim da cena e o número dela ("UNS 5 DIAS") nunca aparecia
            self.t1 = max(self.t1, max(b['_t'] for b in barras) + self.MOSTRA)
        for b in barras:  # perto da saída, a barra enche mais depressa (longe dela, 1 s, como sempre)
            b['_dur'] = clamp(self.t1 - b['_t'] - 0.9, 0.35, 1.0)
        self.sfx.append((self.t0, 'faixa', 0.5))
        for b in barras:
            self.sfx.append((b['_t'], 'whoosh', 0.35))

    def enchida(self, b, t):
        """Quanto a barra b já encheu no instante t (0 a 1); o número aparece depois de 0,6."""
        return ease_out(clamp((t - b['_t']) / b.get('_dur', 1.0)))

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0: return
        w, h = S(860), S(80 + 150 * len(self.s['barras']))
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=PAPEL + (255,), outline=TINTA + (255,), width=int(S(5)))
        y = S(50)
        for b in self.s['barras']:
            kb = self.enchida(b, t)
            dd.text((S(40), y + S(18)), b['rotulo'], font=fonte('texto', 36), fill=TINTA, anchor='lm')
            bw = (w - S(80)) * b['frac'] * kb
            dd.rounded_rectangle((S(40), y + S(50), S(40) + max(S(16), bw), y + S(100)), S(12), fill=hexcor(b.get('cor', '#a8261f')))
            if kb > 0.6:
                fv = fonte('titulo', 46)
                tv = dd.textlength(b['valor'], font=fv)
                if bw > tv + S(50):
                    dd.text((S(40) + bw - S(20), y + S(77)), b['valor'], font=fv, fill=(255, 246, 228), anchor='rm')
                else:
                    dd.text((S(40) + max(S(16), bw) + S(16), y + S(77)), b['valor'], font=fv, fill=TINTA, anchor='lm')
            y += S(150)
        x, yy = S(MEIO_X), S(self.s.get('y', Y(960)))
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
                x, y = mapa.proj_pergaminho(lon, lat)  # as máscaras são da base do pergaminho, nos dois visuais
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

# ----------------------------------------------------------------- desenhos da tarefa 34: área, linha, lupa e corte
TINTA = (46, 34, 25)            # o marrom do contorno da costa
PAPEL = (243, 233, 207)         # o creme dos painéis
DESTAQUE = (120, 30, 24)        # o vermelho-escuro dos títulos e rótulos dos painéis
PAPEL_JANELA = (238, 229, 203)  # o papel de desenho do esquema
PAPEL_GRADE = (225, 213, 184)   # a quadrícula dele
# tarefa 62 (11/11, o painel "A REGRA" do vídeo 01 do Lupa no Mapa saiu em papel e letra antiga): no Atlas, os painéis saem
# como no GeoGlobeTales, cartão branco, texto escuro e letra Montserrat. O pergaminho e o satélite ficam com o papel.
ESTILO_CLASSICO = {'PAPEL': PAPEL, 'TINTA': TINTA, 'DESTAQUE': DESTAQUE, 'PAPEL_JANELA': PAPEL_JANELA, 'PAPEL_GRADE': PAPEL_GRADE}
ESTILO_MODERNO = {'PAPEL': (250, 251, 253), 'TINTA': (29, 36, 51), 'DESTAQUE': (215, 38, 61), 'PAPEL_JANELA': (241, 244, 248),
                  'PAPEL_GRADE': (222, 228, 236)}
FONTES_CLASSICAS = dict(ARQUIVOS_DAS_FONTES)
FONTES_MODERNAS = {**FONTES_CLASSICAS, 'titulo': 'Montserrat-Black.ttf', 'faixa': 'Montserrat-ExtraBold.ttf'}
# Tarefa 115 (15/11), o modo história do Atlas 2.0: as letras do Isso Virou História, de licença livre (SIL OFL; ver
# fontes/OFL_AlegreyaSans.txt e OFL_EBGaramond.txt). A Alegreya Sans no título, na legenda, nos números e nos nomes; a
# EB Garamond no ano da linha do tempo.
FONTES_DA_HISTORIA = {**FONTES_MODERNAS, 'titulo': 'AlegreyaSans-Black.ttf', 'faixa': 'AlegreyaSans-ExtraBold.ttf',
                      'legenda': 'AlegreyaSans-Black.ttf', 'texto': 'AlegreyaSans-ExtraBold.ttf',
                      'leve': 'AlegreyaSans-Bold.ttf'}

def usar_estilo(moderno, historia=False):
    """As cores e as letras dos painéis do vídeo (o motor desenha um vídeo por processo): as modernas no Atlas; no modo
    história (tarefa 115), as letras do Isso Virou História."""
    cores, fontes = ((ESTILO_MODERNO, FONTES_DA_HISTORIA if historia else FONTES_MODERNAS) if moderno
                     else (ESTILO_CLASSICO, FONTES_CLASSICAS))
    if ARQUIVOS_DAS_FONTES == fontes and PAPEL == cores['PAPEL']:
        return
    globals().update(cores)
    ARQUIVOS_DAS_FONTES.clear(); ARQUIVOS_DAS_FONTES.update(fontes)
    _fontes.clear(); _cache.clear()
AGUA = '#3f6f8f'
ESTILOS_DE_AREA = {             # preenchimento, contorno, padrão por dentro
    'agua': (AGUA, TINTA, 'ondas'), 'lama': ('#7a6a45', TINTA, 'pontos'), 'campo': ('#8fa052', TINTA, 'listras'),
    'regiao': ('#a8261f', '#a8261f', None)}

def km_em_graus(lat, dx_km, dy_km):
    return dx_km / (111.32 * math.cos(math.radians(lat))), dy_km / 110.57

def pontos_da_forma(s):
    """[lon, lat] do contorno: "pontos" ou "elipse" {"centro", "raios_km", "angulo", "irregular"} (a margem de um lago
    de verdade não é uma elipse: "irregular" de 0 a 0.3 entorta a borda, sempre do mesmo jeito para a mesma "semente")."""
    if 'pontos' in s:
        return [tuple(p) for p in s['pontos']]
    e = s['elipse']
    lon0, lat0 = e['centro']; rx, ry = e.get('raios_km', [10, 6]); ang = math.radians(e.get('angulo', 0))
    irr = float(e.get('irregular', 0.12)); rnd = random.Random(s.get('semente', 3)); f1, f2 = rnd.random() * 6.3, rnd.random() * 6.3
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        r = 1 + irr * (0.55 * math.sin(3 * a + f1) + 0.3 * math.sin(5 * a + f2) + 0.15 * math.sin(9 * a + f1 * 2))
        x, y = rx * r * math.cos(a), ry * r * math.sin(a)
        dlon, dlat = km_em_graus(lat0, x * math.cos(ang) - y * math.sin(ang), x * math.sin(ang) + y * math.cos(ang))
        pts.append((lon0 + dlon, lat0 + dlat))
    return pts

def suavizar(pts, n=10):
    """Catmull-Rom: a linha passa por todos os pontos, sem quinas (traço feito à mão)."""
    if len(pts) < 3:
        return list(pts)
    out = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out

def recortar(pts, prog):
    """O começo da linha até a fração `prog` do comprimento."""
    if prog >= 1 or len(pts) < 2:
        return list(pts)
    comp = [0.0]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        comp.append(comp[-1] + math.hypot(xb - xa, yb - ya))
    alvo = comp[-1] * max(0.0, prog)
    out = [pts[0]]
    for i in range(1, len(pts)):
        if comp[i] >= alvo:
            k = (alvo - comp[i - 1]) / max(1e-6, comp[i] - comp[i - 1])
            out.append((lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)))
            return out
        out.append(pts[i])
    return out

def tracos(pts, traco, vao, desloc=0.0):
    """Os pedaços de uma linha tracejada (traço e vão em pixels); `desloc` anda com os traços (o fluxo da água)."""
    segs, atual, pos = [], [], -(desloc % (traco + vao))
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L < 0.5:
            continue
        s = 0.0
        while s < L:
            fase = (pos + s) % (traco + vao)
            dentro = fase < traco
            passo = min(L - s, (traco - fase) if dentro else (traco + vao - fase))
            passo = max(passo, 0.5)
            k0, k1 = s / L, min(1.0, (s + passo) / L)
            p0 = (lerp(xa, xb, k0), lerp(ya, yb, k0)); p1 = (lerp(xa, xb, k1), lerp(ya, yb, k1))
            if dentro:
                if not atual:
                    atual = [p0]
                atual.append(p1)
            elif atual:
                segs.append(atual); atual = []
            s += passo
        pos += L
    if atual:
        segs.append(atual)
    return [sg for sg in segs if len(sg) >= 2]

def poligono(q, pts, preench, contorno=None, larg=0.0, alfa=1.0, padrao=None, brilho=False):
    """Polígono macio (desenhado no dobro do tamanho e reduzido), com padrão por dentro e contorno."""
    if len(pts) < 3 or alfa <= 0.01:
        return
    pad = int(larg + 6)
    x0 = max(0, int(min(p[0] for p in pts)) - pad); y0 = max(0, int(min(p[1] for p in pts)) - pad)
    x1 = min(q.width, int(max(p[0] for p in pts)) + pad); y1 = min(q.height, int(max(p[1] for p in pts)) + pad)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    f = 2
    pp = [((x - x0) * f, (y - y0) * f) for x, y in pts]
    tam = ((x1 - x0) * f, (y1 - y0) * f)
    mascara = Image.new('L', tam, 0); ImageDraw.Draw(mascara).polygon(pp, fill=255)
    cor = hexcor(preench)
    camada = Image.new('RGBA', tam, cor[:3] + (0,))
    tinta = Image.new('RGBA', tam, (0, 0, 0, 0)); dt = ImageDraw.Draw(tinta)
    escuro = tuple(int(v * 0.72) for v in cor[:3]) + (255,)
    claro = tuple(min(255, int(v * 1.25) + 20) for v in cor[:3]) + (255,)
    if padrao == 'listras':
        for i in range(-tam[1], tam[0], int(S(22) * f)):
            dt.line((i, 0, i + tam[1], tam[1]), fill=escuro, width=max(1, int(S(4) * f)))
    elif padrao == 'pontos':
        rnd = random.Random(7)
        for _ in range(int(tam[0] * tam[1] / (S(26) * f) ** 2)):
            x, y = rnd.uniform(0, tam[0]), rnd.uniform(0, tam[1]); r = S(3) * f
            dt.ellipse((x - r, y - r, x + r, y + r), fill=escuro)
    elif padrao == 'ondas':
        passo = int(S(34) * f)
        for j, y in enumerate(range(passo // 2, tam[1], passo)):
            for x in range((j % 2) * passo, tam[0], passo * 2):
                dt.arc((x, y - S(5) * f, x + S(22) * f, y + S(5) * f), 200, 340, fill=claro, width=max(1, int(S(2.5) * f)))
    camada.putalpha(mascara)
    base = Image.new('RGBA', tam, (0, 0, 0, 0)); base.alpha_composite(camada)
    tinta.putalpha(ImageChops.multiply(tinta.getchannel('A'), mascara)); base.alpha_composite(tinta)
    if brilho:  # a margem clara por dentro, como a água rasa da costa
        interna = mascara.filter(ImageFilter.MinFilter(max(3, int(S(9) * f) | 1)))
        borda = ImageChops.subtract(mascara, interna)
        luz = Image.new('RGBA', tam, claro[:3] + (0,)); luz.putalpha(borda.point(lambda v: int(v * 0.55)))
        base.alpha_composite(luz)
    if contorno and larg > 0:
        dc = ImageDraw.Draw(base)
        dc.line(pp + [pp[0]], fill=hexcor(contorno), width=max(1, int(larg * f)), joint='curve')
    base = base.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    if alfa < 0.999:
        base.putalpha(base.getchannel('A').point(lambda v: int(v * alfa)))
    q.alpha_composite(base, (x0, y0))

class Area(Elemento):
    """Lago, pântano, campo ou região desenhada no mapa ("pontos" [lon, lat] ou "elipse"), com os eventos
    "encolher" (o lago que seca, rumo a um ponto), "crescer" e "sumir"."""
    Z = 3.5
    def preparar(self):
        self.base = pontos_da_forma(self.s)
        self.centro = (sum(p[0] for p in self.base) / len(self.base), sum(p[1] for p in self.base) / len(self.base))
        self.eventos = [(dict(ev), self.L.tempo(ev['em'], self.cena)) for ev in self.s.get('eventos', [])]
        self.entra = float(self.s.get('entrada', 0.8))
        if self.s.get('som', 'whoosh'):
            self.sfx.append((self.t0, self.s.get('som', 'whoosh'), 0.3))
        for ev, te in self.eventos:
            self.sfx.append((te, 'whoosh', 0.3))

    def forma(self, t, proj):
        esc, alfa, rumo = 1.0, 1.0, self.centro
        for ev, te in self.eventos:
            k = ease_in_out((t - te) / max(0.1, float(ev.get('dur', 1.5))))
            if ev['tipo'] == 'encolher':
                esc *= lerp(1.0, float(ev.get('para', 0.5)), k); rumo = tuple(ev.get('rumo', rumo))
            elif ev['tipo'] == 'crescer':
                esc *= lerp(1.0, float(ev.get('para', 1.5)), k); rumo = tuple(ev.get('rumo', rumo))
            elif ev['tipo'] == 'sumir':
                alfa *= 1 - k
        ax, ay = proj(*rumo)
        return [(ax + (x - ax) * esc, ay + (y - ay) * esc) for x, y in (proj(lon, lat) for lon, lat in self.base)], alfa

    def desenhar(self, t, q, d, cx, cam):
        kin = ease_out(self.k_in(t)); a = self.k_out(t) * clamp(kin * 1.5)
        if a <= 0.01: return
        pts, alfa = self.forma(t, lambda lon, lat: self.mapa.para_tela(cx, lon, lat))
        if alfa * a <= 0.01: return
        if kin < 1:  # entra crescendo do centro
            cxs, cys = self.mapa.para_tela(cx, *self.centro); e = 0.6 + 0.4 * kin
            pts = [(cxs + (x - cxs) * e, cys + (y - cys) * e) for x, y in pts]
        estilo = ESTILOS_DE_AREA.get(self.s.get('estilo', 'agua'), ESTILOS_DE_AREA['agua'])
        cor = self.s.get('cor', estilo[0])
        regiao = self.s.get('estilo') == 'regiao'
        if getattr(self.mapa, 'historia', False) and self.s.get('estilo') in ('campo', 'regiao'):
            # tarefa 116b: o território desenhado à mão sai igual ao país pintado do Atlas novo (as listras escuras do
            # campo cruzavam com as do país e quadriculavam; a água e a lama continuam com o desenho delas)
            return self.desenhar_historia(q, pts, hexcor(cor)[:3], a * alfa * (0.55 if regiao else 1.0))
        poligono(q, pts, cor, self.s.get('contorno', estilo[1]), S(self.s.get('larg', 4)),
                 a * alfa * (0.45 if regiao else 1.0), padrao=estilo[2], brilho=self.s.get('estilo', 'agua') == 'agua')

    def desenhar_historia(self, q, pts, cor, alfa):
        """Tarefa 116b: a tinta com a listrinha fina e a borda creme com o fio escuro, como o `pintar` no Atlas novo."""
        achado = mascara_par_impar([pts], q.width, q.height)
        if achado is None:
            return
        m, x0, y0 = achado
        larg = max(1, round(S(5)))  # a mesma borda do país pintado
        tinta = hachura(cor, m.size, x0, y0)
        tinta.putalpha(m.point(lambda v, f=alfa: int(v * f)))
        fio, creme, mg = Pintar.borda_da_historia([pts], x0, y0, m.size, larg, None, 0.0)
        q.alpha_composite(sombra_de(fio, int(150 * alfa)), (x0 - mg, y0 - mg))
        q.alpha_composite(tinta, (x0, y0))
        q.alpha_composite(sombra_de(creme, int(255 * alfa), BORDA_DA_HISTORIA), (x0 - mg, y0 - mg))

class Traco(Elemento):
    """Túnel, canal, aqueduto, estrada ou rota ("linha"), desenhada aos poucos pelos "pontos" (do mapa ou da tela).
    "tracejada": por baixo da terra; "fluxo": {"em", "cor"} faz a água (ou a tropa) correr por ela."""
    Z = 3.6
    def preparar(self):
        self.dur = float(self.s.get('dur', 1.4))
        fl = self.s.get('fluxo')
        self.t_fluxo = self.L.tempo(fl.get('em'), self.cena, self.t0 + self.dur) if fl else None
        if self.s.get('som', 'whoosh'):
            self.sfx.append((self.t0, self.s.get('som', 'whoosh'), 0.35))
        if self.t_fluxo is not None:
            self.sfx.append((self.t_fluxo, 'whoosh', 0.45))

    def adiar(self, t0):
        """Tarefa 65: a linha seguida que começava escondida pelo globo começa quando ele chega; o som vai junto."""
        self.t0_pedido = getattr(self, 't0_pedido', self.t0)
        self.sfx = [(t0 if abs(s - self.t0) < 1e-6 else s, nome, vol) for s, nome, vol in self.sfx]
        self.t0 = t0
        self.t1 = max(self.t1, self.t0 + float(self.s.get('minimo', 0.9)))

    def tela(self, cx):
        pts = [(S(p['x']), S(p['y'])) if isinstance(p, dict) else self.mapa.para_tela(cx, p[0], p[1]) for p in self.s['pontos']]
        return suavizar(pts) if self.s.get('suave', True) else pts

    def desenhar(self, t, q, d, cx, cam):
        prog = ease_in_out(clamp((t - self.t0) / self.dur)); a = self.k_out(t)
        if prog <= 0 or a <= 0.01: return
        if self.s.get('texto'):  # tarefa 60, Atlas: o texto que segue a linha
            caminho = self.tela(cx)
            so_texto = self.s.get('so_texto', False)
            desloc = 0.0 if so_texto else -(S(self.s.get('larg', 10)) / 2 + S(self.s.get('tam_texto', 40)) * 0.75)
            if not so_texto:
                self.desenhar_linha(q, recortar(caminho, prog), a)
            texto_no_caminho(q, caminho, self.s['texto'], fonte('legenda', self.s.get('tam_texto', 40)), prog, a, desloc,
                             self.s.get('espalhar', so_texto))
            return
        self.desenhar_linha(q, recortar(self.tela(cx), prog), a, t, prog)

    def desenhar_linha(self, q, pts, a, t=None, prog=1.0):
        if len(pts) < 2: return
        larg = S(self.s.get('larg', 10)); cor = hexcor(self.s.get('cor', '#2e2219'))
        camada = Image.new('RGBA', q.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(camada)
        casco = not no_atlas(self.mapa)  # tarefa 60: no Atlas, a linha limpa do GeoGlobeTales, sem a borda de papel
        if self.s.get('tracejada'):
            if casco:
                for sg in tracos(pts, S(26), S(16)):
                    dd.line(sg, fill=(255, 250, 238, 255), width=int(larg + S(5)), joint='curve')
            for sg in tracos(pts, S(26), S(16)):
                dd.line(sg, fill=cor, width=int(larg), joint='curve')
        else:
            dd.line([(x + S(3), y + S(4)) for x, y in pts], fill=(20, 14, 10, 90), width=int(larg), joint='curve')
            if casco:
                dd.line(pts, fill=(255, 250, 238, 255), width=int(larg + S(6)), joint='curve')
            dd.line(pts, fill=cor, width=int(larg), joint='curve')
        if self.t_fluxo is not None and t is not None and t >= self.t_fluxo and prog >= 1:
            fl = self.s['fluxo']; kf = clamp((t - self.t_fluxo) / 0.4)
            cf = hexcor(fl.get('cor', AGUA)); cf = cf[:3] + (int(255 * kf),)
            for sg in tracos(pts, S(22), S(18), desloc=(t - self.t_fluxo) * S(fl.get('velocidade', 220))):
                dd.line(sg, fill=cf, width=max(2, int(larg * 0.6)), joint='curve')
        if self.s.get('ponta'):
            (xa, ya), (xb, yb) = pts[-2], pts[-1]
            ang = math.atan2(yb - ya, xb - xa); L = larg * 2.6
            dd.polygon([(xb + math.cos(ang) * L * 0.5, yb + math.sin(ang) * L * 0.5), (xb + math.cos(ang + 2.5) * L, yb + math.sin(ang + 2.5) * L),
                        (xb + math.cos(ang - 2.5) * L, yb + math.sin(ang - 2.5) * L)], fill=cor)
        if a < 0.999:
            camada.putalpha(camada.getchannel('A').point(lambda v: int(v * a)))
        if self.s.get('brilho'):  # tarefa 62: o halo do Atlas, a meia resolução (como o do destaque)
            meio = camada.getchannel('A').resize((max(1, q.width // 2), max(1, q.height // 2)), Image.BILINEAR)
            forca = forca_do_brilho(self.s, t if t is not None else 0.0)
            alfa = meio.filter(ImageFilter.GaussianBlur(S(6))).resize(q.size, Image.BILINEAR).point(
                lambda v, f=forca: min(255, int(v * 1.8 * f)))
            halo = Image.new('RGBA', q.size, tuple(hexcor(self.s['brilho'])[:3]) + (0,)); halo.putalpha(alfa)
            q.alpha_composite(halo); q.alpha_composite(halo)
        q.alpha_composite(camada)

class MapaLocal:
    """A projeção dentro da lupa: o "centro" no meio do círculo e "km" de lado a lado."""
    def __init__(self, centro, km, lado):
        self.lon0, self.lat0 = centro; self.lado = lado
        self.px_km = lado / float(km)
    def para_tela(self, _cx, lon, lat):
        dx = (lon - self.lon0) * 111.32 * math.cos(math.radians(self.lat0)); dy = (lat - self.lat0) * 110.57
        return self.lado / 2 + dx * self.px_km, self.lado / 2 - dy * self.px_km

class Lupa(Elemento):
    """O detalhe local que o mapa base não mostra (um lago, um túnel, uma ponte): um círculo de pergaminho ligado ao
    ponto do mapa, com escala própria ("km" de lado a lado) e os elementos dele (área, linha, ícone, rótulo, seta, régua)."""
    Z = 6
    DENTRO = {'area': Area, 'linha': Traco, 'icone': Icone, 'rotulo': Rotulo, 'seta': Seta, 'regua': Regua}

    def preparar(self):
        self.raio = float(self.s.get('raio', 330))
        self.local = MapaLocal(self.s['centro'], self.s.get('km', 40), int(S(self.raio * 2)))
        self.medido = None  # na revisão: [(filho ou 'escala', caixa no disco)] do último quadro medido
        self.filhos = []
        for spec in self.s.get('elementos', []):
            filho = self.DENTRO[spec['tipo']](spec, self.cena, self.L, self.local)
            if 'em' not in spec:
                filho.t0 = self.t0 + 0.3
            self.filhos.append(filho)
            self.sfx.extend(filho.sfx)
        if self.filhos:  # Short 06: a lupa ficava vazia esperando o que ia dentro dela
            self.entrar_junto(min(f.t0 for f in self.filhos))
        for filho in self.filhos:
            if 'ate' not in filho.s and not filho.s.get('fica'):
                filho.t1 = self.t1
        self.sfx.append((self.t0, 'whoosh', 0.45))

    def desenhar(self, t, q, d, cx, cam):
        global _REG, _ATUAL
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0.01: return
        lado = self.local.lado
        disco = Image.new('RGBA', (lado, lado), PAPEL + (255,))
        dd = ImageDraw.Draw(disco)
        for i in range(0, lado, int(S(48))):  # a quadrícula fraca do papel de mapa
            dd.line((i, 0, i, lado), fill=(220, 206, 172, 255), width=1); dd.line((0, i, lado, i), fill=(220, 206, 172, 255), width=1)
        # o que vai dentro da lupa não conta como elemento da tela na revisão; ela confere à parte (em pixels do disco),
        # com a barra de escala: Shorts 06 e 07, o sol embaixo da lua e o ícone em cima da escala
        guardado, dono, _REG = _REG, _ATUAL, None
        self.medido = [] if guardado is not None else None
        try:
            for filho in sorted(self.filhos, key=lambda f: f.camada_z):
                if filho.ativo(t):
                    if self.medido is not None:
                        _REG, _ATUAL = [], filho
                    filho.desenhar(t, disco, ImageDraw.Draw(disco), None, cam)
                    if self.medido is not None:
                        self.medido.extend(_REG)
                        _REG = None
        finally:
            _REG, _ATUAL = guardado, dono
        if self.s.get('escala', True):  # a barra de escala, para dar a noção de tamanho
            km = float(self.s.get('km', 40)); passo = next(v for v in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if v >= km / 5)
            w = passo * self.local.px_km; x0 = lado / 2 - w / 2; y = lado - S(70)
            dd = ImageDraw.Draw(disco)
            dd.line((x0, y, x0 + w, y), fill=TINTA + (255,), width=int(S(6)))
            for xx in (x0, x0 + w):
                dd.line((xx, y - S(12), xx, y + S(12)), fill=TINTA + (255,), width=int(S(5)))
            dd.text((lado / 2, y - S(26)), f'{passo:g} KM', font=fonte('texto', 26), fill=TINTA + (255,), anchor='mm')
            if self.medido is not None:
                self.medido.append(('escala', (min(x0, lado / 2 - S(50)), y - S(42), max(x0 + w, lado / 2 + S(50)), y + S(14))))
        chave = ('lupa', lado)
        if chave not in _cache:  # o círculo macio (desenhado no dobro e reduzido), o mesmo em todos os quadros
            mascara = Image.new('L', (lado * 2, lado * 2), 0)
            ImageDraw.Draw(mascara).ellipse((0, 0, lado * 2 - 1, lado * 2 - 1), fill=255)
            _cache[chave] = mascara.resize((lado, lado), Image.LANCZOS)
        disco.putalpha(_cache[chave])
        b = int(S(10)); sh = int(S(10))
        moldura = Image.new('RGBA', (lado + 2 * b + 2 * sh, lado + 2 * b + 2 * sh), (0, 0, 0, 0))
        dm = ImageDraw.Draw(moldura)
        dm.ellipse((sh * 1.6, sh * 2, sh * 1.6 + lado + 2 * b, sh * 2 + lado + 2 * b), fill=(20, 14, 10, 120))
        moldura = moldura.filter(ImageFilter.GaussianBlur(sh * 0.6)); dm = ImageDraw.Draw(moldura)
        dm.ellipse((sh, sh, sh + lado + 2 * b, sh + lado + 2 * b), fill=TINTA + (255,))
        moldura.alpha_composite(disco, (sh + b, sh + b))
        if self.s.get('titulo'):
            fx = faixa_img(self.s['titulo'], 40)
            alto = Image.new('RGBA', (max(moldura.width, fx.width), moldura.height + fx.height // 2), (0, 0, 0, 0))
            alto.alpha_composite(moldura, ((alto.width - moldura.width) // 2, fx.height // 2))
            alto.alpha_composite(fx, ((alto.width - fx.width) // 2, 0))
            moldura = alto
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(900))))
        mx, my = self.mapa.para_tela(cx, *self.s['centro'])  # a ligação com o ponto do mapa
        if 0 <= mx <= q.width and 0 <= my <= q.height and a * k > 0.3:
            dl = ImageDraw.Draw(q)
            r = S(14)
            dl.line((mx, my, x, y), fill=(255, 250, 238, int(220 * a)), width=int(S(7)))
            dl.line((mx, my, x, y), fill=TINTA + (int(255 * a),), width=int(S(3)))
            dl.ellipse((mx - r, my - r, mx + r, my + r), outline=(255, 250, 238, int(255 * a)), width=int(S(6)))
            dl.ellipse((mx - r, my - r, mx + r, my + r), outline=TINTA + (int(255 * a),), width=int(S(3)))
        colar(q, moldura, x, y, 0.3 + 0.7 * k, a)

def curva_do_relevo(alturas, n=120):
    """A linha do chão do corte: as alturas (0 a 1) suavizadas da esquerda para a direita."""
    pts = [(i / (len(alturas) - 1), float(h)) for i, h in enumerate(alturas)]
    return suavizar(pts, max(2, n // max(1, len(pts) - 1)))

class Corte(Elemento):
    """O relevo visto de lado (o "corte" da montanha): chão, água com nível que baixa, túnel desenhado aos poucos com a
    água correndo por ele, e rótulos. Coordenadas de 0 a 1: x da esquerda para a direita, y de baixo para cima."""
    Z = 6
    def preparar(self):
        self.sfx.append((self.t0, 'faixa', 0.5))
        tu = self.s.get('tunel')
        self.t_tunel = self.L.tempo(tu.get('em'), self.cena, self.t0 + 0.6) if tu else None
        self.t_fluxo = self.L.tempo(tu['fluxo'].get('em'), self.cena) if tu and tu.get('fluxo') else None
        if self.t_tunel is not None:
            self.sfx.append((self.t_tunel, 'whoosh', 0.4))
        if self.t_fluxo is not None:
            self.sfx.append((self.t_fluxo, 'whoosh', 0.5))
        self.aguas = []
        for ag in self.s.get('agua', []):
            bx = ag.get('baixar')
            tb = self.L.tempo(bx['em'], self.cena) if bx else None
            self.aguas.append((ag, tb))
        self.chao = curva_do_relevo(self.s['relevo'])
        self.rotulos = [(r, self.L.tempo(r.get('em'), self.cena, self.t0 + 0.4)) for r in self.s.get('rotulos', [])]

    def altura_em(self, x):
        for (xa, ya), (xb, yb) in zip(self.chao, self.chao[1:]):
            if xa <= x <= xb:
                return lerp(ya, yb, (x - xa) / max(1e-6, xb - xa))
        return self.chao[-1][1]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0.01: return
        w, h = S(self.s.get('larg', 940)), S(self.s.get('alt', 560))
        topo = S(70) if self.s.get('titulo') else S(26)
        wx0, wy0, ww, wh = S(30), topo, w - S(60), h - topo - S(30)
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=PAPEL + (255,), outline=TINTA + (255,), width=int(S(5)))
        if self.s.get('titulo'):
            dd.text((w / 2, S(40)), self.s['titulo'], font=fonte('faixa', 40), fill=(120, 30, 24), anchor='mm')
        janela = Image.new('RGBA', (int(ww), int(wh)), (226, 216, 186, 255))
        dj = ImageDraw.Draw(janela)
        P = lambda x, y: (x * ww, (1 - y) * wh)
        for ag, tb in self.aguas:  # a água vem antes do chão: o chão cobre o que fica abaixo dele
            nivel = float(ag.get('nivel', 0.4))
            if tb is not None:
                bx = ag['baixar']
                nivel = lerp(nivel, float(bx.get('para', 0.2)), ease_in_out((t - tb) / max(0.1, float(bx.get('dur', 2.0)))))
            x0, y0 = P(float(ag.get('de', 0)), nivel); x1, y1 = P(float(ag.get('ate', 0.3)), 0)
            dj.rectangle((x0, y0, x1, y1), fill=hexcor(AGUA))
            for yy in range(int(y0 + S(14)), int(y1), int(S(26))):
                dj.line((x0 + S(10), yy, x1 - S(10), yy), fill=(120, 165, 190, 255), width=max(1, int(S(2))))
        chao = [P(x, y) for x, y in self.chao]
        dj.polygon(chao + [(ww, wh), (0, wh)], fill=(150, 108, 66, 255))
        for desce, cor in ((0.12, (128, 90, 54, 255)), (0.26, (120, 84, 50, 255))):  # as camadas de rocha
            dj.line([(x, y + desce * wh) for x, y in chao], fill=cor, width=int(S(4)), joint='curve')
        dj.line(chao, fill=TINTA + (255,), width=int(S(5)), joint='curve')
        tu = self.s.get('tunel')
        if tu and self.t_tunel is not None and t >= self.t_tunel:
            prog = ease_in_out((t - self.t_tunel) / max(0.1, float(tu.get('dur', 1.6))))
            pts = recortar([P(*tu['de']), P(*tu['para'])], prog)
            larg = S(tu.get('larg', 16))
            dj.line(pts, fill=(30, 22, 16, 255), width=int(larg + S(6)))
            dj.line(pts, fill=(70, 52, 36, 255), width=int(larg))
            if self.t_fluxo is not None and t >= self.t_fluxo and prog >= 1:
                for sg in tracos(pts, S(18), S(14), desloc=(t - self.t_fluxo) * S(200)):
                    dj.line(sg, fill=hexcor(AGUA), width=max(2, int(larg * 0.6)))
        for r, tr in self.rotulos:
            kr = clamp((t - tr) / 0.35)
            if kr <= 0: continue
            px, py = P(float(r.get('x', 0.5)), float(r.get('y', 0.8)))
            texto_contorno(dj, (px, py), r['texto'], fonte('texto', r.get('tam', 30)), cor=(255, 250, 238, int(255 * kr)),
                           contorno=TINTA + (int(255 * kr),), larg=5)
        mascara = Image.new('L', janela.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, janela.width - 1, janela.height - 1), int(S(14)), fill=255)
        janela.putalpha(mascara)
        im.alpha_composite(janela, (int(wx0), int(wy0)))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((wx0, wy0, wx0 + ww, wy0 + wh), S(14), outline=TINTA + (255,), width=int(S(3)))
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(960))))
        colar(q, im, x, y, 0.7 + 0.3 * k, a)

# ----------------------------------------------------------------- esquema (tarefa 56)
# Pedido do Wedson em 10/11, no Short 17 (o Coliseu): "senti falta de ilustrações animadas nas explicações; a partir do
# segundo 5 ele deveria fazer ilustrações da explicação, bonitinho, de como funcionava". A lupa e o corte são de
# geografia; o esquema desenha o mecanismo (a planta do Coliseu com as 80 portas e o público saindo, o ingresso que leva
# ao setor, a escada por dentro): as partes se desenham na palavra delas e os fluxos andam pelos caminhos.
MATERIAIS = {'pedra': (206, 192, 162), 'areia': (228, 200, 146), 'agua': (63, 111, 143), 'madeira': (150, 104, 62),
             'grama': (126, 154, 84), 'terra': (150, 108, 66), 'telha': (176, 86, 54), 'papel': (243, 233, 207),
             'tinta': (46, 34, 25), 'vermelho': (168, 38, 31), 'ouro': (200, 150, 46), 'ferro': (110, 112, 118),
             'vazio': None}
FORMAS = ('elipse', 'caixa', 'poligono', 'linha', 'anel', 'icone', 'texto')
VERMELHO = (168, 38, 31)
PULSO_S = 1.4  # s: quanto dura o destaque ("pulsar") de uma parte

def _colar_dentro(dst, im, x, y, escala=1.0, alfa=1.0):
    """Cola dentro de um painel sem contar na medida da revisão (que mede o painel inteiro, na tela)."""
    global _REG
    guardado, _REG = _REG, None
    try:
        colar(dst, im, x, y, escala, alfa)
    finally:
        _REG = guardado

def _contorno_da_forma(p, P):
    """Os pontos do contorno de uma forma do esquema, em pixels da janela (fechado, menos na linha)."""
    forma = p.get('forma')
    if forma in ('elipse', 'anel'):
        (cx, cy), (rx, ry) = p['centro'], p['raios']
        return [P(cx + rx * math.cos(2 * math.pi * i / 96), cy + ry * math.sin(2 * math.pi * i / 96)) for i in range(97)]
    if forma == 'caixa':
        x0, y0, x1, y1 = p['caixa']
        return [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), P(x0, y0)]
    pts = [P(*q) for q in p.get('pontos', [])]
    return pts + [pts[0]] if forma == 'poligono' and pts else pts

def _meio_da_forma(p):
    """Onde vai o rótulo da forma, de 0 a 1."""
    forma = p.get('forma')
    if forma in ('elipse', 'anel'):
        return p['centro']
    if forma == 'caixa':
        x0, y0, x1, y1 = p['caixa']
        return ((x0 + x1) / 2, (y0 + y1) / 2)
    pts = p.get('pontos') or [[0.5, 0.5]]
    if forma == 'linha':
        return pts[len(pts) // 2]
    return (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts))

def _ponta(dc, pts, cor, larg):
    """A ponta de seta no fim do traço (o rumo dos dois últimos pontos que não são o mesmo)."""
    xb, yb = pts[-1]
    for xa, ya in reversed(pts[:-1]):
        if math.hypot(xb - xa, yb - ya) > 1:
            break
    else:
        return
    ang = math.atan2(yb - ya, xb - xa); L = larg * 2.8
    dc.polygon([(xb + math.cos(ang) * L * 0.5, yb + math.sin(ang) * L * 0.5), (xb + math.cos(ang + 2.5) * L, yb + math.sin(ang + 2.5) * L),
                (xb + math.cos(ang - 2.5) * L, yb + math.sin(ang - 2.5) * L)], fill=cor)

class Esquema(Elemento):
    """O mecanismo desenhado e animado: um painel de papel, como o corte, com as "partes" (elipse, caixa, polígono,
    linha, anel de marcas, ícone e texto) que se desenham na palavra delas e os "fluxos" (pontos que andam pelos
    caminhos: a gente, a água, a tropa). Coordenadas de 0 a 1, como no corte: x da esquerda para a direita, y de baixo
    para cima."""
    Z = 6
    def _tempos(self):
        """Quando cada parte se desenha e cada fluxo anda (sem "em", uma depois da outra, logo que o painel entra)."""
        base = self.t0 + 0.35
        self.partes = []
        for i, p in enumerate(self.s.get('partes', [])):
            tp = self.L.tempo(p.get('em'), self.cena, base + 0.22 * i)
            dur = float(p.get('dur', {'linha': 0.9, 'anel': 1.4}.get(p.get('forma'), 0.7)))
            tf = self.L.tempo(p['ate'], self.cena) if p.get('ate') else None
            tpul = self.L.tempo(p['pulsar'], self.cena) if p.get('pulsar') else None
            self.partes.append((p, tp, dur, tf, tpul))
        self.fluxos = [(f, self.L.tempo(f.get('em'), self.cena, base + 0.6),
                        self.L.tempo(f['ate'], self.cena) if f.get('ate') else None) for f in self.s.get('fluxos', [])]

    def preparar(self):
        self._tempos()
        tempos = [tp for _, tp, *_ in self.partes] + [te for _, te, _ in self.fluxos]
        if tempos and self.entrar_junto(min(tempos)):  # como a lupa: o painel não fica vazio esperando o primeiro desenho
            self._tempos()
        self.sfx.append((self.t0, 'faixa', 0.5))
        for p, tp, *_ in self.partes:
            if p.get('em'):
                self.sfx.append((tp, 'whoosh' if p.get('forma') == 'linha' else 'pop', 0.3))
        for _f, te, _tf in self.fluxos:
            self.sfx.append((te, 'whoosh', 0.35))

    @staticmethod
    def caminhos(f):
        """Os caminhos de um fluxo, de 0 a 1: os "pontos" dele, ou os raios de dentro para fora ("radial")."""
        r = f.get('radial')
        if isinstance(r, dict):
            (cx, cy), de, para = r.get('centro', [0.5, 0.5]), r.get('de', [0.1, 0.1]), r.get('para', [0.45, 0.45])
            n, giro = max(1, int(r.get('caminhos', 12))), math.radians(float(r.get('giro', 0)))
            out = []
            for i in range(n):
                ang = 2 * math.pi * (i + 0.5) / n + giro
                out.append([(cx + de[0] * math.cos(ang), cy + de[1] * math.sin(ang)),
                            (cx + para[0] * math.cos(ang), cy + para[1] * math.sin(ang))])
            return out
        return [f.get('pontos', [])]

    def _parte(self, jan, p, P, t, tp, dur, tf, tpul):
        if t < tp:
            return
        prog = ease_in_out(clamp((t - tp) / max(0.05, dur)))
        alfa = 1.0 if tf is None else 1 - clamp((t - tf) / 0.3)
        if alfa <= 0.01:
            return
        pulso = math.sin(math.pi * clamp((t - tpul) / PULSO_S)) if tpul is not None and t >= tpul else 0.0
        camada = Image.new('RGBA', jan.size, (0, 0, 0, 0)); dc = ImageDraw.Draw(camada)
        forma, larg = p.get('forma'), S(p.get('larg', 5))
        if forma in ('elipse', 'caixa', 'poligono'):
            pts = _contorno_da_forma(p, P)
            mat = MATERIAIS.get(p.get('material', 'pedra'), MATERIAIS['pedra'])
            if mat is not None and prog > 0.4:  # o contorno se desenha e a cor enche depois
                dc.polygon(pts, fill=mat + (int(255 * clamp((prog - 0.4) / 0.6)),))
            if pulso > 0:
                dc.line(pts, fill=VERMELHO + (int(210 * pulso),), width=int(larg + S(14) * pulso), joint='curve')
            parte = recortar(pts, prog)
            if len(parte) >= 2:
                dc.line(parte, fill=hexcor(p['cor']) if p.get('cor') else TINTA + (255,), width=int(larg), joint='curve')
        elif forma == 'linha':
            pts = [P(*q) for q in p['pontos']]
            pts = suavizar(pts) if len(pts) >= 3 else pts
            parte = recortar(pts, prog)
            cor = hexcor(p['cor']) if p.get('cor') else VERMELHO + (255,)
            if len(parte) >= 2:
                if p.get('tracejada'):
                    for sg in tracos(parte, S(22), S(14)):
                        dc.line(sg, fill=cor, width=int(larg), joint='curve')
                else:
                    dc.line(parte, fill=(255, 250, 238, 255), width=int(larg + S(5)), joint='curve')
                    dc.line(parte, fill=cor, width=int(larg + S(6) * pulso), joint='curve')
                if p.get('ponta') and prog > 0.1:
                    _ponta(dc, parte, cor, larg)
        elif forma == 'anel':  # as marcas em volta (as 80 portas), uma depois da outra
            (cxr, cyr), (rx, ry) = p['centro'], p['raios']
            n = max(1, int(p.get('n', 24))); giro = math.radians(float(p.get('giro', 0)))
            destacar = {int(i) for i in (p.get('destacar') or [])}
            tam = S(p.get('tam', 12)) * (1 + 0.5 * pulso)
            cor = hexcor(p.get('cor', '#2e2219'))[:3]
            for i in range(int(round(n * prog))):
                ang = 2 * math.pi * i / n + giro
                x, y = P(cxr + rx * math.cos(ang), cyr + ry * math.sin(ang))
                dc.ellipse((x - tam / 2, y - tam / 2, x + tam / 2, y + tam / 2), fill=(VERMELHO if i + 1 in destacar else cor) + (255,),
                           outline=(255, 250, 238, 255), width=max(1, int(S(2))))
        elif forma == 'icone':
            kk = ease_back(clamp((t - tp) / 0.45), 2.0) * (1 + 0.15 * pulso)
            if kk > 0.05:
                x, y = P(*p['pos'])
                _colar_dentro(camada, adesivo(p['icone'], S(p.get('tam', 70)), p.get('cor', '#2e2219')), x, y, kk)
        elif forma == 'texto':
            kk = clamp((t - tp) / 0.35)
            texto_contorno(dc, P(*p['pos']), p['texto'], fonte('texto', p.get('tam', 34) * (1 + 0.15 * pulso)),
                           cor=(255, 250, 238, int(255 * kk)), contorno=TINTA + (int(255 * kk),), larg=5)
        if p.get('rotulo') and prog >= 0.6:
            kr = clamp((prog - 0.6) / 0.4)
            texto_contorno(dc, P(*_meio_da_forma(p)), p['rotulo'], fonte('texto', p.get('tam_rotulo', 34)),
                           cor=(255, 250, 238, int(255 * kr)), contorno=TINTA + (int(255 * kr),), larg=5)
        if alfa < 0.999:
            camada.putalpha(camada.getchannel('A').point(lambda v: int(v * alfa)))
        jan.alpha_composite(camada)

    def _fluxo(self, jan, f, P, t, te, tf):
        if t < te:
            return
        alfa = 1.0 if tf is None else 1 - clamp((t - tf) / 0.3)
        if alfa <= 0.01:
            return
        n, dur = max(1, int(f.get('n', 6))), max(0.3, float(f.get('dur', 2.2)))
        tam = S(f.get('tam', 18)); cor = hexcor(f.get('cor', '#a8261f'))[:3]
        camada = Image.new('RGBA', jan.size, (0, 0, 0, 0)); dc = ImageDraw.Draw(camada)
        for ic, caminho in enumerate(self.caminhos(f)):
            pts = [P(*q) for q in caminho]
            pts = suavizar(pts) if len(pts) >= 3 else pts
            if len(pts) < 2:
                continue
            if f.get('rastro', True):  # o corredor por onde passam, bem fraco
                dc.line(pts, fill=cor + (55,), width=max(2, int(tam * 0.45)), joint='curve')
            for j in range(n):
                if f.get('uma_vez'):  # cada um passa uma vez e some: o lugar esvazia
                    atraso = dur * 1.2 * (((j + 0.37 * ic) % n) / n)
                    s = (t - te - atraso) / dur
                    if not 0 <= s <= 1:
                        continue
                else:
                    s = ((t - te) / dur + j / n + 0.13 * ic) % 1.0
                x, y = recortar(pts, max(1e-3, s))[-1]
                ka = clamp(s / 0.08) * clamp((1 - s) / 0.08)
                if ka <= 0.02:
                    continue
                dc.ellipse((x - tam / 2, y - tam / 2, x + tam / 2, y + tam / 2), fill=cor + (int(255 * ka),),
                           outline=(255, 250, 238, int(255 * ka)), width=max(1, int(S(2))))
        if alfa < 0.999:
            camada.putalpha(camada.getchannel('A').point(lambda v: int(v * alfa)))
        jan.alpha_composite(camada)

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t)
        if a <= 0.01: return
        w, h = S(self.s.get('larg', 940)), S(self.s.get('alt', 680))
        topo = S(70) if self.s.get('titulo') else S(26)
        wx0, wy0, ww, wh = S(30), topo, w - S(60), h - topo - S(30)
        im = Image.new('RGBA', (int(w + S(30)), int(h + S(30))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((S(10), S(16), w + S(10), h + S(16)), S(26), fill=(20, 14, 10, 110))
        im = im.filter(ImageFilter.GaussianBlur(S(8))); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w, h), S(26), fill=PAPEL + (255,), outline=TINTA + (255,), width=int(S(5)))
        if self.s.get('titulo'):
            dd.text((w / 2, S(40)), self.s['titulo'], font=fonte('faixa', 40), fill=DESTAQUE, anchor='mm')
        janela = Image.new('RGBA', (int(ww), int(wh)), PAPEL_JANELA + (255,))
        dj = ImageDraw.Draw(janela)
        for i in range(0, int(max(ww, wh)), max(4, int(S(40)))):  # a quadrícula fraca do papel de desenho técnico
            dj.line((i, 0, i, wh), fill=PAPEL_GRADE + (255,), width=1)
            dj.line((0, i, ww, i), fill=PAPEL_GRADE + (255,), width=1)
        P = lambda x, y: (x * ww, (1 - y) * wh)
        for p, tp, dur, tf, tpul in self.partes:
            self._parte(janela, p, P, t, tp, dur, tf, tpul)
        for f, te, tf in self.fluxos:
            self._fluxo(janela, f, P, t, te, tf)
        mascara = Image.new('L', janela.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, janela.width - 1, janela.height - 1), int(S(14)), fill=255)
        janela.putalpha(mascara)
        im.alpha_composite(janela, (int(wx0), int(wy0)))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((wx0, wy0, wx0 + ww, wy0 + wh), S(14), outline=TINTA + (255,), width=int(S(3)))
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(960))))
        colar(q, im, x, y, 0.7 + 0.3 * k, a)

# ----------------------------------------------------------------- cenário (tarefa 48)
# Pedido do Wedson em 10/11: "está um cenário muito repetitivo, de só um mapinha; juntar umas cores, melhorar as
# animações, pode procurar fotos na internet, sem perder o centro do vídeo". O mapa continua o centro: a luz muda as cores
# dele com o clima da história, o ambiente põe partículas por cima, a foto entra num quadro (um painel, como o medalhão)
# e o impacto treme o mapa e pisca a tela na palavra.

# a luz: saturação, gama, multiplicador e soma de cada canal (r, g, b), e o brilho que vem de cima ou de baixo
LUZES = {
    'noite':      dict(sat=0.55, gama=1.25, mult=(0.55, 0.62, 0.95), soma=(0, 4, 24), brilho=((10, 14, 40), 'cima', 110)),
    'fogo':       dict(sat=1.00, gama=1.05, mult=(1.05, 0.88, 0.74), soma=(10, 0, 0), brilho=((255, 110, 30), 'baixo', 75)),
    'ouro':       dict(sat=1.05, gama=0.95, mult=(1.06, 0.97, 0.84), soma=(10, 4, 0), brilho=((255, 200, 90), 'cima', 55)),
    'frio':       dict(sat=0.60, gama=0.95, mult=(0.86, 0.96, 1.08), soma=(0, 6, 18), brilho=((210, 230, 255), 'cima', 50)),
    'antigo':     dict(sat=0.15, gama=1.00, mult=(1.02, 0.92, 0.72), soma=(10, 4, 0), brilho=None),
    'tempestade': dict(sat=0.45, gama=1.20, mult=(0.72, 0.80, 0.82), soma=(0, 4, 6), brilho=((20, 28, 30), 'cima', 95)),
    'guerra':     dict(sat=0.90, gama=1.10, mult=(1.05, 0.70, 0.66), soma=(20, 0, 0), brilho=((150, 20, 10), 'baixo', 60)),
}
_LUTS, _BRILHOS = {}, {}

def aplicar_luz(im, nome):
    """O mapa na luz de nome (None ou 'dia': como sempre). Devolve uma imagem nova, RGB."""
    if not nome or nome == 'dia':
        return im
    cfg = LUZES[nome]
    if nome not in _LUTS:
        lut = []
        for m, a in zip(cfg['mult'], cfg['soma']):
            lut += [int(clamp(((v / 255.0) ** cfg['gama']) * m * 255 + a, 0, 255)) for v in range(256)]
        _LUTS[nome] = lut
    im = im.convert('RGB')
    if abs(cfg['sat'] - 1) > 0.01:
        im = ImageEnhance.Color(im).enhance(cfg['sat'])
    im = im.point(_LUTS[nome])
    if cfg['brilho']:
        k = (nome, im.size)
        if k not in _BRILHOS:
            cor, lado, forca = cfg['brilho']
            w, h = im.size
            faixa = Image.new('L', (1, 256))
            for y in range(256):
                f = y / 255 if lado == 'baixo' else 1 - y / 255
                faixa.putpixel((0, y), int(forca * f ** 1.6))
            _BRILHOS[k] = (Image.new('RGB', (w, h), cor), faixa.resize((w, h), Image.BILINEAR))
        cor, mascara = _BRILHOS[k]
        im = Image.composite(cor, im, mascara)
    return im

# o ambiente: quantas partículas, a cor, o tamanho (px), a velocidade (px/s, para cima é negativo) e o balanço
AMBIENTES = {
    'brasas': dict(n=90, cor=(255, 150, 40), tam=(5, 11), vel=(-120, -60), balanco=26, brilho=True),
    'neve':   dict(n=110, cor=(255, 255, 255), tam=(3, 8), vel=(60, 120), balanco=30, brilho=False),
    'chuva':  dict(n=150, cor=(200, 215, 235), tam=(2, 3), vel=(1300, 1700), balanco=0, brilho=False),
    'poeira': dict(n=55, cor=(255, 225, 150), tam=(3, 7), vel=(-14, 14), balanco=40, brilho=True),
    'fumaca': dict(n=9, cor=(90, 84, 78), tam=(160, 260), vel=(-50, -30), balanco=60, brilho=False),
}
_PARTICULAS, _FUMACA = {}, {}

def particulas(nome):
    """As partículas de um ambiente, sempre as mesmas (a semente vem do nome): o render paralelo desenha igual."""
    if nome not in _PARTICULAS:
        cfg = AMBIENTES[nome]
        r = random.Random(zlib.crc32(nome.encode()))
        _PARTICULAS[nome] = [dict(x=r.random(), y=r.random(), tam=r.uniform(*cfg['tam']), vel=r.uniform(*cfg['vel']),
                                  fase=r.uniform(0, 6.283), ritmo=r.uniform(0.3, 0.8), alfa=r.uniform(0.45, 1.0))
                             for _ in range(cfg['n'])]
    return _PARTICULAS[nome]

def desenhar_ambiente(q, nome, t, alfa):
    if not nome or nome not in AMBIENTES or alfa <= 0.01:
        return
    cfg = AMBIENTES[nome]
    w, h = q.size
    camada = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    margem = S(300) if nome == 'fumaca' else S(60)
    for p in particulas(nome):
        y = (p['y'] * (h + 2 * margem) + S(p['vel']) * t) % (h + 2 * margem) - margem
        x = p['x'] * w + S(cfg['balanco']) * math.sin(t * p['ritmo'] * 2 * math.pi / 3 + p['fase'])
        tam = S(p['tam'])
        if nome == 'chuva':
            comp = S(46) * p['tam'] / 3
            d.line((x, y, x - comp * 0.18, y - comp), fill=cfg['cor'] + (int(150 * p['alfa'] * alfa),), width=max(1, int(tam)))
            continue
        if nome == 'fumaca':
            if tam not in _FUMACA:
                bola = Image.new('L', (int(tam * 2), int(tam * 2)), 0)
                ImageDraw.Draw(bola).ellipse((tam * 0.4, tam * 0.4, tam * 1.6, tam * 1.6), fill=255)
                _FUMACA[tam] = bola.filter(ImageFilter.GaussianBlur(tam * 0.3))
            bola = _FUMACA[tam].point(lambda v, a=0.32 * p['alfa'] * alfa: int(v * a))
            camada.paste(Image.new('RGBA', bola.size, cfg['cor'] + (255,)), (int(x - tam), int(y - tam)), bola)
            continue
        brilha = 0.65 + 0.35 * math.sin(t * 5 * p['ritmo'] + p['fase']) if cfg['brilho'] else 1.0
        a = int(255 * p['alfa'] * alfa * brilha)
        if cfg['brilho']:  # o halo na cor e o miolo quase branco: aparece em qualquer luz
            d.ellipse((x - tam * 1.6, y - tam * 1.6, x + tam * 1.6, y + tam * 1.6), fill=cfg['cor'] + (a // 4,))
            d.ellipse((x - tam / 2, y - tam / 2, x + tam / 2, y + tam / 2), fill=cfg['cor'] + (a,))
            miolo = tuple(min(255, c + 90) for c in cfg['cor'])
            d.ellipse((x - tam / 4, y - tam / 4, x + tam / 4, y + tam / 4), fill=miolo + (a,))
            continue
        d.ellipse((x - tam / 2, y - tam / 2, x + tam / 2, y + tam / 2), fill=cfg['cor'] + (a,))
    q.alpha_composite(camada)

def tom_do_mapa(im, tratamento):
    """A foto: "cor" (o padrão desde a tarefa 52, pedido do Wedson em 10/11: "nada de fotos muito antigas") fica com as
    cores dela, nítida, com um contraste leve; "antigo" vira papel e tinta, como uma gravura, só quando a cena pede."""
    if tratamento != 'antigo':
        im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.05)).enhance(1.05)
        return Image.blend(im, Image.new('RGB', im.size, PAPEL), 0.03)  # um toque do papel: a foto conversa com o mapa
    cinza = ImageOps.autocontrast(im.convert('L'), cutoff=1)
    return ImageOps.colorize(cinza, black=(40, 28, 20), white=(250, 238, 212), mid=(150, 112, 74))

class Foto(Elemento):
    """Foto ou pintura do Wikimedia Commons num quadro de papel, com fita e legenda, e um zoom lento por dentro."""
    LARGURA, BORDA, BORDA_BAIXO = 640, 22, 86
    def preparar(self):
        creditos_arq = os.path.join(self.L.pasta, 'fotos', 'creditos.json')
        nome = re.sub(r'^(file|arquivo|ficheiro):', '', str(self.s.get('imagem', '')).strip(), flags=re.I).strip().replace('_', ' ')
        creditos = json.load(open(creditos_arq, encoding='utf-8')) if os.path.exists(creditos_arq) else {}
        arquivo = os.path.join(self.L.pasta, 'fotos', creditos[nome]['arquivo']) if nome in creditos else None
        if not arquivo or not os.path.exists(arquivo):
            die(f'Falta a foto "{nome}" em fotos/. O painel baixa do Wikimedia Commons quando confere o projeto.')
        self.arquivo = arquivo
        semente = zlib.crc32(json.dumps([nome, self.cena, self.s.get('em')], default=str).encode())
        self.inclinar = float(self.s.get('inclinar', (-2.5, 2.0, -1.5, 3.0)[semente % 4]))
        self.rumo = ((semente // 4) % 3 - 1, (semente // 12) % 3 - 1)  # para onde o zoom lento anda
        self.sfx.append((self.t0, self.s.get('som', 'whoosh'), self.s.get('volume', 0.4)))
        self._base = None

    def base(self):
        """A foto tratada, maior que a janela (para o zoom andar por dentro), e o tamanho da janela."""
        if self._base is None:
            im = Image.open(self.arquivo).convert('RGB')
            larg = S(self.s.get('larg', self.LARGURA))
            alt = S(self.s['alt']) if 'alt' in self.s else larg * clamp(im.height / im.width, 0.62, 1.3)
            folga = 1.18
            big = ImageOps.fit(im, (int(larg * folga), int(alt * folga)), Image.LANCZOS)
            self._base = (tom_do_mapa(big, self.s.get('tratamento', 'cor')), int(larg), int(alt))
        return self._base

    def desenhar_tela_cheia(self, t, q):
        """Tarefa 98, o 3.0: a foto de época na tela inteira, como metade do vídeo longo de referência (o Capital
        Financeiro): entra e sai dissolvendo por cima do mapa, com o zoom lento por dentro, e a legenda pequena no canto
        de cima. Não conta como painel na conferência do desenho: o mapa embaixo fica escondido de propósito."""
        a = clamp((t - self.t0) / 0.35) * self.k_out(t)
        if a <= 0:
            return
        if getattr(self, '_cheia', None) is None:
            im = Image.open(self.arquivo).convert('RGB')
            self._cheia = tom_do_mapa(ImageOps.fit(im, (int(W * 1.15), int(H * 1.15)), Image.LANCZOS),
                                      self.s.get('tratamento', 'cor')).convert('RGB')
        big = self._cheia
        p = clamp((t - self.t0) / max(0.5, self.t1 - self.t0))
        z = 1.0 + 0.12 * ease_in_out(p)
        jw, jh = big.width / 1.15 / z * 1.12, big.height / 1.15 / z * 1.12
        mx, my = (big.width - jw) / 2, (big.height - jh) / 2
        cxj = big.width / 2 + self.rumo[0] * mx * (p - 0.5)
        cyj = big.height / 2 + self.rumo[1] * my * (p - 0.5)
        tela = big.resize((W, H), Image.BILINEAR, box=(cxj - jw / 2, cyj - jh / 2, cxj + jw / 2, cyj + jh / 2)).convert('RGBA')
        if self.s.get('legenda'):
            rot = texto_moderno(str(self.s['legenda']), fonte('texto', self.s.get('tam', 34)), (255, 255, 255), 2)
            tela.alpha_composite(rot, (int(S(36)), int(S(30))))
        if a < 0.999:
            tela.putalpha(int(255 * a))
        q.alpha_composite(tela)

    def desenhar(self, t, q, d, cx, cam):
        if self.s.get('tela_cheia'):  # tarefa 98
            self.desenhar_tela_cheia(t, q)
            return
        k = ease_back(self.k_in(t), 1.5); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        if a <= 0 or k <= 0: return
        big, larg, alt = self.base()
        p = clamp((t - self.t0) / max(0.5, self.t1 - self.t0))  # o zoom lento, do começo ao fim
        z = 1.0 + 0.14 * ease_in_out(p)
        jw, jh = big.width / z, big.height / z  # a janela: a foto inteira no começo, 14% mais perto no fim
        mx, my = (big.width - jw) / 2, (big.height - jh) / 2
        cxj = big.width / 2 + self.rumo[0] * mx * (p - 0.5)
        cyj = big.height / 2 + self.rumo[1] * my * (p - 0.5)
        janela = big.resize((larg, alt), Image.BILINEAR, box=(cxj - jw / 2, cyj - jh / 2, cxj + jw / 2, cyj + jh / 2))
        b, bb = int(S(self.BORDA)), int(S(self.BORDA_BAIXO if self.s.get('legenda') else self.BORDA))
        sombra = int(S(14))
        card = Image.new('RGBA', (larg + 2 * b + 2 * sombra, alt + b + bb + 2 * sombra), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        dc.rectangle((sombra + S(8), sombra + S(12), sombra + larg + 2 * b + S(8), sombra + alt + b + bb + S(12)), fill=(20, 14, 10, 120))
        card = card.filter(ImageFilter.GaussianBlur(S(9))); dc = ImageDraw.Draw(card)
        dc.rectangle((sombra, sombra, sombra + larg + 2 * b, sombra + alt + b + bb), fill=PAPEL + (255,), outline=TINTA + (255,), width=max(1, int(S(2))))
        card.paste(janela, (sombra + b, sombra + b))
        dc.rectangle((sombra + b, sombra + b, sombra + b + larg, sombra + b + alt), outline=TINTA + (255,), width=max(1, int(S(2))))
        if self.s.get('legenda'):
            f = fonte('faixa', self.s.get('tam', 40))
            texto = str(self.s['legenda']).upper()
            while f.size > S(20) and dc.textlength(texto, font=f) > larg:
                f = fonte('faixa', f.size / ESCALA * 0.9)
            dc.text((sombra + b + larg / 2, sombra + b + alt + bb / 2), texto, font=f, fill=TINTA + (255,), anchor='mm')
        fita = Image.new('RGBA', (int(S(170)), int(S(46))), (236, 222, 180, 200))
        fita = fita.rotate(-4, resample=Image.BICUBIC, expand=True)
        card.alpha_composite(fita, (int(card.width / 2 - fita.width / 2), max(0, int(sombra - fita.height / 2))))
        angulo = self.inclinar + (1 - clamp(self.k_in(t))) * -9
        card = card.rotate(angulo, resample=Image.BICUBIC, expand=True)
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(900))))
        colar(q, card, x, y, 0.6 + 0.4 * k, a)

class Destaque(Elemento):
    """Tarefa 53: o contorno de um país ("pais": "Brasil") ou de um estado ("estado": "Bahia"), branco com brilho,
    correndo em volta da fronteira, e um véu claro por dentro depois que o contorno fecha (como na imagem do Brasil que
    o Wedson mandou em 10/11). Vale nos dois temas."""
    Z = 3.6
    def preparar(self):
        self.aneis = aneis_de(self.s.get('pais'), self.s.get('estado'))
        if not self.aneis:
            die(f'País ou estado desconhecido no destaque: {self.s.get("estado") or self.s.get("pais")}')
        maior = max(len(a) for a in self.aneis)
        self.aneis = [a for a in self.aneis if len(a) >= max(4, maior * 0.02)]  # as ilhotas somem no contorno
        self.entra = float(self.s.get('entrada', 1.4))
        if self.s.get('som', 'whoosh'):
            self.sfx.append((self.t0, self.s.get('som', 'whoosh'), self.s.get('volume', 0.35)))

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0.01 or t < self.t0:
            return
        corre = ease_in_out(self.k_in(t))
        cor = hexcor(self.s.get('cor', '#ffffff'))[:3]
        camada = Image.new('RGBA', q.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(camada)
        aneis = [[self.mapa.para_tela(cx, lon, lat) for lon, lat in anel] for anel in self.aneis]
        veu = clamp((self.k_in(t) - 0.7) / 0.3) * float(self.s.get('veu', 0.05))  # sutil: o satélite aparece por baixo
        if veu > 0:
            for anel in aneis:
                dc.polygon(anel, fill=cor + (int(255 * veu * a),))
        largura = max(2, round(S(self.s.get('larg', 5))))
        for anel in aneis:
            parte = recortar(anel + [anel[0]], corre)
            if len(parte) >= 2:
                dc.line(parte, fill=cor + (int(255 * a),), width=largura, joint='curve')
        meio = camada.resize((max(1, q.width // 2), max(1, q.height // 2)), Image.BILINEAR)
        brilho = meio.filter(ImageFilter.GaussianBlur(S(7))).resize(q.size, Image.BILINEAR)  # o brilho, a meia resolução
        q.alpha_composite(brilho)
        q.alpha_composite(brilho)
        q.alpha_composite(camada)

def sombra_de(mascara, alfa, cor=(0, 0, 0)):
    """Tarefa 115b: a camada RGBA da cor, com a máscara (L) no alfa, até "alfa" (0 a 255)."""
    im = Image.new('RGBA', mascara.size, tuple(cor) + (0,))
    im.putalpha(mascara.point(lambda v: v * alfa // 255))
    return im

def mascara_par_impar(aneis, largura, altura):
    """Tarefa 59: a máscara (L, 0 ou 255) dos anéis na tela pela regra par-ímpar (o Lesoto é um buraco na África do Sul),
    só na caixa que eles ocupam: (máscara, x0, y0), ou None se nada aparece. Cada anel é desenhado na caixa dele e
    combinado por diferença, que entre 0 e 255 é o "ou exclusivo"."""
    xs = [x for anel in aneis for x, _ in anel]; ys = [y for anel in aneis for _, y in anel]
    if not xs:
        return None
    x0, y0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
    x1, y1 = min(largura, int(max(xs)) + 3), min(altura, int(max(ys)) + 3)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    m = Image.new('L', (x1 - x0, y1 - y0), 0)
    for anel in aneis:
        if len(anel) < 3:
            continue
        ax = [x for x, _ in anel]; ay = [y for _, y in anel]
        if max(ax) - min(ax) < 1.5 and max(ay) - min(ay) < 1.5:
            continue  # uma ilhota menor que um pixel
        bx0, by0 = max(x0, int(min(ax))), max(y0, int(min(ay)))
        bx1, by1 = min(x1, int(max(ax)) + 2), min(y1, int(max(ay)) + 2)
        if bx1 - bx0 < 1 or by1 - by0 < 1:
            continue  # fora da tela
        r = Image.new('L', (bx1 - bx0, by1 - by0), 0)
        ImageDraw.Draw(r).polygon([(x - bx0, y - by0) for x, y in anel], fill=255)
        caixa = (bx0 - x0, by0 - y0, bx1 - x0, by1 - y0)
        m.paste(ImageChops.difference(m.crop(caixa), r), caixa[:2])
    return m, x0, y0

# Tarefa 115b: o país pintado do Isso Virou História (medido nos quadros deles): a tinta lisa, com listras finas na
# diagonal (/) um tom mais claro, a cada 10 px, e a borda creme de 5 px com um fio escuro por fora.
_HACHURA = {}
BORDA_DA_HISTORIA = (248, 246, 236)

def hachura(cor, tamanho, x0, y0):
    """A tinta (RGBA, alfa zero) do tamanho dado, com as listras presas à tela: a caixa em (x0, y0) recorta o mesmo
    desenho que o país inteiro teria."""
    p = max(4, int(round(S(10))))
    k = (p, W, H)
    if k not in _HACHURA:
        soma = np.arange(W + p, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None]
        fase = np.mod(soma, p)
        listra = np.clip(p * 0.21 - np.abs(fase - p * 0.25) + 0.5, 0.0, 1.0)  # a listra com a borda suave
        _HACHURA[k] = Image.fromarray((listra * 255).astype(np.uint8), 'L')
    o = (x0 + y0) % p
    listras = _HACHURA[k].crop((o, 0, o + tamanho[0], tamanho[1]))
    tinta = Image.new('RGB', tamanho, cor)
    tinta.paste(tuple(min(255, int(c + (255 - c) * 0.07 + 4)) for c in cor), (0, 0), listras)
    tinta = tinta.convert('RGBA'); tinta.putalpha(0)
    return tinta

def centro_do_lugar(aneis):
    """O meio do maior anel (pela área), em [lon, lat]: onde vai o nome do lugar pintado."""
    melhor, area_max = None, -1.0
    for anel in aneis:
        a = cx = cy = 0.0
        for (xa, ya), (xb, yb) in zip(anel, anel[1:] + anel[:1]):
            c = xa * yb - xb * ya; a += c; cx += (xa + xb) * c; cy += (ya + yb) * c
        if abs(a) > area_max:
            area_max = abs(a)
            melhor = ((cx / (3 * a), cy / (3 * a)) if abs(a) > 1e-9
                      else (sum(p[0] for p in anel) / len(anel), sum(p[1] for p in anel) / len(anel)))
    return melhor

def nome_do_lugar(pais, estado):
    """O nome em português que vai por cima da tinta ("Brasil", "Bahia")."""
    if estado:
        return str(estado)
    f = fronteiras()
    codigo = f['nomes'].get(chave_de_nome(pais))
    return f['paises'][codigo]['nome'] if codigo else str(pais)

def lugares_para_pintar(s):
    """Os (país, estado) de um "pintar": "pais" ou "paises", ou "estado" ou "estados" (com o "pais" do estado)."""
    if s.get('estados') is not None:
        return [(s.get('pais'), e) for e in s['estados']]
    if s.get('paises') is not None:
        return [(p, None) for p in s['paises']]
    if s.get('estado'):
        return [(s.get('pais'), s['estado'])]
    return [(s.get('pais'), None)]

def aneis_movidos(aneis, de, para, girar=0.0):
    """Tarefa 62: os anéis levados do ponto "de" ao "para" ([lon, lat]), girados "girar" graus, no tamanho real em km no
    lugar novo: cada ponto vira a distância ao centro (em graus do equador, os km / 111) e volta a graus na latitude de
    chegada. Sem isso, o Chile levado até a Europa chegaria com outro tamanho."""
    lon0, lat0 = de
    lon1, lat1 = para
    c, s = math.cos(math.radians(girar)), math.sin(math.radians(girar))
    saida = []
    for anel in aneis:
        novo = []
        for lon, lat in anel:
            dx, dy = (lon - lon0) * math.cos(math.radians(lat)), lat - lat0
            rx, ry = dx * c - dy * s, dx * s + dy * c
            la = max(-85.0, min(85.0, lat1 + ry))
            novo.append((lon1 + rx / max(0.05, math.cos(math.radians(la))), la))
        saida.append(novo)
    return saida

# Tarefa 94 (o modelo da Bolívia: "a pintura que some no mergulho e volta na subida", o "olhe por dentro" do Short de
# referência): no Atlas 2.0, quando a câmera desce muito (o globo passa de TINTA_SOME_DE px de raio), o preenchimento do país
# pintado vai sumindo até TINTA_SOME_ATE, e o satélite aparece por dentro; o contorno e o nome ficam. Na subida, volta.
TINTA_SOME_DE, TINTA_SOME_ATE = 3400, 6200  # px de raio do globo numa tela de 1080

def tinta_no_mergulho(cx):
    """Quanto do preenchimento do país pintado aparece: 1 no Atlas e longe; perto de 0 no close do Atlas 2.0."""
    R = getattr(cx, 'R', None)
    if R is None:
        return 1.0
    return 1.0 - ease_in_out((R / ESCALA - TINTA_SOME_DE) / (TINTA_SOME_ATE - TINTA_SOME_DE))

def rotulo_pintado(texto, f):
    """O nome do lugar pintado: letra branca com contorno escuro, como no GeoGlobeTales."""
    k = ('pintado', texto, id(f))
    if k not in _cache:
        contorno = max(2, round(S(5)))
        x0, y0, x1, y1 = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), texto, font=f, stroke_width=contorno)
        im = Image.new('RGBA', (x1 - x0 + 4, y1 - y0 + 4), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((2 - x0, 2 - y0), texto, font=f, fill=(255, 255, 255, 255), stroke_width=contorno,
                                stroke_fill=(24, 24, 24, 235))
        _cache[k] = im
    return _cache[k]

class Pintar(Elemento):
    """Tarefa 59, o visual Atlas: países (ou estados) pintados de cor sólida sobre o satélite, como no GeoGlobeTales (o
    Brasil verde, a Espanha laranja), com o nome por cima. "escalonar": segundos entre um lugar e o seguinte; "de":
    [lon, lat] faz a tinta se espalhar a partir dali; os eventos "cor" trocam a cor na palavra. As fronteiras são as de
    hoje, as mesmas do destaque, e o buraco (o Lesoto) fica sem tinta."""
    Z = 3.3  # por cima do mapa e por baixo do destaque, das áreas, das linhas e dos ícones
    COR = '#3fbf3f'

    def preparar(self):
        self.lugares = []
        for pais, estado in lugares_para_pintar(self.s):
            aneis = aneis_de(pais, estado)
            if not aneis:
                die(f'País ou estado desconhecido no pintar: {estado or pais}')
            self.lugares.append((nome_do_lugar(pais, estado), aneis, centro_do_lugar(aneis)))
        # tarefa 115b: no modo história, a tinta entra rápido (no deles, a cena já está pintada aos 0,25 s)
        self.entra = float(self.s.get('entrada', 0.3 if getattr(self.mapa, 'historia', False) else 0.8))
        self.passo = float(self.s.get('escalonar', 0))
        self.eventos = sorted(((dict(ev), self.L.tempo(ev['em'], self.cena)) for ev in self.s.get('eventos', [])),
                              key=lambda e: e[1])
        rotulo = self.s.get('rotulo', len(self.lugares) == 1)
        self.rotulos = ([rotulo] if isinstance(rotulo, str) else [n for n, _, _ in self.lugares]) if rotulo else []
        if self.s.get('som', 'whoosh'):
            self.sfx.append((self.t0, self.s.get('som', 'whoosh'), self.s.get('volume', 0.3)))
        for _ev, te in self.eventos:
            self.sfx.append((te, 'whoosh', 0.3))

    def onde_esta(self, t):
        """Tarefa 62: (o ponto, o giro) do país no instante t, pelos eventos "mover", um depois do outro."""
        ponto, giro = self.lugares[0][2], 0.0
        for ev, te in self.eventos:
            if ev.get('tipo') != 'mover' or t <= te:
                continue
            k = ease_in_out(clamp((t - te) / max(0.05, float(ev.get('dur', 1.6)))))
            destino, giro_final = tuple(ev['para']), giro + float(ev.get('girar', 0))
            ponto, giro = (lerp(ponto[0], destino[0], k), lerp(ponto[1], destino[1], k)), lerp(giro, giro_final, k)
        return ponto, giro

    def cor_em(self, t):
        cor = hexcor(self.s.get('cor', self.COR))[:3]
        for ev, te in self.eventos:
            if ev.get('tipo', 'cor') != 'cor':
                continue  # tarefa 62: o "mover" não troca a cor
            if t <= te:
                break
            k = ease_in_out(clamp((t - te) / max(0.05, float(ev.get('dur', 0.6)))))
            nova = hexcor(ev['cor'])[:3]
            cor = tuple(int(round(lerp(a, b, k))) for a, b in zip(cor, nova))
        return cor

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0.01 or t < self.t0:
            return
        cor = self.cor_em(t)
        brilho = self.s.get('brilho')  # tarefa 62: a região que acende, como o Darién do GeoGlobeTales
        historia = getattr(self.mapa, 'historia', False) and not brilho  # tarefa 115b: a tinta do Isso Virou História
        borda = tuple(hexcor(brilho)[:3]) if brilho else tuple(int(v * 0.55) for v in cor)
        opac = float(self.s.get('opacidade', 1.0 if historia else 0.92))  # quase liso: as linhas dos estados somem
        if not getattr(self.mapa, 'historia', False):  # tarefa 115b: no deles, o país continua pintado de perto
            opac *= tinta_no_mergulho(cx)  # tarefa 94: no Atlas 2.0, de perto, o satélite aparece por dentro do contorno
        de = self.mapa.para_tela(cx, *self.s['de']) if self.s.get('de') else None
        larg = max(1, round(S(self.s.get('larg', 5 if historia else 3))))
        ponto, giro = self.onde_esta(t)
        ancora = self.lugares[0][2]
        movido = ponto != ancora or abs(giro) > 0.01  # tarefa 62: o país que mudou de lugar
        for i, (_nome, aneis, _centro) in enumerate(self.lugares):
            k = clamp((t - (self.t0 + i * self.passo)) / self.entra) if self.entra > 0 else 1.0
            if k <= 0:
                continue
            if movido:
                aneis = aneis_movidos(aneis, ancora, ponto, giro)
            tela = [[self.mapa.para_tela(cx, lon, lat) for lon, lat in anel] for anel in aneis]
            achado = mascara_par_impar(tela, q.width, q.height)
            if achado is None:
                continue
            m, x0, y0 = achado
            circulo, raio = None, 0.0
            if de is not None:  # a tinta se espalha a partir do ponto "de"
                cantos = [(x0, y0), (x0 + m.width, y0), (x0, y0 + m.height), (x0 + m.width, y0 + m.height)]
                raio = ease_in_out(k) * max(math.hypot(x - de[0], y - de[1]) for x, y in cantos)  # anda por igual
                circulo = Image.new('L', m.size, 0)
                ImageDraw.Draw(circulo).ellipse((de[0] - x0 - raio, de[1] - y0 - raio, de[0] - x0 + raio, de[1] - y0 + raio),
                                                fill=255)
                m = ImageChops.multiply(m, circulo)
                alfa = a
            else:
                alfa = a * ease_out(k)
            tinta = hachura(cor, m.size, x0, y0) if historia else Image.new('RGBA', m.size, cor + (0,))
            tinta.putalpha(m.point(lambda v, f=opac * alfa: int(v * f)))
            if historia:
                fio, creme, mg = self.borda_da_historia(tela, x0, y0, m.size, larg, de, raio)
                q.alpha_composite(sombra_de(fio, int(150 * alfa)), (x0 - mg, y0 - mg))
                q.alpha_composite(tinta, (x0, y0))
                q.alpha_composite(sombra_de(creme, int(255 * alfa), BORDA_DA_HISTORIA), (x0 - mg, y0 - mg))
                continue
            linhas = Image.new('RGBA', m.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(linhas)
            for anel in tela:
                if len(anel) >= 3 and (max(x for x, _ in anel) - min(x for x, _ in anel) >= 1.5
                                       or max(y for _, y in anel) - min(y for _, y in anel) >= 1.5):
                    dl.line([(x - x0, y - y0) for x, y in anel + anel[:1]], fill=borda + (int(255 * alfa),), width=larg,
                            joint='curve')
            if circulo is not None:
                linhas.putalpha(ImageChops.multiply(linhas.getchannel('A'), circulo))
            q.alpha_composite(tinta, (x0, y0))
            if brilho:
                raio = S(10)
                q.alpha_composite(com_brilho(linhas, brilho, raio, forca_do_brilho(self.s, t)), (x0 - int(raio * 2), y0 - int(raio * 2)))
            else:
                q.alpha_composite(linhas, (x0, y0))
        self.desenhar_rotulos(t, q, cx, a)

    @staticmethod
    def borda_da_historia(tela, x0, y0, tamanho, larg, de, raio):
        """Tarefa 115b: as máscaras (L) do fio escuro e da borda creme, numa caixa com margem (a linha larga passa da
        caixa do país), e a margem. Com "de", só o que a tinta já cobriu."""
        grosso = larg + max(2, int(round(S(4))))
        mg = grosso
        tam = (tamanho[0] + 2 * mg, tamanho[1] + 2 * mg)
        fio, creme = Image.new('L', tam, 0), Image.new('L', tam, 0)
        df, dc = ImageDraw.Draw(fio), ImageDraw.Draw(creme)
        for anel in tela:
            if len(anel) >= 3 and (max(x for x, _ in anel) - min(x for x, _ in anel) >= 1.5
                                   or max(y for _, y in anel) - min(y for _, y in anel) >= 1.5):
                pts = [(x - x0 + mg, y - y0 + mg) for x, y in anel + anel[:1]]
                df.line(pts, fill=255, width=grosso, joint='curve')
                dc.line(pts, fill=255, width=larg, joint='curve')
        if de is not None:
            c = Image.new('L', tam, 0)
            cx_, cy_ = de[0] - x0 + mg, de[1] - y0 + mg
            ImageDraw.Draw(c).ellipse((cx_ - raio, cy_ - raio, cx_ + raio, cy_ + raio), fill=255)
            fio, creme = ImageChops.multiply(fio, c), ImageChops.multiply(creme, c)
        return fio, creme, mg

    def desenhar_rotulos(self, t, q, cx, a):
        """O nome por cima da tinta, em branco com contorno escuro, quando a tinta já cobriu o lugar."""
        if not self.rotulos:
            return
        f = fonte('texto', self.s.get('tam', 54))
        lugares = self.lugares[:len(self.rotulos)]
        for i, ((_nome, _aneis, centro), texto) in enumerate(zip(lugares, self.rotulos)):
            k = clamp((t - (self.t0 + i * self.passo) - self.entra * 0.6) / 0.35)
            if k <= 0:
                continue
            lon, lat = self.s.get('rotulo_em') or centro
            ponto, giro = self.onde_esta(t)
            if ponto != self.lugares[0][2] or abs(giro) > 0.01:  # o nome vai junto com o país que mudou de lugar
                lon, lat = aneis_movidos([[(lon, lat)]], self.lugares[0][2], ponto, giro)[0][0]
            x, y = self.mapa.para_tela(cx, lon, lat)
            im = rotulo_pintado(texto, f)
            if self.s.get('brilho'):
                im = com_brilho(texto_moderno(texto, f, (255, 255, 255), 1), self.s['brilho'], S(9), forca_do_brilho(self.s, t))
            colar(q, im, x, y, 0.85 + 0.15 * ease_back(k), a * k)

# ----------------------------------------------------------------- figurinhas e retratos (tarefa 61)
FIGURINHAS = 'figurinhas'  # a pasta do vídeo onde o painel deixa os recortes (e o registro.json)

def chave_da_figurinha(s):
    """A chave da figurinha no registro: o nome do arquivo no Commons (sem "File:"), ou "gerar:" e o pedido do desenho.
    O painel (servidor/figurinhas.py) usa a mesma conta."""
    if s.get('gerar'):
        return 'gerar:' + ' '.join(str(s['gerar']).split())
    return re.sub(r'^(file|arquivo|ficheiro):', '', str(s.get('imagem', '')).strip(), flags=re.I).strip().replace('_', ' ')

def figurinha_do_registro(pasta, s):
    """O recorte (PNG com transparência) e a foto original (ou None) que o painel preparou em figurinhas/."""
    arq = os.path.join(pasta, FIGURINHAS, 'registro.json')
    registro = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else {}
    item = registro.get(chave_da_figurinha(s))
    if not item or not os.path.exists(os.path.join(pasta, FIGURINHAS, item['arquivo'])):
        die(f'A figurinha "{chave_da_figurinha(s)}" não foi preparada pelo painel (figurinhas/registro.json)')
    original = os.path.join(pasta, FIGURINHAS, item['original']) if item.get('original') else None
    return os.path.join(pasta, FIGURINHAS, item['arquivo']), (original if original and os.path.exists(original) else None)

def recorte_com_contorno(im, b):
    """O recorte com o contorno branco de figurinha e a sombra embaixo (a mesma conta do adesivo dos ícones)."""
    b = max(2, int(b))
    canvas = Image.new('RGBA', (im.width + 4 * b, im.height + 4 * b), (0, 0, 0, 0))
    mm = Image.new('L', canvas.size, 0); mm.paste(im.getchannel('A'), (2 * b, 2 * b))
    grosso = mm.filter(ImageFilter.GaussianBlur(b / 1.9)).point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.GaussianBlur(1))
    sombra = grosso.filter(ImageFilter.GaussianBlur(b)).point(lambda v: int(v * 0.55))
    canvas.paste((20, 20, 20, 255), (int(b * 0.5), int(b * 1.1)), sombra)
    canvas.paste((255, 255, 255, 255), (0, 0), grosso)
    canvas.alpha_composite(im, (2 * b, 2 * b))
    return canvas

def desenho_com_sombra(im, b):
    """Tarefa 115f: o desenho de época do modo história, sem o contorno branco de figurinha: só a sombra suave embaixo
    (os soldados e os navios do Isso Virou História). Mesmo tamanho do recorte com contorno (o lugar não muda)."""
    b = max(2, int(b))
    canvas = Image.new('RGBA', (im.width + 4 * b, im.height + 4 * b), (0, 0, 0, 0))
    mm = Image.new('L', canvas.size, 0); mm.paste(im.getchannel('A'), (2 * b, 2 * b))
    canvas.paste((15, 15, 15, 255), (int(b * 0.4), int(b * 0.9)), mm.filter(ImageFilter.GaussianBlur(b * 0.8)).point(lambda v: v * 115 // 255))
    canvas.alpha_composite(im, (2 * b, 2 * b))
    return canvas

def balao_de_fala(texto, tam=40, largura=440):
    """O balão do GeoGlobeTales: branco, cantos redondos, letra preta, com o bico embaixo à esquerda. Devolve a imagem e
    a ponta do bico (x, y) dentro dela."""
    k = ('balao', texto, tam, largura)
    if k not in _cache:
        f = fonte('texto', tam)
        medir = ImageDraw.Draw(Image.new('L', (1, 1)))
        linhas, atual = [], ''
        for palavra in str(texto).split():
            tenta = (atual + ' ' + palavra).strip()
            if atual and medir.textlength(tenta, font=f) > S(largura):
                linhas.append(atual); atual = palavra
            else:
                atual = tenta
        linhas.append(atual)
        alt_linha = f.size * 1.18
        w = max(medir.textlength(ln, font=f) for ln in linhas) + S(44)
        h = alt_linha * len(linhas) + S(30)
        bico = S(26)
        im = Image.new('RGBA', (int(w + S(16)), int(h + bico + S(16))), (0, 0, 0, 0))
        sombra = Image.new('L', im.size, 0); ds = ImageDraw.Draw(sombra)
        ds.rounded_rectangle((S(6), S(10), w + S(6), h + S(10)), radius=S(26), fill=140)
        im.paste((20, 20, 20, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(6))))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w, h), radius=S(26), fill=(255, 255, 255, 255))
        d.polygon([(S(34), h - S(4)), (S(70), h - S(4)), (S(22), h + bico)], fill=(255, 255, 255, 255))
        for i, ln in enumerate(linhas):
            d.text((w / 2, S(15) + alt_linha * (i + 0.5)), ln, font=f, fill=(20, 20, 20, 255), anchor='mm')
        _cache[k] = (im, (S(22), h + bico))
    return _cache[k]

def seta_a_mao(q, p0, p1, alfa=1.0, prog=1.0):
    """A seta curva desenhada à mão, branca com sombra, do nome até a figura (a do "Karl Bushby")."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    cxp, cyp = (x0 + x1) / 2 - dy * 0.35, (y0 + y1) / 2 + dx * 0.35  # o controle para o lado: a curva da mão
    pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cxp + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cyp + u * u * y1)
           for u in [i / 24 * prog for i in range(25)]]
    camada = Image.new('RGBA', q.size, (0, 0, 0, 0)); dc = ImageDraw.Draw(camada)
    larg = max(2, round(S(5)))
    dc.line([(x + S(2), y + S(3)) for x, y in pts], fill=(0, 0, 0, 110), width=larg, joint='curve')
    dc.line(pts, fill=(255, 255, 255, 255), width=larg, joint='curve')
    if prog >= 0.98:
        (xa, ya), (xb, yb) = pts[-3], pts[-1]
        ang = math.atan2(yb - ya, xb - xa); L = S(22)
        for lado in (2.6, -2.6):
            dc.line([(xb, yb), (xb + math.cos(ang + lado) * L, yb + math.sin(ang + lado) * L)], fill=(255, 255, 255, 255),
                    width=larg)
    if alfa < 0.999:
        camada.putalpha(camada.getchannel('A').point(lambda v: int(v * alfa)))
    q.alpha_composite(camada)

def forma_do_retrato(lado, forma):
    """A máscara (L) do hexágono de ponta para cima ou do círculo, do tamanho "lado"."""
    m = Image.new('L', (lado, lado), 0); d = ImageDraw.Draw(m)
    if forma == 'circulo':
        d.ellipse((0, 0, lado - 1, lado - 1), fill=255)
    else:
        r = lado / 2
        d.polygon([(r + r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in range(0, 360, 60)], fill=255)
    return m

# Tarefa 115e: as fotos de época do Isso Virou História (medidas nos quadros deles): o retrato pintado num quadro em pé
# (1 de largura por 1,27 de altura), com a moldura dourada de contas, ao lado do mapa; e o alfinete, a foto redonda com o
# aro grosso na cor do lado da pessoa e a ponta clara embaixo, em pé no lugar do mapa.
OURO_CLARO, OURO_ESCURO = (250, 226, 150), (120, 84, 30)

def moldura_dourada(foto, largura):
    """O quadro de época (RGBA, com a sombra; o meio da imagem é o meio do quadro)."""
    w = max(24, int(largura)); h = int(round(w * 1.27)); b = max(6, int(round(w * 0.065)))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (xx / w + yy / h) / 2  # o brilho do ouro corre na diagonal, em faixas
    brilho = 0.5 + 0.5 * np.cos((s * 3.2 + 0.15) * 2 * np.pi)
    c0, c1 = np.array(OURO_ESCURO, np.float32), np.array(OURO_CLARO, np.float32)
    ouro = Image.fromarray((c0 + (c1 - c0) * (0.35 + 0.65 * brilho)[..., None]).astype(np.uint8), 'RGB')
    quadro = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    faixa = Image.new('L', (w, h), 0); df = ImageDraw.Draw(faixa)
    df.rectangle((0, 0, w - 1, h - 1), fill=255); df.rectangle((b, b, w - 1 - b, h - 1 - b), fill=0)
    quadro.paste(ouro, (0, 0), faixa)
    pintura = ImageOps.fit(foto.convert('RGB'), (w - 2 * b, h - 2 * b), Image.LANCZOS, centering=(0.5, 0.3))
    quadro.paste(pintura, (b, b))
    d = ImageDraw.Draw(quadro)
    fino = max(1, b // 6)
    d.rectangle((0, 0, w - 1, h - 1), outline=OURO_ESCURO + (255,), width=fino)  # a quina de fora
    d.rectangle((fino, fino, w - 1 - fino, h - 1 - fino), outline=OURO_CLARO + (255,), width=1)
    d.rectangle((b - fino, b - fino, w - b + fino - 1, h - b + fino - 1), outline=OURO_ESCURO + (255,), width=fino)
    d.rectangle((b, b, w - b - 1, h - b - 1), outline=(0, 0, 0, 90), width=max(1, b // 4))  # a pintura funda
    meio, r, passo = b * 0.5, max(1.0, b * 0.14), max(3.0, b * 0.45)  # as contas no meio da moldura
    for (xa, ya), (xb, yb) in (((meio, meio), (w - meio, meio)), ((w - meio, meio), (w - meio, h - meio)),
                               ((w - meio, h - meio), (meio, h - meio)), ((meio, h - meio), (meio, meio))):
        n = max(1, int(math.hypot(xb - xa, yb - ya) / passo))
        for i in range(n):
            x, y = lerp(xa, xb, i / n), lerp(ya, yb, i / n)
            d.ellipse((x - r + 0.6, y - r + 0.8, x + r + 0.6, y + r + 0.8), fill=OURO_ESCURO + (200,))
            d.ellipse((x - r, y - r, x + r, y + r), fill=OURO_CLARO + (255,))
    mg = int(S(16))
    im = Image.new('RGBA', (w + 2 * mg, h + 2 * mg), (0, 0, 0, 0))
    sombra = Image.new('L', im.size, 0); ImageDraw.Draw(sombra).rectangle((mg, mg, mg + w, mg + h), fill=150)
    im.paste((0, 0, 0, 255), (int(S(4)), int(S(8))), sombra.filter(ImageFilter.GaussianBlur(S(7))))
    im.alpha_composite(quadro, (mg, mg))
    return im

def alfinete_redondo(foto, lado, cor_aro):
    """O alfinete de época (RGBA, com a sombra) e quanto a ponta fica abaixo do meio da imagem."""
    lado = max(16, int(lado))
    aro, fio, ponta = max(3, round(lado * 0.075)), max(1, round(lado * 0.025)), max(6, round(lado * 0.2))
    mg = int(S(12))
    w, h = lado + 2 * mg, lado + ponta + 2 * mg
    meio_x, base = mg + lado / 2, mg + lado
    bico = [(meio_x - ponta * 0.55, base - aro * 1.5), (meio_x + ponta * 0.55, base - aro * 1.5), (meio_x, base + ponta)]
    forma = Image.new('L', (w, h), 0); dfm = ImageDraw.Draw(forma)
    dfm.ellipse((mg, mg, mg + lado, mg + lado), fill=255); dfm.polygon(bico, fill=255)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    im.paste((0, 0, 0, 255), (int(S(3)), int(S(6))), forma.filter(ImageFilter.GaussianBlur(S(5))).point(lambda v: v * 120 // 255))
    d = ImageDraw.Draw(im)
    d.polygon(bico, fill=(246, 244, 238, 255))
    d.ellipse((mg, mg, mg + lado, mg + lado), fill=tuple(cor_aro) + (255,))
    d.ellipse((mg + aro, mg + aro, mg + lado - aro, mg + lado - aro), fill=(246, 244, 238, 255))
    miolo = lado - 2 * (aro + fio)
    rosto = recorte_quadrado(foto.convert('RGB'), miolo).convert('RGBA')
    rosto.putalpha(forma_do_retrato(miolo, 'circulo'))
    im.alpha_composite(rosto, (mg + aro + fio, mg + aro + fio))
    return im, base + ponta - h / 2

def recorte_quadrado(im, lado):
    """O miolo quadrado da foto, do tamanho "lado" (o rosto costuma ficar no terço de cima)."""
    w, h = im.size; c = min(w, h)
    x0 = (w - c) // 2; y0 = max(0, int((h - c) * 0.3))
    return im.crop((x0, y0, x0 + c, y0 + c)).resize((lado, lado), Image.LANCZOS)

class ComFala:
    """O balão de fala e o nome com a seta, que a figurinha e o retrato dividem."""
    def desenhar_fala(self, t, q, ancora, a):
        if not self.s.get('fala'):
            return
        te = self.L.tempo(self.s.get('fala_em'), self.cena, self.t0 + self.entra + 0.3)
        k = clamp((t - te) / 0.3)
        if k <= 0:
            return
        im, (bx, by) = balao_de_fala(self.s['fala'], self.s.get('tam_fala', 40))
        x, y = ancora
        colar(q, im, x - bx + im.width / 2 + S(8), y - by + im.height / 2 - S(8), 0.6 + 0.4 * ease_back(k), a * k)

# 13/11, as emoções dos bonequinhos (pedido do Wedson: "raiva, choro, joinha, alegria [...] sim, mas sem exagero, o
# suficiente para dar emoção"). A cara vem do próprio desenho (o "gerar"); aqui, na palavra de "emocao_em", o bonequinho
# mexe de leve e ganha um efeito pequeno em volta, que dura EMOCAO_DUR e some sozinho. Nada o tira do lugar.
EMOCOES = ('raiva', 'choro', 'alegria', 'joinha', 'susto', 'duvida')
EMOCAO_DUR = 1.8  # s

def movimento_da_emocao(nome, idade, k, im):
    """(dx, dy, inclinação a mais, imagem) da figurinha durante a emoção, com intensidade k de 0 a 1."""
    dx = dy = dang = 0.0
    if nome == 'raiva':  # treme rápido e fica um pouco vermelho
        dx = S(4) * k * math.sin(idade * 2 * math.pi * 12)
        im = tingir(im, (220, 40, 30), 0.08 * k)
    elif nome == 'choro':  # cabisbaixo
        dy, dang = S(6) * k, -3.0 * k
    elif nome == 'alegria':  # dois pulinhos
        dy = -S(16) * k * abs(math.sin(idade * math.pi * 1.6))
    elif nome == 'joinha':  # um pulinho
        dy = -S(10) * k * abs(math.sin(idade * math.pi * 2.2)) * (idade < 0.46)
    elif nome == 'susto':  # um salto para trás, que volta logo
        dy = -S(12) * k * math.exp(-idade * 5)
    elif nome == 'duvida':  # inclina a cabeça
        dang = 6.0 * k
    return dx, dy, dang, im

def tingir(im, cor, forca):
    """A figurinha com um véu de cor por cima, só onde ela existe (o recorte)."""
    if forca <= 0.01:
        return im
    veu = Image.new('RGBA', im.size, tuple(cor) + (int(255 * forca),))
    veu.putalpha(ImageChops.multiply(im.getchannel('A'), veu.getchannel('A')))
    saida = im.copy()
    saida.alpha_composite(veu)
    return saida

def sinal_de_bravo(tam):
    """O sinal de bravo dos desenhos (as quatro curvas vermelhas), com contorno branco, como os adesivos."""
    tam = int(round(tam))
    k = ('bravo', tam)
    if k in _cache:
        return _cache[k]
    g = 4  # desenha grande e reduz, para a curva sair lisa
    lado = tam * g
    im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r = lado / 2, lado * 0.32
    for cor, largura in (((255, 255, 255, 255), lado * 0.12), ((214, 40, 30, 255), lado * 0.065)):
        for sx in (-1, 1):
            for sy in (-1, 1):  # cada curva em volta do seu canto, com a barriga para o centro e a cruz vazada no meio
                cx, cy = c + sx * r, c + sy * r
                R = r * 0.62 + largura / 2  # o PIL engrossa o arco para dentro: assim a linha fica no meio do contorno
                ang = math.degrees(math.atan2(-sy, -sx))
                d.arc((cx - R, cy - R, cx + R, cy + R), ang - 38, ang + 38, fill=cor, width=int(largura))
    im = im.resize((tam, tam), Image.LANCZOS)
    _cache[k] = im
    return im

def _estrela(d, cx, cy, r, cor):
    pts = []
    for i in range(8):
        raio = r if i % 2 == 0 else r * 0.38
        ang = math.pi / 4 * i - math.pi / 2
        pts.append((cx + raio * math.cos(ang), cy + raio * math.sin(ang)))
    d.polygon(pts, fill=cor)

def efeito_da_emocao(q, nome, idade, k, caixa, alfa):
    """O efeito pequeno em volta da figurinha: o sinal de bravo, lágrimas, brilhos, a mãozinha, o "!" ou o "?"."""
    x, y, w, h = caixa
    topo = y - h / 2
    a = alfa * k
    if a <= 0.01:
        return
    camada = Image.new('RGBA', q.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    if nome == 'raiva':  # o sinal de bravo ao lado da cabeça, que pulsa de leve
        pulso = 1 + 0.08 * math.sin(idade * 2 * math.pi * 3)
        colar(camada, sinal_de_bravo(max(S(70), h * 0.3)), x + w * 0.42, topo + h * 0.08,
              (0.5 + 0.5 * ease_back(clamp(idade / 0.25), 2.0)) * pulso, 1.0, registrar=False)
    elif nome == 'choro':  # duas lágrimas por vez, caindo dos olhos
        r = max(S(6), h * 0.032)
        for lado, atraso in ((-1, 0.0), (1, 0.35)):
            s = ((idade - atraso) % 0.9) / 0.9 if idade >= atraso else -1
            if 0 <= s < 1:
                cx, cy = x + lado * w * 0.16, y - h * 0.06 + h * 0.3 * s
                transp = int(255 * (1 - s * 0.6) * a)
                for cor, rr in (((30, 105, 200, transp), r + max(1.5, r * 0.18)), ((70, 160, 245, transp), r)):
                    d.polygon([(cx, cy - rr * 2.2), (cx - rr, cy), (cx + rr, cy)], fill=cor)
                    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=cor)
    elif nome == 'alegria':  # cinco brilhinhos em volta, um depois do outro
        for i in range(5):
            s = clamp((idade - 0.1 * i) / 0.7)
            if 0 < s < 1:
                ang = -math.pi / 2 + (i - 2) * 0.55
                cx, cy = x + math.cos(ang) * w * 0.62, y - h * 0.15 + math.sin(ang) * h * 0.5
                _estrela(d, cx, cy, max(S(12), h * 0.07) * math.sin(math.pi * s), (255, 214, 77, int(255 * a)))
    elif nome == 'joinha':  # a mãozinha de joinha ao lado, com o contorno branco das figurinhas
        mao = adesivo('thumb-up', S(max(60, h * 0.32)), '#f2c230', contorno=(255, 255, 255), borda=int(S(4)))
        colar(camada, mao, x + w * 0.5, y - h * 0.22, 0.5 + 0.5 * ease_back(clamp(idade / 0.3), 2.0), 1.0, registrar=False)
    elif nome in ('susto', 'duvida'):  # o "!" ou o "?" em cima
        sinal = texto_moderno('!' if nome == 'susto' else '?', fonte('legenda', 96), (255, 255, 255), 3)
        boia = S(4) * math.sin(idade * math.pi * 2) if nome == 'duvida' else 0
        colar(camada, sinal, x + w * 0.32, topo - S(20) + boia, 0.6 + 0.4 * ease_back(clamp(idade / 0.25), 2.0), 1.0,
              registrar=False)
    if a < 0.999:
        camada.putalpha(camada.getchannel('A').point(lambda v: int(v * a)))
    q.alpha_composite(camada)

# Tarefa 118c (16/11, o vídeo 10: os 5 X saíram brancos, com "cor": "#ffffff"): o vermelho do X, o mesmo do "riscar"
VERMELHO_DO_X = '#c0281e'

class Figurinha(Elemento, ComFala):
    """Tarefa 61, só no Atlas: a figurinha do GeoGlobeTales. O recorte (foto do Commons ou desenho do ComfyUI, recortado pelo
    BiRefNet) com o contorno branco, no mapa ou na tela, entrando pulando ou deslizando e balançando de leve. Com
    "tela_cheia", a foto original ocupa a tela e a pessoa recortada dela ganha o contorno no mesmo lugar (o "Karl Bushby").
    "nome" põe o nome com a seta desenhada à mão; "fala", o balão."""
    Z = 8
    RITMO_SOBE, RITMO_INCLINA = 0.5, 0.35

    def preparar(self):
        self.recorte, self.original = figurinha_do_registro(self.L.pasta, self.s)
        self.entra = float(self.s.get('entrada', 0.45))
        semente = zlib.crc32(json.dumps([chave_da_figurinha(self.s), self.cena], default=str).encode())
        self.fase = (semente % 6283) / 1000.0
        padrao = 'marcha' if getattr(self.mapa, 'historia', False) and self.s.get('fila') else 'pop'  # tarefa 115i
        if self.s.get('som', padrao):
            self.sfx.append((self.t0, self.s.get('som', padrao), self.s.get('volume', 0.45)))
        # 13/11 (pedido do Wedson: "raiva, choro, joinha, alegria [...] sem exagero, o suficiente para dar emoção")
        self.emocao = self.s.get('emocao') if self.s.get('emocao') in EMOCOES else None
        self.t_emocao = None
        if self.emocao:
            quando = self.s.get('emocao_em')
            self.t_emocao = max(self.t0 + self.entra, self.L.tempo(quando, self.cena)) if quando else self.t0 + self.entra + 0.2
            if self.emocao == 'joinha' and self.s.get('som', 'pop'):  # a mãozinha entra com o clique
                self.sfx.append((self.t_emocao + 0.1, 'pop', self.s.get('volume', 0.45)))

    def em_emocao(self, t):
        """(idade, intensidade de 0 a 1) da emoção no instante t, ou None. Entra em 0,15 s e sai nos últimos 0,4 s."""
        if not self.emocao or self.t_emocao is None:
            return None
        idade = t - self.t_emocao
        if not 0 <= idade < EMOCAO_DUR:
            return None
        return idade, min(clamp(idade / 0.15), clamp((EMOCAO_DUR - idade) / 0.4))

    def imagem(self, altura, espelhar=False):
        """Tarefa 118d: "espelhar" vira o desenho que anda para a esquerda (ele é pedido olhando para a direita); "virar"
        inverte, para o desenho que saiu do outro jeito."""
        historia = getattr(self.mapa, 'historia', False)  # tarefa 115f: o desenho de época, sem o adesivo
        virar = bool(self.s.get('virar')) != bool(espelhar)
        k = ('figurinha', self.recorte, int(altura), virar, self.s.get('contorno', 8), historia)
        if k not in _cache:
            im = Image.open(self.recorte).convert('RGBA')
            caixa = im.getchannel('A').getbbox() or (0, 0, im.width, im.height)
            im = im.crop(caixa)
            im = im.resize((max(1, round(im.width * altura / im.height)), max(1, int(altura))), Image.LANCZOS)
            if virar:
                im = ImageOps.mirror(im)
            _cache[k] = (desenho_com_sombra(im, S(8)) if historia
                         else recorte_com_contorno(im, S(self.s.get('contorno', 8))))
        return _cache[k]

    def desenhar_fila(self, t, q, cx, a):
        """Tarefa 115f: a fila de soldados do Isso Virou História: "fila" cópias lado a lado (a "espaco" px; sem ele,
        quase encostadas), marchando para o lado de "marchar" ("direita", o padrão, ou "esquerda") a "velocidade" px por
        segundo (padrão 70), cada uma no passo dela: sobe e desce e balança um pouco."""
        n = max(1, int(self.s['fila']))
        im = self.imagem(S(self.s.get('tam', 260)))
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(1100))))
        passo = S(self.s['espaco']) if self.s.get('espaco') else im.width * 0.85
        lado = -1 if self.s.get('marchar', 'direita') == 'esquerda' else 1
        idade = t - self.t0
        anda = lado * S(float(self.s.get('velocidade', 70))) * idade
        alfa = a * clamp(self.k_in(t) * 1.5)
        for i in range(n):
            fase = idade * 2 * math.pi * 1.6 + i * 0.9
            gira = 2.0 * math.sin(fase)
            copia = im.rotate(gira, resample=Image.BICUBIC, expand=True) if abs(gira) > 0.05 else im
            colar(q, copia, x + (i - (n - 1) / 2) * passo + anda, y - S(7) * abs(math.sin(fase)), 1.0, alfa)

    def tela_cheia(self, t, q, a):
        """A foto original na tela inteira e, no mesmo lugar, a pessoa recortada dela com o contorno branco."""
        orig = Image.open(self.original).convert('RGBA')
        esc = max(q.width / orig.width, q.height / orig.height) * (1 + 0.04 * clamp((t - self.t0) / 6))
        w, h = round(orig.width * esc), round(orig.height * esc)
        x0, y0 = (q.width - w) / 2, (q.height - h) / 2
        fundo = orig.resize((w, h), Image.BILINEAR)
        colar(q, fundo, q.width / 2, q.height / 2, 1.0, a * clamp(self.k_in(t) * 2), registrar=False)
        k = ('cheia', self.recorte, w, h, self.s.get('contorno', 8))
        if k not in _cache:
            rec = Image.open(self.recorte).convert('RGBA').resize((w, h), Image.BILINEAR)
            _cache[k] = recorte_com_contorno(rec, S(self.s.get('contorno', 8)))
        fig = _cache[k]
        kk = ease_back(clamp((self.k_in(t) - 0.3) / 0.7))
        b = max(2, int(S(self.s.get('contorno', 8))))
        colar(q, fig, x0 - 2 * b + fig.width / 2, y0 - 2 * b + fig.height / 2, 0.92 + 0.08 * kk, a * clamp(kk * 2))
        caixa = fig.getchannel('A').getbbox() or (0, 0, fig.width, fig.height)
        return x0 - 2 * b + (caixa[0] + caixa[2]) / 2, y0 - 2 * b + caixa[1]

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0.01 or t < self.t0:
            return
        if self.s.get('fila') and not self.s.get('tela_cheia'):  # tarefa 115f
            return self.desenhar_fila(t, q, cx, a)
        if self.s.get('tela_cheia') and self.original:
            topo = self.tela_cheia(t, q, a)
        else:
            x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(1100))))
            espelhar = False
            if 'mover' in self.s:  # tarefa 116i: o desenho anda como o navio de ícone (de "pos" até "para", em "dur")
                mv = self.s['mover']
                ta = self.L.tempo(mv['em'], self.cena); tb = ta + float(mv.get('dur', 1.5))
                p2 = mv['para']
                x2, y2 = (S(p2['x']), S(p2['y'])) if isinstance(p2, dict) else self.mapa.para_tela(cx, p2[0], p2[1])
                espelhar = x2 < x - 1  # tarefa 118d: indo para a esquerda, o desenho vira para lá
                kk = ease_in_out((t - ta) / (tb - ta)) if tb > ta else 1
                x, y = lerp(x, x2, kk), lerp(y, y2, kk)
            im = self.imagem(S(self.s.get('tam', 520)), espelhar)
            kin = self.k_in(t)
            jeito = self.s.get('entrada_tipo', 'pulo')
            escala, alfa = 1.0, a
            if jeito == 'desliza':
                lado = {'esquerda': -1, 'direita': 1}.get(self.s.get('de_lado', 'direita'), 1)
                x += lado * (1 - ease_out(kin)) * (q.width / 2 + im.width / 2)
            elif jeito == 'surge':
                alfa = a * ease_out(kin)
            else:
                escala = 0.3 + 0.7 * ease_back(kin, 2.0)
            idade = t - self.t0
            # tarefa 116f (15/11: "os ícones animados também, ele não fez"): o desenho de época balança, mais de leve
            calmo = getattr(self.mapa, 'historia', False)
            liga = clamp((idade - self.entra) / 0.4) * float(self.s.get('movimento', 0.6 if calmo else 1.0))
            y += S(6) * liga * math.sin(idade * 2 * math.pi * self.RITMO_SOBE + self.fase)
            inclina = 2.5 * liga * math.sin(idade * 2 * math.pi * self.RITMO_INCLINA + self.fase * 1.7)
            emocao = self.em_emocao(t)
            if emocao:
                dx, dy, dang, im = movimento_da_emocao(self.emocao, *emocao, im)
                x, y, inclina = x + dx, y + dy, inclina + dang
            if abs(inclina) > 0.05:
                im = im.rotate(inclina, resample=Image.BICUBIC, expand=True)
            colar(q, im, x, y, escala, alfa)
            topo = (x, y - im.height * escala / 2 + S(10))
            if emocao:
                efeito_da_emocao(q, self.emocao, *emocao, (x, y, im.width * escala, im.height * escala), alfa)
            if self.s.get('riscar'):  # 13/11: o que falta ("sem ouro à vista") leva o X vermelho, como o ícone
                tr = self.L.tempo(self.s['riscar'], self.cena)
                kr = ease_back(clamp((t - tr) / 0.35))
                if kr > 0:
                    xm = adesivo('cross-mark', S(self.s.get('tam', 520) * 0.7), '#c0281e')
                    colar(q, xm, x, y, kr, alfa)
        if self.s.get('nome'):
            kn = clamp((t - self.t0 - self.entra) / 0.35)
            if kn > 0:
                lado = -1 if self.s.get('nome_lado', 'esquerda') == 'esquerda' else 1
                nx, ny = topo[0] + lado * S(250), topo[1] - S(150)
                nome = texto_moderno(self.s['nome'], fonte('legenda', self.s.get('tam_nome', 52)), (255, 255, 255), 2)
                colar(q, nome, nx, ny, 0.8 + 0.2 * ease_back(kn), a * kn)
                seta_a_mao(q, (nx - lado * S(-30), ny + nome.height / 2 - S(8)), (topo[0] + lado * S(30), topo[1] + S(12)),
                           a * kn, clamp(kn * 1.5))
        self.desenhar_fala(t, q, (topo[0] + S(40), topo[1]), a)

class Retrato(Elemento, ComFala):
    """Tarefa 61, só no Atlas: o retrato do GeoGlobeTales, a foto num hexágono (ou círculo) com borda branca, preso ao
    mapa. Entra grande no meio da tela e encolhe até o lugar ("grande"), pode andar por um "caminho" ("andar": {"em",
    "dur"}) e pode ter "fala"."""
    Z = 8

    def preparar(self):
        self.recorte, self.original = figurinha_do_registro(self.L.pasta, self.s)
        self.historia = getattr(self.mapa, 'historia', False)  # tarefa 115e: as fotos de época do modo história
        self.grande = self.s.get('grande', not self.historia)  # no deles, a foto aparece no lugar
        self.entra = float(self.s.get('entrada', 0.9 if self.grande else 0.4))
        anda = self.s.get('andar') or {}
        self.t_anda = self.L.tempo(anda.get('em'), self.cena, self.t0 + self.entra) if self.s.get('caminho') else None
        self.dur_anda = float(anda.get('dur', 2.0))
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))

    def foto(self):
        if self.original:
            return Image.open(self.original).convert('RGB')
        rec = Image.open(self.recorte).convert('RGBA')  # o recorte sobre um fundo claro
        foto = Image.new('RGB', rec.size, (226, 232, 238)); foto.paste(rec, (0, 0), rec)
        return foto

    def imagem_da_historia(self, lado):
        """Tarefa 115e: (a imagem, quanto o ponto do lugar fica abaixo do meio dela): o quadro dourado ("forma":
        "quadro"; o ponto é o meio) ou o alfinete (o padrão; o ponto é a ponta)."""
        forma = self.s.get('forma', 'alfinete')
        aro = tuple(hexcor(self.s.get('borda', '#f6f4ee'))[:3])
        k = ('retrato_historia', self.recorte, int(lado), forma, aro)
        if k not in _cache:
            if forma == 'quadro':
                _cache[k] = (moldura_dourada(self.foto(), lado), 0.0)
            else:
                _cache[k] = alfinete_redondo(self.foto(), lado, aro)
        return _cache[k]

    def imagem(self, lado):
        forma = self.s.get('forma', 'hexagono')
        k = ('retrato', self.recorte, int(lado), forma)
        if k not in _cache:
            lado = max(8, int(lado))
            if self.original:
                foto = Image.open(self.original).convert('RGB')
            else:  # o recorte sobre um fundo claro
                rec = Image.open(self.recorte).convert('RGBA')
                foto = Image.new('RGB', rec.size, (226, 232, 238)); foto.paste(rec, (0, 0), rec)
            borda = max(3, round(lado * 0.07))
            miolo = recorte_quadrado(foto, lado - 2 * borda).convert('RGBA')
            miolo.putalpha(forma_do_retrato(lado - 2 * borda, forma))
            im = Image.new('RGBA', (int(lado + S(16)), int(lado + S(16))), (0, 0, 0, 0))
            sombra = forma_do_retrato(lado, forma).filter(ImageFilter.GaussianBlur(S(5))).point(lambda v: int(v * 0.5))
            im.paste((0, 0, 0, 255), (int(S(5)), int(S(9))), sombra)
            im.paste((255, 255, 255, 255), (0, 0), forma_do_retrato(lado, forma))
            im.alpha_composite(miolo, (borda, borda))
            _cache[k] = im
        return _cache[k]

    def onde(self, t, cx):
        """O lugar do retrato no mapa no instante t: o "pos" ou, andando, o ponto do "caminho"."""
        if self.t_anda is None or t <= self.t_anda:
            return self.pos(cx)
        pts = [self.mapa.para_tela(cx, lon, lat) for lon, lat in self.s['caminho']]
        total = sum(math.hypot(xb - xa, yb - ya) for (xa, ya), (xb, yb) in zip(pts, pts[1:]))
        x, y, _ang = ponto_no_caminho(pts, total * ease_in_out(clamp((t - self.t_anda) / self.dur_anda)))
        return x, y

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0.01 or t < self.t0:
            return
        x, y = self.onde(t, cx)
        if self.historia and self.s.get('forma') not in ('hexagono', 'circulo'):  # tarefa 115e
            quadro = self.s.get('forma') == 'quadro'
            im, abaixo = self.imagem_da_historia(S(self.s.get('tam', 300 if quadro else 130)))
            k = self.k_in(t)
            escala = 0.88 + 0.12 * ease_back(k)  # aparece no lugar, crescendo um pouco (o alfinete cresce da ponta)
            colar(q, im, x, y - abaixo * escala, escala, a * clamp(k * 2))
            self.desenhar_fala(t, q, (x + im.width * 0.35, y - abaixo - im.height * 0.4), a)
            return
        lado = S(self.s.get('tam', 120))
        kin = ease_in_out(self.k_in(t))
        if self.grande and kin < 1:  # entra grande no meio da tela e encolhe até o lugar
            grande = S(self.s.get('tam_grande', 420))
            x, y = lerp(q.width / 2, x, kin), lerp(q.height * 0.42, y, kin)
            im = self.imagem(lerp(grande, lado, kin))
            colar(q, im, x, y, 0.85 + 0.15 * ease_back(clamp(self.k_in(t) * 6)), a * clamp(self.k_in(t) * 12))  # aparece de uma vez
        else:
            im = self.imagem(lado)
            colar(q, im, x, y, 1.0, a)
        self.desenhar_fala(t, q, (x + im.width * 0.35, y - im.height * 0.4), a)

class Impacto(Elemento):
    """O mapa treme e a tela pisca na palavra (uma explosão, a muralha que cai, o choque das frotas)."""
    Z = 50  # o clarão vai por cima de tudo, menos da legenda
    def preparar(self):
        self.dur = float(self.s.get('dur', 0.6))
        self.forca = float(self.s.get('forca', 1.0))
        self.t1 = self.t0 + self.dur
        self.sai = 0.0
        if self.s.get('som', 'impacto'):
            self.sfx.append((self.t0, self.s.get('som', 'impacto'), self.s.get('volume', 0.6)))

    def tremor(self, t):
        """(dx, dy) em px da tela no instante t: forte no começo e sumindo."""
        p = (t - self.t0) / self.dur
        if not 0 <= p < 1:
            return 0.0, 0.0
        amp = S(16) * self.forca * (1 - p) ** 2
        return amp * math.sin(t * 71 + self.t0), amp * math.cos(t * 59 + self.t0 * 1.3)

    def desenhar(self, t, q, d, cx, cam):
        if self.s.get('flash', True) is False:
            return
        p = (t - self.t0) / 0.2
        if 0 <= p < 1:
            cor = hexcor(self.s.get('cor', '#fff0d2'))[:3]
            q.alpha_composite(Image.new('RGBA', q.size, cor + (int(150 * min(1.0, self.forca) * (1 - p) ** 1.5),)))

# ----------------------------------------------------------------- tarefa 89: as animações do Atlas 2.0
# As do Short de referência ("Por que os Estados Unidos são tão poderosos?") que o modelo da Bolívia testou em 13/11. O
# painel só as aceita no Atlas 2.0; no motor, elas usam a letra, o contorno e a sombra do Atlas.
OURO = '#ffc846'
AMARELO_DA_MINIATURA = '#ffd64d'

def numero_em_portugues(valor, casas=0):
    """3800 -> '3.800'; 2,5 com uma casa -> '2,5'."""
    return f'{valor:,.{int(casas)}f}'.replace(',', '§').replace('.', ',').replace('§', '.')

def _camada_local(q, pts, margem):
    """Uma camada transparente só do tamanho do desenho (mais rápida que a tela inteira) e onde ela fica na tela."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = max(0, int(min(xs) - margem)), max(0, int(min(ys) - margem))
    x1, y1 = min(q.width, int(max(xs) + margem)), min(q.height, int(max(ys) + margem))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None, (0, 0)
    return Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)), (x0, y0)

class Contador(Elemento):
    """O número que sobe ("0" a "400 km" enquanto a fala diz), com a legenda pequena embaixo ("de costa"), que dá uma
    batidinha e o ding quando chega."""
    Z = 8
    def preparar(self):
        self.dur = clamp(float(self.s.get('dur', 1.2)), 0.3, 4.0)
        # 18/11 (o vídeo 17 do Lupa no Mapa: a voz dizia "cento e oitenta milhões" e a tela ainda mostrava 62): o contador
        # que entra numa palavra conta antes dela e chega ao número quando a voz termina de falar a palavra (no modo
        # história, o dos dois canais de mapa; fora dele, o Short desenha como antes)
        if ('dur' not in self.s and getattr(self.mapa, 'historia', False)
                and (fim := self.L.fim_da_palavra(self.s.get('em'), self.cena)) is not None):
            self.t0 = max(self.L.inicio[self.cena], min(self.t0, fim - self.dur))
            self.dur = max(0.3, fim - self.t0)
        self.t1 = max(self.t1, self.t0 + self.dur + 0.6)
        if self.s.get('som', True):
            self.sfx.append((self.t0 + self.dur, 'fim', self.s.get('volume', 0.45)))

    def valor_em(self, t):
        de, ate = float(self.s.get('de', 0)), float(self.s['valor'])
        v = lerp(de, ate, ease_out(clamp((t - self.t0) / self.dur)))
        return round(v, int(self.s.get('casas', 0)))

    def imagem(self, valor):
        historia = getattr(self.mapa, 'historia', False)  # tarefa 115d: o "83.000" grande e creme do Isso Virou História
        casas, tam = int(self.s.get('casas', 0)), self.s.get('tam', 118 if historia else 76)
        txt = f"{self.s.get('prefixo', '')}{numero_em_portugues(valor, casas)}{self.s.get('sufixo', '')}"
        cor = self.s.get('cor', '#fdf5d0' if historia else '#ffffff')
        chave = ('contador', txt, self.s.get('legenda'), tam, cor)
        if chave not in _cache:
            numero = texto_moderno(txt, fonte('legenda', tam), hexcor(cor)[:3], 3)
            if not self.s.get('legenda'):
                _cache[chave] = numero
            else:
                leg = texto_moderno(self.s['legenda'], fonte('texto', tam * 0.42),
                                    BRANCO_DA_HISTORIA if historia else (235, 235, 235), 2)
                im = Image.new('RGBA', (max(numero.width, leg.width), int(numero.height + leg.height - S(30))), (0, 0, 0, 0))
                im.alpha_composite(numero, ((im.width - numero.width) // 2, 0))
                im.alpha_composite(leg, ((im.width - leg.width) // 2, int(numero.height - S(30))))
                _cache[chave] = im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        if a <= 0:
            return
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(760))))
        batida = 0.08 * math.sin(math.pi * clamp((t - self.t0 - self.dur) / 0.25))
        colar(q, self.imagem(self.valor_em(t)), x, y, (0.6 + 0.4 * k) * (1 + batida), a)

# Tarefa 115d, o modo história: a linha do tempo do Isso Virou História, medida nos quadros deles (15/11): o ano grande
# na EB Garamond creme (o meio em 248 px, 75 px de altura), a régua fina em 350 px (um traço a cada 9 px, o médio a cada
# 45 e o grande a cada 90, sumindo nas pontas), o marcador dourado no meio e o nome do momento em maiúsculas espaçadas
# (o meio em 405 px).
CREME_DO_ANO, CREME_DO_NOME = (253, 248, 222), (253, 252, 236)

def texto_espacado(txt, f, cor, espaco_letra=0.0):
    """Tarefa 115d: o texto numa linha, com as letras espaçadas (a fração da letra) e a sombra escura suave. Devolve
    (imagem, quanto o meio das letras fica abaixo do meio da imagem), para pôr as letras no lugar medido."""
    k = ('espacado', txt, id(f), tuple(cor), espaco_letra)
    if k not in _cache:
        trk = f.size * espaco_letra
        larg = sum(f.getlength(ch) for ch in txt) + trk * max(0, len(txt) - 1)
        sobe, desce = f.getmetrics()
        m = int(S(16))
        w, h = int(larg + 2 * m), int(sobe + desce + 2 * m)
        letras, sombra = Image.new('L', (w, h), 0), Image.new('L', (w, h), 0)
        dl, ds = ImageDraw.Draw(letras), ImageDraw.Draw(sombra)
        x = m
        for ch in txt:
            dl.text((x, m), ch, font=f, fill=255)
            ds.text((x + S(2), m + S(4)), ch, font=f, fill=190)
            x += f.getlength(ch) + trk
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(5))))
        im.paste(tuple(cor) + (255,), (0, 0), letras)
        caixa = letras.getbbox() or (0, 0, w, h)
        _cache[k] = (im, (caixa[1] + caixa[3]) / 2 - h / 2)
    return _cache[k]

# Tarefa 116d (15/11, a escolha do Wedson: "talvez uma ampulheta ali com um ano na frente"): a ampulheta de época, desenhada
# aqui (madeira, vidro e areia dourada), no lugar da régua do Isso Virou História.
MADEIRA, MADEIRA_CLARA, MADEIRA_ESCURA = (122, 80, 42), (170, 118, 64), (72, 46, 24)
AREIA_DA_AMPULHETA, VIDRO_DA_AMPULHETA = (226, 184, 96), (225, 232, 236)

def ampulheta(alto, nivel):
    """A ampulheta (RGBA, com a sombra) de "alto" px; "nivel" vai de 0 (a areia toda em cima) a 1 (toda embaixo)."""
    h = max(24, int(alto)); nivel = round(clamp(nivel), 2)
    k = ('ampulheta', h, nivel)
    if k in _cache:
        return _cache[k]
    w = int(h * 0.6); mg = max(4, int(h * 0.1))
    largura, altura = w + 2 * mg, h + 2 * mg
    tampa = max(3, int(h * 0.085))
    topo, pe = mg + tampa, mg + h - tampa  # o vidro, entre as tampas
    meio, cx = (topo + pe) / 2, largura / 2
    alto_bojo, larg_max = meio - topo, w * 0.40

    def meia(f):  # a meia largura do bojo: f = 0 na tampa, 1 no gargalo
        return larg_max * (0.12 + 0.88 * math.cos(f * math.pi / 2) ** 0.7)

    n = 24
    cima = ([(cx - meia(i / n), topo + alto_bojo * i / n) for i in range(n + 1)]
            + [(cx + meia(i / n), topo + alto_bojo * i / n) for i in range(n, -1, -1)])
    baixo = [(x, 2 * meio - y) for x, y in cima]
    vidro = Image.new('L', (largura, altura), 0); dv = ImageDraw.Draw(vidro)
    dv.polygon(cima, fill=255); dv.polygon(baixo, fill=255)
    areia = Image.new('L', (largura, altura), 0); da = ImageDraw.Draw(areia)
    em_cima = (1 - nivel) ** 0.8 * alto_bojo * 0.85
    if em_cima > 0.5:
        da.rectangle((0, meio - em_cima, largura, meio), fill=255)
    em_baixo = nivel ** 0.8 * alto_bojo * 0.85
    if em_baixo > 0.5:  # o monte embaixo, com o topo em ponta
        da.polygon([(0, pe), (largura, pe), (largura, pe - em_baixo * 0.8), (cx, pe - em_baixo), (0, pe - em_baixo * 0.8)],
                   fill=255)
    areia = ImageChops.multiply(areia, vidro)
    if 0 < nivel < 1:  # o fio de areia caindo
        ImageDraw.Draw(areia).line((cx, meio, cx, pe - em_baixo), fill=255, width=max(1, int(h * 0.02)))
    im = Image.new('RGBA', (largura, altura), (0, 0, 0, 0))
    forma = vidro.copy(); df = ImageDraw.Draw(forma)
    df.rectangle((mg, mg, mg + w, mg + tampa), fill=255); df.rectangle((mg, pe, mg + w, mg + h), fill=255)
    im.paste((0, 0, 0, 255), (int(S(2)), int(S(4))), forma.filter(ImageFilter.GaussianBlur(max(2, h * 0.04))).point(lambda v: v * 140 // 255))
    im.paste(VIDRO_DA_AMPULHETA + (255,), (0, 0), vidro.point(lambda v: v * 45 // 255))
    im.paste(AREIA_DA_AMPULHETA + (255,), (0, 0), areia)
    d = ImageDraw.Draw(im)
    fio = max(1, int(h * 0.018))
    d.line(cima + cima[:1], fill=VIDRO_DA_AMPULHETA + (210,), width=fio)
    d.line(baixo + baixo[:1], fill=VIDRO_DA_AMPULHETA + (210,), width=fio)
    coluna = max(2, int(w * 0.07))
    for x in (mg + w * 0.05, mg + w * 0.95 - coluna):
        d.rectangle((x, topo, x + coluna, pe), fill=MADEIRA_ESCURA + (255,))
    for y0 in (mg, pe):
        d.rounded_rectangle((mg, y0, mg + w, y0 + tampa), radius=max(1, tampa // 3), fill=MADEIRA + (255,),
                            outline=MADEIRA_ESCURA + (255,), width=max(1, tampa // 6))
        d.line((mg + tampa * 0.5, y0 + tampa * 0.3, mg + w - tampa * 0.5, y0 + tampa * 0.3), fill=MADEIRA_CLARA + (255,),
               width=max(1, tampa // 5))
    _cache[k] = im
    return im

class Ano(Elemento):
    """Tarefa 115d, o modo história: o ano fixo no alto da tela, com o nome do momento embaixo ("1740", "O REI SOLDADO").
    Tarefa 116d: ao lado do ano, a ampulheta de época, que vira quando o ano entra e deixa a areia escorrer enquanto o
    momento dura. Cada ano é um elemento (`ano`, `nome`); o ano novo tira o anterior da tela na hora (um não aparece por
    cima do outro) e desce no lugar. O Video desenha o ano depois do borrão do movimento da câmera. Sem som."""
    Z = 9
    Y, Y_NOME = 245, 323       # o meio do ano e o do nome
    VIRA, ENTRA_ANO = 0.5, 0.35  # s: a ampulheta vira; o ano novo desce no lugar
    # 15/11 (o Chile refeito: "a ampulheta, ela tá muito grande [...] uns 30%"): 0,7 da primeira (1,05 da letra do ano)
    AMPULHETA = 1.05 * 0.7

    def preparar(self):
        self.entra = float(self.s.get('entrada', 0.25))
        self.sai = float(self.s.get('saida', 0.25))
        self.anos = [self]  # o Video põe aqui todos os anos do vídeo

    def substituido(self, t):
        return any(o is not self and self.t0 < o.t0 <= t for o in self.anos)

    def desenhar(self, t, q, d, cx, cam):
        a = min(self.k_in(t), self.k_out(t))
        if a <= 0.01 or t < self.t0 or self.substituido(t):
            return
        idade, tam = t - self.t0, self.s.get('tam', 110)
        ano, d_ano = texto_espacado(str(self.s['ano']), fonte('ano', tam), CREME_DO_ANO)
        larg_ano = ano.width - 2 * int(S(16))  # sem a margem do texto
        vira = clamp(idade / self.VIRA)
        nivel = 1.0 if vira < 1 else clamp((idade - self.VIRA) / max(0.5, self.t1 - self.t0 - self.VIRA))
        amp = ampulheta(S(tam * self.AMPULHETA), nivel)
        if vira < 1:  # vira de cabeça para baixo no lugar, como uma carta (a largura não muda): a areia passa para cima
            e = ease_in_out(vira)
            amp = amp if e < 0.5 else amp.transpose(Image.FLIP_TOP_BOTTOM)
            amp = amp.resize((amp.width, max(1, int(amp.height * abs(math.cos(math.pi * e))))), Image.BILINEAR)
        largura_amp = ampulheta(S(tam * self.AMPULHETA), 0.0).width
        espaco = S(10)
        x0 = S(MEIO_X) - (largura_amp + espaco + larg_ano) / 2
        y = S(self.Y)
        colar(q, amp, x0 + largura_amp / 2, y, 1.0, a, registrar=False)
        k = ease_out(clamp(idade / self.ENTRA_ANO))
        colar(q, ano, x0 + largura_amp + espaco + larg_ano / 2, y - d_ano - S(18) * (1 - k), 1.0, a * k)
        if self.s.get('nome'):
            nome, d_nome = texto_espacado(str(self.s['nome']).upper(), fonte('texto', 36), CREME_DO_NOME, 0.15)
            colar(q, nome, S(MEIO_X), S(self.Y_NOME) - d_nome, 1.0, a * k)

class Documento(Elemento):
    """Tarefa 115f, o modo história: o documento de época do Isso Virou História (a "LEI Nº 46"): a folha de papel
    envelhecido, um pouco torta ("giro", padrão -2 graus), dobrada no meio, com o "cabecalho" em maiúsculas espaçadas, o
    "titulo" serifado, o "subtitulo", a "data", o "artigo", as linhas do texto e as assinaturas ("assinaturas", padrão 4).
    "larg" em px da tela (padrão 390). Entra subindo um pouco, com o som do papel."""
    Z = 8
    TINTA = (40, 34, 28)

    def preparar(self):
        self.entra = float(self.s.get('entrada', 0.35))
        padrao = 'papel' if getattr(self.mapa, 'historia', False) else 'faixa'  # tarefa 115i: o barulho do papel
        if self.s.get('som', padrao):
            self.sfx.append((self.t0, self.s.get('som', padrao), self.s.get('volume', 0.5)))

    def imagem(self):
        k = ('documento', json.dumps(self.s, sort_keys=True, default=str), ESCALA)
        if k in _cache:
            return _cache[k]
        wb = float(self.s.get('larg', 390)); w = int(S(wb)); h = int(w * 1.3)
        rnd = np.random.default_rng(zlib.crc32(str(self.s.get('titulo', '')).encode()))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        borda = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (w * 0.12)
        papel = np.array([233, 224, 198], np.float32) - 34 * (1 - np.clip(borda, 0, 1)[..., None]) ** 2
        papel += rnd.normal(0, 4.0, (h, w, 1)).astype(np.float32)
        dobra = int(h * 0.45)  # a dobra no meio: a sombra e o brilho
        papel[dobra - 1:dobra + 1] -= 22; papel[dobra + 1:dobra + 4] += 10
        folha = Image.fromarray(np.clip(papel, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
        d = ImageDraw.Draw(folha)
        tinta = self.TINTA + (255,)
        y = h * 0.075
        if self.s.get('cabecalho'):
            f = fonte('texto', wb * 0.046)
            txt = str(self.s['cabecalho']).upper()
            trk = f.size * 0.08
            lw = sum(f.getlength(c) for c in txt) + trk * (len(txt) - 1)
            x = w / 2 - lw / 2
            for c in txt:
                d.text((x, y), c, font=f, fill=tinta, anchor='lm'); x += f.getlength(c) + trk
            y += S(wb * 0.05)
            for dy in (0, S(wb * 0.012)):
                d.line((w * 0.08, y + dy, w * 0.92, y + dy), fill=tinta, width=max(1, round(S(wb * 0.006))))
            y += S(wb * 0.06)
        titulo, tam = str(self.s.get('titulo', '')).upper(), wb * 0.12
        largura = fonte('ano', tam).getlength(titulo)
        if largura > w * 0.84:  # o título comprido encolhe para caber na folha, com margem
            tam *= w * 0.84 / largura
        d.text((w / 2, y + S(wb * 0.05)), titulo, font=fonte('ano', tam), fill=tinta, anchor='mm')
        y += S(wb * 0.12)
        if self.s.get('subtitulo'):
            d.text((w / 2, y + S(wb * 0.025)), str(self.s['subtitulo']), font=fonte('texto', wb * 0.05), fill=tinta, anchor='mm')
            y += S(wb * 0.065)
        if self.s.get('data'):
            d.text((w / 2, y + S(wb * 0.018)), str(self.s['data']), font=fonte('leve', wb * 0.036), fill=tinta, anchor='mm')
            y += S(wb * 0.05)
        d.line((w * 0.38, y, w * 0.62, y), fill=tinta, width=max(1, round(S(1.5))))
        y += S(wb * 0.045)
        d.text((w / 2, y), str(self.s.get('artigo', 'Artigo I')), font=fonte('leve', wb * 0.033), fill=tinta, anchor='mm')
        y += S(wb * 0.05)
        cinza = (92, 86, 76, 230)
        fim_do_texto = h * 0.78
        while y < fim_do_texto:  # as linhas do texto, em dois parágrafos
            for i in range(int(rnd.integers(3, 5))):
                if y >= fim_do_texto:
                    break
                x0 = w * (0.18 if i == 0 else 0.1)
                x1 = w * (0.9 if i < 3 else rnd.uniform(0.45, 0.8))
                d.line((x0, y, x1, y), fill=cinza, width=max(1, round(S(wb * 0.009))))
                y += S(wb * 0.04)
            y += S(wb * 0.05)
        n = int(self.s.get('assinaturas', 4))  # as assinaturas: rabiscos com um traço embaixo
        for i in range(n):
            cxs = w * (i + 0.5) / n; cy = h * 0.9; larg = w / n * 0.62
            pts = [(cxs - larg / 2 + larg * j / 24, cy + S(wb * 0.03) * math.sin(j * rnd.uniform(0.9, 1.6) + rnd.uniform(0, 3))
                    * rnd.uniform(0.3, 1.0)) for j in range(25)]
            d.line(pts, fill=self.TINTA + (220,), width=max(1, round(S(wb * 0.006))), joint='curve')
            d.line((cxs - larg / 2, cy + S(wb * 0.045), cxs + larg / 2, cy + S(wb * 0.045)), fill=self.TINTA + (200,),
                   width=max(1, round(S(1))))
        folha = folha.rotate(float(self.s.get('giro', -2.0)), resample=Image.BICUBIC, expand=True)
        mg = int(S(18))
        im = Image.new('RGBA', (folha.width + 2 * mg, folha.height + 2 * mg), (0, 0, 0, 0))
        sombra = Image.new('L', im.size, 0); sombra.paste(folha.getchannel('A').point(lambda v: v * 150 // 255), (mg, mg))
        im.paste((0, 0, 0, 255), (int(S(5)), int(S(10))), sombra.filter(ImageFilter.GaussianBlur(S(8))))
        im.alpha_composite(folha, (mg, mg))
        _cache[k] = im
        return im

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0.01 or t < self.t0:
            return
        k = self.k_in(t)
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(800))))
        colar(q, self.imagem(), x, y + S(40) * (1 - ease_out(k)), 1.0, a * clamp(k * 1.5))

class Selo(Elemento):
    """A bandeira redonda com aro branco e sombra (o selo do Short de referência), presa no país (no meio dele, ou em
    "pos"), que entra pulando; com "nome", o nome embaixo."""
    Z = 7
    def preparar(self):
        self.centro = None
        if 'pos' not in self.s:
            aneis = aneis_de(self.s.get('pais'))
            self.centro = centro_do_lugar(aneis) if aneis else None
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))

    def imagem(self):
        tam = int(S(self.s.get('tam', 104)))
        nome = self.s.get('nome')
        nome = self.s.get('pais') if nome is True else nome
        chave = ('selo', self.s.get('pais'), tam, nome)
        if chave not in _cache:
            b = bandeira_de(self.s.get('pais'))
            if b is None:
                _cache[chave] = None
                return None
            lado = min(b.size)
            b = b.crop(((b.width - lado) // 2, (b.height - lado) // 2, (b.width + lado) // 2, (b.height + lado) // 2))
            b = b.resize((tam, tam), Image.LANCZOS)
            redondo = Image.new('L', (tam * 4, tam * 4), 0)
            ImageDraw.Draw(redondo).ellipse((0, 0, tam * 4 - 1, tam * 4 - 1), fill=255)
            redondo = redondo.resize((tam, tam), Image.LANCZOS)
            aro, m = max(3, tam // 15), int(S(10))
            lado_total = tam + 2 * aro
            im = Image.new('RGBA', (lado_total + 2 * m, lado_total + 2 * m), (0, 0, 0, 0))
            sombra = Image.new('L', im.size, 0)
            ImageDraw.Draw(sombra).ellipse((m, m + S(4), m + lado_total, m + lado_total + S(4)), fill=150)
            im.paste((0, 0, 0, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(S(6))))
            ImageDraw.Draw(im).ellipse((m, m, m + lado_total, m + lado_total), fill=(255, 255, 255, 255))
            im.paste(b, (m + aro, m + aro), redondo)
            if nome:
                txt = texto_moderno(str(nome), fonte('legenda', self.s.get('tam', 104) * 0.38), (255, 255, 255), 2)
                junto = Image.new('RGBA', (max(im.width, txt.width), int(im.height + txt.height - S(22))), (0, 0, 0, 0))
                junto.alpha_composite(im, ((junto.width - im.width) // 2, 0))
                junto.alpha_composite(txt, ((junto.width - txt.width) // 2, int(im.height - S(22))))
                im = junto
            _cache[chave] = im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        im = self.imagem()
        if a <= 0 or im is None or (self.centro is None and 'pos' not in self.s):
            return
        x, y = self.pos(cx) if 'pos' in self.s else self.mapa.para_tela(cx, *self.centro)
        if self.s.get('nome'):  # a bandeira (e não o meio da imagem com o nome) fica no ponto
            y += (im.height - (int(S(self.s.get('tam', 104))) + 2 * max(3, int(S(self.s.get('tam', 104))) // 15) + 2 * int(S(10)))) / 2
        colar(q, im, x, y, 0.4 + 0.6 * k, a)

def _area_do_anel(anel):
    return abs(sum(xa * yb - xb * ya for (xa, ya), (xb, yb) in zip(anel, anel[1:] + anel[:1]))) / 2

def _maiores_aneis(aneis, quantos=4, fracao=0.05, pontos=700):
    """Os anéis grandes de um lugar (as ilhas pequenas não), com no máximo "pontos" pontos cada (o desenho é por quadro)."""
    if not aneis:
        return []
    grandes = sorted(aneis, key=_area_do_anel, reverse=True)
    maior = _area_do_anel(grandes[0])
    saida = []
    for anel in grandes[:quantos]:
        if _area_do_anel(anel) < maior * fracao:
            break
        passo = max(1, len(anel) // pontos)
        saida.append(list(anel[::passo]) + [anel[0]])
    return saida

class Contorno(Elemento):
    """O contorno que se desenha em volta do país ou do estado (o "comece pelo mapa"), em dourado e com brilho, preso no
    mapa. "dur" é o tempo de desenhar; depois ele fica até sair."""
    Z = 4
    def preparar(self):
        self.dur = clamp(float(self.s.get('dur', 1.0)), 0.3, 4.0)
        self.aneis = [a for pais, estado in lugares_para_pintar(self.s) for a in _maiores_aneis(aneis_de(pais, estado))]

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        prog = ease_in_out(clamp((t - self.t0) / self.dur))
        if a <= 0 or prog <= 0 or not self.aneis:
            return
        larg = max(2, int(S(self.s.get('largura', 6))))
        cor = hexcor(self.s.get('cor', OURO), int(255 * a))
        linhas = []
        for anel in self.aneis:
            pts = [self.mapa.para_tela(cx, lon, lat) for lon, lat in anel]
            linhas.append(recortar(pts, prog) if prog < 1 else pts)
        todos = [p for ln in linhas for p in ln]
        if len(todos) < 2:
            return
        camada, (x0, y0) = _camada_local(q, todos, S(30))
        if camada is None:
            return
        dl = ImageDraw.Draw(camada)
        for ln in linhas:
            if len(ln) > 1:
                dl.line([(x - x0, y - y0) for x, y in ln], fill=cor, width=larg, joint='curve')
        q.alpha_composite(camada.filter(ImageFilter.GaussianBlur(S(7))), (x0, y0))
        q.alpha_composite(camada, (x0, y0))

class Carimbo(Elemento):
    """O carimbo que bate e treme ("DIA DO MAR" e "23 DE MARÇO"), com o boom: entra grande e cai no lugar em 0,18 s."""
    Z = 9
    BATE, TREME = 0.18, 0.3
    def preparar(self):
        self.entra = self.BATE
        if self.s.get('som', 'impacto'):
            self.sfx.append((self.t0, self.s.get('som', 'impacto'), self.s.get('volume', 0.6)))

    def escala_em(self, t):
        return 1.0 + 0.8 * (1 - ease_out(clamp((t - self.t0) / self.BATE)))

    def tremor_em(self, t):
        depois = t - self.t0 - self.BATE
        if depois < 0 or depois >= self.TREME:
            return 0.0
        return S(6) * math.sin(depois * 90) * (1 - depois / self.TREME)

    def imagem(self):
        cor = self.s.get('cor', '#e6322d')
        chave = ('carimbo', self.s['texto'], self.s.get('complemento'), cor, self.s.get('tam', 92), self.s.get('inclinar', 8))
        if chave not in _cache:
            rgb = hexcor(cor)[:3]
            tam = self.s.get('tam', 92)
            l1 = texto_moderno(self.s['texto'], fonte('legenda', tam), rgb, 0)
            l2 = texto_moderno(self.s['complemento'], fonte('legenda', tam * 0.44), rgb, 0) if self.s.get('complemento') else None
            alto = l1.height + (l2.height - S(12) if l2 else 0)
            im = Image.new('RGBA', (int(max(l1.width, l2.width if l2 else 0) + S(50)), int(alto + S(24))), (0, 0, 0, 0))
            ImageDraw.Draw(im).rounded_rectangle((S(8), S(8), im.width - S(8), im.height - S(8)), radius=int(S(14)),
                                                 outline=rgb + (255,), width=max(3, int(S(9))))
            im.alpha_composite(l1, ((im.width - l1.width) // 2, int(S(4))))
            if l2:
                im.alpha_composite(l2, ((im.width - l2.width) // 2, int(S(4) + l1.height - S(12))))
            ang = float(self.s.get('inclinar', 8))
            _cache[chave] = im.rotate(ang, resample=Image.BICUBIC, expand=True) if ang else im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t) * clamp((t - self.t0) / self.BATE * 1.5)
        if a <= 0:
            return
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(520))))
        colar(q, self.imagem(), x + self.tremor_em(t), y, self.escala_em(t), a)

class Miniatura(Elemento):
    """O estado ou o país em miniatura para comparar o tamanho ("≈ Pernambuco + Alagoas"): a régua brasileira do Short
    de referência, pintada de amarelo com a borda branca, e o texto embaixo."""
    Z = 7
    def preparar(self):
        if self.s.get('som', 'pop'):
            self.sfx.append((self.t0, self.s.get('som', 'pop'), self.s.get('volume', 0.45)))

    def imagem(self):
        chave = ('miniatura', repr(lugares_para_pintar(self.s)), self.s.get('texto'), self.s.get('cor', AMARELO_DA_MINIATURA),
                 self.s.get('largura', 220))
        if chave not in _cache:
            aneis = [a for pais, estado in lugares_para_pintar(self.s) for a in _maiores_aneis(aneis_de(pais, estado), 6, 0.01)]
            if not aneis:
                _cache[chave] = None
                return None
            lat_meio = sum(lat for a in aneis for _lon, lat in a) / sum(len(a) for a in aneis)
            k = math.cos(math.radians(lat_meio))
            xs = [lon * k for a in aneis for lon, _ in a]; ys = [lat for a in aneis for _, lat in a]
            larg = S(self.s.get('largura', 220))
            esc = min(larg / max(1e-6, max(xs) - min(xs)), larg / max(1e-6, max(ys) - min(ys)))
            m = int(S(14))
            w, h = int((max(xs) - min(xs)) * esc) + 2 * m, int((max(ys) - min(ys)) * esc) + 2 * m
            forma = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            dm = ImageDraw.Draw(forma)
            cor = hexcor(self.s.get('cor', AMARELO_DA_MINIATURA), 240)
            for a in aneis:
                dm.polygon([(m + (lon * k - min(xs)) * esc, m + (max(ys) - lat) * esc) for lon, lat in a], fill=cor,
                           outline=(255, 255, 255, 255), width=max(2, int(S(3))))
            sombra = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            sombra.paste((0, 0, 0, 150), (0, int(S(4))), forma.getchannel('A'))
            im = sombra.filter(ImageFilter.GaussianBlur(S(5)))
            im.alpha_composite(forma)
            if self.s.get('texto'):
                txt = texto_moderno(self.s['texto'], fonte('texto', self.s.get('tam', 34)),
                                    hexcor(self.s.get('cor', AMARELO_DA_MINIATURA))[:3], 2)
                junto = Image.new('RGBA', (max(im.width, txt.width), int(im.height + txt.height - S(10))), (0, 0, 0, 0))
                junto.alpha_composite(im, ((junto.width - im.width) // 2, 0))
                junto.alpha_composite(txt, ((junto.width - txt.width) // 2, int(im.height - S(10))))
                im = junto
            _cache[chave] = im
        return _cache[chave]

    def desenhar(self, t, q, d, cx, cam):
        k = ease_back(self.k_in(t)); a = self.k_out(t) * clamp(self.k_in(t) * 3)
        im = self.imagem()
        if a <= 0 or im is None:
            return
        x, y = self.pos(cx) if 'pos' in self.s else (S(MEIO_X), S(self.s.get('y', Y(1000))))
        colar(q, im, x, y, 0.5 + 0.5 * k, a)

class Anel(Elemento):
    """O anel que pulsa em volta de um ponto do mapa (o lago, a cidade): ondas que crescem e somem, sem som. Tarefa
    115f: com "foco", o círculo de destaque do Isso Virou História: o aro claro parado em volta do lugar ("raio", padrão
    120 px), fechando ao entrar, e o mapa em volta mais escuro."""
    Z = 3
    def preparar(self):
        if self.s.get('foco'):
            self.entra = float(self.s.get('entrada', 0.5))
            if 'z' not in self.s:
                self.camada_z = 4.5  # por cima do país pintado (o escuro cobre o mapa todo em volta)

    def desenhar_foco(self, t, q, cx, a):
        x, y = self.pos(cx)
        k = ease_out(self.k_in(t))
        r = S(self.s.get('raio', 120)) * (1.6 - 0.6 * k)
        chave = ('foco', q.size, round(x), round(y), round(r))
        if getattr(self, '_foco', (None,))[0] != chave:  # a câmera parada reaproveita o escuro do quadro anterior
            m = Image.new('L', q.size, int(255 * float(self.s.get('escuro', 0.45))))
            ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=0)
            self._foco = (chave, m.filter(ImageFilter.GaussianBlur(S(10))))
        escuro = Image.new('RGBA', q.size, (8, 8, 16, 0))
        escuro.putalpha(self._foco[1].point(lambda v, f=a * k: int(v * f)))
        q.alpha_composite(escuro)
        camada, (x0, y0) = _camada_local(q, [(x - r, y - r), (x + r, y + r)], S(16))
        if camada is None:
            return
        dl = ImageDraw.Draw(camada)
        cor = hexcor(self.s.get('cor', '#f6f1e2'))[:3]
        dl.ellipse((x - x0 - r, y - y0 - r, x - x0 + r, y - y0 + r), outline=cor + (int(255 * a * k),), width=max(2, int(S(4))))
        q.alpha_composite(camada, (x0, y0))

    def desenhar(self, t, q, d, cx, cam):
        a = self.k_out(t)
        if a <= 0 or t < self.t0:
            return
        if self.s.get('foco'):  # tarefa 115f
            return self.desenhar_foco(t, q, cx, a)
        periodo, ondas = float(self.s.get('periodo', 1.1)), int(self.s.get('ondas', 2))
        r0, r1 = S(self.s.get('raio', 60)), S(self.s.get('raio', 60) + self.s.get('cresce', 260))
        x, y = self.pos(cx)
        camada, (x0, y0) = _camada_local(q, [(x - r1, y - r1), (x + r1, y + r1)], S(8))
        if camada is None:
            return
        dl = ImageDraw.Draw(camada)
        cor = hexcor(self.s.get('cor', '#ffffff'))[:3]
        for j in range(ondas):
            atraso = j * periodo / ondas
            if t < self.t0 + atraso:
                continue
            s = ((t - self.t0 - atraso) % periodo) / periodo
            r = r0 + (r1 - r0) * s
            dl.ellipse((x - x0 - r, y - y0 - r, x - x0 + r, y - y0 + r), outline=cor + (int(210 * (1 - s) * a),),
                       width=max(2, int(S(5))))
        q.alpha_composite(camada, (x0, y0))

TIPOS = {'titulo': Titulo, 'faixa': Faixa, 'rotulo': Rotulo, 'icone': Icone, 'seta': Seta, 'regua': Regua,
         'cartao': Cartao, 'grafico': Grafico, 'medalhao': Medalhao, 'pergaminho': Pergaminho, 'barras': Barras,
         'escurecer': Escurecer, 'frota': Frota, 'zonas': Zonas, 'territorio': Territorio, 'curtir': Curtir,
         'area': Area, 'linha': Traco, 'lupa': Lupa, 'corte': Corte, 'foto': Foto, 'impacto': Impacto,  # tarefa 48
         'destaque': Destaque,  # tarefa 53
         'esquema': Esquema,  # tarefa 56
         'pintar': Pintar,  # tarefa 59
         'etiqueta': Etiqueta,  # tarefa 60
         'figurinha': Figurinha, 'retrato': Retrato,  # tarefa 61
         'contador': Contador, 'selo': Selo, 'contorno': Contorno, 'carimbo': Carimbo, 'miniatura': Miniatura,
         'anel': Anel,  # tarefa 89, só no Atlas 2.0
         'ano': Ano,  # tarefa 115d, o modo história
         'documento': Documento}  # tarefa 115f, o modo história

# ----------------------------------------------------------------- globo (tarefa 38)
try:  # tarefa 92: o OpenCV do painel acelera o globo do Atlas 2.0 (sem ele, o numpy faz a mesma conta)
    import cv2
except ImportError:
    cv2 = None
try:  # o numpy vem com o OpenCV do painel; sem ele, a viagem acontece no mapa plano, como antes
    import numpy as np
except ImportError:
    np = None

# tarefa 88, as pausas do Atlas 2.0
SEGURA_S = 0.6             # s: a informação que acabou de entrar fica na tela parada pelo menos isso antes de a câmera sair
FOLGA_S = 0.12             # s: a câmera para um pouco antes de a informação seguinte entrar
ADIANTA_S = 1.6            # s: a viagem sai no máximo isso antes da cena
VIAGEM_MINIMA_S = 0.7      # s: a viagem no mapa encurtada para caber antes da informação (a de perto)
# tarefa 122 (21/11, o vídeo 20 do Lupa no Mapa: a Groenlândia passava voando em 1,5 s, e as viagens de 26° a 40°, em 0,7 s,
# coladas no mapa): o globo encurtado fica com pelo menos 2 s, e a viagem no mapa com um mínimo que cresce com a distância
GLOBO_MINIMO_S = 2.0       # s: a viagem pelo globo encurtada
VIAGEM_LONGA_ATE_S = 2.0   # s: o mínimo da viagem no mapa, na mais longa
VIAGEM_LONGA_GRAUS = 15.0  # graus: daí para cima, a revisão acusa a viagem que ainda anda quando o mapa entra

# 21/11, o vídeo 20 refeito (o Wedson: "o efeito de transição tá demais, reduza ele pra 50%"; "se a viagem for longa pode
# ir mais zoom"): no Atlas 2.0, o voo afasta o bastante para a origem e o destino caberem juntos na tela, com folga, e a
# Terra inteira fica para o globo. FOLGA_DO_VOO: a tela tem esse tanto do caminho (2,2: os dois lugares a menos da metade
# do caminho até a borda); AFASTA_DE_PERTO: o afastamento de quem já cabe na tela (o zoom 0,95 vai a 0,68)
FOLGA_DO_VOO = 2.2
AFASTA_DE_PERTO = 0.4
# o que entra com a câmera andando, porque fica na tela e não no mapa (o resto espera a câmera chegar)
PRESOS_NA_TELA = ('ano', 'titulo', 'faixa', 'carimbo', 'contador', 'curtir', 'escurecer', 'impacto')

def minimo_da_viagem(dist):
    """Tarefa 122: o mínimo da viagem no mapa encurtada, pela distância em graus (a perto, 0,7 s; a de 30°, 1,7 s)."""
    return clamp(0.5 + dist / 25.0, VIAGEM_MINIMA_S, VIAGEM_LONGA_ATE_S)

def distancia_no_mapa(ini, alvo):
    """A distância da viagem no mapa, em graus (a longitude encolhida pela latitude do meio), a mesma da viagem do Atlas."""
    return math.hypot((alvo[0] - ini[0]) * math.cos(math.radians((alvo[1] + ini[1]) / 2)), alvo[1] - ini[1])

GLOBO_RAIO = 430           # px numa tela de 1080: a Terra inteira, com folga
GLOBO_DUR = 3.2            # s: a duração padrão da viagem pelo globo
GLOBO_LONGE = 40.0         # graus: de lugar a lugar mais perto que isso, o globo não afasta até a Terra inteira
FUNDO_DO_GLOBO = (24, 18, 14)
HALO = (230, 214, 170)
_TEXTURAS = {}
FUNDO_DO_ESPACO = (4, 7, 16)        # tarefa 53: o globo do tema satélite fica no espaço, com estrelas
ATMOSFERA = (90, 150, 255)

def textura_do_mundo(tema='pergaminho'):
    """O mundo no estilo do mapa (assets/mundo.jpg, do Natural Earth, domínio público; ver scripts/gerar_mundo.py) ou,
    no tema satélite, como a NASA fotografou (assets/satelite/globo.jpg; ver scripts/gerar_satelite.py)."""
    tema = 'satelite' if tema in SATELITES else 'pergaminho'  # o atlas usa a mesma textura (uma cópia só na memória)
    if tema not in _TEXTURAS:
        arquivo = os.path.join(SATELITE, 'globo.jpg') if tema == 'satelite' else os.path.join(ASSETS, 'mundo.jpg')
        _TEXTURAS[tema] = np.asarray(Image.open(arquivo).convert('RGB'), dtype=np.float32)
    return _TEXTURAS[tema]

# Tarefa 115b: os tons do Isso Virou História, medidos nos quadros deles (o mar no meio da tela: 21, 16, 60 no fundo,
# 27, 21, 69 na maior parte e 47, 46, 126 no raso; o nosso, no Mar do Norte, em 28, 70, 128; a terra deles um pouco mais
# escura que a nossa). O mar vai pela luz do satélite (do fundo ao raso) para a cor deles.
LUZ_DO_MAR = np.array([10.0, 40.0, 62.0, 90.0], np.float32)
COR_DO_MAR = np.array([[17, 12, 50], [25, 19, 65], [31, 25, 80], [50, 50, 130]], np.float32)
TERRA_DA_HISTORIA = 0.82

def tons_da_historia(rgb):
    """O satélite (uint8, altura x largura x 3) nas cores do modo história: o mar azul-marinho, puxado para o violeta,
    com a profundidade de antes (o raso mais claro, o fundo mais escuro), e a terra um pouco mais escura. Mar é o pixel
    em que o azul passa do verde e do vermelho; a neve, as nuvens e o deserto ficam como terra. Feito uma vez, na
    textura (nada a mais por quadro), em faixas (a textura do mundo inteiro é grande)."""
    out = np.empty_like(rgb)
    for i in range(0, rgb.shape[0], 512):
        a = rgb[i:i + 512].astype(np.float32)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        mar = np.clip((b - np.maximum(r, g) - 6.0) / 24.0, 0.0, 1.0)[..., None]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        agua = np.stack([np.interp(lum, LUZ_DO_MAR, COR_DO_MAR[:, c]) for c in range(3)], axis=-1)
        out[i:i + 512] = np.clip(a * TERRA_DA_HISTORIA * (1.0 - mar) + agua * mar, 0, 255).astype(np.uint8)
    return out

def textura_da_historia():
    """Tarefa 115b: o globo do satélite nos tons do modo história (lido em uint8, sem a cópia em float da outra)."""
    if 'historia' not in _TEXTURAS:
        im = np.asarray(Image.open(os.path.join(SATELITE, 'globo.jpg')).convert('RGB'), dtype=np.uint8)
        _TEXTURAS['historia'] = tons_da_historia(im)
    return _TEXTURAS['historia']

def lonlat_xyz(lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))

def entre_lugares(a, b, k):
    """O ponto a uma fração k do caminho mais curto pela esfera (de a para b, em [lon, lat])."""
    pa, pb = lonlat_xyz(*a[:2]), lonlat_xyz(*b[:2])
    dot = clamp(sum(x * y for x, y in zip(pa, pb)), -1.0, 1.0)
    om = math.acos(dot)
    if om < 1e-6:
        return b[0], b[1]
    s = math.sin(om)
    p = [math.sin((1 - k) * om) / s * x + math.sin(k * om) / s * y for x, y in zip(pa, pb)]
    return math.degrees(math.atan2(p[1], p[0])), math.degrees(math.asin(clamp(p[2], -1.0, 1.0)))

def distancia_graus(a, b):
    pa, pb = lonlat_xyz(*a[:2]), lonlat_xyz(*b[:2])
    return math.degrees(math.acos(clamp(sum(x * y for x, y in zip(pa, pb)), -1.0, 1.0)))

def log_lerp(a, b, k):
    return math.exp(lerp(math.log(a), math.log(b), k))

def desenhar_globo(lon0, lat0, R, cxs, cys, tema='pergaminho'):
    """A Terra em projeção ortográfica (como vista do espaço), centrada em lon0/lat0, com raio R e centro (cxs, cys) na
    tela. Luz suave de cima à esquerda e a borda escurecendo, sem exagero. Devolve uma imagem RGBA do tamanho da tela."""
    tex = textura_do_mundo(tema); Ht, Wt = tex.shape[:2]
    saida = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x0, x1 = max(0, int(cxs - R) - 1), min(W, int(cxs + R) + 2)
    y0, y1 = max(0, int(cys - R) - 1), min(H, int(cys + R) + 2)
    if x1 <= x0 or y1 <= y0:
        return saida
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    x = (xs + 0.5 - cxs) / R; y = (cys - ys - 0.5) / R
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    sf, cf = math.sin(math.radians(lat0)), math.cos(math.radians(lat0))
    lat = np.degrees(np.arcsin(np.clip(z * sf + y * cf, -1.0, 1.0)))
    lon = lon0 + np.degrees(np.arctan2(x, z * cf - y * sf))
    u = ((lon + 180.0) % 360.0) / 360.0 * Wt - 0.5
    v = np.clip((90.0 - lat) / 180.0 * Ht - 0.5, 0, Ht - 1.001)
    u0 = np.floor(u).astype(np.int32); v0 = np.floor(v).astype(np.int32)
    fu = (u - u0)[..., None]; fv = (v - v0)[..., None]
    u0 %= Wt; u1 = (u0 + 1) % Wt; v1 = np.minimum(v0 + 1, Ht - 1)
    cor = (tex[v0, u0] * (1 - fu) * (1 - fv) + tex[v0, u1] * fu * (1 - fv) +
           tex[v1, u0] * (1 - fu) * fv + tex[v1, u1] * fu * fv)
    luz = 0.80 + 0.20 * z + 0.08 * np.clip(-0.45 * x + 0.55 * y, -1, 1)  # a borda escurece; luz de cima à esquerda
    rgb = np.clip(cor * luz[..., None], 0, 255)
    alfa = np.clip((1.0 - np.sqrt(r2)) * R, 0.0, 1.0) * 255.0  # a borda lisa
    rgba = np.dstack([rgb, alfa]).astype(np.uint8)
    saida.paste(Image.fromarray(rgba, 'RGBA'), (x0, y0))
    return saida

# ----------------------------------------------------------------- composição
class Video:
    def __init__(self, proj, linha):
        usar_formato(proj)  # tarefa 98: a tela em pé ou deitada, antes do mapa (que mede a área visível por ela)
        self.proj = proj; self.L = linha
        self.tema = proj.get('tema') or 'pergaminho'  # tarefa 53
        self.historia = bool(proj.get('historia')) and self.tema == 'atlas2'  # tarefa 115: o modo história
        usar_estilo(self.tema in ATLAS, self.historia)  # tarefa 62: os painéis modernos do Atlas (e do 2.0, tarefa 87)
        self.mapa = (MapaGlobo(proj) if self.tema == 'atlas2' else MapaSatelite(proj) if self.tema in SATELITES
                     else Mapa())
        self.mapa.tema = self.tema  # tarefa 60: o elemento no Atlas usa o texto do GeoGlobeTales
        self.mapa.historia = self.historia  # tarefa 115b: os tons do mapa e a tinta do Isso Virou História
        self.marca = marca_dagua.ler(linha.pasta)  # o @ do canal que o painel deixou na pasta (ou None)
        self._marca = None
        self.elems = []
        for c in proj['cenas']:
            for e in c.get('elementos', []):
                cls = TIPOS.get(e['tipo'])
                if not cls:
                    die(f'Tipo de elemento desconhecido: {e["tipo"]}')
                self.elems.append(cls(e, c['id'], linha, self.mapa))
        for n, cap in enumerate(proj.get('capitulos') or []):  # tarefa 99: o título de cada capítulo do vídeo longo
            self.elems.append(Capitulo(cap, n, linha, self.mapa))
        self.elems.sort(key=lambda e: e.camada_z)
        anos = [e for e in self.elems if isinstance(e, Ano)]  # tarefa 116d: o ano novo tira o anterior da tela
        for e in anos:
            e.anos = anos
        if proj.get('fim_limpo'):  # tarefa 99: o take que não é o último termina com o mapa limpo (a emenda não aparece)
            for e in self.elems:
                e.t1 = min(e.t1, max(e.t0 + 0.2, linha.total - 0.15 - e.sai))
        if proj.get('laco'):
            self.titulo_da_abertura_na_tela()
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
        # tarefa 88: no Atlas 2.0, a câmera chega e fica (sem o avanço lento), como no Short de referência
        self.empurrao = float(proj.get('empurrao_camera', 0.0 if self.tema == 'atlas2' else 0.035))
        # tarefa 115k: no modo história, a aproximação lenta da tomada (as cenas seguidas no mesmo lugar), como nos Shorts
        # do Isso Virou História; "aproximacao" no projeto (por segundo) muda, e 0 desliga
        self.aproximacao_por_s = float(proj.get('aproximacao', APROXIMACAO_DA_HISTORIA if self.historia else 0.0))
        # tarefa 93: no Atlas 2.0 o globo não tem borda, e a câmera vai até o zoom que o painel aceita (0,95), o mesmo do
        # globo da viagem; no mapa plano, abaixo de 1 apareceria a borda do mapa
        self.zoom_minimo = 0.95 if self.tema == 'atlas2' else 1.0
        # tarefa 122 (21/11, o vídeo 20 do Lupa no Mapa: "o globo não tá afastando, tá ficando muito colado"): o mínimo de
        # 0,95 cortava o afastamento no meio do voo, e quase toda câmera do modo história fica em 0,95. No Atlas 2.0 o mapa
        # é o globo, sem borda: no meio do voo a câmera afasta até no máximo a Terra inteira na tela (nas pontas, nada muda)
        self.zoom_da_terra = (GLOBO_RAIO * ESCALA / self.mapa.raio(1.0)) if self.tema == 'atlas2' else self.zoom_minimo
        # tarefa 99, o take do vídeo longo: a câmera em que o take anterior parou (o take começa nela e viaja até a cena 1)
        self.camera_inicial = tuple(float(x) for x in proj['camera_inicial']) if proj.get('camera_inicial') else None
        # tarefa 48: a luz de cada cena (sem "luz", a da cena anterior; na primeira, a do projeto) e o ambiente de cada uma
        self.luzes, atual = [], proj.get('luz') or 'dia'
        for c in proj['cenas']:
            atual = c.get('luz') or atual
            if atual not in LUZES and atual != 'dia':
                die(f'Luz desconhecida na cena {c["id"]}: {atual} (há: dia, {", ".join(LUZES)})')
            self.luzes.append(atual)
        self.ambientes = [c.get('ambiente') if c.get('ambiente') in AMBIENTES else None for c in proj['cenas']]
        self.impactos = [e for e in self.elems if isinstance(e, Impacto)]
        self.globos = {}  # tarefa 38: a viagem pelo globo no começo da cena (abertura ou mudança grande de lugar)
        for i, c in enumerate(proj['cenas']):
            g = c.get('globo')
            do_cartao = (g is None or g is False) and bool(c.get('cartao_3d')) and self.tema in ATLAS
            if do_cartao:  # 13/11: o cartão 3D saiu; a cena que o pedia abre o assunto novo pela volta no globo
                g = {}
            if g is None or g is False:  # "globo": {} (sem opções) também vale
                continue
            if np is None:
                log('  aviso: sem o numpy, a viagem pelo globo fica no mapa plano')
                break
            g = g if isinstance(g, dict) else {}
            cid = c['id']; alvo = self.cams[i]
            aproxima_de = None
            if 'de' in g:
                origem, plano = (float(g['de'][0]), float(g['de'][1]), None), False
            elif i > 0:  # 17/11: a aproximação da cena anterior entra quando as tomadas existem (aproximar_a_saida_dos_globos)
                anterior = self.cams[i - 1]
                origem, plano, aproxima_de = (anterior[0], anterior[1], anterior[2] * (1 + self.empurrao)), True, i - 1
            else:  # abertura sem "de": a Terra vista um pouco a oeste e mais perto do equador, para girar até o lugar
                origem, plano = (alvo[0] - 70.0, alvo[1] * 0.35, None), False
            t0 = linha.inicio[cid]
            dur = max(1.0, min(float(g.get('dur', GLOBO_DUR)), linha.fim_cena(cid) - t0 - 0.2))
            self.globos[cid] = {'t0': t0, 'dur': dur, 'origem': origem, 'alvo': alvo, 'plano': plano,
                                'distancia': distancia_graus(origem, alvo)}
            if aproxima_de is not None:
                self.globos[cid].update(origem_base=origem, aproxima_de=aproxima_de)
            if do_cartao:  # a Terra inteira girando, mesmo entre lugares perto: é a abertura de um assunto novo
                self.globos[cid]['distancia'] = max(self.globos[cid]['distancia'], GLOBO_LONGE)
        self.globos_das_cenas = {k: dict(g) for k, g in self.globos.items()}  # os pedidos ("globo" na cena)
        self.sair_antes_da_viagem()
        self.preparar_camera()

    def titulo_da_abertura_na_tela(self):
        """13/11 (o El Niño refeito; pedido do Wedson: "os próximos devem encaixar"): no laço, o título da abertura já está
        na tela no primeiro quadro, sem entrar nem fazer som. O fim do vídeo se funde no primeiro quadro, e a ponte traz o
        mesmo título: com ele já lá, o título fica parado na emenda, em vez de sumir e voltar na primeira palavra."""
        primeira = self.L.ordem[0] if self.L.ordem else None
        if primeira is None:
            return
        fala = self.L.palavras.get(primeira) or []
        ate = (fala[0][1] if fala else self.L.inicio[primeira]) + 0.3  # o que entra até a primeira palavra
        for e in self.elems:
            if isinstance(e, Titulo) and e.cena == primeira and e.t0 <= ate:
                e.t0 = -e.entra  # já entrou
                e.sfx = []

    def preparar_camera(self):
        """As linhas seguidas, as viagens e os globos. Tarefa 65: se uma linha seguida começava escondida pelo globo, ela
        passa a começar quando ele chega, e tudo é refeito com o tempo novo (até ficar igual)."""
        for _ in range(4):
            self.globos = {k: dict(g) for k, g in self.globos_das_cenas.items()}
            self.preparar_seguir()
            self.preparar_viagens()
            self.aproximar_a_saida_dos_globos()
            if not self.seguir_depois_do_globo():
                break
        if self.tema == 'atlas2':
            self.segurar_para_revelar()
            self.aproximar_a_saida_dos_globos()  # o globo que saiu antes sai com a aproximação daquele instante
        self.preparar_volta_do_laco()

    def aproximar_a_saida_dos_globos(self):
        """Tarefa 115k e 17/11 (o vídeo 16 do Lupa no Mapa caía com "'Video' object has no attribute 'partida'"): o globo
        pedido no meio do vídeo, sem "de", sai de onde a câmera da cena anterior estava, com a aproximação lenta que ela
        já tinha feito. A conta usa as tomadas, que só existem depois das linhas seguidas e das viagens."""
        for g in self.globos.values():
            if g.get('aproxima_de') is not None:
                base = g['origem_base']
                g['origem'] = (base[0], base[1], base[2] * self.aproximacao(g['aproxima_de'], g['t0']))

    def revelado_ate(self, e):
        """Quando a informação do elemento termina de entrar: a entrada, a linha que se desenha, os lugares pintados um
        depois do outro."""
        fim = e.t0 + e.entra
        if isinstance(e, Traco):
            fim = max(fim, e.t0 + e.dur)
        if isinstance(e, Pintar) and len(e.lugares) > 1:
            fim = max(fim, e.t0 + e.passo * (len(e.lugares) - 1) + e.entra)
        return fim

    def segurar_para_revelar(self):
        """Tarefa 88 (a vistoria do Short de referência: a câmera fica parada enquanto a informação entra, e anda entre
        uma revelação e outra). Só no Atlas 2.0: se a viagem de uma cena (no mapa ou pelo globo) ainda estaria andando
        quando a primeira informação dela entra, ela sai antes da cena, depois de a informação da cena anterior ficar
        SEGURA_S na tela (até ADIANTA_S antes), e, se ainda não der, fica mais curta, até o mínimo. As cenas com a linha
        seguida ficam como estão: a câmera anda com a linha. Tarefa 122: só o que é preso ao mapa segura a câmera (o painel
        do ano, o título e os outros presos na tela entram com ela andando), e o mínimo da viagem no mapa cresce com a
        distância."""
        L = self.L; ordem = L.ordem
        com_seguir = {e.cena for e in self.elems if isinstance(e, Traco) and e.s.get('seguir')}
        livre_desde = 0.0  # o fim da viagem anterior
        for i, cid in enumerate(ordem):
            g = self.globos.get(cid)
            if i == 0 or i in self.partida or i in self.ini_forcado or cid in com_seguir or ordem[i - 1] in com_seguir:
                if g:
                    livre_desde = g['t0'] + g['dur']
                elif i in self.viagens:
                    livre_desde = self.partida.get(i, L.inicio[cid]) + self.viagens[i]['dur']
                continue
            mov = g or self.viagens.get(i)
            if not mov:
                continue
            inicio, dur = L.inicio[cid], mov['dur']
            if self.historia:  # 22/11: no modo história, o lugar inteiro (a cena curta sem desenho não espreme a viagem)
                lugar = {cid} | set(ordem[i + 1:next((j for j in range(i + 1, len(ordem))
                                                      if self.proj['cenas'][j].get('camera')
                                                      or self.proj['cenas'][j].get('globo') not in (None, False)), len(ordem))])
                primeira = min((e.t0 for e in self.elems if e.cena in lugar and not self.preso_na_tela(e)),
                               default=self.fim_do_lugar(i))
            else:
                primeira = min((e.t0 for e in self.elems if e.cena == cid and not self.preso_na_tela(e)),
                               default=L.fim_cena(cid))
            if inicio + dur <= primeira - FOLGA_S:  # já chega antes da informação
                livre_desde = inicio + dur
                continue
            anterior = ordem[i - 1]
            visto = max((self.revelado_ate(e) for e in self.elems if e.cena == anterior and not self.preso_na_tela(e)),
                        default=L.inicio[anterior])
            cedo = min(inicio, max(inicio - ADIANTA_S, visto + SEGURA_S, livre_desde + SEGURA_S, L.inicio[anterior]))
            if self.historia and L.palavras.get(anterior):
                # 22/11, o vídeo 20 remontado (o Wedson: "a partir do 0:50 fica tudo mal colocado, frases cortadas"): no
                # modo história, a câmera e o som da viagem esperam a voz terminar a frase da cena anterior
                cedo = max(cedo, min(inicio, L.palavras[anterior][-1][2]))
            sai = max(cedo, min(inicio, primeira - FOLGA_S - dur))
            minimo = GLOBO_MINIMO_S if g else minimo_da_viagem(distancia_no_mapa(self.cams[i - 1], self.cams[i]))
            curta = max(min(dur, minimo), min(dur, primeira - FOLGA_S - sai))
            if not g and curta < dur:  # a viagem no mapa encurtada afasta menos e não vira mergulho (o borrão)
                ini, alvo, afasta = self.cams[i - 1], self.cams[i], mov['afasta']
                limite = max(MERGULHO_LIMIAR * 0.95, rapidez_da_viagem(ini[2], alvo[2], afasta, dur))
                while True:  # o salto curto afasta menos; só fica mais longo se nem sem afastar couber
                    menos = afasta * curta / dur
                    while menos > 0.02 and rapidez_da_viagem(ini[2], alvo[2], menos, curta) > limite:
                        menos *= 0.8
                    if rapidez_da_viagem(ini[2], alvo[2], menos, curta) <= limite or curta >= dur:
                        break
                    curta = min(dur, curta + 0.05)
                mov['afasta'] = menos if curta < dur else afasta
            dur = curta
            self.partida[i] = sai
            mov['dur'] = dur
            if g:
                g['t0'] = sai
            livre_desde = sai + dur

    def preparar_volta_do_laco(self):
        """12/11 (pedido do Wedson: "a transição do final para o começo não deve ser brusca, deve fazer sentido, uma
        conexão com a outra"): no laço, com a abertura no globo, enquanto a voz diz a ponte a câmera se afasta do mapa até
        o planeta inteiro e gira até o ponto de onde a abertura parte. O último quadro é o primeiro, e o vídeo recomeça
        girando de volta para o assunto: a emenda vira uma viagem, como as outras."""
        abertura = self.globos.get(self.L.ordem[0]) if self.L.ordem else None
        if not self.proj.get('laco') or not abertura or abertura['plano'] or len(self.L.ordem) < 2:
            return
        ultima = len(self.L.ordem) - 1
        fim = self.L.total
        comeco = max(fim - VOLTA_DO_LACO, self.L.inicio[self.L.ordem[ultima]])
        for g in self.globos.values():  # depois de qualquer outra viagem pelo globo
            comeco = max(comeco, g['t0'] + g['dur'])
        if fim - comeco < 0.8:
            return
        viagem, cid_ultima = self.viagens.get(ultima), self.L.ordem[ultima]
        if (self.tema == 'atlas2' and viagem and cid_ultima not in self.globos
                and comeco < self.partida.get(ultima, self.L.inicio[cid_ultima]) + viagem['dur']):
            # tarefa 93: a volta começaria antes de a câmera chegar à última cena, e no Atlas 2.0 não há a dissolução que
            # escondia o pulo; a ponte fica onde a câmera está, e a volta sai dali
            self.cams[ultima] = self.ini_forcado.get(ultima) or self.fim_da_cena(ultima - 1)
            self.viagens.pop(ultima)
            self.partida.pop(ultima, None)
        origem = self.fim_da_cena(ultima)
        destino = abertura['origem']
        self.globos['_volta'] = {'t0': comeco, 'dur': fim - comeco + 1e-3, 'origem': origem,
                                 'alvo': (destino[0], destino[1], None), 'plano': True, 'volta': True,
                                 'distancia': distancia_graus(origem, destino)}

    def seguir_depois_do_globo(self):
        """Tarefa 65 (o vídeo 01 do Lupa no Mapa: a rota da Sibéria ao Irã se desenhava por baixo do globo, que pousava na
        Sibéria, e o vídeo pulava para o Irã): a linha seguida que começa enquanto o globo da cena gira espera ele chegar,
        e o globo (e a cena) pousam no começo dela. Devolve True se mudou alguma coisa."""
        mudou = False
        for e in self.elems:
            if not (isinstance(e, Traco) and e.s.get('seguir')) or any(isinstance(p, dict) for p in e.s['pontos']):
                continue
            g = self.globos.get(e.cena)
            pedido = getattr(e, 't0_pedido', e.t0)
            comeca = pedido
            if g and pedido < g['t0'] + g['dur'] - 1e-6:
                comeca = g['t0'] + g['dur']
                i = self.L.ordem.index(e.cena)
                s = e.s['seguir']
                zoom = float(s) if isinstance(s, (int, float)) and not isinstance(s, bool) else self.cams[i][2]
                comeco = (float(e.s['pontos'][0][0]), float(e.s['pontos'][0][1]), zoom)
                if self.cams[i] != comeco:
                    self.cams[i] = comeco
                    if e.cena in self.globos_das_cenas:
                        pedida = self.globos_das_cenas[e.cena]
                        pedida['alvo'], pedida['distancia'] = comeco, distancia_graus(pedida['origem'], comeco)
                    mudou = True
            if abs(e.t0 - comeca) > 1e-6:
                e.adiar(comeca)
                mudou = True
        return mudou

    SEGUIR_ENTRA_S = 0.6  # s: a câmera sai do enquadramento da cena e alcança a ponta da linha, sem pulo

    def fim_da_cena(self, j):
        lon, lat, z = self.cams[j]
        return (lon, lat, z * (1 + self.empurrao) * self.aproximacao(j, self.L.fim_cena(self.L.ordem[j])))

    def inicio_da_tomada(self, i):
        """Tarefa 115k: quando a câmera chega ao lugar da cena i e para (o começo da tomada: a primeira das cenas seguidas
        com a mesma câmera, depois da viagem ou do globo dela)."""
        ordem, j = self.L.ordem, i
        while j > 0 and self.cams[j - 1] == self.cams[i] and ordem[j] not in self.globos:
            j -= 1
        cid = ordem[j]
        g = self.globos.get(cid)
        if g:
            return g['t0'] + g['dur']
        T0 = self.partida.get(j, self.L.inicio[cid])
        if j == 0:
            return T0
        viagem = self.viagens.get(j)
        return T0 + (viagem['dur'] if viagem else float(self.proj['cenas'][j].get('transicao', 0.9)))

    def aproximacao(self, i, t):
        """Tarefa 115k: o quanto a câmera da cena i já aproximou no instante t (1 = nada), devagar e sempre para a frente,
        da chegada ao lugar até a câmera sair dele (no máximo APROXIMACAO_MAXIMA)."""
        if not self.aproximacao_por_s:
            return 1.0
        passou = clamp(t - self.inicio_da_tomada(i), 0.0, 1e9)
        return 1.0 + min(APROXIMACAO_MAXIMA, self.aproximacao_por_s * passou)

    def inicio_da_viagem(self, i):
        """De onde sai a viagem da cena i: o fim da linha seguida, o fim da cena anterior ou, na primeira cena de um take
        do vídeo longo (tarefa 99), a câmera em que o take anterior parou."""
        return self.ini_forcado.get(i) or (self.camera_inicial if i == 0 else self.fim_da_cena(i - 1))

    def preparar_seguir(self):
        """Tarefa 62 (pedido do Wedson em 11/11, no vídeo 01 do Lupa no Mapa: "o mapa muda simplesmente para outro lugar
        quando deveria ir seguindo a linha"): a linha com "seguir" leva a câmera junto com a ponta enquanto se desenha;
        depois, a câmera fica no fim da rota até a próxima cena com câmera própria, e a viagem sai de lá."""
        self.seguidas, self.ini_forcado, self.partida = [], {}, {}
        ordem = self.L.ordem
        for e in self.elems:
            if not (isinstance(e, Traco) and e.s.get('seguir')) or any(isinstance(p, dict) for p in e.s['pontos']):
                continue
            i = ordem.index(e.cena)
            cx = self.mapa.cx
            m = [(float(p[0]) * cx, float(p[1])) for p in e.s['pontos']]
            m = suavizar(m) if e.s.get('suave', True) else m
            s = e.s['seguir']
            zoom = float(s) if isinstance(s, (int, float)) and not isinstance(s, bool) else self.cams[i][2]
            fim = e.t0 + e.dur
            solta = self.L.total
            for j in range(i + 1, len(ordem)):
                c = self.proj['cenas'][j]
                if c.get('camera') or c.get('globo') is not None:
                    # tarefa 65: a cena que começa com a linha ainda se desenhando (o Darién, 0,6 s antes de a rota
                    # chegar) espera: a viagem dela sai do fim da rota quando a linha acaba, não de onde a câmera estava
                    solta = max(self.L.inicio[ordem[j]], fim)
                    if solta > self.L.inicio[ordem[j]] + 1e-6:
                        self.partida[j] = solta
                    final = (m[-1][0] / cx, m[-1][1], zoom * (1 + self.empurrao))
                    self.ini_forcado[j] = final
                    g = self.globos.get(ordem[j])
                    if g and g['plano']:  # o globo da cena seguinte sai do fim da rota, não de onde a cena estava
                        g['origem'] = final; g['distancia'] = distancia_graus(final, g['alvo'])
                        g.pop('aproxima_de', None)  # 17/11: o fim da rota não é a câmera aproximada da cena anterior
                    if g and solta > g['t0']:
                        g['dur'] = max(1.0, min(g['dur'], self.L.fim_cena(ordem[j]) - solta - 0.2)); g['t0'] = solta
                    break
            self.seguidas.append({'t0': e.t0, 'dur': e.dur, 'solta': solta, 'caminho': m, 'cx': cx, 'zoom': zoom})

    def fim_do_lugar(self, i):
        """Quando a câmera sai do lugar da cena i: o começo da próxima cena com câmera ou globo próprio (ou o fim)."""
        cenas, ordem = self.proj['cenas'], self.L.ordem
        for j in range(i + 1, len(ordem)):
            if cenas[j].get('camera') or cenas[j].get('globo') not in (None, False):
                return self.L.inicio[ordem[j]]
        return self.L.total

    def preparar_viagens(self):
        """Tarefa 62: a viagem de cada cena (a duração e quanto se afasta). No Atlas, a muito longe vira globo."""
        self.viagens = {}
        for i, cid in enumerate(self.L.ordem):
            if (i == 0 and self.camera_inicial is None) or cid in self.globos:
                continue
            ini = self.inicio_da_viagem(i)
            alvo = self.cams[i]
            if ini == alvo:
                continue
            cena = self.proj['cenas'][i]
            v = viagem_da_camera(ini, alvo, float(cena.get('transicao', 0.9)), self.tema in ATLAS, 'transicao' in cena)
            T0, T1 = self.partida.get(i, self.L.inicio[cid]), self.L.fim_cena(cid)  # tarefa 65: depois da linha
            # 18/11 (o vídeo 17 do Lupa no Mapa: "O Japão.", de 1,4 s, atravessou o mundo pelo mapa plano): no Atlas 2.0, o
            # globo conta o tempo do lugar inteiro, até a próxima troca de câmera, e não só o da cena que chega
            fim_do_lugar = self.fim_do_lugar(i) if self.tema == 'atlas2' else T1
            if v['globo'] and np is not None and fim_do_lugar - T0 > 2.0:
                dur = max(1.0, min(v['dur'], fim_do_lugar - T0 - 0.2))
                self.globos[cid] = {'t0': T0, 'dur': dur, 'origem': ini, 'alvo': alvo, 'plano': True,
                                    'distancia': distancia_graus(ini, alvo)}
                continue
            if v['globo'] and self.tema == 'atlas2':
                # tarefa 122 (o vídeo 20: o Atlântico atravessado em 1,45 s, colado no mapa): sem tempo para o globo, o voo
                # no mapa afasta pela distância (antes, herdava o "afasta 0" do plano do globo)
                v = viagem_da_camera(ini, alvo, float(cena.get('transicao', 0.9)), True, 'transicao' in cena, sem_globo=True)
            if self.tema == 'atlas2':
                v['afasta'] = self.afasta_na_medida(ini, alvo)
            v['dur'] = max(0.3, min(v['dur'], (T1 - T0) * 0.8))
            self.viagens[i] = v

    def sair_antes_da_viagem(self):
        """Short 06 (09/11): a lupa sumia aos poucos com a câmera já andando, e a ligação dela com o mapa varria a tela.
        A lupa e o corte que saem na virada da cena terminam de sair antes de a câmera (ou o globo) viajar."""
        ordem = self.L.ordem
        for e in self.elems:
            if not isinstance(e, (Lupa, Corte)) or 'ate' in e.s or e.s.get('fica'):
                continue
            i = ordem.index(e.cena)
            if i + 1 >= len(ordem):
                continue
            seguinte = ordem[i + 1]
            if self.cams[i + 1] == self.cams[i] and seguinte not in self.globos:
                continue
            virada = self.L.inicio[seguinte]
            if abs(e.t1 - virada) > 0.01:
                continue
            novo = max(e.t0 + e.entra + 0.5, virada - e.sai)
            for filho in getattr(e, 'filhos', []):
                if abs(filho.t1 - e.t1) < 0.01:
                    filho.t1 = novo
            e.t1 = novo

    def raio_do_plano(self, lat, zoom):
        """O raio do globo em que ele fica na escala do mapa plano naquele zoom: o mergulho não dá pulo."""
        return self.mapa.k_zoom * zoom * ESCALA / 3.0 * 180.0 / math.pi

    ENTRA, SAI = 0.12, 0.86  # frações da viagem: a dissolução vinda do mapa plano e a ida para ele

    def globo_em(self, t):
        """(lon, lat, raio, quanto do globo aparece, câmera do mapa plano que aparece por baixo) ou None.
        Nas dissoluções a Terra fica parada no ponto e na escala do mapa plano: nada de costa dupla."""
        abertura = self.globos.get(self.L.ordem[0]) if self.L.ordem else None
        if abertura and not abertura['plano'] and 0 <= t < abertura['t0']:
            # 12/11: antes de o globo da abertura começar a girar (o respiro do começo), ele já está na tela, parado no
            # ponto de partida; antes aparecia o mapa plano do destino por 0,3 s e o vídeo pulava para o planeta
            A = abertura['origem']
            return A[0], A[1], GLOBO_RAIO * ESCALA * 0.94, 1.0, None
        for g in self.globos.values():
            s = (t - g['t0']) / g['dur']
            if not 0 <= s < 1:
                continue
            A, B = g['origem'], g['alvo']
            longe = GLOBO_RAIO * ESCALA
            if g.get('volta'):  # 12/11, o laço: do mapa ao planeta inteiro, até o ponto de partida da abertura
                R_A = self.raio_do_plano(A[1], A[2])
                if s < self.ENTRA:  # saindo do mapa plano: parada no ponto e na escala dele
                    return A[0], A[1], R_A, s / self.ENTRA, A
                lon, lat = entre_lugares(A, B, ease_in_out((s - self.ENTRA) / (0.92 - self.ENTRA)))
                R = log_lerp(R_A, longe * 0.94, ease_in_out((s - self.ENTRA) / (0.85 - self.ENTRA)))
                return lon, lat, R, 1.0, None
            R_B = self.raio_do_plano(B[1], B[2])
            if s >= self.SAI:  # chegou: a escala acompanha a câmera da cena (com o empurrão dela), e o mapa aparece
                R = self.raio_do_plano(B[1], self.camera(t)[2])
                return B[0], B[1], R, 1 - (s - self.SAI) / (1 - self.SAI), 'alvo'
            if g['plano']:
                R_A = self.raio_do_plano(A[1], A[2])
                if s < self.ENTRA:  # saindo do mapa plano: parada no ponto e na escala dele
                    return A[0], A[1], R_A, s / self.ENTRA, A
                f = clamp(g['distancia'] / GLOBO_LONGE)  # lugar perto: afasta pouco, sem mostrar a Terra inteira
                meio = log_lerp(min(R_A, R_B), longe, f)
                lon, lat = entre_lugares(A, B, ease_in_out((s - 0.22) / 0.42))
                R = (log_lerp(R_A, meio, ease_in_out((s - self.ENTRA) / 0.26)) if s < 0.38 else meio if s < 0.5
                     else log_lerp(meio, R_B, ease_in_out((s - 0.5) / (self.SAI - 0.5))))
            else:  # abertura: a Terra inteira gira até o lugar e aproxima
                lon, lat = entre_lugares(A, B, ease_in_out((s - 0.04) / 0.56))
                R = (longe * (0.94 + 0.06 * ease_in_out(s / 0.35)) if s < 0.35
                     else log_lerp(longe, R_B, ease_in_out((s - 0.35) / (self.SAI - 0.35))))
            return lon, lat, R, 1.0, None
        return None

    def camera(self, t):
        cam = self._camera(t)
        if not self.impactos:
            return cam
        dx = dy = 0.0
        for e in self.impactos:
            ex, ey = e.tremor(t)
            dx += ex; dy += ey
        if not dx and not dy:
            return cam
        por_px = 3.0 * BASE_W / (cam[2] * W)  # px do mapa base por px da tela
        return (cam[0] - dx * por_px / (self.mapa.cx * self.mapa.k_zoom), cam[1] + dy * por_px / self.mapa.k_zoom, cam[2])

    def cena_de(self, t):
        i = 0
        for j, cid in enumerate(self.L.ordem):
            if t >= self.L.inicio[cid]:
                i = j
        return i

    def luz(self, im, t):
        """Tarefa 48: o mapa na luz da cena; na virada para uma luz diferente, a troca é suave (o tempo da viagem)."""
        if not any(l != 'dia' for l in self.luzes):
            return im
        i = self.cena_de(t)
        atual = self.luzes[i]
        if i > 0 and self.luzes[i - 1] != atual:
            T0 = self.L.inicio[self.L.ordem[i]]
            dur = float(self.proj['cenas'][i].get('transicao', 0.9))
            k = ease_in_out((t - T0) / dur) if dur > 0 else 1.0
            if k < 1:
                return Image.blend(aplicar_luz(im, self.luzes[i - 1]).convert('RGB'), aplicar_luz(im, atual).convert('RGB'), k)
        return aplicar_luz(im, atual)

    def ambiente(self, q, t):
        """Tarefa 48: as partículas da cena, entrando e saindo devagar quando a cena vizinha não tem o mesmo ambiente."""
        i = self.cena_de(t)
        nome = self.ambientes[i]
        if not nome:
            return
        cid = self.L.ordem[i]
        T0, T1 = self.L.inicio[cid], self.L.fim_cena(cid)
        alfa = 1.0
        if i == 0 or self.ambientes[i - 1] != nome:
            alfa = min(alfa, clamp((t - T0) / 0.6))
        if i + 1 >= len(self.ambientes) or self.ambientes[i + 1] != nome:
            alfa = min(alfa, clamp((T1 - t) / 0.6))
        desenhar_ambiente(q, nome, t, alfa)

    def _camera(self, t):
        """A câmera no instante t: a das cenas, ou, enquanto uma linha com "seguir" se desenha e depois dela, a ponta da
        linha (tarefa 62)."""
        base = self._camera_das_cenas(t)
        for s in self.seguidas:
            if s['t0'] <= t < s['solta']:
                prog = ease_in_out(clamp((t - s['t0']) / max(0.1, s['dur'])))
                x, y = recortar(s['caminho'], prog)[-1]
                w = ease_in_out(clamp((t - s['t0']) / self.SEGUIR_ENTRA_S))
                depois = clamp((t - s['t0'] - s['dur']) / max(0.1, s['solta'] - s['t0'] - s['dur']))
                z = s['zoom'] * (1 + self.empurrao * depois)
                return (lerp(base[0], x / s['cx'], w), lerp(base[1], y, w),
                        max(self.zoom_minimo, math.exp(lerp(math.log(base[2]), math.log(z), w))))
        return base

    def _camera_das_cenas(self, t):
        L = self.L; ordem = L.ordem
        i = 0
        for j, cid in enumerate(ordem):
            # tarefa 88: no Atlas 2.0 a viagem pode sair antes da cena (a partida antes do início); nos outros visuais a
            # partida nunca vem antes, e a cena da câmera continua a do início
            if t >= min(L.inicio[cid], self.partida.get(j, L.inicio[cid])):
                i = j
        def fim(j):  # estado no fim da cena j
            lon, lat, z = self.cams[j]
            return (lon, lat, z * (1 + self.empurrao) * self.aproximacao(j, L.fim_cena(ordem[j])))  # tarefa 115k
        alvo = self.cams[i]
        T0 = self.partida.get(i, L.inicio[ordem[i]]); T1 = L.fim_cena(ordem[i])  # tarefa 65: a viagem sai quando a linha acaba
        viagem = self.viagens.get(i)
        dur_tr = viagem['dur'] if viagem else float(self.proj['cenas'][i].get('transicao', 0.9))
        if ordem[i] in self.globos or (i == 0 and self.camera_inicial is None):
            ini = alvo  # com globo, quem viaja é o globo
        elif i == 0:
            ini = self.camera_inicial  # tarefa 99: o take começa onde o anterior parou
        else:
            ini = self.ini_forcado.get(i) or fim(i - 1)  # tarefa 62: depois da linha seguida, a viagem sai do fim dela
            if self.aproximacao_por_s and self.cams[i - 1] == alvo and i not in self.ini_forcado:
                ini = alvo  # tarefa 115k: a cena no mesmo lugar continua a aproximação da tomada, sem viagem
        if t < T0 + dur_tr and ini != alvo:
            k = ease_in_out((t - T0) / dur_tr)
            # zoom em escala log, afastando no meio da viagem (no Atlas, mais, conforme a distância)
            z = math.exp(lerp(math.log(ini[2]), math.log(alvo[2]), k))
            afasta = viagem['afasta'] if viagem else min(0.5, math.hypot((alvo[0] - ini[0]) * 0.766, alvo[1] - ini[1]) / 40)
            z = z / (1 + afasta * math.sin(k * math.pi))
            return (lerp(ini[0], alvo[0], k), lerp(ini[1], alvo[1], k), max(self.zoom_da_terra, z))  # tarefa 122
        base_t = T0 + (dur_tr if ini != alvo else 0)
        k = clamp((t - base_t) / max(0.1, T1 - base_t))
        return (alvo[0], alvo[1], max(self.zoom_minimo, alvo[2] * (1 + self.empurrao * k) * self.aproximacao(i, t)))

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
        """O quadro do instante t. No laço (12/11), os últimos FUSAO_DO_LACO segundos se fundem no primeiro quadro do
        vídeo: o último quadro é o primeiro, e quem assiste não percebe que o vídeo recomeçou."""
        im = self._quadro(t)
        inicio = self.L.total - FUSAO_DO_LACO
        if not self.proj.get('laco') or t <= inicio:
            return im
        if getattr(self, '_primeiro_quadro', None) is None:
            self._primeiro_quadro = self._quadro(0.0)
        ultimo = self.L.total - 1.0 / float(self.proj.get('fps', 30))
        k = ease_in_out(clamp((t - inicio) / max(1e-3, ultimo - inicio)))
        primeiro = self._primeiro_quadro
        if primeiro.mode != im.mode:
            primeiro = primeiro.convert(im.mode)
        return Image.blend(im, primeiro, k)

    def _quadro(self, t):
        if self.tema == 'atlas2':  # tarefa 87: um globo só; na viagem, a mesma câmera dela, sem trocar de imagem
            globo = self.globo_em(t) if self.globos else None
            if globo is None:
                return self.quadro_plano(t)
            lon, lat, R = globo[:3]
            return self.quadro_plano(t, (lon, lat, R / self.raio_do_plano(lat, 1.0)))
        globo = self.globo_em(t) if self.globos else None
        if globo is None:
            return self.quadro_plano(t)
        lon, lat, R, alfa, cam_plano = globo
        g = self.quadro_globo(t, lon, lat, R)
        if alfa >= 0.999 or cam_plano is None:
            return g
        cam = self.camera(t) if cam_plano == 'alvo' else cam_plano
        return Image.blend(self.quadro_plano(t, cam), g, alfa)  # o mergulho (ou a saída) do mapa plano

    def quadro_globo(self, t, lon, lat, R):
        """A Terra girando, com os painéis e a legenda por cima; o que é preso ao mapa espera o mergulho."""
        satelite = self.tema in SATELITES
        q = Image.new('RGBA', (W, H), (FUNDO_DO_ESPACO if satelite else FUNDO_DO_GLOBO) + (255,))
        if satelite:
            q.alpha_composite(estrelas(q.size))
        longe, perto = GLOBO_RAIO * ESCALA, max(GLOBO_RAIO * ESCALA * 1.01, self.raio_do_plano(lat, 1.0))
        cys = H * lerp(0.46, 0.5, clamp((R - longe) / (perto - longe)))  # sobe da legenda e desce até o centro do mapa
        if R < H:  # o halo em volta da Terra, enquanto ela cabe na tela (no satélite, a atmosfera azul)
            halo = Image.new('L', (W, H), 0)
            borda = 1.05 if satelite else 1.035
            ImageDraw.Draw(halo).ellipse((W / 2 - R * borda, cys - R * borda, W / 2 + R * borda, cys + R * borda),
                                         fill=150 if satelite else 70)
            q.paste((ATMOSFERA if satelite else HALO) + (255,), (0, 0), halo.filter(ImageFilter.GaussianBlur(max(4, R * 0.04))))
        q.alpha_composite(desenhar_globo(lon, lat, R, W / 2, cys, self.tema))
        q = self.luz(q.convert('RGB'), t).convert('RGBA')  # tarefa 48
        self.ambiente(q, t)
        cam = self.camera(t); cx = self.mapa.caixa(cam)
        d = ImageDraw.Draw(q)
        for e in self.elems:
            if self.no_globo(e) and e.ativo(t):
                e.desenhar(t, q, d, cx, cam)
                d = ImageDraw.Draw(q)
        self.legenda(t, q)
        q.alpha_composite(self.vinheta(q.size))
        self.carimbar(q)
        return q.convert('RGB')

    def afasta_na_medida(self, ini, alvo):
        """Tarefa 122 (o vídeo 20 refeito): no Atlas 2.0, quanto o voo afasta: o bastante para a origem e o destino
        caberem juntos na tela no meio da viagem, com FOLGA_DO_VOO, pela largura e pela altura (o caminho de lado e o de
        cima a baixo); quem já cabe afasta AFASTA_DE_PERTO; e nunca mais que a conta antiga (até 2,5)."""
        dist = distancia_no_mapa(ini, alvo)
        dx = math.radians(abs(alvo[0] - ini[0]) * math.cos(math.radians((alvo[1] + ini[1]) / 2)))
        dy = math.radians(abs(alvo[1] - ini[1]))
        r1 = self.mapa.raio(1.0)
        cabe = min((lado / (FOLGA_DO_VOO * d * r1) for lado, d in ((W, dx), (H, dy)) if d > 1e-6), default=float('inf'))
        return clamp(min(ini[2], alvo[2]) / cabe - 1, min(AFASTA_DE_PERTO, dist / 30), min(2.5, dist / 12))

    def preso_na_tela(self, e):
        """Tarefa 122: o que fica na tela, e não no mapa, entra sem precisar da câmera parada (PRESOS_NA_TELA). 21/11 (o
        vídeo 20 refeito: o retrato do Wegener aparecia transparente por cima do globo girando): o retrato, a foto, o
        documento e o resto esperam a câmera chegar."""
        return e.s['tipo'] in PRESOS_NA_TELA

    def no_globo(self, e):
        """O que aparece por cima do globo: os painéis e, no Atlas (tarefa 65), o que é preso na tela, não ao mapa (a
        figurinha sem lugar no mapa, a de tela cheia, e o ícone, o rótulo ou a etiqueta em {"x", "y"}). O Karl Bushby da
        abertura entra quando o nome dele é dito, com a Terra ainda girando."""
        if e.s['tipo'] in PAINEIS:
            return True
        if self.tema not in ATLAS or e.s['tipo'] not in NO_MAPA:
            return False
        return isinstance(e.s.get('pos'), dict) or (e.s['tipo'] == 'figurinha' and ('pos' not in e.s or bool(e.s.get('tela_cheia'))))

    def quadro_plano(self, t, cam=None):
        cam = cam or self.camera(t)
        fixas, fades = self.camadas_mapa(t)
        fundo, cx = self.mapa.render(cam, fixas, fades)
        q = self.luz(fundo, t).convert('RGBA')
        if self.historia:  # tarefa 115b: o mapa escurece no pé e no alto da tela, por baixo do que vem por cima
            q.alpha_composite(self.vinheta_da_historia(q.size))
        self.ambiente(q, t)
        d = ImageDraw.Draw(q)
        for e in self.elems:
            if not isinstance(e, (Territorio, Ano)) and e.ativo(t):
                e.desenhar(t, q, d, cx, cam)
                d = ImageDraw.Draw(q)
        if self.tema in ATLAS:  # tarefa 62: o mergulho e o cartão 3D; a legenda continua reta por cima
            q = cartao_3d(desfoque_de_zoom(q, self.forca_do_mergulho(t)), self.inclinacao(t))
        for e in self.elems:  # tarefa 116d: o ano vem depois do borrão do movimento (fica nítido, como a legenda)
            if isinstance(e, Ano) and e.ativo(t):
                e.desenhar(t, q, ImageDraw.Draw(q), cx, cam)
        self.legenda(t, q)
        q.alpha_composite(self.vinheta(q.size))
        self.carimbar(q)
        return q.convert('RGB')

    def forca_do_mergulho(self, t):
        """Tarefa 62: de 0 a 1, quanto a câmera está mergulhando (aproximando rápido) no instante t."""
        z0, z1 = self.camera(max(0.0, t - 1 / 30))[2], self.camera(t)[2]
        rapidez = (math.log(z1) - math.log(z0)) * 30
        return clamp((rapidez - MERGULHO_LIMIAR) / 2.0) if rapidez > MERGULHO_LIMIAR else 0.0

    def inclinacao(self, t):
        """Tarefa 62: o cartão 3D da cena com "cartao_3d" (true ou {"dur", "segura"}): deitado no começo da cena, por
        "segura" segundos, e se endireitando em "dur" segundos até a tela cheia. 13/11 (pedido do Wedson no vídeo 04 do
        Lupa: "vira um retângulo, como se fosse uma capa [...] ao invés dele, o globo continua girando"): o cartão saiu, e a
        cena que o pede entra pela volta no globo (ver os globos em __init__). O mapa nunca deita."""
        return 0.0
        i = self.cena_de(t)
        cfg = self.proj['cenas'][i].get('cartao_3d')
        if not cfg:
            return 0.0
        cfg = cfg if isinstance(cfg, dict) else {}
        passou = t - self.L.inicio[self.L.ordem[i]] - float(cfg.get('segura', 0.0))
        return 1.0 if passou <= 0 else 1.0 - ease_in_out(clamp(passou / max(0.1, float(cfg.get('dur', 1.2)))))

    def carimbar(self, q):
        """Tarefa 41: a marca d'água do canal, por cima de tudo (depois da vinheta, que a escureceria)."""
        if not self.marca:
            return
        if self._marca is None or self._marca.size != q.size:
            self._marca = marca_dagua.camada(self.marca, *q.size)
        q.alpha_composite(self._marca)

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

    _vin_historia = None
    def vinheta_da_historia(self, size):
        """Tarefa 115b: o escuro do mapa do Isso Virou História (a média de 134 quadros deles: o pé da tela com um
        quarto da luz do meio, o alto com dois terços, os lados um pouco mais escuros), por cima da vinheta de sempre."""
        if Video._vin_historia is None or Video._vin_historia.size != size:
            w, h = size
            y = (np.arange(h, dtype=np.float32) + 0.5) / h
            x = (np.arange(w, dtype=np.float32) + 0.5) / w
            pe = np.clip((y - 0.55) / 0.45, 0, 1) ** 1.3 * 0.66
            alto = np.clip((0.16 - y) / 0.16, 0, 1) ** 1.6 * 0.38
            lados = np.clip((np.abs(x - 0.5) - 0.3) / 0.2, 0, 1) ** 2 * 0.22
            a = 1.0 - (1.0 - np.maximum(pe, alto)[:, None]) * (1.0 - lados[None, :])
            v = Image.new('RGBA', size, (6, 6, 14, 0)); v.putalpha(Image.fromarray((a * 255).astype(np.uint8), 'L'))
            Video._vin_historia = v
        return Video._vin_historia

    def medir(self, t):
        """Revisão (tarefa 33): onde cada painel, ícone, rótulo e a legenda ocupam a tela no instante t, sem desenhar o
        mapa. Devolve [(elemento ou 'legenda', caixa em pixels da tela)], com uma caixa por elemento."""
        global _REG, _ATUAL
        cam = self.camera(t); cx = self.mapa.caixa(cam)
        tela = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tela)
        globo = self.globo_em(t) if self.globos else None
        so_globo = bool(globo and globo[3] >= 0.999)  # no globo, o que é do mapa não aparece
        _REG = []
        try:
            for e in self.elems:
                if (self.no_globo(e) if so_globo else e.s['tipo'] in PAINEIS + NO_MAPA) and e.ativo(t):
                    _ATUAL = e
                    e.desenhar(t, tela, d, cx, cam)
                    d = ImageDraw.Draw(tela)
            _ATUAL = 'legenda'
            self.legenda(t, tela)
            registro = _REG
        finally:
            _REG, _ATUAL = None, None
        caixas = {}
        for dono, (x0, y0, x1, y1) in registro:
            b = caixas.get(id(dono))
            caixas[id(dono)] = (dono, (x0, y0, x1, y1) if b is None else
                                (min(b[1][0], x0), min(b[1][1], y0), max(b[1][2], x1), max(b[1][3], y1)))
        return [(dono, tuple(v / ESCALA for v in caixa)) for dono, caixa in caixas.values()], cx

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
                if self.historia:  # tarefa 115c: a legenda não repete o título que a voz lê
                    b = [w for w in b if not self.no_titulo(cid, w[1])]
                    if not b:
                        continue
                if b[0][1] - 0.05 <= t <= b[-1][2] + 0.3 or (t < b[-1][2] + 0.3 and t >= b[0][1] - 0.05):
                    self.desenhar_bloco(q, b, t)
                    return

    def no_titulo(self, cid, inicio):
        """Tarefa 115c: se a palavra da cena que começa em "inicio" é do título que a voz lê (o modo história)."""
        if not hasattr(self, '_falas_do_titulo'):
            self._falas_do_titulo = {}
            for e in self.elems:
                if isinstance(e, Titulo) and e.fim_da_fala():
                    self._falas_do_titulo.setdefault(e.cena, []).append(e.fim_da_fala())
        return any(a - 0.01 <= inicio <= b + 0.01 for a, b in self._falas_do_titulo.get(cid, []))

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
        if self.tema in ATLAS:  # tarefa 60 (e o Atlas 2.0, tarefa 87)
            return self.desenhar_bloco_atlas(q, bloco, t)
        tam = self.proj.get('tam_legenda', 66)
        f = fonte('legenda', tam)
        y = S(self.proj.get('y_legenda', Y(1440)))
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
        x = S(MEIO_X) - total / 2
        if _REG is not None:
            _REG.append(('legenda', (x - S(10), y - f.size * 0.75, x + total + S(10), y + f.size * 0.75)))
        k = ease_back(clamp((t - bloco[0][1] + 0.05) / 0.18), 2.0)
        for (w, s_, e), p, lw in zip(bloco, palavras, larg):
            atual = s_ - 0.03 <= t < e + 0.02
            cor = (255, 214, 77) if atual else (255, 255, 255)
            dy = -S(6) if atual else 0
            d.text((x, y + dy + (1 - k) * S(20)), p, font=f, fill=cor, anchor='lm', stroke_width=int(S(9)), stroke_fill=(20, 14, 10))
            x += lw + esp

    def desenhar_bloco_atlas(self, q, bloco, t):
        """Tarefa 60: a legenda do GeoGlobeTales: como se fala (sem caixa alta), com sombra suave, a 71% da altura, entrando
        e saindo num fade curto. 12/11 (pedido do Wedson: "a legenda do modo atlas está bem magrinha, dá para melhorar,
        inclusive adicionar o efeito amarelo nas palavras enquanto passam, igual na versão do mapa em Roma"): a letra
        grossa, com contorno escuro, e a palavra da vez em amarelo, um pouco acima, como no Roma em Mapas."""
        a = min(clamp((t - bloco[0][1] + 0.05) / 0.15), clamp((bloco[-1][2] + 0.3 - t) / 0.15))
        if a <= 0.01:
            return
        palavras = tuple(w.rstrip('.,;:') for w, _s, _e in bloco)  # a legenda deles não tem pontuação (só ? e !)
        atual = next((i for i, (_w, s_, e) in enumerate(bloco) if s_ - 0.03 <= t < e + 0.02), -1)
        chave = (palavras, atual)
        historia = getattr(self, 'historia', False)  # tarefa 115b: a legenda do Isso Virou História
        if getattr(self, '_legenda_atlas', (None, None))[0] != chave:  # só a última: a memória do render não cresce
            desenhar = legenda_da_historia if historia else legenda_do_atlas
            self._legenda_atlas = (chave, desenhar(palavras, atual, self.proj.get('tam_legenda_atlas', 66 if historia else 58)))
        im = self._legenda_atlas[1]
        x, y = S(MEIO_X), S(self.proj.get('y_legenda_atlas', Y_LEGENDA_DEITADA if deitado()
                                          else Y_LEGENDA_DA_HISTORIA if historia else 1365))
        if _REG is not None:
            _REG.append(('legenda', (x - im.width / 2 + S(14), y - im.height / 2 + S(14), x + im.width / 2 - S(14),
                                     y + im.height / 2 - S(14))))
        colar(q, im, x, y, 1.0, a, registrar=False)

    def sfx(self):
        # tarefa 67: os sons do GeoGlobeTales, cada um na sua hora; nasceram no Atlas e, desde 12/11 (pedido do Wedson:
        # "esses efeitos de som... coloque em todos"), valem nos três visuais
        return sons_do_mapa(self)

# Tarefa 67 (pedido do Wedson em 11/11: "a gente não tá cuidando muito bem do áudio"; e, ao aprovar os sons: "usado com
# cuidado, na hora certa, no local certo e no jeito certo"; em 12/11, nos três visuais). Os sons seguem os do Short do Karl do GeoGlobeTales,
# medidos efeito por efeito: o clique curto em tudo o que aparece (69% dos efeitos deles); o whoosh só quando a câmera
# viaja, o globo gira, o cartão 3D se endireita, um painel entra ou o país muda de lugar (nunca na linha que se desenha);
# o riser no mergulho da câmera, acabando na chegada; o boom só no perigo que acende em vermelho e no tremor; o ding em
# até dois alfinetes com bandeira. Os sons ficam em assets/sfx/atlas (Kenney, CC0, e gerados; ver LICENCA.txt), com
# várias versões de cada que se revezam. Os efeitos colados (menos de 0,12 s) viram um só, o mais importante, e o mesmo
# tipo não repete em menos de 0,3 s (o vídeo do Karl tinha cinco whooshes juntos aos 16,2 s, que somavam e estouravam).
SONS_DO_ATLAS = os.path.join(ASSETS, 'sfx', 'atlas')
GANHO_DO_ATLAS = {'clique': 0.55, 'ding': 0.45, 'whoosh': 0.5, 'riser': 0.5, 'boom': 0.8, 'curtir': 0.55,
                  'moedas': 0.55, 'marcha': 0.5, 'papel': 0.55, 'espada': 0.5}  # tarefa 115i: os sons de época
PRIORIDADE_DO_SOM = {'boom': 5, 'riser': 4, 'whoosh': 3, 'curtir': 2, 'ding': 2, 'clique': 1, 'velho': 0,
                     'moedas': 3, 'marcha': 3, 'papel': 3, 'espada': 3}
# Tarefa 115i (pedido do Wedson em 15/11: "vi que eles tem sons de dinheiro, quando aparece umas moedas"): no modo
# história, o som é o do Isso Virou História. Medido nos Shorts deles, com a voz separada pelo Demucs: de 2 a 16 efeitos no
# vídeo inteiro, nos momentos grandes (a passagem de cena, o impacto) e no som da coisa que aparece; o Atlas 2.0 põe uns 35
# por minuto (o clique em tudo o que entra). Os sons de época são do pacote RPG Audio da Kenney (CC0; ver LICENCA.txt).
SONS_DE_EPOCA = ('moedas', 'marcha', 'papel', 'espada')
COLADO_S, MESMO_SOM_S = 0.12, 0.3
CLIQUE_A_CADA_S = 1.2     # tarefa 91: no Atlas 2.0, o clique só toca a esse tanto do som anterior (poucos efeitos)
BOOM_A_CADA_S, DING_NO_MAXIMO, DING_A_CADA_S = 6.0, 2, 8.0
MERGULHO_ZOOM = 2.2       # a viagem que aproxima isso ou mais é um mergulho: riser em vez de whoosh
SUTIL_PX, SUTIL_ZOOM = 60, 1.25  # a câmera que anda menos que isso na tela e muda o zoom menos que isso: sem som
CAUDA_DO_WHOOSH = 0.4     # s: o fim de cada whoosh é a reverberação
PAINEIS_QUE_ENTRAM = ('cartao', 'grafico', 'barras', 'lupa', 'corte', 'esquema', 'pergaminho')
# e cada repetição do clique e do ding sai num tom um pouco diferente (o ouvido percebe a cópia idêntica)
TONS_DO_EFEITO = (1.0, 0.94, 1.06, 0.97, 1.03, 0.91)
_DURACOES = {}

def duracao_do_som(nome):
    """A duração, em segundos, de assets/sfx/<nome>.wav."""
    if nome not in _DURACOES:
        with wave.open(os.path.join(ASSETS, 'sfx', nome + '.wav')) as w:
            _DURACOES[nome] = w.getnframes() / w.getframerate()
    return _DURACOES[nome]

# Tarefa 115k (pedido do Wedson em 15/11: "sim se vc me garantir antes que melhora a qualidade final"): a câmera dos Shorts
# do Isso Virou História, medida nos 7 baixados (pontos do mapa casados entre um quadro e o seguinte): parada uns 49% do
# tempo, aproximando devagar uns 36% (2% de zoom por segundo, na mediana) e quase sem corte seco. No modo história, a
# câmera pode aproximar 1,2% por segundo enquanto fica no mesmo lugar, até 25% a mais; a viagem seguinte sai de onde ela
# parou. Fica desligada (0) até o Wedson aprovar a comparação; o projeto com "aproximacao" já usa.
APROXIMACAO_DA_HISTORIA, APROXIMACAO_MAXIMA = 0.0, 0.25
APROXIMACAO_MEDIDA = 0.012  # a taxa proposta, por segundo

def sons_de(tipo):
    """As versões de um tipo de som do Atlas ('atlas/clique/01', ...), com a duração de cada."""
    pasta = os.path.join(SONS_DO_ATLAS, tipo)
    nomes = sorted(f[:-4] for f in os.listdir(pasta) if f.endswith('.wav')) if os.path.isdir(pasta) else []
    return [(f'atlas/{tipo}/{n}', duracao_do_som(f'atlas/{tipo}/{n}')) for n in nomes]

def perigo(s):
    """O que acende em vermelho (o brilho da caveira, das algemas, do X): é o boom."""
    try:
        r, g, b = hexcor(s['brilho'])[:3]
    except (KeyError, ValueError, TypeError, IndexError):
        return False
    return r >= 0xc0 and g <= 0x70 and b <= 0x80

def tipo_do_som(e, t, nome):
    """O som do Atlas para um efeito que o elemento pediu: 'clique', 'ding', 'whoosh', 'boom', 'curtir' (o clique do botão
    de curtir, 12/11), 'velho' (o mar fica como era) ou None (sem som)."""
    tipo = e.s['tipo']
    if tipo in ('contorno', 'anel'):  # tarefa 89: o desenho que cresce fica em silêncio, como a linha
        return None
    if tipo == 'carimbo':
        return 'boom'
    if tipo == 'contador':
        return 'ding' if nome == 'fim' else 'clique'
    if tipo == 'curtir' and nome == 'tique':  # 12/11, pedido do Wedson: o pedido de like é o botão, e o clique dele soa
        return 'curtir'
    if nome in ('tique', 'mar', 'sino'):  # tarefa 95: o sino do like do Atlas 2.0
        return 'velho'
    if tipo == 'linha':
        return None
    if tipo == 'impacto':
        return 'boom'
    no_comeco = abs(t - e.t0) < 1e-6
    if tipo == 'pintar':
        if no_comeco:
            return 'boom' if perigo(e.s) else 'clique'
        evento = next((ev for ev, te in e.eventos if abs(te - t) < 1e-6), {})
        return 'whoosh' if evento.get('tipo') == 'mover' else 'clique'
    if tipo in PAINEIS_QUE_ENTRAM:
        return 'whoosh' if no_comeco else ('clique' if nome in ('pop', 'impacto') else None)
    if tipo == 'frota':  # os navios que aparecem dão o clique; a frota que se move, o whoosh
        return 'clique' if nome == 'pop' else 'whoosh'
    return 'boom' if perigo(e.s) else 'clique'

def som_da_historia(e, t, nome, primeiro):
    """Tarefa 115i: o som do modo história para um efeito que o elemento pediu, ou None. Sem o clique de cada coisa que
    entra nem o ding: o som de época da coisa ("som": "moedas", "marcha", "papel" ou "espada", na entrada dela), o boom
    no impacto e no perigo, o whoosh quando o país muda de lugar e o nosso final (o like e o sino)."""
    tipo, pedido = e.s['tipo'], e.s.get('som')
    if nome in SONS_DE_EPOCA:
        return nome
    if pedido in SONS_DE_EPOCA:
        return pedido if primeiro else None
    if tipo == 'curtir' and nome == 'tique':
        return 'curtir'
    if nome in ('tique', 'mar', 'sino'):
        return 'velho'
    if tipo in ('carimbo', 'impacto'):
        return 'boom'
    if tipo == 'pintar' and abs(t - e.t0) >= 1e-6:
        evento = next((ev for ev, te in e.eventos if abs(te - t) < 1e-6), {})
        return 'whoosh' if evento.get('tipo') == 'mover' else None
    return 'boom' if perigo(e.s) else None

def sons_do_mapa(v):
    ev = []  # (instante, tipo, detalhes)
    historia = getattr(v, 'historia', False)  # tarefa 115i
    for e in v.elems:
        for n_som, (t, nome, ganho) in enumerate(e.sfx):
            if t is None:
                continue
            tipo = som_da_historia(e, t, nome, n_som == 0) if historia else tipo_do_som(e, t, nome)
            if tipo:
                det = {'nome': nome, 'ganho': ganho}
                if tipo == 'whoosh':  # o painel que entra é rápido; o país que muda de lugar dura o que o movimento dura
                    movimento = next((ev for ev, te in e.eventos if abs(te - t) < 1e-6), None) if e.s['tipo'] == 'pintar' else None
                    det['dur'] = float(movimento.get('dur', 1.6)) if movimento else 0.6
                ev.append((t, tipo, det))
        if e.s['tipo'] == 'rotulo' and not historia:  # o rótulo entrava mudo; no GeoGlobeTales, entra com o clique
            ev.append((e.t0, 'ding' if e.s.get('bandeira') or e.s.get('alfinete') else 'clique', {}))
    for i, viagem in v.viagens.items():
        cid = v.L.ordem[i]
        t0 = v.partida.get(i, v.L.inicio[cid])
        ini, alvo = v.inicio_da_viagem(i), v.cams[i]
        chegada = t0 + viagem['dur']
        zoom = alvo[2] / max(ini[2], 0.1)
        anda_px = math.hypot((alvo[0] - ini[0]) * math.cos(math.radians(alvo[1])), alvo[1] - ini[1]) * K_DO_ZOOM * alvo[2] / 3
        if anda_px < SUTIL_PX and 1 / SUTIL_ZOOM < zoom < SUTIL_ZOOM:
            continue  # o ajuste sutil de enquadramento fica em silêncio (12/11: no Roma, quase toda cena muda um pouco o zoom)
        if zoom >= MERGULHO_ZOOM and sons_de('riser'):
            risers = sons_de('riser')
            cabem = [r for r in risers if r[1] <= viagem['dur'] + 0.8]
            nome, dur = max(cabem, key=lambda r: r[1]) if cabem else min(risers, key=lambda r: r[1])
            ev.append((max(0.0, chegada - dur), 'riser', {'arquivo': nome}))
        else:
            ev.append((t0, 'whoosh', {'dur': viagem['dur'], 'espelhar': alvo[0] < ini[0]}))
    for g in v.globos.values():
        ev.append((g['t0'], 'whoosh', {'dur': 1.2}))
        if not g.get('volta'):  # 12/11: na volta do laço, um whoosh só; o da abertura vem logo depois, no recomeço
            ev.append((g['t0'] + g['dur'] * 0.6, 'whoosh', {'dur': 0.9, 'espelhar': True}))
    ev = sorted((x for x in ev if 0 <= x[0] < v.L.total), key=lambda x: (x[0], -PRIORIDADE_DO_SOM[x[1]]))
    # com cuidado: o boom no máximo a cada 6 s, e o ding em dois alfinetes, longe um do outro; o resto vira clique
    contido, ultimo_boom, dings = [], -1e9, []
    for t, tipo, det in ev:
        if tipo == 'boom':
            if t - ultimo_boom < BOOM_A_CADA_S:
                tipo = 'clique'
            else:
                ultimo_boom = t
        elif tipo == 'ding':
            if len(dings) >= DING_NO_MAXIMO or (dings and t - dings[-1] < DING_A_CADA_S):
                tipo = 'clique'
            else:
                dings.append(t)
        contido.append((t, tipo, det))
    limpo = []
    for t, tipo, det in contido:
        if limpo and t - limpo[-1][0] < COLADO_S:
            if PRIORIDADE_DO_SOM[tipo] > PRIORIDADE_DO_SOM[limpo[-1][1]]:
                limpo[-1] = (limpo[-1][0], tipo, det)
            continue
        if any(tp == tipo and t - tt < MESMO_SOM_S for tt, tp, _d in limpo[-4:]):
            continue
        limpo.append((t, tipo, det))
    if v.tema == 'atlas2':  # tarefa 91: o som mais calmo do Short de referência; o ding, o boom e o whoosh ficam
        calmo = []
        for t, tipo, det in limpo:
            if tipo == 'clique' and calmo and t - calmo[-1][0] < CLIQUE_A_CADA_S:
                continue
            calmo.append((t, tipo, det))
        limpo = calmo
    saida, vezes = [], {}
    for t, tipo, det in limpo:
        if tipo == 'velho':
            saida.append((t, det['nome'], det['ganho'], False))
            continue
        versoes = sons_de(tipo)
        if not versoes:
            continue
        n = vezes.get(tipo, 0); vezes[tipo] = n + 1
        if tipo == 'riser':
            nome = det['arquivo']
        elif tipo == 'whoosh':  # do tamanho da viagem: revezando as duas versões mais parecidas
            perto = sorted(versoes, key=lambda s: abs(s[1] - CAUDA_DO_WHOOSH - det['dur']))[:2]
            nome = perto[n % len(perto)][0]
        else:
            nome = versoes[n % len(versoes)][0]
        saida.append((t, nome, GANHO_DO_ATLAS[tipo], bool(det.get('espelhar'))))
    return sorted(saida, key=lambda x: x[0])

# ----------------------------------------------------------------- render paralelo
_V = None
def _init(proj, pasta, teste, escala):
    global _V, ESCALA, W, H, ICONES_DO_VIDEO
    ESCALA = escala
    usar_formato(proj)
    ICONES_DO_VIDEO = os.path.join(pasta, 'icones')  # cada processo do render paralelo precisa saber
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

# 12/11, pedido do Wedson: "tem que tomar muito cuidado para essa música não roubar a narração e os efeitos". O volume da
# música era fixo (9% da faixa): uma faixa gravada alta ficava alta no vídeo, e uma baixa quase sumia. Agora o motor mede a
# parte da faixa que entra no vídeo e a põe em -30 LUFS antes de ela abaixar sob a voz. Medido com a voz do El Niño
# (-15 LUFS): a voz tira uns 11 dB da música quando fala, e ela fica uns 26 dB abaixo da voz, um pouco abaixo dos ~25 dB
# dos Shorts do GeoGlobeTales. Nunca sobe acima do volume original da faixa. "volume_musica" no projeto ainda manda.
ALVO_DA_MUSICA = -30.0  # LUFS, antes de abaixar sob a voz
# 12/11, o laço (pedido do Wedson: "o frame deve ficar tão bem sincronizado que a pessoa nem perceba que o vídeo reiniciou"):
# a folga depois da última palavra e o tempo em que o fim se funde no primeiro quadro (e a música no começo da faixa)
RESPIRO_DO_LACO = 0.35
# Tarefa 116a: o buraco entre as falas no Atlas novo, da última palavra de uma cena à primeira da seguinte (medido nos
# Shorts do Isso Virou História: 0,22 s depois de ponto e 0,14 depois de vírgula, na mediana)
BURACO_DA_HISTORIA = 0.2
# Tarefa 117a (15/11, o Wedson no Chile refeito: "as frases tá engatando muito rápido uma na outra [...] tava lento, tava
# dando uma paradinha [...] não dá para ter um meio termo"): a nossa voz fala uns 190 por minuto, e a deles, de 145 a 155;
# com 0,2 s depois do ponto, as frases engatavam. Depois do ponto, o meio-termo entre os 0,2 s e os 0,5 s de antes; a cena
# que corta no meio da frase (a data com vírgula, que tem a pausa dela) continua emendada.
BURACO_DEPOIS_DO_PONTO = 0.35


def buraco_da_historia(cena):
    """No Atlas novo, o tempo entre a última palavra da cena e a primeira da seguinte: a pausa do modo (o tempo total),
    ou o meio-termo depois do ponto, ou o buraco curto quando a cena corta no meio da frase."""
    if 'pausa_depois' in cena:
        return float(cena['pausa_depois'])
    fala = str(cena.get('fala') or cena.get('texto') or '').rstrip()
    return BURACO_DEPOIS_DO_PONTO if fala.endswith(('.', '!', '?', '…')) else BURACO_DA_HISTORIA
FUSAO_DO_LACO = 0.4
VOLTA_DO_LACO = 2.2  # s: a volta ao planeta, durante a ponte, quando a abertura é no globo
VOLUME_DA_MUSICA_SEM_MEDIDA = 0.09  # o de antes, se a medição falhar

# Tarefa 93 (13/11, o Wedson ouvindo o El Niño no Atlas 2.0: "o som tá bem baixinho no geral [...] pode aumentar um
# pouquinho o som quando fala, só um pouco, e quando não fala pode aumentar um pouco mais"). Só no Atlas 2.0: a voz 1 dB
# acima, a música 2 dB acima da de sempre e voltando em 0,2 s quando a voz para (antes, 0,6 s). Medido no El Niño: a voz
# +0,9 dB, a música +3,3 dB enquanto a voz fala (ainda uns 21 dB abaixo dela) e +6,3 dB nas pausas; o total, -13,7 LUFS.
VOZ_LUFS = -15.0            # a narração antes de juntar a música e os efeitos
SOLTURA_DA_MUSICA_MS = 600  # o tempo de a música voltar depois que a voz para
VOZ_DO_ATLAS2_DB, MUSICA_DO_ATLAS2_DB, SOLTURA_DO_ATLAS2_MS = 1.0, 2.0, 200

def alvo_da_musica(proj):
    """O volume da música antes de abaixar sob a voz: o de sempre, ou 2 dB acima no Atlas 2.0."""
    return ALVO_DA_MUSICA + (MUSICA_DO_ATLAS2_DB if proj.get('tema') == 'atlas2' else 0.0)

def voz_lufs(proj):
    """O volume da narração: o de sempre, ou 1 dB acima no Atlas 2.0."""
    return VOZ_LUFS + (VOZ_DO_ATLAS2_DB if proj.get('tema') == 'atlas2' else 0.0)

def soltura_da_musica(proj):
    """Quanto a música demora para voltar nas pausas, em ms: a de sempre, ou mais rápido no Atlas 2.0."""
    return SOLTURA_DO_ATLAS2_MS if proj.get('tema') == 'atlas2' else SOLTURA_DA_MUSICA_MS

def volume_da_musica(ff, musica, segundos, alvo=ALVO_DA_MUSICA):
    """O ganho que põe a faixa (o pedaço que entra no vídeo) em "alvo" (ALVO_DA_MUSICA, se não vier)."""
    try:
        r = subprocess.run([ff, '-hide_banner', '-nostats', '-t', f'{segundos + 2:.1f}', '-i', musica, '-af', 'ebur128',
                            '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        medido = float(re.findall(r'I:\s*(-?[\d.]+) LUFS', r.stderr)[-1])
    except (OSError, subprocess.SubprocessError, IndexError, ValueError):
        return VOLUME_DA_MUSICA_SEM_MEDIDA
    if medido <= -70:  # faixa muda: o ganho não importa
        return VOLUME_DA_MUSICA_SEM_MEDIDA
    return min(1.0, 10 ** ((alvo - medido) / 20))

ENTRADA_DA_MUSICA = 1.5  # s: no laço, a música começa este tanto depois de a faixa começar a tocar (pula a batida de abertura)


def inicio_da_musica(ff, musica):
    """Onde a faixa começa a tocar de verdade: muitas abrem com um silêncio (a do El Niño, com 0,45 s)."""
    r = subprocess.run([ff, '-hide_banner', '-nostats', '-t', '15', '-i', musica, '-af', 'silencedetect=noise=-40dB:d=0.05',
                        '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    m = re.search(r'silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)', r.stderr or '')
    return float(m.group(2)) if m and float(m.group(1)) <= 0.05 else 0.0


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
        filtros.append(f'{"".join(rot)}amix=inputs={narr}:normalize=0:dropout_transition=0,apad=whole_dur={linha.total:.3f},loudnorm=I={voz_lufs(proj):g}:TP=-1.5:LRA=9[narr]')
    else:
        filtros.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{linha.total:.3f}[narr]')
    rot2 = ['[narr]']
    vol_sfx = float(proj.get('volume_efeitos', 0.55))
    vezes = {}
    for efeito in video.sfx():
        tt, nome, g = efeito[:3]
        espelhar = len(efeito) > 3 and efeito[3]  # tarefa 67: o whoosh passa para o lado em que a câmera vai
        arq = os.path.join(ASSETS, 'sfx', nome + '.wav')
        if not os.path.exists(arq):
            continue
        entradas += ['-i', arq]
        ms = int(tt * 1000)
        tom = 'aformat=channel_layouts=stereo,pan=stereo|c0=c1|c1=c0,' if espelhar else ''
        tipo = nome.split('/')[1] if nome.startswith('atlas/') else nome
        if tipo in ('clique', 'ding', 'pop'):  # tarefa 67: a repetição num tom um pouco diferente
            f = TONS_DO_EFEITO[vezes.get(tipo, 0) % len(TONS_DO_EFEITO)]
            vezes[tipo] = vezes.get(tipo, 0) + 1
            if f != 1.0:
                tom += f'aresample=48000,asetrate={round(48000 * f)},aresample=48000,'
        filtros.append(f'[{n}:a]{tom}volume={g * vol_sfx:.3f},adelay={ms}|{ms}[s{n}]'); rot2.append(f'[s{n}]'); n += 1
    musica = None
    md = os.path.join(pasta, 'musica')
    if os.path.isdir(md):
        for f in sorted(os.listdir(md)):
            if f.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg')):
                musica = os.path.join(md, f); break
    if musica:
        entradas += ['-stream_loop', '-1', '-i', musica]
        vm = (float(proj['volume_musica']) if 'volume_musica' in proj
              else volume_da_musica(ff, musica, linha.total, alvo_da_musica(proj)))
        if proj.get('laco') and linha.total > 2 * FUSAO_DO_LACO:
            # 12/11, o laço: a música começa um pouco depois do início da faixa e, no fim, se funde no trecho que vem logo
            # antes; quando o vídeo recomeça, ela continua do ponto em que parou, sem sumir nem entrar devagar. 13/11 (o El
            # Niño refeito): o ponto de partida pula o silêncio e a batida de abertura da faixa, que tocavam a cada volta
            T, F = linha.total, FUSAO_DO_LACO
            O = max(F, inicio_da_musica(ff, musica) + ENTRADA_DA_MUSICA)
            filtros.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vm},asplit=2[ma][mb]')
            filtros.append(f'[ma]atrim=start={O:.3f}:end={O + T:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={T - F:.3f}:d={F:.3f}[ma2]')
            filtros.append(f'[mb]atrim=start={O - F:.3f}:end={O:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={F:.3f},adelay={int((T - F) * 1000)}|{int((T - F) * 1000)}[mb2]')
            filtros.append('[ma2][mb2]amix=inputs=2:normalize=0:duration=first:dropout_transition=0[m0]'); n += 1
        else:
            filtros.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vm},atrim=0:{linha.total:.3f},afade=t=in:d=1.0,afade=t=out:st={max(0, linha.total - 1.5):.3f}:d=1.5[m0]'); n += 1
        # tarefa 67: a música abaixa quando a voz fala e volta nas pausas (como nos Shorts do GeoGlobeTales, que nunca ficam
        # em silêncio entre as frases); a voz comanda pelo mesmo nível do loudnorm
        filtros.append('[narr]aresample=48000,asplit=2[narr_mix][narr_sc]')
        filtros.append(f'[m0][narr_sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release={soltura_da_musica(proj):g}[m]')
        rot2[0] = '[narr_mix]'; rot2.append('[m]')
    # o teto do limitador fica em −1,9 dB, com folga para o AAC: o pico real tem de ficar abaixo de −1 dBTP (com 0,95, o
    # Short 07 saiu em −0,4); o nível automático, ligado por padrão no FFmpeg, fica desligado para não subir o som de volta
    filtros.append(f'{"".join(rot2)}amix=inputs={len(rot2)}:normalize=0:dropout_transition=0,atrim=0:{linha.total:.3f},'
                   f'alimiter=limit=0.8:level=disabled[out]')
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

TEXTOS_DO_VIDEO = ('titulo', 'faixa', 'curtir')  # a capa tem o texto dela: estes ficam de fora

def projeto_da_capa(proj):
    """O projeto sem a legenda e sem os textos do vídeo (título, faixa e o botão de curtir)."""
    cenas = [{**c, 'elementos': [e for e in c.get('elementos', []) if e.get('tipo') not in TEXTOS_DO_VIDEO]}
             for c in proj['cenas']]
    return {**proj, 'legendas': False, 'cenas': cenas, 'capitulos': []}  # tarefa 100e: nem o título do capítulo

def instante_mais_cheio(video, cid):
    """Tarefa 50: o momento da cena com mais coisas inteiras na tela (já entraram e ainda não começaram a sair), depois
    da viagem da câmera. No empate, o mais adiantado: o desenho já se completou. Em 10/11, a capa do vídeo 15 saiu com o
    mapa vazio, porque o quadro era o de 0,8 s depois do começo da cena, antes de os desenhos entrarem."""
    L = video.L
    ini, fim = L.inicio[cid], L.fim_cena(cid)
    i = L.ordem.index(cid)
    t = ini + min(float(video.proj['cenas'][i].get('transicao', 0.9)) + 0.1, max(0.0, (fim - ini) / 2))
    melhor, quando = -1, t
    while t <= fim - 0.15:
        n = sum(1 for e in video.elems if e.ativo(t) and e.k_in(t) >= 1 and e.k_out(t) >= 1)
        if n >= melhor:
            melhor, quando = n, t
        t += 0.25
    return quando

def desenhar_capa(proj, pasta, ref):
    """Tarefa 47: a base da capa, o quadro de uma cena (ou de um instante, em segundos) sem a legenda nem os textos do
    vídeo, em 1080x1920. O painel escreve o texto da capa por cima. A marca d'água do canal fica, como no vídeo."""
    proj_capa = projeto_da_capa(proj)
    linha = Linha(proj_capa, pasta, teste=True)  # com a narração gravada, os tempos dela; sem, o estimado pela fala
    video = Video(proj_capa, linha)
    try:
        t = float(ref)
    except (TypeError, ValueError):
        cid = str(ref) if str(ref) in linha.inicio else linha.ordem[0]
        t = instante_mais_cheio(video, cid)
    t = max(0.0, min(t, linha.total - 0.05))
    progresso('quadros', feito=0, total=1)
    destino = os.path.join(pasta, 'capa-base.png')
    video.quadro(t).convert('RGB').save(destino)
    progresso('pronto', arquivo=destino, instante=round(t, 2))
    log(f'Base da capa ({t:.1f} s): {destino}')

# ----------------------------------------------------------------- revisão (tarefa 33)
PAINEIS = ('titulo', 'faixa', 'cartao', 'grafico', 'medalhao', 'pergaminho', 'barras', 'curtir', 'corte', 'lupa', 'foto',
           'esquema', 'contador', 'carimbo', 'miniatura',  # tarefa 89: os três do Atlas 2.0 que ficam na tela
           'documento')  # tarefa 115f
NO_MAPA = ('icone', 'rotulo', 'etiqueta', 'figurinha', 'retrato', 'selo')  # tarefa 89: o selo
TELA = (0, 0, 1080, 1920)
COBRE_PAINEL = 0.12    # um painel cobre outro: mais que isso da caixa menor
COBRE_NO_MAPA = 0.35   # ícone ou rótulo embaixo (ou em cima) de outro elemento
COBRE_LEGENDA = 0.08   # da caixa da legenda
VISIVEL_MINIMO = 0.6   # o que mostra menos que isso da própria caixa saiu da tela
# Tarefa 116i (15/11, o Chile refeito: o contador "nos trechos mais estreitos" saía 24 px pela direita, com o "s" cortado):
# no Atlas novo, o painel parado na tela não passa disso da borda
MARGEM_DA_BORDA = 6    # px
REGUA_MINIMA = 120     # px numa tela de 1080: régua menor não se lê
CENAS_DEMAIS = 3       # painel que fica por tantas cenas enquanto a história anda
# tarefa 122j: o destaque do mapa que atravessa CENAS_DEMAIS cenas e fica isso na tela vira pergunta para a IA
DESTAQUES_DO_MAPA = ('linha', 'area', 'anel', 'pintar')
DESTAQUE_DEMAIS_S = 12.0
PAINEIS_DEMAIS = 3     # tantos painéis ao mesmo tempo é tela lotada
# Tarefa 116e (15/11, o Chile: "as informações acontecendo na tela junto com a legenda, não gostei"): no Atlas novo, como
# no Isso Virou História, é um painel por vez (além da legenda e do ano), e o título fica sozinho na tela
PAINEIS_DA_HISTORIA = 2
JUNTO_DO_TITULO = ('faixa', 'cartao', 'grafico', 'medalhao', 'pergaminho', 'barras', 'corte', 'lupa', 'foto', 'esquema',
                   'contador', 'carimbo', 'miniatura', 'documento', 'etiqueta', 'rotulo')
PASSO_DA_MEDIDA = 0.5  # s
SINCRONIA_DO_TEXTO_S = 0.35  # 12/11: o rótulo que entra mais longe que isso da palavra que nomeia volta para a IA
ABERTURA_S = 3.0       # o gancho tem de aparecer na tela até aqui
ABERTURA_LIMPA_S = 5.0 # na primeira cena (de 3 a 5 s), só o movimento e o gancho: os quadrinhos entram depois
QUADRINHOS = ('cartao', 'grafico', 'medalhao', 'pergaminho', 'barras', 'corte', 'lupa', 'foto', 'esquema')
# tarefa 56 (Short 17): da cena que passa dos 5 s em diante, a explicação aparece desenhada; cena só com estes fica pobre
SO_TEXTO = ('titulo', 'faixa', 'cartao', 'pergaminho', 'rotulo', 'curtir', 'escurecer', 'impacto')
EXPLICACAO_DESDE_S = 5.0
CENA_CURTA_S = 2.0     # a batida curta ("A solução? Números.") pode ser só o título
COLADOS = 60           # px: dois painéis mais perto que isso, um sobre o outro ou lado a lado, parecem um painel só
CAMERA_PARADA_S = 15.0 # o mesmo enquadramento por mais que isso deixa o vídeo parado (Short 07: 23 s)
PARADO_S = 2.5         # tarefa 62: no Atlas, mais que isso sem nada entrar, sair, mudar ou se mexer deixa o vídeo parado
LUPA_VAZIA_S = 1.2     # a lupa na tela há tanto tempo sem nada dentro
FOLHA_COLUNAS, FOLHA_LINHAS, MINIATURA = 3, 2, (360, 640)

def nome_do_elemento(e):
    s = e.s
    rot = s.get('texto') or s.get('nome') or s.get('titulo') or s.get('legenda') or ((s.get('linhas') or [{}])[0].get('rotulo')) or s.get('icone') or ''
    rot = ' '.join(str(rot).split())[:30]
    nomes = {'cartao': 'o cartão', 'barras': 'as barras', 'grafico': 'o gráfico', 'medalhao': 'o medalhão',
             'pergaminho': 'o pergaminho', 'titulo': 'o título', 'faixa': 'a faixa', 'curtir': 'o botão de curtir',
             'corte': 'o corte do relevo', 'lupa': 'a lupa', 'icone': 'o ícone', 'rotulo': 'o rótulo', 'regua': 'a régua',
             'foto': 'a foto', 'esquema': 'o esquema', 'pintar': 'o país pintado', 'etiqueta': 'a etiqueta', 'figurinha': 'a figurinha', 'retrato': 'o retrato',
             'contador': 'o contador', 'selo': 'o selo', 'contorno': 'o contorno', 'carimbo': 'o carimbo',
             'miniatura': 'a miniatura', 'anel': 'o anel', 'ano': 'a linha do tempo',
             'documento': 'o documento', 'linha': 'a linha', 'area': 'a área'}  # tarefas 89, 115d, 115f e 122j
    return f"{nomes.get(s['tipo'], s['tipo'])} '{rot}' ({e.cena})" if rot else f"{nomes.get(s['tipo'], s['tipo'])} ({e.cena})"

def lugares_do_destaque(e):
    """O nome do que o destaque pinta (o estado ou o país), para a IA saber de qual a pergunta fala: ", Acre"."""
    s = e.s
    nomes = [n for n in [s.get('estado'), *(s.get('estados') or [])] if n] or [n for n in [s.get('pais'), *(s.get('paises') or [])] if n]
    if not nomes:
        return ''
    return ', ' + ', '.join(nomes[:3]) + (f' e mais {len(nomes) - 3}' if len(nomes) > 3 else '') + ','

def _inter(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0

def _area(a):
    return max(1.0, (a[2] - a[0]) * (a[3] - a[1]))

def cena_em(linha, t):
    atual = linha.ordem[0]
    for cid in linha.ordem:
        if t >= linha.inicio[cid]:
            atual = cid
    return atual

def _colados(a, b):
    """As caixas a e b quase se tocam, uma sobre a outra ou lado a lado (sem se cobrir de verdade)."""
    sobra_x = max(a[0], b[0]) - min(a[2], b[2]); sobra_y = max(a[1], b[1]) - min(a[3], b[3])  # > 0: a folga entre elas
    junto_x = -sobra_x > 0.3 * min(a[2] - a[0], b[2] - b[0]); junto_y = -sobra_y > 0.3 * min(a[3] - a[1], b[3] - b[1])
    return (junto_x and sobra_y < COLADOS) or (junto_y and sobra_x < COLADOS)

def checar_dentro_da_lupa(lupa, caixa, t):
    """O que a lupa mostra por dentro: vazia, um ícone em cima do outro, em cima da barra de escala, fora do círculo."""
    achados, nome = [], nome_do_elemento(lupa)
    dentro = 'Dentro da ' + nome[2:]  # "a lupa 'X' (S02)" vira "Dentro da lupa 'X' (S02)"
    if t >= lupa.t0 + LUPA_VAZIA_S and not any(f.ativo(t) and t >= f.t0 + 0.3 for f in lupa.filhos):
        achados.append((('lupa_vazia', id(lupa)), 'lupa_vazia', lupa.cena,
                        f'{nome} fica na tela sem nada dentro: ponha o detalhe que ela mostra (área, linha, ícone, rótulo) '
                        f'ou tire a lupa.', [caixa], None))
    medido = lupa.medido or []
    filhos = [(f, b) for f, b in medido if f != 'escala']
    escala = [b for f, b in medido if f == 'escala']
    meio = lupa.local.lado / 2
    for i, (a, ba) in enumerate(filhos):
        for b, bb in filhos[i + 1:]:
            if a is not b and _inter(ba, bb) > COBRE_NO_MAPA * min(_area(ba), _area(bb)):
                achados.append((('lupa_sobre', id(lupa)), 'sobreposicao', lupa.cena,
                                dentro + ', {nomes} ficam um em cima do outro: afaste (mude "pos") ou mostre um '
                                'de cada vez.', [caixa], {id(a): nome_do_elemento(a), id(b): nome_do_elemento(b)}))
        if any(_inter(ba, be) > 0.15 * min(_area(ba), _area(be)) for be in escala):
            achados.append((('lupa_escala', id(lupa)), 'sobreposicao', lupa.cena,
                            dentro + ', a barra de escala (embaixo, no meio do círculo) fica coberta por {nomes}: suba '
                            'para perto do "centro", ou tire a escala com "escala": false.', [caixa], {id(a): nome_do_elemento(a)}))
        if math.hypot((ba[0] + ba[2]) / 2 - meio, (ba[1] + ba[3]) / 2 - meio) > meio * 0.9:
            achados.append((('lupa_fora', id(lupa)), 'fora_da_tela', lupa.cena,
                            dentro + ', a borda do círculo corta {nomes}: ponha mais perto do "centro", ou aumente o '
                            '"km" da lupa.', [caixa], {id(a): nome_do_elemento(a)}))
    return achados

def checar_instante(video, t):
    """Os problemas do quadro no instante t: [(chave, tipo, cena, texto, [caixas], nomes)]. Quando `nomes` vem (um
    conjunto), o texto é um modelo com {nomes}: o mesmo problema junta os elementos de vários instantes num aviso só."""
    caixas, cx = video.medir(t)
    leg = [b for dono, b in caixas if dono == 'legenda']
    paineis = [(e, b) for e, b in caixas if e != 'legenda' and e.s['tipo'] in PAINEIS]
    no_mapa = [(e, b) for e, b in caixas if e != 'legenda' and e.s['tipo'] in NO_MAPA]
    achados = []
    def novo_e_velho(a, b):
        return (a, b) if (a.t0, a.cena) >= (b.t0, b.cena) else (b, a)
    for i, (a, ba) in enumerate(paineis):
        for b, bb in paineis[i + 1:]:
            if _inter(ba, bb) > COBRE_PAINEL * min(_area(ba), _area(bb)):
                n, v = novo_e_velho(a, b)
                achados.append((('sobre', id(n), id(v)), 'sobreposicao', n.cena,
                                f'{nome_do_elemento(n)} aparece por cima de {nome_do_elemento(v)}. Um painel por vez: tire o '
                                f'anterior com "ate" antes deste entrar, ou ponha os dois em faixas diferentes da tela.', [ba, bb], None))
            elif _colados(ba, bb):  # Short 07: a faixa 40 px acima do título da lupa, duas faixas vermelhas empilhadas
                n, v = novo_e_velho(a, b)
                achados.append((('colados', id(n), id(v)), 'colados', n.cena,
                                f'{nome_do_elemento(n)} e {nome_do_elemento(v)} ficam colados e parecem um painel só. '
                                f'Deixe pelo menos {COLADOS} px entre eles (mude o "y"), ou mostre um de cada vez.', [ba, bb], None))
    for e, be in paineis:
        if e.s['tipo'] == 'lupa':
            achados += checar_dentro_da_lupa(e, be, t)
    for i, (a, ba) in enumerate(no_mapa):
        for b, bb in no_mapa[i + 1:]:
            if _inter(ba, bb) > COBRE_NO_MAPA * min(_area(ba), _area(bb)):
                n, _v = novo_e_velho(a, b)
                achados.append((('mapa', n.cena), 'sobreposicao', n.cena,
                                'Na cena ' + n.cena + ', {nomes} ficam um em cima do outro: espalhe ("pos", "desloc") ou mostre '
                                'um de cada vez.', [ba, bb], {id(a): nome_do_elemento(a), id(b): nome_do_elemento(b)}))
    for a, ba in paineis:
        for b, bb in no_mapa:
            if _inter(ba, bb) > COBRE_NO_MAPA * _area(bb):
                achados.append((('esconde', id(a), b.cena), 'sobreposicao', b.cena,
                                f'{nome_do_elemento(a)} esconde ' + '{nomes} na cena ' + b.cena + '. Tire o painel antes, ou '
                                'ponha o que está no mapa fora da faixa do painel.', [ba, bb], {id(b): nome_do_elemento(b)}))
    for a, ba in paineis + no_mapa:
        for lb in leg:
            if _inter(ba, lb) > COBRE_LEGENDA * _area(lb):
                achados.append((('legenda', id(a)), 'legenda', a.cena,
                                f'{nome_do_elemento(a)} cobre a legenda (a faixa de y 1330 a 1550 é dela).', [ba, lb], None))
        visivel = _inter(ba, TELA) / _area(ba)
        # 23/11 (o vídeo 14 do Lupa no Mapa): o botão de curtir deslizando para fora, depois da hora dele, não é erro
        saindo = getattr(video, 'historia', False) and a.s['tipo'] == 'curtir' and t > a.t1
        if visivel < VISIVEL_MINIMO and not saindo:
            achados.append((('fora', id(a)), 'fora_da_tela', a.cena,
                            f'{nome_do_elemento(a)} está fora do enquadramento da câmera nesta cena.' if visivel <= 0.01 else
                            f'{nome_do_elemento(a)} sai da tela (só {int(visivel * 100)}% aparece).', [ba], None))
    historia = getattr(video, 'historia', False)
    for a, ba in paineis if historia else []:  # tarefa 116i: o painel parado não passa da borda
        fora = max(TELA[0] - ba[0], ba[2] - TELA[2], TELA[1] - ba[1], ba[3] - TELA[3])
        if (a.s['tipo'] != 'curtir' and fora > MARGEM_DA_BORDA and a.t0 + a.entra <= t <= a.t1
                and _inter(ba, TELA) / _area(ba) >= VISIVEL_MINIMO):
            achados.append((('fora', id(a)), 'fora_da_tela', a.cena,
                            f'{nome_do_elemento(a)} passa {int(fora)} px da borda da tela, e o texto fica cortado: traga o '
                            '"x" (ou o "y") para dentro.', [ba], None))
    if historia:  # tarefa 116e: o título sozinho na tela
        titulos = [e for e, _b in paineis if e.s['tipo'] == 'titulo']
        junto = [e for e in video.elems if e.ativo(t) and t >= e.t0 and e.s['tipo'] != 'titulo'
                 and (e.s['tipo'] in JUNTO_DO_TITULO or (e.s['tipo'] == 'linha' and e.s.get('texto')))]
        if titulos and junto:
            achados.append((('titulo', id(titulos[0])), 'titulo', titulos[0].cena,
                            'O título fica sozinho na tela, como no Isso Virou História: {nomes} entra junto dele. Ponha o '
                            'que entra depois do título sair ("ate" do título), ou tire.', [],
                            {id(e): nome_do_elemento(e) for e in junto}))
    if len(paineis) >= (PAINEIS_DA_HISTORIA if historia else PAINEIS_DEMAIS):
        cena = cena_em(video.L, t)
        achados.append((('lotado', cena), 'lotado', cena,
                        'Painéis demais na tela ao mesmo tempo na cena ' + cena + ': {nomes}. Deixe um de cada vez.',
                        [b for _, b in paineis], {id(e): nome_do_elemento(e) for e, _ in paineis}))
    for e in video.elems:
        if e.s['tipo'] == 'regua' and e.ativo(t) and t >= e.t0 + e.s.get('dur', 1.2):
            (x0, y0), (x1, y1) = video.mapa.para_tela(cx, *e.s['de']), video.mapa.para_tela(cx, *e.s['para'])
            tam = math.hypot(x1 - x0, y1 - y0) / ESCALA
            if tam < REGUA_MINIMA:
                achados.append((('regua', id(e)), 'regua', e.cena,
                                f"{nome_do_elemento(e)} tem {int(tam)} px na tela e não se lê: aproxime a câmera, ou mostre a "
                                f"medida num cartão, numa lupa ou num corte.", [], None))
    return achados

def trechos_parados(video, linha):
    """Tarefa 62: os trechos de mais de PARADO_S em que nada entra, sai, muda ou se mexe na tela. Conta a entrada e a
    saída de cada elemento, os eventos (a cor que troca, o lago que encolhe), as partes do esquema, a linha se desenhando,
    o retrato andando e a câmera viajando ou seguindo a linha. A legenda e o avanço lento da câmera não contam."""
    faixas = []
    for e in video.elems:
        faixas.append((e.t0, e.t0 + 0.3))
        if e.t1 < linha.total - 0.5:
            faixas.append((e.t1, e.t1 + 0.3))
        for ev in getattr(e, 'eventos', None) or []:
            te = ev.get('_t') if isinstance(ev, dict) else ev[1]
            if te is not None:
                faixas.append((te, te + 0.3))
        for _parte, tp, *_ in getattr(e, 'partes', None) or []:
            faixas.append((tp, tp + 0.3))
        for _fluxo, te, _ in getattr(e, 'fluxos', None) or []:
            faixas.append((te, te + 0.6))
        if isinstance(e, Traco):
            faixas.append((e.t0, e.t0 + e.dur))
        if isinstance(e, Retrato) and e.t_anda is not None:
            faixas.append((e.t_anda, e.t_anda + e.dur_anda))
        if isinstance(e, Pintar) and len(e.lugares) > 1:
            faixas.append((e.t0, e.t0 + e.passo * (len(e.lugares) - 1) + e.entra))
    for i, cid in enumerate(linha.ordem):
        if i in video.viagens:
            sai = min(linha.inicio[cid], video.partida.get(i, linha.inicio[cid]))  # tarefa 88
            faixas.append((sai, sai + video.viagens[i]['dur']))
        if cid in video.globos:
            g = video.globos[cid]
            faixas.append((g['t0'], g['t0'] + g['dur']))
    for s in video.seguidas:
        faixas.append((s['t0'], s['t0'] + s['dur']))
    fim = linha.total - 0.3
    parados, ate = [], 0.0
    for a, b in sorted(faixas):
        if a - ate > PARADO_S and ate < fim:
            parados.append((ate, min(a, fim)))
        ate = max(ate, b)
    if fim - ate > PARADO_S:
        parados.append((ate, fim))
    return [(a, b) for a, b in parados if b - a > PARADO_S]

def revisar(proj, pasta):
    """Folhas de contato de todas as cenas e o relatório do que estraga o vídeo, em quadro-chave/revisao/."""
    global ESCALA, W, H
    ESCALA = 0.5  # basta para ver e medir, e sai rápido
    usar_formato(proj)
    linha = Linha(proj, pasta, teste=True)
    video = Video(proj, linha)
    destino = os.path.join(pasta, 'quadro-chave', 'revisao')
    if os.path.isdir(destino):
        shutil.rmtree(destino, ignore_errors=True)
    os.makedirs(destino, exist_ok=True)
    problemas = {}
    def anotar(chave, tipo, cena, t, texto, nomes=None, instante=False):
        p = problemas.get(chave)
        if p is None:  # "instante" (23/11): só vale no tempo em que foi medido; sem ele, vale para a cena
            p = problemas[chave] = {'tipo': tipo, 'cena': cena, 'de': round(t, 1), 'ate': round(t, 1), 'texto': texto,
                                    'instante': instante, '_nomes': {}}
        p['ate'] = round(t, 1)
        p['_nomes'].update(nomes or {})
    t = 0.0
    while t < linha.total:
        for chave, tipo, cena, texto, _caixas, nomes in checar_instante(video, t):
            anotar(chave, tipo, cena, t, texto, nomes, instante=True)
        t += PASSO_DA_MEDIDA
    for e in video.elems:
        if e.s['tipo'] in PAINEIS and e.s['tipo'] != 'curtir':
            # a sobra do último segundo não conta: o painel que mostra o último número a tempo passa um pouco da cena
            cenas = [c for c in linha.ordem if e.t0 - 0.05 <= linha.inicio[c] < e.t1 - Elemento.MOSTRA] or [e.cena]
            n = len(set(cenas) | {e.cena})
            if n >= CENAS_DEMAIS and e.s['tipo'] == 'esquema':  # tarefa 56: ele atravessa os passos, se cada um acrescenta
                novos = [tp for _, tp, *_ in e.partes] + [te for _, te, _ in e.fluxos]
                paradas = [c for c in cenas if c != e.cena and not any(linha.inicio[c] - 0.05 <= x < linha.fim_cena(c) for x in novos)]
                if paradas:
                    anotar(('demais', id(e)), 'fica_demais', paradas[0], linha.inicio[paradas[0]],
                           f'{nome_do_elemento(e)} fica na tela por {n} cenas e não ganha nada novo em {", ".join(paradas)}. '
                           'Acrescente nessa cena a parte de que a fala trata (com "em" na palavra), ou tire o esquema com "ate".')
                continue
            if n >= CENAS_DEMAIS:
                ultima = cenas[-1]
                anotar(('demais', id(e)), 'fica_demais', e.cena, e.t0,
                       f'{nome_do_elemento(e)} {"ficam" if e.s["tipo"] == "barras" else "fica"} na tela por {n} cenas ({e.cena} a {ultima}). Tire quando o assunto '
                       f'mudar, com "ate" na palavra certa.')
    # tarefa 122j, refeita em 23/11 (o vídeo 14 do Lupa no Mapa: 8 avisos, e nenhum era erro; o Wedson: "não quero que os
    # quadros que sejam certos cheguem com erros"): o tempo e as cenas não dizem se o destaque do mapa ficou demais (a linha
    # errada do vídeo 17 e a certa do 20 têm 20 s e 5 cenas cada). No Atlas 2.0, vira pergunta para a IA, que lê a fala: não
    # é problema, não marca quadro, e o que fica o vídeo inteiro ("fica") entra também
    perguntas = []
    if video.tema == 'atlas2':
        for e in video.elems:
            if e.s['tipo'] not in DESTAQUES_DO_MAPA or e.t0 is None or e.t1 is None:
                continue
            fim = min(e.t1, linha.total)
            cenas = [c for c in linha.ordem if e.t0 - 0.05 <= linha.inicio[c] < fim - Elemento.MOSTRA]
            n = len(set(cenas) | {e.cena})
            if n >= CENAS_DEMAIS and fim - e.t0 >= DESTAQUE_DEMAIS_S:
                ate = 'até o fim do vídeo' if fim >= linha.total - 0.05 else f'até a {(cenas or [e.cena])[-1]}'
                perguntas.append({'cena': e.cena, 'de': round(e.t0, 1), 'ate': round(fim, 1),
                                  'texto': f'{nome_do_elemento(e)}{lugares_do_destaque(e)} fica no mapa por '
                                           f'{fim - e.t0:.0f} s, da {e.cena} {ate} ({n} cenas).'})
    # abertura e fechamento (pedido do Wedson): o gancho na tela nos primeiros segundos; o fim limpo e com algo da última cena
    t, gancho = 0.0, False
    while t <= min(ABERTURA_S, linha.total) and not gancho:
        gancho = any(e != 'legenda' and e.s['tipo'] in PAINEIS for e, _ in video.medir(t)[0])
        t += 0.25
    if not gancho:
        anotar(('abertura',), 'abertura', linha.ordem[0], 0.0,
               f'Nos primeiros {int(ABERTURA_S)} segundos só aparece o mapa: ponha o gancho na tela logo na primeira '
               'palavra (o título com a pergunta, ou o número que surpreende), junto do lugar de que a história fala.')
    # pedido do Wedson (09/11): o vídeo chegava já com os quadrinhos na tela; a abertura é o movimento e o gancho
    primeira = linha.ordem[0]
    fim_abertura = clamp(linha.fim_cena(primeira), ABERTURA_S, ABERTURA_LIMPA_S)
    cheios = {id(e): nome_do_elemento(e) for e in video.elems if e.s['tipo'] in QUADRINHOS and e.t0 < fim_abertura}
    if cheios:
        anotar(('abertura', 'cheia'), 'abertura_cheia', primeira, 0.0,
               'A abertura já chega com {nomes} na tela. Nos primeiros segundos, só o movimento (o mapa ou o globo indo '
               'até o lugar) e o gancho em título ou faixa; os painéis entram depois da frase do gancho.', cheios)
    # Short 07: a câmera no mesmo enquadramento de 12 a 35 s
    grupo = [primeira]
    def camera_parada(grupo):
        dur = linha.fim_cena(grupo[-1]) - linha.inicio[grupo[0]]
        if dur > CAMERA_PARADA_S:
            anotar(('camera', grupo[0]), 'camera_parada', grupo[0], linha.inicio[grupo[0]],
                   f'A câmera fica no mesmo enquadramento por {int(dur)} s ({grupo[0]} a {grupo[-1]}) e o vídeo parece '
                   f'parado. Mude o enquadramento a cada 8 a 12 s seguindo a história: aproxime o lugar de que a cena fala, '
                   f'ou afaste para mostrar o caminho.')
    for i, cid in enumerate(linha.ordem[1:], 1):
        if video.cams[i] == video.cams[i - 1] and cid not in video.globos:
            grupo.append(cid)
        else:
            camera_parada(grupo)
            grupo = [cid]
    camera_parada(grupo)
    # 12/11 (pedido do Wedson no El Niño refeito: "um bugzinho de tempo quando fala 'e a costa seca'"; o rótulo "mar frio"
    # entrou em "costa"): o rótulo e a etiqueta entram na palavra que nomeiam. Texto com número fica de fora ("27 anos" é
    # falado "vinte e sete anos"), e o que não aparece na fala da cena também.
    def nome_da_palavra(p):
        return re.sub(r'[^a-z0-9]', '', chave_de_nome(p))
    for e in video.elems:
        if e.s['tipo'] not in ('rotulo', 'etiqueta') or e.t0 is None:
            continue
        texto = ' '.join(str(e.s.get(k) or '') for k in ('texto', 'complemento')).strip()
        if not texto or re.search(r'\d', texto):
            continue
        nomes = {nome_da_palavra(p) for p in texto.split() if len(nome_da_palavra(p)) >= 4}
        ditas = [(w, s) for w, s, _f in linha.palavras.get(e.cena, []) if nome_da_palavra(w) in nomes]
        if not ditas:
            continue
        dita, quando = min(ditas, key=lambda ws: abs(ws[1] - e.t0))
        if abs(e.t0 - quando) > SINCRONIA_DO_TEXTO_S:
            anotar(('sincronia', id(e)), 'fora_de_tempo', e.cena, e.t0,
                   f'{nome_do_elemento(e)} "{texto}" entra {abs(e.t0 - quando):.1f} s {"depois" if e.t0 > quando else "antes"} '
                   f'de a voz dizer "{dita.strip(".,;:!?")}", a palavra de que ele fala. Ponha o "em" nessa palavra '
                   f'(":{nome_da_palavra(dita)}"), para ele entrar junto com a fala.')
    # tarefa 62 (pedido do Wedson em 11/11: "muitas animações, várias variações, sincronia, fluidez"): no GeoGlobeTales algo
    # entra ou se mexe a cada 1 ou 2 segundos. No Atlas, o trecho maior que PARADO_S sem nada novo volta para a IA.
    if video.tema in ATLAS:
        for a, b in trechos_parados(video, linha):
            cid = linha.ordem[video.cena_de(a + 0.05)]
            anotar(('parado', round(a, 1)), 'parado', cid, a,
                   f'De {a:.1f} s a {b:.1f} s ({b - a:.1f} s) nada novo entra nem se mexe na tela, e o vídeo parece parado. '
                   'No Atlas, algo muda a cada 1 ou 2 segundos, na palavra que a fala diz: o país pintado, a linha andando, '
                   'um ícone, um rótulo, uma etiqueta, a figurinha, ou a câmera indo ao ponto de que a fala trata.')
            problemas[('parado', round(a, 1))]['ate'] = round(b, 1)
    # tarefa 56, Short 17: dos 5 s em diante, a porta, o ingresso e o fluxo do Coliseu ficaram em título, cartão e texto.
    # A cena do meio (nem o gancho, nem o fecho) que só mostra texto sobre o mapa volta para a IA desenhar o que a fala conta.
    for cid in linha.ordem[1:-1]:
        a, b = linha.inicio[cid], linha.fim_cena(cid)
        if b <= EXPLICACAO_DESDE_S or b - a < CENA_CURTA_S or cid in video.globos:
            continue
        na_tela = [e for e in video.elems if e.t0 < b - 0.3 and e.t1 > a + 0.3]
        if not [e for e in na_tela if e.s['tipo'] not in SO_TEXTO]:
            textos = {id(e): nome_do_elemento(e) for e in na_tela}
            anotar(('so_texto', cid), 'so_texto', cid, a,
                   f'Na cena {cid} a explicação fica só no texto' + (' ({nomes})' if textos else '') + ', sem desenho. '
                   'Desenhe o que a fala conta: o funcionamento num "esquema" (as partes entrando na palavra e o fluxo '
                   'andando), o lugar numa "lupa", o relevo num "corte", o caminho numa "linha"; o texto só dá nome ao desenho.',
                   textos)
    ultima = linha.ordem[-1]
    t_fim = max(linha.inicio[ultima], linha.total - 0.2)
    velhos = {id(e): nome_do_elemento(e) for e, _ in video.medir(t_fim)[0]
              if e != 'legenda' and e.s['tipo'] in PAINEIS and e.cena != ultima}
    if velhos:
        anotar(('fechamento', 'velhos'), 'fechamento', ultima, t_fim,
               'O vídeo termina com {nomes} de cenas anteriores na tela. A última cena tem de terminar limpa.', velhos)
    if not any(e.cena == ultima for e in video.elems):
        anotar(('fechamento', 'vazio'), 'fechamento', ultima, linha.inicio[ultima],
               f'A última cena ({ultima}) não mostra nada dela: feche com o número ou a imagem final da história.')
    for cid, ref in sorted(AVISOS_DE_TEMPO):
        anotar(('palavra', cid, ref), 'palavra', cid, linha.inicio.get(cid, 0),
               f'"{ref}" na cena {cid}: essa palavra não está no "texto" da cena, então o elemento entra no começo da cena, '
               f'fora de sincronia. Use uma palavra que a cena fala.')
    # tarefa 122 (21/11, o vídeo 20 do Lupa no Mapa): no Atlas 2.0, a viagem longa que ainda anda quando a informação do
    # mapa da cena entra volta para a IA abrir espaço no começo da cena
    if video.tema == 'atlas2':
        com_seguir = {e.cena for e in video.elems if isinstance(e, Traco) and e.s.get('seguir')}
        for i, cid in enumerate(linha.ordem[1:], 1):
            g = video.globos.get(cid)
            if cid in com_seguir or linha.ordem[i - 1] in com_seguir or not (g or i in video.viagens):
                continue
            if g:
                chega, dist = g['t0'] + g['dur'], g.get('distancia', 0.0)
            else:
                chega = video.partida.get(i, linha.inicio[cid]) + video.viagens[i]['dur']
                dist = distancia_no_mapa(video.cams[i - 1], video.cams[i])
            cedo = [e for e in video.elems if e.cena == cid and not video.preso_na_tela(e) and e.t0 < chega - 0.05]
            if dist < VIAGEM_LONGA_GRAUS or not cedo:
                continue
            e = min(cedo, key=lambda x: x.t0)
            precisa = GLOBO_MINIMO_S if g else minimo_da_viagem(dist)
            anotar(('viagem', cid), 'viagem_andando', cid, e.t0,
                   f'A câmera viaja {dist:.0f}° até a cena {cid} e ainda está andando quando {nome_do_elemento(e)} entra '
                   f'({chega - e.t0:.1f} s antes de ela chegar). Ponha o "em" dele uma ou duas palavras depois: a viagem '
                   f'longa precisa de uns {precisa:.1f} s sem informação nova no mapa para afastar e chegar.', instante=True)
            problemas[('viagem', cid)]['ate'] = round(chega, 1)  # 23/11: depois que a câmera chega, o quadro está certo
    # folhas de contato: cada cena no meio e perto do fim, com o que a conferência acusa marcado em vermelho
    momentos = []
    for cid in linha.ordem:
        a, b = linha.inicio[cid], linha.fim_cena(cid)
        if b - a >= 1.6:
            momentos.append((cid, a + (b - a) * 0.5))
        momentos.append((cid, max(a, b - 0.3)))
    por_folha = FOLHA_COLUNAS * FOLHA_LINHAS
    mw, mh = MINIATURA; margem, faixa = 16, 44
    rotulo = ImageFont.truetype(os.path.join(FONTES, 'Montserrat-ExtraBold.ttf'), 26)
    folhas = []
    # tarefa 122 (pedido do Wedson em 21/11: "eu quero que apareça todos os quadros [...] e os que tiver estranho [...] ele
    # marca qual que é"): cada quadro também solto, para a aba Quadro-chave mostrar, com a cena, o segundo e a marca
    os.makedirs(os.path.join(destino, 'quadros'), exist_ok=True)
    soltos = []
    for f0 in range(0, len(momentos), por_folha):
        grupo = momentos[f0:f0 + por_folha]
        folha = Image.new('RGB', (FOLHA_COLUNAS * mw + (FOLHA_COLUNAS + 1) * margem,
                                  FOLHA_LINHAS * (mh + faixa) + (FOLHA_LINHAS + 1) * margem), (24, 18, 14))
        df = ImageDraw.Draw(folha)
        for i, (cid, tq) in enumerate(grupo):
            progresso('quadros', feito=f0 + i, total=len(momentos))
            mini = video.quadro(tq).resize((mw, mh), Image.LANCZOS)
            dm = ImageDraw.Draw(mini)
            esc = mw / BASE_W
            marcado = False
            for _ch, _tipo, _c, _txt, caixas, _nomes in checar_instante(video, tq):
                for (x0, y0, x1, y1) in caixas:
                    dm.rectangle((x0 * esc, y0 * esc, x1 * esc, y1 * esc), outline=(230, 30, 30), width=3)
                    marcado = True
            solto = f'quadros/{len(soltos) + 1:03d}_{cid}_{tq:05.1f}s.jpg'
            mini.convert('RGB').save(os.path.join(destino, *solto.split('/')), quality=85)
            soltos.append({'arquivo': solto, 'cena': cid, 't': round(tq, 1), 'marcado': marcado})
            col, lin = i % FOLHA_COLUNAS, i // FOLHA_COLUNAS
            x = margem + col * (mw + margem); y = margem + lin * (mh + faixa + margem)
            df.text((x, y + faixa / 2), f'{cid} · {tq:.1f} s'.replace('.', ','), font=rotulo, fill=(255, 214, 77), anchor='lm')
            folha.paste(mini, (x, y + faixa))
        nome = f'folha_{len(folhas) + 1:02d}.jpg'
        folha.save(os.path.join(destino, nome), quality=85)
        folhas.append(nome)
    for p in problemas.values():
        nomes = list(p.pop('_nomes').values())
        if nomes:
            p['texto'] = p['texto'].replace('{nomes}', ', '.join(nomes[:-1]) + ' e ' + nomes[-1] if len(nomes) > 1 else nomes[0])
    lista = sorted(problemas.values(), key=lambda p: (p['de'], p['cena']))
    json.dump({'duracao': round(linha.total, 1), 'cenas': len(linha.ordem), 'folhas': folhas, 'quadros': soltos,
               'problemas': lista, 'perguntas': perguntas},
              open(os.path.join(destino, 'relatorio.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    progresso('quadros', feito=len(momentos), total=len(momentos))
    progresso('pronto', arquivo=destino, problemas=len(lista), folhas=len(folhas))
    log(f'Revisão: {len(folhas)} folhas e {len(lista)} problemas em {destino}')

def opcao(args, nome):
    if nome not in args:
        return None
    i = args.index(nome)
    if i + 1 >= len(args):
        die(f'Falta o valor de {nome}.')
    return args[i + 1]

def main():
    global ESCALA, W, H, PROGRESSO, ICONES_DO_VIDEO
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    PROGRESSO = '--progresso-json' in args
    pasta = os.path.abspath(args[0])
    ICONES_DO_VIDEO = os.path.join(pasta, 'icones')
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
    ref_da_capa = opcao(args, '--capa')
    if ref_da_capa:
        desenhar_capa(proj, pasta, ref_da_capa); return
    if '--revisao' in args:
        revisar(proj, pasta); return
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
    ESCALA = escala
    usar_formato(proj)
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
