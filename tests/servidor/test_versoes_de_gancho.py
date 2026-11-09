"""Tarefa 24, parte B (decisão Q41 e respostas do Wedson em 08/11): "Fazer 3 versões de gancho" aparece depois do
vídeo final aprovado. Cada versão irmã nasce do vídeo pronto, com o mesmo título; o Claude reescreve só o começo, só o
começo é narrado e montado de novo, e cada versão passa pela aprovação. O placar compara as versões."""
import time
from pathlib import Path

from servidor import metricas
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_ajustes_e_video_final import ate_o_video_final
from tests.servidor.test_fila_e_roteiro import esperar


def aprovado(c, tmp_path) -> dict:
    video = ate_o_video_final(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")
    return video


def irmas_de(c, limite=10.0) -> list[dict]:
    """As versões são criadas em segundo plano: espera as três aparecerem na lista do canal (o canal de teste é o 1)."""
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        irmas = [v for v in c.get("/api/canais/1/videos").json() if v["relacao"] == "gancho"]
        if len(irmas) == 3:
            return irmas
        time.sleep(0.05)
    raise AssertionError("as 3 versões não apareceram")


def test_tres_versoes_de_gancho_nascem_do_video_aprovado_e_refazem_so_o_comeco(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "pacote", "ajuste"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        cedo = c.post(f"/api/videos/{video['id']}/versoes-de-gancho")  # antes do vídeo final aprovado: ainda não
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")
        r = c.post(f"/api/videos/{video['id']}/versoes-de-gancho")
        de_novo = c.post(f"/api/videos/{video['id']}/versoes-de-gancho")
        irmas = irmas_de(c)
        for irma in irmas:
            esperar(c, irma, 10, "esperando_aprovacao", limite=20)
        da_irma = c.post(f"/api/videos/{irmas[0]['id']}/versoes-de-gancho")
        etapas_da_irma = {e["chave"]: e["estado"] for e in c.get(f"/api/videos/{irmas[0]['id']}/etapas").json()}

    assert cedo.status_code == 409 and r.status_code == 202, r.text
    assert de_novo.status_code == 409 and da_irma.status_code == 409  # uma vez só, e não há versão de versão
    assert sorted(v["variante"] for v in irmas) == ["A", "B", "C"] and all(v["pai_numero"] == video["numero"] for v in irmas)
    assert all(v["titulo"] == video["titulo"] for v in irmas)  # o mesmo título: o placar compara só o gancho
    original, irma = Path(video["pasta"]), Path(irmas[0]["pasta"])
    assert (irma / "roteiro.md").exists() and (irma / "pacote-do-original.json").exists()
    assert (irma / "audio" / "S01.wav").stat().st_mtime == (original / "audio" / "S01.wav").stat().st_mtime  # não narrou de novo
    assert [etapas_da_irma[k] for k in ("roteiro", "quadro-chave", "narracao", "montagem")] == ["concluida"] * 4
    assert etapas_da_irma["ajustes"] == "esperando_aprovacao" and etapas_da_irma["pacote"] == "bloqueada"
    pedidos = [ch.texto for ch in claude.chamadas if "Versão de gancho" in ch.texto]
    assert len(pedidos) == 3 and len({p.split("ângulo:")[1][:40] for p in pedidos}) == 3  # um ângulo diferente em cada


def test_o_placar_compara_as_versoes_e_elas_nao_contam_como_videos_testados(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "pacote", "ajuste"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = aprovado(c, tmp_path)
        c.post(f"/api/videos/{video['id']}/versoes-de-gancho")
        irma = irmas_de(c)[0]
        metricas.gravar_publicacao(Path(irma["pasta"]), youtube_id="abc123", link="https://youtu.be/abc123")
        metricas.anotar(Path(irma["pasta"]), "abc123", {"visualizacoes": 5400, "curtidas": 310, "comentarios": 12})
        do_original = c.get(f"/api/videos/{video['id']}/versoes-de-gancho").json()
        da_irma = c.get(f"/api/videos/{irma['id']}/versoes-de-gancho").json()  # de qualquer versão, a mesma comparação
        placar = c.get("/api/canais/1/placar").json()

    assert do_original["pode_criar"] is False and len(do_original["versoes"]) == 4
    assert do_original["versoes"][0]["id"] == video["id"] and do_original["versoes"][0]["gancho"] == "original"
    linha = next(v for v in da_irma["versoes"] if v["id"] == irma["id"])
    assert linha["visualizacoes"] == 5400 and linha["curtidas"] == 310
    assert [v["id"] for v in da_irma["versoes"]] == [v["id"] for v in do_original["versoes"]]
    assert placar["testados"] == 0  # só a versão tem números: versão de gancho não é vídeo novo na regra dos 10 a 15
