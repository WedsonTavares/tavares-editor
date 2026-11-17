# 120: os vídeos de sucesso do nicho, na pesquisa de nichos

**O que construir:** no cartão de cada nicho da pesquisa de nichos, o botão "Ver os vídeos de sucesso". Ele traz os vídeos de verdade do nicho em duas listas, os que mais deram certo e os que estão quentes agora, e cada vídeo tem "Fazer este vídeo": você dá o título e escolhe o canal, e o vídeo nasce nesse canal com o original anotado como modelo.

Pedido do Wedson (16/11): "tentei escolher vídeos pra criar mas não deu [...] fiz uma busca quente mas não consegui selecionar algo pra criar"; "o certo não seria trazer vídeos"; e, na escolha do caminho: "ao invés de pautas, pegue o nicho do canal e traga vídeos muito bem sucedidos e vídeos que estão quentes, ou seja, sucesso".

**Status:** feito; falta você usar na tela (Atualizar no painel)

## O que estava errado

- O cartão do nicho não tinha botão: o "Escolher este como canal modelo" só existe nos cartões dos canais, mais abaixo.
- Clicar nesse botão abria o formulário no pé da janela, embaixo de 8 nichos e 19 canais: parecia que nada tinha acontecido.

## O que não muda (a trava)

- A pesquisa de nichos continua igual; os vídeos de sucesso são uma consulta à parte, só no clique, guardada na pasta da pesquisa (`videos-de-sucesso/`).
- Os canais não mudam: só o canal que você escolher ganha o vídeo novo, e só quando você clica em "Criar o vídeo".
- Criar um vídeo sem o modelo continua igual: o campo `modelo` é opcional.

## Como funciona

1. **A coleta** (YouTube Data API, a chave do perfil; cerca de 600 unidades da cota grátis de 10 mil por dia):
   - os vídeos dos canais do nicho (os envios de cada canal e os maiores que a pesquisa achou);
   - a busca pelos títulos dos maiores vídeos do nicho (sem as hashtags), duas vezes: os mais vistos do último ano e os mais vistos dos últimos 7 dias;
   - no nicho de Shorts, só Shorts; os títulos fora do nosso alfabeto ficam de fora.
2. **As duas listas:** "os que mais deram certo" (o último ano, pelas views) e "quentes agora" (os últimos 7 dias, pelas views por dia), 15 em cada.
3. **"Fazer este vídeo":** o título vem preenchido com o do original, sem as hashtags, para você trocar; o canal é um dos seus. O vídeo nasce como qualquer vídeo feito pelo título, e o CONTEXTO.md dele anota o modelo (título, link, views, canal): o roteiro conta o mesmo assunto do jeito do canal, sem copiar.

## Tarefas

- [x] **120a.** A coleta e as duas listas (`servidor/videos_de_sucesso.py`) e a rota na pesquisa.
- [x] **120b.** O modelo no vídeo novo (o campo opcional `modelo` ao criar o vídeo).
- [x] **120c.** A tela: o botão no cartão do nicho, as duas listas e o "Fazer este vídeo"; o formulário de escolher o canal modelo aparece no topo.
- [x] **120d.** A suíte (1238 testes), o commit e o push.

## Comments

**16/11, a coleta de verdade** no nicho "E se o Brasil...? Geopolítica hipotética em mapa" (a pesquisa geral de 11/11), com a chave do perfil do Wedson: 608 unidades, sem avisos. As buscas foram "E se o Brasil quisesse?", "E se Brasil e Argentina virassem um só?" e "E se o Brasil conquistasse a America do Sul", só Shorts.

- Os que mais deram certo: o Mapa Verso domina ("E Se o Brasil Invadisse a Noruega?", 16,3 mi; "E Se o Brasil Conquistasse Toda a América do Sul?", 14,7 mi), depois o Universo Logado ("Como Seria Se o Brasil Anexasse Toda a América do Sul", 12 mi). O Hiperfocando entra com 2,7 mi.
- Quentes agora: o Hiperfocando ("E se todos os vizinhos da América do Sul se virassem contra o Brasil?", 508 mil em 4 dias, 114 mil por dia) e o informação 3d ("E se o Brasil quisesse a América do Sul inteira?", 431 mil em 6 dias).
- Os canais do nicho também postam fora do tema ("TORNADO NO PARANÁ", o boato do apagão): eles aparecem nos quentes, e você escolhe o que fazer.
