"""A skill do canal (decisão Q36): as regras que todo vídeo do canal segue, com versões.

Fica em <canal>/skill: SKILL.md (a versão em uso), versoes/vNN.md (as anteriores) e historico.json (o que mudou em cada
versão e por qual vídeo). A etapa 4 (tarefa 13) escreve a primeira a partir do canal modelo. Quando você marca um vídeo
como validado na etapa 12, o Claude escreve uma proposta (skill-proposta.md, na pasta do vídeo), e ela só entra aqui
com a sua aprovação.
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

PASTA, ARQUIVO, HISTORICO, PROPOSTA = "skill", "SKILL.md", "historico.json", "skill-proposta.md"
RASCUNHO = "rascunho.md"   # o que a etapa 4 escreve antes de o painel pôr em uso
DIAS_PARA_REVISAR = 30     # decisão Q36: regra com mais de 30 dias sem vídeo validado vai para revisão


def historico(canal: Path) -> list[dict]:
    try:
        return json.loads((canal / PASTA / HISTORICO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def atual(canal: Path) -> tuple[int, str] | None:
    """(versão, texto) da skill em uso, ou None se o canal ainda não tem."""
    arq = canal / PASTA / ARQUIVO
    if not arq.is_file():
        return None
    feitas = historico(canal)
    return (feitas[-1]["versao"] if feitas else 1), arq.read_text(encoding="utf-8")


def separar(proposta: str) -> tuple[str, str]:
    """A seção "## O que muda" vai para o histórico; o resto é a skill."""
    m = re.search(r"^## O que muda\s*\n(.*?)(?=^## |\Z)", proposta, flags=re.MULTILINE | re.DOTALL)
    if not m:
        return "", proposta.strip()
    return m.group(1).strip(), (proposta[:m.start()] + proposta[m.end():]).strip()


def instalar(canal: Path, nome_do_canal: str, texto: str, origem: str) -> int:
    """Põe em uso a skill que a etapa 4 escreveu (a primeira, ou uma nova ao rodar a etapa de novo). Devolve a versão."""
    mudancas, corpo = separar(texto)
    return _gravar(canal, nome_do_canal, corpo, mudancas, origem)


def revisar(canal: Path, validacoes: list[datetime]) -> tuple[bool, int] | None:
    """(precisa de revisão, dias desde a versão em uso ou a última validação, o que for mais novo). None: sem skill."""
    if not atual(canal):
        return None
    feitas = historico(canal)
    datas = [datetime.fromisoformat(feitas[-1]["data"])] if feitas else []
    referencia = max(datas + validacoes, default=None)
    if referencia is None:
        return False, 0
    dias = (datetime.now() - referencia).days
    return dias > DIAS_PARA_REVISAR, dias


def aplicar(canal: Path, nome_do_canal: str, pasta_do_video: Path, rotulo_do_video: str) -> int:
    """Põe a proposta aprovada em uso e guarda a anterior. Devolve a versão nova."""
    mudancas, corpo = separar((pasta_do_video / PROPOSTA).read_text(encoding="utf-8"))
    versao = _gravar(canal, nome_do_canal, corpo, mudancas, f"vídeo {rotulo_do_video}")
    (pasta_do_video / PROPOSTA).rename(pasta_do_video / f"skill-proposta-aprovada-v{versao:02d}.md")
    return versao


def _gravar(canal: Path, nome_do_canal: str, corpo: str, mudancas: str, origem: str) -> int:
    pasta = canal / PASTA
    (pasta / "versoes").mkdir(parents=True, exist_ok=True)
    anterior = atual(canal)
    versao = (anterior[0] if anterior else 0) + 1
    if anterior:
        shutil.copy2(pasta / ARQUIVO, pasta / "versoes" / f"v{anterior[0]:02d}.md")
    hoje = datetime.now()
    (pasta / ARQUIVO).write_text(f"# Skill do canal {nome_do_canal}\n\nVersão {versao}, de {hoje:%d/%m/%Y}, a partir do "
                                 f"{origem}.\n\n{corpo}\n", encoding="utf-8")
    (pasta / HISTORICO).write_text(json.dumps(historico(canal) + [{
        "versao": versao, "data": hoje.isoformat(timespec="minutes"), "video": origem, "mudancas": mudancas}],
        ensure_ascii=False, indent=2), encoding="utf-8")
    return versao


def descartar(pasta_do_video: Path) -> None:
    proposta = pasta_do_video / PROPOSTA
    if proposta.is_file():
        destino = pasta_do_video / "versoes"
        destino.mkdir(exist_ok=True)
        base, n = f"skill-proposta-descartada-{datetime.now():%Y%m%d-%H%M%S}", 1
        while (destino / f"{base}{'' if n == 1 else f'-{n}'}.md").exists():  # duas no mesmo segundo não se apagam
            n += 1
        proposta.rename(destino / f"{base}{'' if n == 1 else f'-{n}'}.md")
