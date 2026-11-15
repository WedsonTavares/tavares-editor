"""Pacote de publicação (etapa 11): título, descrição e tags dentro dos limites do YouTube, mais os lembretes.

O painel não envia nada ao YouTube (decisão Q25): você copia os campos e sobe o vídeo no YouTube Studio.
"""
import json
import unicodedata
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError, field_validator, model_validator

from servidor import ficha_de_seo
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


# 13/11, pedido do Wedson: "posto o vídeo às 11, programado, e às 18 crio um post ou enquete, pra tentar chamar pro vídeo
# das 11 de novo e pegar o público da noite". Os limites são os da ajuda do YouTube ("Create a post"): até 4 respostas; 80
# caracteres por resposta no teste e 65 na enquete de texto; uma resposta certa no teste; a explicação até 500.
HORA_DO_VIDEO, HORA_DO_POST = "11h", "18h"
RESPOSTA_NO_TESTE, RESPOSTA_NA_ENQUETE, EXPLICACAO = 80, 65, 500


class PostDaNoite(BaseModel):
    """O post das 18h: o "teste" (o quiz, com a resposta certa e a explicação que aparece depois do voto) ou a "enquete"
    de texto (sem resposta certa)."""
    tipo: Literal["teste", "enquete"] = "teste"
    pergunta: str
    opcoes: list[str]
    correta: int | None = None  # no teste, o número da resposta certa, a partir de 1
    explicacao: str = ""

    @field_validator("pergunta")
    @classmethod
    def pergunta_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("a pergunta do post está vazia")
        return v

    @field_validator("opcoes")
    @classmethod
    def opcoes_ok(cls, v: list[str]) -> list[str]:
        v = [" ".join(str(o).split()) for o in v if str(o).strip()]
        if not 2 <= len(v) <= 4:
            raise ValueError(f"o post tem {len(v)} respostas, e o YouTube aceita de 2 a 4")
        if len({o.lower() for o in v}) < len(v):
            raise ValueError("o post tem uma resposta repetida")
        return v

    @model_validator(mode="after")
    def conforme_o_tipo(self) -> "PostDaNoite":
        limite = RESPOSTA_NO_TESTE if self.tipo == "teste" else RESPOSTA_NA_ENQUETE
        if (longa := next((o for o in self.opcoes if len(o) > limite), None)):
            raise ValueError(f"a resposta \"{longa[:30]}...\" tem {len(longa)} caracteres, e no {self.tipo} o YouTube aceita "
                             f"até {limite} caracteres")
        if self.tipo == "enquete":  # a enquete não tem resposta certa nem explicação
            self.correta, self.explicacao = None, ""
            return self
        if self.correta is None or not 1 <= self.correta <= len(self.opcoes):
            raise ValueError(f"no teste, \"correta\" é o número da resposta certa, de 1 a {len(self.opcoes)}")
        self.explicacao = self.explicacao.strip()
        if len(self.explicacao) > EXPLICACAO:
            raise ValueError(f"a explicação do teste tem {len(self.explicacao)} caracteres, e o YouTube aceita até {EXPLICACAO}")
        return self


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
    post: PostDaNoite | None = None  # 13/11: o post das 18h (o pacote de antes, sem ele, continua valendo)
    pilar: str = ""              # 13/11, a ficha de SEO do canal: o pilar do vídeo (dá a playlist)
    video_relacionado: str = ""  # o vídeo do canal de assunto mais parecido, para o campo "Vídeo relacionado" do Studio

    @field_validator("pilar", "video_relacionado", mode="before")
    @classmethod
    def texto_curto(cls, v) -> str:
        return " ".join(str(v).split()) if isinstance(v, str) else ""

    @field_validator("post", mode="before")
    @classmethod
    def post_ok(cls, v):
        """O post fora dos limites fica de fora, sem barrar o título, a descrição e as capas (a etapa avisa)."""
        try:
            return PostDaNoite.model_validate(v) if v is not None else None
        except ValidationError:
            return None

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


SEM_A_PALAVRA_CHAVE = "o post não cita a palavra-chave principal do vídeo"


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


def problema_do_post(pasta: Path) -> str | None:
    """O que o post das 18h tem de errado: fora dos limites do YouTube ou sem a palavra-chave principal do vídeo (a mesma
    do título, para o post e o vídeo falarem do mesmo assunto). None quando está certo ou quando o pacote não tem post."""
    try:
        dados = json.loads((pasta / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(dados, dict) or dados.get("post") is None:
        return None
    try:
        post = PostDaNoite.model_validate(dados["post"])
    except ValidationError as e:
        return e.errors()[0]["msg"].removeprefix("Value error, ")
    chave = next((k for k in dados.get("palavras_chave") or [] if isinstance(k, str) and k.strip()), None)
    if chave and _sem_acento(chave.strip()) not in _sem_acento(" ".join([post.pergunta, *post.opcoes, post.explicacao])):
        return f"{SEM_A_PALAVRA_CHAVE} (\"{chave.strip()}\")"
    return None


def lembretes(pasta: Path, p: Pacote) -> list[str]:
    """Os lembretes de sempre, mais os da capa e do comentário fixado quando o pacote traz."""
    extra = []
    if (pasta / CAPA).exists():
        extra.append(f"Suba a {CAPA} desta pasta (a capa que você escolheu na aba Pacote) como capa do vídeo no YouTube Studio.")
    if p.comentario_fixado:
        extra.append("Logo depois de publicar, escreva o comentário fixado do pacote e fixe ele no topo.")
    extra += ficha_de_seo.lembretes(ficha_de_seo.ler(pasta.parent.parent), p.pilar, p.video_relacionado)  # 13/11
    if p.post:  # 13/11: o vídeo de manhã e o post de noite, chamando de volta para ele
        extra.append(f"Programe o vídeo para as {HORA_DO_VIDEO} e, no mesmo dia, o post para as {HORA_DO_POST} (horário de "
                     "Brasília). O passo a passo está no bloco Post das 18h.")
    else:
        extra.append(f"Programe o vídeo para as {HORA_DO_VIDEO} (horário de Brasília).")
    if p.titulo.endswith(ficha_de_seo.SHORTS_NO_TITULO):  # tarefa 115h: o SEO do modo história
        return [LEMBRETES[0], LEMBRETES[1], "Publique o título como está: a pergunta do vídeo, com o #Shorts no fim (o molde do "
                "Isso Virou História). Outra hashtag não vai no título: as do assunto ficam na descrição."] + extra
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
