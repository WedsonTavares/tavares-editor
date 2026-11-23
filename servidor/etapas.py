"""Máquina de etapas (módulo 3 da especificação).

Estados: bloqueada, pronta, na_fila, rodando, esperando_resposta, esperando_aprovacao, concluida, falhou,
desatualizada. Etapa com aprovação para em "esperando_aprovacao"; as outras concluem e liberam a próxima.
Refazer guarda a saída anterior em versoes/. Só o que é de trabalho sai (tarefa 64, em sobras.py): pronto o vídeo final,
apagam-se a prévia, os quadros e os vídeos guardados mais velhos que o último.
"""
from __future__ import annotations

import contextvars
import hashlib
import re
import shutil
import sys
import time
import traceback
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Callable

from servidor.banco import FORMATO_DO_VIDEO
from servidor import (amostra_da_voz, banco_de_assets, capa, conferencia, contexto, derivados, ficha_de_seo, folhas_do_material,
                      marca_dagua, material, mensagens,
                      metricas, narracao_antes, original, pacote,
                      pautas, perguntas, projeto_documentario, regras_da_fabrica, repeticao, roteiro_de_edicao, seo, skill_do_canal,
                      sobras, takes, tempo_de_fala, troca_de_fala, uso_da_ia, versao_em_ingles)
from servidor import correcao_das_cenas, revisao_dos_quadros  # tarefa 122i
from servidor.projeto_mapa import SATELITES, ProjetoInvalido, saidas_do_video, validar_e_completar
import json

from servidor.claude import ESFORCO_PADRAO, NOME_DO_MODELO, ClaudeNaoInstalado, PedidoClaude, usou_a_skill
from servidor.voicestudio import IDIOMA_DA_NARRACAO, VoiceStudioFechado, VozNaoEncontrada
from servidor.contas import PADRAO, SemContaComLogin, SemContaLivre, quando
from servidor.nomes import nome_de_pasta

PEDIDOS = Path(__file__).resolve().parent / "pedidos"

REFERENCIA_DO_MAPA = Path(__file__).resolve().parents[1] / "motores" / "mapa" / "PROJETO.md"
REFERENCIA_DO_DINAMICO = Path(__file__).resolve().parents[1] / "motores" / "edicao" / "DINAMICO.md"  # tarefa 102
REFERENCIA_DA_EDICAO = Path(__file__).resolve().parents[1] / "motores" / "edicao" / "ROTEIRO.md"  # tarefa 22: o formato do roteiro de edição
INSTANTES_DO_QUADRO_CHAVE = "10%,50%,90%"  # começo, meio e fim
RODADAS_DE_REVISAO = 2     # tarefa 33: quantas vezes a IA confere e corrige o desenho antes da aprovação
PROBLEMAS_NO_PEDIDO = 40   # o resto fica no relatório, que ela pode abrir
# 23/11 (o vídeo 14 do Lupa no Mapa; o Wedson: "não quero que os quadros que sejam certos cheguem com erros"): o destaque do
# mapa que dura muito é pergunta para a IA, que lê a fala, e não erro
PARA_CONFERIR = ("\n\nPara conferir, só nesta rodada (não são erros): estes destaques do mapa ficam na tela por várias cenas. "
                 "Se a fala dessas cenas ainda trata do lugar, ou se é a cor de um lado da história, deixe como está, sem "
                 "mexer. Tire com \"ate\" só o que continua na tela depois de a história ter saído dele:\n")
CORRECOES_DO_PROJETO = 2   # tarefa 55: quantas vezes o projeto recusado pelo painel volta para a IA antes de a etapa falhar
PROTOCOLO_DE_PERGUNTAS = (PEDIDOS / "_perguntas.md").read_text(encoding="utf-8")
PROTOCOLO_NA_RETOMADA = (PEDIDOS / "_perguntas-na-retomada.md").read_text(encoding="utf-8")
CONTINUAR_DEPOIS_DO_LIMITE = ("A conta anterior bateu no limite de uso no meio da tarefa. Continue de onde parou, "
                              "seguindo o pedido original. Releia o CONTEXTO.md se precisar.\n")
# 12/11 (pedido do Wedson: "pode dar melhoria, inclusive fechar sem querer ou queda de energia"; "tá caindo tudo"): a
# internet caiu, o painel fechou ou a luz acabou no meio da tarefa. O Claude continua a mesma conversa, sem recomeçar.
CONTINUAR_DEPOIS_DA_QUEDA = ("A conexão caiu no meio da tarefa. Continue de onde parou, seguindo o pedido original. Confira "
                             "o que já está escrito na pasta antes de refazer e releia o CONTEXTO.md se precisar.\n")
ESPERAS_DA_REDE = (30, 60, 120, 240)  # s antes de cada nova tentativa, quando a internet cai: uns 7,5 minutos ao todo
ERRO_DE_REDE = re.compile(r"ECONNRESET|ENOTFOUND|ETIMEDOUT|ECONNREFUSED|EAI_AGAIN|EPIPE|Connection dropped|Can't reach the "
                          r"API|socket hang up|fetch failed|network error|overloaded|Internal server error|"
                          r"Service Unavailable|Bad Gateway|Gateway Timeout|\b50[0234]\b", re.IGNORECASE)


def erro_de_rede(mensagem: str | None) -> bool:
    """A falha que é da internet ou do servidor do Claude, e não da tarefa: vale esperar e continuar."""
    return bool(mensagem and ERRO_DE_REDE.search(mensagem))
# 13/11, o estudo de SEO do Lupa no Mapa: o pacote fora da ficha de SEO do canal volta ao Claude uma vez, na mesma conversa
CORRIGIR_A_FICHA = ("No pacote.json desta pasta, o pacote ficou fora da ficha de SEO do canal (ela está no pedido do pacote):\n"
                    "{problemas}\nCorrija só isso, sem mexer no resto. A frase do canal e a linha de inscrição entram exatamente "
                    "como na ficha, sem passar pela humanizer; o texto novo que você escrever passa pela skill humanizer.")
# 13/11: o post das 18h fora dos limites do YouTube volta ao Claude uma vez, na mesma conversa
CORRIGIR_O_POST = ("No pacote.json desta pasta, o post das 18h veio com um problema: {problema}. Corrija só o \"post\", sem mexer "
                   "no resto do pacote. No \"teste\": de 2 a 4 respostas de até 80 caracteres, uma só certa (\"correta\": o "
                   "número dela, a partir de 1) e a explicação até 500 caracteres. Na \"enquete\": de 2 a 4 respostas de até 65 "
                   "caracteres. O post cita a palavra-chave principal do vídeo, a mesma do título. Passe o texto novo pela skill "
                   "humanizer.")
FERRAMENTAS_DE_TEXTO = ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch", "Skill"]
# tarefa 46 (pedido do Wedson, 10/11): o Short tem no máximo 1 minuto. 150 palavras de fala dão uns 55 segundos de voz (a
# 165 por minuto), e as pausas entre as cenas e os respiros do começo e do fim completam o minuto
PALAVRAS_DO_SHORT = 150
# tarefa 58 (11/11): o canal pode escolher 1 minuto e meio (o Lupa no Mapa, que modela Shorts de 63 a 127 s), com a mesma
# conta de palavras por segundo. Vazio é 1 minuto.
DURACOES_DO_SHORT = {60: "1 minuto", 90: "1 minuto e meio", 100: "1 minuto e 40 segundos"}  # 100: tarefa 115


# Tarefa 115 (pedido do Wedson em 15/11): o modo história do Atlas 2.0, o molde do Isso Virou História. Entra no fim do
# pedido do quadro-chave do Atlas 2.0, só no canal com o modo ligado; o que ele diz vale por cima do que vem antes.
HISTORIA_DO_ATLAS2 = (
    " Este canal usa o modo história do Atlas 2.0, o molde do Isso Virou História: um documentário sério sobre o mapa, "
    "com cara de livro de história. O que vale por cima do que vem antes:"
    " (1) a cena da história já está pronta no primeiro quadro: na S01, o lugar de que a história trata entra pintado"
    " (\"pintar\" com \"em\" na primeira palavra), com os personagens e os objetos no mapa, sem globo vazio; o mapa vazio"
    " esperando a fala é o que este molde não tem. Só a história com lados (uma guerra, uma disputa entre países) pinta os"
    " lados na S01 e os deixa até o fim (\"fica\"); a história que anda de país em país pinta cada um quando a fala chega"
    " nele e o tira (\"ate\") quando ela sai de lá;"
    " (2) nada de bonequinhos fofos, rostos nem emoções desenhadas: o tom é sério, e a graça vem do fato, não do desenho;"
    " (3) na história com lados, a cor de cada lado fica a mesma do começo ao fim (o país da história numa cor só, o rival"
    " em outra);"
    " (4) a câmera continua parada enquanto a informação entra, e anda entre uma revelação e outra;"
    " (5) as cenas se dividem onde a voz deles respira: a pergunta termina a cena, a resposta curta é uma cena só dela, o"
    " \"Mas\" começa cena e a data que abre uma virada fica numa cena só dela, terminando em vírgula (\"Em 1947,\"), com a"
    " frase na cena seguinte; o painel põe a pausa entre elas;"
    " (6) o gancho: o `titulo` é a pergunta da primeira fala em duas linhas (\"Por que a Espanha\\nnão entrou na II"
    " Guerra?\"), com a palavra-chave em `destaque` ([\"Espanha\"]), saindo (\"ate\") na fala seguinte; a legenda espera o"
    " título sair;"
    " (7) a linha do tempo: um `ano` para cada data da fala (`ano` e `nome`, o nome curto do momento, como \"O rei"
    " soldado\"), entrando na palavra da data, depois que o título saiu; cada um fica até o seguinte (o ano vem com a"
    " ampulheta). Com ela na tela, a faixa de cima (até y 360) fica livre;"
    " (8) as pessoas: o `retrato` com \"forma\": \"quadro\" é a pintura de época na moldura dourada, ao lado do mapa (`pos`"
    " {\"x\", \"y\"} na tela), para o rei, o líder, o personagem; sem a forma, é o alfinete redondo preso no lugar do mapa,"
    " com \"borda\" na cor do lado dele;"
    " (9) os desenhos: a `figurinha` com `gerar` sai como ilustração de época (soldados, navios, canhões, sacos de grãos),"
    " sem \"emocao\"; \"fila\": 6 faz a fila de soldados marchando (\"marchar\": \"direita\" ou \"esquerda\")."
    " E nada de ícone para objeto: as espadas, o navio, o canhão, as moedas e a coroa são `figurinha` com \"gerar\" (como"
    " \"two crossed steel cavalry sabers\" ou \"18th-century Spanish galleon with full sails\"); o ícone de silhueta sai"
    " como uma mancha branca e o navio de ícone sai como desenho de criança. Isso vale por cima do que vem antes sobre o"
    " navio ser o ícone de barco: aqui o navio é sempre a figurinha, e o que viaja anda com \"mover\" (\"em\", \"para\","
    " \"dur\"), como o ícone. O painel pede o desenho que anda de lado, olhando para a direita, e o vira para o lado em"
    " que ele vai; se na folha da revisão ele ainda andar de ré (a frente para trás), ponha \"virar\": true. O ícone"
    " fica só para marcar o mapa: o X (\"cross-mark\", e o X sai sempre vermelho) e a seta (\"arrow-down\");"
    " (10) a lei, o tratado, o decreto: o `documento` (`cabecalho`, `titulo`, `subtitulo`, `data`) na palavra que o cita;"
    " (11) o número grande: o `contador` no meio da tela, com a `legenda` curta embaixo (\"soldados em 1740\");"
    " (12) o lugar pequeno: o `anel` com \"foco\": true (o aro claro e o mapa escuro em volta);"
    " (13) os sons: no modo, o que entra não faz clique; o som vem da coisa. Quando aparece dinheiro (moedas, ouro, o"
    " preço), ponha \"som\": \"moedas\" no elemento; a espada ou a batalha, \"som\": \"espada\". A fila de soldados já"
    " marcha, o documento já faz o barulho do papel, e o impacto (o `carimbo`, o `impacto`) continua o boom. Use pouco:"
    " de 5 a 15 sons no vídeo inteiro, nos momentos grandes;"
    " (14) uma informação por vez, como no Isso Virou História: um painel na tela por vez (o número, o carimbo, o"
    " documento, a foto), além da legenda e do ano; o título fica sozinho, sem texto, número ou carimbo junto, e"
    " o que entra depois dele espera ele sair; e a faixa da legenda (de y 1240 a 1400) fica livre. A conferência do"
    " desenho acusa o que passar disso;"
    " (15) o desenho mostra o que a fala afirma: o que ela nega não aparece como se existisse. Se a fala diz que quase não"
    " há gente, nada de casa nem de pessoa: mostre o vazio (o \"anel\" no mapa vazio, o número) ou risque a coisa"
    " (\"riscar\"). Os quadros de cartão (o esquema, o corte, a lupa, o cartão, o gráfico, as barras) não entram: o"
    " painel recusa. Para explicar, use o próprio mapa (o rio que alarga com a \"area\", a \"linha\", o \"anel\") e o"
    " desenho de época com \"gerar\", que pode ser a cena inteira (\"a muddy Amazon riverbank collapsing into the river,"
    " trees falling\");"
    " (16) o que entra sai: a linha, a área, o anel, o país pintado e a figurinha têm \"ate\" na fala em que a história muda"
    " de lugar ou de assunto, e nada atravessa as cenas seguintes sem a fala pedir (18/11, o vídeo 17 do Lupa no Mapa: a"
    " rota do Japão ao Brasil ficou 20 segundos na tela, o verde do Cerrado atravessou a resposta e o fecho, e o Peru, o"
    " Brasil, os EUA e o Japão ficaram pintados o vídeo inteiro);"
    " (17) a troca de continente vai pelo globo: ponha \"globo\": {} na cena que chega ao lugar novo; a linha seguida"
    " (\"seguir\") é só entre lugares perto, e a rota de um continente a outro é a \"linha\" sem \"seguir\", com a câmera"
    " indo pelo globo (no vídeo 17, a câmera seguiu a rota do Japão ao Brasil pelo mapa plano, atravessando o mundo);"
    " (18) na cena em que a câmera troca de lugar, o primeiro desenho no mapa (o anel, a linha, o rótulo, o país pintado)"
    " entra da terceira ou quarta palavra em diante: a câmera precisa desse tempo para afastar e chegar; o ano, o título e"
    " o carimbo, que ficam na tela, podem entrar na primeira palavra (21/11, o vídeo 20 do Lupa no Mapa: com o desenho na"
    " primeira palavra, a viagem do Brasil à África virou um pulo de meio segundo, colado no mapa)."
    " Se a skill do canal pedir algo do visual antigo (o medalhão, o pergaminho, o ícone do game-icons.net, o bonequinho,"
    " a emoção, a piada de imagem), vale este molde (tarefa 116j)."
    " As seções desses elementos estão no PROJETO.md, em \"O modo história\"."
)


def regras_do_molde_no_ajuste(projeto: dict) -> str:
    """Tarefa 116j: o pedido de ajuste do vídeo no Atlas novo leva as regras do molde. Sem elas, o Claude do ajuste só via
    o PROJETO.md, e o ícone que a trava recusa derrubava a etapa, sem a chance de corrigir."""
    return ("\n\nEste vídeo está no Atlas novo; no ajuste, vale o molde dele:" + HISTORIA_DO_ATLAS2) if projeto.get("historia") else ""


def limite_do_short(video: dict) -> tuple[int, str]:
    """As palavras de fala e o nome da duração do Short do canal do vídeo. No Atlas novo, o limite é o tempo (117b)."""
    segundos = video.get("duracao_short") or 60
    return round(PALAVRAS_DO_SHORT * segundos / 60), DURACOES_DO_SHORT.get(segundos, f"{segundos} segundos")


def limite_da_fala(video: dict) -> str:
    """Tarefa 117b (15/11, pedido do Wedson: "não limitar essas palavras, e sim o tempo [...] porém as palavras não ficar
    tão regrada"): como o pedido do roteiro diz o limite do Short. No Atlas novo, em tempo (servidor/tempo_de_fala.py);
    nos outros visuais, em palavras, como antes. 22/11 (pedido do Wedson: "a história pode acabar se ele decidir que fica
    melhor assim, claro com regras [...] o tempo limite é aquele mas não é obrigado a usar tudo"): no Atlas novo, o limite é
    o teto, e não a meta."""
    palavras, nome = limite_do_short(video)
    if not em_modo_historia(video):
        return f"no máximo {nome}, ou seja, até {palavras} palavras de fala (o limite é do canal)"
    return (f"no máximo {nome}, medido em tempo: o painel mede a fala pelas sílabas, na velocidade da voz do canal, e soma "
            "as pausas do molde, então não há conta fixa de palavras (a data por extenso tem palavras curtas; o nome "
            "comprido pesa mais). Esse é o teto, e você não precisa usar todo o tempo: a história acaba quando está contada. "
            "Use o tempo que ela pede, de uns 60 segundos até o teto. Antes de fechar o roteiro, confira: a pergunta do "
            "título foi respondida com o fato que a explica? Cada passo do meio faz a história andar? A fala que só repete, "
            "enfeita ou estica sai; o gancho, a virada e o fecho nunca saem para encurtar, e o que explica a resposta "
            "também não. Não encha para chegar perto do teto: o que vale é o vídeo bom de ver até o fim. Se passar do teto, "
            "o painel pede o corte em segundos")


# Tarefa 116j (15/11, pedido do Wedson: "procure mais vestígios aí dos vídeos mais antigos que a gente fazia para não
# deixar acontecer na nova versão [...] A nova versão deve passar lisa"): o pedido do Atlas traz frases do Atlas antigo (o
# bonequinho com emoção, o balão de fala, o desenho de piada, o navio de ícone, "nada de gravura", a etiqueta vermelha e as
# duas coisas lado a lado) que brigam com o molde do Isso Virou História; o bloco do modo só dizia que "vale por cima", e
# foi assim que o navio de ícone passou no Chile. No Atlas novo, cada uma sai ou vira a regra do molde. Cada frase antiga
# está uma vez no pedido (o teste confere, para a troca não se perder calada se o pedido mudar).
FORA_DO_MOLDE = (
    ('e o título vira o ano grande em letra moderna; para o número que surpreende, use a "etiqueta" ("27 anos" na caixa '
     'vermelha e "andando" embaixo); ', 'e a data vem no "ano", com a ampulheta; para o número que surpreende, o "contador"; '),
    ('O navio é o ícone de barco ("caravel", "cargo-ship", "fishing-boat" ou "sailboat"), que aqui vira um navio desenhado; '
     'quando ele viaja, use o "mover", e ele anda virado para o lado certo, deixando espuma. ',
     'O navio é a "figurinha" de época com "gerar"; quando ele viaja, use o "mover". '),
    ('no "pintar", no "icone" ou na "linha"', 'no "pintar" ou na "linha"'),
    ('a pessoa real vira "figurinha" (recortada com contorno branco, com "nome" e seta, e "fala" no balão; "tela_cheia" '
     'destaca a pessoa na própria foto) ou "retrato" (a foto no hexágono, que entra grande e encolhe até o lugar e anda '
     'pelo "caminho"); ', 'a pessoa real vira "retrato" (a pintura de época na moldura dourada, ou o alfinete redondo preso '
     'no lugar do mapa); '),
    ('vira "figurinha" com "gerar", no mesmo estilo dos bonequinhos, e', 'vira "figurinha" com "gerar", desenho de época, e'),
    ('O bonequinho mostra o que sente só onde a fala pede (o povo que reclama, quem perde tudo, quem comemora): a cara vai '
     'no "gerar" (o mesmo pedido do bonequinho, mudando só a expressão, como "angry", "crying", "happy", "giving a thumbs '
     'up", "surprised" ou "confused"), e "emocao" (raiva, choro, alegria, joinha, susto ou duvida) com "emocao_em" na '
     'palavra faz o motor mexer o bonequinho de leve, com um efeito pequeno que some sozinho; no máximo uma emoção por '
     'cena, sem exagero. O objeto ou o desenho para a piada (a pimenta deitada sobre o Chile, o país com olhos) vira '
     '"figurinha" com "gerar", o pedido em inglês, que o painel desenha e recorta. ',
     'O pedido do desenho vai em inglês, e o painel desenha e recorta. '),
    ('O visual é moderno do começo ao fim: fotos em cor, nada de gravura; os painéis (cartão, gráfico, barras, esquema) saem '
     'como cartão branco com letra moderna, e o pergaminho e o medalhão não existem aqui (use o cartão e o retrato).',
     'As fotos e as pinturas podem ser as da época. Os quadros de cartão do Atlas antigo (o cartão, o gráfico, as barras, '
     'o esquema, o corte e a lupa), o pergaminho e o medalhão não entram: a explicação acontece no próprio mapa (o rio '
     'que alarga com a "area", a "linha", o "anel", o "contador") ou num desenho de época (a "figurinha" com "gerar"), e '
     'a pessoa é o "retrato".'),
    ('O roteiro do 2.0 traz três coisas que o desenho mostra: na frase-guia ("Comece pelo mapa."), o "contorno" se desenha '
     'em volta do lugar; na pergunta que religa ("E a Marinha?"), a tela fica limpa (o que veio antes sai com "ate") e '
     'entra uma coisa só, como a figurinha com "emocao": "duvida"; e o número com a régua brasileira vai com o "contador" '
     'e a "miniatura" lado a lado. ', ''),
    ('escreva-o com as mesmas palavras que a fala diz ("POR QUE A BOLÍVIA TEM MARINHA?"), e o nome do país sai com a '
     'bandeira dentro das letras.', 'escreva-o com as mesmas palavras que a fala diz.'),
)


def no_molde_da_historia(pedido: str) -> str:
    """Tarefa 116j: o pedido do Atlas sem as frases do Atlas antigo, para o Atlas novo."""
    for antigo, novo in FORA_DO_MOLDE:
        pedido = pedido.replace(antigo, novo)
    return pedido


def em_modo_historia(video: dict) -> bool:
    """Tarefa 115: o vídeo no modo história. Tarefa 116g (15/11, "ative o modo historia no atlas ok, sem precisar marcar"):
    o Atlas único; o Short do Atlas 2.0 sai sempre no modo história. O vídeo longo (o 3.0, em takes) continua como está
    até o primeiro longo de verdade."""
    return (video.get("tema_mapa") == "atlas2" and video.get("estilo", "mapa") == "mapa"
            and video.get("relacao") != "take" and video.get("formato") != "longo")


# 12/11 (pedido do Wedson, depois da análise dos canais pela IA do YouTube): os Shorts do Roma em Mapas que seguraram 64 a 70%
# das pessoas terminavam no fecho da história, sem pergunta nem pedido falado; o do Lupa no Mapa que pedia o like no fim
# segurou 52,5% e teve a menor taxa de curtidas. O Short termina seco; a pergunta vai no comentário fixado. O vídeo longo
# (o documentário) continua com a pergunta e o pedido falado no fim.
FIM_DO_SHORT = ("- Termine no fecho e no laço (pedido do Wedson em 12/11): o Short recomeça sem a pessoa perceber. A "
                "penúltima fala é o fecho, que responde à pergunta da primeira, com o número ou a imagem que fecha a história "
                "(\"Dois mil e vinte e sete pode ser o ano mais quente já registrado.\"). Um fato solto no fim, que não "
                "responde à pergunta, não é fecho. A última fala é a ponte: uma frase curta, de até oito palavras, que nasce "
                "da resposta e devolve a pergunta sem fechá-la, terminando em dois-pontos, porque quem a completa é a "
                "primeira fala do vídeo, o título (\"E tudo volta à mesma pergunta:\" e, de novo do começo, \"El Niño 2026: o "
                "que acontece se o vento do Pacífico parar?\"). Leia a ponte e a primeira fala em sequência: têm de soar como "
                "uma frase só. Sem pergunta para quem assiste, sem pedido de like, inscrição ou comentário na fala, nem no "
                "meio nem no fim: o pedido falado no meio fazia gente sair (10/11), e o Short que pedia no fim segurou menos "
                "(o do Karl, 52,5%, contra 64 a 70% dos Roma que terminavam na história). O pedido de like é o botão na "
                "tela, com o som do clique, que o quadro-chave põe no meio. A pergunta para quem assiste responder vai só na "
                "linha \"Comentário fixado\" da Embalagem, fora da fala.")
FIM_DO_LONGO = ("- Termine o vídeo com uma pergunta para quem assiste responder nos comentários, ligada à história e fácil de "
                "responder, e, junto dela, o pedido falado de like e inscrição numa frase curta (a skill fabrica-videos-dark, "
                "seção \"Pedido de like, inscrição e comentário\", explica). No meio do vídeo não há pedido falado: lá entra só o "
                "botão na tela, em silêncio.")


# Tarefa 94 (13/11, pedido do Wedson: "consegue aplicar essas regras? Complementando as antigas, sem conflitos"): o
# roteiro do Atlas 2.0 ganha as técnicas de fala do Short de referência que o modelo da Bolívia testou. Elas vêm depois das
# regras de sempre e não trocam nenhuma: a frase-guia vem depois da tensão, a pergunta que religa fica no meio (o Short
# continua terminando no fecho e na ponte do laço) e a régua brasileira só entra no número grande demais para imaginar.
RITMO_DO_ATLAS2 = """
- O visual deste vídeo é o Atlas 2.0, com o ritmo do Short de referência do canal. Além das regras acima (elas continuam
  valendo todas), a fala tem três coisas que o desenho usa:
  - Depois da tensão, quando a história vai para o mapa, uma frase-guia curta diz para onde olhar ("Comece pelo mapa.",
    "Repare na costa."). É nela que o contorno do lugar se desenha.
  - A cada quinze a vinte segundos, uma pergunta curta religa a atenção ("E a Marinha?", "Mas por que lá?"), e a fala
    seguinte já responde. Ela fica no meio da história, nunca no lugar da virada nem no fim: o Short continua terminando
    no fecho e na ponte do laço.
  - O número grande demais para imaginar (uma área, uma distância, uma população) ganha uma régua brasileira: a comparação
    com um estado, uma cidade ou uma viagem do Brasil ("cento e vinte mil quilômetros quadrados, quase Pernambuco e
    Alagoas juntos"). Um ou dois por vídeo, só onde ajuda a entender.
  Na releitura do fim, confira também isso: a frase-guia, as perguntas no meio e a régua nos números grandes."""


# Tarefa 115g (pedido do Wedson em 15/11: "evoluir o nosso pra ficar praticamente idêntico a forma de editar, roteiro, a
# ordem das cenas, gancho, e o final deixe o nosso como está"): o roteiro no molde do Isso Virou História, medido em 7
# Shorts deles e nas transcrições (de 82 a 105 s, de 145 a 155 palavras por minuto, de 6 a 13 pausas). O fim continua o
# nosso (o fecho e a ponte do laço).
RITMO_DA_HISTORIA = """
- Este canal está no modo história: o roteiro segue o molde do Isso Virou História, o modelo do canal (medido nos 7
  Shorts deles). Por cima do que vem antes, a história tem quatro partes, e cada uma tem a sua regra. O tom é de
  documentário sério: sem gíria, sem piada e sem meme; a graça vem do fato. O tempo é o que a história pede, até o teto
  do canal (a regra da duração, acima).
  - O gancho (as duas primeiras falas): a primeira é a pergunta do título, inteira (ela entra escrita na tela, palavra
    por palavra); a segunda já traz o fato concreto que deixa a pergunta estranha, com nome, lugar ou número ("Hitler
    queria muito a Espanha."; "Nos mapas de voo, a Ásia está cheia de aviões. Menos aqui, o planalto tibetano."). Nada
    de contexto antes disso.
  - O meio (o desenrolar): a história anda em ordem, com datas. Cada passo começa pelo ano ou pelo tempo ("Em 1701,
    ...", "Dois anos depois, ..."); o ano vai para a linha do tempo, no alto da tela. Use de quatro a oito datas.
    - Cada passo diz o que aconteceu e por quê, numa frase, ligado ao anterior: "E o líder da Espanha, Franco, tinha uma
      dívida com ele."; "As duas metades não se tocavam, por isso, em 1866, foi a guerra." A guerra, o tratado ou a
      conquista não "estoura" sem motivo: a causa vem junto.
    - Toda frase anda na direção da resposta da pergunta do título. A frase sobre outro assunto (o resto do continente,
      um vizinho que não volta mais à história) sai.
    - Um detalhe humano ou uma frase da época dá vida ("Diziam que a Prússia era um exército com um estado.").
    - As viradas começam com "Mas" (duas ou três por vídeo): "Mas a Espanha não era neutra."
    - Uma vez, no meio, a pergunta com a resposta de uma a três palavras, numa frase só dela: "Então, como ela ficou
      tão grande? Soldados."
    - Todo fio aberto fecha: cada povo, país, pessoa ou pedaço de terra que entra na história tem o seu destino contado
      antes do fim. Se a fala diz que os mapuches resistiram e o sul continuou deles, ela conta depois quando e como isso
      mudou. Se a pergunta é sobre a forma de um país, cada lado da forma ganha a sua explicação (o norte, o sul, o
      leste, o oeste).
  - A resposta: perto do fim (entre 70% e 85% da fala), a pergunta do título volta ("Então, por que a Prússia sumiu?"),
    e a resposta vem em uma ou duas frases com a causa, um fato que quem assiste ainda não ouviu ("Os vencedores a viam
    como a raiz do militarismo alemão. Em 1947, eles a aboliram por lei."). Um resumo do que já foi mostrado não é
    resposta.
  - O fecho (a amarração): o último fato é sobre o assunto do título, muda o jeito de ver tudo o que veio antes e termina
    num nome ou num número concreto. Nos 7 Shorts deles, ele retoma um detalhe plantado antes (a coroação em Königsberg
    volta em "Hoje é russa e se chama Kaliningrado"; o MIT do meio volta em "Ele aprendeu nos Estados Unidos, no MIT";
    as pazes de 2018 voltam no Nobel da Paz) ou leva a consequência até hoje ("Em 1790, o centro da população ficava
    perto de Baltimore. Hoje, está no Missouri."). Se o fecho usa um detalhe, ele foi dito antes, na fala. Um fato de
    outro assunto, ou a repetição de uma fala anterior, não é fecho.
  - Só depois, com a história terminada, vem a ponte do laço (a regra do fim), a pergunta que encaixa no começo do
    vídeo. A ponte não termina a história: se um fio ficou aberto ou a resposta ainda é um resumo, conserte a história,
    não a ponte.
  - A pausa faz parte da fala: o painel põe a pausa depois da pergunta, depois da resposta curta, antes do "Mas" e
    depois da data que abre uma virada. Para essa última, escreva a data com vírgula e a frase em seguida ("Em 1947,
    eles a aboliram por lei.").
  Na releitura do fim, confira também isto e anote no CONTEXTO.md: (1) o gancho nas duas primeiras falas; (2) a causa de
  cada passo; (3) a lista dos fios abertos e a fala em que cada um fecha; (4) a pergunta do título relida e a resposta
  nova; (5) o fecho e a fala em que o detalhe dele foi plantado; (6) a ponte, lida junto com a primeira fala. Conserte o
  que falhar antes de terminar."""


