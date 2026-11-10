"""O projeto do motor do documentário (estilo 2, tarefa 14), conferido antes de baixar imagem ou narrar.

A trava de tipo único: toda imagem do projeto (a da capa e as das seções) vem marcada com o tipo em "tipos_das_imagens"
(pintura, gravura ou foto) e tem de ser do tipo do canal. Misturar tipos foi o que reprovou o Vídeo 01.
A narração de cada seção fica em narracao/*.txt, com até 4.000 caracteres (o limite do VoiceStudio por parte).
"""
import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

LIMITE_POR_PARTE = 4000
FORMATO = {"largura": 1920, "altura": 1080, "fps": 30}
PADROES = {"pausa_entre_secoes_seg": 0.8, "segundos_por_imagem": 18, "volume_musica": 0.12}


class ProjetoInvalido(Exception):
    pass


class Capa(BaseModel):
    model_config = ConfigDict(extra="allow")
    imagem: str
    linha1: str
    linha2: str = ""


class Secao(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    titulo: str
    texto: str
    imagens: list[str]

    @field_validator("imagens")
    @classmethod
    def com_imagem(cls, v):
        if not v:
            raise ValueError("seção sem imagem")
        return v

    @field_validator("texto")
    @classmethod
    def dentro_de_narracao(cls, v: str) -> str:
        caminho = PurePosixPath(v.replace("\\", "/"))
        if caminho.is_absolute() or ".." in caminho.parts or caminho.parts[:1] != ("narracao",):
            raise ValueError("o texto da seção precisa ficar em narracao/, dentro da pasta do vídeo")
        return str(caminho)


class Curtir(BaseModel):
    """Tarefa 31: o botão de like, na palavra do like da narração de uma seção (o motor acha o instante dela)."""
    model_config = ConfigDict(extra="forbid")
    secao: str
    em: str = Field(min_length=1)
    texto: str | None = Field(default=None, max_length=20)
    cor: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    inscrever: bool = True  # tarefa 43: o INSCREVA-SE entra embaixo do CURTIR; false deixa só o CURTIR
    som: bool = True        # tarefa 46: false, o botão entra em silêncio (o do meio do vídeo, sem o pedido falado)


class ProjetoDocumentario(BaseModel):
    model_config = ConfigDict(extra="allow")
    titulo: str
    capa: Capa
    secoes: list[Secao]
    tipos_das_imagens: dict[str, Literal["pintura", "gravura", "foto"]]
    curtir: Curtir | None = None
    pronuncia: dict[str, str] | None = None  # o nome que a voz lê errado e como ela deve ler ({"Arles": "Árlis"})

    @field_validator("secoes")
    @classmethod
    def secoes_ok(cls, v):
        if not v:
            raise ValueError("o projeto não tem seções")
        ids = [s.id for s in v]
        if len(set(ids)) != len(ids):
            raise ValueError("há seções com o mesmo id")
        return v


def _texto(pasta: Path, secao: dict) -> str:
    return (pasta / secao["texto"]).read_text(encoding="utf-8").strip()


def validar_e_completar(pasta: Path, tipo_do_canal: str, voz: dict | None, arquivo_saida: str) -> dict:
    """Confere o projeto que o Claude escreveu e põe o que é do painel (formato, voz, nome do MP4). Devolve o projeto."""
    arquivo = pasta / "projeto.json"
    try:
        bruto = json.loads(arquivo.read_text(encoding="utf-8"))
        ProjetoDocumentario.model_validate(bruto)
    except FileNotFoundError as e:
        raise ProjetoInvalido("O Claude não entregou o projeto.json.") from e
    except (ValueError, ValidationError) as e:
        if isinstance(e, ValidationError):
            erro = e.errors()[0]
            detalhe = f"{'.'.join(str(p) for p in erro['loc'])}: {erro['msg'].removeprefix('Value error, ')}"
        else:
            detalhe = str(e).splitlines()[0]
        raise ProjetoInvalido(f"O projeto.json não serve para o motor do documentário ({detalhe[:200]}).") from e
    problemas = []
    for secao in bruto["secoes"]:
        try:
            texto = _texto(pasta, secao)
        except OSError:
            problemas.append(f"a seção {secao['id']} aponta para {secao['texto']}, que não existe")
            continue
        if not texto:
            problemas.append(f"a seção {secao['id']} está sem narração")
        elif len(texto) > LIMITE_POR_PARTE:
            problemas.append(f"a narração da seção {secao['id']} tem {len(texto):,} caracteres (o máximo é 4.000 por parte; "
                             "divida em duas seções)".replace(",", "."))
    if (curtir := bruto.get("curtir")):
        problemas += _problemas_do_curtir(pasta, bruto["secoes"], curtir)
    if problemas:
        raise ProjetoInvalido("O projeto.json não serve para o motor do documentário: " + "; ".join(problemas[:4]) + ".")
    tipos = bruto["tipos_das_imagens"]
    fora = sorted(img for img in imagens_do_projeto(bruto) if tipos.get(img) != tipo_do_canal)
    if fora:
        descricao = ", ".join(f"{img} ({tipos.get(img, 'sem tipo')})" for img in fora[:8])
        raise ProjetoInvalido(f"Trava do tipo único: o canal usa só {tipo_do_canal}, e estas imagens não são: {descricao}"
                              + (f" e mais {len(fora) - 8}" if len(fora) > 8 else "") + ". Troque por imagens do tipo do canal.")
    projeto = {**PADROES, **bruto, "formato": FORMATO, "arquivo_saida": arquivo_saida, "tipo_imagem": tipo_do_canal}
    if voz:
        projeto["voz"] = {**bruto.get("voz", {}), **voz}
    arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return projeto


def _palavras(texto: str) -> list[str]:
    """Como o motor compara: sem acento, sem maiúscula, sem pontuação."""
    return re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower())


