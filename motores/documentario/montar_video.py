#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monta o vídeo a partir do projeto.json, das narrações da pasta audio/ e das
imagens do Wikimedia Commons (baixadas automaticamente).

Uso:
  python montar_video.py "pasta do vídeo"                  monta o vídeo completo em 1080p
  python montar_video.py "pasta do vídeo" --imagens        só baixa as imagens e gera a capa
  python montar_video.py "pasta do vídeo" --quadro-chave   baixa as imagens e gera quadro-chave/capa.jpg
                                                           e quadro-chave/grade.jpg (todas as imagens)
  python montar_video.py "pasta do vídeo" --rapido         versão de teste em 720p, bem mais rápida
  python montar_video.py "pasta do vídeo" --cpu            não usa a placa de vídeo NVIDIA
  python montar_video.py "pasta do vídeo" --teste          sem internet nem VoiceStudio: imagens de exemplo,
                                                           narração muda com tempo estimado e CPU
  python montar_video.py "pasta do vídeo" --progresso-json além do log, eventos "@@ {json}" para o painel
Sem a pasta, usa a pasta atual.

O botão de like (opcional): "curtir": {"secao": "03", "em": "like"} no projeto.json, com "em" a palavra do like como está
na narração da seção. Entra no instante da palavra (o tempo vem da transcrição do VoiceStudio; sem ele, é estimado).

Precisa de: Python 3.9+, FFmpeg instalado (o ffprobe é opcional) e Pillow (pip install pillow).
"""
import sys as _sys
# 11/11: a saída do motor é sempre UTF-8, que é como o painel lê. No Windows, a saída por cano usava o padrão antigo (cp1252),
# e o caminho com emoji ("a pé 🚶🌍") derrubava o motor no fim do quadro-chave; rodando pelo terminal, vale o mesmo.
for _fluxo in (_sys.stdout, _sys.stderr):
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
import argparse
import concurrent.futures as cf
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
sys.path.insert(0, str(MOTOR.parent))
import marca_dagua  # noqa: E402  (tarefa 41: a marca d'água do canal, a mesma dos três motores)
FONTE_PAINEL = MOTOR.parent / "mapa" / "fontes" / "Montserrat-Black.ttf"  # fonte que vem com o painel
POLEGAR = MOTOR.parent / "mapa" / "assets" / "icones" / "thumb-up.png"  # o do botão de like (game-icons.net, CC BY 3.0)
SONS = MOTOR.parent / "mapa" / "assets" / "sfx"  # o pop da entrada e o tique do clique, os mesmos do mapa
UA = "FabricaDeNichos-MontagemDeVideo/1.0 (uso pessoal)"
API = "https://commons.wikimedia.org/w/api.php"
AUDIO_EXT = (".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac", ".opus")

# Definidos em main() a partir da pasta do vídeo e das opções
BASE = Path.cwd()        # pasta do vídeo (projeto.json, narracao/, audio/, musica/)
AUDIO = BASE / "audio"   # narração; no modo de teste, uma pasta dentro de _teste/_montagem
SAIDA = BASE            # onde saem os arquivos prontos; no modo de teste, a subpasta _teste
TESTE = False
PROGRESSO = False


# ---------------------------------------------------------------- utilidades

def log(msg=""):
    print(msg, flush=True)


def progresso(fase, **dados):
    """Evento para o painel: uma linha '@@ ' + JSON. Só sai com --progresso-json."""
    if PROGRESSO:
        print("@@ " + json.dumps({"fase": fase, **dados}, ensure_ascii=False, default=str), flush=True)


def die(msg):
    print("\nERRO: " + msg, file=sys.stderr)
    progresso("erro", mensagem=msg)
    sys.exit(1)


def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("Comando falhou:\n" + " ".join(map(str, cmd)) + "\n\n" + r.stderr[-4000:])
    return r.stdout


def _info_ffmpeg(path):
    """Saída do `ffmpeg -i`, que traz duração e tamanho quando o ffprobe não está instalado."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, encoding="utf-8", errors="replace")
    return r.stderr


def tamanho(path):
    """(largura, altura) da imagem ou do vídeo."""
    if shutil.which("ffprobe"):
        out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                   "-of", "default=nw=1:nk=1", path]).split()
        return int(out[0]), int(out[1])
    m = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", _info_ffmpeg(path))
    if not m:
        raise RuntimeError(f"Não consegui ler o tamanho de {path}")
    return int(m.group(1)), int(m.group(2))


def duration(path):
    if shutil.which("ffprobe"):
        out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                   "-of", "default=nw=1:nk=1", path])
        return float(out.strip())
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", _info_ffmpeg(path))
    if not m:
        raise RuntimeError(f"Não consegui ler a duração de {path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def slug(title):
    stem, ext = os.path.splitext(title)
    ascii_ = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", ascii_).strip("_")[:60]
    h = hashlib.md5(title.encode("utf-8")).hexdigest()[:6]
    ext = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".gif") else ".jpg"
    return f"{s}_{h}{ext}"


class PausaLonga(Exception):
    """O servidor pediu uma pausa maior do que vale a pena esperar agora."""


def http_get(url, tries=6, max_espera=45):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (403, 404):
                raise
            if e.code == 429:
                try:
                    espera = int(e.headers.get("Retry-After") or 30)
                except ValueError:
                    espera = 30
                if espera > max_espera or k >= 2:
                    raise PausaLonga(espera) from e
                espera = max(espera, 15)
                log(f"    (o Wikimedia pediu uma pausa; esperando {espera}s e tentando de novo)")
                time.sleep(espera)
            else:
                time.sleep(3 * (k + 1))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (k + 1))
    raise last


def url_miniatura(original, largura_original):
    """URL de miniatura num tamanho padrão do Wikimedia (o servidor limita downloads do arquivo original)."""
    original = original.split("?")[0]
    alvo = next((s for s in (1920, 1280, 960) if s < largura_original), None)
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/([0-9a-f]/[0-9a-f]{2})/([^/]+)$", original)
    if not alvo or not m:
        return original
    base, pasta, nome = m.groups()
    return f"{base}/thumb/{pasta}/{nome}/{alvo}px-{nome}"


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def ts(seg):
    seg = int(seg)
    h, m, s = seg // 3600, (seg % 3600) // 60, seg % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


# ------------------------------------------------------------------ imagens

def titulos_das_imagens(cfg):
    titulos = []
    for sec in cfg["secoes"]:
        for t in sec["imagens"]:
            if t not in titulos:
                titulos.append(t)
    capa_t = cfg.get("capa", {}).get("imagem")
    if capa_t and capa_t not in titulos:
        titulos.append(capa_t)
    return titulos


def imagens_de_teste(cfg, pasta_img):
    """Modo de teste: uma imagem de exemplo por título, desenhada aqui, sem internet."""
    from PIL import Image, ImageDraw
    pasta_img.mkdir(parents=True, exist_ok=True)
    titulos = titulos_das_imagens(cfg)
    for i, t in enumerate(titulos):
        dest = pasta_img / slug(t)
        if not dest.exists():
            img = Image.new("RGB", (1600, 1000), (40 + 50 * (i % 4), 60 + 30 * (i % 3), 90 + 40 * (i % 2)))
            d = ImageDraw.Draw(img)
            for k in range(0, 1600, 80):
                d.line([(k, 0), (k + 500, 1000)], fill=(230, 220, 200), width=6)
            d.text((60, 60), t, fill=(255, 255, 255))
            img.save(dest, quality=90)
        progresso("imagens", feito=i + 1, total=len(titulos))
    log(f"Imagens de teste prontas: {len(titulos)}.")
    return {t: {"autor": "imagem de teste", "licenca": "teste", "pagina": ""} for t in titulos}


