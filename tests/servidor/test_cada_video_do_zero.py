"""Tarefa 55: cada vídeo começa do zero, e o quadro-chave não perde a foto por medo de errar o nome.

Pedido do Wedson em 10/11, depois do Short 16 sair no formato antigo: "a cada vídeo novo a IA fica pegando o contexto ou é
contexto iniciado do zero? Se for iniciar do zero, beleza, mas se for pegar contexto antigo de outros vídeos, não."

O que o vídeo leva do canal são as regras curadas: a skill do canal (com versões, aprovada por ele) e as regras aprovadas
na Conversa. O diário do canal (CONTEXTO.md, com anotações de 08/11 em diante) e o roteiro de outro vídeo ficam de fora:
eram eles que traziam de volta o like no meio, os 315 palavras, o "Como Roma..." e a capa do mapa ilustrado.
"""
import json
from pathlib import Path

from servidor import skill_do_canal
from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro
from tests.servidor.test_quadro_chave import ate_o_quadro_chave, painel_do_mapa

ANOTACAO_VELHA = "Capa no estilo mapa ilustrado, 2 ou 3 palavras (anotação de 08/11)."
REGRA_DA_SKILL = "O gancho é a pergunta do título."


def test_o_video_leva_a_skill_do_canal_e_nao_o_diario_do_canal(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    with open(Path(canal["pasta"]) / "CONTEXTO.md", "a", encoding="utf-8") as f:
        f.write(f"- {ANOTACAO_VELHA}\n")
    skill_do_canal.instalar(Path(canal["pasta"]), canal["nome"], f"## Roteiro\n\n- {REGRA_DA_SKILL}\n", "teste")
    video = criar_video(c, canal)

    rodar_roteiro(c, video)
    esperar(c, video, 6, "esperando_aprovacao")

    pedido = painel.claude.chamadas[0].texto
    assert REGRA_DA_SKILL in pedido
    assert ANOTACAO_VELHA not in pedido
    assert "começa do zero" in pedido


def test_o_roteiro_nao_leva_o_roteiro_de_outro_video(painel):
    c = painel.cliente
    canal = criar_canal(c, painel.raiz)
    primeiro = criar_video(c, canal, "Piratas")
    rodar_roteiro(c, primeiro)
    c.post(f"/api/etapas/{esperar(c, primeiro, 6, 'esperando_aprovacao')['id']}/aprovar")
    segundo = criar_video(c, canal, "Aquedutos")

    rodar_roteiro(c, segundo)
    esperar(c, segundo, 6, "esperando_aprovacao")

    pedido = next(p.texto for p in painel.claude.chamadas if p.pasta == Path(segundo["pasta"]))
    assert "Texto do roteiro." not in pedido  # o que o Claude de mentira escreveu no roteiro do primeiro
    assert "Exemplo do canal" not in pedido


def test_o_projeto_que_o_painel_recusa_volta_para_a_ia_corrigir_na_mesma_sessao(tmp_path):
    """No Short 16 a IA deixou a foto de fora porque "não conseguiu confirmar o nome do arquivo". Quem confere é o painel:
    o nome errado (ou qualquer outra recusa) volta para ela na mesma sessão, com o motivo e os nomes parecidos, em vez de
    a etapa falhar."""
    app, claude, _ = painel_do_mapa(tmp_path, cenarios=("escreve", "projeto_invalido", "projeto"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        esperar(c, video, 7, "esperando_aprovacao")

        correcao = claude.chamadas[2]
        assert correcao.sessao == "sessao-1"
        assert "projeto.json" in correcao.texto and "não serve" in correcao.texto
        assert json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))["cenas"]


def test_o_projeto_que_continua_recusado_falha_com_o_erro(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path, cenarios=("escreve", "projeto_invalido"))
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert "projeto.json" in esperar(c, video, 7, "falhou")["mensagem"]
        assert len(claude.chamadas) == 4  # o roteiro, o projeto e duas correções


def test_o_quadro_chave_pede_ao_menos_uma_foto_e_diz_que_o_painel_confere_o_nome(tmp_path):
    app, claude, _ = painel_do_mapa(tmp_path, motor=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao")

    pedido = " ".join(claude.chamadas[1].texto.split())
    assert "de 1 a 3" in pedido
    assert "o painel confere o nome e a licença" in pedido
