"""Tarefa 124 (27/11, pedido do Wedson): "pausei o 24 porque eu iria terminar o 9. Só que quando eu vou lá no 9 e coloco em
retomar, ele não vai, ele fica na fila. Ele volta para retomar o 24 [...] quero que quando eu pausar, pause, quando eu pedir
para retomar, retome. Naquele que eu tô pedindo para fazer". Na escolha: o Pausar termina a etapa que está rodando, nada se
perde, e nada mais começa sozinho (o que já era assim). O Retomar com um vídeo aberto roda só ele, e as próximas etapas dele
também; os outros vídeos esperam o Retomar de cada um. O Retomar sem vídeo solta tudo, como antes."""
from servidor.banco import Banco
from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa


def dois_videos(c, tmp_path):
    """O 24 e o 9 do mesmo canal, os dois com o roteiro na fila: o do 24 entrou primeiro (a fila abre pausada)."""
    canal = criar_canal(c, tmp_path)
    o_24, o_9 = criar_video(c, canal, "Café"), criar_video(c, canal, "Gibraltar")
    c.post(f"/api/etapas/{etapa(c, o_24, 6)['id']}/rodar")
    c.post(f"/api/etapas/{etapa(c, o_9, 6)['id']}/rodar")
    perfil = c.get("/api/perfis").json()[0]["id"]
    return o_24, o_9, perfil


def test_retomar_um_video_roda_so_ele_e_os_outros_esperam(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        o_24, o_9, perfil = dois_videos(c, tmp_path)

        r = c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": o_9["id"]})
        esperar(c, o_9, 6, "esperando_aprovacao", limite=20)
        esperar(c, o_9, 6, "esperando_aprovacao", limite=0.6)  # dá tempo de a fila pegar o próximo, se fosse pegar
        do_24 = etapa(c, o_24, 6)["estado"]
        situacao = c.get("/api/fila", params={"perfil_id": perfil}).json()

        assert r.status_code == 200
        assert do_24 == "na_fila"  # o 24 entrou antes, mas espera o Retomar dele
        assert situacao["so_video"] == o_9["id"] and situacao["pausada"] is False

        c.post("/api/fila/retomar", params={"perfil_id": perfil})  # o Retomar sem vídeo solta tudo, como antes
        esperar(c, o_24, 6, "esperando_aprovacao", limite=20)
        assert c.get("/api/fila", params={"perfil_id": perfil}).json()["so_video"] is None


def test_as_proximas_etapas_do_video_retomado_seguem_sozinhas(tmp_path):
    """Terminar o 9: aprovado o roteiro dele, a etapa seguinte do 9 roda; a do 24 continua esperando."""
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=MotorFalso())
    with cliente(app) as c:
        o_24, o_9, perfil = dois_videos(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": o_9["id"]})
        c.post(f"/api/etapas/{esperar(c, o_9, 6, 'esperando_aprovacao', limite=20)['id']}/aprovar")

        esperar(c, o_9, 7, "esperando_aprovacao", limite=20)

        assert etapa(c, o_24, 6)["estado"] == "na_fila"


def test_retomar_outro_video_troca_o_que_roda(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        o_24, o_9, perfil = dois_videos(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": o_9["id"]})
        esperar(c, o_9, 6, "esperando_aprovacao", limite=20)

        c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": o_24["id"]})

        esperar(c, o_24, 6, "esperando_aprovacao", limite=20)
        assert c.get("/api/fila", params={"perfil_id": perfil}).json()["so_video"] == o_24["id"]


def test_pausar_termina_a_etapa_e_nada_mais_comeca(tmp_path):
    """O Pausar continua o mesmo: a etapa que está rodando termina (nada se perde), e a seguinte não começa sozinha."""
    claude = ClaudeFalso(cenarios=["lento", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        o_24, o_9, perfil = dois_videos(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfil})
        esperar(c, o_24, 6, "rodando", limite=20)

        c.post("/api/fila/pausar", params={"perfil_id": perfil})
        claude.liberar.set()
        esperar(c, o_24, 6, "esperando_aprovacao", limite=20)
        esperar(c, o_24, 6, "esperando_aprovacao", limite=0.6)

        assert etapa(c, o_9, 6)["estado"] == "na_fila"


def test_reabrir_o_painel_esquece_o_video_retomado(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        _o_24, o_9, perfil = dois_videos(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": o_9["id"]})
    app2, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app2) as c:
        situacao = c.get("/api/fila", params={"perfil_id": perfil}).json()

    assert situacao["pausada"] is True and situacao["so_video"] is None
    with Banco(tmp_path / "dados").conexao() as con:
        assert not con.execute("SELECT 1 FROM ajuste WHERE chave LIKE 'fila_so_video:%'").fetchone()


def test_retomar_um_video_que_nao_existe_e_recusado(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        _o_24, _o_9, perfil = dois_videos(c, tmp_path)

        assert c.post("/api/fila/retomar", params={"perfil_id": perfil, "video_id": 999}).status_code == 404
