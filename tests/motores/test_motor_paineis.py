"""Os painéis à prova dos erros dos Shorts 06 e 07 (09/11): painel que entrava vazio (a lupa sem nada, a barra de fôlego
sem texto), número de barra que nunca chegava a aparecer ("UNS 5 DIAS") e lupa saindo transparente com a câmera andando.
O que já entrava no tempo certo não muda."""
import importlib.util
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_paineis", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def video(motor, tmp_path, cenas):
    proj = {"titulo": "Painéis", "arquivo_saida": "p.mp4", "voz": VOZ, "cenas": cenas}
    pasta = tmp_path / "p"
    pasta.mkdir(exist_ok=True)
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    linha = motor.Linha(proj, str(pasta), teste=True)
    return motor.Video(proj, linha), linha


def elemento(v, tipo):
    return next(e for e in v.elems if e.s["tipo"] == tipo)


FALA = "Uma viagem de mais de um mês a pé leva duas semanas para o mensageiro rápido."


def test_barras_entram_junto_da_primeira_barra_e_nao_vazias(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "barras", "barras": [{"rotulo": "A PÉ", "valor": "30 DIAS", "frac": 1, "em": ":semanas"}]}]}])
    barras = elemento(v, "barras")
    primeira = barras.s["barras"][0]["_t"]

    assert primeira - 0.6 <= barras.t0 <= primeira  # entra logo antes da barra, não vazio desde o começo da cena
    assert all(t >= barras.t0 - 0.01 for t, _som, _vol in barras.sfx)  # o som entra junto


def test_barra_que_comeca_perto_do_fim_mostra_o_numero(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "barras", "barras": [{"rotulo": "A PÉ", "valor": "30 DIAS", "frac": 1, "em": ":uma"},
                                                     {"rotulo": "EMERGÊNCIA", "valor": "5 DIAS", "frac": 0.17, "em": ":rapido"}]}]}])
    barras = elemento(v, "barras")
    ultima = barras.s["barras"][1]

    assert barras.t1 >= ultima["_t"] + 0.6  # fica na tela o bastante
    assert barras.enchida(ultima, barras.t1) > 0.6  # e a barra enche a tempo de o número aparecer


def test_barras_que_ja_entravam_no_tempo_certo_nao_mudam(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "barras", "em": ":uma", "barras": [{"rotulo": "A PÉ", "valor": "30", "frac": 1, "em": ":viagem"}]}]}])
    barras = elemento(v, "barras")

    assert barras.t0 == pytest.approx(linha.tempo(":uma", "S01"))
    assert barras.t1 == pytest.approx(linha.fim_cena("S01"))


def test_lupa_espera_o_que_vai_dentro_dela(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "lupa", "centro": [12, 42], "km": 40, "titulo": "A ESTRADA",
                        "elementos": [{"tipo": "icone", "icone": "castle", "pos": [12, 42], "em": ":semanas"}]}]}])
    lupa = elemento(v, "lupa")

    assert lupa.t0 >= lupa.filhos[0].t0 - 0.5


def test_lupa_termina_de_sair_antes_da_camera_viajar(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "lupa", "centro": [12, 42], "km": 40, "elementos": [{"tipo": "icone", "icone": "castle", "pos": [12, 42]}]}]},
        {"id": "S02", "texto": "Em Roma, o imperador espera a notícia.", "camera": [25, 38, 2.4], "elementos": []}])
    lupa = elemento(v, "lupa")

    assert lupa.t1 + lupa.sai <= linha.inicio["S02"] + 0.01  # a câmera só viaja depois que a lupa sumiu


def test_lupa_sem_viagem_da_camera_sai_como_sempre(motor, tmp_path):
    v, linha = video(motor, tmp_path, [
        {"id": "S01", "texto": FALA, "camera": [12, 42, 2.4],
         "elementos": [{"tipo": "lupa", "centro": [12, 42], "km": 40, "elementos": [{"tipo": "icone", "icone": "castle", "pos": [12, 42]}]}]},
        {"id": "S02", "texto": "Em Roma, o imperador espera a notícia.", "elementos": []}])
    lupa = elemento(v, "lupa")

    assert lupa.t1 == pytest.approx(linha.inicio["S02"])
