"""Tarefa 61b: de onde vêm as figurinhas e os retratos do visual Atlas. A foto real vem do Wikimedia Commons (nome e licença
conferidos, como a foto de hoje); o objeto ou o desenho é gerado no ComfyUI (FLUX) pelo pedido em inglês; o BiRefNet recorta.
O painel liga o ComfyUI só para isso e desliga no fim (ele ocupa 17 GB de memória). Aqui o ComfyUI e o Commons são de
mentira."""
import io
import json
from pathlib import Path

import pytest
from PIL import Image

from servidor import figurinhas, fotos_da_internet
from tests.servidor.apoio import ClaudeFalso, ComfyUIFalso, MotorFalso, cliente, montar
from tests.servidor.test_quadro_chave import ate_o_quadro_chave
from tests.servidor.test_fila_e_roteiro import esperar

PIMENTA = "a cartoon red chili pepper, 3D render, plain white background"
KARL = "Karl Bushby 2014.jpg"


def projeto_com(*elementos):
    return {"titulo": "Andarilho", "cenas": [{"id": "S01", "texto": "Ele saiu do Chile andando.", "camera": [-70.0, -40.0, 1.0],
                                              "elementos": list(elementos)}]}


@pytest.fixture
def commons(monkeypatch):
    """Um Commons de mentira: a foto do Karl existe com CC BY-SA; a "Proibida.jpg" é NC."""
    jpeg = io.BytesIO(); Image.new("RGB", (800, 1200), (120, 80, 40)).save(jpeg, "JPEG"); jpeg = jpeg.getvalue()
    infos = {KARL: {"url": "https://x/karl.jpg", "pagina": "https://commons.wikimedia.org/wiki/File:Karl", "licenca": "CC BY-SA 4.0",
                    "autor": "Fulano"},
             "Proibida.jpg": {"url": "https://x/p.jpg", "pagina": "p", "licenca": "CC BY-NC 2.0", "autor": "Beltrano"}}
    monkeypatch.setattr(fotos_da_internet, "consultar", lambda nome: infos.get(nome))
    monkeypatch.setattr(fotos_da_internet, "baixar", lambda url: jpeg)
    monkeypatch.setattr(fotos_da_internet, "parecidos", lambda nome: ["Karl Bushby 2014.jpg"])


def test_o_desenho_e_gerado_recortado_e_guardado_uma_vez(tmp_path):
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA})

    assert figurinhas.preparar(tmp_path, projeto, comfy) == []
    assert figurinhas.preparar(tmp_path, projeto, comfy) == []  # na revisão, não gera de novo

    item = figurinhas.ler_registro(tmp_path)["gerar:" + PIMENTA]
    assert Image.open(tmp_path / "figurinhas" / item["arquivo"]).mode == "RGBA"
    assert [c[0] for c in comfy.chamadas] == ["liga", "gerar", "desliga"]  # liga só para isso e desliga no fim


def test_a_foto_do_commons_vira_figurinha_recortada_e_o_retrato_usa_a_foto(tmp_path, commons):
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "imagem": "File:" + KARL, "tela_cheia": True},
                          {"tipo": "retrato", "imagem": KARL, "pos": [-70.0, -50.0]})

    assert figurinhas.preparar(tmp_path, projeto, comfy) == []

    item = figurinhas.ler_registro(tmp_path)[KARL]
    assert (tmp_path / "figurinhas" / item["original"]).is_file() and item["arquivo"].endswith(".png")
    assert item["licenca"] == "CC BY-SA 4.0" and item["autor"] == "Fulano"
    assert [c[0] for c in comfy.chamadas] == ["liga", "recortar", "desliga"]  # a mesma foto serve aos dois
    assert "Karl Bushby 2014.jpg: Fulano, CC BY-SA 4.0" in figurinhas.para_a_descricao(tmp_path, projeto)


