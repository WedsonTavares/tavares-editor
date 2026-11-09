# 35: A IA vê o vídeo original

**O que construir:** decisão do Wedson em 09/11: a IA pode acessar o vídeo original de referência. Até aqui (tarefa 28) ela só lia a legenda: a história vinha certa, mas o visual que fez as views ela não conhecia.

**Bloqueado por:** 28 (feita).

**Status:** done no código (09/11); o download real esbarra no "confirme que não é um robô" do YouTube neste PC (ver abaixo)

- [x] Junto da legenda, o painel baixa o vídeo original em resolução baixa (até 480p, sem áudio) pelo yt-dlp e tira um quadro por fala da legenda (ou a cada 2 s), em folhas de contato com o tempo e a frase: `original/folha_01.jpg`...
- [x] O pedido do roteiro e o do quadro-chave mandam olhar as folhas: o roteiro, para o ritmo; o quadro-chave, para o que aparece em cada momento (mapa, corte, números), refeito no estilo do canal e com os elementos do motor, sem copiar imagem.
- [x] O vídeo baixado fica só na pasta do vídeo, como referência; nunca entra na montagem. Erro no download não derruba o roteiro.

**No pcprincipal (09/11):** o download do original do Short 03 (`jzyxB3HCEf0`) parou em "Sign in to confirm you're not a bot": o YouTube pediu login para baixar deste PC. O painel segue com a legenda, como antes, e tenta de novo no quadro-chave de cada vídeo. O caminho legítimo é o yt-dlp usar o login do navegador do Wedson (`--cookies-from-browser`), e isso fica para a decisão dele: lê os cookies do navegador.

**Para depois (decisão do Wedson, 09/11):** se atualizar o yt-dlp e o Deno não resolver o "confirme que não é um robô", o plano é um arquivo de cookies exportado por ele em `dados\youtube-cookies.txt` (fora do Git), passado ao yt-dlp com `--cookies` só nas chamadas do original, de preferência com uma conta secundária. Ainda não foi feito. Também falta separar o que o YouTube barra: a legenda, o download do vídeo ou os dois (o teste anterior não distinguiu).
