"""O vídeo feito com o meu material (tarefa 20, decisões Q37 a Q39): as pastas, o envio, a lista e a etapa 6M.

A pasta do vídeo ganha material/, com uma subpasta por tipo. O que chega pela tela ou é posto direto pelo Explorer
aparece na lista. A etapa 6M mede cada mídia (duração, resolução, se tem som) pelo FFmpeg e transcreve as falas pelo
VoiceStudio, com o tempo de cada palavra; o resultado fica em material/inventario.json e material/transcricoes/.
Nada é sobrescrito: nome repetido ganha um número.
"""
import asyncio
import json
import os
import re
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from servidor.conferencia_video import achar_ffmpeg

PASTA = "material"
TIPOS = ("gravacoes", "audios", "fotos", "musicas", "outros")
INVENTARIO = "inventario.json"
TRANSCRICOES = "transcricoes"
COM_FALA = ("gravacoes", "audios")  # o que a 6M transcreve
EXTENSOES = {  # o que cada campo aceita (a tela recebe esta lista pela API); o resto vai em "outros"
    "gravacoes": (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mts", ".m2ts", ".3gp", ".wmv", ".flv", ".mpg", ".mpeg",
                  ".ts", ".mxf"),
    "audios": (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".opus", ".wma", ".amr", ".3ga"),
    "fotos": (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp", ".gif", ".tif", ".tiff", ".avif"),
    "musicas": (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus"),
}


class MaterialRecusado(Exception):
    pass


COMPARTILHADO = "material-compartilhado.json"  # tarefa 24: o corte vertical filho usa o material do vídeo pai
# tarefa 103: o que se usa em todo vídeo do perfil (a marca do canal, os efeitos sonoros, os emojis, as músicas) fica uma
# vez só, na pasta do estúdio do perfil; o roteiro de edição usa pelo caminho "comum/…"
MIDIA_COMUM = "04_midia_comum"
MIDIA_COMUM_ANOTADA = "midia-comum.json"  # em material/: onde fica a mídia comum do perfil deste vídeo
COMUM = "comum"


def pasta_do_material(pasta_video: Path) -> Path:
    """A pasta material/ do vídeo, ou a do vídeo pai quando o material é compartilhado (corte vertical filho). É um
    apontador num arquivo, e não um atalho do sistema: a Lixeira do Windows poderia seguir o atalho e levar o material
    do pai junto com o filho."""
    apontador = pasta_video / COMPARTILHADO
    if apontador.is_file():
        try:
            return (pasta_video / json.loads(apontador.read_text(encoding="utf-8"))["video"] / PASTA).resolve()
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return pasta_video / PASTA


def compartilhar(pasta_filho: Path, pasta_pai: Path) -> None:
    """O filho passa a usar o material do pai. O caminho é relativo (a pasta do estúdio pode mudar de lugar) e com "/"
    (o mesmo apontador abre no Windows e no Linux)."""
    relativo = Path(os.path.relpath(pasta_pai, pasta_filho)).as_posix()
    (pasta_filho / COMPARTILHADO).write_text(json.dumps({"video": relativo}, ensure_ascii=False), encoding="utf-8")


def compartilhado(pasta_video: Path) -> bool:
    return (pasta_video / COMPARTILHADO).is_file()


# tarefa 113: o material numa pasta só. As subpastas do padrão da Edilaine (e os nomes parecidos) dizem o campo de cada
# arquivo; fora delas, vale a extensão. A gameplay é gravação sem fala: a 6M mede e não transcreve o som do jogo.
SEM_FALA = "sem-fala.json"
SUBPASTAS = (
    (("video_jogo", "videos_jogo", "gameplay", "jogo"), "gravacoes", True),
    (("video_apresentadora", "apresentadora", "camera", "gravacoes"), "gravacoes", False),
    (("audio_voz", "voz", "narracao", "audio", "audios"), "audios", False),
    (("fotos_e_prints", "fotos", "prints", "imagens"), "fotos", False),
    (("musica", "musicas", "trilha"), "musicas", False),
    (("efeitos_sonoros", "efeitos", "sons", "legendas_srt", "legendas", "outros"), "outros", False),
)
EXTENSOES_DE_OUTROS = (".srt", ".vtt", ".ass")  # a legenda vem junto; documento e planilha ficam de fora
NAO_E_MATERIAL = ("desktop.ini", "thumbs.db")
PROFUNDIDADE_DA_PASTA = 4


def _nome_simples(nome: str) -> str:
    import unicodedata
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento).strip("_")


def _campo(origem: Path, arquivo: Path) -> tuple[str | None, bool]:
    """O campo do arquivo (e se é gravação sem fala), pela subpasta mais perto dele; senão, pela extensão."""
    for pasta in arquivo.relative_to(origem).parents:
        nome = _nome_simples(pasta.name)
        for nomes, campo, sem_fala_ in SUBPASTAS:
            if nome in nomes:
                return campo, sem_fala_
    ext = arquivo.suffix.lower()
    if ext in EXTENSOES_DE_OUTROS:
        return "outros", False
    for campo in ("gravacoes", "audios", "fotos"):
        if ext in EXTENSOES[campo]:
            return campo, False
    return (None, False)


def sem_fala(pasta_video: Path) -> set[str]:
    """As gravações sem fala do material ("gravacoes/jogo.mp4"): a 6M mede e não transcreve."""
    try:
        return set(json.loads((pasta_do_material(pasta_video) / SEM_FALA).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return set()


def importar_pasta(pasta_video: Path, origem: Path) -> dict:
    """Põe no material tudo o que está na pasta escolhida, cada arquivo no seu campo. O arquivo vem por link no mesmo
    disco (sem ocupar espaço de novo) ou por cópia, e nada é sobrescrito: o nome que já está no campo fica como está."""
    import shutil
    base = pasta_do_material(pasta_video)
    vieram, ja_estavam, ignorados, sem_fala_novos = [], [], [], []
    arquivos = sorted(a for a in origem.rglob("*") if a.is_file() and len(a.relative_to(origem).parts) <= PROFUNDIDADE_DA_PASTA)
    for arquivo in arquivos:
        relativo = arquivo.relative_to(origem).as_posix()
        if arquivo.name.startswith(".") or arquivo.name.lower() in NAO_E_MATERIAL or arquivo.name.endswith(".enviando"):
            continue
        campo, e_gameplay = _campo(origem, arquivo)
        if campo is None:
            ignorados.append(relativo)
            continue
        destino = base / campo / arquivo.name
        chave = f"{campo}/{arquivo.name}"
        if destino.exists():
            ja_estavam.append(chave)
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(arquivo, destino)
        except OSError:  # outro disco, ou um sistema de arquivos sem link
            shutil.copy2(arquivo, destino)
        vieram.append(chave)
        if e_gameplay:
            sem_fala_novos.append(chave)
    if sem_fala_novos:
        (base / SEM_FALA).write_text(json.dumps(sorted(sem_fala(pasta_video) | set(sem_fala_novos)), ensure_ascii=False),
                                     encoding="utf-8")
    return {"vieram": vieram, "ja_estavam": ja_estavam, "ignorados": ignorados}


def gravar_midia_comum(pasta_video: Path, pasta_comum: Path) -> None:
    """Anota em material/ onde fica a mídia comum do perfil (a 6M anota; o roteiro e o motor leem)."""
    destino = pasta_do_material(pasta_video) / MIDIA_COMUM_ANOTADA
    texto = json.dumps({"pasta": str(Path(pasta_comum).resolve())}, ensure_ascii=False)
    if not destino.is_file() or destino.read_text(encoding="utf-8") != texto:
        destino.write_text(texto, encoding="utf-8")


def pasta_comum(pasta_video: Path) -> Path | None:
    """A mídia comum do perfil deste vídeo, ou None (o perfil não tem, ou a 6M ainda não anotou)."""
    try:
        pasta = Path(json.loads((pasta_do_material(pasta_video) / MIDIA_COMUM_ANOTADA).read_text(encoding="utf-8"))["pasta"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return pasta if pasta.is_dir() else None


def arquivo_do_material(pasta_video: Path, relativo: str) -> Path:
    """O arquivo que o roteiro de edição cita: dentro de material/ ("fotos/coliseu.jpg") ou da mídia comum do perfil
    ("comum/efeitos_sonoros/navi.wav")."""
    partes = Path(relativo).parts
    if partes and partes[0] == COMUM:
        comum = pasta_comum(pasta_video)
        return (comum if comum else pasta_do_material(pasta_video) / COMUM).joinpath(*partes[1:])
    return pasta_do_material(pasta_video) / relativo


MIDIA_NO_PEDIDO = 120  # a lista da mídia comum no pedido da decupagem para aqui


def midia_comum_para_o_pedido(pasta_video: Path) -> str:
    """A mídia comum do perfil, um arquivo por linha, com a duração (o caminho já no formato "comum/…" do roteiro)."""
    comum = pasta_comum(pasta_video)
    if comum is None:
        return ""
    extensoes = {e for tipo in ("gravacoes", "audios", "fotos", "musicas") for e in EXTENSOES[tipo]}
    linhas = []
    for arquivo in sorted(p for p in comum.rglob("*") if p.is_file() and p.suffix.lower() in extensoes):
        if len(linhas) == MIDIA_NO_PEDIDO:
            linhas.append(f"- (e mais arquivos em {comum})")
            break
        relativo = f"{COMUM}/{arquivo.relative_to(comum).as_posix()}"
        if arquivo.suffix.lower() in EXTENSOES["fotos"]:
            linhas.append(f"- {relativo}: imagem")
            continue
        try:
            medida = medir(arquivo)
        except MaterialRecusado:
            medida = {}
        partes = [f"{medida['duracao']:.1f} s" if medida.get("duracao") else "sem duração"]
        if medida.get("largura"):
            partes.append(f"{medida['largura']}x{medida['altura']}")
        linhas.append(f"- {relativo}: {', '.join(partes)}")
    return "\n".join(linhas)


def criar_pastas(pasta_video: Path) -> None:
    for tipo in TIPOS:
        (pasta_video / PASTA / tipo).mkdir(parents=True, exist_ok=True)


TAMANHO_DO_NOME = 100  # a pasta do vídeo no Windows já é longa: com o nome, o caminho não pode passar de 260
PARCIAL_ESQUECIDO_H = 12  # o parcial de um envio que caiu (painel fechado à força) sai depois disso


def _nome_seguro(nome: str) -> str:
    """Só o nome do arquivo, sem pasta e sem os caracteres que o Windows recusa. Nome longo é cortado no meio,
    mantendo a extensão."""
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(nome.replace("\\", "/")).name).strip(" .")
    if not nome:
        raise MaterialRecusado("Nome de arquivo vazio.")
    extensao = Path(nome).suffix[:12]
    return nome if len(nome) <= TAMANHO_DO_NOME else nome[:TAMANHO_DO_NOME - len(extensao)].rstrip(" .") + extensao


def nome_livre(pasta: Path, nome: str) -> Path:
    alvo = pasta / nome
    n = 2
    while alvo.exists():
        alvo = pasta / f"{Path(nome).stem} ({n}){Path(nome).suffix}"
        n += 1
    return alvo


def nome_aceito(tipo: str, nome: str) -> str:
    """O nome seguro do arquivo, se ele cabe no tipo. Um formato de outro tipo é recusado com o caminho certo."""
    if tipo not in TIPOS:
        raise MaterialRecusado(f"Tipo desconhecido: {tipo}.")
    nome = _nome_seguro(nome)
    if tipo in EXTENSOES and Path(nome).suffix.lower() not in EXTENSOES[tipo]:
        aceitos = ", ".join(EXTENSOES[tipo])
        raise MaterialRecusado(f"{nome} não parece ser de {tipo} (aceito {aceitos}). Se for outra coisa, mande em outros.")
    return nome


class Envio:
    """Um arquivo chegando: grava num arquivo parcial (com nome único, para dois envios do mesmo nome não se misturarem)
    e só no fim põe no nome final, sem sobrescrever nada. O parcial de um envio que caiu há muito tempo é apagado."""

    def __init__(self, pasta_video: Path, tipo: str, nome: str):
        if compartilhado(pasta_video):  # o envio iria para o material do pai, sem você ver
            raise MaterialRecusado("Este corte vertical usa o material do vídeo de origem: envie os arquivos por lá.")
        self.nome = nome_aceito(tipo, nome)
        self.pasta = pasta_do_material(pasta_video) / tipo
        self.pasta.mkdir(parents=True, exist_ok=True)
        _tirar_parciais_esquecidos(self.pasta)
        self.parcial = self.pasta / f".{uuid.uuid4().hex[:8]}.enviando"
        self._arquivo = open(self.parcial, "wb")

    def escrever(self, pedaco: bytes) -> None:
        self._arquivo.write(pedaco)

    def concluir(self) -> Path:
        self._arquivo.close()
        destino = nome_livre(self.pasta, self.nome)
        os.replace(self.parcial, destino)
        return destino

    def desistir(self) -> None:
        self._arquivo.close()
        self.parcial.unlink(missing_ok=True)


def _tirar_parciais_esquecidos(pasta: Path) -> None:
    limite = time.time() - PARCIAL_ESQUECIDO_H * 3600
    for parcial in pasta.glob(".*.enviando"):
        try:
            if parcial.stat().st_mtime < limite:
                parcial.unlink()
        except OSError:
            pass  # outro envio está usando, ou o Windows ainda segura o arquivo: fica para a próxima


async def receber(pasta_video: Path, tipo: str, nome: str, pedacos) -> Path:
    """Grava o arquivo na subpasta do tipo, sem sobrescrever nada, com o corpo da requisição chegando aos poucos (um vídeo
    de vários GB não cabe na memória). O disco trabalha fora do laço do servidor, para o painel não travar. Se a conexão
    cair no meio, o parcial é apagado."""
    envio = await asyncio.to_thread(Envio, pasta_video, tipo, nome)
    try:
        async for pedaco in pedacos:
            await asyncio.to_thread(envio.escrever, pedaco)
        return await asyncio.to_thread(envio.concluir)
    except BaseException:
        await asyncio.to_thread(envio.desistir)
        raise


def _arquivos(pasta_video: Path) -> list[tuple[str, Path]]:
    achados = []
    for tipo in TIPOS:
        pasta = pasta_do_material(pasta_video) / tipo
        if pasta.is_dir():
            achados += [(tipo, a) for a in sorted(pasta.iterdir()) if a.is_file() and not a.name.endswith(".enviando")
                        and not a.name.startswith(".")]
    return achados


OPCOES = "opcoes.json"  # as escolhas do vídeo de material (por enquanto, os cortes verticais da tarefa 22)


def aceita_cortes_verticais(formato: str) -> bool:
    """Cortes verticais filhos (Q41) só saem de um vídeo Longo: o Vertical já é vertical."""
    return formato == "longo"


def opcoes(pasta_video: Path) -> dict:
    try:
        dados = json.loads((pasta_do_material(pasta_video) / OPCOES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    return {"cortes_verticais": bool(dados.get("cortes_verticais", False)) if isinstance(dados, dict) else False}


def gravar_opcoes(pasta_video: Path, cortes_verticais: bool) -> dict:
    arq = pasta_do_material(pasta_video) / OPCOES
    arq.parent.mkdir(parents=True, exist_ok=True)
    temp = arq.with_suffix(".tmp")
    temp.write_text(json.dumps({"cortes_verticais": cortes_verticais}), encoding="utf-8")
    os.replace(temp, arq)
    return opcoes(pasta_video)


def arquivo_da_transcricao(pasta_video: Path, relativo: str) -> Path:
    """Onde fica a transcrição de um arquivo do material ("gravacoes/camera.mp4"): com o tipo e a extensão no nome."""
    return pasta_do_material(pasta_video) / TRANSCRICOES / f"{Path(relativo).parts[0]}--{Path(relativo).name}.json"


def inventario(pasta_video: Path) -> dict:
    try:
        return json.loads((pasta_do_material(pasta_video) / INVENTARIO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _chave(tipo: str, arquivo: Path) -> str:
    return f"{tipo}/{arquivo.name}"


def _assinatura(arquivo: Path) -> str:
    s = arquivo.stat()
    return f"{s.st_size}-{int(s.st_mtime)}"


def listar(pasta_video: Path) -> list[dict]:
    """Tudo o que está em material/ (enviado pela tela ou posto pelo Explorer), com o que a 6M já mediu."""
    medido = inventario(pasta_video)
    lista = []
    for tipo, arquivo in _arquivos(pasta_video):
        info = medido.get(_chave(tipo, arquivo), {})
        atual = info.get("assinatura") == _assinatura(arquivo)
        lista.append({"tipo": tipo, "nome": arquivo.name, "tamanho": arquivo.stat().st_size, "medido": atual,
                      **({k: info.get(k) for k in ("duracao", "largura", "altura", "tem_som", "fala", "palavras")} if atual else {})})
    return lista


def medir(arquivo: Path) -> dict:
    """Duração, resolução e se tem som, pelo `ffmpeg -i` (o ffprobe nem sempre vem junto)."""
    if arquivo.suffix.lower() in EXTENSOES["fotos"]:
        try:
            from PIL import Image
            with Image.open(arquivo) as img:
                return {"duracao": None, "largura": img.width, "altura": img.height, "tem_som": False}
        except Exception:  # noqa: BLE001 - foto que o Pillow não abre (HEIC, por exemplo): fica sem as medidas
            return {"duracao": None, "largura": None, "altura": None, "tem_som": False}
    ffmpeg = achar_ffmpeg()
    if not ffmpeg:
        raise MaterialRecusado("O FFmpeg não está instalado. Abra Configurações > Programas e instale.")
    try:
        info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(arquivo)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=120).stderr
    except subprocess.TimeoutExpired as e:
        raise MaterialRecusado(f"O FFmpeg levou mais de 2 minutos só para ler {arquivo.name}. O arquivo pode estar "
                               "corrompido: abra no player e, se não tocar, tire da pasta.") from e
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    # a capa de um MP3 aparece como vídeo "(attached pic)": não é imagem em movimento
    video = re.search(r"Stream #[^\n]*Video:(?![^\n]*attached pic)[^\n]*?, (\d{2,5})x(\d{2,5})", info)
    largura, altura = (int(video.group(1)), int(video.group(2))) if video else (None, None)
    rotacao = re.search(r"rotation of (-?[\d.]+) degrees|rotate\s*:\s*(-?\d+)", info)
    if video and rotacao and round(abs(float(rotacao.group(1) or rotacao.group(2)))) % 180 == 90:
        largura, altura = altura, largura  # o celular grava deitado e marca a rotação: em pé, é vertical
    quadros = re.search(r"Stream #[^\n]*Video:(?![^\n]*attached pic)[^\n]*?, ([\d.]+) fps", info)  # tarefa 105
    return {"duracao": round(int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)), 2) if dur else None,
            "largura": largura, "altura": altura, "tem_som": bool(re.search(r"Stream #[^\n]*Audio:", info)),
            **({"fps": float(quadros.group(1))} if quadros else {})}


def _audio_para_transcrever(arquivo: Path, destino: Path) -> None:
    """O som da mídia em WAV mono 16 kHz, o que a transcrição espera."""
    ffmpeg = achar_ffmpeg()
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-y", "-i", str(arquivo), "-vn", "-ac", "1", "-ar", "16000", str(destino)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    except subprocess.TimeoutExpired as e:
        raise MaterialRecusado(f"Tirar o som de {arquivo.name} levou mais de 30 minutos. Confira se o arquivo toca.") from e
    if r.returncode != 0 or not destino.exists():
        raise MaterialRecusado(f"Não consegui tirar o som de {arquivo.name}.")


def medir_e_transcrever(pasta_video: Path, transcrever_palavras, registrar) -> dict:
    """A etapa 6M: mede tudo e transcreve as falas das gravações e dos áudios. O que já foi medido e não mudou fica."""
    antes = inventario(pasta_video)
    novo = {}
    arquivos = _arquivos(pasta_video)
    if not any(tipo in COM_FALA or tipo == "fotos" for tipo, _ in arquivos):
        raise MaterialRecusado("Ainda não há material: envie as gravações, áudios ou fotos na aba Material e rode de novo.")
    pasta_transcricoes = pasta_do_material(pasta_video) / TRANSCRICOES
    pasta_transcricoes.mkdir(exist_ok=True)
    sem_fala_ = sem_fala(pasta_video)  # tarefa 113: a gameplay (o som do jogo não é fala)
    for n, (tipo, arquivo) in enumerate(arquivos, start=1):
        chave, assinatura = _chave(tipo, arquivo), _assinatura(arquivo)
        if antes.get(chave, {}).get("assinatura") == assinatura:
            novo[chave] = antes[chave]
            continue
        registrar(f"Medindo {n}/{len(arquivos)}: {chave}")
        info = {**medir(arquivo), "assinatura": assinatura, "fala": False, "palavras": 0}
        if tipo in COM_FALA and info["tem_som"] and chave not in sem_fala_:
            registrar(f"Transcrevendo {chave} (as falas, com o tempo de cada palavra)...")
            with tempfile.TemporaryDirectory() as tmp:
                wav = Path(tmp) / "som.wav"
                _audio_para_transcrever(arquivo, wav)
                transcricao = transcrever_palavras(wav)
            saida = arquivo_da_transcricao(pasta_video, chave)  # com a extensão: fala.mp4 e fala.mov não se misturam
            saida.write_text(json.dumps({"arquivo": chave, **transcricao}, ensure_ascii=False, indent=2), encoding="utf-8")
            info.update(fala=bool(transcricao.get("palavras")), palavras=len(transcricao.get("palavras") or []),
                        transcricao=f"{TRANSCRICOES}/{saida.name}")
        novo[chave] = info
        _gravar_inventario(pasta_video, {**antes, **novo})  # a cada arquivo: se cair no meio, o que foi medido fica
    _gravar_inventario(pasta_video, novo)  # no fim, só o que ainda está na pasta
    return novo


def _gravar_inventario(pasta_video: Path, medido: dict) -> None:
    arq = pasta_do_material(pasta_video) / INVENTARIO
    temp = arq.with_suffix(".tmp")
    temp.write_text(json.dumps(medido, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, arq)
