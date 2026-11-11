"""Narração no VoiceStudio e montagem do mapa: voz confirmada, partes que dá para ouvir e refazer, prévia e final."""
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro
from tests.servidor.test_quadro_chave import ate_o_quadro_chave

DINI = {"id": "a1b2c3d4", "nome": "Dini", "idioma": "pt"}


def ate_a_narracao(c, tmp_path):
    video = ate_o_quadro_chave(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
    return video


def painel_completo(tmp_path, motor=None):
    motor = motor or MotorFalso()
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=motor)
    app.state.sistema_falso = sistema
    return app, motor, sistema


def confirmar(c, video, voz=DINI):
    return c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/confirmar-voz", json={"voz": voz})


def test_aprovar_o_quadro_chave_pede_a_confirmacao_da_voz(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)

        narracao = etapa(c, video, 8)
        assert narracao["estado"] == "pronta" and narracao["confirma_voz"] is True
        assert c.post(f"/api/etapas/{narracao['id']}/rodar").status_code == 409


def test_confirmar_a_voz_grava_no_projeto_e_narra_cada_cena(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)

        assert confirmar(c, video).status_code == 200

        esperar(c, video, 8, "concluida")
        import json
        projeto = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
        assert projeto["voz"]["perfil"] == "a1b2c3d4"
        partes = c.get(f"/api/videos/{video['id']}/narracao").json()["partes"]
        assert [(p["cena"], p["pronta"]) for p in partes] == [("S01", True), ("S02", True)]
        assert c.get(f"/api/videos/{video['id']}/narracao/S01.wav").headers["content-type"].startswith("audio/")


def test_voicestudio_fechado_falha_a_narracao_com_o_aviso(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        app.state.voicestudio_falso.ligado = False

        confirmar(c, video)

        assert "Abra o VoiceStudio" in esperar(c, video, 8, "falhou")["mensagem"]


def test_voz_com_texto_da_amostra_errado_para_antes_de_narrar(tmp_path):
    """09/11, Short 03: o texto da amostra do perfil trazia "por uma frota portuguesa", que a amostra não fala, e a voz
    leu isso no começo de 24 das 30 partes. Refazer a parte não adianta: o painel avisa antes de gerar."""
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        vs = app.state.voicestudio_falso
        vs.textos_da_amostra["a1b2c3d4"] = "Era a maior frota portuguesa jamais organizada por uma frota portuguesa."
        vs.transcricoes_da_amostra["a1b2c3d4"] = {"duracao": 3.6, "palavras": [
            {"palavra": p, "inicio": i, "fim": f} for p, i, f in (
                ("Era", 0.1, 0.4), ("a", 0.4, 0.5), ("maior", 0.5, 0.9), ("frota", 0.9, 1.4), ("portuguesa", 1.4, 2.1),
                ("jamais", 2.1, 2.6), ("organizada", 2.6, 3.6), ("por", 3.6, 3.6), ("uma", 3.6, 3.6),
                ("frota", 3.6, 3.6), ("portuguesa.", 3.6, 3.6))]}

        confirmar(c, video)

        mensagem = esperar(c, video, 8, "falhou")["mensagem"]
        assert '"Dini"' in mensagem and '"por uma frota portuguesa."' in mensagem and "VoiceStudio" in mensagem
        assert not [ch for ch in motor.chamadas if "--narracao" in ch[2]]
        assert not (Path(video["pasta"]) / "audio" / "S01.wav").exists()


def test_a_narracao_sai_em_portugues_mesmo_com_a_voz_marcada_em_outro_idioma(tmp_path):
    """O perfil "IA" estava marcado como English no VoiceStudio, e o Short 02 foi narrado assim. A Fábrica narra em
    português do Brasil: o idioma do perfil não decide."""
    import json
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)

        confirmar(c, video, voz={**DINI, "idioma": "English"})

        esperar(c, video, 8, "concluida")
        projeto = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
        assert projeto["voz"]["idioma"] == "pt"


def test_refazer_parte_de_projeto_narrado_em_ingles_volta_ao_portugues(tmp_path):
    import json
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 8, "concluida")
        esperar(c, video, 10, "esperando_aprovacao")
        arquivo = Path(video["pasta"]) / "projeto.json"
        projeto = json.loads(arquivo.read_text(encoding="utf-8"))
        projeto["voz"]["idioma"] = "English"  # como ficou o projeto do Short 02
        arquivo.write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")

        assert c.post(f"/api/videos/{video['id']}/narracao/S02/refazer").status_code == 200

        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)
        assert json.loads(arquivo.read_text(encoding="utf-8"))["voz"]["idioma"] == "pt"


