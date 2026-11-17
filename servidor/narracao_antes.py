"""O roteiro numerado e a narração antes do quadro-chave (tarefa 121), só no vídeo do Atlas novo (o Lupa no Mapa).

Pedido do Wedson em 17/11: "quando criar o roteiro, já crie com o número ali de S1, S2, S3 [...] cada frase organizada
para quando gerar o quadro já calcular o tempo que vai dar aquilo ali [...] depois é só narrar com a S1, S2, S3 uma por
uma, frase por frase"; "talvez colocar a narração antes da criação de quadros? assim já sabe exatamente quanto tempo deu?";
e "a questão aqui é criar antes para otimizar o tempo, as pausas, deixar tudo muito organizado e prontinho para ser
linkado quando tiver na montagem".

1. O roteiro sai com uma frase por linha, como a voz lê ("S01: ..."); sem o número, o painel numera, dividindo como o
   quadro-chave dividia (uma frase por trecho, a data que abre a frase num trecho só dela).
2. A narração vem logo depois do roteiro: o painel monta o projeto da narração com as frases (o id, a fala, a pausa do
   molde e a voz) e narra S por S.
3. O quadro-chave vem depois, com as cenas iguais às do roteiro e o tempo real de cada fala no pedido.
"""
import json
import re
from pathlib import Path

from servidor import repeticao, tempo_de_fala
from servidor.projeto_mapa import pausas_da_historia

_SECAO_DO_ROTEIRO = re.compile(r"^\s*##\s+roteiro\s*$", re.IGNORECASE)
_PRONUNCIA = re.compile(r"^\s*##\s+pron[uú]ncia\b", re.IGNORECASE)
_NOME_E_LEITURA = re.compile(r"^\s*(?:[-*]\s*)?(.+?)\s*(?::|→|->|=)\s*(.+?)\s*$")

NUMERACAO_DO_ROTEIRO = """
- Este vídeo é narrado antes do quadro-chave (tarefa 121): cada linha do roteiro vira uma cena e uma narração, do jeito
  que você escrever, e nada se divide nem se junta depois. Em "## Roteiro", escreva uma frase por linha, com o número da
  cena na frente e uma linha em branco entre elas ("S01: Se o Brasil invadisse a Noruega, quem lutaria por ela?",
  depois "S02: ...").
  - Divida onde a voz respira, no molde: a pergunta termina a linha; a resposta curta fica numa linha só dela; o "Mas"
    começa linha; a data que abre uma virada fica numa linha só dela, terminando em vírgula ("S07: Em mil novecentos e
    quarenta,"), com a frase na linha seguinte. O painel põe a pausa entre as linhas por essas mesmas regras.
  - Cada linha diz uma coisa que dá para mostrar naquele instante: ela é a cena.
  - Os números seguem em ordem, sem pular: S01, S02, S03...
  - Os nomes que a voz pode ler errado (estrangeiros, siglas) vão numa seção "## Pronúncia", depois do roteiro, um por
    linha ("Mercator: Mercátor"). Isso vale por cima do que vem antes sobre a pronúncia: a grafia de pronúncia nunca vai
    na fala, só nessa seção, e só a voz usa.
  O painel mede o tempo de cada linha e o total. Depois da aprovação, a narração sai frase por frase, e o quadro-chave
  desenha em cima do tempo real da voz."""

