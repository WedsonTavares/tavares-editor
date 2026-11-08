"""Eventos ao vivo para a tela: cada mudança vira um evento numerado.

A tela pergunta "o que aconteceu depois do evento N?", e a resposta espera até chegar algo novo
(espera longa, ou long polling). Funciona com a janela minimizada e é simples de testar.
"""
import threading

GUARDAR = 2000


class Eventos:
    def __init__(self):
        self._lista: list[dict] = []
        self._ultimo = 0
        self._cond = threading.Condition()
        self._encerrado = False

    def publicar(self, tipo: str, dados: dict) -> None:
        with self._cond:
            self._ultimo += 1
            self._lista.append({"n": self._ultimo, "tipo": tipo, "dados": dados})
            del self._lista[:-GUARDAR]
            self._cond.notify_all()

    def encerrar(self) -> None:
        """Painel fechando: acorda quem está esperando, para o servidor desligar na hora."""
        with self._cond:
            self._encerrado = True
            self._cond.notify_all()

    def depois_de(self, n: int, espera: float) -> tuple[list[dict], int]:
        with self._cond:
            if self._ultimo <= n and espera > 0 and not self._encerrado:
                self._cond.wait(espera)
            return [e for e in self._lista if e["n"] > n], self._ultimo
