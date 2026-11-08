"""Fila e etapas sob pressão: cliques repetidos, pausa no meio, fechar o painel e várias etapas ao mesmo tempo."""
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


def test_dois_cliques_em_rodar_viram_um_item_so(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    url = f"/api/etapas/{etapa(c, video, 6)['id']}/rodar"

    with ThreadPoolExecutor(8) as ex:
        codigos = sorted(ex.map(lambda _: c.post(url).status_code, range(8)))

    assert codigos == [200] + [409] * 7
    assert len(c.get("/api/fila").json()["itens"]) == 1


def test_pausar_segura_o_proximo_item(tmp_path):
    claude = ClaudeFalso(cenarios=["lento", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        v1, v2 = criar_video(c, canal, "Um"), criar_video(c, canal, "Dois")
        rodar_roteiro(c, v1)
        rodar_roteiro(c, v2)
        esperar(c, v1, 6, "rodando")

        c.post("/api/fila/pausar")
        claude.liberar.set()
        esperar(c, v1, 6, "esperando_aprovacao")
        time.sleep(0.8)

        assert etapa(c, v2, 6)["estado"] == "na_fila"


def test_fechar_o_painel_interrompe_o_claude_na_hora(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, _, desligou = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")

        c.post("/api/sistema/fechar")

        assert claude.parado.wait(3)
        assert desligou.wait(3)


def test_rodar_de_novo_depois_de_reprovar_guarda_a_versao_e_exige_roteiro_novo(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "sem_roteiro"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        roteiro = esperar(c, video, 6, "esperando_aprovacao")
        c.post(f"/api/etapas/{roteiro['id']}/reprovar", json={"comentario": "Mais curto."})

        rodar_roteiro(c, video)

        assert "roteiro.md" in esperar(c, video, 6, "falhou")["mensagem"]
        assert list((Path(video["pasta"]) / "versoes").rglob("roteiro.md"))


def test_aprovacao_registra_o_nome_de_quem_aprovou(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")

    assert "Roteiro aprovado por Wedson" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_varias_etapas_ao_mesmo_tempo_sem_travar_o_banco(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    videos = [criar_video(c, canal, f"Vídeo {i}") for i in range(6)]
    c.post("/api/fila/retomar")

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda v: c.post(f"/api/etapas/{etapa(c, v, 6)['id']}/rodar"), videos))

    for v in videos:
        esperar(c, v, 6, "esperando_aprovacao", limite=15)


def test_o_claude_so_escreve_na_pasta_do_video(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    (Path(canal["pasta"]) / "CONTEXTO.md").write_text("# Contexto do canal\n\n- Público: 45+.\n", encoding="utf-8")
    video = criar_video(c, canal)
    rodar_roteiro(c, video)
    esperar(c, video, 6, "esperando_aprovacao")

    pedido = painel.claude.chamadas[0]
    assert pedido.pastas_extras == []
    assert "Público: 45+." in pedido.texto  # o contexto do canal vai no pedido, sem dar acesso à pasta do canal
