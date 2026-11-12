"""Os vídeos que nascem de outro (tarefa 24, decisão Q41 e respostas do Wedson em 08/11).

- Corte vertical filho: de um Longo do meu material, no mesmo canal, numerado em seguida, com o mesmo material do pai
  (um apontador, sem copiar) e a decupagem que veio do pai. Nasce quando você aprova a decupagem do pai.
- Versão de gancho irmã: do vídeo final aprovado (nos dois jeitos de criar), 3 irmãs no mesmo canal. Cada uma começa
  com tudo pronto do original e com a etapa 10 pedindo ao Claude só um gancho novo, com um ângulo diferente: só o
  começo é narrado e montado de novo, e cada versão passa pela sua aprovação.

No banco, o vídeo derivado guarda o pai (`pai_id`), a relação (`relacao`: "vertical" ou "gancho") e a variante
(`variante`: o id do corte, "V01", ou a letra do gancho, "A").
"""
import json
import shutil
import threading
from pathlib import Path

from servidor import contexto, material, mensagens, metricas, pacote, perguntas, roteiro_de_edicao, skill_do_canal

# um ângulo por versão: as três atacam o começo de jeitos diferentes, para o placar dizer qual prende mais
GANCHOS = (("A", "comece pela pergunta mais forte do vídeo, a que o título promete responder"),
           ("B", "comece pelo número ou pelo fato que mais surpreende no vídeo"),
           ("C", "comece pelo meio da ação, na cena mais tensa, e só depois volte para explicar"))
# o que a versão irmã não leva do original: a publicação, as conversas, o vídeo pronto e o que o mapa refaz de qualquer
# jeito (`_render`). Os trechos e as cenas já montados (`_montagem`) vão: a irmã refaz só o começo.
NAO_COPIAR = {"versoes", "_render", "_teste", "CONTEXTO.md", "video.json", "conversa.json", perguntas.PASTA, "logs",
              "conferencia-video.json", pacote.ARQUIVO, metricas.PUBLICACAO, metricas.LEITURAS, skill_do_canal.PROPOSTA,
              "descricao_final.txt", "legendas.srt", "timeline_premiere.xml", "timeline_premiere_rapido.xml",
              material.PASTA, material.COMPARTILHADO}
PACOTE_DO_ORIGINAL = "pacote-do-original.json"  # a irmã publica com o mesmo título: o placar compara só o gancho
_CRIANDO: set[int] = set()  # dois cliques ao mesmo tempo não criam seis irmãs
_TRAVA = threading.Lock()


def cortes_verticais_de(con, video_id: int) -> list[dict]:
    """Os cortes verticais que já saíram deste vídeo (número e variante)."""
    return [dict(r) for r in con.execute("SELECT id, numero, variante, pasta FROM video WHERE pai_id = ? AND relacao = 'vertical'"
                                         " ORDER BY numero", (video_id,))]


def criar_cortes_verticais(etapas, video: dict, pasta: Path) -> None:
    """Um vídeo filho para cada corte vertical da decupagem aprovada (com a opção marcada, num Longo do meu material).
    O filho tem as etapas 6M e 7M feitas e o quadro-chave na fila, em 1080x1920. Aprovar de novo não cria outro filho
    para o mesmo corte; se o corte mudou na decupagem refeita, o filho fica como estava e os dois CONTEXTO.md avisam."""
    if video.get("jeito") != "material" or not material.aceita_cortes_verticais(video["formato"]):
        return
    try:
        roteiro = roteiro_de_edicao.validar(pasta)
    except roteiro_de_edicao.RoteiroInvalido:
        return  # a decupagem foi conferida antes de chegar à aprovação; quebrada depois, não cria nada
    if not roteiro.verticais or not material.opcoes(pasta)["cortes_verticais"]:
        return
    from servidor.estudio import novo_video
    with etapas.ctx.banco.conexao() as con:
        feitos = {f["variante"]: f for f in cortes_verticais_de(con, video["id"])}
    for corte in roteiro.verticais:
        if corte.id in feitos:
            _avisar_se_mudou(feitos[corte.id], corte, video, pasta)
            continue
        with etapas.ctx.banco.conexao() as con:  # o banco só grava se a pasta do filho ficar completa
            filho_id, numero, pasta_filho = novo_video(con, video["canal_id"], Path(video["canal_pasta"]), corte.titulo, "material")
            con.execute("UPDATE video SET formato_proprio = 'vertical', pai_id = ?, relacao = 'vertical', variante = ? WHERE id = ?",
                        (video["id"], corte.id, filho_id))
            etapas.criar_do_video(con, filho_id, "material")
            etapas.dar_por_feitas(con, filho_id, 7)  # 6M (o material do pai) e 7M (a decupagem que veio dele)
            quadro = con.execute("SELECT id FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero = 8",
                                 (filho_id,)).fetchone()["id"]
            material.compartilhar(pasta_filho, pasta)
            (pasta_filho / roteiro_de_edicao.ARQUIVO).write_text(
                json.dumps(roteiro_de_edicao.roteiro_do_corte(roteiro, corte), ensure_ascii=False, indent=2), encoding="utf-8")
            contexto.anexar(pasta_filho, f"Corte vertical {corte.id} do vídeo {video['numero']:02d} ({video['titulo']}): os trechos "
                                         f"{', '.join(corte.trechos)}, com o mesmo material. Começa pelo quadro-chave, em 1080x1920.")
        contexto.anexar(pasta, f"O corte vertical {corte.id} virou o vídeo {numero:02d} ({corte.titulo}).")
        etapas.rodar(quadro)


