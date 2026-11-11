"""Tarefa 57: as palavras-chave do nicho no SEO. Pedido do Wedson em 10/11: "na descrição tem que haver palavras-chave
relacionadas ao tema, para eu ser encontrado; já tá legal, não quero que mude a estrutura, porém tem que adicionar
palavras-chave do nicho, de uma forma mais ampla".

A pesquisa ganha as buscas amplas do nicho (o nome do canal e do nicho: "roma", "historia", "imperios"), a frase do canal
na descrição leva de 3 a 5 delas e as últimas tags também. E a pesquisa do assunto perdeu o ruído que fazia os "mais
vistos do tema" do Short 17 virem de música indiana: "Cada" (uma palavra que começava a linha da pauta) virava nome
próprio, a régua brasileira (Maracanã) e as fontes (Phys.org, Dezeen) viravam sementes, e o Coliseu do título ia para o
fim da fila."""
import json
from pathlib import Path

from servidor import seo
from tests.servidor.apoio import SugestoesFalsas, cliente
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_pacote import ate_o_pacote
from tests.servidor.test_seo_e_capa import painel

PAUTA_17 = """# Pauta 17: Como Roma esvaziava o Coliseu em minutos?

Tema: Os corredores, as escadas e as entradas numeradas do Coliseu como máquina de fluxo de gente.

## Fatos

- O Coliseu tinha 80 entradas no térreo, 76 numeradas para o público.
- Cada espectador tinha um ingresso com entrada, setor e fila marcados.
- Régua brasileira: o Maracanã comporta cerca de 78 mil pessoas (a conferir).
- A conferir antes de gravar: li só cobertura secundária (Phys.org, Dezeen); o tempo de evacuação.

## Fontes

- Seymour et al., Science Advances.
"""


def test_palavra_que_so_comeca_a_linha_regua_e_fonte_nao_viram_nome():
    nomes = seo.nomes_proprios(PAUTA_17 + "\nCada um acha o seu lugar.")

    assert nomes[0] == "Coliseu"
    for fora in ("Cada", "Maracanã", "Phys", "Dezeen", "Seymour"):
        assert fora not in nomes, nomes


def test_o_nome_do_titulo_vem_primeiro_nas_sementes():
    sementes = seo.sementes("Como Roma esvaziava o Coliseu em minutos?", PAUTA_17)

    assert sementes[:2] == ["coliseu", "coliseu roma"]
    assert "cada" not in sementes and "maracanã" not in sementes


def test_as_sementes_do_nicho_saem_do_canal_e_do_nicho():
    assert seo.sementes_do_nicho("Roma em Mapas\nHistória e impérios em mapas") == ["roma", "historia", "imperios"]
    assert seo.sementes_do_nicho("Missão Paralela\nNicho 3 - Jogos") == ["missao", "paralela", "jogos"]


def test_a_pesquisa_traz_as_buscas_amplas_do_nicho(tmp_path):
    sugestoes = SugestoesFalsas(respostas={
        "coliseu": ["coliseu de roma"], "roma": ["roma antiga", "império romano", "roma x real madrid"],
        "historia": ["história antiga", "história de roma"], "imperios": ["impérios antigos"]})

    pesquisa = seo.pesquisar(tmp_path, "Como Roma esvaziava o Coliseu em minutos?", sugestoes, assunto=PAUTA_17,
                             nicho="Roma em Mapas\nHistória e impérios em mapas")

    assert pesquisa["nicho"]["roma"] == ["roma antiga", "império romano", "roma x real madrid"]  # a IA escolhe as que combinam
    assert pesquisa["nicho"]["historia"] == ["história antiga", "história de roma"]
    texto = seo.para_o_pedido(pesquisa)
    assert "Buscas amplas do nicho" in texto and "império romano" in texto
    assert seo.ler(tmp_path)["nicho"] == pesquisa["nicho"]


def test_o_pacote_pede_as_palavras_do_nicho_na_frase_do_canal_e_nas_tags(tmp_path):
    sugestoes = SugestoesFalsas(respostas={"piratas": ["piratas curiosidades"], "roma": ["roma antiga", "império romano"],
                                           "historia": ["história antiga"]})
    app, claude, _motor, _ = painel(tmp_path, sugestoes=sugestoes)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pedido = " ".join(claude.chamadas[2].texto.split())
    assert "Nicho: História" in pedido
    assert "Buscas amplas do nicho" in pedido and "império romano" in pedido
    assert "buscas amplas do nicho" in pedido.split("Descrição:")[1].split("- Tags:")[0]  # na frase do canal
    assert "buscas amplas do nicho" in pedido.split("- Tags:")[1].split("- Palavras-chave:")[0]  # e no fim das tags
    pesquisa = json.loads((Path(video["pasta"]) / "seo.json").read_text(encoding="utf-8"))
    assert pesquisa["nicho"]["roma"] == ["roma antiga", "império romano"]


def test_a_pesquisa_antiga_sem_o_nicho_ganha_o_nicho_no_pacote(tmp_path):
    """O vídeo que fez o roteiro antes desta tarefa tem o seo.json sem o nicho: o pacote busca só o que falta."""
    (tmp_path / "seo.json").write_text(json.dumps({"versao": seo.VERSAO, "sementes": ["piratas"],
                                                   "sugestoes": {"piratas": ["piratas curiosidades"]},
                                                   "mais_vistos": [], "avisos": []}), encoding="utf-8")
    sugestoes = SugestoesFalsas(respostas={"roma": ["roma antiga"]})

    dados = seo.pesquisar_nicho(tmp_path, seo.ler(tmp_path), sugestoes, "Roma em Mapas\nHistória")

    assert sugestoes.chamadas == ["roma", "historia"]
    assert dados["nicho"] == {"roma": ["roma antiga"]} and dados["sugestoes"]["piratas"] == ["piratas curiosidades"]
    assert seo.ler(tmp_path)["nicho"] == {"roma": ["roma antiga"]}
