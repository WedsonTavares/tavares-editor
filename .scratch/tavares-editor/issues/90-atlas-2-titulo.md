# 90: o Atlas 2.0, passo 4: o título palavra por palavra

**O que construir:** no Short de referência, a pergunta do gancho aparece escrita junto com a voz, uma palavra de cada vez, e o nome do país vem com a bandeira dentro das letras. Isso vale só no Atlas 2.0.

**Status:** done (13/11)

- [x] **Cada palavra entra quando a voz a diz** (`tempos_das_palavras`). A palavra que a fala não diz (o número escrito, o artigo que sobra) entra junto com a anterior.
- [x] **O título que não é a frase falada entra inteiro, como no Atlas.** É o caso quando a fala diz menos da metade das palavras dele, como o ano ou o nome de uma lista.
- [x] **O nome de um país vem com a bandeira dentro das letras,** com o contorno escuro em volta. `"bandeira": false` tira; `"palavra_por_palavra": false` faz o título entrar inteiro.
- [x] **O laço continua fechando:** a primeira palavra já está no primeiro quadro (a regra da tarefa 83), e as outras seguem a voz.
- [x] **O pedido do quadro-chave do 2.0 pede o título com as mesmas palavras da fala.**

Testes: `tests/motores/test_motor_atlas2_titulo.py`.
