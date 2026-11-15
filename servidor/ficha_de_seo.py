"""A ficha de SEO do canal (13/11): a parte fixa do pacote, igual em todo vídeo do canal.

Veio do estudo de SEO do Lupa no Mapa (SEO-YouTube-Lupa-no-Mapa-Completo.md, na pasta do estúdio). Ele mostrou que os
três primeiros vídeos tinham três redações da frase da marca, um sem as tags da marca e outro com hashtag no título: num
canal automatizado, o maior ganho está em padronizar o que o pacote gera. Pedido do Wedson: "quando criar um novo nicho
ou atualizar esse, ele cria o pacote visando essa estratégia; vai variar conforme o nicho, mas pode replicar a estratégia
e o modo de pensar".

A ficha fica em seo-do-canal.json, na pasta do canal. Ela tem:
- a frase do canal e a linha de inscrição, que entram palavra por palavra em todo vídeo;
- as tags fixas;
- os pilares, cada um com a playlist e a tag dele;
- as hashtags do nicho;
- a categoria e o idioma do envio.
O primeiro pacote de um canal sem ficha a cria, pelo método do estudo; os seguintes seguem ela. O painel confere o pacote
pela ficha.
"""
import json
import re
import unicodedata
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

ARQUIVO = "seo-do-canal.json"
TAGS_MIN, TAGS_MAX, TAGS_CARACTERES = 8, 15, 500
HASHTAGS_MIN, HASHTAGS_MAX = 3, 5
# Tarefa 115h (pedido do Wedson em 15/11: "o SEO no molde deles"): o pacote do canal no modo história segue o do Isso Virou
# História (os 78 vídeos deles): o título é a pergunta, terminando em #Shorts; a descrição é curta, com 4 ou 5 hashtags na
# última linha; sem tags. Os créditos das fotos e do mapa continuam (a licença pede).
HASHTAGS_DA_HISTORIA = (4, 5)
SHORTS_NO_TITULO = "#Shorts"
MODELO_DA_FRASE = ("No Lupa no Mapa, curiosidades do mundo explicadas em mapas: geografia, fronteiras, clima e curiosidades "
                   "inacreditáveis em menos de dois minutos.")


class Pilar(BaseModel):
    nome: str
    playlist: str = ""
    tag: str = ""


