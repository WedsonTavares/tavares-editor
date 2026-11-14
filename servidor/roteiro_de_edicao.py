"""O roteiro de edição (tarefa 21, decisão Q40): o que o motor de edição monta a partir do meu material.

Fica em roteiro-de-edicao.json, na pasta do vídeo. A decupagem (etapa 7M, tarefa 22) escreve, você aprova, e o motor
(motores/edicao/editar_material.py) monta. Os arquivos são caminhos dentro de material/ ("gravacoes/camera.mp4"). A
referência para o Claude está em motores/edicao/ROTEIRO.md.

O motor importa este módulo: a mesma conferência vale antes do render (no painel) e no próprio motor.
"""
import json
import re
import unicodedata
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from servidor import material

ARQUIVO = "roteiro-de-edicao.json"
FOLGA = 0.15  # segundos: a duração medida na 6M e a do FFmpeg podem diferir um pouco
FONTES = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "fontes"
COR = r"^#[0-9A-Fa-f]{6}$"


class RoteiroInvalido(Exception):
    pass


class _Estrito(BaseModel):
    model_config = ConfigDict(extra="forbid")  # um campo com erro de digitação ("zom") é recusado, e não ignorado


def _extensao(arquivo: str) -> str:
    return Path(arquivo).suffix.lower()


def _e_foto(arquivo: str) -> bool:
    return _extensao(arquivo) in material.EXTENSOES["fotos"]


def _e_video(arquivo: str) -> bool:
    return _extensao(arquivo) in material.EXTENSOES["gravacoes"]


def _e_audio(arquivo: str) -> bool:
    return _extensao(arquivo) in material.EXTENSOES["audios"] + material.EXTENSOES["musicas"]


class Legenda(_Estrito):
    """O estilo da legenda deste vídeo. O padrão é o do mapa; você troca pela Conversa, só neste vídeo."""
    fonte: Literal["Montserrat-Black", "Montserrat-ExtraBold", "Montserrat-SemiBold", "Cinzel-Black", "Cinzel-Bold"] = \
        "Montserrat-Black"
    cor: str = Field(default="#FFFFFF", pattern=COR)          # as palavras
    destaque: str = Field(default="#FFD400", pattern=COR)     # a palavra da vez
    contorno: str = Field(default="#000000", pattern=COR)
    palavras_por_vez: int = Field(default=3, ge=1, le=8)      # no Longo, o padrão sobe para 6 (ver `por_vez`)
    tamanho: int | None = Field(default=None, ge=30, le=160)  # em pixels da tela de 1080; sem ele, 78 (Vertical) ou 60 (Longo)
    altura: float | None = Field(default=None, ge=0.05, le=0.9)  # a distância da base, em fração da altura da tela
    maiusculas: bool = True
    pop: bool = True                                          # cada bloco entra com um pulinho

    def descricao(self) -> str:
        """O que mudou do padrão, em palavras, para a tela ("padrão" se nada mudou)."""
        nomes = {"fonte": "fonte {}", "cor": "cor {}", "destaque": "destaque {}", "contorno": "contorno {}",
                 "palavras_por_vez": "{} palavra(s) por vez", "tamanho": "tamanho {}", "altura": "altura {}",
                 "maiusculas": "maiúsculas: {}", "pop": "pulinho: {}"}
        mudou = [nomes[campo].format({True: "sim", False: "não"}.get(valor, valor) if isinstance(valor, bool) else valor)
                 for campo, valor in self.model_dump().items() if campo in self.model_fields_set and valor != Legenda.model_fields[campo].default]
        return ", ".join(mudou).replace("1 palavra(s)", "1 palavra").replace("palavra(s)", "palavras") or "padrão"

    def por_vez(self, vertical: bool) -> int:
        return self.palavras_por_vez if (vertical or "palavras_por_vez" in self.model_fields_set) else 6


class Zoom(_Estrito):
    em: float = Field(ge=0)                      # segundos, contados do começo do trecho
    dur: float = Field(gt=0, le=10)
    escala: float = Field(default=1.15, ge=1.0, le=2.0)


class Apoio(_Estrito):
    """Uma cena de apoio (foto ou vídeo do material) por cima do trecho."""
    arquivo: str
    em: float = Field(ge=0)
    dur: float = Field(gt=0)
    inicio: float = Field(default=0, ge=0)       # vídeo de apoio: de onde ele começa, no arquivo
    layout: Literal["cima", "tela-cheia"] = "cima"  # "cima": a cena em cima e você embaixo (no Longo, você num quadrinho)
    som: float = Field(default=0, ge=0, le=1)    # tarefa 104: o som do vídeo de apoio (o do jogo) por baixo da voz; 0: mudo
    foco: float = Field(default=0.5, ge=0, le=1)  # tarefa 104: onde fica o corte, da esquerda (0) à direita (1)


