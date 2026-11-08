"""Tarefa 32: a Conversa propõe uma mudança de regra (relato do Wedson em 08/11: "precisava adicionar uma regrinha … e
não consegui via chat por conta das regras"). O Claude da Conversa continua só lendo: ele escreve a proposta na resposta,
e quem grava é o painel, depois do sim. A regra do canal entra numa versão nova da skill do canal; a da Fábrica, no
arquivo de regras aprovadas da skill fabrica-videos-dark, fora do Git (para o botão Atualizar seguir funcionando)."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from servidor import mensagens, regras_da_fabrica, skill_do_canal
from servidor.conversa import separar_proposta
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_conversa import esperar_resposta
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro

RAIZ = Path(__file__).resolve().parents[2]
REGRA_CANAL = "Todo Short pede o like logo depois do primeiro número que surpreende."
REGRA_FABRICA = "Nunca use a palavra incrível na narração."


def resposta_com_proposta(onde: str, regra: str) -> str:
    return ("Dá para deixar isso como regra.\nPROPOSTA DE REGRA: "
            + json.dumps({"onde": onde, "o_que_muda": "O pedido de like ganha um lugar fixo.", "regra": regra}, ensure_ascii=False))


def canal_com_skill(c, tmp_path) -> dict:
    canal = criar_canal(c, tmp_path)
    skill_do_canal.instalar(Path(canal["pasta"]), canal["nome"], "## Gancho\n\n- O número vem no primeiro segundo.", "teste")
    return canal


def pedir_regra(c, alvo: str, alvo_id: int) -> dict:
    c.post(f"/api/{alvo}/{alvo_id}/conversa", json={"texto": "Toda vez peça o like depois do primeiro número."})
    return esperar_resposta(c, alvo, alvo_id)["mensagens"][-1]


def test_regra_do_canal_pedida_na_conversa_so_entra_na_skill_com_o_sim(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"], resposta=resposta_com_proposta("canal", REGRA_CANAL))
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_com_skill(c, tmp_path)
        video = criar_video(c, canal)
        resposta = pedir_regra(c, "videos", video["id"])
        pasta_canal = Path(canal["pasta"])
        assert skill_do_canal.atual(pasta_canal)[0] == 1  # nada entra antes do sim

        r = c.post(f"/api/videos/{video['id']}/conversa/propostas/{resposta['proposta']['id']}/aprovar")
        de_novo = c.post(f"/api/videos/{video['id']}/conversa/propostas/{resposta['proposta']['id']}/aprovar")
        mensagens = c.get(f"/api/videos/{video['id']}/conversa").json()["mensagens"]

    assert resposta["texto"] == "Dá para deixar isso como regra."  # a linha da proposta não aparece como texto
    assert resposta["proposta"]["onde"] == "canal" and resposta["proposta"]["regra"] == REGRA_CANAL
    assert resposta["proposta"]["estado"] == "pendente"
    assert r.status_code == 200, r.text
    assert de_novo.status_code == 409  # dois cliques não põem a regra duas vezes
    versao, texto = skill_do_canal.atual(pasta_canal)
    assert versao == 2 and REGRA_CANAL in texto and "O número vem no primeiro segundo." in texto
    assert skill_do_canal.historico(pasta_canal)[-1]["mudancas"] == "O pedido de like ganha um lugar fixo."
    assert mensagens[-2]["proposta"]["estado"] == "aprovada" and "versão 2" in mensagens[-1]["texto"]
    assert REGRA_CANAL in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")
    assert REGRA_CANAL in (pasta_canal / "CONTEXTO.md").read_text(encoding="utf-8")  # a regra é do canal: fica lá também


def test_regra_da_fabrica_aprovada_vale_nos_pedidos_seguintes_e_fica_fora_do_git(tmp_path):
    skills = tmp_path / "skills"
    (skills / "fabrica-videos-dark").mkdir(parents=True)
    claude = ClaudeFalso(cenarios=["responde", "escreve"], resposta=resposta_com_proposta("fabrica", REGRA_FABRICA))
    app, *_ = montar(tmp_path, claude=claude, pasta_skills=skills)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        resposta = pedir_regra(c, "canais", canal["id"])
        r = c.post(f"/api/canais/{canal['id']}/conversa/propostas/{resposta['proposta']['id']}/aprovar")
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert r.status_code == 200, r.text
    regras = (skills / "fabrica-videos-dark" / "regras-aprovadas.md").read_text(encoding="utf-8")
    assert REGRA_FABRICA in regras
    assert REGRA_FABRICA in claude.chamadas[-1].texto  # o pedido do roteiro já leva a regra
    assert "skills/fabrica-videos-dark/regras-aprovadas.md" in (RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert "regras-aprovadas.md" in (RAIZ / "skills" / "fabrica-videos-dark" / "SKILL.md").read_text(encoding="utf-8")


def test_descartar_a_proposta_nao_muda_nada(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"], resposta=resposta_com_proposta("canal", REGRA_CANAL))
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_com_skill(c, tmp_path)
        resposta = pedir_regra(c, "canais", canal["id"])

        r = c.post(f"/api/canais/{canal['id']}/conversa/propostas/{resposta['proposta']['id']}/descartar")
        depois = c.post(f"/api/canais/{canal['id']}/conversa/propostas/{resposta['proposta']['id']}/aprovar")
        proposta = c.get(f"/api/canais/{canal['id']}/conversa").json()["mensagens"][-2]["proposta"]

    assert r.status_code == 200 and depois.status_code == 409
    assert proposta["estado"] == "descartada" and skill_do_canal.atual(Path(canal["pasta"]))[0] == 1


def test_proposta_que_o_painel_nao_entende_vira_aviso(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"], resposta='Pode ser.\nPROPOSTA DE REGRA: {"onde": "lua", "regra": ""}')
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        pedir_regra(c, "canais", canal["id"])
        mensagens = c.get(f"/api/canais/{canal['id']}/conversa").json()["mensagens"]

    assert mensagens[-1]["texto"].startswith("Pode ser.") and "não entendeu a proposta" in mensagens[-1]["texto"]
    assert "PROPOSTA DE REGRA" not in mensagens[-1]["texto"] and mensagens[-1].get("proposta") is None


def test_o_pedido_da_conversa_ensina_a_propor_regra(tmp_path):
    claude = ClaudeFalso(cenarios=["responde"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        pedir_regra(c, "canais", canal["id"])

    texto = claude.chamadas[0].texto
    assert "PROPOSTA DE REGRA:" in texto and '"onde"' in texto and claude.chamadas[0].so_leitura is True


def test_regra_aprovada_na_conversa_sobrevive_a_uma_skill_nova_do_canal(tmp_path):
    """A etapa 4 rodada de novo, ou a proposta da etapa 12, reescrevem a skill inteira: as regras que você aprovou na
    Conversa não podem sumir sem você ver."""
    canal = tmp_path / "Canal"
    skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Primeira regra.", "teste")
    skill_do_canal.acrescentar_regra(canal, "Roma", REGRA_CANAL, "Like com lugar fixo.", "Conversa do canal")

    versao = skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Outra regra, do canal modelo.", "etapa 4")

    texto = skill_do_canal.atual(canal)[1]
    assert versao == 3 and "Outra regra, do canal modelo." in texto and REGRA_CANAL in texto
    assert texto.count(skill_do_canal.SECAO_DA_CONVERSA) == 1


# ------------------------------------------------------------------ revisão em dois eixos da tarefa 32

@pytest.mark.parametrize("resposta", [
    'Pode ser.\n**PROPOSTA DE REGRA:** {"onde": "canal", "o_que_muda": "x", "regra": "Like depois do número."}',
    'Pode ser.\nPROPOSTA DE REGRA:\n```json\n{"onde": "canal",\n "o_que_muda": "x",\n "regra": "Like depois do número."}\n```',
    'Pode ser.\nPROPOSTA DE REGRA: {"onde": "Fábrica", "o_que_muda": "x", "regra": "Like depois do número."}.',
])
def test_a_proposta_e_entendida_com_os_tropecos_comuns_de_formato(resposta):
    separada = separar_proposta(resposta)
    assert separada.texto == "Pode ser." and separada.proposta["regra"] == "Like depois do número."


def test_proposta_quebrada_some_do_texto_e_vira_aviso():
    separada = separar_proposta('Pode ser.\nPROPOSTA DE REGRA: {"onde": "canal",\n "regra": ')
    assert separada.proposta is None and "{" not in separada.texto and "não entendeu" in separada.texto


def test_duas_propostas_na_mesma_resposta_fica_a_primeira_com_aviso():
    linha = 'PROPOSTA DE REGRA: {"onde": "canal", "o_que_muda": "x", "regra": "R%d."}'
    separada = separar_proposta("Duas.\n" + linha % 1 + "\n" + linha % 2)
    assert separada.proposta["regra"] == "R1." and "PROPOSTA" not in separada.texto and "uma proposta por vez" in separada.texto


def test_a_mesma_regra_aprovada_de_novo_nao_duplica(tmp_path):
    """Se a marcação da proposta falhar depois de gravar a regra, o próximo Aprovar não pode pôr a regra duas vezes."""
    canal = tmp_path / "Canal"
    skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Primeira.", "teste")
    versoes = [skill_do_canal.acrescentar_regra(canal, "Roma", REGRA_CANAL, "x", "Conversa") for _ in range(2)]
    skills = tmp_path / "skills"
    (skills / "fabrica-videos-dark").mkdir(parents=True)
    for _ in range(2):
        regras_da_fabrica.acrescentar(skills, REGRA_FABRICA, "Conversa")

    assert versoes == [2, 2] and skill_do_canal.atual(canal)[1].count(REGRA_CANAL) == 1
    assert regras_da_fabrica.ler(skills) == [REGRA_FABRICA]


def test_arquivo_de_regras_vazio_ou_salvo_em_ansi_nao_quebra_nada(tmp_path):
    """O arquivo é feito para abrir à mão: o Bloco de Notas pode salvar vazio ou em ANSI."""
    skills = tmp_path / "skills"
    arquivo = skills / "fabrica-videos-dark" / "regras-aprovadas.md"
    arquivo.parent.mkdir(parents=True)
    arquivo.write_bytes(b"")
    regras_da_fabrica.acrescentar(skills, REGRA_FABRICA, "Conversa")
    assert regras_da_fabrica.ler(skills) == [REGRA_FABRICA]

    arquivo.write_bytes(f"- {REGRA_FABRICA}\n".encode("cp1252"))
    assert regras_da_fabrica.ler(skills) == [REGRA_FABRICA]


def test_a_secao_das_regras_da_conversa_e_do_painel(tmp_path):
    """A etapa 4 ou a 12 reescrevem a skill inteira: se copiarem a seção (velha, ou com outro título), ela não muda
    nem duplica. Quem mexe nela é o painel, pela Conversa."""
    canal = tmp_path / "Canal"
    skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Primeira.", "teste")
    skill_do_canal.acrescentar_regra(canal, "Roma", REGRA_CANAL, "x", "Conversa")

    skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Outra.\n\n## regras pedidas na conversa\n\n- Uma regra velha.", "etapa 4")

    texto = skill_do_canal.atual(canal)[1]
    assert REGRA_CANAL in texto and "Uma regra velha." not in texto
    assert texto.lower().count(skill_do_canal.SECAO_DA_CONVERSA.lower()) == 1


def test_regra_da_conversa_nao_zera_a_revisao_de_30_dias(tmp_path):
    """Decisão Q36: a skill vai para revisão com mais de 30 dias sem vídeo validado. Uma regra da Conversa não é
    validação."""
    canal = tmp_path / "Canal"
    skill_do_canal.instalar(canal, "Roma", "## Gancho\n\n- Primeira.", "teste")
    historico = skill_do_canal.historico(canal)
    historico[-1]["data"] = (datetime.now() - timedelta(days=40)).isoformat(timespec="minutes")
    (canal / "skill" / "historico.json").write_text(json.dumps(historico), encoding="utf-8")

    skill_do_canal.acrescentar_regra(canal, "Roma", REGRA_CANAL, "x", "Conversa")

    precisa, dias = skill_do_canal.revisar(canal, [])
    assert precisa and dias >= 40


def test_as_etapas_do_canal_tambem_recebem_as_regras_da_fabrica(tmp_path):
    from tests.servidor.test_etapas_do_canal import canal_estudando
    skills = tmp_path / "skills"
    (skills / "fabrica-videos-dark").mkdir(parents=True)
    regras_da_fabrica.acrescentar(skills, REGRA_FABRICA, "Conversa")
    claude = ClaudeFalso(cenarios=["micropublico"])
    app, *_ = montar(tmp_path, claude=claude, pasta_skills=skills)
    with cliente(app) as c:
        canal_estudando(c, tmp_path)
        c.post("/api/fila/retomar")
        from tests.servidor.test_conversa import esperar_chamadas
        esperar_chamadas(claude, 1)

    assert claude.chamadas and REGRA_FABRICA in claude.chamadas[0].texto


def test_proposta_estragada_no_arquivo_nao_derruba_a_conversa(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        (Path(canal["pasta"]) / "conversa.json").write_text(json.dumps({"mensagens": [
            {"quem": "claude", "texto": "Oi.", "proposta": {"onde": "lua"}}]}), encoding="utf-8")
        r = c.get(f"/api/canais/{canal['id']}/conversa")

    assert r.status_code == 200, r.text
    assert r.json()["mensagens"][0]["texto"] == "Oi." and r.json()["mensagens"][0]["proposta"] is None


def test_marcar_a_proposta_sem_a_pasta_nao_derruba_quem_chamou(tmp_path):
    assert mensagens.marcar_proposta(tmp_path / "sumiu", "abc", "aprovada") is False
