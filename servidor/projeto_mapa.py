"""Validação do projeto.json do motor do mapa, antes de gastar tempo de render (referência em motores/mapa/PROJETO.md)."""
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator, model_validator

from servidor import fotos_da_internet, icones_da_internet

TIPOS = Literal["territorio", "frota", "zonas", "titulo", "faixa", "rotulo", "icone", "seta", "regua",
                "cartao", "grafico", "medalhao", "pergaminho", "barras", "escurecer", "curtir",
                "area", "linha", "lupa", "corte",  # tarefa 34
                "foto", "impacto", "destaque",  # tarefas 48 e 53
                "esquema",  # tarefa 56
                "pintar",  # tarefa 59
                "etiqueta",  # tarefa 60
                "figurinha", "retrato",  # tarefa 61
                "contador", "selo", "contorno", "carimbo", "miniatura", "anel",  # tarefa 89, só no Atlas 2.0
                "ano", "documento"]  # tarefas 115d e 115f: a linha do tempo e o documento do modo história
DENTRO_DA_LUPA = {"area", "linha", "icone", "rotulo", "seta", "regua"}
# tarefa 56: o esquema (o mecanismo desenhado e animado), como o motor desenha
FORMAS = ("elipse", "caixa", "poligono", "linha", "anel", "icone", "texto")
MATERIAIS = ("pedra", "areia", "agua", "madeira", "grama", "terra", "telha", "papel", "tinta", "vermelho", "ouro", "ferro",
             "vazio")
ESTILOS_DE_AREA = {"agua", "lama", "campo", "regiao"}
EVENTOS_DE_AREA = {"encolher", "crescer", "sumir"}
# tarefa 48: o clima da cena (as cores do mapa), as partículas e o tratamento da foto, como o motor desenha
LUZES = ("dia", "noite", "fogo", "ouro", "frio", "antigo", "tempestade", "guerra")
AMBIENTES = ("brasas", "neve", "chuva", "poeira", "fumaca")
TRATAMENTOS = ("antigo", "cor")
# tarefa 53: o visual do mapa. O pergaminho (ilustrado) cobre a Europa e o Mediterrâneo; o satélite, o mundo inteiro
# tarefa 59: o Atlas é o satélite com os países pintados (o visual do GeoGlobeTales, do canal Lupa no Mapa)
TEMAS = ("pergaminho", "satelite", "atlas", "atlas2")
SATELITES = ("satelite", "atlas", "atlas2")  # os visuais com a base de satélite: o mundo inteiro, o globo no espaço
# tarefa 87 (13/11): o Atlas 2.0 é o Atlas num globo só, com as mesmas regras e os mesmos elementos
ATLAS = ("atlas", "atlas2")
LIMITES = {"pergaminho": (-14, 46, 0, 72), "satelite": (-180, 180, -85, 85), "atlas": (-180, 180, -85, 85),
           "atlas2": (-180, 180, -85, 85)}
SO_NO_PERGAMINHO = "só existe no visual pergaminho (é desenhado para o mapa do Mediterrâneo)"
_FRONTEIRAS = None


def fronteiras() -> dict:
    """As fronteiras do satélite, com os apelidos (11/11): o nome do Brasil e o inglês que o Natural Earth não tinha ("Irã",
    "EUA", "Alaska"). O motor lê o mesmo arquivo, para os dois aceitarem os mesmos nomes."""
    global _FRONTEIRAS
    if _FRONTEIRAS is None:
        f = json.loads((ASSETS_SATELITE / "fronteiras.json").read_text(encoding="utf-8"))
        apelidos = ASSETS_SATELITE / "apelidos.json"
        extra = json.loads(apelidos.read_text(encoding="utf-8")) if apelidos.exists() else {}
        f["nomes"] = {**extra.get("paises", {}), **f["nomes"]}
        f["apelidos_estados"] = extra.get("estados", {})
        _FRONTEIRAS = f
    return _FRONTEIRAS


def _chave(nome) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().lower().strip()


def existe_o_destaque(pais, estado) -> bool:
    f = fronteiras()
    codigo = f["nomes"].get(_chave(pais)) if pais else None
    if pais and codigo is None:
        return False
    if estado:
        alvo = f["apelidos_estados"].get(_chave(estado), "")  # "alaska" -> "USA:alasca"
        if alvo in f["estados"]:
            return codigo is None or f["estados"][alvo]["pais"] == codigo
        return any(k.split(":", 1)[1] == _chave(estado) and (codigo is None or e["pais"] == codigo)
                   for k, e in f["estados"].items())
    return codigo is not None


def nomes_parecidos(nome, estado: bool = False) -> list[str]:
    """Até 3 países (ou estados) com nome parecido, para a IA corrigir na rodada seguinte, como a foto do Commons."""
    import difflib
    f = fronteiras()
    if estado:
        nomes = {k.split(":", 1)[1]: e["nome"] for k, e in f["estados"].items()}
    else:
        nomes = {k: f["paises"][c]["nome"] for k, c in f["nomes"].items() if c in f["paises"]}
    return list(dict.fromkeys(nomes[k] for k in difflib.get_close_matches(_chave(nome), list(nomes), n=5, cutoff=0.75)))[:3]


def _lugar_que_nao_existe(pais, estado) -> str:
    """O nome que não existe e os parecidos, para a mensagem do pintar e do destaque."""
    nome = estado or pais
    parecidos = nomes_parecidos(nome, estado=bool(estado))
    return f"'{nome}'" + (f" (parecidos: {', '.join(parecidos)})" if parecidos else "")


def _luz_ok(v):
    if v is not None and v not in LUZES:
        raise ValueError(f"luz '{v}' (há: {', '.join(LUZES)})")
    return v


class Elemento(BaseModel):
    model_config = ConfigDict(extra="allow")  # cada tipo tem os seus campos (ver PROJETO.md)
    tipo: TIPOS


# O mapa base tem 3888x6091 px (3 vezes o zoom 1). Abaixo de 0,95 a tela passaria da borda do mapa; acima de 8 a
# imagem amplia mais de 2,6 vezes e perde nitidez. O Short 01 publicado chegou a 6,5.
ZOOM_MINIMO, ZOOM_MAXIMO = 0.95, 8


