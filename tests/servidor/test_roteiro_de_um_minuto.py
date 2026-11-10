"""Tarefa 46: o Short tem no máximo 1 minuto. Pedido do Wedson em 10/11: "precisamos encurtar os vídeos até 1 minuto".
Quando a fala do roteiro de um Short passa de 150 palavras (uns 55 segundos de voz, mais as pausas), o painel pede ao
Claude, na mesma sessão, uma rodada de corte. O vídeo Longo não muda."""
from pathlib import Path

from servidor import repeticao
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_documentario import CANAL_DOC
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def palavras_da_fala(pasta: Path) -> int:
    return sum(len(fala.split()) for _lugar, fala in repeticao.falas_do_roteiro((pasta / "roteiro.md").read_text(encoding="utf-8")))


def test_short_com_mais_de_um_minuto_de_fala_e_cortado(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve_longo", "corta"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 2
    corte = claude.chamadas[1]
    assert "1 minuto" in corte.texto and "200 palavras" in corte.texto and corte.sessao == "sessao-1"
    assert palavras_da_fala(Path(video["pasta"])) == 120  # as fontes do roteiro não contam como fala


def test_short_que_continua_longo_para_e_avisa(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve_longo", "escreve_longo"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 2  # uma rodada de corte só
    assert "1 minuto" in parada["mensagem"] and "200 palavras" in parada["mensagem"]


def test_short_curto_nao_ganha_rodada_de_corte(tmp_path):
    claude = ClaudeFalso(cenarios=["corta"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 1


def test_video_longo_nao_e_cortado(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve_longo"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DOC).json()
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 1
