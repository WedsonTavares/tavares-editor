"""Pastas do estúdio: o único lugar do painel que cria pastas. Nunca apaga nem sobrescreve."""
import json
import re
import shutil
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from servidor import contexto
from servidor.nomes import nome_de_pasta

NUMERADA = re.compile(r"^(\d{2,3}) - ")  # "01 - nome" até "999 - nome"; "1914 - Notas" feita à mão não conta
LIMITE_CAMINHO = 240  # o Windows começa a falhar perto de 260
_TRAVA = threading.Lock()  # numerar e criar pasta é uma coisa só: dois cliques não pegam o mesmo número


class PastaJaExiste(Exception):
    def __init__(self, pasta: Path):
        super().__init__(str(pasta))
        self.pasta = pasta


class CaminhoLongo(Exception):
    pass


class FalhaNoDisco(Exception):
    pass


@contextmanager
def uma_criacao_por_vez():
    with _TRAVA:
        yield


def normalizar(caminho: str | Path) -> Path:
    """Caminho completo, sem '..' nem atalhos: é assim que ele fica gravado."""
    return Path(caminho).expanduser().resolve()


def preparar_estudio(pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)


def _numeros_usados(base: Path) -> set[int]:
    if not base.exists():
        return set()
    return {int(m.group(1)) for p in base.iterdir() if p.is_dir() and (m := NUMERADA.match(p.name))}


def proximo_numero(base: Path) -> int:
    """O maior número de pasta 'NN - nome' que já existe, mais um (conta pastas criadas à mão)."""
    return max(_numeros_usados(base), default=0) + 1


def pasta_livre(base: Path, nome: str) -> Path:
    pasta = base / nome_de_pasta(nome)
    if pasta.exists():
        raise PastaJaExiste(pasta)
    if len(str(pasta)) > LIMITE_CAMINHO - 20:  # folga para os arquivos de dentro
        raise CaminhoLongo(pasta)
    return pasta


def nova_pasta_de_pesquisa(base: Path, rotulo: str) -> Path:
    """A pasta de uma pesquisa de nichos: data e hora no nome; duas no mesmo minuto ganham (2), (3)..."""
    from datetime import datetime
    nome = nome_de_pasta(f"{datetime.now():%Y-%m-%d %Hh%M} - {rotulo}")
    pasta, n = base / nome, 2
    while pasta.exists():
        pasta, n = base / f"{nome} ({n})", n + 1
    try:
        pasta.mkdir(parents=True)
    except OSError as e:
        raise FalhaNoDisco(e.strerror or str(e)) from e
    return pasta


def pasta_numerada_livre(base: Path, nome: str, preferido: int | None = None) -> tuple[int, Path]:
    """`preferido`: o número da pauta (o Short 02 é a pauta 02), se nenhuma pasta usa esse número; senão, o próximo."""
    usados = _numeros_usados(base)
    numero = preferido if preferido and preferido not in usados else max(usados, default=0) + 1
    return numero, pasta_livre(base, f"{numero:02d} - {nome_de_pasta(nome)}")


def criar_com_manifesto(pasta: Path, arquivo: str, dados: dict, depois=None) -> None:
    """Cria a pasta com o manifesto (e o que `depois` gravar). Se o disco falhar no meio, desfaz a pasta
    que acabou de criar, para não sobrar pasta sem registro no banco."""
    try:
        pasta.mkdir(parents=True)
    except OSError as e:
        raise FalhaNoDisco(e.strerror or str(e)) from e
    try:
        dados = {**dados, "criado_em": datetime.now().isoformat(timespec="seconds")}
        (pasta / arquivo).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if depois:
            depois(pasta)
    except OSError as e:
        shutil.rmtree(pasta, ignore_errors=True)  # só a pasta criada agora, ainda vazia de conteúdo seu
        raise FalhaNoDisco(e.strerror or str(e)) from e


def dentro_de(caminho: Path, bases: list[Path]) -> bool:
    """O caminho é uma das bases ou fica dentro de uma delas."""
    alvo = normalizar(caminho)
    return any(alvo == b or b in alvo.parents for b in map(normalizar, bases))


def se_sobrepoem(a: Path, b: Path) -> bool:
    """Uma pasta é a outra ou fica dentro dela (dois perfis não podem dividir pasta)."""
    a, b = normalizar(a), normalizar(b)
    return a == b or a in b.parents or b in a.parents


# ------------------------------------------------------------------ nicho, canal e vídeo (pasta, banco e CONTEXTO.md)

def criar_pasta_de_musica(canal: Path) -> None:
    (canal / "musica").mkdir(exist_ok=True)
    (canal / "musica" / "LEIA.txt").write_text(
        "Ponha aqui a música de fundo do canal (MP3, WAV, M4A ou OGG), por exemplo da Biblioteca de Áudio do YouTube,\n"
        "que não gera reclamação de direitos. Ponha várias (6 a 10): cada vídeo leva a seguinte, pela ordem, e a música\n"
        "abaixa sozinha quando a voz fala.\n", encoding="utf-8")


