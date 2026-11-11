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
    assert "Público: 45+." not in pedido.texto  # tarefa 55: cada vídeo começa do zero, sem o diário do canal


def bloco(c, video: dict, numero: int) -> dict:
    """O bloco mais novo da etapa na Fila."""
    return [i for i in c.get("/api/fila").json()["itens"] if i["video_id"] == video["id"] and i["numero"] == numero][-1]


def test_o_bloco_mostra_o_estado_real_da_etapa_e_o_motivo(tmp_path):
    """Pedido do Wedson em 08/11: clicar no bloco e ver a situação. Um bloco que terminou pode ter deixado a etapa
    esperando conta, e é isso que a Fila precisa dizer, com até quando."""
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite", "falha"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_conta")
        fim = time.monotonic() + 5  # a etapa muda um instante antes de o bloco gravar a hora em que terminou
        while (esperando := bloco(c, video, 6))["terminado_em"] is None and time.monotonic() < fim:
            time.sleep(0.05)

    assert esperando["etapa_estado"] == "esperando_conta"
    assert "libera" in esperando["mensagem"]
    assert esperando["terminado_em"] is not None


def test_o_bloco_que_falhou_diz_por_que(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "falhou")
        falhou = bloco(c, video, 6)

    assert (falhou["estado"], falhou["etapa_estado"]) == ("falhou", "falhou")
    assert "parou no meio" in falhou["mensagem"]


def test_tirar_da_linha_do_tempo_o_bloco_que_terminou(tmp_path):
    """Pedido do Wedson em 08/11: tirar da Fila os blocos que deram erro (e os que terminaram). O que roda não sai."""
    claude = ClaudeFalso(cenarios=["falha", "lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "falhou")
        falhou = bloco(c, video, 6)
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
        esperar(c, video, 6, "rodando")
        rodando = bloco(c, video, 6)

        tirou = c.delete(f"/api/fila/{falhou['id']}")
        nao_tira = c.delete(f"/api/fila/{rodando['id']}")
        ids = [i["id"] for i in c.get("/api/fila").json()["itens"]]
        claude.liberar.set()

    assert tirou.status_code == 200, tirou.text
    assert falhou["id"] not in ids and rodando["id"] in ids
    assert nao_tira.status_code == 409


def test_acompanhar_ao_vivo_abre_o_terminal_no_log_da_etapa(tmp_path):
    """Pedido do Wedson em 08/11: ver a IA trabalhando, como no chat. O terminal segue o log da etapa enquanto ela roda."""
    claude = ClaudeFalso(cenarios=["lento"])
    app, sistema, _ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")
        item = bloco(c, video, 6)

        r = c.post(f"/api/fila/{item['id']}/acompanhar")
        claude.liberar.set()

    assert r.status_code == 200, r.text
    pedido = next(p for p in sistema.pedidos if p[0] == "acompanhar")
    assert pedido[1].name.startswith("06-roteiro-") and pedido[1].exists()
    assert "Roteiro" in pedido[2]