def _avisar_se_mudou(filho: dict, corte, video: dict, pasta: Path) -> None:
    pasta_filho = Path(filho["pasta"])
    try:
        trechos = [t["id"] for t in json.loads((pasta_filho / roteiro_de_edicao.ARQUIVO).read_text(encoding="utf-8"))["trechos"]]
    except (OSError, ValueError, KeyError, TypeError):
        return
    if trechos != list(corte.trechos):
        aviso = (f"A decupagem do vídeo {video['numero']:02d} foi refeita e o corte {corte.id} mudou (agora {', '.join(corte.trechos)}), "
                 f"mas o vídeo {filho['numero']:02d} já existia e continua com {', '.join(trechos)}. Para seguir o corte novo, "
                 f"peça correção na Decupagem do vídeo {filho['numero']:02d}.")
        contexto.anexar(pasta, aviso)
        contexto.anexar(pasta_filho, aviso)


# ------------------------------------------------------------------ as versões de gancho

def versoes_de_gancho(con, video_id: int) -> list[dict]:
    """O original e as versões dele, na ordem (A, B, C). Vale chamar com o original ou com uma das versões."""
    linha = con.execute("SELECT id, pai_id, relacao FROM video WHERE id = ?", (video_id,)).fetchone()
    original = linha["pai_id"] if linha and linha["relacao"] == "gancho" else video_id
    return [dict(r) for r in con.execute(
        "SELECT id, numero, titulo, pasta, variante FROM video WHERE id = ? OR (pai_id = ? AND relacao = 'gancho')"
        " ORDER BY CASE WHEN id = ? THEN 0 ELSE 1 END, variante", (original, original, original))]


def que_usam_o_material(con, video_id: int) -> list[dict]:
    """Os vídeos que leem o material deste (os cortes verticais e as versões de gancho do meu material)."""
    return [dict(r) for r in con.execute(
        "SELECT numero FROM video WHERE pai_id = ? AND (relacao = 'vertical' OR (relacao = 'gancho' AND jeito = 'material'))"
        " ORDER BY numero", (video_id,))]


def por_que_nao_da(etapas, video: dict) -> str | None:
    """O motivo de não poder fazer as versões agora, ou None."""
    if video.get("relacao") == "gancho":
        return "Esta já é uma versão de gancho: as versões saem do vídeo original."
    if video["id"] in _CRIANDO:
        return "As versões de gancho deste vídeo estão sendo criadas."
    final = next((e for e in etapas.do_video(video["id"]) if e["chave"] == "ajustes"), None)
    if not final or final["estado"] != "concluida":
        return "As versões de gancho saem do vídeo final aprovado (etapa 10): aprove o vídeo antes."
    with etapas.ctx.banco.conexao() as con:
        if len(versoes_de_gancho(con, video["id"])) > 1:
            return "As 3 versões de gancho deste vídeo já foram criadas."
    return None


