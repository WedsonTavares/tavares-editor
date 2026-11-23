"""Apoio aos testes do servidor: o painel de verdade, com o Windows e o VoiceStudio trocados por falsos."""
import json
import threading
from dataclasses import dataclass, field
from pathlib import Path

from fastapi.testclient import TestClient

from servidor.app import Config, criar_app

TOKEN = "token-de-teste"
ENDERECO = "http://127.0.0.1:8765"


@dataclass
class SistemaFalso:
    """Faz o papel do Windows: registra o que o painel pediu e devolve respostas combinadas."""
    area_de_trabalho_: Path
    pasta_para_escolher: Path | None = None
    pedidos: list = field(default_factory=list)

    def area_de_trabalho(self) -> Path:
        return self.area_de_trabalho_

    def escolher_pasta(self, sugestao: Path | None) -> Path | None:
        self.pedidos.append(("escolher_pasta", sugestao))
        return self.pasta_para_escolher

    def abrir_pasta(self, pasta: Path) -> None:
        self.pedidos.append(("abrir_pasta", pasta))

    def abrir_terminal(self, pasta: Path, config_dir: Path | None, comando: list[str]) -> None:
        self.pedidos.append(("abrir_terminal", pasta, config_dir, comando))

    def manter_acordado(self, ligado: bool) -> None:
        self.pedidos.append(("manter_acordado", ligado))

    def acompanhar(self, arquivo: Path, titulo: str) -> None:
        self.pedidos.append(("acompanhar", arquivo, titulo))

    def reabrir_o_painel(self, raiz: Path, pid: int, porta: int) -> None:
        self.pedidos.append(("reabrir_o_painel", raiz, pid, porta))

    def mandar_para_lixeira(self, pasta: Path) -> None:
        """Como a Lixeira do Windows: a pasta sai do lugar, mas dá para recuperar."""
        import shutil
        destino = self.area_de_trabalho_.parent / "_lixeira" / pasta.name
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(pasta), str(destino))
        self.pedidos.append(("lixeira", pasta))

    def mandar_varios_para_lixeira(self, caminhos) -> None:
        """Tarefa 123: vários de uma vez, cada um com o nome dele na Lixeira."""
        import shutil
        lixeira = self.area_de_trabalho_.parent / "_lixeira"
        lixeira.mkdir(parents=True, exist_ok=True)
        for caminho in caminhos:
            shutil.move(str(caminho), str(lixeira / caminho.name))
        self.pedidos.append(("lixeira_varios", list(caminhos)))


class ComfyUIFalso:
    """Tarefa 61b: faz o papel do ComfyUI (o FLUX que desenha e o BiRefNet que recorta), instalado ou não. Anota o que fez."""
    def __init__(self, instalado: bool = True, sem_memoria: bool = False):
        self.instalado = instalado
        self.sem_memoria = sem_memoria  # o PC sem memória livre para o FLUX: o ComfyUI não liga
        self.chamadas: list[tuple] = []

    def disponivel(self) -> bool:
        return self.instalado

    def onde(self) -> str:
        return r"D:\ComfyUI\ComfyUI_windows_portable"

    def sessao(self, registrar=None):
        from contextlib import contextmanager

        @contextmanager
        def aberta():
            if self.sem_memoria:
                from servidor.comfyui import ComfyUIIndisponivel
                raise ComfyUIIndisponivel("pouca memória livre para o FLUX: 11,7 GB (ele precisa de uns 20)")
            self.chamadas.append(("liga",))
            try:
                yield self
            finally:
                self.chamadas.append(("desliga",))
        return aberta()

    def gerar(self, pedido: str, semente: int = 0):
        from PIL import Image, ImageDraw
        self.chamadas.append(("gerar", pedido))
        im = Image.new("RGBA", (96, 128), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((20, 10, 76, 118), fill=(200, 30, 30, 255))
        return im

    def recortar(self, imagem):
        self.chamadas.append(("recortar", imagem.size))
        return imagem.convert("RGBA")


@dataclass
class VoiceStudioFalso:
    """Faz o papel do VoiceStudio: vozes combinadas, ou fechado."""
    ligado: bool = True
    vozes_: list = field(default_factory=lambda: [{"id": "7de80535", "nome": "IA", "idioma": "pt"},
                                                   {"id": "a1b2c3d4", "nome": "Dini", "idioma": "pt"}])

    def vozes(self) -> list[dict]:
        if not self.ligado:
            from servidor.voicestudio import VoiceStudioFechado
            raise VoiceStudioFechado()
        return self.vozes_

    def amostra(self, voz_id: str) -> tuple[bytes, str]:
        if not self.ligado:
            from servidor.voicestudio import VoiceStudioFechado
            raise VoiceStudioFechado()
        return b"RIFF-amostra-" + voz_id.encode(), "audio/wav"

    transcricao_quebrada: bool = False
    textos_da_amostra: dict = field(default_factory=dict)        # voz -> o texto da amostra no perfil (sem texto: "")
    transcricoes_da_amostra: dict = field(default_factory=dict)  # voz -> o que a amostra fala, com o tempo de cada palavra

    def texto_da_amostra(self, voz_id: str) -> str:
        if not self.ligado:
            from servidor.voicestudio import VoiceStudioFechado
            raise VoiceStudioFechado()
        return self.textos_da_amostra.get(voz_id, "")

    def transcrever_amostra(self, voz_id: str) -> dict:
        from servidor.voicestudio import VoiceStudioFechado, VozNaoEncontrada
        if not self.ligado:
            raise VoiceStudioFechado()
        if voz_id not in self.transcricoes_da_amostra:
            raise VozNaoEncontrada(voz_id)
        return self.transcricoes_da_amostra[voz_id]

    def transcrever(self, arquivo: Path) -> str:
        """Transcreve sem saber o texto esperado: devolve o que a "voz" de mentira leu."""
        from servidor.voicestudio import VoiceStudioFechado
        if not self.ligado or self.transcricao_quebrada:
            raise VoiceStudioFechado()
        lido = arquivo.with_suffix(".lido.txt")
        return lido.read_text(encoding="utf-8") if lido.exists() else ""

    idiomas_transcritos: list = field(default_factory=list)  # tarefa 119: o idioma de cada transcrição do material
    sinteses: list = field(default_factory=list)             # tarefa 119: (voz, texto, idioma) de cada fala narrada

    def transcrever_palavras(self, arquivo: Path, idioma: str = "pt") -> dict:
        """Tarefa 20: as falas do meu material, com o tempo de cada palavra (sempre a mesma frase de mentira; em inglês,
        a da versão em inglês, tarefa 119)."""
        from servidor.voicestudio import VoiceStudioFechado
        if not self.ligado:
            raise VoiceStudioFechado()
        self.idiomas_transcritos.append(idioma)
        if idioma == "en":
            palavras = [("I", 0.3, 0.4), ("just", 0.4, 0.6), ("landed", 0.6, 1.0), ("in", 1.0, 1.1), ("Rome.", 1.1, 1.6)]
            return {"texto": "I just landed in Rome.", "palavras": [{"palavra": p, "inicio": i, "fim": f} for p, i, f in palavras]}
        palavras = [("Cheguei", 0.2, 0.6), ("em", 0.6, 0.7), ("Roma", 0.7, 1.1), ("hoje.", 1.1, 1.5)]
        return {"texto": "Cheguei em Roma hoje.", "palavras": [{"palavra": p, "inicio": i, "fim": f} for p, i, f in palavras]}

    def sintetizar(self, voz_id: str, texto: str, idioma: str) -> bytes:
        """Tarefa 119: a fala narrada (um WAV mudo de 2 s: a transcrição de mentira diz as palavras e o tempo)."""
        import io
        import wave
        from servidor.voicestudio import VoiceStudioFechado
        if not self.ligado:
            raise VoiceStudioFechado()
        self.sinteses.append((voz_id, texto, idioma))
        saida = io.BytesIO()
        with wave.open(saida, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            w.writeframes(b"\x00\x00" * 16000)
        return saida.getvalue()


PERGUNTAS = {"perguntas": [
    {"id": "Q1", "titulo": "Gancho", "texto": "Qual começo?", "opcoes": ["Pergunta do título", "Número que surpreende"],
     "recomendacao": "Pergunta do título"},
    {"id": "Q2", "titulo": "Duração", "texto": "Quantos segundos?", "recomendacao": "Uns 90 segundos"},
]}


PROJETO_MAPA = {"titulo": "Piratas", "cenas": [
    {"id": "S01", "texto": "Roma tinha piratas no mar.", "fala": "Roma tinha piratas no mar.", "camera": [16.0, 37.8, 1.15],
     "elementos": [{"tipo": "territorio", "camada": "roma_67ac", "fica": True}]},
    {"id": "S02", "texto": "Em 3 meses acabou.", "fala": "Em três meses acabou.", "camera": [12.7, 41.3, 2.4],
     "elementos": [{"tipo": "faixa", "texto": "3 MESES", "em": ":meses", "y": 520}]},
]}


def wav_mudo(arquivo: Path, segundos: float = 1.0) -> None:
    import wave
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(arquivo), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * segundos))


