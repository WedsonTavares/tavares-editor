"""Contas do Claude em rodízio (decisões Q31 a Q34): quando uma bate no limite, a etapa segue na próxima."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


def cadastrar(c, *nomes):
    return [c.post("/api/contas", json={"nome": n}).json() for n in nomes]


def test_cadastrar_conta_cria_a_pasta_de_login_com_as_conversas_compartilhadas(painel):
    wedson, wedson81 = cadastrar(painel.cliente, "Wedson", "Wedson 81")

    pastas = [Path(c["pasta"]) for c in (wedson, wedson81)]
    assert all(p.is_dir() and p.is_relative_to(painel.dados) for p in pastas)
    assert (pastas[0] / "projects").resolve() == (pastas[1] / "projects").resolve()


def test_conta_aparece_livre_e_sem_login_ate_entrar(painel):
    cadastrar(painel.cliente, "Wedson")

    conta = painel.cliente.get("/api/contas").json()[0]

    assert (conta["nome"], conta["com_login"], conta["bloqueada_ate"]) == ("Wedson", False, None)


def test_entrar_abre_o_terminal_de_login_na_pasta_da_conta(painel):
    conta = cadastrar(painel.cliente, "Dini")[0]

    painel.cliente.post(f"/api/contas/{conta['id']}/entrar")

    pedido = next(p for p in painel.sistema.pedidos if p[0] == "abrir_terminal")
    assert pedido[2] == Path(conta["pasta"])


def test_ordem_das_contas_e_de_cada_perfil(painel):
    a, b, c = cadastrar(painel.cliente, "Wedson", "Wedson 81", "Dini")
    perfil = painel.cliente.post("/api/perfis", json={"nome": "Ana", "pasta_estudio": str(painel.raiz / "ana")}).json()

    painel.cliente.put(f"/api/perfis/{perfil['id']}/ordem-das-contas", json={"contas": [c["id"], a["id"], b["id"]]})

    ordem = painel.cliente.get(f"/api/perfis/{perfil['id']}/ordem-das-contas").json()["contas"]
    assert ordem == [c["id"], a["id"], b["id"]]


def test_no_limite_a_etapa_continua_na_proxima_conta_com_a_mesma_sessao(tmp_path):
    claude = ClaudeFalso(cenarios=["limite", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        primeira, segunda = cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        esperar(c, video, 6, "esperando_aprovacao")
        assert [p.config_dir for p in claude.chamadas] == [Path(primeira["pasta"]), Path(segunda["pasta"])]
        assert claude.chamadas[1].sessao == "sessao-1"
        contas = {x["id"]: x for x in c.get("/api/contas").json()}
        assert contas[primeira["id"]]["bloqueada_ate"] is not None and contas[segunda["id"]]["bloqueada_ate"] is None


def test_com_todas_no_limite_a_etapa_espera_e_volta_quando_uma_libera(tmp_path):
    claude = ClaudeFalso(cenarios=["limite", "limite", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        primeira, _ = cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        parada = esperar(c, video, 6, "esperando_conta")
        assert "libera" in parada["mensagem"]
        c.post(f"/api/contas/{primeira['id']}/liberar")
        esperar(c, video, 6, "esperando_aprovacao")


def test_sem_conta_cadastrada_usa_o_login_padrao_do_claude(painel):
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))
    rodar_roteiro(painel.cliente, video)

    esperar(painel.cliente, video, 6, "esperando_aprovacao")
    assert painel.claude.chamadas[0].config_dir is None


def test_abrir_no_terminal_usa_a_conta_livre_da_vez(painel):
    cadastrar(painel.cliente, "Wedson")
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))

    painel.cliente.post(f"/api/videos/{video['id']}/terminal")

    pedido = next(p for p in painel.sistema.pedidos if p[0] == "abrir_terminal")
    assert pedido[1] == Path(video["pasta"]) and pedido[2] is not None and pedido[3][0] == "claude"


def test_copiar_pedido_devolve_o_pedido_da_etapa(painel):
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))

    texto = painel.cliente.get(f"/api/etapas/{etapa(painel.cliente, video, 6)['id']}/pedido").text

    assert video["titulo"] in texto and "perguntas.json" in texto
