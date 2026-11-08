"""Trazer o Roma em Mapas (tarefa 15, decisões Q9, Q18 e Q27).

Copia da pasta "Videos Dark Tavares" do pcprincipal o Short 01, já renderizado e publicado, e as pautas 02 a 06 para o
estúdio do perfil: nicho "História e impérios em mapas", canal "01 - Roma em Mapas", vídeo "01 - Piratas". A origem só
é lida. Não vêm o motor antigo (o painel tem o dele), os .bat, os temporários nem nada da Bíblia. Cada arquivo copiado é
conferido por hash, e o relatório fica na pasta do canal. O que foi revisado aqui no painel (a descrição pelo humanizer,
os resultados do primeiro dia e a regra de capa) vem de referencia/canal2-roma-em-mapas.
"""
import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from servidor import conferencia, contexto, estudio, pacote
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

RAIZ = Path(__file__).resolve().parents[1]
REFERENCIA = RAIZ / "referencia" / "canal2-roma-em-mapas"
NOME_DA_ORIGEM = "Canal 2 - Roma em Mapas"
SHORT = "Short 01 - Piratas"
NICHO, DESCRICAO_DO_NICHO = "História e impérios em mapas", "Shorts de história, guerras, impérios e geopolítica em mapa ilustrado."
CANAL = {"nome": "Roma em Mapas", "canal_modelo": "https://www.youtube.com/@MapExtraa", "formato": "vertical", "estilo": "mapa",
         "voz": {"id": "7de80535", "nome": "IA", "idioma": "pt"}}
TITULO, PASTA_DO_VIDEO, MP4 = "Como Roma acabou com os piratas em 3 meses?", "Piratas", "Short01_Piratas.mp4"
DONO = "wedson"  # decisão Q27: o Canal 2 vai só para o perfil do Wedson; o da esposa começa vazio
# o canal Roma Em Mapas no YouTube (mandado pelo Wedson em 08/11); a lista de envios é o mesmo código com UU no lugar de UC
NO_YOUTUBE = {"link": "https://www.youtube.com/channel/UCWposIAGHtUgYGr7cTgX3vg", "id": "UCWposIAGHtUgYGr7cTgX3vg",
              "uploads": "UUWposIAGHtUgYGr7cTgX3vg"}
PROFUNDIDADE = 4  # quantas pastas abaixo da escolhida o Short 01 pode estar
PULAR = {"motor", "ferramentas", "_montagem", "_quadros", "node_modules", ".git", "__pycache__"}
MANIFESTO, RELATORIO = "migracao.json", "migracao-relatorio.md"
DO_SHORT = ("projeto.json", "roteiro.md", "legendas.srt")
PASTAS_DO_SHORT = ("musica", "audio")
DO_CANAL = ("PAUTAS.md", "CREDITOS.md")
AUDIO = (".mp3", ".wav", ".m4a", ".ogg")


class OrigemErrada(Exception):
    """A pasta escolhida não tem o Roma em Mapas, ou o projeto do Short 01 não serve para o motor."""

    def __init__(self, mensagem: str = (f'Não achei a pasta "{SHORT}" (com o projeto.json dentro) na pasta escolhida nem '
                                        'nas de dentro dela. Escolha a pasta "Videos Dark Tavares".')):
        super().__init__(mensagem)


class NaoEDoPerfil(Exception):
    def __init__(self):
        super().__init__("O Roma em Mapas vai só para o perfil do Wedson (decisão de 07/11). Os outros perfis começam vazios.")


class CanalFeitoAMao(Exception):
    def __init__(self, pasta: str):
        super().__init__(f"Já existe um canal Roma em Mapas neste perfil, criado à mão ({pasta}). Para não misturar com ele, "
                         "a migração não foi feita. Peça ajuda ao Claude para juntar os dois.")


class JaTrazido(Exception):
    def __init__(self, manifesto: dict, pasta: Path):
        quando = datetime.fromisoformat(manifesto["trazido_em"])
        super().__init__(f"O Roma em Mapas já foi trazido em {quando:%d/%m às %H:%M}. O relatório está em {pasta / RELATORIO}.")


class FalhaNaCopia(Exception):
    """Um arquivo não pôde ser lido ou saiu diferente; nada fica pela metade."""


