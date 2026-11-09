"""Tarefa 25 (decisão Q42, "com opção de reaproveitamento futuro"): o banco de assets do perfil. A montagem registra as
imagens do documentário (com a licença do Wikimedia e o tipo da imagem), as fotos e músicas do meu material (licença
própria) e a música do canal, ligadas ao vídeo; o quadro-chave e o ajuste do documentário recebem as imagens do banco do
mesmo tipo e o painel traz a escolhida, com o crédito, sem baixar de novo; o Claude do pacote etiqueta os assets do vídeo
dele, e você corrige pela tela. O índice nunca é regravado a partir de uma leitura que falhou."""
import importlib.util
import json
import time
from pathlib import Path

import pytest

from servidor import banco_de_assets, projeto_documentario
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_documentario import VOZ, ate_o_quadro_chave
from tests.servidor.test_fila_e_roteiro import esperar, etapa, rodar_roteiro

VIDEO = {"id": 1, "numero": 1, "titulo": "Piratas", "canal_nome": "Roma Antiga"}


def ate_a_montagem_do_documentario(c, tmp_path) -> dict:
    video = ate_o_quadro_chave(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
    c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": VOZ})
    esperar(c, video, 10, "esperando_aprovacao", limite=10)
    return video


def imagem(tmp_path, nome: str, conteudo: bytes) -> Path:
    arq = tmp_path / "origem" / nome
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(conteudo)
    return arq


def test_o_nome_das_imagens_e_o_mesmo_do_motor_do_documentario():
    raiz = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("montar_video", raiz / "motores" / "documentario" / "montar_video.py")
    motor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(motor)
    for nome in ("Pompeu.jpg", "Galera romana (detalhe).JPG", "Coração de São Paulo.tif"):
        assert projeto_documentario.arquivo_da_imagem(nome) == motor.slug(nome)


def test_a_montagem_guarda_as_imagens_no_banco_do_perfil_e_a_busca_acha(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto_doc", "pacote"]), motores=MotorFalso(),
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_montagem_do_documentario(c, tmp_path)
        perfil = c.get("/api/perfis").json()[0]
        tudo = c.get(f"/api/perfis/{perfil['id']}/banco").json()
        busca = c.get(f"/api/perfis/{perfil['id']}/banco", params={"busca": "galera"}).json()
        pelo_canal = c.get(f"/api/perfis/{perfil['id']}/banco", params={"busca": "biblia"}).json()  # o canal que usou
        miniatura = c.get(f"/api/perfis/{perfil['id']}/banco/{busca[0]['id']}/arquivo")

    assert sorted(a["nome"] for a in tudo) == ["Galera.jpg", "Pompeu.jpg", "Porto.jpg"]
    galera = busca[0]
    assert len(busca) == 1 and galera["licenca"] == "CC BY-SA 4.0" and galera["origem"] == "Wikimedia Commons"
    assert galera["videos"][0]["id"] == video["id"] and galera["tipo_imagem"] == "pintura"
    assert len(pelo_canal) == 3
    assert miniatura.status_code == 200 and miniatura.content.startswith(b"\xff\xd8")


def test_o_quadro_chave_seguinte_recebe_o_banco_e_traz_a_imagem_sem_baixar(tmp_path):
    claude, motor = ClaudeFalso(cenarios=["escreve", "projeto_doc", "escreve", "projeto_doc"]), MotorFalso()
    app, *_ = montar(tmp_path, claude=claude, motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        ate_a_montagem_do_documentario(c, tmp_path)
        baixadas_no_primeiro = list(motor.baixadas)
        segundo = c.post("/api/canais/1/videos", json={"titulo": "Pompeu"}).json()  # o canal de teste é o 1
        rodar_roteiro(c, segundo)
        c.post(f"/api/etapas/{esperar(c, segundo, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, segundo, 7, "esperando_aprovacao", limite=10)

    pedido = [ch.texto for ch in claude.chamadas if "Wikimedia" in ch.texto][-1]  # o quadro-chave do segundo
    assert "Galera.jpg" in pedido and "Banco de imagens do perfil" in pedido
    assert sorted(baixadas_no_primeiro) == ["Galera.jpg", "Pompeu.jpg", "Porto.jpg"]
    assert motor.baixadas == baixadas_no_primeiro  # no segundo, nada foi baixado: as três vieram do banco
    pasta = Path(segundo["pasta"])
    creditos = json.loads((pasta / "creditos.json").read_text(encoding="utf-8"))
    assert (pasta / "imagens" / projeto_documentario.arquivo_da_imagem("Galera.jpg")).read_bytes() == b"\xff\xd8\xff\xe0Galera.jpg"
    assert creditos["Galera.jpg"]["licenca"] == "CC BY-SA 4.0"  # o crédito vai junto para a descrição


def test_o_ajuste_do_documentario_tambem_recebe_o_banco(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto_doc", "ajuste_doc"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_montagem_do_documentario(c, tmp_path)
        ajustes = etapa(c, video, 10)
        c.post(f"/api/etapas/{ajustes['id']}/reprovar", json={"comentario": "Conte a virada de outro jeito."})
        time.sleep(0.2)
        esperar(c, video, 10, "esperando_aprovacao", limite=10)

    assert "Banco de imagens do perfil" in claude.chamadas[-1].texto and "Galera.jpg" in claude.chamadas[-1].texto


def test_a_trava_do_tipo_unico_usa_o_campo_e_nao_a_etiqueta(tmp_path):
    estudio = tmp_path / "estudio"
    gravura = banco_de_assets.registrar(estudio, imagem(tmp_path, "Nero.jpg", b"gravura"), "imagem", "Nero.jpg", "Wikimedia Commons",
                                        {"licenca": "PD"}, VIDEO, ["pintura"], "gravura")  # etiqueta enganosa
    pintura = banco_de_assets.registrar(estudio, imagem(tmp_path, "Galera.jpg", b"pintura"), "imagem", "Galera.jpg",
                                        "Wikimedia Commons", {"licenca": "PD"}, VIDEO, [], "pintura")
    pasta = tmp_path / "video"
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"capa": {"imagem": "Nero.jpg"}, "secoes": [{"imagens": ["Galera.jpg"]}]}),
                                        encoding="utf-8")

    assert [i["id"] for i in banco_de_assets.imagens_do_banco_do_tipo(estudio, "pintura")] == [pintura["id"]]
    assert banco_de_assets.trazer_para_o_documentario(pasta, estudio, "pintura") == ["Galera.jpg"]  # a gravura fica no banco
    assert gravura["tipo_imagem"] == "gravura"


def test_arquivo_que_sumiu_do_banco_e_baixado_de_novo_sem_derrubar(tmp_path):
    estudio = tmp_path / "estudio"
    item = banco_de_assets.registrar(estudio, imagem(tmp_path, "Galera.jpg", b"x"), "imagem", "Galera.jpg", "Wikimedia Commons",
                                     {"licenca": "PD"}, VIDEO, [], "pintura")
    banco_de_assets.arquivo(estudio, item).unlink()
    pasta = tmp_path / "video"
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"capa": {"imagem": "Galera.jpg"}, "secoes": []}), encoding="utf-8")

    assert banco_de_assets.trazer_para_o_documentario(pasta, estudio, "pintura") == []
    assert not (pasta / "creditos.json").exists()  # sem crédito, o motor baixa como sempre


