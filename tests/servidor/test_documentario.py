"""Tarefa 14: o estilo documentário de ponta a ponta no Longo, com a trava de tipo único de imagem (o que reprovou o Vídeo 01)."""
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar, etapa, rodar_roteiro

CANAL_DOC = {"nome": "Bíblia Explicada", "canal_modelo": "@BibleStories", "formato": "longo", "estilo": "documentario",
             "voz": {"id": "7de80535", "nome": "IA"}, "tipo_imagem": "pintura"}
VOZ = {"id": "7de80535", "nome": "IA", "idioma": "pt"}


def canal_doc(c, tmp_path, **extra) -> dict:
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
    return c.post(f"/api/nichos/{nicho['id']}/canais", json={**CANAL_DOC, **extra})


def ate_o_quadro_chave(c, tmp_path) -> dict:
    canal = canal_doc(c, tmp_path).json()
    video = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Piratas"}).json()
    rodar_roteiro(c, video)
    c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
    return video


def painel(tmp_path, cenarios=("escreve", "projeto_doc"), motor=None):
    motor = motor or MotorFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=list(cenarios)), motores=motor, conferente=ConferenteFalso())
    return app, motor


def test_o_canal_documentario_guarda_o_tipo_de_imagem(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
        sem_tipo = c.post(f"/api/nichos/{nicho['id']}/canais", json={**CANAL_DOC, "tipo_imagem": None})
        com_tipo = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DOC)

    assert sem_tipo.status_code == 400 and "tipo de imagem" in sem_tipo.json()["detail"]
    assert com_tipo.status_code == 201 and com_tipo.json()["tipo_imagem"] == "pintura"


def test_quadro_chave_do_documentario_confere_o_projeto_e_mostra_capa_e_grade(tmp_path):
    app, motor = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")
        quadros = c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"]

    projeto = __import__("json").loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
    assert ("documentario", Path(video["pasta"]), ["--quadro-chave"]) in motor.chamadas
    assert projeto["formato"] == {"largura": 1920, "altura": 1080, "fps": 30}
    assert projeto["arquivo_saida"] == "01_Piratas.mp4" and projeto["voz"]["perfil"] == "7de80535"
    assert quadros == ["capa.jpg", "grade.jpg"]