def narrado_e_montado(c, tmp_path):
    video = ate_a_narracao(c, tmp_path)
    confirmar(c, video)
    esperar(c, video, 8, "concluida")
    esperar(c, video, 10, "esperando_aprovacao")
    return video, Path(video["pasta"])


def test_trocar_a_frase_de_uma_parte_refaz_so_ela_e_atualiza_legenda_e_roteiro(tmp_path):
    """Pedido do Wedson (09/11, Short 03): a voz leu "ixam" no lugar de "içam"; ele troca a palavra ali mesmo, na aba
    Narração, e só aquela parte é narrada de novo. A legenda guarda os algarismos e o roteiro muda no mesmo trecho."""
    import json
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, pasta = narrado_e_montado(c, tmp_path)
        (pasta / "roteiro.md").write_text("# Roteiro\n\nRoma tinha piratas no mar. Em três meses acabou.\n", encoding="utf-8")
        s01 = pasta / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns

        r = c.post(f"/api/videos/{video['id']}/narracao/S02/fala", json={"fala": "Em três meses terminou."})

        assert r.status_code == 200, r.text
        assert r.json()["roteiro"] is True and r.json()["avisos"] == []
        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)
        s02 = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))["cenas"][1]
        assert (s02["fala"], s02["texto"]) == ("Em três meses terminou.", "Em 3 meses terminou.")
        assert "Em três meses terminou." in (pasta / "roteiro.md").read_text(encoding="utf-8")
        assert s01.stat().st_mtime_ns == antes  # só a S02 foi narrada de novo
        assert list((pasta / "versoes").rglob("S02.wav")) and list((pasta / "versoes").rglob("roteiro.md"))
        assert "terminou" in (pasta / "CONTEXTO.md").read_text(encoding="utf-8")
        assert c.get(f"/api/videos/{video['id']}/narracao").json()["partes"][1]["fala"] == "Em três meses terminou."
        assert etapa(c, video, 6)["estado"] == "concluida"  # o roteiro não volta para a aprovação
        assert etapa(c, video, 9)["estado"] in ("desatualizada", "na_fila", "rodando", "concluida")


def test_trocar_a_frase_avisa_o_desenho_que_perde_a_palavra_e_o_roteiro_sem_o_trecho(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, _pasta = narrado_e_montado(c, tmp_path)

        r = c.post(f"/api/videos/{video['id']}/narracao/S02/fala", json={"fala": "Em noventa dias acabou."})

        assert r.status_code == 200, r.text
        assert r.json()["roteiro"] is False  # o roteiro do teste não tem a frase: fica como está
        assert len(r.json()["avisos"]) == 1 and ":meses" in r.json()["avisos"][0]


def test_trocar_a_frase_recusa_o_que_nao_faz_sentido(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, _pasta = narrado_e_montado(c, tmp_path)
        url = f"/api/videos/{video['id']}/narracao/{{}}/fala"

        assert c.post(url.format("S02"), json={"fala": "   "}).status_code == 400
        assert c.post(url.format("S02"), json={"fala": "Em três meses acabou."}).status_code == 400  # igual
        assert c.post(url.format("S09"), json={"fala": "Outra coisa."}).status_code == 404


def test_refazer_uma_parte_gera_so_ela_de_novo(tmp_path):
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 8, "concluida")
        esperar(c, video, 9, "concluida")
        esperar(c, video, 10, "esperando_aprovacao")  # a 10 entra sozinha depois da montagem; com ela rodando, refazer espera
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns

        r = c.post(f"/api/videos/{video['id']}/narracao/S02/refazer")

        assert r.status_code == 200, r.text
        esperar(c, video, 8, "esperando_aprovacao")  # refeita: espera a sua aprovação (tarefa 45)
        assert s01.stat().st_mtime_ns == antes
        assert list((Path(video["pasta"]) / "versoes").rglob("S02.wav"))
        assert etapa(c, video, 9)["estado"] in ("desatualizada", "na_fila", "rodando", "concluida")


def test_montagem_entra_sozinha_e_gera_previa_e_video_final(tmp_path):
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)

        esperar(c, video, 9, "concluida")

        args = [a for (_, _, a) in motor.chamadas if not {"--quadros", "--narracao", "--revisao"} & set(a)]
        assert args[0] == ["--rapido"] and args[1] == []
        assert c.get(f"/api/videos/{video['id']}/video").status_code == 200
        # tarefa 64: pronto o final, a prévia sai da pasta (a tela mostra o final), e os quadros dela também
        assert c.get(f"/api/videos/{video['id']}/video", params={"previa": True}).status_code == 404
        assert not (Path(video["pasta"]) / "_render").exists()