# tarefa 104: o que o Material dinâmico pôs no trecho (a v3 do vídeo do Hookshot, da Edilaine)
class Som(_Estrito):
    """Um efeito sonoro no trecho (o whoosh da troca, o pop do número, o "Hey! Listen!" da Navi)."""
    arquivo: str
    em: float = Field(ge=0)                      # segundos, contados do começo do trecho
    volume: float = Field(default=0.8, ge=0, le=2)

    @model_validator(mode="after")
    def e_audio(self):
        if not _e_audio(self.arquivo):
            raise ValueError(f"o som {self.arquivo} tem de ser um arquivo de áudio")
        return self


class Texto(_Estrito):
    """O cartão grande no ponto crucial ("120 FPS"), com a palavra em destaque em amarelo."""
    texto: str
    em: float = Field(ge=0)
    dur: float = Field(gt=0, le=15)
    posicao: Literal["alto", "meio", "baixo"] = "alto"
    destaque: str | None = None                  # a palavra (ou o número) do texto que vai em amarelo

    @model_validator(mode="after")
    def com_texto(self):
        if not self.texto.strip():
            raise ValueError("o texto do cartão está vazio")
        return self


class Emoji(_Estrito):
    """O emoji por cima do trecho: o caractere ("🔥") ou uma imagem (PNG), entrando com um pulinho."""
    emoji: str | None = None
    arquivo: str | None = None
    em: float = Field(ge=0)
    dur: float = Field(gt=0, le=15)
    x: float = Field(default=0.5, ge=0, le=1)    # o centro, em fração da largura da tela
    y: float = Field(default=0.3, ge=0, le=1)    # o centro, em fração da altura da tela
    tam: float = Field(default=0.16, ge=0.04, le=0.6)  # a largura, em fração da largura da tela

    @model_validator(mode="after")
    def emoji_ou_imagem(self):
        if not (self.emoji or "").strip() and not self.arquivo:
            raise ValueError('o emoji precisa do caractere ("emoji": "🔥") ou de uma imagem ("arquivo")')
        if self.arquivo and not _e_foto(self.arquivo):
            raise ValueError(f"o emoji {self.arquivo} tem de ser uma imagem (PNG)")
        return self


class Trecho(_Estrito):
    id: str
    arquivo: str                  # dentro de material/: gravação, áudio ou foto
    inicio: float = Field(default=0, ge=0)   # no arquivo, em segundos (gravação e áudio)
    fim: float | None = None                 # no arquivo (gravação e áudio)
    dur: float | None = Field(default=None, gt=0)  # foto: quanto tempo fica na tela
    legenda: bool = True          # sem legenda só neste trecho
    enquadramento: Literal["rosto", "centro"] = "rosto"  # no Vertical: segue o rosto, ou fica no centro
    zoom: list[Zoom] = []
    apoio: list[Apoio] = []
    motivo: str = ""              # por que o trecho fica (a decupagem explica)
    # tarefa 104, o Material dinâmico: a entrada do trecho, os efeitos sonoros, os cartões e os emojis
    transicao: Literal["corte", "flash", "preto"] = "corte"
    sons: list[Som] = []
    textos: list[Texto] = []
    emojis: list[Emoji] = []

    @property
    def tipo(self) -> str:
        """"foto", "video" ou "audio", pela extensão."""
        return "foto" if _e_foto(self.arquivo) else "video" if _e_video(self.arquivo) else "audio"

    @property
    def duracao(self) -> float:
        return round(self.dur if self.tipo == "foto" else (self.fim or 0) - self.inicio, 3)

    @model_validator(mode="after")
    def tempos(self):
        if not (_e_foto(self.arquivo) or _e_video(self.arquivo) or _e_audio(self.arquivo)):
            raise ValueError(f"{self.id}: {self.arquivo} não é gravação, áudio nem foto")
        if self.tipo == "foto":
            if self.dur is None:
                raise ValueError(f'{self.id}: foto precisa de "dur" (quanto tempo fica na tela)')
        elif self.fim is None or self.fim <= self.inicio:
            raise ValueError(f'{self.id}: "fim" tem de vir depois de "inicio" ({self.inicio} s)')
        for apoio in self.apoio:
            if not (_e_foto(apoio.arquivo) or _e_video(apoio.arquivo)):
                raise ValueError(f"{self.id}: a cena de apoio {apoio.arquivo} tem de ser foto ou vídeo")
        for nome, itens in (("zoom", self.zoom), ("apoio", self.apoio), ("cartão", self.textos), ("emoji", self.emojis)):
            for item in itens:
                if item.em + item.dur > self.duracao + FOLGA:
                    raise ValueError(f"{self.id}: o {nome} de {item.em} s a {item.em + item.dur} s passa do fim do trecho "
                                     f"({self.duracao} s)")
        for som in self.sons:
            if som.em > self.duracao + FOLGA:
                raise ValueError(f"{self.id}: o som em {som.em} s passa do fim do trecho ({self.duracao} s)")
        return self


