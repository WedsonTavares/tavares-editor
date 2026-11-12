"""12/11, pedido do Wedson ("otimizar com base em evidências"). A métrica que decide um Short é o "visto x deslizado" (a
porcentagem que ficou em vez de passar, no Studio), e desde 31/03/2025 a view do Short conta no primeiro quadro: para
comparar vídeos vale a view engajada. A aba Métricas guardava retenção e taxa de cliques (que no feed de Shorts quase não
existe). Agora guarda as duas, e o Placar mostra como cada vídeo abre e termina, para comparar com número."""
from pathlib import Path

from servidor import metricas
from tests.servidor.test_fila_e_roteiro import criar_video
from tests.servidor.test_metricas import c, google, perfil_com_chave  # noqa: F401 (fixtures)


def test_visto_x_deslizado_e_views_engajadas_sao_digitados(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    c.put(f"/api/videos/{video['id']}/publicacao", json={"visto": 64.0, "engajadas": 2327, "retencao": 70.2})
    ruim = c.put(f"/api/videos/{video['id']}/publicacao", json={"visto": 140})

    m = c.get(f"/api/videos/{video['id']}/metricas").json()
    assert (m["visto"], m["engajadas"], m["retencao"]) == (64.0, 2327, 70.2)
    assert m["do_studio"][-1]["visto"] == 64.0  # fica no histórico com a data
    assert ruim.status_code == 422
    linha = next(v for v in c.get(f"/api/canais/{canal['id']}/placar").json()["videos"] if v["id"] == video["id"])
    assert (linha["visto"], linha["engajadas"]) == (64.0, 2327)


def roteiro(pasta: Path, primeira: str, ultima: str) -> dict:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "roteiro.md").write_text(f"## Embalagem\n\nTítulo: X\nPalavra-chave: X\n\n## Roteiro\n\n{primeira}\n\nNo meio.\n\n"
                                      f"{ultima}\n", encoding="utf-8")
    return {"id": 1, "numero": 1, "titulo": "X", "pasta": str(pasta)}


def test_o_placar_diz_como_o_video_abre_e_termina(tmp_path):
    lago = roteiro(tmp_path / "lago", "Como Roma secou um lago para plantar?",
                   "Hoje, cenouras e batatas crescem onde aqueles navios de guerra lutaram.")
    karl = roteiro(tmp_path / "karl", "Karl Bushby levou 28 anos para voltar para casa a pé.",
                   "Darién ou Cáspio: qual você encarava? Conta aqui, deixa o like e se inscreve.")
    muro = roteiro(tmp_path / "muro", "Como Roma murou 117 quilômetros?", "E você, atravessaria esse muro?")

    assert [(metricas.linha_do_placar(v)["abertura"], metricas.linha_do_placar(v)["fim"]) for v in (lago, karl, muro)] == [
        ("pergunta", "fecho"), ("afirmação", "pede like"), ("pergunta", "pergunta")]
    sem_roteiro = {"id": 2, "numero": 2, "titulo": "Y", "pasta": str(tmp_path / "vazio")}
    assert metricas.linha_do_placar(sem_roteiro)["abertura"] is None  # o vídeo do meu material não tem roteiro.md