def e_do_dono(perfil) -> bool:
    return perfil["nome"].strip().casefold().startswith(DONO)


@dataclass
class Origem:
    raiz: Path   # a pasta que você escolheu (nada nela muda)
    canal: Path  # a pasta do canal: a mais perto do Short que tem o PAUTAS.md
    short: Path  # a pasta do Short 01


def _pastas_do_short(pasta: Path, nivel: int):
    if nivel > PROFUNDIDADE:
        return
    try:
        filhas = sorted(p for p in pasta.iterdir() if p.is_dir() and p.name not in PULAR)
    except OSError:
        return
    for filha in filhas:
        if filha.name.casefold().startswith("short 01") and (filha / "projeto.json").is_file():
            yield filha
        yield from _pastas_do_short(filha, nivel + 1)


def achar_origem(escolhida: Path) -> Origem:
    """O Short 01 em qualquer organização de pastas: "Canal 2 - Roma em Mapas\\Short 01 - Piratas" ou
    "Nicho 2 - Roma em Mapas (Shorts)\\Vídeos\\Short 01 - Piratas", até quatro níveis abaixo da pasta escolhida."""
    if escolhida.name.casefold().startswith("short 01") and (escolhida / "projeto.json").is_file():
        candidatos = [escolhida]
    else:
        candidatos = list(_pastas_do_short(escolhida, 1))
    if not candidatos:
        raise OrigemErrada()
    short = next((c for c in candidatos if c.name == SHORT), candidatos[0])
    canal = next((p for p in short.parents if (p / "PAUTAS.md").is_file() and (p == escolhida or escolhida in p.parents)), None)
    if canal is None:
        canal = short.parent.parent if short.parent.name.casefold() in ("vídeos", "videos") else short.parent
    raiz = escolhida if escolhida != short else short.parent
    return Origem(raiz=raiz, canal=canal, short=short)


def ja_trazido(con, perfil_id: int) -> tuple[dict, Path] | None:
    """O manifesto na pasta do canal mostra que já veio (o banco pode ser novo; a pasta é que manda)."""
    for linha in con.execute("SELECT c.pasta FROM canal c JOIN nicho n ON n.id = c.nicho_id WHERE n.perfil_id = ?", (perfil_id,)):
        arq = Path(linha["pasta"]) / MANIFESTO
        if arq.is_file():
            return json.loads(arq.read_text(encoding="utf-8")), arq.parent
    return None


