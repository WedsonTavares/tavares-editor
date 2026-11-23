"""A limpeza do vídeo publicado (tarefa 123).

Pedido do Wedson em 22/11: "quando eu preencher métricas com o link do vídeo postado pode apagar, inclusive o vídeo feito
[...] garantido que foi publicado aí sim pode fazer a limpeza". Nas escolhas: ficam só os textos que a aba Métricas e o
Placar continuam lendo (menos de 1 MB), e o resto vai para a Lixeira (dá para recuperar; o espaço volta quando você
esvazia a Lixeira).

Roda uma vez por vídeo, quando o YouTube confirma o link que você guardou: ao guardar o link (com a chave do YouTube no
perfil) ou na primeira leitura dos números que der certo. O vídeo "com o meu material" fica de fora (a pasta dele guarda as
gravações), e o take do vídeo longo também (os takes vivem dentro do longo)."""
from datetime import datetime
from pathlib import Path

from servidor import contexto, metricas

# o que a aba Métricas, o Placar e a validação da etapa 12 leem depois da publicação
FICAM = frozenset({"video.json", "CONTEXTO.md", "conversa.json", metricas.PUBLICACAO, metricas.LEITURAS, "pacote.json",
                   "roteiro.md", "uso-da-ia.json", "skill-proposta.md", "logs"})


def vale_para(video: dict) -> bool:
    """O vídeo feito pela pauta (mapa ou documentário); o do meu material e o take do longo ficam de fora."""
    return video.get("jeito", "pauta") == "pauta" and video.get("relacao") != "take"


def _tamanho(p: Path) -> int:
    try:
        return p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    except OSError:
        return 0


def depois_de_publicar(pasta: Path, mandar_para_lixeira) -> int | None:
    """Manda para a Lixeira tudo da pasta do vídeo, menos FICAM, e anota em publicacao.json e no CONTEXTO.md. Devolve
    quantos bytes saíram, ou None se não era a hora (sem o link guardado, ou a limpeza já tinha rodado)."""
    publicacao = metricas.ler_publicacao(pasta)
    if not publicacao.get("youtube_id") or publicacao.get("limpo_em"):
        return None
    saem = sorted(p for p in pasta.iterdir() if p.name not in FICAM)
    total = sum(_tamanho(p) for p in saem)
    if saem:
        mandar_para_lixeira(saem)
    metricas.gravar_publicacao(pasta, limpo_em=datetime.now().isoformat(timespec="seconds"),
                               limpo_mb=round(total / 1024 ** 2, 1))
    contexto.anexar(pasta, f"Vídeo publicado ({publicacao.get('link')}): {len(saem)} itens da pasta foram para a Lixeira "
                           f"({total / 1024 ** 2:.0f} MB), entre eles o vídeo final. Ficaram os textos que as métricas leem.")
    return total
