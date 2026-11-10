"""Fichas prontas (tarefa 40): a pasta com um pauta.md que outro Claude (o do Cowork, por exemplo) deixou no nicho.

Pedido do Wedson em 09/11, no nicho de jogos: as 20 fichas de GTA estavam em `GTA/Vídeos (ranking)/NN - .../`, cada uma
com o pauta.md (o original, a estrutura, o texto na tela, o que gravar e como montar) e a pasta material/ com o que já
vinha pronto, e o painel não mostrava nada. Agora o painel acha as fichas sozinho, mostra no canal como as pautas do
Roma, cria o vídeo com um clique (pelo jeito "com o meu material", trazendo o pauta.md e o material) e lê das tabelas da
ficha o que ela pede, para a aba Material dizer o que já tem e o que falta.

Uma ficha é uma pasta dentro do nicho com pauta.md que não é pasta de vídeo (não tem video.json). O vídeo que sai dela
guarda de onde veio em ficha.json; o vídeo feito antes disso, com o pauta.md copiado à mão, é reconhecido pelo mesmo
pauta.md. Nada muda dentro da ficha: o material vem por link no mesmo disco (sem ocupar espaço de novo) ou por cópia.
"""
import json
import os
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from servidor import material

PAUTA = "pauta.md"
MARCA = "ficha.json"          # na pasta do vídeo: a ficha de onde ele saiu
PROFUNDIDADE = 4              # quantas pastas abaixo do nicho o painel procura
PULAR = {"material", "versoes", "skill", "musica", "_lixeira", "node_modules", "transcricoes", "quadro-chave", "_render"}
_EXTENSAO = re.compile(r"\.[A-Za-z0-9]{2,4}$")
_NUMERO = re.compile(r"^(\d+)")
_FAIXA = re.compile(r"^(?P<inicio>\S+?)\s+a\s+(?P<fim>\S+)$")             # "fail_2.mp4 a fail_5.mp4"
_EM_TEXTO = re.compile(r"`material/(" + "|".join(material.TIPOS) + r")/([^`]+)`")  # "salve como `material/audios/narracao.wav`"
TITULO_NO_PAINEL = "título para digitar no painel"


def _limpo(texto: str) -> str:
    """Sem emoji nem espaço sobrando: "Adivinha quem joga GTA 6 primeiro 😳" vira "Adivinha quem joga GTA 6 primeiro"."""
    sem = "".join(c for c in texto if ord(c) <= 0xFFFF and unicodedata.category(c) not in ("So", "Cs", "Co"))
    return " ".join(sem.replace("️", "").split())


def _celulas(linha: str) -> list[str]:
    return [c.strip().strip("`").strip() for c in linha.strip().strip("|").split("|")]


def _campos(texto: str) -> dict[str, str]:
    """As linhas de duas colunas da ficha ("| Formato | Enquete relâmpago |"), pela primeira vez que aparecem."""
    campos: dict[str, str] = {}
    for linha in texto.splitlines():
        if linha.lstrip().startswith("|"):
            cel = _celulas(linha)
            if len(cel) >= 2 and cel[0] and not set(cel[0]) <= set("-: "):
                campos.setdefault(cel[0].lower(), cel[1])
    return campos


def _tipo_pela_extensao(nome: str) -> str:
    ext = Path(nome).suffix.lower()
    return next((t for t, aceitos in material.EXTENSOES.items() if ext in aceitos), "outros")


def _nomes_da_celula(celula: str) -> list[tuple[str | None, str]]:
    """"gravacoes/par1_gta5.mp4 e par1_gta6.mp4" -> [("gravacoes", "par1_gta5.mp4"), ("gravacoes", "par1_gta6.mp4")];
    "texto_n3.png a texto_n1.png" -> os três, na ordem; "musicas/(uma batida curta).mp3" fica como está."""
    if "(" in celula:  # um nome a escolher: "(uma batida curta).mp3"
        pasta, _, nome = celula.rpartition("/")
        return [(pasta or None, nome)] if _EXTENSAO.search(nome) else []
    faixa = _FAIXA.match(celula)
    if faixa:
        pasta, _, inicio = faixa["inicio"].rpartition("/")
        fim = faixa["fim"].rpartition("/")[2]
        a, b = re.match(r"^(.*?)(\d+)(\.\w+)$", inicio), re.match(r"^(.*?)(\d+)(\.\w+)$", fim)
        if a and b and (a[1], a[3]) == (b[1], b[3]):
            de, ate = int(a[2]), int(b[2])
            passo = 1 if ate >= de else -1
            return [(pasta or None, f"{a[1]}{n}{a[3]}") for n in range(de, ate + passo, passo)]
    nomes, pasta_atual = [], None
    for parte in re.split(r",\s*|\s+e\s+", celula):
        parte = parte.strip()
        if not _EXTENSAO.search(parte) or " " in parte:
            return [] if not nomes else nomes
        pasta, _, nome = parte.rpartition("/")
        pasta_atual = pasta or pasta_atual
        nomes.append((pasta_atual, nome))
    return nomes