def test_quando_cai_para_a_cpu_o_log_avisa(tmp_path):
    app, *_ = painel_completo(tmp_path, motor=MotorFalso(aviso_cpu=True))
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")

        itens = c.get("/api/fila").json()["itens"]
        montagem = next(i for i in itens if i["etapa"] == "Montagem")
        assert "CPU" in c.get(f"/api/fila/{montagem['id']}/log").text


def test_o_pc_fica_acordado_so_enquanto_a_fila_trabalha(tmp_path):
    app, _, sistema = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")
        time.sleep(1.2)

        pedidos = [p[1] for p in sistema.pedidos if p[0] == "manter_acordado"]
        assert True in pedidos and pedidos[-1] is False


def test_progresso_do_render_chega_pelos_eventos(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 9, "concluida")

        eventos = c.get("/api/eventos", params={"depois": 0, "espera": 0}).json()["eventos"]
        progresso = [e["dados"] for e in eventos if e["tipo"] == "progresso"]
        assert {"feito": 60, "total": 60} == {k: progresso[-1][k] for k in ("feito", "total")}


def test_narracao_refeita_espera_a_sua_aprovacao_antes_da_montagem(tmp_path):
    """Pedido do Wedson (10/11): ao refazer a narração ou uma parte dela, ela terminava e já seguia para a montagem. Agora,
    quando a narração roda porque você mandou refazer, ela para esperando a sua aprovação. A primeira narração continua
    seguindo sozinha."""
    import time
    app, motor, _ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, pasta = narrado_e_montado(c, tmp_path)  # a primeira narração seguiu sozinha para a montagem
        montagens = lambda: sum(1 for m, _p, a in motor.chamadas if m == "mapa" and not ({"--narracao", "--quadros", "--revisao"} & set(a)))
        antes = montagens()

        assert c.post(f"/api/videos/{video['id']}/narracao/S02/refazer").status_code == 200
        parada = esperar(c, video, 8, "esperando_aprovacao")
        time.sleep(0.3)

        assert "refeita" in parada["mensagem"] and "S02" in parada["mensagem"]
        assert etapa(c, video, 9)["estado"] == "desatualizada" and montagens() == antes  # não montou sozinha
        assert c.post(f"/api/etapas/{parada['id']}/aprovar").status_code == 200
        esperar(c, video, 9, "concluida")
        assert montagens() > antes
        assert not (pasta / "narracao-refeita.json").exists()


def test_trocar_a_frase_tambem_espera_a_aprovacao(tmp_path):
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, _pasta = narrado_e_montado(c, tmp_path)

        assert c.post(f"/api/videos/{video['id']}/narracao/S02/fala", json={"fala": "Em três meses terminou."}).status_code == 200

        assert "S02" in esperar(c, video, 8, "esperando_aprovacao")["mensagem"]


def test_a_parte_refeita_toca_o_audio_novo_na_aba_narracao(tmp_path):
    """Pedido do Wedson (10/11): refazia a parte, o vídeo final saía com o áudio novo, mas a aba Narração continuava
    tocando o antigo. O player usava sempre o mesmo endereço, e o navegador tocava a cópia guardada. Agora cada parte
    tem a versão do arquivo (vai no endereço do player) e o áudio não fica guardado no navegador."""
    app, *_ = painel_completo(tmp_path)
    with cliente(app) as c:
        video, _pasta = narrado_e_montado(c, tmp_path)
        versoes = lambda: {p["cena"]: p["versao"] for p in c.get(f"/api/videos/{video['id']}/narracao").json()["partes"]}
        antes = versoes()
        ouvir = c.get(f"/api/videos/{video['id']}/narracao/S02.wav")

        assert c.post(f"/api/videos/{video['id']}/narracao/S02/refazer").status_code == 200
        esperar(c, video, 8, "esperando_aprovacao")
        depois = versoes()

    assert ouvir.status_code == 200 and "no-store" in ouvir.headers["cache-control"]
    assert all(antes.values())
    assert depois["S02"] != antes["S02"]  # o endereço do player muda: o navegador busca o áudio novo
    assert depois["S01"] == antes["S01"]  # a parte que não foi refeita continua igual
