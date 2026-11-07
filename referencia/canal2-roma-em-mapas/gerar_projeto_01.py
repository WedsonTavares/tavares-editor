#!/usr/bin/env python3
"""Gera o projeto.json do Short 01 (Pompeu e os piratas)."""
import json, sys, random

MED = [16.0, 37.8, 1.15]
ITALIA = [12.7, 41.3, 2.4]
CENTRO = [11.6, 38.9, 2.0]
TIRRENO = [11.2, 40.0, 1.8]
CILICIA = [33.3, 36.25, 4.2]
LESTE = [28.6, 36.3, 1.9]
ALANYA = [32.15, 36.3, 6.5]

ROMA = [12.48, 41.89]; OSTIA = [12.29, 41.75]
SICILIA = [14.2, 37.45]; SARDENHA = [9.0, 40.0]; AFRICA = [9.6, 35.6]
ALANYA_P = [32.0, 36.55]

VERM = '#a8261f'; TINTA = '#2e2219'; TRIGO = '#c8962e'; VERDE = '#3c7846'

def cena(i, texto, fala=None, camera=None, el=None, **kw):
    c = {'id': f'S{i:02d}', 'texto': texto}
    if fala: c['fala'] = fala
    if camera: c['camera'] = camera
    c['elementos'] = el or []
    c.update(kw)
    return c

