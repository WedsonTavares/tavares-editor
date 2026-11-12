"""Tarefa 54: as regras que a IA lê não se contradizem. Pedido do Wedson em 10/11: "faça uma análise geral na fábrica para
ver se as informações não estão conflitando; conforme eu vou adicionando novas coisas, não quero que entre em conflito para
a IA errar".

Duas proteções, que falham aqui antes de a IA errar lá:
- frases de regra antiga que não podem voltar à skill da Fábrica nem aos pedidos (cada uma diz a regra que vale e de onde);
- o que o motor do mapa sabe desenhar, o que a validação do painel aceita e o que a referência (PROJETO.md) ensina à IA
  andam juntos: um elemento, uma luz ou um ambiente novo que entra num lugar e falta no outro quebra este teste.
"""
import importlib.util
import re
import typing
from pathlib import Path

import pytest

from servidor import projeto_mapa

RAIZ = Path(__file__).resolve().parents[2]
SKILL = RAIZ / "skills" / "fabrica-videos-dark" / "SKILL.md"
PEDIDOS = RAIZ / "servidor" / "pedidos"
PROJETO = RAIZ / "motores" / "mapa" / "PROJETO.md"

# (frase antiga, a regra que vale agora)
NA_SKILL = [
    ("250 a 320 palavras", "o Short vai até 1 minuto, 150 palavras (tarefa 46), ou 1 minuto e meio pelo canal (tarefa 58)"),
    ("sem numpy", "o globo do motor usa o numpy (tarefa 38); os tipos estão no PROJETO.md"),
    ("Antes do pacote, o painel pesquisa", "a pesquisa de palavras-chave vem antes do roteiro (tarefa 51)"),
    ("há até 3 semanas", "a pesquisa de nichos olha os últimos 12 a 15 dias (tarefa 42)"),
    ("3 ou mais vídeos com 100 mil", "o canal é quente ou aquecido pelas views por dia (tarefa 42)"),
    ("contando a pergunta e o pedido de like do fim", "o Short termina no fecho, sem pergunta nem pedido falado (12/11)"),
    ("a pergunta aparece escrita numa faixa curta na última cena", "no Short, a pergunta vai no comentário fixado (12/11)"),
    ("todo vídeo termina com uma pergunta para quem assiste responder", "só o vídeo longo pergunta no fim; o Short, no "
     "comentário fixado (12/11)"),
    ("sem fala e sem som", "o botão do meio não fala, mas tem o som dele (12/11)"),
    ("sem repetir o molde dos títulos recentes", "o título é pergunta; para variar, muda o começo da pergunta (12/11)"),
    ("O pacote lapida o título", "o pacote usa o título como está, porque ele é a primeira fala (12/11)"),
    ("O comentário fixado repete a pergunta do fim", "o comentário fixado vem da Embalagem do roteiro (12/11)"),
    ("No Short, é ali que o vídeo acaba", "o Short termina em laço: depois do fecho, a ponte que a primeira fala completa (12/11)"),
    ("O vídeo termina no fecho da história, seco", "o Short termina no fecho e na ponte do laço (12/11)"),
]
NOS_PEDIDOS = [
    ("molde do canal modelo", "o título segue a embalagem, sem repetir o molde (tarefa 51)"),
    ("duas hashtags", "a descrição termina com três hashtags do assunto (tarefa 51)"),
    ("tratamento\": \"antigo\" (o padrão", "a foto sai em cor por padrão (tarefa 52)"),
    ("contando a pergunta e o pedido de like do fim", "o Short termina no fecho, sem pergunta nem pedido falado (12/11)"),
    ("contando o pedido de like e inscrição e a pergunta do fim", "o Short termina no fecho (12/11)"),
    ("a mesma que a narração faz", "no Short a pergunta não é falada: vem da Embalagem do roteiro (12/11)"),
    ("na cena da frase final do like", "o Short termina no fecho, sem botão no fim (12/11)"),
    ("e no fim, na cena da frase falada do like", "o Short termina no fecho, sem botão no fim (12/11)"),
    ("pode lapidar a forma, sem tirar a palavra-chave", "o título é a primeira fala, como está (12/11)"),
    ("Não repita a abertura nem o molde dos títulos recentes", "o título é pergunta; para variar, muda o começo dela (12/11)"),
    ("No meio, em silêncio: um \"curtir\" com \"som\": false", "no Short, o botão do meio tem o som dele (12/11)"),
    ("em silêncio (`\"som\": false`), na cena logo depois", "no Short, o botão do meio tem o som dele (12/11)"),
    ("O Short termina no fecho, seco", "o Short termina no fecho e na ponte do laço (12/11)"),
    ("Fechamento: a última cena termina limpa", "no Short, a última cena volta à câmera e ao título da S01 (o laço, 12/11)"),
]