def baixar_imagens(cfg, pasta_img):
    if TESTE:
        return imagens_de_teste(cfg, pasta_img)
    pasta_img.mkdir(exist_ok=True)
    titulos = titulos_das_imagens(cfg)

    cred_path = BASE / "creditos.json"
    creditos = json.loads(cred_path.read_text(encoding="utf-8")) if cred_path.exists() else {}
    faltando = [t for t in titulos if not (pasta_img / slug(t)).exists() or t not in creditos]

    if faltando:
        log(f"Consultando {len(faltando)} imagens no Wikimedia Commons...")
        info = {}
        for i in range(0, len(faltando), 40):
            bloco = faltando[i:i + 40]
            params = {
                "action": "query", "format": "json", "prop": "imageinfo",
                "iiprop": "url|size|extmetadata",
                "iiextmetadatafilter": "LicenseShortName|Artist",
                "titles": "|".join("File:" + t for t in bloco),
            }
            try:
                data = json.loads(http_get(API + "?" + urllib.parse.urlencode(params)).decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                log(f"  Aviso: não consegui consultar o Commons ({e}).")
                continue
            volta = {n["to"]: n["from"] for n in data.get("query", {}).get("normalized", [])}
            for p in data.get("query", {}).get("pages", {}).values():
                titulo = volta.get(p["title"], p["title"]).split(":", 1)[1]
                ii = (p.get("imageinfo") or [None])[0]
                if not ii:
                    continue
                em = ii.get("extmetadata", {})
                info[titulo] = {
                    "url": url_miniatura(ii.get("url", ""), int(ii.get("width") or 0)),
                    "autor": strip_html(em.get("Artist", {}).get("value", ""))[:120] or "autor desconhecido",
                    "licenca": strip_html(em.get("LicenseShortName", {}).get("value", "")) or "ver página",
                    "pagina": ii.get("descriptionurl", ""),
                }
        pausado = False
        for n, t in enumerate(faltando, 1):
            progresso("imagens", feito=n - 1, total=len(faltando), mensagem=t)
            dest = pasta_img / slug(t)
            meta = info.get(t)
            if meta:
                creditos[t] = {k: meta[k] for k in ("autor", "licenca", "pagina")}
            if dest.exists() or pausado:
                continue
            if not meta or not meta.get("url"):
                log(f"  Aviso: imagem não encontrada no Commons: {t}")
                continue
            try:
                dest.write_bytes(http_get(meta["url"]))
                log(f"  baixada: {t}")
            except PausaLonga as e:
                pausado = True
                log(f"  O Wikimedia pediu uma pausa longa ({e.args[0]}s). Sigo com as imagens que já baixaram; "
                    "as que faltam ficam para depois (rode BAIXAR_IMAGENS.bat mais tarde e monte de novo).")
            except Exception as e:  # noqa: BLE001
                log(f"  Aviso: falha ao baixar {t}: {str(e)[:120]}")
            time.sleep(1.5)
        cred_path.write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = [t for t in titulos if (pasta_img / slug(t)).exists()]
    log(f"Imagens prontas: {len(ok)} de {len(titulos)}.")
    progresso("imagens", feito=len(ok), total=len(titulos))
    return creditos


# -------------------------------------------------------------------- capa

FONTES = [
    "C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    str(FONTE_PAINEL),
]


def gerar_capa(cfg, pasta_img, destino=None):
    capa = cfg.get("capa")
    if not capa:
        return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        log("Capa não gerada: instale o Pillow com  pip install pillow  e rode de novo.")
        return
    src = pasta_img / slug(capa["imagem"])
    if not src.exists():
        log("Capa não gerada: a imagem da capa não foi baixada.")
        return
    W, H = 1280, 720
    img = Image.open(src).convert("RGB")
    esc = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)
    x = (img.width - W) // 2
    y = int((img.height - H) * 0.25)  # puxa para o terço de cima, onde costumam estar os rostos
    img = img.crop((x, y, x + W, y + H))

    sombra = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sombra)
    for i in range(H // 2):
        d.line([(0, H - i), (W, H - i)], fill=int(190 * (1 - i / (H / 2))))
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, sombra)

    fonte_path = capa.get("fonte") or next((f for f in FONTES if Path(f).exists()), None)
    draw = ImageDraw.Draw(img)

    def caber(texto, alvo, max_size):
        size = max_size
        while size > 20:
            f = ImageFont.truetype(fonte_path, size) if fonte_path else ImageFont.load_default()
            if draw.textlength(texto, font=f) <= alvo:
                return f
            size -= 4
        return f

    l1, l2 = capa.get("linha1", ""), capa.get("linha2", "")
    f1, f2 = caber(l1, W - 80, 120), caber(l2, W - 80, 150)
    h2 = f2.size if hasattr(f2, "size") else 60
    y2 = H - 40 - h2
    y1 = y2 - 20 - (f1.size if hasattr(f1, "size") else 50)
    for texto, f, yy, cor in ((l1, f1, y1, (255, 255, 255)), (l2, f2, y2, (255, 212, 0))):
        largura = draw.textlength(texto, font=f)
        draw.text(((W - largura) / 2, yy), texto, font=f, fill=cor, stroke_width=8, stroke_fill=(0, 0, 0))
    destino = destino or SAIDA / "capa.jpg"
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, quality=92)
    log(f"Capa gerada: {destino.relative_to(BASE)}")
    return destino


