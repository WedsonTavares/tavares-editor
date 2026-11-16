"""Conferência da narração: a voz tem de sair perfeita (pedido do Wedson).

Cada parte é transcrita **sem o texto esperado** (para a transcrição não "adivinhar" o que devia ter sido dito) e
comparada palavra por palavra com a fala:
- números, siglas e abreviações viram palavras dos dois lados ("120.000" = "cento e vinte mil", "a.C." = "antes de
  Cristo"), e cada palavra vira uma chave fonética (Cilícia = Silícia), para não reprovar leitura certa;
- palavra trocada, engolida ou acrescentada aparece com o nome ("leu 'bar' no lugar de 'mar'");
- o volume (amostras cortadas ou quase mudo) e a duração também são medidos, em WAV de 16 bits ou ponto flutuante.

A parte que você aprova de ouvido fica marcada e não é refeita depois.
"""
import array
import difflib
import json
import re
import struct
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

ARQUIVO = "conferencia.json"   # dentro de audio/
PALAVRAS_POR_MINUTO = 165       # ritmo da voz IA (o mesmo do projeto do motor)
CORTE = 0.999                   # amostra no limite
SEGUIDAS_NO_LIMITE = 3          # 3 ou mais amostras seguidas no limite = onda cortada reta (o estouro que se ouve)
TRECHOS_CORTADOS = 2            # mais que isso por parte = estouro audível
VOLUME_MINIMO = 0.01            # abaixo disso (média), quase mudo
DURACAO_MIN, DURACAO_MAX = 0.45, 2.2  # proporção da duração esperada pelas palavras


@dataclass
class Parte:
    cena: str
    conferida: bool | None             # None: não deu para conferir (sem transcrição): ouça
    nota: int | None = None            # 0 a 100: o quanto a leitura bate com a fala
    motivos: list[str] = field(default_factory=list)
    transcrito: str | None = None      # o que a voz leu, segundo a transcrição
    aprovada_de_ouvido: bool = False
    assinatura: str | None = None      # tamanho e data do WAV quando foi aprovado de ouvido


# ------------------------------------------------------------------ texto: números, siglas, fonética

UNIDADES = ["zero", "um", "dois", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze",
            "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
DEZENAS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
CENTENAS = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos",
            "oitocentos", "novecentos"]
ORDINAIS = {1: "primeiro", 2: "segundo", 3: "terceiro", 4: "quarto", 5: "quinto", 6: "sexto", 7: "setimo",
            8: "oitavo", 9: "nono", 10: "decimo"}
# o número escrito vira masculino ("1ª" vira "primeiro", "500" vira "quinhentos"); a voz lê no gênero da frase
FEMININOS = {c[:-2] + "as": c for c in CENTENAS[2:]} | {o[:-1] + "a": o for o in ORDINAIS.values()}
SINONIMOS = {"catorze": "quatorze", "duas": "dois", "uma": "um", **FEMININOS}


