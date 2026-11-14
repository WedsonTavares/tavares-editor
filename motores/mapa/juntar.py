"""Tarefa 99, o 3.0: a junção do vídeo longo. Pedido do Wedson (13/11): "n pode parecer junção, no fim deve ficar liso".

Uso: python juntar.py <pasta do vídeo> [--saida nome.mp4] [--progresso-json]

Lê os takes aprovados (takes/01, takes/02...: o projeto e o vídeo de cada um, montados pelo motor do mapa, sem música),
emenda os takes codificando a imagem uma vez só (sem colar arquivos prontos), põe a música do vídeo (musica/) contínua por
cima de tudo, abaixando quando a voz fala, e acerta o volume do todo (-14 LUFS). Grava:
- o vídeo final;
- capitulos.json: os capítulos com os tempos ("00:00 ..."), o primeiro em 0:00, e os avisos do que o YouTube não aceita;
  e o que o painel confere (tarefa 100e): o arquivo, a duração, os quadros por segundo e onde começa cada take;
- emendas.json: em cada emenda, quanto a imagem muda de um quadro para o outro, comparado com os quadros vizinhos (um
  salto destoando dos vizinhos é a emenda aparecendo).
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mapa_shorts_juntar", os.path.join(AQUI, "mapa_shorts.py"))
m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(m)

CAPITULO_MINIMO_S = 10.0  # o YouTube só mostra os capítulos com 3 ou mais, o primeiro em 0:00 e cada um com 10 s ou mais
SALTO_DA_EMENDA = 2.5     # a mudança na emenda maior que isso vezes a dos vizinhos (e que 4 níveis) é a emenda aparecendo


def log(*a):
    print(*a, flush=True)


def takes_da_pasta(pasta):
    """As pastas dos takes, na ordem (takes/01, takes/02...), cada uma com o projeto e o vídeo montado."""
    raiz = os.path.join(pasta, "takes")
    if not os.path.isdir(raiz):
        m.die("Não achei a pasta takes/ deste vídeo.")
    takes = []
    for nome in sorted(os.listdir(raiz)):
        d = os.path.join(raiz, nome)
        arq = os.path.join(d, "projeto.json")
        if not (os.path.isdir(d) and os.path.isfile(arq)):
            continue
        proj = json.load(open(arq, encoding="utf-8"))
        video = os.path.join(d, proj["arquivo_saida"])
        if not os.path.isfile(video):
            m.die(f"O take {nome} ainda não foi montado ({proj['arquivo_saida']}).")
        takes.append({"nome": nome, "pasta": d, "projeto": proj, "video": video})
    if not takes:
        m.die("Nenhum take montado em takes/.")
    return takes


def tempo_em_texto(s):
    s = int(round(s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def capitulos(takes, ff):
    """Os capítulos do vídeo inteiro: o tempo de cada um no take (pelo mesmo relógio do motor) mais a duração dos takes
    anteriores. O primeiro vai para 0:00, como o YouTube pede."""
    lista, offset = [], 0.0
    for tk in takes:
        linha = m.Linha(tk["projeto"], tk["pasta"])
        for cap in tk["projeto"].get("capitulos") or []:
            t = linha.tempo(cap.get("em") or linha.ordem[0], linha.ordem[0], linha.inicio[linha.ordem[0]])
            lista.append({"segundos": round(offset + t, 2), "titulo": cap.get("titulo", "")})
        tk["duracao"] = m.ffprobe_dur(ff, tk["video"])
        tk["comeca"] = offset
        offset += tk["duracao"]
    lista.sort(key=lambda c: c["segundos"])
    if lista:
        lista[0]["segundos"] = 0.0
    avisos = []
    if len(lista) < 3:
        avisos.append(f"só {len(lista)} capítulo(s): o YouTube mostra os capítulos a partir de 3")
    for a, b in zip(lista, lista[1:] + [{"segundos": offset}]):
        if b["segundos"] - a["segundos"] < CAPITULO_MINIMO_S:
            avisos.append(f"o capítulo \"{a['titulo']}\" tem menos de {CAPITULO_MINIMO_S:.0f} s")
    for c in lista:
        c["tempo"] = tempo_em_texto(c["segundos"])
    return lista, avisos, offset


def musica_do_video(pasta):
    md = os.path.join(pasta, "musica")
    if os.path.isdir(md):
        for f in sorted(os.listdir(md)):
            if f.lower().endswith((".mp3", ".wav", ".m4a", ".ogg")):
                return os.path.join(md, f)
    return None


def juntar(pasta, saida):
    ff = m.ffmpeg_bin()
    takes = takes_da_pasta(pasta)
    caps, avisos, total = capitulos(takes, ff)
    log(f"{len(takes)} takes, {total:.1f} s, {len(caps)} capítulos")
    proj = takes[0]["projeto"]
    entradas, filtros = [], []
    for i, tk in enumerate(takes):
        entradas += ["-i", tk["video"]]
    n = len(takes)
    filtros.append("".join(f"[{i}:v][{i}:a]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][voz]")
    musica = musica_do_video(pasta)
    if musica:
        entradas += ["-stream_loop", "-1", "-i", musica]
        vm = m.volume_da_musica(ff, musica, total, m.alvo_da_musica(proj))
        inicio = m.inicio_da_musica(ff, musica)
        filtros.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={inicio:.3f},asetpts=PTS-STARTPTS,"
                       f"volume={vm},atrim=0:{total:.3f},afade=t=in:d=1.0,afade=t=out:st={max(0.0, total - 2.5):.3f}:d=2.5[m0]")
        filtros.append("[voz]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voz_mix][voz_sc]")
        filtros.append(f"[m0][voz_sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release={m.soltura_da_musica(proj):g}[m]")
        filtros.append("[voz_mix][m]amix=inputs=2:normalize=0:dropout_transition=0[mix]")
    else:
        filtros.append("[voz]aresample=48000,aformat=channel_layouts=stereo[mix]")
    filtros.append("[mix]loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.8:level=disabled[out]")
    grafo = os.path.join(pasta, "juntar_filtro.txt")
    open(grafo, "w", encoding="utf-8").write(";\n".join(filtros))
    if m.tem_nvenc(ff):
        venc = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0", "-profile:v", "high"]
    else:
        venc = ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high"]
    destino = os.path.join(pasta, saida)
    erro = ""
    for opcao in (["-/filter_complex", grafo], ["-filter_complex_script", grafo]):
        cmd = [ff, "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats", *entradas,
               *opcao, "-map", "[v]", "-map", "[out]", *venc, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
               "-ar", "48000", "-movflags", "+faststart", destino]
        codigo, erro = ffmpeg_com_andamento(cmd, total)
        if codigo == 0:
            break
    else:
        print(erro)
        m.die("Falha ao juntar os takes.")
    fps = int(proj.get("fps", 30))
    emendas = conferir_emendas(ff, destino, [tk["comeca"] for tk in takes[1:]], fps)
    json.dump({"arquivo": saida, "duracao": round(total, 2), "fps": fps,
               "takes": [{"take": tk["nome"], "comeca": round(tk["comeca"], 2), "duracao": round(tk["duracao"], 2)}
                         for tk in takes],
               "capitulos": caps, "avisos": avisos},
              open(os.path.join(pasta, "capitulos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(emendas, open(os.path.join(pasta, "emendas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for e in emendas:
        log(f"emenda em {tempo_em_texto(e['segundos'])}: {'lisa' if e['lisa'] else 'APARECE'} "
            f"(muda {e['salto']:.1f}, os vizinhos {e['vizinhos']:.1f})")
    log(f"Pronto: {destino} ({total:.1f} s)")
    m.progresso("pronto", arquivo=destino, duracao=round(total, 2), emendas=len(emendas),
                aparecem=sum(1 for e in emendas if not e["lisa"]))
    return destino


def ffmpeg_com_andamento(cmd, total):
    """Roda o FFmpeg contando o andamento (o painel mostra, e sem nenhuma linha por muito tempo ele acharia que o motor
    travou). Devolve o código de saída e o fim do erro."""
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as erro:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=erro, stdin=subprocess.DEVNULL, text=True,
                                encoding="utf-8", errors="replace")
        ultimo = -1
        for linha in proc.stdout:
            if not linha.startswith(("out_time_us=", "out_time_ms=")):  # os dois em microssegundos
                continue
            try:
                feito = int(min(100, int(linha.split("=", 1)[1]) / 1e6 / max(total, 0.1) * 100))
            except ValueError:
                continue
            if feito >= ultimo + 5:
                ultimo = feito
                m.progresso("juntar", feito=feito, total=100)
                log(f"juntando: {feito}%")
        proc.wait()
        erro.seek(0)
        return proc.returncode, erro.read()[-800:]


def conferir_emendas(ff, video, instantes, fps):
    """Em cada emenda, a mudança da imagem de um quadro para o outro, comparada com a dos quadros vizinhos (pequenos e em
    cinza, como na vistoria do tranquinho do 2.0)."""
    resultado = []
    w, h = 192, 108
    for t in instantes:
        ini = max(0.0, t - 6 / fps)
        bruto = subprocess.run([ff, "-nostdin", "-hide_banner", "-loglevel", "error", "-ss", f"{ini:.3f}", "-i", video,
                                "-frames:v", "12", "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                               capture_output=True).stdout
        q = np.frombuffer(bruto, dtype=np.uint8)
        if len(q) < w * h * 4:
            continue
        q = q[:len(q) // (w * h) * w * h].reshape(-1, h, w).astype(np.float32)
        d = np.mean(np.abs(np.diff(q, axis=0)), axis=(1, 2))
        meio = int(round((t - ini) * fps)) - 1
        meio = min(max(meio, 1), len(d) - 2)
        salto = float(max(d[meio - 1:meio + 2]))
        vizinhos = float(np.median(np.delete(d, range(meio - 1, meio + 2)))) if len(d) > 4 else 0.0
        resultado.append({"segundos": round(t, 2), "salto": round(salto, 2), "vizinhos": round(vizinhos, 2),
                          "lisa": salto <= max(4.0, SALTO_DA_EMENDA * vizinhos)})
    return resultado


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    saida = args[args.index("--saida") + 1] if "--saida" in args else "video_longo.mp4"
    m.PROGRESSO = "--progresso-json" in args  # tarefa 100e: os eventos "@@ {json}" para o painel
    juntar(os.path.abspath(args[0]), saida)