def narrar_de_mentira(pasta: Path, cena: dict, leitura: str | None = None, flutuante: bool = False, pico: float = 0.18) -> None:
    """Uma parte da narração como o motor deixa: WAV com som (um tom, como uma voz em volume normal)
    e a transcrição palavra por palavra. `leitura` troca o que a "voz" leu, para simular erro de leitura."""
    import math
    import struct
    import wave
    fala = leitura if leitura is not None else cena.get("fala", cena["texto"])
    palavras = fala.split()
    segundos = max(1.0, len(palavras) / 165 * 60)
    arquivo = pasta / "audio" / f"{cena['id']}.wav"
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    amostras = [pico * math.sin(2 * math.pi * 220 * i / 8000) for i in range(int(8000 * segundos))]
    if flutuante:  # WAV em ponto flutuante de 32 bits (formato 3), como alguns programas de voz gravam
        dados = b"".join(struct.pack("<f", a) for a in amostras)
        fmt = struct.pack("<HHIIHH", 3, 1, 8000, 8000 * 4, 4, 32)
        arquivo.write_bytes(b"RIFF" + struct.pack("<I", 4 + 8 + len(fmt) + 8 + len(dados)) + b"WAVE"
                            + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(dados)) + dados)
    else:
        with wave.open(str(arquivo), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            w.writeframes(b"".join(struct.pack("<h", int(32767 * a)) for a in amostras))
    (pasta / "audio" / f"{cena['id']}.lido.txt").write_text(fala, encoding="utf-8")
    passo = segundos / max(1, len(palavras))
    (pasta / "audio" / f"{cena['id']}.json").write_text(json.dumps({"text": fala, "words": [
        {"word": p, "start": round(i * passo, 2), "end": round((i + 1) * passo, 2)} for i, p in enumerate(palavras)]},
        ensure_ascii=False), encoding="utf-8")


@dataclass
class MotorFalso:
    """Faz o papel dos motores de vídeo: quadros (PNGs de mentira), narração (WAVs mudos), prévia e vídeo final."""
    ok: bool = True
    aviso_cpu: bool = False
    leituras_erradas: dict = field(default_factory=dict)  # cena -> quantas vezes a "voz" lê errado antes de acertar
    leituras: dict = field(default_factory=dict)  # cena -> o que a "voz" lê sempre (no lugar da fala)
    flutuante: bool = False  # grava os WAVs em ponto flutuante de 32 bits
    pico: float = 0.18       # 1.0 = normalizado em 0 dBFS
    chamadas: list = field(default_factory=list)
    faltando: list = field(default_factory=list)  # documentário: imagens que "não baixaram" do Wikimedia
    narradas: list = field(default_factory=list)  # documentário: seções narradas, na ordem
    baixadas: list = field(default_factory=list)  # documentário: imagens "baixadas do Wikimedia" (sem as do banco)
    falhar_no_final: int = 0  # motor de edição: quantas vezes o vídeo final cai (a prévia sai), como num painel fechado no meio
    problemas_do_desenho: list = field(default_factory=list)  # tarefa 33: o que cada --revisao acusa (uma lista por rodada)
    perguntas_do_desenho: list = field(default_factory=list)  # 23/11: o que toda --revisao pergunta só para a IA (não é erro)
    emenda_aparece: bool = False  # tarefa 100e: a junção mede a emenda entre o Take 1 e o Take 2 destoando das vizinhas

    def rodar(self, motor, pasta, args, ao_progresso):
        from servidor.motores import ResultadoMotor
        self.chamadas.append((motor, pasta, list(args)))
        if not self.ok:
            return ResultadoMotor(ok=False, mensagem="O motor parou: projeto com elemento desconhecido.")
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8")) if (pasta / "projeto.json").exists() else {}
        if motor == "juntar":  # tarefa 100e: a junção dos takes do vídeo longo (juntar.py)
            saida = args[args.index("--saida") + 1]
            ao_progresso({"fase": "juntar", "feito": 100, "total": 100})
            (pasta / saida).write_bytes(b"\x00\x00\x00\x18ftypmp42")
            nomes = sorted(d.name for d in (pasta / "takes").iterdir() if d.is_dir())
            (pasta / "capitulos.json").write_text(json.dumps({
                "arquivo": saida, "duracao": 720.5, "fps": 30,
                "takes": [{"take": n, "comeca": 180.0 * i, "duracao": 180.0} for i, n in enumerate(nomes)],
                "capitulos": [{"segundos": 0.0, "tempo": "00:00", "titulo": "Nome do capítulo 1"},
                              {"segundos": 61.0, "tempo": "01:01", "titulo": "Nome do capítulo 2"}],
                "avisos": []}, ensure_ascii=False), encoding="utf-8")
            (pasta / "emendas.json").write_text(json.dumps([
                {"segundos": 180.0 * i, "salto": 9.0 if self.emenda_aparece and i == 1 else 1.0, "vizinhos": 1.2,
                 "lisa": not (self.emenda_aparece and i == 1)} for i in range(1, len(nomes))]), encoding="utf-8")
            return ResultadoMotor(ok=True, final={"fase": "pronto", "arquivo": str(pasta / saida)})
        if "--capa" in args:  # tarefa 47: o quadro mais forte, sem legenda, para a capa
            from PIL import Image
            Image.new("RGB", (1080, 1920), (60, 90, 120)).save(pasta / "capa-base.png")
            return ResultadoMotor(ok=True, final={"fase": "pronto", "arquivo": str(pasta / "capa-base.png")})
        if motor == "documentario":
            return self._documentario(pasta, projeto, args, ao_progresso)
        if motor == "edicao" and "--quadros" not in args:  # tarefa 23: o motor de edição do meu material
            if not args and self.falhar_no_final:
                self.falhar_no_final -= 1
                return ResultadoMotor(ok=False, mensagem="O motor parou no meio do vídeo final.")
            roteiro = json.loads((pasta / "roteiro-de-edicao.json").read_text(encoding="utf-8"))
            nome = roteiro["arquivo_saida"]
            if "--rapido" in args:
                nome = nome.replace(".mp4", "_rapido.mp4")
            ao_progresso({"fase": "trechos", "feito": 2, "total": 2})
            (pasta / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42")
            if "--rapido" not in args:
                (pasta / "timeline_premiere.xml").write_text("<xmeml/>", encoding="utf-8")
            return ResultadoMotor(ok=True, final={"fase": "pronto", "arquivo": str(pasta / nome)})
        if "--revisao" in args:  # tarefa 33: as folhas de contato e o relatório do desenho
            destino = pasta / "quadro-chave" / "revisao"
            destino.mkdir(parents=True, exist_ok=True)
            (destino / "folha_01.jpg").write_bytes(b"\xff\xd8\xff\xe0")
            problemas = self.problemas_do_desenho.pop(0) if self.problemas_do_desenho else []
            (destino / "relatorio.json").write_text(json.dumps({
                "duracao": 10.0, "cenas": len(projeto.get("cenas", [])), "folhas": ["folha_01.jpg"],
                "problemas": problemas, "perguntas": self.perguntas_do_desenho}, ensure_ascii=False), encoding="utf-8")
            return ResultadoMotor(ok=True, final={"fase": "pronto"})
        if "--narracao" in args:
            for cena in projeto.get("cenas", []):
                if not (pasta / "audio" / f"{cena['id']}.wav").exists():
                    erros = self.leituras_erradas.get(cena["id"], 0)
                    self.leituras_erradas[cena["id"]] = max(0, erros - 1)
                    leitura = "palavras completamente diferentes daqui" if erros else self.leituras.get(cena["id"])
                    narrar_de_mentira(pasta, cena, leitura, self.flutuante, self.pico)
                    ao_progresso({"fase": "narracao", "mensagem": f"Narração {cena['id']}"})
            return ResultadoMotor(ok=True, final={"fase": "pronto"})
        if "--quadros" not in args:
            nome = projeto.get("arquivo_saida", "video.mp4")
            if "--rapido" in args:
                nome = nome.replace(".mp4", "_previa.mp4")
                quadros = pasta / "_render" / "quadros_540x960_15"  # como o motor de verdade: os quadros da prévia ficam
                quadros.mkdir(parents=True, exist_ok=True)
                (quadros / "00000.jpg").write_bytes(b"\xff\xd8\xff\xe0")
            for feito in (30, 60):
                ao_progresso({"fase": "quadros", "feito": feito, "total": 60, "falta_s": 60 - feito})
            if self.aviso_cpu and "--rapido" not in args:
                ao_progresso({"fase": "aviso", "mensagem": "NVENC indisponível; codificando pela CPU"})
            (pasta / nome).write_bytes(b"\x00\x00\x00\x18ftypmp42")
            return ResultadoMotor(ok=True, final={"fase": "pronto", "arquivo": str(pasta / nome)})
        destino = pasta / "quadro-chave"
        destino.mkdir(exist_ok=True)
        for i in range(3):
            ao_progresso({"fase": "quadros", "feito": i + 1, "total": 3})
            (destino / f"quadro_{i + 1:02d}.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        return ResultadoMotor(ok=True)

    def _documentario(self, pasta, projeto, args, ao_progresso):
        """O motor do documentário: capa e grade no quadro-chave, uma narração por seção e o vídeo com a descrição."""
        from servidor.motores import ResultadoMotor
        if "--quadro-chave" in args:
            destino = pasta / "quadro-chave"
            destino.mkdir(exist_ok=True)
            for nome in ("capa.jpg", "grade.jpg"):
                (destino / nome).write_bytes(b"\xff\xd8\xff\xe0")
            # como o motor de verdade: as imagens em imagens/ e o crédito de cada uma em creditos.json (o que já está
            # lá, vindo do banco do perfil, não é baixado de novo)
            from servidor.projeto_documentario import arquivo_da_imagem, imagens_do_projeto
            creditos = json.loads((pasta / "creditos.json").read_text(encoding="utf-8")) if (pasta / "creditos.json").exists() else {}
            (pasta / "imagens").mkdir(exist_ok=True)
            for nome in imagens_do_projeto(projeto):
                if nome not in creditos:
                    self.baixadas.append(nome)  # tarefa 25: o que veio do banco não entra aqui
                    (pasta / "imagens" / arquivo_da_imagem(nome)).write_bytes(b"\xff\xd8\xff\xe0" + nome.encode())
                    creditos[nome] = {"autor": "Autor de teste", "licenca": "CC BY-SA 4.0",
                                      "pagina": f"https://commons.wikimedia.org/wiki/File:{nome}"}
            (pasta / "creditos.json").write_text(json.dumps(creditos, ensure_ascii=False), encoding="utf-8")
            return ResultadoMotor(ok=True, final={"fase": "pronto", "faltando": list(self.faltando)})
        for secao in projeto.get("secoes", []):
            if not (pasta / "audio" / f"{secao['id']}.wav").exists():
                texto = (pasta / secao["texto"]).read_text(encoding="utf-8")
                narrar_de_mentira(pasta, {"id": secao["id"], "texto": texto})
                self.narradas.append(secao["id"])
                ao_progresso({"fase": "narracao", "mensagem": f"parte {secao['id']}"})
        if "--narracao" in args:
            return ResultadoMotor(ok=True, final={"fase": "pronto"})
        ao_progresso({"fase": "cenas", "feito": 1, "total": 1})
        (pasta / projeto.get("arquivo_saida", "video.mp4")).write_bytes(b"\x00\x00\x00\x18ftypmp42")
        (pasta / "descricao_final.txt").write_text("00:00 Abertura\n02:10 A virada\n", encoding="utf-8")
        return ResultadoMotor(ok=True, final={"fase": "pronto"})

    def parar(self):
        pass


@dataclass
class ConferenteFalso:
    """Faz o papel da conferência do vídeo final (FFmpeg): devolve o relatório combinado."""
    problemas: list = field(default_factory=list)  # nomes dos itens que não passam
    chamadas: list = field(default_factory=list)

    def conferir(self, arquivo, formato, duracao_esperada, log_da_montagem, fps_esperado=30, tamanho=None):
        from servidor.conferencia_video import Item, Relatorio
        self.chamadas.append((arquivo, formato, duracao_esperada, log_da_montagem, fps_esperado))
        self.tamanhos = [*getattr(self, "tamanhos", []), tamanho]  # tarefa 105
        itens = [Item(n, n not in self.problemas, "ruim" if n in self.problemas else "ok")
                 for n in ("Resolução", "Volume", "Quadros pretos", "Sincronia")]
        return Relatorio(all(i.ok for i in itens), itens)


# 13/11: a ficha de SEO do canal (o estudo de SEO do Lupa no Mapa, replicado) e um pacote que segue ela
FICHA_DE_TESTE = {
    "frase_do_canal": "No Roma em Mapas, a história de Roma explicada em mapas: batalhas, engenharia e curiosidades da Roma "
                      "Antiga em um minuto.",
    "linha_de_inscricao": "Inscreva-se para ver Roma de perto: https://www.youtube.com/@RomaEmMapas?sub_confirmation=1",
    "tags_fixas": ["roma antiga", "história de roma", "império romano", "Roma em Mapas"],
    "pilares": [{"nome": "Batalhas", "playlist": "Batalhas de Roma", "tag": "batalhas de roma"},
                {"nome": "Engenharia", "playlist": "Engenharia romana", "tag": "engenharia romana"}],
    "hashtags_do_nicho": ["#roma", "#historia"], "categoria": "Educação", "idioma": "Português (Brasil)"}
PACOTE_NA_FICHA = {
    "titulo": "Como Roma acabou com os piratas em 3 meses?",
    "descricao": ("Piratas de Roma: como Pompeu limpou o Mediterrâneo em 3 meses, em 67 a.C.\n\n"
                  "Roma passava fome porque os piratas fechavam o mar. Pompeu dividiu o Mediterrâneo em 13 zonas e "
                  "usou 500 navios.\n\n" + FICHA_DE_TESTE["frase_do_canal"] + "\n\n" + FICHA_DE_TESTE["linha_de_inscricao"]
                  + "\n\nFontes: Plutarco (Vida de Pompeu); Cássio Dio (História Romana, livro 36).\n\n"
                  "Mapa: NASA Earth Observatory (Blue Marble) e Natural Earth.\n\n#shorts #piratas #pompeu #roma"),
    "tags": ["piratas de roma", "piratas", "pompeu", "pompeu piratas", "mar mediterraneo", "batalhas de roma",
             "roma antiga", "história de roma", "império romano", "Roma em Mapas"],
    "comentario_fixado": "Você teria entrado na frota de Pompeu?", "pilar": "Batalhas", "video_relacionado": ""}


# 13/11: o post das 18h do pacote (um teste do YouTube, com a resposta certa e a explicação)
POST_DAS_18H = {"tipo": "teste", "pergunta": "Por que Roma ficou sem trigo em 67 a.C.?",
                "opcoes": ["Uma seca no Egito", "Os piratas fecharam o mar", "Uma guerra civil"], "correta": 2,
                "explicacao": "Os piratas fecharam o mar. O Short de hoje mostra no mapa como Pompeu limpou tudo em 3 meses."}


@dataclass
class ClaudeFalso:
    """Faz o papel do Claude Code. Cada chamada segue o próximo cenário da lista (o último se repete):
    "escreve" (roteiro e contexto), "sem_roteiro", "sem_contexto", "falha", "lento" (espera `liberar`),
    "pergunta" (grava perguntas.json e para), "pergunta_invalida", "limite" (bate no limite de uso da conta),
    "projeto" (projeto de cenas do mapa) ou "projeto_invalido"."""
    cenarios: list = field(default_factory=lambda: ["escreve"])
    projeto: dict | None = None  # o projeto que o cenário "projeto" escreve (padrão: PROJETO_MAPA)
    resposta: str | None = None  # o que o cenário "responde" diz na Conversa (tarefa 32: a proposta de regra)
    # tarefa 33: a revisão do desenho é uma conversa à parte (não conta na ordem dos cenários): "nada" não muda o projeto,
    # "corrige" tira o cartão da S02 na palavra certa, "estraga" deixa o projeto sem cenas. O último se repete.
    revisoes: list = field(default_factory=lambda: ["nada"])
    revisoes_feitas: list = field(default_factory=list)
    # tarefa 122i: a correção das cenas escolhidas também é à parte: "cena" põe a faixa da S02 mais acima e, de quebra,
    # mexe na câmera da S01 e na fala da S02 (a trava do painel desfaz as duas); "estraga" deixa o projeto sem cenas
    correcoes: list = field(default_factory=lambda: ["cena"])
    correcoes_feitas: list = field(default_factory=list)
    modelo: str | None = None  # tarefa 66: quem respondeu, como o executor diz (None: não disse)
    uso: dict | None = None  # 12/11: o uso que o evento final informa (None: não informou)
    chamadas: list = field(default_factory=list)
    liberar: threading.Event = field(default_factory=threading.Event)
    parado: threading.Event = field(default_factory=threading.Event)

    def parar(self):
        """O painel fechou: interrompe o que estiver rodando."""
        self.parado.set()
        self.liberar.set()

    def _revisar(self, pedido):
        from servidor.claude import ResultadoClaude
        cenario = self.revisoes[min(len(self.revisoes_feitas), len(self.revisoes) - 1)]
        self.revisoes_feitas.append(pedido)
        arquivo = pedido.pasta / "projeto.json"
        if cenario == "corrige":
            projeto = json.loads(arquivo.read_text(encoding="utf-8"))
            projeto["cenas"][1]["elementos"][0]["ate"] = ":acabou"
            arquivo.write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
        elif cenario == "estraga":
            arquivo.write_text(json.dumps({"titulo": "sem cenas"}), encoding="utf-8")
        return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-revisao")

    def _corrigir(self, pedido):
        from servidor.claude import ResultadoClaude
        cenario = self.correcoes[min(len(self.correcoes_feitas), len(self.correcoes) - 1)]
        self.correcoes_feitas.append(pedido)
        arquivo = pedido.pasta / "projeto.json"
        if cenario == "cena":
            projeto = json.loads(arquivo.read_text(encoding="utf-8"))
            projeto["cenas"][1]["elementos"][0]["y"] = 380
            projeto["cenas"][1]["fala"] = "Em três meses, acabou de vez."
            projeto["cenas"][0]["camera"] = [0.0, 0.0, 3.0]
            arquivo.write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
        elif cenario == "estraga":
            arquivo.write_text(json.dumps({"titulo": "sem cenas"}), encoding="utf-8")
        return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-correcao")

    def rodar(self, pedido, ao_evento):
        from servidor.claude import ResultadoClaude
        if self.parado.is_set():  # como o executor de verdade: com o painel fechando, não começa outro Claude
            return ResultadoClaude(ok=False, mensagem="O painel está fechando.")
        if "confira o que você desenhou" in pedido.texto:
            return self._revisar(pedido)
        if "Corrija só o que está errado nas cenas" in pedido.texto:
            return self._corrigir(pedido)
        cenario = self.cenarios[min(len(self.chamadas), len(self.cenarios) - 1)]
        self.chamadas.append(pedido)
        # tarefa 49: "escreve+sem_humanizer" diz que o Claude não carregou o humanizer; "+com_humanizer", que carregou
        cenario, _, skills = cenario.partition("+")
        resultado = self._cenario(pedido, ao_evento, cenario)
        if skills:
            resultado.skills = [] if skills == "sem_humanizer" else ["humanizer"]
        if self.modelo:
            resultado.modelo = self.modelo
        if self.uso:
            resultado.uso = dict(self.uso)
        return resultado

    def _cenario(self, pedido, ao_evento, cenario):
        from servidor.claude import ResultadoClaude
        if cenario in ("roteiro_embalagem_certa", "roteiro_embalagem_errada", "abre_certo"):  # tarefa 51: a embalagem
            abertura = ("Há quase dois mil anos, em Roma, um imperador mandou erguer o Panteão."
                        if cenario == "roteiro_embalagem_errada" else "O Panteão tem 1.900 anos e nenhuma barra de aço.")
            (pedido.pasta / "roteiro.md").write_text(
                "# Roteiro\n\n## Embalagem\n\nTítulo: O segredo do Panteão\nPalavra-chave: Panteão\n\n"
                f"| Cena | Narração |\n|---|---|\n| S01 | {abertura} |\n| S02 | E está de pé até hoje. |\n", encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Roteiro com a embalagem.\n")
            return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-1")
        if cenario in ("humaniza", "nao_humaniza"):  # tarefa 49: o pedido de passar pelo humanizer, atendido ou não
            return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-1",
                                   skills=["humanizer"] if cenario == "humaniza" else [])
        ao_evento("Lendo o contexto do canal e do vídeo")
        if cenario == "lento":
            if getattr(pedido, "ao_sessao", None):  # 12/11: a conversa começou (o evento "init" do Claude Code)
                pedido.ao_sessao("sessao-1")
            self.liberar.wait(10)
            if self.parado.is_set():  # o painel fechou no meio: o Claude de verdade sai sem terminar
                return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="O Claude saiu sem terminar (código 1).")
        if cenario == "rede":  # 12/11: a internet caiu no meio (o quadro-chave do vídeo 04 do Lupa)
            return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="API Error: Connection dropped (ECONNRESET). "
                                   "A VPN, firewall, or security software can cause this.")
        if cenario == "falha":
            return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="O Claude parou no meio.")
        if cenario.startswith("limite"):
            from datetime import datetime, timedelta
            renova = {"limite": datetime.now() + timedelta(hours=2), "limite_sem_hora": None,
                      "limite_no_passado": datetime.now() - timedelta(hours=1),
                      "limite_curto": datetime.now() + timedelta(seconds=1)}[cenario]
            return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="5-hour limit reached",
                                   limite=True, renova_em=renova)
        if cenario == "pergunta_invalida_depois":
            cenario = "pergunta"
        if cenario == "pergunta":
            (pedido.pasta / "perguntas.json").write_text(json.dumps(PERGUNTAS, ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario == "pergunta_invalida":
            (pedido.pasta / "perguntas.json").write_text('{"perguntas": "isso não é uma lista"}', encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario == "pacote_com_etiquetas":  # tarefa 25: o Claude do pacote etiqueta os assets novos do banco
            import re
            achado = re.search(r"- (\w{12}): Pompeu\.jpg", pedido.texto)
            if achado:
                (pedido.pasta / "banco-etiquetas.json").write_text(json.dumps({achado.group(1): ["general romano", "retrato"]}),
                                                                  encoding="utf-8")
            cenario = "pacote"
        if cenario in ("pacote_seo", "pacote_uma_capa"):  # tarefas 47 e 50: títulos alternativos, palavras-chave e capas
            capas = ({"capa": {"texto": "ROMA CONTRA OS PIRATAS", "destaque": "PIRATAS", "cena": "S02"}}
                     if cenario == "pacote_uma_capa" else
                     {"capas": [{"texto": "ROMA CONTRA OS PIRATAS", "destaque": "PIRATAS", "cena": "S02"},
                                {"texto": "3 MESES?", "destaque": "3", "cena": "S01"},
                                {"texto": "O FIM DOS PIRATAS", "destaque": "FIM", "cena": "S02"}]})
            (pedido.pasta / "pacote.json").write_text(json.dumps({
                "titulo": "Como Roma acabou com os piratas em 3 meses?",
                "titulos_alternativos": ["Roma venceu os piratas em 90 dias?", "O plano de Roma contra os piratas"],
                "descricao": "Piratas: como Roma limpou o mar em 3 meses.\n\nNo Roma em Mapas, a história no mapa.\n\n#shorts #roma",
                "tags": ["piratas", "roma antiga", "pompeu", "Roma em Mapas"],
                "palavras_chave": ["piratas", "roma antiga", "pompeu"],
                "comentario_fixado": "Comenta: você teria entrado na frota de Pompeu?", **capas}, ensure_ascii=False),
                encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Pacote de publicação escrito, com SEO e capa.\n")
            return ResultadoClaude(ok=True, sessao="sessao-3")
        if cenario in ("pacote_segue_ficha", "pacote_cria_ficha", "corrige_seo"):  # 13/11: a ficha de SEO do canal
            ficha = {"ficha": FICHA_DE_TESTE} if cenario == "pacote_cria_ficha" else {}
            (pedido.pasta / "pacote.json").write_text(json.dumps({**PACOTE_NA_FICHA, **ficha}, ensure_ascii=False), encoding="utf-8")
            if cenario != "corrige_seo":
                with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                    f.write("\n- Pacote de publicação escrito, pela ficha de SEO do canal.\n")
            return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-3")
        if cenario == "busca_do_dia":  # tarefa 84: as pautas do dia (a terceira repete uma pauta que o canal já tem)
            def pauta(titulo):
                return {"titulo": titulo, "tema": "o assunto quente", "original": "The lake that vanished in a week",
                        "views_do_original": "100 mil em 2 h", "por_que_agora": "100 mil views em 2 horas",
                        "vale_ate": "2099-01-01", "notas": "- o fato principal",
                        "fontes": ["https://exemplo.org/a", "https://exemplo.org/b"]}
            (pedido.pasta / "pautas-do-dia.json").write_text(json.dumps({"pautas": [
                pauta("O lago que sumiu em uma semana"), pauta("A cidade que afundou 1 metro"),
                pauta("Darién: o buraco que corta a estrada mais longa do mundo")]}, ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-busca")
        if cenario == "corrige_post":  # 13/11: o post das 18h corrigido, na mesma conversa
            arquivo = pedido.pasta / "pacote.json"
            arquivo.write_text(json.dumps({**json.loads(arquivo.read_text(encoding="utf-8")), "post": POST_DAS_18H},
                                          ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao=pedido.sessao or "sessao-3")
        if cenario in ("pacote", "pacote_invalido", "pacote_com_post", "pacote_post_errado"):
            titulo = "x" * 130 if cenario == "pacote_invalido" else "Como Roma acabou com os piratas em 3 meses?"
            post = ({"post": POST_DAS_18H} if cenario == "pacote_com_post" else
                    {"post": {**POST_DAS_18H, "opcoes": ["x" * 81, "Os piratas fecharam o mar"]}} if cenario == "pacote_post_errado"
                    else {})
            (pedido.pasta / "pacote.json").write_text(json.dumps({
                "titulo": titulo, "descricao": "Em 67 a.C., Roma passava fome por causa dos piratas.\n\n#shorts #historia",
                "tags": ["roma antiga", "piratas", "pompeu", "história"], **post}, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Pacote de publicação escrito.\n")
            return ResultadoClaude(ok=True, sessao="sessao-3")
        if cenario == "micropublico":  # etapa 3 (tarefa 13): o público brasileiro do tema
            (pedido.pasta / "micropublico.md").write_text("# Micropúblico\n\nHomens de 25 a 44 que gostam de história.\n", encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Micropúblico estudado.\n")
            return ResultadoClaude(ok=True, sessao="sessao-micro")
        if cenario == "formato":  # etapa 4: a skill do canal a partir das legendas do canal modelo
            (pedido.pasta / "skill").mkdir(exist_ok=True)
            (pedido.pasta / "skill" / "rascunho.md").write_text(
                "## Roteiro\n\n- Pergunta no título e número no primeiro segundo.\n\n## Visual\n\n- Mapa ilustrado.\n", encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Formato dissecado.\n")
            return ResultadoClaude(ok=True, sessao="sessao-formato")
        if cenario == "pautas":  # etapa 5: 15 pautas para a aprovação 2
            novas = [{"titulo": f"Pauta nova {n}", "original": f"Original {n}", "views_do_original": f"{n}00 mil",
                      "tema": f"Tema {n}", "notas": f"- Fato {n}.\n- A conferir antes de gravar: a data {n}."} for n in range(1, 16)]
            (pedido.pasta / "pautas-novas.json").write_text(json.dumps({"pautas": novas}, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- 15 pautas propostas.\n")
            return ResultadoClaude(ok=True, sessao="sessao-pautas")
        if cenario == "decupagem_so_legenda":  # tarefa 22: a correção pontual da legenda, partindo do roteiro anterior
            arq = pedido.pasta / "roteiro-de-edicao.json"
            roteiro = json.loads(arq.read_text(encoding="utf-8"))
            roteiro["legenda"] = {"destaque": "#22CC55", "palavras_por_vez": 1}
            arq.write_text(json.dumps(roteiro, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Legenda trocada.\n")
            return ResultadoClaude(ok=True, sessao="sessao-decupagem")
        if cenario.startswith("decupagem"):  # tarefa 22: o roteiro de edição do meu material (áudio de 3 s e uma foto)
            import re
            achado = re.search(r'Formato do vídeo: "(\w+)"', pedido.texto)
            formato = "longo" if cenario == "decupagem_longo" else (achado.group(1) if achado else "vertical")
            roteiro = {"titulo": "Minha viagem", "formato": formato,
                       "cortes": [{"arquivo": "audios/abertura.wav", "inicio": 2.5, "fim": 3.0, "motivo": "silêncio"}],
                       "trechos": [{"id": "T01", "arquivo": "audios/abertura.wav", "inicio": 0,
                                    "fim": 9.0 if cenario == "decupagem_invalida" else 2.5, "motivo": "a chegada",
                                    "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 0, "dur": 2.5, "layout": "tela-cheia"}]},
                                   {"id": "T02", "arquivo": "fotos/coliseu.jpg", "dur": 2.0,
                                    "motivo": "" if cenario == "decupagem_sem_motivo" else "o Coliseu de perto"}]}
            if "Cortes verticais" in pedido.texto:
                roteiro["verticais"] = [{"id": "V01", "titulo": "A chegada em Roma", "trechos": ["T01"]}]
            (pedido.pasta / "roteiro-de-edicao.json").write_text(json.dumps(roteiro, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Decupagem feita.\n")
            return ResultadoClaude(ok=True, sessao="sessao-decupagem")
        if cenario.startswith("versao_em_ingles"):  # tarefa 119: o roteirista americano adapta cada trecho
            original = json.loads((pedido.pasta / "roteiro-de-edicao-do-original.json").read_text(encoding="utf-8"))
            fala = "I just touched down in Rome." if cenario == "versao_em_ingles_corrige" else "I just landed in Rome."
            trechos = [{"id": t["id"], "fala": fala if t["arquivo"].startswith("audios/") else "",
                        "em_portugues": "Acabei de chegar em Roma." if t["arquivo"].startswith("audios/") else "",
                        "por_que": "\"hoje\" sai: o americano conta a chegada no presente",
                        "textos": [{"texto": "ROME, DAY 1", "destaque": "DAY 1"} for _ in t.get("textos", [])]}
                       for t in original["trechos"]]
            dados = {"titulo": "My trip to Rome", "serve": cenario != "versao_em_ingles_nao_serve",
                     "por_que_nao": "o vídeo compara o preço com o salário mínimo do Brasil", "trechos": trechos}
            if cenario == "versao_em_ingles_pula":
                dados["trechos"] = trechos[1:]
            (pedido.pasta / "versao-em-ingles.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Versão em inglês escrita.\n")
            return ResultadoClaude(ok=True, sessao="sessao-versao")
        if cenario in ("revisao_aprovada", "revisao_reprova"):  # tarefa 119: o revisor americano, numa conversa à parte
            pontos = [] if cenario == "revisao_aprovada" else [
                {"trecho": "T01", "problema": "soa traduzido: o americano diz que chegou de avião", "sugestao": "I just touched down in Rome."}]
            (pedido.pasta / "revisao-americana.json").write_text(json.dumps(
                {"aprovado": cenario == "revisao_aprovada", "pontos": pontos}, ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-revisor")
        if cenario == "responde":  # a Conversa: responde lendo os arquivos, sem mudar nada
            return ResultadoClaude(ok=True, sessao="sessao-conversa",
                                   texto=self.resposta or "O gancho usa o número 1.000 navios no primeiro segundo.")
        if cenario == "nao_instalado":
            from servidor.claude import ClaudeNaoInstalado
            raise ClaudeNaoInstalado()
        if cenario == "filtro":  # o filtro da pesquisa de nichos: lê os candidatos e julga pelas regras da Fábrica
            candidatos = json.loads((pedido.pasta / "candidatos.json").read_text(encoding="utf-8"))["candidatos"]
            julgados = [{"canal_id": x["canal_id"], "aprovado": "Clips" not in x["nome"],
                         "motivo": "compilação de clipes de terceiros" if "Clips" in x["nome"] else "tema universal, dá para adaptar",
                         "nicho_sugerido": "História em mapas", "nome_brasileiro": "Roma em Mapas" if x["nome"] == "Map Extra" else x["nome"],
                         "angulo": "comparar com distâncias do Brasil"} for x in candidatos]
            nichos: dict = {}  # tarefa 42: os aprovados juntos por nicho, com os temas que estão dando certo
            for x in candidatos:
                if "Clips" in x["nome"]:
                    continue
                nome = "GTA 6 e jogos" if "GTA" in x["nome"] else "História em mapas"
                temas = (["GTA 5 vs GTA 6 lado a lado", "o que o GTA 6 mudou"] if "GTA" in x["nome"]
                         else ["impérios em mapas animados"])
                nichos.setdefault(nome, {"nome": nome, "temas": temas, "canais": [], "por_que": "canais novos crescendo rápido",
                                         "angulo": "adaptar para o Brasil"})["canais"].append(x["canal_id"])
            (pedido.pasta / "filtro.json").write_text(json.dumps({"canais": julgados, "nichos": list(nichos.values())},
                                                                 ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-filtro")
        if cenario == "skill":
            numero = len(self.chamadas)
            (pedido.pasta / "skill-proposta.md").write_text(
                "## O que muda\n\n- Gancho com o número no primeiro segundo: o vídeo segurou mais.\n\n"
                f"## Roteiro\n\n- Pergunta no título e número no primeiro segundo (proposta {numero}).\n\n"
                "## Visual\n\n- Mapa ilustrado com medalhão do protagonista.\n", encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Proposta de skill escrita.\n")
            return ResultadoClaude(ok=True, sessao="sessao-skill")
        if cenario in ("ajuste", "ajuste_visual", "ajuste_repetido"):
            projeto = json.loads((pedido.pasta / "projeto.json").read_text(encoding="utf-8"))
            if cenario == "ajuste":  # muda a fala da S02: só ela precisa de narração nova
                projeto["cenas"][1]["texto"] = projeto["cenas"][1]["fala"] = "Em noventa dias o mar ficou livre."
            elif cenario == "ajuste_repetido":  # tarefa 30: a S02 passa a começar com a fala da S01
                projeto["cenas"][1]["texto"] = projeto["cenas"][1]["fala"] = "Roma tinha piratas no mar. Em noventa dias acabou."
            else:  # só a câmera da S01: nenhuma narração muda
                projeto["cenas"][0]["camera"] = [15.0, 38.0, 1.4]
            (pedido.pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Ajuste feito.\n")
            return ResultadoClaude(ok=True, sessao="sessao-2")
        if cenario.startswith("projeto_doc") or cenario.startswith("ajuste_doc"):  # tarefa 14: o documentário
            narracao = pedido.pasta / "narracao"
            narracao.mkdir(exist_ok=True)
            if cenario.startswith("ajuste_doc"):  # "ajuste_doc_repetido" (tarefa 30): a virada repete a abertura
                (narracao / "02-virada.txt").write_text("A virada, contada de outro jeito." if cenario == "ajuste_doc" else
                                                        "Em 67 antes de Cristo, Roma passava fome. Então veio Pompeu.", encoding="utf-8")
            else:
                (narracao / "01-abertura.txt").write_text("Em 67 antes de Cristo, Roma passava fome." if cenario != "projeto_doc_longo"
                                                          else "palavra " * 900, encoding="utf-8")
                (narracao / "02-virada.txt").write_text("Pompeu limpou o mar em três meses." if cenario != "projeto_doc_repetido" else
                                                        "Em 67 antes de Cristo, Roma passava fome, e Pompeu limpou o mar.", encoding="utf-8")
                tipos = {"Pompeu.jpg": "pintura", "Galera.jpg": "pintura", "Porto.jpg": "foto" if cenario == "projeto_doc_misturado" else "pintura"}
                (pedido.pasta / "projeto.json").write_text(json.dumps({
                    "titulo": "Piratas", "capa": {"imagem": "Pompeu.jpg", "linha1": "PIRATAS", "linha2": "EM 3 MESES"},
                    "secoes": [{"id": "01", "titulo": "Abertura", "texto": "narracao/01-abertura.txt", "imagens": ["Pompeu.jpg", "Galera.jpg"]},
                               {"id": "02", "titulo": "A virada", "texto": "narracao/02-virada.txt", "imagens": ["Porto.jpg"]}],
                    "tipos_das_imagens": tipos, "descricao": ["Como Roma acabou com os piratas."], "tags": ["roma"]},
                    ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Projeto do documentário escrito.\n")
            return ResultadoClaude(ok=True, sessao="sessao-doc")
        if cenario in ("projeto", "projeto_invalido"):
            projeto = (self.projeto or PROJETO_MAPA) if cenario == "projeto" else {"titulo": "sem cenas"}
            (pedido.pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Projeto de cenas escrito.\n")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario == "escreve_repetido":  # tarefa 30: o Claude repete um parágrafo do roteiro
            paragrafo = "Pompeu limpou o mar em três meses e devolveu o trigo a Roma."
            (pedido.pasta / "roteiro.md").write_text(f"# Roteiro\n\n{paragrafo}\n\nO senado aplaudiu.\n\n{paragrafo}\n",
                                                     encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Roteiro escrito pelo Claude.\n")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario in ("escreve_longo", "escreve_muito_longo", "corta"):  # tarefa 46: um roteiro de Short longo demais, e ele cortado
            # para 1 minuto; tarefa 58: o de 260 palavras passa até do limite de 1 minuto e meio (225)
            palavras = {"escreve_longo": 200, "escreve_muito_longo": 260}.get(cenario, 120)
            fala = " ".join(f"palavra{i}" for i in range(palavras))
            (pedido.pasta / "roteiro.md").write_text(f"# Roteiro\n\n| Cena | Narração |\n|---|---|\n| S01 | {fala} |\n\n## Fontes\n\n- "
                                                     + "fonte " * 80 + "\n", encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write(f"\n- Roteiro com {palavras} palavras de fala.\n")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario in ("roteiro_longo", "roteiro_longo_sem_takes"):  # tarefa 100: o roteiro do vídeo longo, em takes
            (pedido.pasta / "roteiro.md").write_text(roteiro_longo(com_takes=cenario == "roteiro_longo"), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Roteiro longo escrito pelo Claude.\n")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario in ("escreve", "lento", "sem_contexto"):
            (pedido.pasta / "roteiro.md").write_text("# Roteiro\n\nTexto do roteiro.\n", encoding="utf-8")
        if cenario in ("escreve", "lento", "sem_roteiro"):
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Roteiro escrito pelo Claude.\n")
        return ResultadoClaude(ok=True, sessao="sessao-1")


def roteiro_longo(com_takes=True, n_takes=4, caps_por_take=3, falas_por_cap=10) -> str:
    """Tarefa 100: um roteiro longo de teste, com os takes e os capítulos marcados (ou sem eles)."""
    linhas = ["# Roteiro: Bolívia", "", "## Embalagem", "", "Título: Por que a Bolívia tem Marinha?", "Palavra-chave: Bolívia",
              "Comentário fixado: Você sabia?", "", "## Roteiro", ""]
    n = 1
    for tk in range(1, n_takes + 1):
        if com_takes:
            linhas += [f"### Take {tk}", ""]
        for _ in range(caps_por_take):
            if com_takes:
                linhas += [f"#### Capítulo {n}: Nome do capítulo {n}", ""]
            falas = [f"Esta é a fala {i} do capítulo {n}, com umas doze palavras para contar o tempo da fala."
                     for i in range(falas_por_cap)]
            if n == 1:  # a primeira fala é a pergunta do título, com a palavra-chave
                falas[0] = "Por que a Bolívia tem Marinha, se não tem mar nenhum desde mil oitocentos e setenta e nove?"
            linhas += falas
            linhas.append("")
            n += 1
    return "\n".join(linhas)


GRAVADO = Path(__file__).parent / "youtube_gravado"
CHAVE_BOA = "AIza" + "T3st3" * 7  # montada aqui: a trava de segredos barra chave do Google escrita inteira
CANAL_NO_YOUTUBE = "UCr0m4Em4p4sTavares00001"


def _datas_relativas(texto: str) -> str:
    """"@-15d@" vira a data de 15 dias atrás: as respostas gravadas valem em qualquer dia em que o teste rodar."""
    import re
    from datetime import datetime, timedelta, timezone
    agora = datetime.now(timezone.utc)
    return re.sub(r"@-(\d+)d@", lambda m: (agora - timedelta(days=int(m.group(1)))).strftime("%Y-%m-%dT%H:%M:%SZ"), texto)


@dataclass
class GoogleFalso:
    """Faz o papel da YouTube Data API com respostas gravadas no formato do Google (tests/servidor/youtube_gravado)."""
    cota_esgotada: bool = False
    cota_acaba_depois: int | None = None  # a cota do Google acaba depois de tantas chamadas (gasta fora do painel)
    pasta: Path = GRAVADO
    chamadas: list = field(default_factory=list)

    def get_json(self, caminho: str, params: dict) -> dict:
        from servidor.youtube import ErroDoGoogle
        self.chamadas.append((caminho, {k: v for k, v in params.items() if k != "key"}))
        if params.get("key") != CHAVE_BOA:
            raise ErroDoGoogle(400, json.loads((GRAVADO / "erro_chave.json").read_text(encoding="utf-8")))
        if self.cota_esgotada or (self.cota_acaba_depois is not None and len(self.chamadas) > self.cota_acaba_depois):
            raise ErroDoGoogle(403, json.loads((GRAVADO / "erro_cota.json").read_text(encoding="utf-8")))
        dados = json.loads(_datas_relativas((self.pasta / f"{caminho}.json").read_text(encoding="utf-8")))
        if caminho == "videos":
            dados["items"] = [i for i in dados["items"] if i["id"] in params["id"].split(",")]
        if caminho == "playlistItems":
            dados["items"] = [i for i in dados["items"] if i["snippet"].get("playlistId", params["playlistId"]) == params["playlistId"]]
        if caminho == "channels":
            if "forHandle" in params:
                dados["items"] = [i for i in dados["items"]
                                  if params["forHandle"].lstrip("@").lower() == i["snippet"].get("customUrl", "").lstrip("@").lower()]
            else:
                dados["items"] = [i for i in dados["items"] if i["id"] in params["id"].split(",")]
        return dados


LEGENDA_DO_ORIGINAL = """WEBVTT
Kind: captions
Language: en

00:00:00.000 --> 00:00:02.000 align:start position:0%
How<00:00:00.500><c> did</c><00:00:00.800><c> Rome</c>

00:00:02.000 --> 00:00:02.010 align:start position:0%
How did Rome
 

00:00:02.010 --> 00:00:04.000 align:start position:0%
How did Rome
turn<00:00:02.500><c> two</c><c> lakes</c><c> into</c><c> a</c><c> navy</c><c> base?</c>

00:00:04.000 --> 00:00:06.000 align:start position:0%
turn two lakes into a navy base?
In 37 BC, Sextus Pompey &amp; his fleet cut Rome&#39;s grain.
"""


@dataclass
class YtdlpFalso:
    """Faz o papel do yt-dlp: devolve a saída bruta do -J gravada (a busca) ou montada dos vídeos gravados (a aba do canal)."""
    pasta: Path = GRAVADO / "mineracao"
    falha: bool = False
    chamadas: list = field(default_factory=list)
    # a aba de Shorts do canal modelo (por @nome) e a legenda automática do original (tarefa 28)
    aba_do_modelo: list = field(default_factory=lambda: [
        {"id": "pirat4s0001", "title": "How Rome Cleared the Sea of Pirates in 3 Months?", "view_count": 2700000, "duration": 92},
        {"id": "l4gos000001", "title": "How did Rome turn two lakes into a navy base?", "view_count": 457000, "duration": 71},
    ])
    vtt: str | None = LEGENDA_DO_ORIGINAL
    falha_no_video: bool = False  # tarefa 35: o download do vídeo original cai (a legenda chega)
    videos_baixados: list = field(default_factory=list)

    def parar(self) -> None:
        pass

    def video_baixo(self, url: str, destino: Path) -> Path:
        """Tarefa 35: o vídeo original em resolução baixa (aqui, 6 s de barras coloridas, em pé como um Short)."""
        import subprocess
        from servidor.conferencia_video import achar_ffmpeg
        from servidor.ytdlp import YtdlpFalhou
        if self.falha_no_video:
            raise YtdlpFalhou("O yt-dlp não conseguiu baixar o vídeo.")
        self.videos_baixados.append(url)
        destino.mkdir(parents=True, exist_ok=True)
        saida = destino / "video.mp4"
        subprocess.run([achar_ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=270x480:rate=10:duration=6",
                        "-pix_fmt", "yuv420p", str(saida)], check=True, capture_output=True)
        return saida

    def legenda(self, url: str) -> str | None:
        from servidor.ytdlp import YtdlpFalhou
        self.chamadas.append(url)
        if self.falha:
            raise YtdlpFalhou("O yt-dlp não conseguiu ler o YouTube (atualize o yt-dlp na tela Programas).")
        return self.vtt

    def json(self, url: str, limite: int) -> dict:
        from servidor.ytdlp import YtdlpFalhou
        self.chamadas.append(url)
        if self.falha:
            raise YtdlpFalhou("O yt-dlp não conseguiu ler o YouTube (atualize o yt-dlp na tela Programas).")
        if "/results?" in url:
            return json.loads((self.pasta / "ytdlp_busca.json").read_text(encoding="utf-8"))
        if "/@" in url:
            return {"_type": "playlist", "entries": [{"_type": "url", **e} for e in self.aba_do_modelo if url.endswith("/shorts")]}
        canal = url.split("/channel/")[1].split("/")[0]
        videos = json.loads((self.pasta / "videos.json").read_text(encoding="utf-8"))["items"]
        return {"_type": "playlist", "id": canal, "entries": [
            {"_type": "url", "id": v["id"], "title": v["snippet"]["title"], "view_count": int(v["statistics"]["viewCount"])}
            for v in videos if v["snippet"]["channelId"] == canal][:limite]}


@dataclass
class SugestoesFalsas:
    """Faz o papel do autocompletar do YouTube (tarefa 47): o que as pessoas digitam começando com o termo."""
    falha: bool = False  # sem internet
    chamadas: list = field(default_factory=list)
    respostas: dict | None = None  # tarefa 51: o que cada termo devolve (sem, o padrão abaixo)

    def sugerir(self, termo: str) -> list[str]:
        self.chamadas.append(termo)
        if self.falha:
            raise OSError("sem internet")
        if self.respostas is not None:
            return list(self.respostas.get(termo, []))
        return [f"{termo} curiosidades", f"{termo} explicado", f"{termo} história", "roma antiga"]


@dataclass
class Painel:
    cliente: TestClient
    sistema: SistemaFalso
    voicestudio: VoiceStudioFalso
    claude: "ClaudeFalso"
    desligou: threading.Event
    dados: Path
    raiz: Path


def montar(tmp_path, claude=None, motores=None, conferente=None, programas=None, atualizador=None, google=None, ytdlp=None,
           sugestoes=None, comfyui=None, **config):
    sistema = SistemaFalso(area_de_trabalho_=tmp_path / "Desktop")
    desligou = threading.Event()
    cfg = Config(pasta_dados=tmp_path / "dados", token=TOKEN, porta=8765, **config)
    voicestudio = VoiceStudioFalso()
    claude = claude or ClaudeFalso()
    motores = motores or MotorFalso()
    conferente = conferente or ConferenteFalso()
    app = criar_app(cfg, sistema=sistema, ao_desligar=desligou.set, voicestudio=voicestudio, claude=claude, motores=motores, conferente=conferente,
                     programas=programas, atualizador=atualizador, google=google or GoogleFalso(), ytdlp=ytdlp or YtdlpFalso(),
                     sugestoes=sugestoes or SugestoesFalsas(), comfyui=comfyui or ComfyUIFalso())
    app.state.voicestudio_falso = voicestudio
    app.state.claude_falso = claude
    app.state.motor_falso = motores
    app.state.conferente_falso = conferente
    return app, sistema, desligou


def cliente(app, com_token=True) -> TestClient:
    return TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN} if com_token else {})