def itens(texto: str) -> list[dict]:
    """O que a ficha pede, na ordem em que aparece: [{tipo, nome, descricao, qualquer}]. "qualquer": a ficha só pede um
    arquivo daquele tipo (o nome entre parênteses é a descrição dele)."""
    achados: list[dict] = []
    vistos: set[tuple[str, str]] = set()

    def anotar(pasta: str | None, nome: str, descricao: str) -> None:
        tipo = pasta if pasta in material.TIPOS else _tipo_pela_extensao(nome)
        if (tipo, nome.lower()) in vistos:
            return
        vistos.add((tipo, nome.lower()))
        achados.append({"tipo": tipo, "nome": nome, "descricao": descricao, "qualquer": "(" in nome})

    secao = ""
    for linha in texto.splitlines():
        if linha.startswith("#"):
            secao = linha.lstrip("#").strip()
        elif linha.lstrip().startswith("|"):
            cel = _celulas(linha)
            if len(cel) >= 2 and cel[0].lower() != "arquivo":
                for pasta, nome in _nomes_da_celula(cel[0]):
                    anotar(pasta, nome, cel[1])
        for m in _EM_TEXTO.finditer(linha):
            anotar(m[1], m[2], secao or "o que a ficha pede")
    return achados


def tem(pasta_material: Path, item: dict) -> bool:
    pasta = pasta_material / item["tipo"]
    if not pasta.is_dir():
        return False
    if item["qualquer"]:
        return any(a.is_file() and not a.name.startswith(("_", ".")) for a in pasta.iterdir())
    alvo = item["nome"].lower()
    return any(a.name.lower() == alvo for a in pasta.iterdir() if a.is_file())


def achar(pasta_nicho: Path) -> list[Path]:
    """As fichas do nicho: pastas com pauta.md que não são de vídeo, até PROFUNDIDADE abaixo, pela ordem do número."""
    achadas = []
    for raiz, pastas, arquivos in os.walk(pasta_nicho):
        atual = Path(raiz)
        nivel = len(atual.relative_to(pasta_nicho).parts)
        if "video.json" in arquivos:
            pastas[:] = []
            continue
        if PAUTA in arquivos and atual != pasta_nicho:
            achadas.append(atual)
        pastas[:] = [] if nivel >= PROFUNDIDADE else [p for p in pastas if p not in PULAR and not p.startswith(".")]
    return sorted(achadas, key=lambda p: (_numero(p) if _numero(p) is not None else 10**6, str(p).lower()))


def _numero(pasta: Path) -> int | None:
    m = _NUMERO.match(pasta.name)
    return int(m[1]) if m else None


def id_da_ficha(pasta_nicho: Path, pasta: Path) -> str:
    return pasta.relative_to(pasta_nicho).as_posix()


def pasta_da_ficha(pasta_nicho: Path, ficha_id: str) -> Path | None:
    """A pasta da ficha pelo id, só se for mesmo uma ficha dentro do nicho (nada de "../" para fora dele)."""
    partes = [p for p in str(ficha_id).replace("\\", "/").split("/") if p not in ("", ".")]
    if not partes or ".." in partes or Path(partes[0]).drive:
        return None
    pasta = pasta_nicho.joinpath(*partes)  # no mesmo formato da busca (achar): a mesma ficha é o mesmo caminho
    try:
        pasta.resolve().relative_to(pasta_nicho.resolve())
    except ValueError:  # um atalho que leva para fora do nicho
        return None
    return pasta if (pasta / PAUTA).is_file() and not (pasta / "video.json").exists() else None


def resumo(pasta_nicho: Path, pasta: Path) -> dict:
    """O que o canal mostra da ficha: o número, o título, o formato, quando dá para fazer e o que ela já traz."""
    texto = (pasta / PAUTA).read_text(encoding="utf-8", errors="replace")
    campos = _campos(texto)
    cabeca = next((l.lstrip("#").strip() for l in texto.splitlines() if l.startswith("# ")), "")
    titulo = (_limpo(campos.get(TITULO_NO_PAINEL, "")) or _limpo(re.sub(r"^\d+\s*[·.\-–]\s*", "", cabeca))
              or re.sub(r"^\d+\s*-\s*", "", pasta.name))
    pedidos = itens(texto)
    return {"id": id_da_ficha(pasta_nicho, pasta), "numero": _numero(pasta), "titulo": titulo[:120],
            "formato": campos.get("formato"), "quando": campos.get("quando dá para fazer"),
            "pede": len(pedidos), "tem": sum(tem(pasta / material.PASTA, i) for i in pedidos)}


