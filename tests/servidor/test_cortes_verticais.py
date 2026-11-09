"""Tarefa 24, parte A (decisão Q41 e resposta do Wedson em 08/11): os cortes verticais marcados na decupagem de um
vídeo Longo do meu material viram vídeos filhos no mesmo canal, numerados em seguida, montados em 1080x1920 e com o
mesmo material do pai, sem copiar nada."""
import json
from pathlib import Path

from PIL import Image

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar, wav_mudo
from tests.servidor.test_documentario import CANAL_DOC
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_material import video_de_material


def longo_com_cortes_verticais(c, tmp_path) -> dict:
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
    canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DOC).json()
    video = video_de_material(c, tmp_path, canal)
    c.put(f"/api/videos/{video['id']}/material/opcoes", json={"cortes_verticais": True})
    pasta = Path(video["pasta"]) / "material"
    wav_mudo(pasta / "audios" / "abertura.wav", segundos=3.0)
    Image.new("RGB", (1200, 800), "white").save(pasta / "fotos" / "coliseu.jpg")
    c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
    c.post("/api/fila/retomar")
    return {**video, "canal": canal}


def test_aprovar_a_decupagem_cria_os_cortes_verticais_no_mesmo_canal(tmp_path):
    conferente = ConferenteFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=MotorFalso(), conferente=conferente)
    with cliente(app) as c:
        pai = longo_com_cortes_verticais(c, tmp_path)
        decupagem = esperar(c, pai, 7, "esperando_aprovacao", limite=20)
        c.post(f"/api/etapas/{decupagem['id']}/aprovar")
        videos = c.get(f"/api/canais/{pai['canal']['id']}/videos").json()
        filho = next(v for v in videos if v["id"] != pai["id"])
        etapas_do_filho = {e["chave"]: e["estado"] for e in c.get(f"/api/videos/{filho['id']}/etapas").json()}
        material_do_filho = c.get(f"/api/videos/{filho['id']}/material").json()
        quadro = esperar(c, filho, 8, "esperando_aprovacao", limite=15)
        c.post(f"/api/etapas/{quadro['id']}/aprovar")
        esperar(c, filho, 10, "esperando_aprovacao", limite=15)  # montado e conferido
        apagar_o_pai = c.delete(f"/api/videos/{pai['id']}")

    pasta_filho = Path(filho["pasta"])
    roteiro = json.loads((pasta_filho / "roteiro-de-edicao.json").read_text(encoding="utf-8"))
    assert (filho["numero"], filho["titulo"], filho["relacao"], filho["pai_numero"]) == (2, "A chegada em Roma", "vertical", 1)
    assert roteiro["formato"] == "vertical" and [t["id"] for t in roteiro["trechos"]] == ["T01"]
    assert not (pasta_filho / "material").exists()  # o mesmo material do pai, sem copiar
    assert sorted(i["nome"] for i in material_do_filho["itens"]) == ["abertura.wav", "coliseu.jpg"]
    assert etapas_do_filho["material"] == etapas_do_filho["decupagem"] == "concluida"  # vêm do pai
    assert quadro["estado"] == "esperando_aprovacao"  # o quadro-chave do filho já rodou sozinho
    filho_conferido = next(ch for ch in conferente.chamadas if ch[0].parent == pasta_filho)
    assert filho_conferido[1] == "vertical"  # o vídeo final do filho é conferido como Vertical (1080x1920), num canal Longo
    assert apagar_o_pai.status_code == 409 and "02" in apagar_o_pai.json()["detail"]


def test_aprovar_de_novo_nao_duplica_os_filhos(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        pai = longo_com_cortes_verticais(c, tmp_path)
        decupagem = esperar(c, pai, 7, "esperando_aprovacao", limite=20)
        c.post(f"/api/etapas/{decupagem['id']}/aprovar")
        esperar(c, pai, 8, "esperando_aprovacao", limite=15)  # com o quadro-chave do pai rodando, refazer é recusado
        c.post(f"/api/etapas/{decupagem['id']}/refazer")
        c.post(f"/api/etapas/{decupagem['id']}/rodar")
        de_novo = esperar(c, pai, 7, "esperando_aprovacao", limite=20)
        c.post(f"/api/etapas/{de_novo['id']}/aprovar")
        videos = c.get(f"/api/canais/{pai['canal']['id']}/videos").json()

    assert len(videos) == 2


def test_o_filho_nao_manda_arquivo_nem_opcao_para_o_material_do_pai(tmp_path):
    from servidor import material
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        pai = longo_com_cortes_verticais(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, pai, 7, 'esperando_aprovacao', limite=20)['id']}/aprovar")
        filho = next(v for v in c.get(f"/api/canais/{pai['canal']['id']}/videos").json() if v["id"] != pai["id"])
        envio = c.put(f"/api/videos/{filho['id']}/material/audios/nova.wav", content=b"x")
        opcoes = c.put(f"/api/videos/{filho['id']}/material/opcoes", json={"cortes_verticais": False})
        tela = c.get(f"/api/videos/{filho['id']}/material").json()

    apontador = json.loads((Path(filho["pasta"]) / material.COMPARTILHADO).read_text(encoding="utf-8"))
    assert "\\" not in apontador["video"] and apontador["video"].startswith("../")  # com "/": abre no Windows e no Linux
    assert envio.status_code == 400 and "origem" in envio.json()["detail"]
    assert opcoes.status_code == 409 and tela["compartilhado"] is True
    assert not (Path(pai["pasta"]) / "material" / "audios" / "nova.wav").exists()
