"""Tarefa 27: começar o vídeo pela pauta do canal (pedido do Wedson em 08/11, ao tentar fazer o Short 02 do Roma em Mapas)."""
import json
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa

PAUTAS = [
    {"numero": 2, "titulo": "Como Roma transformou dois lagos numa base naval?", "original": "How did Rome turn two lakes into a navy base?",
     "views_do_original": "457 mil", "tema": "Os dois lagos que viraram base naval (37 a.C.)",
     "notas": "- Agripa escolhe o lago Averno, que não se vê do mar.\n- Nasce o Portus Julius.\n"
              "- A conferir antes de gravar: Suetônio (Augusto, 16) sobre os escravos libertos e o número exato.",
     "aprovada": True},
    {"numero": 3, "titulo": "Como Roma secou um lago para plantar?", "original": "How did Rome turn a lake into farmland?",
     "views_do_original": "233 mil", "tema": "O lago que virou plantação", "notas": "- O lago Fucino tinha cerca de 140 km².",
     "aprovada": True},
]


def canal_com_pautas(c, tmp_path) -> dict:
    canal = criar_canal(c, tmp_path)
    (Path(canal["pasta"]) / "pautas.json").write_text(json.dumps(PAUTAS, ensure_ascii=False), encoding="utf-8")
    return canal


def test_as_pautas_do_canal_aparecem_com_o_que_falta_conferir(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        pautas = c.get(f"/api/canais/{canal['id']}/pautas").json()

    assert [(p["numero"], p["titulo"], p["video_id"]) for p in pautas] == [
        (2, "Como Roma transformou dois lagos numa base naval?", None), (3, "Como Roma secou um lago para plantar?", None)]
    assert pautas[0]["a_conferir"] == ["Suetônio (Augusto, 16) sobre os escravos libertos e o número exato."]
    assert pautas[1]["a_conferir"] == []


def test_canal_sem_pautas_devolve_lista_vazia(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        assert c.get(f"/api/canais/{canal['id']}/pautas").json() == []


def test_criar_o_video_da_pauta_leva_os_fatos_para_a_pasta_e_poe_o_roteiro_na_fila(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)

        r = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2, "comecar": True})
        video = r.json()
        roteiro = etapa(c, video, 6)
        pautas = c.get(f"/api/canais/{canal['id']}/pautas").json()
        de_novo = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2})
        c.post("/api/fila/retomar")
        esperar(c, video, 6, "esperando_aprovacao")

    assert r.status_code == 201, r.text
    assert video["titulo"] == "Como Roma transformou dois lagos numa base naval?"
    pauta_md = (Path(video["pasta"]) / "pauta.md").read_text(encoding="utf-8")
    assert "Portus Julius" in pauta_md and "How did Rome turn two lakes into a navy base?" in pauta_md
    assert roteiro["estado"] == "na_fila"
    assert pautas[0]["video_id"] == video["id"]
    assert de_novo.status_code == 409 and "já virou" in de_novo.json()["detail"]
    assert "pauta.md" in claude.chamadas[0].texto and "a conferir" in claude.chamadas[0].texto


def test_pauta_que_nao_existe_e_recusada(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 9})
        sem_nada = c.post(f"/api/canais/{canal['id']}/videos", json={})

    assert r.status_code == 404
    assert sem_nada.status_code == 422


def test_cada_video_do_canal_diz_em_que_etapa_esta(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        antes = c.get(f"/api/canais/{canal['id']}/videos").json()[0]
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, video, 6, "esperando_aprovacao")
        time.sleep(0.1)
        depois = c.get(f"/api/canais/{canal['id']}/videos").json()[0]

    assert (antes["etapa_atual"], antes["estado_atual"]) == ("Roteiro", "pronta")
    assert (depois["etapa_atual"], depois["estado_atual"]) == ("Roteiro", "esperando_aprovacao")
    assert depois["publicado"] is False


