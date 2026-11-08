"""Fila única e a etapa de roteiro: o Claude escreve, o painel confere e você aprova."""
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar

CANAL = {"nome": "Roma em Mapas", "canal_modelo": "@MapExtraa", "formato": "vertical", "estilo": "mapa",
         "voz": {"id": "7de80535", "nome": "IA"}}


def criar_canal(c, raiz: Path) -> dict:
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(raiz / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
    return c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()


def criar_video(c, canal: dict, titulo="Piratas") -> dict:
    r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": titulo})
    assert r.status_code == 201, r.text
    return r.json()


def etapa(c, video: dict, numero: int) -> dict:
    return next(e for e in c.get(f"/api/videos/{video['id']}/etapas").json() if e["numero"] == numero)


def esperar(c, video: dict, numero: int, estado: str, limite=5.0) -> dict:
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        e = etapa(c, video, numero)
        if e["estado"] == estado:
            return e
        time.sleep(0.05)
    raise AssertionError(f"etapa {numero} ficou em {e['estado']}, esperado {estado}")


def rodar_roteiro(c, video):
    r = c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
    assert r.status_code == 200, r.text
    c.post("/api/fila/retomar")


def test_criar_video_cria_a_pasta_numerada_com_contexto_e_as_etapas(painel):
    canal = criar_canal(painel.cliente, painel.raiz)

    video = criar_video(painel.cliente, canal)

    pasta = Path(video["pasta"])
    assert pasta == Path(canal["pasta"]) / "videos" / "01 - Piratas"
    assert (pasta / "video.json").exists() and (pasta / "CONTEXTO.md").exists()
    etapas = painel.cliente.get(f"/api/videos/{video['id']}/etapas").json()
    assert [(e["numero"], e["estado"]) for e in etapas] == [(6, "pronta")] + [(n, "bloqueada") for n in range(7, 13)]


def test_nicho_e_canal_tambem_tem_contexto(painel):
    canal = criar_canal(painel.cliente, painel.raiz)

    assert (Path(canal["pasta"]) / "CONTEXTO.md").exists()
    assert (Path(canal["pasta"]).parent / "CONTEXTO.md").exists()


def test_roteiro_roda_pela_fila_na_pasta_do_video_e_espera_aprovacao(painel):
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))

    rodar_roteiro(painel.cliente, video)

    esperar(painel.cliente, video, 6, "esperando_aprovacao")
    pedido = painel.claude.chamadas[0]
    assert pedido.pasta == Path(video["pasta"])
    assert all(p in pedido.texto for p in ("fabrica-videos-dark", "humanizer", "CONTEXTO.md"))


def test_sem_o_roteiro_a_etapa_falha_em_portugues_e_a_fila_segue(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["sem_roteiro", "escreve"]))
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        v1, v2 = criar_video(c, canal, "Um"), criar_video(c, canal, "Dois")
        rodar_roteiro(c, v1)
        rodar_roteiro(c, v2)

        falhou = esperar(c, v1, 6, "falhou")
        esperar(c, v2, 6, "esperando_aprovacao")
        assert "roteiro.md" in falhou["mensagem"]


