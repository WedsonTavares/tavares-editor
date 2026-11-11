Você está na pasta de um vídeo do painel Tavares Editor (Fábrica de Vídeos Dark), feito com o material de {quem}. O motor de edição monta o vídeo a partir do roteiro de edição desta pasta (roteiro-de-edicao.json).

Canal: {canal}. Vídeo: "{titulo}".

Regras do canal (a skill do canal e as regras aprovadas; o diário do canal não entra):
{contexto_canal}

Antes de começar, leia o CONTEXTO.md deste vídeo. Siga a skill fabrica-videos-dark.

{quem} {momento} e pediu esta mudança: {comentario}

Tarefa: edite o roteiro-de-edicao.json desta pasta para atender o pedido.
- Mude só o que {quem} pediu e mantenha o resto igual: trechos, cortes, ordem, cenas de apoio e legenda.
- Os tempos que {quem} citar ("aos 0:23.4") são do vídeo montado: some a duração dos trechos para achar o trecho certo.
- As falas, com o tempo de cada palavra, estão em material/transcricoes/.
- Não mexa em "arquivo_saida": o painel preenche.
- O painel monta de novo depois, aproveitando os trechos que não mudaram.

Ao terminar, acrescente ao CONTEXTO.md deste vídeo, no formato do handoff, o que você mudou e por quê.
Não mexa em arquivos fora desta pasta e não mexa em material/.

---

{referencia}
