"""12/11, pedido do Wedson: "tem como usar aquela troca só para um vídeo específico? Antes de criar o vídeo eu escolho o
modelo [...] o visual e a duração. Ao invés de tudo pelo canal. Pelo canal já deixo como está, mas se eu quiser refazer ou
criar um novo [...] escolher manter o padrão do canal ou escolher outro". E: "não mexa em nada do que já funciona [...] é só
uma ferramenta a mais para escolher na hora".

O vídeo ganha duas escolhas próprias, vazias por padrão: o visual do mapa (pergaminho, satélite ou Atlas) e a duração do
Short (60 ou 90 s). Vazio é o padrão do canal, como sempre foi; as etapas leem a do vídeo e, sem ela, a do canal (como o
formato próprio do corte vertical, tarefa 24)."""
from servidor.banco import Banco
from servidor.etapas import Etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import CANAL, criar_canal, criar_video, esperar, rodar_roteiro


def como_as_etapas_veem(painel, video_id: int) -> tuple:
    """O visual e a duração que as etapas recebem do vídeo (o mesmo dicionário do roteiro e do quadro-chave)."""
    with Banco(painel.dados).conexao() as con:
        v = Etapas.__new__(Etapas)._video(con, video_id)
    return v["tema_mapa"], v["duracao_short"]


def test_sem_escolha_o_video_segue_o_canal_como_sempre(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
    video = criar_video(c, canal)

    assert como_as_etapas_veem(painel, video["id"]) == ("atlas", None)
    assert (video["tema_proprio"], video["duracao_propria"]) == (None, None)


def test_ao_criar_o_video_escolhe_o_visual_e_a_duracao_so_dele(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})

    r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Piratas", "visual": "satelite", "duracao": 90})
    outro = criar_video(c, canal, "Lago")

    assert r.status_code == 201, r.text
    assert (r.json()["tema_proprio"], r.json()["duracao_propria"]) == ("satelite", 90)
    assert como_as_etapas_veem(painel, r.json()["id"]) == ("satelite", 90)
    assert como_as_etapas_veem(painel, outro["id"]) == ("atlas", None)  # o canal e os outros vídeos não mudam


def test_antes_de_refazer_troca_a_escolha_e_volta_ao_padrao_do_canal(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    video = criar_video(c, canal)

    trocou = c.put(f"/api/videos/{video['id']}/escolha", json={"visual": "atlas", "duracao": 90})
    depois = como_as_etapas_veem(painel, video["id"])
    voltou = c.put(f"/api/videos/{video['id']}/escolha", json={"visual": None, "duracao": None})

    assert trocou.status_code == 200, trocou.text
    assert depois == ("atlas", 90)
    assert voltou.json()["tema_proprio"] is None and como_as_etapas_veem(painel, video["id"]) == (None, None)


def test_so_vale_o_que_o_canal_tem(painel):
    c = painel.cliente
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(painel.raiz / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
    canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
    video = criar_video(c, canal)
    longo = c.post(f"/api/nichos/{nicho['id']}/canais", json={
        "nome": "Bíblia", "canal_modelo": "@x", "formato": "longo", "estilo": "documentario", "tipo_imagem": "pintura",
        "voz": {"id": "7de80535", "nome": "IA"}})
    assert longo.status_code == 201, longo.text
    do_longo = criar_video(c, longo.json())

    assert c.put(f"/api/videos/{video['id']}/escolha", json={"visual": "aquarela"}).status_code == 422
    assert c.put(f"/api/videos/{video['id']}/escolha", json={"duracao": 45}).status_code == 422
    assert c.put(f"/api/videos/{do_longo['id']}/escolha", json={"visual": "atlas"}).status_code == 400  # não é mapa
    assert c.put(f"/api/videos/{do_longo['id']}/escolha", json={"duracao": 90}).status_code == 400  # não é Short


def test_o_roteiro_usa_a_duracao_do_video(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Piratas", "duracao": 90})
        rodar_roteiro(c, r.json())
        esperar(c, r.json(), 6, "esperando_aprovacao")

    assert "1 minuto e meio" in claude.chamadas[0].texto  # o canal de teste é de 1 minuto
