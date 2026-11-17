# 121: o roteiro numerado e a narração antes do quadro-chave (o Lupa no Mapa)

**O que construir:** no vídeo novo do Atlas novo (hoje só o Lupa no Mapa), o roteiro já sai dividido em S01, S02, S03..., cada linha uma frase como a voz vai ler; a narração vem logo depois do roteiro, frase por frase; e o quadro-chave vem depois da narração, com as cenas iguais às do roteiro e o tempo real de cada frase.

Pedido do Wedson (17/11): "quando criar o roteiro, já crie com o número ali de S1, S2, S3 [...] cada frase organizada para quando gerar o quadro já calcular o tempo que vai dar aquilo ali [...] depois é só narrar com a S1, S2, S3 uma por uma, frase por frase [...] mas tem que calcular certinho para não ficar com tempo sobrando ou faltando"; e "talvez colocar a narração antes da criação de quadros? assim já sabe exatamente quanto tempo deu?". Na escolha: "Só o Lupa no Mapa".

**Status:** feito; falta o primeiro vídeo de verdade (o 11 do Lupa no Mapa, que passa para a ordem nova quando o painel abre)

## Por quê

No vídeo 16 (a Groenlândia), o quadro-chave planejou cada cena com o tempo chutado (165 palavras por minuto), e a voz de verdade deu outro: a S05 planejada com 3,06 s durou 3,73; a S15, 3,92 contra 3,09; a S19, 7,79 contra 8,36. No total quase empata (99,7 s contra 97,7), mas dentro das cenas as animações ficam com tempo sobrando ou faltando. E o quadro-chave ainda dividia o roteiro do jeito dele.

## O que não muda (a trava)

- O Roma em Mapas (Atlas antigo), o vídeo longo, o documentário e o vídeo do meu material ficam como estão.
- Os vídeos que já passaram do roteiro ficam na ordem de antes (o 16 do Lupa no Mapa). Pedido do Wedson em 17/11 ("quero que já atualize, para que esse vídeo já chegue com essa atualização"): o vídeo do Atlas novo parado no roteiro (o quadro-chave e a narração nunca rodaram, sem projeto.json), como o 11, passa para a ordem nova quando o painel abre.
- As versões de gancho e os cortes verticais seguem como sempre.

## Como funciona

1. **O roteiro (6) numerado.** Em "## Roteiro", uma linha por frase, como a voz vai ler: "S01: O que faz a Groenlândia parecer maior que o Brasil no mapa?". A data que abre a virada fica numa linha só dela, terminando em vírgula; a resposta curta, numa linha só dela; o "Mas" começa linha. Os nomes que a voz lê errado vão numa seção "## Pronúncia" ("Mercator: Mercátor"). O painel confere a numeração (S01, S02... em ordem, uma frase por linha) e mede o tempo de cada S e o total contra a duração do canal.
2. **A narração (7) logo depois.** O painel monta o projeto da narração com as frases do roteiro (o id, a fala e a voz do canal) e narra S por S, com a conferência e o "Refazer esta parte" de sempre.
3. **O quadro-chave (8) com o tempo real.** As cenas já existem: o Claude põe a legenda e os desenhos em cada uma, sem dividir, juntar nem mudar a fala (o painel recusa). O pedido leva o tempo real de cada frase, e a revisão do desenho já roda com a voz de verdade.
4. **A montagem (9)** com a narração pronta. Refazer uma parte da narração depois do quadro-chave aprovado não manda refazer o quadro-chave: só a montagem roda de novo.

## Tarefas

- [x] **121a.** O roteiro numerado: o pedido, a leitura das linhas S, a conferência da numeração e o tempo por S.
- [x] **121b.** A ordem nova no vídeo novo do Atlas novo: a narração 7 e o quadro-chave 8.
- [x] **121c.** A narração antes: o projeto da narração montado do roteiro (as frases, a voz e a pronúncia).
- [x] **121d.** O quadro-chave depois: o projeto fica (só é copiado para versoes/), as cenas iguais às do roteiro e o tempo real de cada frase no pedido.
- [x] **121e.** Refazer uma parte da narração depois do quadro-chave: só a montagem roda de novo.
- [ ] **121f.** A suíte, o commit e o push.

## Comments

**17/11, o desenho para retomar (nada de código ainda; o Wedson foi dormir e pediu para não rodar testes).**

