"""Pedido do Wedson em 08/11: editar o roteiro na própria tela (corrigir o do Claude ou pôr o seu)."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


def test_escrever_o_proprio_roteiro_antes_do_claude(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        r = c.put(f"/api/videos/{video['id']}/roteiro", content="# Meu roteiro\n\nEm 67 a.C., Roma passava fome.".encode())
        roteiro = etapa(c, video, 6)
        texto = c.get(f"/api/videos/{video['id']}/roteiro").text

    assert r.status_code == 200, r.text
    assert roteiro["estado"] == "esperando_aprovacao" and "à mão" in roteiro["mensagem"]
    assert "Roma passava fome" in texto
    assert "Roteiro escrito à mão" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_editar_o_roteiro_aprovado_guarda_o_anterior_e_pede_para_refazer_o_resto(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao")
        r = c.put(f"/api/videos/{video['id']}/roteiro", content="# Roteiro corrigido\n\nCom a minha fala.".encode())
        roteiro, quadro = etapa(c, video, 6), etapa(c, video, 7)

    pasta = Path(video["pasta"])
    assert r.status_code == 200, r.text
    assert roteiro["estado"] == "esperando_aprovacao"
    assert quadro["estado"] == "desatualizada"  # foi feito com o roteiro antigo
    assert "Roteiro corrigido" in (pasta / "roteiro.md").read_text(encoding="utf-8")
    assert any("Texto do roteiro." in a.read_text(encoding="utf-8") for a in pasta.glob("versoes/*/roteiro.md"))


def test_trocar_o_roteiro_faz_as_etapas_seguintes_comecarem_do_zero(tmp_path):
    """18/11, o vídeo 06 do Lupa no Mapa (o Chile): o quadro-chave tinha parado no meio quando o painel fechou e guardava a
    conversa do Claude para continuar de onde parou. Trocado o roteiro, ele continuaria aquela conversa, que era do roteiro
    antigo. Pedido do Wedson: "quando eu trocar, ele use o meu, sem gerar conflitos com o antigo". O que fica para refazer
    começa do zero, com o roteiro novo."""
    import sqlite3
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "projeto"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        quadro = esperar(c, video, 7, "esperando_aprovacao")
        with sqlite3.connect(tmp_path / "dados" / "tavares.db") as con:  # parou no meio, com a conversa guardada
            con.execute("UPDATE etapa SET estado = 'falhou', retomar = 3, sessao = 'conversa-do-roteiro-antigo' WHERE id = ?",
                        (quadro["id"],))

        assert c.put(f"/api/videos/{video['id']}/roteiro", content="# Roteiro\n\nO meu roteiro novo.".encode()).status_code == 200
        with sqlite3.connect(tmp_path / "dados" / "tavares.db") as con:
            assert con.execute("SELECT retomar, sessao FROM etapa WHERE id = ?", (quadro["id"],)).fetchone() == (0, None)
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao")

    pedidos = [ch for ch in claude.chamadas if "O roteiro aprovado está em roteiro.md" in ch.texto]
    assert len(pedidos) == 2  # o quadro-chave pediu de novo, do começo, em vez de continuar a conversa antiga
    assert pedidos[1].sessao is None and "O meu roteiro novo." in pedidos[1].texto


def test_nao_edita_com_o_roteiro_rodando_nem_vazio(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        vazio = c.put(f"/api/videos/{video['id']}/roteiro", content=b"   ")
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")
        rodando = c.put(f"/api/videos/{video['id']}/roteiro", content=b"# Outro")
        claude.liberar.set()

    assert vazio.status_code == 400
    assert rodando.status_code == 409


def test_recusar_a_edicao_com_uma_etapa_seguinte_rodando_nao_some_com_o_roteiro(tmp_path):
    """09/11, Short 03: o Wedson editou o roteiro com a narração rodando. O painel recusou, mas já tinha tirado o roteiro
    da pasta (para versoes/), e a aba Roteiro ficou vazia. A recusa vem antes de mexer em qualquer arquivo."""
    claude = ClaudeFalso(cenarios=["escreve", "lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "rodando")  # o quadro-chave trabalhando, como a narração no caso do Wedson

        r = c.put(f"/api/videos/{video['id']}/roteiro", content=b"# Roteiro novo")
        texto = c.get(f"/api/videos/{video['id']}/roteiro").text
        claude.liberar.set()

    assert r.status_code == 409 and "Quadro-chave" in r.json()["detail"]
    assert "Texto do roteiro." in texto and "Roteiro novo" not in texto
    assert not list((Path(video["pasta"]) / "versoes").rglob("roteiro.md"))


def test_video_com_o_meu_material_nasce_com_as_pastas_e_as_etapas_6m_a_9m(tmp_path):
    """Tarefa 20, a base: o jeito "material" (o envio e a etapa 6M chegam depois)."""
    from servidor import material
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Minha gravação", "jeito": "material"})
        video = r.json()
        etapas = c.get(f"/api/videos/{video['id']}/etapas").json()

    pasta = Path(video["pasta"])
    assert r.status_code == 201, r.text
    assert all((pasta / "material" / t).is_dir() for t in material.TIPOS)
    assert [(e["rotulo"], e["nome"]) for e in etapas] == [
        ("6M", "Material"), ("7M", "Decupagem"), ("8M", "Quadro-chave"), ("9M", "Montagem"),
        ("10", "Ajustes e vídeo final"), ("11", "Pacote de publicação"), ("12", "Métricas e decisão")]
    # o nome repetido ganha número e nada é sobrescrito; o que veio pelo Explorer aparece na lista
    import asyncio

    async def pedacos(*partes):
        for parte in partes:
            yield parte

    asyncio.run(material.receber(pasta, "audios", "fala.wav", pedacos(b"um")))
    asyncio.run(material.receber(pasta, "audios", "fala.wav", pedacos(b"do", b"is")))
    (pasta / "material" / "fotos" / "mapa.jpg").write_bytes(b"\xff\xd8")
    nomes = [(m["tipo"], m["nome"]) for m in material.listar(pasta)]
    assert nomes == [("audios", "fala (2).wav"), ("audios", "fala.wav"), ("fotos", "mapa.jpg")]
    assert (pasta / "material" / "audios" / "fala.wav").read_bytes() == b"um"