class Corte(_Estrito):
    """O que a decupagem tirou, e por quê (o motor não usa; a tela mostra)."""
    arquivo: str
    inicio: float = Field(ge=0)
    fim: float
    motivo: str = ""


class Vertical(_Estrito):
    """Um corte vertical filho (decisão Q41): os trechos do vídeo longo que viram um vídeo vertical (tarefa 24)."""
    id: str
    titulo: str
    trechos: list[str] = Field(min_length=1)


class Musica(_Estrito):
    arquivo: str
    volume: float = Field(default=0.12, ge=0, le=1)

    @model_validator(mode="after")
    def e_audio(self):
        if not _e_audio(self.arquivo):
            raise ValueError(f"a música {self.arquivo} tem de ser um arquivo de áudio")
        return self


class RoteiroDeEdicao(_Estrito):
    titulo: str
    formato: Literal["vertical", "longo"]
    arquivo_saida: str | None = None
    legenda: bool | Legenda = True   # true: o padrão; false: sem legenda; um objeto: o estilo pedido para este vídeo
    musica: Musica | None = None
    trechos: list[Trecho] = Field(min_length=1)
    cortes: list[Corte] = []
    verticais: list[Vertical] = []
    # tarefa 104: a qualidade de saída do Material dinâmico (o painel põe pelo bruto, tarefa 105)
    fps: Literal[30, 60] = 30
    altura: Literal[1080, 1440, 2160] = 1080     # do vídeo longo; o Short sai sempre em 1080x1920

    @property
    def saida(self) -> str:
        if self.arquivo_saida:
            return Path(self.arquivo_saida).name
        nome = unicodedata.normalize("NFKD", self.titulo).encode("ascii", "ignore").decode()
        return (re.sub(r"[^A-Za-z0-9]+", "_", nome).strip("_")[:60] or "video") + ".mp4"

    @property
    def duracao(self) -> float:
        return round(sum(t.duracao for t in self.trechos), 3)

    @property
    def estilo_da_legenda(self) -> Legenda | None:
        """O estilo em uso, ou None sem legenda."""
        return Legenda() if self.legenda is True else (self.legenda or None)

    def arquivos(self) -> list[str]:
        """Todos os arquivos do material que o roteiro usa."""
        usados = [t.arquivo for t in self.trechos] + [a.arquivo for t in self.trechos for a in t.apoio]
        usados += [s.arquivo for t in self.trechos for s in t.sons]  # tarefa 104
        usados += [e.arquivo for t in self.trechos for e in t.emojis if e.arquivo]
        return usados + ([self.musica.arquivo] if self.musica else [])

    @model_validator(mode="after")
    def ids(self):
        ids = [t.id for t in self.trechos]
        if (repetidos := sorted({i for i in ids if ids.count(i) > 1})):
            raise ValueError(f"trechos com o mesmo id: {', '.join(repetidos)}")
        for v in self.verticais:
            if (faltando := [i for i in v.trechos if i not in ids]):
                raise ValueError(f"o corte vertical {v.id} cita trechos que não existem: {', '.join(faltando)}")
        if self.formato == "vertical" and self.altura != 1080:
            raise ValueError('o Short (Vertical) sai sempre em 1080x1920: tire a "altura" (ela é do vídeo longo)')
        return self


# o pydantic responde em inglês: o motivo vai traduzido, com o lugar do erro
_MOTIVOS = {
    "extra_forbidden": lambda c: "campo que o motor não conhece (confira a grafia)",
    "missing": lambda c: "falta este campo",
    "literal_error": lambda c: f"tem de ser {c.get('expected', '').replace(' or ', ' ou ')}",
    "greater_than_equal": lambda c: f"tem de ser {c.get('ge')} ou mais",
    "less_than_equal": lambda c: f"tem de ser {c.get('le')} ou menos",
    "greater_than": lambda c: f"tem de ser maior que {c.get('gt')}",
    "too_short": lambda c: "não pode ficar vazio",
    "string_pattern_mismatch": lambda c: "cor no formato #RRGGBB",
    "float_parsing": lambda c: "tem de ser um número", "float_type": lambda c: "tem de ser um número",
    "int_parsing": lambda c: "tem de ser um número inteiro", "int_type": lambda c: "tem de ser um número inteiro",
    "string_type": lambda c: "tem de ser um texto", "bool_type": lambda c: "tem de ser true ou false",
    "list_type": lambda c: "tem de ser uma lista", "model_type": lambda c: "tem de ser um objeto {...}",
}


