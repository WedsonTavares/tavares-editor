"""Tarefa 122i (21/11, pedido do Wedson): "se um ficou bugado, eu troco, refaço apenas ele"; "coloque regras aí ao refazer
esse quadro para não alterar as coisas [...] para não mudar o resultado lá, apenas corrigir erros". Na aba Quadro-chave
você escolhe as cenas; o Claude corrige só elas, e a trava do painel desfaz qualquer mudança fora delas e na fala."""
import json
from pathlib import Path

from servidor import correcao_das_cenas
from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_quadro_chave import ate_o_quadro_chave, painel_do_mapa

PROBLEMA = {"tipo": "legenda", "cena": "S02", "de": 3.0, "ate": 3.2, "texto": "a faixa '3 MESES' (S02) cobre a legenda."}


def projeto(video) -> dict:
    return json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))


def corrigir(c, video, cenas, comentario=""):
    return c.post(f"/api/videos/{video['id']}/quadro-chave/corrigir", json={"cenas": cenas, "comentario": comentario})


def test_corrigir_uma_cena_muda_so_ela(tmp_path):
    motor = MotorFalso(problemas_do_desenho=[[PROBLEMA], [PROBLEMA], [PROBLEMA], []])
    app, claude, _ = painel_do_mapa(tmp_path, motor=motor)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")
        antes, revisoes = projeto(video), len(claude.revisoes_feitas)

        r = corrigir(c, video, ["S02"], "a faixa está em cima da legenda")
        assert r.status_code == 200, r.text
        quadro = esperar(c, video, 7, "esperando_aprovacao")

        depois = projeto(video)
        assert depois["cenas"][1]["elementos"][0]["y"] == 380  # a correção pedida
        assert depois["cenas"][1]["fala"] == antes["cenas"][1]["fala"]  # a fala, já narrada, fica
        assert depois["cenas"][0] == antes["cenas"][0]  # a cena que não era para corrigir fica como estava
        pedido = claude.correcoes_feitas[0].texto
        assert "S02" in pedido and "a faixa está em cima da legenda" in pedido and PROBLEMA["texto"] in pedido
        assert 'Não mude "id", "texto", "fala"' in pedido
        assert len(claude.revisoes_feitas) == revisoes  # sem a revisão da IA nas outras cenas
        assert [a[0] for m, _, a in motor.chamadas[-2:]] == ["--revisao", "--quadros"]  # medido e desenhado de novo
        assert not (Path(video["pasta"]) / correcao_das_cenas.ARQUIVO).exists()
        assert list((Path(video["pasta"]) / "versoes").glob("*quadro-chave*/projeto.json"))  # o de antes guardado
        assert quadro["estado"] == "esperando_aprovacao"


def test_a_correcao_que_estraga_o_projeto_volta_como_estava(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path)
    claude.correcoes = ["estraga"]
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")
        antes = projeto(video)

        assert corrigir(c, video, ["S02"]).status_code == 200
        quadro = esperar(c, video, 7, "esperando_aprovacao")

        assert claude.correcoes_feitas  # rodou
        assert projeto(video) == antes
        assert "voltou como estava" in (quadro["mensagem"] or "")
        assert len(c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"]) == 3  # os quadros de antes ficam


def test_so_cenas_que_existem(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")

        assert corrigir(c, video, ["S09"]).status_code == 400
        assert corrigir(c, video, []).status_code == 422
        assert etapa(c, video, 7)["estado"] == "esperando_aprovacao"


def test_a_correcao_depois_de_aprovar_faz_a_etapa_seguinte_esperar(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
        assert etapa(c, video, 8)["estado"] != "bloqueada"

        assert corrigir(c, video, ["S01"]).status_code == 200
        esperar(c, video, 7, "esperando_aprovacao")

        assert etapa(c, video, 8)["estado"] == "bloqueada"  # rodaria com o desenho velho


def test_a_trava_leva_so_as_cenas_escolhidas():
    antes = {"titulo": "A", "voz": {"perfil": "x"}, "cenas": [
        {"id": "S01", "texto": "um", "fala": "um", "camera": [0, 0, 1], "elementos": []},
        {"id": "S02", "texto": "dois", "fala": "dois", "pausa_depois": 0.5, "camera": [1, 1, 1], "elementos": [{"tipo": "anel"}]}]}
    depois = json.loads(json.dumps(antes))
    depois["titulo"] = "B"
    depois["cenas"][0]["camera"] = [9, 9, 9]
    depois["cenas"][1].update({"fala": "outra", "pausa_depois": 0.1, "elementos": [{"tipo": "anel", "em": ":dois"}]})
    depois["cenas"].append({"id": "S03", "texto": "três"})

    corrigido, desfeito = correcao_das_cenas.travar(antes, depois, ["S02"])

    assert corrigido["titulo"] == "A" and corrigido["cenas"][0] == antes["cenas"][0] and len(corrigido["cenas"]) == 2
    assert corrigido["cenas"][1]["elementos"] == [{"tipo": "anel", "em": ":dois"}]
    assert corrigido["cenas"][1]["fala"] == "dois" and corrigido["cenas"][1]["pausa_depois"] == 0.5
    assert len(desfeito) == 5  # a S01, a fala e a pausa da S02, a S03 nova e o cabeçalho
