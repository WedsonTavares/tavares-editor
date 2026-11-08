"""O vídeo feito com o meu material (tarefa 20, decisões Q37 a Q39): as pastas, o envio, a lista e a etapa 6M.

A pasta do vídeo ganha material/, com uma subpasta por tipo. O que chega pela tela ou é posto direto pelo Explorer
aparece na lista. A etapa 6M mede cada mídia (duração, resolução, se tem som) pelo FFmpeg e transcreve as falas pelo
VoiceStudio, com o tempo de cada palavra; o resultado fica em material/inventario.json e material/transcricoes/.
Nada é sobrescrito: nome repetido ganha um número.
"""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from servidor.conferencia_video import achar_ffmpeg

PASTA = "material"
TIPOS = ("gravacoes", "audios", "fotos", "musicas", "outros")
INVENTARIO = "inventario.json"
TRANSCRICOES = "transcricoes"
COM_FALA = ("gravacoes", "audios")  # o que a 6M transcreve
EXTENSOES = {
    "gravacoes": (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"),
    "audios": (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".opus"),
    "fotos": (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp"),
    "musicas": (".mp3", ".wav", ".m4a", ".ogg", ".flac"),
}


class MaterialRecusado(Exception):
    pass


def criar_pastas(pasta_video: Path) -> None:
    for tipo in TIPOS:
        (pasta_video / PASTA / tipo).mkdir(parents=True, exist_ok=True)


def _nome_seguro(nome: str) -> str:
    """Só o nome do arquivo, sem pasta e sem os caracteres que o Windows recusa."""
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(nome.replace("\\", "/")).name).strip(" .")
    if not nome:
        raise MaterialRecusado("Nome de arquivo vazio.")
    return nome[:150]


def nome_livre(pasta: Path, nome: str) -> Path:
    alvo = pasta / nome
    n = 2
    while alvo.exists():
        alvo = pasta / f"{Path(nome).stem} ({n}){Path(nome).suffix}"
        n += 1
    return alvo


def guardar(pasta_video: Path, tipo: str, nome: str, pedacos) -> Path:
    """Grava o arquivo enviado na subpasta do tipo, sem sobrescrever nada. `pedacos`: os bytes, em partes."""
    if tipo not in TIPOS:
        raise MaterialRecusado(f"Tipo desconhecido: {tipo}.")
    destino_pasta = pasta_video / PASTA / tipo
    destino_pasta.mkdir(parents=True, exist_ok=True)
    destino = nome_livre(destino_pasta, _nome_seguro(nome))
    parcial = destino.with_name(destino.name + ".enviando")
    try:
        with open(parcial, "wb") as f:
            for pedaco in pedacos:
                f.write(pedaco)
        os.replace(parcial, nome_livre(destino_pasta, destino.name))  # outro envio com o mesmo nome pode ter chegado antes
    except BaseException:
        parcial.unlink(missing_ok=True)
        raise
    return destino


def _arquivos(pasta_video: Path) -> list[tuple[str, Path]]:
    achados = []
    for tipo in TIPOS:
        pasta = pasta_video / PASTA / tipo
        if pasta.is_dir():
            achados += [(tipo, a) for a in sorted(pasta.iterdir()) if a.is_file() and not a.name.endswith(".enviando")
                        and not a.name.startswith(".")]
    return achados


def inventario(pasta_video: Path) -> dict:
    try:
        return json.loads((pasta_video / PASTA / INVENTARIO).read_text(encoding="utf-8"))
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
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(arquivo)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    video = re.search(r"Stream #[^\n]*Video:[^\n]*?, (\d{2,5})x(\d{2,5})", info)
    return {"duracao": round(int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)), 2) if dur else None,
            "largura": int(video.group(1)) if video else None, "altura": int(video.group(2)) if video else None,
            "tem_som": bool(re.search(r"Stream #[^\n]*Audio:", info))}


def _audio_para_transcrever(arquivo: Path, destino: Path) -> None:
    """O som da mídia em WAV mono 16 kHz, o que a transcrição espera."""
    ffmpeg = achar_ffmpeg()
    r = subprocess.run([ffmpeg, "-hide_banner", "-y", "-i", str(arquivo), "-vn", "-ac", "1", "-ar", "16000", str(destino)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    if r.returncode != 0 or not destino.exists():
        raise MaterialRecusado(f"Não consegui tirar o som de {arquivo.name}.")


def medir_e_transcrever(pasta_video: Path, transcrever_palavras, registrar) -> dict:
    """A etapa 6M: mede tudo e transcreve as falas das gravações e dos áudios. O que já foi medido e não mudou fica."""
    antes = inventario(pasta_video)
    novo = {}
    arquivos = _arquivos(pasta_video)
    if not any(tipo in COM_FALA or tipo == "fotos" for tipo, _ in arquivos):
        raise MaterialRecusado("Ainda não há material: envie as gravações, áudios ou fotos na aba Material e rode de novo.")
    pasta_transcricoes = pasta_video / PASTA / TRANSCRICOES
    pasta_transcricoes.mkdir(exist_ok=True)
    for n, (tipo, arquivo) in enumerate(arquivos, start=1):
        chave, assinatura = _chave(tipo, arquivo), _assinatura(arquivo)
        if antes.get(chave, {}).get("assinatura") == assinatura:
            novo[chave] = antes[chave]
            continue
        registrar(f"Medindo {n}/{len(arquivos)}: {chave}")
        info = {**medir(arquivo), "assinatura": assinatura, "fala": False, "palavras": 0}
        if tipo in COM_FALA and info["tem_som"]:
            registrar(f"Transcrevendo {chave} (as falas, com o tempo de cada palavra)...")
            with tempfile.TemporaryDirectory() as tmp:
                wav = Path(tmp) / "som.wav"
                _audio_para_transcrever(arquivo, wav)
                transcricao = transcrever_palavras(wav)
            saida = pasta_transcricoes / f"{tipo}--{arquivo.stem}.json"
            saida.write_text(json.dumps({"arquivo": chave, **transcricao}, ensure_ascii=False, indent=2), encoding="utf-8")
            info.update(fala=bool(transcricao.get("palavras")), palavras=len(transcricao.get("palavras") or []),
                        transcricao=f"{TRANSCRICOES}/{saida.name}")
        novo[chave] = info
    (pasta_video / PASTA / INVENTARIO).write_text(json.dumps(novo, ensure_ascii=False, indent=2), encoding="utf-8")
    return novo