def _ate_mil(n: int) -> str:
    if n < 20:
        return UNIDADES[n]
    if n < 100:
        return DEZENAS[n // 10] + ("" if n % 10 == 0 else " " + UNIDADES[n % 10])
    if n == 100:
        return "cem"
    return CENTENAS[n // 100] + ("" if n % 100 == 0 else " " + _ate_mil(n % 100))


def por_extenso(n: int) -> str:
    """Número inteiro por extenso, sem os "e" (a comparação ignora o "e" dos dois lados)."""
    if n >= 1_000_000_000:
        return str(n)
    partes = []
    milhoes, resto = divmod(n, 1_000_000)
    milhares, unidades = divmod(resto, 1000)
    if milhoes:
        partes.append("um milhao" if milhoes == 1 else _ate_mil(milhoes) + " milhoes")
    if milhares:
        partes.append("mil" if milhares == 1 else _ate_mil(milhares) + " mil")
    if unidades or not partes:
        partes.append(_ate_mil(unidades))
    return " ".join(partes)


def _numeros(texto: str) -> str:
    def trocar(m: re.Match) -> str:
        bruto, ordinal = m.group(1), m.group(2)
        if "," in bruto:
            inteiro, decimal = bruto.replace(".", "").split(",", 1)
            return f" {por_extenso(int(inteiro))} virgula {' '.join(UNIDADES[int(d)] for d in decimal)} "
        n = int(bruto.replace(".", ""))
        if ordinal and n in ORDINAIS:
            return f" {ORDINAIS[n]} "
        return f" {por_extenso(n)} "
    return re.sub(r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)\s*([ºª°])?", trocar, texto)


def palavras(texto: str) -> list[str]:
    """Texto normalizado para comparar: siglas e números por extenso, sem acento, sem pontuação, sem 'e'."""
    t = texto.lower()
    t = re.sub(r"\ba\.\s?c\.?(?=\W|$)", " antes de cristo ", t)
    t = re.sub(r"\bd\.\s?c\.?(?=\W|$)", " depois de cristo ", t)
    t = re.sub(r"(\d)\s*km\b", r"\1 quilometros", t)
    t = t.replace("%", " por cento ")
    t = _numeros(t)
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return [SINONIMOS.get(p, p) for p in re.findall(r"[a-z]+", t) if p != "e"]


def fonetica(p: str) -> str:
    """Chave de som em português: Cilícia e Silícia, Pompeu e Ponpeu, cassar e caçar dão a mesma chave."""
    p = p.replace("ph", "f").replace("th", "t").replace("y", "i").replace("w", "v")
    p = p.replace("ch", "x").replace("lh", "l").replace("nh", "n").replace("h", "")
    p = re.sub(r"c(?=[ei])", "s", p).replace("qu", "k").replace("c", "k")
    p = re.sub(r"g(?=[ei])", "j", p).replace("gu", "g")
    p = p.replace("z", "s").replace("x", "s")
    p = re.sub(r"(.)\1+", r"\1", p)
    p = re.sub(r"m$", "n", p).replace("mp", "np").replace("mb", "nb")
    return p


def _repeticoes(esperado: list[str], ouvido: list[str]) -> list[tuple[list[str], int, int]]:
    """Palavras ou trechos (até 4 palavras) que a voz disse duas vezes seguidas, ou mais, e a fala não repete (tarefa 30:
    a duplicação na narração do Short 02). Vale para palavra curta também ("de de"). Cada achado: (trecho, início, fim)
    no que foi ouvido, cobrindo todas as vezes seguidas."""
    def repete(seq: list[str], trecho: list[str]) -> bool:
        n = len(trecho)
        return any(seq[i:i + n] == trecho and seq[i + n:i + 2 * n] == trecho for i in range(len(seq) - 2 * n + 1))
    achados, i = [], 0
    while i < len(ouvido):
        for n in (4, 3, 2, 1):
            trecho = ouvido[i:i + n]
            if len(trecho) == n and ouvido[i + n:i + 2 * n] == trecho and not repete(esperado, trecho):
                fim = i + n
                while ouvido[fim:fim + n] == trecho:  # "fome fome fome" é uma repetição só
                    fim += n
                achados.append((trecho, i, fim))
                i = fim - 1
                break
        i += 1
    return achados


def diferencas(fala: str, lido: str) -> tuple[int, list[str]]:
    """Nota de 0 a 100 e o que a voz trocou, engoliu ou acrescentou (palavras de 3 letras ou mais), e o que ela disse
    duas vezes seguidas (qualquer palavra)."""
    esperado, ouvido = palavras(fala), palavras(lido)
    a, b = [fonetica(p) for p in esperado], [fonetica(p) for p in ouvido]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    repeticoes = _repeticoes(esperado, ouvido)
    na_repeticao = {j for _t, ini, fim in repeticoes for j in range(ini, fim)}  # posições, não palavras: "fome" solta
    achados = []                                                               # em outro ponto continua acusada
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        antes = [p for p in esperado[i1:i2] if len(p) >= 3]
        depois = [p for p in ouvido[j1:j2] if len(p) >= 3]
        if op == "replace" and (antes or depois):
            achados.append(f"leu '{' '.join(ouvido[j1:j2])}' no lugar de '{' '.join(esperado[i1:i2])}'")
        elif op == "delete" and antes:
            achados.append(f"pulou '{' '.join(esperado[i1:i2])}'")
        elif op == "insert" and depois and not set(range(j1, j2)) <= na_repeticao:  # só a repetição: vira o "repetiu"
            achados.append(f"acrescentou '{' '.join(ouvido[j1:j2])}'")
    return round(100 * sm.ratio()) if a and b else 0, achados + [f"repetiu '{' '.join(t)}'" for t, _i, _f in repeticoes]


# ------------------------------------------------------------------ áudio: WAV de 16 bits ou ponto flutuante

def _trechos_cortados(valores, escala: float, canais: int) -> int:
    """Quantas vezes a onda fica "cortada reta" no limite. Um pico normalizado em 0 dBFS não conta: só o achatado."""
    trechos, seguidas = 0, 0
    for v in valores[::canais]:
        if abs(v) / escala >= CORTE:
            seguidas += 1
            if seguidas == SEGUIDAS_NO_LIMITE:
                trechos += 1
        else:
            seguidas = 0
    return trechos


def medir_wav(arquivo: Path) -> tuple[float, int, float] | None:
    """(duração em s, trechos cortados no limite, volume médio de 0 a 1). None se o arquivo não for WAV."""
    try:
        dados = arquivo.read_bytes()
    except OSError:
        return None
    if dados[:4] != b"RIFF" or dados[8:12] != b"WAVE":
        return None
    formato = canais = taxa = bits = None
    pos, amostras = 12, b""
    while pos + 8 <= len(dados):
        nome, tamanho = dados[pos:pos + 4], struct.unpack("<I", dados[pos + 4:pos + 8])[0]
        corpo = dados[pos + 8:pos + 8 + tamanho]
        if nome == b"fmt ":
            formato, canais, taxa, _, _, bits = struct.unpack("<HHIIHH", corpo[:16])
            if formato == 0xFFFE and len(corpo) >= 26:  # WAVE_FORMAT_EXTENSIBLE: o formato de verdade vem no subformato
                formato = struct.unpack("<H", corpo[24:26])[0]
        elif nome == b"data":
            amostras = corpo
        pos += 8 + tamanho + (tamanho % 2)
    if not taxa or not canais or not bits or not amostras:
        return None
    if formato == 3 and bits == 32:
        valores = array.array("f", amostras[: len(amostras) - len(amostras) % 4])
        escala = 1.0
    elif formato == 1 and bits == 16:
        valores = array.array("h", amostras[: len(amostras) - len(amostras) % 2])
        escala = 32768.0
    else:
        return len(amostras) / (taxa * canais * (bits // 8)), 0, 0.1  # outro formato: só a duração
    duracao = len(valores) / (taxa * canais)
    amostra = valores[:: max(1, canais * 2)]
    if not amostra:
        return duracao, 0, 0.0
    media = (sum(v * v for v in amostra) / len(amostra)) ** 0.5 / escala
    return duracao, _trechos_cortados(valores, escala, canais), media


# ------------------------------------------------------------------ conferência

def _assinatura(arquivo: Path) -> str:
    s = arquivo.stat()
    return f"{s.st_size}-{s.st_mtime_ns}"


def para_a_voz(texto: str, pronuncia: dict | None) -> str:
    """O texto como a voz lê: cada nome do "pronuncia" do projeto ({"Arles": "Árlis"}) trocado pela grafia de pronúncia,
    palavra inteira (a mesma troca do motor). Só a voz usa; a legenda e o roteiro ficam com a grafia certa."""
    for certo, como_le in (pronuncia or {}).items():
        texto = re.sub(r"(?<!\w)" + re.escape(certo) + r"(?!\w)", como_le, texto, flags=re.IGNORECASE)
    return texto


def fala_da_cena(cena: dict, projeto: dict) -> str:
    """O que a voz deve ler nesta cena: a fala (ou o texto) com a pronúncia do projeto."""
    return para_a_voz(cena.get("fala") or cena["texto"], projeto.get("pronuncia"))


def conferir_parte(pasta: Path, cena: dict, transcrever: Callable[[Path], str], antes: Parte | None = None,
                   pronuncia: dict | None = None) -> Parte:
    audio = pasta / "audio" / f"{cena['id']}.wav"
    if not audio.exists():
        return Parte(cena["id"], False, 0, ["falta o áudio"])
    if antes and antes.aprovada_de_ouvido and antes.assinatura == _assinatura(audio):
        return Parte(cena["id"], True, antes.nota, ["aprovada de ouvido"], antes.transcrito, True, antes.assinatura)
    medida = medir_wav(audio)
    if medida is None:
        return Parte(cena["id"], False, 0, ["o arquivo de áudio está corrompido"])
    duracao, cortados, media = medida
    motivos = []
    if cortados > TRECHOS_CORTADOS:
        motivos.append(f"áudio estourado ({cortados} trechos cortados no limite)")
    if media < VOLUME_MINIMO:
        motivos.append("volume muito baixo (quase mudo)")
    fala = fala_da_cena(cena, {"pronuncia": pronuncia})
    esperado = max(1.0, len(palavras(fala)) / PALAVRAS_POR_MINUTO * 60)
    if duracao < esperado * DURACAO_MIN or duracao > esperado * DURACAO_MAX:
        motivos.append(f"duração estranha ({duracao:.1f} s; o esperado era perto de {esperado:.1f} s)")
    try:
        lido = transcrever(audio)
    except Exception:  # noqa: BLE001 -- sem transcrição, a parte vai para você ouvir
        return Parte(cena["id"], None, None, motivos + ["não deu para transcrever: ouça esta parte"])
    nota, achados = diferencas(fala, lido)
    return Parte(cena["id"], not (motivos or achados), nota, motivos + achados, lido)


def conferir(pasta: Path, projeto: dict, transcrever: Callable[[Path], str]) -> list[Parte]:
    antes = ler(pasta)
    partes = [conferir_parte(pasta, c, transcrever, antes.get(c["id"]), projeto.get("pronuncia")) for c in projeto.get("cenas", [])]
    gravar(pasta, partes)
    return partes


def gravar(pasta: Path, partes: list[Parte]) -> None:
    (pasta / "audio").mkdir(exist_ok=True)
    (pasta / "audio" / ARQUIVO).write_text(json.dumps([asdict(p) for p in partes], ensure_ascii=False, indent=2),
                                           encoding="utf-8")


def aprovar_de_ouvido(pasta: Path) -> None:
    """Você ouviu e aprovou: as partes que a conferência marcou ficam aprovadas enquanto o áudio não mudar."""
    partes = list(ler(pasta).values())
    for p in partes:
        audio = pasta / "audio" / f"{p.cena}.wav"
        if not p.conferida and audio.exists():
            p.aprovada_de_ouvido, p.assinatura = True, _assinatura(audio)
    gravar(pasta, partes)


def ler(pasta: Path) -> dict[str, Parte]:
    arq = pasta / "audio" / ARQUIVO
    if not arq.exists():
        return {}
    try:
        return {p["cena"]: Parte(**p) for p in json.loads(arq.read_text(encoding="utf-8"))}
    except (ValueError, TypeError):
        return {}


# ------------------------------------------------------------------ áudio velho: fala ou voz mudaram

def _meta(pasta: Path, cena_id: str) -> Path:
    return pasta / "audio" / f"{cena_id}.meta.json"


def audio_velho(pasta: Path, projeto: dict) -> list[str]:
    """Cenas cujo áudio foi gravado com outra fala ou outra voz (ou sem registro): precisam de narração nova."""
    voz = (projeto.get("voz") or {}).get("perfil")
    velhas = []
    for c in projeto.get("cenas", []):
        if not (pasta / "audio" / f"{c['id']}.wav").exists():
            continue
        try:
            meta = json.loads(_meta(pasta, c["id"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        if meta.get("fala") != fala_da_cena(c, projeto) or meta.get("voz") != voz:
            velhas.append(c["id"])
    return velhas


def registrar_audio(pasta: Path, projeto: dict) -> None:
    """Anota com que fala e que voz cada WAV sem registro foi gravado (os desta rodada)."""
    voz = (projeto.get("voz") or {}).get("perfil")
    for c in projeto.get("cenas", []):
        if (pasta / "audio" / f"{c['id']}.wav").exists() and not _meta(pasta, c["id"]).exists():
            _meta(pasta, c["id"]).write_text(json.dumps({"fala": fala_da_cena(c, projeto), "voz": voz}, ensure_ascii=False),
                                              encoding="utf-8")


# Tarefa 116a: no Atlas novo, o buraco entre as falas, da última palavra de uma cena à primeira da seguinte, e a folga
# depois da última palavra no laço (iguais a BURACO_DA_HISTORIA e RESPIRO_DO_LACO, em motores/mapa/mapa_shorts.py).
# Tarefa 117a: depois do ponto, o meio-termo (BURACO_DEPOIS_DO_PONTO, igual ao do motor)
BURACO_DA_HISTORIA, BURACO_DEPOIS_DO_PONTO, RESPIRO_DO_LACO = 0.2, 0.35, 0.35


def buraco_da_historia(cena: dict) -> float:
    """A mesma conta do motor (mapa_shorts.buraco_da_historia)."""
    if "pausa_depois" in cena:
        return float(cena["pausa_depois"])
    fala = str(cena.get("fala") or cena.get("texto") or "").rstrip()
    return BURACO_DEPOIS_DO_PONTO if fala.endswith((".", "!", "?", "…")) else BURACO_DA_HISTORIA


def _palavras_da_cena(pasta: Path, cid: str) -> list[tuple[float, float]]:
    try:
        trans = json.loads((pasta / "audio" / f"{cid}.json").read_text(encoding="utf-8"))
        return [(float(w["start"]), float(w["end"])) for w in trans.get("words") or []]
    except (OSError, ValueError, KeyError, TypeError):
        return []


# Tarefa 118a: o começo e o fim da voz no WAV, como o motor mede (mapa_shorts.voz_no_wav)
VOZ_ABAIXO_DO_PICO = 35.0


def voz_no_wav(arquivo: Path) -> tuple[float, float] | None:
    """(começo, fim) da voz em segundos: o primeiro e o último trecho de 10 ms acima de VOZ_ABAIXO_DO_PICO dB do pico."""
    import wave

    import numpy as np
    try:
        with wave.open(str(arquivo)) as w:
            taxa, canais, larg = w.getframerate(), w.getnchannels(), w.getsampwidth()
            bruto = w.readframes(w.getnframes())
    except (OSError, EOFError, wave.Error):
        return None
    tipo = {2: np.int16, 4: np.int32}.get(larg)
    if tipo is None:
        return None
    x = np.frombuffer(bruto, tipo).astype(np.float64)
    if canais > 1:
        x = x[: len(x) // canais * canais].reshape(-1, canais).mean(axis=1)
    passo = max(1, taxa // 100)
    n = len(x) // passo
    if not n:
        return None
    db = 20 * np.log10(np.sqrt((x[: n * passo].reshape(n, passo) ** 2).mean(axis=1)) + 1e-9)
    acima = np.nonzero(db > db.max() - VOZ_ABAIXO_DO_PICO)[0]
    if not len(acima) or db.max() <= 20:  # o WAV mudo não tem voz para medir
        return None
    return float(acima[0] * passo / taxa), float((acima[-1] + 1) * passo / taxa)


def _duracao_no_atlas_novo(pasta: Path, projeto: dict, medidas: list) -> float:
    """A mesma conta da Linha do motor no Atlas novo (tarefa 116a)."""
    cenas = projeto.get("cenas", [])
    t, ultima, fim = float(projeto.get("respiro_inicial", 0.0)), None, 0.0
    for i, (c, m) in enumerate(zip(cenas, medidas)):
        dur = m[0]
        palavras = _palavras_da_cena(pasta, c["id"])
        primeira, final = (palavras[0][0], palavras[-1][1]) if palavras else (0.08, max(0.3, dur - 0.12))
        if palavras and (voz := voz_no_wav(pasta / "audio" / f"{c['id']}.wav")):  # tarefa 118a
            primeira, final = min(primeira, voz[0]), max(final, voz[1])
        if ultima is not None:
            t = ultima + buraco_da_historia(cenas[i - 1]) - primeira
        ultima, fim = t + final, t + dur
        t += dur
    total = fim + float(projeto.get("respiro_final", 0.9))
    return min(total, ultima + RESPIRO_DO_LACO) if projeto.get("laco") and ultima is not None else total


def duracao_da_narracao(pasta: Path, projeto: dict) -> float | None:
    """Quanto o vídeo deve durar pela narração: as partes, as pausas entre cenas e os respiros do começo e do fim."""
    medidas = [medir_wav(pasta / "audio" / f"{c['id']}.wav") for c in projeto.get("cenas", [])]
    if not medidas or any(m is None for m in medidas):
        return None
    if projeto.get("historia") and projeto.get("tema") == "atlas2":  # tarefa 116a
        return _duracao_no_atlas_novo(pasta, projeto, medidas)
    pausas = float(projeto.get("pausa_entre_cenas", 0.12)) * len(medidas)
    pausas += sum(float(c.get("pausa_depois", 0)) for c in projeto.get("cenas", []))
    return sum(m[0] for m in medidas) + float(projeto.get("respiro_inicial", 0.3)) + pausas + float(projeto.get("respiro_final", 1.2))