def gerar_grade(cfg, pasta_img, destino):
    """Quadro-chave: todas as imagens escolhidas numa grade, com o número da parte, para conferir o estilo."""
    from PIL import Image, ImageDraw, ImageFont
    itens = []
    for sec in cfg["secoes"]:
        for t in sec["imagens"]:
            if (sec["id"], t) not in itens:
                itens.append((sec["id"], t))
    faltando = [t for _, t in itens if not (pasta_img / slug(t)).exists()]
    if len(faltando) == len(itens):
        die("Nenhuma imagem baixada para montar o quadro-chave. Rode de novo daqui a alguns minutos.")
    if faltando:
        log(f"Aviso: {len(faltando)} imagem(ns) ainda não baixaram e aparecem vazias na grade.")
        progresso("aviso", mensagem=f"{len(faltando)} imagem(ns) ainda não baixaram", faltando=faltando)
    tw, th, gap, cols = 320, 180, 8, min(4, len(itens))
    linhas = (len(itens) + cols - 1) // cols
    grade = Image.new("RGB", (cols * tw + (cols + 1) * gap, linhas * (th + 24) + (linhas + 1) * gap), (17, 17, 19))
    d = ImageDraw.Draw(grade)
    fonte = ImageFont.truetype(str(FONTE_PAINEL), 14) if FONTE_PAINEL.exists() else ImageFont.load_default()
    for i, (sid, t) in enumerate(itens):
        x = gap + (i % cols) * (tw + gap)
        y = gap + (i // cols) * (th + 24 + gap)
        if t in faltando:
            d.rectangle((x, y, x + tw - 1, y + th - 1), fill=(34, 34, 40), outline=(240, 86, 106), width=2)
            d.text((x + 12, y + th // 2 - 8), "não baixou", font=fonte, fill=(240, 86, 106))
        else:
            img = Image.open(pasta_img / slug(t)).convert("RGB")
            esc = max(tw / img.width, th / img.height)
            img = img.resize((max(tw, round(img.width * esc)), max(th, round(img.height * esc))), Image.LANCZOS)
            x0, y0 = (img.width - tw) // 2, (img.height - th) // 2
            grade.paste(img.crop((x0, y0, x0 + tw, y0 + th)), (x, y))
        d.text((x, y + th + 4), f"parte {sid} · {t[:38]}", font=fonte, fill=(157, 157, 168))
    destino.parent.mkdir(parents=True, exist_ok=True)
    grade.save(destino, quality=90)
    log(f"Grade do quadro-chave: {destino.relative_to(BASE)} ({len(itens)} imagens)")
    return destino, faltando


# ----------------------------------------------------------------- áudio

VOICESTUDIO = "http://127.0.0.1:3900"


def vs_request(path, payload=None, timeout=60):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(VOICESTUDIO + path, data=data, headers=headers)
    with opener.open(req, timeout=timeout) as r:
        return r.read()


def narracao_de_teste(cfg):
    """Modo de teste: um WAV mudo por parte, com a duração estimada pelas palavras (sem VoiceStudio)."""
    import wave
    AUDIO.mkdir(parents=True, exist_ok=True)
    ppm = float(cfg.get("palavras_por_minuto", 170))
    for i, sec in enumerate(cfg["secoes"], 1):
        destino = AUDIO / f"{sec['id']}.wav"
        if destino.exists():
            continue
        texto = (BASE / sec["texto"]).read_text(encoding="utf-8").strip()
        if len(texto) > 4000:
            die(f"O texto da parte {sec['id']} passa de 4.000 caracteres; divida em duas partes no projeto.json.")
        segundos = max(1.5, len(texto.split()) / ppm * 60)
        with wave.open(str(destino), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(b"\x00\x00" * int(segundos * 24000))
        progresso("narracao", feito=i, total=len(cfg["secoes"]))
    log("Narração de teste (muda) pronta.")


def para_a_voz(texto, pronuncia):
    """O texto como a voz lê: cada nome do "pronuncia" do projeto ({"Arles": "Árlis"}) trocado pela grafia de pronúncia,
    palavra inteira (a mesma troca do motor do mapa e da conferência). O texto da parte fica com a grafia certa."""
    for certo, como_le in (pronuncia or {}).items():
        texto = re.sub(r"(?<!\w)" + re.escape(certo) + r"(?!\w)", como_le, texto, flags=re.IGNORECASE)
    return texto


def gerar_narracao(cfg):
    """Gera no VoiceStudio (API local) os áudios das partes que ainda não existem em audio/."""
    if TESTE:
        return narracao_de_teste(cfg)
    voz = cfg.get("voz")
    if not voz:
        return
    pasta = AUDIO
    pasta.mkdir(exist_ok=True)
    existentes = [p for p in pasta.iterdir() if p.suffix.lower() in AUDIO_EXT and not p.stem.startswith("_")]
    def tem(sec):
        return any(re.match(rf"^{sec['id']}(\D|$)", p.stem) for p in existentes)
    faltam = [s for s in cfg["secoes"] if not tem(s)]
    if not faltam:
        return
    if existentes and len(faltam) == len(cfg["secoes"]):
        return  # o usuário colocou a narração inteira num arquivo só
    try:
        vs_request("/health", timeout=5)
    except Exception:  # noqa: BLE001
        die("O VoiceStudio não está respondendo. Abra o VoiceStudio, espere aparecer 'Motor pronto' "
            "em Configurações > API do VoiceStudio e rode de novo.")
    log(f"Gerando a narração no VoiceStudio com a voz '{voz.get('nome', voz['perfil'])}' ({len(faltam)} partes)...")
    for n, sec in enumerate(faltam, 1):
        progresso("narracao", feito=n - 1, total=len(faltam), mensagem=f"parte {sec['id']}")
        texto = para_a_voz((BASE / sec["texto"]).read_text(encoding="utf-8").strip(), cfg.get("pronuncia"))
        if len(texto) > 4000:
            die(f"O texto da parte {sec['id']} passa de 4.000 caracteres; divida em duas partes no projeto.json.")
        payload = {
            "model": voz.get("modelo", "omnivoice"), "input": texto, "voice": voz["perfil"],
            "response_format": "wav", "language": voz.get("idioma", "pt"), "speed": voz.get("velocidade", 1.0),
        }
        if voz.get("num_step"):
            payload["num_step"] = voz["num_step"]
        t = time.time()
        try:
            audio = vs_request("/v1/audio/speech", payload, timeout=1800)
        except urllib.error.HTTPError as e:
            die(f"O VoiceStudio recusou a parte {sec['id']}: {e.code} {e.read()[:300].decode('utf-8', 'replace')}")
        tmp = pasta / f"_gerando_{sec['id']}.wav"
        tmp.write_bytes(audio)
        tmp.replace(pasta / f"{sec['id']}.wav")
        log(f"  parte {sec['id']} pronta ({duration(pasta / (sec['id'] + '.wav')):.0f}s de áudio, gerada em {time.time() - t:.0f}s)")


def achar_audios(cfg):
    pasta = AUDIO
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = [p for p in pasta.iterdir() if p.suffix.lower() in AUDIO_EXT and not p.stem.startswith("_")]
    por_secao = {}
    for sec in cfg["secoes"]:
        cands = [p for p in arquivos if re.match(rf"^{sec['id']}(\D|$)", p.stem)]
        if cands:
            por_secao[sec["id"]] = sorted(cands)[0]
    if len(por_secao) == len(cfg["secoes"]):
        return "secoes", por_secao
    unico = [p for p in arquivos if p not in por_secao.values()]
    if not por_secao and len(unico) == 1:
        return "unico", unico[0]
    faltam = [s["id"] for s in cfg["secoes"] if s["id"] not in por_secao]
    die("Faltam áudios na pasta audio/. Esperado um arquivo por seção, com o nome começando pelo número "
        f"(01.wav, 02.wav...). Faltando: {', '.join(faltam)}.\n"
        "Ou coloque um único arquivo com a narração inteira (ex.: narracao.wav).")


def preparar_narracao(cfg, build):
    modo, achados = achar_audios(cfg)
    pausa = float(cfg.get("pausa_entre_secoes_seg", 0.8))
    pasta = build / "audio"
    pasta.mkdir(parents=True, exist_ok=True)
    duracoes = []
    if modo == "secoes":
        lista = []
        for i, sec in enumerate(cfg["secoes"]):
            pad = 2.5 if i == len(cfg["secoes"]) - 1 else pausa
            out = pasta / f"{sec['id']}.wav"
            run(["ffmpeg", "-y", "-i", achados[sec["id"]], "-af", f"apad=pad_dur={pad}",
                 "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out])
            duracoes.append(duration(out))
            lista.append(f"file '{out.name}'")
        (pasta / "lista.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "lista.txt", "-c", "copy",
             "narracao_completa.wav"], cwd=pasta)
        log("Narração: um áudio por seção.")
    else:
        out = pasta / "narracao_completa.wav"
        run(["ffmpeg", "-y", "-i", achados, "-af", "apad=pad_dur=2.5",
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out])
        total = duration(out)
        palavras = []
        for sec in cfg["secoes"]:
            p = BASE / sec["texto"]
            palavras.append(len(p.read_text(encoding="utf-8").split()) if p.exists() else 1)
        soma = sum(palavras)
        duracoes = [total * w / soma for w in palavras]
        log("Narração: arquivo único; as seções foram divididas pela quantidade de palavras (aproximado).")
    return pasta / "narracao_completa.wav", duracoes


# ------------------------------------------------------------------ vídeo

NVENC = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
         "-spatial-aq", "1"]
NVENC_SIMPLES = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "20", "-b:v", "0"]


def tem_nvenc():
    """Devolve as opções de NVENC que funcionam nesta placa, ou None."""
    for opcoes in (NVENC, NVENC_SIMPLES):
        try:
            run(["ffmpeg", "-hide_banner", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=0.2"]
                + opcoes + ["-pix_fmt", "yuv420p", "-f", "null", "-"])
            return opcoes
        except Exception:  # noqa: BLE001
            continue
    return None


def preparar_still(src, dest, W2, H2):
    if dest.exists():
        return
    w, h = tamanho(src)
    if w / h >= 1.5:
        filtro = f"scale={W2}:{H2}:force_original_aspect_ratio=increase,crop={W2}:{H2}"
        run(["ffmpeg", "-y", "-i", src, "-vf", filtro, "-frames:v", "1", "-q:v", "2", dest])
    else:
        filtro = (f"[0:v]split=2[a][b];"
                  f"[a]scale={W2}:{H2}:force_original_aspect_ratio=increase,crop={W2}:{H2},"
                  f"gblur=sigma=45,eq=brightness=-0.15[bg];"
                  f"[b]scale=-2:{H2}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
        run(["ffmpeg", "-y", "-i", src, "-filter_complex", filtro, "-frames:v", "1", "-q:v", "2", dest])


MOVIMENTOS = [
    ("1+0.10*on/{F}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),          # aproxima
    ("1.10-0.10*on/{F}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),       # afasta
    ("1.08", "(iw-iw/zoom)*on/{F}", "ih/2-(ih/zoom/2)"),                # esquerda -> direita
    ("1.08", "(iw-iw/zoom)*(1-on/{F})", "ih/2-(ih/zoom/2)"),            # direita -> esquerda
]


def render_clip(job):
    still, out, frames, mov, W, H, fps, enc, fade_in, fade_out, botao, marca_png = job
    if out.exists() and out.stat().st_size > 0:
        return out
    z, x, y = (s.format(F=max(frames - 1, 1)) for s in MOVIMENTOS[mov])
    vf = f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={fps},format=yuv420p"
    dur = frames / fps
    fades = ""
    if fade_in:
        fades += ",fade=t=in:st=0:d=1"
    if fade_out:
        fades += f",fade=t=out:st={max(dur - 2, 0):.3f}:d=2"
    tmp = out.with_name(out.stem + ".parcial.mp4")
    if botao is None and marca_png is None:
        run(["ffmpeg", "-y", "-i", still, "-vf", vf + fades, "-frames:v", frames, "-r", fps] + enc + ["-an", tmp])
    else:
        entrada, fc, atual = [], [f"[0:v]{vf}[base]"], "base"
        if botao is not None:  # o botão de like por cima: os quadros dele a partir do quadro `desloc` da cena (negativo: veio da cena anterior)
            quadros, desloc, bx, by = botao
            entrada += (["-itsoffset", f"{desloc / fps:.4f}"] if desloc >= 0 else ["-start_number", str(-desloc)]) \
                + ["-framerate", fps, "-i", quadros / "%03d.png"]
            fc.append(f"[1:v]format=rgba[b];[{atual}][b]overlay={bx}:{by}:eof_action=pass[cb]")
            atual = "cb"
        if marca_png is not None:  # tarefa 41: a marca d'água do canal, por cima de tudo
            n = 1 + (botao is not None)
            entrada += ["-loop", "1", "-i", marca_png]
            fc.append(f"[{n}:v]format=rgba[m];[{atual}][m]overlay=0:0[cm]")
            atual = "cm"
        fc.append(f"[{atual}]format=yuv420p{fades}[v]")
        run(["ffmpeg", "-y", "-i", still] + entrada + ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", frames,
             "-r", fps] + enc + ["-an", tmp])
    tmp.replace(out)
    return out


# ---------------------------------------------------------------- o botão de like (tarefa 31)
# No projeto: "curtir": {"secao": "03", "em": "like"}, com `em` a palavra do like como está na narração dessa seção.
# O botão entra no começo da palavra, com um pop, leva um clique (afunda, volta e fica vermelho, com o som de "tique")
# e sai: o mesmo do elemento `curtir` do mapa, no canto de baixo à direita, acima da legenda, sem tapar o assunto.
CURTIR_DUR, CURTIR_ENTRA, CURTIR_SAI, CURTIR_CLIQUE, CURTIR_APERTO = 1.6, 0.25, 0.25, 0.55, 0.3
CREME = "#fff4dc"
# tarefa 43 (pedido do Wedson: "na hora que pedir o like, pedir para se inscrever também"): depois do clique no CURTIR,
# entra o INSCREVA-SE embaixo dele, leva o próprio clique e vira INSCRITO, como no YouTube. "inscrever": false tira.
INSCRICAO_DUR, INSCRICAO_ENTRA, INSCRICAO_CLIQUE = 2.4, 0.75, 1.25
VERMELHO_DO_YOUTUBE, CINZA_DO_INSCRITO = "#cc1f1f", "#3a3a3a"


def com_inscricao(cfg) -> bool:
    return (cfg.get("curtir") or {}).get("inscrever", True) is not False


def duracao_do_botao(cfg) -> float:
    return INSCRICAO_DUR if com_inscricao(cfg) else CURTIR_DUR


def _sem_acento(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _palavras(texto):
    return re.findall(r"[a-z0-9]+", _sem_acento(texto))


def tempo_da_palavra(res, em):
    """O início, em segundos, da primeira vez que a palavra (ou as palavras) de `em` aparece na transcrição."""
    alvo = _palavras(em)
    ditas = [(_palavras(w.get("word") or ""), w.get("start")) for w in res.get("words") or []]
    ditas = [(p[0], t) for p, t in ditas if p and t is not None]
    for i in range(len(ditas) - len(alvo) + 1):
        if alvo and [p for p, _ in ditas[i:i + len(alvo)]] == alvo:
            return float(ditas[i][1])
    return None


def instante_do_like(cfg, duracoes, build):
    """Em que segundo do vídeo o botão entra, ou None sem botão. O tempo é o da palavra na transcrição do VoiceStudio (a
    mesma das legendas); sem ele, uma estimativa pela posição da palavra no texto. Fica guardado em _montagem."""
    c = cfg.get("curtir")
    if not c:
        return None
    ids = [s["id"] for s in cfg["secoes"]]
    if c.get("secao") not in ids:
        log(f"Aviso: o botão de like aponta para a seção {c.get('secao')}, que não existe. O vídeo sai sem o botão.")
        return None
    i = ids.index(c["secao"])
    sec, inicio = cfg["secoes"][i], sum(duracoes[:i])
    texto = (BASE / sec["texto"]).read_text(encoding="utf-8")
    alvo = " ".join(_palavras(c.get("em", "")))
    achou = re.search(rf"(?<![a-z0-9]){re.escape(alvo)}(?![a-z0-9])", " ".join(_palavras(texto))) if alvo else None
    if not achou:
        log(f"Aviso: a palavra do like (\"{c.get('em', '')}\") não está na narração da seção {sec['id']}. O vídeo sai sem o botão.")
        return None
    modo, achados = achar_audios(cfg)
    audio = achados[sec["id"]] if modo == "secoes" else None
    chave = hashlib.md5(json.dumps([c, str(audio), audio.stat().st_size if audio else 0,
                                    audio.stat().st_mtime_ns if audio else 0, round(duracoes[i], 3)]).encode()).hexdigest()
    guardado = build / "curtir.json"
    limite = max(0.0, sum(duracoes) - duracao_do_botao(cfg) - 0.1)  # o botão inteiro antes do fim do vídeo
    try:
        anterior = json.loads(guardado.read_text(encoding="utf-8"))
        if anterior.get("chave") == chave:
            return min(inicio + float(anterior["t"]), limite)
    except (OSError, ValueError, KeyError):
        pass
    t = None
    if audio and not TESTE:
        try:
            vs_request("/health", timeout=5)
            t = tempo_da_palavra(transcrever(audio, vocabulario(texto)), c["em"])
        except Exception:  # noqa: BLE001 - sem VoiceStudio, vale a estimativa
            t = None
    if t is None:
        fala = duration(audio) if audio else duracoes[i]
        t = fala * achou.start() / max(len(" ".join(_palavras(texto))), 1)
        log("Botão de like: instante estimado pela posição da palavra no texto"
            + ("" if TESTE else " (com o VoiceStudio aberto, ele usa o tempo exato da palavra)") + ".")
    guardado.write_text(json.dumps({"chave": chave, "t": t}), encoding="utf-8")
    return min(inicio + t, limite)


def quadros_do_botao(cfg, build, W, H, fps):
    """Os quadros do botão, em PNG com transparência, e onde colar (x, y). Ficam guardados para a retomada."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    c = cfg["curtir"]
    texto, cor = str(c.get("texto") or "CURTIR")[:20], c.get("cor") or "#a8261f"
    inscrever, dur = com_inscricao(cfg), duracao_do_botao(cfg)
    assinatura = hashlib.md5(json.dumps([texto, cor, W, H, fps, CURTIR_DUR] + ([dur, "inscricao"] if inscrever else []))
                             .encode()).hexdigest()[:8]
    pasta = build / f"curtir_{assinatura}"
    n = round(dur * fps)
    e = H / 1080
    fonte = ImageFont.truetype(str(FONTE_PAINEL), max(12, round(44 * e)))
    mascara = Image.open(POLEGAR).convert("L")
    lado = round(56 * e)
    mascara = mascara.resize((lado, max(1, round(mascara.height * lado / mascara.width))), Image.LANCZOS)
    l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), texto, font=fonte, anchor="lt")
    pad = 20 * e
    h = round(max(mascara.height, b - t) + 2 * pad)
    w = round(pad + mascara.width + pad * 0.6 + (r - l) + pad * 1.4)
    sombra = round(8 * e)

    def pilula(apertado):
        im = Image.new("RGBA", (w + 3 * sombra, h + 3 * sombra), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((sombra * 1.6, sombra * 2.2, w + sombra * 1.6, h + sombra * 2.2), h / 2, fill=(20, 14, 10, 120))
        im = im.filter(ImageFilter.GaussianBlur(sombra * 0.6))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((sombra, sombra, w + sombra, h + sombra), h / 2, fill=cor if apertado else "#2e2219",
                            outline=CREME, width=max(2, round(4 * e)))
        im.paste(CREME if apertado else "#c8962e", (round(sombra + pad), round(sombra + (h - mascara.height) / 2)), mascara)
        d.text((sombra + pad + mascara.width + pad * 0.6 - l, sombra + (h - (b - t)) / 2 - t), texto, font=fonte, fill=CREME,
               anchor="lt")
        return im

    def pilula_da_inscricao(apertado):
        nome = "INSCRITO" if apertado else "INSCREVA-SE"
        li, ti, ri, bi = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), nome, font=fonte, anchor="lt")
        wi = round(pad * 1.4 + (ri - li) + pad * 1.4)
        im = Image.new("RGBA", (wi + 3 * sombra, h + 3 * sombra), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((sombra * 1.6, sombra * 2.2, wi + sombra * 1.6, h + sombra * 2.2), h / 2, fill=(20, 14, 10, 120))
        im = im.filter(ImageFilter.GaussianBlur(sombra * 0.6))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((sombra, sombra, wi + sombra, h + sombra), h / 2,
                            fill=CINZA_DO_INSCRITO if apertado else VERMELHO_DO_YOUTUBE, outline=CREME, width=max(2, round(4 * e)))
        d.text((sombra + pad * 1.4 - li, sombra + (h - (bi - ti)) / 2 - ti), nome, font=fonte, fill=CREME, anchor="lt")
        return im

    normal, apertado = pilula(False), pilula(True)
    inscricao = (pilula_da_inscricao(False), pilula_da_inscricao(True)) if inscrever else None
    largura = max(normal.width, *(i.width for i in inscricao)) if inscricao else normal.width
    altura = normal.height + (round(normal.height * 0.9) if inscricao else 0)  # a inscrição embaixo do curtir
    tela = (round(largura * 1.2), round(altura * 1.2))
    x, y = W - tela[0] - round(48 * e), round(H * 0.80) - tela[1]  # canto de baixo à direita, acima da legenda
    if pasta.is_dir() and len(list(pasta.glob("*.png"))) == n:
        return pasta, n, (x, y)
    pasta.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        tq = i / fps
        alfa = 1 - min(max((tq - (dur - CURTIR_SAI)) / CURTIR_SAI, 0.0), 1.0)
        quadro = Image.new("RGBA", tela, (0, 0, 0, 0))
        # o curtir no meio da tela do botão (sem a inscrição) ou em cima dela (com a inscrição embaixo)
        meio_do_curtir = tela[1] / 2 if not inscricao else tela[1] * normal.height / (2 * altura) + tela[1] * 0.04
        pilulas = [(normal, apertado, 0.0, CURTIR_CLIQUE, meio_do_curtir)]
        if inscricao:
            pilulas.append((inscricao[0], inscricao[1], INSCRICAO_ENTRA, INSCRICAO_CLIQUE,
                            tela[1] - tela[1] * inscricao[0].height / (2 * altura) - tela[1] * 0.04))
        for antes, depois, entra, clique, meio in pilulas:
            te = tq - entra
            if te < 0:
                continue
            k = 1 + (min(te / CURTIR_ENTRA, 1.0) - 1) ** 2 * ((2.2 + 1) * (min(te / CURTIR_ENTRA, 1.0) - 1) + 2.2)  # entra com pop
            kc = (tq - clique) / CURTIR_APERTO
            if 0 <= kc <= 1:  # afunda na primeira metade do clique e passa um pouco do tamanho na volta
                k *= 1 - 0.12 * math.sin(math.pi * kc * 2) if kc < 0.5 else 1 + 0.08 * math.sin(math.pi * (kc - 0.5) * 2)
            if k > 0.02 and alfa > 0.02:
                im = depois if tq >= clique else antes
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
                if alfa < 0.999:
                    im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
                quadro.alpha_composite(im, ((tela[0] - im.width) // 2, max(0, round(meio - im.height / 2))))
        quadro.save(pasta / f"{i:03d}.png")
    return pasta, n, (x, y)


def montar_video(cfg, args, build, pasta_img, duracoes, curtir=None):
    W, H, fps = cfg["formato"]["largura"], cfg["formato"]["altura"], cfg["formato"]["fps"]
    if args.rapido:
        W, H, fps = 1280, 720, 24
    W2, H2 = W * 2, H * 2
    nvenc = None if args.cpu else tem_nvenc()
    nucleos = os.cpu_count() or 4
    if nvenc:
        enc = list(nvenc)
        workers = max(3, min(6, nucleos // 3))
        log(f"Codificação: placa de vídeo NVIDIA (NVENC), {workers} cenas em paralelo.")
    else:
        enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]
        workers = max(1, min(4, nucleos // 4))
        log(f"Codificação: processador (libx264), {workers} cenas em paralelo.")
    enc += ["-pix_fmt", "yuv420p"]

    stills = build / f"stills_{W}x{H}"
    stills.mkdir(parents=True, exist_ok=True)
    marca = marca_dagua.ler(BASE)  # tarefa 41: o @ do canal que o painel deixou na pasta do vídeo
    marca_png = Path(marca_dagua.gravar_png(marca, W, H, build / f"marca_{W}x{H}.png")) if marca else None
    # com marca, as cenas são outras (e sem ela, as já renderizadas continuam valendo)
    assinatura = hashlib.md5((" ".join(enc) + (f"|marca:{marca}" if marca else "")).encode()).hexdigest()[:6]
    clips = build / f"clips_{W}x{H}_{fps}_{assinatura}"
    clips.mkdir(parents=True, exist_ok=True)

    spi = float(cfg.get("segundos_por_imagem", 18))
    jobs, inicio, cap = [], 0.0, []
    total_frames = round(sum(duracoes) * fps)
    botao = None
    if curtir is not None:
        quadros, n_botao, (bx, by) = quadros_do_botao(cfg, build, W, H, fps)
        f0 = max(0, round(curtir * fps))
        botao = (quadros, f0, n_botao, bx, by)
    n = 0
    for si, (sec, D) in enumerate(zip(cfg["secoes"], duracoes)):
        imgs = [t for t in sec["imagens"] if (pasta_img / slug(t)).exists()]
        if len(imgs) < min(3, len(sec["imagens"])):
            die(f"A parte {sec['id']} ficou com só {len(imgs)} imagem(ns) baixada(s). Espere uns minutos e rode "
                "de novo: o script baixa só as que faltam.")
        cap.append((inicio, sec["titulo"]))
        slots = max(min(len(imgs), int(D // 8)), round(D / spi), 1)
        for k in range(slots):
            t = imgs[k % len(imgs)]
            ini = round((inicio + D * k / slots) * fps)
            fim = round((inicio + D * (k + 1) / slots) * fps) if not (si == len(duracoes) - 1 and k == slots - 1) else total_frames
            frames = max(fim - ini, 1)
            still = stills / (Path(slug(t)).stem + ".jpg")
            preparar_still(pasta_img / slug(t), still, W2, H2)
            mov = n % len(MOVIMENTOS)
            primeiro, ultimo = n == 0, (si == len(duracoes) - 1 and k == slots - 1)
            nome = f"{n:04d}_{Path(slug(t)).stem[:30]}_{frames}f_m{mov}{'_in' if primeiro else ''}{'_out' if ultimo else ''}"
            neste = None
            if botao and botao[1] < ini + frames and botao[1] + botao[2] > ini:  # o botão cruza esta cena
                neste = (botao[0], botao[1] - ini, botao[3], botao[4])
                nome += f"_curtir{botao[1] - ini}_{botao[0].name[-8:]}"
            jobs.append((still, clips / f"{nome}.mp4", frames, mov, W, H, fps, enc, primeiro, ultimo, neste, marca_png))
            n += 1
        inicio += D

    pendentes = [j for j in jobs if not (j[1].exists() and j[1].stat().st_size > 0)]
    feitos = len(jobs) - len(pendentes)
    log(f"Renderizando {len(pendentes)} de {len(jobs)} cenas com movimento (pode demorar)...")
    progresso("cenas", feito=feitos, total=len(jobs), retomado=feitos > 0)
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for _ in ex.map(render_clip, pendentes):
            feitos += 1
            progresso("cenas", feito=feitos, total=len(jobs))
            if feitos % 5 == 0 or feitos == len(jobs):
                log(f"  {feitos}/{len(jobs)} cenas prontas")

    lista = clips / "lista.txt"
    lista.write_text("\n".join(f"file '{j[1].name}'" for j in jobs) + "\n", encoding="utf-8")
    sem_audio = build / f"video_sem_audio_{W}x{H}.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "lista.txt", "-c", "copy", sem_audio.resolve()], cwd=clips)
    return sem_audio, cap, jobs, (W, H, fps)


# o pico real do vídeo final abaixo de −1 dBTP, com folga para o AAC (como no motor do mapa, 09/11): a música somada
# depois da voz normalizada podia passar do limite
TETO = "alimiter=limit=0.8:level=disabled"


def mixar(cfg, args, sem_audio, narracao, total, curtir=None):
    musicas = [p for p in (BASE / "musica").glob("*") if p.suffix.lower() in AUDIO_EXT] if (BASE / "musica").exists() else []
    saida = SAIDA / cfg.get("arquivo_saida", "video_final.mp4")
    if args.rapido:
        saida = saida.with_name(saida.stem + "_rapido.mp4")
    voz = "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000"  # como o mapa: o vídeo final fica perto dos -14 LUFS do YouTube
    cmd = ["ffmpeg", "-y", "-i", sem_audio, "-i", narracao]
    fc, falas, entrada = [f"[1:a]{voz}[voz]"], "[voz]", 2
    # tarefa 46: o botão do meio do vídeo pode entrar em silêncio ("som": false no curtir)
    com_som = curtir is not None and (cfg.get("curtir") or {}).get("som", True) is not False
    # tarefa 67 (12/11, os sons novos "em todos"): o botão entra com um dos cliques aprovados pelo Wedson, como no mapa
    pop, pop_inscricao = SONS / "atlas" / "clique" / "02.wav", SONS / "atlas" / "clique" / "04.wav"
    sons = [(pop, curtir, 0.5), (SONS / "tique.wav", curtir + CURTIR_CLIQUE, 0.54)] if com_som else []
    if com_som and com_inscricao(cfg):  # tarefa 43: o pop e o tique do INSCREVA-SE
        sons += [(pop_inscricao, curtir + INSCRICAO_ENTRA, 0.5), (SONS / "tique.wav", curtir + INSCRICAO_CLIQUE, 0.54)]
    sons = [s for s in sons if s[0].is_file()]
    if sons:  # o pop da entrada do botão de like e o tique do clique, por cima da voz, sem mudar o volume dela
        rotulos = []
        for arq, quando, vol in sons:
            cmd += ["-i", arq]
            ms = round(quando * 1000)
            fc.append(f"[{entrada}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms},volume={vol}[s{entrada}]")
            rotulos.append(f"[s{entrada}]")
            entrada += 1
        fc.append(f"[voz]{''.join(rotulos)}amix=inputs={1 + len(rotulos)}:duration=first:dropout_transition=0:normalize=0[falas]")
        falas = "[falas]"
    if musicas:
        vol = float(cfg.get("volume_musica", 0.12))
        cmd += ["-stream_loop", "-1", "-i", musicas[0]]
        fc.append(f"[{entrada}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},afade=t=in:st=0:d=3,"
                  f"afade=t=out:st={max(total - 5, 0):.2f}:d=5[m0]")
        # tarefa 67 (12/11): a música abaixa quando a voz fala e volta nas pausas, como no mapa e no meu material
        fc.append(f"{falas}aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[falas_mix][falas_sc]")
        fc.append("[m0][falas_sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=600[m]")
        fc.append(f"[falas_mix][m]amix=inputs=2:duration=first:dropout_transition=0,volume=2,{TETO}[a]")
        log(f"Música de fundo: {musicas[0].name}")
    else:
        fc.append(f"{falas}{TETO}[a]")
        log("Sem música de fundo (nenhum arquivo na pasta musica/).")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", saida]
    run(cmd)
    return saida


def exportar_premiere(cfg, args, jobs, fmt, narracao, total, cap):
    """Gera timeline_premiere.xml (formato Final Cut Pro XML, que o Premiere importa)."""
    from xml.sax.saxutils import escape
    W, H, fps = fmt
    rate = f"<rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>"

    def uri(p):
        return escape(Path(p).resolve().as_uri().replace("file:///", "file://localhost/", 1))

    def arquivo_audio(fid, path, frames, completo):
        if not completo:
            return f'<file id="{fid}"/>'
        return (f'<file id="{fid}"><name>{escape(Path(path).name)}</name><pathurl>{uri(path)}</pathurl>{rate}'
                f'<duration>{frames}</duration><media><audio><samplecharacteristics><depth>16</depth>'
                f'<samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount>'
                f'</audio></media></file>')

    def nivel(valor):
        return ('<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid>'
                '<effectcategory>audiolevels</effectcategory><effecttype>audiolevels</effecttype>'
                '<mediatype>audio</mediatype><parameter><parameterid>level</parameterid><name>Level</name>'
                f'<valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{valor}</value></parameter>'
                '</effect></filter>')

    total_f = round(total * fps)
    video, t = [], 0
    for i, j in enumerate(jobs):
        clip, frames = j[1], j[2]
        video.append(
            f'<clipitem id="v{i}"><name>{escape(clip.name)}</name><duration>{frames}</duration>{rate}'
            f'<start>{t}</start><end>{t + frames}</end><in>0</in><out>{frames}</out>'
            f'<file id="fv{i}"><name>{escape(clip.name)}</name><pathurl>{uri(clip)}</pathurl>{rate}'
            f'<duration>{frames}</duration><media><video><samplecharacteristics><width>{W}</width>'
            f'<height>{H}</height></samplecharacteristics></video></media></file></clipitem>')
        t += frames

    narr_f = round(duration(narracao) * fps)
    trilha_voz = (f'<clipitem id="a_voz"><name>Narração</name><duration>{narr_f}</duration>{rate}'
                  f'<start>0</start><end>{min(narr_f, total_f)}</end><in>0</in><out>{min(narr_f, total_f)}</out>'
                  f'{arquivo_audio("f_voz", narracao, narr_f, True)}'
                  f'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack></clipitem>')

    trilha_musica = ""
    musicas = [p for p in (BASE / "musica").glob("*") if p.suffix.lower() in AUDIO_EXT] if (BASE / "musica").exists() else []
    if musicas:
        m_f = max(round(duration(musicas[0]) * fps), 1)
        vol = float(cfg.get("volume_musica", 0.12))
        partes, ini, k = [], 0, 0
        while ini < total_f:
            tam = min(m_f, total_f - ini)
            partes.append(f'<clipitem id="a_mus{k}"><name>{escape(musicas[0].name)}</name><duration>{m_f}</duration>{rate}'
                          f'<start>{ini}</start><end>{ini + tam}</end><in>0</in><out>{tam}</out>'
                          f'{arquivo_audio("f_mus", musicas[0], m_f, k == 0)}'
                          f'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>'
                          f'{nivel(vol)}</clipitem>')
            ini += tam
            k += 1
        trilha_musica = "<track>" + "".join(partes) + "</track>"

    marcadores = "".join(f"<marker><name>{escape(titulo)}</name><in>{round(seg * fps)}</in><out>-1</out></marker>"
                         for seg, titulo in cap)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">'
           f'<sequence id="seq1"><name>{escape(cfg["titulo"][:60])}</name><duration>{total_f}</duration>{rate}'
           f'{marcadores}<media><video><format><samplecharacteristics>{rate}<width>{W}</width><height>{H}</height>'
           f'<pixelaspectratio>square</pixelaspectratio></samplecharacteristics></format>'
           f'<track>{"".join(video)}</track></video>'
           f'<audio><track>{trilha_voz}</track>{trilha_musica}</audio></media></sequence></xmeml>\n')
    nome = "timeline_premiere_rapido.xml" if args.rapido else "timeline_premiere.xml"
    (SAIDA / nome).write_text(xml, encoding="utf-8")
    log(f"Timeline para o Premiere: {nome} (não mova a pasta _montagem, o Premiere lê as cenas de lá)")


# ---------------------------------------------------------------- legendas

def transcrever(path, prompt=""):
    """Transcreve um áudio pela API local do VoiceStudio, com o tempo de cada palavra."""
    limite = "----fabrica" + hashlib.md5(str(time.time()).encode()).hexdigest()
    partes = []

    def campo(nome, valor):
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode("utf-8"))

    campo("model", "whisper-1")
    campo("language", "pt")
    campo("response_format", "verbose_json")
    campo("timestamp_granularities[]", "word")
    campo("timestamp_granularities[]", "segment")
    if prompt:
        campo("prompt", prompt)
    partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="{Path(path).name}"\r\n'
                  f'Content-Type: application/octet-stream\r\n\r\n'.encode("utf-8") + Path(path).read_bytes() + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode("utf-8"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(VOICESTUDIO + "/v1/audio/transcriptions", data=b"".join(partes),
                                 headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
    with opener.open(req, timeout=1800) as r:
        return json.loads(r.read().decode("utf-8"))


def vocabulario(texto):
    """Nomes próprios do roteiro, para ajudar a transcrição a acertar a grafia."""
    nomes = []
    for frase in re.split(r"(?<=[.!?:—])\s+", texto):
        for p in frase.split()[1:]:
            p = p.strip(".,;:!?\"'()—")
            if len(p) > 2 and p[0].isupper() and p not in nomes:
                nomes.append(p)
    return ", ".join(nomes)[:200]


def cues_de(res, max_chars=42):
    """Transforma a transcrição em legendas curtas, de uma linha, quebrando na pontuação."""
    palavras = res.get("words") or []
    if not palavras:
        return [(s["start"], s["end"], s["text"].strip()) for s in res.get("segments", []) if s.get("text", "").strip()]
    grupos, atual = [], []
    for w in palavras:
        t = (w.get("word") or "").strip()
        if not t:
            continue
        if t.startswith("-") and atual:
            atual[-1] = (atual[-1][0] + t, atual[-1][1], w["end"])
            continue
        if atual and len(" ".join(x[0] for x in atual) + " " + t) > max_chars:
            grupos.append(atual)
            atual = []
        atual.append((t, w["start"], w["end"]))
        tam = len(" ".join(x[0] for x in atual))
        if (t[-1] in ".?!" and tam >= 12) or (t[-1] in ",;:" and tam >= 26):
            grupos.append(atual)
            atual = []
    if atual:
        grupos.append(atual)
    cues = []
    for i, g in enumerate(grupos):
        ini, fim = g[0][1], g[-1][2] + 0.25
        if i + 1 < len(grupos):
            fim = min(fim, grupos[i + 1][0][1] - 0.02)
        cues.append((ini, max(fim, ini + 0.7), " ".join(x[0] for x in g)))
    return cues


def srt_ts(seg):
    ms = int(round(seg * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def gerar_legendas(cfg, args, duracoes, video):
    opcoes = cfg.get("legendas", {"srt": True, "na_tela": True})
    if not opcoes.get("srt", True):
        return
    if TESTE:
        log("Legendas puladas no modo de teste (precisam da narração de verdade).")
        return
    progresso("legendas", mensagem="Gerando as legendas")
    try:
        vs_request("/health", timeout=5)
    except Exception:  # noqa: BLE001
        log("Legendas não geradas: abra o VoiceStudio e rode  montar_video.py --legendas")
        return
    log("Gerando as legendas a partir da narração (VoiceStudio)...")
    modo, achados = achar_audios(cfg)
    cues = []
    if modo == "secoes":
        inicio = 0.0
        for sec, D in zip(cfg["secoes"], duracoes):
            texto = (BASE / sec["texto"]).read_text(encoding="utf-8")
            for a, b, t in cues_de(transcrever(achados[sec["id"]], vocabulario(texto))):
                cues.append((inicio + a, inicio + b, t))
            inicio += D
            log(f"  legendas da parte {sec['id']} prontas")
    else:
        cues = cues_de(transcrever(achados))
    srt = BASE / "legendas.srt"
    srt.write_text("".join(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(cues, 1)),
                   encoding="utf-8")
    log(f"Legendas: legendas.srt ({len(cues)} falas) — para enviar no YouTube em Legendas > Enviar arquivo.")

    if opcoes.get("na_tela", True) and video.exists():
        nvenc = None if args.cpu else tem_nvenc()
        enc = list(nvenc) if nvenc else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]
        estilo = ("FontName=Arial,FontSize=16,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                  "BorderStyle=1,Outline=1.6,Shadow=0,MarginV=26")
        saida = video.with_name(video.stem + "_legendado.mp4")
        log("Gravando a versão com legenda na tela...")
        run(["ffmpeg", "-y", "-i", video.name, "-vf", f"subtitles=legendas.srt:force_style='{estilo}'"]
            + enc + ["-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", saida.name], cwd=BASE)
        log(f"Versão com legenda na tela: {saida.name}")


def escrever_descricao(cfg, cap, creditos):
    linhas = [cfg["titulo"], ""]
    linhas += [p + "\n" for p in cfg.get("descricao", [])]
    linhas.append("Capítulos:")
    linhas += [f"{ts(t)} {titulo}" for t, titulo in cap]
    linhas.append("")
    if cfg.get("tags"):
        linhas.append("Tags (cole no campo de tags do YouTube):")
        linhas.append(", ".join(cfg["tags"]))
        linhas.append("")
    linhas.append("Imagens: Wikimedia Commons")
    vistos = []
    for sec in cfg["secoes"]:
        for t in sec["imagens"]:
            if t in vistos:
                continue
            vistos.append(t)
            c = creditos.get(t, {})
            pagina = c.get("pagina") or "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(t.replace(" ", "_"))
            if c.get("autor"):
                linhas.append(f"- {c['autor']} ({c.get('licenca', 'ver licença na página')}): {pagina}")
            else:
                linhas.append(f"- {pagina}")
    (SAIDA / "descricao_final.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    log("Descrição com capítulos e créditos: descricao_final.txt")


# ------------------------------------------------------------------- main

def achar_ffmpeg():
    """No Windows, o FFmpeg instalado pelo winget às vezes não entra no PATH até reiniciar o terminal."""
    if shutil.which("ffmpeg"):
        return
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return
    candidatos = [Path(local) / "Microsoft" / "WinGet" / "Links"]
    pacotes = Path(local) / "Microsoft" / "WinGet" / "Packages"
    if pacotes.exists():
        candidatos += [p.parent for p in pacotes.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe")]
    for c in candidatos:
        if (c / "ffmpeg.exe").exists():
            os.environ["PATH"] = str(c) + os.pathsep + os.environ.get("PATH", "")
            return


def main():
    global BASE, AUDIO, TESTE, PROGRESSO, SAIDA
    ap = argparse.ArgumentParser(description="Monta o vídeo do projeto.json")
    ap.add_argument("pasta", nargs="?", default=".", help="pasta do vídeo, com o projeto.json (padrão: a atual)")
    ap.add_argument("--imagens", action="store_true", help="só baixa as imagens e gera a capa")
    ap.add_argument("--quadro-chave", action="store_true", help="baixa as imagens e gera a capa e a grade de conferência")
    ap.add_argument("--rapido", action="store_true", help="teste em 720p, mais rápido")
    ap.add_argument("--cpu", action="store_true", help="não usar a placa de vídeo NVIDIA")
    ap.add_argument("--narracao", action="store_true", help="só gera a narração no VoiceStudio")
    ap.add_argument("--legendas", action="store_true", help="só gera as legendas do vídeo já montado")
    ap.add_argument("--teste", action="store_true", help="sem internet nem VoiceStudio, pela CPU")
    ap.add_argument("--progresso-json", action="store_true", help="eventos '@@ {json}' para o painel")
    args = ap.parse_args()

    PROGRESSO = args.progresso_json
    TESTE = args.teste
    if TESTE:
        args.cpu = True
    BASE = Path(args.pasta).resolve()
    SAIDA = BASE / "_teste" if TESTE else BASE  # o teste nunca toca nos arquivos de verdade
    build = SAIDA / "_montagem"
    AUDIO = build / "audio_teste" if TESTE else BASE / "audio"
    pasta_img = build / "imagens_teste" if TESTE else BASE / "imagens"

    arq_proj = BASE / "projeto.json"
    if not arq_proj.is_file():
        die(f"Não achei o projeto.json em {BASE}.")
    try:
        cfg = json.loads(arq_proj.read_text(encoding="utf-8"))
    except ValueError as e:
        die(f"O projeto.json não é um JSON válido: {e}")

    achar_ffmpeg()
    precisa_ffmpeg = not (args.imagens or args.quadro_chave)
    if precisa_ffmpeg and not shutil.which("ffmpeg"):
        die("FFmpeg não encontrado. No Windows: abra o PowerShell e rode  winget install Gyan.FFmpeg  "
            "(depois feche e abra o terminal). No Linux: sudo apt install ffmpeg")
    build.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    if args.quadro_chave:
        baixar_imagens(cfg, pasta_img)
        capa = gerar_capa(cfg, pasta_img, SAIDA / "quadro-chave" / "capa.jpg")
        grade, faltando = gerar_grade(cfg, pasta_img, SAIDA / "quadro-chave" / "grade.jpg")
        progresso("pronto", arquivo=str(SAIDA / "quadro-chave"), capa=str(capa) if capa else None, grade=str(grade),
                  faltando=faltando)
        log("Pronto (quadro-chave).")
        return
    if args.narracao:
        gerar_narracao(cfg)
        log("Pronto (só narração). Os áudios estão na pasta audio/.")
        progresso("pronto", arquivo=str(AUDIO))
        return
    if args.legendas:
        _, duracoes = preparar_narracao(cfg, build)
        video = SAIDA / cfg.get("arquivo_saida", "video_final.mp4")
        if args.rapido:
            video = video.with_name(video.stem + "_rapido.mp4")
        gerar_legendas(cfg, args, duracoes, video)
        return
    creditos = baixar_imagens(cfg, pasta_img)
    gerar_capa(cfg, pasta_img)
    if args.imagens:
        log("Pronto (só imagens e capa).")
        progresso("pronto", arquivo=str(pasta_img))
        return

    gerar_narracao(cfg)
    narracao, duracoes = preparar_narracao(cfg, build)
    total = sum(duracoes)
    log(f"Duração total: {ts(total)}")
    curtir = instante_do_like(cfg, duracoes, build)
    if curtir is not None:
        log(f"Botão de like em {ts(curtir)}.")
    sem_audio, cap, jobs, fmt = montar_video(cfg, args, build, pasta_img, duracoes, curtir)
    progresso("mixagem", mensagem="Juntando vídeo, narração e música")
    saida = mixar(cfg, args, sem_audio, narracao, total, curtir)
    escrever_descricao(cfg, cap, creditos)
    try:
        exportar_premiere(cfg, args, jobs, fmt, narracao, total, cap)
    except Exception as e:  # noqa: BLE001
        log(f"Aviso: não consegui gerar a timeline do Premiere ({e}). O vídeo final não foi afetado.")
    try:
        gerar_legendas(cfg, args, duracoes, saida)
    except Exception as e:  # noqa: BLE001
        log(f"Aviso: não consegui gerar as legendas ({str(e)[:200]}). Rode  montar_video.py --legendas  depois.")
    log(f"\nVídeo pronto: {saida.name}  ({ts(time.time() - t0)} de montagem)")
    log("Se quiser refazer do zero, apague a pasta _montagem.")
    progresso("pronto", arquivo=str(saida), duracao=round(total, 2))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except RuntimeError as e:
        die(str(e))
    except Exception as e:  # noqa: BLE001 -- todo erro precisa chegar ao painel como evento
        import traceback
        traceback.print_exc()
        die(f"Erro inesperado no motor: {type(e).__name__}: {e}")
