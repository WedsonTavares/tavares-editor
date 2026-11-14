"""Tarefa 100d, o 3.0: o quadro-chave do take do vídeo longo. Ele sai deitado, no Atlas 2.0, começa na câmera em que o
take anterior parou, termina limpo (menos o último, que fecha o vídeo) e mostra os capítulos dele, numerados no vídeo
inteiro. O número e o nome do capítulo vêm do roteiro aprovado; o Claude só diz em que cena cada um começa. O Short
continua como está (pedido do Wedson em 13/11: "cuidado pra n afetar o atlas 2.0 short")."""
import json

import pytest

from servidor import takes
from servidor.etapas import PEDIDOS, Etapas
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}
DO_TAKE_2 = {"take": 2, "de": 4, "capitulos": [{"numero": 4, "titulo": "A Guerra do Pacífico"},
                                                {"numero": 5, "titulo": "O tratado de 1904"}],
             "fim_limpo": True, "camera_inicial": [-68.5, -21.5, 2.2]}


def escrever(tmp_path, capitulos=None, **extra):
    arquivo = tmp_path / "projeto.json"
    bruto = {"titulo": "Bolívia", "cenas": [
        {"id": "S01", "texto": "Em 1879 começou a guerra.", "camera": [-70.4, -23.6, 3.0], "elementos": []},
        {"id": "S02", "texto": "O Chile ficou com o litoral.", "camera": [-70.0, -22.0, 2.5], "elementos": []},
        {"id": "S03", "texto": "Em 1904 veio o tratado do mar.", "camera": [-68.1, -16.5, 2.0], "elementos": []}], **extra}
    if capitulos is not None:
        bruto["capitulos"] = capitulos
    arquivo.write_text(json.dumps(bruto, ensure_ascii=False), encoding="utf-8")
    return arquivo


def test_o_take_sai_deitado_com_a_camera_de_entrada_o_fim_limpo_e_os_capitulos_do_roteiro(tmp_path):
    arquivo = escrever(tmp_path, [{"em": "S01"}, {"em": "S03:tratado", "titulo": "Outro nome", "numero": 9}])

    projeto = validar_e_completar(arquivo, VOZ, "t.mp4", "atlas2", laco=False, formato="deitado", take=DO_TAKE_2)

    assert projeto["formato"] == "deitado" and projeto["laco"] is False and projeto["fim_limpo"] is True
    assert projeto["fps"] == 30  # o vídeo longo sai a 30 quadros (o Short do Atlas 2.0 continua a 60)
    assert projeto["camera_inicial"] == [-68.5, -21.5, 2.2]
    assert projeto["capitulos"] == [{"numero": 4, "titulo": "A Guerra do Pacífico", "em": "S01"},
                                    {"numero": 5, "titulo": "O tratado de 1904", "em": "S03:tratado"}]
    assert json.loads(arquivo.read_text(encoding="utf-8"))["capitulos"] == projeto["capitulos"]


def test_o_take_1_nao_tem_camera_de_entrada_e_o_ultimo_take_nao_termina_limpo(tmp_path):
    primeiro = {**DO_TAKE_2, "take": 1, "camera_inicial": None}
    ultimo = {**DO_TAKE_2, "take": 4, "fim_limpo": False}

    p1 = validar_e_completar(escrever(tmp_path, [{"em": "S01"}, {"em": "S02"}], camera_inicial=[0, 0, 1]), VOZ, "t.mp4",
                             "atlas2", laco=False, formato="deitado", take=primeiro)
    p4 = validar_e_completar(escrever(tmp_path, [{"em": "S01"}, {"em": "S02"}]), VOZ, "t.mp4", "atlas2", laco=False,
                             formato="deitado", take=ultimo)

    assert "camera_inicial" not in p1  # a câmera de entrada é do painel, nunca do Claude
    assert p4["fim_limpo"] is False and p4["camera_inicial"] == [-68.5, -21.5, 2.2]


@pytest.mark.parametrize("capitulos, motivo", [
    (None, "2 item"),                                  # o Claude esqueceu os capítulos
    ([{"em": "S01"}], "2 item"),                        # faltou um
    ([{"em": "S01"}, {"em": "S07"}], "S07"),             # a cena não existe
    ([{"em": "S01"}, {}], "capítulo 5"),                 # sem o "em"
    ([{"em": "S03"}, {"em": "S01"}], "ordem da fala"),    # fora de ordem
])
def test_os_capitulos_do_take_errados_voltam_para_o_claude_com_o_motivo(tmp_path, capitulos, motivo):
    with pytest.raises(ProjetoInvalido, match=motivo):
        validar_e_completar(escrever(tmp_path, capitulos), VOZ, "t.mp4", "atlas2", laco=False, formato="deitado",
                            take=DO_TAKE_2)


def test_o_short_nunca_leva_capitulos_camera_de_entrada_nem_fim_limpo(tmp_path):
    arquivo = escrever(tmp_path, [{"em": "S01", "titulo": "Capítulo"}], camera_inicial=[-68.5, -21.5, 2.2], fim_limpo=True)

    projeto = validar_e_completar(arquivo, VOZ, "01_Bolivia.mp4", "atlas2", laco=True)

    assert not {"capitulos", "camera_inicial", "fim_limpo", "formato"} & set(projeto)
    assert projeto["laco"] is True


def test_o_take_guarda_o_numero_os_capitulos_e_a_camera_de_entrada(tmp_path):
    pasta = tmp_path / "takes" / "02"
    pasta.mkdir(parents=True)
    takes.guardar_o_take(pasta, takes.Take(2, [takes.Capitulo(4, "A Guerra do Pacífico", ["a"]),
                                               takes.Capitulo(5, "O tratado de 1904", ["b"])]), 4)

    sem_camera = takes.do_projeto(pasta)
    (pasta / takes.CAMERA_INICIAL).write_text(json.dumps({"camera": [-68.5, -21.5, 2.2]}), encoding="utf-8")

    assert sem_camera == {**DO_TAKE_2, "camera_inicial": None}
    assert takes.do_projeto(pasta) == DO_TAKE_2


def test_o_pedido_do_take_explica_o_take_ao_claude():
    meio = takes.nota_do_quadro_chave(DO_TAKE_2)
    primeiro = takes.nota_do_quadro_chave({**DO_TAKE_2, "take": 1, "camera_inicial": None})
    ultimo = takes.nota_do_quadro_chave({**DO_TAKE_2, "take": 4, "fim_limpo": False})

    assert "Take 2 de 4" in meio and "Capítulo 4: A Guerra do Pacífico" in meio and '"capitulos"' in meio
    assert "parou" in meio and "termina limpo" in meio and "laço" in meio
    assert "abertura" in primeiro and "parou" not in primeiro
    assert "fecha o vídeo" in ultimo and "termina limpo" not in ultimo


def test_o_pedido_do_short_continua_o_de_sempre():
    tela, nota = Etapas._tela_do_quadro_chave({"relacao": None, "pasta": "x"})

    assert (tela, nota) == ("Vertical, 1080x1920", "")
    assert "({tela})" in (PEDIDOS / "quadro-chave-mapa.md").read_text(encoding="utf-8")
