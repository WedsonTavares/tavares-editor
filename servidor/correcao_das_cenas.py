"""Corrigir só as cenas escolhidas do quadro-chave (tarefa 122i).

Pedido do Wedson em 21/11: "se um ficou bugado, eu troco, refaço apenas ele"; "coloque regras aí ao refazer esse quadro
para não alterar as coisas [...] para não mudar o resultado lá, apenas corrigir erros".

Na aba Quadro-chave você escolhe as cenas (e, se quiser, diz o que está errado). O pedido fica em correcao-das-cenas.json
na pasta do vídeo, a etapa Quadro-chave roda no modo de correção: o Claude recebe só essas cenas, os problemas medidos
nelas e os quadros delas; depois, a trava refaz o projeto a partir do de antes, levando só as cenas escolhidas, sem o id,
a fala, o texto e a pausa (a narração já foi feita com eles). Fora delas, nada muda, mesmo que o Claude tenha mexido.
Sem a revisão da IA nas outras cenas: a revisão do motor mede de novo e desenha os quadros."""
import copy
import json
from pathlib import Path

ARQUIVO = "correcao-das-cenas.json"
TRAVADOS = ("id", "texto", "fala", "pausa_depois")  # a narração já foi feita com eles


def pedir(pasta: Path, cenas: list[str], comentario: str, problemas: list[dict]) -> None:
    (pasta / ARQUIVO).write_text(json.dumps({"cenas": cenas, "comentario": comentario, "problemas": problemas},
                                            ensure_ascii=False, indent=2), encoding="utf-8")


def ler(pasta: Path) -> dict | None:
    try:
        pedido = json.loads((pasta / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    cenas = [str(c) for c in pedido.get("cenas") or []] if isinstance(pedido, dict) else []
    if not cenas:
        return None
    return {"cenas": cenas, "comentario": str(pedido.get("comentario") or ""),
            "problemas": [p for p in pedido.get("problemas") or [] if isinstance(p, dict)]}


def descartar(pasta: Path) -> None:
    (pasta / ARQUIVO).unlink(missing_ok=True)


def travar(antes: dict, depois, cenas: list[str]) -> tuple[dict, list[str]]:
    """O projeto corrigido só com o que podia mudar: as cenas escolhidas, sem o que é da narração. Devolve o projeto e o
    que a trava desfez (para o log)."""
    novas = ({c.get("id"): c for c in depois.get("cenas") or [] if isinstance(c, dict)}
             if isinstance(depois, dict) else {})
    resultado = copy.deepcopy(antes)
    desfeito = []
    ids = [c.get("id") for c in antes.get("cenas", [])]
    for i, cena in enumerate(resultado["cenas"]):
        cid, nova = cena.get("id"), novas.get(cena.get("id"))
        if cid not in cenas:
            if nova is not None and nova != cena:
                desfeito.append(f"a cena {cid}, que não era para corrigir")
            continue
        if nova is None:
            desfeito.append(f"a cena {cid} sumiu do projeto")
            continue
        corrigida = copy.deepcopy(nova)
        for campo in TRAVADOS:
            if nova.get(campo) != cena.get(campo):
                desfeito.append(f'"{campo}" da {cid}')
            if campo in cena:
                corrigida[campo] = cena[campo]
            else:
                corrigida.pop(campo, None)
        resultado["cenas"][i] = corrigida
    if [c for c in novas if c not in ids]:
        desfeito.append("as cenas novas")
    if isinstance(depois, dict) and {k: v for k, v in depois.items() if k != "cenas"} != \
            {k: v for k, v in antes.items() if k != "cenas"}:
        desfeito.append("o cabeçalho do projeto")
    return resultado, desfeito