class Ficha(BaseModel):
    frase_do_canal: str
    linha_de_inscricao: str = ""
    tags_fixas: list[str]
    pilares: list[Pilar] = []
    hashtags_do_nicho: list[str] = []
    categoria: str = "Educação"
    idioma: str = "Português (Brasil)"
    exigir_fontes: bool = True

    @field_validator("frase_do_canal")
    @classmethod
    def frase_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("a frase do canal está vazia")
        return v

    @field_validator("linha_de_inscricao")
    @classmethod
    def linha_ok(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("tags_fixas")
    @classmethod
    def tags_ok(cls, v: list[str]) -> list[str]:
        v = [" ".join(str(t).split()) for t in v if str(t).strip()]
        if not 3 <= len(v) <= 5:
            raise ValueError(f"a ficha tem {len(v)} tags fixas (de 3 a 5)")
        return v


def ler(pasta_canal: Path) -> Ficha | None:
    """A ficha do canal, ou None (sem arquivo, ou com ele quebrado: o pacote segue como era antes da ficha)."""
    try:
        return Ficha.model_validate(json.loads((pasta_canal / ARQUIVO).read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError):
        return None


def gravar(pasta_canal: Path, ficha: Ficha) -> None:
    (pasta_canal / ARQUIVO).write_text(json.dumps(ficha.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")


def da_resposta(dados: dict) -> Ficha | None:
    """A ficha que o primeiro pacote do canal escreveu (o campo "ficha" do pacote.json), se ela vale."""
    try:
        return Ficha.model_validate(dados.get("ficha")) if isinstance(dados.get("ficha"), dict) else None
    except ValidationError:
        return None


def link_de_inscricao(arroba: str | None) -> str | None:
    return f"https://www.youtube.com/{arroba}?sub_confirmation=1" if arroba and arroba.startswith("@") else None


def para_o_pedido(ficha: Ficha | None, canal: str, arroba: str | None) -> str:
    """O que o pedido do pacote diz da ficha: a ficha como está ou, sem ela, como criar (o método do estudo)."""
    if ficha is not None:
        linhas = ["Ficha de SEO do canal (seo-do-canal.json, na pasta do canal). Ela é fixa: vale para todo vídeo, palavra por "
                  "palavra.", f"- Frase do canal: {ficha.frase_do_canal}"]
        if ficha.linha_de_inscricao:
            linhas.append(f"- Linha de inscrição: {ficha.linha_de_inscricao}")
        linhas.append(f"- Tags fixas (entram em todo vídeo): {', '.join(ficha.tags_fixas)}")
        if ficha.pilares:
            linhas.append("- Pilares (cada vídeo cai em um): " + "; ".join(
                f'{p.nome} (playlist "{p.playlist or p.nome}", tag "{p.tag or p.nome.lower()}")' for p in ficha.pilares))
        if ficha.hashtags_do_nicho:
            linhas.append(f"- Hashtags do nicho (uma delas pode fechar as hashtags): {', '.join(ficha.hashtags_do_nicho)}")
        linhas.append(f"- No envio: categoria {ficha.categoria}, idioma {ficha.idioma}.")
        return "\n".join(linhas)
    link = link_de_inscricao(arroba)
    inscricao = (f'"Inscreva-se para <a chamada do canal>: {link}"' if link else
                 'vazio (o @ do canal ainda não está no painel; cadastre o link do YouTube no Inspetor do canal)')
    return (f'Este canal ainda não tem a ficha de SEO. Crie-a agora, no campo "ficha" do pacote.json: o painel a guarda na '
            f"pasta do canal ({ARQUIVO}), e ela vale, fixa, para todos os vídeos seguintes. O método é o do estudo de SEO do "
            "Lupa no Mapa, adaptado a este nicho:\n"
            f'- "frase_do_canal": a promessa do canal numa frase que começa com "No {canal}, " e diz o tema geral com os '
            "termos-mãe do nicho (como o público chama o assunto) e de 3 a 5 pilares, do jeito que as pessoas buscam. O "
            f'modelo é: "{MODELO_DA_FRASE}"\n'
            f'- "linha_de_inscricao": {inscricao}\n'
            '- "tags_fixas": 4 tags: o nome do canal, 2 termos-mãe do nicho e 1 termo amplo\n'
            '- "pilares": de 3 a 5, os tipos de vídeo do canal (pela skill e pelos vídeos que ele já tem), cada um com "nome", '
            '"playlist" e "tag"\n'
            '- "hashtags_do_nicho": 1 ou 2, minúsculas e sem acento\n'
            '- "categoria": a dos canais grandes do tema (Educação para conteúdo explicativo; Jogos, Entretenimento ou Ciência '
            'e tecnologia, conforme o nicho), e "idioma": "Português (Brasil)"\n'
            "Neste pacote, a descrição, as tags e o pilar já seguem a ficha nova.")


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def caracteres_das_tags(tags: list[str]) -> int:
    """Como o YouTube conta: a tag com espaço ganha aspas (2 a mais), e as vírgulas entre elas contam."""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)


def problemas(dados: dict, ficha: Ficha, vertical: bool, historia: bool = False) -> list[str]:
    """O que o pacote tem fora da ficha e das regras do estudo de SEO (vazio: está certo). "historia": o canal no modo
    história (tarefa 115h), com o SEO do Isso Virou História no lugar da frase do canal, das fontes e das tags."""
    if historia:
        return _problemas_da_historia(dados, ficha, vertical)
    achados = []
    descricao = str(dados.get("descricao") or "")
    corrida = " ".join(descricao.split())
    if ficha.frase_do_canal not in corrida:
        achados.append(f'a descrição não tem a frase do canal exatamente como na ficha: "{ficha.frase_do_canal}"')
    if ficha.linha_de_inscricao and ficha.linha_de_inscricao not in corrida:
        achados.append(f'a descrição não tem a linha de inscrição da ficha: "{ficha.linha_de_inscricao}"')
    if ficha.exigir_fontes and not re.search(r"^\s*Fontes:\s*\S", descricao, re.MULTILINE):
        achados.append('a descrição não tem a linha "Fontes:" com as fontes citadas no roteiro (o órgão ou o autor, o assunto e o ano)')
    linhas = [l.strip() for l in descricao.strip().splitlines() if l.strip()]
    ultima = linhas[-1] if linhas else ""
    hashtags = re.findall(r"#[^\s#]+", ultima)
    if not hashtags or re.sub(r"#[^\s#]+", "", ultima).strip():
        achados.append("as hashtags vão sozinhas na última linha da descrição, depois das fontes e dos créditos")
    else:
        if not HASHTAGS_MIN <= len(hashtags) <= HASHTAGS_MAX:
            achados.append(f"a última linha tem {len(hashtags)} hashtags (de 3 a 5)")
        if vertical and hashtags[0].lower() != "#shorts":
            achados.append("a primeira hashtag é #shorts")
        if any(h != h.lower() for h in hashtags):
            achados.append("as hashtags vão em minúsculas (#tampaodedarien)")
        if any(h != _sem_acento(h) for h in hashtags):
            achados.append("as hashtags vão sem acento (#historia, e não #história)")
    tags = [" ".join(str(t).split()) for t in dados.get("tags") or [] if str(t).strip()]
    minusculas = {t.lower() for t in tags}
    if (faltam := [t for t in ficha.tags_fixas if t.lower() not in minusculas]):
        achados.append(f"faltam as tags fixas do canal: {', '.join(faltam)}")
    if not TAGS_MIN <= len(tags) <= TAGS_MAX:
        achados.append(f"o pacote tem {len(tags)} tags (de 8 a 15)")
    if (total := caracteres_das_tags(tags)) > TAGS_CARACTERES:
        achados.append(f"as tags somam {total} caracteres contando as aspas das tags com espaço (até 500)")
    if "#" in str(dados.get("titulo") or ""):
        achados.append("o título tem hashtag (ela vai só na descrição)")
    if ficha.pilares and str(dados.get("pilar") or "").strip().lower() not in {p.nome.lower() for p in ficha.pilares}:
        achados.append(f'o "pilar" do vídeo é um destes: {", ".join(p.nome for p in ficha.pilares)}')
    return achados


def _problemas_da_historia(dados: dict, ficha: Ficha, vertical: bool) -> list[str]:
    """Tarefa 115h: o pacote no molde do Isso Virou História."""
    achados = []
    titulo = " ".join(str(dados.get("titulo") or "").split())
    marcas = re.findall(r"#[^\s#]+", titulo)
    if vertical and (marcas != [SHORTS_NO_TITULO] or not titulo.endswith(" " + SHORTS_NO_TITULO)):
        achados.append(f"o título termina em \"{SHORTS_NO_TITULO}\", a única hashtag dele (como no Isso Virou História)")
    elif not vertical and marcas:
        achados.append("o título do vídeo longo não tem hashtag")
    linhas = [l.strip() for l in str(dados.get("descricao") or "").strip().splitlines() if l.strip()]
    ultima = linhas[-1] if linhas else ""
    hashtags = re.findall(r"#[^\s#]+", ultima)
    minimo, maximo = HASHTAGS_DA_HISTORIA
    if not hashtags or re.sub(r"#[^\s#]+", "", ultima).strip():
        achados.append("as hashtags vão sozinhas na última linha da descrição, depois dos créditos")
    else:
        if not minimo <= len(hashtags) <= maximo:
            achados.append(f"a última linha tem {len(hashtags)} hashtags (de {minimo} a {maximo})")
        if vertical and hashtags[0].lower() != "#shorts":
            achados.append("a primeira hashtag é #shorts")
        if any(h != h.lower() or h != _sem_acento(h) for h in hashtags):
            achados.append("as hashtags vão em minúsculas e sem acento (#prussia)")
    if ficha.pilares and str(dados.get("pilar") or "").strip().lower() not in {p.nome.lower() for p in ficha.pilares}:
        achados.append(f'o "pilar" do vídeo é um destes: {", ".join(p.nome for p in ficha.pilares)}')
    return achados


def playlist_do_pilar(ficha: Ficha | None, pilar: str) -> str:
    p = next((p for p in (ficha.pilares if ficha else []) if p.nome.lower() == pilar.strip().lower()), None)
    return (p.playlist or p.nome) if p else ""


def lembretes(ficha: Ficha | None, pilar: str, video_relacionado: str) -> list[str]:
    """O que se marca à mão no envio pelo YouTube Studio (o painel não envia nada, decisão Q25)."""
    if ficha is None:
        return []
    linhas = [f"No envio, em Mais opções: categoria {ficha.categoria}; idioma do vídeo e do título: {ficha.idioma}; não é "
              "conteúdo para crianças.",
              "Se o Studio já preencher a descrição e as tags padrão, troque tudo pelo do pacote: ele já traz a frase do canal, "
              "o link de inscrição e as tags fixas."]
    if (playlist := playlist_do_pilar(ficha, pilar)):
        linhas.append(f'Playlist: "{playlist}" (o pilar {pilar}). Se ela ainda não existe no canal, crie com esse nome.')
    if video_relacionado.strip():
        linhas.append(f'Vídeo relacionado (no envio, em Mais opções): "{video_relacionado.strip()}".')
    return linhas