def _motivo(e: ValidationError) -> str:
    erros = []
    for err in e.errors()[:4]:
        lugar = ".".join(str(p) for p in err["loc"] if not str(p).startswith(("function-after", "bool", "Legenda")))
        traducao = _MOTIVOS.get(err["type"])
        msg = traducao(err.get("ctx") or {}) if traducao else err["msg"].removeprefix("Value error, ")
        erros.append(f"{lugar}: {msg}" if lugar else msg)
    return "; ".join(erros)


def ler(texto: str) -> RoteiroDeEdicao:
    try:
        return RoteiroDeEdicao.model_validate(json.loads(texto))
    except ValueError as e:  # JSON quebrado ou fora do esquema (ValidationError é um ValueError)
        motivo = _motivo(e) if isinstance(e, ValidationError) else f"não é um JSON válido ({e})"
        raise RoteiroInvalido(f"O roteiro de edição não serve para o motor: {motivo}.") from e


def validar(pasta_video: Path, texto: str | None = None) -> RoteiroDeEdicao:
    """Lê e confere o roteiro: o esquema, os arquivos (têm de estar em material/) e, quando a 6M já mediu, se o trecho
    cabe na duração do arquivo."""
    if texto is None:
        arq = pasta_video / ARQUIVO
        if not arq.is_file():
            raise RoteiroInvalido(f"Falta o {ARQUIVO} na pasta do vídeo.")
        try:
            texto = arq.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise RoteiroInvalido(f"Não consegui ler o {ARQUIVO} como texto (UTF-8). Se editou à mão, salve em UTF-8.") from e
    roteiro = ler(texto)
    fora = sorted({a for a in roteiro.arquivos() if Path(a).is_absolute() or ".." in Path(a).parts
                   or not Path(a).parts or Path(a).parts[0] not in (*material.TIPOS, material.COMUM)})
    if fora:
        raise RoteiroInvalido(f"Use caminhos dentro de material/, como gravacoes/camera.mp4: {', '.join(fora)}.")
    comuns = sorted({a for a in roteiro.arquivos() if Path(a).parts[0] == material.COMUM})
    if comuns and material.pasta_comum(pasta_video) is None:  # tarefa 103
        raise RoteiroInvalido(f"O roteiro usa a mídia comum do perfil ({', '.join(comuns[:3])}), mas este vídeo não tem a "
                              f"mídia comum: crie a pasta {material.MIDIA_COMUM} na pasta do estúdio do perfil e rode a 6M.")
    faltando = sorted({a for a in roteiro.arquivos() if not material.arquivo_do_material(pasta_video, a).is_file()})
    if faltando:
        raise RoteiroInvalido(f"Estes arquivos não estão em material/ (nem na mídia comum): {', '.join(faltando)}.")
    medido = material.inventario(pasta_video)

    def duracao(arquivo: str) -> float | None:
        return (medido.get(arquivo) or {}).get("duracao")

    for t in roteiro.trechos:
        if t.tipo != "foto" and duracao(t.arquivo) and t.fim > duracao(t.arquivo) + FOLGA:
            raise RoteiroInvalido(f"{t.id}: o trecho vai até {t.fim} s, mas {t.arquivo} tem {duracao(t.arquivo)} s.")
        for a in t.apoio:
            if _e_video(a.arquivo) and duracao(a.arquivo) and a.inicio + a.dur > duracao(a.arquivo) + FOLGA:
                raise RoteiroInvalido(f"{t.id}: a cena de apoio {a.arquivo} vai até {a.inicio + a.dur} s, mas tem "
                                      f"{duracao(a.arquivo)} s.")
    return roteiro


def palavras_do_trecho(pasta_video: Path, trecho: Trecho) -> list[dict]:
    """As palavras ditas no trecho (da transcrição da 6M), com o tempo contado do começo do trecho."""
    try:
        palavras = json.loads(material.arquivo_da_transcricao(pasta_video, trecho.arquivo).read_text(encoding="utf-8")).get(
            "palavras") or []
    except (OSError, ValueError):
        return []
    dentro = []
    for p in palavras:
        ini, fim = float(p["inicio"]) - trecho.inicio, float(p["fim"]) - trecho.inicio
        if -0.05 <= ini < trecho.duracao - 0.05:
            dentro.append({"palavra": p["palavra"], "inicio": max(0.0, ini), "fim": min(fim, trecho.duracao)})
    return dentro


