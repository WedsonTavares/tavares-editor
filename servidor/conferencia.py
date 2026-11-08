"""Conferência da narração: a voz tem de sair perfeita (pedido do Wedson).

Cada parte é medida e comparada com o texto:
- a transcrição palavra por palavra (o motor já transcreve cada parte pelo WhisperX do VoiceStudio para sincronizar
  a legenda) contra a fala e contra o texto da legenda (números por extenso ou em algarismos);
- o volume: estourado (pico no máximo) ou quase mudo;
- a duração, contra o esperado pelo número de palavras.
"""
import array
import difflib
import json
import re
import unicodedata
import wave
from dataclasses import asdict, dataclass, field
from pathlib import Path

ARQUIVO = "conferencia.json"   # dentro de audio/
NOTA_MINIMA = 85                # abaixo disso, a voz não leu o texto direito
PALAVRAS_POR_MINUTO = 165


@dataclass
class Parte:
    cena: str
    conferida: bool
    nota: int | None = None        # 0 a 100: o quanto a leitura bate com o texto (None: sem transcrição)
    motivos: list[str] = field(default_factory=list)
    transcrito: str | None = None  # o que a voz leu, segundo a transcrição


def _palavras(texto: str) -> list[str]:
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", sem_acento)


def _semelhanca(a: list[str], b: list[str]) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


def _nivel(arquivo: Path) -> tuple[float, float, float] | None:
    """(duração em s, pico de 0 a 1, volume médio de 0 a 1) de um WAV de 16 bits."""
    try:
        with wave.open(str(arquivo)) as w:
            quadros, taxa, largura, canais = w.getnframes(), w.getframerate(), w.getsampwidth(), w.getnchannels()
            bruto = w.readframes(quadros)
    except (wave.Error, EOFError, OSError):
        return None
    duracao = quadros / taxa if taxa else 0.0
    if largura != 2 or not bruto:
        return duracao, 0.5, 0.1  # outro formato: não dá para medir o nível aqui, só a duração
    amostras = array.array("h", bruto[: len(bruto) - len(bruto) % 2])[:: max(1, canais * 4)]
    pico = max((abs(a) for a in amostras), default=0) / 32768
    media = (sum(a * a for a in amostras) / max(1, len(amostras))) ** 0.5 / 32768
    return duracao, pico, media


def conferir_parte(pasta: Path, cena: dict) -> Parte:
    audio = pasta / "audio" / f"{cena['id']}.wav"
    if not audio.exists():
        return Parte(cena["id"], False, 0, ["falta o áudio"])
    medida = _nivel(audio)
    if medida is None:
        return Parte(cena["id"], False, 0, ["o arquivo de áudio está corrompido"])
    duracao, pico, media = medida
    motivos = []
    if pico >= 0.995:
        motivos.append("áudio estourado (o volume bate no máximo)")
    if media < 0.01:
        motivos.append("volume muito baixo (quase mudo)")
    fala, texto = cena.get("fala") or cena["texto"], cena["texto"]
    esperado = max(1.0, len(_palavras(fala)) / PALAVRAS_POR_MINUTO * 60)
    if duracao < esperado * 0.45 or duracao > esperado * 2.2:
        motivos.append(f"duração estranha ({duracao:.1f} s; o esperado era perto de {esperado:.1f} s)")
    nota, transcrito = None, None
    trans = pasta / "audio" / f"{cena['id']}.json"
    if trans.exists():
        try:
            dados = json.loads(trans.read_text(encoding="utf-8"))
            transcrito = (dados.get("text") or " ".join(w.get("word", "") for w in dados.get("words", []))).strip()
        except ValueError:
            transcrito = None
        if transcrito is not None:
            lido = _palavras(transcrito)
            nota = round(100 * max(_semelhanca(lido, _palavras(fala)), _semelhanca(lido, _palavras(texto))))
            if nota < NOTA_MINIMA:
                motivos.append(f"a voz não leu exatamente o texto (nota {nota})")
    return Parte(cena["id"], not motivos, nota, motivos, transcrito)


def conferir(pasta: Path, projeto: dict) -> list[Parte]:
    partes = [conferir_parte(pasta, c) for c in projeto.get("cenas", [])]
    (pasta / "audio").mkdir(exist_ok=True)
    (pasta / "audio" / ARQUIVO).write_text(json.dumps([asdict(p) for p in partes], ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    return partes


def ler(pasta: Path) -> dict[str, Parte]:
    arq = pasta / "audio" / ARQUIVO
    if not arq.exists():
        return {}
    try:
        return {p["cena"]: Parte(**p) for p in json.loads(arq.read_text(encoding="utf-8"))}
    except (ValueError, TypeError):
        return {}


def duracao_da_narracao(pasta: Path, projeto: dict) -> float | None:
    """Quanto o vídeo deve durar pela narração: as partes, as pausas entre cenas e os respiros do começo e do fim."""
    partes = [_nivel(pasta / "audio" / f"{c['id']}.wav") for c in projeto.get("cenas", [])]
    if not partes or any(p is None for p in partes):
        return None
    pausas = float(projeto.get("pausa_entre_cenas", 0.12)) * len(partes)
    pausas += sum(float(c.get("pausa_depois", 0)) for c in projeto.get("cenas", []))
    return sum(p[0] for p in partes) + float(projeto.get("respiro_inicial", 0.3)) + pausas + float(projeto.get("respiro_final", 1.2))
