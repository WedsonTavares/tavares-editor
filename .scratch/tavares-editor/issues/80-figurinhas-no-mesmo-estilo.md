# 80: as figurinhas no mesmo estilo, e o objeto citado como figurinha

**O que construir:** pedido do Wedson em 13/11, sobre o vídeo 04 do Lupa no Mapa: "no vídeo ele fala de ouro, império; poderia ajustar esses detalhes para ele buscar imagens mais reais ou emojis disso. Ele usa vários bonequinhos e coisinhas legais, e não quero que mude; quero apenas que, sempre que for usar, ache um legal pra não ficar fora de faixa como o restante". E depois: "pode fazer o que recomendou".

**O que se viu no vídeo 04.** A IA usou figurinhas 3D (as bandeiras com olhinhos, o bolo) ao lado de ícones chapados do game-icons, de uma cor só:
- a ampulheta (S15);
- a pilha de moedas e a coroa (S16, riscadas: viraram quadradinhos brancos com um X, sem dar para reconhecer ouro nem coroa);
- o sol e a mosca (S17);
- as espadas (S19).

**Status:** done (13/11)

- [x] **Pedido do Atlas e PROJETO.md.** Todo objeto que a fala cita (o ouro, a coroa do império, o sol, a ampulheta, as espadas, o mosquito) vira figurinha com `gerar`, no mesmo estilo dos bonequinhos. Para dizer que falta algo, ela leva `riscar`. O ícone só marca o mapa (o X do obstáculo, o alfinete, a seta).
- [x] **Mesmo acabamento.** O painel acrescenta a todo pedido ao ComfyUI o mesmo estilo (`ESTILO_DAS_FIGURINHAS`: 3D, cores vivas, luz suave, fundo branco) e tira o fundo que a IA já tivesse escrito, para não repetir (`pedido_do_desenho`). As figurinhas já desenhadas não mudam, porque o registro é pela chave do pedido.
- [x] **O X na figurinha.** A figurinha aceita `riscar`, como o ícone: o X vermelho entra na palavra, por cima dela.
- [x] **O limite.** Passa a contar os desenhos diferentes (o mesmo `gerar` repetido conta uma vez) e sobe de 6 para 12. O vídeo 04 já tinha 5 bonequinhos e ganharia uns 6.
- [x] **O que não muda:** os bonequinhos, as fotos de lugares reais, as etiquetas, os países pintados e o Roma em Mapas (que não usa figurinha).

Cada desenho a mais leva alguns segundos no ComfyUI local (grátis): uns 6 a mais num vídeo como o 04, coisa de 1 a 2 minutos no quadro-chave.

Testes: `tests/servidor/test_figurinhas_no_mesmo_estilo.py` e `tests/motores/test_motor_figurinhas.py` (a figurinha riscada).
