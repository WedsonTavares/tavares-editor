"""Pacote de publicação (etapa 11): título, descrição e tags dentro dos limites do YouTube, mais os lembretes.

O painel não envia nada ao YouTube (decisão Q25): você copia os campos e sobe o vídeo no YouTube Studio.
"""
import json
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

from servidor.capa import ARQUIVO as CAPA

ARQUIVO = "pacote.json"
LEMBRETES = [
    'Marque "conteúdo alterado ou sintético" no envio: a narração usa voz clonada.',
    "Confira a miniatura e o título no celular antes de publicar.",
    # 12/11: os títulos saíam publicados com hashtags grudadas ("... #pompeu #roma #historia"), algumas de outro vídeo
    "Publique o título como está: ele é a primeira fala do vídeo. Hashtag não vai no título: as da descrição já estão "
    "certas, e só as do assunto deste vídeo.",
]


class CapaDoPacote(BaseModel):
    """Tarefa 47: o texto da capa (2 a 4 palavras), a palavra em amarelo e de onde sai a imagem (a cena ou o instante)."""
    texto: str
    destaque: str | None = None
    cena: str | None = None
    instante: float | None = None

    @field_validator("texto")
    @classmethod
    def texto_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("o texto da capa está vazio")
        return v


class Pacote(BaseModel):
    titulo: str
    descricao: str
    tags: list[str]
    # tarefa 47 (opcionais: o pacote de antes continua valendo)
    titulos_alternativos: list[str] = []
    palavras_chave: list[str] = []
    comentario_fixado: str = ""
    capa: CapaDoPacote | None = None
    capas: list[CapaDoPacote] = []  # tarefa 50: três alternativas para você escolher

    @field_validator("capas", mode="before")
    @classmethod
    def capas_ok(cls, v):
        """Até 3, só as que têm texto: a alternativa que veio quebrada fica de fora, sem barrar o pacote."""
        if not isinstance(v, list):
            return []
        return [c for c in v if isinstance(c, dict) and isinstance(c.get("texto"), str) and c["texto"].strip()][:3]

    def todas_as_capas(self) -> list[CapaDoPacote]:
        return (self.capas or ([self.capa] if self.capa else []))[:3]

    @field_validator("titulos_alternativos", "palavras_chave")
    @classmethod
    def lista_limpa(cls, v: list[str]) -> list[str]:
        """Sem repetidos, sem vazios e sem título acima dos 100 caracteres do YouTube (esse fica de fora, sem barrar)."""
        limpa = []
        for t in (" ".join(str(t).split()) for t in v):
            if t and len(t) <= 100 and t not in limpa:
                limpa.append(t)
        return limpa

    @field_validator("comentario_fixado")
    @classmethod
    def comentario_ok(cls, v: str) -> str:
        return v.strip()

    @field_validator("titulo")
    @classmethod
    def titulo_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("o título está vazio")
        if len(v) > 100:
            raise ValueError(f"o título tem {len(v)} caracteres, e o YouTube aceita até 100")
        return v

    @field_validator("descricao")
    @classmethod
    def descricao_ok(cls, v: str) -> str:
        if len(v) > 5000:
            raise ValueError(f"a descrição tem {len(v)} caracteres, e o YouTube aceita até 5.000")
        if "<" in v or ">" in v:
            raise ValueError("a descrição não pode ter < nem > (o YouTube recusa)")
        return v.strip()

    @field_validator("tags")
    @classmethod
    def tags_ok(cls, v: list[str]) -> list[str]:
        v = [" ".join(t.split()) for t in v if t.strip()]
        if sum(len(t) for t in v) + max(0, len(v) - 1) > 500:
            raise ValueError("as tags somam mais de 500 caracteres, o limite do YouTube")
        return v


class PacoteInvalido(Exception):
    pass


def lembretes(pasta: Path, p: Pacote) -> list[str]:
    """Os lembretes de sempre, mais os da capa e do comentário fixado quando o pacote traz."""
    extra = []
    if (pasta / CAPA).exists():
        extra.append(f"Suba a {CAPA} desta pasta (a capa que você escolheu na aba Pacote) como capa do vídeo no YouTube Studio.")
    if p.comentario_fixado:
        extra.append("Logo depois de publicar, escreva o comentário fixado do pacote e fixe ele no topo.")
    return LEMBRETES + extra


def ler(pasta: Path) -> Pacote:
    arq = pasta / ARQUIVO
    if not arq.exists():
        raise PacoteInvalido("O Claude não entregou o pacote.json.")
    try:
        return Pacote.model_validate(json.loads(arq.read_text(encoding="utf-8")))
    except ValidationError as e:
        erro = e.errors()[0]
        raise PacoteInvalido(f"O pacote não serve para o YouTube: {erro['msg'].removeprefix('Value error, ')}.") from e
    except ValueError as e:
        raise PacoteInvalido(f"O pacote.json não é um JSON válido ({e}).") from e