def test_indice_ilegivel_nunca_e_regravado_e_a_tela_avisa(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=[]), motores=MotorFalso(), conferente=ConferenteFalso())
    estudio = tmp_path / "estudio"
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(estudio)}).json()
        indice = banco_de_assets.pasta(estudio) / banco_de_assets.INDICE
        indice.parent.mkdir(parents=True, exist_ok=True)
        indice.write_text('[{"id": "abc", "nome": "meio gravado', encoding="utf-8")
        with pytest.raises(banco_de_assets.IndiceIlegivel):
            banco_de_assets.registrar(estudio, imagem(tmp_path, "a.jpg", b"a"), "foto", "a.jpg", "material", {}, VIDEO)
        tela = c.get(f"/api/perfis/{perfil['id']}/banco")

    assert indice.read_text(encoding="utf-8") == '[{"id": "abc", "nome": "meio gravado'  # nada foi gravado por cima
    assert tela.status_code == 409 and "não abriu" in tela.json()["detail"]
    assert not (banco_de_assets.pasta(estudio) / "indice.trava").exists()


def test_o_claude_do_pacote_etiqueta_so_os_assets_do_video_dele(tmp_path):
    estudio = tmp_path / "estudio"
    deste = banco_de_assets.registrar(estudio, imagem(tmp_path, "a.jpg", b"a"), "foto", "a.jpg", "material", {}, VIDEO)
    outro = banco_de_assets.registrar(estudio, imagem(tmp_path, "b.jpg", b"b"), "foto", "b.jpg", "material", {}, {**VIDEO, "id": 2})
    banco_de_assets.etiquetar(estudio, {deste["id"]: ["coliseu"], outro["id"]: ["lixo"]}, permitidos={deste["id"]})

    por_id = {i["id"]: i for i in banco_de_assets.ler(estudio)}
    assert "coliseu" in por_id[deste["id"]]["etiquetas"] and "lixo" not in por_id[outro["id"]]["etiquetas"]