def test_a_trava_recusa_imagem_de_outro_tipo_com_a_lista(tmp_path):
    app, motor = painel(tmp_path, cenarios=("escreve", "projeto_doc_misturado"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        falhou = esperar(c, video, 7, "falhou")

    assert "Porto.jpg" in falhou["mensagem"] and "pintura" in falhou["mensagem"]
    assert not any(m == "documentario" for m, *_ in motor.chamadas)  # nada de baixar imagem com o projeto recusado


def test_secao_com_mais_de_4000_caracteres_e_recusada(tmp_path):
    app, _ = painel(tmp_path, cenarios=("escreve", "projeto_doc_longo"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        falhou = esperar(c, video, 7, "falhou")

    assert "4.000" in falhou["mensagem"] and "01" in falhou["mensagem"]


def test_imagem_que_nao_baixou_aparece_no_aviso_do_quadro_chave(tmp_path):
    app, _ = painel(tmp_path, motor=MotorFalso(faltando=["Galera.jpg"]))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        quadro = esperar(c, video, 7, "esperando_aprovacao")

    assert "Galera.jpg" in quadro["mensagem"]


def test_do_quadro_chave_ao_video_final_pelo_motor_do_documentario(tmp_path):
    app, motor = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
        r = c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": VOZ})
        final = esperar(c, video, 10, "esperando_aprovacao", limite=10)
        partes = c.get(f"/api/videos/{video['id']}/narracao").json()["partes"]

    pasta = Path(video["pasta"])
    assert r.status_code == 200, r.text
    assert (pasta / "audio" / "01.wav").exists() and (pasta / "audio" / "02.wav").exists()
    assert [(p["cena"], p["pronta"]) for p in partes] == [("01", True), ("02", True)]  # a aba Narração mostra as seções
    assert (pasta / "01_Piratas.mp4").exists() and (pasta / "descricao_final.txt").exists()
    assert final["estado"] == "esperando_aprovacao"


def test_ajuste_narra_de_novo_so_a_secao_que_mudou(tmp_path):
    app, motor = painel(tmp_path, cenarios=("escreve", "projeto_doc", "ajuste_doc"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
        c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": VOZ})
        ajustes = esperar(c, video, 10, "esperando_aprovacao", limite=10)
        motor.narradas.clear()
        c.post(f"/api/etapas/{ajustes['id']}/reprovar", json={"comentario": "Conte a virada de outro jeito."})
        time.sleep(0.2)
        esperar(c, video, 10, "esperando_aprovacao", limite=10)

    assert motor.narradas == ["02"]
    assert list((Path(video["pasta"]) / "versoes").glob("*/01_Piratas.mp4"))  # o vídeo anterior foi guardado


def test_mudar_o_tipo_de_imagem_do_canal(tmp_path):
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        canal = canal_doc(c, tmp_path).json()
        r = c.put(f"/api/canais/{canal['id']}/tipo-imagem", json={"tipo_imagem": "gravura"})
        invalido = c.put(f"/api/canais/{canal['id']}/tipo-imagem", json={"tipo_imagem": "desenho"})

    assert r.status_code == 200 and r.json()["tipo_imagem"] == "gravura"
    assert invalido.status_code == 422
    assert __import__("json").loads((Path(canal["pasta"]) / "canal.json").read_text(encoding="utf-8"))["tipo_imagem"] == "gravura"


def test_tipo_de_imagem_so_no_documentario(tmp_path):
    from tests.servidor.test_fila_e_roteiro import criar_canal
    app, _ = painel(tmp_path)
    with cliente(app) as c:
        mapa = criar_canal(c, tmp_path)
        r = c.put(f"/api/canais/{mapa['id']}/tipo-imagem", json={"tipo_imagem": "foto"})

    assert r.status_code == 400


def test_quadro_chave_do_documentario_avisa_a_fala_repetida_entre_secoes(tmp_path):
    app, _ = painel(tmp_path, cenarios=("escreve", "projeto_doc_repetido"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        quadro = esperar(c, video, 7, "esperando_aprovacao")

    assert "seções" in quadro["mensagem"] and "duas vezes" in quadro["mensagem"] and "Roma passava fome" in quadro["mensagem"]


def test_ajuste_do_documentario_que_repete_a_fala_avisa_no_video_final(tmp_path):
    app, _ = painel(tmp_path, cenarios=("escreve", "projeto_doc", "ajuste_doc_repetido"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
        c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": VOZ})
        ajustes = esperar(c, video, 10, "esperando_aprovacao", limite=10)
        assert "duas vezes" not in (ajustes["mensagem"] or "")
        c.post(f"/api/etapas/{ajustes['id']}/reprovar", json={"comentario": "Comece a virada lembrando da fome."})
        time.sleep(0.2)
        final = esperar(c, video, 10, "esperando_aprovacao", limite=10)

    assert "Vídeo final conferido" in final["mensagem"] and "seções" in final["mensagem"] and "duas vezes" in final["mensagem"]


def test_o_botao_de_like_do_projeto_e_conferido_antes_de_montar(tmp_path):
    """Tarefa 31: o "curtir" do documentário aponta para uma seção que existe e para uma palavra da narração dela
    (sem acento nem maiúscula, como o motor procura); fora disso, o painel recusa antes de baixar ou narrar."""
    import json

    import pytest

    from servidor import projeto_documentario
    (tmp_path / "narracao").mkdir()
    (tmp_path / "narracao" / "01.txt").write_text("Se isso já te surpreendeu, deixa o like, porque agora piora.", encoding="utf-8")

    def com(curtir):
        (tmp_path / "projeto.json").write_text(json.dumps({
            "titulo": "Piratas", "capa": {"imagem": "Pompeu.jpg", "linha1": "PIRATAS"},
            "secoes": [{"id": "01", "titulo": "Abertura", "texto": "narracao/01.txt", "imagens": ["Pompeu.jpg"]}],
            "tipos_das_imagens": {"Pompeu.jpg": "pintura"}, "curtir": curtir}), encoding="utf-8")
        return projeto_documentario.validar_e_completar(tmp_path, "pintura", None, "01_Piratas.mp4")

    assert com({"secao": "01", "em": "Like"})["curtir"]["em"] == "Like"
    assert com({"secao": "01", "em": "surpreendeu"})  # sem acento, como o motor compara
    for errado, aviso in (({"secao": "02", "em": "like"}, "seção 02, que não existe"),
                          ({"secao": "01", "em": "curte"}, "não está na narração da seção 01"),
                          ({"secao": "01", "em": "like", "x": 3}, "curtir")):
        with pytest.raises(projeto_documentario.ProjetoInvalido, match=aviso):
            com(errado)
