"""Os vídeos que nascem de outro (tarefa 24, decisão Q41 e respostas do Wedson em 08/11).

- Corte vertical filho: de um Longo do meu material, no mesmo canal, numerado em seguida, com o mesmo material do pai
  (um apontador, sem copiar) e a decupagem que veio do pai. Nasce quando você aprova a decupagem do pai.

No banco, o vídeo derivado guarda o pai (`pai_id`), a relação (`relacao`: "vertical") e a variante (`variante`: o id
do corte, "V01").
"""
import json
from pathlib import Path

from servidor import contexto, material, roteiro_de_edicao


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