def novo_nicho(con, perfil_id: int, base: Path, nome: str, descricao: str = "") -> tuple[int, Path]:
    """Pasta com o nome do nicho. Erros de pasta saem como PastaJaExiste, CaminhoLongo ou FalhaNoDisco."""
    with uma_criacao_por_vez():
        pasta = pasta_livre(base, nome)
        cur = con.execute("INSERT INTO nicho (perfil_id, nome, pasta) VALUES (?, ?, ?)", (perfil_id, nome, str(pasta)))
        criar_com_manifesto(pasta, "nicho.json", {"id": cur.lastrowid, "tipo": "nicho", "nome": nome, "descricao": descricao},
                            depois=lambda p: contexto.criar(p, "nicho", nome + (f". {descricao}" if descricao else "")))
    return cur.lastrowid, pasta


class JaENicho(Exception):
    def __init__(self, pasta: Path):
        super().__init__(f"Essa pasta já é o nicho de um perfil do painel: {pasta}")


def adotar_nicho(con, perfil_id: int, pasta: Path, nome: str, descricao: str = "") -> int:
    """Uma pasta que já existe vira o nicho. Nada que está nela muda: o manifesto e o CONTEXTO.md só entram se faltarem."""
    if not pasta.is_dir():
        raise FalhaNoDisco("a pasta não existe mais")
    if con.execute("SELECT 1 FROM nicho WHERE pasta = ?", (str(pasta),)).fetchone():
        raise JaENicho(pasta)
    cur = con.execute("INSERT INTO nicho (perfil_id, nome, pasta, adotada) VALUES (?, ?, ?, 1)", (perfil_id, nome, str(pasta)))
    try:
        if not (pasta / "nicho.json").exists():
            (pasta / "nicho.json").write_text(json.dumps({"id": cur.lastrowid, "tipo": "nicho", "nome": nome, "descricao": descricao,
                                                          "criado_em": datetime.now().isoformat(timespec="seconds")},
                                                         ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not (pasta / contexto.ARQUIVO).exists():
            contexto.criar(pasta, "nicho", nome + (f". {descricao}" if descricao else ""))
    except OSError as e:
        raise FalhaNoDisco(e.strerror or str(e)) from e
    return cur.lastrowid


def novo_canal(con, nicho_id: int, nicho_pasta: Path, canal: dict) -> tuple[int, int, Path]:
    """Pasta numerada dentro do nicho, com a pasta de música. `canal`: nome, canal_modelo, formato, estilo e voz."""
    voz = {k: v for k, v in canal["voz"].items() if v is not None}
    with uma_criacao_por_vez():
        numero, pasta = pasta_numerada_livre(nicho_pasta, canal["nome"])
        cur = con.execute(
            "INSERT INTO canal (nicho_id, numero, nome, pasta, canal_modelo, formato, estilo, voz_id, voz_nome, voz_idioma,"
            " tipo_imagem) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nicho_id, numero, canal["nome"], str(pasta), canal["canal_modelo"], canal["formato"], canal["estilo"],
             voz["id"], voz["nome"], voz.get("idioma"), canal.get("tipo_imagem")))
        criar_com_manifesto(pasta, "canal.json", {
            "id": cur.lastrowid, "tipo": "canal", "numero": numero, "nome": canal["nome"],
            "canal_modelo": canal["canal_modelo"], "formato": canal["formato"], "estilo": canal["estilo"], "voz": voz,
            **({"tipo_imagem": canal["tipo_imagem"]} if canal.get("tipo_imagem") else {})},
            depois=lambda p: (contexto.criar(p, "canal", f"{numero:02d} - {canal['nome']}"), criar_pasta_de_musica(p)))
    return cur.lastrowid, numero, pasta


def novo_video(con, canal_id: int, canal_pasta: Path, titulo: str, jeito: str = "pauta",
               nome_da_pasta: str | None = None, numero_da_pauta: int | None = None) -> tuple[int, int, Path]:
    """Pasta numerada em videos/. A pasta leva o título ou, se dado, um nome curto. As etapas são com quem chama.
    O vídeo de uma pauta leva o número dela quando está livre."""
    with uma_criacao_por_vez():
        if numero_da_pauta and con.execute("SELECT 1 FROM video WHERE canal_id = ? AND numero = ?",
                                           (canal_id, numero_da_pauta)).fetchone():
            numero_da_pauta = None  # um vídeo do painel já usa o número (mesmo sem a pasta no disco)
        numero, pasta = pasta_numerada_livre(canal_pasta / "videos", nome_da_pasta or titulo, numero_da_pauta)
        cur = con.execute("INSERT INTO video (canal_id, numero, titulo, pasta, jeito) VALUES (?, ?, ?, ?, ?)",
                          (canal_id, numero, titulo, str(pasta), jeito))
        criar_com_manifesto(pasta, "video.json", {"id": cur.lastrowid, "tipo": "video", "numero": numero,
                                                  "titulo": titulo, "jeito": jeito},
                            depois=lambda p: contexto.criar(p, "vídeo", f"{numero:02d} - {titulo}"))
    return cur.lastrowid, numero, pasta
