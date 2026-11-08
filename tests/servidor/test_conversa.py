"""Tarefa 26: a Conversa no Inspetor (pedido do Wedson em 08/11): pedir correções e conversar com o Claude de criação."""
import time
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


def conversa(c, alvo: str, alvo_id: int) -> dict:
    return c.get(f"/api/{alvo}/{alvo_id}/conversa").json()


def esperar_chamadas(claude, quantas: int, limite=5.0) -> None:
    fim = time.monotonic() + limite
    while len(claude.chamadas) < quantas and time.monotonic() < fim:
        time.sleep(0.05)


def esperar_parar(c, video: dict, numero: int, limite=5.0) -> None:
    fim = time.monotonic() + limite
    while etapa(c, video, numero)["estado"] in ("na_fila", "rodando") and time.monotonic() < fim:
        time.sleep(0.05)


def esperar_resposta(c, alvo: str, alvo_id: int, limite=10.0) -> dict:
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        conv = conversa(c, alvo, alvo_id)
        if not conv["respondendo"]:
            return conv
        time.sleep(0.05)
    raise AssertionError("o Claude não respondeu")


def test_pergunta_livre_o_claude_responde_lendo_sem_mudar_nada(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))

        r = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Por que esse gancho?"})
        conv = esperar_resposta(c, "videos", video["id"])

    assert r.status_code == 202, r.text
    assert [(m["quem"], m["texto"]) for m in conv["mensagens"]] == [
        ("voce", "Por que esse gancho?"), ("claude", "O gancho usa o número 1.000 navios no primeiro segundo.")]
    pedido = claude.chamadas[0]
    assert "Write" not in pedido.ferramentas and "Edit" not in pedido.ferramentas
    assert "Por que esse gancho?" in pedido.texto and pedido.pasta == Path(video["pasta"])
    assert pedido.so_leitura is True and Path(video["pasta"]).parents[1] in pedido.pastas_extras  # lê também o canal
    assert "Por que esse gancho?" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_pedir_correcao_na_etapa_esperando_aprovacao_refaz_com_o_pedido(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        roteiro = esperar(c, video, 6, "esperando_aprovacao")
        antes = conversa(c, "videos", video["id"])

        r = c.post(f"/api/videos/{video['id']}/conversa",
                   json={"texto": "Deixe o roteiro mais curto, uns 60 segundos.", "etapa_id": roteiro["id"]})
        esperar_chamadas(claude, 2)
        refeito = esperar(c, video, 6, "esperando_aprovacao")
        conv = conversa(c, "videos", video["id"])

    assert antes["etapa_esperando"]["nome"] == "Roteiro"
    assert [e["nome"] for e in antes["corrigiveis"]] == ["Roteiro"]
    assert r.status_code == 202, r.text
    assert "60 segundos" in claude.chamadas[1].texto  # o pedido foi junto para o Claude refazer
    assert refeito["estado"] == "esperando_aprovacao"
    assert [(m["quem"], m["tipo"]) for m in conv["mensagens"]] == [("voce", "pedido"), ("painel", "mensagem")]
    assert "Roteiro" in conv["mensagens"][1]["texto"]


def test_perguntar_com_etapa_esperando_nao_reprova_nada(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "De onde veio esse número?"})
        conv = esperar_resposta(c, "videos", video["id"])

        assert etapa(c, video, 6)["estado"] == "esperando_aprovacao"
    assert [m["quem"] for m in conv["mensagens"]] == ["voce", "claude"]


def test_pedir_correcao_numa_etapa_ja_aprovada_refaz_com_o_pedido_de_uma_vez(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        roteiro = esperar(c, video, 6, "esperando_aprovacao")
        c.post(f"/api/etapas/{roteiro['id']}/aprovar")
        esperar_parar(c, video, 7)  # o quadro-chave começa sozinho; com ele rodando, refazer o roteiro espera
        assert "Roteiro" in [e["nome"] for e in conversa(c, "videos", video["id"])["corrigiveis"]]

        r = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Troque o gancho.", "etapa_id": roteiro["id"]})
        esperar(c, video, 6, "esperando_aprovacao")
        time.sleep(0.3)

    assert r.status_code == 202, r.text
    com_o_pedido = [p for p in claude.chamadas if "Troque o gancho." in p.texto]
    assert len(com_o_pedido) == 1 and claude.chamadas[-1] is com_o_pedido[0]  # uma rodada só, já com o pedido
    assert (Path(video["pasta"]) / "versoes").is_dir()  # a versão aprovada ficou guardada


def test_a_narracao_nao_aceita_pedido_em_texto(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))

        r = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Mais calma.", "etapa_id": etapa(c, video, 8)["id"]})
        outro = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Mais calma.", "etapa_id": 999})

    assert r.status_code == 409 and "aba Narração" in r.json()["detail"]
    assert outro.status_code == 404


def test_no_limite_a_conversa_avisa(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))

        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Oi?"})
        conv = esperar_resposta(c, "videos", video["id"])

    assert conv["mensagens"][-1]["quem"] == "painel" and "limite" in conv["mensagens"][-1]["texto"]


