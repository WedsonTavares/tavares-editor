# 92: o Atlas 2.0, passo 6: 60 quadros por segundo

**O que construir:** o Short de referência é 60 qps. O que se move (o globo girando, a câmera descendo, o selo entrando) fica mais liso, sem os pulinhos do giro. Muda só no Atlas 2.0.

> Pergunta do Wedson em 13/11: "Vai gerar mais custo? Vai ficar mais rápido? Vai ficar mais fluido?"

Resposta:
- **Custo:** nenhum em dinheiro, porque os tokens e a voz não mudam.
- **Duração:** o vídeo não fica mais rápido.
- **Fluidez:** fica mais fluido no movimento.
- **Tempo de montagem:** o dobro de quadros. Hoje uma montagem leva uns 3 a 4 min (Darién e França). O El Niño no 2.0 a 60 qps levou 20,8 min antes do globo rápido e 4,8 min depois.

**Status:** done (13/11)

- [x] **O painel grava `"fps": 60` no projeto do Atlas 2.0.** O motor já desenhava pelo tempo, e não pelo número do quadro, então os movimentos não mudam de velocidade.
- [x] **A conferência do vídeo final espera os quadros do projeto.** Antes, ela reprovava o que não fosse 30. Agora ela recebe 30 nos visuais de sempre e 60 no 2.0.
- [x] **O laço a 60 qps continua fechando no primeiro quadro.**
- [x] **O seletor do canal diz que a montagem do 2.0 leva mais tempo.**
- [x] **O globo mais rápido.** No primeiro teste de ponta a ponta (o El Niño inteiro, numa cópia), o quadro do 2.0 levava 0,94 s, contra 0,09 s no Atlas.
  - Com a câmera parada (as pausas), o globo do quadro anterior vale de novo: 0,11 s por quadro.
  - Com o OpenCV, a amostragem do satélite é feita na grade inteira pelo `cv2.remap`: 0,33 s com a câmera andando. A diferença do desenho antigo é de 0,1 a 0,3 nível de cinza.
  - Sem o OpenCV, o numpy faz a mesma conta.
  - A montagem do El Niño caiu de 20,8 min para 4,8 min (18,8 quadros por segundo). O vídeo passou na conferência do painel:
    - 60 qps;
    - −14,6 LUFS;
    - pico de −1,8 dBTP;
    - sincronia de 0,06 s;
    - NVENC.

Testes:
- `tests/motores/test_motor_atlas2_som.py`;
- `tests/servidor/test_atlas2_no_painel.py`;
- `tests/servidor/test_conferencia_video.py`;
- `tests/servidor/test_ajustes_e_video_final.py`.