rnd = random.Random(5)
presos_mar = [{'x': 300 + 120 * (i % 5) + rnd.randint(-12, 12), 'y': 1090 + 120 * (i // 5) + rnd.randint(-10, 10)} for i in range(9)]
presos_terra = [{'x': 300 + 120 * (i % 5) + rnd.randint(-12, 12), 'y': 660 + 130 * (i // 5) + rnd.randint(-10, 10)} for i in range(9)]

cenas = [
    cena(1, 'Como Roma limpou o mar inteiro de piratas em menos de 3 meses?',
         'Como Roma limpou o mar inteiro de piratas em menos de três meses?', MED, [
        {'tipo': 'territorio', 'camada': 'roma_67ac', 'fica': True, 'entrada': 0.6},
        {'tipo': 'frota', 'tipo_navio': 'pirata', 'n': 80, 'semente': 11, 'em': 'S01+0.2', 'espalhar': 1.8, 'fica': True, 'tam': 44,
         'ate': 'S15:rendem+1.0',
         'eventos': [
             {'tipo': 'esmaecer', 'em': 'S06', 'ate': 'S06:fim', 'alfa': 0.25},
             {'tipo': 'esmaecer', 'em': 'S16', 'ate': 'fim', 'alfa': 0.0},
             {'tipo': 'limpar', 'em': 'S13:fecha', 'dur': 3.2, 'lon_de': -6, 'lon_ate': 19.5},
             {'tipo': 'juntar', 'em': 'S14:fogem', 'dur': 2.4, 'para': [32.25, 36.12], 'raio': 0.75, 'so_leste_de': 19.5},
             {'tipo': 'sumir', 'em': 'S15:rendem', 'dur': 0.6}]},
        {'tipo': 'titulo', 'texto': '3 MESES?', 'em': ':meses', 'y': 300, 'tam': 150},
    ], transicao=0),
    cena(2, 'Ano 67 antes de Cristo. Roma está passando fome.',
         'Ano sessenta e sete antes de Cristo. Roma está passando fome.', ITALIA, [
        {'tipo': 'titulo', 'texto': '67 a.C.', 'em': ':67', 'y': 300},
        {'tipo': 'icone', 'icone': 'greek-temple', 'pos': ROMA, 'tam': 120, 'cor': VERM, 'em': ':roma'},
        {'tipo': 'rotulo', 'texto': 'ROMA', 'pos': ROMA, 'desloc': [0, 92], 'em': ':roma+0.15'},
        {'tipo': 'faixa', 'texto': 'FOME', 'em': ':fome', 'y': 520, 'tam': 56},
        {'tipo': 'icone', 'icone': 'person', 'pos': ROMA, 'desloc': [-130, 210], 'tam': 70, 'cor': '#6b4f3a', 'em': ':fome+0.1'},
        {'tipo': 'icone', 'icone': 'person', 'pos': ROMA, 'desloc': [0, 230], 'tam': 70, 'cor': '#6b4f3a', 'em': ':fome+0.2'},
        {'tipo': 'icone', 'icone': 'person', 'pos': ROMA, 'desloc': [130, 210], 'tam': 70, 'cor': '#6b4f3a', 'em': ':fome+0.3'},
    ]),
    cena(3, 'A cidade come o trigo que chega de navio da Sicília, da Sardenha e do norte da África. Só que os navios de trigo não conseguem mais chegar.',
         None, CENTRO, [
        {'tipo': 'icone', 'icone': 'greek-temple', 'pos': ROMA, 'tam': 90, 'cor': VERM, 'em': 'S03', 'entrada': 0.01, 'som': None},
        {'tipo': 'icone', 'icone': 'grain-bundle', 'pos': SICILIA, 'tam': 90, 'cor': TRIGO, 'em': ':sicilia', 'riscar': ':conseguem'},
        {'tipo': 'seta', 'de': SICILIA, 'para': OSTIA, 'em': ':sicilia+0.2', 'cor': TRIGO, 'larg': 10, 'curva': -0.2},
        {'tipo': 'icone', 'icone': 'grain-bundle', 'pos': SARDENHA, 'tam': 90, 'cor': TRIGO, 'em': ':sardenha', 'riscar': ':conseguem+0.15'},
        {'tipo': 'seta', 'de': SARDENHA, 'para': OSTIA, 'em': ':sardenha+0.2', 'cor': TRIGO, 'larg': 10, 'curva': 0.15},
        {'tipo': 'icone', 'icone': 'grain-bundle', 'pos': AFRICA, 'tam': 90, 'cor': TRIGO, 'em': ':africa', 'riscar': ':conseguem+0.3'},
        {'tipo': 'seta', 'de': AFRICA, 'para': OSTIA, 'em': ':africa+0.2', 'cor': TRIGO, 'larg': 10, 'curva': 0.12},
        {'tipo': 'rotulo', 'texto': 'SICÍLIA', 'pos': SICILIA, 'desloc': [0, 80], 'em': ':sicilia'},
        {'tipo': 'rotulo', 'texto': 'SARDENHA', 'pos': SARDENHA, 'desloc': [0, 80], 'em': ':sardenha'},
        {'tipo': 'rotulo', 'texto': 'ÁFRICA', 'pos': AFRICA, 'desloc': [0, 80], 'em': ':africa'},
    ]),
    cena(4, 'O Mediterrâneo tem quase 4.000 quilômetros de uma ponta à outra, quase a largura do Brasil. E mais de 1.000 navios piratas circulam por ele.',
         'O Mediterrâneo tem quase quatro mil quilômetros de uma ponta à outra, quase a largura do Brasil. E mais de mil navios piratas circulam por ele.', MED, [
        {'tipo': 'regua', 'de': [-5.4, 36.0], 'para': [36.0, 36.6], 'texto': '4.000 KM', 'em': ':quase', 'dur': 1.4, 'desloc_y': -40},
        {'tipo': 'rotulo', 'texto': 'QUASE A LARGURA DO BRASIL', 'pos': {'x': 540, 'y': 1075}, 'estilo': 'claro', 'em': ':largura', 'tam': 32},
        {'tipo': 'titulo', 'texto': '+1.000 NAVIOS\nPIRATAS', 'em': ':1.000', 'y': 300, 'tam': 92},
    ]),
    cena(5, 'Eles já tomaram 400 cidades e atacaram até Óstia, o porto de Roma. Só que acabar com eles tem dois problemas.',
         'Eles já tomaram quatrocentas cidades e atacaram até Óstia, o porto de Roma. Só que acabar com eles tem dois problemas.', [12.6, 41.1, 2.9], [
        {'tipo': 'titulo', 'texto': '400 CIDADES', 'em': ':400', 'y': 300, 'tam': 104},
        {'tipo': 'icone', 'icone': 'watchtower', 'pos': OSTIA, 'tam': 100, 'cor': '#5b4636', 'em': ':ostia'},
        {'tipo': 'icone', 'icone': 'fire', 'pos': OSTIA, 'desloc': [46, -60], 'tam': 70, 'cor': '#e2582c', 'em': ':ostia+0.35', 'pulsar': True},
        {'tipo': 'rotulo', 'texto': 'ÓSTIA, O PORTO DE ROMA', 'pos': OSTIA, 'desloc': [0, 96], 'em': ':ostia+0.2'},
        {'tipo': 'faixa', 'texto': '2 PROBLEMAS', 'em': ':problemas', 'y': 1180},
    ]),
    cena(6, 'O primeiro: quando a frota romana persegue os piratas num lugar, eles simplesmente fogem para outro.',
         None, TIRRENO, [
        {'tipo': 'faixa', 'texto': 'PROBLEMA 1', 'em': 'S06', 'y': 505},
        {'tipo': 'frota', 'tipo_navio': 'romano', 'pontos': [[13.4, 39.2], [13.8, 39.7], [13.9, 38.8]], 'em': ':frota', 'espalhar': 0.4, 'tam': 52,
         'eventos': [{'tipo': 'mover', 'em': ':persegue', 'dur': 1.6, 'desloc': [-2.3, 0.3]}]},
        {'tipo': 'frota', 'tipo_navio': 'pirata', 'pontos': [[11.0, 39.3], [11.4, 39.9], [10.7, 40.1], [11.6, 39.0]], 'em': 'S06+0.2', 'espalhar': 0.4, 'tam': 54, 'z': 4.3,
         'eventos': [{'tipo': 'mover', 'em': ':fogem', 'dur': 1.8, 'desloc': [-4.6, 2.2]}]},
        {'tipo': 'seta', 'de': [10.9, 39.7], 'para': [6.6, 41.7], 'em': ':fogem', 'cor': VERM, 'larg': 12, 'curva': 0.25},
        {'tipo': 'icone', 'icone': 'pirate-flag', 'pos': [6.2, 42.6], 'tam': 80, 'cor': TINTA, 'em': ':fogem+1.2'},
    ]),
    cena(7, 'O segundo: as bases ficam escondidas nos penhascos da Cilícia, no sul da Turquia de hoje.',
         None, CILICIA, [
        {'tipo': 'faixa', 'texto': 'PROBLEMA 2', 'em': 'S07', 'y': 505},
        {'tipo': 'icone', 'icone': 'sea-cliff', 'pos': [32.35, 36.5], 'tam': 130, 'cor': '#6b4f3a', 'em': ':penhascos'},
        {'tipo': 'icone', 'icone': 'sea-cliff', 'pos': [33.3, 36.25], 'tam': 130, 'cor': '#6b4f3a', 'em': ':penhascos+0.15'},
        {'tipo': 'icone', 'icone': 'sea-cliff', 'pos': [34.15, 36.55], 'tam': 130, 'cor': '#6b4f3a', 'em': ':penhascos+0.3'},
        {'tipo': 'icone', 'icone': 'pirate-flag', 'pos': [32.35, 36.5], 'desloc': [0, -80], 'tam': 56, 'cor': TINTA, 'em': ':escondidas'},
        {'tipo': 'icone', 'icone': 'pirate-flag', 'pos': [33.3, 36.25], 'desloc': [0, -80], 'tam': 56, 'cor': TINTA, 'em': ':escondidas+0.1'},
        {'tipo': 'icone', 'icone': 'pirate-flag', 'pos': [34.15, 36.55], 'desloc': [0, -80], 'tam': 56, 'cor': TINTA, 'em': ':escondidas+0.2'},
        {'tipo': 'rotulo', 'texto': 'CILÍCIA', 'pos': [33.3, 35.2], 'em': ':cilicia', 'tam': 40},
        {'tipo': 'rotulo', 'texto': 'SUL DA TURQUIA HOJE', 'pos': [33.3, 35.2], 'desloc': [0, 70], 'estilo': 'claro', 'em': ':turquia'},
    ]),
    cena(8, 'A saída é atacar o mar inteiro ao mesmo tempo, sob um único comandante.', None, MED, [
        {'tipo': 'faixa', 'texto': 'O MAR INTEIRO', 'em': ':inteiro', 'y': 505},
        {'tipo': 'faixa', 'texto': 'UM SÓ COMANDANTE', 'em': ':unico', 'y': 1190},
    ]),
    cena(9, 'Uma lei nova, a Lei Gabínia, dá a Pompeu o comando de todo o Mediterrâneo por 3 anos.',
         'Uma lei nova, a Lei Gabínia, dá a Pompeu o comando de todo o Mediterrâneo por três anos.', None, [
        {'tipo': 'escurecer', 'em': 'S09', 'ate': 'S10:fim', 'forca': 0.5, 'z': 4.5},
        {'tipo': 'pergaminho', 'texto': 'LEX GABINIA\n67 a.C.', 'pos': {'x': 540, 'y': 560}, 'em': ':gabinia', 'larg': 520, 'alt': 230},
        {'tipo': 'medalhao', 'nome': 'POMPEU', 'pos': {'x': 540, 'y': 1000}, 'em': ':pompeu'},
        {'tipo': 'titulo', 'texto': '3 ANOS', 'em': ':anos', 'y': 1330, 'tam': 110},
    ]),
    cena(10, 'Ele recebe 500 navios, 120.000 soldados e 5.000 cavaleiros. No dia em que é nomeado, o preço da comida em Roma cai.',
         'Ele recebe quinhentos navios, cento e vinte mil soldados e cinco mil cavaleiros. No dia em que é nomeado, o preço da comida em Roma cai.', None, [
        {'tipo': 'cartao', 'em': 'S10', 'ate': ':dia', 'y': 900, 'linhas': [
            {'icone': 'galley', 'numero': 500, 'rotulo': 'NAVIOS', 'em': ':500'},
            {'icone': 'pikeman', 'numero': 120000, 'rotulo': 'SOLDADOS', 'em': ':120.000', 'forte': True},
            {'icone': 'cavalry', 'numero': 5000, 'rotulo': 'CAVALEIROS', 'em': ':5.000'}]},
        {'tipo': 'grafico', 'em': ':dia', 'queda': ':cai', 'y': 900, 'titulo': 'PREÇO DA COMIDA'},
    ]),
    cena(11, 'Primeiro passo, o mapa. Pompeu divide o mar em 13 zonas, cada uma com seu comandante e seus navios.',
         'Primeiro passo, o mapa. Pompeu divide o mar em treze zonas, cada uma com seu comandante e seus navios.', MED, [
        {'tipo': 'faixa', 'texto': '1º PASSO: O MAPA', 'em': 'S11', 'y': 505},
        {'tipo': 'zonas', 'em': ':divide', 'passo': 0.2, 'ate': 'S13:fim', 'saida': 0.8, 'z': 3,
         'eventos': [{'tipo': 'pulsar', 'em': 'S12:juntas', 'dur': 1.6},
                     {'tipo': 'limpar', 'em': 'S13:fecha', 'dur': 3.2, 'lon_de': -6, 'lon_ate': 19.5}]},
        {'tipo': 'titulo', 'texto': '13 ZONAS', 'em': ':13', 'y': 300, 'tam': 110},
        {'tipo': 'frota', 'tipo_navio': 'romano', 'pontos': 'sementes', 'em': ':comandante', 'espalhar': 1.0, 'ate': 'S14:fim', 'tam': 50, 'z': 4.2},
    ]),
    cena(12, 'Segundo passo, a rede. Todas as zonas atacam juntas, e o pirata que foge de uma cai na zona vizinha.', None, None, [
        {'tipo': 'faixa', 'texto': '2º PASSO: A REDE', 'em': 'S12', 'y': 505},
        {'tipo': 'seta', 'de': [16.4, 42.4], 'para': [18.2, 38.9], 'em': ':foge', 'cor': TINTA, 'larg': 9, 'curva': -0.3},
        {'tipo': 'icone', 'icone': 'cross-mark', 'pos': [18.3, 38.7], 'tam': 80, 'cor': VERM, 'em': ':vizinha'},
    ]),
    cena(13, 'A rede fecha de oeste para leste. Em 40 dias, o lado ocidental do mar está limpo.',
         'A rede fecha de oeste para leste. Em quarenta dias, o lado ocidental do mar está limpo.', None, [
        {'tipo': 'seta', 'de': [-3.0, 33.4], 'para': [19.0, 33.0], 'em': ':fecha', 'cor': VERM, 'larg': 14, 'curva': 0.06, 'dur': 2.6},
        {'tipo': 'titulo', 'texto': '40 DIAS', 'em': ':40', 'y': 300, 'tam': 130},
        {'tipo': 'faixa', 'texto': 'OESTE LIMPO', 'em': ':limpo', 'y': 1190, 'cor': '#3c7846'},
    ]),
    cena(14, 'Terceiro passo, a caçada. Os piratas que sobraram fogem para a Cilícia, e Pompeu vai atrás com 60 dos seus melhores navios.',
         'Terceiro passo, a caçada. Os piratas que sobraram fogem para a Cilícia, e Pompeu vai atrás com sessenta dos seus melhores navios.', LESTE, [
        {'tipo': 'faixa', 'texto': '3º PASSO: A CAÇADA', 'em': 'S14', 'y': 505},
        {'tipo': 'rotulo', 'texto': 'CILÍCIA', 'pos': [33.4, 37.1], 'em': ':cilicia', 'tam': 40, 'ate': 'S14:fim'},
        {'tipo': 'frota', 'tipo_navio': 'romano', 'pontos': [[22.6, 35.3], [22.9, 35.9], [23.3, 35.0], [23.5, 35.6], [23.9, 36.1], [24.2, 35.3]],
         'em': ':pompeu', 'espalhar': 0.5, 'tam': 54, 'ate': 'S15:fim', 'z': 4.2,
         'eventos': [{'tipo': 'mover', 'em': ':atras', 'dur': 2.6, 'desloc': [7.9, 0.15]}]},
        {'tipo': 'rotulo', 'texto': '60 NAVIOS', 'pos': [23.4, 34.5], 'em': ':60', 'estilo': 'claro', 'ate': ':atras+0.5'},
    ]),
    cena(15, 'A última batalha acontece em Coracésio, a cidade que hoje se chama Alanya, na Turquia. Os piratas perdem e se rendem.',
         None, ALANYA, [
        {'tipo': 'icone', 'icone': 'hill-fort', 'pos': ALANYA_P, 'tam': 140, 'cor': '#6b4f3a', 'em': ':coracesio', 'escala_zoom': 6.5},
        {'tipo': 'rotulo', 'texto': 'CORACÉSIO', 'pos': ALANYA_P, 'desloc': [0, -120], 'em': ':coracesio+0.2', 'tam': 36},
        {'tipo': 'rotulo', 'texto': 'HOJE: ALANYA', 'pos': ALANYA_P, 'desloc': [0, -185], 'estilo': 'claro', 'em': ':alanya'},
        {'tipo': 'icone', 'icone': 'crossed-swords', 'pos': [32.2, 36.15], 'tam': 120, 'cor': VERM, 'em': ':batalha', 'som': 'impacto', 'ate': ':rendem'},
        {'tipo': 'icone', 'icone': 'laurels-trophy', 'pos': {'x': 540, 'y': 505}, 'tam': 170, 'cor': TRIGO, 'em': ':perdem+0.2', 'som': 'sino', 'ate': 'S15:fim+0.4'},
    ]),
    cena(16, 'Sobram mais de 20.000 prisioneiros. Se Pompeu soltar todos, eles voltam para o mar.',
         'Sobram mais de vinte mil prisioneiros. Se Pompeu soltar todos, eles voltam para o mar.', [33.55, 36.45, 4.2], [
        {'tipo': 'titulo', 'texto': '20.000', 'em': ':20.000', 'y': 300, 'tam': 150},
        {'tipo': 'faixa', 'texto': 'PRISIONEIROS', 'em': ':prisioneiros', 'y': 500},
    ] + [
        {'tipo': 'icone', 'icone': 'prisoner', 'pos': presos_mar[i], 'tam': 84, 'cor': '#3a2c22', 'em': f':prisioneiros+{0.08 * i:.2f}', 'ate': 'S17:campos',
         'som': 'pop' if i % 3 == 0 else None, 'mover': {'em': 'S17:leva', 'dur': 1.8, 'para': presos_terra[i]}}
        for i in range(9)] + [
        {'tipo': 'seta', 'de': {'x': 840, 'y': 1150}, 'para': {'x': 930, 'y': 1300}, 'em': ':voltam', 'cor': TINTA, 'larg': 10, 'curva': 0.3, 'ate': 'S16:fim'},
        {'tipo': 'icone', 'icone': 'pirate-flag', 'pos': {'x': 960, 'y': 1340}, 'tam': 70, 'cor': TINTA, 'em': ':voltam+0.6', 'ate': 'S16:fim'},
    ]),
    cena(17, 'Então ele tira os piratas do mar e leva para a terra. Dá a eles campos em cidades meio vazias, e pirata vira agricultor.',
         None, [34.3, 36.8, 4.0], [
        {'tipo': 'faixa', 'texto': 'DO MAR PARA A TERRA', 'em': ':terra', 'y': 505},
    ] + [
        {'tipo': 'icone', 'icone': 'farmer', 'pos': presos_terra[i], 'tam': 84, 'cor': '#3c7846', 'em': f':campos+{0.07 * i:.2f}', 'som': 'pop' if i % 3 == 0 else None}
        for i in range(9)] + [
        {'tipo': 'icone', 'icone': 'wheat', 'pos': {'x': presos_terra[i]['x'] + 52, 'y': presos_terra[i]['y'] - 40}, 'tam': 52, 'cor': TRIGO, 'em': f':agricultor+{0.05 * i:.2f}', 'som': None}
        for i in range(0, 9, 2)] + [
        {'tipo': 'rotulo', 'texto': 'PIRATA VIRA AGRICULTOR', 'pos': {'x': 540, 'y': 1190}, 'estilo': 'claro', 'em': ':agricultor', 'tam': 34},
    ]),
    cena(18, 'A lei dava 3 anos. Pompeu precisou de menos de 3 meses, e os navios de trigo voltaram a chegar em Roma.',
         'A lei dava três anos. Pompeu precisou de menos de três meses, e os navios de trigo voltaram a chegar em Roma.', MED, [
        {'tipo': 'barras', 'em': 'S18', 'y': 520, 'ate': 'fim', 'barras': [
            {'rotulo': 'PRAZO DA LEI', 'valor': '3 ANOS', 'frac': 1.0, 'em': ':3'},
            {'rotulo': 'POMPEU', 'valor': '< 3 MESES', 'frac': 0.083, 'em': ':precisou', 'cor': VERDE}]},
        {'tipo': 'frota', 'tipo_navio': 'cargueiro', 'pontos': [[14.4, 36.9], [8.6, 39.4], [10.4, 37.3]], 'em': ':navios', 'espalhar': 0.3, 'tam': 66, 'ate': 'fim',
         'eventos': [{'tipo': 'juntar', 'em': ':voltaram', 'dur': 2.4, 'para': [11.9, 41.35], 'raio': 0.35}]},
        {'tipo': 'icone', 'icone': 'greek-temple', 'pos': ROMA, 'tam': 90, 'cor': VERM, 'em': ':roma', 'som': 'sino', 'ate': 'fim'},
    ]),
]

proj = {
    'titulo': 'Como Roma acabou com os piratas em 3 meses?',
    'arquivo_saida': 'Short01_Piratas.mp4',
    'voz': {'perfil': '7de80535', 'nome': 'IA', 'modelo': 'omnivoice', 'idioma': 'pt', 'velocidade': 1.0, 'num_step': 32},
    'fps': 30,
    'respiro_inicial': 0.3,
    'pausa_entre_cenas': 0.12,
    'respiro_final': 1.2,
    'empurrao_camera': 0.035,
    'palavras_por_minuto': 165,
    'volume_efeitos': 0.55,
    'volume_musica': 0.09,
    'legendas': True,
    'tam_legenda': 66,
    'y_legenda': 1440,
    'cenas': cenas,
}
# frota romana nas sementes das zonas
import os
meta = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor', 'assets', 'mapa_meta.json')))
for c in proj['cenas']:
    for e in c['elementos']:
        if e.get('pontos') == 'sementes':
            e['pontos'] = [[a, b] for a, b in meta['zonas_sementes']]
        if e.get('tipo') == 'frota' and 'tipo_navio' in e:
            e['tipo'] = 'frota'
out = sys.argv[1] if len(sys.argv) > 1 else 'projeto.json'
json.dump(proj, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
palavras = sum(len(c.get('fala', c['texto']).split()) for c in cenas)
print('ok', out, 'cenas', len(cenas), 'palavras', palavras)
