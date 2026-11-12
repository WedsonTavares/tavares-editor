"""12/11, pedido do Wedson: o Short termina em laço, recomeçando sem a pessoa perceber. O laço é do painel, não da IA: o
quadro-chave do Short marca "laco": true no projeto (o motor encurta o fim, funde o último quadro no primeiro e emenda a
música), e o ajuste mantém o que o vídeo já tinha. Os vídeos feitos antes ficam sem laço, como eram."""
import json

from servidor.projeto_mapa import validar_e_completar
from tests.servidor.apoio import PROJETO_MAPA

VOZ = {"perfil": "7de80535", "nome": "IA"}


def test_o_painel_marca_o_laco_e_a_ia_nao_decide(tmp_path):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({**PROJETO_MAPA, "laco": "talvez"}), encoding="utf-8")

    com = validar_e_completar(arquivo, VOZ, "v.mp4", laco=True)
    arquivo.write_text(json.dumps({**PROJETO_MAPA, "laco": "talvez"}), encoding="utf-8")
    sem_dizer = validar_e_completar(arquivo, VOZ, "v.mp4")
    arquivo.write_text(json.dumps(PROJETO_MAPA), encoding="utf-8")
    longo = validar_e_completar(arquivo, VOZ, "v.mp4", laco=False)

    assert com["laco"] is True and json.loads(arquivo.read_text(encoding="utf-8"))["laco"] is False
    assert "laco" not in sem_dizer  # o que a IA escreveu fora do lugar não vale
    assert longo["laco"] is False
