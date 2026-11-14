"""Catálogo de estilos (decisão Q16): o que já funciona e o que falta para os outros."""
from typing import Literal

from pydantic import BaseModel

Formato = Literal["vertical", "longo"]

HIGGSFIELD = "Precisa do Higgsfield conectado (conta paga). Liga quando você conectar."


class Estilo(BaseModel):
    id: str
    nome: str
    descricao: str
    formatos: list[Formato]
    disponivel: bool
    motivo: str = ""     # por que ainda não dá para usar


ESTILOS = [
    Estilo(id="mapa", nome="Mapa ilustrado",
           descricao="Mapa antigo ilustrado com território, frotas, setas e legenda amarela, como o Short 01.",
           formatos=["vertical"], disponivel=True),
    Estilo(id="documentario", nome="Documentário com imagens",
           descricao="Imagens do Wikimedia de um tipo só (pintura, gravura ou foto), com movimento e narração.",
           formatos=["longo"], disponivel=True),
    # tarefa 102 (14/11): o perfil da Edilaine, com a qualidade da v3 do vídeo do Hookshot
    Estilo(id="dinamico", nome="Material dinâmico",
           descricao="O seu material (gameplay, voz, apresentadora, sons e emojis), com cortes rápidos, cartões, a marca do "
                     "canal e 60 quadros: o Short em 1080p e o vídeo longo em 4K ou 1440p, pelo bruto.",
           formatos=["vertical", "longo"], disponivel=True),
    Estilo(id="desenho-history-in-bold", nome="Desenho ilustrado",
           descricao="Quadrinho com caricatura e cenário pintado, no estilo History In Bold, gerado na sua placa.",
           formatos=["vertical", "longo"], disponivel=False, motivo="Chega na versão 2, com o ComfyUI (grátis)."),
    Estilo(id="colagem-historica", nome="Edit Labs: colagem histórica",
           descricao="Fotos de época recortadas e caneta vermelha que mede e traça rotas (20 a 32 s).",
           formatos=["vertical"], disponivel=False, motivo=HIGGSFIELD),
    Estilo(id="explicador-vox", nome="Edit Labs: explicador Vox",
           descricao="Explicador curto com voz, colagem de papel e um acento de cor (30 a 60 s).",
           formatos=["vertical"], disponivel=False, motivo=HIGGSFIELD),
    Estilo(id="documentario-de-arquivo", nome="Edit Labs: documentário de arquivo",
           descricao="Documentário em papel com material de arquivo real.",
           formatos=["vertical"], disponivel=False, motivo=HIGGSFIELD),
    Estilo(id="colagem-com-camadas", nome="Edit Labs: colagem com camadas",
           descricao="Explicador do que tem por dentro (anatomia, objetos) em camadas.",
           formatos=["vertical"], disponivel=False, motivo=HIGGSFIELD),
]

POR_ID = {e.id: e for e in ESTILOS}