# Tarefa 115h (pedido do Wedson em 15/11: "o SEO no molde deles"): o pacote do Short no modo história, como os 78 vídeos do
# Isso Virou História. Os créditos continuam: a licença das fotos do Commons e do mapa da NASA pede.
SEO_DA_HISTORIA = (
    "\n- Modo história (o SEO no molde do Isso Virou História), por cima das regras acima: o título e os alternativos são a"
    " pergunta do vídeo, sem emoji, terminando em \" #Shorts\" (a única hashtag do título). A descrição é curta: uma ou duas"
    " frases que provocam (até uns 300 caracteres), sem a frase do canal, a linha de inscrição e as fontes; depois, os"
    " créditos que esta lista pede, e na última linha, sozinhas, de 4 a 5 hashtags, a primeira #shorts. Sem tags"
    " (\"tags\": [])."
)


# Tarefa 100, o 3.0: o roteiro do vídeo longo deitado, em takes, no molde do longo do Isso Virou História ("Por que a
# Rússia invadiu a Ucrânia?": 13 minutos, um capítulo com nome a cada minuto, abre na cena e vira contra o título).
RITMO_DO_LONGO = """
- Este vídeo não é um Short: é o vídeo longo e deitado do canal (o 3.0), feito em takes. A regra do Short (o limite de
  palavras do Short, o laço e a ponte) não vale para ele. Ele tem uns 12 minutos de fala (por volta de 1.800 palavras), em
  4 takes de uns 3 minutos; cada take passa pela aprovação do Wedson antes do seguinte, e no fim o painel junta tudo.
- O molde é o vídeo longo do Isso Virou História, o modelo do canal:
  - abre dentro da cena (o momento concreto, com a data e o lugar) e, logo depois, vira contra o que o título faz pensar;
  - tem um capítulo com nome a cada minuto, mais ou menos (uns 3 por take, uns 12 no vídeo), e cada passagem de capítulo
    tem uma virada que religa a atenção;
  - fecha voltando à pergunta do título, com a resposta.
  A frase-guia e a régua brasileira dos números grandes valem também.
- No roteiro.md, em "## Roteiro", cada take começa com uma linha "### Take 1" ("### Take 2"…) e cada capítulo com uma
  linha "#### Capítulo 1: nome curto", com os capítulos numerados no vídeo inteiro (o Take 2 continua de onde o Take 1
  parou). Embaixo de cada capítulo, as falas, uma por linha, como sempre. Cada take termina numa pausa natural da fala, o
  fim de um capítulo."""


def longo_em_takes(video: dict) -> bool:
    """Tarefa 100: o vídeo longo deitado do 3.0 (o formato "longo" num canal de mapa), feito em takes."""
    return video.get("estilo") == "mapa" and video.get("formato") == "longo"


def ritmo_do_visual(video: dict) -> str:
    """Tarefa 94: as regras de fala do Atlas 2.0 (vazio nos outros visuais, que não mudam). Tarefa 100: as do vídeo longo.
    Tarefa 115g: no modo história, o molde do roteiro do Isso Virou História no lugar das do Atlas 2.0."""
    if longo_em_takes(video):
        return RITMO_DO_LONGO
    if em_modo_historia(video):
        return RITMO_DA_HISTORIA
    return RITMO_DO_ATLAS2 if video.get("tema_mapa") == "atlas2" and video.get("estilo") == "mapa" else ""


def fim_do_video(formato: str) -> str:
    """Como o roteiro termina: o Short (vertical) no fecho, seco; o longo com a pergunta e o pedido falado."""
    return FIM_DO_SHORT if formato == "vertical" else FIM_DO_LONGO


def nome_do_mp4(video: dict) -> str:
    """O nome do vídeo final, igual nos três jeitos: "01_Titulo.mp4"."""
    return f"{video['numero']:02d}_{nome_de_arquivo(video['titulo'])}.mp4"


def nome_de_arquivo(titulo: str) -> str:
    """Título do vídeo como nome de arquivo: sem acento, espaço nem pontuação."""
    import unicodedata
    simples = unicodedata.normalize("NFKD", nome_de_pasta(titulo)).encode("ascii", "ignore").decode()
    return "_".join(p for p in "".join(ch if ch.isalnum() else " " for ch in simples).split())[:50] or "video"


SEM_DECISAO = "A etapa 12 começa pela sua decisão: na aba Métricas, marque se o vídeo validou."
ESTADOS_DE_DECIDIR = ("pronta", "concluida", "falhou")  # a decisão pode mudar depois, menos com proposta em andamento


@dataclass(frozen=True)
class Definicao:
    numero: int
    chave: str
    nome: str
    aprovacao: bool        # para e espera você aprovar
    trabalho: str          # "claude", "voz" ou "render" (a cor do bloco na Fila)
    saidas: tuple[str, ...] = ()  # arquivos que a etapa entrega (vão para versoes/ ao refazer)
    confirma_voz: bool = False      # antes de rodar, você confirma a voz com um clique (Q15)
    guardar_ao_rodar: bool = True   # rodar de novo guarda a saída anterior (a narração guarda só ao refazer)
    refaz_ao_reprovar: bool = False  # reprovar com comentário já põe o ajuste na fila (vídeo final)
    pela_aba: str | None = None      # começa pela sua decisão nessa aba do vídeo: nunca roda sozinha
    sem_pedido: str | None = None    # a etapa não muda por pedido em texto (Conversa): o caminho certo
    roda_sozinha: bool = True        # entra na fila quando a anterior termina (a 5 espera o seu clique, a cada lote)
    rotulo: str | None = None        # como aparece na tela (as do meu material: 6M a 9M)


ETAPAS_DO_VIDEO = [
    Definicao(6, "roteiro", "Roteiro", True, "claude", ("roteiro.md",)),
    Definicao(7, "quadro-chave", "Quadro-chave", True, "render", ("projeto.json", "quadro-chave")),
    Definicao(8, "narracao", "Narração", False, "voz", ("audio",), confirma_voz=True, guardar_ao_rodar=False,
              sem_pedido="A narração não muda por pedido em texto: ouça as partes na aba Narração e refaça a que precisar."),
    Definicao(9, "montagem", "Montagem", False, "render",
              sem_pedido="A montagem segue o projeto: peça a mudança em Ajustes e vídeo final, quando ele estiver esperando "
                         "a sua aprovação."),
    Definicao(10, "ajustes", "Ajustes e vídeo final", True, "claude", guardar_ao_rodar=False, refaz_ao_reprovar=True),
    Definicao(11, "pacote", "Pacote de publicação", False, "claude", (pacote.ARQUIVO,)),
    # roda só quando você marca o vídeo como validado: o Claude propõe a skill do canal, que só entra com aprovação
    Definicao(12, "metricas", "Métricas e decisão", True, "claude", (skill_do_canal.PROPOSTA,), refaz_ao_reprovar=True,
              pela_aba="Métricas"),
]
# tarefa 13: as etapas que rodam no canal (as 1 e 2 são do nicho, na pesquisa de nichos)
ETAPAS_DO_CANAL = [
    Definicao(3, "micropublico", "Micropúblico", False, "claude", ("micropublico.md",)),
    Definicao(4, "formato", "Dissecar formato", False, "claude", guardar_ao_rodar=False),  # a skill guarda as versões dela
    Definicao(5, "pautas", "Pautas", True, "claude", guardar_ao_rodar=False, roda_sozinha=False),  # aprovação 2
]
# tarefa 20: o vídeo feito com o meu material tem as etapas 6M a 9M, com os mesmos números das 6 a 9 do vídeo de pauta
# (a fila libera a seguinte pelo número), então cada etapa é achada pela chave, que é única
ETAPAS_DO_MATERIAL = [
    Definicao(6, "material", "Material", False, "voz", rotulo="6M"),
    Definicao(7, "decupagem", "Decupagem", True, "claude", ("roteiro-de-edicao.json",), rotulo="7M"),
    Definicao(8, "quadro-chave-material", "Quadro-chave", True, "render", ("quadro-chave",), rotulo="8M"),
    Definicao(9, "montagem-material", "Montagem", False, "render", guardar_ao_rodar=False, rotulo="9M"),
]
POR_CHAVE = {d.chave: d for d in ETAPAS_DO_VIDEO + ETAPAS_DO_CANAL + ETAPAS_DO_MATERIAL}

# Tarefa 66 (pedido do Wedson em 11/11): o esforço xhigh nas etapas que decidem a qualidade (o estudo do canal, o roteiro,
# o projeto do quadro-chave, a decupagem, os ajustes e a proposta da skill nas métricas) e o médio nas simples (o pacote,
# a Conversa, a pesquisa de nichos). O modelo é sempre o Opus 5.5 (servidor/claude.py).
ESFORCO_ALTO = "xhigh"
ETAPAS_DE_QUALIDADE = frozenset({"micropublico", "formato", "pautas", "roteiro", "quadro-chave", "decupagem", "ajustes", "metricas"})
ESFORCO_DA_ETAPA = contextvars.ContextVar("esforco_da_etapa", default=ESFORCO_PADRAO)  # o da etapa que está rodando
ETAPA_DO_USO = contextvars.ContextVar("etapa_do_uso", default=None)  # 12/11: a etapa a que o uso do Claude é anotado


def esforco_da_etapa(chave: str) -> str:
    return ESFORCO_ALTO if chave in ETAPAS_DE_QUALIDADE else ESFORCO_PADRAO


# Tarefa 121 (17/11, pedido do Wedson): no vídeo novo do Atlas novo, a narração vem logo depois do roteiro e o quadro-chave
# depois dela, já com o tempo real da voz. As etapas são as mesmas, com os números 7 e 8 trocados: a fila libera a
# seguinte pelo número, e quem precisa saber a ordem olha o número da linha da narração (7 aqui, 8 no vídeo de sempre).
NUMERO_DA_NARRACAO_ANTES = 7
ETAPAS_COM_A_NARRACAO_ANTES = sorted(
    (replace(d, numero=NUMERO_DA_NARRACAO_ANTES) if d.chave == "narracao" else replace(d, numero=8) if d.chave == "quadro-chave"
     else d for d in ETAPAS_DO_VIDEO), key=lambda d: d.numero)


def etapas_do_jeito(jeito: str, narra_antes: bool = False) -> list[Definicao]:
    """As etapas do vídeo: de pauta (6 a 12) ou com o meu material (6M a 9M, e depois as 10 a 12 de sempre). Tarefa 121:
    `narra_antes` põe a narração antes do quadro-chave (o vídeo de pauta do Atlas novo)."""
    if jeito == "material":
        return ETAPAS_DO_MATERIAL + [d for d in ETAPAS_DO_VIDEO if d.numero >= 10]
    return ETAPAS_COM_A_NARRACAO_ANTES if narra_antes else ETAPAS_DO_VIDEO


def narra_antes_do_quadro(etapa: dict) -> bool:
    """Tarefa 121: a etapa é de um vídeo com a narração antes do quadro-chave (pelo número da linha dela)."""
    return ((etapa["chave"] == "narracao" and etapa["numero"] == NUMERO_DA_NARRACAO_ANTES)
            or (etapa["chave"] == "quadro-chave" and etapa["numero"] == NUMERO_DA_NARRACAO_ANTES + 1))


class EtapaRecusada(Exception):
    def __init__(self, mensagem: str, status: int = 409):
        super().__init__(mensagem)
        self.mensagem, self.status = mensagem, status


class FalhaDaEtapa(Exception):
    """A etapa rodou, mas não entregou o combinado. A mensagem vai para a tela, em português."""


class EsperandoConta(Exception):
    """Todas as contas do Claude no limite: a etapa espera a primeira que libera e continua a mesma sessão."""

    def __init__(self, sem_conta: SemContaLivre, sessao: str | None):
        super().__init__(sem_conta.mensagem)
        self.mensagem, self.sessao = sem_conta.mensagem, sessao


REFEITA = "narracao-refeita.json"  # tarefa 45: na pasta do vídeo, as partes que você mandou refazer (ou a narração toda)


def marcar_narracao_refeita(pasta: Path, cena: str | None) -> None:
    """Anota que a narração vai rodar porque você mandou refazer: no fim, ela espera a sua aprovação."""
    arquivo = pasta / REFEITA
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {"cenas": [], "toda": False}
    if cena is None:
        dados["toda"] = True
    elif cena not in dados["cenas"]:
        dados["cenas"].append(cena)
    arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def tirar_marca_de_refeita(pasta: Path) -> dict | None:
    """O que foi mandado refazer (e tira a anotação), ou None."""
    arquivo = pasta / REFEITA
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    arquivo.unlink(missing_ok=True)
    return dados


class FaltaramOsDesenhos(FalhaDaEtapa):
    """Tarefa 115j: o ComfyUI não preparou as figurinhas do quadro-chave; o projeto do Claude estava pronto."""


# Tarefa 115j (15/11, o quadro-chave do vídeo 04 do Lupa: o projeto ficou pronto e o ComfyUI falhou no primeiro desenho):
# o projeto fica guardado aqui, com a marca do roteiro, e a próxima rodada da etapa refaz só os desenhos
PROJETO_SEM_DESENHOS = "projeto-sem-desenhos.json"


class PrecisaOuvir(Exception):
    """A etapa termina parada para você conferir e decidir, com o aviso: a conferência da narração ou do vídeo achou
    algo, uma imagem não baixou, a fala ou o roteiro repetem um trecho. Aprovar segue; reprovar pede correção.
    `sessao`: a do Claude, quando a etapa é dele (para não perder a continuidade)."""

    def __init__(self, mensagem: str, sessao: str | None = None):
        super().__init__(mensagem)
        self.sessao = sessao


class ClaudePerguntou(Exception):
    """O Claude gravou perguntas.json e parou: a etapa espera a resposta do Wedson."""

    def __init__(self, sessao: str | None, pendentes: perguntas.Perguntas):
        super().__init__(f"{len(pendentes.perguntas)} pergunta(s)")
        self.sessao, self.quantas, self.pendentes = sessao, len(pendentes.perguntas), pendentes


def _com_log(registrar) -> tuple[Callable[[str], None], list[str]]:
    """Um registrar que também guarda as linhas: o log da remontagem vai para a conferência do vídeo."""
    linhas: list[str] = []

    def anotar(texto: str) -> None:
        linhas.append(texto)
        registrar(texto)
    return anotar, linhas