class VideoFinal(NamedTuple):
    final: Path      # o MP4 em 1080p
    previa: Path     # a prévia rápida que o motor grava ao lado ("_rapido")
    duracao: float   # quanto ele deve durar: a soma dos trechos


def video_final(pasta_video: Path) -> VideoFinal:
    """O vídeo final do meu material. Lê o roteiro sem conferir os arquivos: serve ao player e à conferência depois da
    montagem. RoteiroInvalido se o roteiro estiver quebrado (editado à mão, por exemplo)."""
    arq = pasta_video / ARQUIVO
    try:
        texto = arq.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise RoteiroInvalido(f"Não consegui ler o {ARQUIVO} como texto (UTF-8).") from e
    roteiro = ler(texto)
    final = pasta_video / roteiro.saida
    return VideoFinal(final, final.with_name(final.stem + "_rapido.mp4"), roteiro.duracao)


def saidas(pasta_video: Path) -> list[Path]:
    """Tudo o que a montagem grava na pasta do vídeo: o que vai para versoes/ quando ela roda de novo."""
    video = video_final(pasta_video)
    return [video.final, video.previa, pasta_video / "timeline_premiere.xml", pasta_video / "timeline_premiere_rapido.xml"]


def gravar_nome_do_video(pasta_video: Path, nome: str) -> None:
    """O nome do MP4 é do painel, como no outro jeito ("01_Titulo.mp4"): fica gravado no roteiro, para o motor usar."""
    arq = pasta_video / ARQUIVO
    dados = json.loads(arq.read_text(encoding="utf-8"))
    if dados.get("arquivo_saida") != nome:
        dados["arquivo_saida"] = nome
        arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def qualidade_pelo_bruto(formato: str, gravacoes: list[dict]) -> tuple[int, int]:
    """Tarefa 105: os quadros por segundo e a altura do vídeo, pelo bruto (as gravações que o roteiro usa). Pedido do
    Wedson (14/11): "4K 60 quadros, ou 1440p 60, dependendo do bruto, e o shorts 1080p"."""
    fps = 60 if any((g.get("fps") or 0) >= 50 for g in gravacoes) else 30
    if formato == "vertical":
        return fps, 1080
    linhas = max((min(g.get("largura") or 0, g.get("altura") or 0) for g in gravacoes), default=0)
    return fps, 2160 if linhas >= 2160 else 1440 if linhas >= 1440 else 1080


def gravar_qualidade(pasta_video: Path, fps: int, altura: int) -> None:
    """A qualidade de saída é do painel, como o nome do MP4: fica gravada no roteiro, para o motor usar."""
    arq = pasta_video / ARQUIVO
    dados = json.loads(arq.read_text(encoding="utf-8"))
    if (dados.get("fps"), dados.get("altura")) != (fps, altura):
        dados.update(fps=fps, altura=altura)
        arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def roteiro_do_corte(roteiro: RoteiroDeEdicao, corte: Vertical) -> dict:
    """O roteiro de edição de um corte vertical filho (tarefa 24): os trechos do corte, na ordem dele, com a legenda e a
    música do pai, em Vertical."""
    por_id = {t.id: t for t in roteiro.trechos}
    legenda = roteiro.legenda if isinstance(roteiro.legenda, bool) else roteiro.legenda.model_dump(exclude_unset=True)
    return {"titulo": corte.titulo, "formato": "vertical", "legenda": legenda,
            **({"musica": roteiro.musica.model_dump()} if roteiro.musica else {}),
            "trechos": [por_id[t].model_dump(exclude_none=True) for t in corte.trechos]}


def fala_em_ordem(pasta_video: Path) -> str:
    """O que é dito no vídeo, trecho por trecho e com o tempo de cada um no vídeo final (o "roteiro" do meu material,
    para o pacote de publicação e os capítulos)."""
    roteiro = ler((pasta_video / ARQUIVO).read_text(encoding="utf-8"))
    linhas, t = [], 0.0
    for trecho in roteiro.trechos:
        fala = " ".join(p["palavra"] for p in palavras_do_trecho(pasta_video, trecho))
        descricao = fala or f"({'foto' if trecho.tipo == 'foto' else 'sem fala'}: {trecho.motivo or trecho.arquivo})"
        marca = f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}" if t >= 3600 else f"{int(t // 60)}:{int(t % 60):02d}"
        linhas.append(f"[{marca}] {descricao}")
        t += trecho.duracao
    return "\n".join(linhas)
