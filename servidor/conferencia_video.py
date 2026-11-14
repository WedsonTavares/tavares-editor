"""Conferência do vídeo final, antes da sua aprovação (pedido do Wedson: "edição perfeita").

Mede com o FFmpeg o que dá para medir sem olho humano:
- arquivo inteiro e com áudio; resolução e quadros por segundo do formato;
- volume no padrão do YouTube (-14 LUFS) e pico verdadeiro abaixo de -1 dBTP;
- trechos pretos no meio do vídeo; áudio e vídeo com a mesma duração (sincronia);
- se a montagem foi codificada pela placa (NVENC) ou caiu para a CPU.
"""
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

TAMANHO = {"vertical": (1080, 1920), "longo": (1920, 1080)}
ALVO_LUFS, TOLERANCIA_LUFS, PICO_MAXIMO = -14.0, 1.5, -1.0


@dataclass
class Item:
    nome: str
    ok: bool
    detalhe: str


@dataclass
class Relatorio:
    ok: bool
    itens: list[Item] = field(default_factory=list)

    def para_json(self) -> dict:
        return {"ok": self.ok, "itens": [asdict(i) for i in self.itens]}

    def problemas(self) -> list[Item]:
        return [i for i in self.itens if not i.ok]


def achar_ffmpeg() -> str | None:
    if (exe := shutil.which("ffmpeg")):
        return exe
    try:  # no ambiente de desenvolvimento, o FFmpeg que vem no pacote imageio-ffmpeg
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def _rodar(ffmpeg: str, *args: str) -> str:
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    return r.stderr


def _segundos(texto: str) -> float:
    h, m, s = texto.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


class ConferenteDeVideo:
    def conferir(self, arquivo: Path, formato: str, duracao_esperada: float | None, log_da_montagem: str,
                 fps_esperado: float = 30, tamanho: tuple[int, int] | None = None) -> Relatorio:
        """Tarefa 92: "fps_esperado" é o do projeto (30, ou 60 no Atlas 2.0). Tarefa 105: "tamanho" é o do roteiro do
        Material dinâmico (o vídeo longo em 4K ou 1440p); sem ele, o do formato."""
        ffmpeg = achar_ffmpeg()
        if not ffmpeg:
            return Relatorio(False, [Item("FFmpeg", False, "FFmpeg não encontrado: não deu para conferir o vídeo.")])
        if not arquivo.is_file():
            return Relatorio(False, [Item("Arquivo", False, f"{arquivo.name} não existe.")])
        itens: list[Item] = []
        info = _rodar(ffmpeg, "-i", str(arquivo))
        video = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})[^\n]*?, ([\d.]+) fps", info)
        dur = re.search(r"Duration: (\d+:\d+:[\d.]+)", info)
        if not video or not dur:
            return Relatorio(False, [Item("Arquivo", False, "O vídeo não abriu: arquivo corrompido ou incompleto.")])
        largura, altura, fps, duracao = int(video.group(1)), int(video.group(2)), float(video.group(3)), _segundos(dur.group(1))
        esperado = tamanho or TAMANHO.get(formato)
        itens.append(Item("Resolução", (largura, altura) == esperado if esperado else True,
                          f"{largura}x{altura}" + (f" (esperado {esperado[0]}x{esperado[1]})" if esperado and (largura, altura) != esperado else "")))
        itens.append(Item("Quadros por segundo", abs(fps - fps_esperado) <= 0.5,
                          f"{fps:g} qps" + (f" (esperado {fps_esperado:g})" if abs(fps - fps_esperado) > 0.5 else "")))
        tem_audio = "Audio:" in info
        itens.append(Item("Áudio", tem_audio, "presente" if tem_audio else "o vídeo está sem áudio"))
        if duracao_esperada:
            itens.append(Item("Duração", abs(duracao - duracao_esperada) <= 1.5,
                              f"{duracao:.1f} s (o esperado é uns {duracao_esperada:.1f} s)"))
        else:
            itens.append(Item("Duração", duracao > 0, f"{duracao:.1f} s"))
        if tem_audio:
            medida = _rodar(ffmpeg, "-i", str(arquivo), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-")
            lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", medida)
            pico = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", medida)
            if lufs:
                valor = float(lufs[-1])
                itens.append(Item("Volume", abs(valor - ALVO_LUFS) <= TOLERANCIA_LUFS,
                                  f"{valor:.1f} LUFS (o YouTube usa {ALVO_LUFS:.0f})"))
            if pico and pico[-1] != "-inf":
                valor = float(pico[-1])
                itens.append(Item("Pico", valor <= PICO_MAXIMO + 0.05, f"{valor:.1f} dBTP (máximo {PICO_MAXIMO:.0f})"))
            tempos = {s: _rodar(ffmpeg, "-i", str(arquivo), "-map", f"0:{s}:0", "-c", "copy", "-f", "null", "-") for s in ("v", "a")}
            fim = {s: re.findall(r"time=(\d+:\d+:[\d.]+)", t) for s, t in tempos.items()}
            if fim["v"] and fim["a"]:
                diferenca = abs(_segundos(fim["v"][-1]) - _segundos(fim["a"][-1]))
                itens.append(Item("Sincronia", diferenca <= 0.25, f"áudio e vídeo com {diferenca:.2f} s de diferença"))
        preto = _rodar(ffmpeg, "-i", str(arquivo), "-map", "0:v:0", "-vf", "blackdetect=d=0.4:pix_th=0.10", "-an", "-f", "null", "-")
        trechos = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", preto)
        itens.append(Item("Quadros pretos", not trechos,
                          "nenhum" if not trechos else "; ".join(f"{float(a):.1f}–{float(b):.1f} s" for a, b in trechos[:5])))
        caiu = "CPU" in log_da_montagem or "processador (libx264)" in log_da_montagem  # mapa e documentário
        itens.append(Item("Codificação", not caiu, "NVENC (placa)" if not caiu else "caiu para a CPU: confira a placa e o driver"))
        return Relatorio(all(i.ok for i in itens), itens)