@pytest.mark.parametrize("frase, vale", NA_SKILL)
def test_a_skill_da_fabrica_nao_traz_regra_antiga(frase, vale):
    assert frase not in SKILL.read_text(encoding="utf-8"), f"a skill da Fábrica ainda diz \"{frase}\"; vale: {vale}"


@pytest.mark.parametrize("frase, vale", NOS_PEDIDOS)
def test_os_pedidos_nao_trazem_regra_antiga(frase, vale):
    for pedido in sorted(PEDIDOS.glob("*.md")) + [PROJETO]:
        assert frase not in pedido.read_text(encoding="utf-8"), f"{pedido.name} ainda diz \"{frase}\"; vale: {vale}"


def test_o_like_falado_so_no_fim():
    """O pedido falado de like no meio fazia as pessoas saírem (tarefa 46): onde se fala do like no meio do vídeo, é o botão
    sem fala (no Short, desde 12/11, com o som do botão; no documentário, ainda mudo)."""
    for arquivo in [SKILL, PROJETO, *PEDIDOS.glob("*.md")]:
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            if re.search(r"primeiro momento de valor", linha):
                assert re.search(r"sil[eê]ncio|sem (fala|som)|\"som\": false", linha), f"{arquivo.name}: {linha[:160]}"


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_regras", RAIZ / "motores" / "mapa" / "mapa_shorts.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_o_motor_a_validacao_e_a_referencia_conhecem_os_mesmos_elementos(motor):
    aceitos = set(typing.get_args(projeto_mapa.TIPOS))
    referencia = PROJETO.read_text(encoding="utf-8")

    assert set(motor.TIPOS) == aceitos  # o que o motor desenha é o que o painel aceita
    sem_doc = sorted(t for t in aceitos if f"### {t}\n" not in referencia)
    assert not sem_doc, f"elementos sem seção na referência da IA (PROJETO.md): {sem_doc}"


def test_luzes_ambientes_e_visuais_iguais_no_motor_e_no_painel(motor):
    referencia = PROJETO.read_text(encoding="utf-8")

    assert set(motor.LUZES) | {"dia"} == set(projeto_mapa.LUZES)
    assert set(motor.AMBIENTES) == set(projeto_mapa.AMBIENTES)
    for nome in [*projeto_mapa.LUZES, *projeto_mapa.AMBIENTES, *projeto_mapa.TRATAMENTOS, *projeto_mapa.TEMAS]:
        assert f"`{nome}`" in referencia, f"\"{nome}\" não está explicado na referência da IA (PROJETO.md)"


def test_formas_e_materiais_do_esquema_iguais_no_motor_e_no_painel(motor):
    """Tarefa 56: o esquema que a referência ensina é o que o motor desenha e o que o painel aceita."""
    referencia = PROJETO.read_text(encoding="utf-8")

    assert set(motor.FORMAS) == set(projeto_mapa.FORMAS)
    assert set(motor.MATERIAIS) == set(projeto_mapa.MATERIAIS)
    for nome in [*projeto_mapa.FORMAS, *projeto_mapa.MATERIAIS]:
        assert f"`{nome}`" in referencia, f"\"{nome}\" não está explicado na referência da IA (PROJETO.md)"


def test_a_skill_do_canal_cede_as_regras_novas_da_fabrica(tmp_path):
    """A skill do canal nasce do estudo do canal modelo e pode ficar velha (a do Roma em Mapas, de 09/11, ainda pedia o like
    falado no meio e 250 a 320 palavras); o pedido diz que, se divergir, vale a Fábrica."""
    from types import SimpleNamespace

    from servidor import skill_do_canal
    from servidor.etapas import Etapas
    canal = tmp_path / "canal"
    canal.mkdir()
    skill_do_canal.instalar(canal, "Roma em Mapas", "## Roteiro\n\n- O like entra no meio.\n", "teste")
    etapas = Etapas.__new__(Etapas)
    etapas.ctx = SimpleNamespace(cfg=SimpleNamespace(pasta_skills=tmp_path / "skills"))

    texto = " ".join(etapas._contexto_do_canal({"canal_pasta": str(canal)}).split())

    assert "O like entra no meio." in texto
    assert "vale a skill fabrica-videos-dark e o pedido" in texto
