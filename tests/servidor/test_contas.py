"""Contas do Claude em rodízio (decisões Q31 a Q34): quando uma bate no limite, a etapa segue na próxima."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro


SEGREDO = "token-de-mentira-que-nunca-pode-aparecer-0123"


def cadastrar(c, *nomes, com_login=True):
    """Cadastra as contas e, como no PC depois do /login, deixa o arquivo de credenciais (de mentira) na pasta."""
    contas = [c.post("/api/contas", json={"nome": n}).json() for n in nomes]
    for conta in contas if com_login else []:
        (Path(conta["pasta"]) / ".credentials.json").write_text('{"token": "%s"}' % SEGREDO, encoding="utf-8")
    return contas


def test_cadastrar_conta_cria_a_pasta_de_login_com_as_conversas_compartilhadas(painel):
    wedson, wedson81 = cadastrar(painel.cliente, "Wedson", "Wedson 81")

    pastas = [Path(c["pasta"]) for c in (wedson, wedson81)]
    assert all(p.is_dir() and p.is_relative_to(painel.dados) for p in pastas)
    assert (pastas[0] / "projects").resolve() == (pastas[1] / "projects").resolve()


def test_conta_aparece_livre_e_sem_login_ate_entrar(painel):
    cadastrar(painel.cliente, "Wedson", com_login=False)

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


def test_abrir_no_terminal_usa_a_conta_livre_da_vez(tmp_path):
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite", "escreve"]))
    with cliente(app) as c:
        _, segunda = cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")  # a primeira conta bateu no limite no caminho

        c.post(f"/api/videos/{video['id']}/terminal")

        pedido = next(p for p in sistema.pedidos if p[0] == "abrir_terminal")
        assert pedido[1] == Path(video["pasta"]) and pedido[2] == Path(segunda["pasta"]) and pedido[3][0] == "claude"


def test_copiar_pedido_devolve_o_pedido_da_etapa(painel):
    video = criar_video(painel.cliente, criar_canal(painel.cliente, painel.raiz))

    texto = painel.cliente.get(f"/api/etapas/{etapa(painel.cliente, video, 6)['id']}/pedido").text

    assert video["titulo"] in texto and "perguntas.json" in texto


def test_conta_sem_login_e_pulada_no_rodizio(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        cadastrar(c, "Sem login", com_login=False)
        com_login = cadastrar(c, "Wedson 81")[0]
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        esperar(c, video, 6, "esperando_aprovacao")
        assert claude.chamadas[0].config_dir == Path(com_login["pasta"])


def test_limite_sem_horario_bloqueia_por_cinco_horas(tmp_path):
    from datetime import datetime, timedelta
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite_sem_hora", "escreve"]))
    with cliente(app) as c:
        primeira, _ = cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

        ate = datetime.fromisoformat(next(x for x in c.get("/api/contas").json() if x["id"] == primeira["id"])["bloqueada_ate"])
        assert timedelta(hours=4, minutes=50) < ate - datetime.now() <= timedelta(hours=5)


def test_horario_de_renovacao_no_passado_nao_trava_o_rodizio(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite_no_passado", "limite_no_passado", "escreve"]))
    with cliente(app) as c:
        cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        assert "libera" in esperar(c, video, 6, "esperando_conta")["mensagem"]


def test_conta_que_libera_sozinha_devolve_a_etapa_para_a_fila(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite_curto", "limite_curto", "escreve"]))
    with cliente(app) as c:
        cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_conta")

        esperar(c, video, 6, "esperando_aprovacao", limite=10)  # sem clicar em nada: a fila nota que liberou


def test_token_do_login_nunca_aparece_na_api_nem_no_log(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite", "escreve"]))
    with cliente(app) as c:
        cadastrar(c, "Wedson", "Wedson 81")
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

        item = c.get("/api/fila").json()["itens"][0]
        assert SEGREDO not in c.get("/api/contas").text
        assert SEGREDO not in c.get(f"/api/fila/{item['id']}/log").text


def test_entrar_nao_abre_o_claude_dentro_da_pasta_do_login(painel):
    conta = cadastrar(painel.cliente, "Dini", com_login=False)[0]

    painel.cliente.post(f"/api/contas/{conta['id']}/entrar")

    _, pasta_de_trabalho, config, _ = next(p for p in painel.sistema.pedidos if p[0] == "abrir_terminal")
    assert config == Path(conta["pasta"]) and pasta_de_trabalho != Path(conta["pasta"])
    assert Path(conta["pasta"]) not in pasta_de_trabalho.parents


def test_abrir_no_terminal_tambem_no_canal(painel):
    canal = criar_canal(painel.cliente, painel.raiz)

    assert painel.cliente.post(f"/api/canais/{canal['id']}/terminal").status_code == 200
    assert next(p for p in painel.sistema.pedidos if p[0] == "abrir_terminal")[1] == Path(canal["pasta"])


def test_cada_conta_enxerga_as_skills_que_vem_com_o_painel(tmp_path):
    skills = tmp_path / "skills"
    (skills / "humanizer").mkdir(parents=True)
    app, *_ = montar(tmp_path, pasta_skills=skills)
    with cliente(app) as c:
        conta = cadastrar(c, "Wedson")[0]

    assert (Path(conta["pasta"]) / "skills" / "humanizer").is_dir()
    assert (Path(conta["pasta"]) / "skills").resolve() == skills.resolve()


def test_conta_cadastrada_antes_das_skills_ganha_a_ligacao_ao_abrir_o_painel(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        conta = cadastrar(c, "Dini")[0]
    assert not (Path(conta["pasta"]) / "skills").exists()

    skills = tmp_path / "skills"
    skills.mkdir()
    app, *_ = montar(tmp_path, pasta_skills=skills)
    with cliente(app):
        pass

    assert (Path(conta["pasta"]) / "skills").resolve() == skills.resolve()


def test_sem_conta_cadastrada_o_limite_espera_em_vez_de_falhar(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite", "escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        parada = esperar(c, video, 6, "esperando_conta")

        assert "Contas do Claude" in parada["mensagem"]


def test_cadastrar_uma_conta_tira_a_etapa_da_espera(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite", "escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_conta")

        cadastrar(c, "Wedson 81")

        esperar(c, video, 6, "esperando_aprovacao", limite=10)


def test_sem_conta_cadastrada_a_etapa_volta_quando_o_limite_renova(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["limite_curto", "escreve"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)

        esperar(c, video, 6, "esperando_aprovacao", limite=10)


# ----------------------------------------------------------------- tarefa 125: remover a conta
def test_remover_a_conta_tira_do_rodizio_e_guarda_o_login(tmp_path):
    """27/11, pedido do Wedson: "tire também daqui, de contas Claude [...] A opção de remover [...] as que tiver inativa aqui
    eu quero estar removendo". A conta sai da lista e da ordem de todos os perfis; a pasta do login fica no PC (ela aponta
    para as conversas e as skills de todas as contas, e apagar poderia levar junto o que é das outras)."""
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        inativa, ativa = cadastrar(c, "Diny Vlogs", "Wedson 81")
        perfil = c.post("/api/perfis", json={"nome": "Edilaine", "pasta_estudio": str(tmp_path / "e")}).json()
        c.put(f"/api/perfis/{perfil['id']}/ordem-das-contas", json={"contas": [inativa["id"], ativa["id"]]})

        r = c.delete(f"/api/contas/{inativa['id']}")

        assert r.status_code == 200
        assert [x["id"] for x in c.get("/api/contas").json()] == [ativa["id"]]
        assert c.get(f"/api/perfis/{perfil['id']}/ordem-das-contas").json()["contas"] == [ativa["id"]]
        pasta = Path(inativa["pasta"])
        assert (pasta / ".credentials.json").exists()  # nada sai do disco
        assert (Path(ativa["pasta"]) / "projects").resolve().is_dir()  # as conversas de todas continuam

        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")
        assert [p.config_dir for p in claude.chamadas] == [Path(ativa["pasta"])]  # o rodízio já não usa a removida


def test_remover_conta_que_nao_existe(painel):
    assert painel.cliente.delete("/api/contas/999").status_code == 404


def test_cadastrar_de_novo_com_o_mesmo_nome_volta_com_o_login(painel):
    conta, = cadastrar(painel.cliente, "Diny Vlogs")
    painel.cliente.delete(f"/api/contas/{conta['id']}")

    de_novo = painel.cliente.post("/api/contas", json={"nome": "Diny Vlogs"})

    assert de_novo.status_code == 201 and de_novo.json()["com_login"] is True
