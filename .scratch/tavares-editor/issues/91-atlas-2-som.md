# 91: o Atlas 2.0, passo 5: a voz no primeiro quadro e o som mais calmo

**O que construir:** o som do Short de referência, comparado com os nossos vídeos na vistoria:

| | Short de referência | Nossos vídeos |
|---|---|---|
| Começo da voz | no quadro zero | depois de 0,3 s |
| Música nas pausas | uns 6 dB abaixo da voz | 2,9 dB abaixo |
| Efeitos | poucos | uns 85 em 77 s |

Muda só no Atlas 2.0.

**Status:** done (13/11)

- [x] **A voz começa no primeiro quadro.** O painel grava `respiro_inicial` 0 no projeto do 2.0, e a conferência da duração usa o mesmo número.
- [x] **A música fica 3 dB mais baixa** (`alvo_da_musica`). O abaixar sob a voz continua o mesmo. Depois, a pedido do Wedson ("o som tá bem baixinho"), a tarefa 93 subiu a voz e a música do 2.0.
- [x] **O clique só toca a 1,2 s do som anterior.** O ding, o boom, o whoosh e o riser continuam.

Medido nas cópias dos vídeos do Lupa (efeitos):

| Vídeo | Atlas | Atlas 2.0 |
|---|---|---|
| El Niño | 82 | 50 |
| França | 87 | 57 |
| Karl Bushby | 77 | 49 |
| Darién | 58 | 39 |

Testes: `tests/motores/test_motor_atlas2_som.py`.
