"""Tarefa 109: os olhos da decupagem do Material dinâmico.

Na v3 do vídeo do Hookshot (a sessão do Zelda, na pasta da Edilaine), cada frase ganhou a imagem certa ("iluminação" virou
os raios de luz) porque a sessão fez um índice de miniaturas das gravações. Sem ele, a decupagem lê só o que a pessoa fala e
escolhe a gameplay sem ver. Aqui:
- a 6M faz as folhas da gameplay: uma miniatura a cada 2 s (pelos quadros-chave, que o OBS grava a cada 2 s: rápido mesmo
  em 4K), com o tempo no arquivo, em material/folhas/;
- a decupagem abre as folhas para escolher a imagem de cada frase;
- depois, a folha da edição mostra o que aparece na tela no meio de cada trecho, com a fala, para a revisão.
"""
import json
import math
import re
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from servidor import material
from servidor.conferencia_video import achar_ffmpeg

PASTA = "folhas"                 # em material/
INDICE = "folhas.json"
FOLHA_DA_EDICAO = "folha-da-edicao.jpg"  # na pasta do vídeo
INTERVALO_S = 2.0
COLUNAS, LINHAS = 6, 5           # 30 miniaturas por folha: um minuto de gravação
MINIATURA = (320, 180)
FOLHAS_NO_MAXIMO = 40            # por gravação: num arquivo longo, o intervalo cresce
CELULA = (320, 250)              # a folha da edição: a miniatura e a fala embaixo
COLUNAS_DA_EDICAO = 4
FONTE = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "fontes" / "Montserrat-SemiBold.ttf"


def tempo(s: float) -> str:
    s = int(s)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _fonte(tam: int):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTE), tam)