def marcar(pasta_video: Path, ficha_id: str) -> None:
    (pasta_video / MARCA).write_text(json.dumps({"origem": ficha_id, "trazida_em": datetime.now().isoformat(timespec="seconds")},
                                                ensure_ascii=False), encoding="utf-8")


def origem(pasta_video: Path, pasta_nicho: Path, fichas: list[Path] | None = None) -> Path | None:
    """A ficha de onde o vídeo saiu: pela marca, ou (vídeo feito antes, com o pauta.md copiado) pelo mesmo pauta.md."""
    try:
        marcada = pasta_da_ficha(pasta_nicho, json.loads((pasta_video / MARCA).read_text(encoding="utf-8"))["origem"])
        if marcada:
            return marcada
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        dele = (pasta_video / PAUTA).read_bytes()
    except OSError:
        return None
    return next((f for f in (fichas if fichas is not None else achar(pasta_nicho))
                 if (f / PAUTA).read_bytes() == dele), None)


def trazer(pasta_ficha: Path, pasta_video: Path) -> list[str]:
    """Põe no vídeo o pauta.md e o material da ficha que ele ainda não tem. Nada é sobrescrito e nada sai da ficha: o
    arquivo vem por link (no mesmo disco, sem ocupar espaço de novo) ou por cópia. Devolve "tipo/nome" do que veio."""
    if not (pasta_video / PAUTA).exists():
        shutil.copy2(pasta_ficha / PAUTA, pasta_video / PAUTA)
    destino_base = material.pasta_do_material(pasta_video)
    vieram = []
    for tipo in material.TIPOS:
        origem_tipo = pasta_ficha / material.PASTA / tipo
        if not origem_tipo.is_dir():
            continue
        destino = destino_base / tipo
        destino.mkdir(parents=True, exist_ok=True)
        existentes = {a.name.lower() for a in destino.iterdir()}
        for arquivo in sorted(origem_tipo.iterdir()):
            if not arquivo.is_file() or arquivo.name.lower() in existentes or arquivo.name.startswith("."):
                continue
            try:
                os.link(arquivo, destino / arquivo.name)
            except OSError:  # outro disco, ou um sistema de arquivos sem link
                shutil.copy2(arquivo, destino / arquivo.name)
            vieram.append(f"{tipo}/{arquivo.name}")
    return vieram


def lista_do_video(pasta_video: Path, pasta_ficha: Path | None) -> list[dict]:
    """O que a ficha do vídeo pede, com "tem" (já está no material do vídeo) e "na_ficha" (está na ficha e ainda não veio)."""
    try:
        texto = (pasta_video / PAUTA).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    do_video = material.pasta_do_material(pasta_video)
    lista = []
    for item in itens(texto):
        no_video = tem(do_video, item)
        na_ficha = bool(pasta_ficha) and not no_video and tem(pasta_ficha / material.PASTA, item)
        lista.append({**item, "tem": no_video, "na_ficha": na_ficha})
    return lista


def skills_prontas(pasta_nicho: Path) -> list[Path]:
    """As skills prontas no nicho (uma pasta "skill" com SKILL.md), fora das pastas de canal: para o canal sem skill."""
    achadas = []
    for raiz, pastas, arquivos in os.walk(pasta_nicho):
        atual = Path(raiz)
        if "canal.json" in arquivos or "video.json" in arquivos:
            pastas[:] = []
            continue
        if atual.name == "skill" and "SKILL.md" in arquivos:
            achadas.append(atual)
        nivel = len(atual.relative_to(pasta_nicho).parts)
        pastas[:] = [] if nivel >= PROFUNDIDADE else [p for p in pastas if p not in PULAR - {"skill"} and not p.startswith(".")]
    return sorted(achadas)


def titulo_da_skill(pasta: Path) -> str:
    try:
        linhas = (pasta / "SKILL.md").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return pasta.parent.name
    return next((l.lstrip("#").strip() for l in linhas if l.startswith("#")), pasta.parent.name)


def usar_skill(pasta_skill: Path, pasta_canal: Path) -> bool:
    """Copia a skill pronta para <canal>/skill. False se o canal já tem uma (nada é sobrescrito)."""
    destino = pasta_canal / "skill"
    if (destino / "SKILL.md").exists():
        return False
    shutil.copytree(pasta_skill, destino, dirs_exist_ok=True)
    return True