def _problemas_do_curtir(pasta: Path, secoes: list[dict], curtir: dict) -> list[str]:
    secao = next((s for s in secoes if s["id"] == curtir["secao"]), None)
    if secao is None:
        return [f"o botão de like (\"curtir\") aponta para a seção {curtir['secao']}, que não existe"]
    try:
        ditas, alvo = _palavras(_texto(pasta, secao)), _palavras(curtir["em"])
    except OSError:
        return []  # a seção sem texto já está na lista
    if not alvo or not any(ditas[i:i + len(alvo)] == alvo for i in range(len(ditas))):
        return [f"a palavra do botão de like (\"{curtir['em']}\") não está na narração da seção {secao['id']}; "
                "use a palavra como está no texto"]
    return []


def como_cenas(pasta: Path, projeto: dict) -> dict:
    """O projeto com as seções no formato de cenas (id e fala), para a conferência da narração e do vídeo final, que é
    a mesma do mapa (decisão: a narração e o vídeo final passam por conferência automática). As pausas são as do motor:
    entre as seções, e 2,5 s depois da última."""
    pausa = float(projeto.get("pausa_entre_secoes_seg", PADROES["pausa_entre_secoes_seg"]))
    cenas = []
    for s in projeto.get("secoes", []):
        try:
            texto = _texto(pasta, s)
        except OSError:
            texto = ""
        cenas.append({"id": s["id"], "texto": texto, "fala": texto})
    return {**projeto, "cenas": cenas, "pausa_entre_cenas": pausa, "respiro_inicial": 0, "respiro_final": max(0.0, 2.5 - pausa)}


def arquivo_da_imagem(nome: str) -> str:
    """O nome com que o motor do documentário guarda a imagem em imagens/ (o mesmo `slug` de motores/documentario/
    montar_video.py; um teste confere que os dois batem). O banco de assets usa para trazer uma imagem sem baixar."""
    stem, ext = os.path.splitext(nome)
    ascii_ = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", ascii_).strip("_")[:60]
    h = hashlib.md5(nome.encode("utf-8")).hexdigest()[:6]
    ext = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".gif") else ".jpg"
    return f"{s}_{h}{ext}"


def imagens_do_projeto(projeto: dict) -> list[str]:
    """Todas as imagens do projeto, sem repetir: a da capa primeiro, depois as das seções, na ordem."""
    nomes = [projeto.get("capa", {}).get("imagem"), *(img for s in projeto.get("secoes", []) for img in s.get("imagens", []))]
    return list(dict.fromkeys(n for n in nomes if n))
