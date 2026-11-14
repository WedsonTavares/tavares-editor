"""Tarefas 102, 103 e 105: o estilo Material dinâmico no painel (o perfil da Edilaine). Pedidos do Wedson (14/11):
"hoje ela vai usar o editor Tavares para criar os próximos vídeos"; "mandar o conteúdo, o áudio, o vídeo, emojis e sons,
tudo dentro da pasta Edilaine Tavares"; "4K 60 quadros ou 1440p 60, dependendo do bruto, e o shorts 1080p"; "não mexa
em nada que já foi feito". O canal desse estilo faz o vídeo com o material; a decupagem leva as regras de qualidade da
sessão do Zelda e a mídia comum do perfil; o painel põe a qualidade de saída pelo bruto. Os outros estilos não mudam."""
import json
from pathlib import Path

import pytest
from PIL import Image

from servidor import material, roteiro_de_edicao
from servidor.etapas import Etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar, wav_mudo
from tests.servidor.test_decupagem import ate_a_decupagem
from tests.servidor.test_fila_e_roteiro import criar_canal, esperar

CANAL_DINAMICO = {"nome": "Hyrule no PC", "canal_modelo": "@RetroJao", "formato": "vertical", "estilo": "dinamico",
                  "voz": {"id": "7de80535", "nome": "IA"}}


def criar_canal_dinamico(c, raiz: Path, com_midia_comum=True) -> dict:
    perfil = c.post("/api/perfis", json={"nome": "Edilaine Tavares", "pasta_estudio": str(raiz / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Jogos"}).json()
    r = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DINAMICO)
    assert r.status_code == 201, r.text
    if com_midia_comum:
        sons = raiz / "estudio" / material.MIDIA_COMUM / "efeitos_sonoros"
        sons.mkdir(parents=True)
        wav_mudo(sons / "ding.wav", segundos=0.5)
    return r.json()


def test_o_catalogo_tem_o_material_dinamico_e_os_outros_continuam(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        estilos = {e["id"]: e for e in c.get("/api/estilos").json()}

    assert estilos["dinamico"]["disponivel"] and estilos["dinamico"]["formatos"] == ["vertical", "longo"]
    assert estilos["mapa"]["disponivel"] and estilos["documentario"]["disponivel"]
    assert Etapas.suportada("ajustes", "dinamico") and Etapas.suportada("ajustes", "mapa")
    assert not Etapas.suportada("ajustes", "explicador-vox")  # os que não rodam continuam de fora


def test_no_dinamico_o_video_e_feito_com_o_material_short_ou_longo(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal_dinamico(c, tmp_path)
        pelo_titulo = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Zelda no PC"})
        short = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Zelda no PC", "jeito": "material"})
        longo = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Zelda inteiro", "jeito": "material",
                                                                  "formato": "longo"})
        lista = {v["titulo"]: v for v in c.get(f"/api/canais/{canal['id']}/videos").json()}

    assert pelo_titulo.status_code == 400 and "material" in pelo_titulo.json()["detail"]
    assert short.status_code == 201 and longo.status_code == 201, longo.text
    assert lista["Zelda inteiro"]["formato_proprio"] == "longo" and lista["Zelda inteiro"].get("tema_proprio") is None
    assert lista["Zelda no PC"]["formato_proprio"] is None


def test_a_pauta_da_busca_do_dia_vira_video_pelo_material(tmp_path):
    """14/11, no canal Gamer Diny: a busca do dia trouxe 3 pautas e elas não apareciam. No dinâmico, a pauta aprovada vira
    um vídeo pelo material, com os fatos dela no pauta.md (e não o roteiro narrado); "começar" não põe nada na fila,
    porque o material vem antes."""
    from tests.servidor.test_pautas import PAUTAS
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal_dinamico(c, tmp_path)
        (Path(canal["pasta"]) / "pautas.json").write_text(json.dumps(PAUTAS, ensure_ascii=False), encoding="utf-8")
        pela_pauta = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 2, "jeito": "material", "comecar": True})
        narrada = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": 3, "comecar": True})
        etapas = c.get(f"/api/videos/{pela_pauta.json()['id']}/etapas").json() if pela_pauta.status_code == 201 else []

    assert pela_pauta.status_code == 201, pela_pauta.text
    pasta = Path(pela_pauta.json()["pasta"])
    assert "Agripa" in (pasta / "pauta.md").read_text(encoding="utf-8")
    assert (pasta / "material" / "gravacoes").is_dir() and pela_pauta.json()["jeito"] == "material"
    assert all(e["estado"] != "na_fila" for e in etapas)  # nada roda antes de o material chegar
    assert narrada.status_code == 400  # pelo jeito narrado, continua recusado


