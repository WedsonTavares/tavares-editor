"""O banco de assets do perfil (tarefa 25, decisão Q42: "com opção de reaproveitamento futuro").

Fica na pasta do estúdio do perfil, em "Banco de assets/": os arquivos por tipo e o índice (indice.json), compartilhado
entre os canais do perfil. Entra o que um vídeo usou e pode servir a outro:
- as imagens do documentário, com a licença que o Wikimedia informa (o motor guarda em creditos.json) e o tipo de
  imagem (pintura, gravura ou foto) num campo próprio: é ele, e não uma etiqueta, que a trava do tipo único usa;
- as fotos e as músicas do meu material (licença própria: são suas) e a música do canal usada no vídeo.

O mesmo arquivo (pelo conteúdo) entra uma vez só e fica ligado a cada vídeo que o usou. As etiquetas começam pelo que o
painel sabe e o Claude do pacote completa (banco-etiquetas.json), só para os assets daquele vídeo. Você corrige pela tela.

O índice nunca é regravado a partir de uma leitura que falhou: se ele estiver ilegível, nada é gravado e o aviso sobe.
"""
import hashlib
import json
import os
import re
import shutil
import threading
import time
import unicodedata
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from servidor import material, projeto_documentario, roteiro_de_edicao

PASTA = "Banco de assets"
INDICE = "indice.json"
ETIQUETAS_DO_CLAUDE = "banco-etiquetas.json"  # o Claude do pacote escreve na pasta do vídeo: {id: [etiquetas]}
TIPOS = ("imagem", "foto", "musica")
_TRAVA = threading.Lock()  # as linhas da fila deste painel gravam o índice uma de cada vez


class IndiceIlegivel(Exception):
    pass


def pasta(pasta_estudio: Path) -> Path:
    return Path(pasta_estudio) / PASTA


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _ler_indice(pasta_estudio: Path) -> list[dict]:
    """O índice; vazio só se ele ainda não existe. Ilegível: IndiceIlegivel (quem grava não pode partir do vazio)."""
    arq = pasta(pasta_estudio) / INDICE
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as e:
        raise IndiceIlegivel(f"O índice do banco de assets ({arq}) não abriu: {e}. Nada foi gravado nele.") from e
    if not isinstance(dados, list):
        raise IndiceIlegivel(f"O índice do banco de assets ({arq}) não é uma lista. Nada foi gravado nele.")
    return dados


def ler(pasta_estudio: Path, estrito: bool = False) -> list[dict]:
    """Para mostrar e buscar. Ilegível: vazio, para as etapas seguirem (a gravação é que nunca parte daí); `estrito`
    levanta IndiceIlegivel, para a tela avisar."""
    try:
        return _ler_indice(pasta_estudio)
    except IndiceIlegivel:
        if estrito:
            raise
        return []