class Cena(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    texto: str
    fala: str | None = None
    camera: tuple[float, float, float] | None = None  # sem câmera, a cena continua a da anterior (como o motor faz)
    elementos: list[Elemento] = []
    luz: str | None = None       # tarefa 48: sem luz, a da cena anterior
    ambiente: str | None = None  # tarefa 48: só nesta cena

    @field_validator("luz")
    @classmethod
    def luz_ok(cls, v):
        return _luz_ok(v)

    @field_validator("ambiente")
    @classmethod
    def ambiente_ok(cls, v):
        if v is not None and v not in AMBIENTES:
            raise ValueError(f"ambiente '{v}' (há: {', '.join(AMBIENTES)})")
        return v

    @field_validator("texto")
    @classmethod
    def texto_ok(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("cena sem texto")
        return v

    @field_validator("camera")
    @classmethod
    def camera_no_mapa(cls, v):
        if v is None:
            return v
        lon, lat, zoom = v  # o lugar é conferido pelo projeto, que sabe o visual do mapa (tarefa 53)
        if not ZOOM_MINIMO <= zoom <= ZOOM_MAXIMO:
            raise ValueError(f"zoom {zoom} fora do intervalo de {ZOOM_MINIMO} a {ZOOM_MAXIMO}".replace(".", ","))
        return v


class ProjetoMapa(BaseModel):
    model_config = ConfigDict(extra="allow")
    titulo: str
    cenas: list[Cena]
    pronuncia: dict[str, str] | None = None  # o nome que a voz lê errado e como ela deve ler ({"Arles": "Árlis"})
    luz: str | None = None  # tarefa 48: a luz do vídeo todo (cada cena pode trocar)
    tema: str | None = None  # tarefa 53: o visual do mapa (o painel preenche pelo canal)

    @field_validator("luz")
    @classmethod
    def luz_ok(cls, v):
        return _luz_ok(v)

    @field_validator("tema")
    @classmethod
    def tema_ok(cls, v):
        if v is not None and v not in TEMAS:
            raise ValueError(f"tema '{v}' (há: {', '.join(TEMAS)})")
        return v

    @model_validator(mode="after")
    def cameras_no_mapa(self):
        lon0, lon1, lat0, lat1 = LIMITES[self.tema or "pergaminho"]
        for c in self.cenas:
            if c.camera is not None and not (lon0 <= c.camera[0] <= lon1 and lat0 <= c.camera[1] <= lat1):
                mundo = " (o visual satélite cobre o mundo inteiro)" if (self.tema or "pergaminho") == "pergaminho" else ""
                raise ValueError(f"cena {c.id}: câmera fora do mapa ({c.camera[0]}, {c.camera[1]}); o mapa vai de {lon0} a {lon1} "
                                 f"de longitude e de {lat0} a {lat1} de latitude{mundo}")
        return self

    @field_validator("cenas")
    @classmethod
    def cenas_ok(cls, v):
        if not v:
            raise ValueError("o projeto não tem cenas")
        if len({c.id for c in v}) != len(v):
            raise ValueError("há cenas com o mesmo id")
        if v[0].camera is None:
            raise ValueError("a primeira cena precisa de camera: [longitude, latitude, zoom]")
        return v


class ProjetoInvalido(Exception):
    pass


ASSETS = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "assets"
ASSETS_SATELITE = ASSETS / "satelite"
ICONES = {p.stem for p in (ASSETS / "icones").glob("*.png")}
NAVIOS = {p.stem for p in (ASSETS / "navios").glob("*.png")}
CAMADAS = set(json.loads((ASSETS / "mapa_meta.json").read_text(encoding="utf-8")).get("camadas", {}))
COR = re.compile(r"^#[0-9a-fA-F]{6}$")
REFERENCIA_DE_CENA = re.compile(r"^(S\d+[a-z]?)(?=$|[:+\-])")
CAMPOS_DE_TEMPO = ("em", "ate", "queda", "pulsar", "emocao_em")


def _numeros(valor, quantos: int) -> bool:
    return isinstance(valor, (list, tuple)) and len(valor) == quantos and all(isinstance(v, (int, float)) for v in valor)


def _posicao(v, na_tela: bool) -> bool:
    """[longitude, latitude] no mapa ou, onde o motor aceita, {"x": ..., "y": ...} na tela."""
    return _numeros(v, 2) or (na_tela and isinstance(v, dict) and _numeros([v.get("x"), v.get("y")], 2))


def _fracao(v) -> bool:
    return isinstance(v, (int, float)) and 0 <= v <= 1


def _desenho(no: dict, onde: str) -> list[str]:
    """Tarefa 34: o que a área, a linha, a lupa e o corte precisam para o motor desenhar."""
    tipo, problemas = no.get("tipo"), []
    if tipo == "area":
        pontos, elipse = no.get("pontos"), no.get("elipse")
        if isinstance(elipse, dict):
            raios = elipse.get("raios_km", [10, 6])
            if not _numeros(elipse.get("centro"), 2):
                problemas.append(f"{onde}: elipse sem centro [longitude, latitude]")
            if not (_numeros(raios, 2) and all(r > 0 for r in raios)):
                problemas.append(f"{onde}: raios_km '{raios}' (dois números maiores que zero, em km)")
        elif not (isinstance(pontos, list) and len(pontos) >= 3 and all(_numeros(p, 2) for p in pontos)):
            problemas.append(f"{onde}: a área precisa de pontos ou elipse (3 pontos [longitude, latitude] ou mais, ou "
                             "{\"centro\": [lon, lat], \"raios_km\": [x, y]})")
        if no.get("estilo", "agua") not in ESTILOS_DE_AREA:
            problemas.append(f"{onde}: estilo '{no.get('estilo')}' (há: {', '.join(sorted(ESTILOS_DE_AREA))})")
        for i, ev in enumerate(no.get("eventos") or []):
            if not (isinstance(ev, dict) and ev.get("tipo") in EVENTOS_DE_AREA and isinstance(ev.get("em"), str)):
                problemas.append(f"{onde}.eventos[{i}]: evento '{ev}' (tipo {', '.join(sorted(EVENTOS_DE_AREA))}, com \"em\")")
    elif tipo == "linha":
        pontos = no.get("pontos")
        if not (isinstance(pontos, list) and len(pontos) >= 2 and all(_posicao(p, na_tela=True) for p in pontos)):
            problemas.append(f"{onde}: a linha precisa de 2 pontos ou mais ([longitude, latitude] ou {{\"x\", \"y\"}})")
    elif tipo == "lupa":
        if not _numeros(no.get("centro"), 2):
            problemas.append(f"{onde}: a lupa precisa do centro [longitude, latitude]")
        km = no.get("km")
        if not (isinstance(km, (int, float)) and 0 < km <= 2000):
            problemas.append(f"{onde}: km '{km}' (a largura do detalhe, de lado a lado, em km)")
        for i, filho in enumerate(no.get("elementos") or []):
            if not isinstance(filho, dict) or filho.get("tipo") not in DENTRO_DA_LUPA:
                problemas.append(f"{onde}.elementos[{i}]: '{filho.get('tipo') if isinstance(filho, dict) else filho}' não vai "
                                 f"dentro da lupa (só {', '.join(sorted(DENTRO_DA_LUPA))})")
    elif tipo == "corte":
        relevo = no.get("relevo")
        if not (isinstance(relevo, list) and len(relevo) >= 2 and all(_fracao(h) for h in relevo)):
            problemas.append(f"{onde}: relevo '{relevo}' (2 alturas ou mais, de 0 a 1, da esquerda para a direita)")
        for i, ag in enumerate(no.get("agua") or []):
            ok = isinstance(ag, dict) and all(_fracao(ag.get(c, 0)) for c in ("de", "ate", "nivel"))
            baixar = ag.get("baixar") if isinstance(ag, dict) else None
            if not ok or (baixar is not None and not (isinstance(baixar, dict) and isinstance(baixar.get("em"), str)
                                                     and _fracao(baixar.get("para", 0)))):
                problemas.append(f"{onde}.agua[{i}]: use de, ate e nivel de 0 a 1 (e \"baixar\" com \"em\" e \"para\")")
        tunel = no.get("tunel")
        if tunel is not None and not (isinstance(tunel, dict) and all(
                _numeros(tunel.get(c), 2) and all(_fracao(v) for v in tunel[c]) for c in ("de", "para"))):
            problemas.append(f"{onde}: tunel precisa de \"de\" e \"para\" [x, y], de 0 a 1")
    elif tipo == "esquema":
        problemas += _esquema(no, onde)
    return problemas


def _ponto(v) -> bool:
    return _numeros(v, 2) and all(_fracao(x) for x in v)


def _esquema(no: dict, onde: str) -> list[str]:
    """Tarefa 56: as partes e os fluxos do esquema, em coordenadas de 0 a 1 (x da esquerda, y de baixo)."""
    problemas, partes, fluxos = [], no.get("partes") or [], no.get("fluxos") or []
    if not isinstance(partes, list) or not isinstance(fluxos, list) or not (partes or fluxos):
        return [f"{onde}: o esquema precisa de \"partes\" (e, se quiser, \"fluxos\"); a referência mostra como"]
    for i, p in enumerate(partes):
        aqui = f"{onde}.partes[{i}]"
        forma = p.get("forma") if isinstance(p, dict) else None
        if forma not in FORMAS:
            problemas.append(f"{aqui}: forma '{forma}' (há: {', '.join(FORMAS)})")
            continue
        if forma in ("elipse", "anel"):
            raios = p.get("raios")
            if not (_ponto(p.get("centro")) and _numeros(raios, 2) and all(0 < r <= 1 for r in raios)):
                problemas.append(f"{aqui}: {forma} precisa de \"centro\" [x, y] e \"raios\" [rx, ry], de 0 a 1")
        elif forma == "caixa":
            caixa = p.get("caixa")
            if not (_numeros(caixa, 4) and all(_fracao(v) for v in caixa) and caixa[0] < caixa[2] and caixa[1] < caixa[3]):
                problemas.append(f"{aqui}: caixa precisa de \"caixa\" [x0, y0, x1, y1], de 0 a 1 (x0 < x1, y0 < y1)")
        elif forma in ("poligono", "linha"):
            minimo = 3 if forma == "poligono" else 2
            pontos = p.get("pontos")
            if not (isinstance(pontos, list) and len(pontos) >= minimo and all(_ponto(q) for q in pontos)):
                problemas.append(f"{aqui}: {forma} precisa de {minimo} \"pontos\" [x, y] ou mais, de 0 a 1")
        elif not _ponto(p.get("pos")) or not p.get(forma):  # o ícone precisa de "icone"; o texto, de "texto"
            problemas.append(f'{aqui}: {forma} precisa de "pos" [x, y], de 0 a 1, e do "{forma}"')
        if p.get("material", "pedra") not in MATERIAIS:
            problemas.append(f"{aqui}: material '{p.get('material')}' (há: {', '.join(MATERIAIS)})")
    for i, f in enumerate(fluxos):
        aqui = f"{onde}.fluxos[{i}]"
        radial = f.get("radial") if isinstance(f, dict) else None
        if isinstance(radial, dict):
            if not (_ponto(radial.get("centro", [0.5, 0.5])) and _numeros(radial.get("de"), 2) and _numeros(radial.get("para"), 2)):
                problemas.append(f"{aqui}: radial precisa de \"centro\" [x, y], \"de\" e \"para\" [rx, ry], de 0 a 1")
        elif not (isinstance(f, dict) and isinstance(f.get("pontos"), list) and len(f["pontos"]) >= 2
                  and all(_ponto(q) for q in f["pontos"])):
            problemas.append(f"{aqui}: o fluxo precisa de 2 \"pontos\" [x, y] ou mais, de 0 a 1 (ou de \"radial\")")
    return problemas


def lugares_para_pintar(no: dict) -> list[tuple[str | None, str | None]] | None:
    """Tarefa 59: os (país, estado) de um "pintar": "pais" ou "paises", ou "estado" ou "estados" (com o "pais" do estado,
    quando o nome se repete). None se "paises" ou "estados" não for uma lista."""
    estados, paises = no.get("estados"), no.get("paises")
    if estados is not None or paises is not None:
        lista = estados if estados is not None else paises
        if not isinstance(lista, list):
            return None
        return [(no.get("pais"), e) for e in lista] if estados is not None else [(p, None) for p in lista]
    if no.get("estado"):
        return [(no.get("pais"), no["estado"])]
    return [(no["pais"], None)] if no.get("pais") else []


def _pintar(no: dict, onde: str, tema: str | None) -> list[str]:
    """Tarefa 59: o que o país pintado precisa. Só vale no visual Atlas (o canal escolhe no seletor): o Roma em Mapas, no
    satélite ou no pergaminho, mostra o país com o destaque."""
    if tema not in ATLAS:
        return [f"{onde}: o \"pintar\" é só do visual Atlas (o canal escolhe no Inspetor); neste visual, mostre o país com o "
                "\"destaque\""]
    problemas = []
    lugares = lugares_para_pintar(no)
    if lugares is None:
        problemas.append(f"{onde}: \"paises\" e \"estados\" são uma lista de nomes, como [\"Brasil\", \"Argentina\"]")
    elif not lugares:
        problemas.append(f"{onde}: o pintar precisa de \"pais\" (ou \"paises\": [...]) ou de \"estado\" (ou \"estados\")")
    for pais, estado in lugares or []:
        if not isinstance(estado or pais, str):
            problemas.append(f"{onde}: '{estado or pais}' não é um nome de lugar")
        elif not existe_o_destaque(pais, estado):
            problemas.append(f"{onde}: {_lugar_que_nao_existe(pais, estado)} não existe para pintar (use o nome do país em "
                             "português, como \"Brasil\", ou o do estado, com o \"pais\" quando o nome se repete)")
    if "de" in no and not _numeros(no["de"], 2):
        problemas.append(f"{onde}: \"de\" '{no['de']}' (o ponto de onde a tinta se espalha: [longitude, latitude])")
    for i, ev in enumerate(no.get("eventos") or []):
        cor_ok = (isinstance(ev, dict) and ev.get("tipo") == "cor" and isinstance(ev.get("em"), str)
                  and isinstance(ev.get("cor"), str) and COR.match(ev["cor"]))
        mover_ok = (isinstance(ev, dict) and ev.get("tipo") == "mover" and isinstance(ev.get("em"), str)  # tarefa 62
                    and _numeros(ev.get("para"), 2) and isinstance(ev.get("girar", 0), (int, float)))
        if not (cor_ok or mover_ok):
            problemas.append(f"{onde}.eventos[{i}]: evento '{ev}' (tipo \"cor\", com \"em\" e a \"cor\" nova em #RRGGBB, ou "
                             "tipo \"mover\", com \"em\" e \"para\" [longitude, latitude], e \"girar\" em graus se precisar)")
    if "opacidade" in no and not (isinstance(no["opacidade"], (int, float)) and 0.2 <= no["opacidade"] <= 1):
        problemas.append(f"{onde}: opacidade '{no['opacidade']}' (de 0,2 a 1)")
    if "escalonar" in no and not (isinstance(no["escalonar"], (int, float)) and 0 <= no["escalonar"] <= 3):
        problemas.append(f"{onde}: escalonar '{no['escalonar']}' (os segundos entre um lugar e o seguinte, de 0 a 3)")
    return problemas


def existe_a_bandeira(nome) -> bool:
    """Tarefa 60: a bandeira do país, pelo mesmo nome do pintar e do destaque (assets/bandeiras/<ISO3>.png)."""
    codigo = fronteiras()["nomes"].get(_chave(nome)) if isinstance(nome, str) else None
    return bool(codigo) and (ASSETS / "bandeiras" / f"{codigo}.png").exists()


def _do_atlas(no: dict) -> str | None:
    """Tarefa 60: o nome do texto do GeoGlobeTales que o elemento usa (None se não usa nenhum)."""
    tipo = no.get("tipo")
    if tipo == "etiqueta":
        return "a etiqueta"
    if tipo == "rotulo" and (no.get("bandeira") or no.get("alfinete")):
        return "o alfinete com bandeira"
    if tipo == "linha" and (no.get("texto") or no.get("so_texto")):
        return "o texto na linha"
    if tipo == "linha" and no.get("seguir"):
        return "a câmera que segue a linha"  # tarefa 62
    if no.get("brilho") and tipo in ("pintar", "icone", "linha"):
        return "o brilho"  # tarefa 62
    return None


ENTRADAS_DA_FIGURINHA = ("pulo", "desliza", "surge")
FORMAS_DO_RETRATO = ("hexagono", "circulo", "quadro", "alfinete")  # tarefa 115e: as duas do modo história
_PORTUGUES = {"uma", "um", "de", "com", "para", "do", "da", "dos", "das", "em", "no", "na", "que", "fundo", "branco", "sobre"}


def _figurinha(no: dict, onde: str, tema: str | None) -> list[str]:
    """Tarefa 61: a figurinha e o retrato do GeoGlobeTales. Só no Atlas; a imagem vem do Commons ("imagem", o nome do
    arquivo) ou é gerada no ComfyUI ("gerar", o pedido em inglês)."""
    tipo = no.get("tipo")
    if tema not in ATLAS:
        return [f"{onde}: {'a figurinha' if tipo == 'figurinha' else 'o retrato'} é só do visual Atlas (o canal escolhe no "
                "Inspetor); neste visual, use a foto ou o ícone"]
    problemas = []
    imagem, gerar = no.get("imagem"), no.get("gerar")
    if imagem and gerar:
        problemas.append(f"{onde}: use ou \"imagem\" ou \"gerar\", não os dois")
    elif not (isinstance(imagem, str) and imagem.strip()) and not (tipo == "figurinha" and isinstance(gerar, str) and gerar.strip()):
        problemas.append(f"{onde}: {tipo} precisa de \"imagem\" (o nome do arquivo no Wikimedia Commons)"
                         + (" ou de \"gerar\" (o pedido do desenho, em inglês)" if tipo == "figurinha" else ""))
    if isinstance(gerar, str) and (re.search(r"[ãõçáéíóúâêô]", gerar.lower())
                                   or len(_PORTUGUES & set(re.findall(r"[a-zà-ú]+", gerar.lower()))) >= 2):
        problemas.append(f"{onde}: o \"gerar\" vai em inglês (o FLUX entende inglês), como \"a cartoon red chili pepper, "
                         "3D render, plain white background\"")
    if no.get("entrada_tipo", "pulo") not in ENTRADAS_DA_FIGURINHA:
        problemas.append(f"{onde}: entrada_tipo '{no.get('entrada_tipo')}' (há: {', '.join(ENTRADAS_DA_FIGURINHA)})")
    if no.get("forma", "hexagono") not in FORMAS_DO_RETRATO:
        problemas.append(f"{onde}: forma '{no.get('forma')}' (há: {', '.join(FORMAS_DO_RETRATO)})")
    if "borda" in no and not (isinstance(no["borda"], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", no["borda"])):
        problemas.append(f"{onde}: \"borda\" é a cor do aro do alfinete, como \"#c8283f\"")
    if "caminho" in no and not (isinstance(no["caminho"], list) and len(no["caminho"]) >= 2
                                and all(_numeros(p, 2) for p in no["caminho"])):
        problemas.append(f"{onde}: o caminho é uma lista de 2 ou mais [longitude, latitude]")
    if "mover" in no and not (isinstance(mv := no["mover"], dict) and isinstance(mv.get("em"), str)  # tarefa 116i
                              and _posicao(mv.get("para"), True)):
        problemas.append(f"{onde}: \"mover\" leva \"em\" (a palavra em que ela parte), \"para\" ([longitude, latitude] ou "
                         "{\"x\", \"y\"}) e, se precisar, \"dur\" em segundos")
    for campo in ("fala", "nome"):
        if campo in no and not (isinstance(no[campo], str) and no[campo].strip()):
            problemas.append(f"{onde}: \"{campo}\" é um texto curto")
    return problemas


EMOCOES = ("raiva", "choro", "alegria", "joinha", "susto", "duvida")  # as mesmas do motor (mapa_shorts.EMOCOES)


def _texto_do_atlas(no: dict, onde: str, tema: str | None, nome: str) -> list[str]:
    """Tarefa 60: a etiqueta, o alfinete com bandeira e o texto na linha são do visual Atlas (o Roma em Mapas não muda)."""
    if tema not in ATLAS:
        return [f"{onde}: {nome} é só do visual Atlas (o canal escolhe no Inspetor); neste visual, use o rótulo, a faixa ou "
                "o título"]
    problemas, tipo = [], no.get("tipo")
    if tipo == "etiqueta" and not (isinstance(no.get("texto"), str) and no["texto"].strip()):
        problemas.append(f"{onde}: a etiqueta precisa de \"texto\" (o que vai na caixa colorida, como \"27 anos\")")
    if tipo == "rotulo" and no.get("bandeira") and not existe_a_bandeira(no["bandeira"]):
        problemas.append(f"{onde}: a bandeira de '{no['bandeira']}' não existe (use o nome do país em português, como "
                         "\"Reino Unido\")")
    if tipo == "linha" and no.get("so_texto") and not (isinstance(no.get("texto"), str) and no["texto"].strip()):
        problemas.append(f"{onde}: \"so_texto\" precisa do \"texto\" que segue a linha")
    if tipo == "linha" and (seguir := no.get("seguir")):  # tarefa 62: a câmera anda com a ponta da linha
        if any(not _numeros(p, 2) for p in no.get("pontos") or []):
            problemas.append(f"{onde}: a linha com \"seguir\" usa pontos do mapa ([longitude, latitude]), não da tela")
        if not (seguir is True or (isinstance(seguir, (int, float)) and 1 <= seguir <= 8)):
            problemas.append(f"{onde}: \"seguir\" é true (o zoom da cena) ou o zoom da câmera enquanto segue, de 1 a 8")
    return problemas


# Tarefa 89 (13/11): as animações do Short de referência, só no Atlas 2.0 (o Atlas e os outros visuais não mudam)
ANIMACOES_DO_ATLAS2 = {"contador": "o contador", "selo": "o selo", "contorno": "o contorno", "carimbo": "o carimbo",
                       "miniatura": "a miniatura", "anel": "o anel", "ano": "a linha do tempo",  # 115d
                       "documento": "o documento"}  # 115f
MINIATURA_NO_MAXIMO = 4  # lugares lado a lado: mais que isso não se lê


def _numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _animacao_do_atlas2(no: dict, onde: str, tema: str | None) -> list[str]:
    """O que cada animação do Atlas 2.0 precisa, como o motor desenha (ver PROJETO.md)."""
    tipo = no.get("tipo")
    if tipo not in ANIMACOES_DO_ATLAS2:
        return []
    if tema != "atlas2":
        return [f"{onde}: {ANIMACOES_DO_ATLAS2[tipo]} é só do visual Atlas 2.0 (o canal escolhe no Inspetor); neste visual, "
                "use a etiqueta, o rótulo, o pintar ou o ícone"]
    problemas = []
    if tipo == "contador":
        if not _numero(no.get("valor")):
            problemas.append(f"{onde}: o contador precisa de \"valor\" (o número a que ele chega, como 400)")
        if "de" in no and not _numero(no["de"]):
            problemas.append(f"{onde}: \"de\" é o número de onde o contador sai (0, se não vier)")
        if "dur" in no and not (_numero(no["dur"]) and 0.3 <= no["dur"] <= 4):
            problemas.append(f"{onde}: dur '{no['dur']}' (os segundos que o contador leva subindo, de 0,3 a 4)")
        if no.get("casas", 0) not in (0, 1, 2):
            problemas.append(f"{onde}: casas '{no.get('casas')}' (as casas depois da vírgula: 0, 1 ou 2)")
    if tipo == "selo" and not existe_a_bandeira(no.get("pais")):
        problemas.append(f"{onde}: a bandeira de '{no.get('pais')}' não existe (use o nome do país em português, como "
                         "\"Bolívia\")")
    if tipo in ("contorno", "miniatura"):
        lugares = lugares_para_pintar(no)
        if not lugares:
            problemas.append(f"{onde}: {ANIMACOES_DO_ATLAS2[tipo]} precisa de \"pais\" (ou \"paises\": [...]) ou de "
                             "\"estado\" (ou \"estados\", com o \"pais\")")
        for pais, estado in lugares or []:
            if not isinstance(estado or pais, str) or not existe_o_destaque(pais, estado):
                problemas.append(f"{onde}: {_lugar_que_nao_existe(pais, estado)} não existe (use o nome em português, "
                                 "como \"Brasil\" ou \"Pernambuco\")")
        if tipo == "miniatura" and lugares and len(lugares) > MINIATURA_NO_MAXIMO:
            problemas.append(f"{onde}: a miniatura mostra no máximo {MINIATURA_NO_MAXIMO} lugares juntos")
        if tipo == "contorno" and "dur" in no and not (_numero(no["dur"]) and 0.3 <= no["dur"] <= 4):
            problemas.append(f"{onde}: dur '{no['dur']}' (os segundos que o contorno leva se desenhando, de 0,3 a 4)")
    if tipo == "carimbo" and not (isinstance(no.get("texto"), str) and no["texto"].strip()):
        problemas.append(f"{onde}: o carimbo precisa de \"texto\" (o que bate na tela, como \"DIA DO MAR\")")
    if tipo == "ano" and not (isinstance(no.get("ano"), (str, int)) and not isinstance(no.get("ano"), bool)
                              and str(no.get("ano")).strip()):
        problemas.append(f"{onde}: a linha do tempo precisa de \"ano\" (o ano grande, como \"1740\")")
    if tipo == "ano" and "nome" in no and not isinstance(no["nome"], str):
        problemas.append(f"{onde}: \"nome\" é o nome do momento, em texto (como \"O rei soldado\")")
    if tipo == "documento" and not (isinstance(no.get("titulo"), str) and no["titulo"].strip()):
        problemas.append(f"{onde}: o documento precisa de \"titulo\" (como \"Lei nº 46\")")
    if tipo == "anel" and not _numeros(no.get("pos"), 2):
        problemas.append(f"{onde}: o anel precisa de \"pos\" [longitude, latitude] (o ponto do mapa em volta do qual ele pulsa)")
    return problemas


# Tarefa 68: no Atlas, o ícone de barco vira um navio desenhado pelo motor (assets/navios_atlas); o cargueiro e o veleiro
# não existem como ícone, mas existem como navio
NAVIOS_DO_ATLAS = ("caravel", "galleon", "cargo-ship", "fishing-boat", "sailboat")
# Tarefa 116i (15/11, o Chile no Atlas novo: as espadas e o navio saíram como uma mancha branca): no Atlas, o objeto é o
# desenho de época (a figurinha com "gerar"); o ícone fica só para marcar o mapa
MARCAS_DA_HISTORIA = ("cross-mark", "arrow-down")


# Tarefa 116j: o desenho de piada do Atlas antigo (os exemplos antigos do PROJETO.md ainda ensinam "a cartoon red chili
# pepper, 3D render" e "a cartoon French flag character with eyes")
DESENHO_DE_PIADA = re.compile(r"\b(cartoon|3d|render|cute|chibi|kawaii|emoji|mascot|with eyes|smiling|thumbs up|funny)\b",
                              re.IGNORECASE)


# Tarefa 118b (16/11, o vídeo 10: "ele está fazendo um quadradinho com as ilustrações [...] estranha"): os quadros de
# cartão do Atlas antigo, que o Isso Virou História não usa
QUADROS_DO_ATLAS_ANTIGO = ("esquema", "corte", "lupa", "cartao", "grafico", "barras")


def _restos_do_atlas_antigo(projeto: dict) -> list[str]:
    """Tarefa 116j: o que é do Atlas antigo e não entra no Atlas novo: a emoção desenhada, o balão de fala e o desenho de
    piada."""
    problemas: list[str] = []

    def olhar(no, onde: str) -> None:
        if isinstance(no, list):
            for i, x in enumerate(no):
                olhar(x, f"{onde}[{i}]")
            return
        if not isinstance(no, dict):
            return
        if no.get("tipo") in QUADROS_DO_ATLAS_ANTIGO:  # tarefa 118b
            problemas.append(f"{onde}: o quadro de cartão (\"{no['tipo']}\") é do Atlas antigo; no Atlas, a explicação "
                             "acontece no próprio mapa (o rio que alarga com a \"area\", a \"linha\", o \"anel\", o "
                             "\"contador\") ou num desenho de época (a \"figurinha\" com \"gerar\")")
        if "emocao" in no:
            problemas.append(f"{onde}: no Atlas, sem emoção desenhada (o tom é sério, e a graça vem do fato): tire \"emocao\"")
        if "fala" in no and no.get("tipo") in ("figurinha", "retrato"):
            problemas.append(f"{onde}: o balão de fala é do Atlas antigo; aqui a fala fica na legenda: tire \"fala\"")
        if isinstance(no.get("gerar"), str) and (piada := DESENHO_DE_PIADA.search(no["gerar"])):
            problemas.append(f"{onde}: o \"gerar\" pede desenho de piada (\"{piada.group(0)}\"); no Atlas, é desenho de época: "
                             "descreva só a coisa, como \"a 16th-century Spanish galleon with full sails\"")
        for chave, valor in no.items():
            if isinstance(valor, (dict, list)):
                olhar(valor, f"{onde}.{chave}")

    for cena in projeto.get("cenas") or []:
        if isinstance(cena, dict):
            olhar(cena.get("elementos") or [], f"{cena.get('id')}.elementos")
    return problemas


def _icones_da_historia(projeto: dict) -> list[str]:
    """Os elementos ícone do Atlas novo que não são marca do mapa (o X e a seta)."""
    problemas = []
    for cena in projeto.get("cenas") or []:
        if not isinstance(cena, dict):
            continue
        for i, no in enumerate(cena.get("elementos") or []):
            if isinstance(no, dict) and no.get("tipo") == "icone" and no.get("icone") not in MARCAS_DA_HISTORIA:
                problemas.append(
                    f"{cena.get('id')}.elementos[{i}]: o ícone '{no.get('icone')}' sai como uma mancha branca no Atlas; o "
                    "objeto aqui é desenho de época: troque por uma \"figurinha\" com \"gerar\" (em inglês, como \"two "
                    "crossed steel cavalry sabers\" ou \"18th-century Spanish galleon with full sails, side view, facing right\"), "
                    "com o mesmo \"pos\", \"em\", \"som\" e \"mover\" (a figurinha anda como o ícone). Ícone, só o X "
                    "(\"cross-mark\") e a seta (\"arrow-down\")")
    return problemas


def _conferir_elementos(projeto: dict, pasta: Path | None = None) -> list[str]:
    """O que passaria pelo esquema e quebraria o motor: ícone, camada ou navio que não existem, cor ou posição
    inválidas e referência de tempo para uma cena que não existe. O ícone "autor/nome" vem da internet para a pasta do
    vídeo (icones_da_internet) antes desta conferência."""
    ids = {c["id"] for c in projeto["cenas"]}
    satelite = projeto.get("tema") in SATELITES
    problemas: list[str] = []
    baixados = {p.stem.replace("--", "/") for p in (pasta / icones_da_internet.PASTA).glob("*.png")} if pasta else set()

    def olhar(no, onde: str) -> None:
        if isinstance(no, list):
            for i, x in enumerate(no):
                olhar(x, f"{onde}[{i}]")
            return
        if not isinstance(no, dict):
            return
        problemas.extend(_desenho(no, onde))
        # tarefa 68: só o elemento ícone vira navio (o ícone de dentro de um esquema continua ícone)
        navio_do_atlas = projeto.get("tema") in ATLAS and no.get("tipo") == "icone" and no.get("icone") in NAVIOS_DO_ATLAS
        if (icone := no.get("icone")) is not None and icone not in ICONES and icone not in baixados and not navio_do_atlas:
            problemas.append(f"{onde}: o ícone '{icone}' não existe no game-icons.net" if icones_da_internet.da_internet(icone)
                             else f"{onde}: o ícone '{icone}' não existe (use um da lista ou \"autor/nome\" do game-icons.net)")
        if no.get("tipo") == "territorio" and no.get("camada") not in CAMADAS:
            problemas.append(f"{onde}: a camada '{no.get('camada')}' não existe (há: {', '.join(sorted(CAMADAS))})")
        if no.get("tela_cheia") and (no.get("tipo") != "foto" or projeto.get("formato") != "deitado"):  # tarefa 98
            problemas.append(f"{onde}: a foto em tela cheia é só do vídeo longo deitado (\"tela_cheia\" vai na foto)")
        if no.get("tipo") == "foto":  # tarefa 48
            if not isinstance(no.get("imagem"), str) or not no["imagem"].strip():
                problemas.append(f"{onde}: a foto precisa de \"imagem\" (o nome do arquivo no Wikimedia Commons)")
            if no.get("tratamento", "cor") not in TRATAMENTOS:
                problemas.append(f"{onde}: tratamento '{no.get('tratamento')}' (há: {', '.join(TRATAMENTOS)})")
        if no.get("tipo") == "destaque" and not existe_o_destaque(no.get("pais"), no.get("estado")):  # tarefa 53
            problemas.append(f"{onde}: destaque de {_lugar_que_nao_existe(no.get('pais'), no.get('estado'))}, que não existe "
                             "(use o nome do país em português, como \"Brasil\", ou \"estado\" com o nome do estado)")
        if no.get("tipo") == "pintar":  # tarefa 59
            problemas.extend(_pintar(no, onde, projeto.get("tema")))
        if projeto.get("tema") in ATLAS and no.get("tipo") in ("pergaminho", "medalhao"):  # tarefa 62: o papel antigo
            troca = "o \"cartao\" (o cartão branco)" if no.get("tipo") == "pergaminho" else "o \"retrato\" (a foto no hexágono)"
            problemas.append(f"{onde}: o {no.get('tipo').replace('medalhao', 'medalhão')} é do visual antigo; no Atlas, use {troca}")
        if no.get("tipo") in ("figurinha", "retrato"):  # tarefa 61
            problemas.extend(_figurinha(no, onde, projeto.get("tema")))
        if "emocao" in no and (no.get("tipo") != "figurinha" or no["emocao"] not in EMOCOES):  # 13/11: o bonequinho
            problemas.append(f"{onde}: \"emocao\" é só da figurinha e vale {', '.join(EMOCOES)}")
        problemas.extend(_animacao_do_atlas2(no, onde, projeto.get("tema")))  # tarefa 89
        if (nome := _do_atlas(no)) is not None:  # tarefa 60
            problemas.extend(_texto_do_atlas(no, onde, projeto.get("tema"), nome))
        if satelite and no.get("tipo") == "zonas":
            problemas.append(f"{onde}: zonas {SO_NO_PERGAMINHO}")
        if no.get("tipo") == "frota" and no.get("tipo_navio", "pirata") not in NAVIOS:
            problemas.append(f"{onde}: o navio '{no.get('tipo_navio')}' não existe")
        if (cor := no.get("cor")) is not None and not (isinstance(cor, str) and COR.match(cor)):
            problemas.append(f"{onde}: cor '{cor}' (use #RRGGBB)")
        if (brilho := no.get("brilho")) is not None and not (isinstance(brilho, str) and COR.match(brilho)):
            problemas.append(f"{onde}: brilho '{brilho}' (a cor do halo, em #RRGGBB)")  # tarefa 62
        if "pos" in no and not _posicao(no["pos"], na_tela=True):
            problemas.append(f"{onde}: pos '{no['pos']}' (use [longitude, latitude] ou {{\"x\": ..., \"y\": ...}})")
        for campo in ("de", "para"):  # a seta aceita ponto do mapa ou da tela; a régua, só do mapa (como o motor)
            if campo in no and no.get("tipo") in ("seta", "regua") and not _posicao(no[campo], na_tela=no.get("tipo") == "seta"):
                dica = "[longitude, latitude] ou {\"x\": ..., \"y\": ...}" if no.get("tipo") == "seta" else "[longitude, latitude]"
                problemas.append(f"{onde}: {campo} '{no[campo]}' (use {dica})")
        for campo in CAMPOS_DE_TEMPO:
            if isinstance(ref := no.get(campo), str) and (m := REFERENCIA_DE_CENA.match(ref)) and m.group(1) not in ids:
                problemas.append(f"{onde}: {campo} '{ref}' aponta para a cena {m.group(1)}, que não existe")
        for chave, valor in no.items():
            if isinstance(valor, (list, dict)):
                olhar(valor, f"{onde}.{chave}")

    for c in projeto["cenas"]:
        olhar(c.get("elementos", []), f"cena {c['id']}")
        if (cfg := c.get("cartao_3d")):  # tarefa 62: o mapa deitado como cartão, que se endireita
            if projeto.get("tema") not in ATLAS:
                problemas.append(f"cena {c['id']}: o cartão 3D é só do visual Atlas")
            elif not (cfg is True or (isinstance(cfg, dict) and all(isinstance(cfg.get(k, 1), (int, float)) for k in ("dur", "segura"))
                                       and 0.3 <= cfg.get("dur", 1.2) <= 3 and 0 <= cfg.get("segura", 0) <= 6)):
                problemas.append(f"cena {c['id']}: cartao_3d é true ou {{\"dur\": de 0,3 a 3, \"segura\": de 0 a 6}} (segundos)")
    problemas += _globos(projeto["cenas"])
    if "formato" in projeto:  # tarefa 98, o 3.0: o vídeo longo deitado leva a qualidade do Atlas 2.0
        if projeto["formato"] != "deitado":
            problemas.append(f"formato '{projeto['formato']}' (o único é \"deitado\", o vídeo longo; o Short não leva o campo)")
        elif projeto.get("tema") != "atlas2":
            problemas.append("o formato deitado (o vídeo longo) é só do visual Atlas 2.0")
    if (fotos := len(fotos_da_internet.nomes_no_projeto(projeto))) > fotos_da_internet.FOTOS_NO_MAXIMO:
        problemas.append(f"{fotos} fotos: no máximo {fotos_da_internet.FOTOS_NO_MAXIMO} (o mapa continua o centro do vídeo)")
    return problemas


GLOBOS_NO_MAXIMO = 3  # a abertura e duas viagens: o globo dá imersão, não vira o vídeo (pedido do Wedson, 09/11)


def _globos(cenas: list[dict]) -> list[str]:
    """Tarefa 38: a viagem pelo globo no começo da cena. Ela chega na câmera da própria cena."""
    problemas, com_globo = [], 0
    for c in cenas:
        g = c.get("globo")
        if g is None or g is False:
            continue
        com_globo += 1
        onde = f"cena {c['id']}"
        if g is not True and not isinstance(g, dict):
            problemas.append(f"{onde}: globo '{g}' (use {{}} ou {{\"de\": [lon, lat], \"dur\": segundos}})")
            continue
        if c.get("camera") is None:
            problemas.append(f"{onde}: a cena com globo precisa de camera (o lugar onde o globo chega)")
        if isinstance(g, dict):
            de, dur = g.get("de"), g.get("dur")
            if de is not None and not (_numeros(de, 2) and -180 <= de[0] <= 180 and -90 <= de[1] <= 90):
                problemas.append(f"{onde}: globo.de '{de}' (o ponto de onde o globo parte: [longitude, latitude])")
            if dur is not None and not (isinstance(dur, (int, float)) and 1.5 <= dur <= 6):
                problemas.append(f"{onde}: globo.dur '{dur}' (de 1,5 a 6 segundos)")
    if com_globo > GLOBOS_NO_MAXIMO:
        problemas.append(f"{com_globo} cenas com globo: no máximo {GLOBOS_NO_MAXIMO} (a abertura e as mudanças grandes de lugar)")
    return problemas


QPS_DO_ATLAS2 = 60  # tarefa 92: o movimento mais liso do Short de referência (a montagem leva o dobro)
QPS_DO_LONGO = 30   # tarefa 100: o vídeo longo deitado (uns 12 minutos) sai a 30 quadros, como o Wedson escolheu (13/11)
PADROES = {"fps": 30, "respiro_inicial": 0.3, "pausa_entre_cenas": 0.12, "respiro_final": 1.2,
           "palavras_por_minuto": 165, "legendas": True}


def saidas_do_video(arquivo_saida: str) -> tuple[str, str]:
    """O vídeo final e a prévia rápida que o motor grava ao lado dele."""
    return arquivo_saida, arquivo_saida.replace(".mp4", "_previa.mp4")


DO_TAKE = ("capitulos", "camera_inicial", "fim_limpo")  # tarefa 100d: o que só o take do vídeo longo leva


def _capitulos_do_take(bruto: dict, take: dict) -> list[str]:
    """Tarefa 100d: o Claude diz em que cena começa cada capítulo do take, um por capítulo e na ordem da fala. O número e
    o nome vêm do roteiro aprovado (o painel põe)."""
    esperados, escritos = take["capitulos"], bruto.get("capitulos")
    if not isinstance(escritos, list) or len(escritos) != len(esperados):
        nomes = "; ".join(f"Capítulo {c['numero']}: {c['titulo']}" for c in esperados)
        return [f"\"capitulos\" tem de ter {len(esperados)} item(ns), um por capítulo deste take, na ordem ({nomes}), cada um "
                "com o \"em\" da cena em que ele começa ({\"em\": \"S01\"})"]
    ids = [c.get("id") for c in bruto.get("cenas") or []]
    problemas, anterior = [], -1
    for esperado, escrito in zip(esperados, escritos):
        em = escrito.get("em") if isinstance(escrito, dict) else None
        m = REFERENCIA_DE_CENA.match(em) if isinstance(em, str) else None
        if not m or m.group(1) not in ids:
            problemas.append(f"capítulo {esperado['numero']}: o \"em\" '{em}' não aponta para uma cena do projeto "
                             "(use \"S03\" ou \"S03:palavra\")")
            continue
        if ids.index(m.group(1)) < anterior:
            problemas.append(f"capítulo {esperado['numero']}: começa antes do capítulo anterior (os capítulos vão na ordem "
                             "da fala)")
        anterior = ids.index(m.group(1))
    return problemas


# Tarefa 115g: as pausas do Isso Virou História, medidas nas transcrições de 7 Shorts deles (de 6 a 13 pausas por vídeo, de
# 0,36 a 1,2 s; os nossos tinham 2 ou 3): depois da data que abre a virada ("Em 1947,"), depois da pergunta, depois da
# resposta curta ("Soldados.") e antes do "Mas". A voz é gravada cena a cena, então a pausa vai entre as cenas
# ("pausa_depois", que o motor e a conferência da duração já contam).
# Tarefa 116a: é o tempo total entre as falas (o motor conta da última palavra de uma cena à primeira da seguinte),
# como nos Shorts deles: depois da data que abre a virada ~0,85 s; da pergunta ~0,6; da resposta curta ~0,5; antes do
# "Mas" ~0,45 (o buraco comum é de 0,2 s).
# 18/11 (o vídeo 17 do Lupa no Mapa, com cinco datas e três perguntas: o Wedson ouviu "alguns atrasinhos na voz"): depois da
# data, 0,6 s, e depois da pergunta, 0,5 s; a resposta curta e o "Mas" ficam como estavam.
PAUSA_DEPOIS_DA_DATA, PAUSA_DEPOIS_DA_PERGUNTA, PAUSA_DEPOIS_DA_RESPOSTA, PAUSA_ANTES_DA_VIRADA = 0.6, 0.5, 0.5, 0.45
VIRADAS = ("mas ", "mas,", "só que ", "porém ")


# Tarefa 115k (15/11, depois da comparação: "pode dar push, aplico no próximo vídeo"): a câmera do modo história aproxima
# 1,2% por segundo enquanto fica no mesmo lugar (o motor mede a tomada). O painel põe no projeto do quadro-chave novo; o
# vídeo que já tem o projeto pronto monta como estava. Igual a APROXIMACAO_MEDIDA, em motores/mapa/mapa_shorts.py.
APROXIMACAO_DA_HISTORIA = 0.012


def pausas_da_historia(cenas: list) -> None:
    """Põe a pausa do modo história depois de cada cena que pede (a que o Claude escreveu fica)."""
    for cena, seguinte in zip(cenas, cenas[1:]):
        if not isinstance(cena, dict) or not isinstance(seguinte, dict) or "pausa_depois" in cena:
            continue
        fala = str(cena.get("fala") or cena.get("texto") or "").strip()
        proxima = str(seguinte.get("fala") or seguinte.get("texto") or "").strip().lower()
        pausa = (PAUSA_DEPOIS_DA_DATA if fala.endswith(",") else
                 PAUSA_DEPOIS_DA_PERGUNTA if fala.endswith("?") else
                 PAUSA_DEPOIS_DA_RESPOSTA if len(fala.split()) <= 3 and fala.endswith((".", "!")) else
                 PAUSA_ANTES_DA_VIRADA if proxima.startswith(VIRADAS) else 0.0)
        if pausa:
            cena["pausa_depois"] = pausa


def validar_e_completar(arquivo: Path, voz: dict, arquivo_saida: str, tema: str | None = None, figurinhas=None,
                        laco: bool | None = None, formato: str | None = None, take: dict | None = None,
                        historia: bool | None = None) -> dict:
    """Confere o projeto que o Claude escreveu e põe o que é do painel: a voz do canal, o nome do MP4 e o visual do mapa
    do canal (tarefa 53). Tarefa 61b: "figurinhas" (pasta, projeto) -> problemas prepara as figurinhas e os retratos do
    Atlas (Commons ou ComfyUI), só depois de o resto do projeto passar, para não ligar o ComfyUI à toa. 12/11: "laco"
    (o Short que recomeça sem a pessoa perceber) é do painel: True no Short, e o ajuste mantém o que o vídeo já tinha.
    Tarefa 100d: "take" (takes.do_projeto) é o take do vídeo longo: a câmera de entrada, o fim limpo e os capítulos dele.
    Fora do take, nada disso fica no projeto."""
    try:
        bruto = json.loads(arquivo.read_text(encoding="utf-8"))
        if tema and isinstance(bruto, dict):
            bruto["tema"] = tema
        if isinstance(bruto, dict):  # tarefa 98: o formato é do painel; no Short, o que o Claude escrever sai
            if formato == "deitado":
                bruto["formato"] = "deitado"
            else:
                bruto.pop("formato", None)
        ProjetoMapa.model_validate(bruto)
    except FileNotFoundError as e:
        raise ProjetoInvalido("O Claude não entregou o projeto.json.") from e
    except (ValueError, ValidationError) as e:
        if isinstance(e, ValidationError):
            erro = e.errors()[0]
            onde = ".".join(str(p) for p in erro["loc"])
            detalhe = f"{onde}: {erro['msg'].removeprefix('Value error, ')}"
        else:
            detalhe = str(e).splitlines()[0]
        raise ProjetoInvalido(f"O projeto.json não serve para o motor do mapa ({detalhe[:200]}).") from e
    fotos = []
    if isinstance(bruto, dict):  # o ícone "autor/nome" que a IA achou no game-icons.net vem antes da conferência
        icones_da_internet.trazer(arquivo.parent, bruto)
        fotos = fotos_da_internet.trazer(arquivo.parent, bruto)  # tarefa 48: e a foto do Wikimedia Commons
    problemas = fotos + _conferir_elementos(bruto, arquivo.parent)
    if historia and isinstance(bruto, dict) and bruto.get("tema") == "atlas2":  # tarefa 116i
        problemas += _icones_da_historia(bruto) + _restos_do_atlas_antigo(bruto)  # tarefa 116j
    if take is not None and isinstance(bruto, dict):
        problemas += _capitulos_do_take(bruto, take)
    if not problemas and figurinhas is not None and isinstance(bruto, dict):
        problemas = figurinhas(arquivo.parent, bruto)
    if problemas:
        raise ProjetoInvalido("O projeto.json usa o que o motor do mapa não tem: " + "; ".join(problemas[:4]) +
                              (f" (e mais {len(problemas) - 4})" if len(problemas) > 4 else "") + ".")
    projeto = {**PADROES, **bruto, "voz": voz, "arquivo_saida": arquivo_saida}
    if projeto.get("tema") == "atlas2":  # tarefas 91 e 92: a voz no primeiro quadro e os 60 quadros por segundo
        projeto.update(respiro_inicial=0.0, fps=QPS_DO_LONGO if projeto.get("formato") == "deitado" else QPS_DO_ATLAS2)
    if laco is not None:
        projeto["laco"] = laco
    elif "laco" in projeto and not isinstance(projeto["laco"], bool):
        projeto.pop("laco")
    for chave in DO_TAKE:
        projeto.pop(chave, None)
    projeto.pop("historia", None)  # tarefa 115: o modo história é do painel (o canal liga), só no Atlas 2.0
    projeto.pop("aproximacao", None)  # tarefa 115k: a aproximação também é do painel
    if historia and projeto.get("tema") == "atlas2":
        projeto["historia"] = True
        projeto["aproximacao"] = APROXIMACAO_DA_HISTORIA
        pausas_da_historia(projeto.get("cenas") or [])  # tarefa 115g
    if take is not None:  # tarefa 100d: o número e o nome do capítulo são os do roteiro; a cena é a que o Claude escolheu
        projeto["capitulos"] = [{"numero": c["numero"], "titulo": c["titulo"], "em": escrito["em"]}
                                for c, escrito in zip(take["capitulos"], bruto["capitulos"])]
        projeto["fim_limpo"] = bool(take.get("fim_limpo"))
        if take.get("camera_inicial"):
            projeto["camera_inicial"] = [float(x) for x in take["camera_inicial"]]
    arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return projeto