def test_sem_atualizar_o_contexto_a_etapa_nao_conclui(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["sem_contexto"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        assert "CONTEXTO.md" in esperar(c, video, 6, "falhou")["mensagem"]


def test_aprovar_poe_a_proxima_etapa_na_fila_e_entra_no_contexto(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    roteiro = esperar(c, video, 6, "esperando_aprovacao")

    assert c.post(f"/api/etapas/{roteiro['id']}/aprovar").status_code == 200

    assert etapa(c, video, 6)["estado"] == "concluida"
    assert "Quadro-chave" in [i["etapa"] for i in c.get("/api/fila").json()["itens"]]
    assert "Roteiro aprovado" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_reprovar_exige_comentario_e_o_comentario_vai_no_proximo_pedido(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    roteiro = esperar(c, video, 6, "esperando_aprovacao")

    assert c.post(f"/api/etapas/{roteiro['id']}/reprovar", json={"comentario": " "}).status_code == 422
    c.post(f"/api/etapas/{roteiro['id']}/reprovar", json={"comentario": "Começa com a pergunta do título."})
    assert etapa(c, video, 6)["estado"] == "pronta"
    rodar_roteiro(c, video)
    esperar(c, video, 6, "esperando_aprovacao")

    assert "Começa com a pergunta do título." in painel.claude.chamadas[1].texto
    assert "reprovado" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_refazer_guarda_a_versao_anterior_e_volta_as_seguintes(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    roteiro = esperar(c, video, 6, "esperando_aprovacao")
    c.post(f"/api/etapas/{roteiro['id']}/aprovar")
    esperar(c, video, 7, "falhou")  # o Claude falso não escreve projeto: o quadro-chave falha e para

    assert c.post(f"/api/etapas/{roteiro['id']}/refazer").status_code == 200

    guardados = list((Path(video["pasta"]) / "versoes").rglob("roteiro.md"))
    assert len(guardados) == 1
    assert etapa(c, video, 7)["estado"] == "bloqueada"
    esperar(c, video, 6, "esperando_aprovacao")


def test_fila_roda_um_item_por_vez_em_ordem_de_chegada(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        v1, v2 = criar_video(c, canal, "Um"), criar_video(c, canal, "Dois")
        rodar_roteiro(c, v1)
        rodar_roteiro(c, v2)

        esperar(c, v1, 6, "rodando")
        assert etapa(c, v2, 6)["estado"] == "na_fila"
        claude.liberar.set()
        esperar(c, v2, 6, "esperando_aprovacao")
        assert [Path(p.pasta).name for p in claude.chamadas] == ["01 - Um", "02 - Dois"]


def test_fila_comeca_pausada_e_tirar_da_fila_so_vale_antes_de_comecar(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")

    fila = c.get("/api/fila").json()
    assert fila["pausada"] is True and [i["estado"] for i in fila["itens"]] == ["na_fila"]
    assert c.delete(f"/api/fila/{fila['itens'][0]['id']}").status_code == 200
    assert etapa(c, video, 6)["estado"] == "pronta"
    assert painel.claude.chamadas == []


def test_reabrir_o_painel_deixa_a_fila_pausada_e_o_item_interrompido_volta(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")
    claude.liberar.set()  # o painel fechou no meio da etapa

    app2, *_ = montar(tmp_path)
    with cliente(app2) as c:
        fila = c.get("/api/fila").json()
        assert fila["pausada"] is True
        assert [i["estado"] for i in fila["itens"]] == ["na_fila"]
        assert etapa(c, video, 6)["estado"] == "na_fila"


def test_cada_item_tem_log_proprio(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    esperar(c, video, 6, "esperando_aprovacao")

    item = c.get("/api/fila").json()["itens"][0]
    assert "Lendo o contexto do canal e do vídeo" in c.get(f"/api/fila/{item['id']}/log").text


def test_eventos_ao_vivo_contam_as_mudancas_de_estado(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    esperar(c, video, 6, "esperando_aprovacao")

    eventos = c.get("/api/eventos", params={"depois": 0, "espera": 0}).json()

    estados = [e["dados"]["estado"] for e in eventos["eventos"] if e["tipo"] == "etapa"]
    assert estados[-3:] == ["na_fila", "rodando", "esperando_aprovacao"]
    assert eventos["ultimo"] >= len(eventos["eventos"])


def test_refazer_tira_da_fila_a_etapa_seguinte_que_ainda_nao_comecou(painel):
    c = painel.cliente
    video = criar_video(c, criar_canal(c, painel.raiz))
    rodar_roteiro(c, video)
    roteiro = esperar(c, video, 6, "esperando_aprovacao")
    c.post("/api/fila/pausar")
    c.post(f"/api/etapas/{roteiro['id']}/aprovar")
    assert etapa(c, video, 7)["estado"] == "na_fila"

    c.post(f"/api/etapas/{roteiro['id']}/refazer")

    assert etapa(c, video, 7)["estado"] == "bloqueada"
    na_fila = [i["etapa"] for i in c.get("/api/fila").json()["itens"] if i["estado"] == "na_fila"]
    assert na_fila == ["Roteiro"]