class Etapas:
    def __init__(self, ctx):
        self.ctx = ctx
        self.executores: dict[str, Callable] = {"roteiro": self._executar_roteiro, "quadro-chave": self._executar_quadro_chave,
                                                "narracao": self._executar_narracao, "montagem": self._executar_montagem,
                                                "ajustes": self._executar_ajustes, "pacote": self._executar_pacote,
                           "metricas": self._executar_metricas, "micropublico": self._executar_micropublico,
                           "formato": self._executar_formato, "pautas": self._executar_pautas,
                           "material": self._executar_material, "decupagem": self._executar_decupagem,
                           "quadro-chave-material": self._executar_quadro_chave_material,
                           "montagem-material": self._executar_montagem_material}
        self.ao_aprovar = {"narracao": lambda _video, pasta: (conferencia.aprovar_de_ouvido(pasta), tirar_marca_de_refeita(pasta)),
                           "metricas": self._aprovar_skill}
        # tarefa 25: o que roda quando uma etapa sem aprovação termina (a montagem guarda os assets no banco do perfil)
        self.ao_concluir = {"montagem": self._registrar_no_banco, "montagem-material": self._registrar_no_banco}
        # tarefa 24: o que roda depois da transação do Aprovar (cria os cortes verticais filhos e põe na fila)
        self.depois_de_aprovar = {"decupagem": lambda video, pasta: derivados.criar_cortes_verticais(self, video, pasta),
                                  "ajustes": self._registrar_no_banco_ao_aprovar}  # tarefa 25
        self._progresso: Callable[[dict], None] = lambda _: None  # andamento do item que está rodando

    @staticmethod
    def suportada(chave: str, estilo: str) -> bool:
        """Quadro-chave, narração, montagem e ajustes dependem do motor do estilo: o mapa ilustrado e o documentário."""
        return chave not in ("quadro-chave", "narracao", "montagem", "ajustes") or estilo in ("mapa", "documentario", "dinamico")

    # -------------------------------------------------------------- leitura
    def do_video(self, video_id: int) -> list[dict]:
        with self.ctx.banco.conexao() as con:
            linhas = con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? ORDER BY numero",
                                 (video_id,)).fetchall()
            estilo = con.execute("SELECT c.estilo FROM video v JOIN canal c ON c.id = v.canal_id WHERE v.id = ?",
                                 (video_id,)).fetchone()
            alvos = {l["id"]: self._alvo(con, dict(l)) for l in linhas if l["estado"] == "esperando_resposta"}
        return [self._para_a_tela(dict(l), estilo["estilo"] if estilo else "", alvos.get(l["id"])) for l in linhas]

    def do_canal(self, canal_id: int) -> list[dict]:
        """As etapas 3 a 5 do canal. Canal criado antes delas existirem ganha as etapas na primeira leitura."""
        with self.ctx.banco.conexao() as con:
            canal = con.execute("SELECT estilo FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not canal:
                raise EtapaRecusada("Canal não encontrado.", 404)
            if not con.execute("SELECT 1 FROM etapa WHERE alvo_tipo = 'canal' AND alvo_id = ?", (canal_id,)).fetchone():
                self.criar_do_canal(con, canal_id)
            linhas = con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'canal' AND alvo_id = ? ORDER BY numero",
                                 (canal_id,)).fetchall()
            alvos = {l["id"]: self._alvo(con, dict(l)) for l in linhas if l["estado"] == "esperando_resposta"}
        return [self._para_a_tela(dict(l), canal["estilo"], alvos.get(l["id"])) for l in linhas]

    def criar_do_canal(self, con, canal_id: int) -> None:
        for d in ETAPAS_DO_CANAL:
            con.execute("INSERT INTO etapa (alvo_tipo, alvo_id, numero, chave, nome, estado) VALUES ('canal', ?, ?, ?, ?, ?)",
                        (canal_id, d.numero, d.chave, d.nome, "pronta" if d.numero == 3 else "bloqueada"))

    def atual(self, video_id: int) -> dict | None:
        """A primeira etapa do vídeo que ainda não terminou (None: todas feitas)."""
        return next((e for e in self.do_video(video_id) if e["estado"] != "concluida"), None)

    def _para_a_tela(self, e: dict, estilo: str, alvo: dict | None = None) -> dict:
        d = POR_CHAVE[e["chave"]]
        return {**e, "rotulo": d.rotulo or str(d.numero), "aprovacao": d.aprovacao, "trabalho": d.trabalho,
                "confirma_voz": d.confirma_voz, "pela_aba": d.pela_aba,
                "disponivel": d.chave in self.executores and self.suportada(d.chave, estilo),
                "pode_manter": bool(alvo) and e["estado"] == "esperando_resposta" and self._tem_resultado(e, alvo)}

    def _tem_resultado(self, etapa: dict, alvo: dict) -> bool:
        """Tarefa 96: a etapa que você aprova e que já entregou o resultado dela (no Ajustes, o vídeo final; nas outras,
        os arquivos que ela entrega), para manter como está sem responder às perguntas."""
        d = POR_CHAVE[etapa["chave"]]
        if not d.aprovacao:
            return False
        pasta = Path(alvo["pasta"])
        try:
            if d.chave == "ajustes":
                return self._tem_video_final(alvo)
        except (OSError, ValueError, KeyError):
            return False
        return bool(d.saidas) and all((pasta / nome).exists() for nome in d.saidas)

    def pode_manter(self, etapa_id: int) -> bool:
        """Tarefa 96: a etapa está parada com perguntas e já tem o resultado pronto."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            alvo = self._alvo(con, etapa)
        return etapa["estado"] == "esperando_resposta" and self._tem_resultado(etapa, alvo)

    def manter(self, etapa_id: int) -> None:
        """Tarefa 96 (13/11, o vídeo 05 do Lupa no Mapa: "falei para não mexer [...] e rodou tudo de novo"): a etapa parou
        com perguntas, e você quer o resultado de agora como está. As perguntas vão para perguntas/ como descartadas, nada
        roda de novo, e a etapa é aprovada (a seguinte é liberada). Responder continua rodando a etapa, como sempre."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            alvo = self._alvo(con, etapa)
            if etapa["estado"] != "esperando_resposta":
                raise EtapaRecusada(f"A etapa {etapa['nome']} não está parada com perguntas.")
            if not self._tem_resultado(etapa, alvo):
                raise EtapaRecusada(f"A etapa {etapa['nome']} ainda não tem um resultado para manter: responda às perguntas.")
            pasta = Path(alvo["pasta"])
            if not self._mudar(con, etapa, "esperando_aprovacao", de=("esperando_resposta",), retomar=0, comentario=None,
                               mensagem=None):
                raise EtapaRecusada("Essas perguntas já foram respondidas.")
            perguntas.descartar(pasta)
            contexto.anexar(pasta, f"{alvo['perfil_nome']} manteve {etapa['nome']} como estava, sem responder às perguntas: "
                                   "nada mudou.")
        self._na_conversa(pasta, etapa, "voce", "Manter como está: as perguntas ficaram sem resposta e nada mudou.",
                          tipo="respostas", etapa=etapa["nome"])
        self.aprovar(etapa_id)

    def _ler(self, con, etapa_id: int) -> dict:
        e = con.execute("SELECT * FROM etapa WHERE id = ?", (etapa_id,)).fetchone()
        if not e:
            raise EtapaRecusada("Etapa não encontrada.", 404)
        return dict(e)

    def _alvo(self, con, etapa: dict) -> dict:
        """O vídeo ou o canal da etapa, com as mesmas chaves (pasta, perfil, canal) para o que serve aos dois."""
        if etapa["alvo_tipo"] != "canal":
            return self._video(con, etapa["alvo_id"])
        c = dict(con.execute(
            "SELECT c.*, n.nome AS nicho_nome, n.perfil_id, p.nome AS perfil_nome FROM canal c JOIN nicho n ON n.id = c.nicho_id"
            " JOIN perfil p ON p.id = n.perfil_id WHERE c.id = ?", (etapa["alvo_id"],)).fetchone())
        return {**c, "canal_id": c["id"], "canal_nome": c["nome"], "canal_pasta": c["pasta"], "titulo": c["nome"]}

    def falhar(self, etapa_id: int, mensagem: str) -> None:
        """A etapa falha com o motivo, fora da fila (a cópia de uma versão de gancho que não deu, por exemplo)."""
        with self.ctx.banco.conexao() as con:
            self._mudar(con, self._ler(con, etapa_id), "falhou", mensagem=mensagem)

    def video(self, video_id: int) -> dict | None:
        """O vídeo com o canal e o perfil (as mesmas chaves que as etapas recebem), ou None."""
        with self.ctx.banco.conexao() as con:
            existe = con.execute("SELECT 1 FROM video WHERE id = ?", (video_id,)).fetchone()
            return self._video(con, video_id) if existe else None

    def _video(self, con, video_id: int) -> dict:
        return dict(con.execute(
            f"SELECT v.*, c.nome AS canal_nome, c.pasta AS canal_pasta, {FORMATO_DO_VIDEO} AS formato,"
            " c.estilo, c.canal_modelo, c.youtube_link AS canal_youtube, n.perfil_id,"
            " c.voz_id, c.voz_nome, c.voz_idioma, c.tipo_imagem, n.nome AS nicho_nome,"
            # 12/11: o visual e a duração do vídeo, se ele tiver os dele; senão, os do canal (como sempre foi)
            " COALESCE(v.tema_proprio, c.tema_mapa) AS tema_mapa, COALESCE(v.duracao_propria, c.duracao_short) AS duracao_short,"
            " c.historia,"  # tarefa 115: o modo história do Atlas 2.0
            # tarefa 121: a narração antes do quadro-chave (a linha da narração tem o número 7)
            f" EXISTS (SELECT 1 FROM etapa e WHERE e.alvo_tipo = 'video' AND e.alvo_id = v.id AND e.chave = 'narracao'"
            f" AND e.numero = {NUMERO_DA_NARRACAO_ANTES}) AS narra_antes,"
            " p.nome AS perfil_nome, p.pasta_estudio AS perfil_estudio"  # tarefa 103: a mídia comum do perfil
            " FROM video v JOIN canal c ON c.id = v.canal_id JOIN nicho n ON n.id = c.nicho_id"
            " JOIN perfil p ON p.id = n.perfil_id WHERE v.id = ?",
            (video_id,)).fetchone())

    # -------------------------------------------------------------- mudanças
    def _mudar(self, con, etapa: dict, estado: str, de: tuple[str, ...] | None = None, **campos) -> bool:
        """Muda o estado. Com `de`, só muda se o estado atual for um deles (dois cliques não mudam duas vezes).
        O aviso para a tela sai depois de gravar."""
        sets = ", ".join(["estado = ?", "atualizada_em = datetime('now')", *(f"{k} = ?" for k in campos)])
        filtro = f" AND estado IN ({', '.join('?' * len(de))})" if de else ""
        cur = con.execute(f"UPDATE etapa SET {sets} WHERE id = ?{filtro}", (estado, *campos.values(), etapa["id"], *(de or ())))
        if not cur.rowcount:
            return False
        aviso = {"id": etapa["id"], "alvo_tipo": etapa["alvo_tipo"], "alvo_id": etapa["alvo_id"],
                 "numero": etapa["numero"], "estado": estado}
        con.depois_de_gravar.append(lambda: self.ctx.eventos.publicar("etapa", aviso))
        return True

    def dar_por_feitas(self, con, video_id: int, ate: int) -> None:
        """Vídeo feito fora do painel (o Short 01): as etapas até `ate` ficam concluídas e a seguinte, pronta."""
        for linha in con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? ORDER BY numero", (video_id,)).fetchall():
            etapa = dict(linha)
            if etapa["numero"] <= ate:
                self._mudar(con, etapa, "concluida")
            elif etapa["numero"] == ate + 1:
                self._mudar(con, etapa, "pronta")

    def criar_do_video(self, con, video_id: int, jeito: str = "pauta", narra_antes: bool = False) -> None:
        for d in etapas_do_jeito(jeito, narra_antes):
            con.execute("INSERT INTO etapa (alvo_tipo, alvo_id, numero, chave, nome, estado) VALUES ('video', ?, ?, ?, ?, ?)",
                        (video_id, d.numero, d.chave, d.nome, "pronta" if d.numero == 6 else "bloqueada"))

    def narra_antes(self, video_id: int) -> bool:
        """Tarefa 121: o vídeo tem a narração antes do quadro-chave (a linha da narração tem o número 7)."""
        with self.ctx.banco.conexao() as con:
            return con.execute("SELECT 1 FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'narracao' "
                               "AND numero = ?", (video_id, NUMERO_DA_NARRACAO_ANTES)).fetchone() is not None

    def narracao_antes_nos_videos_parados(self) -> list[int]:
        """Tarefa 121 (17/11, pedido do Wedson: "quero que já atualize, para que esse vídeo já chegue com essa
        atualização"): o vídeo do Atlas novo que ainda não passou do roteiro (o quadro-chave e a narração nunca rodaram, e
        não há projeto.json) passa para a ordem nova quando o painel abre. Os outros ficam como estão. Devolve os vídeos."""
        trocados = []
        with self.ctx.banco.conexao() as con:
            for (video_id,) in con.execute("SELECT id FROM video WHERE jeito = 'pauta' AND relacao IS NULL").fetchall():
                video = self._video(con, video_id)
                if video["narra_antes"] or not em_modo_historia(video) or (Path(video["pasta"]) / "projeto.json").exists():
                    continue
                linhas = {e["chave"]: dict(e) for e in con.execute(
                    "SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave IN ('quadro-chave', 'narracao')",
                    (video_id,)).fetchall()}
                quadro, narracao = linhas.get("quadro-chave"), linhas.get("narracao")
                if (not quadro or not narracao or quadro["numero"] != 7 or narracao["numero"] != 8
                        or quadro["estado"] not in ("bloqueada", "pronta") or narracao["estado"] != "bloqueada"):
                    continue
                # o número é único por vídeo: a narração passa por um número de passagem
                con.execute("UPDATE etapa SET numero = -8 WHERE id = ?", (narracao["id"],))
                con.execute("UPDATE etapa SET numero = 8, estado = 'bloqueada' WHERE id = ?", (quadro["id"],))
                con.execute("UPDATE etapa SET numero = 7, estado = ? WHERE id = ?", (quadro["estado"], narracao["id"]))
                try:
                    contexto.anexar(Path(video["pasta"]), "Tarefa 121: o vídeo passou para a ordem nova (o roteiro numerado "
                                    "em S01, S02..., a narração e depois o quadro-chave, com o tempo real da voz).")
                except OSError:
                    pass  # a pasta sumiu do disco: a ordem nova vale do mesmo jeito
                trocados.append(video_id)
        return trocados

    def rodar(self, etapa_id: int, voz_confirmada: bool = False) -> int:
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            if POR_CHAVE[etapa["chave"]].confirma_voz and not voz_confirmada:
                raise EtapaRecusada("Confirme a voz da narração antes de rodar.")
            video_da_etapa = self._alvo(con, etapa)
            if etapa["chave"] not in self.executores or not self.suportada(etapa["chave"], video_da_etapa["estilo"]):
                raise EtapaRecusada("Essa etapa chega numa próxima versão do painel.", 400)
            if etapa["chave"] == "metricas" and metricas.ler_publicacao(Path(video_da_etapa["pasta"])).get("decisao") != "validou":
                raise EtapaRecusada(SEM_DECISAO, 400)
            if etapa["estado"] not in ("pronta", "falhou", "desatualizada", "esperando_resposta"):
                raise EtapaRecusada(f"A etapa {etapa['nome']} não pode rodar agora ({etapa['estado'].replace('_', ' ')}).")
            video = self._alvo(con, etapa)
            log = Path(video["pasta"]) / "logs" / f"{etapa['numero']:02d}-{etapa['chave']}-{datetime.now():%Y%m%d-%H%M%S}.log"
            if not self._mudar(con, etapa, "na_fila", de=("pronta", "falhou", "desatualizada", "esperando_resposta"), mensagem=None):
                raise EtapaRecusada(f"A etapa {etapa['nome']} já está na fila.")
            return self.ctx.fila.enfileirar(con, video["perfil_id"], etapa_id, str(log))

    def aprovar(self, etapa_id: int) -> None:
        papel = None  # tarefa 100: o que a aprovação faz no vídeo longo (os takes)
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            if etapa["estado"] != "esperando_aprovacao":
                raise EtapaRecusada(f"A etapa {etapa['nome']} não está esperando aprovação.")
            video = self._alvo(con, etapa)
            pasta = Path(video["pasta"])
            if etapa["chave"] == "ajustes" and not self._tem_video_final(video):
                # a parada foi da conferência da voz no meio do ajuste: as partes estão boas de ouvido; agora remonta
                if not self._mudar(con, etapa, "pronta", de=("esperando_aprovacao",), mensagem=None):
                    raise EtapaRecusada(f"A etapa {etapa['nome']} já foi aprovada.")
                conferencia.aprovar_de_ouvido(pasta)
                contexto.anexar(pasta, f"Narração do ajuste aprovada de ouvido por {video['perfil_nome']}; remontando o vídeo.")
                remontar = True
            else:
                if not self._mudar(con, etapa, "concluida", de=("esperando_aprovacao",), comentario=None):
                    raise EtapaRecusada(f"A etapa {etapa['nome']} já foi aprovada.")
                if (ao_aprovar := self.ao_aprovar.get(etapa["chave"])):
                    ao_aprovar(video, pasta)
                papel = takes.papel(video, etapa)  # tarefa 100: o roteiro do vídeo longo e o take aprovado
                if papel == "roteiro_do_longo":
                    takes.depois_do_roteiro(self, con, video)
                    proxima = None
                elif papel == "take_aprovado":
                    takes.fechar_take(self, con, video)
                    proxima = None
                else:
                    proxima = self._liberar_proxima(con, etapa)
                contexto.anexar(pasta, f"{etapa['nome']} aprovado por {video['perfil_nome']}.")
                remontar = False
        if remontar:
            self.rodar(etapa_id)
        elif papel == "roteiro_do_longo":
            takes.criar(self, video, pasta)
        elif papel == "take_aprovado":
            takes.seguinte(self, video)
        else:
            self._rodar_a_seguinte(proxima, video)
            if (depois := self.depois_de_aprovar.get(etapa["chave"])):  # fora da transação: cria vídeos e os põe na fila
                depois(video, pasta)

    # -------------------------------------------------------------- tarefa 25: o banco de assets do perfil
    def _pasta_do_estudio(self, video: dict) -> Path:
        with self.ctx.banco.conexao() as con:
            return Path(con.execute("SELECT pasta_estudio FROM perfil WHERE id = ?", (video["perfil_id"],)).fetchone()[0])

    def _registrar_no_banco(self, video: dict, registrar) -> None:
        """Depois da montagem (e do ajuste aprovado): o que o vídeo usou entra no banco do perfil, ligado a ele."""
        guardados = banco_de_assets.registrar_o_que_o_video_usou(self._pasta_do_estudio(video), video)
        if guardados:
            registrar(f"Guardados no banco do perfil: {', '.join(guardados[:6])}" + ("..." if len(guardados) > 6 else "") + ".")

    def _registrar_no_banco_ao_aprovar(self, video: dict, pasta: Path) -> None:
        """O ajuste aprovado pode ter trocado imagens: entram também. Nunca derruba o Aprovar."""
        try:
            self._registrar_no_banco(video, lambda _texto: None)
        except Exception as e:  # noqa: BLE001 - o banco de assets é um extra
            contexto.anexar(pasta, f"Aviso: o banco de assets do perfil não recebeu os assets do ajuste ({e}).")

    def _banco_no_pedido(self, video: dict) -> str:
        """As imagens do banco do tipo do canal, para o Claude preferir no quadro-chave e no ajuste do documentário."""
        do_banco = banco_de_assets.imagens_do_banco_do_tipo(self._pasta_do_estudio(video), video["tipo_imagem"])
        if not do_banco:
            return ""
        return ("\nBanco de imagens do perfil (já baixadas do Wikimedia, com a licença conferida, todas do tipo "
                f"{video['tipo_imagem']}). Prefira estas quando servirem à cena, usando o nome exato do arquivo:\n"
                + banco_de_assets.para_o_pedido(do_banco) + "\n")

    def _trazer_do_banco(self, pasta: Path, video: dict, tipo_imagem: str, registrar) -> None:
        """O que já está no banco não é baixado de novo. Se a cópia falhar, o motor baixa como sempre."""
        try:
            trazidas = banco_de_assets.trazer_para_o_documentario(pasta, self._pasta_do_estudio(video), tipo_imagem)
        except OSError as e:
            registrar(f"Aviso: não consegui trazer as imagens do banco do perfil ({e}); o motor baixa do Wikimedia.")
            return
        if trazidas:
            registrar(f"Do banco do perfil, sem baixar de novo: {', '.join(trazidas[:6])}.")

    def _aprovar_skill(self, video: dict, pasta: Path) -> None:
        canal, rotulo = Path(video["canal_pasta"]), f"{video['numero']:02d} - {video['titulo']}"
        versao = skill_do_canal.aplicar(canal, video["canal_nome"], pasta, rotulo)
        contexto.anexar(canal, f"Skill do canal versão {versao} aprovada por {video['perfil_nome']}, a partir do vídeo {rotulo}.")

    def _etapa_do_video(self, con, video_id: int, chave: str) -> dict:
        linha = con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = ?", (video_id, chave)).fetchone()
        if not linha:
            raise EtapaRecusada("Vídeo não encontrado.", 404)
        return dict(linha)

    def pode_decidir(self, video_id: int) -> bool:
        with self.ctx.banco.conexao() as con:
            return self._etapa_do_video(con, video_id, "metricas")["estado"] in ESTADOS_DE_DECIDIR

    def decidir(self, video_id: int, validou: bool, porque: str) -> None:
        """A decisão da etapa 12. Validou: o Claude propõe a skill do canal (entra na fila). Não validou: a etapa conclui."""
        with self.ctx.banco.conexao() as con:
            etapa = self._etapa_do_video(con, video_id, "metricas")
            if etapa["estado"] not in ESTADOS_DE_DECIDIR:
                raise EtapaRecusada("A etapa 12 ainda não está pronta ou já está trabalhando numa proposta.")
            video = self._video(con, video_id)
            pasta = Path(video["pasta"])
            metricas.gravar_publicacao(pasta, decisao="validou" if validou else "nao_validou", porque=porque,
                                       decidido_em=datetime.now().isoformat(timespec="minutes"))
            contexto.anexar(pasta, f"Decisão de {video['perfil_nome']} na etapa 12: {'validou' if validou else 'não validou'}. {porque}")
            if validou:
                self._mudar(con, etapa, "pronta", comentario=None, mensagem=None)
            else:
                self._mudar(con, etapa, "concluida", mensagem=f"Não validou: {porque}".strip())
        if validou:
            self.rodar(etapa["id"])

    def descartar_proposta(self, video_id: int) -> None:
        with self.ctx.banco.conexao() as con:
            etapa = self._etapa_do_video(con, video_id, "metricas")
            if etapa["estado"] != "esperando_aprovacao":
                raise EtapaRecusada("Não há proposta de skill esperando a sua aprovação.")
            pasta = Path(self._video(con, video_id)["pasta"])
            if not self._mudar(con, etapa, "concluida", de=("esperando_aprovacao",), mensagem="Proposta descartada; a skill ficou como estava."):
                raise EtapaRecusada("A proposta já foi decidida.")
            skill_do_canal.descartar(pasta)
            contexto.anexar(pasta, "Proposta de skill do canal descartada.")

    @staticmethod
    def _tem_video_final(video: dict) -> bool:
        pasta = Path(video["pasta"])
        if video.get("jeito") == "material":
            try:
                return roteiro_de_edicao.video_final(pasta).final.exists()
            except roteiro_de_edicao.RoteiroInvalido:
                return False  # roteiro quebrado: a etapa roda de novo e mostra o erro
        if takes.e_o_longo(video):  # tarefa 100e: o vídeo longo, juntado dos takes
            return (pasta / nome_do_mp4(video)).exists()
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        return (pasta / projeto["arquivo_saida"]).exists()

    def _rodar_a_seguinte(self, proxima: dict | None, video: dict) -> None:
        """A etapa seguinte entra na fila sozinha, se já roda no painel e não pede a confirmação da voz."""
        definicao = POR_CHAVE[proxima["chave"]] if proxima else None
        if (proxima and proxima["chave"] in self.executores and self.suportada(proxima["chave"], video["estilo"])
                and not definicao.confirma_voz and not definicao.pela_aba and definicao.roda_sozinha):
            self.rodar(proxima["id"])

    def reprovar(self, etapa_id: int, comentario: str) -> None:
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            if etapa["estado"] != "esperando_aprovacao":
                raise EtapaRecusada(f"A etapa {etapa['nome']} não está esperando aprovação.")
            if not self._mudar(con, etapa, "pronta", de=("esperando_aprovacao",), comentario=comentario):
                raise EtapaRecusada(f"A etapa {etapa['nome']} não está mais esperando aprovação.")
            pasta = Path(self._alvo(con, etapa)["pasta"])
            correcao_das_cenas.descartar(pasta)  # tarefa 122i: o reprovado refaz pelo comentário, não pela correção pendente
            contexto.anexar(pasta, f"{etapa['nome']} reprovado. O que mudar: {comentario}")
        self._na_conversa(pasta, etapa, "voce", comentario, tipo="pedido", etapa=etapa["nome"])
        if POR_CHAVE[etapa["chave"]].refaz_ao_reprovar:
            self.rodar(etapa_id)  # o pedido de ajuste já entra na fila

    def corrigivel(self, etapa: dict) -> bool:
        """A etapa aceita agora um pedido de correção em texto (Conversa): esperando aprovação ou já feita."""
        d = POR_CHAVE[etapa["chave"]]
        if d.sem_pedido or not etapa.get("disponivel", True):
            return False
        return etapa["estado"] == "esperando_aprovacao" or (
            etapa["estado"] in ("concluida", "desatualizada", "falhou") and not d.pela_aba)

    def pedir_correcao(self, etapa_id: int, comentario: str) -> str:
        """O pedido de correção da Conversa: reprova a etapa que espera aprovação ou refaz a que já foi feita, sempre
        com o pedido junto (uma rodada só). Devolve o aviso para a conversa."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            estilo = self._alvo(con, etapa)["estilo"]
        d = POR_CHAVE[etapa["chave"]]
        if d.sem_pedido:
            raise EtapaRecusada(d.sem_pedido)
        if not self.corrigivel(self._para_a_tela(etapa, estilo)):
            raise EtapaRecusada(f"{etapa['nome']} não recebe pedido de correção agora ({etapa['estado'].replace('_', ' ')}).")
        if etapa["estado"] == "esperando_aprovacao":
            self.reprovar(etapa_id, comentario)
            if not d.refaz_ao_reprovar:
                try:
                    self.rodar(etapa_id)
                except EtapaRecusada as e:
                    return f"Pedido anotado, mas {etapa['nome']} não rodou: {e.mensagem}"
        else:
            self.refazer(etapa_id, comentario)
            return (f"Pedido enviado: {etapa['nome']} voltou para a fila com a sua correção. A versão anterior ficou em "
                    "versoes/, e as etapas seguintes vão precisar rodar de novo.")
        return f"Pedido enviado: {etapa['nome']} voltou para a fila com a sua correção."

    def _na_conversa(self, pasta: Path, de: dict, quem: str, texto: str, **extra) -> None:
        """A mensagem aparece na Conversa do vídeo ou do canal da etapa `de` (tarefa 26). Nunca derruba a etapa."""
        if mensagens.acrescentar(pasta, quem, texto, **extra):
            self.ctx.eventos.publicar("conversa", {"alvo": "canais" if de["alvo_tipo"] == "canal" else "videos", "id": de["alvo_id"]})

    def perguntas_da_etapa(self, etapa_id: int) -> perguntas.Perguntas:
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            pasta = Path(self._alvo(con, etapa)["pasta"])
        if etapa["estado"] != "esperando_resposta":
            raise EtapaRecusada(f"A etapa {etapa['nome']} não tem perguntas esperando resposta.", 404)
        try:
            pendentes = perguntas.pendentes(pasta, guardar_invalido=False)  # só olhar não mexe no arquivo
        except perguntas.PerguntasInvalidas as e:
            raise EtapaRecusada(str(e) + " Rode a etapa de novo.", 400) from e
        if pendentes is None:
            raise EtapaRecusada("O arquivo de perguntas sumiu da pasta. Rode a etapa de novo.", 404)
        return pendentes

    def responder(self, etapa_id: int, respostas: dict[str, str], aceitar_recomendacoes: bool) -> int:
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            video = self._alvo(con, etapa)
        pasta = Path(video["pasta"])
        try:
            pendentes = perguntas.pendentes(pasta, guardar_invalido=False)
        except perguntas.PerguntasInvalidas as e:
            raise EtapaRecusada(str(e) + " Rode a etapa de novo.", 400) from e
        if etapa["estado"] != "esperando_resposta" or pendentes is None:
            raise EtapaRecusada("Essas perguntas já foram respondidas (ou o arquivo sumiu). Se precisar, rode a etapa de novo.")
        if aceitar_recomendacoes:
            respostas = {p.id: respostas.get(p.id) or p.recomendacao for p in pendentes.perguntas}
        faltando = [p.id for p in pendentes.perguntas if not (respostas.get(p.id) or "").strip()]
        if faltando:
            raise EtapaRecusada(f"Faltou responder: {', '.join(faltando)}.", 400)
        respostas = {p.id: respostas[p.id].strip() for p in pendentes.perguntas}
        with self.ctx.banco.conexao() as con:
            # primeiro trava o estado: dois cliques não mexem no arquivo duas vezes
            if not self._mudar(con, etapa, "pronta", de=("esperando_resposta",), retomar=1):
                raise EtapaRecusada("Essas perguntas já foram respondidas.")
            perguntas.guardar_respostas(pasta, pendentes, respostas)
            contexto.anexar(pasta, f"Respostas de {video['perfil_nome']}: " +
                            "; ".join(f"{p.titulo}: {respostas[p.id]}" for p in pendentes.perguntas))
        self._na_conversa(pasta, etapa, "voce", "\n".join(f"{p.id}. {p.titulo}: {respostas[p.id]}"
                                                                for p in pendentes.perguntas), tipo="respostas", etapa=etapa["nome"])
        return self.rodar(etapa_id)

    def refazer(self, etapa_id: int, comentario: str | None = None) -> int | None:
        """Guarda a versão atual e roda de novo. Com `comentario` (pedido pela Conversa), a etapa refaz já com ele."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            if etapa["estado"] not in ("concluida", "esperando_aprovacao", "falhou", "desatualizada", "esperando_resposta"):
                raise EtapaRecusada(f"A etapa {etapa['nome']} não pode ser refeita agora.")
            pasta = Path(self._alvo(con, etapa)["pasta"])
            seguintes = [dict(s) for s in con.execute("SELECT * FROM etapa WHERE alvo_tipo = ? AND alvo_id = ? AND numero > ?",
                                                      (etapa["alvo_tipo"], etapa["alvo_id"], etapa["numero"])).fetchall()]
            rodando = next((s for s in seguintes if s["estado"] == "rodando"), None)
            if rodando:
                raise EtapaRecusada(f"Espere a etapa {rodando['nome']} terminar antes de refazer {etapa['nome']}.")
            if etapa["chave"] == "narracao" and narra_antes_do_quadro(etapa):  # tarefa 121: o quadro-chave aprovado fica
                seguintes = [s for s in seguintes if s["chave"] != "quadro-chave" or s["estado"] != "concluida"]
            self._guardar_versao(pasta, etapa)
            correcao_das_cenas.descartar(pasta)  # tarefa 122i: refazer é o quadro-chave inteiro, não a correção pendente
            self._invalidar_seguintes(con, seguintes)
            con.execute("UPDATE etapa SET versao = versao + 1 WHERE id = ?", (etapa_id,))
            self._mudar(con, etapa, "pronta", **({"comentario": comentario} if comentario else {}))
            if etapa["chave"] == "narracao":  # tarefa 45: a narração refeita espera a sua aprovação antes da montagem
                marcar_narracao_refeita(pasta, None)
            contexto.anexar(pasta, f"{etapa['nome']} mandado refazer; a versão anterior foi guardada em versoes/."
                            + (f" O que mudar: {comentario}" if comentario else ""))
        if comentario:
            self._na_conversa(pasta, etapa, "voce", comentario, tipo="pedido", etapa=etapa["nome"])
        if POR_CHAVE[etapa["chave"]].confirma_voz:
            return None  # a narração espera você confirmar a voz de novo
        return self.rodar(etapa_id)

    def roteiro_a_mao(self, video_id: int, texto: str) -> None:
        """Pedido do Wedson em 08/11: o roteiro escrito ou corrigido na tela. O anterior vai para versoes/, o Roteiro volta
        a esperar a sua aprovação e o que veio depois dele (feito com o roteiro antigo) fica para rodar de novo."""
        texto = texto.strip()
        if not texto:
            raise EtapaRecusada("O roteiro está vazio.", 400)
        with self.ctx.banco.conexao() as con:
            etapa = self._etapa_do_video(con, video_id, "roteiro")
            if etapa["estado"] in ("na_fila", "rodando", "esperando_conta"):
                raise EtapaRecusada("O Claude está trabalhando no roteiro agora. Espere terminar (ou tire da fila) para editar.")
            video = self._video(con, video_id)
            pasta = Path(video["pasta"])
            seguintes = [dict(s) for s in con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero > ?",
                                                      (video_id, etapa["numero"])).fetchall()]
            if (rodando := next((s for s in seguintes if s["estado"] == "rodando"), None)):  # antes de mexer em arquivo:
                raise EtapaRecusada(f"Espere a etapa {rodando['nome']} terminar antes de mudar o roteiro.")  # (Short 03, 09/11)
            if (pasta / "roteiro.md").exists():
                self._guardar_versao(pasta, etapa)
            (pasta / "roteiro.md").write_text(texto + "\n", encoding="utf-8")
            self._invalidar_seguintes(con, seguintes)
            repetidos = repeticao.repetido_no_roteiro(texto)
            self._mudar(con, etapa, "esperando_aprovacao", comentario=None, retomar=0,
                        mensagem="Roteiro escrito à mão: confira e aprove para seguir." +
                                 (f" Atenção, ele repete: {repeticao.resumo(repetidos)}." if repetidos else ""))
            contexto.anexar(pasta, f"Roteiro escrito à mão por {video['perfil_nome']}, na tela; o anterior ficou em versoes/.")

    def _invalidar_seguintes(self, con, seguintes: list[dict]) -> None:
        """O que veio depois foi feito com a saída velha: concluídas ficam desatualizadas, as outras voltam a bloqueadas.
        18/11 (o vídeo 06 do Lupa no Mapa; pedido do Wedson: "quando eu trocar, ele use o meu, sem gerar conflitos com o
        antigo"): a conversa do Claude guardada para continuar (a parada no meio, as perguntas, o limite da conta) era da
        saída velha; a etapa refeita começa do zero."""
        for seguinte in seguintes:
            if seguinte["estado"] in ("concluida", "esperando_aprovacao"):
                self._mudar(con, seguinte, "desatualizada", retomar=0, sessao=None)
            elif seguinte["estado"] in ("pronta", "falhou", "na_fila", "esperando_resposta", "esperando_conta"):
                for item in con.execute("SELECT id FROM item_fila WHERE etapa_id = ? AND estado = 'na_fila'",
                                        (seguinte["id"],)).fetchall():
                    self.ctx.fila.remover(con, item["id"])  # rodaria com a saída velha desta etapa
                self._mudar(con, seguinte, "bloqueada", retomar=0, sessao=None)
            elif seguinte["retomar"] or seguinte["sessao"]:  # a bloqueada ou a desatualizada que guardava a conversa velha
                con.execute("UPDATE etapa SET retomar = 0, sessao = NULL WHERE id = ?", (seguinte["id"],))

    def confirmar_voz(self, etapa_id: int, voz: dict) -> int:
        """Grava a voz escolhida no projeto e põe a narração na fila."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            video = self._video(con, etapa["alvo_id"])
        if not POR_CHAVE[etapa["chave"]].confirma_voz:
            raise EtapaRecusada("Esta etapa não usa voz.", 400)
        if etapa["estado"] not in ("pronta", "falhou", "desatualizada"):
            raise EtapaRecusada(f"A etapa {etapa['nome']} não pode rodar agora ({etapa['estado'].replace('_', ' ')}).")
        arquivo = Path(video["pasta"]) / "projeto.json"
        if video.get("narra_antes"):  # tarefa 121: o projeto da narração vem do roteiro numerado
            self._projeto_da_narracao(video)
        if not arquivo.exists():
            raise EtapaRecusada("Falta o projeto de cenas. Refaça o quadro-chave.", 400)
        projeto = json.loads(arquivo.read_text(encoding="utf-8"))
        projeto["voz"] = {**projeto.get("voz", {}), "perfil": voz["id"], "nome": voz["nome"], "idioma": IDIOMA_DA_NARRACAO}
        arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        contexto.anexar(Path(video["pasta"]), f"Voz da narração confirmada: {voz['nome']}.")
        return self.rodar(etapa_id, voz_confirmada=True)

    def _parte_que_pode_refazer(self, con, video_id: int, cena: str) -> tuple[dict, Path, list[dict]]:
        """A etapa da narração, a pasta e as etapas seguintes, se dá para refazer a parte agora; senão, EtapaRecusada."""
        etapa = dict(con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'narracao'",
                                 (video_id,)).fetchone() or {})
        if not etapa:
            raise EtapaRecusada("Vídeo não encontrado.", 404)
        if etapa["estado"] not in ("concluida", "falhou", "desatualizada", "esperando_aprovacao"):
            raise EtapaRecusada("Espere a narração terminar para refazer uma parte.")
        pasta = Path(self._video(con, video_id)["pasta"])
        audio = pasta / "audio" / f"{cena}.wav"
        if "/" in cena or "\\" in cena or not audio.exists():
            raise EtapaRecusada(f"Não achei a narração da cena {cena}.", 404)
        seguintes = [dict(s) for s in con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero > ?",
                                                  (video_id, etapa["numero"])).fetchall()]
        if (rodando := next((s for s in seguintes if s["estado"] == "rodando"), None)):
            raise EtapaRecusada(f"Espere a etapa {rodando['nome']} terminar antes de refazer a narração.")
        if narra_antes_do_quadro(etapa):  # tarefa 121: o quadro-chave segue a palavra, não o segundo: só a montagem refaz
            seguintes = [s for s in seguintes if s["chave"] != "quadro-chave" or s["estado"] != "concluida"]
        return etapa, pasta, seguintes

    def trocar_fala_da_narracao(self, video_id: int, cena: str, fala: str) -> dict:
        """Pedido do Wedson (09/11): trocar a frase de uma parte na aba Narração. Muda a fala, a legenda (que guarda os
        algarismos) e o trecho do roteiro, sem voltar o roteiro para a aprovação, e narra de novo só aquela parte. Avisa
        o desenho que entrava na palavra trocada. Devolve {"item", "roteiro", "avisos"}."""
        fala = " ".join(fala.split())
        if not fala:
            raise EtapaRecusada("Escreva a frase que a voz deve ler.", 400)
        with self.ctx.banco.conexao() as con:
            _etapa, pasta, _seguintes = self._parte_que_pode_refazer(con, video_id, cena)
            quem = self._video(con, video_id)["perfil_nome"]
        arquivo = pasta / "projeto.json"
        projeto = json.loads(arquivo.read_text(encoding="utf-8"))
        avisos: list[str] = []
        if "secoes" in projeto:  # o documentário narra por seção, com o texto em narracao/
            secao = next((s for s in projeto["secoes"] if s["id"] == cena), None)
            if secao is None:
                raise EtapaRecusada(f"Não achei a seção {cena} no projeto.", 404)
            texto_da_secao = pasta / secao["texto"]
            antiga = texto_da_secao.read_text(encoding="utf-8").strip()
        else:
            dados = next((c for c in projeto["cenas"] if c["id"] == cena), None)
            if dados is None:
                raise EtapaRecusada(f"Não achei a cena {cena} no projeto.", 404)
            antiga = dados.get("fala") or dados["texto"]
        if fala == " ".join(antiga.split()):
            raise EtapaRecusada("A frase está igual. Para narrar de novo sem mudar nada, use Refazer esta parte.", 400)
        guardar = self._pasta_de_versao(pasta, f"08-fala-{cena}")
        for nome in ("projeto.json", "roteiro.md"):
            if (pasta / nome).exists():
                shutil.copy2(pasta / nome, guardar / nome)
        if "secoes" in projeto:
            shutil.copy2(texto_da_secao, guardar / texto_da_secao.name)
            texto_da_secao.write_text(fala + "\n", encoding="utf-8")
        else:
            dados["texto"] = troca_de_fala.texto_novo(dados["texto"], antiga, fala)
            dados["fala"] = fala
            arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            avisos = troca_de_fala.avisos_de_sincronia(projeto, cena)
        roteiro = pasta / "roteiro.md"
        novo = troca_de_fala.trocar_no_roteiro(roteiro.read_text(encoding="utf-8"), antiga, fala) if roteiro.exists() else None
        if novo is not None:
            roteiro.write_text(novo, encoding="utf-8")
        contexto.anexar(pasta, f"Frase da cena {cena} trocada por {quem} na aba Narração: “{antiga}” virou “{fala}”. "
                               + ("O roteiro mudou no mesmo trecho." if novo is not None else
                                  "O trecho não foi achado no roteiro, que ficou como estava.")
                               + f" Os arquivos anteriores ficaram em versoes/{guardar.name}.")
        return {"item": self.refazer_parte_da_narracao(video_id, cena), "roteiro": novo is not None, "avisos": avisos}

    def refazer_parte_da_narracao(self, video_id: int, cena: str) -> int:
        """Gera de novo só a narração de uma cena: as outras partes ficam como estão."""
        with self.ctx.banco.conexao() as con:
            etapa, pasta, seguintes = self._parte_que_pode_refazer(con, video_id, cena)
            marcar_narracao_refeita(pasta, cena)  # tarefa 45: no fim, ela espera a sua aprovação antes da montagem
            self._guardar_partes(pasta, [cena], f"08-narracao-{cena}")
            self._invalidar_seguintes(con, seguintes)
            self._mudar(con, etapa, "pronta")
            contexto.anexar(pasta, f"Narração da cena {cena} mandada refazer; a anterior foi guardada em versoes/.")
        return self.rodar(etapa["id"], voz_confirmada=True)

    def corrigir_cenas(self, video_id: int, cenas: list[str], comentario: str) -> int:
        """Tarefa 122i: o quadro-chave roda de novo só para corrigir as cenas escolhidas (ver correcao_das_cenas). O que
        veio depois espera, menos a narração já feita: a fala das cenas não muda."""
        with self.ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'quadro-chave'",
                                (video_id,)).fetchone()
            if not linha:
                raise EtapaRecusada("Este vídeo não tem a etapa Quadro-chave.", 404)
            etapa = dict(linha)
            if etapa["estado"] not in ("concluida", "esperando_aprovacao", "desatualizada"):
                raise EtapaRecusada("O quadro-chave ainda não terminou: corrija as cenas depois que ele ficar pronto.")
            video = self._alvo(con, etapa)
            pasta = Path(video["pasta"])
            try:
                ids = [c.get("id") for c in json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))["cenas"]]
            except (OSError, ValueError, KeyError, TypeError) as e:
                raise EtapaRecusada("Não achei o projeto de cenas deste vídeo. Refaça o quadro-chave.") from e
            fora = [c for c in cenas if c not in ids]
            if fora:
                raise EtapaRecusada(f"O projeto não tem a cena {', '.join(fora)}.", 400)
            escolhidas = [c for c in ids if c in cenas]  # na ordem do vídeo, sem repetir
            seguintes = [dict(s) for s in con.execute("SELECT * FROM etapa WHERE alvo_tipo = ? AND alvo_id = ? AND numero > ?",
                                                      (etapa["alvo_tipo"], etapa["alvo_id"], etapa["numero"])).fetchall()]
            if (rodando := next((s for s in seguintes if s["estado"] == "rodando"), None)):
                raise EtapaRecusada(f"Espere a etapa {rodando['nome']} terminar antes de corrigir as cenas.")
            seguintes = [s for s in seguintes if s["chave"] != "narracao" or s["estado"] not in ("concluida", "esperando_aprovacao")]
            problemas = [p for p in revisao_dos_quadros.ler(pasta)["problemas"] if p["cena"] in escolhidas]
            correcao_das_cenas.pedir(pasta, escolhidas, comentario, problemas)
            self._invalidar_seguintes(con, seguintes)
            con.execute("UPDATE etapa SET versao = versao + 1 WHERE id = ?", (etapa["id"],))
            self._mudar(con, etapa, "pronta")
            contexto.anexar(pasta, f"Quadro-chave: mandadas corrigir só as cenas {', '.join(escolhidas)}"
                            + (f" ({comentario})" if comentario else "") + "; o resto do projeto fica como está.")
        return self.rodar(etapa["id"])

    def _corrigir_as_cenas(self, etapa: dict, video: dict, pedido: dict, registrar) -> str | None:
        """Tarefa 122i: o modo de correção do quadro-chave. O Claude recebe só as cenas escolhidas, a trava leva só elas
        (sem a fala) para o projeto de antes, e a revisão do motor mede de novo e desenha os quadros. Se a correção não
        servir, o projeto e os quadros voltam como estavam."""
        pasta = Path(video["pasta"])
        arquivo = pasta / "projeto.json"
        for nome in POR_CHAVE[etapa["chave"]].saidas:  # o rodar guardou em versoes/: a correção parte do que existia
            if not (pasta / nome).exists() and (guardado := self._ultima_versao(pasta, etapa, nome)) is not None:
                (shutil.copytree if guardado.is_dir() else shutil.copy2)(guardado, pasta / nome)
        try:
            antes = json.loads(arquivo.read_text(encoding="utf-8"))
            antes["cenas"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            correcao_das_cenas.descartar(pasta)
            raise FalhaDaEtapa("Não achei o projeto de cenas para corrigir. Refaça o quadro-chave.") from e
        cenas, sessao = pedido["cenas"], etapa.get("sessao")
        lista = ", ".join(cenas)
        quadros_antes = {p.name: p.read_bytes() for p in (pasta / "quadro-chave").glob("*.png")}

        def voltar(motivo: str):
            arquivo.write_text(json.dumps(antes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            for nome, dados in quadros_antes.items():
                (pasta / "quadro-chave" / nome).write_bytes(dados)
            correcao_das_cenas.descartar(pasta)
            contexto.anexar(pasta, f"A correção das cenas {lista} não serviu ({motivo}); o projeto voltou como estava.")
            raise PrecisaOuvir(f"A correção das cenas {lista} não serviu ({motivo}). O projeto voltou como estava: aprove "
                               "assim ou peça a correção de novo.", sessao=sessao)

        registrar(f"Corrigindo só as cenas {lista}; o resto do projeto fica como está.")
        relatorio = revisao_dos_quadros.ler(pasta)
        problemas = "\n".join(f"- [{p.get('cena')}, {p.get('de')} s] {p.get('texto')}" for p in pedido["problemas"])
        if pedido["comentario"]:
            problemas += f"\n- O que {video['perfil_nome']} viu: {pedido['comentario']}"
        quadros = "\n".join(f"- quadro-chave/revisao/{q['nome']} ({q['cena']}, {q['segundo']} s)"
                            for q in relatorio["quadros"] if q.get("cena") in cenas)
        texto = (PEDIDOS / "correcao-das-cenas.md").read_text(encoding="utf-8").format(
            cenas=lista, problemas=problemas or "- nada medido: olhe os quadros e corrija o que estiver errado.",
            quadros=quadros or "- (sem quadros soltos: as folhas estão em quadro-chave/revisao)")
        if not sessao:  # sem a conversa do quadro-chave, a referência do motor vai junto
            texto += "\n\n---\n\n" + REFERENCIA_DO_MAPA.read_text(encoding="utf-8")
        resultado = self.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                       sessao=sessao), video["perfil_id"], registrar)
        if not resultado.ok:
            voltar(resultado.mensagem or "o Claude terminou com erro")
        sessao = resultado.sessao or sessao
        try:
            depois = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            depois = {}
        corrigido, desfeito = correcao_das_cenas.travar(antes, depois, cenas)
        if desfeito:
            registrar("A trava desfez o que mudou fora do pedido: " + "; ".join(desfeito) + ".")
        if corrigido == antes:
            voltar("o Claude não mudou nada nas cenas escolhidas")
        arquivo.write_text(json.dumps(corrigido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            self._completar_o_projeto(arquivo, video, registrar, antes=antes)
        except (ProjetoInvalido, FaltaramOsDesenhos) as e:
            voltar(str(e))
        restam = self._relatorio_do_desenho(pasta, registrar).get("problemas") or []
        motor = self.ctx.motores.rodar("mapa", pasta, ["--quadros", INSTANTES_DO_QUADRO_CHAVE], self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        correcao_das_cenas.descartar(pasta)
        contexto.anexar(pasta, f"Quadro-chave: corrigidas só as cenas {lista}"
                        + (f"; a trava desfez {'; '.join(desfeito)}" if desfeito else "") + ".")
        if restam:
            raise PrecisaOuvir(f"Cenas {lista} corrigidas. A conferência do desenho ainda acha {len(restam)} problema(s): "
                               + "; ".join(f"[{p.get('cena')}] {p.get('texto')}" for p in restam[:6])
                               + ". Veja os quadros marcados na aba Quadro-chave. Aprove assim ou peça outra correção.",
                               sessao=sessao)
        registrar("Cenas corrigidas; esperando a sua aprovação.")
        return sessao

    @staticmethod
    def _resumo_do_material(itens: list[dict]) -> str:
        """O material medido, uma linha por arquivo, para o pedido da decupagem."""
        def tempo(s: float | None) -> str:
            return f"{round(s) // 60}:{round(s) % 60:02d}" if s else "sem duração"  # arredonda antes: nada de "1:60"
        linhas = []
        for item in itens:
            partes = ["foto" if item["tipo"] == "fotos" else tempo(item.get("duracao"))]
            if item.get("largura"):
                partes.append(f"{item['largura']}x{item['altura']}")
            if item.get("fala"):
                partes.append(f"com fala ({item['palavras']} palavras)")
            linhas.append(f"- {item['tipo']}/{item['nome']}: {', '.join(partes)}")
        return "\n".join(linhas)

    @staticmethod
    def _ultima_versao(pasta: Path, etapa: dict, nome: str) -> Path | None:
        """O arquivo que a última rodada desta etapa deixou em versoes/ (o `_guardar_versao` move antes de rodar)."""
        guardados = sorted((pasta / "versoes").glob(f"{etapa['numero']:02d}-{etapa['chave']}-v*/{nome}"),
                           key=lambda p: p.stat().st_mtime)
        return guardados[-1] if guardados else None

    def _guardar_versao(self, pasta: Path, etapa: dict) -> None:
        destino = pasta / "versoes" / f"{etapa['numero']:02d}-{etapa['chave']}-v{etapa['versao']}-{datetime.now():%Y%m%d-%H%M%S}"
        for nome in POR_CHAVE[etapa["chave"]].saidas:
            if (pasta / nome).exists():
                destino.mkdir(parents=True, exist_ok=True)
                if nome == "projeto.json" and narra_antes_do_quadro(etapa):  # tarefa 121: as cenas narradas ficam
                    shutil.copy2(pasta / nome, destino / nome)
                else:
                    shutil.move(str(pasta / nome), str(destino / nome))

    def _liberar_proxima(self, con, etapa: dict) -> None:
        proxima = con.execute("SELECT * FROM etapa WHERE alvo_tipo = ? AND alvo_id = ? AND numero = ?",
                              (etapa["alvo_tipo"], etapa["alvo_id"], etapa["numero"] + 1)).fetchone()
        if narra_antes_do_quadro(etapa) and proxima and proxima["chave"] == "quadro-chave" and proxima["estado"] == "concluida":
            # tarefa 121: a narração refeita depois do quadro-chave aprovado segue direto para a montagem
            proxima = con.execute("SELECT * FROM etapa WHERE alvo_tipo = ? AND alvo_id = ? AND numero = ?",
                                  (etapa["alvo_tipo"], etapa["alvo_id"], etapa["numero"] + 2)).fetchone()
        if proxima and proxima["estado"] in ("bloqueada", "desatualizada"):
            self._mudar(con, dict(proxima), "pronta")
            return dict(proxima)
        return None

    def remover_da_fila(self, item_id: int) -> None:
        with self.ctx.banco.conexao() as con:
            item = con.execute("SELECT * FROM item_fila WHERE id = ?", (item_id,)).fetchone()
            if not item:
                raise EtapaRecusada("Item não encontrado na fila.", 404)
            if self.ctx.fila.tirar_da_linha(con, item_id):
                return  # o bloco já tinha terminado: sai só da linha do tempo, a etapa fica como está
            if not self.ctx.fila.remover(con, item_id):
                raise EtapaRecusada("Esse bloco está rodando: espere terminar para tirar da Fila.")
            self._mudar(con, self._ler(con, item["etapa_id"]), "pronta", de=("na_fila",))

    # -------------------------------------------------------------- execução (na linha da fila)
    def executar_item(self, item: dict, cancelado: Callable[[], bool] = lambda: False) -> bool:
        """Roda o item na linha da fila. Erro nenhum deixa a etapa presa em "rodando"."""
        try:
            return self._executar_item(item, cancelado)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc(file=sys.stderr)
            with self.ctx.banco.conexao() as con:
                self._mudar(con, self._ler(con, item["etapa_id"]), "falhou", de=("rodando", "na_fila"),
                            mensagem=f"Erro inesperado: {e}")
            return False
        finally:
            self._anotar_conversa(item["etapa_id"])

    def _anotar_conversa(self, etapa_id: int) -> None:
        """O que a Conversa deixou para o CONTEXTO.md enquanto a etapa rodava entra agora. Nunca derruba a fila."""
        try:
            with self.ctx.banco.conexao() as con:
                pasta = Path(self._alvo(con, self._ler(con, etapa_id))["pasta"])
            mensagens.anotar_pendentes(pasta)
        except Exception:  # noqa: BLE001 - a etapa sumiu no meio: não há o que anotar
            pass

    def _registrador(self, arq, item: dict) -> Callable[[str], None]:
        """Cada linha vai para o arquivo de log na hora e para a tela (o evento "log" do item)."""
        def registrar(texto: str) -> None:
            arq.write(f"[{datetime.now():%H:%M:%S}] {texto}\n")
            arq.flush()
            self.ctx.eventos.publicar("log", {"item": item["id"], "texto": texto})
        return registrar

    def _executar_item(self, item: dict, cancelado: Callable[[], bool]) -> bool:
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, item["etapa_id"])
            video = self._alvo(con, etapa)
            if not self._mudar(con, etapa, "rodando", de=("na_fila",)):
                return False  # saiu da fila antes de começar
        if not etapa["retomar"] and POR_CHAVE[etapa["chave"]].guardar_ao_rodar:
            self._guardar_versao(Path(video["pasta"]), etapa)  # rodar de novo nunca aceita a saída anterior
        self._progresso = lambda ev: self.ctx.eventos.publicar("progresso", {
            "item": item["id"], **{k: ev[k] for k in ("fase", "feito", "total", "falta_s") if k in ev}})
        log_path = Path(item["log"])
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as arq:
            registrar = self._registrador(arq, item)
            registrar(f"Começando: {etapa['nome']} de {video['titulo']}")
            esforco = ESFORCO_DA_ETAPA.set(esforco_da_etapa(etapa["chave"]))  # tarefa 66: vale para todo Claude da etapa
            qual = ETAPA_DO_USO.set(etapa["chave"])  # 12/11: o uso de todo Claude da etapa é anotado nela
            try:
                try:
                    sessao = self.executores[etapa["chave"]](etapa, video, registrar)
                finally:
                    ESFORCO_DA_ETAPA.reset(esforco)
                    ETAPA_DO_USO.reset(qual)
                if cancelado():
                    registrar("Interrompido: o painel foi fechado. A etapa volta para a fila na próxima abertura.")
                    return False
            except PrecisaOuvir as e:
                registrar(str(e))
                with self.ctx.banco.conexao() as con:
                    # retomar volta a 0: a etapa terminou (com aviso); reprovar depois começa do pedido, não das respostas
                    self._mudar(con, etapa, "esperando_aprovacao", mensagem=str(e), retomar=0,
                                **({"sessao": e.sessao} if e.sessao else {}))
                return True
            except EsperandoConta as e:
                registrar(e.mensagem + " A etapa volta sozinha quando uma conta liberar.")
                with self.ctx.banco.conexao() as con:
                    # com respostas ainda por ler (retomar 1), continua assim; senão, retoma depois do limite (2)
                    self._mudar(con, etapa, "esperando_conta", mensagem=e.mensagem, sessao=e.sessao,
                                retomar=etapa["retomar"] if etapa["retomar"] == 1 else (2 if e.sessao else 0))
                return True
            except ClaudePerguntou as e:
                if cancelado():
                    return False
                registrar(f"O Claude fez {e.quantas} pergunta(s) e está esperando a sua resposta.")
                # primeiro o balão na Conversa, depois o estado: a tela recarrega já com o balão onde o formulário entra
                self._na_conversa(Path(video["pasta"]), etapa, "claude", "Parei com pergunta(s) para você:\n" + "\n".join(
                    f"{q.id}. {q.titulo}: {q.texto} (recomendo: {q.recomendacao})" for q in e.pendentes.perguntas),
                    tipo="perguntas", etapa=etapa["nome"])
                with self.ctx.banco.conexao() as con:
                    self._mudar(con, etapa, "esperando_resposta", sessao=e.sessao, retomar=0)
                self.ctx.eventos.publicar("pergunta", {"etapa_id": etapa["id"], "quantas": e.quantas, "video": video["titulo"],
                                                       "video_id": video["id"] if etapa["alvo_tipo"] == "video" else None,
                                                       "canal_id": video["canal_id"]})
                return True
            except (FalhaDaEtapa, ClaudeNaoInstalado) as e:
                if cancelado():
                    registrar("Interrompido: o painel foi fechado.")
                    return False
                mensagem = getattr(e, "mensagem", None) or str(e)
                registrar(f"Falhou: {mensagem}")
                with self.ctx.banco.conexao() as con:
                    self._mudar(con, etapa, "falhou", mensagem=mensagem, retomar=0, sessao=None)  # rodar de novo começa do zero
                return False
            except Exception as e:  # noqa: BLE001 -- erro inesperado não pode travar a fila
                if cancelado():
                    return False
                registrar(f"Erro inesperado: {type(e).__name__}: {e}")
                with self.ctx.banco.conexao() as con:
                    self._mudar(con, etapa, "falhou", mensagem=f"Erro inesperado: {e}", retomar=0, sessao=None)
                return False
        definicao = POR_CHAVE[etapa["chave"]]
        with self.ctx.banco.conexao() as con:
            if definicao.aprovacao:
                self._mudar(con, etapa, "esperando_aprovacao", sessao=sessao, retomar=0)
            else:
                self._mudar(con, etapa, "concluida", sessao=sessao, retomar=0)
                proxima = self._liberar_proxima(con, etapa)
        if not definicao.aprovacao and not cancelado():
            self._rodar_a_seguinte(proxima, video)
        if not definicao.aprovacao and (depois := self.ao_concluir.get(etapa["chave"])):
            with open(log_path, "a", encoding="utf-8") as arq:  # o log da etapa já fechou: abre de novo para anotar
                anotar = self._registrador(arq, item)
                try:
                    depois(video, anotar)
                except Exception as e:  # noqa: BLE001 - o banco de assets é um extra: a etapa feita não volta atrás por ele
                    anotar(f"Aviso: não consegui guardar os assets no banco do perfil ({e}).")
        return True

    # -------------------------------------------------------------- Claude: pedido novo ou retomada
    def rodar_no_rodizio(self, pedido: PedidoClaude, perfil_id: int, registrar, claude=None):
        """Roda na primeira conta livre do perfil. No limite, bloqueia a conta e continua a mesma sessão na próxima.
        `claude`: outro executor (a pesquisa de nichos roda ao lado da fila, num processo próprio)."""
        claude = claude or self.ctx.claude
        pedido = replace(pedido, esforco=pedido.esforco or ESFORCO_DA_ETAPA.get())  # tarefa 66
        modelo = f"{NOME_DO_MODELO}, esforço {pedido.esforco}"
        quedas = 0
        while True:
            try:
                conta = self.ctx.contas.escolher(perfil_id)
            except SemContaLivre as e:
                raise EsperandoConta(e, pedido.sessao) from e
            except SemContaComLogin as e:
                raise FalhaDaEtapa(SemContaComLogin.mensagem) from e
            tentativa = replace(pedido, config_dir=conta.pasta if conta else None)  # um pedido por conta, sem mexer no anterior
            registrar(f"Usando a conta {conta.nome} do Claude ({modelo})." if conta else f"Usando o Claude deste PC ({modelo}).")
            resultado = claude.rodar(tentativa, registrar)
            if resultado.uso:  # 12/11: quanto de IA o vídeo gastou, para comparar com o retorno
                uso_da_ia.anotar(pedido.pasta, ETAPA_DO_USO.get() or ("conversa" if pedido.so_leitura else "outra"),
                                 resultado.modelo or pedido.modelo, pedido.esforco, resultado.uso)
                registrar(uso_da_ia.frase(resultado.uso))
            if (not resultado.ok and not resultado.limite and erro_de_rede(resultado.mensagem)
                    and quedas < len(ESPERAS_DA_REDE)):
                espera = ESPERAS_DA_REDE[quedas]
                quedas += 1
                registrar(f"A conexão com o Claude caiu ({resultado.mensagem.split('.')[0][:120]}). Esperando {espera} s "
                          f"e continuando de onde parou (tentativa {quedas} de {len(ESPERAS_DA_REDE)}).")
                if not self._esperar(espera, claude):
                    return resultado  # o painel está fechando: a etapa volta para a fila na próxima abertura
                if resultado.sessao and not pedido.so_leitura:  # a mesma conversa, de onde parou
                    volta = PROTOCOLO_NA_RETOMADA if PROTOCOLO_DE_PERGUNTAS in pedido.texto or PROTOCOLO_NA_RETOMADA in pedido.texto else ""
                    pedido = replace(pedido, sessao=resultado.sessao, texto=CONTINUAR_DEPOIS_DA_QUEDA + volta)
                continue
            if resultado.modelo and not resultado.modelo.startswith(pedido.modelo):  # o registro para não perder qualidade
                registrar(f"Atenção: quem respondeu foi o {resultado.modelo}, não o {NOME_DO_MODELO} pedido.")
            if resultado.limite and not conta:  # o login padrão (sem conta cadastrada) bateu no limite: espera, não falha
                ate = self.ctx.contas.bloquear_padrao(resultado.renova_em)
                registrar(f"O Claude deste PC bateu no limite de uso (libera {quando(ate)}).")
                raise EsperandoConta(SemContaLivre(ate, PADRAO), resultado.sessao)
            if not resultado.limite:
                return resultado
            ate = self.ctx.contas.bloquear(conta.id, resultado.renova_em, resultado.mensagem)
            registrar(f"A conta {conta.nome} bateu no limite de uso (libera {quando(ate)}). Seguindo na próxima conta.")
            if resultado.sessao and not pedido.so_leitura:  # a conversa só lê: a mesma pergunta, do zero, na próxima conta
                # só a etapa que pode perguntar recebe o caminho de perguntar (a pesquisa de nichos não lê perguntas.json)
                volta = PROTOCOLO_NA_RETOMADA if PROTOCOLO_DE_PERGUNTAS in pedido.texto or PROTOCOLO_NA_RETOMADA in pedido.texto else ""
                pedido = replace(pedido, sessao=resultado.sessao, texto=CONTINUAR_DEPOIS_DO_LIMITE + volta)

    @staticmethod
    def _esperar(segundos: float, claude) -> bool:
        """Espera a internet voltar, de segundo em segundo; False se o painel começou a fechar no meio."""
        fim = time.monotonic() + segundos
        while time.monotonic() < fim:
            if getattr(claude, "_parado", False) or (getattr(claude, "parado", None) is not None and claude.parado.is_set()):
                return False
            time.sleep(min(1.0, max(0.0, fim - time.monotonic())))
        return not (getattr(claude, "_parado", False)
                    or (getattr(claude, "parado", None) is not None and claude.parado.is_set()))

    def _anotar_sessao_em_andamento(self, etapa_id: int, sessao: str) -> None:
        """12/11: a conversa do Claude fica anotada assim que começa. Se o painel fechar ou a luz cair no meio, a etapa
        continua "rodando" no banco, volta para a fila na próxima abertura e continua essa conversa (retomar 3)."""
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE etapa SET sessao = ?, retomar = CASE WHEN retomar = 1 THEN 1 ELSE 3 END "
                        "WHERE id = ? AND estado = 'rodando'", (sessao, etapa_id))

    def retomar_esperando_conta(self) -> None:
        """Chamado pela fila quando está à toa: se alguma conta liberou, as etapas que esperavam voltam."""
        with self.ctx.banco.conexao() as con:
            esperando = [dict(e) for e in con.execute("SELECT * FROM etapa WHERE estado = 'esperando_conta'")]
        if not esperando or not self.ctx.contas.alguma_livre():
            return
        for etapa in esperando:
            with self.ctx.banco.conexao() as con:
                voltou = self._mudar(con, etapa, "pronta", de=("esperando_conta",))
            if voltou:
                try:
                    self.rodar(etapa["id"])
                except EtapaRecusada:
                    pass  # alguém já pôs na fila (um clique em Rodar no meio): nada a fazer

    def pedido_da_etapa(self, etapa_id: int) -> str:
        """O pedido como o executor monta, para o "Copiar pedido" (colar numa conversa se o automático falhar)."""
        with self.ctx.banco.conexao() as con:
            etapa = self._ler(con, etapa_id)
            video = self._video(con, etapa["alvo_id"])
        if etapa["chave"] != "roteiro":
            raise EtapaRecusada("Essa etapa ainda não tem pedido para o Claude.", 404)
        return self._pedido_do_roteiro(etapa, video) + PROTOCOLO_DE_PERGUNTAS

    def _rodar_claude(self, etapa: dict, video: dict, texto: str, registrar):
        """Roda o Claude na pasta. Se a etapa voltou de perguntas, continua a mesma sessão com as respostas.
        Se o Claude deixar perguntas.json, a etapa para e espera a resposta (ClaudePerguntou)."""
        pasta, quem = Path(video["pasta"]), video["perfil_nome"]
        sessao = None
        if etapa["retomar"] == 1 and etapa["sessao"] and (respostas := perguntas.ultimas_respostas(pasta)):
            sessao = etapa["sessao"]
            texto = (f"{quem} respondeu às suas perguntas. As respostas estão em {respostas.relative_to(pasta).as_posix()}.\n"
                     "Leia o arquivo e continue a tarefa de onde parou, seguindo o pedido original.\n")
            registrar(f"Retomando a sessão com as respostas de {quem}.")
        elif etapa["retomar"] == 2 and etapa["sessao"]:
            sessao, texto = etapa["sessao"], CONTINUAR_DEPOIS_DO_LIMITE
            registrar("Uma conta liberou: continuando a mesma sessão.")
        elif etapa["retomar"] == 3 and etapa["sessao"]:  # 12/11: o painel fechou ou a luz caiu no meio desta etapa
            sessao, texto = etapa["sessao"], CONTINUAR_DEPOIS_DA_QUEDA
            registrar("Esta etapa parou no meio (o painel fechou ou a luz caiu): continuando a mesma conversa do Claude, "
                      "de onde parou.")
        protocolo = PROTOCOLO_NA_RETOMADA if sessao else PROTOCOLO_DE_PERGUNTAS  # a rodada de perguntas já foi feita
        extras = []
        if (do_material := material.pasta_do_material(pasta)) != pasta / material.PASTA:  # o corte vertical filho (tarefa 24)
            extras = [do_material]
            texto = (f"O material deste vídeo é o do vídeo de origem e fica em {do_material} (as transcrições em "
                     f"{do_material / material.TRANSCRICOES}). Onde o pedido falar em material/, leia de lá, sem mexer.\n\n") + texto
        pedido = PedidoClaude(pasta=pasta, texto=texto + protocolo, ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao,
                              pastas_extras=extras, ao_sessao=lambda s: self._anotar_sessao_em_andamento(etapa["id"], s))
        resultado = self.rodar_no_rodizio(pedido, video["perfil_id"], registrar)
        if not resultado.ok:
            raise FalhaDaEtapa(resultado.mensagem or "O Claude terminou com erro.")
        try:
            pendentes = perguntas.pendentes(pasta)
        except perguntas.PerguntasInvalidas as e:
            raise FalhaDaEtapa(str(e)) from e
        if pendentes:
            raise ClaudePerguntou(resultado.sessao, pendentes)
        return resultado

    # -------------------------------------------------------------- etapas 8 e 9: narração e montagem do mapa
    def _ao_motor(self, registrar):
        """Eventos do motor: o andamento vai para a Fila; mensagens e avisos, para o log."""
        def receber(ev: dict) -> None:
            if ev.get("fase") in ("quadros", "cenas", "trechos") and ev.get("total"):  # trechos: o motor de edição
                self._progresso(ev)
                if ev["feito"] in (ev["total"],) or ev["feito"] % max(1, ev["total"] // 10) == 0:
                    registrar(f"{ev['feito']}/{ev['total']} {ev['fase']}" + (f", falta ~{ev['falta_s'] // 60} min" if ev.get("falta_s") else ""))
            elif ev.get("fase") == "aviso":
                registrar("Aviso: " + ev.get("mensagem", ""))
            elif ev.get("mensagem"):
                registrar(ev["mensagem"])
        return receber

    def _executar_narracao(self, etapa: dict, video: dict, registrar) -> None:
        pasta = Path(video["pasta"])
        try:
            self.ctx.voicestudio.vozes()  # confere antes de começar: o motor narra pelo VoiceStudio
        except VoiceStudioFechado as e:
            raise FalhaDaEtapa(VoiceStudioFechado.mensagem) from e
        if video.get("narra_antes"):  # tarefa 121: as cenas vêm do roteiro numerado, antes do quadro-chave
            self._projeto_da_narracao(video, registrar)
        self._narrar_e_conferir(pasta, registrar)
        # tarefa 45 (pedido do Wedson, 10/11): a narração que você mandou refazer não segue sozinha para a montagem
        if (refeita := tirar_marca_de_refeita(pasta)) is not None:
            quais = "a narração toda" if refeita.get("toda") else ", ".join(refeita.get("cenas") or [])
            raise PrecisaOuvir(f"Narração refeita ({quais}): ouça na aba Narração e aprove para seguir para a montagem. "
                               "Se precisar, refaça outra parte antes.")
        if video.get("narra_antes"):  # tarefa 121: você ouve antes de o quadro-chave desenhar (e só da primeira vez)
            with self.ctx.banco.conexao() as con:
                quadro = self._etapa_do_video(con, video["id"], "quadro-chave")
            if quadro["estado"] != "concluida":
                raise PrecisaOuvir(self._tempo_da_narracao(video))

    def _projeto_da_narracao(self, video: dict, registrar=None) -> None:
        """Tarefa 121: o projeto.json com as cenas do roteiro numerado (o id, a fala e a pausa do molde), a voz e a
        pronúncia. O que já bate com o roteiro fica como está (o projeto do quadro-chave, quando a narração é refeita); o
        de antes, com outras falas, vai para versoes/. O áudio das falas que não mudaram é aproveitado."""
        pasta = Path(video["pasta"])
        roteiro = pasta / "roteiro.md"
        if not roteiro.exists():
            raise FalhaDaEtapa("Falta o roteiro.md aprovado. Refaça a etapa Roteiro.")
        texto = roteiro.read_text(encoding="utf-8")
        arquivo = pasta / "projeto.json"
        anterior = None
        if arquivo.exists():
            try:
                anterior = json.loads(arquivo.read_text(encoding="utf-8"))
            except ValueError:
                anterior = None
            if anterior is not None and not narracao_antes.cenas_diferentes(anterior, narracao_antes.falas(texto)):
                return
            shutil.copy2(arquivo, self._pasta_de_versao(pasta, "07-projeto-da-narracao") / "projeto.json")
        voz = (anterior or {}).get("voz") if ((anterior or {}).get("voz") or {}).get("perfil") else self._voz_do_canal(video)
        base = {"titulo": video["titulo"], "arquivo_saida": nome_do_mp4(video), "tema": video.get("tema_mapa"),
                "historia": True, "laco": video["formato"] == "vertical"}
        projeto = narracao_antes.projeto_da_narracao(texto, voz, base)
        arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if registrar:
            registrar(f"Projeto da narração montado do roteiro: {len(projeto['cenas'])} frases, uma por cena.")

    def _tempo_da_narracao(self, video: dict) -> str:
        """Tarefa 121: o tempo real da narração, com as pausas do molde, contra a duração do canal."""
        pasta = Path(video["pasta"])
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        segundos = conferencia.duracao_da_narracao(pasta, projeto)
        limite = video.get("duracao_short") or 60
        texto = (f"Narração pronta e conferida: {len(projeto['cenas'])} frases"
                 + (f", uns {round(segundos)} segundos com as pausas (o canal vai até {limite} s)" if segundos else "")
                 + ". Ouça na aba Narração e aprove para o quadro-chave desenhar em cima do tempo real da voz.")
        if segundos and segundos > limite:
            texto += " Passou do tempo do canal: troque ou corte uma frase na aba Narração, ou aprove assim."
        return texto

    def _guardar_partes(self, pasta: Path, cenas: list[str], motivo: str) -> None:
        """Tira da pasta de áudio as partes indicadas (WAV, transcrição e registros) e guarda em versoes/."""
        destino = self._pasta_de_versao(pasta, motivo)
        for cena in cenas:
            for arq in (pasta / "audio").glob(f"{cena}.*"):
                if arq.name != conferencia.ARQUIVO:
                    shutil.move(str(arq), str(destino / arq.name))

    @staticmethod
    def _pasta_de_versao(pasta: Path, nome: str) -> Path:
        """versoes/<nome>-<data e hora>, sem colidir com outra criada no mesmo segundo."""
        base = pasta / "versoes" / f"{nome}-{datetime.now():%Y%m%d-%H%M%S}"
        destino, n = base, 2
        while destino.exists():
            destino, n = base.with_name(f"{base.name}-{n}"), n + 1
        destino.mkdir(parents=True)
        return destino

    @staticmethod
    def _projeto_para_conferir(pasta: Path) -> tuple[dict, str]:
        """O projeto com "cenas" (o documentário narra por seção) e o motor que narra."""
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        if "secoes" in projeto:
            return projeto_documentario.como_cenas(pasta, projeto), "documentario"
        return projeto, "mapa"

    def _narrar_uma_rodada(self, pasta: Path, projeto: dict, registrar) -> list:
        motor = self.ctx.motores.rodar("documentario" if "secoes" in projeto else "mapa", pasta, ["--narracao"],
                                       self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        conferencia.registrar_audio(pasta, projeto)
        faltando = [c["id"] for c in projeto["cenas"] if not (pasta / "audio" / f"{c['id']}.wav").exists()]
        if faltando:
            raise FalhaDaEtapa(f"Faltou narrar: {', '.join(faltando)}. Rode de novo (as prontas são puladas).")
        registrar("Conferindo cada parte: transcrição sem o texto esperado, volume e duração...")
        return conferencia.conferir(pasta, projeto, self.ctx.voicestudio.transcrever)

    def _narrar_e_conferir(self, pasta: Path, registrar) -> None:
        """Narra as cenas sem áudio (ou com áudio de outra fala ou outra voz) e confere todas.
        O que não passa é refeito uma vez; o que continuar ruim, ou não puder ser transcrito, vai para você ouvir."""
        voz = self._voz_em_portugues(pasta, registrar)
        self._conferir_amostra_da_voz(voz, registrar)
        projeto, _motor = self._projeto_para_conferir(pasta)
        if (velhas := conferencia.audio_velho(pasta, projeto)):
            registrar(f"Áudio gravado com outra fala ou outra voz em {', '.join(velhas)}: narrando de novo.")
            self._guardar_partes(pasta, velhas, "08-narracao-anterior")
        registrar("Gerando a narração no VoiceStudio, cena por cena (as prontas são puladas)...")
        partes = self._narrar_uma_rodada(pasta, projeto, registrar)
        refazer = [p for p in partes if p.conferida is False]  # sem transcrição (None) não adianta gerar de novo
        if refazer:
            # a voz varia de uma geração para outra: refaz sozinho, uma vez, só as partes que não passaram
            registrar("Conferência: " + "; ".join(f"{p.cena}: {', '.join(p.motivos)}" for p in refazer) + ". Refazendo essas partes.")
            self._guardar_partes(pasta, [p.cena for p in refazer], "08-narracao-conferencia")
            partes = self._narrar_uma_rodada(pasta, projeto, registrar)
        if (pendentes := [p for p in partes if not p.conferida]):
            raise PrecisaOuvir("Confira de ouvido antes da montagem: " +
                               "; ".join(f"{p.cena} ({', '.join(p.motivos)})" for p in pendentes) +
                               ". Refaça a parte ou aprove se estiver boa.")
        registrar("Narração pronta e conferida: todas as partes batem com o texto.")

    @staticmethod
    def _voz_em_portugues(pasta: Path, registrar) -> dict:
        """A voz do projeto, com o idioma da narração: o projeto feito com o idioma do perfil (o Short 02 foi narrado
        como English) volta ao português antes de narrar."""
        arquivo = pasta / "projeto.json"
        projeto = json.loads(arquivo.read_text(encoding="utf-8"))
        voz = projeto.get("voz") or {}
        if voz and voz.get("idioma") != IDIOMA_DA_NARRACAO:
            registrar(f"A voz estava no idioma {voz.get('idioma') or 'sem idioma'}; a narração sai em português do Brasil.")
            voz = projeto["voz"] = {**voz, "idioma": IDIOMA_DA_NARRACAO}
            arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return voz

    def _conferir_amostra_da_voz(self, voz: dict, registrar) -> None:
        """O texto da amostra no perfil tem de ser o que a amostra fala: o que sobra, a voz lê no começo de cada parte
        (Short 03, 09/11). Refazer a parte não resolve, então a narração nem começa."""
        if not voz.get("perfil"):
            return
        try:
            texto = self.ctx.voicestudio.texto_da_amostra(voz["perfil"])
            if not texto.strip():
                return
            registrar("Conferindo a amostra da voz: o texto do perfil tem de ser o que ela fala...")
            transcricao = self.ctx.voicestudio.transcrever_amostra(voz["perfil"])
        except VozNaoEncontrada:
            return  # voz sem amostra (feita por descrição): não há o que conferir
        except VoiceStudioFechado as e:
            raise FalhaDaEtapa(VoiceStudioFechado.mensagem) from e
        if (trechos := amostra_da_voz.sobra(texto, transcricao)):
            raise FalhaDaEtapa(amostra_da_voz.aviso(voz.get("nome") or voz["perfil"], trechos))

    @staticmethod
    def _trazer_musica_do_canal(pasta: Path, video: dict, registrar) -> None:
        """O motor usa a música da pasta do vídeo; sem música lá, vem uma da pasta de música do canal. Tarefa 67: a faixa
        muda de vídeo para vídeo, pela ordem (antes, todo vídeo levava a primeira)."""
        audio = (".mp3", ".wav", ".m4a", ".ogg")
        if video.get("relacao") == "take":  # tarefa 100: a música entra uma vez, na junção do vídeo longo
            registrar("Take do vídeo longo: sem música (ela entra na junção, contínua).")
            return
        destino = pasta / "musica"
        if destino.is_dir() and any(p.suffix.lower() in audio for p in destino.iterdir()):
            return
        do_canal = sorted(p for p in (Path(video["canal_pasta"]) / "musica").glob("*") if p.suffix.lower() in audio) \
            if (Path(video["canal_pasta"]) / "musica").is_dir() else []
        if do_canal:
            faixa = do_canal[(int(video.get("numero") or 1) - 1) % len(do_canal)]
            destino.mkdir(exist_ok=True)
            shutil.copy2(faixa, destino / faixa.name)
            registrar(f"Música do canal: {faixa.name}")
        else:
            registrar("Sem música: a pasta musica do canal está vazia (o vídeo sai só com voz e efeitos).")

    @staticmethod
    def _exigir_contexto(pasta: Path, marca, oque: str) -> None:
        """Toda etapa do Claude atualiza o CONTEXTO.md: é o que garante a continuidade em outra conta ou sessão."""
        if contexto.marca(pasta) == marca:
            raise FalhaDaEtapa(f"O Claude não atualizou o CONTEXTO.md da pasta, então {oque} não conclui. Rode de novo.")

    # -------------------------------------------------------------- etapas 3 a 5: o canal (tarefa 13)
    def _pedido_do_canal(self, arquivo: str, etapa: dict, canal: dict, **extra) -> str:
        """O pedido de uma etapa do canal, com o pedido de correção (reprovar ou Conversa) quando houver; ele vale uma vez."""
        comentario = (f"\nA versão anterior desta etapa foi refeita a pedido de {canal['perfil_nome']}. O que mudar: {etapa['comentario']}\n"
                      if etapa["comentario"] else "")
        return (PEDIDOS / arquivo).read_text(encoding="utf-8").format(
            canal=canal["nome"], nicho=canal["nicho_nome"], formato=canal["formato"], estilo=canal["estilo"],
            canal_modelo=canal["canal_modelo"], comentario=comentario, **extra).rstrip("\n") + self._regras_da_fabrica() + "\n"

    def _pedido_atendido(self, etapa: dict) -> None:
        if etapa["comentario"] and not POR_CHAVE[etapa["chave"]].aprovacao:  # com aprovação, o aprovar limpa
            with self.ctx.banco.conexao() as con:
                con.execute("UPDATE etapa SET comentario = NULL WHERE id = ?", (etapa["id"],))

    def _executar_micropublico(self, etapa: dict, canal: dict, registrar) -> str | None:
        pasta = Path(canal["pasta"])
        marca = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, canal, self._pedido_do_canal("micropublico.md", etapa, canal), registrar)
        if not (pasta / "micropublico.md").is_file():
            raise FalhaDaEtapa("O Claude não entregou o micropublico.md. Veja o log e rode de novo.")
        self._exigir_contexto(pasta, marca, "a etapa")
        self._pedido_atendido(etapa)
        registrar("Micropúblico estudado: micropublico.md, na pasta do canal.")
        return resultado.sessao

    def _executar_formato(self, etapa: dict, canal: dict, registrar) -> str | None:
        pasta = Path(canal["pasta"])
        rascunho = pasta / skill_do_canal.PASTA / skill_do_canal.RASCUNHO
        if etapa["retomar"]:  # voltando de perguntas ou do limite: as legendas e o rascunho que já existem valem
            estudados = original.legendas_ja_baixadas(pasta / original.PASTA_DO_MODELO)
        else:
            estudados = original.legendas_do_modelo(self.ctx.ytdlp, canal["canal_modelo"], canal["formato"],
                                                    pasta / original.PASTA_DO_MODELO, registrar)
            rascunho.unlink(missing_ok=True)
        if not estudados:
            raise FalhaDaEtapa("Não consegui a legenda de nenhum vídeo do canal modelo. Confira o canal modelo do canal e, "
                               "se continuar, atualize o yt-dlp.")
        marca = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, canal, self._pedido_do_canal(
            "formato.md", etapa, canal, estudados="\n".join(f"- {original.PASTA_DO_MODELO}/{nome}" for nome in estudados)), registrar)
        if not rascunho.is_file() or not rascunho.read_text(encoding="utf-8").strip():
            raise FalhaDaEtapa("O Claude não entregou a skill do canal (skill/rascunho.md). Veja o log e rode de novo.")
        self._exigir_contexto(pasta, marca, "a etapa")
        versao = skill_do_canal.instalar(pasta, canal["nome"], rascunho.read_text(encoding="utf-8"),
                                         f"estudo do canal modelo (etapa 4), com {len(estudados)} vídeos")
        rascunho.unlink()
        contexto.anexar(pasta, f"Skill do canal versão {versao} escrita na etapa 4, a partir de {len(estudados)} vídeos do canal modelo.")
        self._pedido_atendido(etapa)
        registrar(f"Skill do canal versão {versao} gravada em skill/SKILL.md.")
        return resultado.sessao

    def _executar_pautas(self, etapa: dict, canal: dict, registrar) -> str | None:
        pasta = Path(canal["pasta"])
        if etapa["retomar"]:  # voltando de perguntas ou do limite: o que já foi conferido e escrito vale
            recentes = original.ler_recentes(pasta / original.PASTA_DO_MODELO)
        else:
            recentes = original.recentes_do_modelo(self.ctx.ytdlp, canal["canal_modelo"], canal["formato"],
                                                   pasta / original.PASTA_DO_MODELO, registrar, nicho=canal["nicho_nome"])
            (pasta / pautas.NOVAS).unlink(missing_ok=True)
        with self.ctx.banco.conexao() as con:
            videos = [dict(v) for v in con.execute("SELECT id, numero, titulo, pasta FROM video WHERE canal_id = ? AND "
                                                   f"{takes.SEM_TAKES}", (canal["id"],))]
        ja_tem = ([f"- {p['numero']:02d}. {p['titulo']}" for p in pautas.ler(pasta)]
                  + [f"- {p['titulo']} (descartada)" for p in pautas.descartadas(pasta)]
                  + [f"- vídeo {v['numero']:02d}. {v['titulo']}" for v in videos])
        marca = contexto.marca(pasta)
        nossos = metricas.os_que_pegaram(videos) or ("- ainda sem views lidas (cole o link de cada vídeo publicado na aba "
                                                     "Métricas, e atualize)")
        resultado = self._rodar_claude(etapa, canal, self._pedido_do_canal(
            "pautas.md", etapa, canal, recentes=recentes or "(não consegui ler os vídeos recentes do canal modelo desta vez)",
            ja_tem="\n".join(ja_tem) or "- nenhuma ainda", nossos=nossos), registrar)
        self._exigir_contexto(pasta, marca, "a etapa")
        try:
            quantas = pautas.receber_novas(pasta, max((v["numero"] for v in videos), default=0))
        except pautas.PautasInvalidas as e:
            raise FalhaDaEtapa(str(e)) from e
        registrar(f"{quantas} pautas novas esperando a sua aprovação, no Monitor do canal.")
        return resultado.sessao

    def _executar_montagem(self, etapa: dict, video: dict, registrar) -> None:
        self._montar(Path(video["pasta"]), video, registrar)

    def _marca_dagua(self, video: dict) -> None:
        """Tarefa 41: o @ do canal (ou o nome dele) na pasta do vídeo, para o motor gravar a marca d'água na imagem."""
        marca_dagua.gravar(Path(video["pasta"]), marca_dagua.do_canal(video.get("canal_youtube"), video["canal_nome"]))

    def _montar(self, pasta: Path, video: dict, registrar) -> None:
        """Prévia rápida (para o ritmo) e depois o vídeo final em 1080p, com a música do canal."""
        self._marca_dagua(video)
        if video["estilo"] == "documentario":
            self._montar_documentario(pasta, video, registrar)
            return
        if takes.e_o_longo(video):  # tarefa 100e: o vídeo longo é a junção dos takes aprovados
            self._juntar_os_takes(pasta, video, registrar)
            return
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        anteriores = [pasta / s for s in saidas_do_video(projeto["arquivo_saida"])]
        if any(a.exists() for a in anteriores):
            destino = self._pasta_de_versao(pasta, "09-montagem")
            for a in anteriores:
                if a.exists():
                    shutil.move(str(a), str(destino / a.name))
            registrar("O vídeo anterior foi guardado em versoes/.")
        self._trazer_musica_do_canal(pasta, video, registrar)
        saida = pasta / projeto["arquivo_saida"]
        registrar("Prévia rápida (540x960) para conferir o ritmo...")
        previa = self.ctx.motores.rodar("mapa", pasta, ["--rapido"], self._ao_motor(registrar))
        if not previa.ok:
            raise FalhaDaEtapa(previa.mensagem)
        self.ctx.eventos.publicar("previa", {"video_id": video["id"]})
        registrar("Prévia pronta. Montando o vídeo final em 1080x1920 com NVENC...")
        final = self.ctx.motores.rodar("mapa", pasta, [], self._ao_motor(registrar))
        if not final.ok:
            raise FalhaDaEtapa(final.mensagem)
        if not saida.exists():
            raise FalhaDaEtapa(f"O motor terminou, mas o {saida.name} não apareceu. Veja o log.")
        registrar(f"Vídeo pronto: {saida.name}")
        self._limpar_sobras(pasta, registrar)

    def _juntar_os_takes(self, pasta: Path, video: dict, registrar) -> None:
        """Tarefa 100e: o vídeo longo inteiro. Os takes aprovados são emendados com a imagem codificada uma vez só, e a
        música do canal entra contínua por cima de tudo (motores/mapa/juntar.py). A junção mede cada emenda e os tempos
        dos capítulos no vídeo inteiro."""
        with self.ctx.banco.conexao() as con:
            falta = takes.falta_aprovar(con, video["id"])
        if falta:
            lista = falta[0] if len(falta) == 1 else ", ".join(falta[:-1]) + " e " + falta[-1]
            raise FalhaDaEtapa(f"Falta aprovar {lista}: a junção espera todos os takes do vídeo longo.")
        saida = pasta / nome_do_mp4(video)
        if saida.exists():
            destino = self._pasta_de_versao(pasta, "09-montagem")
            shutil.move(str(saida), str(destino / saida.name))
            registrar("O vídeo longo anterior foi guardado em versoes/.")
        self._trazer_musica_do_canal(pasta, video, registrar)
        registrar(f"Juntando os takes aprovados em {saida.name}, com a música do canal contínua por cima...")
        motor = self.ctx.motores.rodar("juntar", pasta, ["--saida", saida.name], self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        if not saida.exists():
            raise FalhaDaEtapa(f"A junção terminou, mas o {saida.name} não apareceu. Veja o log.")
        registrar(f"Vídeo longo pronto: {saida.name}")

    @staticmethod
    def _limpar_sobras(pasta: Path, registrar) -> None:
        """Tarefa 64: pronto o vídeo final, saem a prévia, os arquivos de trabalho e os vídeos guardados mais velhos que
        o último."""
        if (liberado := sobras.depois_do_final(pasta)) >= 1024 ** 2:
            registrar(f"Arquivos de trabalho apagados: {liberado / 1024 ** 2:.0f} MB liberados.")

    # -------------------------------------------------------------- etapa 11: pacote de publicação
    def _executar_pacote(self, etapa: dict, video: dict, registrar) -> str | None:
        pasta = Path(video["pasta"])
        roteiro = pasta / "roteiro.md"
        do_material = video.get("jeito") == "material"
        if do_material:  # o meu material não tem roteiro.md: vai a fala de cada trecho, com o tempo no vídeo final
            texto_do_roteiro = roteiro_de_edicao.fala_em_ordem(pasta)
        else:
            texto_do_roteiro = roteiro.read_text(encoding="utf-8").strip() if roteiro.exists() else "(sem roteiro)"
        if (pasta / derivados.PACOTE_DO_ORIGINAL).exists():  # tarefa 24: a versão de gancho publica com o título do original
            extra_do_gancho = ("\n- Esta é uma versão de gancho: use o mesmo título, a mesma descrição e as mesmas tags do pacote do "
                               f"original ({derivados.PACOTE_DO_ORIGINAL}), mudando só o que o começo novo pedir. O placar "
                               "compara só o gancho.")
        else:
            extra_do_gancho = ""
        capitulos = ("os tempos [m:ss] da fala de cada trecho, agrupando os trechos do mesmo assunto" if do_material
                     else "as seções do roteiro")  # "a partir d" + "os tempos..." ou "as seções..."
        hashtags = "três hashtags do assunto, a primeira com a palavra-chave (junta e sem acento, como #panteao)"  # tarefa 51
        extra = (f"\n- Formato Vertical: termine a descrição com #shorts e {hashtags}." if video["formato"] == "vertical"
                 else f"\n- Formato Longo: inclua os capítulos (00:00 Título) a partir d{capitulos} e termine a descrição com "
                      f"{hashtags}.") + extra_do_gancho + versao_em_ingles.extra_do_pacote(video)  # tarefa 119
        if em_modo_historia(video) and video["formato"] == "vertical":  # tarefa 115h
            extra += SEO_DA_HISTORIA
        if (pasta / "descricao_final.txt").exists():  # o motor do documentário já mediu os capítulos no vídeo
            extra += "\n- Use os capítulos e os créditos das imagens de descricao_final.txt (o motor mediu os tempos no vídeo)."
        if (medidos := takes.capitulos_para_a_descricao(pasta)):  # tarefa 100e: a junção mediu no vídeo longo inteiro
            extra += ("\n- Os capítulos da descrição são estes, com os tempos que a junção mediu no vídeo inteiro (use como "
                      f"estão, um por linha):\n{medidos}")
        if self._projeto_no_satelite(pasta):  # tarefa 53: a NASA pede o crédito da imagem
            extra += '\n- Antes das hashtags, ponha o crédito do mapa: "Mapa: NASA Earth Observatory (Blue Marble) e Natural Earth."'
        if (creditos := self._creditos_das_fotos(pasta)):  # tarefa 48: a licença CC BY pede o crédito do autor
            extra += f"\n- Antes das hashtags, ponha os créditos das fotos do Wikimedia Commons, como estão:\n{creditos}"
        # tarefa 47: antes do Claude, o que as pessoas digitam no YouTube sobre o assunto (o autocompletar, no Brasil);
        # tarefa 51: a pesquisa feita antes do roteiro é reaproveitada (a mesma palavra-chave do título e da abertura)
        if (pesquisa := seo.ler(pasta)):
            registrar("Usando a pesquisa de palavras-chave feita antes do roteiro.")
            if "nicho" not in pesquisa:  # tarefa 57: a pesquisa de antes não tinha as buscas amplas do nicho
                pesquisa = seo.pesquisar_nicho(pasta, pesquisa, self.ctx.sugestoes, self._nicho_do_seo(video))
        else:
            pesquisa = self._pesquisar_seo(video, registrar)
        ficha = ficha_de_seo.ler(Path(video["canal_pasta"]))  # 13/11: a parte fixa do pacote, igual em todo vídeo do canal
        arroba = marca_dagua.do_canal(video.get("canal_youtube"), video["canal_nome"])
        texto = (PEDIDOS / "pacote.md").read_text(encoding="utf-8").format(
            ficha=ficha_de_seo.para_o_pedido(ficha, video["canal_nome"], arroba),
            canal=video["canal_nome"], nicho=video.get("nicho_nome") or "", formato=video["formato"],
            canal_modelo=video["canal_modelo"], titulo=video["titulo"],
            contexto_canal=self._contexto_do_canal(video), extra_formato=extra, seo=seo.para_o_pedido(pesquisa),
            embalagem=self._embalagem_para_o_pacote(roteiro), recentes=self._titulos_recentes(video),
            capa=self._pedido_da_capa(video, do_material),
            roteiro=texto_do_roteiro,
            comentario=(f"\nO pacote anterior foi refeito a pedido de {video['perfil_nome']}. O que mudar: {etapa['comentario']}\n"
                        if etapa["comentario"] else ""))
        estudio = self._pasta_do_estudio(video)
        do_video = [i for i in banco_de_assets.ler(estudio) if any(v["id"] == video["id"] for v in i["videos"])]
        if do_video:  # tarefa 25: o Claude etiqueta os assets deste vídeo, aproveitando esta rodada
            texto += (f"\nOs assets deste vídeo no banco do perfil estão abaixo. Escreva {banco_de_assets.ETIQUETAS_DO_CLAUDE} nesta pasta, "
                      "com {\"id\": [3 a 6 etiquetas curtas: o que aparece, o tema, a época, o lugar]}, para achar depois:\n"
                      + banco_de_assets.para_o_pedido(do_video) + "\n")
        marca = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, video, texto, registrar)
        self._exigir_contexto(pasta, marca, "a etapa")
        sessao_do_pacote = self._garantir_humanizer(
            video, resultado, "o pacote.json (o título, os títulos alternativos, a descrição, as tags, o comentário fixado, o "
                              "texto da capa e o post das 18h)", registrar)
        etiquetas = pasta / banco_de_assets.ETIQUETAS_DO_CLAUDE
        if etiquetas.exists():
            try:
                banco_de_assets.etiquetar(estudio, json.loads(etiquetas.read_text(encoding="utf-8")),
                                          permitidos={i["id"] for i in do_video})
            except banco_de_assets.IndiceIlegivel as e:
                registrar(f"Aviso: {e}")
            except (OSError, ValueError):
                registrar("Aviso: as etiquetas do banco vieram num formato que o painel não entendeu.")
        sessao_do_pacote = self._conferir_o_post(video, pasta, sessao_do_pacote, registrar)
        sessao_do_pacote = self._conferir_a_ficha(video, pasta, ficha, sessao_do_pacote, registrar)
        try:
            pronto = pacote.ler(pasta)
        except pacote.PacoteInvalido as e:
            raise FalhaDaEtapa(str(e)) from e
        registrar(f"Pacote pronto: {pronto.titulo}")
        if ficha is None:  # 13/11: o primeiro pacote do canal cria a ficha, e os seguintes seguem ela
            self._guardar_a_ficha(video, pasta, registrar)
        if (capas := pronto.todas_as_capas()):
            self._montar_capas(video, pasta, capas, do_material, registrar)
        if etapa["comentario"]:  # o pedido vale uma vez: refazer de novo não repete
            with self.ctx.banco.conexao() as con:
                con.execute("UPDATE etapa SET comentario = NULL WHERE id = ?", (etapa["id"],))
        return sessao_do_pacote

    def _conferir_a_ficha(self, video: dict, pasta: Path, ficha, sessao: str | None, registrar) -> str | None:
        """13/11, o estudo de SEO do Lupa no Mapa: a descrição, as hashtags e as tags seguem a ficha de SEO do canal. Fora
        dela, o pacote volta ao Claude uma vez, na mesma conversa; se continuar fora, segue com um aviso (a ficha nunca
        barra o pacote). Sem ficha, nada a conferir. Devolve a sessão."""
        if ficha is None:
            return sessao

        def achar() -> list[str]:
            try:
                dados = json.loads((pasta / pacote.ARQUIVO).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return []
            return (ficha_de_seo.problemas(dados, ficha, video["formato"] == "vertical", historia=em_modo_historia(video))
                    if isinstance(dados, dict) else [])

        if not (problemas := achar()):
            registrar("Pacote conferido pela ficha de SEO do canal.")
            return sessao
        registrar("O pacote ficou fora da ficha de SEO do canal: " + "; ".join(problemas) + ". Pedindo a correção, na mesma sessão...")
        de_novo = self.rodar_no_rodizio(PedidoClaude(
            pasta=pasta, texto=CORRIGIR_A_FICHA.format(problemas="\n".join(f"- {p}" for p in problemas)),
            ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao), video["perfil_id"], registrar)
        if (problemas := achar()):
            registrar("Aviso: o pacote ficou fora da ficha de SEO do canal: " + "; ".join(problemas) + ". Confira antes de publicar.")
        else:
            registrar("Pacote corrigido pela ficha de SEO do canal.")
        return (de_novo.sessao or sessao) if de_novo.ok else sessao

    @staticmethod
    def _guardar_a_ficha(video: dict, pasta: Path, registrar) -> None:
        """O campo "ficha" do primeiro pacote do canal vira o seo-do-canal.json da pasta do canal."""
        try:
            nova = ficha_de_seo.da_resposta(json.loads((pasta / pacote.ARQUIVO).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            nova = None
        if nova is None:
            registrar("Aviso: o pacote não trouxe a ficha de SEO do canal; o próximo pacote tenta de novo.")
            return
        ficha_de_seo.gravar(Path(video["canal_pasta"]), nova)
        registrar(f"Ficha de SEO do canal criada ({ficha_de_seo.ARQUIVO}, na pasta do canal): vale para os próximos vídeos.")

    def _conferir_o_post(self, video: dict, pasta: Path, sessao: str | None, registrar) -> str | None:
        """13/11: o post das 18h fora dos limites do YouTube (ou sem a palavra-chave principal) volta ao Claude uma vez, na
        mesma conversa. Se continuar errado, o pacote segue com um aviso: o post nunca barra o título, a descrição e as
        capas. Fora dos limites, ele fica de fora; só sem a palavra-chave, fica como veio. Devolve a sessão."""
        if not (problema := pacote.problema_do_post(pasta)):
            return sessao
        registrar(f"O post das 18h veio com um problema: {problema}. Pedindo a correção, na mesma sessão...")
        de_novo = self.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=CORRIGIR_O_POST.format(problema=problema),
                                                     ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao), video["perfil_id"], registrar)
        if (problema := pacote.problema_do_post(pasta)):
            fica = "ficou como veio" if problema.startswith(pacote.SEM_A_PALAVRA_CHAVE) else "ficou de fora"
            registrar(f"Aviso: o post das 18h {fica}: {problema}. Para refazer, peça a correção do pacote.")
        else:
            registrar("Post das 18h corrigido.")
        return (de_novo.sessao or sessao) if de_novo.ok else sessao

    # -------------------------------------------------------------- tarefa 51: a embalagem (título e palavra-chave)
    def _pesquisar_seo(self, video: dict, registrar) -> dict:
        """A pesquisa de palavras-chave, a partir dos nomes da pauta e do roteiro (o assunto), e não só do título de
        trabalho: no vídeo 15, "Panteão" estava na pauta e fora do título, e a pesquisa nunca buscou o nome."""
        if versao_em_ingles.e_versao(video):  # tarefa 119: a versão em inglês pesquisa no YouTube dos EUA
            return versao_em_ingles.pesquisar_seo(self, video, registrar)
        pasta = Path(video["pasta"])
        assunto = "\n".join(arq.read_text(encoding="utf-8", errors="replace")
                            for arq in (pasta / pautas.PAUTA_DO_VIDEO, pasta / "roteiro.md") if arq.is_file())
        registrar("Pesquisando as palavras-chave no YouTube...")
        pesquisa = seo.pesquisar(pasta, video["titulo"], self.ctx.sugestoes, self._conta_do_youtube(video),
                                 curto=video["formato"] == "vertical", assunto=assunto, nicho=self._nicho_do_seo(video))
        for aviso in pesquisa["avisos"]:
            registrar(f"Aviso: {aviso}")
        return pesquisa

    @staticmethod
    def _nicho_do_seo(video: dict) -> str:
        """Tarefa 57: de onde saem as buscas amplas do nicho (o nome do canal e o do nicho)."""
        return f"{video.get('canal_nome') or ''}\n{video.get('nicho_nome') or ''}"

    @staticmethod
    def _pesquisa_feita(video: dict) -> str:
        """A pesquisa que está na pasta, para o pedido (sem buscar de novo: o Copiar pedido também passa por aqui)."""
        try:
            dados = json.loads((Path(video["pasta"]) / seo.ARQUIVO).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            dados = {"sugestoes": {}, "avisos": ["a pesquisa roda quando a etapa começa"]}
        return seo.para_o_pedido(dados)

    def _titulos_recentes(self, video: dict) -> str:
        """Os títulos dos últimos vídeos do canal (o do pacote, quando já tem), para a embalagem não repetir o molde."""
        with self.ctx.banco.conexao() as con:
            outros = con.execute("SELECT numero, titulo, pasta FROM video WHERE canal_id = ? AND id != ? AND "
                                 f"{takes.SEM_TAKES} ORDER BY numero DESC LIMIT 8", (video["canal_id"], video["id"])).fetchall()
        linhas = []
        for o in outros:
            titulo = o["titulo"]
            try:
                titulo = pacote.ler(Path(o["pasta"])).titulo
            except (pacote.PacoteInvalido, OSError):
                pass
            linhas.append(f"- {o['numero']:02d}. {titulo}")
        return ("Títulos recentes do canal (não repita a mesma abertura nem o mesmo molde):\n" + "\n".join(linhas)) if linhas else ""

    def _conferir_embalagem(self, video: dict, roteiro: Path, sessao: str | None, registrar) -> str | None:
        """A primeira fala diz a palavra-chave do título nos três primeiros segundos (as primeiras oito palavras)? Se não,
        o painel pede o ajuste uma vez, na mesma sessão; se continuar sem, fica o aviso (a etapa não para por isso)."""
        texto = roteiro.read_text(encoding="utf-8")
        emb = seo.embalagem(texto)
        if not emb.get("palavra_chave"):
            registrar('Aviso: o roteiro não trouxe a embalagem ("Título:" e "Palavra-chave:"); o pacote escolhe o título sem ela.')
            return sessao
        falas = repeticao.falas_do_roteiro(texto)
        if falas and not seo.abre_com(falas[0][1], emb["palavra_chave"]):
            registrar(f'A primeira fala não diz "{emb["palavra_chave"]}" nos três primeiros segundos: pedindo o ajuste ao Claude...')
            pedido = (PEDIDOS / "abertura-com-palavra-chave.md").read_text(encoding="utf-8").format(
                palavra=emb["palavra_chave"], titulo=emb.get("titulo", ""))
            resultado = self.rodar_no_rodizio(PedidoClaude(pasta=Path(video["pasta"]), texto=pedido,
                                                           ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao),
                                              video["perfil_id"], registrar)
            sessao = resultado.sessao or sessao
            texto = roteiro.read_text(encoding="utf-8")
            emb = seo.embalagem(texto) or emb
            falas = repeticao.falas_do_roteiro(texto)
            if falas and not seo.abre_com(falas[0][1], emb.get("palavra_chave", "")):
                registrar(f'Aviso: a primeira fala continua sem "{emb.get("palavra_chave")}"; confira na aba Roteiro.')
                return sessao
        registrar(f'Embalagem: "{emb.get("titulo", "")}" (palavra-chave: {emb["palavra_chave"]}), dita na primeira fala.')
        return sessao

    @staticmethod
    def _embalagem_para_o_pacote(roteiro: Path) -> str:
        emb = seo.embalagem(roteiro.read_text(encoding="utf-8")) if roteiro.is_file() else {}
        if not emb.get("palavra_chave"):
            return ""
        # 12/11: o título é a primeira fala do vídeo (o que o feed mostra por cima do vídeo é o que se ouve): vai como está
        comentario = (f' Comentário fixado decidido no roteiro: "{emb["comentario_fixado"]}". Use essa pergunta no comentário '
                      "fixado: no Short, a narração não pergunta nada." if emb.get("comentario_fixado") else "")
        return (f'Embalagem decidida antes do roteiro (a narração abre com ela): Título: "{emb.get("titulo", "")}"; '
                f'Palavra-chave: "{emb["palavra_chave"]}". Use esse título como está: ele é a primeira fala do vídeo, e o que '
                "o feed mostra por cima do vídeo tem de ser o que se ouve. Mude só a grafia (números por extenso viram "
                "algarismos, como \"50 mil km\"). A palavra-chave abre a descrição e a lista de palavras-chave, e entra nas "
                "tags e na primeira hashtag." + comentario)

    def _garantir_humanizer(self, video: dict, resultado, o_que: str, registrar) -> str | None:
        """Tarefa 49: o pedido manda passar pelo humanizer todo texto publicado, mas em 10/11 o painel achou rodadas que
        pularam a skill (o roteiro do vídeo 11 entre elas). Se o Claude não carregou o humanizer, o painel pede de novo,
        na mesma sessão; se ele pular de novo, a etapa falha com o motivo. Devolve a sessão."""
        if resultado.skills is None or usou_a_skill(resultado.skills, "humanizer"):
            return resultado.sessao
        registrar("O Claude não passou o texto pela skill humanizer. Pedindo de novo, na mesma sessão...")
        texto = (PEDIDOS / "humanizer-faltou.md").read_text(encoding="utf-8").format(o_que=o_que)
        de_novo = self.rodar_no_rodizio(PedidoClaude(pasta=Path(video["pasta"]), texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                     sessao=resultado.sessao), video["perfil_id"], registrar)
        if not de_novo.ok:
            raise FalhaDaEtapa(de_novo.mensagem or "O Claude terminou com erro ao passar o texto pelo humanizer.")
        if de_novo.skills is not None and not usou_a_skill(de_novo.skills, "humanizer"):
            raise FalhaDaEtapa("O Claude não passou o texto pela skill humanizer, nem pedindo de novo. Todo texto publicado "
                               "passa por ela: rode a etapa de novo.")
        registrar("Texto passado pela skill humanizer.")
        return de_novo.sessao or resultado.sessao

    @staticmethod
    def _visual_do_mapa(video: dict) -> str:
        """Tarefa 53: o que o pedido do quadro-chave diz do visual do mapa do canal (vazio no pergaminho, o de sempre).
        Tarefa 59: o Atlas (o satélite com os países pintados) tem o texto dele; o do satélite não muda."""
        if video.get("tema_mapa") in ("atlas", "atlas2"):  # tarefa 87: o Atlas 2.0 tem as mesmas regras do Atlas
            globo = (" Este canal usa o Atlas 2.0: o mapa é o próprio globo. A câmera desce, sobe e gira sem trocar de "
                     "imagem, e o que é preso no mapa (o país pintado, os nomes, as linhas, os ícones) gira com ele e some "
                     "atrás do horizonte. Escreva o projeto como no Atlas: as câmeras, os elementos e os tempos são os mesmos."
                     " A câmera fica parada enquanto a informação entra, e o painel faz a viagem sair entre uma revelação e "
                     "outra. Só no Atlas 2.0 há seis animações a mais, as do Short de referência (os campos estão na "
                     "referência do motor), cada uma na palavra que a fala diz: o \"contador\" (o número que sobe, \"0\" a "
                     "\"400 km\", com a legenda pequena embaixo), o \"selo\" (a bandeira redonda presa no país, com o nome), "
                     "o \"contorno\" (o contorno dourado que se desenha em volta do país ou do estado, para o \"olhe este "
                     "lugar\"), o \"carimbo\" (o texto que bate na tela e treme, para o fato que fecha uma ideia, como "
                     "\"DIA DO MAR\"; no máximo um a cada 6 segundos), a \"miniatura\" (o estado ou o país do Brasil em "
                     "miniatura ao lado do número, para comparar o tamanho: \"≈ Pernambuco + Alagoas\") e o \"anel\" (as "
                     "ondas que pulsam em volta de um ponto, como um lago ou uma cidade). Use quando a fala pede: o "
                     "contador no número que impressiona, o selo no país que entra na história, a miniatura quando a fala "
                     "compara com o Brasil. O roteiro do 2.0 traz três coisas que o desenho mostra: na frase-guia "
                     "(\"Comece pelo mapa.\"), o \"contorno\" se desenha em volta do lugar; na pergunta que religa "
                     "(\"E a Marinha?\"), a tela fica limpa (o que veio antes sai com \"ate\") e entra uma coisa só, "
                     "como a figurinha com \"emocao\": \"duvida\"; e o número com a régua brasileira vai com o "
                     "\"contador\" e a \"miniatura\" lado a lado. O título do gancho entra palavra por palavra, junto com a voz: escreva-o "
                     "com as mesmas palavras que a fala diz (\"POR QUE A BOLÍVIA TEM MARINHA?\"), e o nome do país sai com "
                     "a bandeira dentro das letras."
                     if video.get("tema_mapa") == "atlas2" else "")
            pedido = ("\n- Visual do mapa deste canal: Atlas, o satélite com os países pintados (o mundo como a NASA fotografou, com "
                    "as fronteiras finas dos países e dos estados; o globo da abertura também é de satélite, no espaço). O mapa é o "
                    "mundo inteiro: a câmera vai de -180 a 180 de longitude e de -85 a 85 de latitude. O recurso principal deste "
                    "visual é o país pintado: o país ou o estado de que a fala trata entra pintado com o \"pintar\" (cor sólida e o "
                    "nome por cima), na palavra que o nomeia. Quando a história muda de dono, a cor muda num evento \"cor\"; quando "
                    "ela se espalha de um lugar para outro, a tinta sai do ponto \"de\"; para comparar o tamanho, o país se solta "
                    "e vai até outro lugar num evento \"mover\", no tamanho real. Cada lado da história tem a sua cor viva "
                    "(verde e laranja, como a referência mostra). O \"destaque\" (o contorno branco com brilho) chama a atenção para "
                    "um país sem pintar. São as fronteiras de hoje: o território de outra época vai com área ou linha. O texto "
                    "também é o deles: a legenda sai na letra moderna, grossa, com a palavra da vez em amarelo, e o título vira o ano grande em letra moderna; para o número "
                    "que surpreende, use a \"etiqueta\" (\"27 anos\" na caixa vermelha e \"andando\" embaixo); para a cidade, o "
                    "\"rotulo\" com \"bandeira\" (o alfinete com a bandeira do país); para o nome da estrada ou do rio, o \"texto\" "
                    "na \"linha\" (com \"so_texto\", só as letras ao longo do país). A rota que atravessa o mapa (a caminhada, a "
                    "estrada, o navio) vai numa \"linha\" com \"seguir\": a câmera anda com a ponta dela, em vez de pular de cena "
                    "em cena; a viagem para um lugar muito longe já sai pelo globo sozinha. A rota do personagem é uma só: cada "
                    "linha começa onde a anterior parou (a do nado também), e o trecho que a narração pula ainda vai na linha, "
                    "senão ele salta de um lugar para outro. O navio é o ícone de barco (\"caravel\", \"cargo-ship\", "
                    "\"fishing-boat\" ou \"sailboat\"), que aqui vira um navio desenhado; quando ele viaja, use o \"mover\", "
                    "e ele anda virado para o lado certo, deixando espuma. O que é especial ou perigoso acende com "
                    "\"brilho\" (a cor do halo) no \"pintar\", no \"icone\" ou na \"linha\", e pulsa com \"pulsar\"; um ou dois por "
                    "cena. Para abrir um assunto novo, a cena pode começar com a volta pelo globo (\"globo\": {}), dentro do "
                    "limite de globos do vídeo; a cena dramática escurece com a luz \"tempestade\", o ambiente \"fumaca\" e o \"escurecer\". "
                    "Os personagens também são os deles: a pessoa real "
                    "vira \"figurinha\" (recortada com contorno branco, com \"nome\" e seta, e \"fala\" no balão; \"tela_cheia\" "
                    "destaca a pessoa na própria foto) ou \"retrato\" (a foto no hexágono, que entra grande e encolhe até o lugar "
                    "e anda pelo \"caminho\"); a foto vem do Commons pelo nome do arquivo em \"imagem\". Todo objeto que a fala cita (o ouro, a coroa do império, o sol, a "
                    "ampulheta, as espadas, o mosquito) vira \"figurinha\" com \"gerar\", no mesmo estilo dos bonequinhos, e "
                    "para dizer que falta algo (\"sem ouro à vista\") ela leva \"riscar\" na palavra; o ícone só marca o mapa "
                    "(o X do obstáculo, o alfinete, a seta). O bonequinho mostra o que sente só onde a fala pede (o povo "
                    "que reclama, quem perde tudo, quem comemora): a cara vai no \"gerar\" (o mesmo pedido do bonequinho, "
                    "mudando só a expressão, como \"angry\", \"crying\", \"happy\", \"giving a thumbs up\", \"surprised\" ou "
                    "\"confused\"), e \"emocao\" (raiva, choro, alegria, joinha, susto ou duvida) com \"emocao_em\" na palavra "
                    "faz o motor mexer o bonequinho de leve, com um efeito pequeno que some sozinho; no máximo uma emoção por "
                    "cena, sem exagero. O objeto ou o desenho "
                    "para a piada (a pimenta deitada sobre o Chile, o país com olhos) vira \"figurinha\" com \"gerar\", o pedido "
                    "em inglês, que o painel desenha e recorta. O visual é moderno do começo ao fim: fotos em "
                    "cor, nada de gravura; os painéis (cartão, gráfico, barras, esquema) saem como cartão branco com letra "
                    "moderna, e o pergaminho e o medalhão não existem aqui (use o cartão e o retrato). As \"zonas\" são só do "
                    f"pergaminho. O painel põe \"tema\": \"{video.get('tema_mapa')}\" no projeto." + globo)
            if em_modo_historia(video):  # 116g: o Atlas único; 116j: sem as frases do Atlas antigo
                return no_molde_da_historia(pedido) + HISTORIA_DO_ATLAS2
            return pedido
        if video.get("tema_mapa") != "satelite":
            return ""
        return ("\n- Visual do mapa deste canal: satélite (o mundo como a NASA fotografou, com as fronteiras finas dos países e "
                "dos estados; o globo da abertura também é de satélite, no espaço). O mapa é o mundo inteiro: a câmera vai de -180 "
                "a 180 de longitude e de -85 a 85 de latitude. Para mostrar o país ou o estado de que a fala trata, use o "
                "\"destaque\" (o contorno branco com brilho, como a referência explica). O visual é moderno do começo ao fim: "
                "fotos em cor, nada de gravura. As \"zonas\" são só do pergaminho. O painel põe "
                "\"tema\": \"satelite\" no projeto.")

    @staticmethod
    def _projeto_no_satelite(pasta: Path) -> bool:
        for com_projeto in takes.pastas_com_projeto(pasta):  # tarefa 100e: no vídeo longo, os projetos dos takes
            try:
                if json.loads((com_projeto / "projeto.json").read_text(encoding="utf-8")).get("tema") in SATELITES:
                    return True
            except (OSError, ValueError, AttributeError):
                pass
        return False

    @staticmethod
    def _creditos_das_fotos(pasta: Path) -> str:
        """Tarefa 48: os créditos das fotos que o projeto do mapa usa (vazio sem foto). Tarefa 61b: e os das fotos do Commons
        que viraram figurinha ou retrato no Atlas."""
        from servidor import figurinhas, fotos_da_internet
        linhas = []
        for com_projeto in takes.pastas_com_projeto(pasta):  # tarefa 100e: no vídeo longo, as fotos de todos os takes
            try:
                projeto = json.loads((com_projeto / "projeto.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(projeto, dict):
                continue
            for parte in (fotos_da_internet.para_a_descricao(com_projeto, projeto),
                          figurinhas.para_a_descricao(com_projeto, projeto)):
                linhas += [linha for linha in parte.splitlines() if linha]
        return "\n".join(dict.fromkeys(linhas))

    def _figurinhas(self, registrar, historia: bool = False):
        """Tarefa 61b: prepara as figurinhas e os retratos do Atlas (Commons ou ComfyUI) antes do motor. O problema da
        máquina (ComfyUI ausente, sem memória) para a etapa com o aviso para o Wedson, sem voltar para a IA. Tarefa 115f:
        no modo história, o desenho sai como ilustração de época."""
        from servidor import figurinhas

        def preparar(pasta, projeto):
            try:
                return figurinhas.preparar(pasta, projeto, self.ctx.comfyui, registrar, historia=historia)
            except figurinhas.SemComfyUI as e:
                raise FaltaramOsDesenhos(str(e)) from e
        return preparar

    def _conta_do_youtube(self, video: dict):
        """A conta do YouTube do perfil (a chave e a cota), para os títulos mais vistos do tema. Sem perfil, nada."""
        from servidor.youtube import ContaDoYouTube
        if video.get("perfil_id") is None or self.ctx.google is None:
            return None
        return ContaDoYouTube.do_perfil(self.ctx.cfg.pasta_dados, video["perfil_id"], self.ctx.google)

    @staticmethod
    def _pedido_da_capa(video: dict, do_material: bool) -> str:
        """Tarefas 47 e 50: o que o pedido do pacote diz das capas (três, para você escolher). O documentário já faz a capa
        dele no quadro-chave."""
        texto = ('- Capas: três alternativas, para o Wedson escolher a melhor, cada uma com um gancho diferente: (1) o número ou '
                 'o fato que surpreende ("1.900 ANOS DE PÉ", "13 ZONAS"); (2) a pergunta ou o mistério curto ("SEM AÇO?"); (3) o '
                 'conflito ou a consequência ("ROMA CONTRA O TEMPO"). Em cada uma, "texto" tem de 2 a 4 palavras em caixa alta '
                 'que completam o título sem repetir (o título conta, a capa provoca), com a palavra-chave principal da '
                 'pesquisa quando couber, e "destaque" é a palavra do texto que vai em amarelo (o número ou a mais forte). ')
        if do_material:
            return texto + ('Em vez de "cena", cada uma usa "instante": um segundo diferente do vídeo final com um quadro forte '
                            '(um rosto, uma ação, contraste alto), pelos tempos da fala acima. O texto ocupa o alto da tela.')
        if takes.e_o_longo(video):  # tarefa 100e: a cena é de um take, e a capa é deitada
            return texto + ('"cena" é o take e a cena dele, como "T2:S05" (as cenas de cada take estão em takes/01/projeto.json, '
                            'takes/02/projeto.json...), diferente em cada alternativa, com a imagem mais forte: um elemento '
                            'central, o protagonista ou o medalhão dele, a foto, a ação ou o número desenhado. A capa do vídeo '
                            'longo é deitada (16:9): o painel desenha o momento mais cheio da cena, sem as legendas e os títulos '
                            'do vídeo, e o texto da capa ocupa o alto, então escolha cenas em que o que importa fica do meio '
                            'para baixo.')
        if video.get("estilo") == "mapa":
            return texto + ('"cena" é o id de uma cena do roteiro (S01, S02...), diferente em cada alternativa, com a imagem '
                            'mais forte: um elemento central, o protagonista ou o medalhão dele, a foto, a ação ou o número '
                            'desenhado. O painel desenha o momento mais cheio da cena, sem as legendas e os títulos do vídeo; o '
                            'texto da capa ocupa o alto da tela, então escolha cenas em que o que importa fica do meio para baixo.')
        return "- Capas: deixe sem o campo capas; a capa deste vídeo já saiu no quadro-chave."

    def _montar_capas(self, video: dict, pasta: Path, capas: list, do_material: bool, registrar) -> None:
        """Tarefas 47 e 50: cada alternativa é o quadro escolhido, sem legenda, com o texto dela por cima (capa-1.jpg a
        capa-3.jpg); a primeira que sair vira o capa.jpg, até você escolher outra na aba Pacote. A capa é um extra do
        pacote: se uma der errado, fica o aviso e as outras (e o pacote) saem assim mesmo."""
        if not do_material and video.get("estilo") != "mapa":
            return  # o documentário faz a capa dele no quadro-chave
        feitas = []
        for n, pedido in enumerate(capas, 1):
            base = pasta / capa.BASE_DA_ALTERNATIVA.format(n=n)
            try:
                if do_material:
                    capa.quadro_do_video(roteiro_de_edicao.video_final(pasta).final, pedido.instante, base)
                else:
                    ref = pedido.cena or (str(pedido.instante) if pedido.instante is not None else "S01")
                    registrar(f"Desenhando a base da capa {n} ({ref}), sem a legenda...")
                    onde, ref = takes.onde_da_capa(pasta, ref)  # tarefa 100e: no vídeo longo, a cena de um take
                    motor = self.ctx.motores.rodar("mapa", onde, ["--capa", ref], self._ao_motor(registrar))
                    if not motor.ok or not (onde / capa.BASE).is_file():
                        raise capa.CapaNaoSaiu(motor.mensagem or "o motor do mapa não desenhou a base")
                    (onde / capa.BASE).replace(base)
                capa.compor(base, pedido.texto, pedido.destaque, pasta / capa.ALTERNATIVA.format(n=n),
                            vertical=video["formato"] == "vertical")
                feitas.append(n)
                registrar(f"Capa {n} pronta: {pedido.texto}")
            except Exception as e:  # noqa: BLE001 (a capa não derruba o pacote)
                registrar(f"Aviso: a capa {n} não saiu ({e}).")
        if feitas:
            capa.escolher(pasta, feitas[0])
            registrar(f"{len(feitas)} capa(s) para você escolher na aba Pacote; a {feitas[0]} já está no {capa.ARQUIVO}.")
        else:
            registrar("Aviso: nenhuma capa saiu. O pacote está pronto; dá para usar um quadro do vídeo.")

    # -------------------------------------------------------------- etapa 6M: o meu material (tarefa 20)
    def _executar_material(self, etapa: dict, video: dict, registrar) -> str | None:
        """Mede cada mídia de material/ (duração, resolução, se tem som) e transcreve as falas das gravações e dos áudios,
        com o tempo de cada palavra, para a decupagem. Rodar de novo só mede o que é novo ou mudou."""
        pasta = Path(video["pasta"])
        self._anotar_midia_comum(video, registrar)  # tarefa 103
        try:
            medido = material.medir_e_transcrever(pasta, self.ctx.voicestudio.transcrever_palavras, registrar)
        except material.MaterialRecusado as e:
            raise FalhaDaEtapa(str(e)) from e
        except VoiceStudioFechado as e:  # fechado, ou aberto e demorando demais (VoiceStudioDemorou)
            raise FalhaDaEtapa(f"{e.mensagem} É ele que transcreve as falas. Depois rode de novo; o que já foi medido fica.") from e
        if video.get("estilo") == "dinamico":  # tarefa 109: as folhas da gameplay, para a decupagem ver
            try:
                folhas_do_material.gerar(pasta, registrar)
            except material.MaterialRecusado as e:
                registrar(f"Aviso: as folhas da gameplay não saíram ({e}); a decupagem escolhe as imagens sem elas.")
        arquivos_com_fala = sum(1 for i in medido.values() if i.get("fala"))
        minutos = sum(i.get("duracao") or 0 for i in medido.values()) / 60
        resumo = (f"Material medido: {len(medido)} arquivo(s), {arquivos_com_fala} com fala, {minutos:.1f} min de gravação. "
                  "A lista está em material/inventario.json e as falas em material/transcricoes/.")
        registrar(resumo)
        contexto.anexar(pasta, resumo)
        return None

    @staticmethod
    def _anotar_midia_comum(video: dict, registrar) -> None:
        """Tarefa 103: no Material dinâmico, a marca do canal, os efeitos sonoros e os emojis de todo vídeo ficam na mídia
        comum do perfil (04_midia_comum, na pasta do estúdio); a 6M anota onde, para o roteiro e o motor usarem."""
        if video.get("estilo") != "dinamico" or not video.get("perfil_estudio"):
            return
        comum = Path(video["perfil_estudio"]) / material.MIDIA_COMUM
        if comum.is_dir():
            material.gravar_midia_comum(Path(video["pasta"]), comum)
            registrar(f"Mídia comum do perfil: {comum}")
        else:
            registrar(f"O perfil ainda não tem a mídia comum ({comum}): a marca do canal, os sons e os emojis de todo vídeo "
                      "ficam nela.")

    def _qualidade_do_dinamico(self, video: dict, pasta: Path, registrar) -> None:
        """Tarefa 105: no Material dinâmico, a qualidade de saída sai do bruto: os quadros por segundo (60 se a gravação
        tem 60) e, no vídeo longo, a altura (4K, 1440p ou 1080p). O Short sai em 1080x1920."""
        if video.get("estilo") != "dinamico":
            return
        roteiro = roteiro_de_edicao.ler((pasta / roteiro_de_edicao.ARQUIVO).read_text(encoding="utf-8"))
        medido = material.inventario(pasta)
        gravacoes = []
        for arquivo in dict.fromkeys(a for a in roteiro.arquivos() if roteiro_de_edicao._e_video(a)):
            medida = medido.get(arquivo) or {}
            if "fps" not in medida:  # medido antes da tarefa 105, ou da mídia comum
                try:
                    medida = material.medir(material.arquivo_do_material(pasta, arquivo))
                except material.MaterialRecusado:
                    continue
            gravacoes.append(medida)
        fps, altura = roteiro_de_edicao.qualidade_pelo_bruto(roteiro.formato, gravacoes)
        roteiro_de_edicao.gravar_qualidade(pasta, fps, altura)
        tela = "1080x1920" if roteiro.formato == "vertical" else f"{altura * 16 // 9}x{altura}"
        registrar(f"Qualidade de saída pelo bruto: {tela} a {fps} quadros por segundo.")

    # -------------------------------------------------------------- etapa 7M: a decupagem (tarefa 22)
    def _executar_decupagem(self, etapa: dict, video: dict, registrar) -> str | None:
        """O Claude lê as transcrições da 6M e a skill do canal e escreve o roteiro de edição: o que fica, o que sai e por
        quê, a ordem e as cenas de apoio. O painel confere pelo esquema do motor de edição e pelo formato do canal."""
        if versao_em_ingles.e_versao(video):  # tarefa 119: na versão em inglês, a 7M é a adaptação da decupagem do original
            return versao_em_ingles.executar_adaptacao(self, etapa, video, registrar)
        pasta = Path(video["pasta"])
        itens = material.listar(pasta)
        if not itens or not all(i["medido"] for i in itens):
            novos = [f"{i['tipo']}/{i['nome']}" for i in itens if not i["medido"]]
            raise FalhaDaEtapa("Rode a etapa 6M (Material) antes: " + (f"ela ainda não mediu {', '.join(novos[:5])}."
                                                                       if novos else "o material ainda não foi medido."))
        comentario = ""
        if etapa["comentario"]:  # correção: parte do roteiro anterior, para "legenda verde" não mexer nos trechos
            if (anterior := self._ultima_versao(pasta, etapa, roteiro_de_edicao.ARQUIVO)):
                shutil.copy2(anterior, pasta / roteiro_de_edicao.ARQUIVO)
            comentario = (f"\nO roteiro de edição anterior está em roteiro-de-edicao.json, nesta pasta. {video['perfil_nome']} pediu "
                          f"esta mudança: {etapa['comentario']}\nEdite esse arquivo: mude só o que {video['perfil_nome']} pediu e "
                          "mantenha o resto igual (trechos, cortes, ordem e cenas de apoio).\n")
        pedido_de_verticais = ("- Cortes verticais: em \"verticais\", marque os vídeos verticais filhos, cada um com um título e "
                               "os trechos que funcionam sozinhos num Short, na duração que a skill do canal pede."
                               if material.opcoes(pasta)["cortes_verticais"] and material.aceita_cortes_verticais(video["formato"])
                               else "")
        resumo, referencia = self._resumo_do_material(itens), REFERENCIA_DA_EDICAO.read_text(encoding="utf-8")
        if video.get("estilo") == "dinamico":  # tarefa 102: as regras de qualidade da sessão do Zelda e a mídia comum
            comum = material.midia_comum_para_o_pedido(pasta)
            resumo += ("\n\nA mídia comum do perfil (a marca do canal, os efeitos sonoros, os emojis e as músicas de todo vídeo), "
                       "pelo caminho \"comum/…\" no roteiro:\n" + comum) if comum else ""
            if (folhas := folhas_do_material.para_o_pedido(pasta)):  # tarefa 109
                resumo += ("\n\nAs folhas da gameplay: uma miniatura a cada 2 s, com o tempo no arquivo. Abra com a ferramenta "
                           "Read as que precisar e escolha, para cada frase, o segundo da gravação que mostra o que a fala diz:\n"
                           + folhas)
            referencia += "\n\n---\n\n" + REFERENCIA_DO_DINAMICO.read_text(encoding="utf-8")
        texto = (PEDIDOS / "decupagem.md").read_text(encoding="utf-8").format(
            quem=video["perfil_nome"], canal=video["canal_nome"], formato=video["formato"].capitalize(), titulo=video["titulo"],
            contexto_canal=self._contexto_do_canal(video), comentario=comentario, material=resumo,
            formato_roteiro=video["formato"], verticais=pedido_de_verticais, referencia=referencia)
        antes = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, video, texto, registrar)
        self._exigir_contexto(pasta, antes, "a decupagem")
        try:
            roteiro = roteiro_de_edicao.validar(pasta)
        except roteiro_de_edicao.RoteiroInvalido as e:
            raise FalhaDaEtapa(str(e)) from e
        if roteiro.formato != video["formato"]:
            raise FalhaDaEtapa(f"O roteiro de edição saiu no formato {roteiro.formato}, mas o vídeo é {video['formato']}. "
                               "Rode de novo.")
        sem_porque = [t.id for t in roteiro.trechos if not t.motivo.strip()] + \
                     [f"o corte de {c.arquivo} em {c.inicio} s" for c in roteiro.cortes if not c.motivo.strip()]
        if sem_porque:  # a decupagem é "o que fica, o que sai e por quê": sem o porquê, você não tem como conferir
            raise FalhaDaEtapa(f"A decupagem não disse por que ficam ou saem: {', '.join(sem_porque)}. Rode de novo.")
        sessao = self._revisar_a_decupagem(video, pasta, resultado.sessao, registrar)  # tarefa 109
        roteiro = roteiro_de_edicao.validar(pasta)
        self._qualidade_do_dinamico(video, pasta, registrar)  # tarefa 105
        registrar(f"Roteiro de edição conferido: {len(roteiro.trechos)} trechos, {roteiro.duracao:.0f} s, {len(roteiro.cortes)} cortes. "
                  "Esperando a sua aprovação.")
        return sessao

    def _revisar_a_decupagem(self, video: dict, pasta: Path, sessao: str | None, registrar) -> str | None:
        """Tarefa 109: no Material dinâmico, a decupagem confere, na mesma conversa, a folha da edição (o que aparece na tela
        no meio de cada trecho, com a fala) e corrige a imagem que não mostra o que a fala diz. Se a revisão estragar o
        roteiro, volta o de antes. Nos outros estilos, nada muda."""
        if video.get("estilo") != "dinamico":
            return sessao
        arquivo = pasta / roteiro_de_edicao.ARQUIVO
        antes = arquivo.read_bytes()
        folhas_do_material.folha_da_edicao(pasta, roteiro_de_edicao.validar(pasta))
        registrar("Revisão da decupagem: a IA confere a imagem de cada trecho pela folha da edição.")
        texto = (PEDIDOS / "revisao-da-decupagem.md").read_text(encoding="utf-8").format(folha=folhas_do_material.FOLHA_DA_EDICAO)
        resultado = self.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao),
                                          video["perfil_id"], registrar)
        if not resultado.ok:
            arquivo.write_bytes(antes)
            registrar("A revisão da decupagem não terminou; o roteiro fica como a decupagem deixou.")
            return sessao
        if arquivo.read_bytes() == antes:
            registrar("A IA conferiu a folha da edição e não precisou mudar nada.")
        else:
            try:
                folhas_do_material.folha_da_edicao(pasta, roteiro_de_edicao.validar(pasta))
                registrar("A IA corrigiu o roteiro de edição pela folha da edição.")
            except roteiro_de_edicao.RoteiroInvalido as e:
                arquivo.write_bytes(antes)
                registrar(f"A revisão estragou o roteiro de edição ({e}); voltou o da decupagem.")
        return resultado.sessao or sessao

    # -------------------------------------------------------------- etapas 8M e 9M: quadro-chave e montagem (tarefa 23)
    def _executar_quadro_chave_material(self, etapa: dict, video: dict, registrar) -> str | None:
        """O motor de edição desenha o começo, o meio e o fim do vídeo, com a legenda e as cenas de apoio. Com um pedido
        de correção, o Claude muda antes no roteiro de edição só o que foi pedido."""
        pasta = Path(video["pasta"])
        self._marca_dagua(video)
        sessao = None
        if etapa["comentario"]:
            sessao, _guardado = self._editar_roteiro_pelo_pedido(etapa, video, registrar, "viu o quadro-chave", "08M-correcao")
        try:
            roteiro_de_edicao.validar(pasta)
        except roteiro_de_edicao.RoteiroInvalido as e:
            raise FalhaDaEtapa(str(e)) from e
        roteiro_de_edicao.gravar_nome_do_video(pasta, nome_do_mp4(video))
        self._qualidade_do_dinamico(video, pasta, registrar)  # tarefa 105
        registrar("Desenhando os quadros do começo, do meio e do fim pelo motor de edição...")
        motor = self.ctx.motores.rodar("edicao", pasta, ["--quadros", INSTANTES_DO_QUADRO_CHAVE], self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        if len(list((pasta / "quadro-chave").glob("*.png"))) < 3:
            raise FalhaDaEtapa("O motor não desenhou os três quadros. Veja o log.")
        registrar("Quadro-chave pronto; esperando a sua aprovação.")
        return sessao

    def _executar_montagem_material(self, etapa: dict, video: dict, registrar) -> None:
        self._montar_material(Path(video["pasta"]), video, registrar)

    def _montar_material(self, pasta: Path, video: dict, registrar) -> None:
        """A prévia rápida (para o ritmo) e o vídeo final em 1080p, com a timeline do Premiere ao lado. Interrompida, a
        montagem continua de onde parou: a prévia desta mesma montagem fica, e o motor aproveita os trechos já montados
        em _montagem/edicao/."""
        self._marca_dagua(video)
        self._qualidade_do_dinamico(video, pasta, registrar)  # tarefa 105: o ajuste pode ter trocado a gravação
        final, previa, _duracao = roteiro_de_edicao.video_final(pasta)
        roteiro = pasta / roteiro_de_edicao.ARQUIVO
        continua = not final.exists() and previa.exists() and previa.stat().st_mtime >= roteiro.stat().st_mtime
        anteriores = [] if continua else [p for p in roteiro_de_edicao.saidas(pasta) if p.exists()]
        if anteriores:
            destino = self._pasta_de_versao(pasta, "09M-montagem")
            for a in anteriores:
                shutil.move(str(a), str(destino / a.name))
            registrar("O vídeo anterior foi guardado em versoes/.")
        if continua:
            registrar("A prévia desta montagem já estava pronta: continuando pelo vídeo final.")
        else:
            registrar("Prévia rápida (metade da resolução) para conferir o ritmo...")
            rapida = self.ctx.motores.rodar("edicao", pasta, ["--rapido"], self._ao_motor(registrar))
            if not rapida.ok:
                raise FalhaDaEtapa(rapida.mensagem)
            self.ctx.eventos.publicar("previa", {"video_id": video["id"]})
        registrar("Montando o vídeo final em 1080p com a NVIDIA (NVENC)...")
        pronto = self.ctx.motores.rodar("edicao", pasta, [], self._ao_motor(registrar))
        if not pronto.ok:
            raise FalhaDaEtapa(pronto.mensagem)
        if not final.exists():
            raise FalhaDaEtapa(f"O motor terminou, mas o {final.name} não apareceu na pasta. Veja o log e rode de novo.")
        registrar(f"Vídeo pronto: {final.name}, com a timeline do Premiere ao lado.")
        self._limpar_sobras(pasta, registrar)

    def _ajustes_material(self, etapa: dict, video: dict, registrar) -> str | None:
        """Como no outro jeito: o pedido de ajuste vale uma vez. O Claude edita o roteiro de edição (só o que foi pedido),
        o motor remonta aproveitando os trechos que não mudaram, e o vídeo final é conferido."""
        pasta = Path(video["pasta"])
        sessao = None
        if etapa["comentario"]:
            sessao, guardado = self._editar_roteiro_pelo_pedido(etapa, video, registrar, "assistiu ao vídeo final", "10-ajuste")
            for saida in roteiro_de_edicao.saidas(pasta):
                if saida.exists():
                    shutil.move(str(saida), str(guardado / saida.name))
            registrar("O vídeo anterior foi guardado em versoes/. Montando de novo...")
        log_da_montagem = None
        if not roteiro_de_edicao.video_final(pasta).final.exists():
            anotar, linhas = _com_log(registrar)  # o aviso de CPU da remontagem vai para a conferência
            self._montar_material(pasta, video, anotar)
            log_da_montagem = "\n".join(linhas)
        try:
            self._conferir_video(video, registrar, log_da_montagem)
        except PrecisaOuvir as e:  # a parada para você assistir leva a sessão do ajuste (reprovar depois continua dela)
            raise PrecisaOuvir(str(e), sessao=e.sessao or sessao) from e
        return sessao

    def _editar_roteiro_pelo_pedido(self, etapa: dict, video: dict, registrar, momento: str, rotulo: str) -> tuple[str | None, Path]:
        """O Claude muda no roteiro de edição só o que foi pedido (na 8M ou no ajuste). O roteiro anterior vai para
        versoes/ e volta se o Claude estragar; voltando de perguntas ou do limite, vale a cópia guardada antes (não a do
        roteiro já meio editado). Feito, o pedido sai da etapa (fica no CONTEXTO.md) e a versão sobe. Devolve a sessão e
        a pasta da versão guardada."""
        pasta = Path(video["pasta"])
        arquivo = pasta / roteiro_de_edicao.ARQUIVO
        prefixo = f"{rotulo}-v{etapa['versao']}"
        guardados = sorted((pasta / "versoes").glob(f"{prefixo}-*"), key=lambda p: p.stat().st_mtime)
        if etapa["retomar"] and guardados and (guardados[-1] / arquivo.name).exists():
            guardar = guardados[-1]
        else:
            guardar = self._pasta_de_versao(pasta, prefixo)
            shutil.copy2(arquivo, guardar / arquivo.name)
        texto = (PEDIDOS / "ajustes-material.md").read_text(encoding="utf-8").format(
            quem=video["perfil_nome"], canal=video["canal_nome"], titulo=video["titulo"], comentario=etapa["comentario"],
            momento=momento, contexto_canal=self._contexto_do_canal(video), referencia=REFERENCIA_DA_EDICAO.read_text(encoding="utf-8"))
        texto += versao_em_ingles.regra_dos_ajustes(video)  # tarefa 119: na versão em inglês, os cartões ficam em inglês
        marca = contexto.marca(pasta)
        sessao = self._rodar_claude(etapa, video, texto, registrar).sessao
        try:
            self._exigir_contexto(pasta, marca, "a correção")
            if (roteiro := roteiro_de_edicao.validar(pasta)).formato != video["formato"]:
                raise FalhaDaEtapa(f"O roteiro de edição saiu no formato {roteiro.formato}, mas o vídeo é {video['formato']}.")
        except (roteiro_de_edicao.RoteiroInvalido, FalhaDaEtapa) as e:
            shutil.copy2(guardar / arquivo.name, arquivo)
            raise FalhaDaEtapa(f"{e} O roteiro anterior voltou; peça de novo.") from e
        roteiro_de_edicao.gravar_nome_do_video(pasta, nome_do_mp4(video))
        registrar("Roteiro de edição mudado conforme o pedido.")
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE etapa SET comentario = NULL, versao = versao + 1 WHERE id = ?", (etapa["id"],))
        return sessao, guardar

    # -------------------------------------------------------------- etapa 10: ajustes e vídeo final
    def _executar_ajustes(self, etapa: dict, video: dict, registrar) -> str | None:
        """Com pedido de ajuste, o Claude mexe no projeto e o pedido é dado por feito. Depois, sempre: narra o que ficou
        sem áudio (ou com áudio de outra fala), remonta se o vídeo saiu da pasta e confere o vídeo final.
        Rodar de novo, depois de uma falha ou de você ouvir uma parte, continua daí, sem pedir o mesmo ajuste outra vez."""
        pasta = Path(video["pasta"])
        if video.get("jeito") == "material":
            return self._ajustes_material(etapa, video, registrar)
        if video["estilo"] == "documentario":
            return self._ajustes_documentario(etapa, video, registrar)
        if takes.e_o_longo(video):
            return self._ajustes_do_longo(etapa, video, registrar)
        sessao = self._aplicar_ajuste(etapa, video, registrar) if etapa["comentario"] else None
        self._narrar_montar_e_conferir(pasta, video, registrar, self._montar, sessao)
        return sessao

    def _ajustes_do_longo(self, etapa: dict, video: dict, registrar) -> None:
        """Tarefa 100e: o vídeo longo inteiro. O ajuste é feito no take do trecho (cada take tem o seu projeto e a sua
        aprovação); aqui o painel junta de novo se o vídeo saiu da pasta, confere o vídeo inteiro e mostra a emenda que
        aparece, com o tempo dela."""
        pasta = Path(video["pasta"])
        if etapa["comentario"]:
            with self.ctx.banco.conexao() as con:
                con.execute("UPDATE etapa SET comentario = NULL WHERE id = ?", (etapa["id"],))
            contexto.anexar(pasta, f"Pedido de ajuste no vídeo longo: {etapa['comentario']} (o ajuste é feito no take).")
            onde = takes.onde_esta_cada_take(pasta)
            raise PrecisaOuvir("No vídeo longo, o ajuste é feito no take" + (f" ({onde})" if onde else "") + ": abra o take do "
                               "trecho, peça o ajuste na etapa Ajustes e vídeo final dele e aprove de novo. O painel junta "
                               "os takes outra vez.")
        log_da_montagem = None
        if not (pasta / nome_do_mp4(video)).exists():
            anotar, linhas = _com_log(registrar)
            self._juntar_os_takes(pasta, video, anotar)
            log_da_montagem = "\n".join(linhas)
        avisos = takes.avisos_da_juncao(pasta)
        try:
            self._conferir_video(video, registrar, log_da_montagem)
        except PrecisaOuvir as e:
            raise PrecisaOuvir(f"{e} Além disso, " + "; ".join(avisos) + "." if avisos else str(e)) from e
        if avisos:
            raise PrecisaOuvir("Vídeo longo conferido, mas " + "; ".join(avisos) + ". Assista esses pontos e aprove, ou peça "
                               "o ajuste no take.")
        registrar("As emendas entre os takes estão lisas.")

    def _narrar_montar_e_conferir(self, pasta: Path, video: dict, registrar, montar, sessao: str | None) -> None:
        """O fim da etapa 10, no mapa e no documentário: narra o que ficou sem áudio (ou com áudio de outra fala), remonta
        se o vídeo saiu da pasta e confere o vídeo final. A fala repetida entre cenas ou seções (tarefa 30) é conferida
        sempre, não só quando há pedido de ajuste: aprovar uma parte ouvida, ou rodar de novo depois de uma falha, roda a
        etapa outra vez já sem o pedido, e o vídeo final não pode sair sem o aviso. Ele vai junto de qualquer parada."""
        repetida = self._aviso_de_fala_repetida(pasta, pasta / "roteiro.md")
        projeto, _motor = self._projeto_para_conferir(pasta)
        try:
            sem_audio = [c["id"] for c in projeto["cenas"] if not (pasta / "audio" / f"{c['id']}.wav").exists()]
            if sem_audio or conferencia.audio_velho(pasta, projeto):
                self._narrar_e_conferir(pasta, registrar)
            log_da_montagem = None
            if not (pasta / projeto["arquivo_saida"]).exists():
                anotar, linhas = _com_log(registrar)  # o aviso de CPU da remontagem vai para a conferência
                montar(pasta, video, anotar)
                log_da_montagem = "\n".join(linhas)
            self._conferir_video(video, registrar, log_da_montagem)
        except PrecisaOuvir as e:
            raise PrecisaOuvir(f"{e} Além disso, {repetida}" if repetida else str(e), sessao=e.sessao or sessao) from e
        if repetida:
            raise PrecisaOuvir(f"Vídeo final conferido, mas {repetida} Assista e aprove, ou peça um ajuste.", sessao=sessao)

    def _aplicar_ajuste(self, etapa: dict, video: dict, registrar) -> str | None:
        """O Claude mexe no projeto. O projeto e o vídeo anteriores vão para versoes/; se o Claude estragar o projeto,
        o anterior volta. Feito o ajuste, o pedido sai da etapa (fica no CONTEXTO.md)."""
        pasta = Path(video["pasta"])
        arquivo = pasta / "projeto.json"
        guardar = self._pasta_de_versao(pasta, f"10-ajuste-v{etapa['versao']}")
        shutil.copy2(arquivo, guardar / "projeto.json")
        antes = json.loads(arquivo.read_text(encoding="utf-8"))
        texto = (PEDIDOS / "ajustes-mapa.md").read_text(encoding="utf-8").format(
            canal=video["canal_nome"], titulo=video["titulo"], contexto_canal=self._contexto_do_canal(video),
            quem=video["perfil_nome"], comentario=etapa["comentario"], referencia=REFERENCIA_DO_MAPA.read_text(encoding="utf-8"))
        texto += regras_do_molde_no_ajuste(antes)  # tarefa 116j
        marca = contexto.marca(pasta)
        sessao = self._rodar_claude(etapa, video, texto, registrar).sessao
        try:
            self._exigir_contexto(pasta, marca, "o ajuste")
            self._completar_o_projeto(arquivo, video, registrar, antes=antes)  # tarefa 98: o ajuste mantém o formato
        except (FalhaDaEtapa, ProjetoInvalido) as e:
            shutil.copy2(guardar / "projeto.json", arquivo)
            registrar("O projeto anterior foi restaurado; o ajuste não foi aplicado.")
            raise FalhaDaEtapa(str(e)) from e
        for saida in saidas_do_video(antes["arquivo_saida"]):
            if (pasta / saida).exists():
                shutil.move(str(pasta / saida), str(guardar / saida))
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE etapa SET comentario = NULL, versao = versao + 1 WHERE id = ?", (etapa["id"],))
        registrar("Ajuste aplicado no projeto; o vídeo anterior foi guardado em versoes/.")
        return sessao

    def _conferir_video(self, video: dict, registrar, log_da_montagem: str | None = None) -> None:
        """Sem log (não remontou aqui), vale o log da etapa Montagem: é nele que está o aviso de CPU, se houve."""
        pasta = Path(video["pasta"])
        fps = 30.0
        tamanho = None
        if video.get("jeito") == "material":  # o meu material: o vídeo dura o que os trechos do roteiro de edição somam
            arquivo, _previa, duracao = roteiro_de_edicao.video_final(pasta)
            montagem = "montagem-material"  # o log da 9M (o aviso de CPU vem dele)
            roteiro = roteiro_de_edicao.ler((pasta / roteiro_de_edicao.ARQUIVO).read_text(encoding="utf-8"))
            fps = float(roteiro.fps)  # tarefa 105: 60 no Material dinâmico, quando o bruto tem 60
            if roteiro.formato == "longo" and roteiro.altura != 1080:
                tamanho = (roteiro.altura * 16 // 9, roteiro.altura)
        elif takes.e_o_longo(video):  # tarefa 100e: o vídeo inteiro, juntado dos takes (a junção mediu a duração)
            juncao = takes.da_juncao(pasta)
            arquivo, duracao, montagem = pasta / nome_do_mp4(video), juncao.get("duracao"), "montagem"
            fps = float(juncao.get("fps", 30))
        else:
            projeto, _motor = self._projeto_para_conferir(pasta)
            arquivo, duracao, montagem = pasta / projeto["arquivo_saida"], conferencia.duracao_da_narracao(pasta, projeto), "montagem"
            fps = float(projeto.get("fps", 30))  # tarefa 92: 60 no Atlas 2.0
        if log_da_montagem is None:
            with self.ctx.banco.conexao() as con:
                log = con.execute("SELECT i.log FROM item_fila i JOIN etapa e ON e.id = i.etapa_id"
                                  " WHERE e.alvo_tipo = 'video' AND e.alvo_id = ? AND e.chave = ? ORDER BY i.id DESC LIMIT 1",
                                  (video["id"], montagem)).fetchone()
            log_da_montagem = Path(log["log"]).read_text(encoding="utf-8") if log and Path(log["log"]).exists() else ""
        registrar("Conferindo o vídeo final: volume, pico, quadros pretos, sincronia, resolução e codificação...")
        relatorio = self.ctx.conferente.conferir(arquivo, video["formato"], duracao, log_da_montagem, fps,
                                                 **({"tamanho": tamanho} if tamanho else {}))
        (pasta / "conferencia-video.json").write_text(json.dumps(relatorio.para_json(), ensure_ascii=False, indent=2), encoding="utf-8")
        for i in relatorio.itens:
            registrar(f"{'ok' if i.ok else 'ATENÇÃO'} · {i.nome}: {i.detalhe}")
        if not relatorio.ok:
            raise PrecisaOuvir("Conferência do vídeo final: " + "; ".join(f"{i.nome} ({i.detalhe})" for i in relatorio.problemas()) +
                               ". Assista e aprove, ou peça um ajuste.")
        registrar("Vídeo final conferido; esperando a sua aprovação.")

    # -------------------------------------------------------------- etapa 12: métricas e a skill do canal
    def _executar_metricas(self, etapa: dict, video: dict, registrar) -> str | None:
        pasta, canal = Path(video["pasta"]), Path(video["canal_pasta"])
        publicacao = metricas.ler_publicacao(pasta)
        if publicacao.get("decisao") != "validou":
            raise FalhaDaEtapa(SEM_DECISAO)
        numeros = "\n".join(f"- {json.dumps(l, ensure_ascii=False)}" for l in metricas.leituras(pasta)) or "- (nenhuma leitura ainda)"
        numeros += f"\n- Retenção: {publicacao.get('retencao', 'não informada')}%; taxa de cliques: {publicacao.get('ctr', 'não informada')}%"
        skill = skill_do_canal.atual(canal)
        comentario = (f"\n- Você já propôs antes, e o {video['perfil_nome']} pediu para mudar: {etapa['comentario']}"
                      if etapa["comentario"] else "")
        texto = (PEDIDOS / "skill-do-canal.md").read_text(encoding="utf-8").format(
            quem=video["perfil_nome"], canal=video["canal_nome"], formato=video["formato"], canal_modelo=video["canal_modelo"],
            titulo=video["titulo"], numero=f"{video['numero']:02d}", porque=publicacao.get("porque") or "(sem motivo escrito)",
            metricas=numeros, contexto_canal=self._contexto_do_canal(video, com_skill=False), versao=skill[0] if skill else 0,
            skill=skill[1] if skill else "(o canal ainda não tem skill: esta proposta é a primeira versão)",
            hoje=f"{datetime.now():%d/%m/%Y}", comentario=comentario)
        marca = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, video, texto, registrar)
        self._exigir_contexto(pasta, marca, "a etapa")
        proposta = pasta / skill_do_canal.PROPOSTA
        if not proposta.is_file() or "## O que muda" not in proposta.read_text(encoding="utf-8"):
            raise FalhaDaEtapa("O Claude não entregou a proposta da skill (skill-proposta.md, com a seção O que muda). Rode de novo.")
        registrar("Proposta da skill do canal pronta; esperando a sua aprovação.")
        return resultado.sessao

    # -------------------------------------------------------------- etapa 7: quadro-chave do mapa
    def _aviso_de_fala_repetida(self, pasta: Path, roteiro: Path) -> str | None:
        """Tarefa 30: a mesma frase em duas cenas (ou seções) sai duas vezes no vídeo, e a conferência por cena não vê.
        Devolve o aviso, ou None. Não trava: você decide."""
        projeto, _motor = self._projeto_para_conferir(pasta)
        texto_do_roteiro = roteiro.read_text(encoding="utf-8") if roteiro.exists() else ""
        achados = repeticao.trechos_repetidos([(c["id"], c.get("fala") or c["texto"]) for c in projeto["cenas"]], texto_do_roteiro)
        if not achados:
            return None
        nome = "seções" if "secoes" in projeto else "cenas"
        return f"a fala repete trechos entre {nome}, e a voz diria duas vezes: {repeticao.resumo(achados)}."

    @staticmethod
    def _voz_do_canal(video: dict) -> dict:
        return {"perfil": video["voz_id"], "nome": video["voz_nome"], "modelo": "omnivoice",
                "idioma": IDIOMA_DA_NARRACAO, "velocidade": 1.0, "num_step": 32}

    def _executar_quadro_chave(self, etapa: dict, video: dict, registrar) -> str | None:
        pasta = Path(video["pasta"])
        self._marca_dagua(video)
        if video["estilo"] == "documentario":
            return self._quadro_chave_documentario(etapa, video, registrar)
        if video["estilo"] != "mapa":
            raise FalhaDaEtapa("O quadro-chave deste estilo ainda não está pronto no painel.")
        if (pedido_de_correcao := correcao_das_cenas.ler(pasta)) is not None:  # tarefa 122i: só as cenas escolhidas
            return self._corrigir_as_cenas(etapa, video, pedido_de_correcao, registrar)
        roteiro = pasta / "roteiro.md"
        if not roteiro.exists():
            raise FalhaDaEtapa("Falta o roteiro.md aprovado. Refaça a etapa Roteiro.")
        comentario = (f"\nO quadro-chave anterior foi reprovado. O que o Wedson pediu para mudar: {etapa['comentario']}\n"
                      if etapa["comentario"] else "")
        original.garantir_quadros(self.ctx.ytdlp, pasta, registrar)  # tarefa 35: o vídeo de antes ganha as folhas
        folhas = original.folhas_do_original(pasta)
        visual = ("\n- O vídeo original está quadro a quadro em " + ", ".join(f"{original.PASTA_DOS_QUADROS}/{f}" for f in folhas) +
                  " (um quadro por fala, com o tempo e a frase). Abra com a ferramenta Read e use como referência do que mostrar "
                  "em cada momento e do ritmo das trocas; refaça no estilo do canal, com os elementos do motor, sem copiar imagem "
                  "nem texto da tela.") if folhas else ""
        tela, nota_do_take = self._tela_do_quadro_chave(video)
        texto = (PEDIDOS / "quadro-chave-mapa.md").read_text(encoding="utf-8").format(
            canal=video["canal_nome"], titulo=video["titulo"], contexto_canal=self._contexto_do_canal(video),
            comentario=comentario, roteiro=roteiro.read_text(encoding="utf-8").strip(),
            referencia=REFERENCIA_DO_MAPA.read_text(encoding="utf-8"), original_visual=visual,
            tema=self._visual_do_mapa(video), tela=tela, take=nota_do_take)
        voz_narrada = None
        if video.get("narra_antes"):  # tarefa 121: as cenas já narradas e o tempo real de cada fala
            texto += narracao_antes.CENAS_PRONTAS.format(tempos=narracao_antes.tempos_para_o_pedido(
                pasta, narracao_antes.falas(roteiro.read_text(encoding="utf-8"))))
            try:
                voz_narrada = json.loads((pasta / "projeto.json").read_text(encoding="utf-8")).get("voz")
            except (OSError, ValueError):
                voz_narrada = None
        marca_do_roteiro = hashlib.sha1(roteiro.read_bytes()).hexdigest()
        guardado = self._projeto_sem_desenhos(pasta, marca_do_roteiro, etapa)
        if guardado is not None:  # tarefa 115j
            registrar("O projeto da rodada anterior ficou pronto e faltaram só os desenhos do ComfyUI: refazendo os desenhos, "
                      "sem pedir o projeto ao Claude de novo.")
            (pasta / "projeto.json").write_text(json.dumps(guardado["projeto"], ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8")
            sessao = guardado.get("sessao")
        else:
            antes = contexto.marca(pasta)
            resultado = self._rodar_claude(etapa, video, texto, registrar)
            if contexto.marca(pasta) == antes:
                raise FalhaDaEtapa("O Claude não atualizou o CONTEXTO.md do vídeo, então a etapa não conclui. Rode de novo.")
            sessao = resultado.sessao
        if (voz_narrada or {}).get("perfil"):  # tarefa 121: o projeto reescrito sem a voz volta com a voz que narrou
            self._repor_a_voz(pasta / "projeto.json", voz_narrada)
        try:
            sessao = self._projeto_aceito(video, sessao, registrar)
        except FaltaramOsDesenhos:
            projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
            (pasta / PROJETO_SEM_DESENHOS).write_text(json.dumps(
                {"roteiro": marca_do_roteiro, "sessao": sessao, "projeto": projeto}, ensure_ascii=False), encoding="utf-8")
            raise
        sessao, restam = self._revisar_o_desenho(video, sessao, registrar)
        registrar("Projeto de cenas conferido. Desenhando os quadros do começo, do meio e do fim...")
        motor = self.ctx.motores.rodar("mapa", pasta, ["--quadros", INSTANTES_DO_QUADRO_CHAVE],
                                       lambda ev: registrar(ev.get("mensagem") or f"{ev.get('fase')}: {ev.get('feito', '')}/{ev.get('total', '')}"))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        if len(list((pasta / "quadro-chave").glob("*.png"))) < 3:
            raise FalhaDaEtapa("O motor não desenhou os três quadros. Veja o log.")
        avisos = []
        if (aviso := self._aviso_de_fala_repetida(pasta, roteiro)):
            avisos.append(f"{aviso} Aprove assim ou peça correção dizendo onde cortar.")
        if restam:
            avisos.append(f"a conferência do desenho ainda acha {len(restam)} problema(s) depois da revisão da IA: "
                          + "; ".join(f"[{p.get('cena')}] {p.get('texto')}" for p in restam[:6])
                          + (f" (e mais {len(restam) - 6} em quadro-chave/revisao/relatorio.json)" if len(restam) > 6 else "")
                          + ". As folhas com todas as cenas estão em quadro-chave/revisao. Aprove assim ou peça correção.")
        if avisos:
            raise PrecisaOuvir("Quadro-chave pronto, mas " + " Além disso, ".join(avisos), sessao=sessao)
        registrar("Quadro-chave pronto; esperando a sua aprovação.")
        return sessao

    @staticmethod
    def _repor_a_voz(arquivo: Path, voz: dict) -> None:
        """Tarefa 121: o projeto que o Claude escreveu sem a voz ganha a voz que já narrou as cenas."""
        try:
            projeto = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # o painel recusa o projeto na conferência, com o motivo
        if isinstance(projeto, dict) and not (projeto.get("voz") or {}).get("perfil"):
            projeto["voz"] = voz
            arquivo.write_text(json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def _projeto_sem_desenhos(pasta: Path, marca_do_roteiro: str, etapa: dict) -> dict | None:
        """Tarefa 115j: o projeto que a rodada anterior deixou pronto quando só o desenho falhou, ou None. Vale uma vez, com
        o mesmo roteiro e sem reprovação com comentário (aí o Claude faz o projeto de novo)."""
        arquivo = pasta / PROJETO_SEM_DESENHOS
        if not arquivo.exists():
            return None
        try:
            guardado = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            guardado = None
        arquivo.unlink(missing_ok=True)
        if (etapa["comentario"] or not isinstance(guardado, dict) or guardado.get("roteiro") != marca_do_roteiro
                or not isinstance(guardado.get("projeto"), dict)):
            return None
        return guardado

    @staticmethod
    def _tela_do_quadro_chave(video: dict) -> tuple[str, str]:
        """Tarefa 100d: a tela do pedido do quadro-chave e, no take do vídeo longo, a nota que explica o take ao Claude. O
        Short recebe o pedido de sempre."""
        if video.get("relacao") != "take":
            return "Vertical, 1080x1920", ""
        take = takes.do_projeto(Path(video["pasta"]))
        if take is None:
            raise FalhaDaEtapa(f"Falta o {takes.DO_TAKE} deste take. Aprove de novo o roteiro do vídeo longo.")
        return takes.TELA, takes.nota_do_quadro_chave(take)

    def _completar_o_projeto(self, arquivo: Path, video: dict, registrar, antes: dict | None = None) -> None:
        """O que o painel põe no projeto do mapa: a voz, o MP4, o visual e o laço do Short. Tarefa 100d: no take do vídeo
        longo, o formato deitado, sem laço, com a câmera de entrada, o fim limpo e os capítulos do take. "antes" é o
        projeto anterior ao ajuste (ele mantém a voz, o MP4, o visual, o laço e o formato que o vídeo já tinha)."""
        take = takes.do_projeto(Path(video["pasta"])) if video.get("relacao") == "take" else None
        if antes is not None:
            validar_e_completar(arquivo, antes["voz"], antes["arquivo_saida"], antes.get("tema"),
                                self._figurinhas(registrar, historia=bool(antes.get("historia"))),
                                laco=bool(antes.get("laco")), formato=antes.get("formato"), take=take,
                                historia=bool(antes.get("historia")))  # tarefa 115: o ajuste mantém o modo
            return
        voz = self._voz_do_canal(video)
        if video.get("narra_antes"):  # tarefa 121: a voz que já narrou fica, e as cenas têm de ser as do roteiro
            try:
                atual = json.loads(arquivo.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                atual = {}
            if (atual.get("voz") or {}).get("perfil"):
                voz = atual["voz"]
            roteiro = Path(video["pasta"]) / "roteiro.md"
            if roteiro.exists() and isinstance(atual, dict):
                texto_do_roteiro = roteiro.read_text(encoding="utf-8")
                if (diferentes := narracao_antes.cenas_diferentes(atual, narracao_antes.falas(texto_do_roteiro))):
                    raise ProjetoInvalido("; ".join(diferentes) + ". As cenas já foram narradas: mantenha o id e a fala "
                                          "de cada uma, sem dividir nem juntar")
                # a pronúncia é a do roteiro, que a narração já usou: mudar aqui narraria as frases de novo na montagem
                lidos = narracao_antes.pronuncia(texto_do_roteiro)
                if atual.get("pronuncia") != (lidos or None):
                    if lidos:
                        atual["pronuncia"] = lidos
                    else:
                        atual.pop("pronuncia", None)
                    arquivo.write_text(json.dumps(atual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        validar_e_completar(arquivo, voz, nome_do_mp4(video), video.get("tema_mapa"),
                            self._figurinhas(registrar, historia=em_modo_historia(video)),
                            laco=video["formato"] == "vertical",  # 12/11: o Short em laço
                            formato="deitado" if take is not None else None, take=take,
                            historia=em_modo_historia(video))  # tarefa 115

    def _projeto_aceito(self, video: dict, sessao: str | None, registrar) -> str | None:
        """Tarefa 55: o painel confere o projeto.json (os elementos e as fotos do Commons). O que ele recusa volta para a
        IA na mesma sessão, com o motivo e os nomes parecidos da foto, até CORRECOES_DO_PROJETO vezes; só então a etapa
        falha. No Short 16 a IA deixou a foto de fora por não ter certeza do nome, e um nome errado derrubava a etapa."""
        pasta = Path(video["pasta"])
        for tentativa in range(CORRECOES_DO_PROJETO + 1):
            try:
                self._completar_o_projeto(pasta / "projeto.json", video, registrar)
                return sessao
            except ProjetoInvalido as e:
                if tentativa == CORRECOES_DO_PROJETO:
                    raise FalhaDaEtapa(str(e)) from e
                registrar(f"O painel recusou o projeto ({e}); a IA corrige na mesma sessão.")
                texto = (f"O painel conferiu o projeto.json e ele não serve: {e}\n\nCorrija no projeto.json só o que esse "
                         "motivo aponta. Numa foto, troque pelo nome certo do arquivo no Commons (de preferência um dos "
                         "parecidos que o painel achou, se mostrar a mesma coisa) ou por outra foto que demonstre o mesmo fato. "
                         "Anote a correção no CONTEXTO.md deste vídeo.")
                resultado = self.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                               sessao=sessao), video["perfil_id"], registrar)
                if not resultado.ok:
                    raise FalhaDaEtapa(resultado.mensagem or "O Claude terminou com erro ao corrigir o projeto.") from e
                sessao = resultado.sessao or sessao
        return sessao

    def _relatorio_do_desenho(self, pasta: Path, registrar) -> dict:
        """Tarefa 33: o motor desenha todas as cenas em folhas de contato e mede o que estraga o vídeo."""
        motor = self.ctx.motores.rodar("mapa", pasta, ["--revisao"], self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        try:
            return json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise FalhaDaEtapa("O motor não entregou a revisão do desenho (quadro-chave/revisao/relatorio.json). Rode de novo.") from e

    def _revisar_o_desenho(self, video: dict, sessao: str | None, registrar) -> tuple[str | None, list[dict]]:
        """Tarefa 33: a IA olha as folhas com todas as cenas e o que a conferência mediu, na mesma sessão, e corrige o
        projeto. A primeira rodada sempre acontece (a medida não vê desenho sem sentido); a segunda, só se ela mudou o
        projeto e ainda há problema medido. Devolve a sessão e o que sobrou."""
        pasta = Path(video["pasta"])
        arquivo = pasta / "projeto.json"
        relatorio = self._relatorio_do_desenho(pasta, registrar)
        for rodada in range(1, RODADAS_DE_REVISAO + 1):
            if rodada > 1 and not relatorio.get("problemas"):
                break
            problemas = relatorio.get("problemas") or []
            registrar(f"Revisão do desenho, rodada {rodada}: a IA olha todas as cenas"
                      + (f" e {len(problemas)} problema(s) medido(s)." if problemas else "; a medida não achou problema."))
            lista = "\n".join(f"- [{p.get('cena')}, {p.get('de')} s] {p.get('texto')}" for p in problemas[:PROBLEMAS_NO_PEDIDO])
            if len(problemas) > PROBLEMAS_NO_PEDIDO:
                lista += f"\n- (e mais {len(problemas) - PROBLEMAS_NO_PEDIDO}: veja quadro-chave/revisao/relatorio.json)"
            texto = (PEDIDOS / "revisao-do-desenho.md").read_text(encoding="utf-8").format(
                rodada=rodada, rodadas=RODADAS_DE_REVISAO,
                folhas="\n".join(f"- quadro-chave/revisao/{f}" for f in relatorio.get("folhas", [])),
                problemas=lista or "- nada (mesmo assim, olhe as folhas: a medida não vê desenho sem sentido).")
            if rodada == 1 and (perguntas := relatorio.get("perguntas") or []):  # 23/11: só a IA vê, e uma vez
                texto += PARA_CONFERIR + "\n".join(f"- [{p.get('cena')}, {p.get('de')} s] {p.get('texto')}"
                                                   for p in perguntas[:PROBLEMAS_NO_PEDIDO])
            antes = arquivo.read_bytes()
            resultado = self.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                           sessao=sessao), video["perfil_id"], registrar)
            if not resultado.ok:
                raise FalhaDaEtapa(resultado.mensagem or "O Claude terminou com erro na revisão do desenho.")
            sessao = resultado.sessao or sessao
            if arquivo.read_bytes() == antes:
                registrar("A IA conferiu o desenho e não precisou mudar nada.")
                break
            try:
                self._completar_o_projeto(arquivo, video, registrar)
            except ProjetoInvalido as e:
                raise FalhaDaEtapa(f"A revisão do desenho estragou o projeto: {e}") from e
            registrar("A IA corrigiu o projeto de cenas; conferindo de novo.")
            relatorio = self._relatorio_do_desenho(pasta, registrar)
        return sessao, relatorio.get("problemas") or []

    # -------------------------------------------------------------- estilo documentário (tarefa 14)
    def _quadro_chave_documentario(self, etapa: dict, video: dict, registrar) -> str | None:
        """O Claude monta o projeto (seções, narração e imagens do Wikimedia com o tipo de cada uma); o painel confere e
        trava o tipo único; o motor baixa as imagens e desenha a capa e a grade de todas."""
        pasta = Path(video["pasta"])
        if not video.get("tipo_imagem"):
            raise FalhaDaEtapa("O canal ainda não tem o tipo de imagem (pintura, gravura ou foto). Escolha no Inspetor do canal "
                               "e rode de novo.")
        roteiro = pasta / "roteiro.md"
        if not roteiro.exists():
            raise FalhaDaEtapa("Falta o roteiro.md aprovado. Refaça a etapa Roteiro.")
        comentario = (f"\nO quadro-chave anterior foi reprovado. O que {video['perfil_nome']} pediu para mudar: {etapa['comentario']}\n"
                      if etapa["comentario"] else "")
        texto = (PEDIDOS / "quadro-chave-documentario.md").read_text(encoding="utf-8").format(
            canal=video["canal_nome"], titulo=video["titulo"], tipo_imagem=video["tipo_imagem"],
            contexto_canal=self._contexto_do_canal(video), comentario=comentario, roteiro=roteiro.read_text(encoding="utf-8").strip())
        texto += self._banco_no_pedido(video)  # tarefa 25: antes de baixar, o banco do perfil
        antes = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, video, texto, registrar)
        self._exigir_contexto(pasta, antes, "a etapa")
        try:
            projeto_documentario.validar_e_completar(pasta, video["tipo_imagem"], self._voz_do_canal(video),
                                                     nome_do_mp4(video))
        except projeto_documentario.ProjetoInvalido as e:
            raise FalhaDaEtapa(str(e)) from e
        self._trazer_do_banco(pasta, video, video["tipo_imagem"], registrar)
        registrar(f"Projeto conferido (só {video['tipo_imagem']}). Baixando as imagens do Wikimedia e montando a capa e a grade...")
        motor = self.ctx.motores.rodar("documentario", pasta, ["--quadro-chave"], self._ao_motor(registrar))
        if not motor.ok:
            raise FalhaDaEtapa(motor.mensagem)
        final = motor.final or {}
        faltando = list(final.get("faltando") or [])
        if "capa" in final and not final["capa"]:  # a imagem da capa não baixou: a capa não foi desenhada
            faltando.insert(0, f"a da capa ({json.loads((pasta / 'projeto.json').read_text(encoding='utf-8'))['capa']['imagem']})")
        avisos = []
        if faltando:
            avisos.append(f"{len(faltando)} imagem(ns) não baixaram do Wikimedia: {', '.join(faltando[:6])}.")
        if (repetida := self._aviso_de_fala_repetida(pasta, roteiro)):
            avisos.append(repetida)
        if avisos:
            raise PrecisaOuvir("Quadro-chave pronto, mas " + " Além disso, ".join(avisos) +
                               " Aprove assim ou peça correção para o Claude trocar.", sessao=resultado.sessao)
        registrar("Capa e grade prontas; esperando a sua aprovação.")
        return resultado.sessao

    @staticmethod
    def _saidas_do_documentario(arquivo_saida: str) -> list[str]:
        """O que a montagem do documentário grava: o vídeo, a versão com legenda na tela, as legendas, a descrição com
        capítulos e a timeline do Premiere."""
        return [arquivo_saida, Path(arquivo_saida).stem + "_legendado.mp4", "legendas.srt", "descricao_final.txt",
                "timeline_premiere.xml"]

    def _montar_documentario(self, pasta: Path, video: dict, registrar) -> None:
        self._marca_dagua(video)
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        saida = pasta / projeto["arquivo_saida"]
        anteriores = [pasta / n for n in self._saidas_do_documentario(projeto["arquivo_saida"]) if (pasta / n).exists()]
        if anteriores:
            destino = self._pasta_de_versao(pasta, "09-montagem")
            for a in anteriores:
                shutil.move(str(a), str(destino / a.name))
            registrar("O vídeo anterior foi guardado em versoes/.")
        self._trazer_musica_do_canal(pasta, video, registrar)
        registrar("Montando o documentário em 1920x1080 com NVENC: imagens, narração, música, legendas e a descrição com capítulos...")
        final = self.ctx.motores.rodar("documentario", pasta, [], self._ao_motor(registrar))
        if not final.ok:
            raise FalhaDaEtapa(final.mensagem)
        if not saida.exists():
            raise FalhaDaEtapa(f"O motor terminou, mas o {saida.name} não apareceu. Veja o log.")
        conferencia.registrar_audio(pasta, projeto_documentario.como_cenas(pasta, projeto))  # se a montagem narrou algo
        if not (pasta / "legendas.srt").exists():
            registrar("Aviso: as legendas não saíram (o VoiceStudio estava fechado?). O vídeo está pronto; "
                      "refaça a montagem com o VoiceStudio aberto para ter a legenda.")
        registrar(f"Vídeo pronto: {saida.name}")
        self._limpar_sobras(pasta, registrar)

    def _ajustes_documentario(self, etapa: dict, video: dict, registrar) -> str | None:
        """Como no mapa: o pedido vale uma vez; narra só o que mudou de fala; remonta se o vídeo saiu da pasta; confere."""
        pasta = Path(video["pasta"])
        sessao = self._aplicar_ajuste_documentario(etapa, video, registrar) if etapa["comentario"] else None
        self._narrar_montar_e_conferir(pasta, video, registrar, self._montar_documentario, sessao)
        return sessao

    def _aplicar_ajuste_documentario(self, etapa: dict, video: dict, registrar) -> str | None:
        pasta = Path(video["pasta"])
        arquivo = pasta / "projeto.json"
        guardar = self._pasta_de_versao(pasta, f"10-ajuste-v{etapa['versao']}")
        shutil.copy2(arquivo, guardar / "projeto.json")
        if (pasta / "narracao").is_dir():
            shutil.copytree(pasta / "narracao", guardar / "narracao", dirs_exist_ok=True)
        antes = json.loads(arquivo.read_text(encoding="utf-8"))
        texto = (PEDIDOS / "ajustes-documentario.md").read_text(encoding="utf-8").format(
            canal=video["canal_nome"], titulo=video["titulo"], tipo_imagem=video["tipo_imagem"],
            contexto_canal=self._contexto_do_canal(video), quem=video["perfil_nome"], comentario=etapa["comentario"])
        texto += self._banco_no_pedido({**video, "tipo_imagem": antes.get("tipo_imagem") or video["tipo_imagem"]})
        marca = contexto.marca(pasta)
        sessao = self._rodar_claude(etapa, video, texto, registrar).sessao
        try:
            self._exigir_contexto(pasta, marca, "o ajuste")
            # o tipo com que o vídeo foi feito (o canal pode ter mudado de tipo depois)
            projeto_documentario.validar_e_completar(pasta, antes.get("tipo_imagem") or video["tipo_imagem"], antes.get("voz"),
                                                     antes["arquivo_saida"])
        except (FalhaDaEtapa, projeto_documentario.ProjetoInvalido) as e:
            shutil.copy2(guardar / "projeto.json", arquivo)
            if (guardar / "narracao").is_dir():
                shutil.rmtree(pasta / "narracao", ignore_errors=True)
                shutil.copytree(guardar / "narracao", pasta / "narracao")
            registrar("O projeto e a narração anteriores foram restaurados; o ajuste não foi aplicado.")
            raise FalhaDaEtapa(str(e)) from e
        self._trazer_do_banco(pasta, video, antes.get("tipo_imagem") or video["tipo_imagem"], registrar)
        for nome in self._saidas_do_documentario(antes["arquivo_saida"]):
            if (pasta / nome).exists():
                shutil.move(str(pasta / nome), str(guardar / nome))
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE etapa SET comentario = NULL, versao = versao + 1 WHERE id = ?", (etapa["id"],))
        registrar("Ajuste aplicado no projeto; o vídeo anterior foi guardado em versoes/.")
        return sessao

    # -------------------------------------------------------------- etapa 6: roteiro
    def _pedido_do_roteiro(self, etapa: dict, video: dict) -> str:
        comentario = (f"\nO roteiro anterior foi reprovado. O que o Wedson pediu para mudar: {etapa['comentario']}\n"
                      if etapa["comentario"] else "")
        pauta = ("\nEste vídeo nasceu de uma pauta aprovada do canal, em pauta.md nesta pasta: siga os fatos dela e confira em "
                 "fonte, antes de escrever, tudo o que ela marca como \"a conferir\". O que não der para confirmar fica fora da fala.\n"
                 if (Path(video["pasta"]) / pautas.PAUTA_DO_VIDEO).exists() else "")
        return (PEDIDOS / "roteiro.md").read_text(encoding="utf-8").format(
            canal=video["canal_nome"], formato=video["formato"], estilo=video["estilo"], canal_modelo=video["canal_modelo"],
            limite_da_fala=limite_da_fala(video), fim_do_video=fim_do_video(video["formato"]),  # tarefas 58 e 117b
            ritmo_do_visual=ritmo_do_visual(video) + (narracao_antes.NUMERACAO_DO_ROTEIRO if video.get("narra_antes") else ""),
            titulo=video["titulo"], contexto_canal=self._contexto_do_canal(video), comentario=comentario, pauta=pauta,
            seo=self._pesquisa_feita(video), recentes=self._titulos_recentes(video),
            original=(PEDIDOS / "mesma-historia.md").read_text(encoding="utf-8")
            if (Path(video["pasta"]) / original.ARQUIVO).exists() else "")

    def _regras_da_fabrica(self) -> str:
        """As regras da Fábrica que você aprovou na Conversa (tarefa 32), para ir no pedido. Vazio se não houver."""
        regras = regras_da_fabrica.ler(self.ctx.cfg.pasta_skills)
        return ("\n\nRegras da Fábrica aprovadas na Conversa, que valem para todos os canais:\n" + "\n".join(f"- {r}" for r in regras)
                if regras else "")

    def _contexto_do_canal(self, video: dict, com_skill: bool = True) -> str:
        """O que o vídeo leva do canal, copiado no pedido (o Claude lê sem ganhar acesso à pasta do canal).

        Tarefa 55, pedido do Wedson em 10/11: cada vídeo começa do zero. Vão só as regras curadas: a skill do canal (com
        versões, aprovada por ele) e as regras da Fábrica aprovadas na Conversa (tarefa 32). O diário do canal (o CONTEXTO.md
        dele, com anotações desde a criação) fica de fora: era ele que trazia regra velha de volta no Short 16. Só a etapa 12
        (com_skill=False), que propõe a skill nova a partir dos resultados, lê o diário."""
        if not com_skill:
            arq = Path(video["canal_pasta"]) / contexto.ARQUIVO
            texto = arq.read_text(encoding="utf-8").strip() if arq.exists() else "(o canal ainda não tem contexto)"
            return "\n".join("    " + linha for linha in texto.splitlines())
        texto = ("Este vídeo começa do zero: o diário do canal e os outros vídeos não entram. Valem este pedido, a skill "
                 "fabrica-videos-dark e as regras do canal abaixo.")
        if (skill := skill_do_canal.atual(Path(video["canal_pasta"]))):  # Q36: todo vídeo do canal segue a skill
            texto += (f"\n\nSkill do canal (versão {skill[0]}), regras que todo vídeo do canal segue. Ela nasce do estudo do canal "
                      "modelo e pode ter ficado velha: se algo nela divergir deste pedido ou da skill fabrica-videos-dark, vale a "
                      "skill fabrica-videos-dark e o pedido (são as regras mais novas do Wedson; tarefa 54), e você anota a "
                      f"diferença no CONTEXTO.md.\n\n{skill[1].strip()}")
        else:
            texto += "\n\n(O canal ainda não tem skill: siga a skill fabrica-videos-dark e este pedido.)"
        texto += self._regras_da_fabrica()
        return "\n".join("    " + linha for linha in texto.splitlines())

    def _executar_roteiro(self, etapa: dict, video: dict, registrar) -> str | None:
        pasta = Path(video["pasta"])
        original.buscar_para_o_video(self.ctx.ytdlp, pasta, Path(video["canal_pasta"]), video["canal_modelo"],
                                     registrar)  # tarefa 28: antes do pedido, para o pedido já contar com ele
        self._pesquisar_seo(video, registrar)  # tarefa 51: a embalagem nasce antes do roteiro, com a pesquisa
        texto = self._pedido_do_roteiro(etapa, video)
        antes = contexto.marca(pasta)
        resultado = self._rodar_claude(etapa, video, texto, registrar)
        roteiro = pasta / "roteiro.md"
        if not roteiro.exists() or not roteiro.read_text(encoding="utf-8").strip():
            raise FalhaDaEtapa("O Claude não entregou o roteiro.md. Veja o log e rode de novo.")
        if contexto.marca(pasta) == antes:
            raise FalhaDaEtapa("O Claude não atualizou o CONTEXTO.md do vídeo, então a etapa não conclui. Rode de novo.")
        sessao = self._garantir_humanizer(video, resultado, "o texto do roteiro.md (as falas que a voz vai ler)", registrar)
        sessao = self._conferir_embalagem(video, roteiro, sessao, registrar)  # tarefa 51
        if video["formato"] == "vertical":  # tarefa 46: o Short de até 1 minuto (tarefa 58: ou 1 minuto e meio, pelo canal)
            sessao = self._roteiro_de_um_minuto(video, roteiro, sessao, registrar)
        if longo_em_takes(video):  # tarefa 100: o roteiro longo tem os takes e os capítulos marcados
            sessao = self._conferir_takes(video, roteiro, sessao, registrar)
        if video.get("narra_antes"):  # tarefa 121: as linhas S01, S02... em ordem, e o tempo de cada uma
            self._numerar_o_roteiro(roteiro, registrar)
        if (repetidos := repeticao.repetido_no_roteiro(roteiro.read_text(encoding="utf-8"))):  # tarefa 30
            raise PrecisaOuvir(f"Roteiro pronto, mas ele repete: {repeticao.resumo(repetidos)}. Confira antes de aprovar: "
                               "Editar, na aba Roteiro, ou peça correção.", sessao=sessao)
        registrar("Roteiro entregue; esperando a sua aprovação.")
        return sessao

    @staticmethod
    def _numerar_o_roteiro(roteiro: Path, registrar) -> None:
        """Tarefa 121: o roteiro sem número (ou com número pulado) ganha as linhas S01, S02... em ordem, e o registro mostra
        o tempo de cada linha na voz, com a pausa depois dela."""
        texto = roteiro.read_text(encoding="utf-8")
        if (numerado := narracao_antes.numerar(texto)) is not None:
            roteiro.write_text(numerado, encoding="utf-8")
            texto = numerado
            registrar("O painel numerou as linhas do roteiro em ordem (S01, S02...).")
        tempos = narracao_antes.tempos(texto)
        registrar(f"O roteiro tem {len(tempos)} frases, uma por cena: "
                  + "; ".join(f"{cid} {segundos:.1f} s" for cid, _fala, segundos in tempos) + ".")

    def _conferir_takes(self, video: dict, roteiro: Path, sessao: str | None, registrar) -> str | None:
        """Tarefa 100: o roteiro longo sem a forma dos takes e dos capítulos volta uma vez ao Claude, na mesma sessão; se
        ainda faltar, a etapa para e mostra o que falta (o painel faz os takes a partir dela)."""
        if not (erros := takes.problemas(roteiro.read_text(encoding="utf-8"))):
            partes = takes.dividir(roteiro.read_text(encoding="utf-8"))
            registrar(f"Roteiro longo: {len(partes)} takes, {sum(len(x.capitulos) for x in partes)} capítulos, "
                      f"{takes.palavras(partes)} palavras de fala.")
            return sessao
        registrar("O roteiro longo não tem a forma dos takes: " + "; ".join(erros) + ". Pedindo a correção ao Claude...")
        texto = ("O roteiro.md desta pasta é de um vídeo longo, feito em takes, e o painel precisa dele nesta forma: "
                 + "; ".join(erros) + "." + RITMO_DO_LONGO + "\nCorrija o roteiro.md só no que falta, sem mudar os fatos "
                 "nem a embalagem, e passe o texto que mudar pela skill humanizer. Acrescente ao CONTEXTO.md, numa linha, o "
                 "que mudou. Não mexa em arquivos fora desta pasta.")
        resultado = self.rodar_no_rodizio(PedidoClaude(pasta=Path(video["pasta"]), texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                       sessao=sessao), video["perfil_id"], registrar)
        sessao = resultado.sessao or sessao
        if resultado.ok:
            sessao = self._garantir_humanizer(video, resultado, "as falas que mudaram no roteiro.md", registrar) or sessao
        if (erros := takes.problemas(roteiro.read_text(encoding="utf-8"))):
            raise PrecisaOuvir("Roteiro pronto, mas sem a forma dos takes: " + "; ".join(erros) + ". Corrija na aba Roteiro "
                               "(Editar) ou peça a correção.", sessao=sessao)
        registrar("Roteiro longo corrigido: os takes e os capítulos estão marcados.")
        return sessao

    @staticmethod
    def _palavras_da_fala(roteiro: Path) -> int:
        return sum(len(re.findall(r"\w+", fala)) for _lugar, fala in repeticao.falas_do_roteiro(roteiro.read_text(encoding="utf-8")))

    def _roteiro_de_um_minuto(self, video: dict, roteiro: Path, sessao: str | None, registrar) -> str | None:
        """Tarefa 46: a fala do Short passou do limite do canal (1 minuto, ou 1 minuto e meio pela tarefa 58)? Uma rodada de
        corte, na mesma sessão do Claude. Se continuar longa, a etapa para com o aviso (você corta na aba Roteiro ou aprova
        assim)."""
        if em_modo_historia(video):  # tarefa 117b: no Atlas novo, o limite é o tempo
            return self._roteiro_no_tempo(video, roteiro, sessao, registrar)
        limite, duracao = limite_do_short(video)
        palavras = self._palavras_da_fala(roteiro)
        if palavras <= limite:
            return sessao
        segundos = round(palavras / conferencia.PALAVRAS_POR_MINUTO * 60)
        registrar(f"O roteiro tem {palavras} palavras de fala (uns {segundos} s): pedindo ao Claude para cortar até {duracao}...")
        texto = (PEDIDOS / "roteiro-de-um-minuto.md").read_text(encoding="utf-8").format(
            palavras=palavras, segundos=segundos, limite=limite, duracao=duracao)
        resultado = self.rodar_no_rodizio(PedidoClaude(pasta=Path(video["pasta"]), texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                       sessao=sessao), video["perfil_id"], registrar)
        sessao = resultado.sessao or sessao
        if resultado.ok:
            sessao = self._garantir_humanizer(video, resultado, "as falas que você cortou no roteiro.md", registrar) or sessao
        depois = self._palavras_da_fala(roteiro)
        if depois > limite:
            raise PrecisaOuvir(f"Roteiro pronto, mas com {depois} palavras de fala (uns {round(depois / conferencia.PALAVRAS_POR_MINUTO * 60)} s):"
                               f" passa de {duracao} (o limite é {limite} palavras). Corte na aba Roteiro (Editar), peça "
                               "correção ou aprove assim.", sessao=sessao)
        registrar(f"Roteiro cortado para {depois} palavras de fala (cabe em {duracao}).")
        return sessao

    def _roteiro_no_tempo(self, video: dict, roteiro: Path, sessao: str | None, registrar) -> str | None:
        """Tarefa 117b: no Atlas novo, o painel mede o roteiro em segundos (as sílabas na velocidade da voz e as pausas do
        molde). Passou da duração do canal? Uma rodada de corte, na mesma sessão, que não desamarra a história; se ainda
        passar, a etapa para com o aviso."""
        limite = video.get("duracao_short") or 60
        duracao = DURACOES_DO_SHORT.get(limite, f"{limite} segundos")
        segundos = tempo_de_fala.segundos_do_roteiro(roteiro.read_text(encoding="utf-8"))
        if segundos <= limite:
            registrar(f"O roteiro dá uns {round(segundos)} segundos de narração, com as pausas (cabe em {duracao}).")
            return sessao
        registrar(f"O roteiro dá uns {round(segundos)} segundos de narração, com as pausas: pedindo ao Claude para cortar "
                  f"até {duracao}...")
        texto = (PEDIDOS / "roteiro-no-tempo.md").read_text(encoding="utf-8").format(
            segundos=round(segundos), limite=limite, duracao=duracao, sobra=max(1, round(segundos - limite + 0.5)))
        resultado = self.rodar_no_rodizio(PedidoClaude(pasta=Path(video["pasta"]), texto=texto, ferramentas=FERRAMENTAS_DE_TEXTO,
                                                       sessao=sessao), video["perfil_id"], registrar)
        sessao = resultado.sessao or sessao
        if resultado.ok:
            sessao = self._garantir_humanizer(video, resultado, "as falas que você cortou no roteiro.md", registrar) or sessao
        depois = tempo_de_fala.segundos_do_roteiro(roteiro.read_text(encoding="utf-8"))
        if depois > limite:
            raise PrecisaOuvir(f"Roteiro pronto, mas com uns {round(depois)} segundos de narração: passa de {duracao}. Corte "
                               "na aba Roteiro (Editar), peça correção ou aprove assim.", sessao=sessao)
        registrar(f"Roteiro cortado para uns {round(depois)} segundos de narração (cabe em {duracao}).")
        return sessao
