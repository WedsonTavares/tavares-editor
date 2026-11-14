"""Motor de edição do meu material (motor 3, tarefa 21, decisão Q40: próprio e grátis).

Monta o vídeo a partir do material do vídeo (material/) e do roteiro de edição (roteiro-de-edicao.json): cortes,
legenda palavra por palavra (pela transcrição da etapa 6M), enquadramento vertical pelo rosto (OpenCV), zoom de ênfase,
cenas de apoio (inclusive "você embaixo e a cena em cima") e música, que abaixa quando você fala. Sai em 1080p com a
NVIDIA (NVENC) em qualidade alta, ou pela CPU com aviso, e com a timeline do Premiere.

Uso:
  python editar_material.py "pasta do vídeo"                    monta o vídeo do roteiro-de-edicao.json
  python editar_material.py "pasta do vídeo" --rapido           prévia leve, na metade da resolução
  python editar_material.py "pasta do vídeo" --cpu              não usa a placa de vídeo NVIDIA
  python editar_material.py "pasta do vídeo" --quadros 1,50%,fim  só desenha esses instantes (quadro-chave/)
  python editar_material.py "pasta do vídeo" --teste            material sintético em _teste/, pela CPU
                                                                (com --formato longo para o Longo)
  python editar_material.py "pasta do vídeo" --progresso-json   além do log, eventos "@@ {json}" para o painel

O formato do roteiro está em ROTEIRO.md, nesta pasta. Cada trecho montado fica em _montagem/edicao/: rodar de novo
aproveita os que não mudaram.
"""
import sys as _sys
# 11/11: a saída do motor é sempre UTF-8, que é como o painel lê. No Windows, a saída por cano usava o padrão antigo (cp1252),
# e o caminho com emoji ("a pé 🚶🌍") derrubava o motor no fim do quadro-chave; rodando pelo terminal, vale o mesmo.
for _fluxo in (_sys.stdout, _sys.stderr):
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from servidor import material  # noqa: E402
sys.path.insert(0, str(RAIZ / "motores"))
import marca_dagua  # noqa: E402  (tarefa 41: a marca d'água do canal, a mesma dos três motores)
from servidor.roteiro_de_edicao import ARQUIVO, RoteiroInvalido, palavras_do_trecho, validar  # noqa: E402

FPS = 30  # o padrão; o roteiro do Material dinâmico pede 60 (tarefa 104), e cada função usa o do roteiro (ctx.fps)
VERSAO = "1"  # muda quando o jeito de montar um trecho muda: os trechos prontos são refeitos
FONTES = RAIZ / "motores" / "mapa" / "fontes"  # as mesmas fontes do mapa (a legenda padrão é a Montserrat Black)
FUNDO_DO_AUDIO = "0x15110e"  # trecho só de áudio, sem cena de apoio: fundo escuro
NVENC = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-spatial-aq", "1"]
NVENC_SIMPLES = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "20", "-b:v", "0"]
CPU = ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]
CPU_TESTE = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "23"]

PROGRESSO = False
FFMPEG = "ffmpeg"

# tarefa 104, o Material dinâmico (a v3 do vídeo do Hookshot, da Edilaine)
FONTE_DO_EMOJI = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "seguiemj.ttf"  # a fonte de emoji do Windows
FONTE_DO_CARTAO = FONTES / "Montserrat-Black.ttf"
AMARELO_DO_CARTAO = (255, 212, 0)
POP_S = 0.25          # o pulinho de entrada do cartão e do emoji
SAIDA_DA_FIGURA_S = 0.15
TRANSICAO_S = 0.3     # o flash branco e o fade preto: um número par de quadros (o erro do meio quadro, na v2 do Hookshot)
# os campos novos do trecho e do apoio: no valor padrão, ficam fora da assinatura (o trecho pronto de hoje continua valendo)
PADROES_DO_TRECHO = {"transicao": "corte", "sons": [], "textos": [], "emojis": []}
PADROES_DO_APOIO = {"som": 0, "foco": 0.5}


def log(msg=""):
    print(msg, flush=True)


def progresso(fase, **dados):
    """Evento para o painel: uma linha '@@ ' + JSON. Só sai com --progresso-json."""
    if PROGRESSO:
        print("@@ " + json.dumps({"fase": fase, **dados}, ensure_ascii=False, default=str), flush=True)


def die(msg):
    progresso("erro", mensagem=msg)
    log(f"ERRO: {msg}")
    sys.exit(1)


def run(cmd, cwd=None):
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *map(str, cmd)], cwd=cwd, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("o FFmpeg falhou: " + " ".join(r.stderr.strip().splitlines()[-4:])[:600])


