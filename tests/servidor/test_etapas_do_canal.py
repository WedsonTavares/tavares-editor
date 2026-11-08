"""Tarefa 13: as etapas do canal (3 micropúblico, 4 dissecar o formato e 5 pautas), com a skill do canal e a aprovação 2."""
import json
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, YtdlpFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import CANAL, criar_canal


def etapas(c, canal) -> list[dict]:
    r = c.get(f"/api/canais/{canal['id']}/etapas")
    assert r.status_code == 200, r.text
    return r.json()


def etapa(c, canal, numero) -> dict:
    return next(e for e in etapas(c, canal) if e["numero"] == numero)


def esperar(c, canal, numero, estado, limite=8.0) -> dict:
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        e = etapa(c, canal, numero)
        if e["estado"] == estado:
            return e
        time.sleep(0.05)
    raise AssertionError(f"etapa {numero} do canal ficou em {e['estado']} ({e.get('mensagem')}), esperado {estado}")


def canal_estudando(c, tmp_path, quem="Wedson") -> dict:
    perfil = c.post("/api/perfis", json={"nome": quem, "pasta_estudio": str(tmp_path / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
    r = c.post(f"/api/nichos/{nicho['id']}/canais", json={**CANAL, "estudar": True})
    assert r.status_code == 201, r.text
    return r.json()


def test_o_canal_tem_as_etapas_3_a_5_e_sem_pedir_nada_entra_na_fila(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        quieto = criar_canal(c, tmp_path)
        assert [(e["numero"], e["nome"], e["estado"]) for e in etapas(c, quieto)] == [
            (3, "Micropúblico", "pronta"), (4, "Dissecar formato", "bloqueada"), (5, "Pautas", "bloqueada")]
        estudando = canal_estudando(c, tmp_path / "b", quem="Dini")
        assert etapa(c, estudando, 3)["estado"] == "na_fila"
        bloco = [i for i in c.get("/api/fila").json()["itens"] if i["canal_id"] == estudando["id"]][0]

    assert bloco["video_id"] is None and bloco["etapa"] == "Micropúblico" and bloco["video"] == "Roma em Mapas"


def test_estudo_do_canal_micropublico_formato_e_a_skill_versao_1(tmp_path):
    claude, ytdlp = ClaudeFalso(cenarios=["micropublico", "formato"]), YtdlpFalso()
    app, *_ = montar(tmp_path, claude=claude, ytdlp=ytdlp)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        c.post("/api/fila/retomar")
        esperar(c, canal, 4, "concluida")
        cinco = etapa(c, canal, 5)
        skill = c.get(f"/api/canais/{canal['id']}/skill").json()

    pasta = Path(canal["pasta"])
    assert (pasta / "micropublico.md").is_file()
    legendas = sorted((pasta / "modelo").glob("*.md"))
    assert any("Sextus Pompey" in a.read_text(encoding="utf-8") for a in legendas)
    assert cinco["estado"] == "pronta"  # a 5 espera o seu clique, antes de cada lote
    assert skill["versao"] == 1 and "número no primeiro segundo" in skill["texto"] and skill["revisar"] is False
    assert claude.chamadas[1].pasta == pasta and "modelo/" in claude.chamadas[1].texto
    assert "fabrica-videos-dark" in claude.chamadas[0].texto and "Fábrica de Nichos" in claude.chamadas[0].texto


def test_pautas_novas_chegam_para_a_aprovacao_2_e_so_a_aprovada_vira_video(tmp_path):
    claude = ClaudeFalso(cenarios=["micropublico", "formato", "pautas"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        (Path(canal["pasta"]) / "pautas.json").write_text(json.dumps(
            [{"numero": 2, "titulo": "Lagos", "aprovada": True}]), encoding="utf-8")
        c.post("/api/fila/retomar")
        esperar(c, canal, 4, "concluida")
        c.post(f"/api/etapas/{etapa(c, canal, 5)['id']}/rodar")
        esperar(c, canal, 5, "esperando_aprovacao")
        lista = c.get(f"/api/canais/{canal['id']}/pautas").json()
        pendente = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 3})
        aprovou = c.put(f"/api/canais/{canal['id']}/pautas/3", json={"aprovada": True})
        descartou = c.put(f"/api/canais/{canal['id']}/pautas/4", json={"aprovada": False})
        depois = c.get(f"/api/canais/{canal['id']}/pautas").json()
        criado = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 3})

    assert [p["numero"] for p in lista] == list(range(2, 18))  # as 15 novas depois da que já existia
    assert lista[0]["aprovada"] is True and all(p["aprovada"] is None for p in lista[1:])
    assert "recentes" in claude.chamadas[2].texto and "Lagos" in claude.chamadas[2].texto  # o que já existe não se repete
    assert pendente.status_code == 409 and "Aprove" in pendente.json()["detail"]
    assert (aprovou.status_code, descartou.status_code) == (200, 200)
    assert 4 not in [p["numero"] for p in depois] and next(p for p in depois if p["numero"] == 3)["aprovada"] is True
    assert criado.status_code == 201, criado.text


def test_a_skill_sem_video_validado_ha_mais_de_30_dias_vai_para_revisao(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        skill = Path(canal["pasta"]) / "skill"
        skill.mkdir()
        (skill / "SKILL.md").write_text("# Skill\n\n- Regra.\n", encoding="utf-8")
        (skill / "historico.json").write_text(json.dumps([{"versao": 1, "data": "2026-09-01T10:00", "video": "etapa 4", "mudancas": ""}]),
                                              encoding="utf-8")
        r = c.get(f"/api/canais/{canal['id']}/skill").json()

    assert r["revisar"] is True and r["dias"] > 30


def test_apagar_o_canal_leva_junto_as_etapas_dele(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        r = c.delete(f"/api/canais/{canal['id']}", params={"lixeira": False})
        itens = c.get("/api/fila").json()["itens"]

    assert r.status_code == 200, r.text
    assert itens == []


def test_pedir_correcao_nas_pautas_pela_conversa_do_canal_refaz_com_o_pedido(tmp_path):
    claude = ClaudeFalso(cenarios=["micropublico", "formato", "pautas"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        c.post("/api/fila/retomar")
        esperar(c, canal, 4, "concluida")
        c.post(f"/api/etapas/{etapa(c, canal, 5)['id']}/rodar")
        cinco = esperar(c, canal, 5, "esperando_aprovacao")
        conversa = c.get(f"/api/canais/{canal['id']}/conversa").json()
        r = c.post(f"/api/canais/{canal['id']}/conversa", json={"texto": "Pautas mais curiosas, menos guerra.", "etapa_id": cinco["id"]})
        esperar(c, canal, 5, "esperando_aprovacao")
        fim = time.monotonic() + 5
        while len(claude.chamadas) < 4 and time.monotonic() < fim:
            time.sleep(0.05)
        esperar(c, canal, 5, "esperando_aprovacao")

        pendentes = [p for p in c.get(f"/api/canais/{canal['id']}/pautas").json() if p["aprovada"] is None]

    assert [e["nome"] for e in conversa["corrigiveis"]] == ["Micropúblico", "Dissecar formato", "Pautas"]
    assert r.status_code == 202, r.text
    assert "Pautas mais curiosas, menos guerra." in claude.chamadas[3].texto
    assert len(pendentes) == 15  # o lote refeito substitui as pendentes do anterior


def test_um_lote_novo_de_pautas_depois_do_primeiro_e_a_descartada_nao_volta(tmp_path):
    claude = ClaudeFalso(cenarios=["micropublico", "formato", "pautas"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        c.post("/api/fila/retomar")
        esperar(c, canal, 4, "concluida")
        c.post(f"/api/etapas/{etapa(c, canal, 5)['id']}/rodar")
        cinco = esperar(c, canal, 5, "esperando_aprovacao")
        c.put(f"/api/canais/{canal['id']}/pautas/1", json={"aprovada": True})
        c.put(f"/api/canais/{canal['id']}/pautas/2", json={"aprovada": False})
        c.post(f"/api/etapas/{cinco['id']}/aprovar")
        r = c.post(f"/api/etapas/{cinco['id']}/refazer")  # o "Gerar 15 pautas novas" depois do primeiro lote
        fim = time.monotonic() + 5
        while len(claude.chamadas) < 4 and time.monotonic() < fim:
            time.sleep(0.05)
        esperar(c, canal, 5, "esperando_aprovacao")
        lista = c.get(f"/api/canais/{canal['id']}/pautas").json()

    assert r.status_code == 200, r.text
    assert "Pauta nova 2 (descartada)" in claude.chamadas[3].texto  # o que foi descartado não volta no lote
    assert [p["numero"] for p in lista if p["aprovada"] is True] == [1]
    assert len([p for p in lista if p["aprovada"] is None]) == 15 and min(p["numero"] for p in lista if p["aprovada"] is None) == 3  # os números das pendentes substituídas voltam


def test_pautas_json_quebrado_nao_e_regravado_pelo_lote_novo(tmp_path):
    from servidor import pautas
    import pytest
    pasta = tmp_path
    (pasta / "pautas.json").write_text("[{quebrado", encoding="utf-8")
    (pasta / "pautas-novas.json").write_text(json.dumps({"pautas": [{"titulo": "Nova"}]}), encoding="utf-8")
    with pytest.raises(pautas.PautasInvalidas):
        pautas.receber_novas(pasta, 0)
    assert (pasta / "pautas.json").read_text(encoding="utf-8") == "[{quebrado"


def test_a_falha_antiga_nao_volta_quando_o_bloco_mais_novo_sai_da_linha(tmp_path):
    from tests.servidor.test_fila_e_roteiro import criar_video, esperar as esperar_video, etapa as etapa_video, rodar_roteiro
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha", "escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar_video(c, video, 6, "falhou")
        c.post(f"/api/etapas/{etapa_video(c, video, 6)['id']}/rodar")
        esperar_video(c, video, 6, "esperando_aprovacao")
        itens = [i for i in c.get("/api/fila").json()["itens"] if i["video_id"] == video["id"]]
        c.delete(f"/api/fila/{itens[-1]['id']}")
        depois = [i for i in c.get("/api/fila").json()["itens"] if i["video_id"] == video["id"]]

    assert [i["estado"] for i in itens] == ["concluido"]  # a falha antiga já tinha saído
    assert depois == []  # e não volta quando o bloco mais novo sai