def comecar_versoes_de_gancho(etapas, video: dict) -> str | None:
    """Confere e cria as 3 irmãs em segundo plano (copiar uma pasta grande não prende a tela). Devolve o motivo de não
    poder, ou None se começou."""
    with _TRAVA:
        if (motivo := por_que_nao_da(etapas, video)):
            return motivo
        _CRIANDO.add(video["id"])

    def criar() -> None:
        try:
            criar_versoes_de_gancho(etapas, video)
        finally:
            _CRIANDO.discard(video["id"])
    threading.Thread(target=criar, daemon=True, name=f"ganchos-{video['id']}").start()
    return None


def criar_versoes_de_gancho(etapas, video: dict) -> list[int]:
    """As 3 irmãs, com o mesmo título do original. Cada uma: as etapas até a 9 feitas, a pasta do original copiada
    (fora da transação, para não prender o banco) e a etapa 10 na fila com o pedido de um gancho novo. Se a cópia falhar,
    a etapa 10 da irmã fica com o erro (nada some calado)."""
    from servidor.estudio import novo_video
    pasta = Path(video["pasta"])
    criadas = []
    for letra, angulo in GANCHOS:
        pedido = (f"Versão de gancho {letra} (tarefa 24): reescreva só o gancho, os primeiros segundos do vídeo (uns 3 s no "
                  f"Vertical, uns 15 s no Longo), com este ângulo: {angulo}. Todo o resto fica igual: mude só as cenas (ou os "
                  "trechos) do começo, e não mude o título.")
        with etapas.ctx.banco.conexao() as con:
            irma_id, numero, pasta_irma = novo_video(con, video["canal_id"], Path(video["canal_pasta"]), video["titulo"],
                                                     video["jeito"])
            con.execute("UPDATE video SET formato_proprio = ?, pai_id = ?, relacao = 'gancho', variante = ?, tema_proprio = ?,"
                        " duracao_propria = ? WHERE id = ?",  # 12/11: a irmã fica com o visual e a duração do original
                        (video.get("formato_proprio"), video["id"], letra, video.get("tema_proprio"),
                         video.get("duracao_propria"), irma_id))
            etapas.criar_do_video(con, irma_id, video["jeito"])
            etapas.dar_por_feitas(con, irma_id, 9)  # tudo pronto do original; a 10 refaz só o começo
            ajuste = etapas._etapa_do_video(con, irma_id, "ajustes")
            con.execute("UPDATE etapa SET comentario = ? WHERE id = ?", (pedido, ajuste["id"]))
        criadas.append(irma_id)
        try:
            _copiar_para_a_irma(pasta, pasta_irma, numero, video)
        except OSError as e:
            etapas.falhar(ajuste["id"], f"Não consegui copiar o vídeo de origem para esta versão ({e}). Apague esta versão e "
                                        "crie de novo.")
            continue
        mensagens.acrescentar(pasta_irma, "painel", pedido, tipo="pedido", etapa=ajuste["nome"])
        contexto.anexar(pasta_irma, f"Versão de gancho {letra} do vídeo {video['numero']:02d} ({video['titulo']}): tudo vem dele, "
                                    f"menos o começo, que a etapa 10 refaz com este ângulo: {angulo}.")
        contexto.anexar(pasta, f"A versão de gancho {letra} virou o vídeo {numero:02d}.")
        etapas.rodar(ajuste["id"])
    return criadas


def _copiar_para_a_irma(pasta: Path, pasta_irma: Path, numero: int, video: dict) -> None:
    for item in pasta.iterdir():
        if item.name in NAO_COPIAR or item.suffix.lower() == ".mp4":
            continue
        destino = pasta_irma / item.name
        if item.is_dir():
            shutil.copytree(item, destino, dirs_exist_ok=True)
        elif not destino.exists():
            shutil.copy2(item, destino)
    if (pasta / pacote.ARQUIVO).exists():
        shutil.copy2(pasta / pacote.ARQUIVO, pasta_irma / PACOTE_DO_ORIGINAL)
    if (pasta / material.COMPARTILHADO).exists() or (pasta / material.PASTA).is_dir():  # o meu material: o mesmo, sem copiar
        material.compartilhar(pasta_irma, material.pasta_do_material(pasta).parent)
    projeto = pasta_irma / "projeto.json"
    if projeto.exists():  # o MP4 da irmã leva o número dela, como todo vídeo ("08_Titulo.mp4")
        from servidor.etapas import nome_do_mp4
        dados = json.loads(projeto.read_text(encoding="utf-8"))
        dados["arquivo_saida"] = nome_do_mp4({**video, "numero": numero})
        projeto.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
