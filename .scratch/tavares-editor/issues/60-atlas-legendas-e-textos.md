# 60: Atlas, as legendas e os textos do GeoGlobeTales

**O que construir:** o Wedson pediu em 11/11 que o Atlas tenha "as animações, transições, movimentações e personagens bem parecidos com o original, adaptados para a cultura daqui, na mesma qualidade". Esta é a parte do texto na tela, que aparece em todos os quadros. Visto nos quadros de "27 Years to Walk Around the World", "The Darien Gap" e "Why Chile Is So Long":

- A legenda deles é pequena, branca, com a primeira letra maiúscula e o resto minúsculo, duas ou três palavras por vez, um pouco abaixo do meio da tela. A nossa é grande, toda maiúscula e tem a palavra em amarelo.
- O ano grande ("1998", "15TH CENTURY"), branco com sombra, sem caixa, que aparece e some.
- A etiqueta de duas cores ("27 years" numa caixa vermelha, "walking" em branco), meio inclinada, que entra pulando.
- O texto que segue o caminho: "Pan-American Highway" ao longo da estrada, "LOOOOOONG" letra por letra ao longo do Chile.
- O alfinete da cidade com a bandeira ("🇬🇧 London", "Baghdad").
- A medida ao longo do país, com o número na linha (só em km aqui).

**Bloqueado por:** 59.

**Status:** done (11/11)

- [x] A legenda no estilo do Atlas: pequena, branca, sem caixa alta, sem pontuação e sem a palavra em amarelo, a 71% da altura. Só no Atlas; o pergaminho e o satélite continuam com a de hoje.
- [x] O título vira o ano grande (letra moderna, sombra suave), e a faixa usa a mesma letra.
- [x] A `etiqueta` de duas cores, o `rotulo` com `bandeira` (o alfinete; 237 bandeiras de domínio público do flagcdn em `assets/bandeiras`, por `scripts/baixar_bandeiras.py`) e o `texto` na `linha` (com `so_texto`, só as letras espalhadas). A linha do Atlas sai sem a borda de papel.
- [x] Validação (só no Atlas), referência (PROJETO.md), pedido do Atlas e testes em `tests/servidor/test_atlas_textos.py` e `tests/motores/test_motor_atlas_textos.py`.
- A medida na linha ficou com a `regua` de hoje; o estilo do Atlas para ela vai na tarefa 62.