def test_so_o_retrato_nao_liga_o_comfyui(tmp_path, commons):
    comfy = ComfyUIFalso()

    assert figurinhas.preparar(tmp_path, projeto_com({"tipo": "retrato", "imagem": KARL, "pos": [-70.0, -50.0]}), comfy) == []
    assert comfy.chamadas == []


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "figurinha", "imagem": "Proibida.jpg"}, "licença 'CC BY-NC 2.0'"),
    ({"tipo": "figurinha", "imagem": "Karl Bushbi.jpg"}, "parecidos: Karl Bushby 2014.jpg"),
])
def test_a_foto_que_nao_serve_volta_para_a_ia_com_o_motivo(tmp_path, commons, elemento, trecho):
    comfy = ComfyUIFalso()

    problemas = figurinhas.preparar(tmp_path, projeto_com(elemento), comfy)

    assert any(trecho in p for p in problemas)
    assert comfy.chamadas == []  # a foto errada volta antes de gastar tempo no ComfyUI


def test_sem_comfyui_o_aviso_sai_em_portugues(tmp_path):
    with pytest.raises(figurinhas.SemComfyUI) as erro:
        figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": PIMENTA}), ComfyUIFalso(instalado=False))

    assert "ComfyUI" in str(erro.value) and "D:" in str(erro.value)


def test_desenhos_demais_num_video_voltam_para_a_ia(tmp_path):
    elementos = [{"tipo": "figurinha", "gerar": f"a cartoon object number {i}, plain white background"}
                 for i in range(figurinhas.GERADAS_NO_MAXIMO + 1)]

    problemas = figurinhas.preparar(tmp_path, projeto_com(*elementos), ComfyUIFalso())

    assert any("no máximo" in p for p in problemas)


def test_o_quadro_chave_do_atlas_prepara_as_figurinhas_antes_do_motor(tmp_path):
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}, "em": ":chile"})
    comfy = ComfyUIFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso(),
                     comfyui=comfy)
    with cliente(app) as c:
        canal = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{canal['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao")

    assert "gerar:" + PIMENTA in figurinhas.ler_registro(Path(video["pasta"]))
    assert [c[0] for c in comfy.chamadas] == ["liga", "gerar", "desliga"]


def test_sem_memoria_para_o_flux_a_etapa_para_com_o_aviso_e_nao_degrada(tmp_path):
    """11/11: com o VoiceStudio aberto sobravam uns 12 GB, e o FLUX precisa de uns 20; o ComfyUI caiu e levou memória do PC
    junto. Agora ele nem liga, e o aviso vai para o Wedson: a IA não troca a figurinha por ícone escondido."""
    with pytest.raises(figurinhas.SemComfyUI) as erro:
        figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": PIMENTA}), ComfyUIFalso(sem_memoria=True))

    assert "memória" in str(erro.value)


def test_o_quadro_chave_sem_memoria_para_e_avisa_o_wedson(tmp_path):
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}})
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), comfyui=ComfyUIFalso(sem_memoria=True))
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        falha = esperar(c, video, 7, "falhou")

    assert "memória" in falha["mensagem"] and "ComfyUI" in falha["mensagem"]
    assert len(claude.chamadas) == 2  # o roteiro e o projeto: o problema não voltou para a IA trocar a figurinha


def test_a_memoria_conta_o_que_a_paginacao_ainda_pode_crescer():
    """11/11: com o VoiceStudio aberto sobravam 15,2 GB, e a trava recusava; mas a paginação do C: cresce sozinha de 16 até
    40 GB. Agora conta a folga até o máximo configurado, sem passar do espaço livre no disco."""
    from servidor.comfyui import GB, folga_da_paginacao

    no_c = [r"C:\pagefile.sys 16384 40960"]
    assert folga_da_paginacao(no_c, 16 * GB, lambda d: 124 * GB) == 24 * GB  # cresce até os 40 GB
    assert folga_da_paginacao(no_c, 16 * GB, lambda d: 10 * GB) == 8 * GB    # o disco quase cheio limita
    assert folga_da_paginacao([r"?:\pagefile.sys"], 16 * GB, lambda d: 124 * GB) == 0  # a do Windows: incerta, não conta
    assert folga_da_paginacao([r"C:\pagefile.sys 0 0"], 16 * GB, lambda d: 124 * GB) == 0
