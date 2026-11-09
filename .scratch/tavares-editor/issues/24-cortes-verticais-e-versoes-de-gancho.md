# 24: Cortes verticais e versões de gancho

**O que construir:** Do mesmo material sai o vídeo longo e também cortes verticais (vídeos filhos). Nos dois jeitos de criar, a opção "3 versões com ganchos diferentes" gera vídeos irmãos que mudam só o começo, para validar mais rápido. Decisão Q41.

**Bloqueado por:** 23, 09.

**Status:** ready-for-agent (a parte A, os cortes verticais, ficou pronta em 08/11; falta a parte B, as versões de gancho e o placar)

- [x] Os cortes verticais marcados na decupagem viram vídeos filhos numerados no canal certo, montados em 1080x1920 com enquadramento pelo rosto.
- [ ] "3 versões de gancho" cria 3 vídeos irmãos que reaproveitam tudo, menos o começo, e entram na fila.
- [ ] O placar da etapa 12 compara as versões irmãs.

## Comments

- 08/11/2026, as decisões do Wedson: os cortes verticais ficam no mesmo canal; as versões de gancho nascem do vídeo pronto, com o Claude reescrevendo só o começo; o botão aparece depois do vídeo final aprovado (em `docs/decisoes.md`).
- 08/11/2026, parte A (os cortes verticais):
  - aprovar a decupagem de um Longo do meu material, com a opção marcada, cria um vídeo filho para cada corte vertical, no mesmo canal e numerado em seguida (`Etapas._criar_cortes_verticais`, depois da transação do Aprovar);
  - o filho usa o material do pai por um apontador (`material-compartilhado.json`, com o caminho relativo), e não por um atalho do sistema: a Lixeira do Windows poderia seguir o atalho e levar o material do pai. Tudo que procura o material passa por `material.pasta_do_material`;
  - o filho tem formato próprio (`video.formato_proprio = 'vertical'`), a decupagem que veio do pai (os trechos do corte, a legenda e a música) e as etapas 6M e 7M já concluídas; o quadro-chave dele entra na fila sozinho, em 1080x1920, com o enquadramento pelo rosto;
  - aprovar a decupagem de novo não cria outro filho para o mesmo corte (o id do corte fica em `video.variante`);
  - a lista do canal mostra "vertical de 01"; apagar o pai com filhos que usam o material dele é recusado, com os números dos filhos.
- 08/11/2026, revisão da parte A (padrões e spec), corrigida no mesmo dia:
  - a criação dos derivados saiu da `Etapas` para `servidor/derivados.py`; o Aprovar põe a etapa seguinte do pai na fila antes de criar os filhos, e o filho só entra no banco se a pasta dele ficar completa (apontador, roteiro e contexto);
  - o apontador grava o caminho com "/" (abre no Windows e no Linux); o filho não manda arquivo nem opção para o material do pai (a aba Material dele mostra que o material é do vídeo de origem);
  - o Claude das etapas do filho recebe o caminho do material do pai e o acesso de leitura a ele;
  - decupagem refeita no pai que muda um corte já criado: o filho fica como estava, e os dois CONTEXTO.md avisam como seguir o corte novo;
  - apagar o pai sem a Lixeira (a pasta fica) é aceito; o formato próprio sai de um lugar só (`FORMATO_DO_VIDEO`); as mensagens dizem "o vídeo é Vertical", e não "o canal";
  - o teste do filho vai até a conferência do vídeo final, como Vertical.
