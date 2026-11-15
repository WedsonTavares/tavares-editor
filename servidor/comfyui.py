"""Tarefa 61b: o ComfyUI do PC, para as figurinhas do visual Atlas. Grátis, na placa de vídeo.

- FLUX.1 schnell (licença Apache 2.0, uso comercial liberado) desenha o objeto ou o desenho pelo pedido em inglês.
- BiRefNet (licença MIT) recorta: tira o fundo e deixa o PNG com transparência.

Os dois foram instalados e testados em 11/11, em D:\\ComfyUI (o C: estava cheio). O painel liga o ComfyUI só para preparar as
figurinhas e desliga no fim, porque o FLUX ocupa uns 17 GB de memória; se o ComfyUI já estava aberto, ele fica como estava.
Outro lugar: a variável TAVARES_COMFYUI com a pasta do ComfyUI_windows_portable.
"""
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path

PASTA_PADRAO = Path(r"D:\ComfyUI\ComfyUI_windows_portable")
MODELO = "flux1-schnell-fp8.safetensors"   # em ComfyUI/models/checkpoints
RECORTE = "birefnet.safetensors"           # em ComfyUI/models/background_removal
LIGAR_EM_S = 240                           # o primeiro arranque carrega muita coisa
GERAR_EM_S = 600
# 11/11: o FLUX carrega uns 17 GB. Com o VoiceStudio e o resto abertos sobravam uns 12 GB de memória virtual, o ComfyUI caiu
# ao carregar o modelo e o Windows derrubou outros programas junto. Com menos que isto livre, o painel nem liga o ComfyUI.
MEMORIA_MINIMA_GB = 20
GB = 1024 ** 3


def folga_da_paginacao(entradas: list[str], paginacao_atual: int, livre_no_disco) -> int:
    """Bytes que a paginação ainda pode crescer sozinha (11/11, pedido do Wedson: "usar a memória disponível de forma
    dinâmica"): até o máximo configurado de cada arquivo ("C:\\pagefile.sys 16384 40960", em MB), sem passar do espaço
    livre no disco dele, com 2 GB de sobra. A paginação gerenciada pelo Windows ("0 0" ou "?:") não conta: o máximo
    dela é incerto."""
    maximo = espaco = 0
    for entrada in entradas:
        partes = entrada.split()
        if len(partes) < 3 or partes[0].startswith("?") or int(partes[-1]) <= 0:
            return 0
        maximo += int(partes[-1]) * 1024 ** 2
        espaco += max(0, livre_no_disco(partes[0][:3]) - 2 * GB)
    return max(0, min(maximo - paginacao_atual, espaco))


def memoria_livre_gb() -> float | None:
    """A memória virtual livre do Windows (RAM e paginação), em GB, contando o que a paginação ainda pode crescer
    sozinha; None fora do Windows."""
    if sys.platform != "win32":
        return None
    import ctypes

    class Estado(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    estado = Estado(dwLength=ctypes.sizeof(Estado))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado)):
        return None
    livre = estado.ullAvailPageFile
    try:  # a paginação de agora é o limite menos a RAM; o que ela ainda cresce vem da configuração no registro
        import shutil
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management") as k:
            entradas = winreg.QueryValueEx(k, "PagingFiles")[0]
        livre += folga_da_paginacao(entradas, estado.ullTotalPageFile - estado.ullTotalPhys, lambda d: shutil.disk_usage(d).free)
    except (OSError, ValueError):
        pass  # sem ler a configuração, vale só o que está livre agora
    return livre / GB


class ComfyUIIndisponivel(Exception):
    pass


def fluxo_de_gerar(pedido: str, semente: int, largura: int, altura: int) -> dict:
    """O FLUX schnell desenha (4 passos), o BiRefNet acha o recorte e a imagem sai com transparência."""
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MODELO}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": pedido, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["1", 1]}},
        "4": {"class_type": "EmptySD3LatentImage", "inputs": {"width": largura, "height": altura, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": semente, "steps": 4, "cfg": 1.0,
                                                   "sampler_name": "euler", "scheduler": "simple", "positive": ["2", 0],
                                                   "negative": ["3", 0], "latent_image": ["4", 0], "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        **_fluxo_de_recorte(["6", 0]),
    }


def fluxo_de_recortar(nome_no_comfy: str) -> dict:
    return {"1": {"class_type": "LoadImage", "inputs": {"image": nome_no_comfy}}, **_fluxo_de_recorte(["1", 0])}


def _fluxo_de_recorte(imagem: list) -> dict:
    # o BiRefNet marca a figura com 1; o JoinImageWithAlpha inverte a máscara, então ela entra invertida
    return {
        "20": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": RECORTE}},
        "21": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["20", 0], "image": imagem}},
        "22": {"class_type": "InvertMask", "inputs": {"mask": ["21", 0]}},
        "23": {"class_type": "JoinImageWithAlpha", "inputs": {"image": imagem, "alpha": ["22", 0]}},
        "24": {"class_type": "SaveImage", "inputs": {"images": ["23", 0], "filename_prefix": "tavares/figurinha"}},
    }


