"""Os quadros da revisão do desenho para a aba Quadro-chave (tarefa 122g; pedido do Wedson em 21/11: "eu quero que
apareça todos os quadros que vai aparecer no vídeo e os que tiver estranho, que ele recomendar ali que tá com erro, ele
marca qual que é").

O motor (`--revisao`) deixa em quadro-chave/revisao/ as folhas que a IA lê, cada quadro solto em quadros/ e o
relatorio.json com os problemas medidos. O problema de um instante ou de um trecho vale só para os quadros daquele tempo;
o da cena inteira (o "só texto"), para os quadros da cena (23/11, o vídeo 14 do Lupa no Mapa: um aviso de um instante
pintava de vermelho a cena toda, e o Wedson não quer quadro certo marcado). As perguntas que o motor deixa para a IA não
vêm para a tela. Os vídeos de antes da tarefa 122 só têm as folhas: elas vêm no lugar dos quadros, com a lista dos
problemas."""
import json
import re
from pathlib import Path

PASTA = Path("quadro-chave") / "revisao"
NOME_VALIDO = re.compile(r"^(quadros/)?[\w.\-]+\.(jpg|png)$")
FOLGA_S = 0.3  # s: o passo da medida do motor, para o trecho de um problema pegar o quadro do lado


def ler(pasta_do_video: Path) -> dict:
    """{"quadros": [{"nome", "cena", "segundo", "marcado", "problemas"}], "folhas": bool, "problemas": [...]}."""
    try:
        rel = json.loads((pasta_do_video / PASTA / "relatorio.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"quadros": [], "folhas": False, "problemas": []}
    problemas = [{"cena": str(p.get("cena") or ""), "de": float(p.get("de") or 0), "ate": float(p.get("ate") or 0),
                  "texto": str(p.get("texto") or "")} for p in rel.get("problemas") or [] if isinstance(p, dict)]
    soltos = [q for q in rel.get("quadros") or [] if isinstance(q, dict) and NOME_VALIDO.match(str(q.get("arquivo", "")))]
    if "quadros" not in rel:  # o vídeo de antes: só as folhas
        folhas = [f for f in rel.get("folhas") or [] if NOME_VALIDO.match(str(f))]
        return {"quadros": [{"nome": f, "cena": None, "segundo": None, "marcado": False, "problemas": []} for f in folhas],
                "folhas": True, "problemas": problemas}
    por_tempo = [bool(p.get("instante")) or float(p.get("ate") or 0) > float(p.get("de") or 0)
                 for p in rel.get("problemas") or [] if isinstance(p, dict)]
    quadros = []
    for q in soltos:
        cena, t = str(q.get("cena") or ""), float(q.get("t") or 0)
        deles = list(dict.fromkeys(  # o texto repetido sai uma vez
            p["texto"] for p, no_tempo in zip(problemas, por_tempo)
            if (p["de"] - FOLGA_S <= t <= p["ate"] + FOLGA_S if no_tempo else p["cena"] == cena)))
        quadros.append({"nome": q["arquivo"], "cena": cena, "segundo": t, "marcado": bool(q.get("marcado")) or bool(deles),
                        "problemas": deles})
    return {"quadros": quadros, "folhas": False, "problemas": problemas}


def arquivo(pasta_do_video: Path, nome: str) -> Path | None:
    """O arquivo de um quadro ou de uma folha da revisão, ou None (nome fora do padrão, fora da pasta ou que não existe)."""
    if not NOME_VALIDO.match(nome):
        return None
    base = (pasta_do_video / PASTA).resolve()
    arq = (base / nome).resolve()
    return arq if arq.is_file() and base in arq.parents else None