def _ler_indice(destino: Path) -> dict:
    try:
        dados = json.loads((destino / INDICE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def _gravar_indice(destino: Path, indice: dict) -> None:
    (destino / INDICE).write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")


def _quadros_chave(arquivo: Path, pasta_tmp: Path) -> list[tuple[float, Path]]:
    """As miniaturas dos quadros-chave, com o tempo de cada uma no arquivo. Só os quadros-chave são decodificados."""
    ffmpeg = achar_ffmpeg()
    if not ffmpeg:
        raise material.MaterialRecusado("O FFmpeg não está instalado. Abra Configurações > Programas e instale.")
    w, h = MINIATURA
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "info", "-nostdin", "-skip_frame", "nokey", "-i", str(arquivo),
                            "-an", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,showinfo", "-fps_mode", "vfr",
                            "-q:v", "5", str(pasta_tmp / "k_%05d.jpg")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    except subprocess.TimeoutExpired as e:
        raise material.MaterialRecusado(f"As miniaturas de {arquivo.name} levaram mais de 30 minutos.") from e
    tempos = [float(t) for t in re.findall(r"pts_time:\s*(-?[\d.]+)", r.stderr)]
    return list(zip(tempos, sorted(pasta_tmp.glob("k_*.jpg"))))


def _montar_folha(chave: str, pares: list[tuple[float, Path]], destino: Path) -> None:
    from PIL import Image, ImageDraw
    w, h = MINIATURA
    topo, rotulo = 40, 26
    folha = Image.new("RGB", (COLUNAS * w, topo + LINHAS * (h + rotulo)), (18, 18, 22))
    d = ImageDraw.Draw(folha)
    d.text((12, 8), f"{chave} · {tempo(pares[0][0])} a {tempo(pares[-1][0])}", font=_fonte(22), fill=(255, 212, 0))
    for i, (t, img) in enumerate(pares):
        x, y = i % COLUNAS * w, topo + i // COLUNAS * (h + rotulo)
        with Image.open(img) as mini:
            mini = mini.convert("RGB")
            folha.paste(mini, (x + (w - mini.width) // 2, y + (h - mini.height) // 2))
        d.text((x + 8, y + h + 2), tempo(t), font=_fonte(18), fill=(255, 255, 255))
    folha.save(destino, quality=82)


def _folhas_de(arquivo: Path, chave: str, destino: Path, assinatura: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        pares = _quadros_chave(arquivo, Path(tmp))
        duracao = pares[-1][0] if pares else 0.0
        intervalo = max(INTERVALO_S, duracao / (COLUNAS * LINHAS * FOLHAS_NO_MAXIMO))
        escolhidos, ultimo = [], -math.inf
        for t, img in pares:
            if t - ultimo >= intervalo - 0.25:
                escolhidos.append((t, img))
                ultimo = t
        folhas = []
        base = re.sub(r"[^\w.-]+", "_", chave.replace("/", "--"))
        for n in range(0, len(escolhidos), COLUNAS * LINHAS):
            parte = escolhidos[n:n + COLUNAS * LINHAS]
            nome = f"{base}--{n // (COLUNAS * LINHAS) + 1:03d}.jpg"
            _montar_folha(chave, parte, destino / nome)
            folhas.append({"arquivo": f"{PASTA}/{nome}", "de": round(parte[0][0], 2), "ate": round(parte[-1][0], 2)})
    return {"assinatura": assinatura, "intervalo": round(intervalo, 2), "miniaturas": len(escolhidos), "folhas": folhas}


def gerar(pasta_video: Path, registrar) -> dict:
    """As folhas de cada gravação do material. O que já tem folha e não mudou fica; a folha de arquivo que saiu, sai."""
    base = material.pasta_do_material(pasta_video)
    destino = base / PASTA
    destino.mkdir(exist_ok=True)
    indice, novo = _ler_indice(destino), {}
    for tipo, arquivo in material._arquivos(pasta_video):
        if arquivo.suffix.lower() not in material.EXTENSOES["gravacoes"]:
            continue
        chave, assinatura = material._chave(tipo, arquivo), material._assinatura(arquivo)
        velho = indice.get(chave) or {}
        if velho.get("assinatura") == assinatura and all((base / f["arquivo"]).is_file() for f in velho.get("folhas", [])):
            novo[chave] = velho
            continue
        registrar(f"Folhas da gameplay de {chave} (uma miniatura a cada {INTERVALO_S:.0f} s, para a decupagem ver)...")
        novo[chave] = _folhas_de(arquivo, chave, destino, assinatura)
        _gravar_indice(destino, {**indice, **novo})  # a cada arquivo: se cair no meio, o que foi feito fica
    validas = {f["arquivo"] for v in novo.values() for f in v["folhas"]}
    for folha in destino.glob("*.jpg"):
        if f"{PASTA}/{folha.name}" not in validas:
            folha.unlink()
    _gravar_indice(destino, novo)
    return novo


def para_o_pedido(pasta_video: Path) -> str:
    """As folhas, uma por linha, com a gravação e o trecho que cada uma cobre."""
    indice = _ler_indice(material.pasta_do_material(pasta_video) / PASTA)
    return "\n".join(f"- material/{f['arquivo']}: {chave}, de {tempo(f['de'])} a {tempo(f['ate'])}"
                     for chave, v in indice.items() for f in v.get("folhas", []))


# ------------------------------------------------------------------------------------------------ a folha da edição
def _o_que_aparece(trecho) -> tuple[str | None, float | None]:
    """O arquivo e o segundo que aparecem na tela no meio do trecho: a cena de apoio por cima, ou o próprio trecho."""
    from servidor.roteiro_de_edicao import _e_video
    meio = trecho.duracao / 2
    for apoio in reversed(trecho.apoio):
        if apoio.em <= meio <= apoio.em + apoio.dur:
            return apoio.arquivo, (apoio.inicio + meio - apoio.em) if _e_video(apoio.arquivo) else None
    if trecho.tipo == "foto":
        return trecho.arquivo, None
    if trecho.tipo == "video":
        return trecho.arquivo, trecho.inicio + meio
    return None, None  # só áudio, sem cena por cima: fundo escuro


def _miniatura(pasta_video: Path, arquivo: str | None, segundo: float | None):
    from PIL import Image
    w, h = CELULA[0] - 4, MINIATURA[1]
    if arquivo is None:
        return Image.new("RGB", (w, h), (21, 17, 14))
    caminho = material.arquivo_do_material(pasta_video, arquivo)
    try:
        if segundo is None:
            im = Image.open(caminho).convert("RGB")
        else:
            r = subprocess.run([achar_ffmpeg(), "-v", "error", "-nostdin", "-ss", f"{max(0.0, segundo):.3f}", "-i", str(caminho),
                                "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, timeout=120)
            im = Image.open(BytesIO(r.stdout)).convert("RGB")
    except Exception:  # noqa: BLE001 - a miniatura que não abre vira um quadro cinza: a folha sai assim mesmo
        return Image.new("RGB", (w, h), (90, 90, 90))
    im.thumbnail((w, h))
    return im


def folha_da_edicao(pasta_video: Path, roteiro) -> Path:
    """O que aparece na tela no meio de cada trecho, com o id, o tempo no vídeo e a fala (a revisão da decupagem olha)."""
    from PIL import Image, ImageDraw

    from servidor.roteiro_de_edicao import palavras_do_trecho
    cw, ch = CELULA
    linhas = math.ceil(len(roteiro.trechos) / COLUNAS_DA_EDICAO)
    folha = Image.new("RGB", (COLUNAS_DA_EDICAO * cw, linhas * ch), (18, 18, 22))
    d = ImageDraw.Draw(folha)
    fonte, t = _fonte(15), 0.0
    for i, trecho in enumerate(roteiro.trechos):
        x, y = i % COLUNAS_DA_EDICAO * cw, i // COLUNAS_DA_EDICAO * ch
        mini = _miniatura(pasta_video, *_o_que_aparece(trecho))
        folha.paste(mini, (x + 2 + (cw - 4 - mini.width) // 2, y + (MINIATURA[1] - mini.height) // 2))
        fala = " ".join(p["palavra"] for p in palavras_do_trecho(pasta_video, trecho)) or f"({trecho.motivo or trecho.arquivo})"
        texto, linha = [f"{trecho.id} · {tempo(t)}"], ""
        for palavra in fala.split():
            if fonte.getlength(f"{linha} {palavra}") > cw - 12 and linha:
                texto.append(linha)
                linha = palavra
            else:
                linha = f"{linha} {palavra}".strip()
        texto.append(linha)
        for k, frase in enumerate(texto[:4]):
            d.text((x + 6, y + MINIATURA[1] + 2 + k * 17), frase, font=fonte, fill=(255, 212, 0) if k == 0 else (235, 235, 235))
        t += trecho.duracao
    destino = pasta_video / FOLHA_DA_EDICAO
    folha.save(destino, quality=85)
    return destino