@contextmanager
def _gravando(pasta_estudio: Path):
    """Uma gravação de cada vez, também entre dois painéis abertos (um arquivo de trava na pasta do banco)."""
    base = pasta(pasta_estudio)
    base.mkdir(parents=True, exist_ok=True)
    trava = base / "indice.trava"
    with _TRAVA:
        for _ in range(100):
            try:
                os.close(os.open(trava, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except FileExistsError:
                try:
                    if time.time() - trava.stat().st_mtime > 60:  # sobrou de um painel fechado à força
                        trava.unlink(missing_ok=True)
                except OSError:
                    pass
                time.sleep(0.05)
        else:
            raise IndiceIlegivel("O índice do banco de assets está ocupado por outro painel. Tente de novo.")
        try:
            itens = _ler_indice(pasta_estudio)
            yield itens
            _gravar(pasta_estudio, itens)
        finally:
            trava.unlink(missing_ok=True)


def _gravar(pasta_estudio: Path, itens: list[dict]) -> None:
    arq = pasta(pasta_estudio) / INDICE
    temp = arq.with_name(f".{uuid.uuid4().hex[:8]}.tmp")
    temp.write_text(json.dumps(itens, ensure_ascii=False, indent=2), encoding="utf-8")
    for tentativa in range(5):
        try:
            os.replace(temp, arq)  # quem lê no meio nunca pega o índice pela metade
            return
        except PermissionError:  # no Windows, com o índice aberto por outro programa: tenta de novo
            if tentativa == 4:
                temp.unlink(missing_ok=True)
                raise
            time.sleep(0.1)


def _etiquetas_do_nome(nome: str) -> list[str]:
    return [p for p in re.split(r"[^a-z0-9]+", _sem_acento(Path(nome).stem)) if len(p) > 2]


def _limpas(etiquetas) -> set[str]:
    return {str(e).strip().lower() for e in etiquetas if str(e).strip()}


def registrar(pasta_estudio: Path, arquivo: Path, tipo: str, nome: str, origem: str, credito: dict, video: dict,
              etiquetas=(), tipo_imagem: str | None = None) -> dict:
    """Guarda o arquivo no banco (uma vez só, pelo conteúdo) e liga ao vídeo. `credito`: licenca, autor e pagina."""
    ident = hashlib.sha1(arquivo.read_bytes()).hexdigest()[:12]
    ligacao = {"id": video["id"], "numero": video["numero"], "titulo": video["titulo"], "canal": video.get("canal_nome", "")}
    with _gravando(pasta_estudio) as itens:
        item = next((i for i in itens if i["id"] == ident), None)
        if item is None:
            destino = pasta(pasta_estudio) / tipo / f"{ident}{arquivo.suffix.lower()}"
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(arquivo, destino)
            item = {"id": ident, "tipo": tipo, "nome": nome, "apelidos": [], "arquivo": destino.relative_to(pasta(pasta_estudio)).as_posix(),
                    "origem": origem, "licenca": credito.get("licenca", ""), "autor": credito.get("autor", ""),
                    "pagina": credito.get("pagina", ""), "tipo_imagem": tipo_imagem, "etiquetas": [], "videos": [],
                    "adicionado_em": datetime.now().isoformat(timespec="minutes")}
            itens.append(item)
        elif nome != item["nome"] and nome not in item.setdefault("apelidos", []):
            item["apelidos"].append(nome)  # o mesmo arquivo com outro nome no Wikimedia: os dois nomes acham
        item["etiquetas"] = sorted(_limpas([*item["etiquetas"], *etiquetas, *_etiquetas_do_nome(nome)]))
        if all(v["id"] != video["id"] for v in item["videos"]):
            item["videos"].append(ligacao)
    return item


def etiquetar(pasta_estudio: Path, novas: dict, permitidos: set[str] | None = None, trocar: bool = False) -> None:
    """Etiquetas por id. `permitidos`: só estes ids (o Claude do pacote etiqueta só os assets do vídeo dele).
    `trocar`: substitui em vez de somar (a correção pela tela)."""
    with _gravando(pasta_estudio) as itens:
        for item in itens:
            dadas = novas.get(item["id"]) if isinstance(novas, dict) else None
            if isinstance(dadas, list) and (permitidos is None or item["id"] in permitidos):
                item["etiquetas"] = sorted(_limpas(dadas) if trocar else _limpas([*item["etiquetas"], *dadas]))


def buscar(pasta_estudio: Path, busca: str = "", tipo: str | None = None, estrito: bool = False) -> list[dict]:
    """Os itens com o termo no nome, nos apelidos, nas etiquetas, na origem, na licença ou no canal que usou (sem acento,
    sem diferença de maiúscula). Os mais novos primeiro."""
    termos = _sem_acento(busca).split()
    achados = []
    for item in ler(pasta_estudio, estrito):
        if tipo and item["tipo"] != tipo:
            continue
        onde = _sem_acento(" ".join([item["nome"], *item.get("apelidos", []), item["origem"], item["licenca"],
                                     item.get("tipo_imagem") or "", *item["etiquetas"], *(v.get("canal", "") for v in item["videos"])]))
        if all(t in onde for t in termos):
            achados.append(item)
    return sorted(achados, key=lambda i: i.get("adicionado_em", ""), reverse=True)


def arquivo(pasta_estudio: Path, item: dict) -> Path:
    return pasta(pasta_estudio) / item["arquivo"]


def para_o_pedido(itens: list[dict], limite: int | None = 40) -> str:
    """Uma linha por item, com o id, para o Claude escolher (ou etiquetar). Com mais itens que o limite, diz quantos."""
    mostrados = itens if limite is None else itens[:limite]
    linhas = [f"- {i['id']}: {i['nome']} ({i['tipo']}; {i['licenca']}; etiquetas: {', '.join(i['etiquetas'][:8]) or 'nenhuma'})"
              for i in mostrados]
    if len(mostrados) < len(itens):
        linhas.append(f"(mostrando os {len(mostrados)} mais novos de {len(itens)})")
    return "\n".join(linhas)


# ------------------------------------------------------------------ o que cada vídeo usou e o que volta do banco

def imagens_do_banco_do_tipo(pasta_estudio: Path, tipo_imagem: str) -> list[dict]:
    """As imagens do banco que servem à trava do tipo único do canal (pelo campo, nunca pela etiqueta)."""
    return [i for i in buscar(pasta_estudio, tipo="imagem") if i.get("tipo_imagem") == tipo_imagem]


def trazer_para_o_documentario(pasta_video: Path, pasta_estudio: Path, tipo_imagem: str) -> list[str]:
    """As imagens do projeto que já estão no banco (do mesmo tipo) vão para imagens/, com o crédito em creditos.json: o
    motor não baixa de novo, e o crédito sai na descrição do vídeo. Arquivo que sumiu do banco é baixado como sempre."""
    projeto = json.loads((pasta_video / "projeto.json").read_text(encoding="utf-8"))
    creditos_arq = pasta_video / "creditos.json"
    try:
        creditos = json.loads(creditos_arq.read_text(encoding="utf-8")) if creditos_arq.exists() else {}
    except ValueError:
        creditos = {}
    por_nome = {}
    for item in imagens_do_banco_do_tipo(pasta_estudio, tipo_imagem):
        for nome in (item["nome"], *item.get("apelidos", [])):
            por_nome.setdefault(nome, item)
    trazidas = []
    for nome in projeto_documentario.imagens_do_projeto(projeto):
        item = por_nome.get(nome)
        if not item or nome in creditos or not arquivo(pasta_estudio, item).is_file():
            continue
        (pasta_video / "imagens").mkdir(exist_ok=True)
        shutil.copy2(arquivo(pasta_estudio, item), pasta_video / "imagens" / projeto_documentario.arquivo_da_imagem(nome))
        creditos[nome] = {"autor": item["autor"], "licenca": item["licenca"], "pagina": item["pagina"]}
        trazidas.append(nome)
    if trazidas:
        creditos_arq.write_text(json.dumps(creditos, ensure_ascii=False, indent=2), encoding="utf-8")
    return trazidas


def registrar_o_que_o_video_usou(pasta_estudio: Path, video: dict) -> list[str]:
    """Depois da montagem (e do ajuste aprovado): as imagens do documentário, as fotos e músicas do meu material e a
    música do canal que foi para o vídeo. O mapa usa os ícones do próprio painel: eles não entram."""
    pasta_video = Path(video["pasta"])
    guardados = []
    projeto = json.loads((pasta_video / "projeto.json").read_text(encoding="utf-8")) if (pasta_video / "projeto.json").exists() else {}
    if "secoes" in projeto:
        try:
            creditos = json.loads((pasta_video / "creditos.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            creditos = {}
        onde: dict[str, set[str]] = {}
        for secao in projeto["secoes"]:
            for nome in secao.get("imagens", []):
                onde.setdefault(nome, set()).add(secao.get("titulo", ""))
        if (capa := projeto.get("capa", {}).get("imagem")):
            onde.setdefault(capa, set()).add("capa")
        tipos = projeto.get("tipos_das_imagens", {})
        for nome, secoes in onde.items():
            arq = pasta_video / "imagens" / projeto_documentario.arquivo_da_imagem(nome)
            if arq.exists() and nome in creditos:
                registrar(pasta_estudio, arq, "imagem", nome, "Wikimedia Commons", creditos[nome], video, secoes,
                          tipos.get(nome) or video.get("tipo_imagem"))
                guardados.append(nome)
    elif video.get("jeito") == "material" and (pasta_video / roteiro_de_edicao.ARQUIVO).exists():
        roteiro = roteiro_de_edicao.validar(pasta_video)
        usados = {t.arquivo: t.motivo for t in roteiro.trechos} | {a.arquivo: t.motivo for t in roteiro.trechos for a in t.apoio}
        if roteiro.musica:
            usados[roteiro.musica.arquivo] = "música"
        base, quem = material.pasta_do_material(pasta_video), video["perfil_nome"]
        for relativo, motivo in usados.items():
            tipo = {"fotos": "foto", "musicas": "musica"}.get(Path(relativo).parts[0])
            if tipo and (base / relativo).is_file():  # a gravação e a fala são do vídeo: não vão para o banco
                registrar(pasta_estudio, base / relativo, tipo, Path(relativo).name, f"material de {quem}",
                          {"licenca": f"própria (material de {quem})"}, video, [motivo] if motivo and len(motivo) < 40 else [])
                guardados.append(Path(relativo).name)
    musicas = pasta_video / "musica"  # a música do canal que o mapa e o documentário usaram
    if musicas.is_dir():
        for arq in sorted(p for p in musicas.iterdir() if p.suffix.lower() in material.EXTENSOES["musicas"]):
            registrar(pasta_estudio, arq, "musica", arq.name, f"música do canal {video.get('canal_nome', '')}".strip(),
                      {"licenca": "a conferir (veio da pasta de música do canal)"}, video, ["música do canal"])
            guardados.append(arq.name)
    return guardados