def test_o_claude_do_pacote_etiqueta_os_assets_novos(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto_doc", "pacote_com_etiquetas"]), motores=MotorFalso(),
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_montagem_do_documentario(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 11, "concluida", limite=10)
        perfil = c.get("/api/perfis").json()[0]
        pompeu = c.get(f"/api/perfis/{perfil['id']}/banco", params={"busca": "general"}).json()

    assert pompeu and pompeu[0]["nome"] == "Pompeu.jpg" and "general romano" in pompeu[0]["etiquetas"]


def test_voce_corrige_as_etiquetas_pela_tela(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=[]), motores=MotorFalso(), conferente=ConferenteFalso())
    estudio = tmp_path / "estudio"
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(estudio)}).json()
        item = banco_de_assets.registrar(estudio, imagem(tmp_path, "Galera.jpg", b"x"), "imagem", "Galera.jpg",
                                         "Wikimedia Commons", {"licenca": "PD"}, VIDEO, ["errada"], "pintura")
        r = c.put(f"/api/perfis/{perfil['id']}/banco/{item['id']}/etiquetas", json={"etiquetas": ["Navio ", "mar", ""]})
        sumido = c.put(f"/api/perfis/{perfil['id']}/banco/000000000000/etiquetas", json={"etiquetas": ["x"]})

    assert r.status_code == 200 and r.json()["etiquetas"] == ["mar", "navio"]  # trocou, não somou
    assert sumido.status_code == 404


def test_a_musica_do_canal_usada_no_video_entra_no_banco(tmp_path):
    estudio, pasta = tmp_path / "estudio", tmp_path / "video"
    (pasta / "musica").mkdir(parents=True)
    (pasta / "musica" / "trilha.mp3").write_bytes(b"ID3 musica")
    guardados = banco_de_assets.registrar_o_que_o_video_usou(estudio, {**VIDEO, "pasta": str(pasta)})

    musica = banco_de_assets.buscar(estudio, "trilha")[0]
    assert guardados == ["trilha.mp3"] and musica["tipo"] == "musica" and "Roma Antiga" in musica["origem"]


def test_a_montagem_do_meu_material_guarda_fotos_e_musicas_com_licenca_propria(tmp_path):
    from tests.servidor.test_montagem_do_material import ate_o_video_final
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        esperar(c, video, 9, "concluida", limite=15)
        perfil = c.get("/api/perfis").json()[0]
        banco = c.get(f"/api/perfis/{perfil['id']}/banco").json()

    foto = next(a for a in banco if a["nome"] == "coliseu.jpg")
    assert foto["tipo"] == "foto" and foto["licenca"].startswith("própria") and foto["videos"][0]["id"] == video["id"]
    assert all(a["nome"] != "abertura.wav" for a in banco)  # a gravação e a fala são do vídeo, não vão para o banco
