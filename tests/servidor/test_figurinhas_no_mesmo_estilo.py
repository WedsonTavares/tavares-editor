"""13/11, pedido do Wedson no vídeo 04 do Lupa: "no vídeo ele fala de ouro, império [...] ele usa vários bonequinhos e
coisinhas legais e não quero que mude, quero apenas que sempre que for usar, ache um legal pra não ficar fora de faixa
como o restante". O ouro e a coroa saíram como silhuetas chapadas (ícones) riscadas, que viraram quadradinhos brancos com
um X; o bolo e as bandeiras, como bonequinhos 3D. Agora:
- todo desenho do vídeo sai com o mesmo acabamento: o painel acrescenta o estilo a todo pedido ao ComfyUI;
- o pedido do Atlas diz que o objeto citado na fala vira figurinha (com "riscar" para o que falta), e o ícone fica para
  marcar o mapa;
- o limite conta os desenhos diferentes, até 12 (eram 6 elementos: o vídeo 04 já tinha 5 bonequinhos)."""
from servidor import figurinhas
from servidor.etapas import Etapas
from tests.servidor.apoio import ComfyUIFalso
from tests.servidor.test_figurinhas_preparo import projeto_com


def test_todo_desenho_sai_com_o_mesmo_acabamento(tmp_path):
    comfy = ComfyUIFalso()

    figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": "a pile of gold coins"},
                                              {"tipo": "figurinha", "gerar": "a golden crown, 3D render, plain white background"}),
                        comfy)

    pedidos = [c[1] for c in comfy.chamadas if c[0] == "gerar"]
    assert len(pedidos) == 2 and all(figurinhas.ESTILO_DAS_FIGURINHAS in p for p in pedidos)
    assert all(p.lower().count("plain white background") == 1 for p in pedidos)  # sem repetir o que a IA já pediu


def test_o_mesmo_desenho_repetido_conta_uma_vez_so(tmp_path):
    iguais = [{"tipo": "figurinha", "gerar": "a cartoon flag of France with googly eyes"}
              for _ in range(figurinhas.GERADAS_NO_MAXIMO + 3)]

    problemas = figurinhas.preparar(tmp_path, projeto_com(*iguais), ComfyUIFalso())

    assert not [p for p in problemas if "no máximo" in p]
    assert figurinhas.GERADAS_NO_MAXIMO >= 12


def test_o_pedido_do_atlas_pede_o_objeto_como_figurinha_e_o_icone_para_o_mapa():
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})

    assert "Todo objeto que a fala cita" in atlas and "\"riscar\"" in atlas
    assert "o ícone só marca o mapa" in atlas
