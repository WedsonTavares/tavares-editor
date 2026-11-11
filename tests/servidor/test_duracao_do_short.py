"""Tarefa 58: a duração do Short por canal. O Wedson aprovou em 11/11 uns 90 segundos para o Lupa no Mapa (o modelo,
GeoGlobeTales, vai de 63 a 127 s). O padrão de todo canal continua 1 minuto (tarefa 46): 150 palavras de fala. Com
1 minuto e meio, o limite é 225 palavras, e o pedido do roteiro, a rodada de corte e o aviso dizem o limite do canal."""
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_documentario import CANAL_DOC
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def mudar_duracao(c, canal: dict, segundos) -> object:
    return c.put(f"/api/canais/{canal['id']}/duracao-do-short", json={"segundos": segundos})


def test_canal_novo_fica_com_1_minuto_e_o_pedido_diz_150_palavras(tmp_path):
    claude = ClaudeFalso(cenarios=["corta"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert canal.get("duracao_short") is None
    assert "no máximo 1 minuto, ou seja, até 150 palavras" in claude.chamadas[0].texto


def test_canal_de_1_minuto_e_meio_aceita_200_palavras_sem_corte(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve_longo"])  # 200 palavras de fala
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = mudar_duracao(c, canal, 90)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")
        estudio = c.get(f"/api/perfis/{1}/estudio").json()

    assert r.status_code == 200 and r.json()["duracao_short"] == 90
    assert estudio["nichos"][0]["canais"][0]["duracao_short"] == 90
    assert len(claude.chamadas) == 1  # sem rodada de corte
    assert "no máximo 1 minuto e meio, ou seja, até 225 palavras" in claude.chamadas[0].texto


def test_canal_de_1_minuto_e_meio_corta_acima_de_225_palavras(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve_muito_longo", "escreve_muito_longo"])  # 260 palavras de fala, e de novo
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        mudar_duracao(c, canal, 90)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_aprovacao")

    corte = claude.chamadas[1]
    assert "1 minuto e meio" in corte.texto and "260 palavras" in corte.texto and "até 225 palavras" in corte.texto
    assert "1 minuto e meio" in parada["mensagem"] and "225 palavras" in parada["mensagem"]


def test_a_duracao_so_aceita_60_ou_90_e_so_no_canal_vertical(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso())
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        torto = mudar_duracao(c, canal, 75)
        nicho_id = c.get("/api/perfis/1/estudio").json()["nichos"][0]["id"]
        longo = c.post(f"/api/nichos/{nicho_id}/canais", json=CANAL_DOC).json()
        no_longo = mudar_duracao(c, longo, 90)
        volta = mudar_duracao(c, canal, 60)
        sumido = c.put("/api/canais/999/duracao-do-short", json={"segundos": 90})

    assert torto.status_code == 422
    assert no_longo.status_code == 400 and "vertical" in no_longo.json()["detail"]
    assert volta.status_code == 200 and volta.json()["duracao_short"] == 60
    assert sumido.status_code == 404
