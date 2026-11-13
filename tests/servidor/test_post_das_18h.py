"""13/11, pedido do Wedson: "posto o vídeo às 11, programado, e às 18 crio um post ou enquete, pra tentar chamar pro vídeo
das 11 de novo e pegar o público da noite"; depois: "pesquise o uso e crie conforme o uso do post, com validação e SEO",
"todos [os canais], inclusive os futuros" e "já deixe ali uma orientação pra programar o vídeo para as 11 e o post para
as 18".

O pacote ganha o post das 18h: um "teste" (o quiz do YouTube, com uma resposta certa e a explicação depois do voto) ou uma
"enquete" de texto. Os limites são os da ajuda do YouTube (até 4 respostas; 80 caracteres no teste e 65 na enquete; a
explicação até 500), e o post cita a palavra-chave principal do vídeo. O post fora dos limites volta ao Claude uma vez, na
mesma conversa; se continuar errado, fica de fora com um aviso, sem barrar o título, a descrição e as capas."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from servidor import pacote
from tests.servidor.apoio import POST_DAS_18H as TESTE
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_pacote import ate_o_pacote


def painel(tmp_path, *cenarios):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", *cenarios])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    return app, claude


def log_do_pacote(video) -> str:
    return "\n".join(l.read_text(encoding="utf-8") for l in (Path(video["pasta"]) / "logs").glob("11-*.log"))


def test_o_post_aparece_no_pacote_com_a_orientacao_das_11h_e_das_18h(tmp_path):
    app, claude = painel(tmp_path, "pacote_com_post")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert pronto["post"] == TESTE
    assert any("11h" in l and "18h" in l for l in pronto["lembretes"])
    assert len(claude.chamadas) == 3  # o post certo não pede correção


def test_o_pedido_do_pacote_pede_o_post_e_o_humanizer_passa_por_ele(tmp_path):
    app, claude = painel(tmp_path, "pacote_com_post")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pedido = claude.chamadas[2].texto
    assert '"post"' in pedido and "Post das 18h" in pedido and "palavra-chave principal" in pedido
    assert "o post das 18h pela skill humanizer" in pedido


def test_o_post_fora_dos_limites_volta_ao_claude_na_mesma_conversa(tmp_path):
    app, claude = painel(tmp_path, "pacote_post_errado", "corrige_post")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    correcao = claude.chamadas[3]
    assert correcao.sessao == "sessao-3" and "80 caracteres" in correcao.texto and "humanizer" in correcao.texto
    assert pronto["post"] == TESTE
    assert pronto["titulo"] == "Como Roma acabou com os piratas em 3 meses?"


def test_o_post_que_continua_errado_fica_de_fora_sem_barrar_o_pacote(tmp_path):
    app, claude = painel(tmp_path, "pacote_post_errado")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert len(claude.chamadas) == 4  # uma correção só
    assert pronto["post"] is None and pronto["titulo"] == "Como Roma acabou com os piratas em 3 meses?"
    assert "Aviso: o post das 18h ficou de fora" in log_do_pacote(video)


def test_o_pacote_sem_post_continua_valendo_como_antes(tmp_path):
    app, claude = painel(tmp_path, "pacote")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert pronto["post"] is None and len(claude.chamadas) == 3
    assert any("11h" in l for l in pronto["lembretes"])  # o vídeo das 11h vale para todo pacote


@pytest.mark.parametrize("mudanca, trecho", [
    ({"opcoes": ["a", "b", "c", "d", "e"]}, "4"),
    ({"opcoes": ["só uma"]}, "2"),
    ({"opcoes": ["x" * 81, "b"]}, "80 caracteres"),
    ({"tipo": "enquete", "opcoes": ["x" * 66, "b"]}, "65 caracteres"),
    ({"opcoes": ["Igual", "igual"]}, "repetida"),
    ({"correta": 4}, "correta"),
    ({"correta": None}, "correta"),
    ({"explicacao": "x" * 501}, "500"),
    ({"pergunta": "  "}, "pergunta"),
    ({"tipo": "quiz"}, "tipo"),
])
def test_os_limites_do_youtube(mudanca, trecho):
    with pytest.raises(ValidationError) as erro:
        pacote.PostDaNoite.model_validate({**TESTE, **mudanca})

    assert trecho in str(erro.value)


def test_a_enquete_nao_tem_resposta_certa_nem_explicacao():
    post = pacote.PostDaNoite.model_validate({**TESTE, "tipo": "enquete"})

    assert post.correta is None and post.explicacao == ""


def test_o_post_cita_a_palavra_chave_principal(tmp_path):
    def problema(post, chaves):
        (tmp_path / pacote.ARQUIVO).write_text(json.dumps({"titulo": "t", "descricao": "d", "tags": [], "palavras_chave": chaves,
                                                           "post": post}, ensure_ascii=False), encoding="utf-8")
        return pacote.problema_do_post(tmp_path)

    assert problema(TESTE, ["piratas", "pompeu"]) is None
    assert problema({**TESTE, "pergunta": "Por que a PIRATARIA parou?"}, ["pirataria"]) is None
    assert problema({**TESTE, "pergunta": "Quem salvou o trigo de Roma?"}, ["Tampão de Darién"]) is not None
    assert problema(TESTE, ["tampao de darien"]) and "palavra-chave" in problema(TESTE, ["tampao de darien"])
    assert problema(TESTE, []) is None  # sem a pesquisa, não há o que cobrar
    assert problema(None, ["piratas"]) is None  # o pacote sem post não tem problema de post
