"""Tarefa 119 (pedido do Wedson em 16/11): o mesmo vídeo em dois canais, o brasileiro e o americano. O canal irmão em
inglês nasce do brasileiro; depois do vídeo final aprovado, "Fazer a versão em inglês" cria o vídeo no canal irmão, com
o mesmo material (sem copiar as mídias) e a mesma edição. A 7M da versão é a adaptação: o roteirista americano escreve a
fala e os cartões de cada trecho, o revisor americano aponta o que soa traduzido, o VoiceStudio narra e transcreve em
inglês, e o painel monta a decupagem em inglês. O vídeo brasileiro não muda, e os canais sem irmão não veem nada."""
import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

from servidor import versao_em_ingles as vi
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_montagem_do_material import ate_o_video_final

VOZ_EN = {"id": "a1b2c3d4", "nome": "Dini"}
REVISOR = "o que um americano estranharia"  # a marca do pedido do revisor


def aprovado(c, tmp_path) -> dict:
    video = ate_o_video_final(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao', limite=15)['id']}/aprovar")
    esperar(c, video, 11, "concluida", limite=15)  # o pacote do original roda sozinho depois da aprovação
    return video


def versao_de(c, canal_id: int, limite=10.0) -> dict:
    """A versão é criada em segundo plano: espera ela aparecer na lista do canal irmão."""
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        achadas = [v for v in c.get(f"/api/canais/{canal_id}/videos").json() if v["relacao"] == "idioma"]
        if achadas:
            return achadas[0]
        time.sleep(0.05)
    raise AssertionError("a versão em inglês não apareceu")


def fotografia(pasta: Path) -> dict:
    """O que está na pasta do vídeo brasileiro (tamanho e data de cada arquivo): a versão não pode mexer em nada."""
    return {p.relative_to(pasta).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in pasta.rglob("*") if p.is_file() and "logs" not in p.parts}


# ------------------------------------------------------------------ o canal irmão

def test_o_canal_irmao_em_ingles_nasce_do_brasileiro_e_os_outros_canais_nao_mudam(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        from tests.servidor.test_fila_e_roteiro import criar_canal
        brasileiro = criar_canal(c, tmp_path)
        antes = c.get(f"/api/canais/{brasileiro['id']}/canal-em-ingles").json()
        r = c.post(f"/api/canais/{brasileiro['id']}/canal-em-ingles", json={"nome": "Rome in Maps", "voz": VOZ_EN})
        de_novo = c.post(f"/api/canais/{brasileiro['id']}/canal-em-ingles", json={"nome": "Outro", "voz": VOZ_EN})
        do_irmao = c.post(f"/api/canais/{r.json()['id']}/canal-em-ingles", json={"nome": "Outro", "voz": VOZ_EN})
        depois = c.get(f"/api/canais/{brasileiro['id']}/canal-em-ingles").json()
        sem_nome = c.post(f"/api/canais/{brasileiro['id']}/canal-em-ingles", json={"nome": " ", "voz": VOZ_EN})

    assert antes == {"canal": None, "e_o_irmao_de": None}  # sem irmão, nada aparece
    assert r.status_code == 201, r.text
    irmao = r.json()
    assert (irmao["nome"], irmao["formato"], irmao["estilo"], irmao["canal_modelo"]) == \
        ("Rome in Maps", brasileiro["formato"], brasileiro["estilo"], brasileiro["canal_modelo"])
    assert Path(irmao["pasta"]).parent == Path(brasileiro["pasta"]).parent  # o mesmo nicho
    assert de_novo.status_code == 409 and do_irmao.status_code == 409  # um irmão só, e o irmão não tem irmão
    assert sem_nome.status_code == 422
    assert depois["canal"]["id"] == irmao["id"]
    con = sqlite3.connect(tmp_path / "dados" / "tavares.db")
    con.row_factory = sqlite3.Row
    linhas = {l["id"]: dict(l) for l in con.execute("SELECT id, idioma, irmao_id, voz_id FROM canal")}
    con.close()
    assert linhas[brasileiro["id"]]["idioma"] is None and linhas[brasileiro["id"]]["irmao_id"] is None  # o brasileiro fica igual
    assert linhas[irmao["id"]] == {"id": irmao["id"], "idioma": "en", "irmao_id": brasileiro["id"], "voz_id": VOZ_EN["id"]}
    assert "inglês" in (Path(irmao["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ a versão do vídeo

def test_a_versao_em_ingles_nasce_do_video_aprovado_no_canal_irmao_sem_mexer_no_original(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem", "pacote", "versao_em_ingles", "revisao_aprovada"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    vs = app.state.voicestudio_falso
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        sem_aprovar = c.post(f"/api/videos/{video['id']}/versao-em-ingles")
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        esperar(c, video, 11, "concluida", limite=15)
        sem_irmao = c.post(f"/api/videos/{video['id']}/versao-em-ingles")
        tela_sem_irmao = c.get(f"/api/videos/{video['id']}/versao-em-ingles").json()
        irmao = c.post("/api/canais/1/canal-em-ingles", json={"nome": "My Trips", "voz": VOZ_EN}).json()
        original = Path(video["pasta"])
        foto = fotografia(original)
        r = c.post(f"/api/videos/{video['id']}/versao-em-ingles")
        de_novo = c.post(f"/api/videos/{video['id']}/versao-em-ingles")
        versao = versao_de(c, irmao["id"])
        adaptada = esperar(c, versao, 7, "esperando_aprovacao", limite=20)
        etapas = {e["chave"]: e["estado"] for e in c.get(f"/api/videos/{versao['id']}/etapas").json()}
        tela = c.get(f"/api/videos/{versao['id']}/versao-em-ingles").json()
        tela_do_original = c.get(f"/api/videos/{video['id']}/versao-em-ingles").json()
        conversa = c.get(f"/api/videos/{versao['id']}/conversa").json()["mensagens"]

    assert sem_aprovar.status_code == 409 and sem_irmao.status_code == 409, sem_irmao.text
    assert tela_sem_irmao["pode_criar"] is False and tela_sem_irmao["canal_irmao"] is None
    assert r.status_code == 202, r.text
    assert de_novo.status_code == 409  # uma versão só
    assert versao["pai_numero"] == video["numero"] and versao["variante"] == "en" and versao["jeito"] == "material"
    pasta = Path(versao["pasta"])
    assert pasta.parent.parent == Path(irmao["pasta"])  # no canal irmão
    # o material: as mídias com link físico (sem copiar), os JSON copiados (escrever na versão não muda o original)
    assert os.path.samefile(pasta / "material" / "audios" / "abertura.wav", original / "material" / "audios" / "abertura.wav")
    assert not os.path.samefile(pasta / "material" / "inventario.json", original / "material" / "inventario.json")
    assert etapas["material"] == "concluida" and etapas["decupagem"] == "esperando_aprovacao"
    # a adaptação: a voz do canal irmão narra em inglês, e a transcrição da narração nova é em inglês
    assert vs.sinteses == [(VOZ_EN["id"], "I just landed in Rome.", "en")]
    assert "en" in vs.idiomas_transcritos
    roteiro = json.loads((pasta / "roteiro-de-edicao.json").read_text(encoding="utf-8"))
    t01, t02 = roteiro["trechos"]
    assert t01["arquivo"] == "audios/en-T01.wav" and t02 == json.loads(
        (pasta / vi.ORIGINAL).read_text(encoding="utf-8"))["trechos"][1]  # a foto sem fala fica como estava
    assert 0 < t01["inicio"] < 0.3 and 1.6 < t01["fim"] <= 2.0  # do começo ao fim da fala em inglês, com a margem
    assert t01["apoio"][0]["dur"] == pytest.approx(t01["fim"] - t01["inicio"], abs=0.01)  # a cena de apoio acompanha
    assert roteiro["titulo"] == "My trip to Rome" and "verticais" not in roteiro
    pedido = next(ch.texto for ch in claude.chamadas if "roteirista americano" in ch.texto)
    assert "Cheguei em Roma hoje." in pedido and "T01" in pedido and "palavras por minuto" in pedido
    assert any(REVISOR in ch.texto for ch in claude.chamadas)
    # o lado a lado: na tela da versão e na Conversa
    assert tela["e_versao"] is True and tela["trechos"][0]["fala"] == "I just landed in Rome."
    assert tela["trechos"][0]["original"] == "Cheguei em Roma hoje." and tela["trechos"][0]["em_portugues"]
    assert tela_do_original["versao"]["id"] == versao["id"] and tela_do_original["pode_criar"] is False
    assert any("I just landed in Rome." in m["texto"] for m in conversa)
    assert "Esperando a sua aprovação" in (adaptada["mensagem"] or "") or adaptada["estado"] == "esperando_aprovacao"
    assert fotografia(original) == foto  # o vídeo brasileiro não mudou em nada


def test_o_revisor_americano_devolve_o_que_soa_traduzido_ao_roteirista(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem", "pacote", "versao_em_ingles", "revisao_reprova", "versao_em_ingles_corrige",
                                   "revisao_aprovada"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        aprovado(c, tmp_path)
        irmao = c.post("/api/canais/1/canal-em-ingles", json={"nome": "My Trips", "voz": VOZ_EN}).json()
        c.post("/api/videos/1/versao-em-ingles")
        versao = versao_de(c, irmao["id"])
        esperar(c, versao, 7, "esperando_aprovacao", limite=20)
        tela = c.get(f"/api/videos/{versao['id']}/versao-em-ingles").json()

    correcao = next(ch for ch in claude.chamadas if "soa traduzido" in ch.texto)
    assert "soa traduzido" in correcao.texto and correcao.sessao == "sessao-versao"  # volta para a conversa do roteirista
    assert tela["trechos"][0]["fala"] == "I just touched down in Rome." and tela["pontos_em_aberto"] == []
    assert app.state.voicestudio_falso.sinteses[-1][1] == "I just touched down in Rome."


def test_o_que_o_revisor_nao_largou_fica_em_aberto_para_voce_ver(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem", "pacote", "versao_em_ingles", "revisao_reprova", "versao_em_ingles",
                                   "revisao_reprova", "versao_em_ingles", "revisao_reprova"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        aprovado(c, tmp_path)
        irmao = c.post("/api/canais/1/canal-em-ingles", json={"nome": "My Trips", "voz": VOZ_EN}).json()
        c.post("/api/videos/1/versao-em-ingles")
        versao = versao_de(c, irmao["id"])
        adaptada = esperar(c, versao, 7, "esperando_aprovacao", limite=20)
        tela = c.get(f"/api/videos/{versao['id']}/versao-em-ingles").json()

    assert len([ch for ch in claude.chamadas if REVISOR in ch.texto]) == vi.RODADAS_DA_REVISAO + 1
    assert tela["pontos_em_aberto"] and "soa traduzido" in tela["pontos_em_aberto"][0]["problema"]
    assert "em aberto" in (adaptada["mensagem"] or "")


def test_a_adaptacao_que_diz_que_o_video_nao_serve_la_fora_para_e_explica(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem", "pacote", "versao_em_ingles_nao_serve"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        aprovado(c, tmp_path)
        irmao = c.post("/api/canais/1/canal-em-ingles", json={"nome": "My Trips", "voz": VOZ_EN}).json()
        c.post("/api/videos/1/versao-em-ingles")
        versao = versao_de(c, irmao["id"])
        falhou = esperar(c, versao, 7, "falhou", limite=20)

    assert "salário mínimo" in falhou["mensagem"] and app.state.voicestudio_falso.sinteses == []


def test_o_resto_da_versao_sai_em_ingles_e_o_pacote_do_brasileiro_nao_muda(tmp_path):
    """O ajuste do vídeo final mantém os cartões em inglês, e o pacote sai todo em inglês americano, com o
    autocompletar dos EUA. O pedido do pacote do vídeo brasileiro fica como sempre foi."""
    claude = ClaudeFalso(cenarios=["decupagem", "pacote", "versao_em_ingles", "revisao_aprovada", "decupagem_so_legenda",
                                   "pacote"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        aprovado(c, tmp_path)
        irmao = c.post("/api/canais/1/canal-em-ingles", json={"nome": "My Trips", "voz": VOZ_EN}).json()
        c.post("/api/videos/1/versao-em-ingles")
        versao = versao_de(c, irmao["id"])
        c.post(f"/api/etapas/{esperar(c, versao, 7, 'esperando_aprovacao', limite=20)['id']}/aprovar")
        c.post(f"/api/etapas/{esperar(c, versao, 8, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        final = esperar(c, versao, 10, "esperando_aprovacao", limite=15)
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Legenda verde."})
        c.post(f"/api/etapas/{esperar(c, versao, 10, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        esperar(c, versao, 11, "concluida", limite=15)
        lista = c.get(f"/api/canais/{irmao['id']}/videos").json()

    pacotes = [ch.texto for ch in claude.chamadas if "Tarefa: escreva o pacote" in ch.texto]
    assert len(pacotes) == 2
    assert "VERSÃO EM INGLÊS" not in pacotes[0] and "On My Trips, " not in pacotes[0]  # o do brasileiro, como sempre
    assert "VERSÃO EM INGLÊS" in pacotes[1] and "On My Trips, " in pacotes[1]
    ajuste = next(ch.texto for ch in claude.chamadas if "assistiu ao vídeo final" in ch.texto)
    assert "Legenda verde." in ajuste and "versão em inglês" in ajuste
    assert (Path(versao["pasta"]) / "seo.json").exists()  # a pesquisa da versão, na pasta dela
    assert next(v for v in lista if v["id"] == versao["id"])["titulo"] == "My trip to Rome"  # o título de trabalho em inglês


def test_o_pedido_da_decupagem_do_brasileiro_nao_fala_de_ingles(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

    pedido = claude.chamadas[0].texto
    assert "americano" not in pedido and "inglês" not in pedido.lower().replace("nome em inglês", "")
    assert video["relacao"] is None


# ------------------------------------------------------------------ as peças, uma a uma

ORIGINAL = {"titulo": "Minha viagem", "formato": "vertical", "verticais": [{"id": "V01", "titulo": "x", "trechos": ["T01"]}],
            "trechos": [
                {"id": "T01", "arquivo": "audios/voz.wav", "inicio": 10.0, "fim": 14.0, "motivo": "a chegada",
                 "zoom": [{"em": 1.0, "dur": 2.0}],
                 "apoio": [{"arquivo": "gravacoes/jogo.mp4", "em": 0, "dur": 4.0, "inicio": 50.0, "layout": "tela-cheia"}],
                 "textos": [{"texto": "120 QUADROS", "em": 2.0, "dur": 1.5, "destaque": "120"}],
                 "emojis": [{"emoji": "🔥", "em": 3.0, "dur": 1.0}], "sons": [{"arquivo": "comum/whoosh.wav", "em": 3.8}]},
                {"id": "T02", "arquivo": "fotos/mapa.jpg", "dur": 2.0, "motivo": "o mapa"}]}
VERSAO = {"titulo": "My trip", "serve": True, "trechos": [
    {"id": "T01", "fala": "I just landed in Rome.", "em_portugues": "Cheguei.", "por_que": "",
     "textos": [{"texto": "120 FPS", "destaque": "120"}]},
    {"id": "T02", "fala": "", "em_portugues": "", "por_que": "", "textos": []}]}
FALAS = [{"id": "T01", "fala": "Cheguei em Roma hoje.", "textos": 1}, {"id": "T02", "fala": "", "textos": 0}]


def test_a_decupagem_em_ingles_toca_a_narracao_nova_e_o_que_esta_por_cima_acompanha():
    roteiro = vi.roteiro_em_ingles(ORIGINAL, VERSAO, {"T01": ("audios/en-T01.wav", 0.2, 6.2)}, {"gravacoes/jogo.mp4": 300.0})

    t01, t02 = roteiro["trechos"]
    assert (t01["arquivo"], t01["inicio"], t01["fim"]) == ("audios/en-T01.wav", 0.2, 6.2)  # 6 s em vez de 4: tudo x1,5
    assert t01["apoio"][0] == {**ORIGINAL["trechos"][0]["apoio"][0], "dur": 6.0}
    assert t01["zoom"] == [{"em": 1.5, "dur": 3.0}] and t01["emojis"][0]["em"] == 4.5 and t01["sons"][0]["em"] == 5.7
    assert t01["textos"] == [{"texto": "120 FPS", "em": 3.0, "dur": 2.25, "destaque": "120"}]
    assert t02 == ORIGINAL["trechos"][1] and roteiro["titulo"] == "My trip" and "verticais" not in roteiro


def test_a_cena_de_apoio_que_passaria_do_fim_do_video_de_apoio_comeca_antes():
    roteiro = vi.roteiro_em_ingles(ORIGINAL, VERSAO, {"T01": ("audios/en-T01.wav", 0.0, 8.0)}, {"gravacoes/jogo.mp4": 55.0})

    apoio = roteiro["trechos"][0]["apoio"][0]
    assert apoio["dur"] == 8.0 and apoio["inicio"] == 47.0  # 50 + 8 passaria dos 55 s do arquivo


def test_a_adaptacao_que_pula_trecho_cartao_ou_fala_e_recusada():
    assert vi.conferir_versao(FALAS, VERSAO) == VERSAO
    sem_t02 = {**VERSAO, "trechos": VERSAO["trechos"][:1]}
    sem_fala = {**VERSAO, "trechos": [{**VERSAO["trechos"][0], "fala": " "}, VERSAO["trechos"][1]]}
    sem_cartao = {**VERSAO, "trechos": [{**VERSAO["trechos"][0], "textos": []}, VERSAO["trechos"][1]]}
    fala_na_foto = {**VERSAO, "trechos": [VERSAO["trechos"][0], {**VERSAO["trechos"][1], "fala": "Look."}]}
    for ruim, motivo in ((sem_t02, "T02"), (sem_fala, "T01"), (sem_cartao, "cartões"), (fala_na_foto, "T02"), ({}, "trechos")):
        with pytest.raises(vi.VersaoInvalida, match=motivo):
            vi.conferir_versao(FALAS, ruim)


def test_trecho_com_fala_gravada_no_video_nao_tem_versao_em_ingles():
    com_camera = {**ORIGINAL, "trechos": [{**ORIGINAL["trechos"][0], "arquivo": "gravacoes/camera.mp4"}]}

    assert vi.trechos_com_fala_no_video(com_camera, {"T01": "Cheguei em Roma hoje."}) == ["T01"]
    assert vi.trechos_com_fala_no_video(ORIGINAL, {"T01": "Cheguei em Roma hoje."}) == []


def test_o_material_da_versao_divide_as_midias_e_copia_o_que_o_painel_reescreve(tmp_path):
    origem, destino = tmp_path / "br" / "material", tmp_path / "en" / "material"
    for relativo, conteudo in (("gravacoes/jogo.mp4", b"jogo"), ("audios/voz.wav", b"voz"), ("folhas/jogo-01.jpg", b"folha"),
                               ("inventario.json", b"{}"), ("transcricoes/audios--voz.wav.json", b"{}")):
        (origem / relativo).parent.mkdir(parents=True, exist_ok=True)
        (origem / relativo).write_bytes(conteudo)

    vi.levar_o_material(origem, destino)

    assert os.path.samefile(destino / "gravacoes" / "jogo.mp4", origem / "gravacoes" / "jogo.mp4")
    assert os.path.samefile(destino / "audios" / "voz.wav", origem / "audios" / "voz.wav")
    for copiado in ("folhas/jogo-01.jpg", "inventario.json", "transcricoes/audios--voz.wav.json"):  # reescritos no lugar
        assert not os.path.samefile(destino / copiado, origem / copiado)
        assert (destino / copiado).read_bytes() == (origem / copiado).read_bytes()
    assert (destino / "musicas").is_dir() and (destino / "outros").is_dir()