class ComfyUILocal:
    def __init__(self, pasta: Path | str | None = None, porta: int = 8188):
        self.pasta = Path(pasta or os.environ.get("TAVARES_COMFYUI") or PASTA_PADRAO)
        self.url = f"http://127.0.0.1:{porta}"
        self.porta = porta
        self._abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # nunca passa por proxy

    def onde(self) -> str:
        return str(self.pasta)

    def disponivel(self) -> bool:
        """O ComfyUI portátil, o FLUX e o BiRefNet estão no lugar."""
        modelos = self.pasta / "ComfyUI" / "models"
        return ((self.pasta / "python_embeded" / "python.exe").is_file() and (self.pasta / "ComfyUI" / "main.py").is_file()
                and (modelos / "checkpoints" / MODELO).is_file() and (modelos / "background_removal" / RECORTE).is_file())

    # ------------------------------------------------------------------ ligar e desligar
    def comando(self) -> list[str]:
        """Como o painel liga o ComfyUI. 15/11 (o quadro-chave do vídeo 04 do Lupa): o FLUX não carregou porque o Windows
        recusou travar 13 GB de memória (erro 1450); sem a memória travada, ele carrega uns segundos mais devagar."""
        return [str(self.pasta / "python_embeded" / "python.exe"), "-s", "ComfyUI/main.py", "--listen", "127.0.0.1",
                "--port", str(self.porta), "--disable-auto-launch", "--disable-pinned-memory"]

    def _vivo(self) -> bool:
        try:
            with self._abridor.open(self.url + "/system_stats", timeout=2) as r:
                return r.status == 200
        except (urllib.error.URLError, OSError):
            return False

    @contextmanager
    def sessao(self, registrar=lambda _m: None):
        """Liga o ComfyUI (se não estiver aberto) e desliga no fim, para devolver a memória antes do render."""
        proc = None
        if not self._vivo():
            livre = memoria_livre_gb()
            if livre is not None and livre < MEMORIA_MINIMA_GB:
                raise ComfyUIIndisponivel(f"pouca memória livre para o FLUX: {livre:.1f} GB, já contando o que a paginação "
                                          f"ainda pode crescer (ele precisa de uns {MEMORIA_MINIMA_GB})")
            registrar("Ligando o ComfyUI no D: para as figurinhas (uns 30 segundos)...")
            log = open(self.pasta / "tavares-comfyui.log", "a", encoding="utf-8", errors="replace")
            sem_janela = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
            proc = subprocess.Popen(self.comando(), cwd=self.pasta, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=sem_janela)
            fim = time.monotonic() + LIGAR_EM_S
            while not self._vivo():
                if proc.poll() is not None or time.monotonic() > fim:
                    proc.kill()
                    raise ComfyUIIndisponivel(f"o ComfyUI não ligou (veja {self.pasta / 'tavares-comfyui.log'})")
                time.sleep(1)
        try:
            yield self
        finally:
            if proc is not None:
                registrar("Desligando o ComfyUI (a memória volta para o render).")
                proc.terminate()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()

    # ------------------------------------------------------------------ o trabalho
    def _rodar(self, fluxo: dict):
        """Põe o fluxo na fila do ComfyUI, espera e devolve a imagem que ele salvou."""
        from PIL import Image
        pedido = urllib.request.Request(self.url + "/prompt", data=json.dumps({"prompt": fluxo}).encode(),
                                        headers={"Content-Type": "application/json"})
        with self._abridor.open(pedido, timeout=30) as r:
            pid = json.load(r)["prompt_id"]
        fim = time.monotonic() + GERAR_EM_S
        while True:
            with self._abridor.open(f"{self.url}/history/{pid}", timeout=30) as r:
                historico = json.load(r)
            if pid in historico:
                break
            if time.monotonic() > fim:
                raise ComfyUIIndisponivel("o ComfyUI demorou demais para desenhar")
            time.sleep(1)
        situacao = historico[pid].get("status", {})
        if situacao.get("status_str") != "success":
            raise ComfyUIIndisponivel("o ComfyUI deu erro: " + json.dumps(situacao.get("messages", []))[-300:])
        for saida in historico[pid].get("outputs", {}).values():
            for img in saida.get("images", []):
                q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""),
                                            "type": img.get("type", "output")})
                with self._abridor.open(f"{self.url}/view?{q}", timeout=60) as r:
                    return Image.open(io.BytesIO(r.read())).convert("RGBA")
        raise ComfyUIIndisponivel("o ComfyUI não devolveu a imagem")

    def gerar(self, pedido: str, semente: int = 0, largura: int = 1024, altura: int = 1024):
        """O desenho pelo pedido em inglês, já recortado (PNG com transparência)."""
        return self._rodar(fluxo_de_gerar(pedido, semente, largura, altura))

    def recortar(self, imagem):
        """A foto sem o fundo: manda a foto para o ComfyUI e o BiRefNet recorta."""
        nome = f"tavares-{uuid.uuid4().hex[:12]}.png"
        corpo = io.BytesIO(); imagem.convert("RGB").save(corpo, "PNG")
        limite = uuid.uuid4().hex
        dados = (f"--{limite}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{nome}\"\r\n"
                 "Content-Type: image/png\r\n\r\n").encode() + corpo.getvalue() + (
            f"\r\n--{limite}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{limite}--\r\n").encode()
        pedido = urllib.request.Request(self.url + "/upload/image", data=dados,
                                        headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
        with self._abridor.open(pedido, timeout=60) as r:
            enviado = json.load(r)["name"]
        return self._rodar(fluxo_de_recortar(enviado))