def test_o_video_da_pauta_leva_o_numero_dela_quando_esta_livre(tmp_path):
    """O Short 02 é a pauta 02: com o 01 feito, a pauta 03 vira o vídeo 03 e depois a 02 vira o 02. Ocupado, vai para o próximo."""
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        criar_video(c, canal, titulo="Piratas")
        tres = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 3}).json()
        dois = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2}).json()

    assert (tres["numero"], dois["numero"]) == (3, 2)
    assert Path(dois["pasta"]).name.startswith("02 - ")


def test_com_o_numero_da_pauta_ocupado_o_video_vai_para_o_proximo(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        criar_video(c, canal, titulo="Piratas")
        criar_video(c, canal, titulo="Ainda não tenho título")  # o 02 errado, ainda não apagado
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2}).json()

    assert video["numero"] == 3


def apagar_video(c, video: dict):
    r = c.delete(f"/api/videos/{video['id']}", params={"lixeira": True})
    assert r.status_code == 200, r.text


def test_apagar_o_video_da_pauta_devolve_a_pauta_para_fazer_de_novo(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2}).json()
        apagar_video(c, video)
        de_novo_na_lista = c.get(f"/api/canais/{canal['id']}/pautas").json()[0]
        outro = criar_video(c, canal, titulo="Outro assunto")  # pode reaproveitar o id do vídeo apagado
        depois_do_outro = c.get(f"/api/canais/{canal['id']}/pautas").json()[0]
        refeito = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2})

    assert de_novo_na_lista["video_id"] is None
    assert depois_do_outro["video_id"] is None, f"a pauta não pode virar o vídeo {outro['titulo']}"
    assert refeito.status_code == 201, refeito.text


def test_pauta_nao_aprovada_e_campos_estranhos_nao_quebram_a_lista(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        (Path(canal["pasta"]) / "pautas.json").write_text(json.dumps([
            {"numero": 2, "titulo": "Aprovada", "views_do_original": 457000, "notas": ["- uma lista no lugar do texto"]},
            {"numero": 3, "titulo": "Recusada", "aprovada": False},
            {"numero": "4", "titulo": "Número em texto"},
        ]), encoding="utf-8")
        r = c.get(f"/api/canais/{canal['id']}/pautas")

    assert r.status_code == 200, r.text
    assert [(p["numero"], p["titulo"], p["views_do_original"]) for p in r.json()] == [(2, "Aprovada", "457000")]


def test_o_numero_ocupado_por_outro_video_aparece_na_pauta(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        criar_video(c, canal, titulo="Piratas")
        criar_video(c, canal, titulo="Ainda não tenho título")
        pautas = c.get(f"/api/canais/{canal['id']}/pautas").json()

    assert pautas[0]["numero_ocupado_por"] == "Ainda não tenho título"
    assert pautas[1]["numero_ocupado_por"] is None


def test_o_roteiro_da_pauta_nao_recebe_o_roteiro_de_outro_video(tmp_path):
    """Tarefa 55: cada vídeo começa do zero. O roteiro aprovado de outro vídeo ia como exemplo e puxava o tamanho e o molde
    antigos; o tom e a estrutura do canal estão na skill do canal."""
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        primeiro = criar_video(c, canal, titulo="Piratas")
        (Path(primeiro["pasta"]) / "roteiro.md").write_text("# Piratas\n\nEm 67 antes de Cristo, Roma passava fome.\n", encoding="utf-8")
        c.post(f"/api/etapas/{etapa(c, primeiro, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, primeiro, 6, "esperando_aprovacao")
        c.post(f"/api/etapas/{etapa(c, primeiro, 6)['id']}/aprovar")
        segundo = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2, "comecar": True}).json()
        esperar(c, segundo, 6, "esperando_aprovacao")

    pedido = [p for p in claude.chamadas if p.pasta == Path(segundo["pasta"])][0].texto
    assert "Texto do roteiro." not in pedido  # o roteiro aprovado do 01 (o Claude falso reescreveu o arquivo)
    assert "Exemplo do canal" not in pedido
    assert "pauta.md" in pedido  # os fatos vêm da pauta deste vídeo
