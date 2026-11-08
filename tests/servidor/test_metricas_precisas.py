"""Revisão da tarefa 11: os números de cada vídeo nunca se misturam e a etapa 12 só começa pela sua decisão."""
import json
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, GoogleFalso, cliente, montar
from tests.servidor.test_ajustes_e_video_final import ate_o_video_final
from tests.servidor.test_fila_e_roteiro import criar_video, esperar, etapa
from tests.servidor.test_metricas import c, google, pacote, perfil_com_chave, short01  # noqa: F401 (fixtures)
from tests.servidor.test_migracao import origem  # noqa: F401 (fixture)


def test_pacote_concluido_nao_dispara_a_etapa_12_nem_deixa_a_fila_com_falha(tmp_path):
    from tests.servidor.apoio import ConferenteFalso, MotorFalso
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "pacote"]), motores=MotorFalso(),
                     conferente=ConferenteFalso(), google=GoogleFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 11, "concluida", limite=10)

        assert etapa(c, video, 12)["estado"] == "pronta"  # espera a sua decisão na aba Métricas
        fila = c.get("/api/fila").json()["itens"]
        assert all(i["estado"] != "falhou" for i in fila), fila


def test_as_leituras_de_outro_link_nao_se_misturam(c, tmp_path):  # noqa: F811
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mL4g0s02"})  # link errado
    c.post(f"/api/videos/{video['id']}/metricas/ler")
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})  # o certo
    c.post(f"/api/videos/{video['id']}/metricas/ler")

    leituras = c.get(f"/api/videos/{video['id']}/metricas").json()["leituras"]
    placar = c.get(f"/api/canais/{canal['id']}/placar").json()["videos"][0]

    assert [l["visualizacoes"] for l in leituras] == [528]
    assert placar["visualizacoes"] == 528
    guardadas = json.loads((Path(video["pasta"]) / "metricas.json").read_text(encoding="utf-8"))
    assert {l["youtube_id"] for l in guardadas} == {"kR4mL4g0s02", "kR4mP1r4t01"}  # nada se perde, mas cada uma é do seu vídeo


def test_sem_pacote_o_titulo_do_painel_nao_liga_e_titulo_repetido_tambem_nao(c, tmp_path):  # noqa: F811
    _, canal = perfil_com_chave(c, tmp_path)
    sem_pacote = criar_video(c, canal, "Como Roma acabou com os piratas em 3 meses?")
    gemeo_a, gemeo_b = criar_video(c, canal, "Lagos A"), criar_video(c, canal, "Lagos B")
    pacote(gemeo_a, "Como Roma transformou dois lagos numa base naval?")
    pacote(gemeo_b, "Como Roma transformou dois lagos numa base naval?")
    c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "@romaemmapas"})

    r = c.post(f"/api/canais/{canal['id']}/metricas/ler").json()

    for v in (sem_pacote, gemeo_a, gemeo_b):
        assert c.get(f"/api/videos/{v['id']}/metricas").json()["youtube_id"] is None
    assert r["ligados_agora"] == [] and "Lagos A" in " ".join(r["sem_ligacao"])


def test_o_que_foi_ligado_pelo_titulo_aparece_para_conferir(c, tmp_path):  # noqa: F811
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal, "Piratas")
    pacote(video, "Como Roma acabou com os piratas em 3 meses?")
    c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "@romaemmapas"})

    r = c.post(f"/api/canais/{canal['id']}/metricas/ler").json()

    assert r["ligados_agora"] == ["01 - Piratas"]


def test_retencao_e_cliques_guardam_o_historico(c, tmp_path):  # noqa: F811
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    c.put(f"/api/videos/{video['id']}/publicacao", json={"retencao": 55, "ctr": 4})
    c.put(f"/api/videos/{video['id']}/publicacao", json={"retencao": 61, "ctr": 5.5})

    m = c.get(f"/api/videos/{video['id']}/metricas").json()
    assert (m["retencao"], m["ctr"]) == (61, 5.5)
    assert [(s["retencao"], s["ctr"]) for s in m["do_studio"]] == [(55, 4), (61, 5.5)]
    assert all(s["data"] for s in m["do_studio"])


def test_a_chave_nunca_aparece_nas_respostas_de_erro(c, tmp_path, google):  # noqa: F811
    from tests.servidor.apoio import CHAVE_BOA
    perfil, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)
    respostas = [c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA[:-1] + "x"}),
                 c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA + "sobra"}),
                 c.post(f"/api/videos/{video['id']}/metricas/ler")]
    google.cota_esgotada = True
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})
    respostas.append(c.post(f"/api/videos/{video['id']}/metricas/ler"))

    assert all(r.status_code >= 400 for r in respostas)
    assert not any(CHAVE_BOA in r.text or CHAVE_BOA[:-1] in r.text for r in respostas)


def test_trocar_a_chave_vale_mesmo_com_a_cota_do_dia_no_fim(c, tmp_path):  # noqa: F811
    from tests.servidor.apoio import CHAVE_BOA
    perfil, _ = perfil_com_chave(c, tmp_path)
    arquivo = next((tmp_path / "dados").rglob("cota.json"))
    arquivo.write_text(json.dumps({**json.loads(arquivo.read_text(encoding="utf-8")), "usado": 10_000}), encoding="utf-8")

    r = c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA})

    assert r.status_code == 200, r.text


def test_refazer_o_pacote_depois_de_validou_nao_chama_o_claude_sozinho(short01):  # noqa: F811
    c, _, video, claude = short01
    c.post(f"/api/videos/{video['id']}/decisao", json={"validou": True, "porque": "bom"})
    c.post(f"/api/etapas/{esperar(c, video, 12, 'esperando_aprovacao')['id']}/aprovar")
    chamadas = len(claude.chamadas)
    claude.cenarios.append("pacote")  # o próximo pedido ao Claude é o do pacote refeito

    c.post(f"/api/etapas/{etapa(c, video, 11)['id']}/refazer")
    esperar(c, video, 11, "concluida", limite=10)

    assert len(claude.chamadas) == chamadas + 1  # só o pacote
    assert etapa(c, video, 12)["estado"] == "pronta"


def test_o_pedido_da_etapa_12_leva_a_skill_uma_vez_so(short01):  # noqa: F811
    c, _, video, claude = short01
    for vez in range(2):
        c.post(f"/api/videos/{video['id']}/decisao", json={"validou": True, "porque": f"vez {vez}"})
        c.post(f"/api/etapas/{esperar(c, video, 12, 'esperando_aprovacao')['id']}/aprovar")

    assert claude.chamadas[1].texto.count("Pergunta no título e número no primeiro segundo") == 1
