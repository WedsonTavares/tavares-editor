"""Tarefa 100b, o 3.0: o roteiro do vídeo longo, em takes e capítulos. Cada take ("### Take N") vira um vídeo filho com a
sua aprovação; cada capítulo ("#### Capítulo N: nome") entra na tela e na descrição. O painel confere a forma antes de o
roteiro ir para a sua aprovação."""
from servidor import takes
from servidor.etapas import ritmo_do_visual


def roteiro(n_takes=4, caps_por_take=3, falas_por_cap=10, pular_capitulo=False):
    linhas = ["# Roteiro: Bolívia", "", "## Embalagem", "", "Título: Por que a Bolívia tem Marinha?", "Palavra-chave: Bolívia",
              "Comentário fixado: Você sabia?", "", "## Roteiro", ""]
    n = 1
    for t in range(1, n_takes + 1):
        linhas += [f"### Take {t}", ""]
        for _ in range(caps_por_take):
            if pular_capitulo and n == 3:
                n += 1
            linhas += [f"#### Capítulo {n}: Nome do capítulo {n}", ""]
            linhas += [f"Esta é a fala {i} do capítulo {n}, com umas doze palavras para contar o tempo da fala." for i in range(falas_por_cap)]
            linhas.append("")
            n += 1
    return "\n".join(linhas)


def test_o_roteiro_longo_vira_takes_e_capitulos():
    partes = takes.dividir(roteiro())

    assert [t.numero for t in partes] == [1, 2, 3, 4]
    assert [c.numero for t in partes for c in t.capitulos] == list(range(1, 13))
    assert partes[1].capitulos[0].nome == "Nome do capítulo 4"
    assert len(partes[0].falas) == 30 and partes[0].falas[0].startswith("Esta é a fala 0 do capítulo 1")
    assert takes.problemas(roteiro()) == []


def test_o_que_falta_no_roteiro_longo_volta_em_portugues():
    assert any("Take" in p for p in takes.problemas("# Roteiro\n\n## Roteiro\n\nUma fala só.\n"))
    assert any("em sequência" in p for p in takes.problemas(roteiro(pular_capitulo=True)))
    assert any("2 a 4 capítulos" in p for p in takes.problemas(roteiro(caps_por_take=1)))
    assert any("minutos" in p for p in takes.problemas(roteiro(falas_por_cap=2)))  # curto demais


def test_o_pedido_do_roteiro_longo_explica_os_takes_e_nao_e_short():
    longo = ritmo_do_visual({"tema_mapa": "atlas2", "estilo": "mapa", "formato": "longo"})
    short = ritmo_do_visual({"tema_mapa": "atlas2", "estilo": "mapa", "formato": "vertical"})

    assert "### Take 1" in longo and "#### Capítulo" in longo and "não é um Short" in longo
    assert "### Take" not in short and "Isso Virou História" in short  # o Short do Atlas segue o molde dele (116g)


def test_a_etapa_do_roteiro_longo_confere_os_takes_e_pede_a_correcao_uma_vez(tmp_path):
    from tests.servidor.apoio import ClaudeFalso, cliente, montar
    from tests.servidor.test_fila_e_roteiro import criar_canal, esperar, rodar_roteiro

    claude = ClaudeFalso(cenarios=["roteiro_longo_sem_takes", "roteiro_longo"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Bolívia", "formato": "longo"}).json()
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_aprovacao", limite=15)

    assert takes.problemas((tmp_path / "x").parent.joinpath(video["pasta"], "roteiro.md").read_text(encoding="utf-8")) == []
    assert len(claude.chamadas) >= 2 and "### Take 1" in claude.chamadas[-1].texto  # a correção, na mesma conversa
    assert "### Take 1" in claude.chamadas[0].texto and "não é um Short" in claude.chamadas[0].texto
    assert parada["estado"] == "esperando_aprovacao"