- **Onde vale:** `em_modo_historia(video)` no vídeo novo do jeito "pauta" (estilo mapa, visual atlas2, vertical, sem relação). A decisão fica nas linhas da etapa: `criar_do_video(con, id, jeito, narra_antes=...)` cria a narração com o número 7 e o quadro-chave com o 8 (`dataclasses.replace` nas Definicao de ETAPAS_DO_VIDEO). Só a rota `POST /canais/{id}/videos` passa `narra_antes` (calculado do canal e do `novo.visual`/`novo.formato`, antes dos UPDATE de tema_proprio). Os derivados, os takes, a migração e a versão em inglês ficam como estão. `_video()` ganha a coluna `narra_antes` (a subconsulta compara o número da narração com o do quadro-chave).
- **O roteiro numerado:** novo bloco no pedido (só com `narra_antes`), depois do `ritmo_do_visual`: em "## Roteiro", "S01: frase", uma por linha, a data da virada sozinha terminando em vírgula, a resposta curta sozinha, o "Mas" começando linha; "## Pronúncia" com "Nome: como a voz lê". Módulo novo `servidor/narracao_antes.py`: `falas_numeradas(texto)` (as linhas "Snn:"; sem elas, o painel numera sozinho pelas regras de `tempo_de_fala.trechos`, sem rodada extra do Claude, para o ClaudeFalso "escreve" continuar valendo), `pronuncia_do_roteiro`, `projeto_da_narracao(...)`, `problemas_das_cenas(projeto, falas)` e `tempos_para_o_pedido(pasta, falas)`. `tempo_de_fala` e `repeticao.falas_do_roteiro` tiram o prefixo "Snn:" e tratam cada linha S como um trecho (os roteiros sem S ficam como estão).
- **A narração antes:** `confirmar_voz` e `_executar_narracao`, com `narra_antes`, montam o projeto.json da narração do roteiro (id, texto = fala, fala, a voz do canal, a pronúncia, titulo, arquivo_saida, tema, historia) quando ele não existe ou as cenas não batem com o roteiro (o anterior vai para versoes/; os áudios das falas iguais ficam, pelo `audio_velho`). A mensagem "Refaça o quadro-chave" não aparece nesse caso.
- **O quadro-chave depois:** com `narra_antes`, `_guardar_versao` copia o projeto.json para versoes/ em vez de mover (o Claude parte das cenas prontas). O pedido ganha, no fim, a regra (16): as cenas já existem e estão narradas; mantenha o id e a fala de cada uma (o `texto`, a legenda, pode ter os números em algarismos); não divida nem junte; e a tabela com o tempo real de cada S (o começo e o fim da fala pela transcrição em audio/Sxx.json). `_completar_o_projeto` recusa (ProjetoInvalido, que volta ao Claude na mesma sessão) a cena que não bate com o roteiro.
- **Refazer uma parte depois do quadro-chave:** com `narra_antes`, `_parte_que_pode_refazer` tira o quadro-chave das "seguintes" (só a montagem em diante fica desatualizada), e `_liberar_proxima`, ao aprovar a narração com o quadro-chave já concluído, libera a montagem (o número + 2).
- **Testes que mudam:** `test_modo_historia.py::test_o_quadro_chave_do_canal_com_o_modo_leva_a_historia_ao_projeto` (o vídeo novo do Atlas novo agora tem a narração no 7 e o quadro-chave no 8). Os testes novos vão em `tests/servidor/test_narracao_antes.py`: a ordem do vídeo novo (e a de sempre no Atlas antigo e no vídeo de antes), as linhas S lidas e as numeradas pelo painel, o projeto da narração, a narração rodando antes do quadro-chave, o quadro-chave que recusa a cena mudada, o pedido com os tempos e o refazer parte que não toca o quadro-chave.

**17/11, feito.** Além do desenho acima: a narração do vídeo da ordem nova para para você ouvir antes do quadro-chave, com o tempo real e as pausas contra a duração do canal (só da primeira vez; a parte refeita depois do quadro-chave aprovado segue para a montagem). Se o Claude reescrever o projeto sem a voz, o painel repõe a voz que narrou. A divisão do painel para o roteiro sem número (`trechos_da_voz`) só separa a data que abre a frase ("Em", "No", "Desde"...) e não corta frase entre aspas: no roteiro do vídeo 11, a divisão antiga do quadro-chave partia "trezentos e sessenta mil militares," e "cinquenta anos e eram alemães," como datas e cortava o "Fogo!" do Eriksen.

**17/11, mais duas coisas.** (1) A pronúncia é a do roteiro: o pedido do quadro-chave e o da revisão do desenho mandam pôr no "pronuncia" o nome que a voz lê errado, e isso, depois da narração, faria a montagem narrar de novo essas frases (pergunta do Wedson: "sem chance de fazer duas vezes?"). Na ordem nova, o painel põe de volta a pronúncia do roteiro antes de conferir o projeto. (2) Na tela, a aba Narração do vídeo narrado antes vem logo depois do Roteiro (pedido do Wedson: "assim fica organizado na UI"); a API do vídeo diz `narra_antes`.