def achar_ffmpeg() -> str | None:
    """O do PATH, o do winget (no Windows ele às vezes só entra no PATH depois de reiniciar) ou o do imageio-ffmpeg."""
    if (exe := shutil.which("ffmpeg")):
        return exe
    local = os.environ.get("LOCALAPPDATA")
    if local:
        for exe in [Path(local) / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe",
                    *(Path(local) / "Microsoft" / "WinGet" / "Packages").glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe")]:
            if exe.exists():
                return str(exe)
    from servidor.conferencia_video import achar_ffmpeg as do_painel
    return do_painel()


def tem_nvenc():
    """As opções de NVENC que funcionam nesta placa, ou None."""
    for opcoes in (NVENC, NVENC_SIMPLES):
        try:
            run(["-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=0.2", *opcoes, "-pix_fmt", "yuv420p", "-f", "null", "-"])
            return opcoes
        except RuntimeError:
            continue
    return None


# ------------------------------------------------------------------ o material

class Contexto:
    """O que vale para a montagem inteira."""

    def __init__(self, pasta_video: Path, saida: Path, roteiro, rapido: bool, codificador: list[str], marca: str | None = None):
        self.pasta, self.saida, self.roteiro = pasta_video, saida, roteiro
        self.material = material.pasta_do_material(pasta_video)  # o corte vertical filho usa o do pai
        self.fps = roteiro.fps  # tarefa 104: 30, ou 60 no Material dinâmico
        largura, altura = (1080, 1920) if roteiro.formato == "vertical" else (roteiro.altura * 16 // 9, roteiro.altura)
        self.W, self.H = (largura // 2, altura // 2) if rapido else (largura, altura)
        self.vertical = roteiro.formato == "vertical"
        self.codificador = codificador
        self.montagem = saida / "_montagem" / "edicao"
        self.montagem.mkdir(parents=True, exist_ok=True)
        self.estilo = roteiro.estilo_da_legenda
        self.familia = ""
        if self.estilo:  # a fonte vai com um nome só dela: no Windows, uma Montserrat instalada não toma o lugar
            self.familia = f"Tavares {self.estilo.fonte}"
            (self.montagem / "fontes").mkdir(exist_ok=True)
            fonte_com_nome(FONTES / f"{self.estilo.fonte}.ttf", self.montagem / "fontes" / f"{self.estilo.fonte}.ttf", self.familia)
        self._medidas: dict[str, dict] = {}
        self._rostos: dict[str, list | None] = {}
        self.marca = marca  # tarefa 41: o @ do canal, por cima de cada trecho
        self.marca_png = None
        if marca:
            self.marca_png = Path(marca_dagua.gravar_png(marca, self.W, self.H, self.montagem / f"marca_{self.W}x{self.H}.png"))

    def arquivo(self, relativo: str) -> Path:
        return material.arquivo_do_material(self.pasta, relativo)  # tarefa 103: e a mídia comum do perfil ("comum/…")

    def medir(self, relativo: str) -> dict:
        if relativo not in self._medidas:
            self._medidas[relativo] = material.medir(self.arquivo(relativo))
        return self._medidas[relativo]

    def foto(self, relativo: str) -> Path:
        """A foto pronta para o FFmpeg repetir. GIF, AVIF, HEIC e TIFF viram PNG antes (o "-loop 1" só abre imagem
        simples); as outras vão direto."""
        arquivo = self.arquivo(relativo)
        if arquivo.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
            return arquivo
        marca = hashlib.sha1(f"{relativo}:{arquivo.stat().st_size}:{int(arquivo.stat().st_mtime)}".encode()).hexdigest()[:10]
        png = self.montagem / f"foto_{marca}.png"
        if not png.exists():
            run(["-i", str(arquivo), "-frames:v", "1", png.name], cwd=self.montagem)
        return png

    def rosto(self, trecho) -> list[tuple[float, float, float]]:
        """Os pontos do rosto no trecho (calculados uma vez só): o corte vertical e a faixa de "você embaixo" usam."""
        if trecho.id not in self._rostos:
            pode = trecho.tipo == "video" and trecho.enquadramento == "rosto"
            medida = self.medir(trecho.arquivo) if pode else {}
            largura, altura = medida.get("largura"), medida.get("altura")
            self._rostos[trecho.id] = (rastrear_rosto(self.arquivo(trecho.arquivo), trecho.inicio, trecho.duracao, largura, altura)
                                       if pode and largura and altura else [])
        return self._rostos[trecho.id] or []


# ------------------------------------------------------------------ enquadramento pelo rosto

_AVISOU_SEM_OPENCV = False


def tem_opencv() -> bool:
    try:
        import cv2  # noqa: F401
        return True
    except ImportError:
        return False


def rastrear_rosto(arquivo: Path, inicio: float, dur: float, largura: int, altura: int) -> list[tuple] | None:
    """Onde está o rosto ao longo do trecho: [(t no trecho, centro x, centro y)], de 0 a 1. Lista vazia: sem rosto.
    None: sem OpenCV. Os quadros vêm do FFmpeg (já girados, e sem o problema do OpenCV com acento no caminho no
    Windows), pequenos e em tons de cinza; o OpenCV só procura o rosto neles."""
    global _AVISOU_SEM_OPENCV
    try:
        import cv2
        import numpy as np
    except ImportError:
        if not _AVISOU_SEM_OPENCV:
            progresso("aviso", mensagem="Sem o OpenCV, o enquadramento vertical fica no centro.")
            log("Aviso: sem o OpenCV instalado, o enquadramento vertical fica no centro.")
            _AVISOU_SEM_OPENCV = True
        return None
    passo = max(0.5, dur / 40)  # até uns 40 pontos por trecho
    escala = 480 / max(largura, altura)
    w, h = max(2, int(largura * escala) // 2 * 2), max(2, int(altura * escala) // 2 * 2)
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", f"{inicio}", "-t", f"{dur}", "-i", str(arquivo),
                        "-vf", f"fps=1/{passo},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                       capture_output=True)
    if r.returncode != 0:
        return []
    detector = detector_de_rosto(cv2)
    if detector is None:
        return None
    amostras, tentativas = [], len(r.stdout) // (w * h)
    for i in range(tentativas):
        cinza = np.frombuffer(r.stdout, np.uint8, w * h, i * w * h).reshape(h, w)
        rostos = detector.detectMultiScale(cinza, scaleFactor=1.1, minNeighbors=5, minSize=(24, 24))
        if len(rostos):
            x, y, rw, rh = max(rostos, key=lambda q: q[2] * q[3])
            amostras.append((round(i * passo + passo / 2, 3), (x + rw / 2) / w, (y + rh / 2) / h))
    return amostras if len(amostras) >= max(2, tentativas * 0.3) else []  # rosto em poucos pontos: melhor o centro


_DETECTOR = None


def detector_de_rosto(cv2):
    """O detector de rosto do OpenCV, lido pela memória. Pelo caminho, o OpenCV não abre o arquivo no Windows quando a
    pasta tem acento (o usuário "José", a "Área de Trabalho", a pasta "Códigos"): o corte vertical quebrava. Sem detector,
    o enquadramento fica no centro, com aviso."""
    global _DETECTOR
    if _DETECTOR is None:
        try:
            xml = (Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml").read_text(encoding="utf-8")
            arquivo = cv2.FileStorage(xml, cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
            detector = cv2.CascadeClassifier()
            if not detector.read(arquivo.getFirstTopLevelNode()) or detector.empty():
                raise ValueError("o detector veio vazio")
            _DETECTOR = detector
        except Exception as e:  # noqa: BLE001 - sem o detector, o corte fica no centro, mas o vídeo sai
            progresso("aviso", mensagem="O detector de rosto do OpenCV não carregou; o enquadramento vertical fica no centro.")
            log(f"Aviso: o detector de rosto não carregou ({e}); o enquadramento vertical fica no centro.")
            return None
    return _DETECTOR


def suavizar(amostras: list[tuple]) -> list[tuple[float, float]]:
    """(t, x) com a média de cada ponto e dos vizinhos: o corte não treme quando a detecção oscila."""
    xs = [a[1] for a in amostras]
    if len(amostras) < 3:
        return [(a[0], a[1]) for a in amostras]
    return [(a[0], sum(xs[max(0, i - 1):i + 2]) / len(xs[max(0, i - 1):i + 2])) for i, a in enumerate(amostras)]


def expressao_x(amostras: list[tuple], largura_fonte: int, largura_corte: int) -> str:
    """A posição x do corte ao longo do trecho (expressão do FFmpeg em t), ligando os pontos em linha reta."""
    def px(c: float) -> float:
        return round(min(max(c * largura_fonte - largura_corte / 2, 0), largura_fonte - largura_corte), 1)
    if not amostras:
        return str(round((largura_fonte - largura_corte) / 2))
    pontos = [(t, px(c)) for t, c in suavizar(amostras)]
    expr = str(pontos[-1][1])
    for (t0, x0), (t1, x1) in reversed(list(zip(pontos, pontos[1:]))):
        expr = f"if(lt(t,{t1}),{x0}+({x1 - x0})*(t-{t0})/{round(t1 - t0, 3)},{expr})"
    return f"if(lt(t,{pontos[0][0]}),{pontos[0][1]},{expr})"


def faixa_do_rosto(amostras: list[tuple], altura_quadro: int, altura_faixa: int) -> int:
    """Onde começa a faixa de "você embaixo" (no quadro já enquadrado): o rosto fica um pouco acima do meio dela.
    Sem rosto, a faixa do meio."""
    if not amostras:
        return (altura_quadro - altura_faixa) // 2
    ys = sorted(a[2] for a in amostras)
    meio = ys[len(ys) // 2] * altura_quadro
    return int(min(max(meio - altura_faixa * 0.42, 0), altura_quadro - altura_faixa)) // 2 * 2


# ------------------------------------------------------------------ legenda palavra por palavra

def familia_da_fonte(arquivo: Path) -> str:
    """O nome de família gravado dentro do arquivo (tabela "name", id 1). As fontes do mapa não servem pelo nome: as
    três Montserrat se chamam "Montserrat Thin" por dentro (e desenham Black, ExtraBold e SemiBold), e as duas Cinzel,
    "Cinzel". Por isso o motor usa `fonte_com_nome`."""
    try:
        dados = arquivo.read_bytes()
        tabelas = {dados[12 + 16 * i:16 + 16 * i]: struct.unpack(">I", dados[20 + 16 * i:24 + 16 * i])[0]
                   for i in range(struct.unpack(">H", dados[4:6])[0])}
        base = tabelas[b"name"]
        quantos, textos = struct.unpack(">HH", dados[base + 2:base + 6])
        for i in range(quantos):
            plataforma, _cod, _lingua, nid, tam, onde = struct.unpack(">HHHHHH", dados[base + 6 + 12 * i:base + 18 + 12 * i])
            if nid == 1 and plataforma == 3:
                return dados[base + textos + onde:base + textos + onde + tam].decode("utf-16-be")
    except (OSError, KeyError, struct.error, UnicodeDecodeError):
        pass
    return ""


def fonte_com_nome(origem: Path, destino: Path, familia: str) -> None:
    """Copia a fonte com um nome de família só dela (uma tabela "name" nova no fim do arquivo). O libass acha a fonte
    pelo nome; assim ele não confunde as Montserrat entre si nem com uma Montserrat instalada no Windows."""
    if familia_da_fonte(destino) == familia:
        return
    dados = bytearray(origem.read_bytes())
    textos = [(1, familia), (2, "Regular"), (4, familia), (6, familia.replace(" ", "-"))]
    registros, corpo = b"", b""
    for nid, texto in textos:
        b = texto.encode("utf-16-be")
        registros += struct.pack(">HHHHHH", 3, 1, 0x409, nid, len(b), len(corpo))
        corpo += b
    tabela = struct.pack(">HHH", 0, len(textos), 6 + 12 * len(textos)) + registros + corpo
    dados += b"\0" * (-len(dados) % 4)
    inicio = len(dados)
    completa = tabela + b"\0" * (-len(tabela) % 4)
    dados += completa
    soma = sum(struct.unpack(f">{len(completa) // 4}I", completa)) & 0xFFFFFFFF
    for i in range(struct.unpack(">H", dados[4:6])[0]):
        if dados[12 + 16 * i:16 + 16 * i] == b"name":
            dados[16 + 16 * i:28 + 16 * i] = struct.pack(">III", soma, inicio, len(tabela))
    destino.write_bytes(bytes(dados))


def cor_ass(hexa: str) -> str:
    """#RRGGBB vira &H00BBGGRR& (o ASS guarda as cores ao contrário)."""
    return f"&H00{hexa[5:7]}{hexa[3:5]}{hexa[1:3]}&".upper().replace("&H00", "&H00", 1)


def legenda_ass(palavras: list[dict], W: int, H: int, vertical: bool, estilo, familia: str,
                no_meio: list[tuple[float, float]] = ()) -> str:
    """Legenda ASS: poucas palavras por vez, com a palavra dita em destaque e um pulinho na entrada de cada bloco.
    `no_meio`: os intervalos em que a cena de apoio ocupa a metade de cima (a legenda sobe para a linha do meio, para
    não cobrir a sua boca)."""
    por_vez = estilo.por_vez(vertical)
    tam = round((estilo.tamanho or (78 if vertical else 60)) * (W / 1080 if vertical else H / 1080))
    margem = round(H * (estilo.altura or (0.26 if vertical else 0.08)))
    borda = max(2, round(tam * 0.09))
    cor, destaque = cor_ass(estilo.cor), cor_ass(estilo.destaque)
    linhas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
              "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
              "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
              "MarginR, MarginV, Encoding",
              f"Style: Legenda,{familia},{tam},{cor},{cor},{cor_ass(estilo.contorno)},&H96000000&,0,0,0,0,100,100,0,0,1,"
              f"{borda},{max(1, borda // 2)},2,60,60,{margem},1", "", "[Events]",
              "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]

    def ts(s: float) -> str:
        cs = max(0, round(s * 100))
        return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

    def limpar(palavra: str) -> str:
        texto = re.sub(r"[{}\\]", "", palavra).strip()
        return texto.upper() if estilo.maiusculas else texto

    blocos, atual = [], []
    for p in (p for p in palavras if limpar(p["palavra"])):
        pausa = atual and p["inicio"] - atual[-1]["fim"] > 0.6
        if len(atual) == por_vez or pausa or (atual and atual[-1]["palavra"].rstrip()[-1:] in ".?!"):
            blocos.append(atual)
            atual = []
        atual.append(p)
    if atual:
        blocos.append(atual)
    for n, bloco in enumerate(blocos):
        proximo = blocos[n + 1][0]["inicio"] if n + 1 < len(blocos) else None
        for i, p in enumerate(bloco):
            fim = bloco[i + 1]["inicio"] if i + 1 < len(bloco) else p["fim"] + 0.25
            fim = min(fim, proximo) if proximo is not None else fim
            antes = ""
            if any(a <= p["inicio"] < b for a, b in no_meio):
                antes += f"\\an5\\pos({W // 2},{H // 2})"
            if i == 0 and estilo.pop:
                antes += "\\fscx70\\fscy70\\t(0,110,\\fscx108\\fscy108)\\t(110,180,\\fscx100\\fscy100)"
            texto = " ".join(f"{{\\c{destaque}}}{limpar(q['palavra'])}{{\\c{cor}}}" if j == i else limpar(q["palavra"])
                             for j, q in enumerate(bloco))
            linhas.append(f"Dialogue: 0,{ts(p['inicio'])},{ts(max(fim, p['inicio'] + 0.05))},Legenda,,0,0,0,,"
                          f"{'{' + antes + '}' if antes else ''}{texto}")
    return "\n".join(linhas) + "\n"


# ------------------------------------------------------------------ um trecho

def _envelope(em: float, dur: float, t: str) -> str:
    """0 fora do zoom, 1 no meio, com 0,25 s de rampa na entrada e na saída."""
    rampa = min(0.25, dur / 2)
    return f"min(max(({t}-{em})/{rampa},0),1)*min(max(({em + dur}-{t})/{rampa},0),1)"


def _proxima_entrada(entradas: list[str]) -> int:
    """O número que a próxima entrada do FFmpeg vai ter."""
    return entradas.count("-i")


def montar_comando(ctx: Contexto, trecho, so_imagem: bool = False) -> tuple[list[str], str]:
    """As entradas do FFmpeg e o filtro de um trecho. O vídeo sai em [v] e o som em [a] (sem o som com `so_imagem`)."""
    FPS = ctx.fps  # noqa: N806 - tarefa 104: os quadros do roteiro (30, ou 60 no Material dinâmico)
    W, H, dur, vertical = ctx.W, ctx.H, trecho.duracao, ctx.vertical
    fonte = ctx.arquivo(trecho.arquivo)
    entradas: list[str] = []
    filtros: list[str] = []
    audio = None
    rosto = ctx.rosto(trecho) if vertical else []
    faixa_y = (H - H // 2 // 2 * 2) // 2  # sem rosto: a faixa do meio desce para "você embaixo"

    if trecho.tipo == "foto":
        entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", str(ctx.foto(trecho.arquivo))]
        quadros = max(1, round(dur * FPS))
        zoom = f"(1+0.06*on/{quadros})"  # aproximação lenta, para a foto não ficar parada
        base = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    elif trecho.tipo == "video":
        entradas += ["-ss", f"{trecho.inicio}", "-t", f"{dur}", "-i", str(fonte)]
        medida = ctx.medir(trecho.arquivo)
        sw, sh = medida.get("largura") or W, medida.get("altura") or H
        zoom = "1"
        if vertical and sw / sh > W / H:  # deitado num vídeo em pé: corta uma janela 9:16 que segue o rosto
            cw, ch = int(sh * W / H) // 2 * 2, sh // 2 * 2
            base = f"[0:v]fps={FPS},crop={cw}:{ch}:'{expressao_x(rosto, sw, cw)}':{(sh - ch) // 2},scale={W}:{H},setsar=1"
        else:
            base = f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        faixa_y = faixa_do_rosto(rosto, H, H // 2 // 2 * 2)
        if medida.get("tem_som") and not so_imagem:
            audio = "0:a"
    else:  # só áudio: fundo escuro (as cenas de apoio entram por cima)
        entradas += ["-f", "lavfi", "-t", f"{dur}", "-i", f"color=c={FUNDO_DO_AUDIO}:s={W}x{H}:r={FPS}"]
        zoom = "1"
        base = "[0:v]setsar=1"
        if not so_imagem:
            entradas += ["-ss", f"{trecho.inicio}", "-t", f"{dur}", "-i", str(fonte)]
            audio = "1:a"

    if trecho.zoom or trecho.tipo == "foto":  # o zoom de ênfase e a aproximação da foto num zoompan só
        enfase = "+".join(f"{z.escala - 1}*{_envelope(z.em, z.dur, f'on/{FPS}')}" for z in trecho.zoom) or "0"
        base += (f",zoompan=z='{zoom}*(1+{enfase})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                 f":d=1:s={W}x{H}:fps={FPS}")
    filtros.append(base + "[c0]")
    atual = "c0"

    no_meio = []
    sons_extras = []  # tarefa 104: (entrada do som, volume, quando) do apoio com som e dos efeitos sonoros
    for j, apoio in enumerate(trecho.apoio):
        n = _proxima_entrada(entradas)
        e_foto = Path(apoio.arquivo).suffix.lower() in material.EXTENSOES["fotos"]
        dur_apoio = apoio.dur
        if e_foto:
            entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{apoio.dur}", "-i", str(ctx.foto(apoio.arquivo))]
        else:  # o vídeo de apoio que acaba antes do "dur": a janela vai só até ele acabar (senão a sua faixa ficaria dobrada)
            if (total_apoio := ctx.medir(apoio.arquivo).get("duracao")):
                dur_apoio = max(0.1, min(apoio.dur, total_apoio - apoio.inicio))
            entradas += ["-ss", f"{apoio.inicio}", "-t", f"{dur_apoio}", "-i", str(ctx.arquivo(apoio.arquivo))]
            if apoio.som > 0 and ctx.medir(apoio.arquivo).get("tem_som") and not so_imagem:
                sons_extras.append((f"{n}:a", apoio.som, apoio.em))
        cima_no_vertical = apoio.layout == "cima" and vertical
        aw, ah = (W, H // 2 // 2 * 2) if cima_no_vertical else (W, H)
        quando = f"enable='between(t,{apoio.em},{apoio.em + dur_apoio})'"
        corte = f"crop={aw}:{ah}" if apoio.foco == 0.5 else f"crop={aw}:{ah}:(iw-ow)*{apoio.foco}:(ih-oh)/2"
        filtros.append(f"[{n}:v]fps={FPS},scale={aw}:{ah}:force_original_aspect_ratio=increase,{corte},setsar=1,"
                       f"setpts=PTS-STARTPTS+{apoio.em}/TB[ap{j}]")
        if apoio.layout == "tela-cheia":
            filtros.append(f"[{atual}][ap{j}]overlay=0:0:{quando}:eof_action=pass[c{j + 1}]")
        elif cima_no_vertical:  # a cena em cima e você embaixo: a faixa do seu rosto desce para a metade de baixo
            no_meio.append((apoio.em, apoio.em + dur_apoio))
            filtros.append(f"[{atual}]split[b{j}][p{j}]")
            filtros.append(f"[p{j}]crop={W}:{ah}:0:{faixa_y}[pm{j}]")
            filtros.append(f"[b{j}][ap{j}]overlay=0:0:{quando}:eof_action=pass[s{j}]")
            filtros.append(f"[s{j}][pm{j}]overlay=0:{H - ah}:{quando}[c{j + 1}]")
        else:  # no Longo, "cima": a cena na tela toda e você num quadrinho no canto
            pw, ph = W // 4 // 2 * 2, H // 4 // 2 * 2
            filtros.append(f"[{atual}]split[b{j}][p{j}]")
            filtros.append(f"[p{j}]scale={pw}:{ph}[pm{j}]")
            filtros.append(f"[b{j}][ap{j}]overlay=0:0:{quando}:eof_action=pass[s{j}]")
            filtros.append(f"[s{j}][pm{j}]overlay={W - pw - W // 40}:{H - ph - H // 40}:{quando}[c{j + 1}]")
        atual = f"c{j + 1}"

    for k, (padrao, quadros_pop, cw, ch, x, y, em, dur_fig) in enumerate(figuras_do_trecho(ctx, trecho)):  # tarefa 104
        n = _proxima_entrada(entradas)
        entradas += ["-framerate", str(FPS), "-i", padrao]
        segura = max(0.0, dur_fig - quadros_pop / FPS)
        filtros.append(f"[{n}:v]format=rgba,tpad=stop_mode=clone:stop_duration={segura:.3f},"
                       f"fade=t=out:st={max(0.0, dur_fig - SAIDA_DA_FIGURA_S):.3f}:d={SAIDA_DA_FIGURA_S}:alpha=1,"
                       f"setpts=PTS-STARTPTS+{em}/TB[fg{k}]")
        filtros.append(f"[{atual}][fg{k}]overlay={x}:{y}:enable='between(t,{em},{em + dur_fig})':eof_action=pass[cf{k}]")
        atual = f"cf{k}"

    com_legenda = ctx.estilo and trecho.legenda and trecho.tipo != "foto"
    palavras = palavras_do_trecho(ctx.pasta, trecho) if com_legenda else []
    if palavras:
        nome_ass = f"legenda_{re.sub(r'[^A-Za-z0-9_-]', '_', trecho.id)}.ass"
        (ctx.montagem / nome_ass).write_text(legenda_ass(palavras, W, H, vertical, ctx.estilo, ctx.familia, no_meio),
                                             encoding="utf-8")
        filtros.append(f"[{atual}]subtitles=filename={nome_ass}:fontsdir=fontes[cl]")  # caminhos relativos: o FFmpeg
        atual = "cl"                                                                   # roda dentro de _montagem/edicao
    if trecho.transicao != "corte":  # tarefa 104: o flash branco (os momentos do canal) ou o fade preto (a porta)
        cor = "white" if trecho.transicao == "flash" else "black"
        filtros.append(f"[{atual}]fade=t=in:s=0:n={quadros_da_transicao(FPS)}:color={cor}[ct]")
        atual = "ct"
    if ctx.marca_png:  # tarefa 41: a marca d'água do canal, por cima de tudo (até da legenda)
        n = _proxima_entrada(entradas)
        entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", str(ctx.marca_png)]
        filtros.append(f"[{atual}][{n}:v]overlay=0:0[cm]")
        atual = "cm"
    filtros.append(f"[{atual}]format=yuv420p[v]")

    if not so_imagem:
        if audio is None:
            n = _proxima_entrada(entradas)
            entradas += ["-f", "lavfi", "-t", f"{dur}", "-i", "anullsrc=r=48000:cl=stereo"]
            audio = f"{n}:a"
        fim_do_fade = max(0.0, dur - 0.05)
        for som in trecho.sons:  # tarefa 104: o efeito sonoro, no instante em que entra
            n = _proxima_entrada(entradas)
            entradas += ["-i", str(ctx.arquivo(som.arquivo))]
            sons_extras.append((f"{n}:a", som.volume, som.em))
        if not sons_extras:
            filtros.append(f"[{audio}]aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,apad,atrim=0:{dur},"
                           f"afade=t=in:d=0.03,afade=t=out:st={fim_do_fade}:d=0.05[a]")
        else:
            filtros.append(f"[{audio}]aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,apad,atrim=0:{dur}[a0]")
            for k, (entrada, vol, quando) in enumerate(sons_extras):
                atraso = round(quando * 1000)
                filtros.append(f"[{entrada}]aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,volume={vol},"
                               f"adelay={atraso}:all=1[sx{k}]")
            filtros.append("[a0]" + "".join(f"[sx{k}]" for k in range(len(sons_extras))) +
                           f"amix=inputs={len(sons_extras) + 1}:normalize=0:duration=first,atrim=0:{dur},"
                           f"afade=t=in:d=0.03,afade=t=out:st={fim_do_fade}:d=0.05[a]")
    return entradas, ";".join(filtros)


# ------------------------------------------------------------------ tarefa 104: o cartão, o emoji e a transição

def quadros_da_transicao(fps: int) -> int:
    """O flash e o fade preto num número par de quadros (na v2 do Hookshot, 0,35 s dava meio quadro de diferença)."""
    return max(2, int(TRANSICAO_S * fps / 2 + 0.5) * 2)


def imagem_do_cartao(ctx: Contexto, texto) -> "Image.Image":
    """O cartão grande: o texto em maiúsculas, branco com o contorno preto e a palavra em destaque em amarelo, em até
    duas linhas na largura da tela."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    tamanho = round((0.062 if ctx.vertical else 0.085) * ctx.H)
    fonte = ImageFont.truetype(str(FONTE_DO_CARTAO), tamanho)
    contorno = max(2, round(tamanho * 0.09))
    palavras = texto.texto.upper().split()
    destaques = {re.sub(r"\W", "", p) for p in (texto.destaque or "").upper().split()}
    limite = ctx.W * 0.86
    linhas, linha = [], []
    for p in palavras:
        if linha and fonte.getlength(" ".join(linha + [p])) > limite:
            linhas.append(linha)
            linha = []
        linha.append(p)
    linhas.append(linha)
    espaco, altura_linha = fonte.getlength(" "), round(tamanho * 1.12)
    largura = round(max(fonte.getlength(" ".join(l)) for l in linhas)) + 4 * contorno
    im = Image.new("RGBA", (largura, altura_linha * len(linhas) + 4 * contorno), (0, 0, 0, 0))
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for camada, deslocamento in ((sombra, round(tamanho * 0.06)), (im, 0)):
        d = ImageDraw.Draw(camada)
        y = 2 * contorno + deslocamento
        for l in linhas:
            x = (largura - fonte.getlength(" ".join(l))) / 2 + deslocamento
            for p in l:
                cor = (0, 0, 0, 150) if camada is sombra else (
                    AMARELO_DO_CARTAO + (255,) if re.sub(r"\W", "", p) in destaques else (255, 255, 255, 255))
                d.text((x, y), p, font=fonte, fill=cor, stroke_width=contorno,
                       stroke_fill=(0, 0, 0, 150) if camada is sombra else (0, 0, 0, 255))
                x += fonte.getlength(p) + espaco
            y += altura_linha
    sombra = sombra.filter(ImageFilter.GaussianBlur(max(1, tamanho // 18)))
    return Image.alpha_composite(sombra, im)


def imagem_do_emoji(ctx: Contexto, emoji) -> "Image.Image | None":
    """O emoji na largura pedida: o PNG do material ou da mídia comum, ou o caractere pela fonte de emoji do Windows."""
    from PIL import Image, ImageDraw, ImageFont
    if emoji.arquivo:
        im = Image.open(ctx.arquivo(emoji.arquivo)).convert("RGBA")
    else:
        if not FONTE_DO_EMOJI.is_file():
            progresso("aviso", mensagem=f"Sem a fonte de emoji do Windows ({FONTE_DO_EMOJI.name}): o emoji {emoji.emoji} ficou de fora.")
            return None
        fonte = ImageFont.truetype(str(FONTE_DO_EMOJI), 160)
        im = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((160, 160), emoji.emoji.strip(), font=fonte, anchor="mm", embedded_color=True)
        if (caixa := im.getbbox()) is None:
            return None
        im = im.crop(caixa)
    lado = max(8, round(emoji.tam * ctx.W))
    return im.resize((lado, max(1, round(im.height * lado / im.width))), Image.LANCZOS)


def figura_animada(ctx: Contexto, imagem, chave: str) -> tuple[str, int, int, int]:
    """Os quadros do pulinho de entrada (cresce de 60% a 112% e assenta em 100%), num quadro de tamanho fixo, para o
    FFmpeg sobrepor como sequência. Devolve o padrão dos arquivos, quantos quadros, a largura e a altura."""
    from PIL import Image
    cw, ch = (round(imagem.width * 1.12) + 1) // 2 * 2, (round(imagem.height * 1.12) + 1) // 2 * 2
    n = max(2, round(POP_S * ctx.fps))
    prefixo = f"fig_{chave}_{ctx.fps}"
    for k in range(n):
        arq = ctx.montagem / f"{prefixo}_{k:03d}.png"
        if arq.exists():
            continue
        p = (k + 1) / n
        escala = 0.6 + 0.52 * (p / 0.7) if p < 0.7 else 1.12 - 0.12 * ((p - 0.7) / 0.3)
        alfa = min(1.0, p / 0.4)
        w, h = max(1, round(imagem.width * escala)), max(1, round(imagem.height * escala))
        quadro = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        peca = imagem.resize((w, h), Image.LANCZOS)
        if alfa < 1:
            peca.putalpha(peca.getchannel("A").point(lambda a: round(a * alfa)))
        quadro.alpha_composite(peca, ((cw - w) // 2, (ch - h) // 2))
        quadro.save(arq)
    return f"{prefixo}_%03d.png", n, cw, ch


def figuras_do_trecho(ctx: Contexto, trecho) -> list[tuple]:
    """Os cartões e os emojis do trecho, prontos para sobrepor: (padrão, quadros, largura, altura, x, y, em, dur)."""
    figuras = []
    for texto in trecho.textos:
        im = imagem_do_cartao(ctx, texto)
        chave = hashlib.sha1(json.dumps([texto.model_dump(), ctx.W, ctx.H]).encode()).hexdigest()[:10]
        padrao, n, cw, ch = figura_animada(ctx, im, f"c{chave}")
        topo = {"alto": round(ctx.H * (0.1 if ctx.vertical else 0.08)), "meio": round(ctx.H * 0.45 - ch / 2),
                "baixo": round(ctx.H * 0.78 - ch)}[texto.posicao]
        figuras.append((padrao, n, cw, ch, (ctx.W - cw) // 2, max(0, topo), texto.em, texto.dur))
    for emoji in trecho.emojis:
        if (im := imagem_do_emoji(ctx, emoji)) is None:
            continue
        marca = f"{emoji.arquivo}:{ctx.arquivo(emoji.arquivo).stat().st_mtime}" if emoji.arquivo else emoji.emoji
        chave = hashlib.sha1(json.dumps([marca, emoji.tam, ctx.W]).encode()).hexdigest()[:10]
        padrao, n, cw, ch = figura_animada(ctx, im, f"e{chave}")
        x = min(max(0, round(emoji.x * ctx.W - cw / 2)), ctx.W - cw)
        y = min(max(0, round(emoji.y * ctx.H - ch / 2)), ctx.H - ch)
        figuras.append((padrao, n, cw, ch, x, y, emoji.em, emoji.dur))
    return figuras


def assinatura(ctx: Contexto, trecho) -> str:
    """Muda quando o trecho, o formato, a legenda, o codificador, um arquivo usado ou a presença do OpenCV mudam: aí ele
    é montado de novo. O nome do trecho montado é só esta assinatura (sem o número): um trecho novo no começo do
    roteiro não faz montar de novo os seguintes."""
    usados = [trecho.arquivo] + [a.arquivo for a in trecho.apoio]
    usados += [s.arquivo for s in trecho.sons] + [e.arquivo for e in trecho.emojis if e.arquivo]  # tarefa 104
    transcricao = material.arquivo_da_transcricao(ctx.pasta, trecho.arquivo)
    marcas = [f"{a}:{ctx.arquivo(a).stat().st_size}:{int(ctx.arquivo(a).stat().st_mtime)}" for a in usados]
    if transcricao.exists():
        marcas.append(f"t:{int(transcricao.stat().st_mtime)}")
    estilo = ctx.estilo.model_dump() if ctx.estilo else None
    dados_do_trecho = trecho.model_dump(exclude={"motivo"})
    for campo, padrao in PADROES_DO_TRECHO.items():  # tarefa 104: sem os campos novos, a assinatura de antes
        if dados_do_trecho.get(campo) == padrao:
            dados_do_trecho.pop(campo)
    for apoio in dados_do_trecho["apoio"]:
        for campo, padrao in PADROES_DO_APOIO.items():
            if apoio.get(campo) == padrao:
                apoio.pop(campo)
    partes = [VERSAO, dados_do_trecho, ctx.roteiro.formato, estilo, ctx.W, ctx.H, ctx.codificador, marcas,
              ctx.vertical and tem_opencv()]
    if ctx.fps != FPS:
        partes.append({"fps": ctx.fps})
    if ctx.marca:  # a marca d'água entra na assinatura só quando existe: sem ela, os trechos já montados continuam valendo
        partes.append({"marca_dagua": ctx.marca})
    dados = json.dumps(partes, sort_keys=True)
    return hashlib.sha1(dados.encode()).hexdigest()[:12]


def montar_trecho(ctx: Contexto, trecho, destino: Path) -> None:
    FPS = ctx.fps  # noqa: N806 - tarefa 104
    entradas, filtro = montar_comando(ctx, trecho)
    parcial = destino.with_name(destino.stem + ".parcial.mkv")
    run([*entradas, "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-t", f"{trecho.duracao}", "-r", str(FPS),
         *ctx.codificador, "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", parcial.name], cwd=ctx.montagem)
    os.replace(parcial, destino)  # só o trecho inteiro ganha o nome final: um corte no meio não vira "pronto"


# ------------------------------------------------------------------ juntar, música e timeline

def juntar(ctx: Contexto, partes: list[Path], destino: Path, total: float) -> None:
    lista = ctx.montagem / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
    run(["-f", "concat", "-safe", "0", "-i", lista.name, "-c", "copy", "junto.mkv"], cwd=ctx.montagem)
    musica = ctx.roteiro.musica
    entradas = ["-i", "junto.mkv"]
    # o volume que a conferência do vídeo espera; num vídeo todo em silêncio, o loudnorm dá NaN e o AAC para
    normalizar = "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" if tem_som(ctx, "junto.mkv", musica) else "anull"
    if musica:
        entradas += ["-stream_loop", "-1", "-i", str(ctx.arquivo(musica.arquivo))]
        saida_musica = max(0.0, total - 2)
        audio = (f"[0:a]asplit=2[voz][chave];"
                 f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={musica.volume},atrim=0:{total},"
                 f"afade=t=out:st={saida_musica}:d=2[mus];"
                 f"[mus][chave]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[baixa];"  # abaixa na fala
                 f"[voz][baixa]amix=inputs=2:normalize=0:duration=first,{normalizar}[a]")
    else:
        audio = f"[0:a]{normalizar}[a]"
    parcial = destino.with_name(destino.stem + ".parcial.mp4")
    run([*entradas, "-filter_complex", audio, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-t", f"{total}", "-movflags", "+faststart", str(parcial)], cwd=ctx.montagem)
    os.replace(parcial, destino)


def tem_som(ctx: Contexto, juntado: str, musica) -> bool:
    """Se há algum som (fala no vídeo juntado, ou música com volume)."""
    if musica and musica.volume > 0:
        return True
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", juntado, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       cwd=ctx.montagem, capture_output=True, text=True, encoding="utf-8", errors="replace")
    pico = re.search(r"max_volume: (-?[\d.]+|-inf) dB", r.stderr)
    return bool(pico) and pico.group(1) != "-inf" and float(pico.group(1)) > -70


def timeline_premiere(ctx: Contexto, destino: Path) -> None:
    """A timeline com os cortes, no formato XML do Final Cut Pro, que o Premiere importa: V1 os trechos, V2 as cenas de
    apoio, A1 o som dos trechos, A2 a música. Aponta para os arquivos originais do material."""
    from xml.sax.saxutils import escape
    FPS = ctx.fps  # noqa: N806 - tarefa 104
    rate = f"<rate><timebase>{FPS}</timebase><ntsc>FALSE</ntsc></rate>"
    vistos: set[str] = set()

    def arquivo(relativo: str, frames: int) -> str:
        fid = "f" + hashlib.sha1(relativo.encode()).hexdigest()[:8]
        if fid in vistos:
            return f'<file id="{fid}"/>'
        vistos.add(fid)
        uri = escape(ctx.arquivo(relativo).resolve().as_uri().replace("file:///", "file://localhost/", 1))
        return (f'<file id="{fid}"><name>{escape(Path(relativo).name)}</name><pathurl>{uri}</pathurl>{rate}'
                f"<duration>{frames}</duration></file>")

    def clipe(cid: str, relativo: str, inicio: int, fim: int, entrada: int, extra: str = "") -> str:
        return (f'<clipitem id="{cid}"><name>{escape(Path(relativo).name)}</name>{rate}<start>{inicio}</start>'
                f"<end>{fim}</end><in>{entrada}</in><out>{entrada + fim - inicio}</out>"
                f"{arquivo(relativo, entrada + fim - inicio)}{extra}</clipitem>")

    v1, v2, a1 = [], [], []
    t = 0
    for i, tr in enumerate(ctx.roteiro.trechos):
        frames = round(tr.duracao * FPS)
        entrada = 0 if tr.tipo == "foto" else round(tr.inicio * FPS)
        if tr.tipo != "audio":
            v1.append(clipe(f"v{i}", tr.arquivo, t, t + frames, entrada))
        if tr.tipo != "foto":
            a1.append(clipe(f"a{i}", tr.arquivo, t, t + frames, entrada))
        for j, ap in enumerate(tr.apoio):
            ini = t + round(ap.em * FPS)
            v2.append(clipe(f"v{i}_{j}", ap.arquivo, ini, ini + round(ap.dur * FPS), 0))
        t += frames
    musica = ""
    if ctx.roteiro.musica:
        nivel = (f"<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><parameter>"
                 f"<parameterid>level</parameterid><value>{ctx.roteiro.musica.volume}</value></parameter></effect></filter>")
        musica = "<track>" + clipe("m0", ctx.roteiro.musica.arquivo, 0, t, 0, nivel) + "</track>"
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">'
           f'<sequence id="seq1"><name>{escape(ctx.roteiro.titulo[:60])}</name><duration>{t}</duration>{rate}'
           f"<media><video><format><samplecharacteristics>{rate}<width>{ctx.W}</width><height>{ctx.H}</height>"
           f"<pixelaspectratio>square</pixelaspectratio></samplecharacteristics></format>"
           f"<track>{''.join(v1)}</track><track>{''.join(v2)}</track></video>"
           f"<audio><track>{''.join(a1)}</track>{musica}</audio></media></sequence></xmeml>\n")
    destino.write_text(xml, encoding="utf-8")


# ------------------------------------------------------------------ quadro-chave

def instantes(spec: str, total: float) -> list[float]:
    """"1,50%,fim" vira segundos dentro do vídeo."""
    saida = []
    for item in (s.strip() for s in spec.split(",") if s.strip()):
        if item == "fim":
            t = total - 0.1
        elif item.endswith("%"):
            t = total * float(item[:-1]) / 100
        else:
            t = float(item)
        saida.append(round(min(max(t, 0.0), max(0.0, total - 0.1)), 2))
    return saida


def desenhar_quadros(ctx: Contexto, spec: str) -> list[Path]:
    FPS = ctx.fps  # noqa: N806 - tarefa 104
    total = sum(t.duracao for t in ctx.roteiro.trechos)
    destino = ctx.saida / "quadro-chave"
    destino.mkdir(parents=True, exist_ok=True)
    feitos = []
    pontos = instantes(spec, total)
    for n, t in enumerate(pontos, start=1):
        progresso("quadros", feito=n - 1, total=len(pontos))
        inicio = 0.0
        for trecho in ctx.roteiro.trechos:
            if t < inicio + trecho.duracao or trecho is ctx.roteiro.trechos[-1]:
                break
            inicio += trecho.duracao
        local = round(min(t - inicio, trecho.duracao - 1 / FPS), 3)
        entradas, filtro = montar_comando(ctx, trecho, so_imagem=True)
        arq = destino / f"quadro_{n:02d}_{t:05.1f}s.png"
        run([*entradas, "-filter_complex", filtro, "-map", "[v]", "-ss", f"{max(local, 0)}", "-frames:v", "1",
             str(arq)], cwd=ctx.montagem)
        feitos.append(arq)
        log(f"Quadro {n}/{len(pontos)}: {arq.name}")
    progresso("quadros", feito=len(pontos), total=len(pontos))
    return feitos


# ------------------------------------------------------------------ modo de teste: material sintético

def material_de_teste(pasta_teste: Path, formato: str) -> None:
    """Uma gravação com tom de fala, uma foto e uma música, com a transcrição e o roteiro. Só cria o que falta."""
    from PIL import Image, ImageDraw
    base = pasta_teste / material.PASTA
    material.criar_pastas(base.parent)
    gravacao = base / "gravacoes" / "fala.mp4"
    if not gravacao.exists():
        run(["-f", "lavfi", "-i", f"testsrc2=s=1280x720:d=6:r={FPS}", "-f", "lavfi", "-i", "sine=f=220:d=6",
             "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(gravacao)])
    foto = base / "fotos" / "coliseu.jpg"
    if not foto.exists():
        img = Image.new("RGB", (1600, 1000), (176, 132, 82))
        ImageDraw.Draw(img).rectangle((200, 300, 1400, 800), fill=(120, 84, 50))
        img.save(foto, quality=90)
    trilha = base / "musicas" / "trilha.wav"
    if not trilha.exists():
        run(["-f", "lavfi", "-i", "sine=f=440:d=8", "-af", "volume=0.3", str(trilha)])
    (base / material.TRANSCRICOES).mkdir(exist_ok=True)
    frase = "Cheguei em Roma hoje e o Coliseu é enorme. Olha só que lugar incrível".split()
    palavras = [{"palavra": p, "inicio": round(0.3 + i * 0.4, 2), "fim": round(0.6 + i * 0.4, 2)} for i, p in enumerate(frase)]
    _gravar_se_mudou(base / material.TRANSCRICOES / "gravacoes--fala.mp4.json",
                     json.dumps({"arquivo": "gravacoes/fala.mp4", "texto": " ".join(frase), "palavras": palavras}, ensure_ascii=False))
    _gravar_se_mudou(pasta_teste / ARQUIVO, json.dumps({
        "titulo": "Teste de edição", "formato": formato, "arquivo_saida": "teste_edicao.mp4",
        "musica": {"arquivo": "musicas/trilha.wav", "volume": 0.15},
        "trechos": [
            {"id": "T01", "arquivo": "gravacoes/fala.mp4", "inicio": 0.0, "fim": 2.5,
             "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 0.5, "dur": 1.5, "layout": "cima"}]},
            {"id": "T02", "arquivo": "gravacoes/fala.mp4", "inicio": 3.0, "fim": 5.5,
             "zoom": [{"em": 0.5, "dur": 1.2, "escala": 1.2}]},
            {"id": "T03", "arquivo": "fotos/coliseu.jpg", "dur": 1.5},
        ]}, ensure_ascii=False, indent=2))


def _gravar_se_mudou(arquivo: Path, texto: str) -> None:
    """Regravar o mesmo conteúdo mudaria a data, e os trechos prontos pareceriam desatualizados."""
    if not arquivo.exists() or arquivo.read_text(encoding="utf-8") != texto:
        arquivo.write_text(texto, encoding="utf-8")


# ------------------------------------------------------------------ principal

def main():
    global PROGRESSO, FFMPEG
    ap = argparse.ArgumentParser(description="Monta o vídeo do roteiro de edição, com o meu material")
    ap.add_argument("pasta", nargs="?", default=".", help="pasta do vídeo, com o roteiro-de-edicao.json e material/")
    ap.add_argument("--rapido", action="store_true", help="prévia leve, na metade da resolução")
    ap.add_argument("--cpu", action="store_true", help="não usar a placa de vídeo NVIDIA")
    ap.add_argument("--quadros", help="só desenha estes instantes (ex.: 1,50%%,fim) em quadro-chave/")
    ap.add_argument("--teste", action="store_true", help="material sintético em _teste/, pela CPU")
    ap.add_argument("--formato", choices=("vertical", "longo"), default="vertical", help="o formato do --teste")
    ap.add_argument("--progresso-json", action="store_true", help="eventos '@@ {json}' para o painel")
    args = ap.parse_args()
    PROGRESSO = args.progresso_json

    pasta = Path(args.pasta).resolve()
    FFMPEG = achar_ffmpeg() or ""
    if not FFMPEG:
        die("FFmpeg não encontrado. No Windows: abra Configurações > Programas no painel e instale o FFmpeg.")
    os.environ["PATH"] = str(Path(FFMPEG).parent) + os.pathsep + os.environ.get("PATH", "")  # a medição do material também acha
    saida = pasta / "_teste" if args.teste else pasta  # o teste nunca toca nos arquivos de verdade
    pasta_do_roteiro = saida if args.teste else pasta
    if args.teste:
        saida.mkdir(exist_ok=True)
        material_de_teste(saida, args.formato)
    try:
        roteiro = validar(pasta_do_roteiro)
    except RoteiroInvalido as e:
        die(str(e))

    if args.teste:
        codificador = CPU_TESTE
    elif args.cpu:
        codificador = CPU
    elif (nvenc := tem_nvenc()):
        codificador = list(nvenc)
    else:
        codificador = CPU
        progresso("aviso", mensagem="Sem a placa NVIDIA (NVENC): codificando pelo processador (libx264), mais devagar.")
    ctx = Contexto(pasta_do_roteiro, saida, roteiro, args.rapido, codificador, marca=marca_dagua.ler(pasta))
    log(f"Codificação: {'placa NVIDIA (NVENC)' if 'h264_nvenc' in codificador else 'processador (libx264)'}, "
        f"{ctx.W}x{ctx.H} a {ctx.fps} qps.")

    if args.quadros:
        quadros = desenhar_quadros(ctx, args.quadros)
        progresso("pronto", arquivo=str(saida / "quadro-chave"), quadros=len(quadros))
        log(f"Pronto: {len(quadros)} quadros em quadro-chave/")
        return

    t0 = time.time()
    trechos = roteiro.trechos
    destinos = [ctx.montagem / f"trecho_{assinatura(ctx, t)}.mkv" for t in trechos]
    prontos = sum(d.exists() for d in destinos)
    progresso("trechos", feito=prontos, total=len(trechos), retomado=prontos > 0)
    feitos = prontos
    for trecho, destino in zip(trechos, destinos):
        if destino.exists():
            continue
        log(f"Montando {trecho.id} ({trecho.arquivo}, {trecho.duracao} s)...")
        montar_trecho(ctx, trecho, destino)
        feitos += 1
        progresso("trechos", feito=feitos, total=len(trechos))

    total = round(sum(t.duracao for t in trechos), 3)
    progresso("juntando", mensagem="Juntando os trechos, a música e o volume")
    nome = roteiro.saida if not args.rapido else Path(roteiro.saida).stem + "_rapido.mp4"
    video = saida / nome
    juntar(ctx, destinos, video, total)
    try:
        timeline_premiere(ctx, saida / ("timeline_premiere_rapido.xml" if args.rapido else "timeline_premiere.xml"))
    except Exception as e:  # noqa: BLE001 - a timeline é um extra: o vídeo pronto não pode se perder por ela
        progresso("aviso", mensagem=f"Não consegui gerar a timeline do Premiere ({e}). O vídeo final não foi afetado.")
    log(f"Vídeo pronto: {video.name} ({total:.1f} s, {time.time() - t0:.0f} s de montagem)")
    progresso("pronto", arquivo=str(video), duracao=total)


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