CENAS_PRONTAS = (
    "\n\nEste vídeo foi narrado antes do quadro-chave (tarefa 121). As cenas já existem no projeto.json desta pasta, uma "
    "por linha do roteiro, e cada uma já tem a voz gravada em audio/. Isso vale por cima do que vem antes sobre dividir o "
    "roteiro em cenas: mantenha cada cena com o mesmo id e a mesma \"fala\", na mesma ordem; não divida, não junte e não "
    "mude a fala (o painel recusa). O \"texto\", que é a legenda, pode trazer os números em algarismos. Ponha a câmera, os "
    "elementos e o resto do projeto em cada cena, e mantenha a \"voz\" e a \"pronuncia\" que já estão nele: a narração já "
    "usou essa pronúncia, e o painel não aceita mudança nela (isso vale por cima do que vem antes sobre o \"pronuncia\"; se "
    "um nome saiu errado na voz, anote no CONTEXTO.md, para o Wedson ouvir e refazer a parte).\n"
    "O tempo real de cada fala, medido na voz (a pausa entre as falas é do painel, pelas regras do molde):\n{tempos}\n"
    "Use esses tempos para a duração das animações (\"dur\") e faça cada coisa entrar na palavra que ela mostra "
    "(\"em\": \"S05:Mercator\"), e não num segundo fixo: a montagem liga tudo à voz.")


# a data que abre a frase começa pelo tempo ("Em mil novecentos e quarenta,"); "O Brasil tem uns trezentos e sessenta mil
# militares," e "tinham quase cinquenta anos e eram alemães," não são data (17/11, o roteiro do vídeo 11 do Lupa no Mapa)
_ABRE_COM_TEMPO = re.compile(r"^(?:em|no|na|nos|nas|desde|até|ate|há|ha)\b", re.IGNORECASE)
_ASPAS = re.compile(r"[\"“”]")


def trechos_da_voz(textos: list[str]) -> list[str]:
    """As falas divididas como a voz lê: uma frase por trecho (a frase entre aspas fica inteira) e a data que abre a frase
    num trecho só dela. É a divisão que o painel usa quando o roteiro vem sem número."""
    saida = []
    for texto in textos:
        frases, juntando = [], ""
        for frase in tempo_de_fala._FIM_DE_FRASE.split(texto.strip()):
            juntando = f"{juntando} {frase}".strip() if juntando else frase
            if len(_ASPAS.findall(juntando)) % 2 == 0:  # as aspas fecharam: a frase acabou
                frases.append(juntando)
                juntando = ""
        if juntando:
            frases.append(juntando)
        for frase in frases:
            data = tempo_de_fala._DATA_NO_COMECO.match(frase)
            saida.extend([data.group(1), data.group(2)] if data and _ABRE_COM_TEMPO.match(frase) else [frase])
    return [t for t in saida if t]


def falas(texto: str) -> list[tuple[str, str]]:
    """As frases do roteiro como a voz lê, com o id da cena (S01, S02...), na ordem. As linhas numeradas valem como
    estão; sem número, o painel divide as falas (`trechos_da_voz`) e numera na ordem."""
    numeradas = [fala for _id, fala in tempo_de_fala.linhas_numeradas(texto)]
    if not numeradas:
        numeradas = trechos_da_voz([fala for _lugar, fala in repeticao.falas_do_roteiro(texto)])
    return [(f"S{i:02d}", fala) for i, fala in enumerate(numeradas, 1)]


def numerar(texto: str) -> str | None:
    """O roteiro com as linhas S01, S02... em ordem, ou None se ele já está assim. O número que pulou ou repetiu é
    refeito na ordem; o roteiro sem número ganha os números na seção "## Roteiro" (sem essa seção, fica como está)."""
    linhas = texto.splitlines()
    numeradas = [(i, m) for i, linha, fala in tempo_de_fala.linhas_de_fala(texto)
                 if fala and (m := tempo_de_fala.LINHA_S.match(linha))]
    if numeradas:
        if [int(m.group(2)) for _i, m in numeradas] == list(range(1, len(numeradas) + 1)):
            return None
        for n, (i, m) in enumerate(numeradas, 1):
            linhas[i] = f"{m.group(1)}S{n:02d}{m.group(3)}{m.group(4)}"
        return "\n".join(linhas).rstrip("\n") + "\n"
    inicio = next((i for i, linha in enumerate(linhas) if _SECAO_DO_ROTEIRO.match(linha)), None)
    if inicio is None:
        return None
    fim = next((j for j in range(inicio + 1, len(linhas)) if linhas[j].lstrip().startswith("## ")), len(linhas))
    paragrafos = [" ".join(p.split()) for p in re.split(r"\n\s*\n", "\n".join(linhas[inicio + 1:fim]))
                  if p.strip() and not p.strip().startswith(("#", "|"))]
    partes = trechos_da_voz(paragrafos)
    if not partes:
        return None
    corpo = [linha for n, parte in enumerate(partes, 1) for linha in (f"S{n:02d}: {parte}", "")]
    return "\n".join(linhas[:inicio + 1] + [""] + corpo + linhas[fim:]).rstrip("\n") + "\n"