def test_o_longo_pelo_material_continua_so_do_dinamico(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)  # mapa ilustrado
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Roma", "jeito": "material", "formato": "longo"})

    assert r.status_code == 400  # como antes: o longo do mapa é em takes, pelo título ou pela pauta


def test_a_decupagem_do_dinamico_leva_as_regras_e_a_midia_comum(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal_dinamico(c, tmp_path)
        video = ate_a_decupagem(c, tmp_path, canal)
        esperar(c, video, 7, "esperando_aprovacao", limite=15)

    pedido = claude.chamadas[0].texto
    assert "Material dinâmico" in pedido and "Hey! Listen!" in pedido  # as regras da sessão do Zelda
    assert "comum/efeitos_sonoros/ding.wav" in pedido  # a mídia comum, com a duração
    assert material.pasta_comum(Path(video["pasta"])) == (tmp_path / "estudio" / material.MIDIA_COMUM).resolve()
    roteiro = json.loads((Path(video["pasta"]) / roteiro_de_edicao.ARQUIVO).read_text(encoding="utf-8"))
    assert (roteiro["fps"], roteiro["altura"]) == (30, 1080)  # o bruto é um áudio e uma foto: o Short de 30 quadros


def test_a_decupagem_dos_outros_estilos_continua_a_de_sempre(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)  # canal do mapa ilustrado
        esperar(c, video, 7, "esperando_aprovacao", limite=15)

    pedido = claude.chamadas[0].texto
    assert "Material dinâmico" not in pedido and "comum/" not in pedido
    assert not (Path(video["pasta"]) / "material" / material.MIDIA_COMUM_ANOTADA).exists()
    roteiro = json.loads((Path(video["pasta"]) / roteiro_de_edicao.ARQUIVO).read_text(encoding="utf-8"))
    assert "fps" not in roteiro and "altura" not in roteiro


@pytest.mark.parametrize("formato, medidas, esperado", [
    ("vertical", [(3840, 2160, 60.0)], (60, 1080)),
    ("vertical", [(1920, 1080, 30.0)], (30, 1080)),
    ("longo", [(3840, 2160, 60.0), (1920, 1080, 30.0)], (60, 2160)),
    ("longo", [(2560, 1440, 59.94)], (60, 1440)),
    ("longo", [(1920, 1080, 60.0)], (60, 1080)),
    ("longo", [], (30, 1080)),  # só áudio e foto
])
def test_a_qualidade_de_saida_vem_do_bruto(formato, medidas, esperado):
    gravacoes = [{"largura": w, "altura": h, "fps": f} for w, h, f in medidas]

    assert roteiro_de_edicao.qualidade_pelo_bruto(formato, gravacoes) == esperado


def test_a_6m_mede_os_quadros_por_segundo_da_gravacao(tmp_path):
    import subprocess

    from servidor.conferencia_video import achar_ffmpeg
    arquivo = tmp_path / "jogo.mp4"
    subprocess.run([achar_ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=1:r=60", str(arquivo)], check=True)

    assert material.medir(arquivo)["fps"] == 60.0


def test_a_conferencia_aceita_a_resolucao_do_roteiro(tmp_path):
    import subprocess

    from servidor.conferencia_video import ConferenteDeVideo, achar_ffmpeg
    arquivo = tmp_path / "longo.mp4"
    subprocess.run([achar_ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=2560x1440:d=1:r=60", "-f", "lavfi", "-i",
                    "sine=d=1", "-shortest", str(arquivo)], check=True)

    sem = {i.nome: i.ok for i in ConferenteDeVideo().conferir(arquivo, "longo", None, "", 60).itens}
    com = {i.nome: i.ok for i in ConferenteDeVideo().conferir(arquivo, "longo", None, "", 60, tamanho=(2560, 1440)).itens}

    assert sem["Resolução"] is False and com["Resolução"] is True  # o padrão continua 1920x1080
