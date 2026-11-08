"""Tarefa 21: as contas do motor de edição que não precisam do FFmpeg (rápidas, fora do marcador lento)."""
import importlib.util

from tests.motores.conftest import RAIZ

_spec = importlib.util.spec_from_file_location("editar_material", RAIZ / "motores" / "edicao" / "editar_material.py")
motor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(motor)


def test_sem_rosto_o_corte_fica_no_centro_e_com_rosto_nunca_sai_da_imagem():
    assert motor.expressao_x([], 1920, 608) == str(round((1920 - 608) / 2))
    expr = motor.expressao_x([(0.0, 0.02), (1.0, 0.98)], 1920, 608)  # rosto colado nas bordas
    numeros = [float(n) for n in __import__("re").findall(r"(?<![\w.])-?\d+\.\d+(?![\w.])", expr)]
    assert min(numeros) >= 0 and max(numeros) <= 1920 - 608 + 0.1


def test_a_legenda_vai_em_poucas_palavras_com_a_da_vez_em_amarelo():
    from servidor.roteiro_de_edicao import Legenda
    palavras = [{"palavra": p, "inicio": i * 0.4, "fim": i * 0.4 + 0.3} for i, p in enumerate("um dois três quatro cinco".split())]
    palavras.append({"palavra": "seis", "inicio": 4.0, "fim": 4.3})  # depois de uma pausa: bloco novo

    ass = motor.legenda_ass(palavras, 1080, 1920, True, Legenda(), "Tavares Montserrat-Black", no_meio=[(3.9, 5.0)])

    linhas = [linha for linha in ass.splitlines() if linha.startswith("Dialogue:")]
    amarelo, branco = motor.cor_ass("#FFD400"), motor.cor_ass("#FFFFFF")
    assert len(linhas) == 6 and amarelo == "&H0000D4FF&"
    assert linhas[0].endswith(f"{{\\c{amarelo}}}UM{{\\c{branco}}} DOIS TRÊS") and "\\fscx70" in linhas[0]  # o pulinho
    assert "\\fscx70" not in linhas[1]  # só na entrada do bloco
    assert linhas[3].endswith(f"{{\\c{amarelo}}}QUATRO{{\\c{branco}}} CINCO")
    assert "\\pos(540,960)" in linhas[5] and "\\pos(" not in linhas[0]  # com a cena em cima, a legenda sobe para o meio
    assert "Style: Legenda,Tavares Montserrat-Black,78," in ass


def test_o_estilo_pedido_na_conversa_vale_so_para_aquele_video():
    from servidor.roteiro_de_edicao import Legenda
    estilo = Legenda(destaque="#22CC55", palavras_por_vez=1, maiusculas=False, pop=False, altura=0.4)
    palavras = [{"palavra": p, "inicio": i * 0.4, "fim": i * 0.4 + 0.3} for i, p in enumerate("Roma era grande".split())]

    ass = motor.legenda_ass(palavras, 1080, 1920, True, estilo, "X")

    linhas = [linha for linha in ass.splitlines() if linha.startswith("Dialogue:")]
    assert len(linhas) == 3 and linhas[0].endswith(f"{{\\c{motor.cor_ass('#22CC55')}}}Roma{{\\c{motor.cor_ass('#FFFFFF')}}}")
    assert ",768,1" in ass and "fscx" not in ass  # 40% da altura, sem pulinho


def test_a_fonte_ganha_um_nome_so_dela(tmp_path):
    """As três Montserrat do mapa se chamam "Montserrat Thin" por dentro: com nome próprio, o libass não confunde."""
    from PIL import ImageFont
    origem = motor.FONTES / "Montserrat-Black.ttf"
    assert motor.familia_da_fonte(origem) == "Montserrat Thin"
    copia = tmp_path / "Montserrat-Black.ttf"

    motor.fonte_com_nome(origem, copia, "Tavares Montserrat-Black")

    assert motor.familia_da_fonte(copia) == "Tavares Montserrat-Black"
    assert ImageFont.truetype(str(copia), 40).getbbox("ROMA")[2] > 0  # a fonte continua abrindo


def test_instantes_do_quadro_chave():
    assert motor.instantes("1,50%,fim", 10.0) == [1.0, 5.0, 9.9]