def pronuncia(texto: str) -> dict[str, str]:
    """A seção "## Pronúncia" do roteiro: {"Mercator": "Mercátor"}."""
    saida, dentro = {}, False
    for linha in texto.splitlines():
        if linha.strip().startswith("#"):
            dentro = bool(_PRONUNCIA.match(linha))
            continue
        if dentro and (m := _NOME_E_LEITURA.match(linha)) and m.group(1).strip("*") and m.group(2):
            saida[m.group(1).strip("*\"' ")] = m.group(2).strip("*\"' ")
    return saida


def tempos(texto: str) -> list[tuple[str, str, float]]:
    """Cada linha S com o tempo dela na voz, a pausa depois incluída (a conta do roteiro do Atlas novo)."""
    lista = falas(texto)
    return [(cid, fala, tempo_de_fala.segundos_do_trecho(fala, lista[n + 1][1] if n + 1 < len(lista) else ""))
            for n, (cid, fala) in enumerate(lista)]


def projeto_da_narracao(texto: str, voz: dict, base: dict) -> dict:
    """O projeto que a narração usa antes do quadro-chave: as cenas do roteiro (o id, a legenda igual à fala, a fala e a
    pausa do molde), a voz e a pronúncia. `base` traz o título, o MP4, o visual, o modo e o laço."""
    cenas = [{"id": cid, "texto": fala, "fala": fala, "elementos": []} for cid, fala in falas(texto)]
    pausas_da_historia(cenas)
    projeto = {**base, "voz": voz, "cenas": cenas}
    if (lidos := pronuncia(texto)):
        projeto["pronuncia"] = lidos
    return projeto


def cenas_diferentes(projeto: dict, lista: list[tuple[str, str]]) -> list[str]:
    """O que não bate entre as cenas do projeto e as linhas do roteiro (o id e a fala, na ordem). Vazio se bate."""
    cenas = [c for c in projeto.get("cenas") or [] if isinstance(c, dict)]
    ids, esperados = [c.get("id") for c in cenas], [cid for cid, _fala in lista]
    if ids != esperados:
        return [f"as cenas têm de ser as do roteiro, uma por linha e na ordem ({', '.join(esperados)}); o projeto tem "
                f"{', '.join(str(i) for i in ids) or 'nenhuma'}"]
    return [f"a cena {cid} mudou a fala: ela tem de ser \"{fala}\""
            for c, (cid, fala) in zip(cenas, lista) if " ".join(str(c.get("fala") or c.get("texto") or "").split()) != fala]


def tempos_para_o_pedido(pasta: Path, lista: list[tuple[str, str]]) -> str:
    """Cada fala com o tempo dela na voz (da primeira à última palavra, pela transcrição da narração em audio/)."""
    linhas = []
    for cid, fala in lista:
        try:
            palavras = json.loads((pasta / "audio" / f"{cid}.json").read_text(encoding="utf-8")).get("words") or []
            segundos = float(palavras[-1]["end"]) - float(palavras[0]["start"])
            linhas.append(f"- {cid} ({segundos:.1f} s de fala): {fala}")
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            linhas.append(f"- {cid}: {fala}")
    return "\n".join(linhas)