def test_uma_conversa_por_vez(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        primeira = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Primeira"})
        time.sleep(0.2)
        segunda = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Segunda"})
        no_canal = conversa(c, "canais", canal["id"])
        claude.liberar.set()

    assert (primeira.status_code, segunda.status_code) == (202, 409)
    assert no_canal["ocupada"] is True and no_canal["respondendo"] is False  # o Claude da conversa está noutro item


def test_o_canal_tambem_tem_conversa(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["responde"]))
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)

        c.post(f"/api/canais/{canal['id']}/conversa", json={"texto": "Que pautas você sugere?"})
        conv = esperar_resposta(c, "canais", canal["id"])

    assert [m["quem"] for m in conv["mensagens"]] == ["voce", "claude"]
    assert conv["etapa_esperando"] is None


def test_a_conversa_anterior_vai_junto_e_a_mensagem_vazia_e_recusada(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Por que esse gancho?"})
        esperar_resposta(c, "videos", video["id"])
        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "E se fosse uma pergunta?"})
        esperar_resposta(c, "videos", video["id"])
        vazia = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "   "})

    segundo = claude.chamadas[1].texto
    assert "Por que esse gancho?" in segundo and "1.000 navios" in segundo and "E se fosse uma pergunta?" in segundo
    assert vazia.status_code == 422


def test_as_perguntas_do_claude_e_as_suas_respostas_aparecem_na_conversa(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["pergunta", "escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_resposta")
        antes = conversa(c, "videos", video["id"])
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/responder", json={"aceitar_recomendacoes": True})
        esperar(c, video, 6, "esperando_aprovacao")
        depois = conversa(c, "videos", video["id"])

    assert antes["etapa_perguntando"]["nome"] == "Roteiro"
    assert [(m["quem"], m["tipo"], m["etapa"]) for m in antes["mensagens"]] == [("claude", "perguntas", "Roteiro")]
    assert "recomendo: Pergunta do título" in antes["mensagens"][0]["texto"]
    assert depois["etapa_perguntando"] is None
    assert [(m["quem"], m["tipo"]) for m in depois["mensagens"]] == [("claude", "perguntas"), ("voce", "respostas")]


def test_reprovar_pelo_botao_tambem_aparece_na_conversa(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/reprovar", json={"comentario": "Troque o gancho."})
        conv = conversa(c, "videos", video["id"])

    assert [(m["quem"], m["tipo"], m["texto"], m["etapa"]) for m in conv["mensagens"]] == [
        ("voce", "pedido", "Troque o gancho.", "Roteiro")]


def test_no_limite_a_conversa_segue_na_proxima_conta_com_a_mesma_pergunta(tmp_path):
    from tests.servidor.test_contas import cadastrar
    claude = ClaudeFalso(cenarios=["limite", "responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))

        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Por que esse gancho?"})
        conv = esperar_resposta(c, "videos", video["id"])

    assert conv["mensagens"][-1]["quem"] == "claude"
    primeira, segunda = claude.chamadas
    assert segunda.texto == primeira.texto and segunda.sessao is None and segunda.so_leitura  # nada de "grave perguntas.json"


def test_conversa_json_quebrado_vai_para_o_lado_e_nao_apaga_nada(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["responde"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        pasta = Path(video["pasta"])
        (pasta / "conversa.json").write_text("[1, 2", encoding="utf-8")
        assert conversa(c, "videos", video["id"])["mensagens"] == []

        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Oi?"})
        conv = esperar_resposta(c, "videos", video["id"])

    guardados = list(pasta.glob("conversa-quebrada-*.json"))
    assert len(guardados) == 1 and guardados[0].read_text(encoding="utf-8") == "[1, 2"
    assert [m["quem"] for m in conv["mensagens"]] == ["voce", "claude"]


def test_com_uma_etapa_rodando_a_nota_no_contexto_espera_a_etapa_terminar(tmp_path):
    claude = ClaudeFalso(cenarios=["lento", "responde", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        contexto_md = Path(video["pasta"]) / "CONTEXTO.md"
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")

        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Pergunta no meio do roteiro"})
        esperar_resposta(c, "videos", video["id"])
        durante = contexto_md.read_text(encoding="utf-8")
        claude.liberar.set()
        esperar(c, video, 6, "esperando_aprovacao")
        fim = time.monotonic() + 3  # a fila grava as notas logo depois de a etapa terminar
        while "Pergunta no meio do roteiro" not in (depois := contexto_md.read_text(encoding="utf-8")) and time.monotonic() < fim:
            time.sleep(0.05)

    assert "Pergunta no meio do roteiro" not in durante
    assert "Pergunta no meio do roteiro" in depois and "1.000 navios" in depois


def test_a_conversa_do_canal_conhece_as_pautas_e_o_caminho_do_painel(tmp_path):
    """Pedido do Wedson em 08/11: "faça o vídeo 2" na conversa do canal. O Claude só lê, mas precisa indicar o botão certo."""
    import json
    from tests.servidor.test_pautas import PAUTAS
    claude = ClaudeFalso(cenarios=["responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        (Path(canal["pasta"]) / "pautas.json").write_text(json.dumps(PAUTAS, ensure_ascii=False), encoding="utf-8")
        criar_video(c, canal, titulo="Piratas")

        c.post(f"/api/canais/{canal['id']}/conversa", json={"texto": "Faça o vídeo 2"})
        esperar_resposta(c, "canais", canal["id"])

    pedido = claude.chamadas[0].texto
    assert "Criar e começar" in pedido and "Retomar" in pedido
    assert "02. Como Roma transformou dois lagos numa base naval?" in pedido
    assert "01. Piratas: Roteiro (pronta)" in pedido