def _hash(arquivo: Path) -> str:
    h = hashlib.sha256()
    with open(arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


class Copia:
    """Copia (só lendo a origem) e confere cada arquivo pelo hash."""

    def __init__(self, raiz: Path, destino: Path):
        self.raiz, self.destino = raiz, destino  # caminhos do relatório: a partir da pasta escolhida e do canal
        self.linhas: list[tuple[str, str, int, str]] = []

    def arquivo(self, de: Path, para: Path) -> None:
        try:
            para.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(de, para)
            antes, depois = _hash(de), _hash(para)
        except OSError as e:
            raise FalhaNaCopia(f"Não consegui copiar {de.name}: o arquivo está aberto em outro programa ou sem permissão. "
                               "Nada ficou pela metade. Feche o que estiver usando o arquivo e tente de novo.") from e
        if antes != depois:
            raise FalhaNaCopia(f"A cópia de {de.name} saiu diferente da origem. Nada ficou pela metade; tente de novo.")
        self.linhas.append((de.relative_to(self.raiz.parent).as_posix(), para.relative_to(self.destino).as_posix(),
                            de.stat().st_size, antes))

    def pasta(self, de: Path, para: Path) -> None:
        for arq in sorted(p for p in de.rglob("*") if p.is_file()):
            self.arquivo(arq, para / arq.relative_to(de))


def _nome_do_mp4(projeto: dict) -> str:
    """O nome que o projeto dá ao vídeo, se for só um nome de arquivo .mp4; senão, o do Short 01."""
    nome = str(projeto.get("arquivo_saida") or "")
    return nome if nome.endswith(".mp4") and Path(nome).name == nome and ".." not in nome else MP4


def _video_publicado(origem: Origem, nome: str) -> Path | None:
    """O MP4 sai na pasta do Short; se você o moveu, procura na pasta do canal e na escolhida. Sempre pelo nome."""
    for pasta in (origem.short, origem.canal, origem.raiz):
        if (pasta / nome).is_file():
            return pasta / nome
    return None


def ler_descricao(texto: str) -> pacote.Pacote:
    """descricao.txt no formato TÍTULO / DESCRIÇÃO / TAGS / AO PUBLICAR."""
    partes = re.split(r"^(TÍTULO|DESCRIÇÃO|TAGS|AO PUBLICAR)\s*$", texto, flags=re.MULTILINE)
    secoes = {partes[i]: partes[i + 1].strip() for i in range(1, len(partes) - 1, 2)}
    return pacote.Pacote(titulo=secoes.get("TÍTULO", ""), descricao=secoes.get("DESCRIÇÃO", ""),
                         tags=[t.strip() for t in secoes.get("TAGS", "").split(",")])


def ler_pautas(texto: str) -> list[dict]:
    """PAUTAS.md: a tabela dá número, título e original; a seção "## NN — tema" dá os fatos. A 01 já é o Short 01."""
    pautas = {}
    for m in re.finditer(r"^\|\s*(\d{2})\s*\|([^|]+)\|([^|]+)\|([^|]+)\|\s*$", texto, flags=re.MULTILINE):
        numero = int(m.group(1))
        if numero >= 2:
            pautas[numero] = {"numero": numero, "titulo": m.group(2).strip(), "original": m.group(3).strip(),
                              "views_do_original": m.group(4).strip(), "tema": "", "notas": "", "aprovada": True}
    for m in re.finditer(r"^## (\d{2}) — ([^\n]+)\n(.*?)(?=^## |\Z)", texto, flags=re.MULTILINE | re.DOTALL):
        if int(m.group(1)) in pautas:
            pautas[int(m.group(1))].update(tema=m.group(2).strip(), notas=m.group(3).strip())
    return [pautas[n] for n in sorted(pautas)]


def _nicho(con, perfil, criadas: list[Path]) -> tuple[int, Path]:
    """O nicho é só um nome: se já existe, serve."""
    linha = con.execute("SELECT * FROM nicho WHERE perfil_id = ? AND nome = ? COLLATE NOCASE", (perfil["id"], NICHO)).fetchone()
    if linha:
        return linha["id"], Path(linha["pasta"])
    nicho_id, pasta = estudio.novo_nicho(con, perfil["id"], Path(perfil["pasta_estudio"]), NICHO, DESCRICAO_DO_NICHO)
    criadas.append(pasta)
    return nicho_id, pasta


def _canal_feito_a_mao(con, perfil) -> dict | None:
    linha = con.execute("SELECT c.* FROM canal c JOIN nicho n ON n.id = c.nicho_id WHERE n.perfil_id = ? AND c.nome = ? "
                        "COLLATE NOCASE", (perfil["id"], CANAL["nome"])).fetchone()
    return dict(linha) if linha else None


def _canal(con, perfil, criadas: list[Path], avisos: list[str]) -> tuple[int, Path]:
    """O canal leva o estilo, o formato, o modelo e a voz combinados. Um "Roma em Mapas" que você já criou serve se
    estiver vazio (ganha essa configuração); com vídeos, não é misturado."""
    feito = _canal_feito_a_mao(con, perfil)
    if feito:
        if con.execute("SELECT 1 FROM video WHERE canal_id = ?", (feito["id"],)).fetchone():
            raise CanalFeitoAMao(feito["pasta"])
        voz = CANAL["voz"]
        con.execute("UPDATE canal SET canal_modelo = ?, formato = ?, estilo = ?, voz_id = ?, voz_nome = ?, voz_idioma = ? WHERE id = ?",
                    (CANAL["canal_modelo"], CANAL["formato"], CANAL["estilo"], voz["id"], voz["nome"], voz["idioma"], feito["id"]))
        avisos.append("O canal Roma em Mapas que você criou estava vazio: ele recebeu o Short 01 e ficou com o estilo mapa "
                      "ilustrado, formato Vertical, voz IA e canal modelo Map Extra.")
        return feito["id"], Path(feito["pasta"])
    nicho_id, nicho_pasta = _nicho(con, perfil, criadas)
    canal_id, _numero, pasta = estudio.novo_canal(con, nicho_id, nicho_pasta, CANAL)
    criadas.append(pasta)
    return canal_id, pasta


def trazer(con, etapas, perfil, escolhida: Path) -> dict:
    """Tudo ou nada: se algo falhar, as pastas criadas aqui saem (o banco é desfeito por quem chama) e dá para tentar de novo."""
    if not e_do_dono(perfil):
        raise NaoEDoPerfil()
    origem = achar_origem(escolhida)
    if (feito := ja_trazido(con, perfil["id"])):
        raise JaTrazido(*feito)
    criadas: list[Path] = []
    try:
        return _trazer(con, etapas, perfil, origem, criadas)
    except BaseException:
        for pasta in reversed(criadas):  # só o que esta migração criou, e só dentro do estúdio
            if pasta.is_dir() and estudio.dentro_de(pasta, [Path(perfil["pasta_estudio"])]):
                shutil.rmtree(pasta, ignore_errors=True)
        raise


def _trazer(con, etapas, perfil, origem: Origem, criadas: list[Path]) -> dict:
    short, avisos = origem.short, []
    canal_id, pasta_canal = _canal(con, perfil, criadas, avisos)
    con.execute("UPDATE canal SET youtube_link = COALESCE(youtube_link, ?), youtube_canal_id = COALESCE(youtube_canal_id, ?),"
                " youtube_uploads = COALESCE(youtube_uploads, ?) WHERE id = ?",
                (NO_YOUTUBE["link"], NO_YOUTUBE["id"], NO_YOUTUBE["uploads"], canal_id))
    video_id, _numero, pasta = estudio.novo_video(con, canal_id, pasta_canal, TITULO, nome_da_pasta=PASTA_DO_VIDEO)
    criadas.append(pasta)  # no canal aproveitado, a pasta do vídeo é a única criada aqui
    etapas.criar_do_video(con, video_id)
    copia = Copia(origem.raiz, pasta_canal)

    # o vídeo: projeto, roteiro, legendas, música, narração e o MP4 publicado
    for nome in DO_SHORT:
        if (short / nome).is_file():
            copia.arquivo(short / nome, pasta / nome)
    for nome in PASTAS_DO_SHORT:
        if (short / nome).is_dir():
            copia.pasta(short / nome, pasta / nome)
    original = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    nome_do_mp4 = _nome_do_mp4(original)
    try:  # confere que o motor do painel desenha este projeto; a voz é a do projeto publicado, com os mesmos parâmetros
        projeto = validar_e_completar(pasta / "projeto.json", original.get("voz") or CANAL["voz"], nome_do_mp4)
    except ProjetoInvalido as e:
        raise OrigemErrada(f"O projeto.json do Short 01 não serve para o motor do painel: {e}") from e
    if (mp4 := _video_publicado(origem, nome_do_mp4)) is not None:
        copia.arquivo(mp4, pasta / nome_do_mp4)
    conferencia.registrar_audio(pasta, projeto)  # a narração é deste projeto e desta voz: não é refeita num ajuste

    # a descrição publicada é a revisada no painel; a da origem fica ao lado, se for outra
    revisada = (REFERENCIA / SHORT / "descricao.txt").read_text(encoding="utf-8")
    if (short / "descricao.txt").is_file() and (short / "descricao.txt").read_text(encoding="utf-8") != revisada:
        copia.arquivo(short / "descricao.txt", pasta / "descricao-origem.txt")
    (pasta / "descricao.txt").write_text(revisada, encoding="utf-8")
    publicado = ler_descricao(revisada)
    (pasta / pacote.ARQUIVO).write_text(json.dumps(publicado.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(REFERENCIA / SHORT / "metricas.json", pasta / "metricas.json")

    # o canal: pautas, créditos, resultados e a música (para o Short 02 já sair com ela)
    for nome in DO_CANAL:
        if (origem.canal / nome).is_file():
            copia.arquivo(origem.canal / nome, pasta_canal / nome)
        elif (REFERENCIA / nome).is_file():
            shutil.copy2(REFERENCIA / nome, pasta_canal / nome)
    shutil.copy2(REFERENCIA / "RESULTADOS.md", pasta_canal / "RESULTADOS.md")
    musica_do_canal = pasta_canal / "musica"
    if not any(p.suffix.lower() in AUDIO for p in musica_do_canal.glob("*")):
        for faixa in sorted(p for p in (short / "musica").glob("*") if p.suffix.lower() in AUDIO):
            copia.arquivo(faixa, musica_do_canal / faixa.name)
    pautas = ler_pautas((pasta_canal / "PAUTAS.md").read_text(encoding="utf-8"))
    (pasta_canal / "pautas.json").write_text(json.dumps(pautas, ensure_ascii=False, indent=2), encoding="utf-8")

    # o Short 01 já foi feito, aprovado e publicado: etapas 6 a 11 concluídas; a 12 (métricas e decisão) fica pronta
    etapas.dar_por_feitas(con, video_id, ate=11)

    _contexto(pasta_canal, pasta, origem.canal, pautas, publicado)
    agora = datetime.now()
    _relatorio(pasta_canal, origem.raiz, copia, agora)
    (pasta_canal / MANIFESTO).write_text(json.dumps({
        "origem": str(origem.short), "trazido_em": agora.isoformat(timespec="seconds"), "video": pasta.name,
        "arquivos": len(copia.linhas)}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"canal_id": canal_id, "video_id": video_id, "arquivos": len(copia.linhas), "pasta": str(pasta_canal),
            "relatorio": str(pasta_canal / RELATORIO), "aviso": " ".join(avisos) or None}


def _contexto(pasta_canal: Path, pasta_video: Path, origem: Path, pautas: list[dict], publicado: pacote.Pacote) -> None:
    resultados = (REFERENCIA / "RESULTADOS.md").read_text(encoding="utf-8")
    resultados = resultados[resultados.index("\n## "):]            # sem o título e a nota sobre o próprio arquivo
    resultados = re.sub(r"^### Pendente no painel\n.*?(?=^#{1,3} |\Z)", "", resultados, flags=re.MULTILINE | re.DOTALL)
    resultados = re.sub(r"^(#{2,3}) ", r"#\1 ", resultados, flags=re.MULTILINE)  # um nível abaixo da seção
    contexto.acrescentar_secao(pasta_canal, "Resultados e aprendizados", resultados)
    contexto.acrescentar_secao(pasta_canal, "Pautas aprovadas", "\n".join(
        f"- {p['numero']:02d}: {p['titulo']} (original: {p['original']}, {p['views_do_original']})" for p in pautas)
        + "\n\nOs fatos de cada pauta, e o que ainda falta conferir antes de gravar, estão em PAUTAS.md e pautas.json.")
    contexto.anexar(pasta_canal, f"Canal trazido pelo painel da pasta {origem}. O Short 01, já publicado, é o vídeo 01; "
                                 "as pautas 02 a 06 estão aprovadas.")
    contexto.acrescentar_secao(pasta_video, "Estado", (
        f"Renderizado fora do painel e publicado em 07/11/2026 com o título \"{publicado.titulo}\". "
        "O pacote publicado está em pacote.json (vindo do descricao.txt revisado pelo humanizer). "
        "As métricas do primeiro dia estão em metricas.json; a próxima etapa é a 12, Métricas e decisão."))
    contexto.anexar(pasta_video, "Short 01 trazido pelo painel.")


def _relatorio(pasta_canal: Path, origem: Path, copia: Copia, quando: datetime) -> None:
    linhas = ["# Relatório: Roma em Mapas trazido para o painel", "",
              f"- Quando: {quando:%d/%m/%Y %H:%M}", f"- Origem (só lida, nada mudou lá): {origem}",
              f"- Arquivos copiados e conferidos por hash: {len(copia.linhas)}", "",
              "| Origem | Destino | Tamanho | SHA-256 | Conferido |", "| --- | --- | --- | --- | --- |"]
    linhas += [f"| {de} | {para} | {tamanho} | {h} | ok |" for de, para, tamanho, h in copia.linhas]
    linhas += ["", "Não vieram: o motor antigo e as ferramentas (o painel tem o próprio motor), os .bat, os temporários "
               "(_montagem, _quadros) e nada da Bíblia.",
               "Vieram do painel, e não da origem: a descrição revisada (descricao.txt), os resultados (RESULTADOS.md) "
               "e as métricas do primeiro dia (metricas.json)."]
    (pasta_canal / RELATORIO).write_text("\n".join(linhas) + "\n", encoding="utf-8")
